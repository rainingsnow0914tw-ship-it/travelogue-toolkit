# -*- coding: utf-8 -*-
"""画像フォルダ → 1ファイルで完結するアルバム HTML を作るツール。

画像は小さな WebP にして HTML の中に埋め込むので、できた .html を1つ送るだけで誰でも見られます
（キャラクターの衣装一覧、旅のベストショット集、挿絵の見比べなどに）。

  python make_album.py --src 画像フォルダ --out album.html --title "旅のアルバム"
  python make_album.py --src 画像フォルダ --captions captions.json --width 300

captions.json（任意）：{"ファイル名.png": "説明", ...}。書いた順に並べ、書いていない画像は後ろにファイル名順。
"""
import argparse, base64, html, io, json, sys
from pathlib import Path
from PIL import Image, ImageOps

EXT = {".png", ".jpg", ".jpeg", ".webp"}
PAGE = """<!doctype html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<style>
:root{{--bg:#f5f2f8;--card:#fff;--ink:#2e2838;--mute:#6f6680;--line:#ddd5e8}}
@media (prefers-color-scheme:dark){{:root{{--bg:#1d1a24;--card:#2a2533;--ink:#efeaf6;--mute:#a99fbb;--line:#3b3448}}}}
body{{margin:0;background:var(--bg);color:var(--ink);font-family:system-ui,"Hiragino Sans","Yu Gothic",sans-serif;padding:24px 16px 48px}}
.wrap{{max-width:1180px;margin:0 auto}}
h1{{font-size:1.8rem;margin:0 0 4px}} p.n{{color:var(--mute);margin:0 0 20px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax({minw}px,1fr));gap:14px}}
figure{{margin:0;background:var(--card);border:1px solid var(--line);border-radius:14px;overflow:hidden}}
img{{width:100%;display:block;background:repeating-conic-gradient(#0000 0 25%,#8881 0 50%) 0 0/16px 16px}}
figcaption{{padding:8px 10px;font-size:.9rem;line-height:1.5}} code{{display:block;color:var(--mute);font-size:.75rem;word-break:break-all}}
</style></head><body><div class="wrap"><h1>{title}</h1><p class="n">{n} 枚</p><div class="grid">{cards}</div></div></body></html>
"""


def b64(p, w):
    im = ImageOps.exif_transpose(Image.open(p)).convert("RGBA")   # 再エンコードするので EXIF（位置情報）は残りません
    im = im.resize((w, max(1, round(im.height * w / im.width))), Image.LANCZOS)
    b = io.BytesIO(); im.save(b, "WEBP", quality=78)
    return base64.b64encode(b.getvalue()).decode()


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=Path("album.html"))
    ap.add_argument("--title", default="アルバム")
    ap.add_argument("--captions", help="任意：{ファイル名: 説明} の JSON")
    ap.add_argument("--width", type=int, default=300, help="埋め込む画像の幅 px（初期値 300。大きいほど HTML が重くなる）")
    a = ap.parse_args()
    caps = json.loads(Path(a.captions).read_text(encoding="utf-8")) if a.captions else {}
    files = {p.name: p for p in sorted(a.src.iterdir()) if p.suffix.lower() in EXT}
    order = [n for n in caps if n in files] + [n for n in files if n not in caps]
    cards = []
    for n in order:
        cap = html.escape(caps.get(n, ""))
        cards.append(f'<figure><img src="data:image/webp;base64,{b64(files[n], a.width)}" alt="{cap or html.escape(n)}" loading="lazy">'
                     f'<figcaption>{f"<b>{cap}</b>" if cap else ""}<code>{html.escape(n)}</code></figcaption></figure>')
    page = PAGE.format(title=html.escape(a.title), n=len(cards), cards="".join(cards), minw=max(140, a.width - 80))
    a.out.write_text(page, encoding="utf-8")
    print(a.out, len(cards), "枚", round(len(page) / 1e6, 2), "MB")


if __name__ == "__main__":
    main()
