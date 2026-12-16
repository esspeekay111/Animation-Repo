#!/usr/bin/env python3
"""Mix dialogue + sound effects + score, then master to -14 LUFS / -1.5 dBTP.

Dialogue: voice/dialogue_preview.wav (all lines on the timeline, -18 LUFS).
Score and SFX are set to bed levels and ducked under the dialogue (fast down, slow up).
Writes audio/out/mix.wav and audio/out/master.wav (48 kHz stereo).
usage: python3 audio/mix.py
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'blender'))
import beats as B   # noqa: E402
OUT = ROOT / 'audio' / 'out'
SR = 48000
DUR = B.DURATION
VOICE = ROOT / 'voice' / 'dialogue_v3.wav'   # draft 3 voices (until they are recorded: no dialogue, beds still duck)
FF = '/usr/local/bin/ffmpeg'


def decode(p):
    raw = subprocess.run([FF, '-v', 'error', '-i', str(p), '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)
    n = int(DUR * SR)
    return np.pad(x, ((0, max(0, n - len(x))), (0, 0)))[:n]


def lufs(x):
    p = subprocess.run([FF, '-hide_banner', '-nostats', '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-i', '-', '-af', 'loudnorm=print_format=json', '-f', 'null', '-'],
                       input=x.astype(np.float32).tobytes(), capture_output=True, check=True)
    js = p.stderr.decode()
    return float(json.loads(js[js.rfind('{'): js.rfind('}') + 1])['input_i'])


def follower(x, att=0.02, rel=0.35):
    """voice activity envelope 0..1 at 240-sample hops, smoothed (fast attack, slow release)."""
    hop = 240
    m = np.abs(x).max(1)
    blocks = m[: len(m) // hop * hop].reshape(-1, hop).max(1)
    act = (blocks > 0.02).astype(float)
    a, r = np.exp(-1 / (att * SR / hop)), np.exp(-1 / (rel * SR / hop))
    y, out = 0.0, np.empty_like(act)
    for i, v in enumerate(act):
        c = a if v > y else r
        y = c * y + (1 - c) * v
        out[i] = y
    return np.interp(np.arange(len(x)), np.arange(len(out)) * hop, out)


n = int(DUR * SR)
if VOICE.exists():
    voice = decode(VOICE)
    env = follower(voice)
else:   # no recordings yet: duck exactly where the lines will be
    voice = np.zeros((n, 2))
    win = np.zeros(n)
    for i in B.START:
        win[int(B.START[i] * SR): int(B.END[i] * SR)] = 1.0
    k = int(0.15 * SR)
    env = np.convolve(win, np.ones(k) / k, mode='same')
music = decode(OUT / 'score.wav')
sfx = decode(OUT / 'sfx.wav')
music *= 10 ** ((-26.0 - lufs(music)) / 20)
sfx *= 10 ** ((-24.0 - lufs(sfx)) / 20)
music *= (10 ** (-6.0 / 20)) ** env[:, None]
sfx *= (10 ** (-3.5 / 20)) ** env[:, None]
mix = voice + music + sfx
np.save(OUT / 'stems_info.npy', np.array([lufs(voice) if VOICE.exists() else -70.0, lufs(music), lufs(sfx)]))
mix_path = OUT / 'mix.wav'
subprocess.run([FF, '-v', 'error', '-y', '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-i', '-', '-c:a', 'pcm_f32le', str(mix_path)],
               input=mix.astype(np.float32).tobytes(), check=True)
# two-pass loudnorm (linear) to -14 LUFS, -1.5 dBTP
TARGET = -14 if VOICE.exists() else -19   # without voices the beds stay at the level they will sit under them
p = subprocess.run([FF, '-hide_banner', '-nostats', '-i', str(mix_path), '-af', f'loudnorm=I={TARGET}:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'],
                   capture_output=True, text=True)
m = json.loads(p.stderr[p.stderr.rfind('{'): p.stderr.rfind('}') + 1])
af = (f"loudnorm=I={TARGET}:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:"
      f"measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,aresample=48000")
subprocess.run([FF, '-v', 'error', '-y', '-i', str(mix_path), '-af', af, '-ar', '48000', '-c:a', 'pcm_s24le', str(OUT / 'master.wav')], check=True)
q = subprocess.run([FF, '-hide_banner', '-nostats', '-i', str(OUT / 'master.wav'), '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True)
tail = [l.strip() for l in q.stderr.splitlines() if l.strip().startswith(('I:', 'Peak:'))]
print('master', tail[-2:], 'stems (voice, music, sfx) LUFS before ducking:', np.load(OUT / 'stems_info.npy').round(1))
