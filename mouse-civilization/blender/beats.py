"""The film's master timeline (draft 3: narrator-led), computed from the lines themselves.

Every line has a length: the real recording's length once it exists (voice/lines_processed.json),
otherwise an estimate from its syllables. The lines are laid end to end with the pauses below, and
every event in the film (the clicks, the hand's moves, the screen inserts, each shot) is placed
relative to a line or to a word inside a line. Recording the voices therefore re-times the whole
film automatically.

Pure Python (no bpy): Blender, the audio scripts and the subtitles all import it.
"""
import json, math, os, re

FPS = 30
HERE = os.path.dirname(os.path.abspath(__file__))
VOICE = os.path.join(HERE, '..', 'voice')

# id, scene, speaker, text, pause before (s, after the previous line ends; None = placed by an event)
LINES = [
    ('n1_hook', 1, 'NARRATOR', "What if your computer mouse had an entire living civilization hidden inside it?", 0.4),
    ('h_bloop_hold', 1, 'BLOOP', "INCOMING CLICK! EVERYBODY HOLD ON!", None),
    ('h_worker_sky', 1, 'RED WORKER', "WHY IS THE SKY FALLING?!", 0.3),
    ('h_volt_human', 1, 'VOLT', "IT'S JUST THE HUMAN! GET BACK TO WORK!", 0.3),

    ('n2_led', 2, 'NARRATOR', "When you move a modern optical mouse, the process starts underneath it. A tiny LED illuminates "
                              "the surface below, allowing the optical sensor to capture details of the surface.", 1.0),
    ('d2_yellow_q', 2, 'YELLOW WORKER', "Why does the human keep changing the lighting conditions?!", 0.7),
    ('d2_zippy_a', 2, 'ZIPPY', "Because apparently, we don't get weekends!", 0.3),

    ('n3_sensor', 3, 'NARRATOR', "Next, reflected light passes through the optical system to a tiny image sensor. "
                                 "The sensor captures successive images of the surface beneath the mouse.", 1.0),
    ('d3_blue_q', 3, 'BLUE WORKER', "Why does the floor look different every second?", 0.7),
    ('d3_lumo_a', 3, 'LUMO', "Because the human refuses to sit still!", 0.3),

    ('n4_proc', 4, 'NARRATOR', "The mouse's processing circuitry compares these consecutive images. By tracking how the "
                               "surface patterns shift, it calculates the direction and distance the mouse has moved.", 1.0),
    ('d4_green_q', 4, 'GREEN WORKER', "Can we calculate why the human keeps moving this thing in circles?", 0.7),
    ('d4_cortex_a', 4, 'CORTEX', "That's above our pay grade!", 0.3),

    ('n5_click', 5, 'NARRATOR', "But movement isn't the only thing a mouse detects. When you press a mouse button, its "
                                "physical mechanism activates a tiny microswitch, registering a click.", 1.0),
    ('d5_red_warn', 5, 'RED WORKER', "Another click incoming!", 0.9),
    ('d5_bloop_again', 5, 'BLOOP', "WHAT?! AGAIN?!", 0.25),

    ('n6_usb', 6, 'NARRATOR', "Finally, the mouse controller processes the movement and button information and sends it to "
                              "your computer through the USB connection. That's how your cursor moves and your clicks are "
                              "registered on the screen.", 1.3),
    ('d6_orange_ok', 6, 'ORANGE WORKER', "Transmission successful!", 0.9),
    ('d6_volt_sat', 6, 'VOLT', "Excellent! Another satisfied human!", 0.3),

    ('n7_gaming', 7, 'NARRATOR', "And all of this happens incredibly quickly, every time you use your mouse. But things get "
                                 "a little crazy when the human starts gaming!", 1.0),
    ('d7_volt_keep', 7, 'VOLT', "EVERYBODY KEEP WORKING! THE HUMAN IS PLAYING A GAME!", 1.3),
    ('d7_red_quit', 7, 'RED WORKER', "I QUIT!", 0.3),
    ('d7_all_no', 7, 'EVERYONE', "NOOOOO!", 0.2),
    ('d7_volt_end', 7, 'VOLT', "And he still thinks this mouse costs too much!", None),
]
SCENE_NAMES = {1: 'The hook: a hidden civilization', 2: 'Step 1: the LED lights the surface',
               3: 'Step 2: the sensor captures images', 4: 'Step 3: the mouse calculates movement',
               5: 'Step 4: the button click is detected', 6: 'Step 5: the information goes to the computer',
               7: 'The final chaos'}


def syllables(word):
    w = word.lower().strip("'")
    if w == 'led':
        return 3           # "L-E-D"
    if w == 'usb':
        return 3
    if re.fullmatch(r'o+', w):
        return 2           # "NOOOOO" is a long held vowel
    return max(1, len(re.findall(r'[aeiouy]+', w)) - (1 if w.endswith('e') and not w.endswith(('le', 'ee')) and len(w) > 3 else 0))


def tokens(text):
    """(word, weight) with pauses for punctuation: the weights spread a line's length over its words."""
    out = []
    for m in re.finditer(r"([A-Za-z']+)([^A-Za-z']*)", text):
        w, tail = m.group(1), m.group(2)
        out.append((w, syllables(w)))
        if any(c in tail for c in '.!?'):
            out.append(('', 1.6))
        elif ',' in tail or '…' in tail:
            out.append(('', 0.8))
    return out


