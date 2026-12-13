# Original score for "Scientists Are Growing Miniature Human Brains in a Lab": sampled chamber
# orchestra (VSCO 2 CE / VCSL, CC0) placed on the narration clock, so it follows the voice.
#   S1 mysterious ambient (D minor drone, glass and bowed vibraphone, shimmer; a swell into the dive)
#   S2 curious, light pulse (pizzicato, harp, chimes on the stem cell)
#   S3 building strings ostinato (Dm-Bb-F-C), sparkle on the organoid
#   S4 a breath on "didn't stop there", then a build to the emotional assembloid chord (F major)
#   S5 thoughtful, sparse (piano, pad) under the long sentence
#   S6 inspiring lift to the sunrise and the title, then a long decay
# Writes out/score.wav (48 kHz stereo).  usage: LIB=~/lemo-opuscar $LIB/.venv/bin/python scripts/score.py
import json, os, re, sys
import numpy as np, soundfile as sf

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.environ.get('LIB', os.path.expanduser('~/lemo-opuscar'))
sys.path.insert(0, LIB)
from core.audio import sampler as S  # noqa: E402
from core.audio.sfx import SR, add, bp, lp, noise, norm, t_  # noqa: E402

FPS = 30
NAR = json.load(open(os.path.join(HERE, 'src', 'data', 'narration.json')))
SEN = NAR['sentences']
DUR = NAR['duration']
f2s = lambda f: f / FPS
F = lambda s: round(s * FPS)
nm = lambda x: re.sub(r"[^a-z0-9'\-]", '', x.lower())


def W(n, w, nth=0):
    hits = [x for x in SEN[n - 1]['words'] if nm(x['w']) == nm(w)]
    return F(hits[nth]['s'])


St = lambda n: F(SEN[n - 1]['start'])
E = lambda n: F(SEN[n - 1]['end'])
GAP = lambda n: round((E(n) + St(n + 1)) / 2)
# the same shot boundaries as src/timeline.ts (seconds)
C = {k: f2s(v) for k, v in dict(
    face=W(1, 'grow') - 2, dive=W(1, 'without') - 3, skin=GAP(1), sample=W(2, 'a') - 3, bench=GAP(2), tissue=W(3, 'those') - 3,
    reprogram=W(3, 'special') - 4, stem=W(3, 'stem'), colony=GAP(3), signals=W(4, 'right'), neurons=W(4, 'these') - 3, gather=GAP(4),
    inside=W(5, 'tiny') - 3, organoid=W(5, 'called') - 4, organoids=W(5, 'organoids'), scope=GAP(5), pair=GAP(6), bridge=W(7, 'allowing') - 4,
    assembloid=GAP(7), assembloids=W(8, 'assembloids'), eyepiece=GAP(8), activity=W(9, 'how') - 3, compare=W(9, 'what') - 3,
    models=W(9, 'and') - 3, think=W(9, 'affect') - 4, observe=GAP(9), spread=W(10, 'possibilities') - 3, brain=W(10, 'understanding') - 3,
    montage=W(10, 'and') - 3, hope=GAP(10), reveal=W(11, 'that') - 3, title=E(11) + 10).items()}
C['inside1'] = C['dive'] + 1.0
S.seed(11)
rng = np.random.default_rng(11)
ev = []


def n(t, inst, p, d, v, pan=0.0, g=1.0, **k):
    ev.append(dict(t=t, inst=inst, pitch=p, dur=d, vel=v, pan=pan, gain=g, **k))


def pad(t0, t1, chord, inst='cellos', v=0.3, pan=0.0, att=1.2, g=1.0):
    for i, p in enumerate(chord):
        n(t0, inst, p, max(0.3, t1 - t0), v, pan + (i - len(chord) / 2) * 0.12, g, attack=att)


def arp(t0, t1, notes, step, inst='harp', v=0.35, pan=-0.25, g=1.0, dur=1.2):
    t, i = t0, 0
    while t < t1 - 1e-3:
        n(t, inst, notes[i % len(notes)], dur, v * (0.9 + 0.2 * (i % 4 == 0)), pan, g)
        t += step
        i += 1


