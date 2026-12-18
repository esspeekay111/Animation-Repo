"""The film's sound-effect library, generated with ElevenLabs sound effects (text to sound).

Each effect is a prompt and a length. A generated effect is kept in audio/el/<name>.mp3 and reused, so the
library is generated once; delete a file (or change its prompt) to generate it again.

    python3 audio/el_library.py          # generate whatever is missing

The ElevenLabs key is not stored here: the session's network proxy adds it to requests to api.elevenlabs.io.
"""
import json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(HERE, 'el')
FF = '/usr/local/bin/ffmpeg'

# name: (prompt, seconds)
PROMPTS = {
    # beds and loops
    'room': ("Quiet room tone in a calm home office, very soft air, no voices, no music", 10.0),
    'inside_hum': ("Low electrical hum inside a tiny electronic factory, soft coil whine, faint machinery, steady ambience, no music", 10.0),
    'crowd_feet': ("Dozens of tiny metal robot feet scurrying busily across a metal floor, miniature workers bustling", 6.0),
    'keyboards': ("Many tiny miniature keyboards typing very fast, little keys clicking", 5.0),
    'glide': ("A computer mouse sliding back and forth across a wooden desk, soft felt feet gliding, close-up, no clicks", 8.0),
    'rattle': ("A plastic computer mouse being shaken and slammed rapidly around a wooden desk during frantic gaming, plastic rattling", 5.0),
    # transitions and the hook
    'whoosh_fast': ("Quick cinematic whoosh transition", 1.0),
    'whoosh_slow': ("Slow airy cinematic whoosh, camera pushing in", 2.0),
    'servo': ("Small mechanical servo whirring upward, rising pitch", 0.7),
    'click_giant': ("A gigantic mechanical switch clicking like a huge industrial machine slamming shut, deep metallic clunk echoing in a big hall", 2.5),
    'quake': ("Short earthquake rumble in a metal workshop, metal parts rattling and settling, debris falling", 3.5),
    'tumble': ("Several tiny metal robots tumbling and falling onto a metal floor", 1.5),
    'alarm': ("Electronic warning alarm beeping rapidly", 2.0),
    'spring_back': ("A plastic button springing back up with a soft clack", 0.7),
    # the mouse
    'click_real': ("A single computer mouse button click, close-up, crisp, nothing else", 0.5),
    'click_inside': ("A single heavy mechanical switch click with a metallic thump, like a large industrial button", 1.0),
    'creak': ("A plastic button slowly pressed down, creaking under pressure", 1.6),
    'snap': ("A tiny metal spring leaf snapping shut, small sharp metallic snap", 0.5),
    'stop_thud': ("A plastic computer mouse stopping abruptly on a wooden desk, a soft thud", 0.6),
    'final_click': ("A single silly cartoon click followed by a springy boing wobble", 1.2),
    # light and electronics
    'led_rise': ("Soft electric power-up hum rising, a small light turning on", 2.0),
    'shimmer': ("Glassy soft light shimmer, gentle sparkle", 1.5),
    'blip': ("A single soft short electronic blip, user interface beep", 0.5),
    'tick': ("A very short soft digital tick", 0.5),
    'chirp': ("A quick rising digital data chirp", 0.5),
    'ping': ("A short soft digital ping notification", 0.5),
    'ding': ("A pleasant short confirmation chime, success notification", 1.2),
    'select': ("A soft computer desktop icon select click", 0.5),
    'zap': ("A retro arcade laser zap", 0.5),
    'cable_zip': ("A fast electric zap traveling along a wire", 0.6),
}


def path(name):
    return os.path.join(LIB, name + '.mp3')


def generate(name):
    text, secs = PROMPTS[name]
    os.makedirs(LIB, exist_ok=True)
    body = json.dumps({'text': text, 'duration_seconds': secs, 'prompt_influence': 0.6})
    dst = path(name)
    r = subprocess.run(['curl', '-s', '-o', dst + '.part', '-w', '%{http_code}', '-X', 'POST',
                        'https://api.elevenlabs.io/v1/sound-generation', '-H', 'xi-api-key: proxy-injected',
                        '-H', 'Content-Type: application/json', '--data-binary', body], capture_output=True, text=True)
    if r.stdout.strip() != '200':
        msg = open(dst + '.part', 'rb').read()[:300] if os.path.exists(dst + '.part') else b''
        if os.path.exists(dst + '.part'):
            os.remove(dst + '.part')
        raise RuntimeError(f'{name}: HTTP {r.stdout.strip()} {msg!r}')
    os.replace(dst + '.part', dst)


def load(name, sr=48000, trim=True):
    """the effect as float32 stereo at `sr` (leading silence trimmed, so it starts on its placement time)."""
    import numpy as np
    if not os.path.exists(path(name)):
        generate(name)
    af = 'silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.005' if trim else 'anull'
    raw = subprocess.run([FF, '-v', 'error', '-i', path(name), '-af', af, '-ac', '2', '-ar', str(sr), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)
    pk = np.abs(x).max()
    return x / pk if pk > 0 else x


if __name__ == '__main__':
    todo = [n for n in PROMPTS if not os.path.exists(path(n))]
    for n in todo:
        try:
            generate(n)
            print('generated', n, flush=True)
        except RuntimeError as e:
            print('FAILED', e, flush=True)
            sys.exit(1)
    print(len(PROMPTS), 'effects in the library;', len(todo), 'generated now')
