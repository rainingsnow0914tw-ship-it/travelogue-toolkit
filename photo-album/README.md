# photo-album　1ファイルのアルバム HTML

画像フォルダから、**1つの .html だけで見られるアルバム**を作ります。
画像は小さな WebP にして HTML に埋め込むので、ファイル1つ送れば誰でもブラウザで見られます。
（キャラクターの衣装一覧、旅のベストショット集、挿絵の見比べなどに）

- ダークモード対応・スマホ幅対応
- 再エンコードするので、写真の位置情報（EXIF）は HTML に入りません

## インストール

```
pip install Pillow
```

## 使い方

```
python make_album.py --src covers --out album.html --title "旅のアルバム"
python make_album.py --src outfits --captions captions.json --width 300
```

`captions.json`（任意）は `{"ファイル名": "説明"}`。書いた順に並び、書いていない画像は後ろに並びます。
`--width` を大きくすると画像はきれいになりますが、HTML が重くなります。

## 注意

- 有料APIは使いません。

---
**中文摘要**：把一個資料夾的圖做成單一 HTML 相簿（圖縮成 webp 內嵌、去 EXIF、支援深色模式與手機），一個檔就能傳給別人看。可用 captions.json 排順序加說明。
