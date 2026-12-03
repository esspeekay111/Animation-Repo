"""Larger set pieces: farm (corn, barn, windmill), school, playground, beach,
futuristic city."""
import math
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix

from . import common as C
from . import props as P

WHITE = (0.92, 0.92, 0.90)


def _paint(name, color, rough=0.6, **kw):
    return P.mat(name, color, [c * 0.9 for c in color], rough=rough, scale=6, bump=0.08, **kw)


def prism(name, profile, depth, coll=None):
    """Extrude a 2D profile [(x, z), ...] (in XZ) along Y by depth (centred)."""
    bm = bmesh.new()
    vs = [bm.verts.new((x, -depth / 2, z)) for x, z in profile]
    f = bm.faces.new(vs)
    res = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in [e for e in res['geom'] if isinstance(e, bmesh.types.BMVert)]:
        v.co.y += depth
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return C.mesh_from_bmesh(name, bm, coll)


# =====================================================================
# Farm
# =====================================================================
def corn_plant_kit(n=3):
    c = bpy.data.collections.get("CornKit")
    if c:
        return list(c.objects)
    c = C.collection("CornKit")
    stalk_m = P.mat("CornStalk", (0.20, 0.42, 0.05), (0.32, 0.55, 0.08), rough=0.5, sss=0.1)
    leaf_m = P.mat("CornLeaf", (0.12, 0.40, 0.04), (0.30, 0.62, 0.08), rough=0.45, sss=0.15, scale=3)
    cob_m = P.mat("CornCob", (0.95, 0.75, 0.10), (1.0, 0.85, 0.25), rough=0.4, scale=60, bump=0.4)
    husk_m = P.mat("CornHusk", (0.45, 0.60, 0.15), (0.65, 0.72, 0.25), rough=0.5)
    out = []
    for k in range(n):
        rnd = np.random.default_rng(k)
        H = rnd.uniform(1.5, 1.9)
        parts = [C.cylinder("stalk", 0.018, H, loc=(0, 0, H / 2), seg=8, r2=0.008, coll=c)]
        C.assign(parts[0], stalk_m)
        for i in range(9):
            z = H * (0.15 + 0.85 * i / 9)
            a = i * 2.4 + rnd.uniform(-0.3, 0.3)
            L = 0.55 * (1 - 0.5 * i / 9) + rnd.uniform(-0.05, 0.05)
            pts = []
            for t in np.linspace(0, 1, 8):
                d = L * t
                droop = 0.35 * L * t * t
                pts.append((math.cos(a) * d, math.sin(a) * d, z + 0.25 * L * t - droop))
            # leaf ribbon
            bm = bmesh.new()
            vs = []
            for j, p in enumerate(pts):
                t = j / (len(pts) - 1)
                w = 0.035 * math.sin(math.pi * min(1.0, t * 1.2 + 0.05)) + 0.004
                side = Vector((-math.sin(a), math.cos(a), 0)) * w
                vs.append((bm.verts.new(Vector(p) - side), bm.verts.new(Vector(p) + side)))
            for j in range(len(vs) - 1):
                bm.faces.new((vs[j][0], vs[j][1], vs[j + 1][1], vs[j + 1][0]))
            lf = C.mesh_from_bmesh("leaf", bm, c)
            C.smooth(lf)
            C.assign(lf, leaf_m)
            parts.append(lf)
        for j in range(rnd.integers(1, 3)):
            z = H * rnd.uniform(0.5, 0.7)
            a = rnd.uniform(0, 6.28)
            cob = C.uv_sphere("cob", 1.0, seg=16, rings=10, coll=c)
            cob.scale = (0.03, 0.03, 0.10)
            cob.location = (math.cos(a) * 0.05, math.sin(a) * 0.05, z)
            cob.rotation_euler = (math.sin(a) * 0.4, -math.cos(a) * 0.4, 0)
            C.assign(cob, cob_m)
            husk = C.uv_sphere("husk", 1.0, seg=12, rings=8, coll=c)
            husk.scale = (0.034, 0.034, 0.08)
            husk.location = (math.cos(a) * 0.05, math.sin(a) * 0.05, z - 0.04)
            husk.rotation_euler = cob.rotation_euler
            C.assign(husk, husk_m)
            parts += [cob, husk]
        for p in parts:
            C.apply_transform(p, loc=True)
        plant = C.join(parts, f"Corn{k}")
        plant.location = (0, 0, 0)
        out.append(plant)
    lc = bpy.context.view_layer.layer_collection.children.get("CornKit")
    if lc:
        lc.exclude = True
    return out


def corn_field(name, origin, rows=10, cols=20, row_gap=0.8, gap=0.45, rot_z=0.0, coll=None, seed=0):
    rnd = np.random.default_rng(seed)
    coll = coll or C.collection("Farm")
    root = P.empty(name, origin, rot_z, coll)
    kit = corn_plant_kit()
    soil = C.cube(name + "_soil", (cols * gap + 1, rows * row_gap + 1, 0.1),
                  loc=((cols - 1) * gap / 2, (rows - 1) * row_gap / 2, -0.03), coll=coll)
    C.assign(soil, P.mat("Soil", (0.18, 0.10, 0.05), (0.30, 0.18, 0.09), rough=0.95, scale=4, bump=0.8, detail=8))
    soil.parent = root
    for r in range(rows):
        ridge = C.cylinder(name + "_ridge", 0.18, cols * gap + 0.5, loc=((cols - 1) * gap / 2, r * row_gap, 0.0),
                           seg=12, coll=coll)
        ridge.rotation_euler = (0, math.pi / 2, 0)
        ridge.scale = (0.45, 1, 1)
        P.displace(ridge, strength=0.03, size=0.1)
        C.assign(ridge, P.mat("Soil", (0.18, 0.10, 0.05)))
        ridge.parent = root
        for cc in range(cols):
            src = kit[int(rnd.integers(len(kit)))]
            o = bpy.data.objects.new("Corn", src.data)
            coll.objects.link(o)
            o.location = (cc * gap + rnd.uniform(-0.08, 0.08), r * row_gap + rnd.uniform(-0.06, 0.06), 0.05)
            o.rotation_euler = (rnd.uniform(-0.06, 0.06), rnd.uniform(-0.06, 0.06), rnd.uniform(0, 6.28))
            s = rnd.uniform(0.85, 1.12)
            o.scale = (s, s, s)
            o.parent = root
    return root


