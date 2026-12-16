"""Turn the raw TTS takes into finished character lines.

For each line in lines.json:
  decode -> trim silence -> pitch/formant shift (small-creature timbre)
  -> EQ / character FX -> loudness-match to -18 LUFS -> lines/<id>.wav (48 kHz stereo)

Chorus lines (worker crowds) layer every take twice, slightly detuned,
delayed and panned, so two TTS voices become a small crowd.

Usage: python3 process.py
"""
import json, os, subprocess, re

FF = "/usr/local/bin/ffmpeg"
HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "raw")
OUT = os.path.join(HERE, "lines")
TMP = os.path.join(HERE, "tmp")
os.makedirs(OUT, exist_ok=True)
os.makedirs(TMP, exist_ok=True)

ST = lambda s: 2 ** (s / 12.0)
# No pitch shifting: every character is a distinct, natural voice (see lines.json). Processing is what a
# dialogue editor would do: trim, gentle EQ, light compression, level, a hint of the room they stand in.
TRIM = ("silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.03,"
        "areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.06,areverse")
EQ = ("highpass=f=80,equalizer=f=250:t=q:w=1:g=-1.5,equalizer=f=3200:t=q:w=1.2:g=1.5,"
      "acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120:makeup=2")
ROOM = "aecho=0.9:0.85:23|37:0.07|0.05"          # small hard room: the world inside the shell
NARR = ("highpass=f=70,lowshelf=f=130:g=1.5,equalizer=f=3000:t=q:w=1.2:g=1,"
        "acompressor=threshold=-22dB:ratio=3:attack=10:release=150:makeup=2")   # warm, close, outside the world
PA = ("highpass=f=320,lowpass=f=4200,equalizer=f=1800:t=q:w=1:g=5,"
      "asoftclip=type=tanh:threshold=0.6,aecho=0.9:0.7:95|170:0.22|0.10")
TEMPO = {"s6_bloop_attack": 0.9}                  # a touch slower so it lands on first listen
GAPS = {"s6_volt_relax": [(1.23, 0.75)], "s4_volt_notourjob": [(1.35, 0.5)]}   # (seconds into the take, extra pause)


def run(args):
    subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-y"] + args, check=True)


def loud(path):
    r = subprocess.run([FF, "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    return float(m[-1])


def shift(src, dst, semis=0.0, extra="", tempo=1.0, base=None):
    af = f"aresample=48000,{TRIM}"
    if semis:
        af += f",rubberband=pitch={ST(semis):.5f}:pitchq=quality:formant=preserved"
    if tempo != 1.0:
        af += f",atempo={tempo}"
    af += "," + (base or EQ)
    if extra:
        af += "," + extra
    run(["-i", src, "-af", af, "-ac", "1", "-ar", "48000", dst])


def add_gaps(path, gaps):
    """insert silence at natural pauses (comic timing) without touching the words."""
    import numpy as np
    from scipy.io import wavfile
    sr, x = wavfile.read(path)
    out, last = [], 0
    for t, extra in gaps:
        i = int(t * sr)
        out += [x[last:i], np.zeros(int(extra * sr), x.dtype)]
        last = i
    out.append(x[last:])
    wavfile.write(path, sr, np.concatenate(out))


def normalize(src, dst, target=-18.0):  # narrator sits 1 dB forward (see main)
    gain = target - loud(src)
    run(["-i", src, "-af", f"volume={gain:.2f}dB,alimiter=limit=0.89:level=false", "-ar", "48000", "-ac", "2", dst])


def chorus(line):
    # each take twice: detuned copies, small delays, spread across the stereo field
    parts, n = [], 0
    voices = [(0.0, 0.000, -0.55), (0.35, 0.021, 0.35), (-0.3, 0.034, 0.65), (0.2, 0.012, -0.25)]  # a crowd, not chipmunks
    for i, take in enumerate(line["takes"]):
        for j in range(2):
            semis, delay, pan = voices[(2 * i + j) % len(voices)]
            p = os.path.join(TMP, f"{line['id']}_{i}{j}.wav")
            shift(os.path.join(RAW, take + ".mp3"), p, semis)
            parts.append((p, delay, pan))
            n += 1
    inputs, chains, labels = [], [], []
    for k, (p, delay, pan) in enumerate(parts):
        inputs += ["-i", p]
        lg, rg = (1 - pan) / 2 ** 0.5, (1 + pan) / 2 ** 0.5
        chains.append(f"[{k}:a]adelay={int(delay * 1000)}|{int(delay * 1000)},"
                      f"pan=stereo|c0={lg:.3f}*c0|c1={rg:.3f}*c0[v{k}]")
        labels.append(f"[v{k}]")
    fc = ";".join(chains) + ";" + "".join(labels) + f"amix=inputs={n}:normalize=0,aecho=0.8:0.6:27|41:0.18|0.12[o]"
    dst = os.path.join(TMP, line["id"] + "_mix.wav")
    run(inputs + ["-filter_complex", fc, "-map", "[o]", "-ar", "48000", dst])
    return dst


def main():
    lines = json.load(open(os.path.join(HERE, "lines.json")))
    for line in lines:
        if line.get("fx") == "chorus":
            pre = chorus(line)
        else:
            pre = os.path.join(TMP, line["id"] + "_pre.wav")
            sp = line["speaker"]
            fx = PA if line.get("fx") == "pa" else ("" if sp == "NARRATOR" else ROOM)
            if line["id"] == "s6_volt_keepworking":
                fx += ",lowpass=f=2200"   # heard through the shell from outside
            shift(os.path.join(RAW, line["takes"][0] + ".mp3"), pre, 0.0, fx,
                  TEMPO.get(line["id"], 1.0), NARR if sp == "NARRATOR" else None)
            if line["id"] in GAPS:
                add_gaps(pre, GAPS[line["id"]])
        dst = os.path.join(OUT, line["id"] + ".wav")
        normalize(pre, dst, -17.0 if line['speaker'] == 'NARRATOR' else -18.0)
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", dst],
                                   capture_output=True, text=True).stdout)
        line["duration"] = round(dur, 3)
        print(f"{line['id']:22s} {dur:5.2f}s  {line['speaker']}")
    json.dump(lines, open(os.path.join(HERE, "lines_processed.json"), "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
