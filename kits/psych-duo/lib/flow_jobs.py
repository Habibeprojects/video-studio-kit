"""Writes <reel>/flow_jobs.json: one Flow video scene per script line, sized to the voiced line, ready to pass as
`scenes` to the flow MCP's flow_generate (agent step). Needs voiceover/words.js (run the voice step first) so each clip
is long enough for its line; without it, durations come from a 2.6 words/s estimate.
Run: python -I flow_jobs.py <reel folder>"""
import json, math, os, re, sys

base = os.path.abspath(sys.argv[1])
S = json.load(open(os.path.join(base, "script.json"), encoding="utf-8"))
chars = S["characters"]
style = S["style"]
wj = os.path.join(base, "voiceover", "words.js")
durs = {}
if os.path.exists(wj):
    T = json.loads(re.search(r"window\.TIMING=(\{.*\});", open(wj).read(), re.S).group(1))
    lines = T["lines"]
    for i, ln in enumerate(lines):
        end = lines[i + 1]["s"] if i + 1 < len(lines) else ln["e"] + 0.9
        durs[ln["id"]] = end - ln["s"]
scenes = []
for ln in S["lines"]:
    d = durs.get(ln["id"], len(ln["text"].split()) / 2.6)
    # clips play up to 1.7x faster in compose, so a clip of ceil(d*1.2) s covers the line with room for the action
    sec = int(min(8, max(3, math.ceil(d * 1.2))))
    scenes.append({
        "type": "video", "model": "Omni 1.2 Flash", "aspect_ratio": "9:16", "duration": sec, "resolution": "720p",
        "max_credits": 25, "reference_images": [f"asset:{c['name']}" for c in chars if c["name"] in ln["shot"]] or [f"asset:{chars[0]['name']}"],
        "prompt": " ".join(f"{c['name']} is {c['short']}." for c in chars if c["name"] in ln["shot"]) + f" {ln['shot']} Style: {style}. Sound: {ln.get('sound', 'quiet room tone')}.",
    })
json.dump(scenes, open(os.path.join(base, "flow_jobs.json"), "w"), indent=1)
cost = sum(3 * s["duration"] for s in scenes)
print(f"{len(scenes)} scenes, about {cost} Flow credits at 720p (3 per second) -> flow_jobs.json")
for s, ln in zip(scenes, S["lines"]): print(f"  {ln['id']}: {s['duration']} s")
