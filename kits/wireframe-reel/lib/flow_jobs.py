"""Flow jobs for a wireframe reel, from script.json. Pass the printed file's "scenes" to the flow MCP's flow_generate.
  images: one 16:9 picture per visual that has a "picture" (free)           -> flow_images.json
  clips:  one 4 s Omni 1.2 Flash 720p clip per visual, first frame = art/<visual or from>.jpg (~12 credits each)
          "still": true -> last frame = first frame (keeps still subjects still); "end": "<visual>" -> last frame =
          that picture (a transition); a visual that already has clips/<visual>.mp4 is skipped (reuse beats a spend)
Run: python -I flow_jobs.py <reel folder> images|clips"""
import json, os, sys

STYLE = ("Glowing white wireframe 3D object made of thin bright lines on pure black, black and white only, soft bloom, "
         "fine light particles, centred, lots of black space, 16:9. No text, no letters, no logos.")
MOTION = "Black and white, glowing white lines on pure black, soft bloom, fine particles. Silent."

if len(sys.argv) < 3 or sys.argv[2] not in ("images", "clips"):
    sys.exit("usage: python -I flow_jobs.py <reel folder> images|clips")
base, mode = os.path.abspath(sys.argv[1]), sys.argv[2]
S = json.load(open(os.path.join(base, "script.json"), encoding="utf-8"))
seen, lines = set(), []
for ln in S["lines"]:
    if ln["visual"] not in seen:
        seen.add(ln["visual"]); lines.append(ln)

if mode == "images":
    todo = [ln for ln in lines if ln.get("picture") and not ln.get("from")]
    missing = [ln["id"] for ln in lines if not ln.get("picture") and not ln.get("from")]
    if missing:
        sys.exit(f"lines without a picture prompt (add \"picture\" or \"from\"): {', '.join(missing)}")
    scenes = [{"type": "image", "aspect_ratio": "16:9", "prompt": f"{ln['picture'].rstrip('.')}. {S.get('style', STYLE)}"} for ln in todo]
    out = {"order": [ln["visual"] for ln in todo], "scenes": scenes}
    json.dump(out, open(os.path.join(base, "flow_images.json"), "w"), indent=1)
    print(f"{len(scenes)} pictures, free (Flow images) -> flow_images.json; order: {' '.join(out['order'])}")
else:
    art = lambda v: os.path.join(base, "art", v + ".jpg")
    todo, errs = [], []
    for ln in lines:
        if os.path.exists(os.path.join(base, "clips", ln["visual"] + ".mp4")) or ln.get("clip") is False:
            continue
        src = art(ln.get("from") or ln["visual"])
        if not os.path.exists(src): errs.append(f"{ln['id']}: no picture {os.path.relpath(src, base)}")
        if not ln.get("motion"): errs.append(f"{ln['id']}: no \"motion\" prompt")
        if ln.get("end") and not os.path.exists(art(ln["end"])): errs.append(f"{ln['id']}: no end picture art/{ln['end']}.jpg")
        todo.append((ln, src))
    if errs:
        sys.exit("cannot write clip jobs:\n  " + "\n  ".join(errs) + "\nrun `reel.sh art` first, or add the missing fields")
    scenes = []
    for ln, src in todo:
        sc = {"type": "video", "model": "Omni 1.2 Flash", "duration": 4, "resolution": "720p", "aspect_ratio": "16:9",
              "max_credits": 15, "retries": 0, "first_frame": src,
              "prompt": f"{ln['motion'].rstrip('.')}. {'Static camera. ' if ln.get('still') else ''}{MOTION}"}
        if ln.get("still"): sc["last_frame"] = src
        if ln.get("end"): sc["last_frame"] = art(ln["end"])
        scenes.append(sc)
    out = {"order": [ln["visual"] for ln, _ in todo], "scenes": scenes}
    json.dump(out, open(os.path.join(base, "flow_clips.json"), "w"), indent=1)
    print(f"{len(scenes)} clips x ~12 credits = ~{12 * len(scenes)} Flow credits (cap {15 * len(scenes)}) -> flow_clips.json")
    print("order: " + " ".join(out["order"]))
