"""Builds the alien girl from a posed Skeleton.

Every organic part is an SDF (smooth-blended capsules/ellipsoids) meshed with
marching cubes, so poses never break the silhouette. The head, hair, eyes and
antennae are built once in head-local space and parented to a head empty.
"""
import math
import numpy as np
import bpy
from mathutils import Matrix, Vector
from scipy.ndimage import map_coordinates

from . import common as C
from .sdf import (Grid, RoundCone, Ellipsoid, Sphere, RoundBox, Torus, Offset,
                  to_blender, rot_from_axes, rot_euler)
from .skeleton import Skeleton, FINGERS, THUMB, POSES

PAL = C.PAL
SIDES = (("L", 1), ("R", -1))


# =====================================================================
# Materials
# =====================================================================
def mat_skin(name="Skin"):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = C.principled(name, PAL["skin"], rough=0.42, sss=0.12,
                     sss_radius=(0.25, 0.55, 0.15), sheen=0.0, spec=0.4)
    b = C.bsdf(m)
    b.inputs["Subsurface Scale"].default_value = 0.02
    b.inputs["Coat Weight"].default_value = 0.08
    b.inputs["Coat Roughness"].default_value = 0.3
    nt, L = m.node_tree.nodes, m.node_tree.links
    # gentle tonal variation so the skin never looks like flat plastic
    tc = nt.new("ShaderNodeTexCoord")
    nz = nt.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 18
    nz.inputs["Detail"].default_value = 3
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    ramp = nt.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*[c * 0.92 for c in PAL["skin"]], 1)
    ramp.color_ramp.elements[1].color = (*[min(1, c * 1.06) for c in PAL["skin"]], 1)
    L.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    L.new(ramp.outputs["Color"], b.inputs["Base Color"])
    return m


def mat_face(name="FaceSkin"):
    """Skin with blush on the cheeks (cheek points in head-local space)."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = C.principled(name, PAL["skin"], rough=0.40, sss=0.12,
                     sss_radius=(0.25, 0.55, 0.15), sheen=0.0, spec=0.4)
    b = C.bsdf(m)
    b.inputs["Subsurface Scale"].default_value = 0.02
    b.inputs["Coat Weight"].default_value = 0.1
    b.inputs["Coat Roughness"].default_value = 0.3
    nt, L = m.node_tree.nodes, m.node_tree.links
    tc = nt.new("ShaderNodeTexCoord")
    sep = nt.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Object"], sep.inputs[0])
    absx = nt.new("ShaderNodeMath"); absx.operation = 'ABSOLUTE'
    L.new(sep.outputs["X"], absx.inputs[0])
    comb = nt.new("ShaderNodeCombineXYZ")
    L.new(absx.outputs[0], comb.inputs["X"])
    L.new(sep.outputs["Y"], comb.inputs["Y"])
    L.new(sep.outputs["Z"], comb.inputs["Z"])
    dist = nt.new("ShaderNodeVectorMath"); dist.operation = 'DISTANCE'
    L.new(comb.outputs[0], dist.inputs[0])
    dist.inputs[1].default_value = (0.074, -0.084, 0.040)
    ramp = nt.new("ShaderNodeMapRange")
    ramp.inputs["From Min"].default_value = 0.012
    ramp.inputs["From Max"].default_value = 0.038
    ramp.inputs["To Min"].default_value = 0.42
    ramp.inputs["To Max"].default_value = 0.0
    L.new(dist.outputs["Value"], ramp.inputs["Value"])
    mix = nt.new("ShaderNodeMix"); mix.data_type = 'RGBA'
    L.new(ramp.outputs[0], mix.inputs["Factor"])
    mix.inputs["A"].default_value = (*PAL["skin"], 1)
    mix.inputs["B"].default_value = (*PAL["blush"], 1)
    L.new(mix.outputs["Result"], b.inputs["Base Color"])
    return m


def mat_eye():
    m = bpy.data.materials.get("Eye")
    if m:
        return m
    m = C.principled("Eye", PAL["eye"], rough=0.04, coat=1.0, spec=0.8)
    b = C.bsdf(m)
    b.inputs["Coat Roughness"].default_value = 0.02
    nt, L = m.node_tree.nodes, m.node_tree.links
    # deep teal glow in the lower part of the eye (like the reference)
    tc = nt.new("ShaderNodeTexCoord")
    sep = nt.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Object"], sep.inputs[0])
    mr = nt.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -1.0
    mr.inputs["From Max"].default_value = -0.2
    mr.inputs["To Min"].default_value = 1.0
    mr.inputs["To Max"].default_value = 0.0
    L.new(sep.outputs["Z"], mr.inputs["Value"])
    mix = nt.new("ShaderNodeMix"); mix.data_type = 'RGBA'
    L.new(mr.outputs[0], mix.inputs["Factor"])
    mix.inputs["A"].default_value = (*PAL["eye"], 1)
    mix.inputs["B"].default_value = (0.004, 0.035, 0.035, 1)
    L.new(mix.outputs["Result"], b.inputs["Base Color"])
    return m


def mat_hair():
    m = bpy.data.materials.get("Hair")
    if m:
        return m
    m = C.principled("Hair", PAL["hair"], rough=0.42, sheen=0.12, sss=0.05,
                     sss_radius=(1.0, 0.2, 0.2), spec=0.6)
    b = C.bsdf(m)
    b.inputs["Sheen Tint"].default_value = (1.0, 0.6, 0.7, 1)
    b.inputs["Coat Weight"].default_value = 0.05
    b.inputs["Coat Roughness"].default_value = 0.3
    nt, L = m.node_tree.nodes, m.node_tree.links
    tc = nt.new("ShaderNodeTexCoord")
    sep = nt.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Object"], sep.inputs[0])
    # vertical gradient: darker roots/underside -> brighter warm crown
    mr = nt.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.02
    mr.inputs["From Max"].default_value = 0.33
    L.new(sep.outputs["Z"], mr.inputs["Value"])
    ramp = nt.new("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    els[0].position = 0.0; els[0].color = (*PAL["hair_root"], 1)
    els[1].position = 0.55; els[1].color = (*PAL["hair"], 1)
    e = els.new(1.0); e.color = (0.90, 0.10, 0.32, 1)
    L.new(mr.outputs[0], ramp.inputs["Fac"])
    # strand bump: stretched wave texture along Z
    wv = nt.new("ShaderNodeTexWave")
    wv.wave_type = 'BANDS'
    wv.bands_direction = 'X'
    wv.inputs["Scale"].default_value = 90
    wv.inputs["Distortion"].default_value = 2.5
    wv.inputs["Detail"].default_value = 4
    mapping = nt.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.0, 1.0, 0.15)
    L.new(tc.outputs["Object"], mapping.inputs["Vector"])
    L.new(mapping.outputs[0], wv.inputs["Vector"])
    bump = nt.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.07
    bump.inputs["Distance"].default_value = 0.0008
    L.new(wv.outputs["Fac"], bump.inputs["Height"])
    L.new(bump.outputs["Normal"], b.inputs["Normal"])
    # strand colour variation
    mix = nt.new("ShaderNodeMix"); mix.data_type = 'RGBA'
    mix.blend_type = 'MULTIPLY'
    mix.inputs["Factor"].default_value = 0.12
    L.new(ramp.outputs["Color"], mix.inputs["A"])
    L.new(wv.outputs["Color"], mix.inputs["B"])
    L.new(mix.outputs["Result"], b.inputs["Base Color"])
    return m


def mat_fabric(name, color, rough=0.85, sheen=0.6, scale=420, bump=0.03, attr_mix=None):
    """Woven fabric; optional attr_mix=(attribute_name, color) blends a 2nd colour."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = C.principled(name, color, rough=rough, sheen=sheen)
    b = C.bsdf(m)
    b.inputs["Sheen Roughness"].default_value = 0.4
    nt, L = m.node_tree.nodes, m.node_tree.links
    tc = nt.new("ShaderNodeTexCoord")
    # cross weave: two perpendicular wave textures
    w1 = nt.new("ShaderNodeTexWave"); w1.bands_direction = 'X'
    w2 = nt.new("ShaderNodeTexWave"); w2.bands_direction = 'Z'
    for w in (w1, w2):
        w.inputs["Scale"].default_value = scale
        w.inputs["Distortion"].default_value = 0.5
        L.new(tc.outputs["Object"], w.inputs["Vector"])
    add = nt.new("ShaderNodeMath"); add.operation = 'ADD'
    L.new(w1.outputs["Fac"], add.inputs[0]); L.new(w2.outputs["Fac"], add.inputs[1])
    bn = nt.new("ShaderNodeBump")
    bn.inputs["Strength"].default_value = bump
    bn.inputs["Distance"].default_value = 0.0005
    L.new(add.outputs[0], bn.inputs["Height"])
    L.new(bn.outputs["Normal"], b.inputs["Normal"])
    nz = nt.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 25
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    ramp = nt.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*[c * 0.85 for c in color], 1)
    ramp.color_ramp.elements[1].color = (*[min(1, c * 1.1) for c in color], 1)
    L.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    base = ramp.outputs["Color"]
    if attr_mix:
        an = nt.new("ShaderNodeAttribute"); an.attribute_name = attr_mix[0]
        mix = nt.new("ShaderNodeMix"); mix.data_type = 'RGBA'
        L.new(an.outputs["Fac"], mix.inputs["Factor"])
        L.new(base, mix.inputs["A"])
        mix.inputs["B"].default_value = (*attr_mix[1], 1)
        base = mix.outputs["Result"]
    L.new(base, b.inputs["Base Color"])
    return m


