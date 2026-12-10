# -*- coding: utf-8 -*-
"""X（旧Twitter）に旅行記の英語版・長文ポストを出す前のチェック＆画像選びツール。

  python x_post_check.py check  --dir posts --config check_config.json
      posts/*.txt を1本ずつチェック：文字数（X の重み付きカウント）、NGワード、
      住所が分かる地名が「空港・飛行機」以外の文脈で出ていないか、連続空行、リンク数。
  python x_post_check.py images --article 記事.md --outdir x_images
      記事 Markdown に載っている画像から最大4枚を、写真を優先して前後まんべんなく選んでコピー。

AI に英訳してもらった文章は、プライバシーの書き漏れ（家族の呼び方・住んでいる街など）が混ざりやすいので、
出す前に機械で一度ふるいにかけるためのものです。
"""
import argparse, json, re, shutil, sys
from pathlib import Path

DEFAULT = {
    "limit": 25000,            # 長文ポスト（有料プラン）。無料アカウントは 280
    "banned": [r"#", r"\*\*", r"^---"],   # Markdown の消し忘れ
    "home_words": [],          # 例: ["Sapporo", "札幌"] 自分の住んでいる街など
    "home_allowed_context": r"(airport|flight|airlines|took off|landing|arriv|空港|便|飛行機|出発|到着)",
    "links": 1                 # 1本あたりのリンク数（null でチェックしない）
}


def weighted(t):
    """X の数え方の近似：URL は 23、CJK・全角・絵文字は 2、それ以外は 1。"""
    t = re.sub(r"https?://\S+", "x" * 23, t)
    return sum(2 if ord(ch) > 0x1FFF and not (0x2000 <= ord(ch) <= 0x206F) else 1 for ch in t)


def check(a):
    conf = dict(DEFAULT)
    if a.config:
        conf.update(json.loads(Path(a.config).read_text(encoding="utf-8")))
    allow = re.compile(conf["home_allowed_context"], re.I)
    home = [re.compile(re.escape(w), re.I) for w in conf["home_words"]]
    files = sorted(Path(a.dir).glob(a.glob))
    if not files:
        sys.exit(f"{a.dir} に {a.glob} がありません")
    bad = 0
    for p in files:
        t = p.read_text(encoding="utf-8")
        w = weighted(t)
        probs = []
        if w > conf["limit"]:
            probs.append(f"FAIL 長すぎ {w} > {conf['limit']}")
        for i, line in enumerate(t.splitlines(), 1):
            for h in home:
                for m in h.finditer(line):
                    ctx = line[max(0, m.start() - 60): m.end() + 60]
                    if not allow.search(ctx):
                        probs.append(f"FAIL L{i} 住んでいる場所が分かるかも：…{ctx}…")
            for b in conf["banned"]:
                if re.search(b, line, re.I):
                    probs.append(f"FAIL L{i} NG {b}: {line[:60]}")
        if "\n\n\n" in t:
            probs.append("FAIL 連続した空行")
        if conf.get("links") is not None and t.count("https://") != conf["links"]:
            probs.append(f"FAIL リンク数 {t.count('https://')}（想定 {conf['links']}）")
        bad += bool(probs)
        print(f"{'❌' if probs else '✅'} {p.name}  カウント {w}")
        for x in probs:
            print("   ", x)
    print(f"\n{bad} 本に問題あり" if bad else "\nすべてOK")
    return 1 if bad else 0


def spread(lst, n):
    if len(lst) <= n:
        return lst
    return [lst[round(i * (len(lst) - 1) / (n - 1))] for i in range(n)] if n > 1 else [lst[0]]


def images(a):
    art = Path(a.article)
    t = re.sub(r"<!--.*?-->", "", art.read_text(encoding="utf-8"), flags=re.S)
    srcs = re.findall(r'<img[^>]+src="([^"]+)"|!\[[^\]]*\]\(([^)\s]+)', t)
    paths = []
    for s in (x or y for x, y in srcs):
        if s.startswith(("http://", "https://", "data:")):
            continue
        p = art.parent / s
        (paths.append(p) if p.exists() else print("（見つからない）", s))
    illust = re.compile(a.illust_pattern)
    photos = [p for p in paths if not illust.search(p.as_posix())]
    others = [p for p in paths if illust.search(p.as_posix())]
    ph = spread(photos, min(3, a.k) if others else a.k)   # 写真優先（挿絵があれば写真3＋挿絵1）
    chosen = set(ph + spread(others, a.k - len(ph)))
    pick = [p for p in paths if p in chosen]
    d = Path(a.outdir)
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    for j, p in enumerate(pick, 1):
        shutil.copy2(p, d / f"{j}{p.suffix.lower()}")
        print(f"{j}: {p.name}")
    print(f"→ {d}（{len(pick)} 枚。位置情報が消えているか、写っている人は大丈夫か、最後は自分の目で）")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="ポスト本文をチェック")
    c.add_argument("--dir", default=".", help="ポスト本文（.txt）のフォルダ")
    c.add_argument("--glob", default="*.txt")
    c.add_argument("--config", help="NGワードなどの設定 JSON（README 参照）")
    i = sub.add_parser("images", help="記事から最大4枚の画像を選ぶ")
    i.add_argument("--article", required=True)
    i.add_argument("--outdir", default="x_images")
    i.add_argument("--k", type=int, default=4, help="枚数（X は最大4）")
    i.add_argument("--illust-pattern", default=r"illust|挿絵", help="挿絵と見なすパスの正規表現")
    a = ap.parse_args()
    return check(a) if a.cmd == "check" else images(a)


if __name__ == "__main__":
    sys.exit(main() or 0)
