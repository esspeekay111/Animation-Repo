"""Builds the cabin + cast, bakes the full 38 s animation from timeline.py and
renders one shot (or a preview still).

  python3 hank/scene.py --shot s01_ots_typing --out frames_hank
  python3 hank/scene.py --shot s05_recliner --still 160 --preview
"""
import argparse
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector

from alienverse.lib import common as C
from hank import cabin as CB
from hank import timeline as TL
from hank import toon as T
from hank.toon import srgb

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDIO = os.path.join(ROOT, "hank", "audio")
TEX = os.path.join(ROOT, "hank", "tex")
ROWS = TL.LAST_ROW


# ------------------------------------------------------------------ helpers
def qe(x=0.0, y=0.0, z=0.0):
    return Euler((math.radians(x), math.radians(y), math.radians(z)), 'XYZ').to_quaternion()


def lerp(a, b, k):
    return a + (b - a) * k


def vlerp(a, b, k):
    return Vector(a).lerp(Vector(b), k)


def blend(t, keys):
    """keys: [(time, value)], smooth-stepped piecewise interpolation of floats/Vectors."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, a), (t1, b) in zip(keys[:-1], keys[1:]):
        if t <= t1:
            k = TL.smooth((t - t0) / max(1e-6, t1 - t0))
            if isinstance(a, (int, float)):
                return a + (b - a) * k
            return Vector(a).lerp(Vector(b), k)
    return keys[-1][1]


def seat_mw(row, letter, theta_deg):
    o = CB.seat_origin(row, letter)
    return Matrix.Translation(o) @ Matrix.Translation(CB.HINGE) @ Matrix.Rotation(math.radians(-theta_deg), 4, 'X')


# ------------------------------------------------------------------ cast & set
class Cast:
    pass


def place(t, row, letter):
    """Parent a toon to its seat: legs on the seat base, upper body on the reclining back."""
    s = SEATS[(row, letter)]
    root, pelvis = t.j["root"], t.j["pelvis"]
    sc = root.scale[0]
    root.parent = s.base
    root.matrix_parent_inverse = Matrix.Identity(4)
    root.location = CB.PELVIS
    pelvis.parent = s.pivot
    pelvis.matrix_parent_inverse = Matrix.Identity(4)
    pelvis.location = CB.PELVIS - CB.HINGE
    pelvis.scale = (sc, sc, sc)
    T.sit(t)
    t.row, t.letter, t.scale = row, letter, sc


SEATS = {}


def build_all(preview=False):
    scene = C.reset_scene()
    scene.render.fps = TL.FPS
    scene.frame_start, scene.frame_end = 1, TL.FRAMES
    coll = scene.collection
    tex = CB.make_textures(TEX)
    # set
    CB.build_shell(coll, ROWS, tex)
    for r in range(1, ROWS + 1):
        for L in "ABCDEF":
            tray_down = (r, L) in ((TL.RECL_ROW, "C"), (TL.HANK_ROW, "C"))
            SEATS[(r, L)] = CB.build_seat(coll, r, L, tray_down=tray_down)
        CB.build_armrests(coll, r)
    cast = Cast()
    cast.hank_lap = CB.build_tray_laptop(coll, TL.HANK_ROW, "C", tex["report"], tex["keys"], name="HankLaptop")
    cast.gran_lap = CB.build_tray_laptop(coll, TL.GRAN_ROW, "C", tex["granny"], tex["keys"], name="GranLaptop")
    # "report sent" screen: a second screen plane swapped in later
    sent = CB.textured_plane("HankScreenSent", coll, 0.27, 0.175,
                             CB.image_mat("SentMat", tex["sent"], emit=1.6, emit_only=True))
    sent.parent = cast.hank_lap.lid
    sent.rotation_euler = cast.hank_lap.screen.rotation_euler
    sent.location = cast.hank_lap.screen.location
    cast.sent = sent
    cast.sign = CB.build_sign(coll, tex, ROWS, "C")
    # cast
    cast.hank = T.build("Hank", coll)
    place(cast.hank, TL.HANK_ROW, "C")
    cast.recl = T.build("Recliner", coll, body=srgb(150, 92, 215), cap=None, sunglasses=True,
                        neck_pillow=srgb(255, 196, 40))
    place(cast.recl, TL.RECL_ROW, "C")
    cast.gran = T.build("Granny", coll, body=srgb(236, 150, 200), cap=None, hair=srgb(205, 205, 212), bun=True,
                        glasses=True, scale=0.93)
    place(cast.gran, TL.GRAN_ROW, "C")
    cast.last = T.build("LastRow", coll, body=srgb(255, 150, 50), cap=srgb(60, 120, 235))
    place(cast.last, ROWS, "C")
    # free-flying neck pillow (swapped in at the launch)
    src = next(c for c in cast.recl.j["pillow"].children)
    fp = bpy.data.objects.new("PillowFree", src.data)
    coll.objects.link(fp)
    fp.rotation_mode = 'XYZ'
    fp.hide_render = True
    cast.pillow_free = fp
    # extras (background passengers)
    rng = np.random.default_rng(42)
    bodies = [srgb(*c) for c in ((70, 120, 230), (250, 205, 60), (240, 120, 170), (120, 200, 90), (230, 80, 80),
                                 (150, 150, 165), (90, 200, 210), (255, 150, 50), (160, 110, 220))]
    hairs = [srgb(*c) for c in ((50, 32, 20), (20, 18, 18), (230, 190, 90), (150, 70, 30))]
    caps = [srgb(*c) for c in ((60, 120, 235), (250, 205, 60), (90, 190, 100), (230, 80, 80), (240, 240, 240))]
    taken = {(TL.HANK_ROW, "C"), (TL.RECL_ROW, "C"), (TL.GRAN_ROW, "C"), (ROWS, "C")}
    keep_empty = {(TL.HANK_ROW, "B"), (TL.RECL_ROW, "B"), (TL.GRAN_ROW, "B"), (TL.HANK_ROW, "D"), (TL.GRAN_ROW, "D"),
                  (TL.RECL_ROW, "D"), (3, "C"), (3, "D"), (2, "C")}
    cast.extras = []
    for r in range(1, ROWS + 1):
        for L in "ABCDEF":
            if (r, L) in taken or (r, L) in keep_empty:
                continue
            p_fill = 0.82 if L in "CD" else 0.62
            if rng.uniform() > p_fill:
                continue
            kind = rng.integers(0, 4)
            kw = dict(body=bodies[rng.integers(len(bodies))], cap=None)
            if kind == 0:
                kw["cap"] = caps[rng.integers(len(caps))]
            elif kind == 1:
                kw["hair"] = hairs[rng.integers(len(hairs))]
            elif kind == 2:
                kw["beanie"] = bodies[rng.integers(len(bodies))]
            t = T.build(f"Pax{r}{L}", coll, eyebrows=False, **kw)
            # drop unused face variants (keeps the scene light)
            for g, keep in (("eyes", ("open", "closed", "wide")), ("mouth", ("smile", "o", "flat", "talk"))):
                for name in list(t.expr[g]):
                    if name not in keep:
                        for o in t.expr[g][name]:
                            bpy.data.objects.remove(o, do_unlink=True)
                        del t.expr[g][name]
            place(t, r, L)
            T.rest_arms(t)
            t.j["neck"].rotation_quaternion = qe(rng.uniform(-8, 10), rng.uniform(-6, 6), rng.uniform(-15, 15))
            t.mood = rng.choice(["awake", "awake", "sleep", "flat"])
            cast.extras.append(t)
    return scene, cast


# ------------------------------------------------------------------ lighting & render settings
def light_and_render(scene, preview=False, samples=40):
    C.setup_render(scene, res=(720, 1280), samples=samples, preview=preview)
    scene.cycles.max_bounces = int(os.environ.get("HANK_BOUNCES", "4"))
    scene.cycles.diffuse_bounces = int(os.environ.get("HANK_DIFF", "2"))
    scene.cycles.glossy_bounces = 1
    scene.cycles.transmission_bounces = 0
    scene.cycles.transparent_max_bounces = 4
    scene.cycles.adaptive_threshold = float(os.environ.get("HANK_ADAPT", "0.06"))
    scene.cycles.sample_clamp_indirect = 4.0
    scene.cycles.denoising_quality = os.environ.get("HANK_DNQ", "HIGH")
    scene.view_settings.view_transform = "Khronos PBR Neutral"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = float(os.environ.get("HANK_EXPOSURE", "-0.3"))
    scene.render.use_persistent_data = True
    w = bpy.data.worlds.new("World")
    scene.world = w
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.65, 0.8, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.08
    y0, y1 = CB.row_y(1) - 1.5, CB.row_y(ROWS) + 0.4
    n = 6
    for i in range(n):
        y = y0 + (i + 0.5) * (y1 - y0) / n
        ld = bpy.data.lights.new(f"Ceil{i}", 'AREA')
        ld.shape = 'RECTANGLE'
        ld.size, ld.size_y = 1.0, (y1 - y0) / n * 0.9
        ld.energy = 70
        ld.color = (1.0, 0.95, 0.88)
        o = bpy.data.objects.new(f"Ceil{i}", ld)
        scene.collection.objects.link(o)
        o.location = (0, y, 2.18)
    for s in (1, -1):
        for i in range(3):
            y = y0 + (i + 0.5) * (y1 - y0) / 3
            ld = bpy.data.lights.new(f"Win{s}{i}", 'AREA')
            ld.shape = 'RECTANGLE'
            ld.size, ld.size_y = 0.5, (y1 - y0) / 3 * 0.9
            ld.energy = 30
            ld.color = (0.85, 0.92, 1.0)
            o = bpy.data.objects.new(f"WinL{s}{i}", ld)
            scene.collection.objects.link(o)
            o.location = (s * 1.75, y, 1.05)
            o.rotation_euler = (0, math.radians(-90 * s), 0)


# ------------------------------------------------------------------ posing
def theta_row(row, t):
    return TL.theta(row, t)


def pelvis_world(t_char, theta_deg, own_q, lift=Vector(), extra=Quaternion()):
    sc = t_char.scale
    piv = seat_mw(t_char.row, t_char.letter, theta_deg)
    return (piv @ Matrix.Translation(CB.PELVIS - CB.HINGE + lift) @ (extra @ own_q).to_matrix().to_4x4()
            @ Matrix.Diagonal((sc, sc, sc, 1.0)))


def seat_local(t_char, p):
    return CB.seat_origin(t_char.row, t_char.letter) + Vector(p)


def front_back_point(row, letter, theta_deg, yp, zp, x=0.0):
    """Point on the rear face of seat (row, letter) in world space; yp/zp are hinge-local."""
    th = math.radians(theta_deg)
    o = CB.seat_origin(row, letter)
    dy = yp * math.cos(th) + zp * math.sin(th)
    dz = -yp * math.sin(th) + zp * math.cos(th)
    return o + Vector((x, CB.HINGE.y + dy, CB.HINGE.z + dz))


class Track:
    """Per-frame pose record for one rigged character."""

    def __init__(self, t_char):
        self.c = t_char
        self.f = []
        self.pel_q, self.pel_loc, self.root_loc, self.root_q = [], [], [], []
        self.neck = []
        self.arm = {"L": ([], []), "R": ([], [])}

    def push(self, frame, own_q, neck_q, hands, lift=Vector(), extra=Quaternion(), theta=None):
        c = self.c
        th = theta_row(c.row, TL.t_of(frame)) if theta is None else theta
        M = pelvis_world(c, th, own_q, lift, extra)
        self.f.append(frame)
        self.pel_q.append(tuple(extra @ own_q))
        self.pel_loc.append(tuple(CB.PELVIS - CB.HINGE + lift))
        self.neck.append(tuple(neck_q))
        for side, s in (("L", 1), ("R", -1)):
            h = hands.get(side)
            if h is None:
                q_sh, q_el = REST_SH[side], REST_EL[side]
            elif h[0] == "fk":
                q_sh, q_el = h[1], h[2]
            else:
                target, pole = h
                shoulder = Vector((s * T.SHOULDER[0], T.SHOULDER[1], T.SHOULDER[2]))
                q_sh, q_el = T.solve_arm(M, shoulder, target, pole, upper=T.UPPER * c.scale, fore=T.FORE * c.scale,
                                         reach=0.050 * c.scale)
            self.arm[side][0].append(tuple(q_sh))
            self.arm[side][1].append(tuple(q_el))
        return M

    def bake(self):
        c, F = self.c, self.f
        T.bake(c.j["pelvis"], "rotation_quaternion", F, self.pel_q)
        T.bake(c.j["pelvis"], "location", F, self.pel_loc)
        T.bake(c.j["neck"], "rotation_quaternion", F, self.neck)
        for side in "LR":
            T.bake(c.j["shoulder." + side], "rotation_quaternion", F, self.arm[side][0])
            T.bake(c.j["elbow." + side], "rotation_quaternion", F, self.arm[side][1])


REST_SH = {"L": qe(-18, 8, 0), "R": qe(-18, -8, 0)}
REST_EL = {"L": qe(-62, 0, -15), "R": qe(-62, 0, 15)}


def pel_local_pt(M, p):
    return M @ Vector(p)


def voice_env(who):
    from alienverse.video.anim import envelope, SR_ENV
    out = []
    for f, onset, w, _ in TL.VOICE:
        if w == who:
            out.append((onset - TL.VOICE_LEAD, envelope(os.path.join(AUDIO, f + ".mp3"))))
    def amount(t):
        for start, env in out:
            i = int((t - start) * SR_ENV)
            if 0 <= i < len(env):
                return float(env[i])
        return 0.0
    return amount


# ------------------------------------------------------------------ the big bake
def animate(scene, cast):
    F = range(1, TL.FRAMES + 1)
    # seat backs (all seats in a row share the angle)
    zero = [(0.0,) for f in F]
    for r in range(1, ROWS + 1):
        vals = [(-math.radians(theta_row(r, TL.t_of(f))),) for f in F]
        solo = r in (TL.RECL_ROW, TL.HANK_ROW, TL.GRAN_ROW, ROWS)     # only the C seat moves in these rows
        for L in "ABCDEF":
            T.bake(SEATS[(r, L)].pivot, "rotation_euler", list(F), vals if (not solo or L == "C") else zero)
    # laptop lids
    hv, gv = [], []
    for f in F:
        t = TL.t_of(f)
        hv.append((math.radians(min(TL.hank_lid_user(t), CB.lid_max(theta_row(TL.RECL_ROW, t)))),))
        gv.append((math.radians(min(TL.granny_lid_user(t), CB.lid_max(theta_row(TL.HANK_ROW, t)))),))
    T.bake(cast.hank_lap.lid, "rotation_euler", list(F), hv)
    T.bake(cast.gran_lap.lid, "rotation_euler", list(F), gv)
    # screen swap: "report sent" after Enter
    fe = TL.frame_of(TL.EV["enter"])
    for o, vis_before in ((cast.hank_lap.screen, True), (cast.sent, False)):
        for fr, vis in ((1, vis_before), (fe, not vis_before)):
            o.hide_render = not vis
            o.keyframe_insert("hide_render", frame=fr)
    animate_hank(cast)
    animate_recliner(cast)
    animate_granny(cast)
    animate_last(cast)
    animate_extras(cast)


def kb_target(c, side, t, rate=7.0, amp=0.012):
    """Hand over the keyboard of the laptop in front of character c, typing."""
    s = 1 if side == "L" else -1
    hy = -CB.ROW_PITCH + CB.HINGE.y + CB.LAPTOP_GAP
    ph = 0.0 if side == "L" else math.pi * 0.9
    up = max(0.0, math.sin(2 * math.pi * rate * t + ph)) * amp
    return seat_local(c, (s * 0.075, hy + 0.11, CB.TRAY_Z + CB.BASE_T + 0.032 + up))


def pole_out(c, side, M, back=0.15, down=-0.25, out=0.45):
    s = 1 if side == "L" else -1
    return M @ Vector((s * out, back, T.SHOULDER[2] + down))


def animate_hank(cast):
    h, lap = cast.hank, cast.hank_lap
    tr = Track(h)
    talk = voice_env("hank")
    EV = TL.EV
    for f in range(1, TL.FRAMES + 1):
        t = TL.t_of(f)
        th_front = theta_row(TL.RECL_ROW, t)
        # ---------------- body lean (own, on top of the seat) and head
        lean = blend(t, [(0, 9.0), (2.9, 9.0), (3.3, 2.0), (3.9, 4.0), (4.05, 14.0), (4.6, 12.0), (5.0, 3.0),
                         (6.8, 3.0), (6.92, -10.0), (7.25, -2.0), (8.1, 4.0), (9.2, 6.0), (9.9, 0.0),
                         (25.3, 0.0), (25.36, 12.0), (25.6, -4.0), (26.0, 0.0), (29.9, 0.0), (30.2, 9.0),
                         (31.6, 9.0), (31.9, -3.0), (33.8, -3.0), (34.2, 3.0), (34.6, 0.0)])
        nx = blend(t, [(0, 14.0), (2.9, 14.0), (3.2, 8.0), (3.9, 6.0), (4.1, -6.0), (4.9, -4.0), (5.2, 2.0),
                       (6.8, 6.0), (6.92, -12.0), (7.4, 4.0), (8.1, 0.0), (9.1, 6.0), (9.5, 14.0), (9.9, -4.0),
                       (11.0, -4.0), (11.4, -8.0), (12.4, -2.0), (25.2, -2.0), (25.35, -14.0), (25.6, -24.0),
                       (26.6, -18.0), (27.4, -6.0), (29.9, 4.0), (30.2, 12.0), (31.6, 12.0), (31.9, -4.0),
                       (34.0, -4.0), (34.3, 10.0), (34.6, -6.0)])
        nz = blend(t, [(0, 0.0), (4.1, 0.0), (4.3, 20.0), (4.85, 20.0), (5.1, 0.0), (7.1, 0.0), (7.35, 24.0), (9.0, 24.0), (9.3, 0.0), (10.6, 0.0), (11.1, -28.0),
                       (12.6, -28.0), (13.0, 0.0), (25.2, 0.0), (25.6, 8.0), (27.5, 8.0), (28.6, 0.0), (31.8, 0.0),
                       (32.1, 24.0), (33.8, 24.0), (34.0, 0.0), (34.3, 22.0), (34.7, 0.0)])
        own = qe(lean, 0, 0)
        neck = qe(nx, 0, nz)
        M = pelvis_world(h, theta_row(TL.HANK_ROW, t), own)
        hands = {}
        # ---------------- arms
        if t < 3.05:
            hands["L"] = (kb_target(h, "L", t), pole_out(h, "L", M))
            hands["R"] = (kb_target(h, "R", t), pole_out(h, "R", M))
        elif t < 3.85:
            k = TL.smooth((t - 3.05) / 0.3)
            for side, s in (("L", 1), ("R", -1)):
                rest = seat_local(h, (s * 0.12, -0.20, CB.TRAY_Z + 0.04))
                hands[side] = (vlerp(kb_target(h, side, 3.05), rest, k), pole_out(h, side, M))
        elif t < 4.75:
            # right hand taps the headrest of the seat in front (twice)
            tap = front_back_point(TL.RECL_ROW, "C", th_front, 0.13 + 0.045, 0.55, x=-0.05)
            nrm = front_back_point(TL.RECL_ROW, "C", th_front, 1.0, 0.55, x=-0.05) - \
                front_back_point(TL.RECL_ROW, "C", th_front, 0.0, 0.55, x=-0.05)
            nrm.normalize()
            poke = 0.0
            for tt in (4.05, 4.25):
                x = (t - tt) / 0.12
                if 0 <= x <= 1:
                    poke = max(poke, math.sin(math.pi * x))
            start = seat_local(h, (-0.12, -0.20, CB.TRAY_Z + 0.04))
            reach = TL.smooth((t - 3.85) / 0.18) * (1 - TL.smooth((t - 4.5) / 0.25))
            p = start.lerp(tap + nrm * (0.05 * (1 - poke)), reach)
            hands["R"] = (p, pole_out(h, "R", M, back=0.2, down=-0.35))
            hands["L"] = (seat_local(h, (0.12, -0.20, CB.TRAY_Z + 0.04)), pole_out(h, "L", M))
        elif t < 6.8:
            for side, s in (("L", 1), ("R", -1)):
                hands[side] = (seat_local(h, (s * 0.12, -0.20, CB.TRAY_Z + 0.04)), pole_out(h, side, M))
        elif t < 7.6:
            # CLAP: hands yanked up and back
            k = TL.smooth((t - 6.8) / 0.12) * (1 - TL.smooth((t - 7.25) / 0.35))
            for side, s in (("L", 1), ("R", -1)):
                a = seat_local(h, (s * 0.12, -0.20, CB.TRAY_Z + 0.04))
                b = M @ Vector((s * 0.22, -0.10, 0.50))
                hands[side] = (a.lerp(b, k), pole_out(h, side, M))
        elif t < 9.1:
            for side, s in (("L", 1), ("R", -1)):
                hands[side] = (M @ Vector((s * 0.07, -0.20, 0.08)), pole_out(h, side, M))
        elif t < 10.1:
            # left hand to the recline button on the aisle armrest
            btn = Vector((-0.20 + 0.012, CB.row_y(TL.HANK_ROW) - 0.17, 0.668))
            lap_pt = M @ Vector((0.07, -0.20, 0.08))
            k = TL.smooth((t - 9.1) / 0.35)
            press = 0.025 * max(0.0, math.sin(math.pi * min(1, max(0, (t - 9.55) / 0.25))))
            hands["L"] = (lap_pt.lerp(btn + Vector((0, 0, 0.035 - press)), k), pole_out(h, "L", M, out=0.5))
            hands["R"] = (M @ Vector((-0.07, -0.20, 0.08)), pole_out(h, "R", M))
        elif t < 25.3:
            # smug: hands behind the head
            k = TL.smooth((t - 10.1) / 0.45)
            for side, s in (("L", 1), ("R", -1)):
                lap_pt = M @ Vector((s * 0.07, -0.20, 0.08))
                bh = M @ Vector((s * 0.16, 0.10, 0.52))
                hands[side] = (lap_pt.lerp(bh, k), M @ Vector((s * 0.6, 0.0, 0.40)))
        elif t < 29.95:
            k = TL.smooth((t - 25.3) / 0.12)
            for side, s in (("L", 1), ("R", -1)):
                bh = M @ Vector((s * 0.16, 0.10, 0.52))
                up = M @ Vector((s * 0.24, -0.12, 0.46))
                lap_pt = M @ Vector((s * 0.09, -0.21, 0.10))
                p = bh.lerp(up, k)
                if t > 26.2:
                    p = up.lerp(lap_pt, TL.smooth((t - 26.2) / 0.5))
                hands[side] = (p, pole_out(h, side, M))
        elif t < 30.5:
            # open the lid: both hands on the top edge
            th = math.radians(min(TL.hank_lid_user(t), CB.lid_max(th_front)))
            hy = -CB.ROW_PITCH + CB.HINGE.y + CB.LAPTOP_GAP
            for side, s in (("L", 1), ("R", -1)):
                edge = seat_local(h, (s * 0.10, hy + CB.LID_L * math.cos(th) + 0.02, CB.TRAY_Z + CB.BASE_T + CB.LID_L * math.sin(th)))
                lap_pt = M @ Vector((s * 0.09, -0.21, 0.10))
                k = TL.smooth((t - 29.95) / 0.12)
                hands[side] = (lap_pt.lerp(edge, k), pole_out(h, side, M))
        elif t < 31.75:
            k = TL.smooth((t - 30.5) / 0.15)
            for side in "LR":
                kt = kb_target(h, side, t, rate=11.0, amp=0.016)
                if side == "R" and 31.25 < t < 31.75:
                    # ENTER: big wind-up and slam
                    x = (t - 31.25) / 0.3
                    lift = 0.12 * math.sin(math.pi * min(1.0, x)) if x < 1 else 0.0
                    kt = kb_target(h, "R", 31.0, amp=0) + Vector((-0.06, 0.02, lift))
                hands[side] = (kt, pole_out(h, side, M))
        elif t < 34.0:
            # happy: arms up a little, then relaxed on the lap
            for side, s in (("L", 1), ("R", -1)):
                a = kb_target(h, side, 31.7, amp=0)
                b = M @ Vector((s * 0.26, -0.12, 0.52))
                c = M @ Vector((s * 0.09, -0.21, 0.10))
                p = a.lerp(b, TL.smooth((t - 31.75) / 0.25))
                if t > 32.9:
                    p = b.lerp(c, TL.smooth((t - 32.9) / 0.5))
                hands[side] = (p, pole_out(h, side, M))
        elif t < 34.9:
            btn = Vector((-0.20 + 0.012, CB.row_y(TL.HANK_ROW) - 0.17, 0.668))
            lap_pt = M @ Vector((0.09, -0.21, 0.10))
            k = TL.smooth((t - 34.0) / 0.3) * (1 - TL.smooth((t - 34.6) / 0.3))
            hands["L"] = (lap_pt.lerp(btn + Vector((0, 0, 0.03)), k), pole_out(h, "L", M, out=0.5))
            hands["R"] = (M @ Vector((-0.09, -0.21, 0.10)), pole_out(h, "R", M))
        else:
            k = TL.smooth((t - 34.9) / 0.45)
            for side, s in (("L", 1), ("R", -1)):
                lap_pt = M @ Vector((s * 0.09, -0.21, 0.10))
                bh = M @ Vector((s * 0.16, 0.10, 0.52))
                hands[side] = (lap_pt.lerp(bh, k), M @ Vector((s * 0.6, 0.0, 0.40)))
        tr.push(f, own, neck, hands)
        # ---------------- face
        if t < 2.9:
            e = dict(eyes="open", brows="none", mouth="smile")
        elif t < 3.85:
            e = dict(eyes="wide", brows="worried", mouth="o")
        elif t < 4.9:
            e = dict(eyes="open", brows="raised", mouth="smile")
        elif t < 6.8:
            e = dict(eyes="squint", brows="flat", mouth="flat")
        elif t < 7.25:
            e = dict(eyes="wide", brows="worried", mouth="o")
        elif t < 8.1:
            e = dict(eyes="squint", brows="angry", mouth="frown")
        elif t < 9.9:
            e = dict(eyes="open", brows="angry", mouth="smirk")
        elif t < 25.3:
            e = dict(eyes="happy", brows="none", mouth="smirk") if not (10.9 < t < 12.7) else \
                dict(eyes="open", brows="smug", mouth="smirk")
        elif t < 26.1:
            e = dict(eyes="wide", brows="worried", mouth="o")
        elif t < 30.0:
            e = dict(eyes="open", brows="raised", mouth="grin")
        elif t < 31.6:
            e = dict(eyes="open", brows="angry", mouth="smirk")
        elif t < 34.0:
            e = dict(eyes="happy", brows="none", mouth="grin")
        else:
            e = dict(eyes="happy", brows="none", mouth="smirk")
        a = talk(t)
        h.set_expr(f, eyes=e["eyes"], brows=e["brows"])
        h.key_talk(f, a, e["mouth"])
    tr.bake()


def animate_recliner(cast):
    c = cast.recl
    tr = Track(c)
    EV = TL.EV
    L0 = EV["launch"]
    piv = c.j["pillow"]
    for f in range(1, TL.FRAMES + 1):
        t = TL.t_of(f)
        lean = blend(t, [(0, -3.0), (6.5, -3.0), (6.62, -10.0), (6.95, -6.0), (25.4, -6.0), (25.5, 6.0), (26.6, 0.0)])
        nx = blend(t, [(0, 12.0), (5.0, 12.0), (5.4, 8.0), (6.4, 8.0), (6.7, 4.0), (7.3, 10.0), (25.4, 10.0)])
        nz = blend(t, [(0, 0.0), (5.0, 0.0), (5.5, 32.0), (6.5, 32.0), (7.1, 10.0), (8.5, 0.0)])
        lift, extra = Vector(), Quaternion()
        if t >= L0:
            x = t - L0
            # catapult: up, a back-flip, back down into the seat with a bounce
            up = 0.0
            if x < 1.05:
                up = 4.2 * x - 4.0 * x * x            # peak ~1.1 m at x ~0.52
            elif x < 1.35:
                y = x - 1.05
                up = 0.18 * math.sin(math.pi * y / 0.3)
            lift = Vector((0, -0.05 * min(x, 1.0) * (1 if x < 1.05 else 0), max(0.0, up)))
            spin = min(1.0, x / 1.0)
            extra = qe(-360.0 * TL.smooth(spin), 0, 0) if x < 1.05 else Quaternion()
            nx = blend(x, [(0, -10.0), (0.2, 20.0), (1.2, 10.0), (1.6, -6.0)])
            nz = 8.0 * math.sin(x * 9) * math.exp(-max(0.0, x - 1.2) * 1.5) if x > 1.2 else 0.0
        own = qe(lean, 0, 0)
        neck = qe(nx, 0, nz)
        M = pelvis_world(c, theta_row(c.row, t), own, lift, extra)
        hands = {}
        if t < L0:
            for side, s in (("L", 1), ("R", -1)):
                hands[side] = (M @ Vector((s * 0.16, 0.10, 0.52)), M @ Vector((s * 0.6, 0.0, 0.40)))
        elif t < L0 + 1.4:
            x = t - L0
            for side, s in (("L", 1), ("R", -1)):
                flail = Vector((s * 0.25, -0.05 + 0.08 * math.sin(x * 25 + s), 0.55 + 0.06 * math.sin(x * 31)))
                hands[side] = (M @ flail, M @ Vector((s * 0.6, 0.1, 0.3)))
        else:
            for side, s in (("L", 1), ("R", -1)):
                hands[side] = (M @ Vector((s * 0.17, -0.05, 0.02)), M @ Vector((s * 0.5, 0.1, 0.2)))
        tr.push(f, own, neck, hands, lift=lift, extra=extra)
        # root follows the launch too (legs)
        if f == 1 or t >= L0 - 0.05:
            c.j["root"].location = CB.PELVIS + lift
            c.j["root"].rotation_quaternion = extra
            c.j["root"].keyframe_insert("location", frame=f)
            c.j["root"].keyframe_insert("rotation_quaternion", frame=f)
        if t < 5.2:
            e = dict(eyes="open", brows="smug", mouth="smirk")
        elif t < L0:
            e = dict(eyes="open", brows="smug", mouth="grin" if 5.9 < t < 7.2 else "smirk")
        elif t < L0 + 1.4:
            e = dict(eyes="wide", brows="worried", mouth="o")
        else:
            e = dict(eyes="wide", brows="worried", mouth="flat")
        c.set_expr(f, **e)
    tr.bake()
    # neck pillow: attached until the launch, then a free object flies off
    fl = TL.frame_of(L0 + 0.10)
    scene = bpy.context.scene
    scene.frame_set(fl)
    bpy.context.view_layer.update()
    src = next(o for o in piv.children)
    mw0 = src.matrix_world.copy()
    src.hide_render = False
    src.keyframe_insert("hide_render", frame=1)
    src.hide_render = True
    src.keyframe_insert("hide_render", frame=fl)
    fp = cast.pillow_free
    fp.hide_render = True
    fp.keyframe_insert("hide_render", frame=1)
    fp.hide_render = False
    fp.keyframe_insert("hide_render", frame=fl)
    p0 = mw0.to_translation()
    r0 = mw0.to_euler('XYZ')
    sc = mw0.to_scale()
    fp.scale = sc
    # flight: an arc over the seats, straight into the s19 lens, spinning
    P1 = Vector((-0.22, -0.84, 0.86))
    tf = 28.45 - (L0 + 0.10)
    frames, locs, rots = [], [], []
    for f in range(fl, TL.FRAMES + 1):
        x = min((f - fl) / TL.FPS, tf)
        u = x / tf
        p = p0.lerp(P1, u) + Vector((0, 0, 1.15 * math.sin(math.pi * u)))
        frames.append(f)
        locs.append(tuple(p))
        rots.append((r0.x + 5.0 * x, r0.y + 2.0 * x, r0.z + 6.0 * x))
    T.bake(fp, "location", frames, locs)
    T.bake(fp, "rotation_euler", frames, rots)


def animate_granny(cast):
    g = cast.gran
    tr = Track(g)
    EV = TL.EV
    for f in range(1, TL.FRAMES + 1):
        t = TL.t_of(f)
        sigh = 0.0
        x = t - EV["granny_sigh"]
        if 0 <= x <= 0.9:
            sigh = math.sin(math.pi * x / 0.9)
        lean = 7.0 - 5.0 * sigh
        nx = blend(t, [(0, 12.0), (10.0, 12.0), (10.3, 0.0), (11.2, 0.0)]) - 10.0 * sigh
        if t > 12.25:
            lean = blend(t, [(12.25, 2.0), (12.8, 0.0)])
            nx = blend(t, [(12.25, 0.0), (33.6, 0.0), (34.0, 12.0), (34.8, 12.0), (35.2, -8.0), (38.0, -8.0)])
        own = qe(lean, 0, 0)
        neck = qe(nx, 0, 0)
        M = pelvis_world(g, theta_row(g.row, t), own)
        hands = {}
        typing = t < 10.0 or t > 33.6
        if typing:
            for side in "LR":
                hands[side] = (kb_target(g, side, t, rate=3.0, amp=0.010), pole_out(g, side, M))
        elif t < 12.0:
            for side, s in (("L", 1), ("R", -1)):
                a = kb_target(g, side, 10.0, amp=0)
                b = M @ Vector((s * 0.07, -0.20, 0.08))
                hands[side] = (a.lerp(b, TL.smooth((t - 10.0) / 0.4)), pole_out(g, side, M))
        elif t < 12.8:
            btn = Vector((-0.20 + 0.012, CB.row_y(TL.GRAN_ROW) - 0.17, 0.668))
            lap_pt = M @ Vector((0.07, -0.20, 0.08))
            k = TL.smooth((t - 11.75) / 0.3) * (1 - TL.smooth((t - 12.45) / 0.3))
            hands["L"] = (lap_pt.lerp(btn + Vector((0, 0, 0.03)), k), pole_out(g, "L", M, out=0.5))
            hands["R"] = (M @ Vector((-0.07, -0.20, 0.08)), pole_out(g, "R", M))
        else:
            for side, s in (("L", 1), ("R", -1)):
                a = M @ Vector((s * 0.07, -0.20, 0.08))
                hands[side] = (a, pole_out(g, side, M))
            if t > 33.0:
                k = TL.smooth((t - 33.0) / 0.6)
                for side in "LR":
                    hands[side] = (hands[side][0].lerp(kb_target(g, side, t, rate=3.0, amp=0.010), k), hands[side][1])
        tr.push(f, own, neck, hands)
        if t < 10.2:
            e = dict(eyes="open", brows="none", mouth="smile")
        elif t < 11.2:
            e = dict(eyes="open", brows="raised", mouth="o")
        elif t < 12.9:
            e = dict(eyes="closed", brows="none", mouth="flat")
        elif t < 25.15:
            e = dict(eyes="closed", brows="none", mouth="smile")
        elif t < 25.8:
            e = dict(eyes="wide", brows="worried", mouth="o")
        elif t < 34.7:
            e = dict(eyes="open", brows="none", mouth="smile")
        else:
            e = dict(eyes="open", brows="worried", mouth="o")
        g.set_expr(f, **e)
    tr.bake()


def animate_last(cast):
    c = cast.last
    tr = Track(c)
    EV = TL.EV
    for f in range(1, TL.FRAMES + 1):
        t = TL.t_of(f)
        push = 0.0
        x = t - EV["last_push"]
        if 0 <= x <= 0.35:
            push = math.sin(math.pi * x / 0.35)
        jolt = 0.0
        x2 = t - EV["thunk"]
        if 0 <= x2 <= 0.4:
            jolt = math.exp(-x2 * 8) * math.sin(x2 * 40)
        lean = 2.0 - 12.0 * push + 8.0 * jolt
        nx = blend(t, [(0, 4.0), (18.4, 4.0), (18.8, -6.0), (20.5, -6.0), (20.9, -32.0), (21.4, -32.0), (21.8, -8.0), (25.0, -8.0), (25.6, 0.0)])
        nz = blend(t, [(0, 0.0), (20.5, 0.0), (20.9, 24.0), (21.4, 24.0), (21.8, 32.0), (23.0, 32.0), (23.5, 0.0)])
        own = qe(lean, 0, 0)
        neck = qe(nx, 0, nz)
        M = pelvis_world(c, theta_row(c.row, t), own)
        hands = {}
        if 19.85 < t < 20.6:
            btn = Vector((-0.20 + 0.012, CB.row_y(ROWS) - 0.17, 0.668))
            lap_pt = M @ Vector((0.07, -0.20, 0.08))
            k = TL.smooth((t - 19.85) / 0.25) * (1 - TL.smooth((t - 20.4) / 0.2))
            press = 0.02 * max(0.0, math.sin(math.pi * min(1, max(0, (t - 20.1) / 0.2))))
            hands["L"] = (lap_pt.lerp(btn + Vector((0, 0, 0.035 - press)), k), pole_out(c, "L", M, out=0.5))
            hands["R"] = (M @ Vector((-0.07, -0.20, 0.08)), pole_out(c, "R", M))
        elif 23.0 < t < 25.5:
            for side, s in (("L", 1), ("R", -1)):
                hands[side] = (M @ Vector((s * 0.22, -0.08, 0.48)), pole_out(c, side, M))
        else:
            for side, s in (("L", 1), ("R", -1)):
                hands[side] = (M @ Vector((s * 0.07, -0.20, 0.08)), pole_out(c, side, M))
        tr.push(f, own, neck, hands)
        if t < 18.4:
            e = dict(eyes="open", brows="none", mouth="smile")
        elif t < 20.45:
            e = dict(eyes="wide", brows="raised", mouth="o")
        elif t < 21.6:
            e = dict(eyes="wide", brows="worried", mouth="flat")
        elif t < 23.0:
            e = dict(eyes="squint", brows="worried", mouth="frown")
        elif t < 25.5:
            e = dict(eyes="open", brows="raised", mouth="grin")
        else:
            e = dict(eyes="open", brows="none", mouth="smile")
        c.set_expr(f, **e)
    tr.bake()


def animate_extras(cast):
    for t in cast.extras:
        if t.mood == "sleep":
            t.set_expr(1, eyes="closed", mouth="smile")
        elif t.mood == "flat":
            t.set_expr(1, eyes="open", mouth="flat")
        else:
            t.set_expr(1, eyes="open", mouth="smile")
        # surprise when their seat snaps upright, back to normal after
        if t.row in TL.WAVE_ROWS:
            t.set_expr(TL.frame_of(TL.wave_time(t.row) + 0.1), eyes="closed", mouth="smile")
            fb = TL.frame_of(TL.bounce_time(t.row))
            t.set_expr(fb, eyes="wide", mouth="o")
            t.set_expr(fb + 24, eyes="open", mouth="smile")


# ------------------------------------------------------------------ cameras
def look(loc, target, roll=0.0):
    d = Vector(target) - Vector(loc)
    q = d.to_track_quat('-Z', 'Y')
    if roll:
        q = q @ Quaternion((0, 0, 1), math.radians(roll))
    return q


def head_of(c, f):
    bpy.context.scene.frame_set(f)
    return c.j["head"].matrix_world.to_translation()


def cam_keys(name):
    """Per-shot camera: [(t, loc, target, lens)], dof focus, shake events."""
    yH = CB.row_y(TL.HANK_ROW)
    yR = CB.row_y(TL.RECL_ROW)
    yG = CB.row_y(TL.GRAN_ROW)
    yL = CB.row_y(ROWS)
    xs = -0.44
    scr = Vector((xs, yH - 0.48, 0.83))
    shots = {
        "s01_ots_typing": [(0.0, (0.14, yH + 0.58, 1.42), (xs + 0.02, yH - 0.58, 0.84), 33), (1.6, (0.10, yH + 0.44, 1.37), (xs + 0.02, yH - 0.58, 0.84), 40)],
        "s02_aisle_twoshot": [(1.6, (0.50, yH - 1.30, 1.25), (xs - 0.05, yH - 0.45, 0.90), 24), (3.0, (0.48, yH - 1.22, 1.24), (xs - 0.05, yH - 0.45, 0.90), 25)],
        "s03_slit": [(3.0, (-0.06, yH - 0.24, 0.93), (xs + 0.02, yH - 0.42, 0.79), 26), (4.0, (-0.07, yH - 0.27, 0.92), (xs + 0.02, yH - 0.42, 0.79), 29)],
        "s04_tap": [(4.0, (0.42, yH - 0.88, 1.18), (xs - 0.05, yH - 0.28, 0.96), 26), (5.0, (0.40, yH - 0.84, 1.17), (xs - 0.05, yH - 0.28, 0.96), 27)],
        "s05_recliner": [(5.0, (0.10, yR - 1.05, 1.20), (xs, yR + 0.20, 0.98), 34), (6.5, (0.06, yR - 0.85, 1.16), (xs, yR + 0.22, 0.98), 36)],
        "s06_clap": [(6.5, (0.04, yH + 0.30, 1.31), (xs, yH - 0.45, 0.80), 36), (7.2, (0.03, yH + 0.27, 1.30), (xs, yH - 0.45, 0.80), 38)],
        "s07_mutter": [(7.2, (0.12, yH - 0.52, 0.99), (xs, yH - 0.02, 0.96), 30), (8.1, (0.11, yH - 0.48, 0.99), (xs, yH - 0.02, 0.96), 33)],
        "s08_determined": [(8.1, (0.12, yH - 0.50, 0.98), (xs, yH - 0.02, 0.97), 32), (9.2, (0.11, yH - 0.44, 0.98), (xs, yH - 0.02, 0.97), 38)],
        "s09_button": [(9.2, (0.16, yH - 0.38, 0.92), (-0.19, yH - 0.17, 0.67), 34), (9.9, (0.15, yH - 0.36, 0.90), (-0.19, yH - 0.17, 0.67), 36)],
        "s10_passback": [(9.9, (0.15, yH - 0.48, 1.10), (xs, yH + 0.30, 0.90), 20), (11.3, (0.15, yH - 0.42, 1.10), (xs, yH + 0.38, 0.90), 21)],
        "s11_granny": [(11.3, (0.12, yG - 0.58, 1.05), (xs, yG, 0.92), 30), (13.0, (0.12, yG - 0.50, 1.03), (xs, yG + 0.05, 0.91), 32)],
        "s12_wave_aisle": [(13.0, (0.0, yG - 0.4, 1.55), (0.0, yG + 6.0, 0.80), 22), (16.5, (0.0, yG + 2.6, 1.50), (0.0, yG + 9.0, 0.80), 22)],
        "s13_wave_side": [(16.5, (-3.0, CB.row_y(9.5), 1.95), (-0.3, CB.row_y(14), 0.75), 21), (18.5, (-3.0, CB.row_y(12.5), 1.95), (-0.3, CB.row_y(17), 0.75), 21)],
        "s14_wave_back": [(18.5, (0.0, CB.row_y(13), 1.50), (0.0, yL + 0.5, 0.85), 24), (20.0, (0.0, CB.row_y(15.5), 1.45), (0.0, yL + 0.5, 0.85), 26)],
        "s15_lastrow": [(20.0, (0.14, yL - 0.95, 1.10), (xs, yL + 0.10, 1.14), 28), (20.6, (0.14, yL - 0.95, 1.10), (xs, yL + 0.10, 1.14), 28),
                        (23.0, (0.12, yL - 0.84, 1.00), (xs, yL + 0.15, 1.12), 31)],
        "s16_bounce": [(23.0, (0.0, yL - 0.2, 1.55), (0.0, yL - 6.0, 0.85), 22), (25.1, (0.0, yL - 4.0, 1.50), (0.0, yL - 10.0, 0.85), 22)],
        "s17_hank_jolt": [(25.1, (0.18, yH - 0.45, 1.08), (xs, yH + 0.18, 0.92), 24), (25.45, (0.18, yH - 0.42, 1.08), (xs, yH + 0.18, 0.92), 25)],
        "s18_launch": [(25.45, (0.15, yR - 1.15, 0.95), (xs, yR + 0.10, 1.20), 20), (26.2, (0.15, yR - 1.15, 1.00), (xs, yR - 0.05, 1.55), 20),
                       (27.4, (0.14, yR - 1.10, 1.00), (xs, yR + 0.10, 1.10), 21)],
        "s19_pillow": [(27.4, (-0.22, -0.95, 0.85), (xs + 0.1, yR, 1.25), 26), (28.6, (-0.22, -0.98, 0.85), (xs + 0.1, yR, 1.15), 26)],
        "s20_dazed": [(28.6, (0.12, yR - 0.95, 1.18), (xs, yR + 0.25, 0.96), 30), (30.0, (0.10, yR - 0.85, 1.16), (xs, yR + 0.25, 0.96), 32)],
        "s21_sent": [(30.0, (0.02, yH + 0.50, 1.33), (xs + 0.02, yH - 0.60, 0.84), 31), (32.0, (-0.02, yH + 0.36, 1.28), (xs + 0.02, yH - 0.60, 0.84), 35)],
        "s22_happy": [(32.0, (0.12, yH - 0.54, 1.00), (xs, yH - 0.02, 0.98), 29), (34.0, (0.11, yH - 0.48, 0.99), (xs, yH - 0.02, 0.98), 32)],
        "s23_little": [(34.0, (0.18, yH - 0.48, 1.06), (xs, yH + 0.22, 0.90), 23), (35.0, (0.18, yH - 0.44, 1.06), (xs, yH + 0.28, 0.90), 24)],
        "s24_pullback": [(35.0, (0.02, yH + 0.45, 1.32), (xs + 0.02, yH - 0.60, 0.84), 31), (35.6, (0.02, yH + 0.45, 1.32), (xs + 0.02, yH - 0.60, 0.84), 31),
                         (37.0, (0.02, yG + 0.52, 1.34), (xs + 0.02, yG - 0.60, 0.84), 30), (38.0, (-0.01, yG + 0.44, 1.31), (xs + 0.02, yG - 0.60, 0.84), 32)],
    }
    shake = {"s06_clap": [(TL.EV["clap"], 0.018)], "s15_lastrow": [(TL.EV["thunk"], 0.025)],
             "s16_bounce": [(23.05, 0.01)], "s17_hank_jolt": [(25.3, 0.02)], "s18_launch": [(25.48, 0.03)]}
    return shots[name], shake.get(name, [])


def make_camera(scene, name):
    keys, shakes = cam_keys(name)
    cd = bpy.data.cameras.new("Cam")
    cd.sensor_width = 36
    cd.clip_start = 0.02
    cam = bpy.data.objects.new("Cam", cd)
    scene.collection.objects.link(cam)
    cam.rotation_mode = 'QUATERNION'
    scene.camera = cam
    f0, f1 = TL.shot_frames(name)
    F, L, R, LE = [], [], [], []
    rng = np.random.default_rng(7)
    for f in range(f0, f1 + 1):
        t = TL.t_of(f)
        loc = blend(t, [(k[0], Vector(k[1])) for k in keys])
        tgt = blend(t, [(k[0], Vector(k[2])) for k in keys])
        lens = blend(t, [(k[0], float(k[3])) for k in keys])
        # gentle handheld drift + impact shakes
        drift = Vector((math.sin(t * 1.3) * 0.004, math.sin(t * 0.9 + 1) * 0.003, math.sin(t * 1.7 + 2) * 0.003))
        for ts, amp in shakes:
            x = t - ts
            if 0 <= x < 0.5:
                k = amp * math.exp(-x * 9)
                drift += Vector((math.sin(x * 70) * k, math.sin(x * 55 + 1) * k * 0.6, math.sin(x * 63 + 2) * k))
        F.append(f)
        L.append(tuple(Vector(loc) + drift))
        R.append(tuple(look(Vector(loc) + drift, tgt)))
        LE.append(lens)
    T.bake(cam, "location", F, L)
    T.bake(cam, "rotation_quaternion", F, R)
    T.bake(cd, "lens", F, [(v,) for v in LE])
    return cam


def shot_overrides(scene, name):
    """Per-shot set dressing (cut-away walls etc.). Returns an undo function."""
    undo = []
    if name == "s13_wave_side":
        bg = scene.world.node_tree.nodes["Background"]
        c0, s0 = tuple(bg.inputs[0].default_value), bg.inputs[1].default_value
        bg.inputs[0].default_value = (0.32, 0.58, 0.98, 1)
        bg.inputs[1].default_value = 1.0
        undo.append(lambda: (bg.inputs[0].__setattr__("default_value", c0), bg.inputs[1].__setattr__("default_value", s0)))
        for o in bpy.data.objects:
            if o.type not in ('MESH', 'CURVE') or o.hide_render:
                continue
            x = o.matrix_world.to_translation().x
            if o.name == "CabinShellL" or \
                    (o.name.startswith(("Bins-1", "PSU-1", "Cove-1", "BinGroove", "BinHandle")) and x < 0) or \
                    (o.name.startswith(("Win", "Shade")) and x < -1.0) or (o.name.startswith("ReadLight") and x < 0):
                o.hide_render = True
                undo.append(lambda o=o: setattr(o, "hide_render", False))
    return lambda: [u() for u in undo]


def render_shot(scene, name, out, step=1, frames=None):
    for o in [o for o in bpy.data.objects if o.name == "Cam"]:
        bpy.data.objects.remove(o, do_unlink=True)
    make_camera(scene, name)
    undo = shot_overrides(scene, name)
    f0, f1 = TL.shot_frames(name)
    fr = frames or list(range(f0, f1 + 1, step))
    for f in fr:
        path = os.path.join(out, f"f{f:04d}.png")
        if os.path.exists(path) and os.path.getsize(path) > 0:
            continue
        scene.frame_set(f)
        t1 = time.time()
        C.render_to(scene, path)
        print(f"frame {f} {name} {time.time() - t1:.1f}s", flush=True)
    undo()


# ------------------------------------------------------------------ main
def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--shot", default="s01_ots_typing")
    ap.add_argument("--out", default=os.path.join(ROOT, "frames_hank"))
    ap.add_argument("--still", type=int, default=None, help="render a single frame (absolute frame number)")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--frames", default=None, help="a-b subset")
    ap.add_argument("--save", default=None, help="save .blend")
    ap.add_argument("--stills", default=None, help="shot:frame,shot:frame ... preview stills in one run")
    ap.add_argument("--all", action="store_true", help="render every shot in order (resumable)")
    ap.add_argument("--only", default=None, help="with --all: comma list of shots")
    ap.add_argument("--step", type=int, default=1)
    ap.add_argument("--res", type=int, default=None, help="resolution percentage override")
    a = ap.parse_args(argv)
    t0 = time.time()
    scene, cast = build_all(a.preview)
    light_and_render(scene, a.preview, a.samples)
    print(f"built in {time.time() - t0:.1f}s", flush=True)
    animate(scene, cast)
    print(f"animated in {time.time() - t0:.1f}s", flush=True)
    if a.stills:
        os.makedirs(a.out, exist_ok=True)
        for spec in a.stills.split(","):
            shot, fr = spec.split(":")
            for o in [o for o in bpy.data.objects if o.name == "Cam"]:
                bpy.data.objects.remove(o, do_unlink=True)
            make_camera(scene, shot)
            undo = shot_overrides(scene, shot)
            scene.frame_set(int(fr))
            C.render_to(scene, os.path.join(a.out, f"{shot}_{int(fr):04d}.png"))
            undo()
            print("still", spec, flush=True)
        return
    os.makedirs(a.out, exist_ok=True)
    if a.res:
        scene.render.resolution_percentage = a.res
    if a.all:
        names = [n for _, _, n in TL.SHOTS]
        if a.only:
            names = [n for n in names if n in a.only.split(",")]
        for n in names:
            render_shot(scene, n, a.out, step=a.step)
        print("ALL_DONE", flush=True)
        return
    if a.still is not None:
        make_camera(scene, a.shot)
        undo = shot_overrides(scene, a.shot)
        scene.frame_set(a.still)
        C.render_to(scene, os.path.join(a.out, f"{a.shot}_{a.still:04d}.png"))
        undo()
        return
    frames = None
    if a.frames:
        x, y = a.frames.split("-")
        frames = list(range(int(x), int(y) + 1))
    render_shot(scene, a.shot, a.out, step=a.step, frames=frames)


if __name__ == "__main__":
    main()
