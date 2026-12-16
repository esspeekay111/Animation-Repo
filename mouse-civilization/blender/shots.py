# Shot list for "The Civilization Inside Your Mouse": cameras, leader staging and per-frame events.
# Timeline in seconds (24 fps), locked to voice/dialogue.json.
import json, math, os
import bpy
from mathutils import Vector
import chars
import world as Wd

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
# cam: list of keys (time_in_shot_fraction, location, target, lens); fstop; focus: point or leader name
SHOTS = [
    dict(id='1A', start=0.0, end=2.4, ext=True, cam=[(0, (-78, 100, 26), (-10, 24, 12), 48), (1, (-70, 92, 24), (-11, 26, 14), 52)],
         fstop=4.0, focus=(-12, 32, 22), key=2.05, note='Outside: a fingertip lands on the mouse'),
    dict(id='1B', start=2.4, end=6.2, cam=[(0, (-2, -24, 22), (-3, -2, 0), 16), (1, (-7, -19, 13), (-7, -4, 1), 18)],
         fstop=2.8, focus=(-5, -5, 0), mode='run', note='Inside: the whole civilization wakes up (Volt on the PA)'),
    dict(id='1C', start=6.2, end=8.6, cam=[(0, (-1, -17, 6.5), (-2, -4, 0.5), 24), (1, (2, -17, 6.0), (0, -4, 0.5), 24)],
         fstop=2.8, focus=(-2, -6, 0.5), mode='run', note='Workers run to their stations: "Positions!"'),
    dict(id='2A', start=8.6, end=13.3, cam=[(0, (-3.4, -11.2, 3.0), (-4.8, -7.4, 2.6), 35), (1, (-3.8, -10.2, 2.9), (-4.8, -7.4, 2.6), 35)],
         fstop=1.4, focus='zippy', leaders=['zippy'], note='Zippy switches on the LED'),
    dict(id='2B', start=13.3, end=17.8, cam=[(0, (-0.3, -6.4, 3.4), (0.6, -3.6, 3.3), 35), (1, (-1.6, -9.6, 4.3), (1.4, -1.5, 4.6), 26)],
         fstop=1.6, focus='lumo', leaders=['lumo'], note='Lumo films the desk: wood grain, a crumb'),
    dict(id='2C', start=17.8, end=19.9, cam=[(0, (-2.4, -2.2, 2.3), (-8, -1.6, 0.8), 28), (1, (-6.0, -2.4, 2.3), (-11.5, -2.3, 0.9), 28)],
         fstop=1.6, focus=(-5, -1.6, 0.8), note='Pictures ride the conveyor to Processing'),
    dict(id='3A', start=19.9, end=24.0, cam=[(0, (-8.5, -23, 8.5), (-18, -7, 3.2), 26), (1, (-13.0, -16.5, 6.6), (-18, -7.2, 4.6), 30)],
         fstop=2.8, focus=(-18, -9, 3), leaders=['cortex'], note='Processing centre, Cortex compares pictures'),
    dict(id='3B', start=24.0, end=26.3, cam=[(0, (-19.1, -16.3, 1.45), (-18, -13.2, 0.85), 32), (1, (-18.9, -15.9, 1.4), (-18, -13.2, 0.85), 32)],
         fstop=1.4, focus=(-18, -14.0, 0.7), note='Green workers: "Three pixels left! One pixel up!"'),
    dict(id='3C', start=26.3, end=30.7, cam=[(0, (-16.9, -11.9, 5.6), (-18, -8, 5.4), 35), (1, (-17.2, -11.3, 5.6), (-18, -8, 5.4), 35)],
         fstop=1.4, focus='cortex', leaders=['cortex'], note='Cortex: "Volt, move the cursor!"'),
    dict(id='4A', start=30.7, end=32.0, cam=[(0, (-6.0, 3.6, 9.4), (-12, 10.6, 7.2), 24), (1, (-6.3, 3.9, 9.2), (-12, 10.6, 7.2), 24)],
         fstop=2.4, focus=(-12, 10, 7), mode='brace_click', leaders=['bloop'], note='CLICK: the button slams the switch'),
    dict(id='4B', start=32.0, end=37.6, cam=[(0, (-8.2, 5.7, 7.9), (-9.5, 9.2, 7.3), 35), (1, (-8.5, 6.2, 7.8), (-9.5, 9.2, 7.3), 35)],
         fstop=1.4, focus='bloop', mode='brace_click', leaders=['bloop'], note='Bloop panics: "Was that a double-click?!"'),
    dict(id='4C', start=37.6, end=43.3, cam=[(0, (15.6, -9.9, 3.7), (16.8, -6.7, 3.4), 40), (1, (15.8, -9.4, 3.6), (16.8, -6.7, 3.4), 40)],
         fstop=1.4, focus='volt', leaders=['volt'], note='Volt, calm: "Not our job, Bloop."'),
    dict(id='5A', start=43.3, end=49.7, cam=[(0, (24, -22, 7), (12, -11, 1.5), 22), (1, (19.6, -12.8, 4.4), (16.4, -7.6, 3.0), 30)],
         fstop=2.8, focus='volt', leaders=['volt'], note='Communication: packets packed and sent down the cable'),
    dict(id='5B', start=49.7, end=52.5, cam=[(0, (5.5, -27, 3.2), (9.5, -14, 1.2), 24), (1, (6.0, -25.5, 3.0), (9.5, -14, 1.4), 24)],
         fstop=2.0, focus=(9, -17, 1), mode='cheer_comms', note='"Report sent! Report sent!"'),
    dict(id='6A', start=52.5, end=53.9, cam=[(0, (1.5, -6.7, 3.7), (0.5, -3.75, 3.3), 35), (1, (1.4, -6.4, 3.7), (0.5, -3.75, 3.3), 35)],
         fstop=1.4, focus='lumo', mode='panic', shake=1.0, leaders=['lumo'], note='Chaos: pictures changing too fast'),
    dict(id='6B', start=53.9, end=54.75, cam=[(0, (-3.9, -9.8, 2.6), (-4.7, -7.5, 2.5), 35), (1, (-3.9, -9.6, 2.6), (-4.7, -7.5, 2.5), 35)],
         fstop=1.4, focus='zippy', mode='panic', shake=1.0, leaders=['zippy'], note='Zippy: "Hold that light!"'),
    dict(id='6C', start=54.75, end=55.5, cam=[(0, (-17.1, -10.8, 5.5), (-18, -8, 5.3), 35), (1, (-17.1, -10.6, 5.5), (-18, -8, 5.3), 35)],
         fstop=1.4, focus='cortex', mode='panic', shake=1.0, leaders=['cortex'], note='Cortex: "Recalculating!"'),
    dict(id='6D', start=55.5, end=57.4, cam=[(0, (-8.3, 5.9, 7.9), (-9.5, 9.2, 7.3), 32), (1, (-8.4, 6.1, 7.9), (-9.5, 9.2, 7.3), 32)],
         fstop=1.4, focus='bloop', mode='panic', shake=1.2, leaders=['bloop'], note='Bloop: "Are we under attack?!"'),
    dict(id='6E', start=57.4, end=63.0, cam=[(0, (15.3, -10.2, 3.6), (16.8, -6.7, 3.3), 42), (1, (15.75, -9.3, 3.5), (16.8, -6.7, 3.35), 46)],
         fstop=1.4, focus='volt', mode='panic', shake=0.35, leaders=['volt'], note='Volt sips: "He just lost the cursor again."'),
]
TOTAL = SHOTS[-1]['end']


