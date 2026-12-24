"""把錄到的訊號還原成資料框（對應 A 的 README「成員 B 串接規格」）。

流程：找到聲音開始的位置 → 用前導碼和同步字對齊符號 →
      讀標頭取得長度 → 讀完整資料框。
"""

import numpy as np

from common import config
from common.protocol import HEADER, MAGIC, MAX_BODY_SIZE, MIN_BODY_SIZE, VERSION
from receiver import settings

# 每個位元有幾個取樣點（20 ms × 16000 Hz = 320）
SYMBOL_SAMPLES = settings.SAMPLE_RATE * config.SYMBOL_MS // 1000


class ReceiveError(ValueError):
    """訊號無法還原成資料框。"""


def bytes_to_bits(data):
    """位元組轉位元，每個位元組從最高位元開始（和發送端一致）"""
    bits = []
    for byte in data:
        for shift in range(7, -1, -1):
            bits.append((byte >> shift) & 1)
    return bits


def bits_to_bytes(bits):
    """位元轉位元組，每 8 個位元一組，最高位元在前"""
    data = bytearray()
    for i in range(0, len(bits) - 7, 8):
        value = 0
        for bit in bits[i:i + 8]:
            value = value * 2 + bit
        data.append(value)
    return bytes(data)


def tone_strength(spectrum, freqs, freq):
    """取出某個頻率附近的強度"""
    index = np.argmin(np.abs(freqs - freq))
    return spectrum[index - 1:index + 2].sum()


def symbol_to_bit(symbol):
    """判斷一個符號是 0 還是 1：比較 ZERO_HZ 和 ONE_HZ 哪個比較強"""
    n = len(symbol)
    trim = n // 5                     # 頭尾各去掉 20%，避開邊界的誤差
    middle = symbol[trim:n - trim]
    spectrum = np.abs(np.fft.rfft(middle * np.hanning(len(middle))))
    freqs = np.fft.rfftfreq(len(middle), 1.0 / settings.SAMPLE_RATE)
    strength_0 = tone_strength(spectrum, freqs, config.ZERO_HZ)
    strength_1 = tone_strength(spectrum, freqs, config.ONE_HZ)
    if strength_1 > strength_0:
        return 1
    return 0


def decode_bits(signal, start, count):
    """從 start 開始，連續判斷 count 個位元。訊號不夠長時，回傳的位元會比 count 少"""
    bits = []
    for k in range(count):
        a = start + k * SYMBOL_SAMPLES
        b = a + SYMBOL_SAMPLES
        if b > len(signal):
            break
        bits.append(symbol_to_bit(signal[a:b]))
    return bits


def find_onsets(signal, max_count=20):
    """找出「從安靜變成有聲音」的位置，最多回傳 max_count 個"""
    win = settings.SAMPLE_RATE * settings.ONSET_WINDOW_MS // 1000

    # 先算出每 10 ms 的音量
    levels = []
    for i in range(0, len(signal) - win, win):
        window = signal[i:i + win]
        levels.append(np.sqrt(np.mean(window ** 2)))
    if len(levels) == 0:
        return []

    # 背景雜訊音量 = 整段裡最安靜的位置；超過它的好幾倍才算有聲音
    noise_floor = min(levels)
    threshold = max(settings.MIN_RMS, settings.NOISE_FACTOR * noise_floor)

    onsets = []
    was_loud = False
    for k in range(len(levels)):
        is_loud = levels[k] > threshold
        if is_loud and not was_loud:
            onsets.append(k * win)
            if len(onsets) >= max_count:
                break
        was_loud = is_loud
    return onsets


def find_preamble_start(signal, onset):
    """在 onset 附近，逐一試不同的起點，找出前導碼加同步字對得最準的位置。
    找不到回傳 None"""
    expected = bytes_to_bits(config.PREAMBLE + config.SYNC_WORD)
    step = settings.SAMPLE_RATE * settings.SEARCH_STEP_MS // 1000
    first = max(0, onset - settings.SAMPLE_RATE * settings.SEARCH_BEFORE_MS // 1000)
    last = onset + settings.SAMPLE_RATE * settings.SEARCH_AFTER_MS // 1000

    best_score = 0
    best_starts = []
    for start in range(first, last + 1, step):
        bits = decode_bits(signal, start, len(expected))
        if len(bits) < len(expected):
            continue
        score = 0
        for a, b in zip(bits, expected):
            if a == b:
                score += 1
        if score > best_score:
            best_score = score
            best_starts = [start]
        elif score == best_score:
            best_starts.append(start)

    if best_score < settings.MIN_MATCH:
        return None
    # 分數最高的起點通常連成一小段，取中間那個最穩
    return best_starts[len(best_starts) // 2]


def extract_frame(signal):
    """從（已濾波的）訊號取出完整資料框，回傳 bytes。失敗會拋出 ReceiveError"""
    onsets = find_onsets(signal)
    if len(onsets) == 0:
        onsets = [0]   # 找不到「從安靜變有聲音」的位置，就從錄音開頭試試

    preamble_start = None
    for onset in onsets:
        preamble_start = find_preamble_start(signal, onset)
        if preamble_start is not None:
            break
    if preamble_start is None:
        raise ReceiveError("有聲音，但找不到前導碼與同步字（可能沒有聲音、太小聲、太吵，或錄音時間不夠）")

    # 前導碼 8 bytes + 同步字 2 bytes 之後，就是資料框
    frame_start = preamble_start + 8 * (len(config.PREAMBLE) + len(config.SYNC_WORD)) * SYMBOL_SAMPLES

    # 先讀 5 bytes 標頭，從裡面取得資料長度
    header_bits = decode_bits(signal, frame_start, HEADER.size * 8)
    if len(header_bits) < HEADER.size * 8:
        raise ReceiveError("訊號在標頭處就中斷了，錄音時間可能太短")
    magic, version, body_size = HEADER.unpack(bits_to_bytes(header_bits))
    if magic != MAGIC or version != VERSION:
        raise ReceiveError("標頭不正確（固定標記或版本不符），可能是雜訊造成位元錯誤")
    if not MIN_BODY_SIZE <= body_size <= MAX_BODY_SIZE:
        raise ReceiveError("標頭的資料長度超出範圍，可能是雜訊造成位元錯誤")

    # 再讀完整資料框
    total_bits = (HEADER.size + body_size) * 8
    bits = decode_bits(signal, frame_start, total_bits)
    if len(bits) < total_bits:
        raise ReceiveError("訊號不完整，錄音時間可能太短（最長的訊息約需 50 秒）")
    return bits_to_bytes(bits)
