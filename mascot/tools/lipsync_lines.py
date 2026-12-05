"""Run Rhubarb Lip Sync on every voice line of a film (explainer-video layout: voiceover/timing.json + the trimmed line
WAVs vo_mix writes into voiceover/), with each line's script as the dialog file. Writes <out>/<id>.json and prints the
--cues arguments for presenter.py (each cue file placed at its line's start on the film clock).
Usage: python -I lipsync_lines.py <film dir> <out dir> [--rhubarb path/to/rhubarb.exe]"""
import json, os, subprocess, sys

film, out = sys.argv[1], sys.argv[2]
rh = sys.argv[sys.argv.index("--rhubarb") + 1] if "--rhubarb" in sys.argv else os.path.expanduser(
    "~/.claude/tools/rhubarb/Rhubarb-Lip-Sync-1.14.0-Windows/rhubarb.exe")
timing = json.load(open(os.path.join(film, "voiceover", "timing.json"), encoding="utf-8"))
os.makedirs(out, exist_ok=True)
args = []
for l in timing["lines"]:
    wav = os.path.join(film, "voiceover", f"{l['id']}.wav")
    if not os.path.exists(wav): continue
    mono, txt, js = (os.path.join(out, f"{l['id']}{s}") for s in ("_16k.wav", ".txt", ".json"))
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", wav, "-ac", "1", "-ar", "16000", mono], check=True)
    open(txt, "w", encoding="utf-8").write(l["text"])
    subprocess.run([rh, "-q", "-f", "json", "--dialogFile", txt, "-o", js, mono], check=True)
    n = len(json.load(open(js))["mouthCues"])
    print(f"{l['id']}: {n} cues at {l['start']:.2f} s", file=sys.stderr)
    args.append(f"{js}@{l['start']}")
print(" ".join(args))
