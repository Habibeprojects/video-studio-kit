#!/usr/bin/env bash
# Palette reel kit ("2 colours look clean, the 3rd gets remembered": 3 brands, colours sampled from a real photo,
# concept site builds in a browser window, eyedropper, accent lands, Comment-keyword CTA). From palette-reels/v3.
#   bash reel.sh new <name>                    -> palette-reels/<name>/ (palettes.json, script.json, reel/, site/stage.js)
#   bash reel.sh sample <img> u,v u,v u,v      hex at each point + contrast ratios (pick = the same u,v)
#   bash reel.sh voice-free <reel> [voice]     Kokoro (am_puck) from script_tts.json or script.json, chain, word times
#   bash reel.sh voice-file <reel> <take.mp3>  ElevenLabs take instead (Jake), same chain and word times
#   bash reel.sh check <reel>                  palettes.json vs spoken words, sites, photos, accent contrast
#   bash reel.sh stills <reel> 3.4 9.5 ...     single frames -> out/stills/          [TERMINAL PANEL: Chromium]
#   bash reel.sh render <reel> [version]       all frames + encode + music cut       [TERMINAL PANEL: Chromium]
#   bash reel.sh shoot <reel>                  finished sites 1440x900 -> freebie/img [TERMINAL PANEL: Chromium]
#   bash reel.sh review <reel> [version]       out/review/contact.png + loudness
set -e
KIT="$(cd "$(dirname "$0")" && pwd)"; STUDIO="$(cd "$KIT/../.." && pwd)"
source "$STUDIO/tools/env.sh" >/dev/null
export HF_HUB_OFFLINE=1
ff() { "$FFMPEG" -nostdin -v error -y "$@"; }
cmd="$1"
usage() { sed -n 4,13p "$0"; exit 1; }
if [ "$cmd" != new ] && [ "$cmd" != sample ] && [ -n "$2" ]; then R="$(cd "$2" && pwd)"; NAME="$(basename "$R")"; fi
chain() {   # house chain used on v2/v3: warm, light room, -16 LUFS; then word times
  ff -i "$R/voiceover/$1" -af "highpass=f=60,equalizer=f=150:t=q:w=1:g=3,equalizer=f=2500:t=q:w=1.5:g=2,acompressor=threshold=0.08:ratio=3,aecho=0.8:0.65:50|110|190|320:0.18|0.10|0.06|0.08,loudnorm=I=-16:TP=-1.5:LRA=11" -ar 48000 "$R/voiceover/v.wav"
  mv "$R/voiceover/v.wav" "$R/voiceover/voice.wav"
  python -I "$STUDIO/kits/fenn-explainer/lib/align_voice.py" "$R" 2>&1 | grep -v -E "ctranslate|telemetry" | tail -1
  echo "-> voiceover/voice.wav + words.js; next: reel.sh check $R"
}
case "$cmd" in
  new)
    [ -n "$2" ] || usage; D="$STUDIO/palette-reels/$2"
    [ -e "$D" ] && { echo "exists: $D (pick another name)"; exit 1; }
    mkdir -p "$D/site/img" "$D/voiceover" "$D/out" "$D/freebie"
    cp -R "$KIT/template/reel" "$D/"; cp "$KIT/template/palettes.json" "$KIT/template/script.json" "$D/"
    cp "$KIT/template/site/stage.js" "$KIT/template/site/example-mamounia.html" "$D/site/"
    echo "new reel: $D -> BRIEF facts + sources, photos in site/img, script.json, palettes.json, one site/<brand>.html per section" ;;
  sample) [ -n "$3" ] || usage; python -I "$KIT/lib/palette_tools.py" sample "${@:2}" ;;
  voice-free)
    [ -n "$R" ] || usage; S="$R/script_tts.json"; [ -f "$S" ] || S="$R/script.json"
    python -I "$STUDIO/tools/kokoro_tts.py" --script "$S" --voice "${3:-am_puck}" --speed 1.02 --pause 0.42 --inner 0.25 2>&1 | tail -1
    chain voice.wav ;;
  voice-file)
    [ -n "$3" ] || usage; mkdir -p "$R/voiceover"; ff -i "$3" -ar 48000 -ac 1 "$R/voiceover/take.wav"; chain take.wav ;;
  check) [ -n "$R" ] || usage; python -I "$KIT/lib/palette_tools.py" check "$R" ;;
  stills) [ -n "$3" ] || usage; node "$KIT/lib/render.mjs" "$R" stills "${@:3}" ;;
  shoot) [ -n "$R" ] || usage; node "$KIT/lib/render.mjs" "$R" shoot ;;
  render)
    [ -n "$R" ] || usage; V="${3:-$NAME}"
    python -I "$KIT/lib/palette_tools.py" check "$R"
    node "$KIT/lib/render.mjs" "$R" frames
    D=$(python -I -c "import json,re;t=json.loads(re.search(r'TIMING=(\{.*\});',open('$R/voiceover/words.js').read(),re.S).group(1));c=[l for l in t['lines'] if l['id']=='cta'][0];print(round(c['e']+1.4,1))")
    OUT="$R/out/palette-reel $V 1080x1920.mp4"
    ff -framerate 30 -i "$R/out/frames/f%04d.png" -i "$R/voiceover/voice.wav" \
      -filter_complex "[1:a]apad,atrim=0:$D,loudnorm=I=-14:TP=-1.5:LRA=7[a]" -map 0:v -map "[a]" \
      -c:v libx264 -pix_fmt yuv420p -crf 17 -preset slow -r 30 -c:a aac -b:a 192k -t "$D" -movflags +faststart "$OUT"
    # music cut: licensed "Arabic Trap Beat" (vaitsez, Pixabay licence), low under the voice, ducked, faded out
    M="${PALETTE_MUSIC:-$STUDIO/website-reels/assets/music/vaitsez-arabic-trap-beat-620133.mp3}"
    [ -f "$M" ] || { echo "done: $OUT, $D s (no music cut: set PALETTE_MUSIC=<your licensed mp3>)"; exit 0; }
    FO=$(python3 -c "print(round($D-1.2,2))")
    ff -i "$OUT" -ss 24.8 -i "$M" -filter_complex \
      "[1:a]volume=0.08,afade=t=out:st=$FO:d=1.2,atrim=0:$D[m];[0:a]asplit[v1][v2];[m][v1]sidechaincompress=threshold=0.05:ratio=6:attack=20:release=300[md];[v2][md]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=7[a]" \
      -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -t "$D" -movflags +faststart "$R/out/palette-reel $V music 1080x1920.mp4"
    echo "done: $OUT (+ music cut), $D s" ;;
  review)
    [ -n "$R" ] || usage; V="${3:-$NAME}"; F="$R/out/palette-reel $V 1080x1920.mp4"; mkdir -p "$R/out/review"
    DUR=$("$FFPROBE" -v error -show_entries format=duration -of csv=p=0 "$F")
    ff -i "$F" -vf "fps=12/$DUR,scale=270:-1,tile=6x2" -frames:v 1 "$R/out/review/contact.png"
    echo "$DUR s"; "$FFMPEG" -nostdin -i "$F" -af ebur128 -f null - 2>&1 | grep -E " I: " | tail -1 | sed 's/^ */loudness /' || true
    echo "-> out/review/contact.png" ;;
  *) usage ;;
esac
