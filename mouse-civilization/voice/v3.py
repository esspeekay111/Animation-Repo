"""Voices (draft 5: the Tamil narration): from raw recordings to finished lines and the film's timeline.

Raw takes go in voice/raw_v3/<line id>.<mp3|wav|m4a|flac> (any source: a TTS voice, a recording, an actor).
'EVERYONE' lines may have several files, <line id>__1.mp3, <line id>__2.mp3, ... layered into one crowd.

    python3 voice/v3.py process     # trim, EQ, level -> voice/lines_v3/<id>.wav + lines_processed.json (with sentence timings)
    python3 voice/v3.py assemble    # (after process) the film re-times itself from the real lengths (beats.py):
                                    # dialogue_v3.wav on the new timeline + envelopes.json for the mouths
No pitch shifting, no character filters: natural voices, cleaned the way a dialogue editor would.
"""
import glob, json, os, re, subprocess, sys
import numpy as np

FF = '/usr/local/bin/ffmpeg'
HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, 'raw_v3')
OUT = os.path.join(HERE, 'lines_v3')
sys.path.insert(0, os.path.join(HERE, '..', 'blender'))
SR = 48000

TRIM = ("silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.03,"
        "areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.08,areverse")
EQ = ("highpass=f=80,equalizer=f=250:t=q:w=1:g=-1.5,equalizer=f=3200:t=q:w=1.2:g=1.5,"
      "acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120:makeup=2")
ROOM = "aecho=0.9:0.85:23|37:0.06|0.04"           # a hint of the small hard room inside the shell
NARR = ("highpass=f=70,lowshelf=f=130:g=1.5,equalizer=f=3000:t=q:w=1.2:g=1,"
        "acompressor=threshold=-22dB:ratio=3:attack=10:release=150:makeup=2")   # warm, close, outside the world
TARGET = {'NARRATOR': -17.0}                      # LUFS per line; everyone else -18


def run(args):
    subprocess.run([FF, '-hide_banner', '-loglevel', 'error', '-y'] + args, check=True)


def loud(path):
    r = subprocess.run([FF, '-hide_banner', '-nostats', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-'],
                       capture_output=True, text=True)
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r.stderr)[-1])


def dur(path):
    r = subprocess.run(['/usr/local/bin/ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path],
                       capture_output=True, text=True)
    return float(r.stdout.strip())


def speech_segments(path, gap=0.3):
    """[start, end] of each stretch of speech between pauses of `gap` s or more (one per sentence, usually)."""
    r = subprocess.run([FF, '-hide_banner', '-nostats', '-i', path, '-af', f'silencedetect=noise=-38dB:d={gap}', '-f', 'null', '-'],
                       capture_output=True, text=True)
    st = [float(x) for x in re.findall(r'silence_start: ([\d.]+)', r.stderr)]
    en = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', r.stderr)]
    d = dur(path)
    segs, t = [], 0.0
    for a, b in zip(st, en):
        if a > t + 0.05:
            segs.append([round(t, 3), round(a, 3)])
        t = b
    if d > t + 0.05:
        segs.append([round(t, 3), round(d, 3)])
    return segs


def takes(line_id):
    # <id>.ext, or <id>__<role>.ext for a group line; alternative takes (<id>_alt1.ext) wait until one is chosen
    return sorted(f for f in glob.glob(os.path.join(RAW, line_id + '*')) if re.search(r'\.(mp3|wav|m4a|flac|ogg)$', f)
                  and re.fullmatch(re.escape(line_id) + r'(__[\w-]+)?', os.path.splitext(os.path.basename(f))[0])
                  and not re.search(r'_alt\d+$', os.path.splitext(os.path.basename(f))[0]))


def process():
    import beats as B
    os.makedirs(OUT, exist_ok=True)
    out = []
    for i, sc, sp, tx, _ in B.LINES:
        files = takes(i)
        if not files:
            print('missing', i)
            continue
        chain = f"aresample={SR},{TRIM}," + (NARR if sp == 'NARRATOR' else EQ + ',' + ROOM)
        dst = os.path.join(OUT, i + '.wav')
        if len(files) == 1:
            run(['-i', files[0], '-af', chain, '-ac', '1', '-ar', str(SR), dst])
        else:   # a crowd: every take layered, slightly offset and spread
            parts = []
            for k, f in enumerate(files):
                p = os.path.join(OUT, f'{i}__{k}.wav')
                run(['-i', f, '-af', chain + f',adelay={int(k * 23)}', '-ac', '1', '-ar', str(SR), p])
                parts.append(p)
            ins = sum([['-i', p] for p in parts], [])
            run(ins + ['-filter_complex', f'amix=inputs={len(parts)}:normalize=0', '-ac', '1', '-ar', str(SR), dst])
            for p in parts:
                os.remove(p)
        g = TARGET.get(sp, -18.0) - loud(dst)
        tmp = dst + '.tmp.wav'
        run(['-i', dst, '-af', f'volume={g:.2f}dB,alimiter=limit=0.89:attack=2:release=40', '-ar', str(SR), tmp])
        os.replace(tmp, dst)
        out.append({'id': i, 'scene': sc, 'speaker': sp, 'text': tx, 'draft': B.DRAFT, 'duration': round(dur(dst), 3),
                    'segments': speech_segments(dst)})
        print(f'{i:16s} {sp:13s} {out[-1]["duration"]:5.2f}s  sentences {out[-1]["segments"]}')
    json.dump(out, open(os.path.join(HERE, 'lines_processed.json'), 'w'), indent=1, ensure_ascii=False)


def assemble():
    import beats as B
    from scipy.io import wavfile
    n = int((B.DURATION + 1) * SR)
    mix = np.zeros(n, np.float32)
    fps = B.FPS
    nf = int((B.DURATION + 1) * fps)
    env = {'draft': B.DRAFT, 'fps': fps}
    for i in B.START:
        p = os.path.join(OUT, i + '.wav')
        if not os.path.exists(p):
            continue
        sr, x = wavfile.read(p)
        x = x.astype(np.float32)
        if x.dtype.kind == 'i' or np.abs(x).max() > 2:
            x = x / 32768.0
        if x.ndim > 1:
            x = x.mean(1)
        s = int(B.START[i] * SR)
        mix[s:s + len(x)] += x[: max(0, n - s)]
        hop = SR // fps
        rms = np.array([np.sqrt(np.mean(x[k * hop:(k + 1) * hop] ** 2)) for k in range(len(x) // hop)])
        o = np.clip((20 * np.log10(rms + 1e-6) + 42) / 28, 0, 1)
        o = np.convolve(o, [0.25, 0.5, 0.25], mode='same')
        a = np.zeros(nf)
        f0 = int(round(B.START[i] * fps))
        a[f0:f0 + len(o)] = o[: max(0, nf - f0)]
        env['line:' + i] = [round(float(v), 3) for v in a]
    for i, j in zip(list(B.START), list(B.START)[1:]):
        if B.START[j] < B.END[i] - 1e-3:
            print('overlap', i, j)
    peak = np.abs(mix).max()
    mix = mix * (0.89 / peak if peak > 0.89 else 1.0)
    wavfile.write(os.path.join(HERE, 'dialogue_v3.wav'), SR, np.stack([mix, mix], 1).astype(np.float32))
    json.dump(env, open(os.path.join(HERE, 'envelopes.json'), 'w'))
    print('dialogue_v3.wav', round(n / SR, 1), 's; film', B.DURATION, 's')


if __name__ == '__main__':
    {'process': process, 'assemble': assemble}[sys.argv[1]]()
