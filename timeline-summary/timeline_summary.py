# -*- coding: utf-8 -*-
"""Google マップの「タイムライン」書き出し（Timeline.json）→ 1日1ファイルの行動メモ（Markdown）。

スマホの Google マップ → 設定 → 位置情報とプライバシー → タイムラインをエクスポート で出てくる
JSON（semanticSegments 形式）を読み、「何時から何時までどこに滞在／何で何km移動」を日ごとに書き出します。
旅行記を書くときの「この日どこに行ったっけ」の記憶の補助用です。

  python timeline_summary.py --src Timeline.json --out timeline --from 2025-11-12 --to 2025-11-15 --tz 9

地名は座標の近くの町の名前（reverse_geocoder でオフライン検索）で、お店の名前ではありません。
"""
import argparse, json, re, sys
from datetime import datetime, timedelta, timezone, date
from pathlib import Path

MODE = {"IN_PASSENGER_VEHICLE": "🚗 車", "WALKING": "🚶 徒歩", "IN_TRAIN": "🚆 電車", "IN_SUBWAY": "🚇 地下鉄",
        "IN_BUS": "🚌 バス", "FLYING": "✈️ 飛行機", "CYCLING": "🚲 自転車", "IN_FERRY": "⛴️ 船", "RUNNING": "🏃 ランニング",
        "UNKNOWN_ACTIVITY_TYPE": "？ 移動"}


def ll(s):
    m = re.findall(r"-?\d+\.\d+", s or "")
    return (float(m[0]), float(m[1])) if len(m) >= 2 else None


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", required=True, help="タイムラインの書き出し JSON")
    ap.add_argument("--out", default="timeline", help="出力フォルダ（YYYY-MM-DD.md を作る）")
    ap.add_argument("--tz", type=float, default=9, help="旅行先の時差（UTC+何時間。日本は 9）")
    ap.add_argument("--from", dest="d0", help="この日から（YYYY-MM-DD）")
    ap.add_argument("--to", dest="d1", help="この日まで（YYYY-MM-DD）")
    ap.add_argument("--no-coords", action="store_true", help="座標を書かない（人に見せる可能性があるとき）")
    a = ap.parse_args()
    TZ = timezone(timedelta(hours=a.tz))
    d0 = date.fromisoformat(a.d0) if a.d0 else date.min
    d1 = date.fromisoformat(a.d1) if a.d1 else date.max
    segs = json.loads(Path(a.src).read_text(encoding="utf-8")).get("semanticSegments", [])
    if not segs:
        sys.exit("semanticSegments が見つかりません（スマホから書き出した新しい形式の Timeline.json か確認してください）")
    rows = []
    for g in segs:
        if "startTime" not in g:
            continue
        s, e = datetime.fromisoformat(g["startTime"]).astimezone(TZ), datetime.fromisoformat(g["endTime"]).astimezone(TZ)
        if not (d0 <= s.date() <= d1):
            continue
        if "visit" in g:
            c = g["visit"].get("topCandidate", {})
            rows.append((s, e, "stay", c.get("semanticType", ""), ll(c.get("placeLocation", {}).get("latLng"))))
        elif "activity" in g:
            x = g["activity"]; t = x.get("topCandidate", {}).get("type", "")
            rows.append((s, e, "move", f"{MODE.get(t, t or '移動')} {(x.get('distanceMeters') or 0) / 1000:.1f} km",
                         ll(x.get("end", {}).get("latLng"))))
    if not rows:
        sys.exit("指定した期間のデータがありません")
    pts = sorted({r[4] for r in rows if r[4]})
    names = {}
    try:
        import reverse_geocoder as rg
        names = {p: f'{g["name"]}（{g["admin1"]}）' for p, g in zip(pts, rg.search(pts, mode=1))}
    except ImportError:
        print("（reverse_geocoder が無いので地名なし： pip install reverse_geocoder）")
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    days = {}
    for r in sorted(rows):
        days.setdefault(r[0].date().isoformat(), []).append(r)
    for d, rs in days.items():
        lines = [f"# タイムライン {d}（UTC{a.tz:+g}）", "",
                 "> 地名は座標の近くの町で、店名ではありません。⚠ 位置情報なので公開しないでください。", ""]
        for s, e, k, txt, p in rs:
            mins = int((e - s).total_seconds() // 60)
            place = names.get(p, "") if p else ""
            coord = "" if a.no_coords or not p else f" `{p[0]:.5f},{p[1]:.5f}`"
            if k == "stay":
                tag = f"〔{txt}〕" if txt and txt != "UNKNOWN" else ""
                lines.append(f"- {s:%H:%M}–{e:%H:%M}（{mins}分）📍 滞在 {place} {tag}{coord}")
            else:
                lines.append(f"- {s:%H:%M}–{e:%H:%M}（{mins}分）{txt} → {place}{coord}")
        (out / f"{d}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"{d}: {len(rs)} 件 → {out / (d + '.md')}")


if __name__ == "__main__":
    main()
