# trip-photo-prep　旅行写真の下ごしらえ

スマホからPCにコピーした旅行の写真・動画フォルダを、旅行記を書く前に整理するツールです。

- **scan**：撮影日時・GPS・地名・スポット（同じ場所・同じ時間帯）を一覧表 `manifest.csv` に。連写はいちばんくっきりした1枚を代表に。
- **web**：公開用コピー（写真は長辺1600px・**位置情報などのEXIFを削除**／動画は720p・メタデータ削除＋サムネイル）。
- **sheets**：日ごとのコンタクトシート（1枚に最大30コマ）。どの写真を載せるか選ぶ用。
- **check**：公開用コピーにGPSが残っていないか、足りないファイルや壊れた動画がないか確認。

元の写真は読むだけで、書き換えも削除もしません。

## インストール

```
pip install Pillow imageio-ffmpeg reverse_geocoder
```

`imageio-ffmpeg` は動画を扱うときだけ（PATH に ffmpeg があれば不要）。`reverse_geocoder` は地名を引きたいときだけ（なくても動きます）。

## 使い方

```
python trip_photo_prep.py all --src ~/Pictures/hakone2025 --out ~/travel/hakone
```

できるもの：`out/manifest.csv`、`out/web/YYYY-MM-DD/…`、`out/sheets/YYYY-MM-DD-1.jpg`

自分で地名を決めたいときは `--places places.json`（`places.example.json` 参照。`[名前, 緯度, 経度, 半径km]`）。

## 注意

- `manifest.csv` とコンタクトシートには**位置情報や写真が入っています。公開しないでください**。公開してよいのは `web/` の中だけです。
- 位置情報は消えても、写真そのもの（看板・窓からの景色・人の顔）から場所や人が分かることはあります。最後は自分の目で。
- 有料APIは使いません。

---
**中文摘要**：把旅行照片／影片資料夾整理成清單（時間、GPS、地名、景點、連拍挑最清楚的一張），做出去掉 GPS 的網頁版照片與 720p 影片，再做每天的縮圖總覽方便挑圖。原檔只讀不改。manifest 和總覽含位置資訊，不要公開。
