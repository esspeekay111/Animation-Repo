# The workforce: ~200 workers across the five departments, animated procedurally per frame.
# Every motion is driven by the hand (inputs.py): how fast each department works, when it hops at a
# click, when the runners sprint and when everyone settles after the hand stops.
# Each department has two worker templates (with / without back shell). A template is built
# with chars.make_worker, then "compacted" (all the small primitives on one joint are merged into
# one mesh), and every worker in the crowd is a clone that shares the template's mesh data, so
# Cycles instances the geometry and the scene stays light.
import math, random
import bpy, bmesh
from mathutils import Vector, Matrix
import chars
import world as Wd
import inputs as I
import beats as B

D = math.radians
WORKER_SCALE = 0.55
DEPT_LEADER = {'sensor': 'lumo', 'illum': 'zippy', 'proc': 'cortex', 'click': 'bloop', 'comms': 'volt'}


# ------------------------------------------------------------------ templates and clones
def tag_joints(J):
    for k, v in J.items():
        if isinstance(v, bpy.types.Object):
            v['j'] = k
        elif isinstance(v, list):
            for i, o in enumerate(v):
                if isinstance(o, bpy.types.Object):
                    o['j'] = f'{k}{i}'


def compact(root):
    """Merge every mesh/curve hanging off a joint into a single mesh parented to that joint."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    objs = list(root.children_recursive)

    def joint_of(o):
        p = o.parent
        while p is not None and p.type != 'EMPTY':
            p = p.parent
        return p
    groups = {}
    for o in objs:
        if o.type in ('MESH', 'CURVE'):
            groups.setdefault(joint_of(o), []).append(o)
    for j, olist in groups.items():
        bm = bmesh.new()
        mats = []
        inv = j.matrix_world.inverted()
        for o in olist:
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
            me.transform(inv @ o.matrix_world)
            remap = []
            for m in me.materials:
                if m not in mats:
                    mats.append(m)
                remap.append(mats.index(m))
            if remap:
                idx = [remap[p.material_index] for p in me.polygons]
                me.polygons.foreach_set('material_index', idx)
            bm.from_mesh(me)
            bpy.data.meshes.remove(me)
        geo = bpy.data.meshes.new(j.name + '_geo')
        bm.to_mesh(geo)
        bm.free()
        for m in mats:
            geo.materials.append(m)
        ob = bpy.data.objects.new(j.name + '_geo', geo)
        bpy.context.collection.objects.link(ob)
        ob.parent = j
    for o in objs:
        if o.type in ('MESH', 'CURVE'):
            bpy.data.objects.remove(o, do_unlink=True)
    return root


def clone(root, name):
    J = {}

    def rec(o, parent):
        c = o.copy()
        c.name = f'{name}_{o.get("j", o.name)}'
        bpy.context.collection.objects.link(c)
        c.parent = parent
        c.matrix_parent_inverse = o.matrix_parent_inverse.copy()
        if 'j' in o:
            J[o['j']] = c
        for ch in o.children:
            rec(ch, c)
        return c
    r = rec(root, None)
    J['root'] = r
    return r, J


_TEMPLATES = {}


def template(dept, variant):
    key = (dept, variant)
    if key not in _TEMPLATES:
        root, J = chars.make_worker(DEPT_LEADER[dept], seed=variant)
        tag_joints(J)
        compact(root)
        root.location = (0, 0, -200)  # parked out of sight; clones are the real crowd
        root.hide_render = True
        for o in root.children_recursive:
            o.hide_render = True
        _TEMPLATES[key] = root
    return _TEMPLATES[key]


def make_all_templates():
    """Build every worker template first, while the scene is still empty (bpy.ops gets slow in a big scene)."""
    for dept in DEPT_LEADER:
        for v in (0, 2):
            template(dept, v)


def spawn(dept, variant, name):
    t = template(dept, variant)
    r, J = clone(t, name)
    r.hide_render = False
    for o in r.children_recursive:
        o.hide_render = False
    r.scale = (WORKER_SCALE,) * 3
    return r, J


# ------------------------------------------------------------------ motion helpers
def heading_to(dx, dy):
    """rotation about Z that turns the character's front (-Y) toward (dx, dy)."""
    return math.atan2(dx, -dy)


def _segs(pts):
    segs, total = [], 0.0
    for a, b in zip(pts, pts[1:] + pts[:1]):
        L = (Vector(b) - Vector(a)).length
        segs.append((Vector(a), Vector(b), L))
        total += L
    return segs, total


def path_length(pts):
    return _segs(pts)[1]


def path_point(pts, s):
    """position and direction at arc length s along a closed polyline."""
    segs, total = _segs(pts)
    s = s % total
    for a, b, L in segs:
        if s <= L:
            d = (b - a).normalized()
            return a + d * s, d
        s -= L
    a, b, L = segs[-1]
    return b, (b - a).normalized()


