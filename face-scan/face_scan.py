# -*- coding: utf-8 -*-
"""公開前チェック：旅行写真に「人」と「はっきり分かる顔」が何人写っているかを、自分のPCの中だけで数えるツール。

画像を外部に送りません（ローカルで動く Ollama ＋ 画像が読めるモデルを使います。費用 0 円）。
元の写真は読むだけです。

  python face_scan.py --src 写真フォルダ --out face_scan.csv

CSV の列：ファイル, 撮影日時, 人数, はっきりした顔, ひとこと説明
途中で止めても、もう一度実行すれば続きから（スキャン済みはスキップ）。
「はっきりした顔」が 1 以上の写真は、公開前にぼかす・トリミングする・使わない、を自分の目で決めてください。
AI の数え間違いはあります。0 と出ても最後は自分の目で確認を。
"""
import argparse, base64, csv, io, json, sys, urllib.request
from pathlib import Path
from PIL import Image, ExifTags

EXT = {".jpg", ".jpeg", ".png", ".webp"}
DT = {v: k for k, v in ExifTags.TAGS.items()}.get("DateTimeOriginal")
PROMPT = ('Look at this travel photo. Reply ONLY with JSON: {"people": <number of people visible>, '
          '"clear_faces": <number of human faces large and clear enough to recognize the person>, '
          '"caption": "<one short Japanese sentence describing the scene>"}')


def shot_time(im):
    try:
        ex = im.getexif()
        return ex.get_ifd(0x8769).get(DT) or ex.get(306) or ""
    except Exception:
        return ""


def ask(im, a):
    im = im.convert("RGB")
    im.thumbnail((768, 768))
    buf = io.BytesIO(); im.save(buf, "JPEG", quality=85)
    body = json.dumps({"model": a.model, "prompt": PROMPT, "images": [base64.b64encode(buf.getvalue()).decode()],
                       "stream": False, "format": "json", "options": {"temperature": 0}}).encode()
    req = urllib.request.Request(a.ollama.rstrip("/") + "/api/generate", body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(json.loads(r.read())["response"])


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", type=Path, required=True, help="写真フォルダ（サブフォルダも見ます）")
    ap.add_argument("--out", type=Path, default=Path("face_scan.csv"))
    ap.add_argument("--model", default="qwen2.5vl:7b", help="Ollama の画像対応モデル（初期値 qwen2.5vl:7b）")
    ap.add_argument("--ollama", default="http://127.0.0.1:11434", help="Ollama のアドレス（初期値はこのPC）")
    a = ap.parse_args()
    done = set()
    if a.out.exists():
        done = {row["file"] for row in csv.DictReader(open(a.out, encoding="utf-8-sig"))}
    files = sorted(f for f in a.src.rglob("*") if f.suffix.lower() in EXT)
    new = not a.out.exists()
    a.out.parent.mkdir(parents=True, exist_ok=True)
    flagged = 0
    with open(a.out, "a", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(["file", "taken", "people", "clear_faces", "caption"])
        for i, f in enumerate(files, 1):
            rel = str(f.relative_to(a.src))
            if rel in done:
                continue
            try:
                im = Image.open(f); t = shot_time(im); j = ask(im, a)
                w.writerow([rel, t, j.get("people", ""), j.get("clear_faces", ""), j.get("caption", "")])
                flagged += bool(j.get("clear_faces"))
            except Exception as e:
                w.writerow([rel, "", "", "", f"ERROR {e}"[:120]])
            fh.flush()
            if i % 50 == 0:
                print(i, "/", len(files), flush=True)
    print(f"完了 → {a.out}（今回、はっきりした顔ありと判定：{flagged} 枚）")


if __name__ == "__main__":
    main()
