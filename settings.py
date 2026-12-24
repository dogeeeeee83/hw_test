"""接收端（成員 B）的設定。

發送端與接收端共用的 FSK 參數（頻率、符號時間、前導碼、同步字）在 common/config.py，
由成員 A 維護，這裡不要重複定義。
"""

# --- 麥克風 ---
SAMPLE_RATE = 16_000  # 接收端處理訊號用的取樣率。ReSpeaker 麥克風只支援 16000，
                      # 其他取樣率的 WAV（例如 A 的 48000）讀入時會自動轉成這個值
CHANNELS = 6          # 麥克風開啟的聲道數
MIC_CHANNEL = 0       # 實際取用第幾個聲道，用 receiver.debug_channels 檢查後再決定
INPUT_DEVICE = None   # None 代表使用預設麥克風

# --- 濾波 ---
BAND_LOW = 700        # 帶通濾波下限（Hz），要低於 ZERO_HZ（1200）
BAND_HIGH = 3_000     # 帶通濾波上限（Hz），要高於 ONE_HZ（2200）

# --- 找訊號與同步 ---
MIN_RMS = 0.005       # 「有聲音」的最低門檻
NOISE_FACTOR = 2      # 音量要超過背景雜訊的幾倍，才算「有聲音」
ONSET_WINDOW_MS = 10  # 偵測聲音開始的視窗長度
SEARCH_BEFORE_MS = 30 # 在聲音開始點之前多少 ms 開始找符號起點
SEARCH_AFTER_MS = 40  # 在聲音開始點之後多少 ms 為止
SEARCH_STEP_MS = 1    # 每次移動 1 ms 試試看
MIN_MATCH = 76        # 前導碼加同步字共 80 位元，至少要對 76 個才算找到
