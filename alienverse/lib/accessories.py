"""Character accessories and hand props (hat, goggles, sunglasses, backpack,
tool belt, wrench, flask). Head items are built in head-local space and
parented to the character's head root so they follow every pose."""
import math
import bpy
import numpy as np
from mathutils import Matrix, Vector

from . import common as C
from . import props as P


def head_root_of(root):
    for ch in root.children:
        if ch.name.endswith("_Head"):
            return ch
    return None


def _parent_local(obj, parent):
    obj.parent = parent
    obj.matrix_parent_inverse = Matrix.Identity(4)


def straw_hat(root, tilt=-0.18):
    hr = head_root_of(root)
    coll = root.users_collection[0]
    straw = P.mat("Straw", (0.75, 0.55, 0.22), (0.90, 0.72, 0.35), rough=0.8, scale=80, bump=0.5,
                  bump_dist=0.002, detail=2)
    hat = P.lathe("Hat", [(0, 0.40), (0.10, 0.395), (0.13, 0.37), (0.135, 0.31), (0.16, 0.285), (0.27, 0.275),
                          (0.29, 0.268), (0.27, 0.262), (0.16, 0.272), (0.12, 0.30), (0.0, 0.31)], seg=64, coll=coll)
    C.add_subsurf(hat, 1, 2)
    C.assign(hat, straw)
    band = C.torus("HatBand", 0.134, 0.012, loc=(0, 0, 0.30), coll=coll)
    band.scale = (1, 1, 1.4)
    C.assign(band, P.mat("HatBand", (0.05, 0.35, 0.80), rough=0.6, sheen=0.4))
    flower = C.ico_sphere("HatFlower", 0.025, loc=(0.12, -0.06, 0.31), subdiv=2, coll=coll)
    C.assign(flower, P.mat("BoxFlower(0.95, 0.12, 0.35)", (0.95, 0.12, 0.35), rough=0.4))
    for o in (hat, band, flower):
        _parent_local(o, hr)
        o.rotation_euler = (tilt, 0.08, 0)
    return hat


def goggles(root, tint=(0.25, 0.85, 1.0), sunglasses=False):
    """Goggles pushed up onto the hair (lab) or sunglasses on the head (beach)."""
    hr = head_root_of(root)
    coll = root.users_collection[0]
    rim_m = P.mat("GoggleRim" if not sunglasses else "SunRim", (0.15, 0.15, 0.18) if not sunglasses else (0.95, 0.30, 0.55),
                  rough=0.35, coat=0.5)
    lens_m = C.principled("GoggleLens" if not sunglasses else "SunLens", tint, rough=0.05, coat=1.0,
                          transmission=0.0 if sunglasses else 0.6, metal=0.3 if sunglasses else 0.0)
    objs = []
    for s in (1, -1):
        c = (0.052 * s, -0.115, 0.245)
        rim = C.torus("GoggleRimL", 0.036, 0.009, loc=c, coll=coll)
        lens = C.cylinder("GoggleLens", 0.034, 0.008, loc=c, seg=32, coll=coll)
        for o in (rim, lens):
            o.rotation_euler = (math.radians(55), 0, 0)
        C.assign(rim, rim_m)
        C.assign(lens, lens_m)
        objs += [rim, lens]
    bridge = C.cylinder("GoggleBridge", 0.006, 0.03, loc=(0, -0.13, 0.25), seg=8, coll=coll)
    bridge.rotation_euler = (0, math.pi / 2, 0)
    C.assign(bridge, rim_m)
    objs.append(bridge)
    if not sunglasses:
        strap = C.torus("GoggleStrap", 1.0, 0.012, loc=(0, 0.0, 0.215), coll=coll)
        strap.scale = (0.147, 0.142, 1)
        strap.rotation_euler = (math.radians(-28), 0, 0)
        C.assign(strap, P.mat("Strap", (0.08, 0.08, 0.1), rough=0.7))
        objs.append(strap)
    for o in objs:
        _parent_local(o, hr)
    return objs