def noise(t, seed, f=1.0):
    return (math.sin(t * f * 2.1 + seed * 1.7) * 0.5 + math.sin(t * f * 3.7 + seed * 4.3) * 0.3 + math.sin(t * f * 6.1 + seed * 0.9) * 0.2)


def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def reset(J):
    for k, o in J.items():
        if isinstance(o, bpy.types.Object) and k != 'root':
            o.rotation_euler = (0, 0, 0)
    if 'pelvis' in J:
        J['pelvis'].location.z = 0.27


def legs_walk(J, p, amp=0.45, knee=0.55):
    for side, ph in ((1, p), (-1, p + math.pi)):
        J[f'hip{side}'].rotation_euler = (-amp * math.sin(ph), 0, 0)
        J[f'knee{side}'].rotation_euler = (0.12 + knee * max(0.0, math.sin(ph - 1.2)), 0, 0)
        J[f'ankle{side}'].rotation_euler = (0.2 * math.sin(ph), 0, 0)
    J['pelvis'].location.z = 0.27 + 0.02 * abs(math.cos(p))


def arms(J, l, r, el_l=(-0.3, 0, 0), el_r=(-0.3, 0, 0)):
    J['shoulder1'].rotation_euler = l
    J['shoulder-1'].rotation_euler = r
    J['elbow1'].rotation_euler = el_l
    J['elbow-1'].rotation_euler = el_r


_ENV = None


def Wd_env(speaker, t):
    """mouth openness for a featured worker (beats.mouth: the real recording once it exists)."""
    return B.mouth(speaker, t)


# who each speaking worker talks to (a leader's head height): they turn to them while they speak
LISTENER = {'YELLOW WORKER': (Wd.LED[0] + 0.3, Wd.LED[1] - 2.1, 1.8), 'BLUE WORKER': (Wd.SENSOR[0] - 2.5, Wd.SENSOR[1] - 2.8, Wd.SENSOR_TOP),
            'GREEN WORKER': (Wd.MCU[0], Wd.MCU[1] - 1.0, 4.5), 'ORANGE WORKER': (Wd.TOWER[0] - 0.2, Wd.TOWER[1] - 0.7, 2.52),
            'RED WORKER': (Wd.SW_L[0] + 1.6, Wd.SW_L[1] - 1.8, Wd.SW_TOP)}


QUIT_AT = B.START.get('d7_red_quit')   # "I QUIT!" (draft 3 only; the narrator-only cut has no dialogue)


def talk_target(w):
    """the point a featured worker turns to while speaking: their leader, or open floor where the leader
    is out of a camera's reach (talk_to)."""
    return w.get('talk_to') or LISTENER[w['featured']][:2]


# where each click thumps the board: the left switch's plunger
SWITCH_POS = (Wd.SW_L[0] - 2.0, Wd.SW_L[1])


def shake_at(x, y, t, on_switch=False):
    """(hop height, alert 0..1) at a spot on the board: every click's thump spreads out from the switch,
    arriving a little later and weaker further away."""
    hop = alert = 0.0
    d = math.hypot(x - SWITCH_POS[0], y - SWITCH_POS[1])
    amp = 0.3 if on_switch else 0.2 * math.exp(-d / 9.0)
    near = min(1.0, (0.7 if on_switch else 0.0) + 1.8 * math.exp(-d / 16.0))
    for c in I.CLICKS:
        k = I.THUMP.get(c, 1.0)
        x0 = t - c - d / 45.0
        a = min(0.45, amp * k) if k <= 1 else min(0.45, max(amp * k, 0.12 * k))  # the first click lifts everyone
        if 0 <= x0 < 0.24:
            hop = max(hop, a * math.sin(math.pi * x0 / 0.24))
        if 0 <= x0 < 1.4 * k:
            alert = max(alert, math.exp(-x0 / (0.4 * k)) * min(1.0, near * k))
    return hop, alert


def fall_window(w):
    """(start, end) of this worker's tumble in the first click's earthquake, or None. About a third go down;
    the shock reaches them a moment later the further they are from the switch, and they get up in their own time."""
    if 'fall' in w:
        return w['fall']
    win = None
    if w.get('featured') == 'RED WORKER':         # knocked flat by the release aftershock, shouts at the sky
        win = (I.RELEASE + 0.03, I.RELEASE + 2.1)
    elif w['rk'] < 0.32:
        if w['pos'] is not None:
            x, y = w['pos']
        else:
            p, _, _ = walker_pos(dict(w, freeze=None), I.QUAKE)
            x, y = p.x, p.y
        d = math.hypot(x - SWITCH_POS[0], y - SWITCH_POS[1])
        t0 = I.QUAKE + d / 45.0 + 0.05 * w['seed'] % 0.12
        win = (t0, t0 + 1.3 + 1.7 * (w['rk'] / 0.32))
    w['fall'] = win
    if win and w['pos'] is None:
        w['freeze'] = win
    return win


