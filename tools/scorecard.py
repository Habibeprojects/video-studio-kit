"""One-table scorecard: our reels vs a reference reel, on the measures that decided quality in the Flint Mind audit.
Picture box: fill, brightness, lit whites, motion. Sound: speech/music tags, synthetic voice, pace, voice-to-music gap.
Usage (studio venv, HF_HUB_OFFLINE=1): python -I tools/scorecard.py <reference.mp4> <ours1.mp4> [ours2.mp4 ...]"""
import os, subprocess, sys
import numpy as np
from faster_whisper import WhisperModel
from panns_inference import AudioTagging, labels

FF = os.environ["FFMPEG"]
wm = WhisperModel("small.en", device="cpu", compute_type="int8")
at = AudioTagging(checkpoint_path=os.path.expanduser("~/panns_data/Cnn14_mAP=0.431.pth"), device="cpu")
def audio(v, sr):
    return np.frombuffer(subprocess.run([FF, "-v", "error", "-i", v, "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"], capture_output=True).stdout, np.int16).astype(np.float32) / 32768
def pictures(v):
    W, H = 540, 960
    raw = subprocess.run([FF, "-v", "error", "-i", v, "-vf", f"fps=6,scale={W}:{H},format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
    f = np.frombuffer(raw, np.uint8).reshape(-1, H, W).astype(np.float32)[:, 327:631]
    g = f[f.mean((1, 2)) > 3]; lit = g > 40
    return lit.mean(), g.mean(), g[lit].mean(), np.median(np.abs(np.diff(g, axis=0)).mean((1, 2)))
def sound(v):
    x = audio(v, 16000)
    segs, _ = wm.transcribe(x, word_timestamps=True, language="en")
    w = [(a.start, a.end) for s in segs for a in s.words]
    db = lambda a, b: 20 * np.log10(np.sqrt(np.mean(x[int(a * 16000):int(b * 16000)] ** 2)) + 1e-9)
    gaps = [(w[i][1] + .35, w[i + 1][0] - .1) for i in range(len(w) - 1) if w[i + 1][0] - w[i][1] > .7]
    gap = np.median([db(a, b) for a, b in w if b - a > .15]) - (np.median([db(a, b) for a, b in gaps if b > a]) if gaps else np.nan)
    wpm = len(w) / ((w[-1][1] - w[0][0]) / 60)
    p, _ = at.inference(audio(v, 32000)[None, :]); t = lambda k: p[0][labels.index(k)]
    return t("Speech"), t("Music"), t("Ambient music"), t("Speech synthesizer"), wpm, gap
print(f"{'video':26s} {'fill':>5s} {'bright':>6s} {'whites':>6s} {'motion':>6s} | {'speech':>6s} {'music':>5s} {'ambient':>7s} {'synth':>5s} {'wpm':>5s} {'gap dB':>6s}")
for i, v in enumerate(sys.argv[1:]):
    a = pictures(v); b = sound(v)
    name = ("REF " if i == 0 else "") + os.path.basename(v)[:22]
    print(f"{name:26s} {a[0]:5.2f} {a[1]:6.1f} {a[2]:6.1f} {a[3]:6.1f} | {b[0]:6.2f} {b[1]:5.2f} {b[2]:7.3f} {b[3]:5.3f} {b[4]:5.0f} {b[5]:6.1f}")
