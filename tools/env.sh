# Video studio tools. Use from any project in this folder:   source "<studio>/tools/env.sh"
# Puts ffmpeg/ffprobe, the Python video tools (faster-whisper, yt-dlp, scenedetect, auto-editor, mediapipe, opencv)
# and Playwright on hand. Nothing here is a secret; voice keys stay in your own shell environment.
STUDIO_TOOLS="$(cd "$(dirname "${BASH_SOURCE[0]:-${(%):-%x}}")" && pwd)"
export STUDIO="$(dirname "$STUDIO_TOOLS")"
export PATH="$STUDIO_TOOLS/bin:$STUDIO_TOOLS/venv/bin:$PATH"
export FFMPEG="$STUDIO_TOOLS/bin/ffmpeg"
export FFPROBE="$STUDIO_TOOLS/bin/ffprobe"
export STUDIO_PYTHON="$STUDIO_TOOLS/venv/bin/python"
export PLAYWRIGHT_MODULE="$STUDIO_TOOLS/node/node_modules/playwright/index.mjs"
# whisper and other model downloads stay inside the studio
export HF_HOME="$STUDIO_TOOLS/models"
export MPLCONFIGDIR="$STUDIO_TOOLS/.cache/matplotlib"
mkdir -p "$HF_HOME" "$MPLCONFIGDIR" 2>/dev/null
# Rhubarb lip sync: installer puts it in tools/rhubarb/, older setups in tools/rhubarb-mac/
for _rb in "$STUDIO_TOOLS"/rhubarb/*/rhubarb "$STUDIO_TOOLS"/rhubarb-mac/*/rhubarb; do [ -x "$_rb" ] && { export RHUBARB="$_rb"; break; }; done; unset _rb
