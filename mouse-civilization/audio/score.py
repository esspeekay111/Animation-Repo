# Original score for "What if living organisms existed inside a computer mouse?" (draft 3, narrator-led):
# cinematic electronic (synthesised here, numpy) with a few sampled orchestral hits (VSCO 2 CE timpani / clash /
# glockenspiel, CC0) for weight. Every cue sits on the film's clock (blender/beats.py + inputs.py):
#   hook       mysterious: low drone, filtered arpeggio opening up as the camera nears the mouse, riser; the click:
#              sub boom, stab, comic stings under the panic, the fall, Volt
#   steps 1-3  a light, curious groove under the narrator; sparkles on the LED, the glide, the sensor's images,
#              the X/Y flips; a little comic button after every punchline
#   step 4     tension as the button creeps down in slow motion; stab + timpani on the snap; "AGAIN?!"
#   step 5     a driving groove for the trip to the computer; a sting on "Transmission successful!"
#   chaos      building montage, double-time frenzy when the gaming starts, a stab on "NOOOOO!", arcade arps on
#              the game screen; the hand stops dead: tape-stop, near silence for Volt, a tiny button on the last click
# (The first orchestral score is kept in score_orchestral_v1.py.)
# Writes audio/out/score.wav. usage: /root/lemo-opuscar/.venv/bin/python audio/score.py
import json, os, sys
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.environ.get('LIB', '/root/lemo-opuscar')
sys.path.insert(0, LIB)
sys.path.insert(0, os.path.join(HERE, '..', 'blender'))
from core.audio import sampler as S  # noqa: E402
import inputs as I  # noqa: E402
import beats as BT  # noqa: E402

SR = 48000
DUR = I.DURATION + 0.6
N = int(DUR * SR)
BPM = 120
B = 60 / BPM
rng = np.random.default_rng(11)
L = np.zeros(N)
R = np.zeros(N)
NAMES = {'C': 0, 'C#': 1, 'Db': 1, 'D': 2, 'D#': 3, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6, 'Gb': 6, 'G': 7, 'G#': 8,
         'Ab': 8, 'A': 9, 'A#': 10, 'Bb': 10, 'B': 11}


def hz(note):
    n, o = note[:-1], int(note[-1])
    return 440.0 * 2 ** ((NAMES[n] + 12 * (o + 1) - 69) / 12)


def up(note, octaves=1):
    return note[:-1] + str(int(note[-1]) + octaves)


def lp(x, f, o=2):
    return sosfilt(butter(o, min(f, SR / 2.2), 'low', fs=SR, output='sos'), x)


def hp(x, f, o=2):
    return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)


def bp(x, lo, hi, o=2):
    return sosfilt(butter(o, [lo, min(hi, SR / 2.2)], 'band', fs=SR, output='sos'), x)


def put(x, t, g=1.0, pan=0.0):
    i = int(t * SR)
    if i >= N or i + len(x) <= 0:
        return
    if i < 0:
        x, i = x[-i:], 0
    x = x[: N - i]
    L[i:i + len(x)] += x * g * np.sqrt(0.5 * (1 - pan))
    R[i:i + len(x)] += x * g * np.sqrt(0.5 * (1 + pan))


def adsr(n, a=0.005, d=0.1, s=0.6, r=0.1):
    t = np.arange(n) / SR
    dur = n / SR
    e = np.where(t < a, t / max(a, 1e-4), s + (1 - s) * np.exp(-(t - a) / max(d, 1e-4)))
    return e * np.clip((dur - t) / max(r, 1e-4), 0, 1)


def saw(f, dur, detune=0.0):
    t = np.arange(int(dur * SR)) / SR
    return 2 * ((t * f * (1 + detune)) % 1.0) - 1


def square(f, dur):
    t = np.arange(int(dur * SR)) / SR
    return np.sign(np.sin(2 * np.pi * f * t))


def sine(f, dur):
    t = np.arange(int(dur * SR)) / SR
    return np.sin(2 * np.pi * f * t)


def decay(n, tau):
    return np.exp(-np.arange(n) / SR / tau)


