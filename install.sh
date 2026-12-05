#!/usr/bin/env bash
# Video Studio: one-command install of every tool, skill and kit, then opens the course in your browser.
#
#   git clone https://github.com/Habibeprojects/video-studio-kit.git ~/video-studio && bash ~/video-studio/install.sh
#
# Update later:   cd ~/video-studio && git pull && bash install.sh
# Options:
#   --no-voice     skip the free Kokoro voice + PANNs "ears" (about 700 MB of models)
#   --no-models    skip the whisper model download (it downloads on first use instead)
#   --copy         copy skills into ~/.claude/skills instead of linking them (links follow `git pull`)
#   --no-claude-md do not add the studio note to ~/.claude/CLAUDE.md
#   --no-open      do not open the course at the end
# Safe to run again: every step skips what is already in place. macOS (Apple silicon or Intel) first; Linux mostly works.
set -uo pipefail

STUDIO="$(cd "$(dirname "$0")" && pwd)"
VOICE=1 MODELS=1 COPY=0 CLAUDEMD=1 OPEN=1
for a in "$@"; do case "$a" in
  --no-voice) VOICE=0 ;; --no-models) MODELS=0 ;; --copy) COPY=1 ;; --no-claude-md) CLAUDEMD=0 ;; --no-open) OPEN=0 ;;
  -h|--help) sed -n 2,13p "$0"; exit 0 ;;
  *) echo "unknown option: $a (see --help)"; exit 2 ;;
esac; done

B=$'\033[1m'; G=$'\033[32m'; Y=$'\033[33m'; R=$'\033[31m'; N=$'\033[0m'
step() { printf "\n${B}==> %s${N}\n" "$*"; }
ok()   { printf "  ${G}ok${N}    %s\n" "$*"; }
warn() { printf "  ${Y}warn${N}  %s\n" "$*"; WARNS+=("$*"); }
fail() { printf "  ${R}fail${N}  %s\n" "$*"; FAILS+=("$*"); }
have() { command -v "$1" >/dev/null 2>&1; }
WARNS=(); FAILS=()
OS="$(uname -s)"; ARCH="$(uname -m)"
case "$ARCH" in arm64|aarch64) FARCH=arm64 ;; x86_64|amd64) FARCH=amd64 ;; *) FARCH="$ARCH" ;; esac
TOOLS="$STUDIO/tools"
mkdir -p "$TOOLS/bin" "$TOOLS/models" "$TOOLS/node"
export PATH="$HOME/.local/bin:$HOME/.cargo/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"

printf "${B}Video Studio installer${N}  (%s %s)\nfolder: %s\n" "$OS" "$ARCH" "$STUDIO"

# ---------------------------------------------------------------- 1. Homebrew (macOS) and Node.js
step "1/9 Node.js 18+ (renders pages with Playwright)"
node_ok() { have node && node -e 'process.exit(+process.versions.node.split(".")[0]>=18?0:1)' 2>/dev/null; }
if node_ok; then ok "node $(node -v)"
else
  if [ "$OS" = Darwin ] && ! have brew; then
    echo "  Homebrew is missing; installing it (it asks for your Mac password once)."
    /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)" || true
    [ -x /opt/homebrew/bin/brew ] && eval "$(/opt/homebrew/bin/brew shellenv)"
    [ -x /usr/local/bin/brew ] && eval "$(/usr/local/bin/brew shellenv)"
  fi
  if have brew; then brew install node || true
  elif have apt-get; then sudo apt-get update -y && sudo apt-get install -y nodejs npm || true
  fi
  node_ok && ok "node $(node -v)" || fail "Node.js 18+ not installed: get it from https://nodejs.org and run this again"
fi

