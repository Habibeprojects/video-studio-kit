"""Writes <reel>/film/script.js (SCRIPT) and <reel>/film/words.js (WORDS, LINES, TOTAL) from script.json and the
aligned voice (voiceover/words.js). Checks that every card trigger word is a word of its line and prints each miss:
a miss still renders (the reveal falls back to the line start) but is usually a typo.
Run: python -I build_page_data.py <reel folder>"""
import json, os, re, sys

base = os.path.abspath(sys.argv[1])
S = json.load(open(os.path.join(base, "script.json"), encoding="utf-8"))
norm = lambda w: re.sub(r"[^a-z0-9$]", "", str(w).lower())
problems = 0
KEYS = ("word", "until", "from_word", "hot_word", "exit_word", "show_word", "travel_word", "press_word", "fill_word", "fade_word")
def triggers(o):
    if isinstance(o, dict):
        for k, v in o.items():
            if k in KEYS and isinstance(v, str): yield k, v
            else: yield from triggers(v)
    elif isinstance(o, list):
        for v in o: yield from triggers(v)
for ln in S["lines"]:
    words = {norm(w) for w in ln["text"].split()}
    for k, v in triggers(ln.get("card", {})):
        if norm(v) not in words:
            problems += 1; print(f"  {ln['id']}: card {k} '{v}' is not a word of the line")
T = json.loads(re.search(r"window\.TIMING=(\{.*\});", open(os.path.join(base, "voiceover", "words.js")).read(), re.S).group(1))
words, lines, k = [], [], 0
for ln in S["lines"]:
    n = len(ln["text"].split()); ws = T["words"][k:k + n]; k += n
    for w in ws: words.append({"line": ln["id"], "w": w["w"], "s": round(w["s"], 3), "e": round(w["e"], 3)})
    lines.append({"id": ln["id"], "s": round(ws[0]["s"], 3), "e": round(ws[-1]["e"], 3)})
total = round(lines[-1]["e"] + 1.6, 2)
film = os.path.join(base, "film"); os.makedirs(film, exist_ok=True)
open(os.path.join(film, "words.js"), "w").write(f"window.WORDS={json.dumps(words)};\nwindow.LINES={json.dumps(lines)};\nwindow.TOTAL={total};\n")
open(os.path.join(film, "script.js"), "w").write("window.SCRIPT=" + json.dumps(S, ensure_ascii=False) + ";\n")
print(f"page data: {len(words)} words, {len(lines)} lines, {total} s; trigger words not found: {problems}")
