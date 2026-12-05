#!/usr/bin/env bash
# Fenn explainer kit (Andi-style vertical: pinned title, one animated card per line, word captions, talking Fenn).
#   bash explainer.sh new <name>                 -> <studio>/<name>/ with script.json (example cards) and film/ page
#   bash explainer.sh voice-file <reel> <take.mp3> ElevenLabs take (agent downloads it) -> -16 LUFS, word times, page data
#   bash explainer.sh voice-free <reel>          free Kokoro am_puck + chain I instead
#   bash explainer.sh lipsync <reel>             Rhubarb (macOS) + mascot presenter -> lipsync/fenn.mp4
#   bash explainer.sh stills <reel>              check frames + text-size check   [terminal panel: Chromium]
#   bash explainer.sh page <reel>                film/out/page.mp4                [terminal panel: Chromium]
#   bash explainer.sh compose <reel>             out/<name>.mp4 (page + Fenn circle + voice + soft pad)
#   bash explainer.sh check <reel>               voice pace / naturalness
set -e
KIT="$(cd "$(dirname "$0")" && pwd)"; STUDIO="$(cd "$KIT/../.." && pwd)"
source "$STUDIO/tools/env.sh" >/dev/null
export HF_HUB_OFFLINE=1
S="$HOME/.claude/skills/explainer-video/scripts"
RH="${RHUBARB:-$STUDIO/tools/rhubarb-mac/Rhubarb-Lip-Sync-1.14.0-macOS/rhubarb}"
cmd="$1"; R="$2"
[ "$cmd" != new ] && [ -n "$R" ] && R="$(cd "$R" && pwd)"
after_voice() {
  python -I "$KIT/lib/align_voice.py" "$R" 2>&1 | grep -v -E "ctranslate|telemetry" | tail -1
  python -I "$KIT/lib/build_page_data.py" "$R"
  python3 -c "
import json,re,os;src=open('$R/film/words.js').read();L=json.loads(re.search(r'window\.LINES=(\[.*?\]);',src,re.S).group(1));T=float(re.search(r'window\.TOTAL=([\d.]+)',src).group(1))
sc=[{'from':0.0,'to':L[1]['s']}]+[{'from':L[i]['s'],'to':(L[i+1]['s'] if i+1<len(L) else T)} for i in range(1,len(L))]
os.makedirs('$R/music',exist_ok=True);json.dump({'total':T,'scenes':sc},open('$R/music/reel.timing.json','w'))"
  python -I "$KIT/lib/make_pad.py" "$R" reel | tail -1
}
case "$cmd" in
  new)
    D="$STUDIO/$2"; [ -e "$D" ] && { echo "exists: $D (pick another name)"; exit 1; }
    mkdir -p "$D/film/out" "$D/film/img" "$D/voiceover" "$D/lipsync" "$D/music" "$D/out"
    cp "$KIT/template/script.json" "$D/script.json"; cp "$KIT/page/index.html" "$D/film/"; cp -R "$KIT/page/fonts" "$D/film/"
    cp -R "$STUDIO/kits/_shared/node_modules" "$D/film/node_modules"
    echo "new explainer: $D -> write script.json (title, lines with text + card); put strip images in film/img/" ;;
  voice-file)
    "$FFMPEG" -v error -y -i "$3" -af "highpass=f=60,loudnorm=I=-16:TP=-1.5:LRA=11" -ar 48000 -ac 1 "$R/voiceover/voice.wav"; after_voice ;;
  voice-free)
    python -I "$STUDIO/tools/kokoro_tts.py" --script "$R/script.json" --voice am_puck --speed 1.02 --pause 0.42 --inner 0.25 | tail -1
    "$FFMPEG" -v error -y -i "$R/voiceover/voice.wav" -af "highpass=f=60,equalizer=f=150:t=q:w=1:g=3,equalizer=f=2500:t=q:w=1.5:g=2,acompressor=threshold=0.08:ratio=3,aecho=0.8:0.65:50|110|190|320:0.18|0.10|0.06|0.08,loudnorm=I=-16:TP=-1.5:LRA=11" -ar 48000 "$R/voiceover/v.wav" && mv "$R/voiceover/v.wav" "$R/voiceover/voice.wav"; after_voice ;;
  lipsync)
    "$FFMPEG" -v error -y -i "$R/voiceover/voice.wav" -ac 1 -ar 16000 "$R/lipsync/voice16.wav"
    python3 -c "import json;print(' '.join(l['text'] for l in json.load(open('$R/script.json'))['lines']))" > "$R/lipsync/dialog.txt"
    "$RH" -q -f json --dialogFile "$R/lipsync/dialog.txt" -o "$R/lipsync/cues.json" "$R/lipsync/voice16.wav"
    python -I "$STUDIO/mascot/tools/presenter.py" --kit "$STUDIO/mascot/presenter/kit" --audio "$R/voiceover/voice.wav" --cues "$R/lipsync/cues.json" --out "$R/lipsync/fenn.mp4" --fps 30 --size 720 | tail -1
    python3 -c "
from PIL import Image, ImageDraw
m=Image.new('L',(408,408),0); ImageDraw.Draw(m).ellipse((0,0,407,407),fill=255); m.save('$R/lipsync/mask408.png')" ;;
  stills) T=$(python3 -c "import re;print(re.search(r'window\.TOTAL=([\d.]+)',open('$R/film/words.js').read()).group(1))")
    ST=$(python3 -c "t=$T;print(','.join(str(round(x,1)) for x in [0.8]+[t*k/12 for k in range(1,12)]))")
    cd "$R/film" && node "$S/motion_render.mjs" --url "file://$R/film/index.html" --stills "$ST" --out "$R/film/out/stills" ;;
  page) cd "$R/film" && node "$S/motion_render.mjs" --url "file://$R/film/index.html" --out "$R/film/out/page.mp4" ;;
  compose)
    D=$("$FFPROBE" -v error -show_entries format=duration -of csv=p=0 "$R/film/out/page.mp4"); FO=$(python3 -c "print(round($D-1.6,2))")
    "$FFMPEG" -v error -y -i "$R/film/out/page.mp4" -i "$R/lipsync/fenn.mp4" -i "$R/lipsync/mask408.png" -i "$R/voiceover/voice.wav" -i "$R/music/reel.wav" \
      -filter_complex "[1:v]crop=600:600:60:0,scale=408:408,format=yuva420p[f];[2:v]format=gray[m];[f][m]alphamerge[fc];[0:v][fc]overlay=x=616:y=1396:eof_action=pass,format=yuv420p[v];[4:a]volume=0.16,afade=t=out:st=$FO:d=1.6[b];[3:a]apad[vo];[vo][b]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.9[a]" \
      -map "[v]" -map "[a]" -t "$D" -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart "$R/out/$(basename "$R").mp4"
    echo "done -> $R/out/$(basename "$R").mp4" ;;
  check)
    python -I "$STUDIO/tools/ears.py" "$R/voiceover/voice.wav" --json "$R/voiceover/ears.json" >/dev/null 2>&1
    python3 -c "
import json;d=json.load(open('$R/voiceover/ears.json'));h=dict(d['heard_whole_track'])
n=sum(len(l['text'].split()) for l in json.load(open('$R/script.json'))['lines'])
print('voice: %.1f s, %d words, %d wpm overall (target 140-165), synth %.2f (lower = more natural; Jake ~0.30)'%(d['duration_s'],n,n/d['duration_s']*60,h.get('Speech synthesizer',0)))" ;;
  *) sed -n 2,11p "$0" ;;
esac
