# -*- coding: utf-8 -*-
"""旅行写真の下ごしらえツール（旅の写真・動画フォルダ → 一覧表・公開用コピー・コンタクトシート）。

元の写真は読むだけで、書き換えも削除もしません。

  python trip_photo_prep.py scan   --src 元フォルダ --out 出力フォルダ   EXIF・GPS・地名・スポット分け・連写まとめ → manifest.csv
  python trip_photo_prep.py web    --src 元フォルダ --out 出力フォルダ   写真は長辺1600px・EXIF/GPSなし、動画は720p mp4＋サムネイル
  python trip_photo_prep.py sheets --src 元フォルダ --out 出力フォルダ   日ごとのコンタクトシート（写真選び用）
  python trip_photo_prep.py check  --src 元フォルダ --out 出力フォルダ   公開用コピーにGPSが残っていないか等を確認
  python trip_photo_prep.py all    --src 元フォルダ --out 出力フォルダ   scan → web → sheets → check

どのステップも再実行OK（済んだファイルはスキップ）。
"""
import argparse, csv, datetime as dt, json, math, re, subprocess, sys
from pathlib import Path

PHOTO = {".jpg", ".jpeg", ".png", ".heic", ".webp"}
VIDEO = {".mp4", ".mov", ".m4v"}
FONT_CANDIDATES = [
    "C:/Windows/Fonts/YuGothM.ttc", "C:/Windows/Fonts/meiryo.ttc", "C:/Windows/Fonts/msgothic.ttc",
    "/System/Library/Fonts/ヒラギノ角ゴシック W3.ttc", "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
]


# ---------- 共通 ----------
def ffmpeg():
    """imageio-ffmpeg が入っていればそれを、なければ PATH 上の ffmpeg を使う。"""
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        return "ffmpeg"


def font(size, path=None):
    from PIL import ImageFont
    for p in ([path] if path else []) + FONT_CANDIDATES:
        if p and Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def km(a, b, c, d):
    r = math.pi / 180
    x = (d - b) * r * math.cos((a + c) / 2 * r); y = (c - a) * r
    return 6371 * math.hypot(x, y)


def dhash(gray):
    s = gray.resize((9, 8)); px = list(s.get_flattened_data() if hasattr(s, "get_flattened_data") else s.getdata())
    return "".join("1" if px[r * 9 + c] > px[r * 9 + c + 1] else "0" for r in range(8) for c in range(8))


def media_files(src):
    return sorted(p for p in src.rglob("*") if p.is_file() and p.suffix.lower() in PHOTO | VIDEO)


# ---------- 1. scan ----------
def exif_photo(p):
    from PIL import Image, ImageFilter, ImageStat
    from PIL.ExifTags import GPSTAGS
    im = Image.open(p)
    ex = im.getexif()
    lat = lon = None
    g = ex.get_ifd(0x8825)
    if g:
        g = {GPSTAGS.get(k, k): v for k, v in g.items()}
        try:
            f = lambda v, r: (lambda x: -x if r in "SW" else x)(sum(float(a) / 60 ** i for i, a in enumerate(v)))
            lat, lon = f(g["GPSLatitude"], g["GPSLatitudeRef"]), f(g["GPSLongitude"], g["GPSLongitudeRef"])
        except Exception:
            pass
    taken = ex.get_ifd(0x8769).get(36867) or ex.get(306) or ""
    w, h = im.size
    if ex.get(274) in (5, 6, 7, 8):
        w, h = h, w
    sm = im.convert("L"); sm.thumbnail((400, 400))
    sharp = ImageStat.Stat(sm.filter(ImageFilter.FIND_EDGES)).var[0]   # 大きいほどくっきり
    return dict(taken=taken, lat=lat, lon=lon, wh=f"{w}x{h}", sec="", sharp=round(sharp), dh=dhash(sm))


