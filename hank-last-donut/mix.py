# Sound for "Hank: The Last Donut": an original mock-epic score (sampled chamber orchestra + a synthesized choir),
# ambience beds, foley on the picture's events, and the voices, all placed from timeline.json (exported from story.js).
# Writes mix.wav (48 kHz stereo) plus stems/ (music, sfx, voice) for checking.
# Usage: LIB=~/lemo-opuscar $LIB/.venv/bin/python mix.py [out.wav]
import sys, os, json, numpy as np, soundfile as sf, soxr
HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.environ.get('LIB', os.path.expanduser('~/lemo-opuscar'))
sys.path.insert(0, LIB)
from core.audio import sampler as S
from core.audio.sfx import SR, t_, bp, lp, hp, noise, norm, brown, click, whoosh, creak, thump, step, compress, limit, add

TL = json.load(open(os.path.join(HERE, 'timeline.json')))
T, VO, DUR = TL['T'], TL['VO'], TL['DUR']
DURS = json.load(open(os.path.join(HERE, 'voices', 'dur.json')))
N = int(DUR * SR); tt = np.arange(N) / SR
rng = np.random.default_rng(7); S.seed(7)
B, E8 = .625, .3125                      # quarter and eighth at 96 BPM (one bar = 2.5 s)
def curve(keys): k = np.array(keys, float); return np.interp(tt, k[:, 0], k[:, 1])
def db(x): return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12)
def rms_to(x, target_db):
    a = x[np.abs(x).max(axis=-1) > 1e-4] if x.ndim == 2 else x[np.abs(x) > 1e-4]
    return x * 10 ** ((target_db - db(a)) / 20)

# ———————————————————————————————————————— SCORE ————————————————————————————————————————
ev = []
def n(t, inst, p, d, v, pan=0, g=1.0, **k): ev.append(dict(t=t, inst=inst, pitch=p, dur=d, vel=v, pan=pan, gain=g, **k))
def arp(t, inst, ps, step_, d, v, pan=0, g=1.0):
    for i, p in enumerate(ps): n(t + i * step_, inst, p, d, v, pan, g)
CMAJ = ['C', 'D', 'E', 'F', 'G', 'A', 'B']
def scale(lo, hi, names=CMAJ):
    out = []
    for o in range(1, 9):
        for nm in names:
            m = S.midi(f'{nm}{o}')
            if S.midi(lo) <= m <= S.midi(hi): out.append(m)
    return out

# A. Office (0–6.25): office bed only, then the glockenspiel "sparkle" on "ONE donut" and a horn pickup as he stands
arp(T['shock'], 'glockenspiel', ['C6', 'E6', 'G6', 'C7'], .06, 1.2, .55, .2)
arp(T['shock'] + .02, 'harp', scale('C5', 'C7')[::2], .03, 1.0, .35, -.2)
for t0, p, d, v in [(5.0, 'G3', .28, .42), (5.3125, 'C4', .28, .48), (5.625, 'E4', .6, .55)]: n(t0, 'horn_stac' if d < .5 else 'horn', p, d, v, .1)

# B. The quest (6.25–13.3): fanfare, then a strings ostinato for the run; it stops dead when the doors shut
n(6.25, 'timpani', 'C3', 1.5, .75); n(6.875, 'timpani', 'G2', 1.0, .5)
for t0, chord, bass in [(6.25, ['C3', 'G3', 'C4', 'E4'], 'C2'), (7.5, ['F3', 'A3', 'C4'], 'F2'), (8.75, ['G3', 'B3', 'D4'], 'G2')]:
    for p in chord: n(t0, 'horn', p, 1.2, .48, -.15)
    n(t0, 'contrabass', bass, 1.25, .5, .1); n(t0, 'cellos', bass[0] + '3', 1.25, .45, .15)
    arp(t0, 'harp', [chord[0][:-1] + '4', chord[1][:-1] + '4', chord[-1][:-1] + '5', chord[0][:-1] + '5'], .04, 1.2, .4, -.3)
for b0, p, bl in [(0, 'G4', .75), (.75, 'G4', .25), (1, 'C5', 1.5), (2.5, 'D5', .5), (3, 'E5', 1), (4, 'D5', .5), (4.5, 'C5', .5), (5, 'D5', 1.25)]:
    n(6.25 + b0 * B, 'horn', p, bl * B * .95, .62, .1)