def barn(name, loc, rot_z=0.0, coll=None, w=6.0, d=8.0, h=3.6):
    coll = coll or C.collection("Farm")
    root = P.empty(name, loc, rot_z, coll)
    red = P.mat("BarnRed", (0.55, 0.04, 0.03), (0.68, 0.08, 0.05), rough=0.7, scale=3, bump=0.25)
    trim = _paint("BarnWhite", WHITE)
    roof_m = P.mat("BarnRoof", (0.20, 0.20, 0.22), (0.30, 0.30, 0.32), rough=0.6, scale=4, bump=0.3)
    # gambrel profile in XZ (width along X), extruded along Y (depth)
    prof = [(-w / 2, 0), (w / 2, 0), (w / 2, h), (w * 0.33, h + 1.6), (0, h + 2.3), (-w * 0.33, h + 1.6), (-w / 2, h)]
    body = prism(name + "_body", prof, d, coll)
    C.assign(body, red)
    body.parent = root
    # roof panels slightly larger than the walls
    rprof = [(-w / 2 - 0.3, h - 0.2), (-w * 0.34, h + 1.62), (0, h + 2.38), (w * 0.34, h + 1.62), (w / 2 + 0.3, h - 0.2),
             (w / 2 + 0.3, h - 0.05), (w * 0.34, h + 1.78), (0, h + 2.55), (-w * 0.34, h + 1.78), (-w / 2 - 0.3, h - 0.05)]
    roof = prism(name + "_roof", rprof, d + 0.6, coll)
    C.assign(roof, roof_m)
    roof.parent = root
    # big front door with white X trim (front face at y=-d/2)
    dw, dh = 2.6, 2.8
    door = C.cube(name + "_door", (dw, 0.08, dh), loc=(0, -d / 2 - 0.03, dh / 2), coll=coll)
    C.assign(door, red)
    door.parent = root
    for (x0, z0, x1, z1) in ((-dw / 2, 0, dw / 2, dh), (-dw / 2, dh, dw / 2, 0)):
        L = math.hypot(x1 - x0, z1 - z0)
        bar = C.cube(name + "_x", (L, 0.05, 0.14), loc=((x0 + x1) / 2, -d / 2 - 0.09, (z0 + z1) / 2), coll=coll)
        bar.rotation_euler = (0, -math.atan2(z1 - z0, x1 - x0), 0)
        C.assign(bar, trim)
        bar.parent = root
    for (x, z, sx, sz) in ((0, dh, dw + 0.2, 0.14), (-dw / 2, dh / 2, 0.14, dh), (dw / 2, dh / 2, 0.14, dh),
                           (-w / 2, h / 2, 0.16, h), (w / 2, h / 2, 0.16, h), (0, h, w, 0.16)):
        fr = C.cube(name + "_trim", (sx, 0.06, sz), loc=(x, -d / 2 - 0.08, z), coll=coll)
        C.assign(fr, trim)
        fr.parent = root
    # hay loft window
    lw = C.cube(name + "_loft", (1.1, 0.08, 1.0), loc=(0, -d / 2 - 0.03, h + 0.9), coll=coll)
    C.assign(lw, P.mat("LoftDark", (0.05, 0.03, 0.02), rough=0.9))
    lw.parent = root
    for (x, z, sx, sz) in ((0, h + 1.4, 1.3, 0.12), (0, h + 0.4, 1.3, 0.12), (-0.6, h + 0.9, 0.12, 1.1), (0.6, h + 0.9, 0.12, 1.1)):
        fr = C.cube(name + "_ltrim", (sx, 0.06, sz), loc=(x, -d / 2 - 0.08, z), coll=coll)
        C.assign(fr, trim)
        fr.parent = root
    # little rooftop cupola with a weather vane
    cup = C.cube(name + "_cupola", (0.8, 0.8, 0.7), loc=(0, 0, h + 2.6), coll=coll)
    C.assign(cup, trim)
    cup.parent = root
    cr = prism(name + "_cuproof", [(-0.6, 0), (0.6, 0), (0, 0.5)], 1.0, coll)
    cr.location = (0, 0, h + 2.95)
    C.assign(cr, roof_m)
    cr.parent = root
    return root


