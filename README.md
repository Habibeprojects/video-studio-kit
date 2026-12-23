# Video Studio Kit

Everything to make narrated motion films, GIFs, reels and app demos with Claude Code: 20 video skills, the studio
tools, five reel kits, the Fenn mascot and a visual course. One command installs it all and opens the course.

## Install (one command)

```bash
git clone https://github.com/Habibeprojects/video-studio-kit.git ~/video-studio && bash ~/video-studio/install.sh
```

It takes 10 to 20 minutes the first time (about 3 GB: Python packages, Chromium, whisper and voice models). When it
finishes, the course opens in your browser.

Update later:

```bash
cd ~/video-studio && git pull && bash install.sh
```

Options: `--no-voice` (skip the free Kokoro voice and audio "ears", about 700 MB), `--no-models` (whisper downloads on
first use), `--copy` (copy skills instead of linking them), `--no-claude-md`, `--no-open`.

## What gets installed

| Part | Where | What for |
|---|---|---|
| ffmpeg + ffprobe with subtitles and drawtext | `tools/bin/` | encoding, burned captions, text |
| Python 3.12 venv: faster-whisper, yt-dlp, PySceneDetect, auto-editor, MediaPipe, OpenCV | `tools/venv/` | transcripts, word timing, cuts, shot detection |
| Playwright 1.63 + Chromium | `tools/node/` | renders film pages frame by frame |
| Motion libraries: anime.js, Motion, three.js, Lottie, Konva, two.js, Proton, gifenc | `tools/motion-libs/` | 3D, springs, particles, Lottie icons |
| Rhubarb Lip Sync 1.14 | `tools/rhubarb/` | the talking Fenn mascot |
| whisper small.en, Kokoro voice, PANNs audio tagger | `tools/models/`, `~/panns_data/` | free voice, "eyes" and "ears" checks |
| 20 skills | linked into `~/.claude/skills/` | Claude knows how to use all of the above |
| A short studio note | `~/.claude/CLAUDE.md` | tells Claude where the studio lives |

Needs: macOS (Apple silicon or Intel) or Linux, `git`, and an internet connection. Missing Homebrew, Node.js and
`uv` are installed for you (Homebrew asks for your Mac password once). Nothing asks for an API key.

## First video

```bash
cd ~/video-studio && source tools/env.sh
bash tools/doctor.sh                 # PASS / MISSING per tool and skill
bash tools/new_project.sh "my-film"  # project folder with BRIEF, TREATMENT, TIMELINE, PROGRESS
```

Then in Claude Code, inside `~/video-studio`: *"use video-director: a 30-second reel that explains X"*.
The director picks the format and one emotion, writes the brief and hands off to the right skill.

## The kits (script in, reel out)

| Kit | Makes | Start |
|---|---|---|
| `kits/mindset-reel` | black-and-white line-art mindset reel, deep narrator, red-word captions | `bash kits/mindset-reel/reel.sh new <name>` |
| `kits/fenn-explainer` | vertical explainer: pinned title, animated cards, word captions, talking Fenn | `bash kits/fenn-explainer/explainer.sh new <name>` |
| `kits/wireframe-reel` | glowing wireframe objects in a 16:9 box, calm narrator | `bash kits/wireframe-reel/reel.sh new <name>` |
| `kits/palette-reel` | three brand sites build in their own colours, eyedropper, Comment-keyword CTA | `bash kits/palette-reel/reel.sh new <name>` |
| `kits/psych-duo` | two-voice psychology reel | `bash kits/psych-duo/reel.sh new <name>` |

Each kit's script prints its full command list when run with no arguments. Steps marked "terminal panel" launch
Chromium: run them in a normal terminal, not inside Claude's sandbox.

## Rules the skills follow

- Images and video clips come from Google Flow on your own plan; the Gemini API is used for voice only.
- Real data only: every number on screen has a source.
- Claude asks before spending credits, downloading, posting or committing.
- Never overwrite a delivered file: new version name or `archive/`.

## Not included

Paid voices (ElevenLabs needs your own account), Google Flow credits, the licensed music bed for palette reels
(set `PALETTE_MUSIC=<your mp3>`), and the original client projects the skills mention as worked examples.
Manim is optional: `brew install cairo pango pkg-config && uv pip install --python tools/venv/bin/python manim`.

## Licence

MIT, see `LICENSE`. Two things are not covered: the six sound effects in `skills/explainer-video/assets/sfx/`
(non-commercial use only) and the Plus Jakarta Sans font (SIL Open Font License). Details in `THIRD_PARTY_NOTICES.md`.

## Folder map

```
install.sh        one-command install (safe to re-run)
skills/           the 20 Claude skills (linked into ~/.claude/skills)
tools/            env.sh, doctor.sh, new_project.sh, eyes.py, ears.py, kokoro_tts.py, motion-libs/
kits/             five reel kits + _shared Playwright shim
mascot/           Fenn presenter kit, mouth shapes and sheets
course/           the Video Studio Course (opens after install)
```
