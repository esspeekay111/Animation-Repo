# The workforce: ~125 workers across the five departments, animated procedurally per frame.
# Each department has two worker templates (with / without back shell). A template is built
# with chars.make_worker, then "compacted" (all the small primitives on one joint are merged into
# one mesh), and every worker in the crowd is a clone that shares the template's mesh data, so
# Cycles instances the geometry and the scene stays light.
import math, random
import bpy, bmesh
from mathutils import Vector, Matrix
import chars
import world as Wd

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


def path_point(pts, s):
    """position and direction at arc length s along a closed polyline."""
    segs = []
    total = 0.0
    for a, b in zip(pts, pts[1:] + pts[:1]):
        L = (Vector(b) - Vector(a)).length
        segs.append((Vector(a), Vector(b), L))
        total += L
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


def antennae(J, t, seed, k=1.0):
    for i in (0, 1):
        a = J.get(f'antennae{i}')
        if a is not None:
            a.rotation_euler = (k * 0.12 * noise(t, seed + i, 1.3), k * 0.1 * noise(t, seed + 3 + i, 0.9), 0)


# behaviours: f(J, t, seed, w) where w is the worker record (may move the root)
def b_idle(J, t, seed, w):
    J['spine'].rotation_euler = (0.03 * noise(t, seed, 0.5), 0, 0.05 * noise(t, seed + 2, 0.4))
    J['head'].rotation_euler = (0.1 * noise(t, seed + 5, 0.5), 0, 0.5 * noise(t, seed + 7, 0.35))
    arms(J, (0.1, -0.18, 0), (0.1, 0.18, 0), (-0.25, 0, 0), (-0.25, 0, 0))


def b_type(J, t, seed, w):
    J['spine'].rotation_euler = (0.18, 0, 0.04 * noise(t, seed, 0.6))
    J['head'].rotation_euler = (0.12 + 0.05 * noise(t, seed + 1, 0.8), 0, 0.15 * noise(t, seed + 9, 0.3))
    q = t * 9 + seed
    arms(J, (D(-55) + 0.08 * math.sin(q), D(-10), 0), (D(-55) + 0.08 * math.sin(q + 2.1), D(10), 0),
         (D(-60) + 0.12 * math.sin(q * 1.3), 0, 0), (D(-60) + 0.12 * math.sin(q * 1.3 + 1), 0, 0))


def b_hammer(J, t, seed, w):
    q = (t * 2.2 + seed * 0.37) % 1.0
    up = math.sin(min(1.0, q / 0.7) * math.pi / 2) if q < 0.7 else 1 - (q - 0.7) / 0.3
    J['spine'].rotation_euler = (0.1 + 0.25 * (1 - up), 0, 0)
    arms(J, (D(-30) - 2.0 * up, D(-8), 0), (D(-30) - 2.0 * up, D(8), 0), (-0.4 - 0.6 * up, 0, 0), (-0.4 - 0.6 * up, 0, 0))
    J['head'].rotation_euler = (0.25, 0, 0)


def b_crank(J, t, seed, w):
    q = t * 4 + seed
    J['spine'].rotation_euler = (0.12 + 0.05 * math.sin(q), 0, 0.06 * math.cos(q))
    arms(J, (D(-70) + 0.35 * math.sin(q), D(-12) + 0.2 * math.cos(q), 0), (D(-70) + 0.35 * math.sin(q), D(12) + 0.2 * math.cos(q), 0),
         (-0.5, 0, 0), (-0.5, 0, 0))


def b_point(J, t, seed, w):
    b_idle(J, t, seed, w)
    q = t * 1.5 + seed
    J['shoulder1'].rotation_euler = (D(-110) + 0.1 * math.sin(q * 3), D(-15), 0)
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


def b_walk(J, t, seed, w, run=False):
    """walk (or run) along w['path'] at w['speed'] mm/s."""
    speed = w.get('speed', 1.0) * (2.4 if run else 1.0)
    s = w['s0'] + t * speed
    pos, d = path_point(w['path'], s)
    root = J['root']
    root.location = (pos.x, pos.y, pos.z if len(w['path'][0]) > 2 else w.get('z', 0.0))
    root.rotation_euler = (0, 0, heading_to(d.x, d.y))
    stride = 0.55 * WORKER_SCALE * (1.6 if run else 1.0)
    p = s / stride * math.pi
    legs_walk(J, p, amp=0.6 if run else 0.45, knee=0.8 if run else 0.55)
    J['spine'].rotation_euler = (0.25 if run else 0.06, 0, 0.05 * math.sin(p))
    if w.get('carry'):
        arms(J, (D(-165), D(-12), 0), (D(-165), D(12), 0), (-0.25, 0, 0), (-0.25, 0, 0))
    else:
        el = -1.3 if run else -0.35
        arms(J, ((0.7 if run else 0.4) * math.sin(p + math.pi), -0.15, 0), ((0.7 if run else 0.4) * math.sin(p), 0.15, 0), (el, 0, 0), (el, 0, 0))
    J['head'].rotation_euler = (0.05, 0, 0.1 * noise(t, seed, 0.5))


def b_run(J, t, seed, w):
    b_walk(J, t, seed, w, run=True)


BEHAVIOURS = {'idle': b_idle, 'type': b_type, 'hammer': b_hammer, 'crank': b_crank, 'point': b_point,
              'brace': b_brace, 'cheer': b_cheer, 'panic': b_panic, 'walk': b_walk, 'run': b_run}


# ------------------------------------------------------------------ the crowd layout
def ring(cx, cy, r, n, a0=0.0):
    return [(cx + math.cos(a0 + k / n * math.tau) * r, cy + math.sin(a0 + k / n * math.tau) * r) for k in range(n)]


