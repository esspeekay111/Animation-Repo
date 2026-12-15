# Original score for "The Civilization Inside Your Mouse": sampled chamber orchestra + tuned percussion
# (VSCO 2 CE / VCSL / FreePats, all CC0), placed on the film's shot clock (blender/shots.py).
#   0-2.4   outside: quiet music-box/glock motif over a soft pad
#   2.4     the touch: timpani + pizz chord + harp sweep, the city wakes up
#   2.4-8.6 "positions!": pizzicato ostinato and snare taps build (126 bpm)
#   8.6-30.7 sensor / light / processing: light marimba groove, F - C - Dm - Bb, sparkles on cues
#   30.95   CLICK: brass + timpani stab, then panic strings under Bloop
#   37.6    Volt is unimpressed: lazy walking bass + soft vibes
#   43.3    communication march: trumpet staccato motif, snare, claps on "Report sent!"
#   52.5    chaos: double-time spiccato, xylophone runs, timpani rolls
#   57.4    hard stop - near silence for Volt; a small pizz + glock button on the sip
# Writes audio/out/score.wav. usage: /root/lemo-opuscar/.venv/bin/python audio/score.py
import json, os, sys
import numpy as np, soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.environ.get('LIB', '/root/lemo-opuscar')
sys.path.insert(0, LIB)
from core.audio import sampler as S  # noqa: E402
from core.audio.sfx import SR  # noqa: E402

DUR = 63.0
BPM = 126
B = 60 / BPM
S.seed(7)
rng = np.random.default_rng(7)
ev = []


def n(t, inst, p, d, v, pan=0.0, g=1.0, **k):
    if t < DUR:
        ev.append(dict(t=t, inst=inst, pitch=p, dur=d, vel=v, pan=pan, gain=g, **k))


def pad(t0, t1, chord, inst='cellos', v=0.3, pan=0.0, att=0.8, g=1.0):
    for i, p in enumerate(chord):
        n(t0, inst, p, max(0.3, t1 - t0), v, pan + (i - len(chord) / 2) * 0.12, g, attack=att)


CH = {'F': ['F2', 'C3', 'A3', 'F4', 'A4', 'C5'], 'C': ['C2', 'G2', 'E3', 'C4', 'E4', 'G4'],
      'Dm': ['D2', 'A2', 'F3', 'D4', 'F4', 'A4'], 'Bb': ['Bb1', 'F2', 'D3', 'Bb3', 'D4', 'F4'],
      'Gm': ['G1', 'D2', 'Bb2', 'G3', 'Bb3', 'D4'], 'A': ['A1', 'E2', 'C#3', 'A3', 'C#4', 'E4']}
PROG = ['F', 'C', 'Dm', 'Bb']