def mat_denim():
    m = bpy.data.materials.get("Denim")
    if m:
        return m
    m = C.principled("Denim", PAL["denim"], rough=0.8, sheen=0.4)
    b = C.bsdf(m)
    nt, L = m.node_tree.nodes, m.node_tree.links
    tc = nt.new("ShaderNodeTexCoord")
    # diagonal twill
    mp = nt.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0, math.radians(35), math.radians(45))
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    w = nt.new("ShaderNodeTexWave"); w.bands_direction = 'X'
    w.inputs["Scale"].default_value = 320
    w.inputs["Distortion"].default_value = 0.3
    L.new(mp.outputs[0], w.inputs["Vector"])
    # faded wash pattern
    nz = nt.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 14
    nz.inputs["Detail"].default_value = 8
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    ramp = nt.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.2
    ramp.color_ramp.elements[0].color = (0.016, 0.05, 0.45, 1)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (0.03, 0.10, 0.60, 1)
    L.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    mix = nt.new("ShaderNodeMix"); mix.data_type = 'RGBA'; mix.blend_type = 'OVERLAY'
    mix.inputs["Factor"].default_value = 0.07
    L.new(ramp.outputs["Color"], mix.inputs["A"])
    L.new(w.outputs["Color"], mix.inputs["B"])
    # waistband attribute -> slightly darker band
    an = nt.new("ShaderNodeAttribute"); an.attribute_name = "band"
    mix2 = nt.new("ShaderNodeMix"); mix2.data_type = 'RGBA'; mix2.blend_type = 'MULTIPLY'
    L.new(an.outputs["Fac"], mix2.inputs["Factor"])
    L.new(mix.outputs["Result"], mix2.inputs["A"])
    mix2.inputs["B"].default_value = (0.75, 0.8, 0.9, 1)
    L.new(mix2.outputs["Result"], b.inputs["Base Color"])
    bn = nt.new("ShaderNodeBump")
    bn.inputs["Strength"].default_value = 0.035
    bn.inputs["Distance"].default_value = 0.0003
    L.new(w.outputs["Fac"], bn.inputs["Height"])
    L.new(bn.outputs["Normal"], b.inputs["Normal"])
    return m


def mat_shoe():
    m = bpy.data.materials.get("ShoeLeather")
    if m:
        return m
    m = C.noise_color_mat("ShoeLeather", PAL["shoe"], (0.93, 0.94, 0.96), scale=60,
                          rough=0.45, bump=0.05, detail=8, coat=0.2)
    return m


# =====================================================================
# Helpers
# =====================================================================
def sample(grid, pts):
    idx = ((np.asarray(pts) - grid.lo) / grid.voxel).T
    return map_coordinates(grid.d, idx, order=1, mode='nearest')


def raycast(grid, origin, direction, max_dist=0.3, step=None):
    """March from origin along direction until the SDF goes negative."""
    step = step or grid.voxel * 0.5
    direction = np.asarray(direction, float)
    direction /= np.linalg.norm(direction)
    origin = np.asarray(origin, float)
    ts = np.arange(0, max_dist, step)
    pts = origin + ts[:, None] * direction
    d = sample(grid, pts)
    hit = np.where(d < 0)[0]
    if len(hit) == 0:
        return None
    i = hit[0]
    if i == 0:
        return pts[0]
    t0, t1, d0, d1 = ts[i - 1], ts[i], d[i - 1], d[i]
    t = t0 + (t1 - t0) * d0 / (d0 - d1)
    return origin + t * direction


def obj_from_matrix(obj, R, t, mirror=False, scale=None):
    M = np.eye(4)
    M[:3, :3] = R
    M[:3, 3] = t
    mm = Matrix(M.tolist())
    if scale is not None:
        mm = mm @ Matrix.Diagonal((*scale, 1.0))
    if mirror:
        mm = mm @ Matrix.Scale(-1, 4, (1, 0, 0))
    obj.matrix_world = mm
    return obj


def add_float_attr(obj, name, values):
    me = obj.data
    a = me.attributes.get(name) or me.attributes.new(name, 'FLOAT', 'POINT')
    a.data.foreach_set("value", np.asarray(values, dtype=np.float32))


def verts_np(obj):
    me = obj.data
    v = np.empty(len(me.vertices) * 3, dtype=np.float64)
    me.vertices.foreach_get("co", v)
    return v.reshape(-1, 3)


def set_verts(obj, v):
    obj.data.vertices.foreach_set("co", v.astype(np.float64).ravel())
    obj.data.update()


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