# ---------------------------------------------------------------- 2. ffmpeg with libass + drawtext
step "2/9 ffmpeg + ffprobe (with subtitles and drawtext filters)"
ff_ok() { [ -x "$1" ] || return 1; local f; f="$("$1" -hide_banner -filters 2>/dev/null)"; [[ "$f" == *" subtitles "* && "$f" == *" drawtext "* ]]; }
if ff_ok "$TOOLS/bin/ffmpeg" && [ -x "$TOOLS/bin/ffprobe" ]; then ok "already in tools/bin"
else
  sysff="$(command -v ffmpeg || true)"; sysfp="$(command -v ffprobe || true)"
  if [ -n "$sysff" ] && [ -n "$sysfp" ] && ff_ok "$sysff"; then
    ln -sf "$sysff" "$TOOLS/bin/ffmpeg"; ln -sf "$sysfp" "$TOOLS/bin/ffprobe"; ok "using $sysff"
  else
    # static release build (ffmpeg.martin-riedl.de, GPL, includes libass + freetype)
    case "$OS" in Darwin) fos=macos ;; Linux) fos=linux ;; *) fos="" ;; esac
    page="$(curl -fsSL --max-time 30 https://ffmpeg.martin-riedl.de/ 2>/dev/null || true)"
    rel="$(printf "%s" "$page" | grep -oE "/download/$fos/$FARCH/[0-9]+_[0-9]+\.[0-9.]+/ffmpeg\.zip" | head -1 | sed 's#/ffmpeg.zip##')"
    if [ -n "$fos" ] && [ -n "$rel" ]; then
      tmp="$(mktemp -d)"
      for t in ffmpeg ffprobe; do
        curl -fsSL -o "$tmp/$t.zip" "https://ffmpeg.martin-riedl.de$rel/$t.zip" \
          && curl -fsSL -o "$tmp/$t.zip.sha256" "https://ffmpeg.martin-riedl.de$rel/$t.zip.sha256" || true
        want="$(awk '{print $1}' "$tmp/$t.zip.sha256" 2>/dev/null)"
        got="$( (shasum -a 256 "$tmp/$t.zip" 2>/dev/null || sha256sum "$tmp/$t.zip") | awk '{print $1}')"
        if [ -n "$want" ] && [ "$want" = "$got" ]; then unzip -oq "$tmp/$t.zip" -d "$tmp/x" && mv -f "$tmp/x/$t" "$TOOLS/bin/$t" && chmod +x "$TOOLS/bin/$t"
        else warn "$t download checksum did not match; skipped"; fi
      done
      rm -rf "$tmp"
      [ "$OS" = Darwin ] && xattr -dr com.apple.quarantine "$TOOLS/bin" 2>/dev/null
    fi
    if ! ff_ok "$TOOLS/bin/ffmpeg" && have brew; then
      brew install ffmpeg || true
      ff_ok "$(command -v ffmpeg)" && ln -sf "$(command -v ffmpeg)" "$TOOLS/bin/ffmpeg" && ln -sf "$(command -v ffprobe)" "$TOOLS/bin/ffprobe"
    fi
    ff_ok "$TOOLS/bin/ffmpeg" && ok "$("$TOOLS/bin/ffmpeg" -version | head -1 | cut -c1-60)" \
      || fail "no ffmpeg with subtitles + drawtext: put one in tools/bin and run again"
  fi
fi

# ---------------------------------------------------------------- 3. uv + Python 3.12 venv
step "3/9 Python 3.12 video tools (faster-whisper, yt-dlp, scenedetect, auto-editor, mediapipe, opencv)"
if ! have uv; then curl -LsSf https://astral.sh/uv/install.sh | sh >/dev/null 2>&1 || true; fi
PY="$TOOLS/venv/bin/python"
if have uv; then
  [ -x "$PY" ] || uv venv "$TOOLS/venv" --python 3.12 --quiet || true
  if [ -x "$PY" ]; then
    if "$PY" -c "import faster_whisper, cv2, mediapipe, scenedetect" 2>/dev/null; then ok "venv ready"
    else
      uv pip install --python "$PY" -r "$TOOLS/requirements.lock.txt" --quiet \
        || uv pip install --python "$PY" -r "$TOOLS/requirements.txt" --quiet || true
      "$PY" -c "import faster_whisper, cv2, mediapipe, scenedetect" 2>/dev/null && ok "venv ready" || fail "Python packages did not install (see the lines above)"
    fi
  else fail "could not create tools/venv"; fi
else fail "uv not installed: see https://docs.astral.sh/uv/ and run again"; fi

