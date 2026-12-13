#!/usr/bin/env python3
"""Turn a narration recording into the timing data that drives the whole animation.

usage:
  python3 voice/process.py voice/raw/narration.wav        # one continuous take
  python3 voice/process.py voice/raw/s01.mp3 ... s11.mp3  # or one file per sentence

Works for the guide voice and for your own recording. It:
  1. decodes to mono 48 kHz and trims silence,
  2. finds the sentence breaks (for a continuous take) by matching the pauses
     against each sentence's expected length,
  3. rebuilds the narration with at least a short "breathing" gap at scene changes
     (natural pauses longer than that are kept as recorded),
  4. estimates word timings inside each sentence from its speech chunks,
  5. normalises loudness and writes public/narration.mp3 + src/data/narration.json.
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SR = 48000
FPS = 30

SENTENCES = [
    "What if I told you that scientists can grow parts of a human brain without taking a brain out of someone's head?",
    "It starts with something surprisingly ordinary: a tiny sample of human skin.",
    "Scientists can reprogram those skin cells into special cells called stem cells.",
    "With the right biological signals, these stem cells can develop into different types of brain cells.",
    "Gradually, they organize themselves into tiny three-dimensional structures called brain organoids.",
    "But scientists didn't stop there.",
    "They began connecting different brain organoids, allowing them to form neural circuits.",
    "These remarkable structures are called assembloids.",
    "Now researchers can investigate how human brain circuits develop, what goes wrong in certain brain disorders, and why conditions such as autism, epilepsy and schizophrenia affect the brain.",
    "This research could open new possibilities for understanding brain disorders and developing better treatments.",
    "We may finally be able to study parts of the human brain that were once almost impossible to investigate.",
]

LEAD_IN = 1.3  # seconds of picture before the first word (the dark lab and the hologram)
TAIL = 3.6  # after the last word: pull-back to the sunrise glow and the end title
# minimum silence before each sentence (index = sentence number); natural longer pauses are kept
# s02, s04, s06, s09 and s10 open a new scene and get a longer breath
MIN_GAP = [0.0, 0.8, 0.45, 0.8, 0.5, 0.8, 0.35, 0.45, 0.8, 0.8, 0.5]
MAX_GAP = 1.6  # longer pauses in a recording are shortened to this
START_REL = 17  # dB below the loud speech peaks where a sentence starts (breaths sit lower)
TARGET_LUFS = -17.0


def decode(path: Path) -> np.ndarray:
    raw = subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-i", str(path), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
        capture_output=True, check=True,
    ).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def envelope(x: np.ndarray, hop: int = 240) -> np.ndarray:
    n = len(x) // hop
    return np.sqrt(np.mean(x[: n * hop].reshape(n, hop) ** 2, axis=1) + 1e-12)


def speech_mask(x: np.ndarray, hop: int = 240, rel: float = 32) -> np.ndarray:
    e = envelope(x, hop)
    db = 20 * np.log10(e)
    floor = np.percentile(db, 8)
    peak = np.percentile(db, 98)
    thr = max(floor + 10, peak - rel)
    return db > thr


def runs(mask: np.ndarray, value: bool):
    out, start = [], None
    for i, v in enumerate(mask):
        if v == value and start is None:
            start = i
        elif v != value and start is not None:
            out.append((start, i))
            start = None
    if start is not None:
        out.append((start, len(mask)))
    return out


def trim_bounds(x: np.ndarray, pad: float = 0.04) -> tuple:
    # stricter at the start (an in-breath before a sentence is not kept), lenient at the end
    # (soft word endings decay slowly)
    start = np.nonzero(speech_mask(x, rel=START_REL))[0]
    end = np.nonzero(speech_mask(x))[0]
    if len(start) == 0 or len(end) == 0:
        return 0, len(x)
    return max(0, start[0] * 240 - int(pad * SR)), min(len(x), (end[-1] + 1) * 240 + int(pad * SR))


def trim(x: np.ndarray, pad: float = 0.04) -> np.ndarray:
    a, b = trim_bounds(x, pad)
    return x[a:b]


def fade(x: np.ndarray, ms: float = 12.0) -> np.ndarray:
    """Short raised-cosine fade in/out so sentence edges never click."""
    n = min(len(x) // 4, int(ms / 1000 * SR))
    if n < 2:
        return x
    y = x.copy()
    ramp = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, n))
    y[:n] *= ramp
    y[-n:] *= ramp[::-1]
    return y


def weight(text: str) -> float:
    return sum(len(w.strip(".,?!'")) + 2.0 for w in text.split())


def split_sentences(x: np.ndarray) -> list:
    """Return one (start, end) sample ranges for a continuous take."""
    hop = 240
    m = speech_mask(x, hop)
    # close tiny gaps (stop consonants) so only real pauses remain
    gaps = [(a, b) for a, b in runs(m, False) if (b - a) * hop / SR >= 0.12 and a > 0 and b < len(m)]
    n = len(SENTENCES)
    if len(gaps) < n - 1:
        raise SystemExit(f"Found only {len(gaps)} pauses; need {n - 1}. Leave a short pause between sentences.")
    speech_total = m.sum() * hop / SR
    w = np.array([weight(s) for s in SENTENCES])
    expected = speech_total * w / w.sum()
    mid = [((a + b) / 2) * hop / SR for a, b in gaps]
    dur = [(b - a) * hop / SR for a, b in gaps]
    cum_speech = np.concatenate([[0], np.cumsum(m)]) * hop / SR  # speech seconds before frame i

    def speech_between(t0, t1):
        i0, i1 = int(t0 * SR / hop), int(t1 * SR / hop)
        return cum_speech[min(i1, len(m))] - cum_speech[min(i0, len(m))]

    end_t = len(m) * hop / SR
    G = len(gaps)
    INF = 1e18
    # dp[k][g]: best cost with sentence k ending at gap g
    dp = np.full((n, G), INF)
    back = np.zeros((n, G), dtype=int)

    def cost(k, t0, t1, gap_dur):
        d = max(speech_between(t0, t1), 0.05)
        return 6.0 * np.log(d / expected[k]) ** 2 - 2.5 * min(gap_dur, 1.0)

    for g in range(G):
        dp[0][g] = cost(0, 0, mid[g], dur[g])
    for k in range(1, n - 1):
        for g in range(k, G):
            best, arg = INF, -1
            for h in range(k - 1, g):
                c = dp[k - 1][h] + cost(k, mid[h], mid[g], dur[g])
                if c < best:
                    best, arg = c, h
            dp[k][g], back[k][g] = best, arg
    best, last = INF, -1
    for h in range(n - 2, G):
        c = dp[n - 2][h] + 6.0 * np.log(max(speech_between(mid[h], end_t), 0.05) / expected[n - 1]) ** 2
        if c < best:
            best, last = c, h
    chosen = [last]
    for k in range(n - 2, 0, -1):
        chosen.append(back[k][chosen[-1]])
    chosen = chosen[::-1]
    bounds = [0] + [int(mid[g] * SR) for g in chosen] + [len(x)]
    return [(bounds[i], bounds[i + 1]) for i in range(n)]


def word_times(seg: np.ndarray, text: str) -> list:
    """Spread words over the sentence's speech chunks (pauses > 110 ms split chunks)."""
    hop = 240
    m = speech_mask(seg, hop)
    chunks = []
    for a, b in runs(m, True):
        if chunks and (a - chunks[-1][1]) * hop / SR < 0.11:
            chunks[-1] = (chunks[-1][0], b)
        else:
            chunks.append((a, b))
    chunks = [(a * hop / SR, b * hop / SR) for a, b in chunks if (b - a) * hop / SR > 0.04] or [(0, len(seg) / SR)]
    words = text.split()
    wts = np.array([len(w.strip(".,?!'")) + 2.0 for w in words])
    total = sum(b - a for a, b in chunks)
    cum = np.concatenate([[0], np.cumsum(wts)]) / wts.sum() * total

    def clock(s):
        acc = 0.0
        for a, b in chunks:
            if s <= acc + (b - a):
                return a + (s - acc)
            acc += b - a
        return chunks[-1][1]

    return [{"w": w, "s": round(clock(cum[i] + 1e-6), 3), "e": round(clock(cum[i + 1] - 1e-6), 3)} for i, w in enumerate(words)]


