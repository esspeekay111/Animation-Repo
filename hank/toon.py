"""Hank-style toon characters: big glossy white sphere head, egg body with three
white buttons, thin black stick limbs, puffy white gloves and oval white feet.

Every character is a small hierarchy of empties (no armature) so poses are
plain rotations that can be baked per frame from Python:

  root (seat / world placement, legs hang from it)
   +- pelvis (upper body: lean / recline)
   |   +- torso, buttons
   |   +- neck -> head (face parts, cap, glasses ...)
   |   +- shoulder.L/R -> elbow -> wrist -> glove
   +- hip.L/R -> knee -> ankle -> foot

Local frame: facing -Y, up +Z; the character's left side is +X ("L").
Face parts are swappable (eyes / brows / mouth variants) and switched with
hide_render keyframes.
"""
import math
import bmesh
import bpy
from mathutils import Matrix, Quaternion, Vector

from alienverse.lib import common as C


def srgb(r, g, b):
    return tuple(((c / 255 + 0.055) / 1.055) ** 2.4 for c in (r, g, b))


# reference colours sampled from the source video
HANK_TEAL = srgb(89, 182, 165)
CAP_RED = srgb(250, 104, 94)
HEAD_WHITE = (0.74, 0.74, 0.75)
INK = (0.012, 0.011, 0.012)

R_HEAD = 0.17          # head radius
TORSO = (0.15, 0.13, 0.20)   # torso radii (x, y, z); centre at pelvis + (0, 0, 0.19)
NECK_Z = 0.36
HEAD_UP = 0.145        # head centre above the neck pivot
SHOULDER = (0.138, 0.0, 0.30)
UPPER, FORE = 0.155, 0.150
HIP = (0.062, 0.0, 0.04)
THIGH, SHIN = 0.25, 0.36


