# Sound effects for the narrator-only cut, from the ElevenLabs library (audio/el_library.py). Every effect is
# placed from blender/inputs.py (what the hand does) and the shot list, exactly where the old synthesised
# effects were: the glide follows the hand's speed, each click is a click, each new picture a blip, each
# report a ping. Impacts are lined up on their loudest moment, so the hit lands on the frame of its action.
# Writes audio/out/sfx.wav (48 kHz stereo). usage: /root/lemo-opuscar/.venv/bin/python audio/sfx_el.py
import json, os, sys
import numpy as np, soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, '/root/lemo-opuscar')
sys.path.insert(0, os.path.join(HERE, '..', 'blender'))
import inputs as I        # noqa: E402
import beats as B         # noqa: E402
import el_library as L    # noqa: E402
from core.audio.sfx import lp, hp   # noqa: E402

SR = 48000
DUR = I.DURATION + 0.6
N = int(DUR * SR)
rng = np.random.default_rng(3)
buf = np.zeros((N, 2))
SHOTS = json.load(open(os.path.join(HERE, '..', 'render', 'shots.json')))   # python3 blender/export_shots.py
EXT = [(s['start'], s['end']) for s in SHOTS if s['kind'] != 'in']
S = {n: L.load(n) for n in L.PROMPTS}
PEAK = {n: int(np.argmax(np.abs(x).max(1))) for n, x in S.items()}


def kind_at(t):
    for s in SHOTS:
        if s['start'] <= t < s['end']:
            return s['kind']
    return 'in'


def is_ext(t):
    return any(a <= t < b for a, b in EXT)


def shot(i):
    return next(x for x in SHOTS if x['id'] == i)


def curve(f):
    ct = np.arange(0, N / SR + 0.01, 0.005)
    return np.interp(np.arange(N) / SR, ct, np.array([f(x) for x in ct]))


def put(name, t, g, pan=0.0, at='onset', length=None):
    """one effect at time t: its start (at='onset') or its loudest moment (at='peak') lands on t."""
    x = S[name]
    if length:
        n = int(length * SR)
        x = x[:n] * np.minimum(1, (n - np.arange(min(n, len(x)))) / (0.03 * SR))[:, None]
    i0 = int(t * SR) - (PEAK[name] if at == 'peak' else 0)
    a, b = max(0, i0), min(N, i0 + len(x))
    if b <= a:
        return
    seg = x[a - i0:b - i0]
    buf[a:b, 0] += seg[:, 0] * g * min(1.0, 1 - pan)
    buf[a:b, 1] += seg[:, 1] * g * min(1.0, 1 + pan)


def loop(name, skip=0.0):
    """an effect repeated over the whole film with soft joins, levelled to an RMS of 0.1."""
    x = S[name][int(skip * SR):]
    x = x / (np.sqrt((x ** 2).mean()) + 1e-9) * 0.1
    xf = int(0.25 * SR)
    out = np.zeros((N + len(x), 2))
    ramp = np.linspace(0, 1, xf)[:, None]
    pos = 0
    while pos < N:
        seg = x.copy()
        seg[:xf] *= ramp
        seg[-xf:] *= ramp[::-1]
        out[pos:pos + len(seg)] += seg
        pos += len(seg) - xf
    return out[:N]


# ---------------- beds: room tone outside, the factory hum inside
ext_mask = curve(lambda x: 1.0 if is_ext(x) else 0.0)
ext_mask = np.convolve(ext_mask, np.ones(480) / 480, mode='same')[:, None]   # 10 ms crossfades at the cuts
buf += loop('room') * 0.35 * ext_mask + loop('inside_hum') * 0.45 * (1 - ext_mask)

# the glide: the mouse's feet on the desk, following the hand's speed (a low rumble through the shell inside)
spd = curve(I.speed)[:, None] ** 0.8
gl = loop('glide', skip=0.15)
gl_in = np.stack([lp(gl[:, 0], 500), lp(gl[:, 1], 500)], 1)
buf += gl * spd * 1.3 * ext_mask + gl_in * spd * 0.7 * (1 - ext_mask)

# the crowd: tiny metal feet, as busy as the city is working; keyboards in Processing
def busy(x):
    return np.mean([I.activity(d, x) for d in ('sensor', 'illum', 'proc', 'click', 'comms')])
scramble = curve(lambda x: 1.0 if I.WAKE_AT <= x < I.WAKE_AT + 1.6 else 0.0)[:, None]   # back to work after the quake
crowd = curve(lambda x: 0.25 + 0.75 * busy(x))[:, None] + 0.8 * scramble
buf += loop('crowd_feet') * crowd * 0.55 * (1 - ext_mask)
buf += loop('keyboards') * curve(lambda x: I.activity('proc', x))[:, None] * 0.35 * (1 - ext_mask)

# ---------------- events
for a, b in zip(SHOTS, SHOTS[1:]):          # a whoosh on every cut between the inside and the real-mouse views
    if a['kind'] != b['kind'] and b['start'] > 2.0:
        put('whoosh_fast', b['start'] - 0.04, 0.16, rng.uniform(-0.3, 0.3), at='peak')
