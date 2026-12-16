# Sound effects for "The Civilization Inside Your Mouse", all synthesised. Every effect is placed from
# blender/inputs.py (what the hand does) and the shot list, so each sound lands on the frame of its action:
# the glide follows the hand's speed, each click is a click, each new picture a shutter tick, each report a ping.
# Writes audio/out/sfx.wav (48 kHz stereo). usage: /root/lemo-opuscar/.venv/bin/python audio/sfx.py
import math, os, sys
import numpy as np, soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, '/root/lemo-opuscar')
sys.path.insert(0, os.path.join(HERE, '..', 'blender'))
import inputs as I  # noqa: E402
from core.audio.sfx import (SR, add, bp, brown, clack, click, ding, env_exp, hp, lp, noise, norm, pop, quindar,  # noqa: E402
                            rumble, step, t_, thump, whoosh)

DUR = I.DURATION + 0.6
rng = np.random.default_rng(3)
buf = np.zeros((int(DUR * SR), 2))


def tone(f, d, v=1.0, wave='sine'):
    tt = t_(d)
    x = np.sin(2 * np.pi * f * tt) if wave == 'sine' else np.sign(np.sin(2 * np.pi * f * tt))
    fade = np.minimum(1, np.minimum(tt / 0.005, (d - tt) / 0.01))
    return x * fade * v


def seg_env(n, a, r):
    tt = np.arange(n) / SR
    d = n / SR
    return np.minimum(1, np.minimum(tt / a, np.maximum(0, d - tt) / r))


import json
import beats as B  # noqa: E402
SHOTS = json.load(open(os.path.join(HERE, '..', 'render', 'shots.json')))   # python3 blender/export_shots.py
EXT = [(s['start'], s['end']) for s in SHOTS if s['kind'] != 'in']          # outside the shell: room tone


def kind_at(t):
    for s in SHOTS:
        if s['start'] <= t < s['end']:
            return s['kind']
    return 'in'


N = len(buf)


def fit(a):
    """trim or pad a whole-film signal to the buffer length."""
    return a[:N] if len(a) >= N else np.pad(a, (0, N - len(a)))


def is_ext(t):
    return any(a <= t < b for a, b in EXT)


def curve(f, n=None):
    """sample a function of time at the audio rate (via 200 Hz control points)."""
    n = n or len(buf)
    ct = np.arange(0, n / SR + 0.01, 0.005)
    cv = np.array([f(x) for x in ct])
    return np.interp(np.arange(n) / SR, ct, cv)


# ---------------- beds
# outside: quiet room tone under every exterior shot; inside: electrical hum + coil whine + air
ext_mask = curve(lambda x: 1.0 if is_ext(x) else 0.0)
ext_mask = np.convolve(ext_mask, np.ones(480) / 480, mode='same')  # 10 ms crossfades at the cuts
room = norm(lp(fit(brown(DUR)), 500)) * 0.03
tt = fit(t_(DUR))
hum = sum(a * np.sin(2 * np.pi * f * tt) for f, a in ((100, 1.0), (200, 0.5), (300, 0.25), (500, 0.1)))
hum = hum * (1 + 0.1 * np.sin(2 * np.pi * 0.3 * tt))
whine = np.sin(2 * np.pi * 9400 * tt) * 0.06
air = lp(fit(brown(DUR)), 900) * 0.6
bed = norm(hum * 0.5 + whine + air) * 0.05
mono = room * ext_mask + bed * (1 - ext_mask)
buf += np.stack([mono, mono], 1)

# the glide: felt feet on wood, loudness and brightness following the hand's speed (sharp stop at 61.15)
spd = curve(I.speed)
g = bp(fit(noise(DUR)), 250, 3500) * 0.6 + lp(fit(brown(DUR)), 400) * 0.8
grain = 1 + 0.35 * np.sin(2 * np.pi * np.cumsum(6 + 30 * spd) / SR)  # wood-grain flutter speeds up with the hand
glide_out = g * grain * spd ** 0.8
glide_in = lp(glide_out, 500) * 0.6  # inside the shell it is a low rumble through the plastic
gl = glide_out * ext_mask * 0.22 + glide_in * (1 - ext_mask) * 0.16
buf += np.stack([gl, gl], 1)

# the crowd: tiny metal feet everywhere; density follows how hard the whole city is working
def density(x):
    a = np.mean([I.activity(d, x) for d in ('sensor', 'illum', 'proc', 'click', 'comms')])
    return 0 if is_ext(x) else 6 + 90 * a
