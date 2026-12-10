# -*- coding: utf-8 -*-
"""旅日記＋写真 → 1本の旅行記 Markdown を組み立てるツール。

  python layout.py build --picks picks.json --web 公開用写真フォルダ --diary 日記フォルダ --out travelogue.md
  python layout.py used  --article 既存の記事.md --web 公開用写真フォルダ --out used.json

build：
  日記フォルダの YYYY-MM-DD.md（1日1ファイル、なくてもOK）を「読むだけ」で、
  picks.json に書いた場所（段落の書き出し）の後ろに写真・動画を差し込みます。日記ファイルは一文字も変えません。
  公開用写真フォルダは trip-photo-prep の web/ （中に YYYY-MM-DD/ フォルダ）を想定。
used：
  すでに記事に載せた写真を「見た目の指紋（dHash）」で探して used.json に書きます。
  build に --skip used.json を付けると、同じ写真を二度載せません。
"""
import argparse, json, os, re, sys, urllib.parse
from pathlib import Path



def day_label(i):
    return f"{i + 1}日目"


def media(web, day, names, cap, out_dir, album=False):
    src = web / day
    rel = Path(os.path.relpath(src, out_dir)).as_posix()
    out = []
    for n in names:
        if not (src / n).exists():
            raise SystemExit(f"❌ 見つかりません: {src / n}")
        if n.lower().endswith(".mp4"):
            poster = Path(n).stem + "_poster.jpg"
            p = f' poster="{rel}/{poster}"' if (src / poster).exists() else ""
            out.append(f'<video controls preload="none" playsinline{p} src="{rel}/{n}" style="width:70%;max-width:100%"></video>')
        else:
            w = "32%" if album else ("48%" if len(names) > 1 else "70%")
            out.append(f'<img src="{rel}/{n}" width="{w}" loading="lazy" alt="{cap or "写真"}">')
    html = "<p>" + " ".join(out) + "</p>"
    if cap and not album:
        html += f"\n<p><small>📷 {cap}</small></p>"
    return html


def body_of(text):
    """日記本文：1行目の # 見出しはタイトルとして取り出し、## は #### に下げる（日付が ## のため）。"""
    lines = text.splitlines()
    title = ""
    if lines and lines[0].startswith("# "):
        title = lines[0][2:].strip(); lines = lines[1:]
    lines = [("##" + l) if l.startswith("## ") else l for l in lines]
    return title, "\n".join(lines).strip()


def build(a):
    pick = json.loads(Path(a.picks).read_text(encoding="utf-8"))
    web, out_path = Path(a.web), Path(a.out)
    out_dir = out_path.resolve().parent
    skip = json.loads(Path(a.skip).read_text(encoding="utf-8")) if a.skip else {}
    # まずファイル名を全部チェック（見間違いが多いので、いちばん近い本当のファイル名も出す）
    bad = []
    for day, d in pick["days"].items():
        have = sorted(p.name for p in (web / day).glob("*") if p.suffix in (".jpg", ".mp4") and "_poster" not in p.name)
        for n in [n for g in d.get("insert", []) + d.get("extra", []) for n in g["files"]] + d.get("album", []):
            if n not in have:
                near = sorted(have, key=lambda h: sum(x != y for x, y in zip(h, n)))[:3]
                bad.append(f"  {day} {n}　近いファイル名：{', '.join(near)}")
    if bad:
        raise SystemExit("❌ 公開用フォルダに無いファイル名があります（picks.json を直してください）：\n" + "\n".join(bad))
    out = [f"# {pick.get('title', '旅行記')}", ""]
    if pick.get("intro"):
        out += [f"> {pick['intro']}", ""]
    out += ["<p><small>📷 写真の位置情報は削除済みです。</small></p>", ""]
    missed, skipped = [], []
    for i, (day, d) in enumerate(pick["days"].items()):
        dup = set(skip.get(day, {}))
        for g in d.get("insert", []) + d.get("extra", []):
            skipped += [f"{day} {n}" for n in g["files"] if n in dup]
            g["files"] = [n for n in g["files"] if n not in dup]
        d["album"] = [n for n in d.get("album", []) if n not in dup]
        diary = Path(a.diary) / f"{day}.md" if a.diary else None
        title, body = body_of(diary.read_text(encoding="utf-8")) if diary and diary.exists() else ("", "")
        out += [f"## {day_label(i)}｜{day[5:].replace('-', '/')}" + (f"｜{d['route']}" if d.get("route") else ""), ""]
        if title:
            out += [f"### {title}", ""]
        paras = body.split("\n\n") if body else []
        extra = list(d.get("extra", []))
        for ins in d.get("insert", []):
            if not ins["files"]:
                continue
            hit = next((k for k, p in enumerate(paras) if ins["after"] in p), None)
            if hit is None:   # 見つからない段落の写真は捨てずに「日記に書かなかった写真」へ回す
                missed.append(f"{day}：{ins['after'][:20]}"); extra.insert(0, ins); continue
            paras[hit] += "\n\n" + media(web, day, ins["files"], ins.get("caption", ""), out_dir)
        for note in d.get("notes", []):
            line = f'<p><small>📝 {note["text"]}</small></p>'
            hit = next((k for k, p in enumerate(paras) if note.get("after") and note["after"] in p), None)
            if hit is None:
                paras.append(line)
            else:
                paras[hit] += "\n\n" + line
        if paras:
            out += ["\n\n".join(paras), ""]
        extra = [e for e in extra if e["files"]]
        if extra:
            if paras:
                out += ["#### 📷 日記に書かなかった写真", ""]
            out += [media(web, day, e["files"], e.get("caption", ""), out_dir) + "\n" for e in extra]
        if d["album"]:
            out += [f"<details><summary>🖼️ この日のミニアルバム（{len(d['album'])}）</summary>",
                    media(web, day, d["album"], "", out_dir, album=True), "</details>", ""]
    out_path.write_text("\n".join(out).rstrip() + "\n", encoding="utf-8")
    for m in skipped:
        print("↪ 掲載済みなのでスキップ：", m)
    for m in missed:
        print("⚠ 差し込み先の段落が見つからず、「日記に書かなかった写真」へ：", m)
    print(f"{'⚠' if missed else '✅'} {out_path}｜{len(pick['days'])} 日分")