# ------------------------------------------------------------------ instruments
def pad(t0, t1, notes, g=0.1, cutoff=900, att=0.8, pan=0.0):
    d = t1 - t0
    for k, n in enumerate(notes):
        x = sum(saw(hz(n), d, dt) for dt in (-0.004, 0.0, 0.005)) / 3
        x = lp(x, cutoff, 2) * adsr(len(x), att, 0.5, 0.9, min(1.0, d / 3))
        put(x, t0, g, pan + (k - len(notes) / 2) * 0.15)


def pluck(t, n, g=0.12, cutoff=2600, dur=0.25, pan=0.0, sq=False):
    f = hz(n)
    x = (square(f, dur) * 0.6 + saw(f, dur, 0.003) * 0.4) if sq else saw(f, dur)
    put(lp(x, cutoff, 2) * decay(len(x), dur * 0.35), t, g, pan)


def bass(t, n, dur, g=0.22, cutoff=500, glide_from=None):
    f = hz(n)
    m = int(dur * SR)
    fr = np.full(m, f) if not glide_from else hz(glide_from) + (f - hz(glide_from)) * np.clip(np.arange(m) / SR / 0.08, 0, 1)
    ph = np.cumsum(fr) / SR
    x = 0.7 * np.sin(2 * np.pi * ph) + 0.3 * (2 * (ph % 1.0) - 1)
    put(np.tanh(lp(x, cutoff, 2) * adsr(m, 0.004, 0.15, 0.7, 0.05) * 1.4), t, g, 0.0)


def kick(t, g=0.5):
    tt = np.arange(int(0.45 * SR)) / SR
    f = 45 + 110 * np.exp(-tt / 0.035)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / 0.16)
    x[:200] += rng.standard_normal(200) * 0.3 * np.linspace(1, 0, 200)
    put(np.tanh(x * 1.6), t, g)


def snare(t, g=0.22, pan=0.05):
    tt = np.arange(int(0.25 * SR)) / SR
    x = bp(rng.standard_normal(len(tt)), 1200, 7000) * np.exp(-tt / 0.06) + 0.5 * np.sin(2 * np.pi * 185 * tt) * np.exp(-tt / 0.05)
    put(x, t, g, pan)


def hat(t, g=0.07, open_=False, pan=0.3):
    tt = np.arange(int((0.25 if open_ else 0.05) * SR)) / SR
    put(hp(rng.standard_normal(len(tt)), 7500) * np.exp(-tt / (0.08 if open_ else 0.015)), t, g, pan)


def clap(t, g=0.25):
    for k, dt in enumerate((0.0, 0.011, 0.023)):
        tt = np.arange(int(0.12 * SR)) / SR
        put(bp(rng.standard_normal(len(tt)), 900, 3500) * np.exp(-tt / (0.03 if k < 2 else 0.08)), t + dt, g * (0.7 if k < 2 else 1.0))


def boom(t, g=0.8):
    tt = np.arange(int(2.2 * SR)) / SR
    f = 30 + 40 * np.exp(-tt / 0.25)
    x = np.tanh(2.2 * np.sin(2 * np.pi * np.cumsum(f) / SR)) * np.exp(-tt / 0.7)
    x += lp(rng.standard_normal(len(tt)), 400) * np.exp(-tt / 0.15) * 0.6
    put(x, t, g)


def riser(t0, t1, g=0.12):
    n = int((t1 - t0) * SR)
    noise = rng.standard_normal(n)
    out = np.zeros(n)
    blk = 2400
    for i in range(0, n, blk):
        lo = 300 + 4000 * (i / n) ** 2
        seg = bp(noise[i:i + blk], lo, lo * 1.8)
        out[i:i + len(seg)] = seg
    put(out * np.linspace(0, 1, n) ** 2, t0, g, 0.0)


def bwomp(t, g=0.2, f0=220, f1=55, d=0.45):
    """comic descending wobble (a creature falling over)."""
    tt = np.arange(int(d * SR)) / SR
    f = (f1 + (f0 - f1) * np.exp(-tt / (d * 0.4))) * (1 + 0.06 * np.sin(2 * np.pi * 9 * tt))
    put(lp(np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)), 1400) * np.exp(-tt / (d * 0.6)), t, g, -0.1)