OST = {'C': ['G4', 'C5', 'E5', 'C5'], 'F': ['A4', 'C5', 'F5', 'C5'], 'G': ['B4', 'D5', 'G5', 'D5']}
t0 = 9.375
while t0 < T['closed'] - .01:
    ch = 'C' if t0 < 11.25 else 'F' if t0 < 12.5 else 'G'
    k = int(round((t0 - 9.375) / E8))
    n(t0, 'violins_spic', OST[ch][k % 4], .28, .42 + .1 * (k % 4 == 0), .25)
    if k % 2 == 0: n(t0, 'cellos_spic', {'C': 'C3', 'F': 'F2', 'G': 'G2'}[ch], .28, .5, -.2)
    t0 += E8
for t0 in [10.0, 11.25]: n(t0, 'timpani', 'C3' if t0 < 11 else 'F2', 1.0, .45)
arp(11.25, 'harp', scale('F4', 'F6')[::1][:12], .025, .8, .35, -.3)
for p in ['G4', 'B4', 'D5']: n(12.5, 'violins_trem', p, T['closed'] - 12.5, .4, .3, attack=.4)
for p in ['G3', 'D4']: n(12.5, 'horn', p, T['closed'] - 12.5, .45, -.1, attack=.3)
n(T['closed'] + .3, 'cellos_pizz', 'G2', 1.5, .5, 0)                 # one sad plink: breath

# C. The printer beast (15.0–21.0): D minor ostinato in the low strings, accelerating; horn stabs; tremolo storm
OSTB = ['D3', 'D3', 'F3', 'D3', 'G#3', 'D3', 'A3', 'D3']
t0, k = 15.0, 0
while t0 < T['stormEnd'] - .01:
    stp = E8 if t0 < T['jam'] else .25 if t0 < T['slide'] else .2083
    n(t0, 'cellos_spic', OSTB[k % 8], stp * .9, .45 + .15 * min(1, (t0 - 15) / 6), -.15)
    if k % 2 == 0: n(t0, 'contrabass_pizz', 'D2', .4, .5, .1)
    if k % 4 == 0: n(t0, 'timpani', 'D3', .8, .4 + .3 * min(1, (t0 - 15) / 6))
    t0 += stp; k += 1
for p in ['D3', 'G#3']: n(T['jam'], 'horn_stac', p, .4, .7, -.1)
for p in ['D3', 'A3', 'D4']: n(T['storm'], 'horn', p, 1.6, .62, -.1)
for p in ['A5', 'D6', 'Eb6']: n(T['storm'], 'violins_trem', p, T['stormEnd'] - T['storm'], .45, .35, attack=1.5)
for i in range(int((T['up'] - T['slide']) / .07)): n(T['slide'] + i * .07, 'timpani', 'D3', .2, .3 + .4 * i / 20)   # roll under the slide
for p in ['D2', 'D3', 'A3']: n(T['stormEnd'], 'horn', p, .9, .75, 0)
n(T['stormEnd'], 'timpani', 'D3', 1.5, .85)
arp(T['stormEnd'] + .2, 'harp', scale('D4', 'D6')[::-1], .022, .7, .3, .3)

# D. The break room (22.5–28.9): a dark pad; the bell on the switch; a choir and strings swell for the treasure
for p, inst, v in [('D3', 'cellos', .28), ('A3', 'cellos', .22), ('D2', 'contrabass', .25)]: n(22.5, inst, p, T['click'] - 22.5, v, 0, attack=.8)
n(T['click'] + .05, 'tubular_bells', 'C5', 4.0, .7, .1); n(T['click'] + .05, 'tubular_bells', 'G4', 4.0, .45, -.1)
for p, inst, v in [('C3', 'cellos', .4), ('C2', 'contrabass', .38), ('E5', 'violins', .32), ('G5', 'violins', .3)]: n(T['click'] + .2, inst, p, 28.9 - T['click'] - .2, v, .2, attack=1.2)
arp(T['click'] + .1, 'harp', scale('C4', 'C7'), .028, 1.5, .35, -.3)
for i in range(10): n(24.9 + i * .38, 'glockenspiel', ['C7', 'G6', 'E7', 'C7', 'A6', 'G6', 'E6', 'G6', 'C7', 'E7'][i], .8, .18 + .04 * (i % 3), .3 * (-1) ** i)
# E. The lid (31.6): item-get arpeggio, then the deflated tuba
arp(T['lid'], 'glockenspiel', ['C6', 'E6', 'G6', 'C7', 'E7', 'G7'], .07, 1.2, .5, .1)
arp(T['lid'] + .03, 'harp', scale('C5', 'C7')[::2], .035, 1.0, .3, -.2)
# G. The end (46.5–52.5): "wah, wah, wah, waaah", a harp falling under the card, one last plink
for t0, p in [(46.8, 'G2'), (47.25, 'F#2'), (47.7, 'F2')]: n(t0, 'tuba_stac', p, .4, .62, -.05); n(t0, 'horn_stac', p[:-1] + '3', .4, .45, .1)
arp(T['card'], 'harp', scale('C4', 'C6')[::-1], .045, 1.4, .32, .25)
n(50.6, 'harp', 'E2', 2.0, .35, 0); n(50.6, 'harp', 'B2', 2.0, .3, 0)