def dh(p):
    from PIL import Image
    g = Image.open(p).convert("L").resize((9, 8)); px = list(g.get_flattened_data() if hasattr(g, "get_flattened_data") else g.getdata())
    return int("".join("1" if px[r * 9 + c] > px[r * 9 + c + 1] else "0" for r in range(8) for c in range(8)), 2)


def used(a):
    art = Path(a.article)
    text = art.read_text(encoding="utf-8")
    srcs = re.findall(r'<img[^>]+src="([^"]+)"', text) + re.findall(r'!\[[^\]]*\]\(([^)\s]+)', text)
    srcs = [urllib.parse.unquote(s) for s in srcs if not s.startswith(("http://", "https://", "data:"))]
    mine = {}
    for p in Path(a.web).glob("*/*.jpg"):
        if "_poster" not in p.name:
            mine[(p.parent.name, p.name)] = dh(p)
    if not mine:
        sys.exit("公開用写真フォルダに写真がありません: " + a.web)
    out = {}
    for s in srcs:
        p = (art.parent / s)
        if not p.exists():
            print("（記事の画像が見つからない）", s); continue
        h = dh(p)
        best = min(mine, key=lambda k: bin(mine[k] ^ h).count("1"))
        d = bin(mine[best] ^ h).count("1")
        if d <= a.threshold:
            out.setdefault(best[0], {})[best[1]] = s
            print(best[0], best[1], "←", Path(s).name, f"(差 {d})")
        else:
            print("（一致なし）", Path(s).name, f"いちばん近い差 {d}")
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("→", a.out)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="旅行記 Markdown を組み立てる")
    b.add_argument("--picks", required=True, help="写真の選び方を書いた JSON（README 参照）")
    b.add_argument("--web", required=True, help="公開用写真フォルダ（中に YYYY-MM-DD/）")
    b.add_argument("--diary", help="日記フォルダ（YYYY-MM-DD.md）。なければ写真だけで組む")
    b.add_argument("--skip", help="used で作った used.json（掲載済みの写真を除く）")
    b.add_argument("--out", default="travelogue.md")
    u = sub.add_parser("used", help="既存の記事に載っている写真を探す")
    u.add_argument("--article", required=True)
    u.add_argument("--web", required=True)
    u.add_argument("--threshold", type=int, default=10, help="指紋の差がこれ以下なら同じ写真とみなす（初期値 10）")
    u.add_argument("--out", default="used.json")
    a = ap.parse_args()
    build(a) if a.cmd == "build" else used(a)


if __name__ == "__main__":
    main()
