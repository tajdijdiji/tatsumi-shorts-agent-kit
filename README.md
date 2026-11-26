# faceless-shorts-agent

顔出しなしのショート動画（縦長 1080x1920）を、Claude Code へのひとことの指示で
**ネタ → 台本 → 声 → 画像 → 字幕 → 縦動画** まで通しで作るための、エージェント構築キットです。
特典①「【顔出し不要】ショート動画作成を完全自動化するAI動画作成エージェント構築キット」の付属品です。

- エージェント：`.claude/skills/shorts-agent/SKILL.md`（Claude Code が読む手順書。8工程）
- 声：macOS 標準の読み上げ（say）。料金はかかりません
- 映像：用意した画像、または仮の背景（グラデーション）にゆっくり寄る動き
- 字幕：読み上げる文をそのまま焼き付け。1場面目の上に見出し
- 点検：台本は書いた直後に、動画は完成後に長さを測って自動で点検
- **投稿・予約投稿・アップロードはしません**

## 中身

```
.claude/skills/shorts-agent/SKILL.md  エージェントの手順書（ネタ〜投稿用の文案まで）
prompts/01_theme_ideas.md             ネタ出し（テーマ → 企画20個）
prompts/02_script.md                  台本（企画 → 読み上げ台本 JSON）
prompts/03_image_prompts.md           背景画像の指示文
prompts/04_title_caption.md           タイトル・説明文・ハッシュタグ
templates/script.example.json         台本ファイルの見本
scripts/check_script.py               台本の点検（長さの目安・言い過ぎ・画像の有無）
scripts/make_bg.py                    画像AIを使わないときの仮背景を作る
scripts/assemble.py                   台本ファイル → 動画 を組み立てる
```

## 必要なもの

| もの | 確かめ方 | 無いとき |
|---|---|---|
| Claude Code | `claude --version` | 公式の案内に沿って入れる |
| ffmpeg（libass 入り） | `ffmpeg -version` | `brew install ffmpeg` |
| Python 3.9 以上 | `python3 --version` | `brew install python` |
| 読み上げ（Mac） | `say -v Kyoko テスト` | Windows 等は、場面ごとに音声ファイルを用意して `audio` に書く |
| 日本語フォント | Mac は標準のヒラギノ | Windows は `--font "Yu Gothic" --fontsdir C:/Windows/Fonts` |

ffprobe（ffmpeg に付いてくる）があれば、映像と音声の長さを別々に点検します。無くても全体の長さで点検します。
APIキーは要りません。

## 使い方 A：エージェントに丸ごと頼む

```
1 このフォルダをダウンロードして展開し、ターミナルでこのフォルダに移動する
2 claude と打って Claude Code を起動する
3 次のように頼む
    shorts-agent で1本作って。
    テーマ：一人暮らしの節約／見てほしい人：社会人1〜3年目
    ネタはおまかせ。画像は仮の背景でいい。
4 episodes/ep01/ に、動画（ep01.mp4）と投稿用の文案（meta.md）ができる
5 最後まで再生して確かめ、各アプリから自分の手で投稿する
```

## 使い方 B：手で動かす

```
mkdir -p episodes/ep01/images
（prompts/01 → 02 を AI に頼み、02 の JSON を episodes/ep01/script.json に保存）
python3 scripts/check_script.py episodes/ep01/script.json
python3 scripts/make_bg.py episodes/ep01/script.json          # 画像が無いときだけ
python3 scripts/assemble.py episodes/ep01/script.json --out episodes/ep01/ep01.mp4
```

script.json の項目

| 項目 | 意味 | 初期値 |
|---|---|---|
| title | 1場面目の上に出す見出し | なし |
| voice | 読み上げの声（`say -v '?'` で一覧） | Kyoko |
| rate | 読み上げの速さ | 190 |
| scenes[].text | 読み上げる文（字幕にもなる） | 必須 |
| scenes[].image | 背景画像（script.json からの相対パス） | 単色 |
| scenes[].audio | 自分で用意した音声ファイル（あれば読み上げの代わりに使う） | なし |

assemble.py のオプション：`--width 12`（字幕1行の文字数）、`--pad 0.35`（場面の終わりの間）、`--font` / `--fontsdir`
check_script.py のオプション：`--min 20 --max 55`（全体の長さの目安の範囲・秒）

## 動作確認（2026-11-27 04:59 / macOS・ffmpeg 6.0・ffprobe 7.1）

付属の見本 `templates/script.example.json`（4場面）で実行。

```
check_script.py   情報 場面 4 個／本文 126 文字／長さの目安 約 24 秒 → NG 0件（終了コード 0）
assemble.py       画像なし：場面1 4.19秒 / 場面2 7.68秒 / 場面3 3.89秒 / 場面4 6.59秒 → PASS 予定 22.35s
make_bg.py        仮背景 4 枚を作成 → assemble.py → PASS 予定 22.35s
ffprobe           1080x1920 / 全体 22.400 秒 / 映像 22.377 秒 / 音声 22.390 秒
所要時間          組み立て 約11秒（Apple シリコンの Mac）
```

## ライセンス

MIT License（LICENSE を参照）
