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
# semitones up per speaker: leaders a little, workers more (they are smaller)
PITCH = {"VOLT": 2.0, "LUMO": 3.0, "ZIPPY": 2.0, "CORTEX": 2.5, "BLOOP": 3.0,
         "BLUE WORKER": 4.5, "RED WORKER": 4.5}  # kept moderate so every line stays clear
TRIM = ("silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.03,"
        "areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.06,areverse")
EQ = "highpass=f=95,equalizer=f=3200:t=q:w=1.2:g=2.5,equalizer=f=250:t=q:w=1:g=-2"
PA = ("highpass=f=320,lowpass=f=4200,equalizer=f=1800:t=q:w=1:g=5,"
      "asoftclip=type=tanh:threshold=0.6,aecho=0.9:0.7:95|170:0.22|0.10")


def run(args):
    subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-y"] + args, check=True)


def loud(path):
    r = subprocess.run([FF, "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    return float(m[-1])


def shift(src, dst, semis, extra=""):
    ratio = ST(semis)
    af = f"aresample=48000,{TRIM},rubberband=pitch={ratio:.5f}:pitchq=quality:formant=shifted,{EQ}"
    if extra:
        af += "," + extra
    run(["-i", src, "-af", af, "-ac", "1", "-ar", "48000", dst])


def normalize(src, dst, target=-18.0):
    gain = target - loud(src)
    run(["-i", src, "-af", f"volume={gain:.2f}dB,alimiter=limit=0.89:level=false", "-ar", "48000", "-ac", "2", dst])


def chorus(line):
    # each take twice: detuned copies, small delays, spread across the stereo field
    parts, n = [], 0
    voices = [(4.2, 0.000, -0.55), (5.0, 0.021, 0.35), (4.6, 0.034, 0.65), (4.4, 0.012, -0.25)]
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
            shift(os.path.join(RAW, line["takes"][0] + ".mp3"), pre, PITCH[line["speaker"]],
                  PA if line.get("fx") == "pa" else "")
        dst = os.path.join(OUT, line["id"] + ".wav")
        normalize(pre, dst)
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", dst],
                                   capture_output=True, text=True).stdout)
        line["duration"] = round(dur, 3)
        print(f"{line['id']:22s} {dur:5.2f}s  {line['speaker']}")
    json.dump(lines, open(os.path.join(HERE, "lines_processed.json"), "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
