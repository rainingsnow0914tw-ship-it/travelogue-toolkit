# -*- coding: utf-8 -*-
"""旅先で撮った動画の「ひとりごと」を文字にするツール（自分のPCの中だけ・無料）。

動画の音声を faster-whisper で文字起こしして、1文ごとに「撮った時刻」を付けた Markdown にします。
あわせて10秒ごとの画面をならべた一覧画像も作ります。旅行記を書くときに「あの時なんて言ってたっけ」を拾う用です。

  python video_notes.py --src 動画フォルダ --out notes
  python video_notes.py --src 動画フォルダ --out notes --lang ja --model small --prompt "新潟をドライブ中のひとりごと"

撮影時刻は、ファイル名（20251112_101500.mp4 の形）→ ファイルの更新日時 の順で決めます。
文字起こし済みの動画はスキップ（やり直すときは notes/<名前>.md を消す）。
無音のところで AI が「それっぽい文」をでっち上げることがあります。画面一覧と照らし合わせて、変なところは使わないでください。
"""
import argparse, re, shutil, subprocess, sys, wave
from datetime import datetime, timedelta
from pathlib import Path

VIDEO = {".mp4", ".mov", ".m4v"}


def ffmpeg():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        return "ffmpeg"


def load_model(name, cpu):
    from faster_whisper import WhisperModel
    if not cpu:
        try:
            return WhisperModel(name, device="cuda", compute_type="float16"), f"GPU {name}"
        except Exception as e:
            print("GPU が使えないので CPU で：", str(e)[:100])
    return WhisperModel(name, device="cpu", compute_type="int8"), f"CPU {name}"


def start_time(p):
    m = re.search(r"(20\d{6})[_-]?(\d{6})", p.name)
    return datetime.strptime(m[1] + m[2], "%Y%m%d%H%M%S") if m else datetime.fromtimestamp(p.stat().st_mtime)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", type=Path, required=True, help="動画フォルダ（サブフォルダも見ます。読むだけ）")
    ap.add_argument("--out", type=Path, default=Path("video_notes"))
    ap.add_argument("--lang", default="ja", help="話している言語（ja / zh / en …）")
    ap.add_argument("--model", default="medium", help="faster-whisper のモデル（small / medium / large-v3。大きいほど正確で重い）")
    ap.add_argument("--prompt", default="", help="任意：ヒント（地名・人の呼び名など）。認識が少し良くなります")
    ap.add_argument("--cpu", action="store_true", help="GPU を使わない")
    ap.add_argument("--no-frames", action="store_true", help="画面一覧を作らない")
    a = ap.parse_args()
    vids = sorted(p for p in a.src.rglob("*") if p.suffix.lower() in VIDEO)
    if not vids:
        sys.exit("動画が見つかりません: " + str(a.src))
    import numpy as np
    from PIL import Image, ImageDraw
    a.out.mkdir(parents=True, exist_ok=True)
    tmp = a.out / "_tmp"; tmp.mkdir(exist_ok=True)
    model, dev = load_model(a.model, a.cpu)
    print("モデル：", dev, flush=True)
    for v in vids:
        md = a.out / f"{v.stem}.md"
        if md.exists():
            print(v.name, "済み、スキップ"); continue
        start = start_time(v)
        wav = tmp / f"{v.stem}.wav"
        subprocess.run([ffmpeg(), "-y", "-v", "error", "-i", str(v), "-ac", "1", "-ar", "16000", str(wav)], check=True)
        with wave.open(str(wav)) as w:   # 自分で wav を読んで渡す（av のバージョン違いで読めないことがあるため）
            audio = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
        try:
            segs, _ = model.transcribe(audio, language=a.lang, vad_filter=True, initial_prompt=a.prompt or None)
            segs = list(segs)
        except Exception as e:   # GPU の実行時エラー（DLL不足など）→ CPU でやり直す
            print("失敗したので CPU で：", str(e)[:100])
            model, dev = load_model(a.model, True)
            segs, _ = model.transcribe(audio, language=a.lang, vad_filter=True, initial_prompt=a.prompt or None)
            segs = list(segs)
        wav.unlink(missing_ok=True)
        lines = [f"# {v.name}（{dev} の自動文字起こし。誤認識あり）", ""]
        lines += [f"[{start + timedelta(seconds=s.start):%H:%M:%S}] {s.text.strip()}" for s in segs]
        md.write_text("\n".join(lines) + "\n", encoding="utf-8")
        n = 0
        if not a.no_frames:
            fd = tmp / v.stem; fd.mkdir(exist_ok=True)
            subprocess.run([ffmpeg(), "-y", "-v", "error", "-i", str(v), "-vf", "fps=1/10,scale=480:-2",
                            str(fd / "f%03d.jpg")], check=False)   # 画面の切り出しに失敗しても文字起こしは残す
            frames = sorted(fd.glob("f*.jpg")); n = len(frames)
            if frames:
                ims = [Image.open(p) for p in frames]; W = 480; H = max(i.height for i in ims) + 30; C = 4
                sheet = Image.new("RGB", (W * C, H * ((len(ims) + C - 1) // C)), "white"); d = ImageDraw.Draw(sheet)
                for k, im in enumerate(ims):
                    x, y = k % C * W, k // C * H; sheet.paste(im, (x, y))
                    d.text((x + 4, y + im.height + 6), f"{start + timedelta(seconds=k * 10):%H:%M:%S}", fill="black")
                sheet.save(a.out / f"{v.stem}_frames.jpg", quality=70)
                for p in frames:
                    p.unlink()
        print(v.name, "文", len(segs), "画面", n, flush=True)
    shutil.rmtree(tmp, ignore_errors=True)
    print("完了 →", a.out)


if __name__ == "__main__":
    main()
