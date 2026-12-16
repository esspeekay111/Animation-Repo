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
    # 0 · The hook: "What if your computer mouse had a living civilization hidden inside it?"
    dict(id='H1', start=0.0, end=2.9, ext=True, nohand=True, cam=[(0, (-140, -150, 60), (0, 0, 10), 50), (1, (-8, -30, 34), (0, 10, 22), 50)],
         fstop=4.0, focus=(0, 0, 20), note='A real mouse on a desk; the camera drifts in until black plastic fills the frame'),
    dict(id='H2', start=2.9, end=4.5, cam=[(0, (1.5, 4.0, 23.0), (-1.5, -3.0, 4.0), 20), (1, (-4, -14, 15), (-4, 0, 1), 18)],
         fstop=4.0, focus=(-3, -2, 0), note='Through the scroll wheel: a whole city at work is revealed'),
    dict(id='H2b', start=4.5, end=5.4, cam=[(0, (-4.0, 1.8, 10.8), (-11, 10, 7.6), 22), (1, (-4.3, 2.2, 10.6), (-11, 10, 7.6), 23)],
         fstop=2.8, focus='bloop', leaders=['bloop'], note='Bloop supervising the click crew... the sky starts to move'),
    dict(id='H3', start=5.4, end=6.45, cam=[(0, (-7.0, 2.5, 8.4), (-11, 9.5, 6.0), 24), (1, (-4.0, -2.5, 12.5), (-9, 6, 3), 20)],
         fstop=4.0, focus=(-10, 8, 5), quake=1.0, note='CLICK: the whole city shakes, creatures fall, dust flies'),
    dict(id='H4', start=6.45, end=8.7, cam=[(0, (-7.4, 6.6, 7.6), (-9.4, 9.2, 7.25), 40), (1, (-7.6, 6.9, 7.55), (-9.4, 9.2, 7.25), 42)],
         fstop=1.4, focus='bloop', quake=0.6, leaders=['bloop'], note='Bloop: "Incoming click! Everybody... hold on!"'),
    dict(id='H5', start=8.7, end=10.3, cam=[(0, (-6.3, 9.1, 7.4), (-8.2, 10.6, 6.8), 30), (1, (-6.4, 9.2, 7.35), (-8.2, 10.6, 6.8), 31)],
         fstop=2.0, focus=(-8.2, 10.5, 6.7), quake=0.6, note='Knocked flat by the release: "Why is the sky falling?!"'),
    dict(id='H6', start=10.3, end=12.6, cam=[(0, (14.9, -10.2, 3.9), (16.8, -6.7, 3.4), 36), (1, (15.1, -9.7, 3.8), (16.8, -6.7, 3.4), 38)],
         fstop=1.4, focus='volt', leaders=['volt'], note='Volt: "It\'s just the human! Get back to work!"'),
    # 1 · Positions!
    dict(id='1B', start=12.6, end=15.5, cam=[(0, (-2, -24, 22), (-3, -2, 0), 16), (1, (-5, -21, 16), (-6, -3, 1), 17)],
         fstop=2.8, focus=(-5, -5, 0), note='Volt on the PA, the whole city scrambles'),
    dict(id='1C', start=15.5, end=17.9, follow=('sensor', 'south', (1.8, -2.0, 1.4), (0, 0, 0.35)), lens=30,
         fstop=2.0, note='Tracking a runner: "Positions! Positions!"'),
    # 2 · Light and camera
    dict(id='2A', start=17.9, end=20.3, cam=[(0, (-3.4, -11.2, 3.0), (-4.8, -7.4, 2.6), 35), (1, (-3.6, -10.6, 2.95), (-4.8, -7.4, 2.6), 35)],
         fstop=1.4, focus='zippy', leaders=['zippy'], note='Zippy throws the light switch'),
    dict(id='2A2', start=20.3, end=22.2, cam=[(0, (1.2, -12.0, 1.7), (-2.2, -8.2, 1.0), 28), (1, (0.6, -11.5, 1.6), (-2.2, -8.2, 1.0), 28)],
         fstop=2.0, focus=(-1.8, -8.5, 1.0), note='The mirror crew keeps the light low'),
    dict(id='X1', start=22.2, end=23.4, ext=True, cam=[(0, (-125, -85, 60), (0, 22, 14), 40), (1, (-121, -83, 58), (0, 22, 14), 40)],
         fstop=5.6, focus=(0, 15, 15), note='Outside: the hand starts gliding the mouse'),
    dict(id='2B', start=23.4, end=26.9, cam=[(0, (-0.3, -6.4, 3.4), (0.6, -3.6, 3.3), 35), (1, (-0.7, -7.2, 3.6), (0.7, -3.4, 3.4), 33)],
         fstop=1.6, focus='lumo', leaders=['lumo'], note='Lumo: "Camera rolling!"'),
    dict(id='2B2', start=26.9, end=30.7, cam=[(0, (1.6, -8.0, 4.0), (2.4, 1.0, 5.0), 24), (1, (1.7, -7.5, 4.1), (2.4, 1.0, 5.0), 25)],
         fstop=2.8, focus=(3.3, 2.0, 5.8), leaders=['lumo'], note='The projection: wood grain, a crumb, next picture'),
    dict(id='2C', start=30.7, end=33.0, follow=('sensor', 'tile', (-0.6, 2.4, 1.7), (0, -0.4, 0.3)), lens=28,
         fstop=2.0, note='A picture runner sprints along the conveyor to Processing'),
    # 3 · Processing
    dict(id='3A', start=33.0, end=37.0, cam=[(0, (-8.5, -23, 8.5), (-18, -7, 3.2), 26), (1, (-13.0, -16.5, 6.6), (-18, -7.2, 4.6), 30)],
         fstop=2.8, focus=(-18, -9, 3), leaders=['cortex'], note='Processing centre, Cortex compares pictures'),
    dict(id='3B', start=37.0, end=39.3, cam=[(0, (-19.1, -16.3, 1.45), (-18, -13.2, 0.85), 32), (1, (-18.9, -15.9, 1.4), (-18, -13.2, 0.85), 32)],
         fstop=1.4, focus=(-18, -14.0, 0.7), note='Green workers: "Three pixels left! One pixel up!"'),
    dict(id='3C', start=39.3, end=43.0, cam=[(0, (-16.9, -11.9, 5.6), (-18, -8, 5.4), 35), (1, (-17.2, -11.3, 5.6), (-18, -8, 5.4), 35)],
         fstop=1.4, focus='cortex', leaders=['cortex'], note='Cortex: "Volt, move the cursor!"'),
    dict(id='3D', start=43.0, end=44.1, cam=[(0, (7.2, -7.0, 2.4), (15.5, -12.0, 0.8), 24), (1, (7.5, -7.2, 2.3), (15.5, -12.0, 0.8), 24)],
         fstop=2.8, focus=(12.0, -10.0, 0.6), note='A result slip lands at the packing table; a report goes out'),
    # 4 · Click
    dict(id='X2', start=44.1, end=44.75, ext=True, cam=[(0, (-86, 14, 52), (-12, 34, 27), 35), (1, (-84, 15, 51), (-12, 34, 27), 36)],
         fstop=4.0, focus=(-14, 33, 29), note='Outside: the finger presses the button'),
    dict(id='4A', start=44.75, end=46.1, cam=[(0, (-6.0, 3.6, 9.4), (-12, 10.6, 7.2), 24), (1, (-6.3, 3.9, 9.2), (-12, 10.6, 7.2), 24)],
         fstop=2.4, focus=(-12, 10, 7), mode='brace_click', leaders=['bloop'], note='CLICK: the button slams the switch'),
    dict(id='4B', start=46.1, end=47.55, cam=[(0, (-8.2, 5.7, 7.9), (-9.5, 9.2, 7.3), 35), (1, (-8.4, 6.0, 7.85), (-9.5, 9.2, 7.3), 35)],
         fstop=1.4, focus='bloop', leaders=['bloop'], note='Bloop: "Click! Click confirmed!"'),
    dict(id='4B2', start=47.55, end=48.05, cam=[(0, (-6.4, 4.2, 9.0), (-12.6, 10.8, 7.4), 40), (1, (-6.5, 4.3, 9.0), (-12.6, 10.8, 7.4), 40)],
         fstop=2.8, focus=(-12.5, 10.5, 7.2), leaders=['bloop'], note='...and the switch slams again'),
    dict(id='4B3', start=48.05, end=51.0, cam=[(0, (-7.4, 6.6, 7.6), (-9.4, 9.2, 7.25), 42), (1, (-7.6, 6.9, 7.55), (-9.4, 9.2, 7.25), 44)],
         fstop=1.4, focus='bloop', leaders=['bloop'], note='Bloop: "Wait. Was that a double-click?!"'),
    dict(id='4C', start=51.0, end=52.9, cam=[(0, (15.6, -9.9, 3.7), (16.8, -6.7, 3.4), 40), (1, (15.8, -9.4, 3.6), (16.8, -6.7, 3.4), 40)],
         fstop=1.4, focus='volt', leaders=['volt'], note='Volt, calm: "Not our job, Bloop."'),
    dict(id='4C2', start=52.9, end=55.3, cam=[(0, (11.5, -17.5, 3.0), (3.0, -36, 1.5), 26), (1, (11.2, -18.3, 2.9), (3.0, -36, 1.5), 27)],
         fstop=2.8, focus=(5.5, -25, 1.6), note='"The computer decides that." Down the cable, reports start flowing again'),
    # 5 · Communication
    dict(id='5A', start=55.3, end=59.1, cam=[(0, (24, -22, 7), (12, -11, 1.5), 22), (1, (21.5, -17.5, 5.6), (14.5, -11.5, 1.6), 24)],
         fstop=2.8, focus=(15, -12, 1), leaders=['volt'], note='Comms floor: packing reports, carriers sprinting'),
    dict(id='5A2', start=59.1, end=61.3, cam=[(0, (19.6, -12.8, 4.4), (16.4, -7.6, 3.0), 30), (1, (19.2, -12.0, 4.2), (16.5, -7.4, 3.1), 34)],
         fstop=2.4, focus='volt', leaders=['volt'], note='Volt: "Hundreds of times a second, people!"'),
    dict(id='5B', start=61.3, end=64.0, cam=[(0, (5.5, -27, 3.2), (9.5, -14, 1.2), 24), (1, (6.0, -25.5, 3.0), (9.5, -14, 1.4), 24)],
         fstop=2.0, focus=(9, -17, 1), mode='cheer_comms', note='"Report sent! Report sent!"'),
    # 6 · The hand goes wild, then stops dead
    dict(id='X3', start=64.0, end=65.6, ext=True, cam=[(0, (-40, -150, 95), (0, 10, 8), 40), (1, (-38, -146, 93), (0, 10, 8), 42)],
         fstop=5.6, focus=(0, 10, 10), lag=0.07, note='Outside: the hand whips the mouse in circles ("Everybody, keep working!" on the PA inside)'),
    dict(id='6A', start=65.6, end=67.25, cam=[(0, (1.5, -6.7, 3.7), (0.5, -3.75, 3.3), 35), (1, (1.4, -6.4, 3.7), (0.5, -3.75, 3.3), 35)],
         fstop=1.4, focus='lumo', shake=1.0, leaders=['lumo'], note='Lumo: "Pictures changing too fast!"'),
    dict(id='6B', start=67.25, end=70.9, cam=[(0, (-3.9, -9.8, 2.6), (-4.7, -7.5, 2.5), 35), (1, (-4.0, -9.4, 2.6), (-4.7, -7.5, 2.5), 37)],
         fstop=1.4, focus='zippy', shake=1.0, leaders=['zippy'], note='Zippy: "Hold that light! ...a stationary building!"'),
    dict(id='6C', start=70.9, end=74.5, cam=[(0, (-17.1, -10.8, 5.5), (-18, -8, 5.3), 35), (1, (-17.15, -10.4, 5.5), (-18, -8, 5.3), 37)],
         fstop=1.4, focus='cortex', shake=1.0, leaders=['cortex'], note='Cortex: "Comparing surface patterns... recalculating!"'),
    dict(id='6D', start=74.5, end=76.3, cam=[(0, (-8.3, 5.9, 7.9), (-9.5, 9.2, 7.3), 32), (1, (-8.4, 6.1, 7.9), (-9.5, 9.2, 7.3), 32)],
         fstop=1.4, focus='bloop', shake=1.2, leaders=['bloop'], note='Rapid clicks. Bloop: "Are we under attack?!"'),
    dict(id='X4', start=76.3, end=77.0, ext=True, cam=[(0, (-30, -120, 70), (0, 10, 8), 46), (1, (-30, -119, 70), (0, 10, 8), 46)],
         fstop=5.6, focus=(0, 10, 10), lag=0.07, note='Outside: the hand stops dead'),
    dict(id='6E', start=77.0, end=78.6, cam=[(0, (15.3, -10.2, 3.6), (16.8, -6.7, 3.3), 42), (1, (15.4, -10.0, 3.6), (16.8, -6.7, 3.3), 42)],
         fstop=1.4, focus='volt', leaders=['volt'], note='Volt sips: "Relax, everyone."'),
    dict(id='6E2', start=78.6, end=79.5, cam=[(0, (-5, -21, 16), (-6, -3, 1), 17), (1, (-5.4, -20.2, 15.2), (-6, -3, 1), 17)],
         fstop=2.8, focus=(-5, -5, 0), note='The whole city settles back into place'),
    dict(id='6E3', start=79.5, end=83.0, cam=[(0, (15.6, -9.6, 3.55), (16.8, -6.7, 3.35), 46), (1, (15.8, -9.2, 3.5), (16.8, -6.7, 3.35), 50)],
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
                if 23.7 < t < 25.5:  # camera up to his lens eyes
                    k = smooth((t - 23.7) / 0.25) * (1 - smooth((t - 25.25) / 0.25))
                    J['shoulder-1'].rotation_euler = lerp(J['shoulder-1'].rotation_euler, (D(-95), D(5), 0), k)
                    J['elbow-1'].rotation_euler = lerp(J['elbow-1'].rotation_euler, (D(-75), 0, 0), k)
                if I.LUMO_WINDOW[0] < t < I.LUMO_WINDOW[1]:  # points at each picture as he names it
                    J['shoulder1'].rotation_euler = (D(-120), D(-20), 0)
                    J['elbow1'].rotation_euler = (D(-10), 0, 0)
            elif n == 'zippy':
                up = smooth((t - (I.LED_ON - 0.15)) / 0.25)
                J['shoulder1'].rotation_euler = lerp((D(-40), D(-10), 0), (D(-20), D(-150), 0), up)
                J['elbow1'].rotation_euler = lerp((D(-60), 0, 0), (0, D(-20), 0), up)
                J['shoulder-1'].rotation_euler = (D(-20) - g, D(25), 0)
                J['elbow-1'].rotation_euler = (D(-40) - g, 0, 0)
            elif n == 'cortex':
                chars.pose(J, chars.HOLD_FRONT)
                if 41.0 < t < 43.0:  # "Volt, move the cursor!" — points with his free hand
                    k = smooth((t - 41.0) / 0.25)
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
                if shot['id'] in ('4C', '6E', '6E3', 'H6', '5A2'):
                    J['head'].rotation_euler = (0.04 - 0.06 * e, 0, 0.12 * math.sin(t * 1.6) * min(1, e * 3))
                if t >= I.STOP:
                    self.cup.hide_render = False
                    sip = max(smooth((t - 77.0) / 0.2) * (1 - smooth((t - 77.25) / 0.25)), smooth((t - 81.4) / 0.3))
                    J['shoulder-1'].rotation_euler = lerp((D(-45), D(15), 0), (D(-80), D(25), 0), sip)
                    J['elbow-1'].rotation_euler = lerp((D(-75), 0, 0), (D(-130), 0, 0), sip)
                    J['head'].rotation_euler = (J['head'].rotation_euler[0] - 0.2 * sip, 0, J['head'].rotation_euler[2])
                else:
                    self.cup.hide_render = True
            qk = I.quake(t)
            if qk > 0.05 and n != 'bloop':   # the first click: arms fly up in surprise; Volt grabs the rail
                k = min(1.0, qk * 1.5)
                if n == 'volt':
                    J['shoulder-1'].rotation_euler = lerp(J['shoulder-1'].rotation_euler, (D(-70), D(30), 0), k)
                    J['elbow-1'].rotation_euler = lerp(J['elbow-1'].rotation_euler, (D(-20), 0, 0), k)
                else:
                    J['shoulder1'].rotation_euler = lerp(J['shoulder1'].rotation_euler, (D(-20), D(-150), 0), k)
                    J['shoulder-1'].rotation_euler = lerp(J['shoulder-1'].rotation_euler, (D(-20), D(150), 0), k)
                    J['head'].rotation_euler = (J['head'].rotation_euler[0] - 0.3 * k, 0, J['head'].rotation_euler[2])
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
    """how far the button's post hovers above the plunger: it winds up before a slam, springs back after the
    release, rebounds between the double-click, and rattles in the rapid clicks."""
    g = 0.0
    # the hook: the 'sky' lifts, then slams down (the button stays down until the release)
    if I.QUAKE - 0.55 < t < I.QUAKE - 0.15:
        g = 2.4 * smooth((t - (I.QUAKE - 0.55)) / 0.35)
    elif I.QUAKE - 0.15 <= t < I.QUAKE:
        u = (t - (I.QUAKE - 0.15)) / 0.15
        g = 2.4 * (1 - u * u)
    if I.RELEASE <= t < I.RELEASE + 0.6:   # springs back up with a little overshoot
        x = t - I.RELEASE
        g = max(g, 0.7 * math.sin(x * 18) * math.exp(-x / 0.15) + 0.0)
    for c, w0 in ((I.CLICK_1, 0.6), (I.CLICK_2, 0.35)):
        if c - w0 < t < c - 0.12:
            g = max(g, (1.8 if c == I.CLICK_1 else 0.9) * smooth((t - (c - w0)) / (w0 - 0.2)))
        elif c - 0.12 <= t < c:
            u = (t - (c - 0.12)) / 0.12
            g = max(g, (1.8 if c == I.CLICK_1 else 0.9) * (1 - u * u))
    for c in I.RAPID_CLICKS:
        if c - 0.2 < t < c:
            u = (t - (c - 0.2)) / 0.2
            g = max(g, 0.6 * math.sin(math.pi * u) if u < 0.5 else 0.6 * (1 - ((u - 0.5) / 0.5) ** 2))
    return g


def quake_props(W, t):
    """dust kicked up by the first click, warning lamps flashing everywhere, loose kit rattling."""
    import crowd
    qk = I.quake(t)
    for i, o in enumerate(W.get('dust', [])):
        bx, by, bz = o['base']
        d = math.hypot(bx - crowd.SWITCH_POS[0], by - crowd.SWITCH_POS[1])
        tau = t - (I.QUAKE + d / 45.0)
        if tau < 0 or tau > 6.5:
            o.location = (0, 0, -60)
            continue
        h = o['rise'] * (1 - math.exp(-tau / 0.18)) * math.exp(-tau / 3.0)
        if bz == Wd.SW_TOP and t > I.RELEASE:   # the release puffs the switch roof again
            tau2 = t - I.RELEASE
            h += 0.5 * o['rise'] * (1 - math.exp(-tau2 / 0.15)) * math.exp(-tau2 / 2.0)
        sd = o['seed']
        o.location = (bx + o['drift'][0] * (1 - math.exp(-tau / 0.8)) + 0.08 * wobble(t, sd, 0.7),
                      by + o['drift'][1] * (1 - math.exp(-tau / 0.8)) + 0.08 * wobble(t, sd + 3, 0.6),
                      bz + 0.02 + h)
    flash = 1.0 if (qk > 0.05 and int(t * 5) % 2 == 0) else 0.0
    if 'warn_mat' in W:
        W['warn_mat'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 0.4 + 30 * flash
    shake = qk + 0.35 * I.pressure(t)
    for i, (o, base) in enumerate(W.get('rattle', [])):
        if shake <= 0.01:
            o.location = base
            continue
        a = 0.07 * shake
        o.location = (base[0] + a * wobble(t, i, 9), base[1] + a * wobble(t, i + 7, 8.3), base[2] + a * abs(wobble(t, i + 13, 10.1)))


def events(W, t, shot):
    pr = I.pressure(t)
    quake_props(W, t)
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
    """the hand arrives (off screen) just before the first click and holds the button down until the release;
    index finger on the left button, middle on the right, thumb on the side."""
    contact = Vector((-14.2, 34.2, 29.3))
    k = smooth((t - (I.HAND_LANDS - 1.2)) / 1.2)
    rest = 0.5 * smooth((t - I.HAND_LANDS) / 0.25)
    W['hand'].location = contact + Vector((-3, 8, 24)) * (1 - k) - Vector((0, 0, 1)) * rest
    lift = 0.0
    if I.CLICK_1 - 0.7 < t < I.CLICK_1:  # lifts a touch, then presses
        lift = 4.5 * smooth((t - (I.CLICK_1 - 0.7)) / 0.3) * (1 - smooth((t - (I.CLICK_1 - 0.33)) / 0.24))
    W['finger'].location = (0, 0, lift - 2.4 * I.press(t))  # exaggerated so the press reads on screen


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
    qs = shot.get('quake', 0.0) * I.quake(t)
    if qs > 0.01:   # the first click: the whole city shakes (strong for a moment, then settling)
        k = 0.22 * qs
        loc += Vector((k * wobble(t, 11, 11), k * wobble(t, 12, 10), k * wobble(t, 13, 12)))
        tgt += Vector((k * 1.4 * wobble(t, 14, 13), 0, k * 1.4 * wobble(t, 15, 12.5)))
    if not shot.get('ext'):  # every click jolts the camera, harder the closer it is to the switch
        dsw = math.hypot(loc.x - SW[0], loc.y - SW[1])
        amp = 0.16 * math.exp(-dsw / 12.0)
        for c in I.CLICKS:
            d = t - c
            if 0 < d < 0.8:
                j = amp * min(2.5, I.THUMP.get(c, 1.0)) * math.exp(-d * 7) * math.cos(d * 48)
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
                score = abs(frac - 0.3)  # partway along the conveyor, clear of the sensor's ramp
                if frac < 0.6 and (best is None or score < best[0]):
                    best = (score, w)
            w = best[1] if best else cands[0]
        elif which == 'south':   # a runner sprinting along the sensor's south edge for the whole shot
            def score(x):
                a = crowd.walker_pos(x, t0)[0]
                b = crowd.walker_pos(x, t0 + 2.4)[0]
                return abs(a.y + 7.0) + abs(b.y + 7.0) + (0 if b.x > a.x + 1.0 else 50) + (0 if a.x > 0.5 else 30)  # clear of the mirror crank
            w = min([x for x in walkers if not x.get('out_len')], key=score)
        else:
            w = [x for x in walkers if not x.get('out_len')][which]
        _FOLLOW[key] = w
    return _FOLLOW[key]