# ---------------------------------------------------------------- 4. Playwright + Chromium
step "4/9 Playwright + Chromium (renders film pages to frames)"
if have npm; then
  [ -f "$TOOLS/node/package.json" ] || echo '{"name":"studio-node","private":true}' > "$TOOLS/node/package.json"
  [ -d "$TOOLS/node/node_modules/playwright" ] || npm install --prefix "$TOOLS/node" --silent --no-fund --no-audit playwright@1.63.0 >/dev/null 2>&1 || true
  if [ -d "$TOOLS/node/node_modules/playwright" ]; then
    node "$TOOLS/node/node_modules/playwright/cli.js" install chromium >/dev/null 2>&1 \
      && ok "playwright $(node -p "require('$TOOLS/node/node_modules/playwright/package.json').version") + chromium" \
      || fail "Chromium download failed: run  node tools/node/node_modules/playwright/cli.js install chromium"
  else fail "npm install playwright failed"; fi
  step "5/9 Motion libraries (anime.js, Motion, three.js, Lottie, Konva, two.js, Proton, gifenc)"
  if [ -d "$TOOLS/motion-libs/node_modules/three" ]; then ok "already installed"
  else (cd "$TOOLS/motion-libs" && npm ci --silent --no-fund --no-audit >/dev/null 2>&1) && ok "installed" || warn "motion-libs npm install failed (only needed for 3D/particle/Lottie shots)"; fi
else fail "npm missing (comes with Node.js)"; step "5/9 Motion libraries"; warn "skipped: no npm"; fi

# ---------------------------------------------------------------- 6. Rhubarb lip sync
step "6/9 Rhubarb Lip Sync 1.14 (talking Fenn)"
rb="$(ls "$TOOLS"/rhubarb/*/rhubarb 2>/dev/null | head -1)"
if [ -n "$rb" ]; then ok "already installed"
else
  case "$OS" in Darwin) rz=macOS ;; Linux) rz=Linux ;; *) rz="" ;; esac
  if [ -n "$rz" ]; then
    tmp="$(mktemp -d)"
    curl -fsSL -o "$tmp/r.zip" "https://github.com/DanielSWolf/rhubarb-lip-sync/releases/download/v1.14.0/Rhubarb-Lip-Sync-1.14.0-$rz.zip" \
      && mkdir -p "$TOOLS/rhubarb" && unzip -oq "$tmp/r.zip" -d "$TOOLS/rhubarb" && ok "installed" || warn "Rhubarb download failed (only the Fenn talking-head step needs it)"
    rm -rf "$tmp"; [ "$OS" = Darwin ] && xattr -dr com.apple.quarantine "$TOOLS/rhubarb" 2>/dev/null
  else warn "Rhubarb: no build for $OS"; fi
fi

# ---------------------------------------------------------------- 7. Models: whisper, Kokoro voice, PANNs ears
step "7/9 Models and data (whisper small.en, free Kokoro voice, PANNs ears, prompt vault)"
export HF_HOME="$TOOLS/models"
if [ "$MODELS" = 1 ] && [ -x "$PY" ]; then
  "$PY" -c "from faster_whisper import WhisperModel; WhisperModel('small.en', device='cpu', compute_type='int8')" >/dev/null 2>&1 \
    && ok "whisper small.en" || warn "whisper model download failed (it retries on first use)"
else ok "whisper: skipped (downloads on first use)"; fi
if [ "$VOICE" = 1 ] && [ -x "$PY" ]; then
  if "$PY" -c "import kokoro_onnx, librosa, panns_inference" 2>/dev/null; then :; else
    uv pip install --python "$PY" --quiet kokoro-onnx soundfile librosa panns_inference torch || true; fi
  mkdir -p "$TOOLS/models/kokoro" "$HOME/panns_data"
  K=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
  [ -s "$TOOLS/models/kokoro/kokoro-v1.0.onnx" ] || curl -fL --progress-bar -o "$TOOLS/models/kokoro/kokoro-v1.0.onnx" "$K/kokoro-v1.0.onnx" || true
  [ -s "$TOOLS/models/kokoro/voices-v1.0.bin" ]  || curl -fL --progress-bar -o "$TOOLS/models/kokoro/voices-v1.0.bin" "$K/voices-v1.0.bin" || true
  [ -s "$HOME/panns_data/Cnn14_mAP=0.431.pth" ] || curl -fL --progress-bar -o "$HOME/panns_data/Cnn14_mAP=0.431.pth" "https://zenodo.org/record/3987831/files/Cnn14_mAP%3D0.431.pth?download=1" || true
  [ -s "$HOME/panns_data/class_labels_indices.csv" ] || curl -fsSL -o "$HOME/panns_data/class_labels_indices.csv" "http://storage.googleapis.com/us_audioset/youtube_corpus/v1/csv/class_labels_indices.csv" || true
  "$PY" -c "import kokoro_onnx, librosa, panns_inference" 2>/dev/null && [ -s "$TOOLS/models/kokoro/kokoro-v1.0.onnx" ] \
    && ok "Kokoro voice + ears ready" || warn "voice/ears incomplete: run  bash tools/setup_ears_voice.sh"
