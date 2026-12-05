"""Music bed v2, built to the reference's measured sound (ears.py on The Flint Mind reels: "Ambient music",
"Singing bowl", "Gong", "New-age", "Mantra"; energy ~45% sub <60 Hz, ~45% bass 60-250 Hz, ~7% mids; no beat;
brightness ~900-1000 Hz). Layers: a detuned drone on F#2 with a sub octave, a soft noise wash that breathes,
a singing-bowl strike (inharmonic partials, long decay) at the start of every script line, and a long synthetic
reverb over everything. Synthesized: no samples, no licence.
Run: python -I make_drone.py <reel folder>  ->  music/bed.wav (48 kHz stereo, peak -3 dBFS)"""
import json, os, re, sys
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, fftconvolve

base = sys.argv[1]
T = json.loads(re.search(r"window\.TIMING=(\{.*\});", open(os.path.join(base, "voiceover", "words.js")).read(), re.S).group(1))
SR = 48000; D = T["total"]; N = int(SR * D); t = np.arange(N) / SR
rng = np.random.default_rng(7)
lp = lambda x, f: sosfilt(butter(2, f, "lp", fs=SR, output="sos"), x)
bp = lambda x, a, b: sosfilt(butter(2, [a, b], "bp", fs=SR, output="sos"), x)

def rich(f, n_h=14, dets=(-0.004, 0, 0.0035)):
    out = np.zeros(N)
    for d in dets:
        ph = rng.uniform(0, 6.28)
        for k in range(1, n_h + 1):
            out += np.sin(2 * np.pi * f * (1 + d) * k * t + ph * k) / k
    return out / len(dets)

F = 92.5                                           # F#2
drone = lp(rich(F) + .7 * rich(F * 1.5) + .35 * rich(F * 2), 700)
drone *= .78 + .22 * np.sin(2 * np.pi * t / 9.0 + 1.0)        # slow breathing swell
sub = .9 * np.sin(2 * np.pi * (F / 2) * t + 2.5 * np.sin(2 * np.pi * t / 11.0)) * (.75 + .25 * np.sin(2 * np.pi * t / 13.0))   # drifts, so it never reads as mains hum
wash = bp(rng.standard_normal(N), 250, 3000) * (.5 + .5 * np.sin(2 * np.pi * t / 7.0) ** 2)

bowl = np.zeros(N)
def strike(t0, f0, amp):
    i0 = int(t0 * SR); n = min(N - i0, int(9 * SR)); tt = np.arange(n) / SR
    s = np.zeros(n)
    for r, a, dec in ((1, 1, .3), (2.71, .5, .55), (5.13, .25, 1.0), (8.21, .1, 1.7)):
        s += a * np.sin(2 * np.pi * f0 * r * tt) * (1 + .18 * np.sin(2 * np.pi * 1.4 * tt)) * np.exp(-tt * dec)
    bowl[i0:i0 + n] += amp * s * np.minimum(1, tt / .6) ** 2   # slow swell, like a rubbed bowl (a sharp attack read as "guitar")
# only three strikes (opening, the book's rule line, the close): a strike on every line read as "guitar" to the ears
_sp = os.path.join(base, "script.json")
_vis = [l.get("visual") for l in json.load(open(_sp))["lines"]] if os.path.exists(_sp) else []
_ids = {T["lines"][0]["id"], T["lines"][-1]["id"]}
if "book" in _vis and _vis.index("book") + 1 < len(T["lines"]):
    _ids.add(T["lines"][_vis.index("book") + 1]["id"])          # the book's rule line
for ln in T["lines"]:
    if ln["id"] in _ids:
        strike(max(0, ln["s"] - .3), 138.6, .55)

G = {k: float(os.environ.get(k, v)) for k, v in (("DRONE", .62), ("SUB", .24), ("WASH", .055), ("BOWL", .24))}   # layer gains (env overrides for listening tests)
dry = G["DRONE"] * drone / np.max(np.abs(drone)) + G["SUB"] * sub + G["WASH"] * wash / np.max(np.abs(wash)) + G["BOWL"] * bowl / max(1e-9, np.max(np.abs(bowl)))
ir_t = np.arange(int(4.5 * SR)) / SR
ir = rng.standard_normal(len(ir_t)) * np.exp(-ir_t / 1.1); ir = lp(ir, 3500); ir /= np.sqrt(np.sum(ir ** 2))
wetL = fftconvolve(dry, ir)[:N]; wetR = fftconvolve(dry, np.roll(ir, 311))[:N]
L = .62 * dry + .38 * wetL / np.max(np.abs(wetL)) * np.max(np.abs(dry))
R = .62 * dry + .38 * wetR / np.max(np.abs(wetR)) * np.max(np.abs(dry))
st = np.stack([L, R], 1)
fi, fo = int(.3 * SR), int(3 * SR)
st[:fi] *= np.linspace(0, 1, fi)[:, None]; st[-fo:] *= np.linspace(1, 0, fo)[:, None]
st *= 10 ** (-3 / 20) / np.max(np.abs(st))
os.makedirs(os.path.join(base, "music"), exist_ok=True)
wavfile.write(os.environ.get("BED_OUT", os.path.join(base, "music", "bed.wav")), SR, (st * 32767).astype(np.int16))
print(f"music/bed.wav: {D:.1f} s ambient drone on F#2, 3 soft bowl swells, reverb, no beat")