def loudness(path: str) -> float:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "loudnorm=print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True, check=True)
    js = r.stderr[r.stderr.rfind("{"): r.stderr.rfind("}") + 1]
    return float(json.loads(js)["input_i"])


def main(paths: list) -> None:
    if len(paths) == 1:
        x = trim(decode(Path(paths[0])))
        ranges = split_sentences(x)
        spans = []
        for a, b in ranges:
            ta, tb = trim_bounds(x[a:b])
            spans.append((a + ta, a + tb))
        segs = [fade(x[a:b]) for a, b in spans]
        # natural pause before each sentence in the recording (kept when longer than MIN_GAP)
        natural = [0.0] + [(spans[i][0] - spans[i - 1][1]) / SR for i in range(1, len(spans))]
    elif len(paths) == len(SENTENCES):
        segs = [fade(trim(decode(Path(p)))) for p in paths]
        natural = [0.0] * len(segs)
    else:
        raise SystemExit(f"Give one continuous file or {len(SENTENCES)} sentence files.")

    out = [np.zeros(int(LEAD_IN * SR), dtype=np.float32)]
    t = LEAD_IN
    data = []
    for i, (seg, text) in enumerate(zip(segs, SENTENCES)):
        if i > 0:
            gap = min(max(MIN_GAP[i], natural[i]), MAX_GAP)
            out.append(np.zeros(int(gap * SR), dtype=np.float32))
            t += gap
        words = word_times(seg, text)
        data.append({
            "id": f"s{i + 1:02d}",
            "text": text,
            "start": round(t, 3),
            "end": round(t + len(seg) / SR, 3),
            "words": [{"w": w["w"], "s": round(t + w["s"], 3), "e": round(t + w["e"], 3)} for w in words],
        })
        out.append(seg)
        t += len(seg) / SR
    out.append(np.zeros(int(TAIL * SR), dtype=np.float32))
    y = np.concatenate(out)
    total = len(y) / SR
    frames = int(round(total * FPS))

    tmp = ROOT / "voice" / "_mix.wav"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", str(tmp)],
                   input=y.astype(np.float32).tobytes(), check=True)
    gain = TARGET_LUFS - loudness(str(tmp))
    pub = ROOT / "public"
    pub.mkdir(exist_ok=True)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(tmp), "-af",
                    f"volume={gain:.2f}dB,alimiter=limit=0.89:level=false", "-ac", "2", "-b:a", "192k", str(pub / "narration.mp3")],
                   check=True)
    tmp.unlink()
    (ROOT / "src" / "data").mkdir(parents=True, exist_ok=True)
    json.dump({"duration": round(total, 3), "frames": frames, "sentences": data},
              open(ROOT / "src" / "data" / "narration.json", "w"), indent=1)
    for s in data:
        print(f"{s['id']} {s['start']:6.2f}-{s['end']:6.2f}  {s['text'][:70]}")
    print(f"total {total:.2f} s = {frames} frames")


if __name__ == "__main__":
    main(sys.argv[1:])