# =====================================================================
# Body
# =====================================================================
def torso_prims(sk, inflate=0.0):
    """Torso primitives (pelvis, belly, ribcage, bust, shoulder girdle)."""
    i = inflate
    P, S, Ch = sk.F("pelvis"), sk.F("spine"), sk.F("chest")
    prims = []
    prims.append((Ellipsoid(sk.wp("pelvis", (0, 0.006, -0.008)), (0.106 + i, 0.077 + i, 0.082 + i), P), 0.0))
    for s in (1, -1):
        prims.append((Ellipsoid(sk.wp("pelvis", (0.046 * s, 0.036, -0.032), 1), (0.058 + i, 0.050 + i, 0.062 + i), P), 0.03))
    prims.append((Ellipsoid(sk.wp("spine", (0, 0.000, 0.018)), (0.083 + i, 0.062 + i, 0.08 + i), S), 0.05))
    prims.append((Ellipsoid(sk.wp("chest", (0, 0.006, 0.0)), (0.092 + i, 0.066 + i, 0.096 + i), Ch), 0.05))
    for s in (1, -1):
        prims.append((Ellipsoid(sk.wp("chest", (0.041 * s, -0.050, -0.010), 1), (0.044 + i, 0.036 + i, 0.040 + i), Ch), 0.025 + 2 * i))
    a = sk.wp("chest", (-0.085, 0.012, 0.074), 1)
    b = sk.wp("chest", (0.085, 0.012, 0.074), 1)
    prims.append((RoundCone(a, b, 0.036 + i, 0.036 + i), 0.05))
    prims.append((Ellipsoid(sk.wp("chest", (0, 0.022, 0.080)), (0.065 + i, 0.04 + i, 0.035 + i), Ch), 0.04))
    return prims


def body_grid(sk, voxel=0.002):
    pts = np.array([sk.j(n) for n in sk.M])
    g = Grid(pts.min(0) - 0.13, pts.max(0) + 0.13, voxel)
    for p, k in torso_prims(sk):
        g.add(p, k)
    # navel
    g.sub(Ellipsoid(sk.wp("spine", (0, -0.064, 0.012)), (0.0045, 0.008, 0.006), sk.F("spine")), 0.004)
    # neck (extends up into the head so the seam is hidden)
    neck_top = sk.wp("head", (0, 0.01, 0.045))
    g.add(RoundCone(sk.wp("neck", (0, 0, -0.02)), neck_top, 0.034, 0.029), 0.03)
    for side, sgn in SIDES:
        sh, el, wr = sk.j(f"shoulder_{side}"), sk.j(f"elbow_{side}"), sk.j(f"wrist_{side}")
        hip, kn, an = sk.j(f"hip_{side}"), sk.j(f"knee_{side}"), sk.j(f"ankle_{side}")
        # arms
        g.add(Sphere(sh, 0.039), 0.035)
        g.add(RoundCone(sh, el, 0.035, 0.026), 0.02)
        g.add(RoundCone(el, wr, 0.026, 0.0185), 0.012)
        Fe = sk.F(f"elbow_{side}")
        g.add(Ellipsoid(el + (wr - el) * 0.28, (0.05, 0.029, 0.027), Fe), 0.015)
        # legs
        Fh = sk.F(f"hip_{side}")
        g.add(RoundCone(hip, kn, 0.064, 0.041), 0.04)
        g.add(Ellipsoid(hip + (kn - hip) * 0.30 + Fh[:, 0] * 0.014 * sgn, (0.056, 0.058, 0.095), Fh), 0.03)
        g.add(Sphere(kn, 0.040), 0.02)
        Fk = sk.F(f"knee_{side}")
        g.add(RoundCone(kn, an, 0.040, 0.025), 0.015)
        g.add(Ellipsoid(kn + (an - kn) * 0.30 + Fk[:, 1] * 0.012, (0.040, 0.044, 0.075), Fk), 0.03)
        g.add(RoundCone(an, sk.wp(f"ankle_{side}", (0, -0.085, -0.055)), 0.026, 0.022), 0.02)
        add_hand(g, sk, side, sgn)
    return g


def add_hand(g, sk, side, sgn):
    W = f"wrist_{side}"
    Fw = sk.F(W)
    g.add(RoundBox(sk.wp(W, (0.036, 0.0, -0.001)), (0.024, 0.021, 0.0045), 0.0085, Fw), 0.012)
    # thenar pad
    g.add(Ellipsoid(sk.wp(W, (0.022, -0.017, -0.006)), (0.02, 0.012, 0.009), Fw), 0.008)
    for f, (base, segs, radii, spread) in FINGERS.items():
        pts = [sk.j(f"{f}{i}_{side}") for i in range(4)]
        rs = np.linspace(radii[0], radii[1], 4)
        for i in range(3):
            g.add(RoundCone(pts[i], pts[i + 1], rs[i], rs[i + 1]), 0.004 if i else 0.008)
    pts = [sk.j(f"thumb{i}_{side}") for i in range(4)]
    rs = np.linspace(THUMB[2][0], THUMB[2][1], 4)
    for i in range(3):
        g.add(RoundCone(pts[i], pts[i + 1], rs[i], rs[i + 1]), 0.01 if i == 0 else 0.004)


# =====================================================================
# Clothes
# =====================================================================
def top_grid(sk, voxel=0.002):
    pts = np.array([sk.j(n) for n in ("pelvis", "chest", "neck", "shoulder_L", "shoulder_R")])
    g = Grid(pts.min(0) - 0.12, pts.max(0) + 0.1, voxel)
    for p, k in torso_prims(sk, inflate=0.0065):
        if isinstance(p, Ellipsoid) and p.r[0] > 0.1:  # skip hips
            continue
        g.add(p, max(k, 0.04))
    S, Ch = sk.F("spine"), sk.F("chest")
    hem_o, hem_n = sk.wp("spine", (0, 0, 0.058)), S[:, 2]
    neck_c = sk.wp("chest", (0, -0.03, 0.115))
    arm_c = {s: sk.wp(f"clav_{s}", (0.098, 0.004, -0.032)) for s, _ in SIDES}

    def neck_sdf(P):
        return Ellipsoid(neck_c, (0.058, 0.07, 0.072), Ch).eval(P)

    def arm_sdf(P):
        return np.minimum(*[Ellipsoid(arm_c[s], (0.040, 0.075, 0.066), Ch).eval(P) for s, _ in SIDES])

    def cut(P):
        hem = -((P - hem_o) @ hem_n)
        return np.maximum.reduce([hem, -neck_sdf(P), -arm_sdf(P)])

    g.intersect_fn(cut, 0.004)
    g._trim = (hem_o, hem_n, neck_sdf, arm_sdf)
    return g


