"""Assemble rendered frames + voice + generated SFX + bold captions into a vertical MP4.

    python3 alienverse/video/edit.py --frames frames --out renders/ep1_test.mp4

The cut list, voice lines, sound effects and captions live in EDIT below so the
full 30 s episode only needs more entries.
"""
import os, sys, subprocess, wave
import numpy as np

SR = 44100
FPS_IN = 12          # default unique frames per second (animated on twos)
SHOT_FPS = {1: 12, 2: 24, 3: 24}   # physics/action shots are rendered at full 24 fps
FPS_OUT = 24
SHOT_SECONDS = 2.0

EDIT = {
    "shots": [1, 2, 3],
    "voice": [  # (file, start seconds, gain)
        ("audio/ep1_l01_crashed.mp3", 0.05, 1.0),
        ("audio/ep1_l02_apples.mp3", 4.75, 1.0),
    ],
    "sfx": [  # (kind, start seconds, gain)
        ("whoosh", 0.0, 0.5),
        ("boom", 1.12, 0.9),
        ("whoosh", 2.1, 0.55),
        ("boom", 3.42, 0.7),
        ("rumble", 3.5, 0.6),
        ("whoosh", 4.0, 0.4),
        ("impact", 4.42, 1.0),
        ("boom", 4.42, 0.8),
        ("sparkle", 4.5, 0.4),
        ("rumble", 4.6, 0.5),
    ],
    "captions": [  # (text, start, end, y fraction)
        ("WHOA!", 0.0, 0.9, 0.16),
        ("SOMETHING JUST", 0.9, 2.0, 0.14),
        ("CRASHED!", 0.9, 2.0, 0.21),
        ("WHAT IS THAT?!", 2.0, 4.0, 0.16),
        ("MY APPLES!", 4.6, 6.0, 0.16),
    ],
}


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
    raise ValueError(kind)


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


def mix_audio(duration, out_wav):
    rnd = np.random.default_rng(3)
    track = np.zeros(int(SR * duration) + SR)
    for kind, start, gain in EDIT["sfx"]:
        s = sfx(kind, rnd) * gain * 0.6
        i = int(start * SR)
        track[i:i + len(s)] += s[: len(track) - i]
    for path, start, gain in EDIT["voice"]:
        v = load_audio(path) * gain
        i = int(start * SR)
        track[i:i + len(v)] += v[: len(track) - i]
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


def main():
    a = sys.argv
    frames = a[a.index("--frames") + 1] if "--frames" in a else "frames"
    out = a[a.index("--out") + 1] if "--out" in a else "renders/ep1_test.mp4"
    tmp = os.path.join(os.path.dirname(out) or ".", "_edit_tmp")
    os.makedirs(tmp, exist_ok=True)
    # ordered frame list across shots
    seq = []
    for s in EDIT["shots"]:
        names = sorted(f for f in os.listdir(frames) if f.startswith(f"shot{s:02d}_") and "check" not in f)
        seq += [(os.path.join(frames, f), 1 / SHOT_FPS.get(s, FPS_IN)) for f in names]
    lst = os.path.join(tmp, "frames.txt")
    with open(lst, "w") as fh:
        for p, dur in seq:
            fh.write(f"file '{os.path.abspath(p)}'\nduration {dur:.6f}\n")
        fh.write(f"file '{os.path.abspath(seq[-1][0])}'\n")
    duration = sum(d for _, d in seq)
    wav = os.path.join(tmp, "mix.wav")
    mix_audio(duration, wav)
    fp = font_path()
    draws = []
    for text, t0, t1, y in EDIT["captions"]:
        draws.append(
            f"drawtext=fontfile='{fp}':text='{text}':fontsize=h*0.055:fontcolor=white:"
            f"borderw=8:bordercolor=black@0.9:x=(w-text_w)/2:y=h*{y}:"
            f"enable='between(t,{t0},{t1})'")
    vf = ",".join([f"fps={FPS_OUT}", "scale=720:1280:flags=lanczos"] + draws + ["format=yuv420p"])
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav,
           "-vf", vf, "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-c:a", "aac", "-b:a", "192k",
           "-shortest", "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)
    print("wrote", out, f"{duration:.1f}s", len(seq), "frames")


if __name__ == "__main__":
    main()
