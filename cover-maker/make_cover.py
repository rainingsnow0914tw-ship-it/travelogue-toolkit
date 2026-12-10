# -*- coding: utf-8 -*-
"""旅行記のカバー画像（note の見出し画像サイズ 1280x670）を作るツール。

全面に旅の写真 → 左側を暗くして文字を読みやすく → 右側に好きなキャラクター画像（透過PNG・任意）
→ 左上にラベル、大きな「つかみ」の一言、下に小さなサブタイトル。

  python make_cover.py --photo 写真.jpg --hook "広すぎて" --hook "叫んだ" --sub "私湯つきの部屋と果実酒" --label "旅行記 2日目" --out cover.png
  python make_cover.py --jobs jobs.json      （まとめて作る。README 参照）

一緒に _small.png（記事一覧で見える小ささ）も作ります。小さくても読めるかはこちらで確認してください。
"""
import argparse, json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageOps, ImageFont

W, H = 1280, 670
FONT_CANDIDATES = [
    "C:/Windows/Fonts/YuGothB.ttc", "C:/Windows/Fonts/meiryob.ttc", "C:/Windows/Fonts/msgothic.ttc",
    "/System/Library/Fonts/ヒラギノ角ゴシック W6.ttc", "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc",
]


def font_path(given):
    for p in ([given] if given else []) + FONT_CANDIDATES:
        if p and Path(p).exists():
            return p
    sys.exit("日本語フォントが見つかりません。--font でフォントファイル（.ttf/.ttc）を指定してください。")


def make(photo, hook, sub="", label="", out="cover.png", character=None, crop=(0.0, 0.0, 1.0, 1.0),
         font=None, label_color=(178, 62, 40)):
    fp = font_path(font)
    F = lambda s: ImageFont.truetype(fp, s)
    bg = ImageOps.fit(ImageOps.exif_transpose(Image.open(photo)).convert("RGB"), (W, H), Image.LANCZOS)
    bg = ImageEnhance.Color(bg).enhance(1.15)
    a = np.array(bg).astype(float)
    a *= (0.42 + 0.58 * np.clip((np.arange(W) - 420) / 500, 0, 1))[None, :, None]   # 左ほど暗く
    bg = Image.fromarray(a.astype("uint8"))
    if character:
        im = Image.open(character).convert("RGBA")   # 透過PNG：自分の alpha をそのまま使う
        im = im.crop(tuple(int(v * s) for v, s in zip(crop, (im.width, im.height) * 2)))
        im = im.resize((round(im.width * H / im.height), H), Image.LANCZOS)
        al = np.array(im.getchannel("A")).astype(float)
        al = np.clip((al - 150) / 90, 0, 1) * 255   # 周りの半透明のにじみを消す
        bg.paste(im.convert("RGB"), (W - im.width, 0), Image.fromarray(al.astype("uint8")))
    d = ImageDraw.Draw(bg)
    if label:
        f = F(40); tw = d.textlength(label, font=f)
        d.rounded_rectangle([64, 52, 112 + tw, 118], radius=16, fill=label_color)
        d.text((88, 60), label, font=f, fill="white")
    y = 200
    for s in hook:
        d.text((64, y), s, font=F(100), fill=(255, 250, 238), stroke_width=6, stroke_fill=(40, 20, 12)); y += 124
    if sub:
        d.text((68, y + 22), sub, font=F(38), fill=(255, 224, 160), stroke_width=3, stroke_fill=(40, 20, 12))
    out = Path(out); out.parent.mkdir(parents=True, exist_ok=True)
    bg.save(out, optimize=True)
    bg.resize((280, 147), Image.LANCZOS).save(out.with_name(out.stem + "_small.png"))
    print(out)
    if any(len(h) > 7 for h in hook):
        print("  ⚠ 1行7文字を超えると右のキャラクターに重なりやすいです")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--photo", help="背景にする写真")
    ap.add_argument("--hook", action="append", default=[], help="大きな一言（1行ずつ。2行なら2回書く。1行7文字くらいまで）")
    ap.add_argument("--sub", default="", help="小さなサブタイトル（18文字くらいまで）")
    ap.add_argument("--label", default="", help="左上のラベル（例：旅行記 2日目）")
    ap.add_argument("--character", help="任意：右側に置く透過PNG（自分で描いた／権利のある画像だけ）")
    ap.add_argument("--crop", default="0,0,1,1", help="キャラ画像の切り抜き（左,上,右,下 を 0〜1 で）。例 0.02,0,0.95,0.75")
    ap.add_argument("--font", help="日本語フォントファイル（.ttf/.ttc）。省略時は OS の標準フォントを探します")
    ap.add_argument("--out", default="cover.png")
    ap.add_argument("--jobs", help="まとめて作る JSON（README 参照）")
    a = ap.parse_args()
    if a.jobs:
        for j in json.loads(Path(a.jobs).read_text(encoding="utf-8")):
            make(j["photo"], j["hook"], j.get("sub", ""), j.get("label", ""), j.get("out", "cover.png"),
                 j.get("character"), tuple(j.get("crop", (0, 0, 1, 1))), a.font)
        return
    if not a.photo or not a.hook:
        ap.error("--photo と --hook が必要です（または --jobs）")
    make(a.photo, a.hook, a.sub, a.label, a.out, a.character, tuple(float(x) for x in a.crop.split(",")), a.font)


if __name__ == "__main__":
    main()
