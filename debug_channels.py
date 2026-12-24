"""檢查麥克風六個聲道，哪一個收得到聲音。
使用方式：先用手機或電腦播放連續的 2000 Hz 音，再執行這支程式。"""

import numpy as np
import sounddevice as sd

from receiver import settings
from receiver.fft_analysis import find_peak_frequency

input("請先開始播放連續的 2000 Hz 音，再按 Enter ...")
frames = 5 * settings.SAMPLE_RATE
data = sd.rec(frames,
              samplerate=settings.SAMPLE_RATE,
              channels=settings.CHANNELS,
              dtype="float32",
              device=settings.INPUT_DEVICE)
sd.wait()

for ch in range(settings.CHANNELS):
    signal = data[:, ch]
    rms = np.sqrt(np.mean(signal ** 2))
    peak = find_peak_frequency(signal, min_freq=300)
    print("聲道", ch,
          " 最大振幅", round(float(np.max(np.abs(signal))), 4),
          " RMS", round(float(rms), 4),
          " 主要頻率", round(float(peak)), "Hz")
