"""Place the finished lines on the film's timeline.

Writes dialogue.json (start/end per line, scene windows) and
dialogue_preview.wav / .mp3 (all lines mixed, for listening to the cast).
Every shot in the film is timed from dialogue.json.
"""
import json, os, subprocess
import numpy as np
from scipy.io import wavfile

HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 24

# scene windows (seconds) and line starts, tuned by ear for pacing
SCENES = [
    {"n": 1, "name": "Hidden civilization reveal", "start": 0.0, "end": 8.6},
    {"n": 2, "name": "Sensor & Illumination", "start": 8.6, "end": 21.0},
    {"n": 3, "name": "Processing", "start": 21.0, "end": 32.3},
    {"n": 4, "name": "Click", "start": 32.3, "end": 45.0},
    {"n": 5, "name": "Communication", "start": 45.0, "end": 54.2},
    {"n": 6, "name": "Final chaos", "start": 54.2, "end": 67.6},
]
# line starts: each line has room to land; the hand's actions (blender/inputs.py) sit in the gaps
START = {
    "s1_volt_pa": 2.35, "s1_workers_positions": 6.30,
    "s2_zippy_light": 9.00, "s2_lumo_camera": 14.40, "s2_blue_pictures": 18.95,
    "s3_cortex_compare": 21.35, "s3_green_pixels": 25.15, "s3_cortex_move": 27.45,
    "s4_red_switch": 33.25, "s4_bloop_click": 34.20, "s4_volt_notourjob": 40.00,
    "s5_volt_report": 45.30, "s5_orange_sent": 51.50,
    "s6_lumo_fast": 55.40, "s6_zippy_hold": 56.90, "s6_cortex_recalc": 58.00,
    "s6_bloop_attack": 59.10, "s6_volt_relax": 62.05,
}


def main():
    lines = json.load(open(os.path.join(HERE, "lines_processed.json")))
    total = SCENES[-1]["end"]
    sr = 48000
    mix = np.zeros((int(total * sr) + sr, 2), np.float32)
    out = []
    for ln in lines:
        s = START[ln["id"]]
        rate, x = wavfile.read(os.path.join(HERE, "lines", ln["id"] + ".wav"))
        x = x.astype(np.float32)
        if x.dtype != np.float32 or np.abs(x).max() > 2:
            x = x / 32768.0
        if x.ndim == 1:
            x = np.stack([x, x], 1)
        i = int(s * sr)
        mix[i:i + len(x)] += x
        e = s + len(x) / sr
        out.append({**ln, "start": round(s, 3), "end": round(e, 3),
                    "start_frame": int(round(s * FPS)), "end_frame": int(round(e * FPS))})
    # overlap report (there should be none)
    for a, b in zip(out, out[1:]):
        if b["start"] < a["end"]:
            print(f"overlap {a['id']} -> {b['id']}: {a['end'] - b['start']:.2f}s")
    json.dump({"fps": FPS, "duration": total, "scenes": SCENES, "lines": out},
              open(os.path.join(HERE, "dialogue.json"), "w"), indent=1, ensure_ascii=False)
    peak = np.abs(mix).max()
    mix = mix[: int(total * sr)] * (0.89 / peak if peak > 0.89 else 1.0)
    wav = os.path.join(HERE, "dialogue_preview.wav")
    wavfile.write(wav, sr, (mix * 32767).astype(np.int16))
    subprocess.run(["/usr/local/bin/ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", wav,
                    "-b:a", "192k", os.path.join(HERE, "dialogue_preview.mp3")], check=True)
    for ln in out:
        print(f"{ln['start']:6.2f}-{ln['end']:6.2f}  {ln['speaker']:14s} {ln['text']}")


if __name__ == "__main__":
    main()
