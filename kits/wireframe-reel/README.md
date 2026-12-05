# Wireframe reel kit

Faceless 9:16 mindset reel in the format of The Flint Mind (reference reel 2128471297707233, measured in
`mindset-page/PROGRESS.md`): glowing white wireframe objects on black inside a 16:9 box (y 654-1263), a small 2-line
title pinned at the top all reel, phrase captions (up to 8 words) under the box, a calm woman narrator (ElevenLabs
**Eve**) at ~150 wpm with room echo, a synthesized drone with 3 soft bowl swells. Our own words and pictures; each
picture MEANS its line. Proven on `mindset-page/reel-a` (3 Dec 2026). Skill: `wireframe-reels`.

| Step | Who | Command / tool |
|---|---|---|
| 1. New reel | kit | `bash kits/wireframe-reel/reel.sh new <page folder> <reel>` |
| 2. Script | Claude + Habib | `script.json`: title + lines (id, visual, text, picture, motion); schema in the template's `note` |
| 3. Pictures (free) | kit + flow MCP | `reel.sh images <reel>` -> `flow_generate` with `flow_images.json` scenes -> `reel.sh art <reel> ~/flow-mcp-out/<project> <first scene n>` |
| 4. Clips (~12 credits each) | kit + flow MCP | `reel.sh clip-jobs <reel>` -> `flow_generate` with `flow_clips.json` scenes -> `reel.sh clips <reel> ~/flow-mcp-out/<project> <first scene n>` |
| 5. Voice | ElevenLabs connector | `creative_generate_speech`, voice Eve `G4Wh6MqJNTzYtuAeMqv5`, `eleven_v4`, whole script as plain sentences, 1 take -> save as `<reel>/voiceover/eve_take1.mp3` -> `reel.sh voice <reel> <mp3>` |
| 6. Check | kit | `reel.sh check <reel>`: 145-155 wpm, synth < 0.05, lines over 5.5 s listed |
| 7. Film | kit, terminal panel | `reel.sh film <reel>` (Chromium) -> `out/<reel>.mp4` |
| 8. Re-cut only | kit | `reel.sh compose <reel>` after changing zoom / focus_y / a clip (no Chromium) |
| 9. Review | kit | `reel.sh review <reel>` -> `out/review/contact.png`, final ears + loudness (~-12.6 LUFS on reel A) |

Costs (3 Dec 2026): pictures free; clips Omni 1.2 Flash 4 s 720p = 12 Flow credits; Eve take ~1 ElevenLabs credit
per character (~480 for an 85-word script). Reel A total: 96 Flow + 477 ElevenLabs.

Needs: `tools/env.sh` (ffmpeg, studio venv with faster-whisper, numpy, scipy, Pillow), `tools/ears.py`, the
`explainer-video` skill's `scripts/motion_render.mjs`, the Playwright shim in `template/node_modules` (points at a
playwright-core matching this Mac's Chromium), the flow MCP, the ElevenLabs connector.
