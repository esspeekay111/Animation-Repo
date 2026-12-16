"""Mouth openness per frame (24 fps) for every speaking character, from the finished line audio.

Writes envelopes.json: {speaker: [openness per film frame 0..N]} (0 = closed, 1 = wide open).
Worker chorus lines go to the key 'WORKERS' (any worker near camera mouths them); every worker line is
also stored under 'line:<id>' so a featured worker can mouth exactly his own line.
"""
import json, os
import numpy as np
from scipy.io import wavfile

HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 24


def main():
    dlg = json.load(open(os.path.join(HERE, 'dialogue.json')))
    n = int(dlg['duration'] * FPS) + FPS
    env = {}
    for ln in dlg['lines']:
        sp = ln['speaker']
        key = 'WORKERS' if 'WORKER' in sp else sp
        arr = env.setdefault(key, np.zeros(n))
        sr, x = wavfile.read(os.path.join(HERE, 'lines', ln['id'] + '.wav'))
        x = x.astype(np.float32) / 32768.0
        if x.ndim > 1:
            x = x.mean(1)
        hop = sr // FPS
        frames = len(x) // hop
        rms = np.array([np.sqrt(np.mean(x[i * hop:(i + 1) * hop] ** 2)) for i in range(frames)])
        db = 20 * np.log10(rms + 1e-6)
        o = np.clip((db + 42) / 28, 0, 1)  # -42 dB closed .. -14 dB wide open
        # syllable flutter: open/close faster than the raw envelope so it reads as speech
        o = np.convolve(o, [0.25, 0.5, 0.25], mode='same')
        s = int(round(ln['start'] * FPS))
        arr[s:s + len(o)] = np.maximum(arr[s:s + len(o)], o[: max(0, n - s)])
        if key == 'WORKERS':
            own = env.setdefault('line:' + ln['id'], np.zeros(n))
            own[s:s + len(o)] = o[: max(0, n - s)]
    json.dump({k: [round(float(v), 3) for v in a] for k, a in env.items()},
              open(os.path.join(HERE, 'envelopes.json'), 'w'))
    for k, a in env.items():
        print(k, f'{(a > 0.15).sum() / FPS:.1f}s open')


if __name__ == '__main__':
    main()