def b_fallen(J, t, seed, w, k):
    """flat on its back, legs kicking and arms flailing (k: 0 standing .. 1 down)."""
    q = t * 14 + seed
    for side in (1, -1):
        J[f'hip{side}'].rotation_euler = (-1.1 * k + 0.35 * k * math.sin(q + side), 0, 0)
        J[f'knee{side}'].rotation_euler = (0.6 * k + 0.4 * k * max(0, math.sin(q * 1.3 + side)), 0, 0)
    arms(J, (D(-60) * k + 0.9 * k * math.sin(q * 1.1), D(-70) * k, 0), (D(-60) * k + 0.9 * k * math.sin(q * 1.2 + 1), D(70) * k, 0),
         (-0.5 * k, 0, 0), (-0.5 * k, 0, 0))
    J['head'].rotation_euler = (-0.5 * k, 0, 0.3 * k * math.sin(q * 0.5))


def turn_head_to(J, root, tx, ty, k):
    """add a head turn toward a board point (k 0..1)."""
    if k <= 0.01:
        return
    r = root.location
    a = heading_to(tx - r.x, ty - r.y) - root.rotation_euler.z
    a = (a + math.pi) % math.tau - math.pi
    h = J['head'].rotation_euler
    J['head'].rotation_euler = (h[0] - 0.15 * k, h[1], h[2] + max(-1.1, min(1.1, a)) * k)


def antennae(J, t, seed, k=1.0, alert=0.0, sweep=0.0):
    """idle wander, a sharp snap-and-quiver when something happens, swept back at a sprint."""
    for i in (0, 1):
        a = J.get(f'antennae{i}')
        if a is not None:
            quiver = alert * 0.22 * math.sin(t * 42 + i * 1.7)
            a.rotation_euler = (k * 0.12 * noise(t, seed + i, 1.3) - 0.35 * alert + quiver + 0.3 * sweep,
                                k * 0.1 * noise(t, seed + 3 + i, 0.9) + (0.12 if i else -0.12) * alert, 0)


def snapshot(J):
    snap = {k: tuple(o.rotation_euler) for k, o in J.items() if isinstance(o, bpy.types.Object) and k != 'root'}
    snap['_pz'] = J['pelvis'].location.z
    return snap


def blend_to(J, snap, k):
    """mix the current pose (already set) back toward a snapshot: k=1 keeps current, 0 restores the snapshot."""
    for key, rot in snap.items():
        if key == '_pz':
            J['pelvis'].location.z = rot + (J['pelvis'].location.z - rot) * k
            continue
        o = J[key]
        c = o.rotation_euler
        o.rotation_euler = tuple(r + (cc - r) * k for r, cc in zip(rot, c))


# behaviours: f(J, t, seed, w); w['work'] is the department's work integral (use it as a phase, so a
# change of pace never jumps), w['rate'] how fast they are going right now
def b_idle(J, t, seed, w):
    J['spine'].rotation_euler = (0.03 * noise(t, seed, 0.5), 0, 0.05 * noise(t, seed + 2, 0.4))
    J['head'].rotation_euler = (0.1 * noise(t, seed + 5, 0.5), 0, 0.5 * noise(t, seed + 7, 0.35))
    arms(J, (0.1, -0.18, 0), (0.1, 0.18, 0), (-0.25, 0, 0), (-0.25, 0, 0))


def b_type(J, t, seed, w):
    r = min(2.3, w['rate'])
    J['spine'].rotation_euler = (0.14 + 0.05 * r, 0, 0.04 * noise(t, seed, 0.6))
    J['head'].rotation_euler = (0.12 + 0.05 * noise(t, seed + 1, 0.8), 0, (0.15 / (1 + r)) * noise(t, seed + 9, 0.3))
    q = w['work'] * 12 + seed
    a = 0.06 + 0.04 * r
    arms(J, (D(-55) + a * math.sin(q), D(-10), 0), (D(-55) + a * math.sin(q + 2.1), D(10), 0),
         (D(-60) + 1.5 * a * math.sin(q * 1.3), 0, 0), (D(-60) + 1.5 * a * math.sin(q * 1.3 + 1), 0, 0))


def b_hammer(J, t, seed, w):
    q = (w['work'] * 1.8 + seed * 0.37) % 1.0
    up = math.sin(min(1.0, q / 0.7) * math.pi / 2) if q < 0.7 else 1 - (q - 0.7) / 0.3
    J['spine'].rotation_euler = (0.1 + 0.25 * (1 - up), 0, 0)
    arms(J, (D(-30) - 2.0 * up, D(-8), 0), (D(-30) - 2.0 * up, D(8), 0), (-0.4 - 0.6 * up, 0, 0), (-0.4 - 0.6 * up, 0, 0))
    J['head'].rotation_euler = (0.25, 0, 0)


