#!/usr/bin/env bash
# Wireframe reel kit (format of The Flint Mind: glowing white wireframe objects in a 16:9 box on black, small pinned
# 2-line title, phrase captions, calm woman narrator with echo, drone bed). Proven on mindset-page/reel-a (3 Dec 2026).
#   bash reel.sh new <page folder> <reel>          -> <page>/<reel>/ with script.json, index.html, folders
#   bash reel.sh images <reel>                     -> flow_images.json (free 16:9 pictures, one per visual)
#   bash reel.sh art <reel> <flow out dir> <n>     copy scene-<n>.jpeg.. into art/<visual>.jpg (order of flow_images.json)
#   bash reel.sh clip-jobs <reel>                  -> flow_clips.json (4 s Omni 1.2 Flash 720p, ~12 credits each)
#   bash reel.sh clips <reel> <flow out dir> <n>   copy scene-<n>.mp4.. into clips/<visual>.mp4, black and white,
#                                                  2 fps sheets + out/clip_sheets.png
#   bash reel.sh voice <reel> <take.mp3>           atempo to ~150 wpm, crisp chain + echo, word times, drone bed, levels
#   bash reel.sh check <reel>                      voice pace/pitch/synth + unmatched words
#   bash reel.sh film <reel>                       page layer (Chromium: TERMINAL PANEL only) then compose
#   bash reel.sh compose <reel>                    pictures + page + voice + bed -> out/<reel>.mp4 + _preview-720.mp4
#   bash reel.sh review <reel>                     out/review/contact.png (12 frames) + ears on the final file
set -e
KIT="$(cd "$(dirname "$0")" && pwd)"; STUDIO="$(cd "$KIT/../.." && pwd)"
source "$STUDIO/tools/env.sh" >/dev/null
export HF_HUB_OFFLINE=1
ff() { "$FFMPEG" -nostdin -v error -y "$@"; }
cmd="$1"
need() { [ -n "$1" ] || { sed -n 4,15p "$0"; exit 1; }; }
if [ "$cmd" != new ] && [ -n "$2" ]; then R="$(cd "$2" && pwd)"; NAME="$(basename "$R")"; fi
script_js() { python3 -c "import json;open('$R/script.js','w').write('window.SCRIPT='+json.dumps(json.load(open('$R/script.json')))+';\n')"; }
copy_scenes() {   # $1 order file, $2 flow dir, $3 first scene number, $4 ext, $5 dest dir, $6 per-file command
  local n="$3"
  for v in $(python3 -c "import json;print(' '.join(json.load(open('$1'))['order']))"); do
    f="$2/scene-$(printf %02d "$n").$4"
    if [ -f "$f" ]; then "$6" "$f" "$5/$v"; echo "$v <- $(basename "$f")"; else echo "$v: MISSING $f"; fi
    n=$((n+1))
  done
}
case "$cmd" in
  new)
    need "$3"; P="$(cd "$2" && pwd)"; D="$P/$3"
    [ -e "$D" ] && { echo "exists: $D (pick another name)"; exit 1; }
    mkdir -p "$D/art" "$D/clips" "$D/voiceover" "$D/music" "$D/out"
    cp "$KIT/template/script.json" "$KIT/template/index.html" "$D/"; cp -R "$KIT/template/node_modules" "$D/"
    echo "new reel: $D -> write script.json (title, lines: id, visual, text, picture, motion), then: reel.sh images" ;;
  images) need "$R"; python -I "$KIT/lib/flow_jobs.py" "$R" images ;;
  clip-jobs) need "$R"; python -I "$KIT/lib/flow_jobs.py" "$R" clips ;;
  art)
    need "$4"; cpimg() { cp "$1" "$2.jpg"; }
    copy_scenes "$R/flow_images.json" "$3" "$4" jpeg "$R/art" cpimg ;;
  clips)
    need "$4"; mkdir -p "$R/out"
    bw() { ff -i "$1" -vf "hue=s=0" -an -c:v libx264 -crf 16 -pix_fmt yuv420p "$2.mp4"
           ff -i "$2.mp4" -vf "fps=2,scale=320:-1,tile=8x1" -frames:v 1 "${2}_sheet_2fps.png"; }
    copy_scenes "$R/flow_clips.json" "$3" "$4" mp4 "$R/clips" bw
    python -I -c "