# ------------------------------------------------------------------ S1: the question (mysterious)
s1, s2 = 0.0, C['skin']
pad(0.0, s2 + 0.6, ['D1'], 'contrabass', 0.32, 0, 2.0)
pad(0.2, s2 + 0.6, ['D2', 'A2'], 'cellos', 0.26, 0, 2.2)
pad(1.0, C['dive'] + 0.4, ['A5', 'E6'], 'violins_trem', 0.16, 0.3, 2.5, 0.55)
for t0, p in [(0.6, 'D5'), (1.9, 'A5'), (3.1, 'F5'), (4.0, 'E5')]:
    n(t0, 'glass', p, 2.2, 0.35, 0.2 * (-1) ** int(t0), 0.7)
    n(t0 + 0.02, 'vibraphone_bowed', p, 2.0, 0.3, -0.2, 0.5)
arp(0.25, 1.6, ['D5', 'F5', 'A5', 'C6', 'E6', 'F6', 'A6'], 0.18, 'harp', 0.22, -0.3, 0.6, 1.6)  # the hologram builds
# into the dive: a rising harp sweep, cymbal swell, soft landing chime
arp(C['dive'], C['inside1'] - 0.05, ['D4', 'F4', 'A4', 'D5', 'F5', 'A5', 'D6', 'F6', 'A6', 'D7'], 0.095, 'harp', 0.3, 0.2, 0.8, 1.2)
n(C['dive'] - 0.2, 'sus_cymbal', 'roll' if True else None, 1.25, 0.28, 0, 0.5)
for p in ['A6', 'D7']:
    n(C['inside1'], 'glockenspiel', p, 1.6, 0.3, 0.25, 0.6)
pad(C['inside1'], s2 + 0.8, ['D3', 'A3', 'E4'], 'violins', 0.18, 0, 0.6, 0.6)

