# -*- coding: utf-8 -*-
"""旅行記の「」の中のセリフが、本当にどこかで言った言葉かを確かめるツール。

AI に旅行記を書いてもらうと、それらしいセリフを「作って」しまうことがあります。
このツールは、記事の「」の中身を1つずつ、材料（AIとのチャット記録の書き出し、メモ、文字起こしなど）の中から探し、
見つからないものを一覧にします。見つからない＝作られたセリフかもしれない、なので自分で確認・修正してください。

  python quote_check.py --article day1.md --sources materials
  python quote_check.py --article day1.md --sources chats --sources notes --fix fix.json --min 6

材料フォルダの中の .md / .txt / .csv / .json / .jsonl / .html をすべて探します（サブフォルダも）。
音声入力の誤変換は --fix の対応表（[["誤", "正"], ...]）で両側をそろえてから比べます。
"""
import argparse, json, re, sys
from pathlib import Path

EXT = {".md", ".txt", ".csv", ".json", ".jsonl", ".html", ".srt", ".vtt"}


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--article", required=True, help="確かめたい記事（Markdown／テキスト）")
    ap.add_argument("--sources", action="append", required=True, help="材料フォルダ（何回でも指定可）")
    ap.add_argument("--fix", help="任意：音声入力の誤変換の対応表 JSON（[[\"誤\", \"正\"], ...]）")
    ap.add_argument("--min", type=int, default=8, help="この文字数以上の「」だけ確かめる（初期値 8）")
    ap.add_argument("--key", type=int, default=14, help="先頭から何文字が一致すれば「見つかった」とするか（初期値 14）")
    ap.add_argument("--s2t", action="store_true", help="簡体字→繁体字にそろえる（中国語の材料向け。opencc が必要）")
    a = ap.parse_args()

    fix = json.loads(Path(a.fix).read_text(encoding="utf-8")) if a.fix else []
    cc = lambda s: s
    if a.s2t:
        try:
            from opencc import OpenCC
            cc = OpenCC("s2t").convert
        except ImportError:
            sys.exit("--s2t には opencc が必要です： pip install opencc-python-reimplemented")

    def norm(s):
        s = cc(s)
        for wrong, right in fix:
            s = s.replace(cc(wrong), right)
        return re.sub(r"[\s，。、！？,.!?…「」『』\"\\]", "", s)

    art = Path(a.article).resolve()
    quotes = re.findall(r"「([^」]{%d,120})」" % a.min, art.read_text(encoding="utf-8"))
    files = [f for d in a.sources for f in Path(d).rglob("*") if f.is_file() and f.suffix.lower() in EXT and f.resolve() != art]
    keys = {q: norm(q)[:a.key] for q in quotes}
    found = {q: None for q in quotes}
    for f in files:
        try:
            s = norm(f.read_text(encoding="utf-8", errors="ignore").replace("\\n", ""))
        except OSError:
            continue
        for q, k in keys.items():
            if found[q] is None and k and k in s:
                found[q] = f.name
    miss = [q for q, v in found.items() if v is None]
    print(f"「」 {len(quotes)} 個／材料 {len(files)} ファイル／見つからない {len(miss)} 個")
    for q in miss:
        print(" ❓", q[:60])
    if not miss:
        print("✅ すべて材料の中に見つかりました（短いセリフは確かめていません：--min で変更）")
    return 1 if miss else 0


if __name__ == "__main__":
    sys.exit(main())
