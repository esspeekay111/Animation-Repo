"""Edit "Hank Started a Recline War on a Plane": rendered frames,
word-by-word captions, pop-in sound-effect words and the voice-over
-> 720x1280 30 fps MP4. The audio is the voice-over alone by default;
--mix full adds the synthesized SFX, cabin ambience and music bed back.

  python3 hank/edit.py --frames frames_hank --out renders/hank_recline_war.mp4
"""
import argparse
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from hank import timeline as TL

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDIO = os.path.join(ROOT, "hank", "audio")
W, H = 720, 1280
SR = 48000
FONT = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
FONT_IT = "/usr/share/fonts/opentype/inter/Inter-BlackItalic.otf"

# seat-recline creaks sit well under the narration (about -9 dB from the first cut)
CREAK_GAIN = 0.35
YELLOW, WHITE, RED, BLUE, GREEN, ORANGE, PINK = (255, 214, 0), (255, 255, 255), (255, 72, 72), (80, 170, 255), \
    (110, 230, 120), (255, 150, 40), (255, 120, 190)

# (time, text, colour, duration, size, tilt)
SFX_WORDS = [
    (0.10, "CREEEAK...", YELLOW, 1.5, 66, -3),
    (2.95, "CREAK!", YELLOW, 0.8, 70, 3),
    (4.02, "TAP TAP", WHITE, 0.6, 60, -2),
    (6.85, "CLAP!", RED, 0.75, 104, -4),
    (9.58, "click.", WHITE, 0.5, 52, 0),
    (9.98, "CREEEAK!", YELLOW, 1.0, 70, -3),
    (11.35, "*SIIIGH*", BLUE, 0.95, 64, 2),
    (12.28, "CREAK!", YELLOW, 0.7, 66, -2),
    (14.30, "CREAK!", YELLOW, 0.7, 62, 3),
    (15.40, "CREAK!!", ORANGE, 0.7, 72, -3),
    (16.60, "CREEAK!!", ORANGE, 0.8, 80, 2),
    (17.80, "CREEEAK!!!", RED, 0.9, 88, -3),
    (19.05, "CREEEEAK!!!", RED, 0.9, 92, 2),
    (20.45, "THUNK.", WHITE, 0.6, 96, 0),
    (23.02, "SNAP!", YELLOW, 0.6, 72, -4),
    (23.65, "SNAP! SNAP!", ORANGE, 0.6, 76, 3),
    (24.30, "SNAP!SNAP!SNAP!", RED, 0.8, 70, -3),
    (25.48, "BOING!!", GREEN, 0.9, 104, -5),
    (27.40, "WHOOSH!", BLUE, 0.9, 92, 4),
    (31.55, "DING!", GREEN, 0.8, 96, -3),
    (34.55, "\"just a little...\"", WHITE, 1.1, 56, -2),
]
STICKER = (35.85, 38.0, "Every flight has one.")


# ------------------------------------------------------------------ audio helpers
def load(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).astype(np.float64)


def env_of(x, hop=240):
    n = len(x) // hop
    r = np.sqrt(np.mean(x[: n * hop].reshape(n, hop) ** 2, axis=1))
    return np.convolve(r, np.ones(5) / 5, mode="same")


def place(buf, sig, t, gain=1.0):
    i = int(t * SR)
    if i < 0:
        sig = sig[-i:]
        i = 0
    j = min(len(buf), i + len(sig))
    if j > i:
        buf[i:j] += sig[: j - i] * gain


def add(*xs):
    """Sum signals of different lengths (zero-padded)."""
    n = max(len(x) for x in xs)
    out = np.zeros(n)
    for x in xs:
        out[:len(x)] += x
    return out


def tt(n):
    return np.arange(n) / SR


def lp(x, k):
    return np.convolve(x, np.ones(k) / k, mode="same")


