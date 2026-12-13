#!/usr/bin/env python3
"""Mix the narration and the score.

The score (out/score.wav) is set to a bed level and ducked under the voice with a smooth
envelope (fast down, slow back up), so the narration always stays clearly on top. Writes
out/mix.wav (48 kHz stereo float); scripts/master.py then sets the final loudness.
usage: python3 scripts/mix.py
"""
import json
import subprocess
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SR = 48000
MUSIC_LUFS = -25.0  # bed level before ducking (the voice stem is at -17 LUFS)
DUCK_DB = -7.0  # extra cut while the voice is speaking


def decode(path: Path) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)


def lufs(x: np.ndarray) -> float:
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-i", "-", "-af", "loudnorm=print_format=json", "-f", "null", "-"],
                       input=x.astype(np.float32).tobytes(), capture_output=True, check=True)
    js = p.stderr.decode()
    return float(json.loads(js[js.rfind("{"): js.rfind("}") + 1])["input_i"])


def smooth(env: np.ndarray, att: float, rel: float) -> np.ndarray:
    a = np.exp(-1 / (att * SR / 240))
    r = np.exp(-1 / (rel * SR / 240))
    out = np.empty_like(env)
    y = 0.0
    for i, v in enumerate(env):
        c = a if v > y else r
        y = c * y + (1 - c) * v
        out[i] = y
    return out


def main() -> None:
    voice = decode(ROOT / "public" / "narration.mp3")
    music = decode(ROOT / "out" / "score.wav")
    n = max(len(voice), len(music))
    voice = np.pad(voice, ((0, n - len(voice)), (0, 0)))
    music = np.pad(music, ((0, n - len(music)), (0, 0)))
    music *= 10 ** ((MUSIC_LUFS - lufs(music)) / 20)
    # voice activity (10 ms hops) -> 0..1, then a smooth duck envelope
    hop = 240
    m = voice.mean(1)
    k = len(m) // hop
    e = np.sqrt((m[: k * hop].reshape(k, hop) ** 2).mean(1) + 1e-12)
    db = 20 * np.log10(e)
    act = np.clip((db - (np.percentile(db[db > -90], 95) - 30)) / 12, 0, 1)
    duck = smooth(act, 0.06, 0.55)
    gain_db = DUCK_DB * duck
    g = np.repeat(10 ** (gain_db / 20), hop)
    g = np.pad(g, (0, n - len(g)), mode="edge")
    mix = voice + music * g[:, None]
    out = ROOT / "out" / "mix.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-i", "-", "-c:a", "pcm_f32le", str(out)],
                   input=mix.astype(np.float32).tobytes(), check=True)
    print(f"mix: {n / SR:.2f} s, voice {lufs(voice):.1f} LUFS, music bed {MUSIC_LUFS} LUFS (ducked {DUCK_DB} dB under speech), mix {lufs(mix):.1f} LUFS -> {out}")


if __name__ == "__main__":
    main()
