# Shot list for "The Civilization Inside Your Mouse": cameras, leader staging and per-frame events.
# Timeline in seconds (24 fps), locked to voice/dialogue.json. What the hand does comes from inputs.py,
# and every department, light, packet and camera jolt reacts to it.
import json, math, os
import bpy
from mathutils import Vector
import chars
import world as Wd
import inputs as I

D = math.radians
FPS = 24
VOICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'voice')
ENV = json.load(open(os.path.join(VOICE, 'envelopes.json')))

S, L, M_, SW, U, T = Wd.SENSOR, Wd.LED, Wd.MCU, Wd.SW_L, Wd.USB, Wd.TOWER
HOME = {  # where each leader works (feet), and facing (rot z)
    'lumo': ((S[0] - 2.5, S[1] - 2.8, Wd.SENSOR_TOP), 0.3),
    'zippy': ((L[0] + 0.3, L[1] - 2.1, 1.8), 0.0),
    'cortex': ((M_[0], M_[1] - 1.0, 4.5), 0.0),
    'bloop': ((SW[0] + 1.6, SW[1] - 1.8, Wd.SW_TOP), -0.4),
    'volt': ((T[0] - 0.2, T[1] - 0.7, 2.52), 0.5),
}
SPEAKER = {'lumo': 'LUMO', 'zippy': 'ZIPPY', 'cortex': 'CORTEX', 'bloop': 'BLOOP', 'volt': 'VOLT'}
CROWD = None          # set by render.py: tracking shots follow real workers
PICTURES = I.picture_times()
REPORTS = I.report_times()


def env(key, t):
    a = ENV.get(key)
    if not a:
        return 0.0
    f = t * FPS
    i = int(f)
    if i < 0 or i + 1 >= len(a):
        return 0.0
    return a[i] + (a[i + 1] - a[i]) * (f - i)


