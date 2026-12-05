"""Eyes for Claude: frame-level audit of a vertical reel (no API keys).
Reads every frame and reports, in 1080x1920 pixels: the picture box, caption band and title band; every picture change
(hard cut or dissolve, in frames); how much each shot moves (mean frame difference, 0-255 grey scale); caption switch
times; background colour and how colourful the pictures are. Pair it with dense frame strips read by eye, e.g.
  ffmpeg -ss 7.6 -t 0.8 -i in.mp4 -vf "fps=15,crop=720:500:0:430,scale=300:-1,tile=4x3" -frames:v 1 strip.jpg
Usage (studio venv): python -I tools/eyes.py <video.mp4> <out.json>   (see tools/ears.py for the sound)"""
import json, os, subprocess, sys
import numpy as np

v, out = sys.argv[1], sys.argv[2]
FF, FP = os.environ["FFMPEG"], os.environ["FFPROBE"]
W, H = 360, 640
fps = eval(subprocess.run([FP, "-v", "error", "-select_streams", "v", "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0", v],
                          capture_output=True, text=True).stdout.strip())
raw = subprocess.run([FF, "-v", "error", "-i", v, "-vf", f"scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                     capture_output=True, check=True).stdout
fr = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3).astype(np.float32)
gray = fr.mean(3)
n = len(gray)
# layout: where is anything ever bright?
mx = gray.max(0)
rows = np.where((mx > 40).mean(1) > .05)[0]
row_blocks = np.split(rows, np.where(np.diff(rows) > 4)[0] + 1)
blocks = [(int(b[0]), int(b[-1])) for b in row_blocks if len(b) > 3]
# the picture box = tallest block; captions = blocks below it; title = blocks above it
box = max(blocks, key=lambda b: b[1] - b[0])
cols = np.where((mx[box[0]:box[1]] > 40).mean(0) > .05)[0]
boxx = (int(cols[0]), int(cols[-1]))
below = [b for b in blocks if b[0] > box[1]]
above = [b for b in blocks if b[1] < box[0]]
y0, y1 = box
bd = np.abs(np.diff(gray[:, y0:y1, boxx[0]:boxx[1]], axis=0)).mean((1, 2))   # picture motion per frame
cap = (below[0] if below else (y1 + 10, min(H - 1, y1 + 80)))
cd = np.abs(np.diff(gray[:, cap[0]:cap[1] + 1], axis=0)).mean((1, 2))        # caption band change per frame
# picture changes: frames where box diff is far above the local motion level
base = np.median(bd)
spikes = np.where(bd > max(8, base * 6))[0]
changes = []
for s in spikes:
    if changes and s - changes[-1][-1] <= 2:
        changes[-1].append(int(s))
    else:
        changes.append([int(s)])
cuts = [{"t": round(c[0] / fps, 2), "frames": len(c), "kind": "cut" if len(c) <= 1 else f"dissolve/{len(c)}f"} for c in changes]
shots = []
edges = [0] + [c[0] + 1 for c in changes] + [n - 1]
for a, b in zip(edges[:-1], edges[1:]):
    if b - a > 3:
        seg = bd[a:b - 1]
        shots.append({"t0": round(a / fps, 2), "t1": round(b / fps, 2), "dur": round((b - a) / fps, 2),
                      "motion_mean": round(float(seg.mean()), 2), "motion_p90": round(float(np.percentile(seg, 90)), 2)})
cap_sw = [round(i / fps, 2) for i in np.where(cd > max(3, np.median(cd) * 8))[0]]
cap_sw2 = [t for i, t in enumerate(cap_sw) if i == 0 or t - cap_sw[i - 1] > .15]
# colour: background and the brightest colours used
bg = fr[:, :, :8].reshape(-1, 3).mean(0)
pic = fr[:, y0:y1, boxx[0]:boxx[1]].reshape(-1, 3)
sat = (pic.max(1) - pic.min(1))
res = {
    "video": os.path.basename(v), "fps": fps, "frames": n, "duration": round(n / fps, 2),
    "frame_px": [W * 3, H * 3], "note": "positions are in 1080x1920 pixels",
    "picture_box_y": [y0 * 3, y1 * 3], "picture_box_x": [boxx[0] * 3, boxx[1] * 3],
    "picture_box_share_of_height": round((y1 - y0) / H, 3),
    "caption_band_y": [cap[0] * 3, cap[1] * 3], "title_band_y": [[a * 3, b * 3] for a, b in above],
    "background_rgb": [round(float(x)) for x in bg],
    "picture_mean_saturation": round(float(sat.mean()), 1), "picture_share_colourful_px": round(float((sat > 40).mean()), 4),
    "picture_changes": cuts, "shots": shots,
    "caption_switches": cap_sw2, "caption_switch_gap_median_s": round(float(np.median(np.diff(cap_sw2))), 2) if len(cap_sw2) > 2 else None,
    "picture_motion_median": round(float(base), 2),
}
json.dump(res, open(out, "w"), indent=1)
print(json.dumps({k: res[k] for k in res if k not in ("shots", "caption_switches")}, indent=0)[:2500])
print("shots:", [(s["t0"], s["dur"], s["motion_mean"]) for s in shots])
