"""The film's master timeline (draft 5: narrator only, 60 s), computed from the narration itself.

Every line has a length: the real recording's length (voice/lines_processed.json, draft 5), otherwise an
estimate from its syllables. The lines are laid end to end with the pauses below, and every event in the
film (the clicks, the hand's moves, the screen inserts, each shot) is placed relative to a line, a sentence
or a word inside a line. The narration is recorded in Tamil: where a line's recording has one pause per
English sentence, a word is placed inside the matching Tamil sentence; otherwise across the whole line.

Pure Python (no bpy): Blender, the audio scripts and the subtitles all import it.
"""
import json, math, os, re

FPS = 30
DRAFT = 5
HERE = os.path.dirname(os.path.abspath(__file__))
VOICE = os.path.join(HERE, '..', 'voice')

# id, scene, speaker, text (English, for the subtitles), pause before (s, after the previous line ends)
LINES = [
    ('n1_hook', 1, 'NARRATOR', "What if your computer mouse had an entire living civilization hidden inside it?", 0.4),
    ('n2_led', 2, 'NARRATOR', "When you move a modern optical mouse, the process starts underneath it. A tiny LED illuminates "
                              "the surface below, allowing the optical sensor to capture details of the surface.", None),
    ('n3_sensor', 3, 'NARRATOR', "Next, reflected light passes through the optical system to a tiny image sensor. "
                                 "The sensor captures successive images of the surface beneath the mouse.", 1.0),
    ('n4_proc', 4, 'NARRATOR', "The mouse's processing circuitry compares these consecutive images. By tracking how the "
                               "surface patterns shift, it calculates the direction and distance the mouse has moved.", 1.0),
    ('n5_click', 5, 'NARRATOR', "But movement isn't the only thing a mouse detects. When you press a mouse button, its "
                                "physical mechanism activates a tiny microswitch, registering a click.", 1.0),
    ('n6_usb', 6, 'NARRATOR', "Finally, the mouse controller processes the movement and button information and sends it to "
                              "your computer through the USB connection. That's how your cursor moves and your clicks are "
                              "registered on the screen.", 1.0),
    ('n7_gaming', 7, 'NARRATOR', "And all of this happens incredibly quickly, every time you use your mouse. But things get "
                                 "a little crazy when the human starts gaming!", 1.0),
]
SCENE_NAMES = {1: 'The hook: a hidden civilization', 2: 'Step 1: the LED lights the surface',
               3: 'Step 2: the sensor captures images', 4: 'Step 3: the mouse calculates movement',
               5: 'Step 4: the button click is detected', 6: 'Step 5: the information goes to the computer',
               7: 'The finale'}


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
        return {ln['id']: ln for ln in json.load(open(p)) if ln.get('draft') == DRAFT and ln.get('duration')}
    except Exception:
        return {}


REC = _recorded()
DUR = {i: (REC[i]['duration'] if i in REC else estimate(sp, tx)) for i, _, sp, tx, _ in LINES}
SEG = {i: REC[i].get('segments') for i in REC}      # [(start, end)] of each spoken sentence inside the recording
TEXT = {i: tx for i, _, _, tx, _ in LINES}
SPEAKER = {i: sp for i, _, sp, _, _ in LINES}
SCENE_OF = {i: sc for i, sc, _, _, _ in LINES}
START, END = {}, {}


def sentences(text):
    return [x for x in re.split(r'(?<=[.!?])\s+', text) if x.strip()]


def _place(text, word, which, frac):
    """(sentence index, fraction through that sentence, fraction through the whole text) of a word."""
    k = 0
    tot_all = sum(wt for _, wt in _toks(text))
    acc_all = 0.0
    for si, sen in enumerate(sentences(text)):
        toks = _toks(sen)
        total = sum(wt for _, wt in toks)
        acc = 0.0
        for w, wt in toks:
            if w.lower() == word.lower():
                if k == which:
                    return si, (acc + frac * wt) / total, (acc_all + acc + frac * wt) / tot_all
                k += 1
            acc += wt
        acc_all += total
    raise KeyError(word)


def _toks(text):
    toks = tokens(text)
    return toks[:-1] if toks and toks[-1][0] == '' else toks


def sentence_t(line, k, frac=0.0):
    """time `frac` of the way through the k-th sentence of a line (the whole line if it has no sentence map)."""
    seg = SEG.get(line)
    if seg and len(seg) == len(sentences(TEXT[line])):
        a, b = seg[k]
        return START[line] + a + frac * (b - a)
    n = len(sentences(TEXT[line]))
    return START[line] + DUR[line] * (k + frac) / n


def word_t(line, word, which=0, frac=0.0):
    """time a word starts in a line, plus `frac` of the way through that word (estimated from syllables)."""
    try:
        si, fs, fa = _place(TEXT[line], word, which, frac)
    except KeyError:
        raise KeyError(f'{word!r} not in {line}')
    seg = SEG.get(line)
    if seg and len(seg) == len(sentences(TEXT[line])):
        a, b = seg[si]
        return START[line] + a + fs * (b - a)
    return START[line] + DUR[line] * fa


def _layout():
    t = 0.0
    ev = {}
    for i, sc, sp, tx, gap in LINES:
        if i == 'n2_led':
            ev['QUAKE'] = END['n1_hook'] + 0.4         # the reveal lands, then a huge click shakes the city
            ev['RELEASE'] = ev['QUAKE'] + 0.6           # ...the button springs back: a smaller aftershock
            s = ev['RELEASE'] + 1.0                     # the city picks itself up; step 1 begins
        else:
            s = t + gap
        START[i], END[i] = s, s + DUR[i]
        t = END[i]
    ev['GAME_SCREEN'] = END['n7_gaming'] + 1.4          # inside, chaos; then the game on the screen
    ev['STOP'] = ev['GAME_SCREEN'] + 1.2                # ...and the hand stops dead
    ev['END'] = ev['STOP'] + 0.9                        # one last funny click
    ev['DURATION'] = ev['END'] + 1.3                    # the wobble dies away; black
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
        s = 0.0 if sc == 1 else first[sc] - 0.4   # the real-part shot opens just before the narrator speaks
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
                if e.get('draft') == DRAFT:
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
