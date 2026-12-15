# Sound effects for "The Civilization Inside Your Mouse", all synthesised, placed on the shot clock.
# Writes audio/out/sfx.wav (48 kHz stereo). usage: /root/lemo-opuscar/.venv/bin/python audio/sfx.py
import os, sys
import numpy as np, soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, '/root/lemo-opuscar')
from core.audio.sfx import (SR, add, bp, brown, clack, click, ding, env_exp, hp, lp, noise, norm, pop, quindar,  # noqa: E402
                            rumble, step, t_, thump, whoosh)

DUR = 63.6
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


# ---------------- beds
# outside: quiet room tone (0 - 2.4)
room = norm(lp(brown(2.6), 500)) * 0.03
add(buf, room * seg_env(len(room), 0.3, 0.2), 0.0, 1.0, 0)
# inside: electrical hum + faint coil whine + air, the whole film from 2.4
d_in = DUR - 2.35
tt = t_(d_in)
hum = sum(a * np.sin(2 * np.pi * f * tt) for f, a in ((100, 1.0), (200, 0.5), (300, 0.25), (500, 0.1)))
hum = hum * (1 + 0.1 * np.sin(2 * np.pi * 0.3 * tt))
whine = np.sin(2 * np.pi * 9400 * tt) * 0.06
air = lp(brown(d_in), 900) * 0.6
bed = norm(hum * 0.5 + whine + air) * 0.05 * seg_env(len(tt), 0.4, 0.5)
add(buf, bed, 2.35, 1.0, 0)

# crowd: thousands of tiny metal feet and taps; density follows the scenes
def density(t):
    if t < 2.4:
        return 0
    if t < 8.6:
        return 70      # everybody running to positions
    if t < 52.5:
        return 22
    if t < 57.4:
        return 80      # chaos
    return 12
t = 2.4
while t < DUR - 0.3:
    dn = density(t)
    if dn:
        s = step(1.0)
        s = lp(s, 6000) if rng.random() < 0.5 else s
        add(buf, s, t, 0.02 + 0.03 * rng.random(), rng.uniform(-0.8, 0.8))
        t += rng.exponential(1.0 / dn)
    else:
        t += 0.05

# ---------------- events
# 1A: the fingertip touches the plastic (1.85) and presses
add(buf, lp(clack(0.45, 1.0), 2500), 1.85, 0.35, -0.1)
add(buf, thump(1.0, 90), 1.85, 0.25, 0)
# whoosh into the mouse + PA chime before Volt
add(buf, whoosh(0.6, 1.0), 2.05, 0.22, 0.2)
for f, at in ((880, 2.12), (660, 2.24)):
    add(buf, bp(tone(f, 0.16, 1.0) + 0.3 * tone(f * 2, 0.16, 1.0), 300, 4000), at, 0.08, 0)

# 2A: LED switches on (9.05): thump + rising electric buzz that settles
add(buf, thump(1.0, 60), 9.05, 0.3, -0.2)
d = 4.2
tt = t_(d)
f = 70 + 40 * np.minimum(1, tt / 0.4)
bz = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.5 + np.sin(2 * np.pi * np.cumsum(f * 2) / SR)
bz = bp(bz, 100, 1200) * env_exp(d, 2.5) * np.minimum(1, tt / 0.05)
add(buf, norm(bz) * 0.05, 9.05, 1.0, -0.2)

# 2B: the sensor's shutter, thousands of pictures a second (13.4 - 17.8)
t = 13.4
while t < 17.8:
    add(buf, click(1.6, 1.0), t, 0.018, 0.25)
    t += 0.05
for at in (15.0, 15.95, 16.75):
    add(buf, pop(1.0), at, 0.06, 0.3)

# 2C: conveyor motor (17.8 - 20.4)
d = 2.6
tt = t_(d)
mot = bp(noise(d), 200, 900) * (0.6 + 0.4 * np.sin(2 * np.pi * 31 * tt)) + np.sin(2 * np.pi * 62 * tt) * 0.5
add(buf, norm(mot) * 0.06 * seg_env(len(tt), 0.3, 0.6), 17.8, 1.0, -0.1)
for k in range(10):
    add(buf, clack(1.5, 1.0), 17.9 + k * 0.24, 0.025, -0.2)

