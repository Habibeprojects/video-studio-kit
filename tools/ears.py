"""Ears for Claude: describe what a video or audio file sounds like, with local free models (no API keys).
- PANNs Cnn14 (AudioSet, 527 classes): what is heard (speech type, instruments, music genre, mood), for the whole
  track and for the music-only moments between spoken words.
- faster-whisper word times: where the voice is, words per minute, pauses.
- librosa: tempo, musical key, spectral balance; voice pitch.
Usage (studio venv; models offline): HF_HUB_OFFLINE=1 python -I tools/ears.py <file> [--json out.json]
Setup once: bash tools/setup_ears_voice.sh"""
import json, os, subprocess, sys
import numpy as np

path = sys.argv[1]
out_json = sys.argv[sys.argv.index("--json") + 1] if "--json" in sys.argv else None
FF = os.environ.get("FFMPEG", "ffmpeg")

def load(sr):
    pcm = subprocess.run([FF, "-v", "error", "-i", path, "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(pcm, np.int16).astype(np.float32) / 32768

x16 = load(16000)
dur = len(x16) / 16000
# 1. where the voice is
words = []
try:
    from faster_whisper import WhisperModel
    segs, _ = WhisperModel("small.en", device="cpu", compute_type="int8").transcribe(x16, word_timestamps=True, language="en")
    words = [(w.start, w.end, w.word.strip()) for s in segs for w in s.words]
except Exception as e:
    print("whisper unavailable:", e)
speech_mask = np.zeros(int(dur * 100) + 1, bool)
for s, e, _ in words:
    speech_mask[int(s * 100):int(e * 100) + 1] = True
gaps = []
t = 0
while t < len(speech_mask):
    if not speech_mask[t]:
        u = t
        while u < len(speech_mask) and not speech_mask[u]:
            u += 1
        if (u - t) / 100 >= .35:
            gaps.append((t / 100 + .08, u / 100 - .08))
        t = u
    else:
        t += 1

# 2. what is heard (PANNs)
x32 = load(32000)
tags_all, tags_gaps = [], []
try:
    from panns_inference import AudioTagging, labels
    at = AudioTagging(checkpoint_path=os.path.expanduser("~/panns_data/Cnn14_mAP=0.431.pth"), device="cpu")
    def tag(sig, k=15):
        if len(sig) < 32000:
            return []
        p, _ = at.inference(sig[None, :])
        idx = np.argsort(p[0])[::-1][:k]
        return [(labels[i], round(float(p[0][i]), 3)) for i in idx]
    tags_all = tag(x32)
    gap_sig = np.concatenate([x32[int(a * 32000):int(b * 32000)] for a, b in gaps if b > a]) if gaps else np.zeros(0)
    tags_gaps = tag(gap_sig)
except Exception as e:
    print("PANNs unavailable:", e)

# 3. musical facts
mus = {}
try:
    import librosa
    y = x32 if not gaps else np.concatenate([x32[int(a * 32000):int(b * 32000)] for a, b in gaps if b > a])
    y = y if len(y) > 32000 * 3 else x32
    tempo, _ = librosa.beat.beat_track(y=x32, sr=32000)
    chroma = librosa.feature.chroma_cqt(y=y, sr=32000).mean(1)
    major = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
    minor = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
    names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    best = max(((np.corrcoef(np.roll(prof, k), chroma)[0, 1], f"{names[k]} {kind}") for prof, kind in ((major, "major"), (minor, "minor")) for k in range(12)))
    S = np.abs(librosa.stft(y, n_fft=4096)) ** 2
    f = librosa.fft_frequencies(sr=32000, n_fft=4096)
    band = lambda lo, hi: float(S[(f >= lo) & (f < hi)].sum() / S.sum())
    mus = {"tempo_bpm": round(float(np.atleast_1d(tempo)[0]), 1), "key_estimate": best[1], "key_confidence": round(float(best[0]), 2),
           "music_energy_share": {"sub<60Hz": round(band(0, 60), 3), "bass60-250": round(band(60, 250), 3), "mids250-2k": round(band(250, 2000), 3),
                                  "highs2k-8k": round(band(2000, 8000), 3), "air>8k": round(band(8000, 16000), 3)},
           "music_brightness_hz": round(float(librosa.feature.spectral_centroid(y=y, sr=32000).mean()), 0)}
    if words:
        v = np.concatenate([x16[int(s * 16000):int(e * 16000)] for s, e, _ in words])
        f0 = librosa.yin(v, fmin=50, fmax=300, sr=16000)
        mus["voice_pitch_median_hz"] = round(float(np.median(f0)), 1)
        mus["voice_brightness_hz"] = round(float(librosa.feature.spectral_centroid(y=v, sr=16000).mean()), 0)
except Exception as e:
    print("librosa unavailable:", e)

speak = (words[-1][1] - words[0][0]) if words else 0
res = {"file": os.path.basename(path), "duration_s": round(dur, 2), "words": len(words),
       "wpm_while_speaking": round(len(words) / (speak / 60), 1) if speak else None,
       "first_word_s": round(words[0][0], 2) if words else None, "pauses_over_0_35s": len(gaps),
       "heard_whole_track": tags_all, "heard_between_words_music_bed": tags_gaps, **mus}
print(json.dumps(res, indent=1))
if out_json:
    json.dump(res, open(out_json, "w"), indent=1)
