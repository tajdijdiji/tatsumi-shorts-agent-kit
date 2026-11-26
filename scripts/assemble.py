# -*- coding: utf-8 -*-
"""台本（script.json）→ 顔出しなしの縦長ショート（1080x1920）を1本組み立てる。

  python3 assemble.py script.json --out short.mp4

script.json の形（templates/script.example.json を参照）
  title   … 1枚目の上に出す見出し（空でもよい）
  voice   … macOS の読み上げ声（初期値 Kyoko）。音声ファイルを自分で用意するなら不要
  rate    … 読み上げの速さ（1分あたりの語数。初期値 190）
  scenes  … 場面のリスト。各場面に
             text   読み上げる文（字幕にもなる）
             image  背景画像のパス（無ければ単色背景）
             audio  （任意）用意した音声ファイル。あれば読み上げの代わりに使う

1場面ずつ「長さを決めて」作り、最後につなぐだけ。完成後に長さを測って、予定と ±0.5秒 以内か点検します。
課金の API は使いません（声は macOS 標準の say。Windows 等では audio を自分で用意）。
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys

W, H, FPS, TOL = 1080, 1920, 30, 0.5
COLORS = ["0x1b263b", "0x2b2d42", "0x22333b", "0x3a0ca3"]


def binpath(name):
    p = os.environ.get(name.upper()) or shutil.which(name)
    return p if p and os.path.exists(p) else None


def run(cmd, cwd=None):
    r = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if r.returncode != 0:
        sys.stderr.write(r.stderr[-3000:])
        raise SystemExit(f"失敗しました: {' '.join(cmd[:3])} …（上のエラー全文を見てください）")
    return r


def duration(path):
    """(全体, 映像, 音声)。ffprobe が無い・動かないときは ffmpeg の表示から全体だけ。"""
    fp = binpath("ffprobe")
    if fp:
        r = subprocess.run([fp, "-v", "error", "-show_entries", "format=duration:stream=codec_type,duration",
                            "-of", "json", path], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if r.returncode == 0:
            j = json.loads(r.stdout)
            st = {s["codec_type"]: float(s["duration"]) for s in j.get("streams", [])
                  if s.get("duration") not in (None, "N/A")}
            return float(j["format"]["duration"]), st.get("video"), st.get("audio"), "ffprobe"
    r = subprocess.run([FFMPEG, "-hide_banner", "-i", path], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    m = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", r.stderr)
    d = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0.0
    return d, None, None, "ffmpeg"


def wrap(text, width):
    text = re.sub(r"\s+", "", text)
    out = []
    while len(text) > width:
        if len(text) <= width + 3:  # 残りが2〜3文字だけになるなら、改行せず1行に収める
            break
        cut = width
        for i in range(width, width // 2, -1):
            if text[i - 1] in "、。！？」":
                cut = i
                break
        out.append(text[:cut])
        text = text[cut:]
    if text:
        out.append(text)
    return out


def t_ass(t):
    return "%d:%02d:%05.2f" % (int(t // 3600), int(t % 3600 // 60), t % 60)


def scene_ass(text, d, title, font, width):
    """読み上げ文を2行ずつに分け、文字数に比例して表示時間を割り振る。"""
    lines = wrap(text, width)
    groups = [lines[i:i + 2] for i in range(0, len(lines), 2)] or [[""]]
    total = sum(len("".join(g)) for g in groups) or 1
    rows, t = [], 0.0
    for g in groups:
        dd = d * len("".join(g)) / total
        rows.append("Dialogue: 0,%s,%s,Cap,,0,0,0,,%s" % (t_ass(t), t_ass(t + dd), "\\N".join(g)))
        t += dd
    if title:
        rows.append("Dialogue: 1,%s,%s,Title,,0,0,0,,%s" % (t_ass(0), t_ass(d), "\\N".join(wrap(title, 11)[:2])))
    return f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{font},74,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,3,16,0,2,70,70,560,1
Style: Title,{font},84,&H0000E6FF,&H0000E6FF,&H00000000,&HC8000000,-1,0,0,0,100,100,0,0,3,20,0,8,70,70,260,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "\n".join(rows) + "\n"


def make_voice(text, voice, rate, out):
    say = shutil.which("say")
    if not say:
        raise SystemExit("読み上げ（say）はMac専用です。各場面に audio（音声ファイル）を用意してください。")
    run([say, "-v", voice, "-r", str(rate), "-o", out, text])


def main():
    global FFMPEG
    ap = argparse.ArgumentParser()
    ap.add_argument("script")
    ap.add_argument("--out", required=True)
    ap.add_argument("--font", default="Hiragino Sans")
    ap.add_argument("--fontsdir", default="/System/Library/Fonts" if os.path.isdir("/System/Library/Fonts") else None)
    ap.add_argument("--width", type=int, default=12, help="字幕1行の最大文字数")
    ap.add_argument("--pad", type=float, default=0.35, help="場面の終わりに足す無音（秒）")
    a = ap.parse_args()
    FFMPEG = binpath("ffmpeg") or sys.exit("ffmpeg が見つかりません。brew install ffmpeg で入れてください。")

    base = os.path.dirname(os.path.abspath(a.script))
    sc = json.load(open(a.script, encoding="utf-8"))
    out = os.path.abspath(a.out)
    tmp = out + "_parts"
    os.makedirs(tmp, exist_ok=True)
    parts, expected = [], 0.0

    for i, s in enumerate(sc["scenes"]):
        text = s["text"].strip()
        if s.get("audio"):
            voice = os.path.join(base, s["audio"])
        else:
            voice = os.path.join(tmp, f"v{i}.aiff")
            make_voice(text, sc.get("voice", "Kyoko"), sc.get("rate", 190), voice)
        d = round(duration(voice)[0] + a.pad, 3)
        expected += d
        open(os.path.join(tmp, f"s{i}.ass"), "w", encoding="utf-8").write(
            scene_ass(text, d, sc.get("title", "") if i == 0 else "", a.font, a.width))
        ass = f"ass=s{i}.ass" + (f":fontsdir={a.fontsdir}" if a.fontsdir else "")
        img = s.get("image")
        if img and not os.path.exists(os.path.join(base, img)):
            print(f"注意: 場面{i + 1}の画像が見つかりません（{img}）。単色の背景で作ります。")
            img = None
        if img:
            img = os.path.join(base, img)
            vin = ["-framerate", str(FPS), "-loop", "1", "-i", img]
            # ゆっくり寄る（ケン・バーンズ）。先に大きくしてから寄るとガタつきにくい
            frames = int(d * FPS) + 1
            vf = (f"[0:v]scale={W * 3 // 2}:{H * 3 // 2}:force_original_aspect_ratio=increase,"
                  f"crop={W * 3 // 2}:{H * 3 // 2},"
                  f"zoompan=z='1+0.12*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps={FPS},"
                  f"setsar=1,{ass}[v]")
        else:
            vin = ["-f", "lavfi", "-i", f"color=c={COLORS[i % len(COLORS)]}:s={W}x{H}:r={FPS}"]
            vf = f"[0:v]setsar=1,{ass}[v]"
        fc = vf + f";[1:a]aresample=44100,apad=pad_dur={a.pad}[a]"
        run([FFMPEG, "-y", "-loglevel", "error", *vin, "-i", voice, "-filter_complex", fc,
             "-map", "[v]", "-map", "[a]", "-t", f"{d:.3f}",
             "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-pix_fmt", "yuv420p", "-r", str(FPS),
             "-c:a", "aac", "-b:a", "160k", "-ac", "2", "-map_metadata", "-1", f"p{i}.mp4"], cwd=tmp)
        parts.append(f"p{i}.mp4")
        print(f"場面{i + 1}: {d:.2f}秒 {'画像' if img else '単色'}")

    open(os.path.join(tmp, "list.txt"), "w").write("".join(f"file '{p}'\n" for p in parts))
    run([FFMPEG, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", "list.txt",
         "-c", "copy", "-map_metadata", "-1", "-movflags", "+faststart", out], cwd=tmp)
    shutil.rmtree(tmp)

    f, v, au, how = duration(out)
    ok = all(x is None or abs(x - expected) <= TOL for x in (f, v, au))
    print(f"{'PASS' if ok else 'FAIL'}  予定 {expected:.2f}s / 全体 {f:.3f} 映像 {v} 音声 {au}（測り方: {how}・許容 ±{TOL}s）→ {out}")
    if expected > 60:
        print("注意: 60秒を超えています。投稿先の上限を確認してください。")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
