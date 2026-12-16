"""What the human's hand does, second by second: the single source of truth.

Every department, the exterior cutaways and the sound effects read from this module, so the
whole civilization reacts to the same input at the same moment:

    hand moves the mouse -> desk image under the lens changes -> sensor team detects it
    -> pictures ride to Processing -> movement is calculated -> Communication sends a report

Pure Python (no bpy), so the audio scripts can import it too.
"""
import math

FPS = 24
DURATION = 67.6

TOUCH = 2.05                      # fingertip lands on the left button
LED_ON = 9.05                     # Zippy throws the light switch
MOVE_START = 13.3                 # the hand starts gliding the mouse
CLICK_1 = 32.95                   # single click (finger presses the left button)
CLICK_2 = 36.12                   # ...and again: the double-click Bloop asks about
SHAKE_START, STOP = 54.2, 61.15   # rapid circles, then the hand stops dead
RAPID_CLICKS = [59.0 + k * 0.32 for k in range(6)]
CLICKS = [CLICK_1, CLICK_2] + RAPID_CLICKS

# normalized hand speed: 0 = still, ~0.35 slow glide, ~0.55 steady work, 1 = frantic circles
SPEED_KEYS = [
    (0.0, 0.0), (MOVE_START, 0.0), (14.1, 0.32), (18.8, 0.36), (21.0, 0.5),
    (25.05, 0.52), (25.25, 0.72), (26.2, 0.5), (30.6, 0.45), (31.5, 0.0),  # stops on target, then clicks
    (42.4, 0.0), (43.2, 0.3), (45.0, 0.5), (51.4, 0.58), (SHAKE_START, 0.62),
    (SHAKE_START + 0.45, 1.0), (STOP, 1.0), (STOP + 0.12, 0.0), (DURATION + 1, 0.0),
]
# direction of travel on the desk (radians, 0 = +x): drifts right, jinks left/up at 25.2 ("three pixels left,
# one pixel up!"), then circles fast in the shake
DIR_KEYS = [(0.0, 0.25), (21.0, 0.35), (25.05, 0.4), (25.25, math.atan2(1, -3)), (26.4, math.atan2(1, -3)),
            (27.5, 0.1), (45.0, -0.3), (SHAKE_START, -0.3), (DURATION + 1, -0.3)]
SHAKE_HZ = 2.3
MM_PER_S = 260.0                  # desk travel at speed 1 (mm/s, world units are mm)


def _smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def _keys(keys, t):
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t < t1:
            return v0 + (v1 - v0) * _smooth((t - t0) / (t1 - t0))
    return keys[-1][1]


def speed(t):
    """hand speed 0..1 (with a little natural unevenness while moving)."""
    v = _keys(SPEED_KEYS, t)
    if v > 0 and t < SHAKE_START:
        v *= 1 + 0.12 * math.sin(t * 2.7) + 0.06 * math.sin(t * 6.1 + 1)
    return max(0.0, v)


def direction(t):
    if SHAKE_START <= t < STOP:
        a = -0.3 + math.tau * SHAKE_HZ * (t - SHAKE_START)
    else:
        a = _keys(DIR_KEYS, t)
    return math.cos(a), math.sin(a)


def clicks_before(t):
    return [c for c in CLICKS if c <= t]


def click_pulse(t, tau=0.12):
    """1 at the instant of a click, decaying fast; 0 between clicks."""
    p = 0.0
    for c in CLICKS:
        if c <= t < c + 8 * tau:
            p = max(p, math.exp(-(t - c) / tau))
    return p


def press(t):
    """how far the left button is held down (0..1); the first click winds up for a visible slam."""
    p = 0.0
    for c in CLICKS:
        if c - 0.04 < t < c + 0.3:
            p = max(p, _smooth((t - (c - 0.04)) / 0.04) * (1 - _smooth((t - c - 0.11) / 0.14)))
    return p


def pressure(t):
    """how frantic the whole city is (0..1): builds in the shake, drops fast after the stop."""
    if t < SHAKE_START:
        return 0.0
    if t < STOP:
        return _smooth((t - SHAKE_START) / 0.8)
    return 1.0 - _smooth((t - STOP) / 0.7)


