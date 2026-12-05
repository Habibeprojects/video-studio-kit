# Mindset reel kit

Black-and-white glowing line-art character, deep narrator, 2-3 word uppercase captions with one red word, quiet
drone bed. Format learned from The Mind Line (reference: `../../reference-mind-line/`); our own character and words.
Proven on `mindset-reels/promises/` (2 Dec 2026). Runs from the studio root; every step prints what it made.

| Step | Who | Command / tool |
|---|---|---|
| 1. New reel | kit | `bash kits/mindset-reel/reel.sh new <name>` -> `mindset-reels/<name>/script.json` |
| 2. Script | Claude + Habib | fill `lines[]`: `id`, `text`, `red` (one word, in the text), `shot` (one action, 3-8 s) |
| 3. Voice | ElevenLabs connector | `creative_generate_speech`, voice **Habib Mindset Narrator** `YOR8UncfiEWCc1mj1Lba`, eleven_v4, 2 takes; `creative_get_generations` -> curl the better take to `<reel>/voiceover/eleven/take.mp3` |
| 3b. | kit | `reel.sh voice-file <reel> <take.mp3>` (or `reel.sh voice-free <reel>` = Kokoro am_onyx, no credits) |
| 4. Check voice | kit | `reel.sh check <reel> [reference transcript]`: ~170 wpm, 75-90 Hz, originality PASS |
| 5. Clips | flow MCP | `reel.sh jobs <reel>` -> pass `flow_jobs.json` as `scenes` to `flow_generate` (character must exist in the open Flow project: `flow_character`) |
| 5b. | kit | `reel.sh clips <reel> ~/flow-mcp-out/<project>` (scene order = line order) |
| 6. Film | kit | `reel.sh compose <reel>` -> `out/<name>.mp4` |

Costs: voice ~350 ElevenLabs credits per 60 words per take; clips ~3 Flow credits per second (8 clips ~ 90-100).
Measured lessons: trimming the pauses made the narrator rushed (190+ wpm); the untouched take is right. Flow refused
"ties his laces in one firm pull" on policy grounds; reword and resend that one scene.