# ------------------------------------------------------------------ materials
def mat(name, color, rough=0.45, coat=0.0, metal=0.0, emit=None, es=0.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    return C.principled(name, color, rough=rough, coat=coat, metal=metal, emission=emit, emit_strength=es)


def _empty(name, coll, parent=None, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = 0.03
    coll.objects.link(e)
    if parent is not None:
        e.parent = parent
    e.location = loc
    e.rotation_mode = 'QUATERNION'
    return e


def _attach(o, parent, loc=(0, 0, 0)):
    o.parent = parent
    o.matrix_parent_inverse = Matrix.Identity(4)
    o.location = loc
    return o


def _sphere(name, coll, r, scale=(1, 1, 1), seg=32, rings=16):
    o = C.uv_sphere(name, r, seg=seg, rings=rings, coll=coll)
    o.scale = scale
    return o


def _limb(name, coll, length, r, material):
    """Cylinder from the joint (origin) down to (0, 0, -length) + round end cap."""
    o = C.cylinder(name, r=r, depth=length, seg=16, coll=coll)
    o.data.transform(Matrix.Translation((0, 0, -length / 2)))
    C.smooth(o)
    C.assign(o, material)
    return o


def surface(u, v, R=R_HEAD, lift=0.0):
    """Point on the front of the head (head-local); u to the character's left (+X), v up."""
    w = max(0.0, 1 - u * u - v * v)
    return Vector((u, -math.sqrt(w), v)) * (R + lift)


def _face_disc(name, coll, u, v, rx, rz, depth, material, lift=0.0):
    """Flattened ellipsoid lying on the head surface (eye, mouth hole ...)."""
    o = _sphere(name, coll, 1.0, (rx, depth, rz), seg=24, rings=12)
    p = surface(u, v, lift=lift)
    o.location = p
    n = p.normalized()
    o.rotation_euler = (-n).to_track_quat('-Y', 'Z').to_euler()
    C.assign(o, material)
    return o


def _face_curve(name, coll, pts_uv, bevel, material, lift=0.004):
    pts = [tuple(surface(u, v, lift=lift)) for u, v in pts_uv]
    o = C.curve_tube(name, pts, bevel=bevel, coll=coll, res=8, bevel_res=3)
    C.assign(o, material)
    return o


def _arc(u0, u1, v_end, v_mid, n=9):
    out = []
    for i in range(n):
        t = i / (n - 1)
        u = u0 + (u1 - u0) * t
        k = 1 - (2 * t - 1) ** 2
        out.append((u, v_end + (v_mid - v_end) * k))
    return out


# ------------------------------------------------------------------ the character
class Toon:
    def __init__(self, name):
        self.name = name
        self.j = {}            # joints
        self.expr = {"eyes": {}, "brows": {}, "mouth": {}}
        self.talk = None
        self.state = {}
        self.extra = {}

    # -------------------------------------------------------- expressions
    def set_expr(self, frame, **kw):
        """Key the visible variant of each face group from `frame` on."""
        for group, variant in kw.items():
            if self.state.get(group) == variant and frame > 1:
                continue
            self.state[group] = variant
            for name, objs in self.expr[group].items():
                for o in objs:
                    o.hide_render = name != variant
                    o.hide_viewport = name != variant
                    o.keyframe_insert("hide_render", frame=frame)
                    o.keyframe_insert("hide_viewport", frame=frame)

    def key_talk(self, frame, amount, base_mouth):
        """Open mouth scaled by voice amplitude; hides the base mouth while talking."""
        a = max(0.0, min(1.0, amount))
        talking = a > 0.08
        self.set_expr(frame, mouth=("talk" if talking else base_mouth))
        t = self.talk
        t.scale = (0.030 + 0.012 * a, 0.006, 0.006 + 0.030 * a)
        t.keyframe_insert("scale", frame=frame)


def build(name, coll, body=HANK_TEAL, cap=CAP_RED, hair=None, bun=False, glasses=False,
          sunglasses=False, neck_pillow=None, scale=1.0, limb=INK, eyebrows=True, beanie=None):
    t = Toon(name)
    j = t.j
    white = mat("ToonHeadWhite", HEAD_WHITE, rough=0.28, coat=0.35)
    ink = mat("ToonInk", INK, rough=0.35)
    limb_m = mat("ToonLimb_%02x%02x%02x" % tuple(int(c * 255) for c in limb), limb, rough=0.4)
    body_m = mat("ToonBody_%02x%02x%02x" % tuple(int(c * 255) for c in body), body, rough=0.42, coat=0.15)
    glove_m = mat("ToonGlove", (0.80, 0.80, 0.81), rough=0.55)
    eye_m = mat("ToonEye", (0.010, 0.010, 0.011), rough=0.45)
    hl_m = C.emission_mat("ToonEyeHL", (1, 1, 1), 2.5)
    mouth_in = mat("ToonMouthIn", srgb(90, 20, 25), rough=0.6)
    tongue = mat("ToonTongue", srgb(235, 95, 110), rough=0.6)

    root = _empty(name, coll)
    root.empty_display_size = 0.1
    root.scale = (scale,) * 3
    j["root"] = root
    pelvis = _empty(name + "_pelvis", coll, root)
    j["pelvis"] = pelvis

    # torso: egg (a little wider at the bottom), three buttons
    torso = _sphere(name + "_torso", coll, 1.0, seg=40, rings=20)
    me = torso.data
    for v in me.vertices:
        z = v.co.z
        k = 1.0 - 0.07 * z
        v.co.x *= TORSO[0] * k
        v.co.y *= TORSO[1] * k
        v.co.z *= TORSO[2]
    me.update()
    C.assign(torso, body_m)
    _attach(torso, pelvis, (0, 0, 0.19))
    for i, z in enumerate((0.27, 0.20, 0.13)):
        zz = (z - 0.19) / TORSO[2]
        k = 1.0 - 0.07 * zz
        yf = -TORSO[1] * k * math.sqrt(max(0.0, 1 - zz * zz))
        b = _sphere(name + "_btn", coll, 0.0125, (1, 0.6, 1), seg=16, rings=8)
        C.assign(b, mat("ToonButton", (0.85, 0.85, 0.86), rough=0.3))
        _attach(b, pelvis, (0, yf + 0.002, z))

    # neck + head
    neck = _empty(name + "_neck", coll, pelvis, (0, 0, NECK_Z))
    j["neck"] = neck
    head = _empty(name + "_head", coll, neck, (0, 0, HEAD_UP))
    j["head"] = head
    hs = _sphere(name + "_headball", coll, R_HEAD, (1.0, 0.97, 0.98), seg=56, rings=28)
    C.assign(hs, white)
    _attach(hs, head)

    # eyes: open (black ovals + highlight), happy ^^, calm closed, wide rings, squint
    E = t.expr
    eu, ev = 0.38, 0.21
    def both(fn):
        return [fn(+1), fn(-1)]
    open_eyes = []
    for s in (+1, -1):
        e = _face_disc(name + "_eye", coll, s * eu, ev, 0.0150, 0.0190, 0.006, eye_m)
        _attach(e, head, e.location)
        h = _face_disc(name + "_eyehl", coll, s * eu + 0.035, ev + 0.045, 0.0042, 0.0042, 0.002, hl_m, lift=0.004)
        _attach(h, head, h.location)
        open_eyes += [e, h]
    E["eyes"]["open"] = open_eyes
    E["eyes"]["happy"] = [_attach(_face_curve(name + "_eyehap", coll, _arc(s * eu - 0.075, s * eu + 0.075, ev - 0.01, ev + 0.06, 7),
                                              0.0042, ink), head) for s in (1, -1)]
    E["eyes"]["closed"] = [_attach(_face_curve(name + "_eyecl", coll, _arc(s * eu - 0.075, s * eu + 0.075, ev + 0.005, ev - 0.045, 7),
                                               0.0040, ink), head) for s in (1, -1)]
    wide = []
    for s in (+1, -1):
        w = _face_disc(name + "_eyew", coll, s * eu, ev + 0.01, 0.028, 0.030, 0.006,
                       mat("ToonEyeWhite", (0.9, 0.9, 0.9), rough=0.2), lift=0.001)
        rim = _face_curve(name + "_eyewrim", coll, [(s * eu + 0.165 * math.cos(a), ev + 0.01 + 0.176 * math.sin(a))
                                                    for a in [i * 2 * math.pi / 16 for i in range(17)]], 0.0028, ink, lift=0.006)
        p = _face_disc(name + "_eyewp", coll, s * eu, ev + 0.01, 0.009, 0.010, 0.004, eye_m, lift=0.005)
        wide += [_attach(w, head, w.location), _attach(rim, head), _attach(p, head, p.location)]
    E["eyes"]["wide"] = wide
    E["eyes"]["squint"] = [_attach(_face_curve(name + "_eyesq", coll, [(s * eu - 0.08, ev + 0.01 * s), (s * eu + 0.08, ev - 0.01 * s)],
                                               0.0045, ink), head) for s in (1, -1)]

    # brows (none / angry / worried / raised / smug)
    bv = 0.375
    E["brows"]["none"] = []
    if eyebrows:
        E["brows"]["angry"] = [_attach(_face_curve(name + "_brA", coll, [(s * (eu + 0.10), bv + 0.04), (s * (eu - 0.09), bv - 0.05)],
                                                   0.0045, ink), head) for s in (1, -1)]
        E["brows"]["worried"] = [_attach(_face_curve(name + "_brW", coll, [(s * (eu + 0.10), bv - 0.03), (s * (eu - 0.09), bv + 0.04)],
                                                     0.0042, ink), head) for s in (1, -1)]
        E["brows"]["raised"] = [_attach(_face_curve(name + "_brR", coll, _arc(s * eu - 0.09, s * eu + 0.09, bv + 0.03, bv + 0.08, 7),
                                                    0.0040, ink), head) for s in (1, -1)]
        E["brows"]["smug"] = [_attach(_face_curve(name + "_brS", coll, _arc(eu - 0.09, eu + 0.09, bv + 0.05, bv + 0.10, 7), 0.0040, ink), head),
                              _attach(_face_curve(name + "_brS2", coll, [(-eu - 0.10, bv - 0.005), (-eu + 0.09, bv - 0.035)], 0.0042, ink), head)]
        E["brows"]["flat"] = [_attach(_face_curve(name + "_brF", coll, [(s * eu - 0.09, bv - 0.01), (s * eu + 0.09, bv - 0.01)],
                                                  0.0040, ink), head) for s in (1, -1)]

    # mouths
    mv = -0.24
    E["mouth"]["smile"] = [_attach(_face_curve(name + "_mSm", coll, _arc(-0.30, 0.30, mv + 0.05, mv - 0.07, 11), 0.0036, ink), head)]
    E["mouth"]["smirk"] = [_attach(_face_curve(name + "_mSk", coll, [(-0.22, mv - 0.01), (0.0, mv - 0.05), (0.18, mv - 0.03), (0.30, mv + 0.05)],
                                               0.0045, ink), head)]
    E["mouth"]["flat"] = [_attach(_face_curve(name + "_mFl", coll, [(-0.16, mv - 0.02), (0.16, mv - 0.02)], 0.0045, ink), head)]
    E["mouth"]["frown"] = [_attach(_face_curve(name + "_mFr", coll, _arc(-0.18, 0.18, mv - 0.07, mv - 0.01, 9), 0.0045, ink), head)]
    o_m = _face_disc(name + "_mO", coll, 0.0, mv - 0.04, 0.016, 0.020, 0.004, mouth_in, lift=0.0)
    o_rim = _face_curve(name + "_mOr", coll, [(0.094 * math.cos(a), mv - 0.04 + 0.118 * math.sin(a))
                                             for a in [i * 2 * math.pi / 16 for i in range(17)]], 0.0035, ink, lift=0.003)
    E["mouth"]["o"] = [_attach(o_m, head, o_m.location), _attach(o_rim, head)]
    # big open grin: dark D shape + tongue
    g = _face_disc(name + "_mGr", coll, 0.0, mv - 0.03, 0.045, 0.026, 0.004, mouth_in)
    g.data.transform(Matrix.Translation((0, 0, 0)))
    tg = _face_disc(name + "_mGt", coll, 0.0, mv - 0.075, 0.025, 0.010, 0.003, tongue, lift=0.002)
    E["mouth"]["grin"] = [_attach(g, head, g.location), _attach(tg, head, tg.location)]
    # gritted teeth: white bar + ink outline + centre line
    tb = _face_disc(name + "_mTb", coll, 0.0, mv - 0.02, 0.040, 0.013, 0.004, mat("ToonTeeth", (0.92, 0.92, 0.92), rough=0.3))
    tl = _face_curve(name + "_mTl", coll, [(-0.21, mv - 0.02), (0.21, mv - 0.02)], 0.0022, ink, lift=0.005)
    to = _face_curve(name + "_mTo", coll, [(0.24 * math.cos(a), mv - 0.02 + 0.085 * math.sin(a))
                                          for a in [i * 2 * math.pi / 20 for i in range(21)]], 0.0030, ink, lift=0.004)
    E["mouth"]["teeth"] = [_attach(tb, head, tb.location), _attach(tl, head), _attach(to, head)]
    # talking mouth (scaled per frame)
    tk = _sphere(name + "_mTalk", coll, 1.0, seg=24, rings=12)
    C.assign(tk, mouth_in)
    p = surface(0.0, mv - 0.03)
    _attach(tk, head, p)
    tk.rotation_euler = (-p.normalized()).to_track_quat('-Y', 'Z').to_euler()
    tk.scale = (0.03, 0.006, 0.012)
    t.talk = tk
    E["mouth"]["talk"] = [tk]

    # --------------------------------------------------- headwear / glasses
    if cap:
        cm = mat("ToonCap_%02x%02x%02x" % tuple(int(c * 255) for c in cap), cap, rough=0.5)
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=R_HEAD * 1.035)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < R_HEAD * 0.34], context='VERTS')
        for v in bm.verts:
            v.co.z = R_HEAD * 0.34 + (v.co.z - R_HEAD * 0.34) * 1.18
        crown = C.mesh_from_bmesh(name + "_cap", bm, coll)
        C.smooth(crown)
        sol = crown.modifiers.new("Sol", 'SOLIDIFY')
        sol.thickness = 0.01
        C.assign(crown, cm)
        _attach(crown, head)
        crown.rotation_euler = (math.radians(-6), 0, 0)
        btn = _sphere(name + "_capbtn", coll, 0.014, (1, 1, 0.6))
        C.assign(btn, cm)
        _attach(btn, head, (0, 0.016, R_HEAD * 0.34 + (R_HEAD * 1.035 - R_HEAD * 0.34) * 1.18))
        # bill: flat half-ellipse sticking out at the front of the crown rim
        bm = bmesh.new()
        n = 24
        verts = []
        zb = R_HEAD * 0.36
        rim_r = R_HEAD * 1.035 * math.sqrt(1 - 0.36 ** 2)
        for i in range(n + 1):
            a = math.pi * i / n
            x = math.cos(a) * rim_r * 0.98
            y_in = -math.sqrt(max(rim_r ** 2 - x * x, 0)) * 0.98
            y_out = y_in - 0.062 * math.sin(a) ** 0.6
            verts.append((bm.verts.new((x, y_in, zb)), bm.verts.new((x, y_out, zb - 0.012 * math.sin(a)))))
        for (a0, b0), (a1, b1) in zip(verts[:-1], verts[1:]):
            bm.faces.new((a0, a1, b1, b0))
        bill = C.mesh_from_bmesh(name + "_bill", bm, coll)
        sol = bill.modifiers.new("Sol", 'SOLIDIFY')
        sol.thickness = 0.010
        C.smooth(bill)
        C.assign(bill, cm)
        _attach(bill, head)
        bill.rotation_euler = (math.radians(-15), 0, 0)
    if hair:
        hm = mat("ToonHair_%02x%02x%02x" % tuple(int(c * 255) for c in hair), hair, rough=0.6)
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=R_HEAD * 1.03)
        # cover the top and the back; leave the face open
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -R_HEAD * 0.2 or
                                   (v.co.y < -R_HEAD * 0.35 and v.co.z < R_HEAD * 0.62)], context='VERTS')
        hc = C.mesh_from_bmesh(name + "_hair", bm, coll)
        C.smooth(hc)
        hc.modifiers.new("Sol", 'SOLIDIFY').thickness = 0.008
        C.assign(hc, hm)
        _attach(hc, head)
        if bun:
            b = _sphere(name + "_bun", coll, 0.062)
            C.assign(b, hm)
            _attach(b, head, (0, 0.06, R_HEAD * 1.05))
    if beanie:
        bmat = mat("ToonBeanie_%02x%02x%02x" % tuple(int(c * 255) for c in beanie), beanie, rough=0.8)
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=20, radius=R_HEAD * 1.05)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < R_HEAD * 0.42], context='VERTS')
        bo = C.mesh_from_bmesh(name + "_beanie", bm, coll)
        C.smooth(bo)
        bo.modifiers.new("Sol", 'SOLIDIFY').thickness = 0.02
        C.assign(bo, bmat)
        _attach(bo, head)
        pom = _sphere(name + "_pom", coll, 0.035)
        C.assign(pom, mat("ToonGlove", (0.8, 0.8, 0.81)))
        _attach(pom, head, (0, 0, R_HEAD * 1.07))
    if glasses or sunglasses:
        fm = mat("ToonGlassFrame", srgb(40, 40, 45) if sunglasses else srgb(120, 80, 160), rough=0.3, coat=0.5)
        parts = []
        for s in (1, -1):
            if sunglasses:
                lens = _face_disc(name + "_lens", coll, s * 0.36, 0.22, 0.050, 0.036, 0.008,
                                  mat("ToonShades", srgb(18, 22, 35), rough=0.05, coat=1.0, metal=0.3), lift=0.012)
                parts.append(_attach(lens, head, lens.location))
            ring = _face_curve(name + "_ring", coll, [(s * 0.38 + 0.15 * math.cos(a), 0.22 + 0.13 * math.sin(a))
                                                     for a in [i * 2 * math.pi / 20 for i in range(21)]],
                               0.0045 if not sunglasses else 0.006, fm, lift=0.018)
            parts.append(_attach(ring, head))
        br = _face_curve(name + "_bridge", coll, [(-0.23, 0.24), (0, 0.27), (0.23, 0.24)], 0.004, fm, lift=0.02)
        parts.append(_attach(br, head))
        for s in (1, -1):
            arm = C.curve_tube(name + "_temple", [tuple(surface(s * 0.53, 0.22, lift=0.016)),
                                                 (s * R_HEAD * 1.03, 0.0, 0.22 * R_HEAD)], bevel=0.004, coll=coll)
            C.assign(arm, fm)
            parts.append(_attach(arm, head))
        if sunglasses:
            # sunglasses hide the eyes; keep eyes for when they fly off
            t.extra["shades"] = parts
    if neck_pillow:
        pm = mat("ToonPillow", neck_pillow, rough=0.85)
        bm = bmesh.new()
        segs, rs = 40, 14
        R0, r0 = 0.125, 0.048
        rows = []
        for i in range(segs + 1):
            a = math.radians(40 + 280 * i / segs)    # open at the front
            ring = []
            for k in range(rs):
                b = 2 * math.pi * k / rs
                rr = R0 + r0 * math.cos(b)
                ring.append(bm.verts.new((rr * math.sin(a), rr * math.cos(a) * 1.0, r0 * 0.9 * math.sin(b))))
            rows.append(ring)
        for r0_, r1_ in zip(rows[:-1], rows[1:]):
            for k in range(rs):
                bm.faces.new((r0_[k], r0_[(k + 1) % rs], r1_[(k + 1) % rs], r1_[k]))
        for ring in (rows[0], rows[-1]):
            c = bm.verts.new(sum((v.co for v in ring), Vector()) / rs)
            for k in range(rs):
                try:
                    bm.faces.new((ring[k], ring[(k + 1) % rs], c))
                except ValueError:
                    pass
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        po = C.mesh_from_bmesh(name + "_pillow", bm, coll)
        C.smooth(po)
        C.assign(po, pm)
        # the pillow has its own pivot so it can fly away
        pe = _empty(name + "_pillowpivot", coll, neck, (0, 0.0, 0.02))
        _attach(po, pe)
        po.rotation_euler = (0, 0, math.pi)     # opening towards the front (-Y)
        j["pillow"] = pe
        # plaid-ish stripes
        for k, (dz, col) in enumerate(((0.0, srgb(255, 255, 255)),)):
            pass

    # --------------------------------------------------- arms
    for side, s in (("L", 1), ("R", -1)):
        sh = _empty(f"{name}_shoulder.{side}", coll, pelvis, (s * SHOULDER[0], SHOULDER[1], SHOULDER[2]))
        ua = _limb(f"{name}_upper.{side}", coll, UPPER, 0.0125, limb_m)
        _attach(ua, sh)
        el = _empty(f"{name}_elbow.{side}", coll, sh, (0, 0, -UPPER))
        ball = _sphere(f"{name}_elbowball", coll, 0.0128, seg=12, rings=6)
        C.assign(ball, limb_m)
        _attach(ball, el)
        fa = _limb(f"{name}_fore.{side}", coll, FORE, 0.0125, limb_m)
        _attach(fa, el)
        wr = _empty(f"{name}_wrist.{side}", coll, el, (0, 0, -FORE))
        # puffy cartoon glove: cuff + palm + thumb
        cuff = C.cylinder(f"{name}_cuff", r=0.020, r2=0.026, depth=0.022, seg=20, coll=coll)
        cuff.data.transform(Matrix.Translation((0, 0, -0.008)))
        C.smooth(cuff)
        C.assign(cuff, glove_m)
        _attach(cuff, wr)
        palm = _sphere(f"{name}_palm", coll, 1.0, (0.030, 0.024, 0.036), seg=24, rings=12)
        C.assign(palm, glove_m)
        _attach(palm, wr, (0, 0, -0.050))
        thumb = _sphere(f"{name}_thumb", coll, 1.0, (0.011, 0.011, 0.019), seg=16, rings=8)
        C.assign(thumb, glove_m)
        _attach(thumb, wr, (s * 0.024, -0.010, -0.036))
        thumb.rotation_euler = (0, s * math.radians(35), 0)
        j["shoulder." + side], j["elbow." + side], j["wrist." + side] = sh, el, wr

    # --------------------------------------------------- legs
    foot_m = mat("ToonFoot", (0.82, 0.82, 0.83), rough=0.45)
    for side, s in (("L", 1), ("R", -1)):
        hp = _empty(f"{name}_hip.{side}", coll, root, (s * HIP[0], HIP[1], HIP[2]))
        th = _limb(f"{name}_thigh.{side}", coll, THIGH, 0.0145, limb_m)
        _attach(th, hp)
        kn = _empty(f"{name}_knee.{side}", coll, hp, (0, 0, -THIGH))
        kb = _sphere(f"{name}_kneeball", coll, 0.0148, seg=12, rings=6)
        C.assign(kb, limb_m)
        _attach(kb, kn)
        sn = _limb(f"{name}_shin.{side}", coll, SHIN, 0.0145, limb_m)
        _attach(sn, kn)
        an = _empty(f"{name}_ankle.{side}", coll, kn, (0, 0, -SHIN))
        ft = _sphere(f"{name}_foot", coll, 1.0, (0.046, 0.078, 0.022), seg=24, rings=12)
        C.assign(ft, foot_m)
        _attach(ft, an, (0, -0.032, -0.012))
        j["hip." + side], j["knee." + side], j["ankle." + side] = hp, kn, an

    t.set_expr(1, eyes="open", brows=("none"), mouth="smile")
    return t


