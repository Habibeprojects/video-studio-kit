#!/usr/bin/env bash
# Checks every studio tool and the video skills. Usage: bash tools/doctor.sh   (prints PASS / MISSING per line)
# Launching Chromium is checked too; inside Claude's Bash sandbox that one line fails by design (run it in a terminal).
here="$(cd "$(dirname "$0")" && pwd)"
source "$here/env.sh"
fails=0
ok() { if eval "$2" >/dev/null 2>&1; then echo "PASS     $1"; else echo "MISSING  $1  ($3)"; fails=$((fails+1)); fi; }

ok "ffmpeg"                         '"$FFMPEG" -version'                         "copy a static ffmpeg into tools/bin"
ok "ffmpeg filters: subtitles, drawtext" '"$FFMPEG" -hide_banner -filters | grep -q " subtitles " && "$FFMPEG" -hide_banner -filters | grep -q " drawtext "' "needs an ffmpeg built with libass and freetype"
ok "ffprobe"                        '"$FFPROBE" -version'                        "copy ffprobe into tools/bin"
ok "node 18+"                       'node -e "process.exit(+process.versions.node.split(\".\")[0] >= 18 ? 0 : 1)"' "install Node.js"
ok "playwright module"              'node -e "import(process.env.PLAYWRIGHT_MODULE)"' "copy playwright + playwright-core into tools/node/node_modules"
ok "python 3.12 venv"               '"$STUDIO_PYTHON" --version'                 "uv venv tools/venv --python 3.12"
ok "faster-whisper"                 '"$STUDIO_PYTHON" -c "import faster_whisper"' "uv pip install --python tools/venv/bin/python faster-whisper"
ok "mediapipe + opencv"             '"$STUDIO_PYTHON" -c "import mediapipe, cv2"' "uv pip install ... mediapipe opencv-python-headless"
ok "scenedetect"                    'scenedetect version'                       "uv pip install ... scenedetect"
ok "yt-dlp"                         'yt-dlp --version'                          "uv pip install ... yt-dlp"
ok "auto-editor"                    'auto-editor --version'                     "uv pip install ... auto-editor (first run downloads its binary)"
skills="explainer-video motion-film video-voiceover product-film-flute long-lesson-video animated-infographic-gif long-to-shorts google-flow voice-director app-demo-video linkedin-publish"
[ -d "$STUDIO/skills" ] && skills="$(ls "$STUDIO/skills")"   # the GitHub kit ships its own skills/ folder
ok "kokoro voice model"             'test -s "$STUDIO_TOOLS/models/kokoro/kokoro-v1.0.onnx" && "$STUDIO_PYTHON" -c "import kokoro_onnx, librosa, panns_inference"' "bash tools/setup_ears_voice.sh"
ok "rhubarb lip sync"               'test -x "$RHUBARB"'                           "re-run install.sh (talking Fenn only)"
ok "motion libraries"               'test -d "$STUDIO_TOOLS/motion-libs/node_modules/three"' "cd tools/motion-libs && npm ci"
for s in $skills; do
  ok "skill $s"                     "test -f \"$HOME/.claude/skills/$s/SKILL.md\"" "missing from ~/.claude/skills (run install.sh)"
done
tmpd="$(mktemp -d)"
ok "chromium renders a page (fails inside Claude's sandbox)" 'cp "$HOME/.claude/skills/animated-infographic-gif/templates/page.html" "$tmpd/p.html" && node "$HOME/.claude/skills/animated-infographic-gif/scripts/render_frames.mjs" "$tmpd/p.html" stills 0 --out "$tmpd" && test -s "$tmpd/stills/t-0.00.png"' "npx playwright install chromium-headless-shell, or run outside the sandbox"
rm -rf "$tmpd"
echo; [ "$fails" -eq 0 ] && echo "All tools ready." || echo "$fails missing."
exit "$fails"