def shot_at(t):
    for s in SHOTS:
        if s['start'] <= t < s['end']:
            return s
    return SHOTS[-1]


def key_time(s):
    """storyboard frame: a speaking moment near the middle of the shot."""
    return s.get('key', s['start'] + (s['end'] - s['start']) * 0.55)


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
        mode = shot.get('mode')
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
            speaking = e > 0.08
            # breathing, idle sway, antennae
            J['spine'].rotation_euler = (0.03 * wobble(t, seed, 0.4), 0, 0.04 * wobble(t, seed + 1, 0.3))
            J['head'].rotation_euler = (0.06 * wobble(t, seed + 2, 0.5) - 0.12 * e, 0, 0.12 * wobble(t, seed + 3, 0.3))
            for i, a in enumerate(J['antennae']):
                a.rotation_euler = (0.1 * wobble(t, seed + i, 1.2), 0.1 * wobble(t, seed + 5 + i, 0.8), 0)
            J['talk'].scale = (1.15, 0.4, 0.05 + 0.95 * e)
            # blink every ~3 s
            ph = (t + seed * 0.37) % 3.1
            blink = 1.0 if ph < 0.12 else 0.0
            for lid in J.get('lids', []):
                base = -55 * J['spec'].get('lids', 0.0) * -1
                lid.rotation_euler = (D(base + 60 * blink), 0, 0)
            # arms: hold the prop, gesture while talking
            g = 0.25 * e * (1 + math.sin(t * 5 + seed))
            if n == 'lumo':
                chars.pose(J, chars.HOLD_FRONT)
                if 14.8 < t < 17.0:  # camera up to his lens eyes
                    J['shoulder-1'].rotation_euler = (D(-95), D(5), 0)
                    J['elbow-1'].rotation_euler = (D(-75), 0, 0)
            elif n == 'zippy':
                up = smooth((t - 8.9) / 0.4)
                J['shoulder1'].rotation_euler = lerp((D(-40), D(-10), 0), (D(-20), D(-150), 0), up)
                J['elbow1'].rotation_euler = lerp((D(-60), 0, 0), (0, D(-20), 0), up)
                J['shoulder-1'].rotation_euler = (D(-20) - g, D(25), 0)
                J['elbow-1'].rotation_euler = (D(-40) - g, 0, 0)
            elif n == 'cortex':
                chars.pose(J, chars.HOLD_FRONT)
                if 28.2 < t < 30.6:  # "Volt, move the cursor!" — points with his free hand
                    k = smooth((t - 28.2) / 0.3)
                    J['shoulder1'].rotation_euler = lerp(J['shoulder1'].rotation_euler, (D(-100), D(-30), 0), k)
                    J['elbow1'].rotation_euler = (D(-5), 0, 0)
            elif n == 'bloop':
                q = t * 9
                J['shoulder1'].rotation_euler = (D(-90) + 0.9 * math.sin(q), D(-40) + 0.4 * math.sin(q * 1.3), 0)
                J['elbow1'].rotation_euler = (D(-50) + 0.5 * math.sin(q * 1.7), 0, 0)
                J['shoulder-1'].rotation_euler = (D(-120) + 0.7 * math.sin(q * 1.1 + 1), D(50), 0)
                J['elbow-1'].rotation_euler = (D(-70), 0, 0)
                J['spine'].rotation_euler = (0.08 * math.sin(q * 0.5), 0.06 * math.sin(q * 0.7), 0.15 * math.sin(q * 0.4))
                J['head'].rotation_euler = (-0.15 + 0.08 * math.sin(q * 1.9), 0, 0.3 * math.sin(q * 0.6))
                r.location = (loc[0] + 0.02 * math.sin(q * 3.1), loc[1] + 0.02 * math.sin(q * 2.7), loc[2])
            elif n == 'volt':
                J['shoulder1'].rotation_euler = (D(-75), D(-15), 0)  # walkie at chest
                J['elbow1'].rotation_euler = (D(-95), 0, 0)
                J['shoulder-1'].rotation_euler = (D(-10) - g, D(18), 0)
                J['elbow-1'].rotation_euler = (D(-30) - g, 0, 0)
                if shot['id'] in ('4C', '6E'):
                    J['head'].rotation_euler = (0.04 - 0.06 * e, 0, 0.12 * math.sin(t * 1.6) * min(1, e * 3))
                if shot['id'] == '6E':
                    self.cup.hide_render = False
                    sip = max(smooth((t - 57.5) / 0.35) * (1 - smooth((t - 57.75) / 0.3)), smooth((t - 62.55) / 0.3))
                    J['shoulder-1'].rotation_euler = lerp((D(-45), D(15), 0), (D(-80), D(25), 0), sip)
                    J['elbow-1'].rotation_euler = lerp((D(-75), 0, 0), (D(-130), 0, 0), sip)
                    J['head'].rotation_euler = (J['head'].rotation_euler[0] - 0.2 * sip, 0, J['head'].rotation_euler[2])
                else:
                    self.cup.hide_render = True
            if mode == 'panic' and n != 'volt':
                J['spine'].rotation_euler = (J['spine'].rotation_euler[0] + 0.1 * wobble(t, seed, 4), J['spine'].rotation_euler[1] + 0.12 * wobble(t, seed + 3, 3.5), J['spine'].rotation_euler[2])
            if n == 'zippy' and mode == 'panic':  # both hands clamp the light stick overhead
                J['shoulder-1'].rotation_euler = (D(-10), D(140), 0)
                J['elbow-1'].rotation_euler = (0, D(30), 0)


