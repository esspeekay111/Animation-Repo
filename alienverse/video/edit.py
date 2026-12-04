"""Assemble rendered frames + voice + generated SFX + bold captions into a vertical MP4.

    python3 alienverse/video/edit.py --frames frames --out renders/ep1_full.mp4 [--test]

The cut list, voice lines, sound effects and captions live in EDIT below so the
full 30 s episode only needs more entries.
"""
import os, sys, subprocess, wave
import numpy as np

SR = 44100
FPS_IN = 12          # default unique frames per second (animated on twos)
SHOT_FPS = {1: 12, 2: 24, 3: 24, 4: 24, 5: 12, 6: 24, 7: 12, 8: 12, 9: 12, 10: 12, 11: 24, 12: 12, 13: 12,
            14: 12}
FPS_OUT = 24
SHOT_SECONDS = 2.0

# cut list: a shot number plays its frames in order; ("rev", n) plays shot n backwards
# (shot 15 = shot 1 reversed, so the last frame is the first frame -> seamless loop)
FULL = {
    "shots": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, ("rev", 1)],
    "voice": [  # (file, start seconds, gain)
        ("audio/ep1_l01_crashed.mp3", 0.05, 1.0),
        ("audio/ep1_l02_apples.mp3", 4.75, 1.0),
        ("audio/ep1_l03_hello.mp3", 9.0, 1.0),
        ("audio/ep1_l04_comeback.mp3", 10.45, 1.0),
        ("audio/ep1_k01_city.mp3", 14.3, 1.0),
        ("audio/ep1_l05_alien.mp3", 16.0, 1.0),
        ("audio/ep1_l06_letsgo.mp3", 18.6, 1.0),
        ("audio/ep1_l07_human.mp3", 26.9, 1.0),
    ],
    "sfx": [  # (kind, start seconds, gain)
        ("whoosh", 0.0, 0.5), ("boom", 1.12, 0.9),
        ("whoosh", 2.1, 0.55), ("boom", 3.42, 0.7), ("rumble", 3.5, 0.6),
        ("whoosh", 4.0, 0.4), ("impact", 4.42, 1.0), ("boom", 4.42, 0.8), ("sparkle", 4.5, 0.4),
        ("rumble", 4.6, 0.5),
        ("steps", 6.0, 0.45), ("sparkle", 6.3, 0.35), ("hum", 6.0, 0.25),
        ("hum", 8.0, 0.35), ("knock", 8.167, 0.9), ("knock", 8.417, 0.9), ("knock", 8.667, 1.0),
        ("riser", 9.6, 0.35), ("boom", 10.29, 0.9), ("whoosh", 10.25, 0.7), ("sparkle", 10.35, 0.4),
        ("whoosh", 12.15, 0.8), ("wind", 12.3, 0.6),
        ("whoosh", 14.0, 0.25),
        ("alarm", 16.0, 0.35),
        ("ding", 18.42, 0.5), ("engine", 18.9, 0.5),
        ("zoom", 20.0, 0.8), ("spray", 20.2, 0.35),
        ("whoosh", 22.0, 0.6), ("riser", 22.6, 0.45), ("sparkle", 23.3, 0.5),
        ("shimmer", 24.0, 0.45),
        ("servo", 26.33, 0.4), ("hit", 28.0, 0.9), ("sparkle", 28.05, 0.3),
    ],
    "captions": [  # (text, start, end, y fraction)
        ("WHOA!", 0.0, 0.9, 0.16),
        ("SOMETHING JUST", 0.9, 2.0, 0.14), ("CRASHED!", 0.9, 2.0, 0.21),
        ("WHAT IS THAT?!", 2.0, 4.0, 0.16),
        ("MY APPLES!", 4.6, 6.0, 0.16),
        ("...HELLO?", 8.9, 10.0, 0.16),
        ("HEY! COME BACK!", 10.4, 12.0, 0.16),
        ("IT WENT", 12.1, 14.0, 0.14), ("THIS WAY...", 12.1, 14.0, 0.21),
        ("IT WENT TO", 14.3, 16.0, 0.14), ("THE CITY!", 14.3, 16.0, 0.21),
        ("AN ALIEN...", 16.0, 18.0, 0.09), ("FROM ANOTHER", 16.7, 18.0, 0.155), ("PLANET?!", 16.7, 18.0, 0.22),
        ("LET'S GO!", 18.6, 20.0, 0.16),
        ("DON'T BLINK...", 22.3, 24.0, 0.16),
        ("IT'S A... A...", 27.0, 28.0, 0.16),
        ("HUMAN?!", 28.0, 30.0, 0.16),
        ("PART 2 →", 28.6, 30.0, 0.80),
    ],
    "music": True,
}