# 3: processing, tiny keyboards and data chirps (19.9 - 30.7)
t = 19.9
while t < 30.6:
    add(buf, click(2.2, 1.0), t, 0.012 + 0.01 * rng.random(), rng.uniform(-0.6, 0.6))
    t += rng.exponential(0.035)
for k in range(18):
    at = 20.0 + rng.uniform(0, 10.5)
    add(buf, quindar(1.0, rng.choice([1800, 2400, 3100])) [: int(0.07 * SR)], at, 0.05, rng.uniform(-0.5, 0.5))
for at in (24.05, 25.0):
    add(buf, quindar(1.0, 2800)[: int(0.12 * SR)], at, 0.07, 0)
add(buf, ding(1.0), 30.0, 0.05, 0)

# 4A: CLICK (30.95) - a microswitch at the scale of a building
add(buf, click(0.35, 1.0), 30.95, 0.55, 0)
add(buf, clack(0.4, 1.0), 30.96, 0.4, 0)
add(buf, thump(1.0, 55), 30.95, 0.5, 0)
add(buf, lp(noise(0.5), 600) * env_exp(0.5, 0.08), 30.95, 0.25, 0)
# alarm buzzer (30.95 - 37.6), then later in the chaos
def alarm(t0, t1, v):
    t = t0
    while t < t1:
        b = bp(tone(740, 0.22, 1.0, 'square'), 400, 3000)
        add(buf, b, t, v, 0.3)
        t += 0.5
alarm(31.0, 37.6, 0.035)
add(buf, pop(1.0)[::-1], 37.7, 0.05, 0.3)  # alarm switched off
# Bloop's mallet bangs
for at in (32.3, 33.4, 34.6, 35.1, 36.2, 36.9):
    add(buf, clack(0.7, 1.0), at, 0.08, -0.2)

# 5: communication - packets loaded (pings) and zipping down the wires
t = 43.5
while t < 52.4:
    fast = t > 49.7
    add(buf, quindar(1.0, 1900 if not fast else 2300)[: int(0.06 * SR)], t, 0.035, 0.2)
    if rng.random() < (0.5 if not fast else 0.9):
        add(buf, whoosh(0.18, 1.0), t + 0.05, 0.03, -0.3)
    t += 0.55 if not fast else 0.2
for at in (49.85, 50.65, 51.45):
    add(buf, ding(1.0), at, 0.035, 0.1)

# 6: chaos - the mouse is being shaken (52.5 - 57.4)
add(buf, rumble(5.0, 1.0), 52.5, 0.22, 0)
for k in range(40):
    add(buf, clack(rng.uniform(0.5, 1.6), 1.0), 52.5 + rng.uniform(0, 4.8), 0.04 + 0.05 * rng.random(), rng.uniform(-0.8, 0.8))
for k in range(6):  # frantic clicking
    add(buf, click(0.4, 1.0), 55.6 + k * 0.33, 0.3, 0)
    add(buf, thump(1.0, 60), 55.6 + k * 0.33, 0.25, 0)
alarm(55.5, 57.3, 0.04)
for k in range(10):  # LED flicker crackle
    add(buf, hp(noise(0.03), 3000) * env_exp(0.03, 0.006), 52.6 + k * 0.45, 0.06, -0.3)
# hard stop at 57.4: everything fades fast except the room
fade = np.ones(len(buf))
i0, i1 = int(57.35 * SR), int(57.6 * SR)
fade[i0:i1] = np.linspace(1, 0.25, i1 - i0)
fade[i1:] = 0.25
buf *= fade[:, None]
# Volt's sips (57.55 and 62.6) + the cup
def sip(at):
    d = 0.45
    tt = t_(d)
    x = bp(noise(d), 900, 5000) * (0.5 + 0.5 * np.sin(2 * np.pi * 18 * tt)) ** 2 * np.sin(np.pi * tt / d)
    add(buf, norm(x), at, 0.08, 0.15)
sip(57.55)
sip(62.6)
add(buf, ding(1.0)[: int(0.5 * SR)], 63.0, 0.02, 0.15)

os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
peak = np.abs(buf).max()
sf.write(os.path.join(HERE, 'out', 'sfx.wav'), (buf * (0.9 / peak if peak > 0.9 else 1)).astype(np.float32), SR)
print('sfx', round(len(buf) / SR, 2), 's, peak', round(float(peak), 3))
