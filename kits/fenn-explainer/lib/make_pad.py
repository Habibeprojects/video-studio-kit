"""A beatless pad that follows a film's voice timing: one chord per scene (2 s crossfades), soft and low-passed, so it
sits under the voice without fighting it. Synthesized from scratch (no samples, no licence needed).
Run: python -I make_pad.py <video folder>   -> <video folder>/music/pad.wav (48 kHz stereo, peak -3 dBFS)"""
import json, os, sys
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

base = sys.argv[1]
film = sys.argv[2]; timing = json.load(open(os.path.join(base, "music", film + ".timing.json"), encoding="utf-8"))
SR, TOTAL = 48000, timing["total"] + 0.5
N = int(SR * TOTAL)
L, R = np.zeros(N), np.zeros(N)

def hz(m): return 440.0 * 2 ** ((m - 69) / 12)
# A minor family, warm and unresolved until the end card: Am F C G Am F Dm(add) C
CHORDS = [[57, 60, 64], [53, 57, 60], [48, 55, 64], [55, 59, 62], [57, 60, 64], [53, 57, 62], [50, 57, 65], [48, 55, 60, 64]]
LP = butter(2, 1100, "lp", fs=SR, output="sos")

def voice(f, n, det):
    t = np.arange(n) / SR; out = np.zeros(n)
    for dv in det:
        ff = f * 2 ** (dv / 1200)
        for k in range(1, 7):
            out += np.sin(2 * np.pi * ff * k * t + k * 0.7) / (k ** 1.6)
    return out / len(det)

scenes = timing["scenes"]
for i, sc in enumerate(scenes):
    start = max(0.0, sc["from"] - (1.0 if i else 0.0))
    end = min(TOTAL, sc["to"] + 1.0)
    n = int((end - start) * SR); t = np.arange(n) / SR
    fade = 2.0 if i else 0.02
    shape = np.minimum(1, t / fade) * np.minimum(1, (n / SR - t) / 2.0)
    chord = CHORDS[i % len(CHORDS)]
    pad = sum(voice(hz(m), n, (-7, 0, 6)) for m in chord) / len(chord)
    bass = np.sin(2 * np.pi * hz(chord[0] - 12) * t) * 0.35
    sig = sosfilt(LP, (pad + bass) * shape)
    i0 = int(start * SR)
    L[i0:i0 + n] += sig * 0.95; R[i0:i0 + n] += np.roll(sig, int(0.011 * SR)) * 0.95   # a little width

mix = np.stack([L, R], 1)
fo = int(2.5 * SR); mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
mix *= 10 ** (-3 / 20) / np.max(np.abs(mix))
os.makedirs(os.path.join(base, "music"), exist_ok=True)
out = os.path.join(base, "music", film + ".wav")
wavfile.write(out, SR, (mix * 32767).astype(np.int16))
print(f"{out}: {TOTAL:.1f} s, {len(scenes)} chords, peak -3 dBFS")