# ------------------------------------------------------------------ S2: skin -> stem cell (curious)
s3 = C['colony']
pad(s2, s3 + 0.5, ['D2'], 'contrabass', 0.26, 0, 1.0)
pad(s2, C['reprogram'], ['D3', 'F3', 'A3'], 'cellos', 0.2, 0, 1.6)
t, k = s2 + 0.3, 0
while t < C['reprogram'] - 0.1:   # soft pizzicato pulse, 75 bpm
    n(t, 'cellos_pizz', ['D3', 'A2', 'F3', 'A2'][k % 4], 0.5, 0.36, -0.2, 0.8)
    if k % 2 == 1:
        n(t + 0.4, 'violins_pizz', ['A4', 'F4', 'E4', 'D5'][(k // 2) % 4], 0.4, 0.28, 0.3, 0.7)
    t += 0.8
    k += 1
for t0, p in [(C['sample'], 'D6'), (C['bench'], 'F6'), (C['tissue'], 'A5')]:
    n(t0, 'hand_chimes', p, 1.4, 0.3, 0.3, 0.55)
# reprogramming: Bb -> A sus, the cell changes; a bright chime on "stem cells"
pad(C['reprogram'], s3 + 0.6, ['Bb2', 'F3', 'D4'], 'cellos', 0.28, 0, 0.9)
pad(C['reprogram'] + 0.3, s3 + 0.6, ['F5', 'A5', 'D6'], 'violins', 0.2, 0.25, 1.2, 0.7)
arp(C['reprogram'], C['stem'], ['Bb4', 'D5', 'F5', 'A5'], 0.2, 'harp', 0.28, -0.3, 0.7)
for p in ['A6', 'D7', 'F7']:
    n(C['stem'] + 0.05, 'glockenspiel', p, 1.6, 0.34, 0.2, 0.6)
n(C['stem'] + 0.05, 'vibraphone', 'D5', 2.0, 0.3, -0.2, 0.6)

# ------------------------------------------------------------------ S3: stem cells -> organoid (building)
s4 = C['scope']
prog = [(s3, ['D2', 'D3', 'A3', 'F4'], ['D3', 'A3', 'F3', 'A3']),
        (C['neurons'], ['Bb1', 'Bb2', 'F3', 'D4'], ['Bb2', 'F3', 'D3', 'F3']),
        (C['gather'], ['F1', 'F2', 'C3', 'A3'], ['F2', 'C3', 'A2', 'C3']),
        (C['inside'], ['C2', 'C3', 'G3', 'E4'], ['C3', 'G3', 'E3', 'G3']),
        (C['organoid'], ['F1', 'F2', 'C3', 'A3'], ['F2', 'C3', 'A2', 'C3'])]
for i, (t0, chord, ost) in enumerate(prog):
    t1 = prog[i + 1][0] if i + 1 < len(prog) else s4
    grow = i / (len(prog) - 1)
    n(t0, 'contrabass', chord[0], t1 - t0 + 0.3, 0.3 + 0.1 * grow, 0, 1, attack=0.4)
    pad(t0, t1 + 0.3, chord[1:], 'cellos', 0.24 + 0.12 * grow, 0, 0.5)
    pad(t0, t1 + 0.3, [chord[2][:-1] + '5', chord[3][:-1] + '5'], 'violins', 0.16 + 0.14 * grow, 0.25, 0.8, 0.8)
    t, k = t0, 0
    while t < t1 - 0.05:   # spiccato ostinato, eighths at 75 bpm
        n(t, 'cellos_spic', ost[k % 4], 0.35, 0.3 + 0.12 * grow, -0.15, 0.8)
        t += 0.4
        k += 1
    arp(t0 + 0.2, t1, [chord[1][:-1] + '4', chord[2][:-1] + '4', chord[3][:-1] + '5', chord[2][:-1] + '5'], 0.4, 'harp', 0.24 + 0.1 * grow, -0.3, 0.7)
# signal molecules: a light rising figure on "right biological signals"
arp(C['signals'], C['signals'] + 1.2, ['D6', 'F6', 'A6', 'C7', 'D7'], 0.2, 'glockenspiel', 0.25, 0.3, 0.45, 1.0)
# the organoid appears
n(C['organoids'] - 0.3, 'timpani', 'F2', 1.6, 0.4, 0, 0.7)
for p in ['A5', 'C6', 'F6', 'A6']:
    n(C['organoids'], 'glockenspiel', p, 1.8, 0.3, 0.2, 0.55)
pad(C['organoids'] - 0.2, s4 + 0.4, ['F3', 'C4'], 'horn', 0.3, -0.1, 0.5, 0.7)

# ------------------------------------------------------------------ S4: assembloids (breath, then the emotional peak)
s5 = C['eyepiece']
pad(s4, C['pair'] + 0.3, ['D2'], 'contrabass', 0.22, 0, 0.6)
pad(s4, C['pair'] + 0.3, ['D3', 'A3'], 'cellos', 0.18, 0, 0.8)
for t0, p in [(s4 + 0.3, 'A4'), (s4 + 1.1, 'D5'), (s4 + 1.9, 'E5')]:
    n(t0, 'upright', p, 1.6, 0.34, 0.1, 0.8)
bld = [(C['pair'], ['Bb1', 'Bb2', 'F3', 'D4']), (C['pair'] + (C['bridge'] - C['pair']) / 2, ['G1', 'G2', 'D3', 'Bb3']),
       (C['bridge'], ['C2', 'C3', 'G3', 'E4'])]
for i, (t0, chord) in enumerate(bld):
    t1 = bld[i + 1][0] if i + 1 < len(bld) else C['assembloid']
    g = (i + 1) / 3
    n(t0, 'contrabass', chord[0], t1 - t0 + 0.3, 0.3 + 0.1 * g, 0, 1, attack=0.3)
    pad(t0, t1 + 0.3, chord[1:], 'cellos', 0.26 + 0.12 * g, 0, 0.4)
    pad(t0, t1 + 0.3, [chord[2][:-1] + '5', chord[3][:-1] + '5'], 'violins', 0.18 + 0.16 * g, 0.25, 0.6, 0.85)
    pad(t0, t1 + 0.3, [chord[2], chord[3]], 'horn', 0.2 + 0.12 * g, -0.15, 0.6, 0.6)
    t, k = t0, 0
    while t < t1 - 0.05:
        n(t, 'cellos_spic', [chord[1], chord[2], chord[1], chord[3][:-1] + '3'][k % 4], 0.35, 0.34 + 0.12 * g, -0.15, 0.8)
        t += 0.4
        k += 1
# growing connections: harp rising in the bridge shot, timpani roll and cymbal into the join
arp(C['bridge'], C['assembloid'] - 0.1, ['C5', 'E5', 'G5', 'C6', 'E6', 'G6'], 0.3, 'harp', 0.3, -0.3, 0.75)
for i in range(int((C['assembloid'] - (C['assembloid'] - 1.2)) / 0.08)):
    n(C['assembloid'] - 1.2 + i * 0.08, 'timpani', 'C3', 0.2, 0.18 + 0.3 * i / 15, 0, 0.7)
n(C['assembloid'] - 1.4, 'sus_cymbal', None, 1.5, 0.3, 0, 0.45)
# the assembloid: F major, a simple melody in the violins over horns and strings
peak, pend = C['assembloid'], s5 + 0.6
n(peak, 'timpani', 'F2', 2.0, 0.55, 0, 0.8)
n(peak, 'contrabass', 'F1', pend - peak, 0.42, 0, 1, attack=0.2)
pad(peak, pend, ['F2', 'C3', 'A3'], 'cellos', 0.42, 0, 0.3)
pad(peak, pend, ['F3', 'A3', 'C4'], 'horn', 0.38, -0.15, 0.4, 0.8)
pad(peak, pend, ['C5', 'F5'], 'violins', 0.3, 0.2, 0.6, 0.8)
mel = [(0.0, 'A5', 1.2), (1.2, 'C6', 0.8), (2.0, 'A5', 0.6), (2.6, 'G5', 0.6), (3.2, 'F5', 1.6)]
for d0, p, d in mel:
    n(peak + 0.15 + d0, 'violins', p, d * 0.98, 0.42, 0.3, 0.9, attack=0.12)
for p in ['F6', 'A6', 'C7']:
    n(C['assembloids'], 'glockenspiel', p, 2.0, 0.3, 0.2, 0.55)

# ------------------------------------------------------------------ S5: research (thoughtful, under the long sentence)
s6 = C['observe']
sec5 = [(s5, ['D2', 'A2', 'F3', 'E4']), (C['compare'], ['Bb1', 'F2', 'D3', 'A3']), (C['models'], ['G1', 'D2', 'Bb2', 'F3']),
        (C['think'], ['A1', 'E2', 'A2', 'D3'])]
for i, (t0, chord) in enumerate(sec5):
    t1 = sec5[i + 1][0] if i + 1 < len(sec5) else s6
    n(t0, 'contrabass', chord[0], t1 - t0 + 0.3, 0.26, 0, 1, attack=0.6)
    pad(t0, t1 + 0.3, chord[1:], 'cellos', 0.22, 0, 0.8)
    pad(t0 + 0.2, t1 + 0.3, [chord[2][:-1] + '5'], 'violins', 0.14, 0.25, 1.0, 0.7)
motif = ['A4', 'D5', 'E5', 'F5', 'E5', 'D5', 'A4', 'C5']
t, k = s5 + 0.4, 0
while t < s6 - 0.4:    # a quiet piano figure, one note every 0.8 s
    if C['think'] - 0.1 < t:
        p = ['E5', 'D5', 'C#5'][k % 3]
    elif C['models'] - 0.1 < t:
        p = ['F5', 'D5', 'Bb4', 'C5'][k % 4]
    else:
        p = motif[k % len(motif)]
    n(t, 'upright', p, 1.4, 0.28 + 0.05 * (k % 4 == 0), 0.15, 0.75)
    if k % 2 == 0:
        n(t, 'vibraphone', p[:-1] + str(int(p[-1]) + 1), 1.2, 0.18, -0.25, 0.4)
    t += 0.8
    k += 1
for t0 in [C['activity'], C['models']]:
    arp(t0, t0 + 1.0, ['D6', 'A6', 'E7', 'F7'], 0.12, 'glockenspiel', 0.18, 0.3, 0.4, 0.8)

# ------------------------------------------------------------------ S6: possibilities, hope, sunrise, title
sec6 = [(s6, ['Bb1', 'Bb2', 'F3', 'D4']), (C['spread'], ['F1', 'F2', 'C3', 'A3']), (C['brain'], ['G1', 'G2', 'D3', 'Bb3']),
        (C['montage'], ['C2', 'C3', 'G3', 'E4']), (C['hope'], ['F1', 'F2', 'C3', 'A3']), (C['hope'] + (C['reveal'] - C['hope']) / 2, ['D1', 'D2', 'A2', 'F3']),
        (C['reveal'], ['Bb0', 'Bb1', 'F2', 'D3']), (C['reveal'] + (C['title'] - C['reveal']) / 2, ['C1', 'C2', 'G2', 'E3']), (C['title'], ['F1', 'F2', 'C3', 'A3'])]
for i, (t0, chord) in enumerate(sec6):
    last = i + 1 == len(sec6)
    t1 = DUR - 0.2 if last else sec6[i + 1][0]
    g = min(1.0, 0.35 + i / (len(sec6) - 1))
    n(t0, 'contrabass', chord[0] if int(chord[0][-1]) >= 1 else chord[1], t1 - t0 + (0 if last else 0.3), 0.3 + 0.15 * g, 0, 1, attack=0.4)
    pad(t0, t1 + (0 if last else 0.3), chord[1:], 'cellos', 0.24 + 0.18 * g, 0, 0.5)
    pad(t0, t1 + (0 if last else 0.3), [chord[2][:-1] + '5', chord[3][:-1] + '5', chord[1][:-1] + '6'], 'violins', 0.16 + 0.2 * g, 0.25, 0.7, 0.8)
    if t0 >= C['hope'] - 0.01:
        pad(t0, t1 + (0 if last else 0.3), [chord[2][:-1] + '3', chord[3][:-1] + '4'], 'horn', 0.22 + 0.16 * g, -0.15, 0.6, 0.7)
    if not last:
        arp(t0, t1, [chord[1][:-1] + '4', chord[2][:-1] + '4', chord[3][:-1] + '5', chord[2][:-1] + '5'], 0.4, 'harp', 0.22 + 0.12 * g, -0.3, 0.7)
# montage: a gentle pulse
t, k = C['montage'], 0
while t < C['hope'] - 0.05:
    n(t, 'cellos_spic', ['C3', 'G3', 'E3', 'G3'][k % 4], 0.35, 0.38, -0.15, 0.8)
    if k % 4 == 0:
        n(t, 'timpani', 'C3', 0.8, 0.28, 0, 0.6)
    t += 0.4
    k += 1
# hope: the theme returns, warmer
mel2 = [(0.3, 'A5', 1.2), (1.5, 'C6', 0.8), (2.3, 'D6', 0.8), (3.1, 'C6', 1.6)]
for d0, p, d in mel2:
    n(C['hope'] + d0, 'violins', p, d * 0.98, 0.38, 0.3, 0.85, attack=0.15)
n(C['reveal'] - 1.2, 'sus_cymbal', None, 1.4, 0.26, 0, 0.4)
for i in range(14):
    n(C['title'] - 1.1 + i * 0.08, 'timpani', 'C3', 0.2, 0.15 + 0.25 * i / 14, 0, 0.6)
# title: full F major, harp sweep, bells, then a long decay
n(C['title'], 'timpani', 'F2', 3.0, 0.55, 0, 0.8)
arp(C['title'], C['title'] + 1.2, ['F4', 'A4', 'C5', 'F5', 'A5', 'C6', 'F6', 'A6', 'C7', 'F7'], 0.11, 'harp', 0.32, -0.2, 0.8, 2.5)
n(C['title'], 'tubular_bells', 'F4', 4.0, 0.4, 0.15, 0.5)
n(C['title'], 'tubular_bells', 'C5', 4.0, 0.32, -0.15, 0.45)
for p in ['A5', 'C6', 'F6']:
    n(C['title'] + 0.6, 'glockenspiel', p, 2.5, 0.24, 0.2, 0.5)

music = S.render(ev, dur=DUR + 0.5, master=False)


# a soft synthetic choir under the hope and the title ("ah")
def choir(pitches, d, att=1.8, rel=1.2, v=0.5):
    x = t_(d)
    out = np.zeros(len(x))
    for p in pitches:
        f0 = S.hz(p)
        for _ in range(6):
            det = 2 ** (rng.uniform(-8, 8) / 1200)
            vib = 1 + 0.005 * np.sin(2 * np.pi * (5.0 + rng.uniform(-0.5, 0.5)) * x + rng.uniform(0, 6))
            ph = np.cumsum(f0 * det * vib) / SR
            out += 2 * (ph % 1) - 1
    form = bp(out, 600, 900) + bp(out, 1050, 1350) * 0.55 + bp(out, 2400, 2900) * 0.22 + bp(noise(d), 500, 3000) * 0.02 * len(pitches)
    env = np.minimum(1, x / att) * np.minimum(1, np.maximum(0, d - x) / rel)
    return norm(lp(form, 4500)) * env * v


ch = choir(['F3', 'A3', 'C4', 'F4'], DUR - C['hope'] - 0.3)
add(music, ch, C['hope'], 0.22, -0.2)
add(music, np.roll(ch, 1201), C['hope'], 0.22, 0.2)
ch1 = choir(['D3', 'A3', 'D4'], C['skin'] - 0.5, att=2.5, rel=1.5)   # a faint mysterious "ah" in the opening
add(music, ch1, 0.5, 0.12, 0.0)
music = S.room(music, size=0.62, mix=0.26)
# fade the very end with the picture
tt = np.arange(len(music)) / SR
music *= np.clip((DUR - tt) / 1.2, 0, 1)[:, None] ** 1.5
music = music[: int(DUR * SR)]
os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
sf.write(os.path.join(HERE, 'out', 'score.wav'), music.astype(np.float32), SR)
used = sorted({e['inst'] for e in ev})
open(os.path.join(HERE, 'out', 'instruments.json'), 'w').write(json.dumps(used))
print('score', round(len(music) / SR, 2), 's;', len(ev), 'notes;', used)