t = 2.2
while t < DUR - 0.3:
    dn = density(t)
    if dn:
        st = step(1.0)
        st = lp(st, 6000) if rng.random() < 0.5 else st
        add(buf, st, t, 0.018 + 0.03 * rng.random(), rng.uniform(-0.8, 0.8))
        t += rng.exponential(1.0 / dn)
    else:
        t += 0.05

# ---------------- events, all from the hand and the shot list
# a soft whoosh on every cut between the inside and the real-mouse views (exterior, cutaway, sensor die, screen)
for a, b in zip(SHOTS, SHOTS[1:]):
    if a['kind'] != b['kind'] and b['start'] > 2.0:
        add(buf, whoosh(0.5, 1.0), b['start'] - 0.3, 0.07, rng.uniform(-0.4, 0.4))
# the hook: the camera drifts in on the mouse, dives in by the wheel, the city at work... then the sky falls
H2 = next(x for x in SHOTS if x['id'] == 'H2')['start']
add(buf, whoosh(1.2, 1.0), H2 - 0.9, 0.10, -0.2)                 # slow push-in
add(buf, whoosh(0.6, 1.0), H2 - 0.15, 0.22, 0.2)                 # in through the shell
d = 0.42                                                         # the post lifting: a servo creak, rising
tt = t_(d)
cr = bp(np.sign(np.sin(2 * np.pi * np.cumsum(90 + 260 * tt / d) / SR)), 200, 2500) * np.sin(np.pi * tt / d) ** 0.5
add(buf, cr * 0.5, I.QUAKE - 0.55, 0.12, -0.3)
# THE CLICK: a microswitch the size of a building, the whole floor shaking
for g, f in ((0.5, 0.3), (0.4, 0.45)):
    add(buf, click(f, 1.0), I.QUAKE, g, 0)
add(buf, clack(0.3, 1.0), I.QUAKE + 0.005, 0.45, 0)
add(buf, thump(1.0, 40), I.QUAKE, 0.55, 0)
d = 1.8
tt = t_(d)
add(buf, np.tanh(2 * np.sin(2 * np.pi * np.cumsum(28 + 30 * np.exp(-tt / 0.2)) / SR)) * np.exp(-tt / 0.6), I.QUAKE, 0.25, 0)
add(buf, lp(noise(2.5), 900) * env_exp(2.5, 0.5), I.QUAKE, 0.3, 0)   # rumble of the floor
for k in range(28):                                                 # loose metal rattling, settling
    x = I.QUAKE + 0.05 + rng.exponential(0.45)
    add(buf, clack(rng.uniform(0.8, 2.2), 1.0), x, (0.05 + 0.08 * rng.random()) * np.exp(-(x - I.QUAKE) / 1.2), rng.uniform(-0.9, 0.9))
add(buf, hp(noise(1.6), 2500) * env_exp(1.6, 0.4), I.QUAKE + 0.03, 0.06, 0.4)   # dust hiss
for k in range(16):                                                 # creatures hitting the floor
    x = I.QUAKE + 0.08 + rng.uniform(0, 0.6)
    add(buf, lp(thump(1.0, rng.uniform(160, 260)), 1500), x, 0.05 + 0.04 * rng.random(), rng.uniform(-0.8, 0.8))
x = I.QUAKE + 0.06
while x < I.QUAKE + 3.4:                                            # warning lamps: a beep on every flash
    if int(x * 5) % 2 == 0:
        add(buf, bp(tone(988, 0.16, 1.0, 'square'), 500, 3500), x, 0.025 * min(1, I.quake(x) * 2.5), 0.25)
    x += 0.2
# the release: the switch springs back, a smaller aftershock, one worker knocked flat
add(buf, click(0.9, 1.0), I.RELEASE, 0.45, 0)
add(buf, clack(0.6, 1.0), I.RELEASE + 0.01, 0.35, 0)
add(buf, thump(1.0, 55), I.RELEASE, 0.45, 0)
add(buf, lp(thump(1.0, 200), 1500), I.RELEASE + 0.08, 0.12, -0.2)
# "GET BACK TO WORK!": the whole city scrambles back to its stations
for k in range(40):
    x = I.WAKE_AT + rng.uniform(0.1, 1.4)
    add(buf, step(1.0), x, 0.03 + 0.02 * rng.random(), rng.uniform(-0.9, 0.9))

# the LED wakes from its power-saving dim as the hand moves the mouse: a soft electric rise
d = 3.0
tt = t_(d)
f = 90 + 60 * np.minimum(1, tt / 0.3)
bz = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.4 * np.sin(2 * np.pi * np.cumsum(f * 3) / SR)
bz = bp(bz, 80, 1500) * env_exp(d, 1.6) * np.minimum(1, tt / 0.08)
add(buf, norm(bz) * 0.05, I.LED_ON, 1.0, -0.2)
C2a = next(x for x in SHOTS if x['id'] == 'C2a')['start']          # the cutaway's LED: a glassy shimmer as the light fires
d = 1.6
tt = t_(d)
sh = sum(np.sin(2 * np.pi * fr * tt + ph) for fr, ph in ((2600, 0), (3900, 1.3), (5200, 2.1))) * env_exp(d, 0.6) * np.minimum(1, tt / 0.15)
add(buf, norm(sh), C2a + 0.35, 0.03, 0.2)

