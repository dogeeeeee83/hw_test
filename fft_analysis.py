import numpy as np

from receiver import settings


def compute_spectrum(signal):
    """計算頻譜，回傳 (頻率陣列, 強度陣列)"""
    window = np.hanning(len(signal))      # 加窗，減少頻譜外洩
    spectrum = np.fft.rfft(signal * window)
    magnitudes = np.abs(spectrum) / len(signal)
    freqs = np.fft.rfftfreq(len(signal), 1.0 / settings.SAMPLE_RATE)
    return freqs, magnitudes


def find_peak_frequency(signal, min_freq=100, max_freq=None):
    """找出指定範圍內最強的頻率（Hz）"""
    if max_freq is None:
        max_freq = settings.SAMPLE_RATE / 2
    freqs, magnitudes = compute_spectrum(signal)
    in_range = (freqs >= min_freq) & (freqs <= max_freq)
    index = np.argmax(magnitudes[in_range])
    return freqs[in_range][index]


def plot_spectrum(signal, filename, max_freq=None):
    """畫頻譜圖並存成圖片"""
    import matplotlib
    matplotlib.use("Agg")  # 不開視窗，直接存成圖片
    import matplotlib.pyplot as plt

    if max_freq is None:
        max_freq = settings.SAMPLE_RATE / 2
    freqs, magnitudes = compute_spectrum(signal)
    in_range = freqs <= max_freq
    plt.figure(figsize=(10, 4))
    plt.plot(freqs[in_range], magnitudes[in_range])
    plt.xlabel("Frequency (Hz)")
    plt.ylabel("Magnitude")
    plt.title("Spectrum")
    plt.grid(True)
    plt.savefig(filename)
    plt.close()
