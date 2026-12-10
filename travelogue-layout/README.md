# travelogue-layout　日記＋写真 → 旅行記

1日1ファイルの日記（Markdown）と、選んだ写真のリスト（JSON）から、1本の旅行記 Markdown を組み立てます。
写真は「日記のこの段落の後ろ」に差し込みます。**日記ファイルは一文字も書き換えません**。

- **build**：旅行記を組み立てる。差し込み先の段落が見つからない写真は捨てずに「日記に書かなかった写真」に回して、画面に表示します。ファイル名の打ち間違いは、いちばん近い本当のファイル名を教えてくれます。
- **used**：すでに公開した記事に載っている写真を「見た目の指紋（dHash）」で探します。`build --skip used.json` で同じ写真を二度載せません。

## インストール

```
pip install Pillow
```

## 使い方

フォルダの例：

```
diary/2025-11-12.md        ← 1日1ファイル（なくてもOK。写真だけの日になります）
web/2025-11-12/*.jpg       ← trip-photo-prep の web/ をそのまま使えます
picks.json                 ← picks.example.json を参考に
```

```
python layout.py build --picks picks.json --web web --diary diary --out travelogue.md
```

picks.json の中身：`insert`（段落に差し込む。`after` は段落の書き出しの一部）、`extra`（日記に書かなかった写真）、`album`（その日のミニアルバム）、`notes`（小さな注釈）。

## 注意

- 画像のパスは出力 Markdown からの相対パスになります。
- 有料APIは使いません。

---
**中文摘要**：讀每天一篇的日記 md（只讀不改）＋選圖 JSON，把照片插到指定段落後面，組成一篇遊記 md；找不到段落的照片不會丟，改放「日記沒寫到的」。`used` 用畫面指紋找出已經發過的照片，避免重複放。
