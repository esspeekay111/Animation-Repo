#!/bin/sh
# One command: "Hank: The Last Donut" (2.5D Pixel Art, vertical 1080x1920, 60 fps)
#   LIB=~/lemo-opuscar sh build.sh                       voices, mix, subtitles, picture, master, poster
#   STOP_BEFORE_VIDEO=1 sh build.sh                      sound and subtitles only
#   On a machine without a GPU: LEMO_ANGLE=swiftshader sh build.sh (software WebGL, about 2 h for the picture on 4 cores)
# Needs the library's core, voice and music tiers (setup.sh deps voice music) and ffmpeg 7+.
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
LIB=${LIB:-$HOME/lemo-opuscar}; export LIB
[ -f "$LIB/core/render/video.mjs" ] || { echo "set LIB to the Lemo-Opuscar library folder"; exit 1; }
PY="$LIB/.venv/bin/python"
NAME=hank-last-donut
POSTER=25.7                                             # the light switch: the box glows like treasure
cd "$LIB"
# 1. voices (Kokoro, offline) -> voices/*.wav + voices/dur.json; the timeline the score and mix read
"$PY" core/tts/tts.py "$HERE/lines.json" "$HERE/voices"
(cd "$HERE" && node -e "import('./story.js').then(m=>console.log(JSON.stringify({DUR:m.DUR,SHOTS:m.SHOTS,T:m.T,VO:m.VO},null,1)))" > timeline.json)
# 2. score + ambience + foley + voices -> mix.wav (stems/ for checking)
"$PY" "$HERE/mix.py" "$HERE/mix.wav"
# 3. subtitles (the dialogue boxes are burned into the picture, so the file is named subtitles_en.srt)
mkdir -p "$HERE/out"
"$PY" "$HERE/subs.py" "$HERE/out/cues.json" && "$PY" core/render/srt.py "$HERE/out/cues.json" "$HERE/subtitles_en.srt"
[ -n "$STOP_BEFORE_VIDEO" ] && { echo "stopped before the picture"; exit 0; }
# 4. picture, shot by shot (resumable) -> out/video.mp4
sh "$HERE/render.sh"
# 5. master: -14 LUFS, no grain (pixel art)
sh core/render/mux.sh "$HERE/out/video.mp4" "$HERE/mix.wav" "$HERE/$NAME.mp4" 60 0
# 6. poster
ffmpeg -v error -y -ss $POSTER -i "$HERE/$NAME.mp4" -frames:v 1 -q:v 2 "$HERE/poster.jpg"
echo "done: $HERE/$NAME.mp4"