def windmill(name, loc, rot_z=0.0, coll=None, h=8.0, blades=18):
    coll = coll or C.collection("Farm")
    root = P.empty(name, loc, rot_z, coll)
    metal = C.principled("WindmillMetal", (0.55, 0.55, 0.58), rough=0.4, metal=0.8)
    red = P.mat("BarnRed", (0.55, 0.04, 0.03))
    base_w, top_w = 1.4, 0.3
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    legs = []
    for cx, cy in corners:
        a = Vector((cx * base_w / 2, cy * base_w / 2, 0))
        b = Vector((cx * top_w / 2, cy * top_w / 2, h))
        legs.append((a, b))
        lg = C.curve_tube(name + "_leg", [tuple(a), tuple(b)], bevel=0.045, coll=coll)
        C.assign(lg, metal)
        lg.parent = root
    # cross bracing
    levels = 6
    for i in range(levels):
        t0, t1 = i / levels, (i + 1) / levels
        for k in range(4):
            a0 = legs[k][0].lerp(legs[k][1], t0)
            b1 = legs[(k + 1) % 4][0].lerp(legs[(k + 1) % 4][1], t1)
            a1 = legs[k][0].lerp(legs[k][1], t1)
            b0 = legs[(k + 1) % 4][0].lerp(legs[(k + 1) % 4][1], t0)
            for p, q in ((a0, b1), (b0, a1), (a1, legs[(k + 1) % 4][0].lerp(legs[(k + 1) % 4][1], t1))):
                br = C.curve_tube(name + "_br", [tuple(p), tuple(q)], bevel=0.02, coll=coll)
                br.data.bevel_resolution = 2
                C.assign(br, metal)
                br.parent = root
    hub_z = h + 0.3
    hub = C.cylinder(name + "_hub", 0.18, 0.4, loc=(0, -0.2, hub_z), seg=16, coll=coll)
    hub.rotation_euler = (math.pi / 2, 0, 0)
    C.assign(hub, red)
    hub.parent = root
    rotor = P.empty(name + "_rotor", (0, -0.42, hub_z), 0, coll)
    rotor.parent = root
    rotor.rotation_euler = (0, 0.2, 0)
    for i in range(blades):
        a = 2 * math.pi * i / blades
        bl = C.cube(name + "_blade", (0.28, 0.02, 1.5), loc=(0, 0, 0.95), coll=coll)
        bl.rotation_euler = (0.25, 0, 0)
        C.apply_transform(bl, loc=True)
        bl.rotation_euler = (0, a, 0)
        C.assign(bl, metal if i % 2 else red)
        bl.parent = rotor
    ring = C.torus(name + "_ring", 1.15, 0.025, loc=(0, -0.42, hub_z), coll=coll)
    ring.rotation_euler = (math.pi / 2, 0, 0)
    C.assign(ring, metal)
    ring.parent = root
    tail = C.cube(name + "_tail", (0.05, 1.6, 0.8), loc=(0, 1.0, hub_z + 0.1), coll=coll)
    C.assign(tail, red)
    tail.parent = root
    return root


def hay_bale(name, loc, rot_z=0.0, coll=None):
    coll = coll or C.collection("Farm")
    b = C.cylinder(name, 0.6, 1.1, loc=loc, seg=32, coll=coll)
    b.rotation_euler = (0, math.pi / 2, rot_z)
    bev = b.modifiers.new("Bev", 'BEVEL'); bev.width = 0.08; bev.segments = 4
    C.assign(b, P.mat("Hay", (0.75, 0.58, 0.20), (0.90, 0.75, 0.32), rough=0.9, scale=40, bump=0.8, bump_dist=0.01,
                      distortion=3))
    return b


