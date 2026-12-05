"""Palette reel helpers (studio venv, Pillow).
  sample <image> u,v [u,v ...]   hex of a 2%-wide patch at each point (u, v 0-1 across/down the image) + contrast
                                 ratios between the picks; use the same u,v as the section's "pick" in palettes.json
  check <reel>                   palettes.json vs the spoken words (words.js), sites, photos, accent contrast
Run: python -I palette_tools.py sample <img> 0.3,0.15 0.03,0.45 0.3,0.75 | check <reel>"""
import json, os, re, sys
from PIL import Image


def lum(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4 for v in c]
    return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]


def ratio(a, b):
    x, y = sorted((lum(a), lum(b)), reverse=True)
    return (x + .05) / (y + .05)


def sample(img, pts):
    im = Image.open(img).convert("RGB"); W, H = im.size; r = max(2, int(W * .01))
    out = []
    for p in pts:
        u, v = map(float, p.split(","))
        box = im.crop((max(0, int(u * W) - r), max(0, int(v * H) - r), min(W, int(u * W) + r), min(H, int(v * H) + r)))
        h = "#%02X%02X%02X" % box.resize((1, 1), Image.BOX).getpixel((0, 0)); out.append(h); print(f"{u:.2f},{v:.2f} -> {h}")
    for i in range(len(out)):
        for j in range(i + 1, len(out)):
            print(f"contrast {out[i]} / {out[j]} = {ratio(out[i], out[j]):.2f}:1")


def check(reel):
    cfg = json.load(open(os.path.join(reel, "palettes.json"), encoding="utf-8"))
    T = json.loads(re.search(r"window\.TIMING=(\{.*\});", open(os.path.join(reel, "voiceover", "words.js"), encoding="utf-8").read(), re.S).group(1))
    norm = lambda w: re.sub(r"[^a-z0-9']", "", w.lower().replace("’", "'"))
    W, L = T["words"], {l["id"]: l for l in T["lines"]}
    errs, warn = [], []
    def at(w, frm=0):
        return next((x["s"] for x in W if x["s"] >= frm - .01 and norm(x["w"]) == norm(w)), None)
    if len(cfg["sections"]) != 3: errs.append(f"{len(cfg['sections'])} sections: the layout is built for exactly 3")
    for need in ("hook", "cta"):
        if need not in L: errs.append(f"script.json has no line id '{need}' (have: {', '.join(L)})")
    if "hook" in L and at(cfg["hook"]["word"]) is None: errs.append(f"hook word '{cfg['hook']['word']}' is not spoken")
    if "cta" in L and at(cfg.get("ctaWord", "Comment"), L["cta"]["s"]) is None: errs.append("CTA word not spoken in the cta line")
    for s in cfg["sections"]:
        if s["line"] not in L: errs.append(f"{s['brand']}: line '{s['line']}' not in script.json"); continue
        st = L[s["line"]]["s"]
        for w in s["trig"] + [s["factWord"]]:
            if at(w, st) is None: errs.append(f"{s['brand']}: word '{w}' not spoken after {st:.2f} s (check words.js spelling)")
        for f in (f"site/{s['site']}.html", f"site/img/{s['img']}"):
            if not os.path.exists(os.path.join(reel, f)): errs.append(f"{s['brand']}: missing {f}")
        b1, b2, acc = (c[1] for c in s["sw"])
        r = max(ratio(acc, b1), ratio(acc, b2))
        if r < 3: warn.append(f"{s['brand']}: accent {acc} reaches only {r:.2f}:1 on its bases: keep small text off the accent")
        if len(s["pick"]) != 3: errs.append(f"{s['brand']}: pick needs 3 points")
    trig_t = [at(w, L[s["line"]]["s"]) for s in cfg["sections"] if s["line"] in L for w in s["trig"]]
    print(f"voice {T['total']:.1f} s; reel ends at {L.get('cta', {}).get('e', 0) + 1.5:.1f} s (target 22-30 s)")
    for w in warn: print("WARN", w)
    if errs:
        print("FAIL\n  " + "\n  ".join(errs)); sys.exit(1)
    print(f"PASS: {len(trig_t)} trigger words found, sites and photos present")


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "sample": sample(sys.argv[2], sys.argv[3:])
    elif len(sys.argv) > 2 and sys.argv[1] == "check": check(os.path.abspath(sys.argv[2]))
    else: sys.exit(__doc__)
