"""Compare the picture box of two reels: how full, how bright, how detailed and how moving the pictures are.
Usage: python -I tools/compare_pictures.py <reference.mp4> <ours.mp4> [box_y0 box_y1 in 1080x1920 px, default 654 1263]
Prints one row per video: fill (share of box pixels lit), white level (99th percentile and mean of lit pixels),
detail (edge density), motion (mean frame difference), measured at 6 fps over the whole video."""
import os, subprocess, sys
import numpy as np

FF = os.environ["FFMPEG"]
y0, y1 = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (654, 1263)

def stats(v):
    W, H = 540, 960
    raw = subprocess.run([FF, "-v", "error", "-i", v, "-vf", f"fps=6,scale={W}:{H},format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    f = np.frombuffer(raw, np.uint8).reshape(-1, H, W).astype(np.float32)[:, y0 // 2:y1 // 2]
    # only frames where the box shows something (skip black code-shot frames)
    keep = f.mean((1, 2)) > 3
    g = f[keep]
    lit = g > 40
    gx = np.abs(np.diff(g, axis=2))[:, :-1, :]; gy = np.abs(np.diff(g, axis=1))[:, :, :-1]
    edges = ((gx + gy) > 40).mean()
    motion = np.abs(np.diff(g, axis=0)).mean((1, 2))
    return {"frames": int(keep.sum()), "fill_lit_share": round(float(lit.mean()), 3),
            "white_p99": round(float(np.percentile(g, 99)), 1), "lit_mean": round(float(g[lit].mean()), 1) if lit.any() else 0,
            "box_mean": round(float(g.mean()), 1), "edge_density": round(float(edges), 3),
            "motion_median": round(float(np.median(motion)), 2), "motion_p75": round(float(np.percentile(motion, 75)), 2)}

for v in sys.argv[1:3]:
    print(os.path.basename(v), stats(v))
