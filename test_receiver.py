"""成員 B 的接收端測試：用 A 的發送程式產生 WAV，再用接收端解回文字。"""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from common.crypto import AuthenticationError, encrypt_text, generate_key
from receiver import audio_capture, settings
from receiver.demodulator import ReceiveError
from receiver.main import decode_signal
from sender.modulator import write_wav

# A 的 README 公開的測試金鑰，專用於 data/hello.wav
HELLO_KEY = bytes.fromhex("000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f")


def make_signal(text, key):
    """用 A 的發送程式產生 WAV，再用接收端的方式讀回來"""
    with TemporaryDirectory() as directory:
        path = Path(directory) / "test.wav"
        write_wav(encrypt_text(text, key), path)
        return audio_capture.load_wav(path)


def add_silence(signal, seconds):
    """在前面加一段靜音，模擬接收端比發送端早開始錄音"""
    return np.concatenate([np.zeros(int(seconds * settings.SAMPLE_RATE)), signal])


class ReceiverTests(unittest.TestCase):
    def setUp(self):
        self.key = generate_key()
        np.random.seed(1)

    def test_hello_wav_from_sender(self):
        signal = audio_capture.load_wav("data/hello.wav")
        self.assertEqual(decode_signal(signal, HELLO_KEY), "Hello")

    def test_round_trip_texts(self):
        for text in ("Hello", "你好，聲波 🎵", "a" * 200):
            with self.subTest(text=text[:10]):
                signal = make_signal(text, self.key)
                self.assertEqual(decode_signal(signal, self.key), text)

    def test_different_start_times(self):
        base = make_signal("Hello", self.key)
        for seconds in (0.0, 0.037, 0.5, 1.234):
            with self.subTest(seconds=seconds):
                signal = add_silence(base, seconds)
                self.assertEqual(decode_signal(signal, self.key), "Hello")

    def test_noise(self):
        base = make_signal("Hello", self.key)
        # 傳輸訊號的強度約 0.37，雜訊標準差 0.1 等於相當吵的環境
        for noise in (0.02, 0.05, 0.1):
            with self.subTest(noise=noise):
                signal = base + np.random.normal(0, noise, len(base))
                self.assertEqual(decode_signal(signal, self.key), "Hello")

    def test_click_before_transmission(self):
        base = add_silence(make_signal("Hello", self.key), 1.0)
        base[2000:2040] = 0.8   # 模擬錄音開頭的爆音
        self.assertEqual(decode_signal(base, self.key), "Hello")

    def test_wrong_key_is_rejected(self):
        signal = make_signal("Hello", self.key)
        with self.assertRaises(AuthenticationError):
            decode_signal(signal, generate_key())

    def test_silence_is_rejected(self):
        with self.assertRaises(ReceiveError):
            decode_signal(np.zeros(5 * settings.SAMPLE_RATE), self.key)

    def test_noise_only_is_rejected(self):
        signal = np.random.normal(0, 0.05, 5 * settings.SAMPLE_RATE)
        with self.assertRaises(ReceiveError):
            decode_signal(signal, self.key)

    def test_truncated_recording_is_rejected(self):
        signal = make_signal("Hello", self.key)
        with self.assertRaises(ReceiveError):
            decode_signal(signal[:len(signal) // 2], self.key)


if __name__ == "__main__":
    unittest.main()
