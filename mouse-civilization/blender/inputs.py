"""What the human's hand does, second by second: the single source of truth.

Every department, the exterior and cutaway shots, the computer screen and the sound effects read from
this module, so the whole civilization reacts to the same input at the same moment:

    hand moves the mouse -> LED lights the desk -> sensor images change -> processing works out X/Y
    -> controller sends a report over USB -> the cursor moves on the screen
    finger presses the button -> microswitch snaps -> click department -> controller -> USB -> screen

Times come from beats.py (the narration and dialogue), so the hand acts on the narrator's words.
Pure Python (no bpy), so the audio scripts can import it too.
"""
import math
import beats as B

FPS = B.FPS
DURATION = B.DURATION
EV = B.EV

QUAKE = EV['QUAKE']               # the hook: the first click is an earthquake for the creatures; held down...
RELEASE = EV['RELEASE']           # ...until it is let go: the switch springs back, a smaller aftershock
HAND_LANDS = QUAKE - 0.4
WAKE_AT = B.word_t('h_volt_human', 'back')            # "GET BACK TO WORK!": everyone scrambles to their posts
MOVE_START = B.word_t('n2_led', 'move')               # the hand starts gliding the mouse on "move"
LED_ON = MOVE_START + 0.05                            # the LED wakes from its power-saving dim the instant it moves
LEFT_AT = B.word_t('n4_proc', 'direction')            # "...the direction" -> the hand jinks left
RIGHT_AT = B.word_t('n4_proc', 'distance')            # "...and distance" -> and right
CIRCLE_AT = B.word_t('d4_green_q', 'moving')          # "...keeps moving this thing in circles?"
HAND_REST = B.END['d4_cortex_a'] + 0.3                # scene 5: the hand stops to click
CLICK_1 = B.word_t('n5_click', 'microswitch', frac=0.6)   # the switch snaps as the narrator says it
SLOW_PRESS = B.word_t('n5_click', 'mechanism')             # ...after the button creeps down
CLICK_2 = B.END['d5_bloop_again'] + 0.12              # "WHAT?! AGAIN?!" ... CLICK
MOVE_2 = B.word_t('n6_usb', 'processes')              # scene 6: moving again
CLICK_3 = B.word_t('n6_usb', 'clicks', frac=0.5)      # "...your clicks are registered": the click on screen
SHAKE_START = B.word_t('n7_gaming', 'gaming')         # gaming: frantic circles
STOP = EV['STOP']                                     # ...then the hand stops dead
FINAL_CLICK = EV['END']                               # one last tiny click
GAME_SCREEN = EV['GAME_SCREEN']


def _bursts(t0, t1):
    """gamer clicks: bursts of three, quick and uneven."""
    out, t, k = [], t0, 0
    while t < t1:
        for j in range(3 if k % 3 != 2 else 2):
            c = t + j * (0.15 + 0.02 * ((k + j) % 2))
            if c < t1:
                out.append(round(c, 3))
        t += 0.95 + 0.15 * (k % 2)
        k += 1
    return out


RAPID_CLICKS = _bursts(SHAKE_START + 0.6, STOP - 0.25)
CLICKS = [QUAKE, RELEASE, CLICK_1, CLICK_2, CLICK_3] + RAPID_CLICKS + [FINAL_CLICK]
THUMP = {QUAKE: 3.0, RELEASE: 1.4}  # how hard each click hits the city (1 = an ordinary click)