# ------------------------------------------------------------------ posing helpers
def qx(deg):
    return Quaternion((1, 0, 0), math.radians(deg))


def qeuler(x=0.0, y=0.0, z=0.0):
    from mathutils import Euler
    return Euler((math.radians(x), math.radians(y), math.radians(z)), 'XYZ').to_quaternion()


def sit(t, spread=8):
    """Seated legs: thighs forward, shins down, slightly apart."""
    for side, s in (("L", 1), ("R", -1)):
        t.j["hip." + side].rotation_quaternion = qeuler(-90, 0, s * spread)
        t.j["knee." + side].rotation_quaternion = qeuler(90, 0, 0)
        t.j["ankle." + side].rotation_quaternion = qeuler(0, 0, -s * spread)


def rest_arms(t, lap=True):
    """Arms down with forearms resting forward on the lap."""
    for side, s in (("L", 1), ("R", -1)):
        if lap:
            t.j["shoulder." + side].rotation_quaternion = qeuler(-18, s * 8, 0)
            t.j["elbow." + side].rotation_quaternion = qeuler(-62, 0, -s * 15)
        else:
            t.j["shoulder." + side].rotation_quaternion = qeuler(0, s * 10, 0)
            t.j["elbow." + side].rotation_quaternion = qeuler(0, 0, 0)


