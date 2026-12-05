"""Talking presenter from a Flow image kit: the mouth follows Rhubarb Lip Sync's cues, the eyes blink now and then, and
the head breathes and lifts a little with the voice. Only feathered mouth/eye patches change, so nothing else flickers.

Kit (one Flow image + Flow edits of it, same framing): X_rest, A_mbp, B_ee, C_eh, D_ah, E_oh, F_oo, blink (.jpg).
Cues: Rhubarb JSON ({"mouthCues": [{"start", "end", "value"}]}), or several, each with an offset (one per voice line).

Usage:
  python -I presenter.py --kit KIT --audio voice.wav --cues cues.json[@offset] [...] --out out.mp4 [--fps 30] [--size 720]
  (rhubarb: rhubarb.exe -f json --dialogFile line.txt -o cues.json line_16k_mono.wav)
"""
import argparse, json, math, os, random, subprocess, wave
import numpy as np
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("--kit", required=True)
ap.add_argument("--audio", required=True)
ap.add_argument("--cues", nargs="+", required=True, help="cues.json or cues.json@offset_seconds")
ap.add_argument("--out", required=True)
ap.add_argument("--fps", type=int, default=30)
ap.add_argument("--size", type=int, default=720)
ap.add_argument("--seed", type=int, default=7)
a = ap.parse_args()

SHAPES = {"A": "A_mbp", "B": "B_ee", "C": "C_eh", "D": "D_ah", "E": "E_oh", "F": "F_oo", "G": "B_ee", "H": "C_eh", "X": "X_rest"}
load = lambda n: np.asarray(Image.open(os.path.join(a.kit, n + ".jpg")).convert("RGB"), dtype=np.float32)
base = load("X_rest")
H, W = base.shape[:2]
imgs = {n: load(n) for n in set(SHAPES.values()) | {"blink"}}


def ellipse(cx, cy, rx, ry, feather):
    """Soft elliptical mask: 1 inside, falling to 0 over `feather` px at the edge."""
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2)   # 1 on the ellipse
    edge = feather / max(rx, ry)
    return np.clip((1 + edge - d) / (2 * edge), 0, 1)[..., None]


# regions measured with kit_regions.py on this kit (mouth x 435-600, y 640-740; eyes around (400,555) and (627,555))
R = json.load(open(os.path.join(a.kit, "regions.json")))
MOUTH = ellipse(517, 688, 120, 78, 34)
EYES = np.maximum(ellipse(400, 556, 86, 70, 26), ellipse(627, 556, 86, 70, 26))

# mouth cue timeline (several Rhubarb files, each placed at its line's start)
cues = []
for spec in a.cues:
    path, off = (spec.rsplit("@", 1) + ["0"])[:2] if "@" in spec else (spec, "0")
    for c in json.load(open(path))["mouthCues"]:
        cues.append((c["start"] + float(off), c["end"] + float(off), c["value"]))
cues.sort()

# voice loudness envelope (for the small head lift) and length
with wave.open(a.audio) as w:
    sr, n, ch = w.getframerate(), w.getnframes(), w.getnchannels()
    pcm = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float32)
pcm = pcm.reshape(-1, ch).mean(1) / 32768
dur = len(pcm) / sr
hop = sr // a.fps
env = np.array([np.sqrt(np.mean(pcm[i * hop:(i + 1) * hop] ** 2) + 1e-9) for i in range(int(dur * a.fps) + 1)])
env = np.convolve(env, np.ones(5) / 5, mode="same")
env = np.clip(env / (np.percentile(env, 95) + 1e-9), 0, 1)

# blinks: deterministic, every 2.5-5.5 s, three fully closed frames (~100 ms). A half-closed frame read as a double
# exposure (see-through lids over open eyes): the kit has no half-closed drawing.
rng, blinks, t = random.Random(a.seed), {}, 1.2
while t < dur:
    f0 = int(t * a.fps)
    for k in range(3): blinks[f0 + k] = 1
    t += rng.uniform(2.5, 5.5)


def mouth_at(t):
    for s, e, v in cues:
        if s <= t < e: return v, s
    return "X", 0.0


def prev_mouth(t):
    v0 = "X"
    for s, e, v in cues:
        if e <= t: v0 = v
        else: break
    return v0


frames = int(math.ceil(dur * a.fps))
ff = subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{a.size}x{a.size}",
                       "-r", str(a.fps), "-i", "-", "-i", a.audio, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "18", "-pix_fmt",
                       "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", a.out], stdin=subprocess.PIPE)
for i in range(frames):
    t = i / a.fps
    v, s = mouth_at(t)
    m = imgs[SHAPES[v]]
    if t - s < 1 / a.fps:                                   # one-frame blend into each new shape
        m = 0.5 * m + 0.5 * imgs[SHAPES[prev_mouth(s)]]
    fr = base * (1 - MOUTH) + m * MOUTH
    b = blinks.get(i, 0)
    if b: fr = fr * (1 - EYES * b) + imgs["blink"] * (EYES * b)
    im = Image.fromarray(np.clip(fr, 0, 255).astype(np.uint8))
    # breathing (slow zoom) and a small lift with the voice, as a webcam crop of the frame
    z = 1.035 + 0.006 * math.sin(2 * math.pi * t / 4.2)
    lift = 7 * env[min(i, len(env) - 1)]
    cw = W / z
    cx, cy = W / 2, H / 2 + 6 - lift
    im = im.crop((cx - cw / 2, cy - cw / 2, cx + cw / 2, cy + cw / 2)).resize((a.size, a.size), Image.LANCZOS)
    ff.stdin.write(im.tobytes())
ff.stdin.close()
ff.wait()
print(f"{frames} frames, {dur:.2f} s -> {a.out}  ({len(cues)} mouth cues, {len(blinks) // 3} blinks)")