# normalized hand speed: 0 = still, ~0.3 slow glide, ~0.5 steady work, 1 = frantic circles
_n3, _n4 = B.START['n3_sensor'], B.START['n4_proc']
SPEED_KEYS = [
    (0.0, 0.0), (MOVE_START, 0.0), (MOVE_START + 0.35, 0.42), (B.END['n2_led'], 0.45), (B.END['d2_zippy_a'], 0.36),
    (_n3, 0.24), (B.END['n3_sensor'], 0.3), (B.END['d3_lumo_a'], 0.28),
    (_n4, 0.3), (LEFT_AT - 0.2, 0.3), (LEFT_AT + 0.1, 0.62), (RIGHT_AT - 0.25, 0.6), (RIGHT_AT, 0.2), (RIGHT_AT + 0.2, 0.62),
    (B.END['n4_proc'], 0.4), (CIRCLE_AT, 0.45), (B.END['d4_cortex_a'], 0.4), (HAND_REST, 0.0),
    (MOVE_2, 0.0), (MOVE_2 + 0.3, 0.42), (CLICK_3 - 0.35, 0.4), (CLICK_3 - 0.1, 0.0), (CLICK_3 + 0.3, 0.0),
    (CLICK_3 + 0.6, 0.32), (B.END['d6_volt_sat'], 0.3),
    (B.START['n7_gaming'], 0.45), (SHAKE_START, 0.5), (SHAKE_START + 0.45, 1.0), (STOP, 1.0), (STOP + 0.12, 0.0),
    (DURATION + 1, 0.0),
]
# direction of travel on the desk (radians, 0 = +x): drifts, jinks left then right on the narrator's words,
# lazy circles while the green worker complains, then fast circles in the gaming frenzy
DIR_KEYS = [(0.0, 0.25), (_n3, 0.35), (LEFT_AT - 0.15, 0.35), (LEFT_AT, math.pi), (RIGHT_AT - 0.1, math.pi),
            (RIGHT_AT + 0.05, 0.0), (CIRCLE_AT - 0.3, 0.0), (MOVE_2, 0.6), (CLICK_3, 0.9), (DURATION + 1, 0.9)]
CIRCLES = [(CIRCLE_AT, HAND_REST, 0.75), (SHAKE_START, STOP, 2.3)]   # (start, end, turns per second)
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
    for c0, c1, hz in CIRCLES:
        if c0 <= t < c1:
            a = _keys(DIR_KEYS, c0) + math.tau * hz * (t - c0)
            return math.cos(a), math.sin(a)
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
    """how far the left button is held down (0..1). The first click is held until the release."""
    p = 0.0
    if QUAKE - 0.04 < t < RELEASE + 0.2:
        p = _smooth((t - (QUAKE - 0.04)) / 0.04) * (1 - _smooth((t - RELEASE) / 0.08))
    # step 4: the narrator walks us through one press in slow motion: the button creeps down on "mechanism",
    # and the switch snaps on "microswitch"
    if SLOW_PRESS < t < CLICK_1 + 0.5:
        p = max(p, 0.5 * _smooth((t - SLOW_PRESS) / (CLICK_1 - 0.03 - SLOW_PRESS)))
        if t >= CLICK_1:
            p = max(p, 1.0 - _smooth((t - CLICK_1 - 0.3) / 0.12))
    for c in CLICKS:
        if c in (QUAKE, RELEASE, CLICK_1):
            continue
        if c - 0.04 < t < c + 0.3:
            p = max(p, _smooth((t - (c - 0.04)) / 0.04) * (1 - _smooth((t - c - 0.11) / 0.14)))
    return p


def quake(t):
    """0..1: how hard the ground is still shaking after the first click (and its release aftershock)."""
    q = 0.0
    if t >= QUAKE:
        q = max(q, math.exp(-(t - QUAKE) / 1.1))
    if t >= RELEASE:
        q = max(q, 0.5 * math.exp(-(t - RELEASE) / 0.7))
    return q if q > 0.01 else 0.0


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
    """"Get back to work!": everyone scrambles to their stations, then settles into steady work."""
    return _smooth((t - WAKE_AT - 0.15) / 0.4) * (1 - _smooth((t - WAKE_AT - 2.6) / 0.8))


def busy(t):
    """the city is never idle: busy and organized before the first click, steady work ever after
    (the workforce keeps going while the narrator talks)."""
    if t < QUAKE + 0.2:
        return 0.45 * (1 - _smooth((t - QUAKE) / 0.2))
    return 0.32 * _smooth((t - WAKE_AT) / 0.6)


def activity(dept, t):
    """0..1: how hard each department is working right now, driven only by the hand."""
    return max(_activity(dept, t), 0.8 * wake(t), busy(t))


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
    """moments the sensor's sample image on the displays refreshes (the chip itself takes thousands a second)."""
    out, k, t = [], 1, MOVE_START
    while t < until:
        t += 1.0 / 120
        while travel(t) * 9.0 >= k:
            out.append(round(t, 4))
            k += 1
    return out


def frames_captured(t):
    """the sensor's own frame counter (about 6,000 images a second while it is awake)."""
    return int(6000 * max(0.0, t - 0.0) + 1_284_000)