def exif_video(p):
    err = subprocess.run([ffmpeg(), "-hide_banner", "-i", str(p)], capture_output=True,
                         text=True, encoding="utf-8", errors="replace").stderr
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", err)
    loc = re.search(r"location\s*:\s*([+-][\d.]+)([+-][\d.]+)", err)
    ct = re.search(r"creation_time\s*:\s*(\S+)", err)
    wh = re.search(r"Video:.*?, (\d{3,5})x(\d{3,5})", err)
    rot = re.search(r"rotate\s*:\s*(-?\d+)|rotation of (-?[\d.]+)", err)
    w, h = (int(wh[1]), int(wh[2])) if wh else (0, 0)
    if rot and abs(int(float(rot[1] or rot[2]))) % 180 == 90:
        w, h = h, w
    return dict(taken=ct[1] if ct else "", lat=float(loc[1]) if loc else None, lon=float(loc[2]) if loc else None,
                wh=f"{w}x{h}", sec=round(int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3]), 1) if m else "",
                sharp="", dh="")


def when(p, taken):
    """撮影日時：EXIF → ファイル名（20251112_101500 形式）→ 更新日時 の順で決める。"""
    for fmt, s in (("%Y:%m:%d %H:%M:%S", str(taken)[:19]), ("%Y-%m-%dT%H:%M:%S", str(taken)[:19])):
        try:
            return dt.datetime.strptime(s, fmt)
        except ValueError:
            pass
    m = re.search(r"(20\d{6})[_-]?(\d{6})", p.name)
    if m:
        return dt.datetime.strptime(m[1] + m[2], "%Y%m%d%H%M%S")
    return dt.datetime.fromtimestamp(p.stat().st_mtime)


class Places:
    """places.json（任意）＝自分で決めたスポット名。なければ reverse_geocoder（任意）でオフライン逆引き。"""
    def __init__(self, path):
        self.spots, self.rename = [], {}
        if path and Path(path).exists():
            j = json.loads(Path(path).read_text(encoding="utf-8"))
            self.spots, self.rename = j.get("spots", []), j.get("rename", {})
        self.rg = None

    def __call__(self, lat, lon):
        if lat is None or (abs(lat) < 0.01 and abs(lon) < 0.01):   # (0,0) は GPS 不良
            return ""
        if self.spots:
            best = min(self.spots, key=lambda s: km(lat, lon, s[1], s[2]))
            if km(lat, lon, best[1], best[2]) <= best[3]:
                return best[0]
        if self.rg is None:
            try:
                import reverse_geocoder as rg
                self.rg = rg.RGeocoder(mode=1, verbose=False)   # Windows ではシングルプロセスの方が速い
            except ImportError:
                self.rg = False
        if not self.rg:
            return ""
        r = self.rg.query([(lat, lon)])[0]
        return self.rename.get(r["name"], r["name"])