def layout(W):
    """Every worker: dept, variant, home position, z, facing target, behaviour (+ path for walkers)."""
    R = random.Random(11)
    L = []

    def add(dept, pos, z, face, beh, **kw):
        L.append(dict(dept=dept, variant=len(L) % 2 * 2, pos=pos, z=z, face=face, beh=beh, seed=R.uniform(0, 100), **kw))

    sx, sy = Wd.SENSOR
    # --- Sensor (26)
    win = (sx, sy + 0.8)
    for k, (x, y) in enumerate(ring(win[0], win[1], 2.6, 8, 0.4)):
        if y > sy + 3.4:
            y = sy + 3.0
        add('sensor', (x, y), Wd.SENSOR_TOP, win, 'type' if k % 3 else 'point')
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
    # --- Illumination (18)
    lx, ly = Wd.LED
    for k, (x, y) in enumerate(ring(lx, ly, 2.0, 6, 0.3)):
        add('illum', (x, y), 1.8, (lx, ly), 'hammer' if k % 2 else 'type')
    for k, m in enumerate(W['mirrors']):
        x, y = m.location.x, m.location.y
        dx, dy = (lx - x), (ly - y)
        n = math.hypot(dx, dy)
        add('illum', (x - dx / n * 0.9, y - dy / n * 0.9), 0.0, (x, y), 'crank')
    cx, cy = lx + 3.2, ly - 3.0
    add('illum', (cx - 0.9, cy - 0.9), 0.0, (cx, cy), 'crank')
    add('illum', (cx + 0.9, cy - 0.6), 0.0, (cx, cy), 'crank')
    loop_l = [(x, ly + (y - ly) * 0.65) for x, y in ring(lx, ly, 5.0, 10)]
    for k in range(6):
        add('illum', None, 0.0, None, 'walk', path=loop_l, s0=k * 6.5, speed=0.9)
    # --- Processing (36): two at every desk, walkers on the ground floor, watchers at the big screen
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
    # --- Click (18)
    bx, by = Wd.SW_L
    for k, (x, y) in enumerate(((bx + 0.8, by - 1.8), (bx + 1.0, by + 1.8), (bx - 4.8, by - 1.5), (bx - 4.6, by + 1.6), (bx + 3.0, by - 0.5), (bx - 0.2, by + 2.2))):
        add('click', (x, y), Wd.SW_TOP, (bx - 2.0, by), 'brace' if k < 4 else 'idle')
    for k, (x, y) in enumerate(ring(bx, by - 5.2, 3.0, 6, 0.0)):
        if y > by - 3.2:
            y = by - 3.5
        add('click', (x, y), 0.0, (bx, by - 3.0), 'hammer' if k % 2 else 'type')
    loop_c = [(bx - 8.0, by - 5.0), (bx + 8.0, by - 5.0), (bx + 8.5, by + 4.5), (bx - 8.0, by + 4.5)]
    for k in range(6):
        add('click', None, 0.0, None, 'walk', path=loop_c, s0=k * 5.6, speed=1.0)
    # --- Communication (26)
    ux, uy = Wd.USB
    for k in range(6):  # packers behind the table
        add('comms', (18.5, -15.2 + k * 0.85), 0.0, (17.0, -15.2 + k * 0.85), 'type')
    carry = [(15.2, -10.0), (13.7, -11.2), (13.7, -14.8), (15.2, -16.0)]
    for k in range(10):
        add('comms', None, 0.0, None, 'walk', path=carry, s0=k * 1.25, speed=0.8, carry=True)
    tx, ty = Wd.TOWER
    for k, (x, y) in enumerate(((tx - 1.2, ty - 0.9), (tx + 0.2, ty - 1.0), (tx + 1.1, ty + 0.4), (tx - 1.0, ty + 0.9))):
        add('comms', (x, y), 2.52, (x, y - 2), 'type' if k % 2 else 'point')
    for k, x in enumerate((3.2, 4.4, 5.6, 14.2, 15.4, 16.6)):  # wire crew beside the cable bundle
        add('comms', (x, -16.0 - 0.4 * (k % 2)), 0.0, (9.0, -16.0), 'hammer' if k % 3 == 0 else 'type')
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
            if spec.get('carry'):
                pk = Wd.box((0.42, 0.42, 0.42), (0, 0, 0), W['packet_mat'], bevel=0.06, name=f'pk{i}')
                pk.parent = J['chest']
                pk.location = (0, 0, 0.75)
                spec['packet'] = pk
            spec['root'], spec['J'] = r, J
            spec['home_rot'] = tuple(r.rotation_euler)
            self.workers.append(spec)

    def update(self, t, mode=None, only=None):
        """mode overrides behaviours for a whole scene: 'run' (positions!), 'panic', 'cheer_comms'."""
        for w in self.workers:
            J = w['J']
            if only and w['dept'] not in only:
                continue
            reset(J)
            beh = w['beh']
            if mode == 'panic':
                beh = 'panic' if w['beh'] != 'walk' else 'run'
            elif mode == 'cheer_comms' and w['dept'] == 'comms' and w['beh'] != 'walk':
                beh = 'cheer'
            elif mode == 'run' and w['beh'] == 'walk':
                beh = 'run'
            elif mode == 'brace_click' and w['dept'] == 'click' and w['beh'] != 'walk':
                beh = 'brace'
            BEHAVIOURS[beh](J, t, w['seed'], w)
            antennae(J, t, w['seed'], 2.5 if mode == 'panic' else 1.0)
            if mode == 'panic' and w['pos'] is not None:
                r = J['root']
                r.rotation_euler = (0.08 * noise(t, w['seed'], 5), 0.08 * noise(t, w['seed'] + 3, 5), w['home_rot'][2] + 0.6 * noise(t, w['seed'] + 9, 1.5))