def estimate(speaker, text):
    toks = tokens(text)
    if toks and toks[-1][0] == '':
        toks = toks[:-1]          # no pause after the last word
    syl = sum(wt for _, wt in toks)
    if speaker == 'NARRATOR':
        return syl / 5.0          # calibrated on an earlier narrator take (4.19 s measured, 4.36 s estimated)
    return syl / 5.6 + 0.1        # characters: quicker (calibrated on Bloop's earlier take, 2.19 s)


def _recorded():
    p = os.path.join(VOICE, 'lines_processed.json')
    if not os.path.exists(p):
        return {}
    try:
        return {ln['id']: ln['duration'] for ln in json.load(open(p)) if ln.get('draft') == 3 and ln.get('duration')}
    except Exception:
        return {}


REC = _recorded()
DUR = {i: REC.get(i, estimate(sp, tx)) for i, _, sp, tx, _ in LINES}
TEXT = {i: tx for i, _, _, tx, _ in LINES}
SPEAKER = {i: sp for i, _, sp, _, _ in LINES}
SCENE_OF = {i: sc for i, sc, _, _, _ in LINES}
START, END = {}, {}


def word_t(line, word, which=0, frac=0.0):
    """time a word starts in a line (estimated from syllables), plus `frac` of the way through that word."""
    toks = tokens(TEXT[line])
    if toks and toks[-1][0] == '':
        toks = toks[:-1]
    total = sum(wt for _, wt in toks)
    acc, seen = 0.0, 0
    for w, wt in toks:
        if w.lower() == word.lower():
            if seen == which:
                return START[line] + DUR[line] * (acc + frac * wt) / total
            seen += 1
        acc += wt
    raise KeyError(f'{word!r} not in {line}')


def _layout():
    t = 0.0
    ev = {}
    for i, sc, sp, tx, gap in LINES:
        if i == 'h_bloop_hold':
            ev['QUAKE'] = END['n1_hook'] + 0.45        # the reveal lands, then the huge click
            s = ev['QUAKE'] + 0.45
        elif i == 'h_worker_sky':
            s = t + gap
            ev['RELEASE'] = s - 0.25                   # the button springs back: he goes flat as he shouts
        elif i == 'd7_volt_end':
            s = ev['STOP'] + 1.6                       # the hand stops, the dust settles, Volt turns to camera
        else:
            s = t + gap
        START[i], END[i] = s, s + DUR[i]
        t = END[i]
        if i == 'd7_all_no':
            ev['GAME_SCREEN'] = END[i] + 0.25          # cut to the game: the cursor flies around
            ev['STOP'] = ev['GAME_SCREEN'] + 1.5       # ...and the hand stops dead
    ev['END'] = END['d7_volt_end'] + 0.35              # one last tiny click
    ev['DURATION'] = ev['END'] + 1.15
    return ev


EV = _layout()
DURATION = round(EV['DURATION'] * FPS) / FPS


def scene_windows():
    """(start, end) of each scene: from its first line (or the film's start) to the next scene's start."""
    first = {}
    for i, sc, _, _, _ in LINES:
        first.setdefault(sc, START[i])
    out = {}
    for sc in sorted(first):
        s = 0.0 if sc == 1 else first[sc] - 0.6   # the real-part shot opens just before the narrator speaks
        out[sc] = s
    w = {}
    ks = sorted(out)
    for a, b in zip(ks, ks[1:] + [None]):
        w[a] = (out[a], out[b] if b else DURATION)
    return w


SCENES = scene_windows()

if __name__ == '__main__':
    for i, sc, sp, tx, _ in LINES:
        src = 'rec' if i in REC else 'est'
        print(f'{START[i]:7.2f}-{END[i]:7.2f} {src} {sp:13s} {tx[:70]}')
    print({k: round(v, 2) for k, v in EV.items()})
    print({k: (round(a, 2), round(b, 2)) for k, (a, b) in SCENES.items()})
    print('duration', DURATION, 'frames', round(DURATION * FPS))


# ---------------------------------------------------------------- mouths
_ENV = None


def _real_env():
    global _ENV
    if _ENV is None:
        p = os.path.join(VOICE, 'envelopes.json')
        _ENV = {}
        if os.path.exists(p) and REC:
            try:
                e = json.load(open(p))
                if e.get('draft') == 3:
                    _ENV = e
            except Exception:
                pass
    return _ENV


def _synthetic(line, t):
    """mouth flaps from the estimated syllables: open-close once per syllable, shut in the pauses."""
    s, d = START[line], DUR[line]
    if not s <= t < s + d:
        return 0.0
    toks = tokens(TEXT[line])
    if toks and toks[-1][0] == '':
        toks = toks[:-1]
    total = sum(wt for _, wt in toks)
    x = (t - s) / d * total
    acc = 0.0
    for w, wt in toks:
        if acc <= x < acc + wt:
            if not w:
                return 0.0
            ph = (x - acc)            # syllables into the word
            loud = 1.0 if w.isupper() and len(w) > 1 else 0.75
            return loud * (0.25 + 0.75 * abs(math.sin(math.pi * ph)))
        acc += wt
    return 0.0


def mouth(speaker, t):
    """0..1 how open a speaker's mouth is at time t (real recordings once they exist)."""
    env = _real_env()
    v = 0.0
    for i, sp in SPEAKER.items():
        if sp != speaker and not (sp == 'EVERYONE' and speaker != 'NARRATOR'):
            continue
        if not START[i] - 0.1 <= t < END[i] + 0.1:
            continue
        a = env.get('line:' + i)
        if a:
            f = t * env.get('fps', FPS)
            k = int(f)
            if 0 <= k + 1 < len(a):
                v = max(v, a[k] + (a[k + 1] - a[k]) * (f - k))
        else:
            v = max(v, _synthetic(i, t))
    return v