music = S.render(ev, dur=DUR, master=False)

def bent(x, c1, start=.35):   # glide down to c1 cents over the tail of the note
    m = len(x); u = np.clip((np.arange(m) / m - start) / (1 - start), 0, 1); r = 2 ** ((c1 * u) / 1200)
    pos = np.cumsum(r); pos = pos[pos < m - 1]; return np.interp(pos, np.arange(m), x)
add(music, S.note('tuba', 'Eb2', .38, .55), T['tuba'], 1.8, -.05)
add(music, bent(S.note('tuba', 'D2', 1.3, .6), -110), T['tuba'] + .42, 1.9, -.05)
add(music, bent(S.note('tuba', 'E2', 2.0, .62), -90, .5), 48.15, 1.4, -.05)
add(music, S.note('horn', 'E3', 1.8, .45), 48.15, .8, .1)

# synthesized choir ("ah"): detuned saw voices with vibrato through vowel formants
def choir(pitches, d, att=1.6, rel=.35, v=.5):
    x = t_(d); out = np.zeros(len(x))
    for p in pitches:
        f0 = S.hz(p)
        for k in range(6):
            det = 2 ** ((rng.uniform(-9, 9)) / 1200); vib = 1 + .006 * np.sin(2 * np.pi * (5.2 + rng.uniform(-.5, .5)) * x + rng.uniform(0, 6))
            ph = np.cumsum(f0 * det * vib) / SR; out += 2 * (ph % 1) - 1
    form = bp(out, 600, 900) * 1.0 + bp(out, 1050, 1350) * .55 + bp(out, 2400, 2900) * .25 + bp(noise(d), 500, 3000) * .02 * len(pitches)
    env = np.minimum(1, x / att) * np.minimum(1, np.maximum(0, d - x) / rel)
    return norm(lp(form, 5000)) * env * v
ch = choir(['C4', 'E4', 'G4', 'C5'], 28.9 - (T['click'] + .15))
add(music, ch, T['click'] + .15, .55, -.15); add(music, np.roll(ch, 911), T['click'] + .15, .55, .15)
music = S.room(music, size=.55, mix=.22)

# ———————————————————————————————————————— AMBIENCE ————————————————————————————————————————
amb = np.zeros((N, 2))
office_g = curve([(0, .9), (13.3, .9), (14.6, .35), (15.0, 0), (52.5, 0)])
ac = lp(brown(DUR), 220) * .5 + np.sin(2 * np.pi * 120 * tt) * .03
add(amb, ac * office_g * .5, 0, 1, -.2); add(amb, np.roll(ac, 7001) * office_g * .5, 0, 1, .2)
# distant keyboards (the coworkers typing)
for t0 in np.sort(rng.uniform(0, 15.0, 160)):
    add(amb, lp(click(rng.uniform(1.5, 2.3), 1), 4500), t0, .05 * office_g[int(t0 * SR)], rng.uniform(-.8, .8))
hall_g = curve([(0, 0), (14.4, 0), (15.0, .8), (22.2, .8), (22.6, .25), (46.2, .25), (47, .1), (52.5, 0)])
buzz = (np.sin(2 * np.pi * 120 * tt) + .4 * np.sin(2 * np.pi * 240 * tt) + .2 * np.sign(np.sin(2 * np.pi * 120 * tt))) * .02 + hp(lp(noise(DUR), 3000), 200) * .01
add(amb, buzz * hall_g, 0, 1, 0)
fridge_g = curve([(0, 0), (22.1, 0), (22.6, 1), (46.25, 1), (47.0, .5), (52.5, .2)])
fridge = (np.sin(2 * np.pi * 50 * tt) * .5 + np.sin(2 * np.pi * 100 * tt) * .35 + np.sin(2 * np.pi * 150 * tt) * .15) * .035 + lp(brown(DUR), 300) * .05
add(amb, fridge * fridge_g, 0, 1, .4)