def b_crank(J, t, seed, w):
    q = w['work'] * 4 + seed
    J['spine'].rotation_euler = (0.12 + 0.05 * math.sin(q), 0, 0.06 * math.cos(q))
    arms(J, (D(-70) + 0.35 * math.sin(q), D(-12) + 0.2 * math.cos(q), 0), (D(-70) + 0.35 * math.sin(q), D(12) + 0.2 * math.cos(q), 0),
         (-0.5, 0, 0), (-0.5, 0, 0))


def b_point(J, t, seed, w):
    b_idle(J, t, seed, w)
    q = w['work'] * 2.2 + seed
    J['shoulder1'].rotation_euler = (D(-110) + (0.1 + 0.05 * w['rate']) * math.sin(q * 3), D(-15), 0)
    J['elbow1'].rotation_euler = (-0.1, 0, 0)
    J['head'].rotation_euler = (-0.35, 0, 0.1 * noise(t, seed, 0.5))


def b_brace(J, t, seed, w):
    J['pelvis'].location.z = 0.22
    for side in (1, -1):
        J[f'hip{side}'].rotation_euler = (-0.6, side * -0.25, 0)
        J[f'knee{side}'].rotation_euler = (0.9, 0, 0)
        J[f'ankle{side}'].rotation_euler = (-0.3, 0, 0)
    J['spine'].rotation_euler = (0.35, 0, 0.04 * noise(t, seed, 4))
    arms(J, (D(-80), D(-20), 0), (D(-80), D(20), 0), (-0.9, 0, 0), (-0.9, 0, 0))
    J['head'].rotation_euler = (-0.2, 0, 0)


def b_cheer(J, t, seed, w):
    q = t * 7 + seed
    hop = max(0.0, math.sin(q))
    J['pelvis'].location.z = 0.27 + 0.08 * hop
    for side in (1, -1):
        J[f'knee{side}'].rotation_euler = (0.3 * (1 - hop), 0, 0)
        J[f'hip{side}'].rotation_euler = (-0.15 * (1 - hop), 0, 0)
    up = D(150) + 0.25 * math.sin(q)
    arms(J, (0, -up, 0), (0, up, 0), (0, -0.3, 0), (0, 0.3, 0))
    J['head'].rotation_euler = (-0.25, 0, 0)


def b_panic(J, t, seed, w):
    q = t * 13 + seed
    legs_walk(J, q, amp=0.5, knee=0.7)
    J['spine'].rotation_euler = (0.1 * math.sin(q * 0.7), 0.15 * math.sin(q * 0.5), 0.3 * noise(t, seed, 2))
    arms(J, (D(-60) + 1.2 * math.sin(q * 1.1), D(-60) + 0.8 * math.sin(q * 0.9), 0),
         (D(-60) + 1.2 * math.sin(q * 1.3 + 1), D(60) + 0.8 * math.sin(q * 0.8), 0), (-0.8, 0, 0), (-0.8, 0, 0))
    J['head'].rotation_euler = (-0.2, 0, 0.6 * math.sin(q * 0.6))


def walker_pos(w, t):
    """where a walker is at time t (pure function of the inputs: used by the tracking cameras too).
    A walker knocked over in the earthquake stops where it fell and carries on from there."""
    dept = w['dept']
    wk = I.work(dept, t)
    fz = w.get('freeze')
    if fz:
        if fz[0] <= t < fz[1]:
            wk = I.work(dept, fz[0])
        elif t >= fz[1]:
            wk -= I.work(dept, fz[1]) - I.work(dept, fz[0])
    s = w['s0'] + w.get('speed', 1.0) * wk
    pos, d = path_point(w['path'], s)
    return Vector((pos.x, pos.y, w.get('z', 0.0))), d, s


def b_walk(J, t, seed, w):
    """walk or sprint along w['path']; the distance covered is speed x work integral, and the gait (stride,
    cadence, lean) follows the instantaneous speed, so feet never slide however fast the department runs."""
    pos, d, s = walker_pos(w, t)
    v = w.get('speed', 1.0) * w['rate']
    root = J['root']
    root.location = pos
    root.rotation_euler = (0, 0, heading_to(d.x, d.y))
    k = smooth((v - 0.9) / 1.2)                 # 0 walk .. 1 insect sprint
    stride = (0.30 + 0.14 * k)
    p = s / stride * math.pi
    legs_walk(J, p, amp=0.45 + 0.2 * k, knee=0.55 + 0.3 * k)
    J['pelvis'].location.z -= 0.03 * k          # low and quick at a sprint
    J['spine'].rotation_euler = (0.06 + 0.26 * k, 0, 0.05 * math.sin(p))
    loaded = True
    if w.get('item') is not None:
        loaded = (s % w['loop']) < w['out_len']
        w['item'].hide_render = not loaded
    if w.get('carry') and loaded:
        arms(J, (D(-165), D(-12), 0), (D(-165), D(12), 0), (-0.25, 0, 0), (-0.25, 0, 0))
    else:
        el = -0.35 - 0.95 * k
        sw = 0.4 + 0.3 * k
        arms(J, (sw * math.sin(p + math.pi), -0.15, 0), (sw * math.sin(p), 0.15, 0), (el, 0, 0), (el, 0, 0))
    J['head'].rotation_euler = (0.05 - 0.1 * k, 0, 0.1 * noise(t, seed, 0.5))
    w['v'] = v