def creak(dur=0.9, f0=520.0, rate=34.0, rnd=None, rise=0.0):
    """Stick-slip seat creak: an irregular train of tiny squeaks through a resonance."""
    n = int(dur * SR)
    out = np.zeros(n)
    m = int(0.03 * SR)
    t = 0.0
    while t < dur:
        x = t / dur
        f = f0 * (1 + rise * x) * (1 + 0.06 * rnd.standard_normal())
        g = math.sin(math.pi * min(1.0, x * 1.3)) ** 0.7
        i = int(t * SR)
        tm = tt(m)
        grain = np.sin(2 * np.pi * f * tm + 0.4 * np.sin(2 * np.pi * f * 2.01 * tm)) * np.exp(-tm * 160)
        grain += 0.35 * np.sin(2 * np.pi * f * 2.7 * tm) * np.exp(-tm * 220)
        j = min(n, i + m)
        out[i:j] += grain[: j - i] * g * (0.7 + 0.3 * rnd.uniform())
        t += 1.0 / (rate * (1 + 0.25 * rnd.uniform(-1, 1)))
    out += lp(rnd.standard_normal(n), 3) * 0.03 * np.sin(np.pi * np.linspace(0, 1, n))
    return out * 0.55


def click(f=2400, dur=0.04, rnd=None, amp=0.5):
    n = int(dur * SR)
    t = tt(n)
    return (np.sin(2 * np.pi * f * t) * np.exp(-t * 180) + rnd.standard_normal(n) * np.exp(-t * 400) * 0.6) * amp


def thud(f=80, dur=0.5, rnd=None, noise=0.6, decay=9):
    n = int(dur * SR)
    t = tt(n)
    body = np.sin(2 * np.pi * (f * np.exp(-t * 4) + f * 0.6) * t) * np.exp(-t * decay)
    return body + lp(rnd.standard_normal(n), 12) * noise * 3 * np.exp(-t * decay * 2.5)


def whoosh(dur=0.8, rnd=None, up=True):
    n = int(dur * SR)
    noise = rnd.standard_normal(n)
    x = np.linspace(0, 1, n)
    k1 = lp(noise, 6)
    k2 = lp(noise, 30)
    mixk = x if up else 1 - x
    shape = np.sin(np.pi * x) ** 1.5
    return (k1 * mixk + k2 * 3 * (1 - mixk)) * shape * 0.6


def boing(dur=0.9):
    n = int(dur * SR)
    t = tt(n)
    f = 160 + 380 * (1 - np.exp(-t * 6)) + 60 * np.sin(2 * np.pi * 14 * t) * np.exp(-t * 3)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return (np.sin(ph) + 0.3 * np.sin(2 * ph)) * np.exp(-t * 2.8) * 0.55


def ding():
    n = int(1.4 * SR)
    t = tt(n)
    return (np.sin(2 * np.pi * 1318.5 * t) + 0.6 * np.sin(2 * np.pi * 1975.5 * t) +
            0.3 * np.sin(2 * np.pi * 2637 * t)) * np.exp(-t * 3.2) * 0.4


def chime():
    """Classic two-tone cabin bing-bong."""
    out = np.zeros(int(1.6 * SR))
    for k, f in enumerate((1046.5, 830.6)):
        n = int(1.1 * SR)
        t = tt(n)
        s = (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 2 * f * t)) * np.exp(-t * 3.0) * 0.35
        i = int(k * 0.45 * SR)
        out[i:i + n] += s[: len(out) - i]
    return out


def sigh(dur=0.95, rnd=None):
    n = int(dur * SR)
    noise = rnd.standard_normal(n)
    x = np.linspace(0, 1, n)
    br = lp(noise, 4) - lp(noise, 40)          # breathy band
    shape = np.sin(np.pi * x ** 0.6) ** 2 * (1 - 0.3 * x)
    voice = np.sin(2 * np.pi * np.cumsum(190 - 60 * x) / SR) * 0.08 * shape
    return (br * 1.3 * shape + voice) * 0.5