TEST = {
    "shots": [1, 2, 3],
    "voice": FULL["voice"][:2],
    "sfx": [e for e in FULL["sfx"] if e[1] < 6.0],
    "captions": [c for c in FULL["captions"] if c[1] < 6.0],
    "music": False,
}
EDIT = FULL


# ---------------------------------------------------------------- SFX synthesis
def _env(n, attack=0.01, release=0.5):
    t = np.arange(n) / SR
    a = np.clip(t / max(attack, 1e-4), 0, 1)
    r = np.exp(-t / max(release, 1e-4))
    return a * r


def sfx(kind, rnd):
    if kind == "whoosh":
        n = int(SR * 1.2)
        noise = rnd.standard_normal(n)
        # sweep a simple one-pole low-pass cutoff up then down
        out = np.zeros(n)
        y = 0.0
        for i in range(n):
            t = i / n
            a = 0.02 + 0.25 * np.sin(np.pi * t)
            y += a * (noise[i] - y)
            out[i] = y
        return out * np.sin(np.pi * np.linspace(0, 1, n)) * 3
    if kind == "boom":
        n = int(SR * 1.6)
        t = np.arange(n) / SR
        f = 70 * np.exp(-t * 2.5) + 35
        body = np.sin(2 * np.pi * np.cumsum(f) / SR)
        crack = rnd.standard_normal(n) * np.exp(-t * 25)
        return (body * _env(n, 0.003, 0.5) + 0.5 * crack) * 1.2
    if kind == "impact":
        n = int(SR * 1.0)
        t = np.arange(n) / SR
        thud = np.sin(2 * np.pi * (90 * np.exp(-t * 6) + 40) * t) * np.exp(-t * 6)
        smash = rnd.standard_normal(n) * np.exp(-t * 12)
        return thud + 0.6 * smash
    if kind == "rumble":
        n = int(SR * 1.2)
        noise = rnd.standard_normal(n)
        k = np.ones(400) / 400
        return np.convolve(noise, k, mode="same") * 18 * np.sin(np.pi * np.linspace(0, 1, n))
    if kind == "sparkle":
        n = int(SR * 1.2)
        out = np.zeros(n)
        for j in range(10):
            s = int(rnd.uniform(0, 0.9) * SR)
            f = rnd.uniform(1800, 4200)
            m = int(0.25 * SR)
            tt = np.arange(m) / SR
            out[s:s + m] += np.sin(2 * np.pi * f * tt) * np.exp(-tt * 18)[: len(out[s:s + m])]
        return out * 0.5
    t = lambda n: np.arange(n) / SR
    if kind == "steps":       # quick sneaker patter
        n = int(SR * 1.5)
        out = np.zeros(n)
        for k in range(11):
            i = int(k * 0.125 * SR)
            m = int(0.05 * SR)
            tt = np.arange(m) / SR
            out[i:i + m] += (np.sin(2 * np.pi * 160 * tt) * 0.6 + rnd.standard_normal(m) * 0.4) * np.exp(-tt * 70)
        return out
    if kind == "hum":         # low energy hum of the orb
        n = int(SR * 2.0)
        tt = t(n)
        return (np.sin(2 * np.pi * 70 * tt) + 0.5 * np.sin(2 * np.pi * 140.7 * tt)) * 0.4 * np.sin(np.pi * tt / 2.0)
    if kind == "knock":       # hollow metallic knock from inside
        n = int(SR * 0.35)
        tt = t(n)
        return (np.sin(2 * np.pi * 220 * tt) + 0.6 * np.sin(2 * np.pi * 523 * tt) + 0.3 * np.sin(2 * np.pi * 1210 * tt)) \
            * np.exp(-tt * 22) + rnd.standard_normal(n) * np.exp(-tt * 120) * 0.5
    if kind == "riser":       # tension sweep up
        n = int(SR * 1.4)
        tt = t(n)
        f = 200 + 900 * (tt / tt[-1]) ** 2
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * (tt / tt[-1]) ** 1.5 * 0.5 + \
            rnd.standard_normal(n) * 0.08 * (tt / tt[-1]) ** 2
    if kind == "wind":        # gust through the corn
        n = int(SR * 1.6)
        noise = rnd.standard_normal(n)
        k = np.ones(60) / 60
        return np.convolve(noise, k, mode="same") * 6 * np.sin(np.pi * np.linspace(0, 1, n)) ** 2
    if kind == "alarm":       # two-tone lab alarm, 4 beeps
        n = int(SR * 2.0)
        out = np.zeros(n)
        for k in range(4):
            i = int(k * 0.5 * SR)
            m = int(0.22 * SR)
            tt = np.arange(m) / SR
            f = 880 if k % 2 == 0 else 660
            out[i:i + m] += np.sign(np.sin(2 * np.pi * f * tt)) * 0.25 * np.minimum(1, (m - np.arange(m)) / 400)
        return out
    if kind == "ding":        # wink sparkle
        n = int(SR * 0.8)
        tt = t(n)
        return (np.sin(2 * np.pi * 1568 * tt) + 0.5 * np.sin(2 * np.pi * 2349 * tt)) * np.exp(-tt * 6) * 0.6
    if kind == "engine":      # hover car powering up
        n = int(SR * 1.2)
        tt = t(n)
        f = 90 + 260 * (tt / tt[-1])
        ph = 2 * np.pi * np.cumsum(f) / SR
        return (np.sin(ph) + 0.4 * np.sin(2 * ph) + 0.2 * np.sin(3.01 * ph)) * np.minimum(1, tt * 4) * 0.5
    if kind == "zoom":        # car flying past (doppler)
        n = int(SR * 2.0)
        tt = t(n)
        x = (tt - 1.55) * 9
        f = 260 * (1 - 0.35 * np.tanh(x))
        ph = 2 * np.pi * np.cumsum(f) / SR
        amp = 1 / (1 + x * x * 0.5)
        noise = np.convolve(rnd.standard_normal(n), np.ones(20) / 20, mode="same") * 3
        return (np.sin(ph) * 0.6 + 0.3 * np.sin(2 * ph) + noise) * amp
    if kind == "spray":
        n = int(SR * 1.8)
        noise = rnd.standard_normal(n)
        hp = noise - np.convolve(noise, np.ones(8) / 8, mode="same")
        return hp * 0.6 * np.sin(np.pi * np.linspace(0, 1, n))
    if kind == "shimmer":     # magical chord when the light spills out
        n = int(SR * 2.0)
        tt = t(n)
        out = np.zeros(n)
        for f in (523.25, 659.25, 783.99, 1046.5, 1318.5):
            out += np.sin(2 * np.pi * f * tt) * (1 + 0.3 * np.sin(2 * np.pi * 5 * tt))
        return out * np.minimum(1, tt * 3) * np.exp(-tt * 0.8) * 0.15
    if kind == "servo":       # visor motor
        n = int(SR * 0.8)
        tt = t(n)
        f = 380 + 120 * tt / tt[-1]
        return np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.12 * np.sin(np.pi * tt / tt[-1])
    if kind == "hit":         # big cinematic hit for the reveal
        n = int(SR * 2.5)
        tt = t(n)
        f = 55 * np.exp(-tt * 1.5) + 30
        body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 1.2)
        crash = rnd.standard_normal(n) * np.exp(-tt * 4) * 0.5
        return (body + crash) * 1.1
    raise ValueError(kind)