def shorts_grid(sk, voxel=0.002):
    pts = np.array([sk.j(n) for n in ("pelvis", "spine", "hip_L", "hip_R", "knee_L", "knee_R")])
    g = Grid(pts.min(0) - 0.13, pts.max(0) + 0.13, voxel)
    P, S = sk.F("pelvis"), sk.F("spine")
    tp = torso_prims(sk, inflate=0.008)
    g.add(tp[0][0], 0)          # hips
    g.add(tp[1][0], 0.03)       # glutes
    g.add(tp[2][0], 0.03)
    g.add(tp[3][0], 0.05)       # belly
    cut_planes = {}
    LEN = 0.36  # fraction of thigh covered
    for side, sgn in SIDES:
        hip, kn = sk.j(f"hip_{side}"), sk.j(f"knee_{side}")
        d = (kn - hip)
        L = np.linalg.norm(d)
        dn = d / L
        end = hip + d * (LEN + 0.06)
        base = RoundCone(hip, end, 0.066, 0.066 - (0.027 * (LEN + 0.06)))

        def flare(Pp, hip=hip, dn=dn, L=L):
            t = np.clip(((Pp - hip) @ dn) / (L * LEN), 0, 1.2)
            return 0.0055 + 0.0045 * t ** 2

        g.add(Offset(base, flare), 0.03)
        # match the body's outer-thigh bulge so skin never pokes through
        Fh = sk.F(f"hip_{side}")
        outer = Ellipsoid(hip + d * 0.30 + Fh[:, 0] * 0.014 * sgn, (0.056, 0.058, 0.095), Fh)
        g.add(Offset(outer, flare), 0.03)
        cut_planes[side] = (hip + d * LEN, dn)

    waist_o, waist_n = sk.wp("spine", (0, 0, -0.012)), S[:, 2]

    def cut(Pp):
        w = (Pp - waist_o) @ waist_n
        rel = Pp - sk.j("pelvis")
        xs = rel @ P[:, 0]
        zs = rel @ P[:, 2]
        legs = []
        for side, sgn in SIDES:
            o, n = cut_planes[side]
            legs.append(np.where(np.sign(xs) == sgn, (Pp - o) @ n, -1.0))
        # inseam: a thin slit between the legs below the crotch
        slit = np.where(zs < -0.072, 0.0028 - np.abs(xs), -1.0)
        return np.maximum.reduce([w, legs[0], legs[1], slit])

    g.intersect_fn(cut, 0.003)
    g._cuts = (waist_o, waist_n, cut_planes)
    return g


def frill_ring(name, grid, center, axis, coll, waves=28, height=0.019, amp=0.0042):
    """Ruffled band hugging the leg opening of the shorts."""
    axis = axis / np.linalg.norm(axis)
    ref = np.array([0, 0, 1.0]) if abs(axis[2]) < 0.9 else np.array([0, 1.0, 0])
    u = np.cross(axis, ref); u /= np.linalg.norm(u)
    v = np.cross(axis, u)
    N, H = 192, 7
    radii = []
    probe = center - axis * 0.012
    for k in range(N):
        a = 2 * math.pi * k / N
        dvec = math.cos(a) * u + math.sin(a) * v
        # march inward from outside to find the shorts surface
        o = probe + dvec * 0.16
        hit = raycast(grid, o, -dvec, 0.16)
        r = np.linalg.norm(hit - probe) if hit is not None else 0.07
        radii.append(r)
    radii = np.array(radii)
    # smooth radius profile
    for _ in range(4):
        radii = (np.roll(radii, 1) + radii * 2 + np.roll(radii, -1)) / 4
    verts, faces = [], []
    for k in range(N):
        a = 2 * math.pi * k / N
        dvec = math.cos(a) * u + math.sin(a) * v
        wave = math.sin(a * waves)
        for h in range(H):
            t = h / (H - 1)
            r = radii[k] - 0.002 + (0.001 + amp * (0.25 + t) * wave) + 0.006 * t * t
            p = center - axis * (0.008 - t * height) + dvec * r
            verts.append(p.tolist())
    for k in range(N):
        for h in range(H - 1):
            a = k * H + h
            b = ((k + 1) % N) * H + h
            faces.append((a, b, b + 1, a + 1))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    obj = bpy.data.objects.new(name, me)
    coll.objects.link(obj)
    C.smooth(obj)
    sol = obj.modifiers.new("Solid", 'SOLIDIFY')
    sol.thickness = 0.0016
    C.add_subsurf(obj, 1, 2)
    return obj


# =====================================================================
# Head (head-local space: origin at head joint, face toward -Y)
# =====================================================================
CRANIUM_C = np.array([0.0, 0.006, 0.142])
CRANIUM_R = np.array([0.128, 0.122, 0.132])
EYE_C = (0.062, -0.090, 0.090)
EYE_R = (0.040, 0.017, 0.052)


def head_grid(voxel=0.0012):
    g = Grid((-0.17, -0.17, -0.08), (0.17, 0.16, 0.30), voxel)
    g.add(Ellipsoid(CRANIUM_C, CRANIUM_R), 0)
    # lower face / jaw tapering to a small rounded chin
    g.add(Ellipsoid((0, -0.030, 0.046), (0.090, 0.088, 0.078)), 0.06)
    g.add(Ellipsoid((0, -0.060, 0.004), (0.042, 0.04, 0.034)), 0.04)
    for s in (1, -1):
        g.add(Ellipsoid((0.064 * s, -0.068, 0.050), (0.048, 0.04, 0.045)), 0.04)
        # eye sockets: soft hollows the eyes sit in
        g.sub(Ellipsoid((EYE_C[0] * s, EYE_C[1] - 0.010, EYE_C[2]), (0.043, 0.02, 0.055),
                        eye_frame(s)), 0.012)
    return g


def eye_frame(s):
    """Rotation for an eye: tilted outer-corner-up, facing the face normal."""
    R = rot_euler(6, -20 * s, -24 * s)
    return R


def build_head(coll, voxel=0.0012):
    head_root = bpy.data.objects.new("HeadRoot", None)
    coll.objects.link(head_root)
    g = head_grid(voxel)
    head = to_blender("Head", g, coll, decimate=0.3)
    C.assign(head, mat_face())
    head.parent = head_root
    parts = [head]
    eye_m = mat_eye()
    hl = C.emission_mat("EyeHighlight", (1, 1, 1), 6.0)
    for s in (1, -1):
        R = eye_frame(s)
        c = np.array((EYE_C[0] * s, EYE_C[1], EYE_C[2]))
        eye = C.uv_sphere(f"Eye_{'L' if s > 0 else 'R'}", 1.0, seg=64, rings=32, coll=coll)
        obj_from_matrix(eye, R, c)
        eye.scale = EYE_R
        C.assign(eye, eye_m)
        eye.parent = head_root
        parts.append(eye)
        # catch-lights (big upper-outer, small lower)
        front = R @ np.array([0, -1.0, 0])
        for (lx, lz, rad) in ((0.014 * s, 0.020, 0.0095), (-0.012 * s, -0.019, 0.0045)):
            p = c + R @ np.array([lx, 0, lz])
            # push to the eye surface (ellipsoid)
            loc = np.array([lx, 0, lz])
            ny = math.sqrt(max(0.0, 1 - (lx / EYE_R[0]) ** 2 - (lz / EYE_R[2]) ** 2)) * EYE_R[1]
            p = c + R @ np.array([lx, -ny - 0.0006, lz])
            h = C.uv_sphere("EyeHL", rad, seg=24, rings=12, coll=coll)
            obj_from_matrix(h, R, p)
            h.scale = (1.0, 0.25, 1.15)
            C.assign(h, hl)
            h.visible_shadow = False
            h.parent = head_root
            parts.append(h)
    # mouth: small closed smile
    mouth_pts = []
    for t in np.linspace(-1, 1, 9):
        x = t * 0.017
        z = 0.014 + 0.006 * t * t
        y = surface_y(g, x, z) - 0.0002
        mouth_pts.append((x, y, z))
    m = C.curve_tube("Mouth", mouth_pts, radii=[0.6, 0.85, 1, 1, 1, 1, 1, 0.85, 0.6],
                     bevel=0.0016, coll=coll)
    C.assign(m, C.principled("Mouth", PAL["mouth"], rough=0.4))
    m.parent = head_root
    # brows (small, mostly under the bangs)
    brow_m = C.principled("Brow", PAL["brow"], rough=0.5)
    for s in (1, -1):
        pts = []
        for t in np.linspace(0, 1, 5):
            x = (0.030 + 0.035 * t) * s
            z = 0.150 + 0.010 * math.sin(math.pi * t) + 0.008 * t
            pts.append((x, surface_y(g, x, z) + 0.0005, z))
        b = C.curve_tube("Brow", pts, radii=[0.5, 1, 1, 0.8, 0.4], bevel=0.0028, coll=coll)
        C.assign(b, brow_m)
        b.parent = head_root
    return head_root, g