def _rot_to(d_local):
    """Quaternion that turns the rest direction (0, 0, -1) into d_local."""
    return Vector((0, 0, -1)).rotation_difference(d_local.normalized())


def solve_arm(parent_mw, shoulder_loc, target_w, pole_w, upper=UPPER, fore=FORE, reach=0.050):
    """Two-bone IK in world space. parent_mw: world matrix of the pelvis (shoulder's parent).
    Returns (shoulder_quat, elbow_quat) as local rotations. `reach` = glove centre offset."""
    S = parent_mw @ Vector(shoulder_loc)
    T = Vector(target_w)
    a, b = upper, fore + reach
    d = T - S
    dist = max(1e-4, min(d.length, (a + b) * 0.995))
    dn = d.normalized()
    pole = Vector(pole_w) - S
    bend = (pole - dn * pole.dot(dn))
    if bend.length < 1e-6:
        bend = Vector((0, 0, -1)) - dn * dn.z
    bend.normalize()
    cos_a = max(-1.0, min(1.0, (a * a + dist * dist - b * b) / (2 * a * dist)))
    ang = math.acos(cos_a)
    up_dir = dn * math.cos(ang) + bend * math.sin(ang)
    E = S + up_dir * a
    fore_dir = (S + dn * dist - E).normalized()
    pw = parent_mw.to_3x3().normalized().to_quaternion()
    # shoulder: world rotation taking (0,0,-1) to up_dir, twist so local X ~ normal of the bend plane
    n = up_dir.cross(fore_dir)
    if n.length < 1e-6:
        n = up_dir.orthogonal()
    n.normalize()
    zx = -up_dir
    xx = n
    yx = zx.cross(xx).normalized()
    xx = yx.cross(zx).normalized()
    Mw = Matrix((xx, yx, zx)).transposed().to_quaternion()
    q_sh = pw.inverted() @ Mw
    zf = -fore_dir
    yf = zf.cross(xx).normalized()
    xf = yf.cross(zf).normalized()
    Mf = Matrix((xf, yf, zf)).transposed().to_quaternion()
    q_el = Mw.inverted() @ Mf
    return q_sh, q_el


