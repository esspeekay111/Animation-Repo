"""Turn the raw FreeTTS lines into the voice assets the Remotion project plays.

For every line in lines.json:
  * decode to 48 kHz mono, trim leading/trailing silence (keeps 40 ms of air)
  * the AI's lines get a light "robotic" treatment: a short metallic comb filter,
    a subtle ring-modulation shimmer and a little high-pass, mixed so the words
    stay fully intelligible
  * every line is normalised to the same loudness so no one shouts over anyone
  * writes public/audio/<id>.mp3

and writes src/data/voice.json with, per line: duration, a per-video-frame mouth
envelope (30 fps, 0..1) for lip sync, and estimated word timings for subtitles
(words are spread over the detected speech chunks, weighted by length).

  python3 voice/process.py
"""
import json
import os
import subprocess

import numpy as np
from scipy.signal import butter, sosfilt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RAW = os.path.join(HERE, "raw")
OUT_AUDIO = os.path.join(ROOT, "public", "audio")
OUT_JSON = os.path.join(ROOT, "src", "data", "voice.json")
SR = 48000
FPS = 30
TARGET_RMS_DB = -19.0      # speech RMS per line (dBFS); the final mix is mastered later
# The script's dialogue is ~71 s at natural TTS pace but the short is 60 s, so every
# word is kept and the delivery is tightened: long pauses inside a line are shortened,
# then each voice is time-stretched (pitch and formants preserved) to a brisk pace.
TEMPO = {"coworker": 1.0, "hank": 1.06, "ai": 1.08}
TEMPO_LINE = {"h04": 1.0}   # "Finally..." stays slow
MAX_PAUSE = 0.13           # seconds kept of any internal pause
PAUSE_LINE = {"c01": 0.3, "a02": 0.45}   # the whisper's beat after "Psst..." and the AI's deadpan beat after "Correct."


def decode(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR),
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64)


def envelope(x, hop):
    n = len(x) // hop
    return np.sqrt((x[: n * hop].reshape(n, hop) ** 2).mean(1) + 1e-12)


def trim(x):
    e = envelope(x, 240)                       # 5 ms
    thr = max(e.max() * 0.04, 1e-4)
    idx = np.where(e > thr)[0]
    a = max(0, idx[0] * 240 - int(0.04 * SR))
    b = min(len(x), (idx[-1] + 1) * 240 + int(0.06 * SR))
    return x[a:b]


def squeeze_pauses(x, max_pause=MAX_PAUSE):
    """Shorten silent gaps inside a line to max_pause (short crossfade at each cut)."""
    hop = 240
    e = envelope(x, hop)
    quiet = e < e.max() * 0.03
    out, i, n = [], 0, len(quiet)
    keep = int(max_pause * SR / hop)
    pos = 0
    while i < n:
        if quiet[i]:
            j = i
            while j < n and quiet[j]:
                j += 1
            if j - i > keep and i > 0 and j < n:
                a = i * hop + (keep // 2) * hop
                b = j * hop - (keep - keep // 2) * hop
                out.append(x[pos:a])
                pos = b
            i = j
        else:
            i += 1
    out.append(x[pos:])
    fade = int(0.006 * SR)
    y = out[0]
    for seg in out[1:]:
        if len(y) > fade and len(seg) > fade:
            r = np.linspace(0, 1, fade)
            y = np.concatenate([y[:-fade], y[-fade:] * (1 - r) + seg[:fade] * r, seg[fade:]])
        else:
            y = np.concatenate([y, seg])
    return y


def stretch(x, tempo):
    if abs(tempo - 1) < 1e-3:
        return x
    pcm = x.astype(np.float32).tobytes()
    raw = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                          "-af", f"rubberband=tempo={tempo}:pitchq=quality:formant=preserved:transients=smooth",
                          "-f", "f32le", "-"], input=pcm, capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64)


