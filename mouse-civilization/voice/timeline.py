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
    {"n": 0, "name": "Hook: what if your mouse had a civilization inside?", "start": 0.0, "end": 12.6},
    {"n": 1, "name": "Positions!", "start": 12.6, "end": 17.9},
    {"n": 2, "name": "Sensor & Illumination", "start": 17.9, "end": 33.0},
    {"n": 3, "name": "Processing", "start": 33.0, "end": 44.1},
    {"n": 4, "name": "Click", "start": 44.1, "end": 55.3},
    {"n": 5, "name": "Communication", "start": 55.3, "end": 64.0},
    {"n": 6, "name": "Final chaos", "start": 64.0, "end": 83.0},
]
# line starts: each line has room to land; the hand's actions (blender/inputs.py) sit in the gaps
START = {
    "h_narrator": 0.35, "h_bloop_hold": 6.50, "h_worker_sky": 8.85, "h_volt_human": 10.45,
    "s1_volt_pa": 12.75, "s1_workers_positions": 15.60,
    "s2_zippy_light": 18.30, "s2_lumo_camera": 23.50, "s2_blue_pictures": 30.85,
    "s3_cortex_compare": 33.40, "s3_green_pixels": 37.10, "s3_cortex_move": 39.45,
    "s4_red_switch": 45.15, "s4_bloop_click": 46.15, "s4_volt_notourjob": 51.15,
    "s5_volt_report": 55.50, "s5_orange_sent": 61.40,
    "s6_volt_keepworking": 64.05, "s6_lumo_fast": 65.75, "s6_zippy_hold": 67.35, "s6_cortex_recalc": 71.00,
    "s6_bloop_attack": 74.70, "s6_volt_relax": 77.50,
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