def music(duration, rnd):
    """Light mystery/adventure bed: A-minor arpeggios, pad, bass; drums join for the chase."""
    bpm = 104
    beat = 60 / bpm
    n = int(SR * duration)
    out = np.zeros(n)
    prog = [(57, [57, 60, 64]), (53, [53, 57, 60]), (48, [48, 52, 55]), (55, [55, 59, 62])]  # Am F C G
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    bar = 4 * beat
    for b in range(int(duration / bar) + 1):
        root, chord = prog[b % 4]
        t0 = b * bar
        # pad
        m = int(bar * SR)
        i = int(t0 * SR)
        tt = np.arange(m) / SR
        pad = sum(np.sin(2 * np.pi * hz(c) * tt) + 0.3 * np.sin(2 * np.pi * hz(c) * 2.003 * tt) for c in chord)
        env = np.minimum(1, tt / 0.4) * np.minimum(1, (bar - tt) / 0.3)
        seg = pad * env * 0.05
        out[i:i + m] += seg[: max(0, min(m, n - i))]
        # bass on beats 1 and 3
        for k in (0, 2):
            j = int((t0 + k * beat) * SR)
            mm = int(beat * 1.6 * SR)
            ts = np.arange(mm) / SR
            bs = np.sin(2 * np.pi * hz(root - 12) * ts) * np.exp(-ts * 2.5) * 0.22
            out[j:j + mm] += bs[: max(0, min(mm, n - j))]
        # arpeggio 8ths
        for k in range(8):
            j = int((t0 + k * beat / 2) * SR)
            note = chord[[0, 1, 2, 1, 0, 2, 1, 2][k]] + 12
            mm = int(0.35 * SR)
            ts = np.arange(mm) / SR
            pl = (np.sin(2 * np.pi * hz(note) * ts) + 0.25 * np.sin(4 * np.pi * hz(note) * ts)) * np.exp(-ts * 9) * 0.07
            out[j:j + mm] += pl[: max(0, min(mm, n - j))]
    # drums: soft hats throughout, kick + clap for the chase (18-22 s)
    k_i = 0
    tb = 0.0
    while tb < duration:
        j = int(tb * SR)
        mm = int(0.04 * SR)
        if j + mm < n:
            out[j:j + mm] += rnd.standard_normal(mm) * np.exp(-np.arange(mm) / SR * 120) * 0.025
        if 18.0 <= tb < 22.0:
            if k_i % 2 == 0:
                mk = int(0.25 * SR)
                ts = np.arange(mk) / SR
                kick = np.sin(2 * np.pi * (50 + 90 * np.exp(-ts * 30)) * ts) * np.exp(-ts * 12) * 0.35
                out[j:j + mk] += kick[: max(0, min(mk, n - j))]
        tb += beat / 2
        k_i += 1
    # hush for the reveal (24-28 s), swell back at the hit
    tt = np.arange(n) / SR
    gain = np.ones(n)
    gain[(tt > 24.0) & (tt < 28.0)] = 0.45
    return out * gain


