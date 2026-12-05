"""Picture track for a Full Panel reel, from script.json: one moving Flow clip per line (clips/<visual>.mp4), fitted
to its line, black and white, hard cuts 0.15 s before each line, in the 16:9 box at y 655 on a 1080x1920 black frame.
Code shots (book, grid, ratio, checklist) are black here: the page draws them. Until a clip exists, its still
(art/<visual>.jpg) stands in with a slow push. Output: out/pictures.mp4.   Run: python -I build_pictures.py <reel>"""
import json, os, re, subprocess, sys

base = sys.argv[1]
FF, FP = os.environ["FFMPEG"], os.environ["FFPROBE"]
T = json.loads(re.search(r"window\.TIMING=(\{.*\});", open(os.path.join(base, "voiceover", "words.js")).read(), re.S).group(1))
S = json.load(open(os.path.join(base, "script.json"), encoding="utf-8"))
CODE = {"book", "grid", "ratio", "checklist"}
GRADE = "curves=all='0/0 0.06/0.10 0.3/0.50 0.7/0.92 1/1'"
lines = T["lines"]
cuts = [0.0] + [l["s"] - 0.15 for l in lines[1:]] + [T["total"]]
os.makedirs(os.path.join(base, "out", "segs"), exist_ok=True)
segs = []
enc = ["-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p"]
for i, (ln, sl) in enumerate(zip(lines, S["lines"])):
    d = round(cuts[i + 1] - cuts[i], 3)
    out = os.path.join(base, "out", "segs", f"{i:02d}_{ln['id']}.mp4")
    v = sl["visual"]; clip = os.path.join(base, "clips", v + ".mp4"); still = os.path.join(base, "art", v + ".jpg")
    if v in CODE:
        subprocess.run([FF, "-nostdin", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=black:s=1080x1920:r=30:d={d}", *enc, out], check=True); what = "(code shot)"
    elif os.path.exists(clip):
        L = float(subprocess.run([FP, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", clip], capture_output=True, text=True).stdout)
        # Measured against the reference (tools/compare_pictures.py, AUDIT.md "picture box"): play the clip at about 1.6x
        # (slower only if the line outlasts it), punch in 1.4x -> 1.6x across the shot so the subject fills the box, black
        # and white, shadow-lifting curve. Gave fill 0.44 / brightness 64 / motion 31 vs reference 0.38-0.49 / 56-70 / 21-39.
        # per-clip exposure: lift dark clips to the reference's brightness, leave bright ones alone and only roll off their
        # highlights (the door clip blew out to white under the full lift; scorecard round 2)
        raw = subprocess.run([FF, "-nostdin", "-v", "error", "-i", clip, "-vf", "fps=2,scale=320:180,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
        mean = sum(raw) / max(1, len(raw))
        grade = GRADE if mean < 40 else ("curves=all='0/0 0.08/0.10 0.4/0.48 0.8/0.9 1/0.97'" if mean < 60 else "curves=all='0/0 0.5/0.48 0.85/0.8 1/0.9'")
        z0 = sl.get("zoom", 1.40)    # start punch-in; tall subjects (hourglass) start at 1.0 to keep them whole
        fy = sl.get("focus_y", 0.5)   # where to punch in (0 top, 1 bottom): subject low in frame -> ~0.8
        slow = d / (L - 0.1) if sl.get("whole") else max(1 / 1.6, d / (L - 0.1))   # whole: play the full clip in the shot (fast snap)
        n = max(1, int(round(d * 30)))
        vf = (f"setpts={slow:.4f}*PTS,fps=30,scale=1080:608:flags=lanczos,"
              f"zoompan=z='{z0}+0.20*on/{n}':x='iw/2-(iw/zoom/2)':y='min(ih-ih/zoom,max(0,ih*{fy}-(ih/zoom/2)))':d=1:s=1080x608:fps=30,"
              f"hue=s=0,{grade},pad=1080:1920:0:655:black,trim=duration={d},setsar=1")
        subprocess.run([FF, "-nostdin", "-v", "error", "-y", "-i", clip, "-vf", vf, "-an", *enc, out], check=True); what = f"{v} (raw mean {mean:.0f})"
    else:
        n = int(d * 30) + 1
        vf = (f"scale=2160:-1,zoompan=z='1.40+0.20*on/{n}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s=1080x608:fps=30,"
              f"hue=s=0,{GRADE},pad=1080:1920:0:655:black,trim=duration={d},setsar=1")
        subprocess.run([FF, "-nostdin", "-v", "error", "-y", "-loop", "1", "-i", still, "-vf", vf, "-t", str(d), *enc, out], check=True); what = v + " (STILL stand-in)"
    segs.append(out); print(f"{ln['id']:4s} {cuts[i]:6.2f}-{cuts[i+1]:6.2f}  {d:5.2f}s  {what}")
lst = os.path.join(base, "out", "segs", "list.txt")
open(lst, "w").write("".join(f"file '{os.path.abspath(s)}'\n" for s in segs))
subprocess.run([FF, "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", os.path.join(base, "out", "pictures.mp4")], check=True)
print("-> out/pictures.mp4")