def stab(t, chord, g=0.3):
    for n in chord:
        x = sum(saw(hz(n), 0.6, dt) for dt in (-0.006, 0.0, 0.007)) / 3
        put(lp(x, 3000) * decay(len(x), 0.18), t, g / len(chord) * 2, 0.0)


CH = {'Dm': ['D3', 'F3', 'A3', 'D4'], 'Bb': ['Bb2', 'D3', 'F3', 'Bb3'], 'F': ['F2', 'A2', 'C3', 'F3'], 'C': ['C3', 'E3', 'G3', 'C4'],
      'Gm': ['G2', 'Bb2', 'D3', 'G3'], 'A': ['A2', 'C#3', 'E3', 'A3']}
ROOT = {'Dm': 'D2', 'Bb': 'Bb1', 'F': 'F2', 'C': 'C2', 'Gm': 'G1', 'A': 'A1'}
PROG = ['Dm', 'Bb', 'F', 'C']


def groove(t0, t1, level=1.0, kick_on=True, snare_on=False, hats=1, arp=True, bass_on=True, double=False, pads=True, prog=PROG):
    """bars of 4 beats, a chord per bar."""
    t, beat = t0, 0
    while t < t1 - 1e-3:
        ch = prog[(beat // 4) % len(prog)]
        if beat % 4 == 0 and pads:
            pad(t, min(t1, t + 4 * B), CH[ch][1:], 0.05 * level, 1100)
        if kick_on:
            kick(t, 0.42 * level)
        if snare_on and beat % 2 == 1:
            snare(t, 0.2 * level)
        steps = 4 if double else 2
        for k in range(steps):
            sub = t + k * B / steps
            if hats and sub < t1:
                hat(sub, (0.05 if k % 2 else 0.075) * level, open_=(k == 1 and not double and hats > 1))
        if bass_on:
            for k in range(2):
                bass(t + k * B / 2, ROOT[ch] if k == 0 else up(ROOT[ch]), B / 2 * 0.9, 0.2 * level)
        if arp:
            notes = CH[ch] + [up(CH[ch][1])]
            for k in range(4):
                pluck(t + k * B / 4, up(notes[(beat * 4 + k) % len(notes)]), 0.06 * level, 2200 + 800 * level, pan=0.25 if k % 2 else -0.25)
        t += B
        beat += 1


# ------------------------------------------------------------------ the cues
Q = I.QUAKE
SC = BT.SCENES
ST, EN, W = BT.START, BT.END, BT.word_t


def button(t, g=0.11):
    """a tiny comic 'ba-dum' after a punchline."""
    pluck(t, 'A4', g, 3000, 0.18)
    pluck(t + 0.16, 'D5', g * 1.1, 3500, 0.35)
    snare(t + 0.16, 0.06)


# hook: mysterious, curious
pad(0.0, Q + 0.05, ['D2', 'A2'], 0.11, 500, att=1.2)
pad(1.2, Q + 0.05, ['F3', 'A3', 'D4'], 0.05, 1400, att=1.5)
t, k = 0.4, 0
while t < Q - 0.05:   # filtered arp that opens up as the camera nears the mouse
    u = t / Q
    pluck(t, ['D4', 'F4', 'A4', 'E4', 'D5', 'A4'][k % 6], 0.05 + 0.04 * u, 700 + 3400 * u ** 2, 0.3, pan=0.3 if k % 2 else -0.3, sq=True)
    t += B / 2 if t < 2.9 else B / 4
    k += 1
for t0, n in ((0.6, 'A6'), (1.9, 'D7'), (3.1, 'F6')):   # shimmer
    m = int(1.6 * SR)
    put(sine(hz(n), 1.6) * decay(m, 0.6) * 0.5 + sine(hz(n) * 2.01, 1.6) * decay(m, 0.3) * 0.2, t0, 0.07, 0.4)
riser(Q - 1.8, Q - 0.02, 0.1)
boom(Q, 0.9)
stab(Q, ['D3', 'A3', 'D4'], 0.35)
bwomp(I.RELEASE + 0.05, 0.22, 260, 60, 0.55)                 # the worker goes down
for wd, n in (('just', 'D3'), ('back', 'D3'), ('work', 'A2')):  # Volt: "IT'S JUST THE HUMAN! GET BACK TO WORK!"
    stab(W('h_volt_human', wd), [n, up(n)], 0.16)
riser(SC[2][0] - 0.7, SC[2][0], 0.06)

# step 1: the LED (curious groove, light under the narrator)
groove(SC[2][0], SC[3][0] - 0.3, level=0.5)
for t0, n in ((I.LED_ON, 'D6'), (I.LED_ON + 0.08, 'A6')):
    pluck(t0, n, 0.1, 5000, 0.8)
for k in range(6):                                          # the hand starts gliding: rising arp
    pluck(I.MOVE_START + k * 0.08, ['D5', 'F5', 'A5', 'D6', 'F6', 'A6'][k], 0.07, 4000, 0.3)
c2 = W('n2_led', 'a', 1)
pad(c2, c2 + 2.4, ['A4', 'D5', 'F5'], 0.04, 4000, att=0.4)    # the LED fires in the cutaway
button(EN['d2_zippy_a'] + 0.05)
# step 2: the sensor
groove(SC[3][0], SC[4][0] - 0.3, level=0.48, prog=['Dm', 'Gm', 'Bb', 'A'])
for k in range(10):                                          # the pixel grid: a run of glassy notes
    pluck(W('n3_sensor', 'the', 1) + 0.15 + k * 0.2, ['D6', 'A6', 'F6', 'C7', 'A6'][k % 5], 0.045, 7000, 0.25, pan=0.4 if k % 2 else -0.4)
button(EN['d3_lumo_a'] + 0.05)
# step 3: processing
groove(SC[4][0], SC[5][0] - 0.3, level=0.52)
for t0, n in ((I.LEFT_AT + 0.1, 'C6'), (I.RIGHT_AT + 0.1, 'F6')):   # X flips
    pluck(t0, n, 0.09, 5000, 0.2)
    pluck(t0 + 0.09, up(n, -1), 0.09, 5000, 0.2)
button(EN['d4_cortex_a'] + 0.05)
# step 4: the click (tension as the button creeps down, the snap, panic, "AGAIN?!")
t = SC[5][0]
while t < I.SLOW_PRESS:
    bass(t, 'D2', B * 0.9, 0.12, 400)
    hat(t, 0.035)
    t += B
pad(I.SLOW_PRESS, I.CLICK_1, ['D3', 'G#3', 'D4'], 0.06, 1800, att=1.0)
riser(I.SLOW_PRESS, I.CLICK_1 - 0.02, 0.07)
stab(I.CLICK_1, ['D3', 'F3', 'A3', 'D4'], 0.4)
boom(I.CLICK_1, 0.45)
t = I.CLICK_1 + 0.3
while t < I.CLICK_2 - 0.1:
    bass(t, ['D2', 'F2', 'E2', 'C#2'][int((t - I.CLICK_1) / (B / 2)) % 4], B / 2 * 0.8, 0.16)
    hat(t, 0.045)
    t += B / 2
stab(I.CLICK_2, ['D4', 'F4', 'A4'], 0.28)
boom(I.CLICK_2, 0.3)
# step 5: to the computer (driving)
groove(SC[6][0], SC[7][0] - 0.2, level=0.62, snare_on=True, hats=2)
pluck(I.CLICK_3 + 0.03, 'A6', 0.1, 6000, 0.4)
clap(ST['d6_orange_ok'] - 0.3, 0.2)
stab(ST['d6_orange_ok'] - 0.3, ['F4', 'A4', 'C5'], 0.1)
button(EN['d6_volt_sat'] + 0.05)
# the chaos: montage builds, then double-time when the gaming starts
groove(SC[7][0], I.SHAKE_START, level=0.68, snare_on=True, hats=2)
riser(I.SHAKE_START - 2.5, I.SHAKE_START, 0.07)
groove(I.SHAKE_START, I.STOP, level=0.85, snare_on=True, double=True, prog=['Dm', 'Bb', 'Gm', 'A'])
for c in I.RAPID_CLICKS:   # stutter on every rapid click
    stab(c, ['D4', 'A4'], 0.1)
stab(ST['d7_all_no'], ['D3', 'F3', 'A3', 'D4'], 0.3)          # "NOOOOO!"
t, k = I.GAME_SCREEN, 0
while t < I.STOP:                                             # the game: an arcade arpeggio
    pluck(t, ['D6', 'F6', 'A6', 'D7'][k % 4], 0.07, 8000, 0.08, pan=0.3 if k % 2 else -0.3, sq=True)
    t += B / 4
    k += 1
# hard stop: tape-stop the last beat, then silence
mix = np.stack([L, R], 1)
i0, i1 = int((I.STOP - 0.35) * SR), int(I.STOP * SR)
seg = mix[i0:i1].copy()
n = i1 - i0
pos = np.clip(np.cumsum(np.linspace(1.0, 0.0, n)), 0, n - 1)
mix[i0:i1] = np.stack([np.interp(pos, np.arange(n), seg[:, 0]), np.interp(pos, np.arange(n), seg[:, 1])], 1) * np.linspace(1, 0.3, n)[:, None]
mix[i1:] = 0.0
L, R = mix[:, 0].copy(), mix[:, 1].copy()
# near silence for Volt; a tiny button on the last click
pad(I.STOP + 0.7, I.FINAL_CLICK + 0.3, ['D3', 'A3'], 0.035, 700, att=1.2)
for t0, n in ((I.FINAL_CLICK + 0.12, 'F4'), (I.FINAL_CLICK + 0.19, 'C5'), (I.FINAL_CLICK + 0.27, 'F5')):
    pluck(t0, n, 0.09, 3500, 0.9)
synth = np.stack([L, R], 1)

# sampled weight: timpani and clash on the big clicks, glockenspiel button at the end
ev = [dict(t=Q, inst='timpani', pitch='D2', dur=1.4, vel=0.8, pan=0, gain=0.9),
      dict(t=Q, inst='clash', pitch='crash', dur=1.5, vel=0.5, pan=0, gain=0.4),
      dict(t=I.CLICK_1, inst='timpani', pitch='D2', dur=1.0, vel=0.6, pan=0, gain=0.8),
      dict(t=I.STOP, inst='timpani', pitch='D2', dur=0.8, vel=0.7, pan=0, gain=0.8),
      dict(t=I.FINAL_CLICK + 0.3, inst='glockenspiel', pitch='F6', dur=1.0, vel=0.3, pan=0.3, gain=0.5)]
S.seed(7)
samp = S.render(ev, dur=DUR)
samp = np.pad(samp, ((0, max(0, N - len(samp))), (0, 0)))[:N]

# space: a short plate-like reverb on the synths
tt = np.arange(int(1.6 * SR)) / SR
ir = rng.standard_normal((len(tt), 2)) * np.exp(-tt / 0.45)[:, None]
ir = np.stack([lp(ir[:, 0], 6000), lp(ir[:, 1], 6000)], 1)
wet = np.stack([fftconvolve(synth[:, 0], ir[:, 0])[:N], fftconvolve(synth[:, 1], ir[:, 1])[:N]], 1)
wet = wet / (np.abs(wet).max() + 1e-9) * np.abs(synth).max()
music = synth + 0.18 * wet + samp
music = music / (np.abs(music).max() + 1e-9) * 0.9
music *= np.clip((DUR - np.arange(N) / SR) / 0.6, 0, 1)[:, None]
os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
sf.write(os.path.join(HERE, 'out', 'score.wav'), music.astype(np.float32), SR)
json.dump(['synth (original)', 'timpani', 'clash', 'glockenspiel'], open(os.path.join(HERE, 'out', 'instruments.json'), 'w'))
print('score', round(N / SR, 2), 's')