def groove(t0, t1, level=1.0, marimba=True, pizz=True, snare=False, glock_every=0):
    """bars of 4 beats, chord changes every 2 bars."""
    t, beat = t0, 0
    while t < t1 - 1e-3:
        ch = CH[PROG[(beat // 8) % 4]]
        if pizz and beat % 2 == 0:
            n(t, 'cellos_pizz', ch[0] if beat % 4 == 0 else ch[1], 0.4, 0.42 * level, -0.2, 0.9)
        if pizz and beat % 2 == 1:
            n(t, 'violins_pizz', ch[3 + (beat // 2) % 3], 0.3, 0.32 * level, 0.25, 0.7)
        if marimba:
            for k in range(2):  # eighths
                p = ch[3 + (beat * 2 + k) % 3]
                n(t + k * B / 2, 'marimba', p, 0.3, (0.3 if k else 0.38) * level, 0.15, 0.7)
        if snare and beat % 2 == 1:
            n(t, 'snare2', 'off', 0.2, 0.25 * level, 0.1, 0.5)
        if glock_every and beat % glock_every == 0:
            n(t, 'glockenspiel', ch[5][:-1] + '6', 0.8, 0.22 * level, 0.3, 0.45)
        t += B
        beat += 1


# --- outside (0 - 2.4): quiet and curious
pad(0.0, 2.6, ['F3', 'C4', 'A4'], 'violins', 0.12, 0.0, 1.0, 0.5)
for t0, p in [(0.2, 'C6'), (0.55, 'F6'), (0.9, 'A6'), (1.25, 'G6'), (1.6, 'E6')]:
    n(t0, 'glockenspiel', p, 1.0, 0.22, 0.2, 0.5)
n(1.82, 'harp', 'C4', 1.0, 0.25, 0, 0.6)  # the touch
# --- wake up (2.4)
n(2.38, 'timpani', 'F2', 1.4, 0.55, 0, 0.8)
for p in ['F3', 'C4', 'A4', 'F5']:
    n(2.4, 'violins_pizz' if p[-1] in '45' else 'cellos_pizz', p, 0.6, 0.55, 0.0, 0.8)
for i, p in enumerate(['F4', 'A4', 'C5', 'F5', 'A5', 'C6', 'F6']):
    n(2.4 + i * 0.045, 'harp', p, 1.0, 0.32, 0.25, 0.6)
# --- positions! (2.4 - 8.6): build
groove(2.9, 8.5, level=0.8, marimba=False, snare=True)
groove(5.3, 8.5, level=0.7, pizz=False)
for i in range(8):  # snare build into scene 2
    n(7.9 + i * B / 4, 'snare2', 'off', 0.15, 0.15 + 0.03 * i, 0.1, 0.5)
# --- scenes 2-3 (8.6 - 30.7): light groove under the dialogue
groove(8.6, 30.6, level=0.55, snare=False, glock_every=8)
n(9.05, 'glockenspiel', 'C7', 1.4, 0.32, 0.3, 0.6)  # "Light on!"
n(9.05, 'vibraphone', 'F5', 1.6, 0.3, -0.2, 0.5)
for t0, p in [(15.0, 'A6'), (15.95, 'C7'), (16.75, 'F7')]:  # wood grain / crumb / next picture
    n(t0, 'glockenspiel', p, 0.8, 0.26, 0.3, 0.5)
for t0 in (24.05, 25.0):  # three pixels left / one pixel up
    n(t0, 'xylophone', 'C6', 0.3, 0.32, 0.2, 0.55)
    n(t0 + 0.09, 'xylophone', 'A5' if t0 < 24.5 else 'F6', 0.3, 0.3, 0.2, 0.55)
n(30.0, 'vibraphone', 'C5', 1.2, 0.3, 0, 0.55)  # cursor moves
n(30.0, 'vibraphone', 'F5', 1.2, 0.3, 0, 0.55)
# --- CLICK (30.95) + panic (to 37.6)
n(30.95, 'timpani', 'D2', 1.2, 0.7, 0, 0.9)
for p in ['D3', 'A3', 'F4']:
    n(30.95, 'trombone_stac', p, 0.3, 0.6, -0.1, 0.7)
    n(30.95, 'trumpet_stac', p[:-1] + '5', 0.3, 0.55, 0.1, 0.6)
n(30.95, 'clash', 'short', 0.6, 0.4, 0, 0.4)
pad(31.2, 37.6, ['D4', 'F4', 'A4'], 'violins_trem', 0.2, 0.2, 0.3, 0.55)
pad(31.2, 37.6, ['D2'], 'contrabass', 0.25, 0, 0.3, 0.7)
t = 31.3
while t < 37.4:  # nervous bassoon staccato
    n(t, 'bassoon_stac', ['D3', 'F3', 'E3', 'C#3'][int((t - 31.3) / (B / 2)) % 4], 0.2, 0.3, -0.3, 0.6)
    t += B / 2
# --- Volt, unimpressed (37.6 - 43.3)
walk = ['F2', 'A2', 'C3', 'D3', 'Bb1', 'D2', 'F2', 'G2', 'C2', 'E2', 'G2', 'Bb2', 'F2', 'C2', 'F2', 'A2']
for i in range(int((43.2 - 37.9) / (B * 1.3))):
    n(37.9 + i * B * 1.3, 'jazz_bass', walk[i % len(walk)], B * 1.2, 0.45, -0.1, 0.9)
for t0, ch in [(38.0, ['A4', 'C5', 'E5']), (40.6, ['Bb4', 'D5', 'F5'])]:
    for p in ch:
        n(t0, 'vibraphone', p, 2.4, 0.18, 0.2, 0.45)
# --- communication march (43.3 - 52.5)
groove(43.4, 52.4, level=0.6, snare=True)
motif = [(0, 'C5', 0.5), (0.5, 'C5', 0.25), (0.75, 'D5', 0.25), (1.0, 'F5', 0.5), (1.5, 'E5', 0.5), (2.0, 'C5', 1.0)]
for bar in (44.0, 46.0, 48.0):
    for d0, p, d in motif:
        n(bar + d0 * B * 2, 'trumpet_stac', p, d * B * 2, 0.3, 0.1, 0.45)
for i, t0 in enumerate((49.85, 50.65, 51.45)):  # "Report sent!" x3
    n(t0, 'claps', 'group', 0.4, 0.4 + 0.1 * i, 0.0, 0.5)
    n(t0, 'trumpet_stac', 'F5', 0.25, 0.45, 0.1, 0.55)
    n(t0, 'timpani', 'F2', 0.6, 0.4, 0, 0.6)
# --- chaos (52.5 - 57.4)
n(52.5, 'clash', 'crash', 1.5, 0.5, 0, 0.5)
t, k = 52.5, 0
while t < 57.3:
    ch = CH[['Dm', 'Bb', 'Gm', 'A'][int((t - 52.5) / (B * 2)) % 4]]
    n(t, 'violins_spic', ch[3 + k % 3], 0.12, 0.42, 0.25, 0.6)
    if k % 2 == 0:
        n(t, 'cellos_spic', ch[1 + (k // 2) % 2], 0.15, 0.45, -0.25, 0.7)
    if k % 8 == 0:
        for j, p in enumerate(['D5', 'F5', 'A5', 'D6', 'F6', 'A6']):
            n(t + j * 0.04, 'xylophone', p, 0.2, 0.3, 0.3, 0.5)
    t += B / 4
    k += 1
for i in range(28):  # timpani roll swelling into the stop
    n(55.9 + i * 0.05, 'timpani', 'A2', 0.2, 0.2 + 0.4 * i / 27, 0, 0.6)
n(57.35, 'timpani', 'D2', 0.8, 0.8, 0, 0.9)
n(57.35, 'clash', 'short', 0.4, 0.5, 0, 0.45)
# --- Volt's line in near silence; the button on the sip
pad(57.6, 62.5, ['D3', 'A3'], 'cellos', 0.08, 0, 1.0, 0.35)
n(62.62, 'cellos_pizz', 'F2', 0.6, 0.5, 0, 0.8)
n(62.62, 'violins_pizz', 'C5', 0.4, 0.4, 0.2, 0.6)
n(62.68, 'glockenspiel', 'F6', 1.0, 0.3, 0.3, 0.55)

music = S.render([e for e in ev], dur=DUR + 2.0)
music = S.room(music, size=0.4, mix=0.2)
tt = np.arange(len(music)) / SR
music *= np.clip((DUR + 0.6 - tt) / 0.6, 0, 1)[:, None]
music = music[: int((DUR + 0.6) * SR)]
os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
sf.write(os.path.join(HERE, 'out', 'score.wav'), music.astype(np.float32), SR)
used = sorted({e['inst'] for e in ev})
json.dump(used, open(os.path.join(HERE, 'out', 'instruments.json'), 'w'))
print('score', round(len(music) / SR, 2), 's;', len(ev), 'notes;', used)