def surface_y(g, x, z):
    hit = raycast(g, (x, -0.2, z), (0, 1, 0), 0.3, step=g.voxel * 0.3)
    return hit[1] if hit is not None else -0.12


# ---------------------------------------------------------------- hair
def shell_point(direction, offset):
    d = np.asarray(direction, float)
    d = d / np.linalg.norm(d)
    # distance to cranium ellipsoid surface along d
    t = 1.0 / np.sqrt(np.sum((d / CRANIUM_R) ** 2))
    return CRANIUM_C + d * (t + offset)


def sph(theta_deg, phi_deg):
    th, ph = math.radians(theta_deg), math.radians(phi_deg)
    return np.array([math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th)])


def lock(g, pts, radii, k=0.006):
    for i in range(len(pts) - 1):
        g.add(RoundCone(pts[i], pts[i + 1], radii[i], radii[i + 1]), k)


def flat_lock(g, pts, widths, thick, k=0.005):
    """Ribbon-like lock: overlapping flattened ellipsoids lying on the scalp."""
    pts = [np.asarray(p, float) for p in pts]
    n = len(pts)
    for i in range(n - 1):
        a, b = pts[i], pts[i + 1]
        c = (a + b) / 2
        tng = b - a
        L = np.linalg.norm(tng)
        if L < 1e-6:
            continue
        nrm = c - CRANIUM_C
        R = rot_from_axes(x=tng, z=nrm)
        w = (widths[i] + widths[i + 1]) / 2
        t = (thick[i] + thick[i + 1]) / 2
        g.add(Ellipsoid(c, (L * 1.25, w / 2, t / 2), R), k)


def path_on_shell(th0, th1, ph0, ph1, off0, off1, n=26, bulge=0.0):
    pts = []
    for t in np.linspace(0, 1, n):
        th = th0 + (th1 - th0) * t
        ph = ph0 + (ph1 - ph0) * t
        off = off0 + (off1 - off0) * t + bulge * math.sin(math.pi * t)
        pts.append(shell_point(sph(th, ph), off))
    return pts


def hair_grid(voxel=0.0012, seed=3):
    rnd = np.random.default_rng(seed)
    g = Grid((-0.23, -0.19, -0.06), (0.23, 0.19, 0.43), voxel)
    # base cap following the skull
    g.add(Ellipsoid(CRANIUM_C + (0, 0.008, 0.006), CRANIUM_R + (0.008, 0.010, 0.009)), 0)
    # rounded bob mass at the back and sides
    g.add(Ellipsoid((0, 0.045, 0.072), (0.130, 0.098, 0.085)), 0.05)
    # bob: broad sculpted locks from the crown down to the jaw, tips curling in
    for phi in np.arange(-38, 220, 19):
        ph = phi + rnd.uniform(-3, 3)
        th_end = 128 + rnd.uniform(-4, 6)
        pts = path_on_shell(8, th_end, ph - 6, ph + 4, 0.006, 0.004, n=28, bulge=0.012)
        n = len(pts)
        ts = np.linspace(0, 1, n)
        # curl the last part inward/down
        for i in range(n):
            if ts[i] > 0.75:
                pts[i] = pts[i] + np.array([0, 0, -0.01 * (ts[i] - 0.75) / 0.25])
        widths = [0.058 * (1 - 0.8 * t ** 3) + 0.006 for t in ts]
        thick = [0.022 * (1 - 0.7 * t ** 2) + 0.004 for t in ts]
        flat_lock(g, pts, widths, thick, 0.008)
    # face-framing locks in front of the ears
    for s in (1, -1):
        ph = -40 if s > 0 else -140
        pts = path_on_shell(40, 126, ph, ph - 4 * s, 0.006, 0.002, n=22, bulge=0.006)
        ts = np.linspace(0, 1, len(pts))
        flat_lock(g, pts, [0.038 * (1 - 0.85 * t ** 2) + 0.004 for t in ts],
                  [0.016 * (1 - 0.6 * t) + 0.004 for t in ts], 0.005)
    # keep the face clear below the brow line
    g.sub(Ellipsoid((0, -0.150, 0.030), (0.118, 0.112, 0.110)), 0.010)
    # bangs: broad chunks swept toward her left, tips just above the eyes
    bangs = [(-132, -124, 83, 0.040), (-112, -101, 87, 0.046), (-94, -81, 86, 0.047),
             (-77, -63, 82, 0.044), (-60, -48, 76, 0.038)]
    for ph0, ph1, th1, w in bangs:
        pts = path_on_shell(6, th1, ph0 - 25, ph1, 0.010, 0.004, n=24, bulge=0.010)
        ts = np.linspace(0, 1, len(pts))
        widths = [w * 1.12 * (1 - 0.85 * t ** 2.2) + 0.004 for t in ts]
        thick = [0.018 * (1 - 0.6 * t ** 2) + 0.004 for t in ts]
        flat_lock(g, pts, widths, thick, 0.007)
    # buns: fluffy balls with flame-like curled tufts pointing every way
    for s in (1, -1):
        bc = np.array([0.112 * s, 0.012, 0.283])
        g.add(Sphere(bc, 0.052), 0.014)
        g.add(Ellipsoid(bc + (-0.012 * s, 0.0, -0.030), (0.040, 0.040, 0.030)), 0.012)
        n = 10
        for k in range(n):
            a = 2 * math.pi * (k + 0.3) / n + rnd.uniform(-0.2, 0.2)
            up = rnd.uniform(-0.1, 0.8)
            out = np.array([math.cos(a) * (1 - abs(up)) + 0.3 * s, math.sin(a) * (1 - abs(up)) * 0.8, up])
            out /= np.linalg.norm(out)
            L = rnd.uniform(0.030, 0.058) * (1.0 if up > 0.2 else 0.7)
            side = np.cross(out, (0, 0, 1.0))
            side /= (np.linalg.norm(side) + 1e-9)
            curl = rnd.uniform(0.010, 0.022) * (1 if k % 2 else -1)
            p0 = bc + out * 0.030
            p1 = bc + out * (0.030 + L * 0.45) + side * curl * 0.3
            p2 = bc + out * (0.030 + L * 0.8) + side * curl * 0.8 + np.array([0, 0, 0.004])
            p3 = bc + out * (0.030 + L) + side * curl * 1.4 + np.array([0, 0, 0.010])
            lock(g, [p0, p1, p2, p3], [0.026, 0.018, 0.009, 0.0025], 0.010)
    return g