# =====================================================================
# School
# =====================================================================
def school(name, loc, rot_z=0.0, coll=None, w=16.0, d=8.0):
    coll = coll or C.collection("School")
    root = P.empty(name, loc, rot_z, coll)
    wall = P.mat("SchoolWall", (0.95, 0.80, 0.58), (1.0, 0.88, 0.68), rough=0.8, scale=2, bump=0.2)
    trim = _paint("SchoolTrim", (0.98, 0.95, 0.88))
    roof_m = P.mat("SchoolRoof", (0.75, 0.25, 0.10), (0.85, 0.35, 0.15), rough=0.6, scale=3, bump=0.3)
    blue = (0.10, 0.35, 0.80)
    h = 6.4
    body = C.cube(name + "_body", (w, d, h), loc=(0, 0, h / 2), coll=coll)
    C.assign(body, wall)
    body.parent = root
    # central tower block
    tw, th = 4.2, 9.0
    tower = C.cube(name + "_tower", (tw, d * 0.6, th), loc=(0, -d * 0.25, th / 2), coll=coll)
    C.assign(tower, wall)
    tower.parent = root
    # roofs
    for (cx, cw, cd, cz, ch) in ((0, w + 0.6, d + 0.6, h, 2.2), (0, tw + 0.6, d * 0.6 + 0.6, th, 1.6)):
        r = prism(name + "_roof", [(-cd / 2, 0), (cd / 2, 0), (0, ch)], cw, coll)
        r.rotation_euler = (0, 0, math.pi / 2)
        r.location = (cx, (-d * 0.25 if cw < w else 0), cz)
        C.assign(r, roof_m)
        r.parent = root
    # cornice bands
    for z in (h, 3.2):
        band = C.cube(name + "_band", (w + 0.1, d + 0.1, 0.16), loc=(0, 0, z), coll=coll)
        C.assign(band, trim)
        band.parent = root
    # windows
    win_m = P.glass_window_mat("SchoolGlass", interior=(1.0, 0.85, 0.6), strength=0.3)
    fr_m = _paint("SchoolBlue", blue)
    fy = -d / 2 - 0.02
    for floor_z in (1.1, 4.3):
        for x in np.arange(-w / 2 + 1.4, w / 2 - 1.0, 1.8):
            if abs(x) < tw / 2 + 0.6:
                continue
            g = C.cube(name + "_win", (1.0, 0.05, 1.5), loc=(x, fy, floor_z + 0.75), coll=coll)
            C.assign(g, win_m)
            g.parent = root
            for (dx, dz, sx, sz) in ((0, 0.75, 1.15, 0.08), (0, -0.75, 1.15, 0.08), (-0.55, 0, 0.08, 1.55),
                                     (0.55, 0, 0.08, 1.55), (0, 0, 0.05, 1.5), (0, 0.15, 1.0, 0.05)):
                f = C.cube(name + "_wf", (sx, 0.08, sz), loc=(x + dx, fy - 0.03, floor_z + 0.75 + dz), coll=coll)
                C.assign(f, fr_m)
                f.parent = root
            sill = C.cube(name + "_sill", (1.3, 0.2, 0.08), loc=(x, fy - 0.08, floor_z - 0.05), coll=coll)
            C.assign(sill, trim)
            sill.parent = root
    ty = -d * 0.25 - d * 0.3 - 0.02
    # entrance: double doors with arch
    door = P.extrude_outline(name + "_door", P.outline_arch(2.0, 2.9), 0.1, coll)
    door.location = (0, ty + 0.05, 0.3)
    C.assign(door, P.wood_mat("DoorWood", (0.30, 0.10, 0.12), (0.16, 0.05, 0.06)))
    door.parent = root
    dfr = P.outline_tube(name + "_dfr", P.outline_arch(2.0, 2.9), 0.1, coll)
    dfr.location = (0, ty - 0.05, 0.3)
    C.assign(dfr, trim)
    dfr.parent = root
    # steps
    for i in range(3):
        st = C.cube(name + "_step", (3.6 - i * 0.3, 1.2 - i * 0.3, 0.1), loc=(0, ty - 0.6 + i * 0.15, 0.05 + i * 0.1),
                    bevel=0.01, coll=coll)
        C.assign(st, P.mat("StepStone", (0.50, 0.47, 0.44), (0.68, 0.64, 0.58), rough=0.9, scale=5, bump=0.4))
        st.parent = root
    # tower windows
    for z in (4.3,):
        for x in (-1.0, 1.0):
            g = C.cube(name + "_twin", (0.8, 0.05, 1.5), loc=(x, ty, z + 0.75), coll=coll)
            C.assign(g, win_m)
            g.parent = root
            f = C.cube(name + "_twf", (0.95, 0.08, 1.65), loc=(x, ty + 0.01, z + 0.75), coll=coll)
            C.assign(f, fr_m)
            f.parent = root
    # SCHOOL sign
    sign = C.cube(name + "_signboard", (3.4, 0.12, 0.8), loc=(0, ty - 0.06, 3.55), bevel=0.04, coll=coll)
    C.assign(sign, _paint("SignCream", (0.97, 0.93, 0.85)))
    sign.parent = root
    cu = bpy.data.curves.new(name + "_txt", 'FONT')
    cu.body = "SCHOOL"
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    cu.size = 0.6
    cu.extrude = 0.02
    cu.space_character = 1.1
    t = bpy.data.objects.new(name + "_text", cu)
    coll.objects.link(t)
    t.rotation_euler = (math.pi / 2, 0, 0)
    t.location = (0, ty - 0.14, 3.55)
    C.assign(t, _paint("SchoolNavy", (0.03, 0.08, 0.30)))
    t.parent = root
    # clock
    cz = 7.4
    face = C.cylinder(name + "_clock", 0.75, 0.08, loc=(0, ty - 0.05, cz), seg=48, coll=coll)
    face.rotation_euler = (math.pi / 2, 0, 0)
    C.assign(face, _paint("ClockFace", (0.98, 0.98, 0.96)))
    face.parent = root
    ring = C.torus(name + "_clockring", 0.78, 0.06, loc=(0, ty - 0.1, cz), coll=coll)
    ring.rotation_euler = (math.pi / 2, 0, 0)
    C.assign(ring, _paint("SchoolNavy", (0.03, 0.08, 0.30)))
    ring.parent = root
    for i in range(12):
        a = 2 * math.pi * i / 12
        tk = C.cube(name + "_tick", (0.04, 0.02, 0.12 if i % 3 else 0.18),
                    loc=(math.sin(a) * 0.62, ty - 0.1, cz + math.cos(a) * 0.62), coll=coll)
        tk.rotation_euler = (0, a, 0)
        C.assign(tk, _paint("SchoolNavy", (0.03, 0.08, 0.30)))
        tk.parent = root
    for (L, ang) in ((0.4, -math.radians(60)), (0.55, math.radians(0))):
        hand = C.cube(name + "_hand", (0.05, 0.02, L), loc=(math.sin(ang) * L / 2, ty - 0.13, cz + math.cos(ang) * L / 2),
                      coll=coll)
        hand.rotation_euler = (0, ang, 0)
        C.assign(hand, _paint("SchoolNavy", (0.03, 0.08, 0.30)))
        hand.parent = root
    # flag pole
    pole = C.cylinder(name + "_flagpole", 0.05, 8.5, loc=(w / 2 + 1.5, -d / 2 - 2.5, 4.25), seg=12, coll=coll)
    C.assign(pole, C.principled("Metal", (0.8, 0.8, 0.85), rough=0.3, metal=1.0))
    pole.parent = root
    flag = C.cube(name + "_flag", (1.4, 0.02, 0.9), loc=(w / 2 + 2.2, -d / 2 - 2.5, 7.9), coll=coll)
    C.assign(flag, P.stripes_mat("AlienFlag", (0.4, 0.9, 0.2), (0.6, 0.15, 0.85), freq=3, axis='Z'))
    flag.parent = root
    return root