def frantic_click(t):
    """Bloop's team: each click winds them up further during the rapid clicks."""
    n = sum(1 for c in RAPID_CLICKS if c <= t)
    base = min(1.0, n / len(RAPID_CLICKS))
    if t > STOP:
        base *= 1 - _smooth((t - STOP) / 0.8)
    return base


# ---------------------------------------------------------------- department activity (with pipeline latency)
LATENCY = {'sensor': 0.0, 'illum': 0.0, 'proc': 0.1, 'comms': 0.2, 'click': 0.0}


def wake(t):
    """the hand lands: everyone scrambles to their stations, then settles until the hand moves."""
    return _smooth((t - TOUCH - 0.25) / 0.5) * (1 - _smooth((t - 8.0) / 0.8))


def activity(dept, t):
    """0..1: how hard each department is working right now, driven only by the hand."""
    return max(_activity(dept, t), 0.55 * wake(t))


def signal(t):
    """report traffic: only movement and clicks make the controller talk to the computer."""
    tt = t - LATENCY['comms']
    return max(speed(tt), 0.8 * click_pulse(tt, 0.3))


def _activity(dept, t):
    if dept == 'illum':
        a = 0.12 if t > LED_ON else 0.0
        return max(a, 0.6 * speed(t), pressure(t))
    if dept == 'click':
        return max(click_pulse(t, 0.35), frantic_click(t) * 0.8, 0.5 * pressure(t))
    tt = t - LATENCY[dept]
    a = speed(tt)
    if dept == 'comms':  # every click is a report too
        a = max(a, 0.8 * click_pulse(tt, 0.3))
    return max(a, pressure(tt) if dept != 'sensor' else 0.0)


def work_rate(dept, t):
    """speed multiplier for typing, cranking and walking: never quite still, quick when the hand moves."""
    return 0.35 + 1.9 * activity(dept, t)


# ---------------------------------------------------------------- integrals (tabulated once, 240 Hz)
_DT = 1.0 / 240
_N = int((DURATION + 1) / _DT) + 2


def _integrate(f):
    tab = [0.0] * _N
    acc = 0.0
    prev = f(0.0)
    for i in range(1, _N):
        cur = f(i * _DT)
        acc += 0.5 * (prev + cur) * _DT
        tab[i] = acc
        prev = cur
    return tab


def _lookup(tab, t):
    x = max(0.0, t) / _DT
    i = int(x)
    if i + 1 >= len(tab):
        return tab[-1]
    return tab[i] + (tab[i + 1] - tab[i]) * (x - i)


_TABLES = {}


def _table(key, f):
    if key not in _TABLES:
        _TABLES[key] = _integrate(f)
    return _TABLES[key]


def travel(t):
    """distance the hand has moved the mouse (in 'speed-seconds')."""
    return _lookup(_table('travel', speed), t)


def desk_offset(t):
    """(x, y) in mm: how far the mouse has slid over the desk."""
    tx = _table('dx', lambda u: speed(u) * direction(u)[0] * MM_PER_S)
    ty = _table('dy', lambda u: speed(u) * direction(u)[1] * MM_PER_S)
    return _lookup(tx, t), _lookup(ty, t)


def work(dept, t):
    """integral of work_rate: use as a phase/distance so speeding up never makes feet slide or jump."""
    return _lookup(_table('work_' + dept, lambda u: work_rate(dept, u)), t)


def reports(t):
    """integral of the report rate: a report leaves on each whole number. Only movement and clicks send reports."""
    return _lookup(_table('reports', lambda u: 7.0 * signal(u)), t)


def report_times(until=DURATION):
    """dispatch time of every report packet (for the packets and the sound)."""
    out, k = [], 1
    t = 0.0
    while t < until:
        t += 1.0 / 120
        while reports(t) >= k:
            out.append(round(t, 4))
            k += 1
    return out


def picture_times(until=DURATION):
    """moments the sensor takes a new picture that we see on the projection (scripted in 2B2, else by travel)."""
    out, k, t = [], 1, MOVE_START
    while t < until:
        t += 1.0 / 120
        while travel(t) * 9.0 >= k:
            if not 16.5 <= t < 18.9:   # Lumo's words drive the pictures there
                out.append(round(t, 4))
            k += 1
    return sorted(out + list(LUMO_WORDS))


LUMO_WORDS = (16.66, 17.40, 18.07)   # "Wood grain…", "a crumb…", "next picture!"