# ———————————————————————————————————————— FOLEY ————————————————————————————————————————
fx = np.zeros((N, 2))
def soft_step(v=1.0, f=95):        # sole on carpet
    d = .09; x = t_(d); return norm(lp(noise(d), 900) * np.exp(-x / .018) + np.sin(2 * np.pi * f * x) * np.exp(-x / .02) * .6) * v
def tile_step(v=1.0):              # hard sole on tile
    a, b = step(1), soft_step(1, 130); a = np.pad(a, (0, max(0, len(b) - len(a)))); return norm(a * .6 + b * .7) * v
def wood_step(v=1.0):
    d = .1; x = t_(d); return norm(lp(noise(d), 2200) * np.exp(-x / .012) + np.sin(2 * np.pi * 160 * x) * np.exp(-x / .03) * .7) * v
def cloth(d=.3, v=1.0): x = t_(d); return norm(bp(noise(d), 800, 5000) * np.sin(np.pi * x / d) ** 2) * v
def tone(f, d, v=1.0, wave='sin'):
    x = t_(d); s = np.sin(2 * np.pi * f * x) if wave == 'sin' else np.sign(np.sin(2 * np.pi * f * x)) * .6
    e = np.minimum(1, x / .005) * np.minimum(1, (d - x) / .01); return s * e * v
def blip(fs, d=.07, v=1.0): return np.concatenate([tone(f, d, 1) for f in fs]) * v
def servo(d=.45, f0=380, f1=560, v=1.0):
    x = t_(d); f = f0 + (f1 - f0) * np.sin(np.pi * x / d); ph = np.cumsum(f) / SR
    return norm(bp(2 * (ph % 1) - 1, 300, 3000) * np.sin(np.pi * x / d) ** .5) * v

# office: Hank typing, the chair as he jolts and stands
for t0 in np.arange(.05, .9, .095): add(fx, click(rng.uniform(1.7, 2.1), 1), t0, .16, -.1)
add(fx, creak(1), T['shock'], .35, -.1); add(fx, cloth(.25), T['shock'], .2, -.1)
add(fx, lp(noise(.5), 700) * np.sin(np.pi * t_(.5) / .5), T['stand'], .25, -.1); add(fx, creak(1), T['stand'] + .1, .3, -.1); add(fx, cloth(.3), T['stand'], .2)
# the dash: carpet then tile, a step every 0.2 s
for t0 in np.arange(T['run'] + .05, 10.95, .2): add(fx, soft_step(1), t0, .45 if t0 > 10 else .25, rng.uniform(-.2, .2))
for t0 in np.arange(10.95, 12.2, .2): add(fx, tile_step(1), t0, .5, rng.uniform(-.1, .3))
add(fx, cloth(.35), 12.0, .25, .2)
# elevator: murmur inside, the doors, the thunk and the DING
murm = bp(noise(3.3), 250, 1400) * (.5 + .5 * np.sin(2 * np.pi * 3.1 * t_(3.3)) * np.sin(2 * np.pi * 1.7 * t_(3.3)))
add(fx, norm(murm) * np.minimum(1, t_(3.3) / .5), 10.0, .05, .5)
dd = T['closed'] - T['close']; xm = t_(dd)
motor = norm(bp(noise(dd), 150, 700) * .6 + np.sin(2 * np.pi * 110 * xm) * .4) * np.sin(np.pi * xm / dd) ** .5
add(fx, motor, T['close'], .3, .5)
add(fx, thump(1, 85), T['closed'], .55, .5); add(fx, click(.6, 1), T['closed'], .25, .5)
dg = S.note('hand_chimes', 'A5', 2.5, .75); add(fx, dg, T['ding'], .5, .4)
# printer: idle hum, error beeps synced with the red light, motor grind, paper storm, flickering tubes
idle = (np.sin(2 * np.pi * 60 * tt) * .5 + bp(noise(DUR), 200, 900) * .5) * curve([(0, 0), (14.6, 0), (15.2, .3), (16.4, .3), (16.6, 0), (52.5, 0)]) * .05
add(fx, idle, 0, 1, -.1)
for t0 in np.arange(16.5, 22.45, .5): add(fx, bp(tone(2400, .12, 1, 'sq'), 1500, 4000), t0, .14, -.1)
gd = T['stormEnd'] - T['jam']; xg = t_(gd); f = 55 * (1 + .05 * np.sin(2 * np.pi * .7 * xg))
saw = 2 * ((np.cumsum(f) / SR) % 1) - 1
grind = norm(lp(saw, 900) * (.6 + .4 * np.sin(2 * np.pi * 11 * xg)) + bp(noise(gd), 400, 2200) * (np.sin(2 * np.pi * 17 * xg) > .3) * .8)
grind *= np.minimum(1, xg / .4) * np.minimum(1, (gd - xg) / .3)
add(fx, grind, T['jam'], .22, -.1)
wd = .8; xw = t_(wd); add(fx, norm(np.sin(2 * np.pi * np.cumsum(900 * (1 - .8 * xw / wd)) / SR) * np.exp(-xw / .35)), T['stormEnd'], .12, -.1)   # power-down whine
pd_ = T['stormEnd'] - T['storm']; xp = t_(pd_)
flutter = bp(noise(pd_), 1800, 7500) * np.abs(np.sin(2 * np.pi * 19 * xp + np.sin(2 * np.pi * 3 * xp) * 2)) * np.minimum(1, xp / .4) * np.minimum(1, (pd_ - xp) / .4)
add(fx, norm(flutter), T['storm'], .16, .2)
for t0 in np.sort(rng.uniform(T['storm'], T['stormEnd'] - .3, 22)): add(fx, whoosh(.14, 1), t0, .1, rng.uniform(-.6, .6))
for k in range(int(T['storm'] * 4.8) + 1, int(T['stormEnd'] * 4.8)):
    if k % 2 == 0: add(fx, hp(noise(.03), 2000) * np.exp(-t_(.03) / .006) + tone(120, .03, .5, 'sq'), k / 4.8, .12, .0)   # tube re-strike
