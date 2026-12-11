#!/bin/sh
# Picture: renders the film one shot at a time into out/chunks/NN.mp4, then joins them losslessly into out/video.mp4.
# A finished chunk is kept, so an interrupted render picks up at the first missing shot.
#   LIB=~/lemo-opuscar sh render.sh            (on a machine without a GPU: LEMO_ANGLE=swiftshader sh render.sh)
#   SS=2 (supersampling), WK=4 (browser workers), FPS=60
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
LIB=${LIB:-$HOME/lemo-opuscar}
FPS=${FPS:-60}; SS=${SS:-2}; WK=${WK:-4}
mkdir -p "$HERE/out/chunks"
cd "$LIB"
set -- 0 6.25 10 15 22.5 27.5 31.25 33.75 38.75 46.25 52.5     # shot boundaries (story.js), all whole frames at 60 fps
prev=$1; shift; i=1; : > "$HERE/out/chunks/list.txt"
for c in "$@"; do
  f=$(printf 'chunk_%02d.mp4' $i)
  if [ ! -s "$HERE/out/chunks/$f" ]; then
    echo "shot $i: $prev..$c s"
    node core/render/video.mjs "$HERE" --fps "$FPS" --workers "$WK" --size 1080x1920 --q "ss=$SS&from=$prev&to=$c" --out "$HERE/out/chunks/$f"
  fi
  echo "file '$f'" >> "$HERE/out/chunks/list.txt"
  prev=$c; i=$((i + 1))
done
(cd "$HERE/out/chunks" && ffmpeg -v error -y -f concat -safe 0 -i list.txt -c copy ../video.mp4)
echo "picture: $HERE/out/video.mp4"
