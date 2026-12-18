#!/bin/bash
# After a shot finishes rendering: encode it to a high-quality segment and push it, so a
# reclaimed machine loses at most one shot. usage: checkpoint.sh <shot> <first frame> <end frame>
set -u
HERE="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$HERE/segments"
/usr/local/bin/ffmpeg -hide_banner -loglevel error -y -framerate 30 -start_number "$2" -i "$HERE/render/frames/%05d.png" \
  -frames:v $(( $3 - $2 )) -c:v libx264 -preset slow -crf 14 -pix_fmt yuv420p "$HERE/segments/$1.mp4"
cd "$HERE" && git add "segments/$1.mp4" && git commit -q -m "Mouse civilization: rendered shot $1

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01XVbvVeBxMsL6qQKtrTptvZ" -- "segments/$1.mp4" && \
for i in 1 2 3 4; do git push -q origin claude/festive-franklin-zq0b5e && break; sleep $((i * 8)); done
echo "checkpoint $1 $(du -h "$HERE/segments/$1.mp4" | cut -f1)"