# =====================================================================
# Playground
# =====================================================================
def swing_set(name, loc, rot_z=0.0, coll=None, seats=2):
    coll = coll or C.collection("Park")
    root = P.empty(name, loc, rot_z, coll)
    frame_m = _paint("SwingRed", (0.85, 0.12, 0.08), coat=0.3)
    seat_m = _paint("SwingBlue", (0.08, 0.35, 0.85), coat=0.3)
    chain_m = C.principled("Chain", (0.7, 0.7, 0.72), rough=0.3, metal=1.0)
    W, H = 1.2 * seats + 0.6, 2.3
    for x in (-W / 2, W / 2):
        for sy in (-1, 1):
            lg = C.curve_tube(name + "_leg", [(x, sy * 0.75, 0), (x, 0, H)], bevel=0.04, coll=coll)
            C.assign(lg, frame_m)
            lg.parent = root
    bar = C.curve_tube(name + "_bar", [(-W / 2 - 0.1, 0, H), (W / 2 + 0.1, 0, H)], bevel=0.05, coll=coll)
    C.assign(bar, frame_m)
    bar.parent = root
    for i in range(seats):
        x = -W / 2 + 0.6 + 1.2 * i + 0.3
        for dx in (-0.2, 0.2):
            ch = C.curve_tube(name + "_chain", [(x + dx, 0, H), (x + dx, 0, 0.5)], bevel=0.008, coll=coll)
            C.assign(ch, chain_m)
            ch.parent = root
        seat = C.cube(name + "_seat", (0.5, 0.2, 0.04), loc=(x, 0, 0.5), bevel=0.015, coll=coll)
        C.assign(seat, seat_m)
        seat.parent = root
    return root


def slide_tower(name, loc, rot_z=0.0, coll=None):
    coll = coll or C.collection("Park")
    root = P.empty(name, loc, rot_z, coll)
    post_m = _paint("PlayYellow", (0.95, 0.70, 0.05), coat=0.3)
    deck_m = P.wood_mat("DeckWood", (0.55, 0.32, 0.14), (0.35, 0.18, 0.07))
    roof_m = _paint("PlayRed", (0.85, 0.12, 0.10), coat=0.3)
    slide_m = _paint("SlideBlue", (0.10, 0.40, 0.95), coat=0.6, rough=0.2)
    H = 1.4
    for x in (-0.7, 0.7):
        for y in (-0.7, 0.7):
            p = C.cylinder(name + "_post", 0.06, H + 1.4, loc=(x, y, (H + 1.4) / 2), seg=12, coll=coll)
            C.assign(p, post_m)
            p.parent = root
    deck = C.cube(name + "_deck", (1.6, 1.6, 0.1), loc=(0, 0, H), coll=coll)
    C.assign(deck, deck_m)
    deck.parent = root
    roof = P.lathe(name + "_roof", [(0, H + 2.2), (1.25, H + 1.35), (1.25, H + 1.28), (0, H + 1.3)], seg=4, coll=coll)
    roof.rotation_euler = (0, 0, math.pi / 4)
    C.assign(roof, roof_m)
    roof.parent = root
    for y in (-0.7, 0.7):
        rail = C.cube(name + "_rail", (1.5, 0.05, 0.6), loc=(0, y, H + 0.35), coll=coll)
        C.assign(rail, post_m)
        rail.parent = root
    # ladder
    for x in (-0.25, 0.25):
        lr = C.curve_tube(name + "_lr", [(x, 0.75, H), (x, 1.5, 0)], bevel=0.03, coll=coll)
        C.assign(lr, post_m)
        lr.parent = root
    for i in range(5):
        t = (i + 0.5) / 5
        rung = C.cylinder(name + "_rung", 0.02, 0.5, loc=(0, 0.75 + 0.75 * t, H * (1 - t)), seg=8, coll=coll)
        rung.rotation_euler = (0, math.pi / 2, 0)
        C.assign(rung, roof_m)
        rung.parent = root
    # slide: curved trough
    n = 24
    verts, faces = [], []
    prof = [(-0.3, 0.12), (-0.28, 0.02), (-0.2, 0.0), (0.2, 0.0), (0.28, 0.02), (0.3, 0.12)]
    for i in range(n + 1):
        t = i / n
        y = -0.8 - 2.6 * t
        z = H * (1 - t) ** 1.4 + 0.05 * (1 - t) + 0.15 * t * (1 - t)
        z = max(z, 0.08)
        for (x, dz) in prof:
            verts.append((x, y, z + dz))
    for i in range(n):
        for j in range(len(prof) - 1):
            a = i * len(prof) + j
            b = a + len(prof)
            faces.append((a, a + 1, b + 1, b))
    me = bpy.data.meshes.new(name + "_slide")
    me.from_pydata(verts, [], faces)
    sl = bpy.data.objects.new(name + "_slide", me)
    coll.objects.link(sl)
    C.smooth(sl)
    so = sl.modifiers.new("Sol", 'SOLIDIFY'); so.thickness = 0.03
    C.add_subsurf(sl, 1, 2)
    C.assign(sl, slide_m)
    sl.parent = root
    return root