# ------------------------------------------------------------------ fast baking
def bake(obj, path, frames, values, interp='LINEAR'):
    """Write per-frame values (list of tuples or floats) into fcurves in one go."""
    ad = obj.animation_data or obj.animation_data_create()
    if ad.action is None:
        ad.action = bpy.data.actions.new(obj.name + "Action")
    vals = [v if isinstance(v, (tuple, list)) else (v,) for v in values]
    n = len(vals[0])
    for i in range(n):
        fc = _fcurve(obj, path, i)
        kp = fc.keyframe_points
        kp.add(len(frames))
        co = []
        for f, v in zip(frames, vals):
            co += [float(f), float(v[i])]
        kp.foreach_set("co", co)
        kp.foreach_set("interpolation", [bpy.types.Keyframe.bl_rna.properties["interpolation"].enum_items[interp].value] * len(frames))
        fc.update()


def _fcurve(obj, path, index):
    """Find or create an fcurve (works with layered actions in Blender 4.4+/5.x)."""
    try:
        obj.keyframe_insert(path, index=index, frame=-1000)
    except TypeError:
        obj.keyframe_insert(path, frame=-1000)
    act = obj.animation_data.action
    fcs = None
    try:
        fcs = act.fcurves
    except AttributeError:
        pass
    if fcs is None or len(fcs) == 0:
        slot = obj.animation_data.action_slot
        for layer in act.layers:
            for strip in layer.strips:
                cb = strip.channelbag(slot)
                if cb:
                    fcs = cb.fcurves
    fc = next(f for f in fcs if f.data_path == path and f.array_index == index)
    # drop the helper key
    for k in list(fc.keyframe_points):
        if k.co.x == -1000:
            fc.keyframe_points.remove(k)
    return fc