# the hook: the camera drifts in and dives through the shell; the button lifts... and slams down
H2 = shot('H2')['start']
put('whoosh_slow', H2 - 0.25, 0.22, -0.2, at='peak')
put('whoosh_fast', H2, 0.3, 0.2, at='peak')
put('servo', I.QUAKE - 0.55, 0.18, -0.3)
put('click_giant', I.QUAKE, 0.95, at='peak')
put('quake', I.QUAKE, 0.7)
put('tumble', I.QUAKE + 0.35, 0.35, -0.3, at='peak')
put('alarm', I.QUAKE + 0.1, 0.1, 0.3)
put('spring_back', I.RELEASE, 0.45, at='peak')     # the release: the switch springs back, a smaller aftershock
put('click_inside', I.RELEASE, 0.35, at='peak')
put('tumble', I.RELEASE + 0.15, 0.22, 0.3, at='peak')

# step 1: the LED wakes as the hand moves the mouse; in the cutaway the light fires down the pipe
put('led_rise', I.LED_ON, 0.28, -0.2)
put('shimmer', shot('C2a')['start'] + 0.35, 0.18, 0.2)
# step 2: a soft blip for each new image on the sensor screens; the pixel grid refreshing in the die macro
for p in I.picture_times():
    if kind_at(p) == 'in':
        put('blip', p, 0.05, rng.uniform(-0.4, 0.4), at='peak')
D3 = shot('D3')
x = D3['start']
while x < D3['end']:
    put('tick', np.floor(x * 10) / 10 + 0.1, 0.07, at='peak')
    x += 0.1
# step 3: a data chirp per arriving image in Processing; the X/Y readout flips
for p in I.picture_times():
    if not is_ext(p + 0.4) and rng.random() < 0.5:
        put('chirp', p + 0.4, 0.05, rng.uniform(-0.5, 0.5))
for at_ in (I.LEFT_AT + 0.1, I.RIGHT_AT + 0.1):
    put('chirp', at_, 0.16)

# clicks: an ordinary click outside; inside the mouse, a switch the size of a building
for c in I.CLICKS:
    if c in (I.QUAKE, I.RELEASE, I.FINAL_CLICK):
        continue
    k = kind_at(c)
    if k in ('ext', 'screen'):
        put('click_real', c, 0.8, at='peak')
        continue
    put('click_inside', c, 1.3 if c == I.CLICK_1 else 0.6, at='peak')
    put('chirp', c + 0.03, 0.04, -0.2)                         # the switch tells the controller
    nxt = [x for x in I.CLICKS if x > c]
    if k == 'in':
        put('alarm', c + 0.06, 0.06, 0.3, length=min(1.6, (nxt[0] - c - 0.1) if nxt else 1.6))
    if kind_at(c + 0.25) == 'in' and c != I.FINAL_CLICK:
        put('spring_back', c + 0.25, 0.12, at='peak')
# step 4's slow-motion press: the button creaks down, then the metal leaf snaps onto its contact
put('creak', I.CLICK_1 - 0.05, 0.4, at='peak')
put('snap', I.CLICK_1, 0.8, 0.1, at='peak')
# step 5: a ping as each report leaves the controller (inside), a zip along the cable (cutaway, outside)
for r in I.report_times():
    k = kind_at(r)
    if k == 'in':
        put('ping', r, 0.03, 0.2, at='peak')
    elif k in ('cut', 'ext'):
        put('cable_zip', r + 0.04, 0.05, -0.3, at='peak')
put('ding', shot('6V')['start'] + 0.25, 0.3, 0.1)          # the comms console: the reports are on their way
put('select', I.CLICK_3 + 0.03, 0.6, at='peak')            # the 'Projects' icon selects
# the finale: the game zaps on every click, the mouse rattles on the desk... then the hard stop
SC7 = shot('SC7')
for c in I.RAPID_CLICKS:
    if SC7['start'] - 0.2 <= c < SC7['end']:
        put('zap', c, 0.3, rng.uniform(-0.3, 0.3), at='peak')
shake = curve(lambda x: 1.0 if I.SHAKE_START <= x < I.STOP else 0.0)
shake = np.convolve(shake, np.ones(2400) / 2400, mode='same')[:, None]
buf += loop('rattle') * shake * 1.4
fade = np.ones(N)                                           # after the stop everything but the room falls away
i0, i1 = int((I.STOP - 0.02) * SR), int((I.STOP + 0.35) * SR)
fade[i0:i1] = np.linspace(1, 0.3, i1 - i0)
fade[i1:] = 0.3
buf *= fade[:, None]
put('stop_thud', I.STOP, 0.6, at='peak')
put('final_click', I.FINAL_CLICK, 0.6)                      # the last joke: one silly, springy click
end = int((B.EV['END'] + 0.6) * SR)
buf[end:] *= np.linspace(1, 0, N - end)[:, None] ** 3

os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
peak = np.abs(buf).max()
sf.write(os.path.join(HERE, 'out', 'sfx.wav'), (buf * (0.9 / peak if peak > 0.9 else 1)).astype(np.float32), SR)
print('sfx (ElevenLabs)', round(N / SR, 2), 's, peak', round(float(peak), 3))