add(fx, cloth(.25), T['duck'], .3, .1)
for t0 in np.arange(15.05, 16.5, .3): add(fx, tile_step(1), t0, .35, .1)
add(fx, bp(tone(2100, .14, 1) * np.linspace(1, 1.3, len(t_(.14))), 1200, 5000), T['slide'] + .05, .12, 0)   # shoe squeak
sd = T['up'] - T['slide']; add(fx, norm(lp(noise(sd), 1200)) * np.sin(np.pi * t_(sd) / sd), T['slide'], .22, 0)
add(fx, cloth(.3), T['up'], .25)
for t0 in np.arange(21.02, 22.0, .2): add(fx, tile_step(1), t0, .45, -.1)
# break room: tiptoes, the switch, the lamp, footsteps on wood, the kneel, the lid
for t0 in np.arange(22.95, 23.7, .36): add(fx, tile_step(1), t0, .12, -.1)
add(fx, click(.75, 1), T['click'], .7, .1); add(fx, click(1.3, 1), T['click'] + .03, .3, .1)
lamp_on = (np.sin(2 * np.pi * 120 * tt) * .5 + bp(noise(DUR), 2000, 6000) * .2) * curve([(0, 0), (T['click'], 0), (T['click'] + .05, .5), (T['click'] + .6, .12), (46.25, .12), (47, .05), (52.5, 0)]) * .06
add(fx, lamp_on, 0, 1, 0)
for t0 in np.arange(T['walk'] + .05, T['kneel'] - .1, .2): add(fx, wood_step(1), t0, .4 if t0 < 27.5 else .5, rng.uniform(-.3, .3))
add(fx, thump(1, 80), T['kneel'], .45, .1); add(fx, cloth(.3), T['kneel'], .3, .1)
add(fx, creak(1), T['lid'], .25, 0); add(fx, cloth(.45), T['lid'], .2, 0); add(fx, wood_step(.6), T['lidOpen'], .2, 0)
for k in range(9): add(fx, click(rng.uniform(2.6, 3.4), 1), T['lidOpen'] + .02 + k * .028 + rng.uniform(0, .015), .05, rng.uniform(-.2, .2))   # crumbs settle
# the AI: blips before it talks, a servo on the wave, one satisfied blip after the last line
a1 = next(v for v in VO if v['id'] == 'a1'); a2 = next(v for v in VO if v['id'] == 'a2')
add(fx, blip([880, 1320], .06), a1['t'] - .22, .16, -.3); add(fx, servo(.45), a1['t'] + .05, .14, -.3)
add(fx, blip([1320, 990], .06), a2['t'] - .2, .16, -.3)
add(fx, blip([1047, 1319, 1568], .06), a2['t'] + DURS['a2'] + .25, .18, -.3)
add(fx, servo(.5, 420, 620), T['plant'] + .7, .12, -.3)
# Hank: rises, three steps, deflates, faceplants
add(fx, cloth(.3), T['rise'], .3, .1)
for t0 in [38.98, 39.1, 39.22]: add(fx, wood_step(1), t0, .4, 0)
add(fx, cloth(.5, .6), 45.05, .2, 0)
add(fx, thump(1, 55), T['plant'], 1.0, 0); add(fx, norm(lp(noise(.35), 600)) * np.exp(-t_(.35) / .08), T['plant'] + .01, .6, 0); add(fx, cloth(.3), T['plant'], .35, 0)
wd2 = .9; xw2 = t_(wd2); add(fx, norm(lp(noise(wd2), 400) * np.sin(np.pi * xw2 / wd2) ** 2 + np.sin(2 * np.pi * 48 * xw2) * np.sin(np.pi * xw2 / wd2)), T['card'] - .25, .35, 0)   # the card lands

