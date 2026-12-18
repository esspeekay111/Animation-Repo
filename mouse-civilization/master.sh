#!/bin/bash
# The final master: every shot's checkpoint segment (segments/<shot>.mp4, written as each shot finishes
# rendering) joined in shot order, with the mixed sound (audio/out/master.wav), the English subtitles burned
# in, and a fade to black at the end. 1080x1920, 30 fps.
#   bash master.sh            -> out/mouse_civilization_1080x1920.mp4
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "$HERE"
FF=/usr/local/bin/ffmpeg
mkdir -p out
LIST=$(mktemp)
python3 - "$LIST" <<'PY'
import json, os, sys
shots = json.load(open('render/shots.json'))
missing = [s['id'] for s in shots if not os.path.exists(f"segments/{s['id']}.mp4")]
if missing:
    sys.exit('not rendered yet: ' + ', '.join(missing))
open(sys.argv[1], 'w').write(''.join(f"file '{os.path.abspath('segments/' + s['id'] + '.mp4')}'\n" for s in shots))
PY
DUR=$(python3 -c "import sys; sys.path.insert(0, 'blender'); import beats; print(beats.DURATION)")
FADE=$(python3 -c "print(round($DUR - 0.9, 2))")
$FF -hide_banner -loglevel error -y -f concat -safe 0 -i "$LIST" -i audio/out/master.wav \
  -vf "subtitles=subtitles/mouse.ass,fade=t=out:st=$FADE:d=0.9" -af "afade=t=out:st=$FADE:d=0.9" \
  -t "$DUR" -r 30 -c:v libx264 -preset slow -crf 16 -pix_fmt yuv420p -c:a aac -b:a 256k -movflags +faststart \
  out/mouse_civilization_1080x1920.mp4
rm -f "$LIST"
ffprobe -v error -show_entries stream=width,height,r_frame_rate:format=duration -of default=nw=1 out/mouse_civilization_1080x1920.mp4