def write_wav(path, data):
    data = np.clip(data, -1, 1)
    pcm = (data * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def load_audio(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32767


def mix_audio(duration, out_wav, edit):
    rnd = np.random.default_rng(3)
    L = int(SR * duration) + SR
    fxs = np.zeros(L)
    for kind, start, gain in edit["sfx"]:
        s = sfx(kind, rnd)
        s = s / (np.max(np.abs(s)) or 1) * gain * 0.75
        i = int(start * SR)
        if i < L:
            fxs[i:i + len(s)] += s[: L - i]
    vox = np.zeros(L)
    for path, start, gain in edit["voice"]:
        v = load_audio(path) * gain
        i = int(start * SR)
        vox[i:i + len(v)] += v[: L - i]
    track = fxs + vox * 1.15
    if edit.get("music"):
        mus = np.zeros(L)
        m = music(duration, rnd)
        mus[: len(m)] += m
        # duck the music under dialogue
        env = np.convolve(np.abs(vox), np.ones(4410) / 4410, mode="same")
        duck = 1 - 0.6 * np.clip(env / (env.max() or 1) * 6, 0, 1)
        track += mus * duck * 1.6
    track = track[: int(SR * duration)]
    peak = np.max(np.abs(track)) or 1
    write_wav(out_wav, track / peak * 0.9)


# ---------------------------------------------------------------- video
def font_path():
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"):
        if os.path.exists(p):
            return p
    return ""


def caption_size(fp, text, out_w=720, out_h=1280, max_w=660):
    """Font size in px: big for the punch words, shrunk so the line (plus its
    black border) never runs past the edges of the vertical frame."""
    size = int(out_h * (0.075 if text in ("HUMAN?!", "WHOA!") else 0.055))
    try:
        from PIL import ImageFont
        w = ImageFont.truetype(fp, size).getlength(text) + 16
    except Exception:
        return size
    return int(size * min(1.0, max_w / w)) if w > max_w else size


def frame_list(frames, s):
    if isinstance(s, tuple) and s[0] == "rev":
        n = s[1]
        names = sorted((f for f in os.listdir(frames) if f.startswith(f"shot{n:02d}_") and "check" not in f),
                       reverse=True)
    else:
        n = s
        names = sorted(f for f in os.listdir(frames) if f.startswith(f"shot{n:02d}_") and "check" not in f)
    return [(os.path.join(frames, f), 1 / SHOT_FPS.get(n, FPS_IN)) for f in names]


def main():
    a = sys.argv
    frames = a[a.index("--frames") + 1] if "--frames" in a else "frames"
    out = a[a.index("--out") + 1] if "--out" in a else "renders/ep1_full.mp4"
    edit = TEST if "--test" in a else FULL
    tmp = os.path.join(os.path.dirname(out) or ".", "_edit_tmp")
    os.makedirs(tmp, exist_ok=True)
    seq = []
    for s in edit["shots"]:
        seq += frame_list(frames, s)
    lst = os.path.join(tmp, "frames.txt")
    with open(lst, "w") as fh:
        for p, dur in seq:
            fh.write(f"file '{os.path.abspath(p)}'\nduration {dur:.6f}\n")
        fh.write(f"file '{os.path.abspath(seq[-1][0])}'\n")
    duration = sum(d for _, d in seq)
    wav = os.path.join(tmp, "mix.wav")
    mix_audio(duration, wav, edit)
    fp = font_path()
    draws = []
    for i, (text, t0, t1, y) in enumerate(edit["captions"]):
        tf = os.path.abspath(os.path.join(tmp, f"cap{i:02d}.txt"))
        with open(tf, "w", encoding="utf-8") as fh:
            fh.write(text)
        size = caption_size(fp, text)
        draws.append(
            f"drawtext=fontfile='{fp}':textfile='{tf}':fontsize={size}:fontcolor=white:"
            f"borderw=8:bordercolor=black@0.9:x=(w-text_w)/2:y=h*{y}:"
            f"enable='between(t,{t0},{t1})'")
    vf = ",".join([f"fps={FPS_OUT}", "scale=720:1280:flags=lanczos"] + draws + ["format=yuv420p"])
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav,
           "-vf", vf, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000",   # YouTube plays at -14 LUFS
           "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-c:a", "aac", "-b:a", "192k",
           "-shortest", "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)
    print("wrote", out, f"{duration:.1f}s", len(seq), "frames")


if __name__ == "__main__":
    main()