def scan(a):
    place = Places(a.places)
    rows = []
    files = media_files(a.src)
    for i, p in enumerate(files, 1):
        vid = p.suffix.lower() in VIDEO
        try:
            info = exif_video(p) if vid else exif_photo(p)
        except Exception as e:
            print("⚠ 読めない:", p.name, str(e)[:80]); continue
        t = when(p, info["taken"])
        rows.append(dict(date=t.date().isoformat(), time=t.strftime("%H:%M:%S"), file=str(p.relative_to(a.src)),
                         type="video" if vid else "photo",
                         lat=round(info["lat"], 5) if info["lat"] is not None else "",
                         lon=round(info["lon"], 5) if info["lon"] is not None else "",
                         place=place(info["lat"], info["lon"]), wh=info["wh"], sec=info["sec"],
                         mb=round(p.stat().st_size / 1e6, 2), sharp=info["sharp"], dh=info["dh"]))
        if i % 100 == 0:
            print(i, "/", len(files), flush=True)
    if not rows:
        sys.exit("写真・動画が見つかりません: " + str(a.src))
    rows.sort(key=lambda r: (r["date"], r["time"]))
    # スポット：同じ日・60分以内・前のスポットから1km以内 → 同じスポット
    stop, prev = 0, None
    for r in rows:
        tm = dt.datetime.fromisoformat(f"{r['date']}T{r['time']}")
        if prev is None or r["date"] != prev[0] or (tm - prev[1]).total_seconds() > 3600 or (
                r["lat"] != "" and prev[2] != "" and km(r["lat"], r["lon"], prev[2], prev[3]) > 1):
            stop += 1
        r["spot"] = stop
        prev = (r["date"], tm, r["lat"] if r["lat"] != "" else (prev[2] if prev else ""),
                r["lon"] if r["lon"] != "" else (prev[3] if prev else ""))
    # 連写：同じスポット・10秒以内・見た目がほぼ同じ → 同じグループ、いちばんくっきりした1枚が代表
    grp = 0
    for i, r in enumerate(rows):
        q = rows[i - 1] if i else None
        if r["type"] == "photo" and q and q["type"] == "photo" and q["spot"] == r["spot"]:
            ta = dt.datetime.fromisoformat(f"{r['date']}T{r['time']}")
            tb = dt.datetime.fromisoformat(f"{q['date']}T{q['time']}")
            if (ta - tb).total_seconds() <= 10 and sum(x != y for x, y in zip(r["dh"], q["dh"])) <= 10:
                r["burst"] = q["burst"]; continue
        grp += 1; r["burst"] = grp
    best = {}
    for r in rows:
        if r["type"] == "photo" and (r["burst"] not in best or r["sharp"] > best[r["burst"]]["sharp"]):
            best[r["burst"]] = r
    for r in rows:
        r["pick"] = "yes" if r["type"] == "video" or best.get(r["burst"]) is r else ""
        r.pop("dh")
    a.out.mkdir(parents=True, exist_ok=True)
    out = a.out / "manifest.csv"
    with open(out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    ph = [r for r in rows if r["type"] == "photo"]
    print(f"manifest：写真 {len(ph)}・動画 {len(rows) - len(ph)}・スポット {stop}・連写まとめ後 {sum(1 for r in ph if r['pick'])} 枚；"
          f"GPSなし {sum(1 for r in rows if r['lat'] == '')} 件 → {out}")
    print("⚠ manifest.csv には位置情報が入っています。公開しないでください。")


def load(a):
    mf = a.out / "manifest.csv"
    if not mf.exists():
        sys.exit("先に scan を実行してください: " + str(mf))
    with open(mf, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def web_name(r):
    p = Path(r["file"])
    return p.stem + (".mp4" if r["type"] == "video" else ".jpg")


# ---------- 2. web ----------
def video_ok(p):
    if p.stat().st_size < 1024:
        return False
    err = subprocess.run([ffmpeg(), "-hide_banner", "-i", str(p)], capture_output=True,
                         text=True, encoding="utf-8", errors="replace").stderr
    return "Duration: " in err and "moov atom not found" not in err


def web(a):
    from PIL import Image, ImageOps
    n = v = 0
    for r in load(a):
        src = a.src / r["file"]
        d = a.out / "web" / r["date"]; d.mkdir(parents=True, exist_ok=True)
        dst = d / web_name(r)
        if r["type"] == "photo":
            if not dst.exists():
                im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
                im.thumbnail((a.size, a.size))
                im.save(dst, "JPEG", quality=82, optimize=True, progressive=True)   # exif を渡さない＝GPSなし
            n += 1
        else:
            poster = d / (dst.stem + "_poster.jpg"); part = d / (dst.stem + ".part.mp4")
            if dst.exists() and not video_ok(dst):   # 前回中断した壊れたファイルは作り直す
                dst.unlink(); poster.unlink(missing_ok=True)
            if not dst.exists():
                cut = ["-t", "60"] if float(r["sec"] or 0) > 75 else []
                subprocess.run([ffmpeg(), "-y", "-v", "error", "-i", str(src), *cut,
                                "-vf", "scale='if(gt(iw,ih),-2,720)':'if(gt(iw,ih),720,-2)'",
                                "-c:v", "libx264", "-preset", "medium", "-crf", "27", "-pix_fmt", "yuv420p",
                                "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart",
                                "-map_metadata", "-1", str(part)], check=True)   # メタデータ（位置情報）を消す
                part.replace(dst)
            if not poster.exists():
                subprocess.run([ffmpeg(), "-y", "-v", "error", "-ss", "1", "-i", str(dst), "-frames:v", "1",
                                "-q:v", "4", str(poster)], check=True)
            v += 1
    print(f"公開用コピー：写真 {n}・動画 {v} → {a.out / 'web'}")
    return gps_check(a)


def gps_check(a):
    from PIL import Image
    leak = [p.name for p in (a.out / "web").glob("*/*.jpg") if Image.open(p).getexif().get_ifd(0x8825)]
    print("GPSチェック：" + ("✅ 公開用コピーに位置情報なし" if not leak else f"❌ {len(leak)} 枚に位置情報が残っています：{leak[:5]}"))
    return not leak


# ---------- 3. sheets ----------
def sheets(a):
    from PIL import Image, ImageDraw
    f = font(22, a.font)
    out = a.out / "sheets"; out.mkdir(parents=True, exist_ok=True)
    by = {}
    for r in load(a):
        if r["pick"] == "yes":
            by.setdefault(r["date"], []).append(r)
    W, H, C, total = 300, 225, 5, 0   # 1マス 300x225、横5枚、1枚に最大30マス
    for day, rs in by.items():
        for k in range(0, len(rs), 30):
            part = rs[k:k + 30]
            sheet = Image.new("RGB", (C * W, math.ceil(len(part) / C) * (H + 30)), "white")
            dr = ImageDraw.Draw(sheet)
            for i, r in enumerate(part):
                name = web_name(r)
                src = a.out / "web" / day / (name if r["type"] == "photo" else Path(name).stem + "_poster.jpg")
                if not src.exists():
                    continue
                im = Image.open(src); im.thumbnail((W - 6, H - 6))
                x, y = i % C * W, i // C * (H + 30)
                sheet.paste(im, (x + (W - im.width) // 2, y + (H - im.height) // 2))
                tag = ("[動画] " if r["type"] == "video" else "") + f"{r['time'][:5]} {Path(name).stem[-6:]} {r['place'][:6]}"
                dr.text((x + 4, y + H + 2), tag, fill="black", font=f)
            sheet.save(out / f"{day}-{k // 30 + 1}.jpg", quality=80)
            total += 1
    print(f"コンタクトシート：{total} 枚 → {out}（写真選び用。公開しないでください）")


# ---------- 4. check ----------
def check(a):
    rows = load(a)
    ok = True
    if not (a.out / "web").exists():
        print("⚠ まだ公開用コピーがありません（web を実行）"); return False
    ok &= gps_check(a)
    miss = [r["file"] for r in rows if not (a.out / "web" / r["date"] / web_name(r)).exists()]
    print(f"{'✅' if not miss else '❌'} 公開用コピーが足りないファイル {len(miss)} 件" + (f"：{miss[:5]}" if miss else ""))
    bad = [r["file"] for r in rows if r["type"] == "video" and (a.out / "web" / r["date"] / web_name(r)).exists()
           and not video_ok(a.out / "web" / r["date"] / web_name(r))]
    print(f"{'✅' if not bad else '❌'} 壊れた動画 {len(bad)} 本")
    return ok and not miss and not bad


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=["scan", "web", "sheets", "check", "all"])
    ap.add_argument("--src", type=Path, required=True, help="旅行の写真・動画が入ったフォルダ（サブフォルダもOK・読むだけ）")
    ap.add_argument("--out", type=Path, required=True, help="出力フォルダ")
    ap.add_argument("--places", help="任意：自分で決めたスポット名の JSON（README 参照）")
    ap.add_argument("--size", type=int, default=1600, help="公開用写真の長辺 px（初期値 1600）")
    ap.add_argument("--font", help="任意：コンタクトシートの日本語フォント（.ttf/.ttc）")
    a = ap.parse_args()
    ok = True
    if a.step in ("scan", "all"): scan(a)
    if a.step in ("web", "all"): ok = web(a) and ok
    if a.step in ("sheets", "all"): sheets(a)
    if a.step in ("check", "all"): ok = check(a) and ok
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
