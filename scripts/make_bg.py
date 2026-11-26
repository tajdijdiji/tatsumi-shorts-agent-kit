# -*- coding: utf-8 -*-
"""画像AIを使わないときの「仮の背景画像」を、ffmpeg だけで作る（無料・手元で完結）。

  python3 make_bg.py script.json            画像が無い場面にだけ作り、script.json に image を書き足す
  python3 make_bg.py script.json --all      全部の場面を作り直す
  python3 make_bg.py script.json --dry-run  何を作るかだけ表示

- 縦長 1080x1920 のグラデーション（文字・ロゴ・人物は入らない）
- 画像は script.json と同じ場所の images/bgN.png に保存
- 書き換える前の script.json は script.json.bak に残す
本番では、画像AIで作った画像（prompts/03）に差し替えるのがおすすめです。
"""
import argparse
import json
import os
import shutil
import subprocess
import sys

PALETTES = [  # 落ち着いた2色の組み合わせ（字幕の白が読みやすい暗め）
    ("0x1b263b", "0x415a77"),
    ("0x2b2d42", "0x8d99ae"),
    ("0x22333b", "0x5e8c8a"),
    ("0x3a0ca3", "0x4361ee"),
    ("0x432818", "0x99582a"),
    ("0x1d3557", "0x457b9d"),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script")
    ap.add_argument("--all", action="store_true", help="画像がある場面も作り直す")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    ffmpeg = os.environ.get("FFMPEG") or shutil.which("ffmpeg")
    if not ffmpeg:
        sys.exit("ffmpeg が見つかりません。brew install ffmpeg で入れてください。")

    path = os.path.abspath(a.script)
    base = os.path.dirname(path)
    sc = json.load(open(path, encoding="utf-8"))
    os.makedirs(os.path.join(base, "images"), exist_ok=True)
    made = 0
    for i, s in enumerate(sc["scenes"]):
        img = s.get("image")
        if img and os.path.exists(os.path.join(base, img)) and not a.all:
            continue
        rel = f"images/bg{i + 1}.png"
        c0, c1 = PALETTES[i % len(PALETTES)]
        print(f"場面{i + 1}: {rel} を作ります（{c0} → {c1}）")
        if a.dry_run:
            continue
        src = f"gradients=s=1080x1920:c0={c0}:c1={c1}:x0=0:y0=0:x1=1080:y1=1920:nb_colors=2:d=1"
        r = subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-f", "lavfi", "-i", src, "-frames:v", "1",
                            os.path.join(base, rel)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if r.returncode != 0:  # gradients が無い古い ffmpeg では単色にする
            subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c={c0}:s=1080x1920",
                            "-frames:v", "1", os.path.join(base, rel)], check=True)
        s["image"] = rel
        made += 1
    if made and not a.dry_run:
        shutil.copy(path, path + ".bak")
        json.dump(sc, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"作った背景：{made} 枚" + ("（--dry-run なので作っていません）" if a.dry_run else ""))


if __name__ == "__main__":
    main()