# ———————————————————————————————————————— VOICES ————————————————————————————————————————
voice = np.zeros((N, 2))
def robot(y):
    x = np.arange(len(y)) / SR
    y = bp(y, 170, 6500) * (.8 + .2 * np.sin(2 * np.pi * 48 * x))
    dl = int(.0055 * SR); y = y + .35 * np.concatenate([np.zeros(dl), y[:-dl]])
    sh = np.repeat(y[::4], 4)[:len(y)]; return .75 * y + .25 * lp(sh, 9000)
PAN = {'COWORKER': -.25, 'HANK': .05, 'AI': -.3, 'NARRATOR': 0}
for v in VO:
    x, sr = sf.read(os.path.join(HERE, 'voices', v['id'] + '.wav'), dtype='float32')
    if x.ndim > 1: x = x.mean(1)
    x = soxr.resample(x, sr, SR).astype(np.float64)
    who = v.get('who') or 'NARRATOR'
    if who == 'AI': x = robot(x)
    if who != 'NARRATOR': x = lp(hp(x, 110), 7000)          # on-screen voices sit in the room
    else: x = hp(x, 70)
    x = compress(norm(x, .9), thr=.22, ratio=3.5)
    x = rms_to(x, -17 if who != 'NARRATOR' else -16.5)
    if v['id'] == 'h2': x *= .8                              # the whisper stays a whisper
    add(voice, x, v['t'], 1.0, PAN[who])
voice = S.room(voice, size=.25, mix=.08)

# ———————————————————————————————————————— MIX ————————————————————————————————————————
# per-line auto-duck of the music, about 10 dB, with a short attack and a slower release
duck = np.ones(N)
for v in VO:
    a, b = v['t'] - .15, v['t'] + DURS[v['id']] + .25
    duck = np.minimum(duck, 1 - .62 * np.clip(np.minimum((tt - a) / .15, (b + .4 - tt) / .4), 0, 1))
music = rms_to(music, -25.5) * duck[:, None]
fx = rms_to(fx, -29); amb = rms_to(amb, -36)
mix = music + fx + amb + voice
mix *= curve([(0, 0), (.3, 1), (DUR - 1.0, 1), (DUR, 0)])[:, None]
for c in range(2): mix[:, c] = limit(mix[:, c], .95)
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'mix.wav')
sf.write(out, mix.astype(np.float32), SR)
os.makedirs(os.path.join(HERE, 'stems'), exist_ok=True)
for nm, x in [('music', music), ('sfx', fx + amb), ('voice', voice)]: sf.write(os.path.join(HERE, 'stems', nm + '.wav'), x.astype(np.float32), SR)
print(out, f'{DUR:.2f}s', 'rms dB  music', round(db(music), 1), 'fx', round(db(fx), 1), 'amb', round(db(amb), 1), 'voice', round(db(voice), 1))
print('\n'.join(S.credits(sorted({e['inst'] for e in ev} | {'tuba', 'horn', 'hand_chimes'}))))
