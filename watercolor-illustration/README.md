# watercolor-illustration　写真が足りない場面を水彩の挿絵に

「この場面、写真を撮り忘れた」「顔が写っていて載せられない」「本当の地図は家がバレるから載せたくない」
――そんなところを、OpenAI の画像生成APIで**水彩スケッチ風の挿絵**にします。

- 人の顔は描かない（後ろ姿・遠くの小さな人影・手だけ）、文字や看板の字は描かない、という指示を自動で付けます。
- `--ref` で参考画像を渡すと、同じキャラクターの見た目で描けます（自分に権利のある画像だけ）。
- **insert**：描けた絵を記事 Markdown の指定した行の後ろに差し込みます（再実行しても二重になりません）。

## ⚠ 費用について（有料APIです）

- **1枚ごとに料金がかかります**（medium 画質で数円〜十数円程度の目安。最新の料金は OpenAI の料金ページで確認してください）。`quality high` は数倍高く、時間もかかります。
- `--yes` を付けない限り、**予定枚数と概算費用を表示するだけで何も送りません**。
- 使いすぎ防止で、1回に描くのは最大20枚（`--max` で変更）。
- 描けた画像の記録は `illust/log.csv` に残ります。

## インストール

追加ライブラリは不要です（Python 3.9 以降の標準ライブラリだけ）。

APIキーは**環境変数**で渡します（ファイルに書かないでください）：

```
# Windows (PowerShell)
$env:OPENAI_API_KEY = "<自分のAPIキー>"
# Mac / Linux
export OPENAI_API_KEY="<自分のAPIキー>"
```

## 使い方

```
python illustrate.py draw --prompts prompts.json --outdir illust          # まず予定と費用を確認
python illustrate.py draw --prompts prompts.json --outdir illust --yes    # 本当に描く
python illustrate.py insert --prompts prompts.json --outdir illust --article day1.md
```

prompts.json は `prompts.example.json` 参照（`id`・`prompt`・差し込み先の `after`）。
架空のルート地図（本物の地図の代わり）の例も入っています。

---
**中文摘要**：用 OpenAI 生圖 API 把沒照片、或照片不能放的場景畫成水彩插圖（自動加「不畫臉、不畫字」），可帶參考圖保持角色一致，畫好可插回文章。**付費 API**：不加 `--yes` 只顯示張數與估價、不會送出；一次上限 20 張；金鑰只從環境變數 `OPENAI_API_KEY` 讀。
