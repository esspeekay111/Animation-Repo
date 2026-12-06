"""One clock for the whole 38 s short (30 fps). Pure Python, no bpy: the
scene builder bakes these curves into keyframes and the editor uses the same
times for sound effects, narration and captions."""
import math

FPS = 30
DURATION = 38.0
FRAMES = int(DURATION * FPS)

HANK_ROW, RECL_ROW, GRAN_ROW, LAST_ROW = 5, 4, 6, 20
WAVE_ROWS = list(range(7, LAST_ROW))            # 7..19 recline in turn


def t_of(frame):
    return (frame - 1) / FPS


def frame_of(t):
    return int(round(t * FPS)) + 1


def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def ease(t, t0, t1, a, b):
    if t <= t0:
        return a
    if t >= t1:
        return b
    return a + (b - a) * smooth((t - t0) / (t1 - t0))


def back_out(x, s=1.7):
    x = max(0.0, min(1.0, x)) - 1
    return x * x * ((s + 1) * x + s) + 1


def recline_move(t, t0, dur, a, b, over=1.6):
    """Recline with a small cartoon overshoot."""
    if t <= t0:
        return a
    if t >= t0 + dur:
        return b
    return a + (b - a) * back_out((t - t0) / dur, over)


def snap(t, t0, a, b, dur=0.10, wobble=4.0):
    """Seat snapping upright: fast move, then a damped wobble past the end value."""
    if t <= t0:
        return a
    x = t - t0
    if x <= dur:
        return a + (b - a) * (x / dur) ** 1.5
    y = x - dur
    return b + (a - b) * 0 - wobble * math.exp(-y * 9) * math.sin(y * 30)


# ------------------------------------------------------------------ events (seconds)
EV = dict(
    clap=6.85,              # lid slams shut
    hank_recline=9.95,
    granny_sigh=11.35,
    granny_button=12.05,
    granny_recline=12.25,
    wave0=13.05, wave_step=0.52,
    last_push=20.30, thunk=20.45,
    bounce0=23.0, bounce_step=0.165,
    launch=None,            # filled below
    lid_open=30.0, enter=31.55,
    hank_little=34.55,
)


def wave_time(r):
    return EV["wave0"] + (r - WAVE_ROWS[0]) * EV["wave_step"]


def bounce_time(r):
    """Seats snap upright from the back (row 19) towards the front."""
    return EV["bounce0"] + (WAVE_ROWS[-1] - r) * EV["bounce_step"]


EV["launch"] = bounce_time(RECL_ROW)            # 25.475


# ------------------------------------------------------------------ seat angles (deg, + = reclined)
def theta(row, t):
    if row == RECL_ROW:
        a = 7.0
        a = ease(t, 0.0, 2.4, 7.0, 16.0) if t < 2.9 else a
        if t >= 2.9:
            a = ease(t, 2.9, 3.5, 16.0, 25.55)
        if t >= 6.55:
            a = recline_move(t, 6.55, 0.30, 25.55, 26.05, over=1.2)
        if t >= EV["launch"]:
            a = snap(t, EV["launch"], 26.05, 0.0, dur=0.07, wobble=5.0)
        return a
    if row == HANK_ROW:
        a = recline_move(t, EV["hank_recline"], 0.55, 0.0, 22.0)
        if t >= bounce_time(HANK_ROW):
            a = snap(t, bounce_time(HANK_ROW), 22.0, 0.0)
        if t >= EV["hank_little"]:
            a = ease(t, EV["hank_little"], EV["hank_little"] + 0.6, 0.0, 9.0)
            a = ease(t, 35.6, 37.7, a, 19.0) if t > 35.6 else a
        return a
    if row == GRAN_ROW:
        a = recline_move(t, EV["granny_recline"], 0.55, 0.0, 22.0)
        if t >= bounce_time(GRAN_ROW):
            a = snap(t, bounce_time(GRAN_ROW), 22.0, 0.0)
        return a
    if row in WAVE_ROWS:
        a = recline_move(t, wave_time(row), 0.42, 0.0, 22.0)
        if t >= bounce_time(row):
            a = snap(t, bounce_time(row), 22.0, 0.0)
        return a
    if row == LAST_ROW:
        # tries, and the seat only shudders
        x = t - EV["thunk"]
        if 0 <= x < 0.5:
            return 1.2 * math.exp(-x * 10) * math.sin(x * 60)
        return 0.0
    return 0.0


# ------------------------------------------------------------------ laptop lids
def hank_lid_user(t):
    """How far Hank holds the lid open (before the seat in front squeezes it)."""
    if t < EV["clap"]:
        return 102.0
    if t < EV["lid_open"]:
        return 0.0
    return ease(t, EV["lid_open"], EV["lid_open"] + 0.45, 0.0, 102.0)


def granny_lid_user(t):
    return 100.0


# ------------------------------------------------------------------ voice lines (speech onset, seconds)
VOICE = [
    # (file, onset, who, text)
    ("n01_report", 0.10, "narr", "Hank had one hour to finish his report."),
    ("n02_reclined", 1.85, "narr", "Then the seat in front reclined."),
    ("h01_excuse", 4.20, "hank", "Excuse me?"),
    ("n03_nicely", 5.05, "narr", "Hank asked nicely."),
    ("n04_said_no", 5.95, "narr", "The seat said no."),
    ("h02_who", 7.30, "hank", "Who even does that?"),
    ("n05_hero", 8.20, "narr", "So Hank did what any hero would do."),
    ("n06_passed", 10.35, "narr", "He passed it back."),
    ("n07_everyone", 13.35, "narr", "And so did everyone else."),
    ("n08_lastrow", 21.55, "narr", "The last row doesn't recline."),
    ("n09_karma", 26.90, "narr", "Karma travels fast."),
    ("n10_sent", 31.95, "narr", "Report sent."),
    ("n11_nothing", 35.45, "narr", "Hank learned absolutely nothing."),
]
VOICE_LEAD = 0.23      # silence at the start of every TTS file


# ------------------------------------------------------------------ shots (start s, end s, name)
SHOTS = [
    (0.00, 1.60, "s01_ots_typing"),
    (1.60, 3.00, "s02_aisle_twoshot"),
    (3.00, 4.00, "s03_slit"),
    (4.00, 5.00, "s04_tap"),
    (5.00, 6.50, "s05_recliner"),
    (6.50, 7.20, "s06_clap"),
    (7.20, 8.10, "s07_mutter"),
    (8.10, 9.20, "s08_determined"),
    (9.20, 9.90, "s09_button"),
    (9.90, 11.30, "s10_passback"),
    (11.30, 13.00, "s11_granny"),
    (13.00, 16.50, "s12_wave_aisle"),
    (16.50, 18.50, "s13_wave_side"),
    (18.50, 20.00, "s14_wave_back"),
    (20.00, 23.00, "s15_lastrow"),
    (23.00, 25.10, "s16_bounce"),
    (25.10, 25.45, "s17_hank_jolt"),
    (25.45, 27.40, "s18_launch"),
    (27.40, 28.60, "s19_pillow"),
    (28.60, 30.00, "s20_dazed"),
    (30.00, 32.00, "s21_sent"),
    (32.00, 34.00, "s22_happy"),
    (34.00, 35.00, "s23_little"),
    (35.00, 38.00, "s24_pullback"),
]


def shot_frames(name):
    for t0, t1, n in SHOTS:
        if n == name:
            return frame_of(t0), frame_of(t1) - 1
    raise KeyError(name)
