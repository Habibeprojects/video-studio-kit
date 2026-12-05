"""Free local voice (Kokoro v1.0 via kokoro-onnx, Apache-2.0 model; no API key, no account).
Audition:  python -I tools/kokoro_tts.py --audition "text" --voices bm_george,bm_lewis,am_onyx --out <dir> [--speed 0.9]
Script:    python -I tools/kokoro_tts.py --script <reel>/script.json --voice bm_george [--speed 0.9] [--pause 0.75]
           -> <reel>/voiceover/voice.wav (lines joined with a pause; sentence ends inside a line get --inner pause)
Names: write [Ourika](/uːɹˈiːkɐ/) in the text to give a word its IPA (script_tts.json).
Setup once: bash tools/setup_ears_voice.sh"""
import json, os, re, sys
import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models", "kokoro")
k = Kokoro(os.path.join(ROOT, "kokoro-v1.0.onnx"), os.path.join(ROOT, "voices-v1.0.bin"))
a = sys.argv
opt = lambda n, d=None: a[a.index(n) + 1] if n in a else d
speed = float(opt("--speed", "1.0"))

MARK = re.compile(r"\[([^\]]+)\]\(/([^/]+)/\)")   # [Ourika](/uːɹˈiːkɐ/) = say this word with this IPA

def say(text, voice):
    lang = "en-gb" if voice.startswith("b") else "en-us"
    if MARK.search(text):   # hand IPA for names; the rest phonemized as usual
        out, pos = [], 0
        for m in MARK.finditer(text):
            if text[pos:m.start()].strip(): out.append(k.tokenizer.phonemize(text[pos:m.start()], lang))
            out.append(m.group(2)); pos = m.end()
        if text[pos:].strip(): out.append(k.tokenizer.phonemize(text[pos:], lang))
        ph = " ".join(out).replace(" ,", ",").replace(" .", ".")
        s, sr = k.create(ph, voice=voice, speed=speed, lang=lang, is_phonemes=True)
    else:
        s, sr = k.create(text, voice=voice, speed=speed, lang=lang)
    # trim leading/trailing silence so pauses are ours
    nz = np.where(np.abs(s) > 0.01)[0]
    return (s[max(0, nz[0] - 800): nz[-1] + 1600] if len(nz) else s), sr

if "--audition" in a:
    out = opt("--out", "."); os.makedirs(out, exist_ok=True)
    for v in opt("--voices").split(","):
        s, sr = say(opt("--audition"), v)
        f = os.path.join(out, f"{v}_s{speed}.wav"); sf.write(f, s, sr); print(f, round(len(s) / sr, 2), "s")
elif "--script" in a:
    sp = opt("--script"); base = os.path.dirname(os.path.abspath(sp))
    script = json.load(open(sp, encoding="utf-8"))
    pause, inner = float(opt("--pause", "0.75")), float(opt("--inner", "0.45"))
    parts, sr = [], 24000
    for i, ln in enumerate(script["lines"]):
        sents = [s for s in re.split(r"(?<=[.?!])\s+", ln["text"]) if s]
        for j, s in enumerate(sents):
            audio, sr = say(s, opt("--voice"))
            parts.append(audio)
            if j < len(sents) - 1:
                parts.append(np.zeros(int(inner * sr)))
        if i < len(script["lines"]) - 1:
            parts.append(np.zeros(int(pause * sr)))
    y = np.concatenate(parts).astype(np.float32)
    os.makedirs(os.path.join(base, "voiceover"), exist_ok=True)
    f = os.path.join(base, "voiceover", "voice.wav"); sf.write(f, y, sr)
    print(f, round(len(y) / sr, 2), "s, voice", opt("--voice"), "speed", speed)
