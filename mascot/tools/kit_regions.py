"""Find where each Flow edit changed the presenter image: the mouth (union over the mouth shapes) and the eyes (the
blink), and how far each edit drifted from the base (phase correlation). Writes kit/regions.json and a heat-map PNG.
Usage: python -I kit_regions.py <kit dir>"""
import json, os, sys
import numpy as np
from PIL import Image, ImageFilter

kit = sys.argv[1]
base_im = Image.open(os.path.join(kit, "X_rest.jpg")).convert("RGB")
W, H = base_im.size
gray = lambda im: np.asarray(im.convert("L"), dtype=np.float32)
base = gray(base_im)


def shift(a, b):
    """Translation of b relative to a, by phase correlation (whole pixels)."""
    F = np.fft.fft2(a) * np.conj(np.fft.fft2(b))
    r = np.fft.ifft2(F / (np.abs(F) + 1e-9)).real
    y, x = np.unravel_index(np.argmax(r), r.shape)
    return int(x if x < W / 2 else x - W), int(y if y < H / 2 else y - H)


def changed(name):
    im = gray(Image.open(os.path.join(kit, name)).convert("RGB").filter(ImageFilter.GaussianBlur(3)))
    d = np.abs(im - np.asarray(base_im.convert("L").filter(ImageFilter.GaussianBlur(3)), dtype=np.float32))
    return d


def bbox(mask):
    ys, xs = np.nonzero(mask)
    return [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None


out, heat = {"size": [W, H], "shifts": {}}, np.zeros((H, W), np.float32)
mouths = ["A_mbp.jpg", "B_ee.jpg", "C_eh.jpg", "D_ah.jpg", "E_oh.jpg", "F_oo.jpg"]
mouth_mask = np.zeros((H, W), bool)
for n in mouths + ["blink.jpg"]:
    out["shifts"][n] = shift(base, gray(Image.open(os.path.join(kit, n))))
    d = changed(n)
    heat = np.maximum(heat, d)
    if n != "blink.jpg":
        # the mouth lives in the lower middle of the face; ignore far-away noise (fur re-rendered)
        m = d > 28
        m[: int(H * 0.40)] = False; m[int(H * 0.75):] = False; m[:, : int(W * 0.30)] = False; m[:, int(W * 0.70):] = False
        mouth_mask |= m
eye = changed("blink.jpg") > 28
eye[: int(H * 0.20)] = False; eye[int(H * 0.55):] = False; eye[:, : int(W * 0.20)] = False; eye[:, int(W * 0.80):] = False
out["mouth_bbox"], out["eye_bbox"] = bbox(mouth_mask), bbox(eye)
json.dump(out, open(os.path.join(kit, "regions.json"), "w"), indent=1)
hm = (np.clip(heat * 3, 0, 255)).astype(np.uint8)
Image.fromarray(hm).save(os.path.join(kit, "..", "diff_heat.png"))
print(json.dumps(out, indent=1))