def build_hair(coll, head_root):
    g = hair_grid()
    hair = to_blender("Hair", g, coll, decimate=0.22)
    C.assign(hair, mat_hair())
    hair.parent = head_root
    # antennae (in front of the buns)
    ant_skin = mat_skin()
    tip_m = C.principled("AntennaTip", PAL["antenna_tip"], rough=0.25, coat=0.6,
                         emission=PAL["antenna_tip"], emit_strength=1.2, sss=0.2,
                         sss_radius=(0.4, 1, 0.2))
    for s in (1, -1):
        base = shell_point(sph(14, -60 if s > 0 else -120), -0.004)
        pts = [base, base + (0.006 * s, -0.004, 0.032), base + (0.016 * s, 0.000, 0.064),
               base + (0.022 * s, 0.004, 0.086)]
        st = C.curve_tube("AntennaStalk", pts, radii=[1.3, 1.0, 0.95, 0.9], bevel=0.0074, coll=coll)
        C.assign(st, ant_skin)
        st.parent = head_root
        tip = C.uv_sphere("AntennaTip", 0.021, loc=tuple(pts[-1] + np.array([0.002 * s, 0.001, 0.014])), coll=coll)
        C.assign(tip, tip_m)
        tip.parent = head_root
    return hair


# =====================================================================
# Shoes (ankle-local space, L convention, forward = -Y)
# =====================================================================
def shoe_grids(voxel=0.0016):
    lo, hi = (-0.07, -0.20, -0.11), (0.07, 0.09, 0.07)
    up = Grid(lo, hi, voxel)
    up.add(Ellipsoid((0, -0.105, -0.055), (0.046, 0.062, 0.036)), 0)
    up.add(Ellipsoid((0, -0.045, -0.045), (0.049, 0.085, 0.046)), 0.03)
    up.add(Ellipsoid((0, 0.022, -0.038), (0.044, 0.043, 0.052)), 0.03)
    up.add(RoundCone((0, 0.004, -0.04), (0, 0.010, 0.030), 0.047, 0.042), 0.03)
    up.add(Torus((0, 0.010, 0.030), 0.036, 0.0105, rot_euler(-8, 0, 0)), 0.01)
    # tongue
    up.add(Ellipsoid((0, -0.035, 0.008), (0.026, 0.016, 0.048), rot_euler(-30, 0, 0)), 0.01)
    # leg opening
    up.sub(RoundCone((0, 0.006, -0.02), (0, 0.012, 0.12), 0.027, 0.029), 0.004)
    # flatten the bottom where the sole sits
    up.intersect_fn(lambda P: -(P[..., 2] + 0.068), 0.004)
    sole = Grid(lo, hi, voxel)
    sole.add(RoundBox((0, -0.052, -0.083), (0.040, 0.098, 0.006), 0.014), 0)
    sole.add(RoundBox((0, -0.052, -0.072), (0.044, 0.102, 0.004), 0.010), 0.01)
    # toe spring
    sole.sub(RoundBox((0, -0.19, -0.115), (0.08, 0.03, 0.02), 0.01, rot_euler(25, 0, 0)), 0.01)
    return up, sole


def build_shoe_template(coll):
    """Builds one left shoe (upper, sole, laces, accent) parented to an empty."""
    root = bpy.data.objects.new("ShoeTemplate", None)
    coll.objects.link(root)
    up_g, sole_g = shoe_grids()
    up = to_blender("ShoeUpper", up_g, coll, decimate=0.25)
    C.assign(up, mat_shoe())
    sole = to_blender("ShoeSole", sole_g, coll, decimate=0.25)
    C.assign(sole, C.noise_color_mat("ShoeSole", (0.80, 0.80, 0.82), (0.9, 0.9, 0.92),
                                     scale=120, rough=0.6, bump=0.15))
    # sole groove line
    groove = C.torus("SoleGroove", 1.0, 0.004, maj=64, mino=8, coll=coll)
    groove.scale = (0.0465, 0.104, 1)
    groove.location = (0, -0.052, -0.074)
    C.assign(groove, C.principled("Groove", (0.55, 0.6, 0.7), rough=0.5))
    parts = [up, sole, groove]
    # laces across the instep
    lace_m = C.principled("Lace", (0.95, 0.95, 0.97), rough=0.7, sheen=0.5)
    eyelet_m = C.principled("Eyelet", (0.6, 0.75, 1.0), rough=0.3, metal=0.6)
    for i, yz in enumerate(((-0.085, -0.020), (-0.068, -0.006), (-0.052, 0.008), (-0.038, 0.022))):
        y, z = yz
        pts = []
        for x in np.linspace(-0.020, 0.020, 7):
            hit = raycast(up_g, (x, y - 0.06, z + 0.06), (0, 0.7, -0.7), 0.2)
            if hit is None:
                hit = np.array((x, y, z))
            pts.append(hit + np.array([0, -0.002, 0.002]))
        lc = C.curve_tube("Lace", pts, bevel=0.0028, coll=coll)
        lc.data.bevel_resolution = 3
        C.assign(lc, lace_m)
        parts.append(lc)
        for x in (-0.024, 0.024):
            hit = raycast(up_g, (x, y - 0.06, z + 0.06), (0, 0.7, -0.7), 0.2)
            if hit is not None:
                e = C.torus("Eyelet", 0.0035, 0.0012, hit, maj=16, mino=6, coll=coll)
                e.rotation_euler = (math.radians(-45), 0, 0)
                C.assign(e, eyelet_m)
                parts.append(e)
    # blue arrow accent on each side (ribbon shrink-wrapped to the upper)
    acc_m = C.principled("ShoeAccent", PAL["shoe_accent"], rough=0.35, coat=0.3)
    for s in (1, -1):
        for off in (0.0, 0.016):
            path = [(-0.005 - off, -0.03), (-0.035 - off, -0.045), (-0.005 - off, -0.06)]
            verts, faces = [], []
            for i, (y, z) in enumerate(path):
                verts.append((0.07 * s, y, z + 0.004))
                verts.append((0.07 * s, y + 0.008, z - 0.004))
            for i in range(len(path) - 1):
                a = i * 2
                faces.append((a, a + 1, a + 3, a + 2))
            me = bpy.data.meshes.new("Accent")
            me.from_pydata(verts, [], faces)
            o = bpy.data.objects.new("Accent", me)
            coll.objects.link(o)
            ss = o.modifiers.new("Sub", 'SUBSURF'); ss.levels = 3; ss.render_levels = 3
            ss.subdivision_type = 'SIMPLE'
            sw = o.modifiers.new("Wrap", 'SHRINKWRAP')
            sw.target = up
            sw.wrap_method = 'NEAREST_SURFACEPOINT'
            sw.offset = 0.0007
            so = o.modifiers.new("Solid", 'SOLIDIFY'); so.thickness = 0.0006
            C.assign(o, acc_m)
            parts.append(o)
    for p in parts:
        p.parent = root
    return root