else ok "voice/ears: skipped (--no-voice)"; fi
V="$STUDIO/skills/prompt-vault/scripts/vault.py"
if [ -d "$STUDIO/skills/prompt-vault/data/awesome-seedance" ]; then ok "prompt vault ready"
else python3 "$V" fetch >/dev/null 2>&1 && ok "prompt vault: 3 prompt libraries fetched" || warn "prompt vault fetch failed: run  python3 skills/prompt-vault/scripts/vault.py fetch"; fi

# ---------------------------------------------------------------- 8. Skills into ~/.claude/skills
step "8/9 Skills -> ~/.claude/skills"
SK="$HOME/.claude/skills"; mkdir -p "$SK"
BK="$HOME/.claude/skills-backup/$(date +%Y%m%d-%H%M%S)"
n=0
for d in "$STUDIO"/skills/*/; do
  s="$(basename "$d")"; dest="$SK/$s"
  if [ -L "$dest" ] && [ "$(readlink "$dest")" = "${d%/}" ]; then n=$((n+1)); continue; fi
  if [ -e "$dest" ] || [ -L "$dest" ]; then
    if [ -L "$dest" ] && case "$(readlink "$dest")" in *"elhabib OS/library"*) true ;; *) false ;; esac; then
      ok "$s: kept your library link"; n=$((n+1)); continue; fi
    mkdir -p "$BK" && mv "$dest" "$BK/$s"
  fi
  if [ "$COPY" = 1 ]; then cp -R "${d%/}" "$dest"; else ln -s "${d%/}" "$dest"; fi
  n=$((n+1))
done
ok "$n skills $( [ "$COPY" = 1 ] && echo copied || echo linked )"
[ -d "$BK" ] && warn "older copies of replaced skills saved in $BK"

if [ "$CLAUDEMD" = 1 ]; then
  CM="$HOME/.claude/CLAUDE.md"; touch "$CM"
  tmp="$(mktemp)"; awk '/<!-- video-studio:start -->/{skip=1} !skip{print} /<!-- video-studio:end -->/{skip=0}' "$CM" > "$tmp" && cat "$tmp" > "$CM"; rm -f "$tmp"
  cat >> "$CM" <<EOF
<!-- video-studio:start -->
## Video studio
The video studio is installed at \`$STUDIO\`. When a skill says \`animation videos/\` or "the studio", it means this
folder. Before any video tool: \`source "$STUDIO/tools/env.sh"\`. Check tools: \`bash "$STUDIO/tools/doctor.sh"\`.
New video: \`bash "$STUDIO/tools/new_project.sh" "<name>"\`. Start every video request with the \`video-director\` skill.
Course: \`$STUDIO/course/index.html\`.
<!-- video-studio:end -->
EOF
  ok "studio note added to ~/.claude/CLAUDE.md"
fi

# ---------------------------------------------------------------- 9. Check
step "9/9 Doctor"
bash "$TOOLS/doctor.sh" || true

printf "\n${B}Done.${N}\n"
[ ${#WARNS[@]} -gt 0 ] && { printf "${Y}Warnings:${N}\n"; printf "  - %s\n" "${WARNS[@]}"; }
[ ${#FAILS[@]} -gt 0 ] && { printf "${R}Needs you:${N}\n"; printf "  - %s\n" "${FAILS[@]}"; }
cat <<EOF

Next:
  cd "$STUDIO" && source tools/env.sh
  bash tools/new_project.sh "my-first-film"
  Then ask Claude Code: "use video-director: <what you want>"
Course: $STUDIO/course/index.html
EOF

if [ "$OPEN" = 1 ] && [ -f "$STUDIO/course/index.html" ]; then
  if [ "$OS" = Darwin ]; then open "$STUDIO/course/index.html" 2>/dev/null
  elif have xdg-open; then xdg-open "$STUDIO/course/index.html" >/dev/null 2>&1 &
  fi
fi
exit 0
