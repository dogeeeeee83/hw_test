from math import gcd

import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly

from receiver import settings


def list_devices():
    """印出所有音訊裝置，用來找麥克風的編號"""
    import sounddevice as sd
    print(sd.query_devices())


def record(seconds):
    """用麥克風錄音，回傳 float 陣列，數值範圍約 -1 到 1"""
    # 到這裡才載入 sounddevice，這樣沒有麥克風的電腦也能解碼 WAV 檔
    import sounddevice as sd
    frames = int(seconds * settings.SAMPLE_RATE)
    data = sd.rec(frames,
                  samplerate=settings.SAMPLE_RATE,
                  channels=settings.CHANNELS,
                  dtype="float32",
                  device=settings.INPUT_DEVICE)
    sd.wait()  # 等錄音結束
    return data[:, settings.MIC_CHANNEL]


def save_wav(filename, signal):
    """把 float 訊號存成 16 位元 WAV（同名檔案會被覆蓋）"""
    signal = np.clip(signal, -1.0, 1.0)
    data = (signal * 32767).astype(np.int16)
    wavfile.write(filename, settings.SAMPLE_RATE, data)


def load_wav(filename):
    """讀取 WAV，回傳 float 陣列。取樣率不同時，自動轉成 settings.SAMPLE_RATE"""
    rate, data = wavfile.read(filename)
    if data.dtype == np.int16:
        signal = data.astype(np.float32) / 32768.0
    elif data.dtype == np.float32:
        signal = data
    else:
        raise ValueError("只支援 16-bit 或 float32 的 WAV 檔")
    if signal.ndim > 1:
        signal = signal[:, 0]  # 若是多聲道，只取第一個聲道

    if rate != settings.SAMPLE_RATE:
        divisor = gcd(rate, settings.SAMPLE_RATE)
        up = settings.SAMPLE_RATE // divisor
        down = rate // divisor
        signal = resample_poly(signal, up, down)
    return signal