# the sensor: no shutter. A soft electronic blip for each new image on the displays (a buzz in the chaos),
# and in the die macro the pixel grid refreshing ten times a second
for p in I.picture_times():
    if kind_at(p) == 'in':
        add(buf, tone(4200 + 400 * rng.random(), 0.018, 1.0), p, 0.018, 0.25)
D3 = next(x for x in SHOTS if x['id'] == 'D3')
x = D3['start']
while x < D3['end']:
    add(buf, bp(tone(1500, 0.03, 1.0) + 0.4 * tone(3000, 0.03, 1.0), 800, 6000), math.floor(x * 10) / 10 + 0.1, 0.035, 0)
    x += 0.1
add(buf, lp(fit(brown(DUR)), 3000)[int(D3['start'] * SR):int(D3['end'] * SR)] * 0.0, D3['start'], 0.0, 0)

# processing: tiny keyboards, as fast as the department is working; a data chirp per arriving image
t = I.WAKE_AT
while t < I.DURATION:
    a = I.activity('proc', t)
    if not is_ext(t) and a > 0.05:
        add(buf, click(2.2, 1.0), t, 0.008 + 0.01 * rng.random(), rng.uniform(-0.6, 0.6))
    t += rng.exponential(1 / (5 + 45 * a))
for p in I.picture_times():
    if not is_ext(p + 0.4) and rng.random() < 0.5:
        add(buf, quindar(1.0, rng.choice([1800, 2400, 3100]))[: int(0.06 * SR)], p + 0.4, 0.025, rng.uniform(-0.5, 0.5))
for at in (I.LEFT_AT + 0.1, I.RIGHT_AT + 0.1):   # Cortex's wall flips: X -14, then X +12
    add(buf, quindar(1.0, 2800)[: int(0.12 * SR)], at, 0.05, 0)

# clicks: inside the mouse a microswitch at the scale of a building; outside, an ordinary mouse click
def alarm_beeps(c, until):
    """the click department's warning light flashes 4 times a second after a click; one beep per flash."""
    x = c
    while x < until:
        if kind_at(x) == 'in':
            add(buf, bp(tone(740, 0.11, 1.0, 'square'), 400, 3000), x, 0.03, 0.3)
        x += 0.25
for i, c in enumerate(I.CLICKS):
    if c in (I.QUAKE, I.RELEASE, I.FINAL_CLICK):
        continue
    k = kind_at(c)
    if k in ('ext', 'screen'):
        add(buf, click(1.0, 1.0), c, 0.22, 0)
        add(buf, click(1.3, 1.0), c + 0.09, 0.1, 0)
        continue
    big = c in (I.CLICK_1, I.CLICK_2)
    add(buf, click(0.35, 1.0), c, 0.55 if big else 0.4, 0)
    add(buf, clack(0.4, 1.0), c + 0.01, 0.4 if big else 0.3, 0)
    add(buf, thump(1.0, 55), c, 0.5 if big else 0.32, 0)
    add(buf, lp(noise(0.5), 600) * env_exp(0.5, 0.08), c, 0.25, 0)
    ch = t_(0.3)   # the switch tells the controller: a rising signal chirp along the trace
    add(buf, bp(np.sin(2 * np.pi * np.cumsum(900 + 2400 * ch / 0.3) / SR), 600, 5000) * env_exp(0.3, 0.12), c + 0.02, 0.03, -0.2)
    nxt = [x for x in I.CLICKS if x > c]
    alarm_beeps(c + 0.06, min(c + 1.6, nxt[0] if nxt else c + 1.6))
# step 4's slow-motion press: the button creaks down, then the spring snaps
d = I.CLICK_1 - I.SLOW_PRESS
tt = t_(d)
cr = bp(np.sign(np.sin(2 * np.pi * np.cumsum(40 + 50 * tt / d) / SR)), 150, 1800) * (tt / d) ** 0.7
add(buf, norm(cr) * 0.06, I.SLOW_PRESS, 1.0, 0)
add(buf, hp(clack(1.6, 1.0), 2500), I.CLICK_1, 0.2, 0)            # the metal leaf snapping onto its contact
add(buf, ding(1.0)[: int(0.4 * SR)], I.CLICK_1 + 0.02, 0.025, 0.2)
for c in I.CLICKS[2:]:   # the button springs back up between clicks
    if c not in (I.FINAL_CLICK,) and kind_at(c + 0.25) == 'in':
        add(buf, click(1.1, 1.0), c + 0.25, 0.08, 0)

