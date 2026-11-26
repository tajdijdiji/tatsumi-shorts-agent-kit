---
name: shorts-agent
description: >
  顔出しなしの縦長ショート動画（1080x1920）を、ひとことの指示から「ネタ → 台本 → 声 → 画像 → 字幕 → 縦動画」まで通しで作るエージェント。
  ネタ出し・台本は prompts/ の型でエージェント自身が書き、check_script.py で点検し、背景は画像AIの画像か make_bg.py の仮背景、
  声は macOS の読み上げ（無料）、字幕焼き付けと組み立ては assemble.py、最後に ffprobe で長さを照合する。投稿・予約投稿はしない。
  「ショート動画を作って」「顔出しなしで動画を量産したい」「今週の5本を作って」「このテーマでショートを1本」と言われたときに使う。
  Use when the user wants faceless vertical short videos generated end-to-end from a theme. Never uploads or posts.
---

# shorts-agent（顔出しなしショート動画の作成エージェント）

ひとことの指示で、ネタ出しから書き出しまでを通しで進めます。
**投稿・予約投稿・アップロードは一切しません。** できあがるのはパソコンの中の動画ファイルと、投稿用の文案だけです。

このスキルは、キットのフォルダ（README.md がある所）で Claude Code を起動したときに使えます。
以下、パスはすべてキットのフォルダからの相対パスです。

---

## 呼び出し方の例

```
shorts-agent で1本作って。
テーマ：一人暮らしの節約／見てほしい人：社会人1〜3年目
ネタはおまかせ。画像は仮の背景でいい。
```

```
shorts-agent で今週の5本を作って。テーマは前回と同じ。
ネタは20個出して、私が番号を選ぶ。
```

---

## 全体の流れ（8工程）

```
0 受け取り    テーマ・見てほしい人・本数・ネタを選ぶ人・画像の用意のしかたを確認
1 ネタ        prompts/01 の型で20個 → ideas.md。おまかせなら A か D の形から選ぶ
2 台本        prompts/02 の型で script.json → check_script.py で NG 0件に
3 声          assemble.py が macOS の say（Kyoko・速さ190）で作る。audio があればそれを使う
4 画像        ご本人の画像 → images/ に置く／無ければ make_bg.py で仮背景。画像AI用の指示文は image_prompts.md に出す
5 字幕・縦動画  assemble.py で1本に組み立てる（字幕焼き付け・見出し・1080x1920）
6 実物の確認   PASS の行・ffprobe の長さ・静止画3枚を自分の目で見る
7 投稿用の文案  prompts/04 の型で meta.md（タイトル5案・説明文3行・ハッシュタグ）
8 渡す        ファイルの場所・長さ・ご本人が確かめること を伝える
```

1本ごとに `episodes/epNN/` を作り、その中に全部を置きます（NN は 01 から連番。既にある番号は使わない）。

```
episodes/ep01/
  ideas.md          ネタ20個（1本目のときだけ。2本目以降は使い回す）
  script.json       台本
  image_prompts.md  画像AI用の指示文（ご本人が画像を作るとき用）
  images/           背景画像
  ep01.mp4          完成した動画
  meta.md           タイトル・説明文・ハッシュタグ・確認すること
```

---

## 0 受け取り

足りないものだけを、1回のメッセージでまとめて聞きます。全部そろっていれば聞かずに進みます。

- テーマと見てほしい人（必須）
- 本数（無ければ1本）
- ネタを選ぶのは誰か（「おまかせ」なら自分で選ぶ）
- 画像：ご本人が画像AIで作る／仮の背景でよい（無ければ仮の背景）
- 声：既定は Kyoko・速さ190。ご本人が音声ファイルを用意する場合は、その場所

## 1 ネタ

`prompts/01_theme_ideas.md` のコードブロックの条件を、そのまま自分への指示として使い、20個を `ideas.md` に書きます。
形式：番号｜形(A〜E)｜企画名（20字以内）｜冒頭の一言（15字以内）

- おまかせのときは、A（知らないと損する）か D（3ステップ）の形から、テーマに最も近いものを選び、理由を1行で残す
- 実在の人物名・商品名・効果の保証は入れない。医療・お金・法律は一般論まで

## 2 台本

`prompts/02_script.md` のルールで `script.json` を書きます。形は `templates/script.example.json` と同じです。

```
{"title":"12字以内の見出し","voice":"Kyoko","rate":190,
 "scenes":[{"text":"読み上げる文","image_idea":"背景の案（30字以内）"}, ...]}
```

書いたら必ず点検します。