def quit_walk(w, J, r, t):
    """"I QUIT!": slams both fists down, turns his back on the switch and stomps off along the roof."""
    t0 = QUIT_AT - 0.05
    x0, y0 = w['pos']
    path = [(x0, y0), (x0 + 1.2, y0 - 0.9), (Wd.SW_L[0] + 6.0, Wd.SW_L[1] - 1.2), (Wd.SW_L[0] + 9.0, Wd.SW_L[1] - 1.2)]
    u = t - t0
    slam = smooth(u / 0.12) * (1 - smooth((u - 0.35) / 0.2))
    walk = max(0.0, u - 0.45)
    reset(J)
    if walk <= 0:
        lx_, ly_, _ = LISTENER['RED WORKER']     # yells it at Bloop
        r.rotation_euler = (0, 0, heading_to(lx_ - x0, ly_ - y0))
        J['spine'].rotation_euler = (0.25 * slam, 0, 0)
        arms(J, (D(-140) + 2.2 * slam, D(-10), 0), (D(-140) + 2.2 * slam, D(10), 0), (-0.2, 0, 0), (-0.2, 0, 0))
        J['head'].rotation_euler = (-0.3 + 0.4 * slam, 0, 0)
        return
    s_ = 1.6 * walk                                   # an angry, stiff-legged march
    pos, d = path_point(path, s_)
    z = w['z'] if pos.x < Wd.SW_L[0] + 6.4 else w['z'] - (pos.x - (Wd.SW_L[0] + 6.4)) * 0.53   # down the ramp
    r.location = (pos.x, pos.y, z)
    r.rotation_euler = (0, 0, heading_to(d.x, d.y))
    p = s_ / 0.26 * math.pi
    legs_walk(J, p, amp=0.55, knee=0.35)
    J['spine'].rotation_euler = (0.08, 0, 0.12 * math.sin(p))
    arms(J, (0.55 * math.sin(p + math.pi), -0.2, 0), (0.55 * math.sin(p), 0.2, 0), (-1.4, 0, 0), (-1.4, 0, 0))   # fists pumping
    J['head'].rotation_euler = (0.15, 0, 0)
    w['quit_z'] = z


BEHAVIOURS = {'idle': b_idle, 'type': b_type, 'hammer': b_hammer, 'crank': b_crank, 'point': b_point,
              'brace': b_brace, 'cheer': b_cheer, 'panic': b_panic, 'walk': b_walk}


# ------------------------------------------------------------------ the crowd layout
def ring(cx, cy, r, n, a0=0.0):
    return [(cx + math.cos(a0 + k / n * math.tau) * r, cy + math.sin(a0 + k / n * math.tau) * r) for k in range(n)]


def messenger_routes(W):
    """patrol loops (draft 3: no couriers). Blue: along the sensor's monitoring row and back. Green: around the
    processing floor. (path, None)"""
    c0, c1 = W['belt']
    c0, c1 = Vector((c0.x, c0.y)), Vector((c1.x, c1.y))
    d = (c1 - c0).normalized()
    n = Vector((-d.y, d.x))
    a0, a1 = c0 - d * 0.3, c1 - d * 2.5
    blue = [tuple(a0 - n * 1.6), tuple(a1 - n * 1.6), tuple(a1 + n * 1.6), tuple(a0 + n * 1.6)]
    mx, my = Wd.MCU
    green = [(mx - 8.6, my - 9.0), (mx + 8.8, my - 9.0), (mx + 8.8, my + 7.0), (mx - 8.6, my + 7.0)]
    return (blue, None), (green, None)


