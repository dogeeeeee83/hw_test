"""接收端指令入口。
wav：解碼一個 WAV 檔。listen：用麥克風錄音後解碼。"""

import argparse
import sys
from pathlib import Path

from common.crypto import KEY_SIZE, decrypt_text
from receiver import audio_capture, filters
from receiver.demodulator import ReceiveError, extract_frame


def decode_signal(signal, key):
    """錄到的訊號 → 濾波 → 取出資料框 → 驗證並解密，回傳文字"""
    filtered = filters.bandpass(signal)
    frame = extract_frame(filtered)
    return decrypt_text(frame, key)


def _read_key(args):
    if args.key_hex is not None:
        return bytes.fromhex(args.key_hex)
    with args.key.open("rb") as key_file:
        # 多讀一個位元組，才分辨得出檔案太長
        return key_file.read(KEY_SIZE + 1)


def _make_parser():
    parser = argparse.ArgumentParser(description="SecretSound acoustic receiver")
    commands = parser.add_subparsers(dest="command", required=True)

    wav = commands.add_parser("wav", help="decode a WAV file")
    wav.add_argument("--file", required=True, type=Path, help="WAV file to decode")

    listen = commands.add_parser("listen", help="record from the microphone and decode")
    listen.add_argument("--seconds", type=float, default=15, help="recording length")
    listen.add_argument("--save", type=Path, help="also save the raw recording here")

    for sub in (wav, listen):
        sub.add_argument("--key", type=Path, help="pre-shared key file")
        sub.add_argument("--key-hex", help="key as 64 hex characters (for testing)")
    return parser


def main():
    args = _make_parser().parse_args()
    try:
        if args.key is None and args.key_hex is None:
            print("請用 --key 指定金鑰檔，或用 --key-hex 直接給金鑰", file=sys.stderr)
            return 1
        key = _read_key(args)

        if args.command == "wav":
            signal = audio_capture.load_wav(args.file)
        else:
            print("開始錄音", args.seconds, "秒，請現在播放...", flush=True)
            signal = audio_capture.record(args.seconds)
            if args.save is not None:
                audio_capture.save_wav(args.save, signal)
                print("原始錄音已存到", args.save)

        text = decode_signal(signal, key)
        print("解密成功：", text)
    except (OSError, ValueError) as exc:
        # ReceiveError、ProtocolError、AuthenticationError 都是 ValueError
        print("失敗：", exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