```
python3 scripts/check_script.py episodes/epNN/script.json
```

- NG が1件でもあれば直して再実行（終了コード 0 になるまで）
- 「注意」は1つずつ見て、直すか、直さない理由を1行で残す
- 数字・固有名詞で確かめられないものは消す。作らない

## 3 声

assemble.py が場面ごとに `say -v Kyoko -r 190` で読み上げます（無料・Mac のみ）。
読み間違えそうな語（数字の読み・固有名詞）は、text をひらがなにして直します。
ご本人が音声ファイルを用意した場合は、各場面に `"audio": "voice/scene1.wav"` を書きます。

Windows・Linux では say が無いので、audio が全場面に必要です。無ければ止めて、ご本人に伝えます。

## 4 画像

- ご本人の画像がある：`images/scene1.png` … に置き、各場面に `"image": "images/scene1.png"` を書く
- ご本人が画像AIで作る：`prompts/03_image_prompts.md` の型で `image_prompts.md` を書き、ご本人に渡す（画像の生成は自分ではしない）
- 仮の背景でよい：次を実行する（文字・人物の入らないグラデーション。script.json に image を書き足し、元は .bak に残る）

```
python3 scripts/make_bg.py episodes/epNN/script.json
```

## 5 字幕・縦動画

```
python3 scripts/assemble.py episodes/epNN/script.json --out episodes/epNN/epNN.mp4
```

- 最後の行が `PASS` なら次へ。`FAIL` やエラーのときは、エラー全文をご本人に見せて止まる（要約しない）
- 字幕の1行が長いときは `--width 10`、場面の間を長くするときは `--pad 0.6`

## 6 実物の確認（「できました」の前に必ず）

画面の表示ではなく、ファイルそのものを測ります。

```
ffprobe -v error -show_entries format=duration:stream=codec_type,width,height,duration -of compact episodes/epNN/epNN.mp4
ffmpeg -y -loglevel error -ss 1 -i episodes/epNN/epNN.mp4 -frames:v 1 episodes/epNN/check_head.png
ffmpeg -y -loglevel error -sseof -2 -i episodes/epNN/epNN.mp4 -frames:v 1 episodes/epNN/check_tail.png
```

- 解像度が 1080x1920 で、映像と音声の長さの差が 0.5 秒以内
- 静止画（冒頭・真ん中・最後）を自分で開いて見る：字幕が切れていないか、見出しが読めるか、画像に変な文字や崩れが無いか
- 長さを伝えるときは、測った時刻を添える
- 60秒を超えたら、投稿先の上限を確かめるようご本人に伝える

## 7 投稿用の文案

`prompts/04_title_caption.md` のルールで `meta.md` を書きます。

- タイトル案5つ（30字以内。台本に無い約束をしない）
- 説明文3行・ハッシュタグ5個まで
- 末尾に「投稿前にご本人が確かめること」を箇条書き（読み間違い・字幕の誤字・数字・画像の利用条件）

## 8 渡す

次の4つだけを短く伝えます。

1. 動画の場所と、ffprobe で測った長さ（測った時刻つき）
2. 静止画で見た結果（気になった所があればその秒数）
3. meta.md の場所
4. ご本人が確かめること：最後まで再生して読み間違い・誤字が無いか／投稿は各アプリからご本人の手で

5本まとめて頼まれたときは、1本ずつ 1〜6 を通し、最後に5本の一覧（ファイル名・長さ・PASS/FAIL）を表で出します。

---

## してはいけないこと

- 投稿・予約投稿・アップロード、そのためのスクリプトを書くこと
- 自動いいね・自動フォロー・同じ動画の複数アカウントへの投稿
- 他人の動画・画像・音楽を素材にすること、実在の人物になりすました声や画像
- 「誰でも稼げる」「必ず痩せる」など、保証をする台本
- 課金の API を、ご本人の許可なく使うこと（既定の流れは全部無料で動く）
- PASS と静止画の確認をしないまま「できました」と言うこと

## つまずいたとき

| 症状 | 対処 |
|---|---|
| ffmpeg が見つかりません | `brew install ffmpeg` をご本人にお願いして止まる |
| 声が英語っぽい | システム設定 → アクセシビリティ → 読み上げコンテンツ で Kyoko を追加してもらう |
| 字幕が「□□□」 | `--font` と `--fontsdir` で日本語フォントを指定 |
| JSON のエラー | 「"」と「,」の崩れ。直して check_script.py をやり直す |
| FAIL | エラー全文をそのままご本人に見せる。同じことを3回試してだめなら止まる |
