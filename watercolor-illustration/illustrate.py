# -*- coding: utf-8 -*-
"""写真が足りない場面を、OpenAI の画像生成 API で「水彩スケッチ風の挿絵」にするツール。

  python illustrate.py draw   --prompts prompts.json --outdir illust            # 予定と概算費用を表示するだけ（お金はかからない）
  python illustrate.py draw   --prompts prompts.json --outdir illust --yes      # 本当に描く（有料）
  python illustrate.py draw   ... --ref me1.png --ref me2.png --yes              # 参考画像つき（同じキャラクターで描く）
  python illustrate.py insert --prompts prompts.json --outdir illust --article 記事.md   # 描けた絵を記事に差し込む

APIキーは環境変数 OPENAI_API_KEY から読みます（ファイルには書かないでください）。
すでに png がある id はスキップするので、途中で止まっても再実行で続きから描けます。
"""
import argparse, base64, csv, datetime, json, os, sys, urllib.error, urllib.request, uuid
from pathlib import Path

API = "https://api.openai.com/v1"
STYLE = (" Style: soft Japanese watercolor travel sketch, loose ink outlines, gentle color washes, "
         "visible paper texture, white paper margins, calm seasonal palette. "
         "Absolutely no text, letters, signs with writing, logos or numbers anywhere. "
         "No recognizable human faces: people only seen from behind, as tiny distant silhouettes, or just hands.")
PRICE_HINT = 0.05   # 1枚あたりの目安（USD）。実際の料金は OpenAI の料金ページで確認してください


def items(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def key():
    k = os.environ.get("OPENAI_API_KEY", "").strip()
    if not k:
        sys.exit("環境変数 OPENAI_API_KEY が設定されていません。")
    return k


def post(path, data, ctype, timeout=600):
    req = urllib.request.Request(API + path, data=data, method="POST",
                                 headers={"Authorization": "Bearer " + key(), "Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:300]}")


def generate(prompt, a):
    if not a.ref:   # 参考画像なし：/images/generations
        body = {"model": a.model, "prompt": prompt, "size": a.size, "quality": a.quality, "n": 1}
        return post("/images/generations", json.dumps(body).encode(), "application/json")
    # 参考画像あり：/images/edits（multipart）
    b = "----illust" + uuid.uuid4().hex
    parts = []
    for k, v in (("model", a.model), ("prompt", prompt), ("size", a.size), ("quality", a.quality), ("n", "1")):
        parts.append(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    for p in map(Path, a.ref):
        parts.append(f'--{b}\r\nContent-Disposition: form-data; name="image[]"; filename="{p.name}"\r\n'
                     f'Content-Type: image/png\r\n\r\n'.encode())
        parts += [p.read_bytes(), b"\r\n"]
    parts.append(f"--{b}--\r\n".encode())
    return post("/images/edits", b"".join(parts), "multipart/form-data; boundary=" + b)


def draw(a):
    out = Path(a.outdir); out.mkdir(parents=True, exist_ok=True)
    want = set(a.only or [])
    todo = [it for it in items(a.prompts) if (not want or it["id"] in want) and not (out / f"{it['id']}.png").exists()]
    print(f"描く予定：{len(todo)} 枚（概算 ${len(todo) * PRICE_HINT:.2f}、モデル {a.model}・{a.size}・{a.quality}）")
    if not todo:
        return
    if not a.yes:
        print("※ まだ何も送っていません。本当に描くときは --yes を付けてください（有料）。")
        return
    if len(todo) > a.max:
        sys.exit(f"一度に {a.max} 枚までにしています（--max で変更）。")
    for k, it in enumerate(todo, 1):
        try:
            r = generate(it["prompt"] + ("" if a.no_style else STYLE), a)
            (out / f"{it['id']}.png").write_bytes(base64.b64decode(r["data"][0]["b64_json"]))
            with open(out / "log.csv", "a", newline="", encoding="utf-8-sig") as fh:
                csv.writer(fh).writerow([datetime.datetime.now().isoformat(timespec="seconds"), it["id"], a.model,
                                         json.dumps(r.get("usage", {}))])
            print(k, it["id"], "OK", flush=True)
        except Exception as e:
            print(k, it["id"], "失敗", str(e)[:200], flush=True)


def insert(a):
    """prompts.json の "after"（記事のある1行と完全一致）の次の行に ![](illust/id.png) を差し込む。再実行しても二重にならない。"""
    art = Path(a.article)
    lines = art.read_text(encoding="utf-8").split("\n")
    rel = os.path.relpath(Path(a.outdir), art.parent).replace("\\", "/")
    n = 0
    for it in items(a.prompts):
        if not (Path(a.outdir) / f"{it['id']}.png").exists() or not it.get("after"):
            continue
        if any(f"{it['id']}.png" in ln for ln in lines):
            continue
        hit = [i for i, ln in enumerate(lines) if ln.strip() == it["after"].strip()]
        if len(hit) != 1:
            print("差し込み先が見つからない／複数ある:", it["id"], len(hit)); continue
        lines.insert(hit[0] + 1, f"\n![{it.get('alt', '挿絵')}]({rel}/{it['id']}.png)\n"); n += 1
    art.write_text("\n".join(lines), encoding="utf-8")
    print(art, "に", n, "枚差し込みました")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("draw", help="挿絵を描く（--yes なしは予定表示だけ）")
    d.add_argument("--prompts", required=True, help='[{"id": "day2_onsen", "prompt": "...", "after": "記事の1行"}] 形式の JSON')
    d.add_argument("--outdir", default="illust")
    d.add_argument("--only", nargs="*", help="この id だけ描く")
    d.add_argument("--ref", action="append", help="任意：参考画像（キャラクターの見た目をそろえたいとき。自分に権利のある画像だけ）")
    d.add_argument("--model", default="gpt-image-2", help="画像モデル名（初期値 gpt-image-2）")
    d.add_argument("--size", default="1536x1024", help="初期値 1536x1024（横長）")
    d.add_argument("--quality", default="medium", help="low / medium / high（high は高くて遅い）")
    d.add_argument("--no-style", action="store_true", help="水彩スタイルの指示を付けない")
    d.add_argument("--max", type=int, default=20, help="一度に描く上限（使いすぎ防止。初期値 20）")
    d.add_argument("--yes", action="store_true", help="本当に API を呼ぶ（有料）")
    i = sub.add_parser("insert", help="描けた絵を記事 Markdown に差し込む")
    i.add_argument("--prompts", required=True)
    i.add_argument("--outdir", default="illust")
    i.add_argument("--article", required=True)
    a = ap.parse_args()
    draw(a) if a.cmd == "draw" else insert(a)


if __name__ == "__main__":
    main()
