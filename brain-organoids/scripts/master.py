#!/usr/bin/env python3
"""Master the rendered short's audio to YouTube loudness (-14 LUFS, true peak < -1 dBTP).

usage: python3 scripts/master.py out/video.mp4 out/final.mp4 [out/mix.wav]

With a third argument, that audio file is mastered and used instead of the video's own audio.

Measures integrated loudness, applies the gain needed and an oversampled peak limiter,
re-measures (up to 3 passes) and muxes it with the video converted to standard yuv420p.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

TARGET = -14.0


def loudness(path: str) -> dict:
    r = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "loudnorm=print_format=json", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
    d = json.loads(m.group(0))
    return {"I": float(d["input_i"]), "TP": float(d["input_tp"])}


def main(src: str, dst: str, audio: str = "") -> None:
    tmp = Path(tempfile.mkdtemp())
    wav = str(tmp / "in.wav")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", audio or src, "-vn", "-ac", "2", "-ar", "48000", wav], check=True)
    before = loudness(wav)
    gain = TARGET - before["I"]
    out = str(tmp / "out.wav")
    for _ in range(3):
        af = f"aresample=192000,volume={gain:.2f}dB,alimiter=limit=0.84:attack=3:release=60:level=false,aresample=48000"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", wav, "-af", af, out], check=True)
        got = loudness(out)
        if abs(got["I"] - TARGET) <= 0.3:
            break
        gain += TARGET - got["I"]
    subprocess.run(
        # Remotion's JPEG frames arrive as full-range yuvj420p; convert to standard
        # limited-range yuv420p so every player shows the same colours.
        ["ffmpeg", "-loglevel", "error", "-y", "-i", src, "-i", out, "-map", "0:v", "-map", "1:a",
         "-vf", "scale=in_range=pc:out_range=tv,format=yuv420p", "-c:v", "libx264", "-crf", os.environ.get("CRF", "18"), "-preset", "slow",
         "-profile:v", "high", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
         "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", dst],
        check=True,
    )
    print(f"before: {before['I']:.1f} LUFS, TP {before['TP']:.1f} dBTP -> after: {got['I']:.1f} LUFS, TP {got['TP']:.1f} dBTP")


if __name__ == "__main__":
    main(*sys.argv[1:4])
