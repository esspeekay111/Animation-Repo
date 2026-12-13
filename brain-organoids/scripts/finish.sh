#!/bin/sh
# Final assembly once out/video.mp4 exists (scripts/render.mjs):
#   score -> mix (voice on top, music ducked) -> master to -14 LUFS / -1 dBTP -> final MP4.
set -e
cd "$(dirname "$0")/.."
LIB=${LIB:-$HOME/lemo-opuscar}
[ -s out/score.wav ] || "$LIB/.venv/bin/python" scripts/score.py
python3 scripts/mix.py
python3 scripts/master.py out/video.mp4 out/brain_organoids_final.mp4 out/mix.wav
cp out/brain_organoids_final.mp4 brain_organoids.mp4
echo "final: brain_organoids.mp4"