def bench(name, loc, rot_z=0.0, coll=None):
    coll = coll or C.collection("Park")
    root = P.empty(name, loc, rot_z, coll)
    wood = P.wood_mat("BenchWood", (0.55, 0.30, 0.12), (0.35, 0.18, 0.07))
    iron = C.principled("Iron", (0.08, 0.08, 0.09), rough=0.4, metal=0.8)
    for i in range(3):
        sl = C.cube(name + "_slat", (1.6, 0.1, 0.04), loc=(0, -0.15 + i * 0.13, 0.45), bevel=0.01, coll=coll)
        C.assign(sl, wood)
        sl.parent = root
    for i in range(2):
        sl = C.cube(name + "_back", (1.6, 0.04, 0.1), loc=(0, 0.22, 0.65 + i * 0.15), bevel=0.01, coll=coll)
        C.assign(sl, wood)
        sl.parent = root
    for x in (-0.65, 0.65):
        lg = C.cube(name + "_leg", (0.06, 0.45, 0.45), loc=(x, 0, 0.22), coll=coll)
        C.assign(lg, iron)
        lg.parent = root
    return root


# =====================================================================
# Beach
# =====================================================================
def palm(name, loc, h=6.0, lean=(0.8, 0.2), coll=None, seed=0):
    rnd = np.random.default_rng(seed)
    coll = coll or C.collection("Beach")
    root = P.empty(name, loc, rnd.uniform(0, 6.28), coll)
    bark = P.mat("PalmBark", (0.45, 0.32, 0.18), (0.60, 0.45, 0.28), rough=0.85, scale=12, bump=0.6)
    pts = []
    for t in np.linspace(0, 1, 7):
        pts.append((lean[0] * t * t * h * 0.3, lean[1] * t * t * h * 0.3, h * t))
    tr = C.curve_tube(name + "_trunk", pts, radii=[1.3, 1.15, 1.0, 0.95, 0.9, 0.85, 0.8], bevel=0.14, coll=coll)
    C.assign(tr, bark)
    tr.parent = root
    top = Vector(pts[-1])
    frond_m = P.mat("Frond", (0.06, 0.35, 0.04), (0.20, 0.55, 0.06), rough=0.5, sss=0.1, scale=2)
    for i in range(9):
        a = 2 * math.pi * i / 9 + rnd.uniform(-0.2, 0.2)
        L = rnd.uniform(2.2, 2.9)
        bm = bmesh.new()
        rows = []
        for j in range(16):
            t = j / 15
            d = L * t
            p = top + Vector((math.cos(a) * d, math.sin(a) * d, 0.6 * L * t - 1.3 * L * t * t * 0.7))
            w = 0.45 * math.sin(math.pi * min(1, t * 1.1)) + 0.02
            side = Vector((-math.sin(a), math.cos(a), 0))
            rows.append((bm.verts.new(p - side * w + Vector((0, 0, -0.1 * w))), bm.verts.new(p),
                         bm.verts.new(p + side * w + Vector((0, 0, -0.1 * w)))))
        for j in range(len(rows) - 1):
            for k in range(2):
                bm.faces.new((rows[j][k], rows[j][k + 1], rows[j + 1][k + 1], rows[j + 1][k]))
        fr = C.mesh_from_bmesh(name + "_frond", bm, coll)
        C.smooth(fr)
        C.assign(fr, frond_m)
        fr.parent = root
    for i in range(3):
        cn = C.uv_sphere(name + "_coco", 0.13, loc=tuple(top + Vector((0.12 * math.cos(i * 2.1), 0.12 * math.sin(i * 2.1), -0.15))),
                         coll=coll)
        C.assign(cn, P.mat("Coconut", (0.30, 0.18, 0.08), rough=0.7))
        cn.parent = root
    return root


def beach_umbrella(name, loc, coll=None, tilt=(0.15, 0.1)):
    coll = coll or C.collection("Beach")
    root = P.empty(name, loc, 0, coll)
    pole = C.cylinder(name + "_pole", 0.025, 2.3, loc=(0, 0, 1.0), seg=12, coll=coll)
    C.assign(pole, _paint("UmbPole", WHITE))
    pole.parent = root
    canopy = P.lathe(name + "_can", [(0, 2.25), (0.4, 2.18), (0.9, 2.02), (1.3, 1.82), (1.32, 1.80), (0, 1.95)], seg=16,
                     coll=coll)
    C.add_subsurf(canopy, 1, 1)
    m = bpy.data.materials.get("UmbrellaStripes")
    if not m:
        m = C.principled("UmbrellaStripes", (0.95, 0.15, 0.35), rough=0.6, sheen=0.3)
        nt, L = m.node_tree.nodes, m.node_tree.links
        tc = nt.new("ShaderNodeTexCoord")
        sep = nt.new("ShaderNodeSeparateXYZ")
        L.new(tc.outputs["Object"], sep.inputs[0])
        at = nt.new("ShaderNodeMath"); at.operation = 'ARCTAN2'
        L.new(sep.outputs["Y"], at.inputs[0]); L.new(sep.outputs["X"], at.inputs[1])
        mul = nt.new("ShaderNodeMath"); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 8 / math.pi
        L.new(at.outputs[0], mul.inputs[0])
        pp = nt.new("ShaderNodeMath"); pp.operation = 'PINGPONG'; pp.inputs[1].default_value = 1.0
        L.new(mul.outputs[0], pp.inputs[0])
        ramp = nt.new("ShaderNodeValToRGB")
        ramp.color_ramp.interpolation = 'CONSTANT'
        ramp.color_ramp.elements[0].color = (0.95, 0.15, 0.35, 1)
        ramp.color_ramp.elements[1].position = 0.33
        ramp.color_ramp.elements[1].color = (1.0, 0.85, 0.1, 1)
        e = ramp.color_ramp.elements.new(0.66); e.color = (1, 1, 1, 1)
        L.new(pp.outputs[0], ramp.inputs["Fac"])
        L.new(ramp.outputs["Color"], C.bsdf(m).inputs["Base Color"])
    C.assign(canopy, m)
    canopy.parent = root
    root.rotation_euler = (tilt[0], tilt[1], 0)
    return root