# reports: a ping as each one leaves the controller (inside), a zip along the cable (outside / cutaway)
for r in I.report_times():
    k = kind_at(r)
    if k == 'in':
        add(buf, quindar(1.0, 2100)[: int(0.05 * SR)], r, 0.02, 0.2)
    elif k in ('cut', 'ext'):
        add(buf, whoosh(0.18, 1.0), r + 0.04, 0.025, -0.3)
add(buf, ding(1.0), B.START['d6_orange_ok'] - 0.3, 0.04, 0.1)     # the console confirms: transmission successful
add(buf, bp(tone(1320, 0.07, 1.0) + 0.5 * tone(1980, 0.07, 1.0), 600, 6000), I.CLICK_3 + 0.03, 0.05, 0)   # the icon selects

# gaming: the screen's zaps on every click while we see the game
SC7 = next(x for x in SHOTS if x['id'] == 'SC7')
for c in I.RAPID_CLICKS:
    if SC7['start'] - 0.2 <= c < SC7['end']:
        z = t_(0.14)
        add(buf, bp(np.sign(np.sin(2 * np.pi * np.cumsum(2400 * np.exp(-z / 0.04) + 300) / SR)), 300, 6000) * env_exp(0.14, 0.05), c, 0.07, rng.uniform(-0.3, 0.3))

# "I QUIT!": a fist slam, then a stiff little march away
q0 = B.START['d7_red_quit']
add(buf, lp(thump(1.0, 180), 2000), q0 + 0.12, 0.12, -0.2)
x = q0 + 0.45
while x < q0 + 2.6:
    add(buf, step(1.0), x, 0.06, -0.3 + 0.2 * (x - q0))
    x += 0.163

# the hand goes wild: the shell rattles on the desk, the LED crackles, then the hard stop
shake = curve(lambda x: 1.0 if I.SHAKE_START <= x < I.STOP else 0.0)
rat = bp(fit(noise(DUR)), 600, 4000) * (0.5 + 0.5 * np.sin(2 * np.pi * I.SHAKE_HZ * 2 * fit(t_(DUR)))) * shake
buf += np.stack([rat, rat], 1) * 0.05
add(buf, rumble(I.STOP - I.SHAKE_START, 1.0), I.SHAKE_START, 0.18, 0)
for k in range(int((I.STOP - I.SHAKE_START) * 6)):
    x = I.SHAKE_START + rng.uniform(0, I.STOP - I.SHAKE_START)
    add(buf, clack(rng.uniform(0.5, 1.6), 1.0), x, 0.03 + 0.04 * rng.random(), rng.uniform(-0.8, 0.8))
for k in range(int((I.STOP - I.SHAKE_START) / 0.45)):  # LED strain crackle
    add(buf, hp(noise(0.03), 3000) * env_exp(0.03, 0.006), I.SHAKE_START + 0.1 + k * 0.45, 0.05, -0.3)
# after the stop the city exhales: everything but the room falls away fast
fade = np.ones(len(buf))
i0, i1 = int((I.STOP - 0.02) * SR), int((I.STOP + 0.35) * SR)
fade[i0:i1] = np.linspace(1, 0.3, i1 - i0)
fade[i1:] = 0.3
buf *= fade[:, None]
add(buf, thump(1.0, 70), I.STOP, 0.3, 0)  # the hand stops dead: plastic settles on the desk
add(buf, lp(clack(0.5, 1.0), 1800), I.STOP + 0.01, 0.12, 0)
# the last joke: one tiny, silly click with a springy wobble... then silence
fc = I.FINAL_CLICK
add(buf, click(1.6, 1.0), fc, 0.3, 0)
d = 0.45
tt = t_(d)
add(buf, np.sin(2 * np.pi * np.cumsum(520 + 140 * np.sin(2 * np.pi * 14 * tt) * np.exp(-tt / 0.15)) / SR) * env_exp(d, 0.12), fc + 0.015, 0.06, 0)
end = int((B.EV['END'] + 0.3) * SR)
buf[end:] *= np.linspace(1, 0, len(buf) - end)[:, None] ** 3

os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
peak = np.abs(buf).max()
sf.write(os.path.join(HERE, 'out', 'sfx.wav'), (buf * (0.9 / peak if peak > 0.9 else 1)).astype(np.float32), SR)
print('sfx', round(len(buf) / SR, 2), 's, peak', round(float(peak), 3), 'outside windows', len(EXT))