def backpack(root, sk, color=(0.45, 0.15, 0.80)):
    coll = root.users_collection[0]
    Ch = sk.F("chest")
    pack_m = P.mat(f"Pack{color}", color, [c * 0.8 for c in color], rough=0.6, scale=40, bump=0.15, sheen=0.4)
    c = sk.wp("chest", (0, 0.125, -0.03))
    body = C.cube("Backpack", (0.21, 0.10, 0.25), bevel=0.04, seg=4, coll=coll)
    C.add_subsurf(body, 1, 2)
    pocket = C.cube("BackpackPocket", (0.15, 0.05, 0.11), loc=(0, 0.06, -0.05), bevel=0.02, coll=coll)
    C.add_subsurf(pocket, 1, 2)
    for o in (body, pocket):
        C.assign(o, pack_m)
    from .character import obj_from_matrix
    M = Matrix(np.eye(4).tolist())
    obj_from_matrix(body, Ch, c)
    pocket.parent = body
    strap_m = P.mat("PackStrap", (0.15, 0.08, 0.30), rough=0.6)
    objs = [body]
    for s in (1, -1):
        pts = [sk.wp("chest", (0.06 * s, 0.09, 0.08), 1), sk.wp("chest", (0.075 * s, 0.0, 0.112), 1),
               sk.wp("chest", (0.085 * s, -0.07, 0.07), 1), sk.wp("chest", (0.09 * s, -0.075, -0.02), 1),
               sk.wp("chest", (0.08 * s, -0.02, -0.10), 1), sk.wp("chest", (0.065 * s, 0.08, -0.13), 1)]
        st = C.curve_tube("PackStrap", [tuple(p) for p in pts], bevel=0.008, coll=coll)
        st.data.bevel_resolution = 2
        C.assign(st, strap_m)
        objs.append(st)
    for o in objs:
        o.parent = root
        o.matrix_parent_inverse = Matrix.Identity(4)
    return body


def tool_belt(root, sk):
    coll = root.users_collection[0]
    S = sk.F("spine")
    leather = P.mat("Leather", (0.35, 0.18, 0.07), (0.45, 0.25, 0.10), rough=0.55, scale=30, bump=0.3, coat=0.2)
    from .character import obj_from_matrix
    objs = []
    belt = C.torus("ToolBelt", 1.0, 0.012, coll=coll)
    belt.scale = (0.112, 0.085, 1.6)
    obj_from_matrix(belt, S, sk.wp("spine", (0, -0.002, -0.03)))
    belt.scale = (0.112, 0.086, 1.6)
    C.assign(belt, leather)
    objs.append(belt)
    for s in (1, -1):
        p = sk.wp("pelvis", (0.10 * s, -0.04, 0.02), 1)
        pouch = C.cube("Pouch", (0.07, 0.04, 0.08), bevel=0.012, coll=coll)
        obj_from_matrix(pouch, S, p)
        C.assign(pouch, leather)
        objs.append(pouch)
        # screwdriver / tool handles poking out
        h = C.cylinder("ToolHandle", 0.008, 0.07, seg=8, coll=coll)
        obj_from_matrix(h, S, p + S[:, 2] * 0.06)
        C.assign(h, P.mat("ToolRed", (0.8, 0.05, 0.05), rough=0.3, coat=0.5))
        objs.append(h)
    buckle = C.cube("Buckle", (0.03, 0.01, 0.025), bevel=0.003, coll=coll)
    obj_from_matrix(buckle, S, sk.wp("spine", (0, -0.088, -0.03)))
    C.assign(buckle, C.principled("Brass", (0.8, 0.6, 0.3), rough=0.3, metal=1.0))
    objs.append(buckle)
    for o in objs:
        o.parent = root
        o.matrix_parent_inverse = Matrix.Identity(4)
    return objs