def place_shoe(template_root, sk, side, coll):
    sgn = 1 if side == "L" else -1
    root = bpy.data.objects.new(f"Shoe_{side}", None)
    coll.objects.link(root)
    for ch in template_root.children:
        dup = ch.copy()
        dup.data = ch.data
        coll.objects.link(dup)
        dup.parent = root
        # keep modifier targets pointing at the shared upper
        for m in dup.modifiers:
            if m.type == 'SHRINKWRAP':
                m.target = template_root.children[0] if False else m.target
    F = sk.F(f"ankle_{side}")
    obj_from_matrix(root, F, sk.j(f"ankle_{side}"), mirror=(sgn < 0))
    return root


# =====================================================================
# Accessories
# =====================================================================
BEAD_COLORS = [(0.02, 0.12, 0.6), (0.05, 0.5, 0.2), (0.9, 0.7, 0.05), (0.75, 0.05, 0.08),
               (0.02, 0.02, 0.03), (0.35, 0.05, 0.6), (0.05, 0.45, 0.75), (0.85, 0.85, 0.9)]


def build_bracelets(sk, coll, seed=5):
    rnd = np.random.default_rng(seed)
    mats = [C.principled(f"Bead{i}", c, rough=0.2, coat=0.8) for i, c in enumerate(BEAD_COLORS)]
    bead_mesh = None
    objs = []
    for side, sgn in SIDES:
        W = f"wrist_{side}"
        F = sk.F(W)
        ax = F[:, 0] * sgn
        u, v = F[:, 1], F[:, 2]
        for k, (dx, R, br) in enumerate(((-0.016, 0.0245, 0.0062), (-0.031, 0.0265, 0.0058))):
            c = sk.j(W) + ax * dx
            n = int(2 * math.pi * R / (br * 2.05))
            for i in range(n):
                a = 2 * math.pi * i / n
                p = c + (math.cos(a) * u + math.sin(a) * v * 0.85) * R
                if bead_mesh is None:
                    b = C.uv_sphere("Bead", br, loc=tuple(p), seg=16, rings=10, coll=coll)
                    bead_mesh = b.data
                else:
                    b = bpy.data.objects.new("Bead", bead_mesh)
                    coll.objects.link(b)
                    b.location = tuple(p)
                b.scale = (br / 0.0062,) * 3
                b.active_material = None
                b.material_slots  # noqa
                b["mat"] = int(rnd.integers(len(mats)))
                objs.append(b)
    # per-object materials via object-linked slots
    for b in objs:
        if not b.data.materials:
            b.data.materials.append(mats[0])
        b.material_slots[0].link = 'OBJECT'
        b.material_slots[0].material = mats[b["mat"]]
    return objs


def build_logo(top_obj, sk, coll):
    """2x2 light-blue squares on the chest, shrink-wrapped to the top."""
    m = C.principled("Logo", PAL["logo_blue"], rough=0.6, sheen=0.3)
    Ch = sk.F("chest")
    objs = []
    for ix in (-1, 1):
        for iz in (-1, 1):
            c = sk.wp("chest", (ix * 0.0105, -0.15, -0.012 + iz * 0.0105))
            me = bpy.data.meshes.new("LogoSq")
            h = 0.0088
            verts = [(-h, 0, -h), (h, 0, -h), (h, 0, h), (-h, 0, h)]
            me.from_pydata(verts, [], [(0, 1, 2, 3)])
            o = bpy.data.objects.new("LogoSq", me)
            coll.objects.link(o)
            obj_from_matrix(o, Ch, c)
            ss = o.modifiers.new("Sub", 'SUBSURF'); ss.levels = 3; ss.render_levels = 3
            ss.subdivision_type = 'SIMPLE'
            sw = o.modifiers.new("Wrap", 'SHRINKWRAP')
            sw.target = top_obj
            sw.wrap_method = 'PROJECT'
            sw.use_project_y = True
            sw.use_negative_direction = True
            sw.use_positive_direction = True
            sw.offset = 0.0008
            C.assign(o, m)
            objs.append(o)
    return objs


# =====================================================================
# Assembly
# =====================================================================
_TEMPLATES = {}
HEAD_SCALE = 1.07


def build_character(pose="stand", name="Zuri", location=(0, 0, 0), rot_z=0.0,
                    coll=None, extra_pose=None, wink=False, voxel=0.002):
    """Create the full character. Returns (root_empty, skeleton)."""
    p = dict(POSES.get(pose, {})) if isinstance(pose, str) else dict(pose)
    if extra_pose:
        p.update(extra_pose)
    sk = Skeleton(p)
    coll = coll or C.collection(name)
    root = bpy.data.objects.new(name, None)
    coll.objects.link(root)

    # body
    bg = body_grid(sk, voxel)
    body = to_blender(f"{name}_Body", bg, coll, decimate=0.35)
    C.assign(body, mat_skin())
    body.parent = root

    # crop top
    tg = top_grid(sk, voxel)
    top = to_blender(f"{name}_Top", tg, coll, decimate=0.5)
    hem_o, hem_n, neck_sdf, arm_sdf = tg._trim
    V = verts_np(top)
    dist = np.minimum.reduce([np.abs((V - hem_o) @ hem_n), np.abs(neck_sdf(V)), np.abs(arm_sdf(V))])
    trim = 1 - smoothstep(0.0075, 0.0105, dist)
    add_float_attr(top, "trim", trim)
    C.assign(top, mat_fabric("TopFabric", PAL["top_white"], attr_mix=("trim", PAL["trim_blue"])))
    top.parent = root
    for o in build_logo(top, sk, coll):
        o.parent = root

    # shorts + frills + button
    sg = shorts_grid(sk, voxel)
    shorts = to_blender(f"{name}_Shorts", sg, coll, decimate=0.5)
    waist_o, waist_n, cut_planes = sg._cuts
    V = verts_np(shorts)
    band = 1 - smoothstep(0.014, 0.017, np.abs((V - waist_o) @ waist_n))
    add_float_attr(shorts, "band", band)
    C.assign(shorts, mat_denim())
    shorts.parent = root
    frill_m = mat_fabric("Frill", PAL["frill"], rough=0.7, sheen=0.8, scale=500)
    for side, (o, n) in cut_planes.items():
        fr = frill_ring(f"Frill_{side}", sg, o, n, coll)
        C.assign(fr, frill_m)
        fr.parent = root
    btn_pos = raycast(sg, sk.wp("spine", (0, -0.2, -0.026)), sk.F("spine")[:, 1], 0.25)
    if btn_pos is not None:
        btn = C.cylinder("Button", 0.0065, 0.003, seg=24, coll=coll)
        obj_from_matrix(btn, rot_from_axes(x=sk.F("spine")[:, 0], y=(0, 0, 1),
                                           z=-sk.F("spine")[:, 1]) if False else
                        rot_from_axes(x=sk.F("spine")[:, 0], z=-sk.F("spine")[:, 1]), btn_pos)
        bev = btn.modifiers.new("Bev", 'BEVEL'); bev.width = 0.001; bev.segments = 3
        C.assign(btn, C.principled("Brass", (0.8, 0.6, 0.3), rough=0.3, metal=1.0))
        btn.parent = root

    # head, hair, antennae
    try:
        _TEMPLATES["head"].name
    except (KeyError, ReferenceError):
        _TEMPLATES.clear()
    if "head" not in _TEMPLATES:
        tcoll = C.collection("_templates")
        bpy.context.view_layer.layer_collection.children["_templates"].exclude = False
        hr, hg = build_head(tcoll)
        build_hair(tcoll, hr)
        _TEMPLATES["head"] = hr
        _TEMPLATES["shoe"] = build_shoe_template(tcoll)
        tcoll.hide_render = True
        bpy.context.view_layer.layer_collection.children["_templates"].exclude = True
    head_root = instance_tree(_TEMPLATES["head"], coll, f"{name}_Head")
    obj_from_matrix(head_root, sk.F("head"), sk.j("head"), scale=(HEAD_SCALE,) * 3)
    head_root.parent = root
    head_root.matrix_parent_inverse = Matrix.Identity(4)
    if wink:
        apply_wink(head_root, coll)

    # shoes
    for side, sgn in SIDES:
        sh = instance_tree(_TEMPLATES["shoe"], coll, f"{name}_Shoe_{side}")
        obj_from_matrix(sh, sk.F(f"ankle_{side}"), sk.j(f"ankle_{side}"), mirror=(sgn < 0),
                        scale=(1.17, 1.15, 0.98))
        sh.parent = root
        sh.matrix_parent_inverse = Matrix.Identity(4)

    for b in build_bracelets(sk, coll):
        b.parent = root

    root.location = location
    root.rotation_euler = (0, 0, rot_z)
    root["skeleton_pose"] = str(pose)
    return root, sk


