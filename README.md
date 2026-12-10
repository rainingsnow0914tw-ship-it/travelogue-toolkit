# 旅行記づくりの小さな道具箱（Python 版）

note で連載している新潟の旅行記を作るときに、実際に使った道具（10本）を、だれでも使える形に整えたものです。
「旅の写真とおしゃべりから、一日一本の旅行記を書く」ための下ごしらえ・挿絵・カバー・公開前チェックがそろっています。

Python を使わない方へ：各記事の最後に、ChatGPT／Claude／Gemini にコピペするだけで使える「プロンプト版」を、連載の記事の最後に順次置いていきます。こちらはその上級者向けです。

## 道具の一覧

| フォルダ | なにをする | 有料API |
|---|---|---|
| [trip-photo-prep](trip-photo-prep/) | 旅の写真・動画を一覧表に／**位置情報を消した**公開用コピー／写真選び用のコンタクトシート | なし |
| [travelogue-layout](travelogue-layout/) | 日記（1日1ファイル）＋選んだ写真 → 1本の旅行記 Markdown。掲載済みの写真の重複も防ぐ | なし |
| [face-scan](face-scan/) | 公開前に「はっきりした顔」が写っている写真を数える（自分のPCの中だけ・Ollama） | なし（0円） |
| [video-notes](video-notes/) | 旅先で撮った動画のひとりごとを、時刻つきで文字起こし（自分のPCの中だけ） | なし（0円） |
| [timeline-summary](timeline-summary/) | Google マップのタイムライン書き出し → 1日ごとの行動メモ | なし |
| [quote-check](quote-check/) | 記事の「」のセリフが、本当に材料の中にあるか確かめる（AIの作り話チェック） | なし |
| [cover-maker](cover-maker/) | note の見出し画像サイズのカバー（写真＋つかみの一言＋キャラクター） | なし |
| [watercolor-illustration](watercolor-illustration/) | 写真がない／載せられない場面を水彩の挿絵に | **あり（OpenAI）** |
| [x-post-check](x-post-check/) | X に出す前の文字数・NGワード・住んでいる街の書き漏れチェック、画像4枚選び | なし |
| [photo-album](photo-album/) | 画像フォルダ → 1ファイルで見られるアルバム HTML | なし |

## おすすめの流れ

```
材料を集める：trip-photo-prep all ・ video-notes ・ timeline-summary ・（AIとのチャットの書き出し）
        ↓
（AIと一緒に、または自分で、一日一本書く）  →  quote-check（「」は本当に言った？）
        ↓
face-scan（顔チェック）  →  travelogue-layout build（写真を差し込む）
        ↓
watercolor-illustration（足りない場面）  ・  cover-maker  ・  x-post-check
```

## 必要なもの

- Python 3.9 以上
- `pip install -r requirements.txt`（ツールごとに必要なものは各 README に書いてあります）

## 大切なこと

- **元の写真は読むだけ**で、書き換えも削除もしません。
- `manifest.csv`・コンタクトシートには位置情報や写真そのものが入っています。**公開しないでください**。
  このリポジトリの `.gitignore` は、写真・CSV・出力フォルダをうっかりコミットしないようにしてあります。
- 位置情報を消しても、写真に写った看板・景色・人の顔から場所や人が分かることがあります。最後は自分の目で確認を。
- 有料APIを呼ぶのは `watercolor-illustration` だけです。`--yes` を付けない限りお金はかかりません。APIキーは環境変数 `OPENAI_API_KEY` で渡してください（ファイルに書かない）。

---

**中文摘要**：新潟遊記背後實際用過的工具，整理成任何人都能用的公開版：照片整理與去 GPS、影片碎碎念轉文字、Google 時間軸轉每日行程、核對「」原話、日記＋照片排版成遊記、本機數人臉、做封面、OpenAI 水彩插圖（唯一付費，要加 `--yes` 才會花錢）、X 發文前檢查、單檔相簿。不會 Python 的讀者請用每篇文章最後的提示詞版。
