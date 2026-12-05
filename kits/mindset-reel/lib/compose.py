"""Mindset reel (Mind Line format, our own character and words): full-frame 9:16 B&W clips cut on the voice's lines,
big 2-3 word uppercase captions with the line's key word in red, voice over a quiet bed.
Inputs: script.json (lines with id, red, text), voiceover/voice.wav + words.js (align_voice.py), clips/<id>.mp4,
music/bed.wav (optional). Output: out/<folder>.mp4.   Run (studio venv): python -I compose.py <reel folder>"""
import json, os, re, subprocess, sys

HERE = os.path.abspath(sys.argv[1]); NAME = os.path.basename(HERE)
FF, FP = os.environ["FFMPEG"], os.environ["FFPROBE"]
S = json.load(open(os.path.join(HERE, "script.json"), encoding="utf-8"))
T = json.loads(re.search(r"window\.TIMING=(\{.*\});", open(os.path.join(HERE, "voiceover", "words.js")).read(), re.S).group(1))
os.makedirs(os.path.join(HERE, "out", "segs"), exist_ok=True)
END = T["lines"][-1]["e"] + 0.9
lines = T["lines"]
cuts = [0.0] + [l["s"] - 0.08 for l in lines[1:]] + [END]

# 1. picture track
enc = ["-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-r", "30"]
segs = []
for i, ln in enumerate(lines):
    d = round(cuts[i + 1] - cuts[i], 3)
    clip = os.path.join(HERE, "clips", ln["id"] + ".mp4")
    L = float(subprocess.run([FP, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", clip], capture_output=True, text=True).stdout)
    slow = max(1 / 1.7, d / (L - 0.05))      # fit the whole action into the line: up to 1.7x faster, or stretched if short
    n = max(1, int(round(d * 30)))
    vf = (f"setpts={slow:.4f}*PTS,fps=30,scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
          f"zoompan=z='1.0+0.06*on/{n}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1080x1920:fps=30,"
          f"hue=s=0,trim=duration={d},setsar=1")
    out = os.path.join(HERE, "out", "segs", f"{i:02d}.mp4")
    subprocess.run([FF, "-v", "error", "-y", "-i", clip, "-vf", vf, "-an", *enc, out], check=True)
    segs.append(out); print(f"{ln['id']} {cuts[i]:5.2f}-{cuts[i+1]:5.2f} {d:4.2f}s (clip {L:.1f}s)")
open(os.path.join(HERE, "out", "segs", "list.txt"), "w").write("".join(f"file '{s}'\n" for s in segs))
subprocess.run([FF, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", os.path.join(HERE, "out", "segs", "list.txt"),
                "-c", "copy", os.path.join(HERE, "out", "pictures.mp4")], check=True)

# 2. captions (ASS): chunks of up to 3 words, broken after punctuation; the line's red word in red
def ts(t):
    t = max(0, t); h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"
words = T["words"]  # in order, with s/e
by_line, k = [], 0
for li, sl in enumerate(S["lines"]):
    n = len(sl["text"].split()); by_line.append(words[k:k + n]); k += n
events = []
for li, (sl, ws) in enumerate(zip(S["lines"], by_line)):
    chunks, cur = [], []
    for w in ws:
        cur.append(w)
        if len(cur) == 3 or re.search(r"[,.;:!?]$", w["w"]): chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    for ci, ch in enumerate(chunks):
        a = ch[0]["s"]
        z = chunks[ci + 1][0]["s"] if ci + 1 < len(chunks) else (by_line[li + 1][0]["s"] if li + 1 < len(by_line) else END - 0.3)
        txt = []
        for w in ch:
            word = re.sub(r"[^\w'’-]", "", w["w"]).upper()
            if re.sub(r"[^A-Z]", "", word) == sl["red"]: txt.append(r"{\c&H2B2BE6&}" + word + r"{\c&HFFFFFF&}")
            else: txt.append(word)
        events.append(f"Dialogue: 0,{ts(a)},{ts(z)},Cap,,0,0,0,,{{\\fad(60,0)}}{' '.join(txt)}")
ass = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Impact,118,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,0,0,0,0,100,100,2,0,1,7,3,2,90,90,430,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "\n".join(events) + "\n"
open(os.path.join(HERE, "out", "captions.ass"), "w").write(ass)

# 3. mix and burn
bed = os.path.join(HERE, "music", "bed.wav")
ins = ["-i", os.path.join(HERE, "out", "pictures.mp4"), "-i", os.path.join(HERE, "voiceover", "voice.wav")]
if os.path.exists(bed):
    ins += ["-i", bed]
    af = "[2:a]volume=0.22,afade=t=out:st=%.2f:d=0.9[b];[1:a]apad[v];[v][b]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.9[a]" % (END - 0.9)
else:
    af = "[1:a]apad[a]"
ass_path = os.path.join(HERE, "out", "captions.ass").replace(":", r"\:").replace("'", r"\'")
subprocess.run([FF, "-v", "error", "-y", *ins, "-filter_complex", f"[0:v]subtitles='{ass_path}'[vv];{af}",
                "-map", "[vv]", "-map", "[a]", "-t", f"{END:.2f}", "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", os.path.join(HERE, "out", NAME + ".mp4")], check=True)
print("done -> out/%s.mp4 (%.1f s)" % (NAME, END))