def instance_tree(src_root, coll, name):
    """Duplicate an empty + its children (sharing mesh data)."""
    root = bpy.data.objects.new(name, None)
    coll.objects.link(root)
    mapping = {src_root: root}

    def rec(src, dst_parent):
        for ch in src.children:
            d = ch.copy()
            coll.objects.link(d)
            d.parent = dst_parent
            d.matrix_parent_inverse = ch.matrix_parent_inverse.copy()
            d.matrix_basis = ch.matrix_basis.copy()
            mapping[ch] = d
            rec(ch, d)

    rec(src_root, root)
    # retarget shrinkwrap modifiers to the duplicated targets
    for src, dst in mapping.items():
        for m in getattr(dst, "modifiers", []):
            if m.type == 'SHRINKWRAP' and m.target in mapping:
                m.target = mapping[m.target]
    return root


def apply_wink(head_root, coll):
    """Replace her left eye with a closed happy-arc (wink)."""
    for ch in list(head_root.children):
        if ch.name.startswith("Eye_L"):
            loc = ch.matrix_local.translation.copy()
            ch.hide_render = True
            pts = []
            for t in np.linspace(-1, 1, 9):
                pts.append((loc.x + t * 0.026, loc.y - 0.012 + 0.004 * t * t, loc.z - 0.004 + 0.012 * (1 - t * t)))
            arc = C.curve_tube("Wink", pts, bevel=0.0032, coll=coll)
            C.assign(arc, C.principled("WinkLine", PAL["eye"], rough=0.3))
            arc.parent = head_root
        if ch.name.startswith("EyeHL") and ch.matrix_local.translation.x > 0:
            ch.hide_render = True


# =====================================================================
# Props in hand & villager variants
# =====================================================================
def hand_frame(root, sk, side):
    """World-space palm centre, palm normal, finger direction for a built character."""
    c, n, fwd = sk.palm(side)
    M = root.matrix_world
    R3 = M.to_3x3()
    return (M @ Vector(c.tolist()), (R3 @ Vector(n.tolist())).normalized(),
            (R3 @ Vector(fwd.tolist())).normalized())


def put_in_hand(obj, root, sk, side, lift=0.03, along=0.0, rot=None):
    """Place obj so it rests in the palm (lift = distance out of the palm)."""
    c, n, f = hand_frame(root, sk, side)
    obj.location = c + n * lift + f * along
    if rot is None:
        z = n
        x = f - z * f.dot(z)
        x.normalize()
        y = z.cross(x)
        obj.rotation_euler = Matrix((x, y, z)).transposed().to_euler()
    else:
        obj.rotation_euler = rot
    return obj


VARIANTS = {
    "teal": dict(skin=(0.05, 0.55, 0.40), hair=(0.05, 0.25, 0.85), top=(1.0, 0.75, 0.10), shorts=(0.55, 0.05, 0.10)),
    "lilac": dict(skin=(0.45, 0.35, 0.85), hair=(0.95, 0.55, 0.05), top=(0.20, 0.70, 0.30), shorts=(0.10, 0.10, 0.12)),
    "mint": dict(skin=(0.45, 0.85, 0.55), hair=(0.40, 0.05, 0.60), top=(0.95, 0.30, 0.45), shorts=(0.05, 0.30, 0.55)),
    "blue": dict(skin=(0.15, 0.45, 0.95), hair=(0.95, 0.85, 0.20), top=(0.95, 0.95, 0.95), shorts=(0.85, 0.25, 0.05)),
    "olive": dict(skin=(0.40, 0.55, 0.10), hair=(0.10, 0.65, 0.55), top=(0.60, 0.20, 0.80), shorts=(0.70, 0.60, 0.45)),
}


def recolor(root, variant):
    v = VARIANTS[variant] if isinstance(variant, str) else variant
    key = variant if isinstance(variant, str) else "custom"
    repl = {}
    if "skin" in v:
        repl["Skin"] = C.principled(f"Skin_{key}", v["skin"], rough=0.42, sss=0.1, sss_radius=(0.3, 0.5, 0.3))
        repl["FaceSkin"] = repl["Skin"]
    if "hair" in v:
        repl["Hair"] = C.principled(f"Hair_{key}", v["hair"], rough=0.42, sheen=0.1)
    if "top" in v:
        repl["TopFabric"] = mat_fabric(f"Top_{key}", v["top"])
    if "shorts" in v:
        repl["Denim"] = C.principled(f"Shorts_{key}", v["shorts"], rough=0.7, sheen=0.3)

    def rec(o):
        for s in getattr(o, "material_slots", []):
            if s.material and s.material.name in repl:
                new = repl[s.material.name]
                s.link = 'OBJECT'
                s.material = new
        for ch in o.children:
            rec(ch)
    rec(root)
    return root


def villager(name, pose, location, rot_z=0.0, variant="teal", scale=1.0, coll=None, voxel=0.003):
    root, sk = build_character(pose, name=name, location=location, rot_z=rot_z, coll=coll, voxel=voxel)
    root.scale = (scale,) * 3
    recolor(root, variant)
    return root, sk