def wrench(coll, size=0.28):
    steel = C.principled("Steel", (0.75, 0.76, 0.78), rough=0.25, metal=1.0)
    handle = C.cube("WrenchHandle", (0.022, 0.009, size * 0.75), bevel=0.004, coll=coll)
    head_t = C.torus("WrenchHead", 0.026, 0.011, loc=(0, 0, size * 0.42), maj=24, mino=8, coll=coll)
    head_t.rotation_euler = (math.pi / 2, 0, 0)
    jaw = C.cube("WrenchJaw", (0.02, 0.02, 0.03), loc=(0, 0, size * 0.42 + 0.026), coll=coll)
    tail = C.torus("WrenchTail", 0.018, 0.009, loc=(0, 0, -size * 0.40), maj=24, mino=8, coll=coll)
    tail.rotation_euler = (math.pi / 2, 0, 0)
    for o in (handle, head_t, tail):
        C.assign(o, steel)
    C.assign(jaw, C.principled("WorldBG", (0.02, 0.02, 0.02)))
    for o in (head_t, tail, jaw):
        C.apply_transform(o, loc=True)
    w = C.join([handle, head_t, tail], "Wrench")
    jaw.parent = w
    return w


def flask(coll, liquid=(0.5, 0.2, 1.0), r=0.045, glow=2.0):
    glass = C.principled("FlaskGlass", (0.95, 0.98, 1.0), rough=0.02, transmission=1.0, ior=1.45)
    body = P.lathe("Flask", [(0.0, 0.0), (r, 0.0), (r * 1.15, r * 0.6), (r, r * 1.4), (r * 0.35, r * 2.2),
                             (r * 0.3, r * 3.2), (r * 0.36, r * 3.3), (r * 0.36, r * 3.35)], seg=40, coll=coll)
    sol = body.modifiers.new("Sol", 'SOLIDIFY'); sol.thickness = 0.002
    C.assign(body, glass)
    liq = P.lathe("FlaskLiquid", [(0.0, 0.003), (r * 0.94, 0.003), (r * 1.08, r * 0.6), (r * 0.93, r * 1.3),
                                  (0.0, r * 1.3)], seg=40, coll=coll)
    C.assign(liq, C.principled(f"Liquid{liquid}", liquid, rough=0.1, transmission=0.6, emission=liquid,
                               emit_strength=glow, sss=0.2))
    liq.parent = body
    return body


def veg_basket(coll, seed=1):
    from . import market as MK
    root = MK.basket("VegBasket", (0, 0, 0), r=0.13, h=0.10, fruit=None, coll=coll, seed=seed)
    rnd = np.random.default_rng(seed)
    kit = MK.fruit_kit()
    carrot_m = P.mat("Carrot", (0.95, 0.35, 0.02), rough=0.5)
    leaf_m = P.mat("FruitLeaf", (0.08, 0.40, 0.03), (0.15, 0.55, 0.05), rough=0.5, sss=0.1)
    for i in range(7):
        a = rnd.uniform(0, 6.28)
        d = rnd.uniform(0, 0.07)
        p = Vector((math.cos(a) * d, math.sin(a) * d, 0.10))
        c = C.cylinder("Carrot", 0.016, 0.13, seg=10, r2=0.003, coll=coll)
        c.location = p
        c.rotation_euler = (rnd.uniform(-0.5, 0.5) + math.pi, rnd.uniform(-0.5, 0.5), 0)
        C.assign(c, carrot_m)
        c.parent = root
        tops = C.cylinder("CarrotTop", 0.012, 0.07, seg=6, r2=0.02, coll=coll)
        tops.location = p + Vector((0, 0, 0.07))
        C.assign(tops, leaf_m)
        tops.parent = root
    for i, f in enumerate(("Tomato", "Pepper", "GreenApple", "Tomato")):
        a = 2 * math.pi * i / 4
        MK.instance(kit[f], coll, (math.cos(a) * 0.07, math.sin(a) * 0.07, 0.11), parent=root)
    return root