# ------------------------------------------------------------------ world events
def events(W, t, shot):
    # LED: off-ish until "Light on!", then bright; flickers in the chaos
    on = 0.06 + 0.94 * smooth((t - 9.05) / 0.25)
    if t >= 52.5:
        on = 0.6 + 0.4 * abs(wobble(t, 3, 9))
    W['led_light'].data.energy = 2.5e3 * on * (1.0 if t > 9.05 else 0.6)
    W['led_mat'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 5 * on
    # projection screen pictures: what the sensor sees
    if t < 15.0:
        idx = int(t * 2) % 2
    elif t < 15.95:
        idx = 1
    elif t < 16.75:
        idx = 2
    elif t < 52.5:
        idx = 3 + int(t * 1.5) % 3
    else:
        idx = int(t * 12) % 6
    for i, p in enumerate(W['proj']):
        p.hide_render = i != idx
    # conveyor tiles
    c0, c1 = W['belt']
    speed = 0.08 if t < 52.5 else 0.25
    for k, tile in enumerate(W['tiles']):
        u = (t * speed + k / len(W['tiles'])) % 1.0
        p = c0.lerp(c1, u)
        tile.location = (p.x, p.y, p.z + 0.06)
        tile.rotation_euler = (0, 0, math.atan2((c1 - c0).y, (c1 - c0).x))
    # click: actuator slams the plunger at 30.95 (and keeps hammering in the chaos)
    press = 0.0
    for tc in [30.95] + ([55.6 + k * 0.33 for k in range(6)] if t > 55 else []):
        if tc - 0.06 < t < tc + 0.35:
            press = max(press, smooth((t - (tc - 0.02)) / 0.04) * (1 - smooth((t - tc - 0.15) / 0.2)))
    # the first click: the post winds up off the plunger, then slams down (accelerating) at 30.95
    gap = 0.0
    if 30.3 < t < 30.83:
        gap = 1.8 * smooth((t - 30.3) / 0.4)
    elif 30.83 <= t < 30.95:
        u = (t - 30.83) / 0.12
        gap = 1.8 * (1 - u * u)
    W['plungers'][0].location.z = Wd.SW_TOP + 0.6 - 0.45 * press
    W['actuators'][0].location.z = Wd.SW_TOP + 1.3 + 7.0 - 0.45 * press + gap
    alarm = 1.0 if (30.95 < t < 37.6 and int(t * 4) % 2 == 0) or (t > 55.5 and int(t * 6) % 2 == 0) else 0.0
    W['alarm_mat'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 0.5 + 25 * alarm
    W['alarm_light'].data.energy = 600 * alarm
    needle = -50 + (100 * smooth((t - 30.95) / 0.3) if t > 30.95 else 0)
    if t > 31.4:
        needle = 50 - 20 * abs(math.sin(t * 5))
    W['needle_pivot'].rotation_euler = (D(90), D(needle), 0)
    # packets travelling down the wires
    wires = W['wires']
    rate = 1.0 if t < 49.7 else 3.0
    for k, pk in enumerate(W['packets']):
        wpts = wires[k % 4]
        u = ((t * 0.18 * rate) + k / len(W['packets'])) % 1.0
        n = len(wpts) - 1
        seg = min(n - 1, int(u * n))
        f = u * n - seg
        a, b = Vector(wpts[seg]), Vector(wpts[seg + 1])
        p = a.lerp(b, f)
        pk.location = (p.x, p.y, p.z + 0.85)
        pk.rotation_euler = (0, 0, t * 2 + k)
    # beacon pulse
    W['beacon_mat'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 3 + 6 * (0.5 + 0.5 * math.sin(t * 6))
    # processing screens flicker during "Recalculating!"
    # (handled by hiding/showing nothing: the shake and lights sell it)


def camera(cam, t, shot, cast):
    s0, s1 = shot['start'], shot['end']
    u = smooth((t - s0) / (s1 - s0))
    keys = shot['cam']
    a, b = keys[0], keys[-1]
    loc = Vector(lerp(a[1], b[1], u))
    tgt = Vector(lerp(a[2], b[2], u))
    lens = a[3] + (b[3] - a[3]) * u
    sh = shot.get('shake', 0.0)
    if sh:
        k = 0.06 * sh
        loc += Vector((k * wobble(t, 1, 6), k * wobble(t, 2, 5.5), k * wobble(t, 3, 6.5)))
        tgt += Vector((k * 1.5 * wobble(t, 4, 7), 0, k * 1.5 * wobble(t, 5, 6.2)))
    # impact jolt when the button slams the switch
    if 30.95 < t < 31.7:
        d = t - 30.95
        j = math.exp(-d * 7) * math.cos(d * 48)
        loc.z += 0.16 * j
        tgt.z += 0.10 * j
    cam.location = loc
    Wd.look_at(cam, tgt)
    cam.data.lens = lens
    cam.data.dof.use_dof = True
    cam.data.dof.aperture_fstop = shot.get('fstop', 2.8)
    f = shot.get('focus')
    if isinstance(f, str):
        r, J = cast.L[f]
        bpy.context.view_layer.update()
        fp = J['head'].matrix_world.translation
    else:
        fp = Vector(f)
    cam.data.dof.focus_distance = (fp - loc).length
