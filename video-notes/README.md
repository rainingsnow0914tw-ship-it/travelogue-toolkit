# video-notes　旅先動画のひとりごとを文字に

旅先で「撮りながらしゃべった」動画を、**自分のPCの中だけで**文字起こしします（faster-whisper、無料）。
1文ごとに撮った時刻が付くので、旅行記を書くときに「あのとき何て言ってたっけ」をそのまま拾えます。
10秒ごとの画面をならべた一覧画像（`_frames.jpg`）も作ります。

## インストール

```
pip install faster-whisper imageio-ffmpeg numpy Pillow
```

初回はモデルのダウンロードがあります（medium で約1.5GB）。GPU（NVIDIA）があれば自動で使い、なければ CPU で動きます。
PATH に ffmpeg があれば imageio-ffmpeg は不要です。

## 使い方

```
python video_notes.py --src videos --out video_notes
python video_notes.py --src videos --out video_notes --lang ja --model small --prompt "新潟をドライブしながらのひとりごと"
```

- 撮影時刻はファイル名（`20251112_101500.mp4` の形）から。なければファイルの更新日時。
- 済んだ動画はスキップ。やり直すときは `video_notes/<名前>.md` を消す。
- `--prompt` に地名や人の呼び名を書くと、少し認識が良くなります。

## 注意

- 無音や雑音のところで、AI が**それらしい文をでっち上げる**ことがあります。画面一覧と見比べて、変なところは使わないでください。
- 動画に他の人の声が入っていたら、その人の言葉を公開してよいかは別に考えてください。
- 有料APIは使いません。音声はどこにも送りません。

---
**中文摘要**：本機用 faster-whisper（免費、不上傳）把旅行影片裡的碎碎念轉成逐字稿，每句標拍攝時刻，另做每 10 秒一格的畫面總覽。靜音段會被 AI 亂掰，要對照畫面看。可搭 quote-check 當「原話」材料。
