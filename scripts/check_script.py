# -*- coding: utf-8 -*-
"""台本ファイル（script.json）を、動画にする前に点検する。

  python3 check_script.py script.json
  python3 check_script.py script.json --min 25 --max 55

点検すること
  - JSON の形（title / scenes / scenes[].text）
  - 場面の数（3〜7）と、1場面の長さ（15〜90文字）
  - 全体の長さの目安（読み上げ速さ 190 のとき 1秒 ≒ 5.3文字 で概算）
  - 見出し（title）が 12 文字以内か
  - 言い過ぎの言葉（必ず・絶対・稼げる など）
  - image に書いた画像が実在するか
終了コード：NG があれば 1、無ければ 0。投稿や外部への送信はしない。
"""
import argparse
import json
import os
import re
import sys

CHARS_PER_SEC = 5.3  # say -v Kyoko -r 190 での実測（付属の見本 4場面）からの概算
NG_WORDS = ["必ず稼", "絶対に稼", "確実に稼", "誰でも稼", "稼げます", "必ず痩", "絶対痩", "100%", "治ります", "完治"]
CAUTION_WORDS = ["絶対", "必ず", "最強", "放置で", "不労所得", "誰でも"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script")
    ap.add_argument("--min", type=float, default=20, help="全体の長さの下限（秒）")
    ap.add_argument("--max", type=float, default=55, help="全体の長さの上限（秒）")
    a = ap.parse_args()

    ng, warn = [], []
    try:
        sc = json.load(open(a.script, encoding="utf-8"))
    except Exception as e:
        print(f"NG   JSON として読めません：{e}")
        print("     → AI に「この JSON の形を直して」と貼るか、テキストエディタを標準テキストにして保存し直す")
        sys.exit(1)

    base = os.path.dirname(os.path.abspath(a.script))
    scenes = sc.get("scenes") or []
    title = (sc.get("title") or "").strip()
    if not scenes:
        ng.append("scenes がありません")
    if not 3 <= len(scenes) <= 7:
        warn.append(f"場面が {len(scenes)} 個です。4〜6 個が見やすい長さです")
    if len(title) > 12:
        warn.append(f"見出し「{title}」が {len(title)} 文字。12文字以内だと2行に収まります")

    total = 0
    for i, s in enumerate(scenes, 1):
        t = re.sub(r"\s+", "", str(s.get("text", "")))
        if not t:
            ng.append(f"場面{i}：text が空です")
            continue
        total += len(t)
        if len(t) < 15:
            warn.append(f"場面{i}：{len(t)} 文字。短すぎて一瞬で消えます（15文字以上に）")
        if len(t) > 90:
            warn.append(f"場面{i}：{len(t)} 文字。長いので2場面に分ける")
        for w in NG_WORDS:
            if w in t:
                ng.append(f"場面{i}：「{w}」は約束しすぎ。言い換える")
        for w in CAUTION_WORDS:
            if w in t and not any(w in n for n in NG_WORDS if n in t):
                warn.append(f"場面{i}：「{w}」→ 言い過ぎでないか確認")
        img = s.get("image")
        if img and not os.path.exists(os.path.join(base, img)):
            warn.append(f"場面{i}：画像 {img} が見つかりません（このままだと単色の背景になります）")
        if s.get("audio") and not os.path.exists(os.path.join(base, s["audio"])):
            ng.append(f"場面{i}：音声 {s['audio']} が見つかりません")

    sec = total / CHARS_PER_SEC
    print(f"情報 見出し：{title or '（なし）'}／場面 {len(scenes)} 個／本文 {total} 文字／長さの目安 約 {sec:.0f} 秒")
    if scenes and not a.min <= sec <= a.max:
        warn.append(f"長さの目安 {sec:.0f} 秒が {a.min:.0f}〜{a.max:.0f} 秒の外です。場面を足すか削る")
    for x in ng:
        print("NG  ", x)
    for x in warn:
        print("注意", x)
    print(f"--- 結果：NG {len(ng)}件／注意 {len(warn)}件")
    sys.exit(1 if ng else 0)


if __name__ == "__main__":
    main()
