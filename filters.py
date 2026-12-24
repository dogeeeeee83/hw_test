from scipy.signal import butter, sosfilt

from receiver import settings


def bandpass(signal, low=None, high=None, order=4):
    """帶通濾波：只保留 low 到 high 之間的頻率"""
    if low is None:
        low = settings.BAND_LOW
    if high is None:
        high = settings.BAND_HIGH
    nyquist = settings.SAMPLE_RATE / 2
    sos = butter(order, [low / nyquist, high / nyquist],
                 btype="band", output="sos")
    return sosfilt(sos, signal)