def beach_ball(name, loc, r=0.18, coll=None):
    coll = coll or C.collection("Beach")
    b = C.uv_sphere(name, r, loc=loc, seg=48, rings=24, coll=coll)
    m = bpy.data.materials.get("BeachBall")
    if not m:
        m = C.principled("BeachBall", (1, 1, 1), rough=0.25, coat=0.8)
        nt, L = m.node_tree.nodes, m.node_tree.links
        tc = nt.new("ShaderNodeTexCoord")
        sep = nt.new("ShaderNodeSeparateXYZ")
        L.new(tc.outputs["Object"], sep.inputs[0])
        at = nt.new("ShaderNodeMath"); at.operation = 'ARCTAN2'
        L.new(sep.outputs["Y"], at.inputs[0]); L.new(sep.outputs["X"], at.inputs[1])
        mr = nt.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = -math.pi
        mr.inputs["From Max"].default_value = math.pi
        L.new(at.outputs[0], mr.inputs["Value"])
        ramp = nt.new("ShaderNodeValToRGB")
        ramp.color_ramp.interpolation = 'CONSTANT'
        cols = [(0.95, 0.1, 0.1), (1, 1, 1), (0.1, 0.35, 0.95), (1.0, 0.85, 0.05), (1, 1, 1), (0.1, 0.7, 0.2)]
        ramp.color_ramp.elements[0].color = (*cols[0], 1)
        ramp.color_ramp.elements[1].position = 1 / 6
        ramp.color_ramp.elements[1].color = (*cols[1], 1)
        for i in range(2, 6):
            e = ramp.color_ramp.elements.new(i / 6)
            e.color = (*cols[i], 1)
        L.new(mr.outputs[0], ramp.inputs["Fac"])
        L.new(ramp.outputs["Color"], C.bsdf(m).inputs["Base Color"])
    C.assign(b, m)
    return b


def ocean(name, size=600, coll=None, loc=(0, 0, 0)):
    coll = coll or C.collection("Beach")
    o = C.cube(name, (size, size, 0.02), loc=loc, coll=coll)
    m = bpy.data.materials.get("Ocean")
    if not m:
        m = C.principled("Ocean", (0.0, 0.40, 0.50), rough=0.22, transmission=0.0, coat=0.0, spec=0.08)
        nt, L = m.node_tree.nodes, m.node_tree.links
        b = C.bsdf(m)
        tc = nt.new("ShaderNodeTexCoord")
        wv = nt.new("ShaderNodeTexWave")
        wv.inputs["Scale"].default_value = 0.6
        wv.inputs["Distortion"].default_value = 6
        wv.inputs["Detail"].default_value = 6
        L.new(tc.outputs["Object"], wv.inputs["Vector"])
        nz = nt.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = 2.5
        nz.inputs["Detail"].default_value = 8
        L.new(tc.outputs["Object"], nz.inputs["Vector"])
        add = nt.new("ShaderNodeMath"); add.operation = 'ADD'
        L.new(wv.outputs["Fac"], add.inputs[0]); L.new(nz.outputs["Fac"], add.inputs[1])
        bn = nt.new("ShaderNodeBump")
        bn.inputs["Strength"].default_value = 0.25
        bn.inputs["Distance"].default_value = 0.05
        L.new(add.outputs[0], bn.inputs["Height"])
        L.new(bn.outputs["Normal"], b.inputs["Normal"])
        # turquoise near shore -> deep blue far away
        sep = nt.new("ShaderNodeSeparateXYZ")
        L.new(tc.outputs["Object"], sep.inputs[0])
        mr = nt.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = -400
        mr.inputs["From Max"].default_value = -330
        L.new(sep.outputs["Y"], mr.inputs["Value"])
        ramp = nt.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = (0.0, 0.70, 0.62, 1)
        ramp.color_ramp.elements[1].color = (0.0, 0.12, 0.50, 1)
        L.new(mr.outputs[0], ramp.inputs["Fac"])
        L.new(ramp.outputs["Color"], b.inputs["Base Color"])
    C.assign(o, m)
    return o


