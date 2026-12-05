"""Replace the estimated timing with real word times from the voice track.
Transcribes voiceover/voice.wav with the cached faster-whisper model, matches the spoken words to script.json in order,
and writes voiceover/words.js (script spelling, spoken times). Prints any script word it could not match.
Run (studio venv, offline): HF_HUB_OFFLINE=1 python -I align_voice.py <reel folder>"""
import json, os, re, subprocess, sys
import numpy as np
from difflib import SequenceMatcher
from faster_whisper import WhisperModel

base = sys.argv[1]
script = json.load(open(os.path.join(base, "script.json"), encoding="utf-8"))
wav = os.path.join(base, "voiceover", "voice.wav")
pcm = subprocess.run([os.environ["FFMPEG"], "-v", "error", "-i", wav, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                     capture_output=True, check=True).stdout
x = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768
segs, _ = WhisperModel("small.en", device="cpu", compute_type="int8").transcribe(x, word_timestamps=True, language="en")
spoken = [(w.start, w.end, w.word.strip()) for s in segs for w in s.words]
norm = lambda w: re.sub(r"[^a-z0-9']", "", w.lower().replace("’", "'"))

sw = [(li, w) for li, ln in enumerate(script["lines"]) for w in ln["text"].split()]
a = [norm(w) for _, w in sw]; b = [norm(w[2]) for w in spoken]
times = [None] * len(sw)
for blk in SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
    for k in range(blk.size):
        times[blk.a + k] = spoken[blk.b + k][:2]
# fill unmatched words between their neighbours
missing = [sw[i][1] for i, t in enumerate(times) if t is None]
for i, t in enumerate(times):
    if t is None:
        prev = next((times[j][1] for j in range(i - 1, -1, -1) if times[j]), 0.0)
        nxt = next((times[j][0] for j in range(i + 1, len(times)) if times[j]), prev + .4)
        times[i] = (prev, max(prev + .1, min(nxt, prev + .4)))
words = [{"w": w, "s": round(t[0], 2), "e": round(t[1], 2)} for (li, w), t in zip(sw, times)]
lines = []
for li, ln in enumerate(script["lines"]):
    idx = [i for i, (l, _) in enumerate(sw) if l == li]
    lines.append({"id": ln["id"], "s": words[idx[0]]["s"], "e": words[idx[-1]]["e"]})
total = round(len(x) / 16000 + 2.4, 2)
open(os.path.join(base, "voiceover", "words.js"), "w", encoding="utf-8").write(
    "// Real word times from voiceover/voice.wav (align_voice.py).\nwindow.TIMING=" +
    json.dumps({"estimated": False, "total": total, "lines": lines, "words": words}) + ";\n")
print(f"{len(words)} script words, {len(missing)} unmatched {missing[:12]}; total {total} s")