def layout(W):
    """Every worker: dept, variant, home position, z, facing target, behaviour (+ path for walkers)."""
    R = random.Random(11)
    L = []

    def add(dept, pos, z, face, beh, **kw):
        L.append(dict(dept=dept, variant=len(L) % 2 * 2, pos=pos, z=z, face=face, beh=beh, seed=R.uniform(0, 100),
                      rk=R.random(), **kw))

    sx, sy = Wd.SENSOR
    # --- Sensor (34)
    win = (sx, sy + 0.8)
    for k, (x, y) in enumerate(ring(win[0], win[1], 2.6, 8, 0.4)):
        if y > sy + 3.4:
            y = sy + 3.0
        add('sensor', (x, y), Wd.SENSOR_TOP, win, 'type' if k % 3 else 'point')
    for x in (1.8, 3.2, 4.6, 6.0):  # spotters along the roof rail, watching the lens
        add('sensor', (x, sy - 3.6), Wd.SENSOR_TOP, win, 'point' if x < 4 else 'type')
    c0, c1 = W['belt']
    for k in range(6):
        p = c0.lerp(c1, 0.12 + k * 0.15)
        d = (c1 - c0).normalized()
        n = Vector((-d.y, d.x, 0)) * (0.95 if k % 2 else -0.95)
        add('sensor', (p.x + n.x, p.y + n.y), 0.0, (p.x, p.y), 'type')
    loop_s = [(sx - 6.5, sy - 6.0), (sx + 6.5, sy - 6.0), (sx + 6.5, sy + 5.5), (sx + 2.0, sy + 6.5), (sx - 6.8, sy + 5.0)]
    for k in range(6):
        add('sensor', None, 0.0, None, 'walk', path=loop_s, s0=k * 7.0, speed=1.1)
    for k, (x, y) in enumerate(((sx - 1.6, sy + 5.0), (sx + 2.4, sy + 5.1), (sx + 0.5, sy + 5.6), (sx - 3.2, sy + 4.6), (sx + 4.0, sy + 4.4), (sx + 1.4, sy + 6.6))):
        add('sensor', (x, y), 0.0, (sx + 0.3, sy + 3.2), 'point' if k % 2 else 'idle')
    (blue, blue_out), (green, green_out) = messenger_routes(W)
    for k in range(8):  # inspectors pacing the monitoring row
        add('sensor', None, 0.0, None, 'walk', path=blue, s0=k * path_length(blue) / 8, speed=1.25)
    # --- Illumination (18)
    lx, ly = Wd.LED
    for k, (x, y) in enumerate(ring(lx, ly, 2.0, 6, 0.3)):
        add('illum', (x, y), 1.8, (lx, ly), 'point' if k % 2 else 'type')   # inspecting the LED assembly
    for k, m in enumerate(W['mirrors']):
        x, y = m.location.x, m.location.y
        dx, dy = (lx - x), (ly - y)
        n = math.hypot(dx, dy)
        add('illum', (x - dx / n * 0.9, y - dy / n * 0.9), 0.0, (x, y), 'point')   # checking the reflector panels
    cx, cy = lx + 3.2, ly - 3.0
    a = math.radians(30)
    loop_l = [(x, ly + (y - ly) * 0.65) for x, y in ring(lx, ly, 5.0, 10)]
    u = -0.45   # at the illumination console, watching the meter (the featured yellow worker)
    add('illum', (cx + u * math.cos(a) + 0.95 * math.sin(a), cy + u * math.sin(a) - 0.95 * math.cos(a)), 0.0, (cx, cy), 'type',
        featured='YELLOW WORKER', talk_to=(cx - 1.9, cy - 3.0))
    add('illum', None, 0.0, None, 'walk', path=loop_l, s0=3.2, speed=0.9)   # (the console's second operator now patrols)
    for k in range(6):
        add('illum', None, 0.0, None, 'walk', path=loop_l, s0=k * 6.5, speed=0.9)
    # --- Processing (44): two at every desk, walkers on the ground floor, watchers, result runners
    for (x, y, z) in W['desks']:
        for dx in (-0.35, 0.35):
            add('proc', (x + dx, y - 0.55), z, (x + dx, y + 3), 'type')
    mx, my = Wd.MCU
    loop_p = [(mx - 7.5, my - 7.8), (mx + 7.5, my - 7.8), (mx + 8.0, my + 6.0), (mx - 7.5, my + 6.0)]
    for k in range(8):
        add('proc', None, 0.0, None, 'walk', path=loop_p, s0=k * 7.2, speed=1.2)
    for k in range(4):  # supervisors on the second level, looking down at the floor
        x = mx - 3.6 + k * 2.4
        add('proc', (x, my - 3.3), 3.0, (x, my - 9), 'point' if k % 2 else 'idle')
    for k in range(8):  # floor managers hurrying round the processing centre
        add('proc', None, 0.0, None, 'walk', path=green, s0=k * path_length(green) / 8, speed=1.4)
    # --- Click (18)
    bx, by = Wd.SW_L
    for k, (x, y) in enumerate(((bx + 0.8, by - 1.8), (bx + 1.0, by + 1.8), (bx - 4.8, by - 1.5), (bx - 4.6, by + 1.6), (bx + 3.0, by - 0.5), (bx - 0.2, by + 2.2))):
        add('click', (x, y), Wd.SW_TOP, (bx - 2.0, by), 'brace' if k < 4 else 'idle', on_switch=True,
            **({'featured': 'RED WORKER'} if k == 4 else {}))
    for k, (x, y) in enumerate(ring(bx, by - 5.2, 3.0, 6, 0.0)):
        if y > by - 3.2:
            y = by - 3.5
        add('click', (x, y), 0.0, (bx, by - 3.0), 'point' if k % 2 else 'type')
    loop_c = [(bx - 8.0, by - 5.0), (bx + 8.0, by - 5.0), (bx + 8.5, by + 4.5), (bx - 8.0, by + 4.5)]
    for k in range(6):
        add('click', None, 0.0, None, 'walk', path=loop_c, s0=k * 5.6, speed=1.0)
    # --- Communication (29)
    for k in range(6):  # operators at the transmission console
        add('comms', (18.5, -15.2 + k * 0.85), 0.0, (17.0, -15.2 + k * 0.85), 'type')
    for y in (-14.5, -13.2, -11.9):  # checkers in front, reading the traffic bars
        add('comms', (15.85, y), 0.0, (17.0, y), 'point' if y > -13 else 'type')
    patrol = [(15.0, -9.6), (6.0, -9.6), (5.2, -17.2), (15.0, -17.2)]
    for k in range(10):   # technicians walking the cable run
        add('comms', None, 0.0, None, 'walk', path=patrol, s0=k * path_length(patrol) / 10, speed=0.8)
    tx, ty = Wd.TOWER
    for k, (x, y) in enumerate(((tx - 1.2, ty - 0.9), (tx + 0.2, ty - 1.0), (tx + 1.1, ty + 0.4), (tx - 1.0, ty + 0.9))):
        add('comms', (x, y), 2.52, (x, y - 2), 'type' if k % 2 else 'point')
    for k, x in enumerate((3.2, 4.4, 5.6, 14.2, 15.4, 16.6)):  # wire crew beside the cable bundle
        add('comms', (x, -16.0 - 0.4 * (k % 2)), 0.0, (9.0, -16.0), 'point' if k % 3 == 0 else 'type')
    # the other speaking workers: the blue one nearest Lumo on the sensor roof, the green one at the top-tier desk
    # nearest Cortex, the orange one on Volt's tower deck
    def nearest(cands, x, y, min_d=0.9):
        cands = [c for c in cands if math.hypot(c['pos'][0] - x, c['pos'][1] - y) > min_d]
        return min(cands, key=lambda c: math.hypot(c['pos'][0] - x, c['pos'][1] - y))
    lx_, ly_, _ = LISTENER['BLUE WORKER']
    nearest([c for c in L if c['dept'] == 'sensor' and c['pos'] and c['z'] == Wd.SENSOR_TOP], lx_, ly_)['featured'] = 'BLUE WORKER'
    lx_, ly_, _ = LISTENER['GREEN WORKER']
    g = nearest([c for c in L if c['dept'] == 'proc' and c['pos'] and c['z'] == 3.0], lx_, ly_)
    g['featured'], g['talk_to'] = 'GREEN WORKER', (g['pos'][0], g['pos'][1] - 3.0)   # turns from the desk to ask it out over the floor
    lx_, ly_, _ = LISTENER['ORANGE WORKER']
    nearest([c for c in L if c['dept'] == 'comms' and c['pos'] and c['z'] == 2.52], lx_, ly_)['featured'] = 'ORANGE WORKER'
    return L


