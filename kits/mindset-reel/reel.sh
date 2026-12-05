#!/usr/bin/env bash
# Mindset reel kit (black-and-white line-art character, deep narrator, 2-3 word captions with one red word).
#   bash reel.sh new <name>                  -> mindset-reels/<name>/ with script.json from the template
#   bash reel.sh voice-file <reel> <take.mp3>  ElevenLabs take (agent downloads it) -> trim, -16 LUFS, word times, bed
#   bash reel.sh voice-free <reel>             free Kokoro am_onyx (house chain) instead of ElevenLabs
#   bash reel.sh jobs <reel>                   flow_jobs.json for flow_generate (one clip per line, sized to the voice)
#   bash reel.sh clips <reel> <flow out dir>   copy scene-01.mp4.. into clips/<line id>.mp4 in script order
#   bash reel.sh compose <reel>                out/<name>.mp4 (clips fitted to lines, captions, voice + bed)
#   bash reel.sh check <reel> [source.txt]     pace/pitch/naturalness of the voice + originality vs a source transcript
set -e
KIT="$(cd "$(dirname "$0")" && pwd)"; STUDIO="$(cd "$KIT/../.." && pwd)"
source "$STUDIO/tools/env.sh" >/dev/null
export HF_HUB_OFFLINE=1
cmd="$1"; R="$2"
[ "$cmd" != new ] && [ -n "$R" ] && R="$(cd "$R" && pwd)"
case "$cmd" in
  new)
    D="$STUDIO/mindset-reels/$2"; [ -e "$D" ] && { echo "exists: $D (pick another name)"; exit 1; }
    mkdir -p "$D/clips" "$D/voiceover" "$D/music" "$D/out"; cp "$KIT/template/script.json" "$D/script.json"
    echo "new reel: $D  -> write script.json (lines: id, text, red, shot), then voice" ;;
  voice-file)
    mkdir -p "$R/voiceover"
    "$FFMPEG" -v error -y -i "$3" -af "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,highpass=f=40,loudnorm=I=-16:TP=-1.5:LRA=11" -ar 48000 -ac 1 "$R/voiceover/voice.wav"
    python -I "$KIT/lib/align_voice.py" "$R" 2>&1 | grep -v -E "ctranslate|telemetry" | tail -1
    python -I "$KIT/lib/make_drone.py" "$R" | tail -1
    "$FFMPEG" -v error -y -i "$R/music/bed.wav" -af "loudnorm=I=-17:TP=-3:LRA=7" -ar 48000 "$R/music/bed_n.wav" && mv "$R/music/bed_n.wav" "$R/music/bed.wav" ;;
  voice-free)
    mkdir -p "$R/voiceover"
    python -I "$STUDIO/tools/kokoro_tts.py" --script "$R/script.json" --voice am_onyx --speed 0.93 --pause 0.28 --inner 0.2 | tail -1
    "$FFMPEG" -v error -y -i "$R/voiceover/voice.wav" -af "equalizer=f=150:t=q:w=1:g=4,equalizer=f=3000:t=q:w=1.5:g=-2,lowpass=f=7000,acompressor=threshold=0.08:ratio=3,aecho=0.8:0.7:50|110|190:0.18|0.10|0.05,highpass=f=55,loudnorm=I=-16:TP=-1.5:LRA=11" -ar 48000 "$R/voiceover/v.wav" && mv "$R/voiceover/v.wav" "$R/voiceover/voice.wav"
    python -I "$KIT/lib/align_voice.py" "$R" 2>&1 | grep -v -E "ctranslate|telemetry" | tail -1
    python -I "$KIT/lib/make_drone.py" "$R" | tail -1
    "$FFMPEG" -v error -y -i "$R/music/bed.wav" -af "loudnorm=I=-17:TP=-3:LRA=7" -ar 48000 "$R/music/bed_n.wav" && mv "$R/music/bed_n.wav" "$R/music/bed.wav" ;;
  jobs) python -I "$KIT/lib/flow_jobs.py" "$R" ;;
  clips)
    mkdir -p "$R/clips"; i=1
    for id in $(python3 -c "import json;print(' '.join(l['id'] for l in json.load(open('$R/script.json'))['lines']))"); do
      f="$3/scene-$(printf %02d $i).mp4"; [ -f "$f" ] && cp "$f" "$R/clips/$id.mp4" && echo "$id <- $(basename "$f")" || echo "$id: MISSING $f"; i=$((i+1))
    done ;;
  compose) python -I "$KIT/lib/compose.py" "$R" ;;
  check)
    python -I "$STUDIO/tools/ears.py" "$R/voiceover/voice.wav" --json "$R/voiceover/ears.json" >/dev/null 2>&1
    python3 -c "
import json;d=json.load(open('$R/voiceover/ears.json'));h=dict(d['heard_whole_track'])
n=sum(len(l['text'].split()) for l in json.load(open('$R/script.json'))['lines'])
print('voice: %.1f s, %d words, %d wpm overall (target ~170), pitch %s Hz (target 75-90), synth %.2f, pauses>0.35s %d'%(d['duration_s'],n,n/d['duration_s']*60,d['voice_pitch_median_hz'],h.get('Speech synthesizer',0),d['pauses_over_0_35s']))"
    if [ -n "$3" ]; then python3 -c "import json;print('\n'.join(l['text'] for l in json.load(open('$R/script.json'))['lines']))" > "$R/script.txt"
      node "$HOME/.claude/skills/viral-patterns/scripts/originality.mjs" "$R/script.txt" "$3" | tail -1; fi ;;
  *) sed -n 2,10p "$0" ;;
esac