# =====================================================================
# Futuristic city
# =====================================================================
def window_grid_mat(name, base, glow, density=(0.3, 0.45), strength=2.5, metal=0.4):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = C.principled(name, base, rough=0.2, metal=metal, coat=0.6)
    nt, L = m.node_tree.nodes, m.node_tree.links
    b = C.bsdf(m)
    tc = nt.new("ShaderNodeTexCoord")
    mp = nt.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (density[0], density[0], density[1])  # windows per metre
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    br = nt.new("ShaderNodeTexBrick")
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.035
    br.offset = 0.0
    br.inputs["Color1"].default_value = (*glow, 1)
    br.inputs["Color2"].default_value = (*[c * 0.3 for c in glow], 1)
    br.inputs["Mortar"].default_value = (*base, 1)
    L.new(mp.outputs[0], br.inputs["Vector"])
    nz = nt.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 2.5
    L.new(mp.outputs[0], nz.inputs["Vector"])
    mul = nt.new("ShaderNodeMix"); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'
    mul.inputs["Factor"].default_value = 1.0
    L.new(br.outputs["Color"], mul.inputs["A"])
    L.new(nz.outputs["Color"], mul.inputs["B"])
    L.new(br.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = strength
    inv = nt.new("ShaderNodeMath"); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    L.new(br.outputs["Fac"], inv.inputs[1])
    mix = nt.new("ShaderNodeMix"); mix.data_type = 'RGBA'
    L.new(inv.outputs[0], mix.inputs["Factor"])
    mix.inputs["A"].default_value = (0.05, 0.08, 0.15, 1)
    mix.inputs["B"].default_value = (*base, 1)
    L.new(mix.outputs["Result"], b.inputs["Base Color"])
    return m


CITY_PALETTE = [((0.25, 0.35, 0.85), (0.4, 0.8, 1.0)), ((0.55, 0.25, 0.80), (0.9, 0.5, 1.0)),
                ((0.85, 0.85, 0.95), (0.5, 0.9, 1.0)), ((0.15, 0.45, 0.70), (0.3, 1.0, 0.9)),
                ((0.80, 0.40, 0.75), (1.0, 0.6, 0.9))]


def city_tower(name, loc, h, r, seed=0, coll=None, style=None):
    rnd = np.random.default_rng(seed)
    coll = coll or C.collection("City")
    root = P.empty(name, loc, rnd.uniform(0, 6.28), coll)
    base, glow = CITY_PALETTE[seed % len(CITY_PALETTE)]
    m = window_grid_mat(f"Tower{seed % len(CITY_PALETTE)}", base, glow, strength=3.0)
    trim = C.principled("CityTrim", (0.92, 0.93, 0.98), rough=0.25, metal=0.6, coat=0.5)
    accent = C.principled(f"CityGlow{seed % 3}", glow, emission=glow, emit_strength=6.0)
    style = style or ["spire", "dome", "tiered", "needle"][seed % 4]
    if style == "tiered":
        z = 0
        rr = r
        for k in range(3):
            hh = h * [0.5, 0.3, 0.2][k]
            seg = C.cylinder(name + "_t", rr, hh, loc=(0, 0, z + hh / 2), seg=24, r2=rr * 0.92, coll=coll)
            C.assign(seg, m)
            seg.parent = root
            band = C.torus(name + "_b", rr * 1.02, rr * 0.06, loc=(0, 0, z + hh), coll=coll)
            C.assign(band, accent)
            band.parent = root
            z += hh
            rr *= 0.7
        top = z
    else:
        prof = [(0, 0), (r, 0), (r * 0.95, h * 0.3), (r * 0.8, h * 0.7), (r * 0.7, h * 0.9), (r * 0.5, h), (0, h)]
        body = P.lathe(name + "_body", prof, seg=32, coll=coll)
        C.assign(body, m)
        body.parent = root
        top = h
        for k in range(4):
            z = h * (0.2 + 0.2 * k)
            band = C.torus(name + "_b", P.wall_radius(prof, z) * 1.01, r * 0.04, loc=(0, 0, z), coll=coll)
            C.assign(band, accent if k % 2 else trim)
            band.parent = root
    if style in ("dome", "tiered"):
        d = C.uv_sphere(name + "_dome", r * 0.75, loc=(0, 0, top), coll=coll)
        d.scale = (1, 1, 0.6)
        C.assign(d, C.principled("DomeGlass", glow, rough=0.05, coat=1.0, metal=0.3, emission=glow, emit_strength=0.5))
        d.parent = root
    sp = C.cylinder(name + "_spire", r * 0.12, h * 0.25, loc=(0, 0, top + h * 0.125), seg=8, r2=0.02, coll=coll)
    C.assign(sp, trim)
    sp.parent = root
    orb = C.uv_sphere(name + "_orb", r * 0.12, loc=(0, 0, top + h * 0.25), seg=12, rings=8, coll=coll)
    C.assign(orb, accent)
    orb.parent = root
    if style == "needle":
        ring = C.torus(name + "_halo", r * 1.8, r * 0.08, loc=(0, 0, h * 0.75), coll=coll)
        C.assign(ring, accent)
        ring.parent = root
        disc = C.cylinder(name + "_disc", r * 1.7, r * 0.2, loc=(0, 0, h * 0.75), seg=32, coll=coll)
        C.assign(disc, trim)
        disc.parent = root
    return root


def flying_car(name, loc, rot_z=0.0, color=(0.9, 0.3, 0.6), coll=None):
    coll = coll or C.collection("City")
    root = P.empty(name, loc, rot_z, coll)
    body = C.uv_sphere(name + "_body", 1.0, seg=32, rings=16, coll=coll)
    body.scale = (1.4, 0.7, 0.35)
    C.assign(body, C.principled(f"Car{color}", color, rough=0.15, metal=0.5, coat=1.0))
    body.parent = root
    cab = C.uv_sphere(name + "_cab", 0.55, loc=(0.1, 0, 0.25), seg=24, rings=12, coll=coll)
    cab.scale = (1.2, 1, 0.7)
    C.assign(cab, C.principled("CarGlass", (0.2, 0.6, 0.9), rough=0.05, coat=1.0, metal=0.4))
    cab.parent = root
    glow = C.torus(name + "_glow", 1.0, 0.06, loc=(0, 0, -0.2), coll=coll)
    glow.scale = (1.3, 0.7, 1)
    C.assign(glow, C.principled("CarGlow", (0.3, 0.9, 1.0), emission=(0.3, 0.9, 1.0), emit_strength=8))
    glow.parent = root
    return root