def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def lerp(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def wobble(t, seed, f=1.0):
    return math.sin(t * f * 2.3 + seed) * 0.5 + math.sin(t * f * 3.9 + seed * 2.1) * 0.3 + math.sin(t * f * 7.3 + seed * 0.7) * 0.2


# ------------------------------------------------------------------ shots
# cam: keys (fraction of shot, location, target, lens); fstop; focus: point or leader name
# ext: outside the mouse (camera rides along with the mouse, the desk slides under it)
# follow: (dept, n, offset, look) tracks the n-th runner of a department
SHOTS = [
    # 1 · Hand on the mouse
    dict(id='1A', start=0.0, end=2.4, ext=True, cam=[(0, (-78, 100, 26), (-10, 24, 12), 48), (1, (-70, 92, 24), (-11, 26, 14), 52)],
         fstop=4.0, focus=(-12, 32, 22), key=2.05, note='Outside: a fingertip lands on the mouse'),
    dict(id='1B', start=2.4, end=4.6, cam=[(0, (-2, -24, 22), (-3, -2, 0), 16), (1, (-5, -21, 16), (-6, -3, 1), 17)],
         fstop=2.8, focus=(-5, -5, 0), note='Inside: the whole city scrambles awake'),
    dict(id='1B2', start=4.6, end=6.2, cam=[(0, (13.0, -12.6, 4.7), (16.6, -6.9, 3.1), 30), (1, (13.4, -12.1, 4.5), (16.6, -6.9, 3.1), 32)],
         fstop=2.0, focus='volt', leaders=['volt'], note='Volt on the PA: "All departments, positions!"'),
    dict(id='1C', start=6.2, end=8.6, follow=('sensor', 0, (-2.6, -3.6, 1.9), (0.6, 0.9, 0.35)), lens=30,
         fstop=2.0, note='Tracking a runner: "Positions! Positions!"'),
    # 2 · Light and camera
    dict(id='2A', start=8.6, end=11.0, cam=[(0, (-3.4, -11.2, 3.0), (-4.8, -7.4, 2.6), 35), (1, (-3.6, -10.6, 2.95), (-4.8, -7.4, 2.6), 35)],
         fstop=1.4, focus='zippy', leaders=['zippy'], note='Zippy throws the light switch'),
    dict(id='2A2', start=11.0, end=13.2, cam=[(0, (1.2, -12.0, 1.7), (-2.2, -8.2, 1.0), 28), (1, (0.6, -11.5, 1.6), (-2.2, -8.2, 1.0), 28)],
         fstop=2.0, focus=(-1.8, -8.5, 1.0), note='The mirror crew keeps the light low'),
    dict(id='X1', start=13.2, end=14.4, ext=True, cam=[(0, (-115, 10, 2), (0, 18, 4), 55), (1, (-112, 6, 2), (0, 18, 4), 55)],
         fstop=5.6, focus=(-40, 18, 4), note='Outside: the hand starts gliding the mouse'),
    dict(id='2B', start=14.4, end=16.5, cam=[(0, (-0.3, -6.4, 3.4), (0.6, -3.6, 3.3), 35), (1, (-0.7, -7.2, 3.6), (0.7, -3.4, 3.4), 33)],
         fstop=1.6, focus='lumo', leaders=['lumo'], note='Lumo: "Camera rolling!"'),
    dict(id='2B2', start=16.5, end=18.9, cam=[(0, (2.0, -4.8, 4.6), (3.3, 2.2, 5.6), 30), (1, (2.3, -4.3, 4.8), (3.3, 2.2, 5.7), 32)],
         fstop=2.8, focus=(3.3, 2.0, 5.8), leaders=['lumo'], note='The projection: wood grain, a crumb, next picture'),
    dict(id='2C', start=18.9, end=21.0, follow=('sensor', 'tile', (2.4, -2.2, 1.6), (-1.2, -0.2, 0.4)), lens=28,
         fstop=2.0, note='A picture runner sprints along the conveyor to Processing'),
    # 3 · Processing
    dict(id='3A', start=21.0, end=25.1, cam=[(0, (-8.5, -23, 8.5), (-18, -7, 3.2), 26), (1, (-13.0, -16.5, 6.6), (-18, -7.2, 4.6), 30)],
         fstop=2.8, focus=(-18, -9, 3), leaders=['cortex'], note='Processing centre, Cortex compares pictures'),
    dict(id='3B', start=25.1, end=27.4, cam=[(0, (-19.1, -16.3, 1.45), (-18, -13.2, 0.85), 32), (1, (-18.9, -15.9, 1.4), (-18, -13.2, 0.85), 32)],
         fstop=1.4, focus=(-18, -14.0, 0.7), note='Green workers: "Three pixels left! One pixel up!"'),
    dict(id='3C', start=27.4, end=31.2, cam=[(0, (-16.9, -11.9, 5.6), (-18, -8, 5.4), 35), (1, (-17.2, -11.3, 5.6), (-18, -8, 5.4), 35)],
         fstop=1.4, focus='cortex', leaders=['cortex'], note='Cortex: "Volt, move the cursor!"'),
    dict(id='3D', start=31.2, end=32.2, cam=[(0, (12.9, -8.9, 2.3), (16.2, -12.2, 0.9), 26), (1, (13.1, -9.2, 2.2), (16.2, -12.2, 0.9), 27)],
         fstop=2.2, focus=(15.4, -11.0, 0.8), note='A result slip lands at the packing table; a report goes out'),
    # 4 · Click
    dict(id='X2', start=32.2, end=32.85, ext=True, cam=[(0, (-62, 22, 38), (-14, 33, 28), 62), (1, (-60, 23, 37), (-14, 33, 28), 64)],
         fstop=4.0, focus=(-14, 33, 29), note='Outside: the finger presses the button'),
    dict(id='4A', start=32.85, end=34.2, cam=[(0, (-6.0, 3.6, 9.4), (-12, 10.6, 7.2), 24), (1, (-6.3, 3.9, 9.2), (-12, 10.6, 7.2), 24)],
         fstop=2.4, focus=(-12, 10, 7), mode='brace_click', leaders=['bloop'], note='CLICK: the button slams the switch'),
    dict(id='4B', start=34.2, end=35.9, cam=[(0, (-8.2, 5.7, 7.9), (-9.5, 9.2, 7.3), 35), (1, (-8.4, 6.0, 7.85), (-9.5, 9.2, 7.3), 35)],
         fstop=1.4, focus='bloop', leaders=['bloop'], note='Bloop: "CLICK! Click confirmed!"'),
    dict(id='4B2', start=35.9, end=36.5, cam=[(0, (-6.4, 4.2, 9.0), (-12.6, 10.8, 7.4), 40), (1, (-6.5, 4.3, 9.0), (-12.6, 10.8, 7.4), 40)],
         fstop=2.8, focus=(-12.5, 10.5, 7.2), leaders=['bloop'], note='...and the switch slams again'),
    dict(id='4B3', start=36.5, end=39.8, cam=[(0, (-7.4, 6.6, 7.6), (-9.4, 9.2, 7.25), 42), (1, (-7.6, 6.9, 7.55), (-9.4, 9.2, 7.25), 44)],
         fstop=1.4, focus='bloop', leaders=['bloop'], note='Bloop: "Wait, was that a double-click?!"'),
    dict(id='4C', start=39.8, end=42.4, cam=[(0, (15.6, -9.9, 3.7), (16.8, -6.7, 3.4), 40), (1, (15.8, -9.4, 3.6), (16.8, -6.7, 3.4), 40)],
         fstop=1.4, focus='volt', leaders=['volt'], note='Volt, calm: "Not our job, Bloop."'),
    dict(id='4C2', start=42.4, end=45.0, cam=[(0, (18.7, -4.4, 4.3), (9.5, -15.5, 1.2), 26), (1, (18.5, -4.8, 4.2), (9.5, -15.5, 1.2), 27)],
         fstop=2.8, focus=(10.5, -14.0, 1.5), leaders=['volt'], note='"The computer decides that." Reports start flowing again'),
    # 5 · Communication
    dict(id='5A', start=45.0, end=48.9, cam=[(0, (24, -22, 7), (12, -11, 1.5), 22), (1, (21.5, -17.5, 5.6), (14.5, -11.5, 1.6), 24)],
         fstop=2.8, focus=(15, -12, 1), leaders=['volt'], note='Comms floor: packing reports, carriers sprinting'),
    dict(id='5A2', start=48.9, end=51.4, cam=[(0, (19.6, -12.8, 4.4), (16.4, -7.6, 3.0), 30), (1, (19.2, -12.0, 4.2), (16.5, -7.4, 3.1), 34)],
         fstop=2.4, focus='volt', leaders=['volt'], note='Volt: "Hundreds of times a second, people!"'),
    dict(id='5B', start=51.4, end=54.2, cam=[(0, (5.5, -27, 3.2), (9.5, -14, 1.2), 24), (1, (6.0, -25.5, 3.0), (9.5, -14, 1.4), 24)],
         fstop=2.0, focus=(9, -17, 1), mode='cheer_comms', note='"Report sent! Report sent!"'),
    # 6 · The hand goes wild, then stops dead
    dict(id='X3', start=54.2, end=55.3, ext=True, cam=[(0, (-40, -150, 95), (0, 10, 8), 40), (1, (-38, -146, 93), (0, 10, 8), 42)],
         fstop=5.6, focus=(0, 10, 10), lag=0.07, note='Outside: the hand whips the mouse in circles'),
    dict(id='6A', start=55.3, end=56.8, cam=[(0, (1.5, -6.7, 3.7), (0.5, -3.75, 3.3), 35), (1, (1.4, -6.4, 3.7), (0.5, -3.75, 3.3), 35)],
         fstop=1.4, focus='lumo', shake=1.0, leaders=['lumo'], note='Lumo: "Pictures changing too fast!"'),
    dict(id='6B', start=56.8, end=57.9, cam=[(0, (-3.9, -9.8, 2.6), (-4.7, -7.5, 2.5), 35), (1, (-3.9, -9.6, 2.6), (-4.7, -7.5, 2.5), 35)],
         fstop=1.4, focus='zippy', shake=1.0, leaders=['zippy'], note='Zippy: "Hold that light!"'),
    dict(id='6C', start=57.9, end=59.0, cam=[(0, (-17.1, -10.8, 5.5), (-18, -8, 5.3), 35), (1, (-17.1, -10.6, 5.5), (-18, -8, 5.3), 35)],
         fstop=1.4, focus='cortex', shake=1.0, leaders=['cortex'], note='Cortex: "Recalculating!"'),
    dict(id='6D', start=59.0, end=61.0, cam=[(0, (-8.3, 5.9, 7.9), (-9.5, 9.2, 7.3), 32), (1, (-8.4, 6.1, 7.9), (-9.5, 9.2, 7.3), 32)],
         fstop=1.4, focus='bloop', shake=1.2, leaders=['bloop'], note='Rapid clicks. Bloop: "Are we under attack?!"'),
    dict(id='X4', start=61.0, end=61.7, ext=True, cam=[(0, (-30, -120, 70), (0, 10, 8), 46), (1, (-30, -119, 70), (0, 10, 8), 46)],
         fstop=5.6, focus=(0, 10, 10), lag=0.07, note='Outside: the hand stops dead'),
    dict(id='6E', start=61.7, end=63.0, cam=[(0, (15.3, -10.2, 3.6), (16.8, -6.7, 3.3), 42), (1, (15.4, -10.0, 3.6), (16.8, -6.7, 3.3), 42)],
         fstop=1.4, focus='volt', leaders=['volt'], note='Volt sips: "Relax, everyone."'),
    dict(id='6E2', start=63.0, end=64.4, cam=[(0, (-5, -21, 16), (-6, -3, 1), 17), (1, (-5.4, -20.2, 15.2), (-6, -3, 1), 17)],
         fstop=2.8, focus=(-5, -5, 0), note='The whole city settles back into place'),
    dict(id='6E3', start=64.4, end=67.6, cam=[(0, (15.6, -9.6, 3.55), (16.8, -6.7, 3.35), 46), (1, (15.8, -9.2, 3.5), (16.8, -6.7, 3.35), 50)],
         fstop=1.4, focus='volt', leaders=['volt'], note='Volt: "He just lost the cursor again." Sip.'),
]


def shot_at(t):
    for s in SHOTS:
        if s['start'] <= t < s['end']:
            return s
    return SHOTS[-1]


def key_time(s):
    """storyboard frame: a speaking moment near the middle of the shot."""
    return s.get('key', s['start'] + (s['end'] - s['start']) * 0.55)


def leader_shake(n, t):
    """(hop, alert) for a leader at home: Bloop rides the switch."""
    import crowd
    (x, y, _), _ = HOME[n]
    return crowd.shake_at(x, y, t, on_switch=(n == 'bloop'))


# ------------------------------------------------------------------ cast
class Cast:
    def __init__(self, W):
        self.W = W
        self.L = {}
        mouth = chars.MOUTH()
        for n, (loc, rz) in HOME.items():
            r, J = chars.make_leader(n)
            r.location = loc
            r.rotation_euler = (0, 0, rz)
            # a dark opening inside the mouth that grows with the voice
            talk = chars.sphere(0.07, (0, -0.012, 0.0), mouth, J['mouth'], scale=(1.15, 0.4, 0.05))
            J['talk'] = talk
            self.L[n] = (r, J)
        # Volt's coffee cup (scene 6)
        r, J = self.L['volt']
        cup = Wd.cyl(0.07, 0.13, (0, 0, 0), Wd.mat('Cup', (0.92, 0.92, 0.9), rough=0.3, coat=0.5), verts=24, name='Cup')
        Wd.torus(0.04, 0.012, (0.08, 0, 0.0), Wd.mat('CupH', (0.92, 0.92, 0.9), rough=0.3), rot=(D(90), 0, 0), parent=cup)
        Wd.cyl(0.062, 0.01, (0, 0, 0.055), Wd.mat('Coffee', (0.06, 0.025, 0.01), rough=0.1), verts=24, parent=cup)
        cup.parent = J['hand-1']
        cup.location = (0, -0.02, -0.02)
        cup.hide_render = True
        self.cup = cup

    def update(self, t, shot):
        pr = I.pressure(t)
        for n, (r, J) in self.L.items():
            loc, rz = HOME[n]
            r.location = loc
            r.rotation_euler = (0, 0, rz)
            for k, o in J.items():
                if isinstance(o, bpy.types.Object) and k not in ('root', 'talk') and not k.startswith('brow') and not k.startswith('lid'):
                    o.rotation_euler = (0, 0, 0)
            seed = hash(n) % 17
            chars.pose(J, chars.STANCE)
            e = env(SPEAKER[n], t)
            hop, alert = leader_shake(n, t)
            if n == 'volt':          # Volt does not flinch
                hop, alert = hop * 0.3, alert * 0.25
            # breathing, idle sway, antennae (snap up and quiver when a click thumps through)
            J['spine'].rotation_euler = (0.03 * wobble(t, seed, 0.4), 0, 0.04 * wobble(t, seed + 1, 0.3))
            J['head'].rotation_euler = (0.06 * wobble(t, seed + 2, 0.5) - 0.12 * e, 0, 0.12 * wobble(t, seed + 3, 0.3))
            for i, a in enumerate(J['antennae']):
                q = alert * 0.25 * math.sin(t * 40 + i * 1.7)
                a.rotation_euler = (0.1 * wobble(t, seed + i, 1.2 + 2 * pr) - 0.35 * alert + q,
                                    0.1 * wobble(t, seed + 5 + i, 0.8 + 2 * pr) + (0.15 if i else -0.15) * alert, 0)
            J['talk'].scale = (1.15, 0.4, 0.05 + 0.95 * e)
            r.location = (loc[0], loc[1], loc[2] + hop)
            # blink every ~3 s, and on every click
            ph = (t + seed * 0.37) % 3.1
            blink = 1.0 if ph < 0.12 or 0.6 < alert < 0.85 else 0.0  # a startled blink just after the thump
            for lid in J.get('lids', []):
                base = -55 * J['spec'].get('lids', 0.0) * -1
                lid.rotation_euler = (D(base + 60 * blink), 0, 0)
            # arms: hold the prop, gesture while talking
            g = 0.25 * e * (1 + math.sin(t * 5 + seed))
            if n == 'lumo':
                chars.pose(J, chars.HOLD_FRONT)
                # every new picture: a quick look at it (head snaps up to the projection)
                look = 0.0
                for p in PICTURES:
                    if p <= t < p + 0.25:
                        look = max(look, 1 - (t - p) / 0.25)
                h = J['head'].rotation_euler
                J['head'].rotation_euler = (h[0] - 0.12 * look, h[1], h[2] + 0.05 * look)
                if 14.6 < t < 16.4:  # camera up to his lens eyes
                    k = smooth((t - 14.6) / 0.25) * (1 - smooth((t - 16.15) / 0.25))
                    J['shoulder-1'].rotation_euler = lerp(J['shoulder-1'].rotation_euler, (D(-95), D(5), 0), k)
                    J['elbow-1'].rotation_euler = lerp(J['elbow-1'].rotation_euler, (D(-75), 0, 0), k)
                if 16.5 < t < 18.9:  # points at each picture as he names it
                    J['shoulder1'].rotation_euler = (D(-120), D(-20), 0)
                    J['elbow1'].rotation_euler = (D(-10), 0, 0)
            elif n == 'zippy':
                up = smooth((t - 8.9) / 0.25)
                J['shoulder1'].rotation_euler = lerp((D(-40), D(-10), 0), (D(-20), D(-150), 0), up)
                J['elbow1'].rotation_euler = lerp((D(-60), 0, 0), (0, D(-20), 0), up)
                J['shoulder-1'].rotation_euler = (D(-20) - g, D(25), 0)
                J['elbow-1'].rotation_euler = (D(-40) - g, 0, 0)
            elif n == 'cortex':
                chars.pose(J, chars.HOLD_FRONT)
                if 29.5 < t < 31.4:  # "Volt, move the cursor!" — points with his free hand
                    k = smooth((t - 29.5) / 0.25)
                    J['shoulder1'].rotation_euler = lerp(J['shoulder1'].rotation_euler, (D(-100), D(-30), 0), k)
                    J['elbow1'].rotation_euler = (D(-5), 0, 0)
            elif n == 'bloop':
                # wound up by every click: arms fly up at the thump, then flap; wilder with each rapid click
                f = max(alert, 0.35 + 0.65 * I.frantic_click(t), 0.3 * e)
                q = t * (6 + 6 * f)
                J['shoulder1'].rotation_euler = (D(-90) + 0.9 * f * math.sin(q), D(-40) + 0.4 * math.sin(q * 1.3), 0)
                J['elbow1'].rotation_euler = (D(-50) + 0.5 * math.sin(q * 1.7), 0, 0)
                J['shoulder-1'].rotation_euler = (D(-120) + 0.7 * f * math.sin(q * 1.1 + 1), D(50), 0)
                J['elbow-1'].rotation_euler = (D(-70), 0, 0)
                J['spine'].rotation_euler = (0.08 * math.sin(q * 0.5) - 0.2 * alert, 0.06 * math.sin(q * 0.7), 0.15 * f * math.sin(q * 0.4))
                J['head'].rotation_euler = (-0.15 + 0.08 * math.sin(q * 1.9) - 0.25 * alert, 0, 0.3 * f * math.sin(q * 0.6))
                r.location = (loc[0] + 0.02 * f * math.sin(q * 3.1), loc[1] + 0.02 * f * math.sin(q * 2.7), loc[2] + hop)
            elif n == 'volt':
                J['shoulder1'].rotation_euler = (D(-75), D(-15), 0)  # walkie at chest
                J['elbow1'].rotation_euler = (D(-95), 0, 0)
                J['shoulder-1'].rotation_euler = (D(-10) - g, D(18), 0)
                J['elbow-1'].rotation_euler = (D(-30) - g, 0, 0)
                if shot['id'] in ('4C', '6E', '6E3'):
                    J['head'].rotation_euler = (0.04 - 0.06 * e, 0, 0.12 * math.sin(t * 1.6) * min(1, e * 3))
                if t >= 61.0:
                    self.cup.hide_render = False
                    sip = max(smooth((t - 61.7) / 0.25) * (1 - smooth((t - 61.95) / 0.3)), smooth((t - 66.95) / 0.3))
                    J['shoulder-1'].rotation_euler = lerp((D(-45), D(15), 0), (D(-80), D(25), 0), sip)
                    J['elbow-1'].rotation_euler = lerp((D(-75), 0, 0), (D(-130), 0, 0), sip)
                    J['head'].rotation_euler = (J['head'].rotation_euler[0] - 0.2 * sip, 0, J['head'].rotation_euler[2])
                else:
                    self.cup.hide_render = True
            if pr > 0 and n not in ('volt', 'bloop'):  # everyone else strains to keep up
                J['spine'].rotation_euler = (J['spine'].rotation_euler[0] + 0.1 * pr * wobble(t, seed, 4),
                                             J['spine'].rotation_euler[1] + 0.12 * pr * wobble(t, seed + 3, 3.5), J['spine'].rotation_euler[2])
            if n == 'zippy' and pr > 0.3:  # both hands clamp the light stick overhead
                J['shoulder-1'].rotation_euler = (D(-10), D(140), 0)
                J['elbow-1'].rotation_euler = (0, D(30), 0)


# ------------------------------------------------------------------ world events
def along(pts, u):
    """point at fraction u along an open polyline."""
    segs = [(Vector(a), Vector(b)) for a, b in zip(pts, pts[1:])]
    lens = [(b - a).length for a, b in segs]
    s = u * sum(lens)
    for (a, b), Ln in zip(segs, lens):
        if s <= Ln:
            return a.lerp(b, s / Ln if Ln else 0), (b - a).normalized()
        s -= Ln
    a, b = segs[-1]
    return b, (b - a).normalized()


def post_gap(t):
    """how far the button's post hovers above the plunger: it winds up before the first click, rebounds
    between the double-click, and rattles in the rapid clicks."""
    g = 0.0
    if 32.25 < t < 32.83:
        g = 1.8 * smooth((t - 32.25) / 0.45)
    elif 32.83 <= t < I.CLICK_1:
        u = (t - 32.83) / (I.CLICK_1 - 32.83)
        g = 1.8 * (1 - u * u)
    elif 35.75 < t < 36.0:
        g = 0.9 * smooth((t - 35.75) / 0.2)
    elif 36.0 <= t < I.CLICK_2:
        u = (t - 36.0) / (I.CLICK_2 - 36.0)
        g = 0.9 * (1 - u * u)
    for c in I.RAPID_CLICKS:
        if c - 0.2 < t < c:
            u = (t - (c - 0.2)) / 0.2
            g = max(g, 0.6 * math.sin(math.pi * u) if u < 0.5 else 0.6 * (1 - ((u - 0.5) / 0.5) ** 2))
    return g


def events(W, t, shot):
    pr = I.pressure(t)
    # LED: dim until "Light on!", then bright; strains and flickers while the hand goes wild
    on = 0.06 + 0.94 * smooth((t - I.LED_ON) / 0.2)
    if pr > 0:
        on *= 1 - 0.35 * pr * abs(wobble(t, 3, 9))
    W['led_light'].data.energy = 2.5e3 * on * (1.0 if t > I.LED_ON else 0.6)
    W['led_mat'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 5 * on
    # projection: a new picture every time the sensor sees the desk move (Lumo names three of them)
    n = sum(1 for p in PICTURES if p <= t)
    idx = n % 6
    if 16.5 <= t < 18.9:
        idx = 0 if t < I.LUMO_WORDS[0] else 1 if t < I.LUMO_WORDS[1] else 2 if t < I.LUMO_WORDS[2] else 4
    for i, p in enumerate(W['proj']):
        p.hide_render = i != idx
    # conveyor: the belt only runs while pictures are coming in
    c0, c1 = W['belt']
    bt = 0.22 * I.travel(t)
    for k, tile in enumerate(W['tiles']):
        u = (bt + k / len(W['tiles'])) % 1.0
        p = c0.lerp(c1, u)
        tile.location = (p.x, p.y, p.z + 0.06)
        tile.rotation_euler = (0, 0, math.atan2((c1 - c0).y, (c1 - c0).x))
    # mirror crank turns with the illumination crew
    W['crank'].rotation_euler = (D(90), I.work('illum', t) * 2.0, D(30))
    # click: the post slams the plunger on every click
    press = I.press(t)
    W['plungers'][0].location.z = Wd.SW_TOP + 0.6 - 0.45 * press
    W['actuators'][0].location.z = Wd.SW_TOP + 1.3 + 7.0 - 0.45 * press + post_gap(t)
    # alarm lamp: the click department's warning light flashes after every click
    since = [t - c for c in I.CLICKS if c <= t]
    alarm = 0.0
    if since and since[-1] < 1.6:
        alarm = 1.0 if int(since[-1] * 8) % 2 == 0 else 0.0
    if I.frantic_click(t) > 0 and int(t * 8) % 2 == 0:
        alarm = 1.0
    W['alarm_mat'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 0.5 + 25 * alarm
    W['alarm_light'].data.energy = 600 * alarm
    needle = -50
    for c in I.CLICKS:
        if c <= t:
            needle = max(needle, -50 + 100 * math.exp(-(t - c) / 0.6) * smooth((t - c) / 0.06))
    W['needle_pivot'].rotation_euler = (D(90), D(needle), 0)
    # reports: one packet per report, racing down the cable; nothing moves when the hand is still
    wires = W['wires']
    pool = W['packets']
    for pk in pool:
        pk.location = (0, 0, -50)
    live = [(j, r) for j, r in enumerate(REPORTS) if 0 <= t - r < 1.0]
    for slot, (j, r) in enumerate(live[-len(pool):]):
        u = (t - r) / 1.0
        p, d = along(wires[j % 4], u)
        pk = pool[slot]
        pk.location = (p.x, p.y, p.z + 0.85)
        pk.rotation_euler = (0, 0, t * 2 + j)
    # signal pulses on the board traces: the switch tells the controller, the controller tells the USB port
    pulses = W['pulses']
    for q in pulses:
        q.location = (0, 0, -50)
    k = 0
    for c in I.CLICKS:
        u = (t - c) / 0.3
        if 0 <= u < 1 and k < len(pulses):
            p, d = along(W['trace_click'], u)
            pulses[k].location = p
            pulses[k].rotation_euler = (0, 0, math.atan2(d.y, d.x))
            k += 1
    for r in REPORTS:
        u = (t - (r - 0.35)) / 0.35
        if 0 <= u < 1 and k < len(pulses):
            p, d = along(W['trace_report'], u)
            pulses[k].location = p
            pulses[k].rotation_euler = (0, 0, math.atan2(d.y, d.x))
            k += 1
    # beacon pulse (faster when the cable is busy)
    W['beacon_mat'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 3 + 6 * (0.5 + 0.5 * math.sin(I.reports(t) * 2.5))
    # outside: the desk slides under the mouse as the hand moves it
    if 'desk_map' in W:
        dx, dy = I.desk_offset(t)
        W['desk_map'].inputs['Location'].default_value = (0.004 * dx, 0.05 * dy, 0)


def fingers(W, t):
    """index finger on the left button (lands at TOUCH, presses on every click), middle finger on the right."""
    contact = Vector((-14.2, 34.2, 29.3))
    k = smooth(t / 1.85)
    rest = 0.5 * smooth((t - 1.85) / 0.25)
    lift = 0.0
    if 32.25 < t < I.CLICK_1:  # lifts a touch, then presses
        lift = 2.0 * smooth((t - 32.25) / 0.35) * (1 - smooth((t - 32.7) / 0.2))
    press = rest + 1.0 * I.press(t) - lift
    W['finger'].location = contact + Vector((-3, 8, 24)) * (1 - k) - Vector((-0.28, 0.27, 0.92)) * press
    W['finger'].rotation_euler = (D(35), 0, D(-12))
    W['finger2'].location = Vector((14.6, 37.5, 29.0)) + Vector((3, 8, 24)) * (1 - k) - Vector((0.28, 0.27, 0.92)) * rest
    W['finger2'].rotation_euler = (D(33), 0, D(10))


def camera(cam, t, shot, cast):
    s0, s1 = shot['start'], shot['end']
    u = smooth((t - s0) / (s1 - s0))
    if 'follow' in shot:
        dept, which, off, look = shot['follow']
        w = follow_target(dept, which, s0)
        import crowd
        acc = Vector((0, 0, 0))
        for i in range(9):  # smoothed: the camera glides, it does not snap at the runner's corners
            acc += crowd.walker_pos(w, t + (i - 4) * 0.06)[0]
        p = acc / 9
        loc = p + Vector(off)
        tgt = p + Vector(look)
        lens = shot.get('lens', 30)
        fp = p + Vector((0, 0, 0.3))
    else:
        keys = shot['cam']
        a, b = keys[0], keys[-1]
        loc = Vector(lerp(a[1], b[1], u))
        tgt = Vector(lerp(a[2], b[2], u))
        lens = a[3] + (b[3] - a[3]) * u
        fp = None
    if shot.get('lag'):  # outside: the camera trails the mouse a little, so its moves read on screen
        dx0, dy0 = I.desk_offset(t)
        dx1, dy1 = I.desk_offset(t - shot['lag'])
        off = Vector((dx1 - dx0, dy1 - dy0, 0))
        loc += off
        tgt += off
    sh = shot.get('shake', 0.0) * I.pressure(t)
    if sh:
        k = 0.06 * sh
        loc += Vector((k * wobble(t, 1, 6), k * wobble(t, 2, 5.5), k * wobble(t, 3, 6.5)))
        tgt += Vector((k * 1.5 * wobble(t, 4, 7), 0, k * 1.5 * wobble(t, 5, 6.2)))
    if not shot.get('ext'):  # every click jolts the camera, harder the closer it is to the switch
        dsw = math.hypot(loc.x - SW[0], loc.y - SW[1])
        amp = 0.16 * math.exp(-dsw / 12.0)
        for c in I.CLICKS:
            d = t - c
            if 0 < d < 0.8:
                j = amp * math.exp(-d * 7) * math.cos(d * 48)
                loc.z += j
                tgt.z += 0.6 * j
    cam.location = loc
    Wd.look_at(cam, tgt)
    cam.data.lens = lens
    cam.data.dof.use_dof = True
    cam.data.dof.aperture_fstop = shot.get('fstop', 2.8)
    f = shot.get('focus')
    if fp is not None:
        pass
    elif isinstance(f, str):
        r, J = cast.L[f]
        bpy.context.view_layer.update()
        fp = J['head'].matrix_world.translation
    else:
        fp = Vector(f)
    cam.data.dof.focus_distance = (fp - loc).length


_FOLLOW = {}


def follow_target(dept, which, t0):
    """the runner a tracking shot follows: the n-th walker of a department, or the first picture runner that
    is heading out loaded at the start of the shot."""
    key = (dept, which, t0)
    if key not in _FOLLOW:
        import crowd
        walkers = [w for w in CROWD.workers if w['dept'] == dept and w['beh'] == 'walk']
        if which == 'tile':
            cands = [w for w in walkers if isinstance(w.get('item'), bpy.types.Object) or w.get('out_len')]
            best = None
            for w in cands:
                s = w['s0'] + w['speed'] * I.work(dept, t0)
                frac = (s % w['loop']) / w['out_len']
                if frac < 0.45 and (best is None or frac < best[0]):
                    best = (frac, w)
            w = best[1] if best else cands[0]
        else:
            w = [x for x in walkers if not x.get('out_len')][which]
        _FOLLOW[key] = w
    return _FOLLOW[key]
