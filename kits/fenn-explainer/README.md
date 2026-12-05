# Fenn explainer kit

Vertical explainer: pinned 2-line title, one animated card per spoken line, word-by-word captions with the spoken word
boxed, Fenn the fox (= Habib) talking in a circle bottom-right. Format learned from Andi Xiong's agent reels; our own
look (navy + Fenn orange) and story. Proven on `agent-trend-scan/` and rebuilt with this kit as `fenn-kit-test/`
(2 Dec 2026). Run from the studio root.

| Step | Who | Command / tool |
|---|---|---|
| 1. New | kit | `bash kits/fenn-explainer/explainer.sh new <name>` -> `<name>/script.json` (the example reel's cards) + `film/` page |
| 2. Script + cards | Claude + Habib | `title` (2 lines), `lines[]`: `text` + `card` (types below); every number from a data file named in BRIEF.md |
| 3. Voice | ElevenLabs connector | `creative_generate_speech`, voice **Jake** `CDdUdrzh7qrDE2xpRZyQ`, eleven_v4, 2 takes, the whole script as one prompt; `creative_get_generations` -> curl the better take to `<name>/voiceover/eleven/take.mp3` |
| 3b. | kit | `explainer.sh voice-file <name> <take.mp3>` (or `voice-free <name>` = Kokoro am_puck, no credits): word times, page data, pad. It prints every card trigger word that is not in its line: fix them, run again |
| 4. Fenn | kit | `explainer.sh lipsync <name>` (Rhubarb macOS + `mascot/tools/presenter.py`) |
| 5. Check | kit | `explainer.sh stills <name>` **in the terminal panel** (Chromium): look at `film/out/stills/stills-sheet.png`; text floor must pass |
| 6. Film | kit | `explainer.sh page <name>` (terminal panel), then `explainer.sh compose <name>` -> `out/<name>.mp4` |

## Card types (strict: these keys, nothing else is read)
Every card: `type`, `icon` (1-2 chars), `name`, `sub`, `check` (green tick). Trigger words must be words of the line.
- `number`: `from`, `steps: [{to, word, until?}]`, `prefix`, `suffix`, `decimals`, `label_top`, `label`, `badge`, `bar`,
  `options: [{text, word}]` (tiles that light up), `tiles: {n, fill_word, until}` (fill) or `{n, fade_word, keep_ratio}` (filter).
- `rows`: `from_word`, `rows: [{text, status, word?, hot_word?}]`, `hot: {text, status, exit_word}` (slides out),
  `more: {text, word}`, `counter: {to, word, label}`. Fits 5 rows + counter, or 3 rows + hot row + counter.
- `compare`: `left`, `right`, `stamp: {text, word}`.
- `strip`: `images` (4 files in `film/img/`, 9:16), `word`, `chip: {text, word}`.
- `receipt`: `items: [[label, value]]`, `total: [label, value]`, `show_word`, `button: {text, travel_word, press_word}`.
- `cta`: `label`, `word`.

Measured: Jake raw scores 0.30 "speech synthesizer" (Kokoro am_puck 0.415 after the house chain). Number words that
whisper writes as digits get interpolated times; bind reveals to plain words next to them ("pulled", "left").