def robot(x):
    t = np.arange(len(x)) / SR
    d = int(0.0042 * SR)                       # 4.2 ms comb -> metallic resonance
    y = x.copy()
    y[d:] += 0.55 * x[:-d]
    d2 = int(0.0091 * SR)
    y[d2:] += 0.25 * x[:-d2]
    ring = y * np.sin(2 * np.pi * 68 * t)      # low ring-mod shimmer
    y = 0.82 * y + 0.30 * ring
    y = sosfilt(butter(2, 140, "highpass", fs=SR, output="sos"), y)
    y = sosfilt(butter(2, 7200, "lowpass", fs=SR, output="sos"), y)
    return y


def normalise(x):
    e = envelope(x, 480)
    voiced = e[e > e.max() * 0.15]
    rms = np.sqrt((voiced ** 2).mean())
    g = 10 ** (TARGET_RMS_DB / 20) / rms
    y = x * g
    peak = np.abs(y).max()
    if peak > 0.89:                            # soft-limit the odd plosive
        y = np.tanh(y / 0.89) * 0.89
    return y


def encode(x, path):
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2").tobytes()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(SR), "-ac", "1", "-i", "-",
                    "-c:a", "libmp3lame", "-b:a", "160k", path], input=pcm, check=True)


def mouth_track(x):
    hop = SR // FPS
    e = envelope(x, hop)
    e = e / (np.percentile(e, 95) + 1e-9)
    e = np.clip(e, 0, 1.2) / 1.2
    # light smoothing so the jaw doesn't chatter frame to frame
    k = np.array([0.25, 0.5, 0.25])
    e = np.convolve(e, k, mode="same")
    return [round(float(v), 3) for v in e]


def word_times(x, text):
    """Spread words over speech chunks. Chunks are split at pauses > 110 ms."""
    hop = 240
    e = envelope(x, hop)
    on = e > e.max() * 0.06
    chunks, start, gap = [], None, 0
    for i, v in enumerate(on):
        if v:
            if start is None:
                start = i
            gap = 0
        elif start is not None:
            gap += 1
            if gap * hop / SR > 0.11:
                chunks.append((start, i - gap + 1))
                start, gap = None, 0
    if start is not None:
        chunks.append((start, len(on)))
    chunks = [(a * hop / SR, b * hop / SR) for a, b in chunks if (b - a) * hop / SR > 0.05]
    words = text.split()
    weights = np.array([len(w.strip(".,?!")) + 2.0 for w in words])
    total_speech = sum(b - a for a, b in chunks)
    # map cumulative word weight onto cumulative speech time
    cum = np.concatenate([[0], np.cumsum(weights)]) / weights.sum() * total_speech

    def speech_to_clock(s):
        acc = 0.0
        for a, b in chunks:
            if s <= acc + (b - a):
                return a + (s - acc)
            acc += b - a
        return chunks[-1][1]

    out = []
    for i, w in enumerate(words):
        out.append({"w": w, "s": round(speech_to_clock(cum[i] + 1e-6), 3),
                    "e": round(speech_to_clock(cum[i + 1] - 1e-6), 3)})
    return out


def main():
    os.makedirs(OUT_AUDIO, exist_ok=True)
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    lines = json.load(open(os.path.join(HERE, "lines.json")))
    data = {}
    for l in lines:
        x = trim(decode(os.path.join(RAW, l["id"] + ".mp3")))
        x = squeeze_pauses(x, PAUSE_LINE.get(l["id"], MAX_PAUSE))
        x = trim(stretch(x, TEMPO_LINE.get(l["id"], TEMPO[l["who"]])))
        if l["who"] == "ai":
            x = robot(x)
        x = normalise(x)
        encode(x, os.path.join(OUT_AUDIO, l["id"] + ".mp3"))
        data[l["id"]] = {
            "who": l["who"], "scene": l["scene"], "text": l["sub"],
            "dur": round(len(x) / SR, 3),
            "mouth": mouth_track(x),
            "words": word_times(x, l["sub"]),
        }
        print(f'{l["id"]} {l["who"]:9s} {len(x)/SR:5.2f}s  {l["sub"][:60]}')
    json.dump(data, open(OUT_JSON, "w"), separators=(",", ":"))
    tot = sum(v["dur"] for v in data.values())
    print(f"total speech {tot:.1f}s over {len(data)} lines")


if __name__ == "__main__":
    main()
