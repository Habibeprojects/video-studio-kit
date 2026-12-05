# Psych duo reel kit

Two-character colour cartoon (Vex the manipulator, Pell the target), deep narrator, one lowercase word at a time in the
middle of the frame with the line's key word in amber, quiet drone bed. Format learned from Darkside Psychology
(reel 1106494248880148); our own characters, look and words. Forked from `kits/mindset-reel` on 3 Dec 2026.
Reels live in `psych-reels/<name>/`; series brief and sources in `psych-reels/BRIEF.md`.

| Step | Who | Command / tool |
|---|---|---|
| 1. New reel | kit | `bash kits/psych-duo/reel.sh new <name>` -> `psych-reels/<name>/script.json` |
| 2. Script | Claude + Habib | `lines[]`: `id`, `text`, `key` (one word of the text), `shot` (one action, name Vex/Pell); every claim sourced in BRIEF.md |
| 3. Voice | ElevenLabs connector | `creative_generate_speech`, chosen voice, eleven_v4, 2 takes -> curl to `<reel>/voiceover/eleven/take.mp3` |
| 3b. | kit | `reel.sh voice-file <reel> <take.mp3>` (or `reel.sh voice-free <reel>`) |
| 4. Check | kit | `reel.sh check <reel> [reference transcript]` |
| 5. Clips | flow MCP | Vex and Pell must exist as characters in the open Flow project; `reel.sh jobs <reel>` -> `flow_generate` with `flow_jobs.json` |
| 5b. | kit | `reel.sh clips <reel> ~/flow-mcp-out/<project>` |
| 6. Film | kit | `reel.sh compose <reel>` -> `out/<name>.mp4` |

Differences from mindset-reel: `characters[]` (a shot gets the reference image of every character it names), colour kept
(no `hue=s=0`), captions one word at a time at the centre (`\pos(540,1060)`), `key` instead of `red`.
Costs: ~380 ElevenLabs characters per take; ~100 Flow credits per reel at 720p.