def typing(dur, rnd, rate=11.0):
    n = int(dur * SR)
    out = np.zeros(n)
    t = 0.0
    while t < dur:
        place(out, click(f=rnd.uniform(1800, 3200), dur=0.035, rnd=rnd, amp=rnd.uniform(0.15, 0.3)), t)
        t += rnd.uniform(0.5, 1.5) / rate
    return out


def ambience(duration, rnd):
    n = int(duration * SR)
    brown = np.cumsum(rnd.standard_normal(n))
    brown -= lp(brown, 4000)
    brown /= np.max(np.abs(brown)) + 1e-9
    t = tt(n)
    hum = 0.25 * np.sin(2 * np.pi * 118 * t) + 0.12 * np.sin(2 * np.pi * 236 * t)
    return (lp(brown, 20) * 0.9 + hum * 0.15) * 0.10


def music(duration, rnd, bpm=118):
    """Bouncy comedy bed: plucked bass on the beat, staccato chord stabs, light percussion."""
    n = int(duration * SR)
    out = np.zeros(n)
    beat = 60.0 / bpm
    prog = [(130.81, (261.6, 329.6, 392.0)), (110.0, (220.0, 261.6, 329.6)),
            (87.31, (174.6, 220.0, 261.6)), (98.0, (196.0, 246.9, 293.7))]
    def pluck(f, d, a):
        m = int(d * SR)
        x = tt(m)
        return (np.sin(2 * np.pi * f * x) + 0.4 * np.sin(4 * np.pi * f * x) + 0.15 * np.sin(6 * np.pi * f * x)) \
            * np.exp(-x * 9) * a
    k = 0
    t = 0.0
    while t < duration:
        bass, chord = prog[(k // 8) % 4]
        place(out, pluck(bass if k % 2 == 0 else bass * 1.5, 0.4, 0.55), t)
        if k % 2 == 1:
            for f in chord:
                place(out, pluck(f * 2, 0.18, 0.12), t)
        # hats / tick
        place(out, rnd.standard_normal(int(0.03 * SR)) * np.exp(-tt(int(0.03 * SR)) * 200) * 0.06, t + beat / 2)
        if k % 4 == 2:
            place(out, thud(f=160, dur=0.12, rnd=rnd, noise=0.4, decay=30) * 0.25, t)
        # little melody every other bar
        if (k // 8) % 2 == 1 and k % 2 == 0:
            mel = [523.25, 587.3, 659.3, 587.3, 523.25, 440.0, 392.0, 440.0]
            place(out, pluck(mel[k % 8], 0.22, 0.10), t + beat * 0.25)
        t += beat / 2
        k += 1
    return out


# ------------------------------------------------------------------ the mix
def build_audio(out_wav, mix_mode="voice"):
    rnd = np.random.default_rng(3)
    D = TL.DURATION
    n = int(D * SR)
    voice = np.zeros(n)
    voice_env = np.zeros(n)
    word_times = []
    for f, onset, who, text in TL.VOICE:
        x = load(os.path.join(AUDIO, f + ".mp3"))
        start = onset - TL.VOICE_LEAD
        g = 1.0 if who == "narr" else (0.95 if f == "h01_excuse" else 0.8)
        place(voice, x, start, g)
        e = env_of(x)
        thr = 0.12 * e.max()
        idx = np.where(e > thr)[0]
        s0, s1 = idx[0] * 240 / SR, idx[-1] * 240 / SR
        words = text.split()
        wts = np.array([len(w.strip(".,?!")) + 2.5 for w in words], float)
        cum = np.concatenate([[0], np.cumsum(wts)]) / wts.sum()
        for i, w in enumerate(words):
            word_times.append((start + s0 + cum[i] * (s1 - s0), start + s0 + cum[i + 1] * (s1 - s0), w, who))
        place(voice_env, np.ones(len(x)), start)
    fx = np.zeros(n)
    E = TL.EV
    place(fx, chime(), 0.0, 0.5)
    place(fx, creak(1.6, 480, 30, rnd, 0.1), 0.0, (0.9) * CREAK_GAIN)
    place(fx, typing(2.9, rnd), 0.0, 0.8)
    place(fx, creak(0.7, 560, 40, rnd, 0.2), 2.9, (1.0) * CREAK_GAIN)
    for t0 in (4.05, 4.25):
        place(fx, add(thud(f=260, dur=0.12, rnd=rnd, noise=0.5, decay=40) * 0.5, click(900, 0.03, rnd, 0.3)), t0)
    place(fx, creak(0.4, 520, 46, rnd, 0.3), 6.55, (0.9) * CREAK_GAIN)
    place(fx, add(thud(f=140, dur=0.35, rnd=rnd, noise=1.2, decay=22), click(3200, 0.03, rnd, 0.9)), E["clap"], 1.2)
    place(fx, click(2600, 0.03, rnd, 0.6), 9.62)
    place(fx, creak(0.7, 470, 34, rnd, 0.15), E["hank_recline"], (1.0) * CREAK_GAIN)
    place(fx, sigh(1.0, rnd), E["granny_sigh"], 1.0)
    place(fx, click(2600, 0.03, rnd, 0.5), E["granny_button"] + 0.1)
    place(fx, creak(0.65, 500, 36, rnd, 0.15), E["granny_recline"], (1.0) * CREAK_GAIN)
    for k, r in enumerate(TL.WAVE_ROWS):
        place(fx, creak(0.5, 520 * (1.045 ** k), 38 + k, rnd, 0.2), TL.wave_time(r), (0.75 + 0.02 * k) * CREAK_GAIN)
    place(fx, click(2000, 0.03, rnd, 0.5), 20.12)
    place(fx, thud(f=62, dur=0.9, rnd=rnd, noise=0.8, decay=6), E["thunk"], 1.5)
    for k, r in enumerate(reversed(TL.WAVE_ROWS + [TL.GRAN_ROW, TL.HANK_ROW])):
        t0 = TL.bounce_time(r)
        place(fx, add(click(1500 + 60 * k, 0.04, rnd, 0.7), thud(f=200 + 10 * k, dur=0.15, rnd=rnd, noise=0.6, decay=30) * 0.4), t0)
    place(fx, whoosh(0.5, rnd), 23.0, 0.6)
    place(fx, add(thud(f=180, dur=0.2, rnd=rnd, noise=1.0, decay=25), click(1200, 0.04, rnd, 0.9)), E["launch"], 1.0)
    place(fx, boing(1.0), E["launch"] + 0.02, 1.0)
    place(fx, whoosh(0.9, rnd), E["launch"] + 0.05, 0.8)
    place(fx, thud(f=110, dur=0.4, rnd=rnd, noise=0.7, decay=12), E["launch"] + 1.05, 0.8)
    place(fx, whoosh(1.1, rnd, up=False), 27.35, 1.0)
    place(fx, add(click(900, 0.05, rnd, 0.4), thud(f=200, dur=0.2, rnd=rnd, noise=0.3, decay=20) * 0.3), E["lid_open"] + 0.1)
    place(fx, typing(1.2, rnd, rate=16), 30.45, 0.9)
    place(fx, click(1800, 0.05, rnd, 1.0), E["enter"])
    place(fx, ding(), E["enter"] + 0.04, 0.9)
    place(fx, click(2600, 0.03, rnd, 0.5), 34.45)
    place(fx, creak(0.6, 450, 30, rnd, 0.05), E["hank_little"], (0.8) * CREAK_GAIN)
    place(fx, creak(2.0, 430, 22, rnd, 0.1), 35.6, (0.7) * CREAK_GAIN)
    place(fx, typing(3.5, rnd, rate=6), 34.4, 0.5)
    # beds
    amb = ambience(D, rnd)
    mus = music(D, rnd)
    duck = np.clip(lp(voice_env, 4800), 0, 1)
    mgain = 0.55 - 0.32 * duck
    silence = np.ones(n)
    a, b = int((E["thunk"] + 0.25) * SR), int((21.5) * SR)
    ramp = int(0.08 * SR)
    silence[a:b] = 0
    silence[a - ramp:a] = np.linspace(1, 0, ramp)
    silence[b:b + ramp * 3] = np.linspace(0, 1, ramp * 3)
    # music drops out for the last-row beat, then comes back for the payoff
    mix = voice * 1.0 + fx * 0.55 * np.maximum(silence, (np.arange(n) < a)) + amb * silence + mus * mgain * silence * 0.6
    if mix_mode == "voice":
        mix = voice.copy()
    mix /= max(1e-6, np.max(np.abs(mix))) * 1.05
    pcm = (np.clip(mix, -1, 1) * 32767).astype(np.int16)
    import wave
    with wave.open(out_wav, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    return word_times


def loudness(wav):
    """Integrated loudness (LUFS) of a file, measured by ffmpeg's EBU R128 meter."""
    out = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", wav, "-af", "ebur128", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    vals = [ln.split()[1] for ln in out.splitlines() if ln.strip().startswith("I:")]
    return float(vals[-1])


def master(in_wav, out_wav, target=-14.0):
    """Gain to the target loudness with a peak limiter in front. Two corrections, so the
    level the limiter shaves off is made up. A single loudnorm pass undershot (about
    -16 LUFS) because one sharp transient (the CLAP) set the mix's peak."""
    gain = target - loudness(in_wav)
    for _ in range(3):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", in_wav, "-af",
                        f"aresample=192000,volume={gain:.2f}dB,alimiter=limit=0.79:attack=3:release=50:level=false,aresample={SR}",
                        "-ar", str(SR), out_wav], check=True)
        err = target - loudness(out_wav)
        if abs(err) < 0.2:
            break
        gain += err


# ------------------------------------------------------------------ text
_FONTS = {}


def font(size, italic=False):
    k = (size, italic)
    if k not in _FONTS:
        _FONTS[k] = ImageFont.truetype(FONT_IT if italic else FONT, size)
    return _FONTS[k]


def text_layer(text, size, fill, stroke=7, italic=False, tilt=0.0, box=None):
    f = font(size, italic)
    d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    l, t, r, b = d0.textbbox((0, 0), text, font=f, stroke_width=stroke)
    pad = 24
    im = Image.new("RGBA", (r - l + pad * 2, b - t + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if box:
        d.rounded_rectangle((pad - 22, pad - 16, im.width - pad + 22, im.height - pad + 16), 22, fill=box,
                            outline=(0, 0, 0), width=7)
        im2 = Image.new("RGBA", (im.width + 60, im.height + 50), (0, 0, 0, 0))
        im2.paste(im, (30, 25))
        im = im2
        d = ImageDraw.Draw(im)
        d.text((pad - l + 30, pad - t + 25), text, font=f, fill=fill)
    else:
        # soft drop shadow, then outlined text
        d.text((pad - l + 3, pad - t + 5), text, font=f, fill=(0, 0, 0, 150), stroke_width=stroke, stroke_fill=(0, 0, 0, 150))
        d.text((pad - l, pad - t), text, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
    if tilt:
        im = im.rotate(tilt, resample=Image.BICUBIC, expand=True)
    return im


def paste_center(canvas, layer, cx, cy, scale=1.0, alpha=1.0):
    if scale != 1.0:
        layer = layer.resize((max(1, int(layer.width * scale)), max(1, int(layer.height * scale))), Image.BICUBIC)
    if alpha < 1.0:
        a = layer.getchannel("A").point(lambda v: int(v * alpha))
        layer = layer.copy()
        layer.putalpha(a)
    canvas.alpha_composite(layer, (int(cx - layer.width / 2), int(cy - layer.height / 2)))


def pop(x):
    """Scale for a pop-in that overshoots: x = seconds since appearance."""
    if x < 0:
        return 0.0
    if x < 0.09:
        return 0.55 + (1.15 - 0.55) * x / 0.09
    if x < 0.18:
        return 1.15 - 0.15 * (x - 0.09) / 0.09
    return 1.0


def caption_groups(word_times):
    """Group words into 1-3 word chunks like the reference (short punchy captions)."""
    groups = []
    cur = []
    for w in word_times:
        cur.append(w)
        txt = " ".join(x[2] for x in cur)
        if len(cur) >= 3 or len(txt) > 13 or w[2][-1] in ".?!,":
            groups.append(cur)
            cur = []
    if cur:
        groups.append(cur)
    out = []
    for i, g in enumerate(groups):
        t0 = g[0][0]
        t1 = g[-1][1] + 0.12
        if i + 1 < len(groups):
            t1 = min(t1 + 0.25, groups[i + 1][0][0])
        out.append((t0, t1, " ".join(x[2] for x in g), g[0][3]))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", default=os.path.join(ROOT, "frames_hank"))
    ap.add_argument("--out", default=os.path.join(ROOT, "renders", "hank_recline_war.mp4"))
    ap.add_argument("--crf", default="17")
    ap.add_argument("--mix", choices=("voice", "full"), default="voice",
                    help="voice: voice-over only (default); full: add SFX, ambience and music")
    a = ap.parse_args()
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    tmp = a.out + ".mix.wav"
    words = build_audio(tmp, a.mix)
    master(tmp, tmp + ".m.wav")
    os.replace(tmp + ".m.wav", tmp)
    caps = caption_groups(words)
    cache = {}
    sticker = text_layer(STICKER[2], 46, (20, 20, 20), stroke=0, box=YELLOW, tilt=-4)
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(TL.FPS),
           "-i", "-", "-i", tmp, "-ar", "48000",
           "-c:v", "libx264", "-preset", "slow", "-crf", a.crf, "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", a.out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    last = None
    for f in range(1, TL.FRAMES + 1):
        t = TL.t_of(f)
        path = os.path.join(a.frames, f"f{f:04d}.png")
        if os.path.exists(path):
            im = Image.open(path).convert("RGBA")
            if im.size != (W, H):
                im = im.resize((W, H), Image.BICUBIC)
            last = im
        im = last.copy() if last is not None else Image.new("RGBA", (W, H), (0, 0, 0, 255))
        # sound-effect words
        for (t0, txt, col, dur, size, tilt) in SFX_WORDS:
            if t0 <= t < t0 + dur:
                key = ("sfx", txt, size)
                if key not in cache:
                    cache[key] = text_layer(txt, size, col, stroke=8, italic=txt.startswith("\""), tilt=tilt)
                x = t - t0
                fade = 1.0 if x < dur - 0.12 else max(0.0, (t0 + dur - t) / 0.12)
                paste_center(im, cache[key], W / 2, 262, pop(x), fade)
        # sticker
        if STICKER[0] <= t < STICKER[1]:
            paste_center(im, sticker, W / 2, 262 if not any(s[0] <= t < s[0] + s[3] for s in SFX_WORDS) else 380,
                         pop(t - STICKER[0]))
        # captions
        for (t0, t1, txt, who) in caps:
            if t0 <= t < t1:
                key = ("cap", txt)
                if key not in cache:
                    cache[key] = text_layer(txt, 50, WHITE, stroke=7)
                paste_center(im, cache[key], W / 2, 900, min(1.0, 0.8 + 0.2 * pop(t - t0)))
        p.stdin.write(im.convert("RGB").tobytes())
    p.stdin.close()
    p.wait()
    os.remove(tmp)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