class Crowd:
    def __init__(self, W, keep=None):
        self.W = W
        self.workers = []
        for i, spec in enumerate(layout(W)):
            if keep and spec['dept'] not in keep:
                continue
            r, J = spawn(spec['dept'], spec['variant'], f'w{i}_{spec["dept"]}')
            if spec['pos'] is not None:
                r.location = (spec['pos'][0], spec['pos'][1], spec['z'])
                fx, fy = spec['face']
                r.rotation_euler = (0, 0, heading_to(fx - spec['pos'][0], fy - spec['pos'][1]))
            if spec.get('featured'):   # the worker who shouts at the sky gets a mouth that moves
                spec['talk'] = chars.sphere(0.07, (0, -0.012, 0.0), chars.MOUTH(), J['mouth'], scale=(1.15, 0.4, 0.05))
            spec['root'], spec['J'] = r, J
            spec['home_rot'] = tuple(r.rotation_euler)
            self.workers.append(spec)
        for w in self.workers:   # decide the earthquake tumbles up front (walkers need it for their positions)
            fall_window(w)

    def update(self, t, mode=None, only=None):
        """mode: 'cheer_comms' (5B), 'brace_click' (4A). Everything else comes from the hand (inputs.py)."""
        pr = I.pressure(t)
        fc = I.frantic_click(t)
        rates = {d: (I.work_rate(d, t), I.work(d, t)) for d in DEPT_LEADER}
        for w in self.workers:
            J = w['J']
            dept = w['dept']
            if only and dept not in only:
                continue
            w['rate'], w['work'] = rates[dept]
            reset(J)
            beh = w['beh']
            if mode == 'cheer_comms' and dept == 'comms' and beh != 'walk':
                beh = 'cheer'
            elif mode == 'brace_click' and dept == 'click' and beh != 'walk':
                beh = 'brace'
            BEHAVIOURS[beh](J, t, w['seed'], w)
            r = J['root']
            static = w['pos'] is not None
            # under pressure: Bloop's team gets more frantic with every click; elsewhere a few scurry,
            # the rest just work flat out (their rate is already maxed by the inputs)
            if static:
                if dept == 'click':
                    frantic = max(0.0, min(1.0, fc * 1.4 - w['rk'] * 0.5))
                else:
                    frantic = pr if w['rk'] < 0.25 else 0.0
                if frantic > 0.01:
                    snap = snapshot(J)
                    reset(J)
                    b_panic(J, t, w['seed'], w)
                    blend_to(J, snap, frantic)
                j = 0.08 * frantic
                r.rotation_euler = (j * noise(t, w['seed'], 5), j * noise(t, w['seed'] + 3, 5),
                                    w['home_rot'][2] + 0.6 * frantic * noise(t, w['seed'] + 9, 1.5))
            # the first click's earthquake: a third go down, the rest brace or grab on
            win = fall_window(w)
            down = 0.0
            if win and win[0] - 0.01 <= t < win[1] + 0.6:
                down = smooth((t - win[0]) / 0.22) * (1 - smooth((t - win[1]) / 0.55))
            qk = I.quake(t)
            if down > 0.01:
                snap = snapshot(J)
                reset(J)
                b_fallen(J, t, w['seed'], w, 1.0)
                blend_to(J, snap, down)
                rz = r.rotation_euler.z
                r.rotation_euler = (-1.45 * down, 0, rz)
            elif qk > 0.05:
                snap = snapshot(J)
                reset(J)
                b_brace(J, t, w['seed'], w)
                arms(J, (D(-95), D(-55), 0), (D(-95), D(55), 0), (-0.4, 0, 0), (-0.4, 0, 0))   # arms out, grabbing on
                blend_to(J, snap, min(1.0, qk * 1.6))
            if w.get('featured') and QUIT_AT is not None and t >= QUIT_AT - 0.05:
                quit_walk(w, J, r, t)
            if w.get('talk') is not None:
                e = Wd_env(w['featured'], t)
                w['talk'].scale = (1.15, 0.4, 0.05 + 0.95 * e)
                spk = [i for i, sp in B.SPEAKER.items() if sp == w['featured'] and B.START[i] - 0.35 <= t < B.END[i] + 0.4]
                if spk and down < 0.3 and not (w['featured'] == 'RED WORKER' and QUIT_AT is not None and t >= QUIT_AT - 0.05):
                    line = spk[0]
                    k = smooth((t - B.START[line] + 0.35) / 0.25) * (1 - smooth((t - B.END[line] - 0.15) / 0.25))
                    lx_, ly_ = talk_target(w)
                    if line != 'h_worker_sky':    # the whole body turns to the leader being addressed
                        hz = heading_to(lx_ - r.location.x, ly_ - r.location.y)
                        cz = r.rotation_euler.z
                        r.rotation_euler.z = cz + ((hz - cz + math.pi) % math.tau - math.pi) * 0.85 * k
                    if line == 'd5_red_warn':     # "Another click incoming!": points up at the button coming down
                        J['shoulder1'].rotation_euler = (D(-170) * k, D(-15) * k, 0)
                        J['elbow1'].rotation_euler = (0, 0, 0)
                        J['head'].rotation_euler = (-0.45 * k, 0, J['head'].rotation_euler[2])
                    elif line != 'h_worker_sky':
                        turn_head_to(J, r, lx_, ly_, 0.9 * k)
                        g = 0.3 * e
                        J['shoulder-1'].rotation_euler = (D(-60) * k - g, D(30) * k, 0)
                        J['elbow-1'].rotation_euler = (D(-60) * k, 0, 0)
            # every click thumps through the board: a hop, antennae up, heads snap toward the switch
            hop, alert = shake_at(r.location.x, r.location.y, t, w.get('on_switch', False))
            base_z = w.get('quit_z', w['z']) if (w.get('featured') and QUIT_AT is not None and t >= QUIT_AT + 0.4) else w['z']
            r.location.z = (base_z if static else r.location.z) + hop + 0.1 * down
            turn_head_to(J, r, SWITCH_POS[0], SWITCH_POS[1], 0.8 * alert if dept != 'click' or not w.get('on_switch') else 0.0)
            antennae(J, t, w['seed'], 1.0 + 1.5 * pr, alert, min(1.0, w.get('v', 0.0) / 3.0) if not static else 0.0)