import glob,os,sys
from PIL import Image, ImageDraw
fs=sorted(glob.glob('$R/clips/*_sheet_2fps.png'))
if not fs: sys.exit('no sheets')
ims=[Image.open(f) for f in fs]; w=max(i.width for i in ims); h=sum(i.height+28 for i in ims)
o=Image.new('RGB',(w,h),'black'); d=ImageDraw.Draw(o); y=0
for f,i in zip(fs,ims): d.text((6,y+6),os.path.basename(f).replace('_sheet_2fps.png',''),fill='white'); o.paste(i,(0,y+28)); y+=i.height+28
o.save('$R/out/clip_sheets.png'); print('-> out/clip_sheets.png (%d clips, rows in alphabetical order)'%len(fs))" ;;
  voice)
    need "$3"; mkdir -p "$R/voiceover"; TAKE="$3"
    python -I "$STUDIO/tools/ears.py" "$TAKE" --json "$R/voiceover/take.ears.json" >/dev/null 2>&1
    TEMPO=$(python -I -c "import json;w=json.load(open('$R/voiceover/take.ears.json'))['wpm_while_speaking'];print(round(max(0.75,min(1.0,150/w)),3))")
    echo "take read at $(python -I -c "import json;print(round(json.load(open('$R/voiceover/take.ears.json'))['wpm_while_speaking']))") wpm -> atempo $TEMPO"
    ff -i "$TAKE" -af "atempo=$TEMPO,highpass=f=90,equalizer=f=250:t=q:w=1:g=-2,equalizer=f=3200:t=q:w=1.2:g=5,equalizer=f=7000:t=q:w=1:g=3,acompressor=threshold=0.08:ratio=3:attack=5:release=120,aecho=0.8:0.6:45|100|180|300:0.16|0.09|0.05|0.06" -ar 48000 -ac 1 "$R/voiceover/voice.wav"
    python -I "$KIT/lib/align_voice.py" "$R" 2>&1 | grep -v -E "ctranslate|telemetry" | tail -1
    python -I "$KIT/lib/make_drone.py" "$R" | tail -1
    ff -i "$R/voiceover/voice.wav" -af "loudnorm=I=-16:TP=-1.5:LRA=11" -ar 48000 "$R/voiceover/voice_n.wav" && mv "$R/voiceover/voice_n.wav" "$R/voiceover/voice.wav"
    ff -i "$R/music/bed.wav" -af "loudnorm=I=-17:TP=-3:LRA=7" -ar 48000 "$R/music/bed_n.wav" && mv "$R/music/bed_n.wav" "$R/music/bed.wav"
    echo "levels: voice -16 LUFS, bed -17 LUFS -> next: reel.sh check, then reel.sh film (terminal panel)" ;;
  check)
    need "$R"; python -I "$STUDIO/tools/ears.py" "$R/voiceover/voice.wav" --json "$R/voiceover/voice.ears.json" >/dev/null 2>&1
    python -I -c "
import json,re
d=json.load(open('$R/voiceover/voice.ears.json')); h=dict(d['heard_whole_track'])
T=json.loads(re.search(r'window\.TIMING=(\{.*\});',open('$R/voiceover/words.js').read(),re.S).group(1))
long=[(l['id'],round(l['e']-l['s'],1)) for l in T['lines'] if l['e']-l['s']>5.5]
wpm=d['wpm_while_speaking']; ok=140<=wpm<=160
print('voice %.1f s, %d wpm while speaking (target 145-155) %s, pitch %s Hz, synth %.2f (voice track; reel A 0.08, final mix ~0: judge it in review), pauses>0.35s %d'%(d['duration_s'],wpm,'OK' if ok else 'OFF',d['voice_pitch_median_hz'],h.get('Speech synthesizer',0),d['pauses_over_0_35s']))
print('lines over 5.5 s (split into a/b shots, the reference cuts every ~4 s): %s'%(long or 'none'))" ;;
  film)
    need "$R"; script_js; cd "$R"
    node "$HOME/.claude/skills/explainer-video/scripts/motion_render.mjs" --url "file://$R/index.html" --out "$R/out/page.mp4"
    bash "$KIT/reel.sh" compose "$R" ;;
  compose)
    need "$R"; script_js; [ -f "$R/out/page.mp4" ] || { echo "no out/page.mp4: run reel.sh film in the terminal panel first"; exit 1; }
    python -I "$KIT/lib/build_pictures.py" "$R"
    DUR=$("$FFPROBE" -v error -show_entries format=duration -of csv=p=0 "$R/out/page.mp4")
    ff -i "$R/out/page.mp4" -i "$R/out/pictures.mp4" -i "$R/voiceover/voice.wav" -i "$R/music/bed.wav" -filter_complex \
      "[0:v]format=gbrp[p];[1:v]format=gbrp[q];[p][q]blend=all_mode=lighten,format=yuv420p[v];[2:a]apad[vo];[3:a][vo]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.84[a]" \
      -map "[v]" -map "[a]" -c:v libx264 -crf 17 -pix_fmt yuv420p -c:a aac -b:a 192k -t "$DUR" "$R/out/$NAME.mp4"
    ff -i "$R/out/$NAME.mp4" -vf scale=720:-2 -c:v libx264 -crf 24 -c:a aac -b:a 128k -movflags +faststart "$R/out/${NAME}_preview-720.mp4"
    echo "done -> out/$NAME.mp4 (+ _preview-720.mp4)" ;;
  review)
    need "$R"; mkdir -p "$R/out/review"; F="$R/out/$NAME.mp4"
    DUR=$("$FFPROBE" -v error -show_entries format=duration -of csv=p=0 "$F")
    ff -i "$F" -vf "fps=12/$DUR,scale=270:-1,tile=6x2" -frames:v 1 "$R/out/review/contact.png"
    python -I "$STUDIO/tools/ears.py" "$F" --json "$R/out/review/$NAME.ears.json" >/dev/null 2>&1
    python -I -c "
import json;d=json.load(open('$R/out/review/$NAME.ears.json'));h=dict(d['heard_whole_track'])
print('final %.1f s, %d wpm, pauses %d, synth %.2f, top tags: %s'%(d['duration_s'],d['wpm_while_speaking'],d['pauses_over_0_35s'],h.get('Speech synthesizer',0),', '.join(k for k,_ in d['heard_whole_track'][:5])))"
    "$FFMPEG" -nostdin -i "$F" -af ebur128 -f null - 2>&1 | grep -E " I: " | tail -1 | sed 's/^ */loudness /' || true
    echo "-> out/review/contact.png" ;;
  *) sed -n 4,15p "$0" ;;
esac
