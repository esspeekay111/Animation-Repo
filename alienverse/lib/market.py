"""Market props: stalls with striped awnings, crates of fruit, bunting, pavilion."""
import math
import bpy
import bmesh
import numpy as np
from mathutils import Vector

from . import common as C
from . import props as P


# =====================================================================
# Fruit kit
# =====================================================================
def _fruit_mat(name, c1, c2, rough=0.35, scale=6, bump=0.05, coat=0.4, sss=0.1):
    m = P.mat(name, c1, c2, rough=rough, scale=scale, bump=bump, bump_dist=0.004, coat=coat, sss=sss,
              detail=3)
    return m


def fruit_kit():
    c = bpy.data.collections.get("FruitKit")
    if c:
        return {o.name: o for o in c.objects}
    c = C.collection("FruitKit")
    kit = {}
    stem_m = P.mat("FruitStem", (0.25, 0.15, 0.05), rough=0.7)
    leaf_m = P.mat("FruitLeaf", (0.08, 0.40, 0.03), (0.15, 0.55, 0.05), rough=0.5, sss=0.1)

    def apple(name, c1, c2, r=0.04):
        a = C.uv_sphere(name, r, seg=32, rings=16, coll=c)
        for v in a.data.vertices:
            z = v.co.z / r
            # top/bottom dimples and slight taper
            v.co.z *= 0.88
            if abs(z) > 0.75:
                v.co.z -= np.sign(z) * r * 0.18 * (abs(z) - 0.75) / 0.25
            v.co.x *= 1 - 0.08 * max(0, -z)
            v.co.y *= 1 - 0.08 * max(0, -z)
        C.assign(a, _fruit_mat(name + "Mat", c1, c2, rough=0.3, scale=14, coat=0.6))
        st = C.cylinder(name + "_st", r * 0.06, r * 0.45, loc=(0, 0, r * 0.95), seg=6, coll=c)
        st.rotation_euler = (0.25, 0, 0)
        C.assign(st, stem_m)
        lf = C.uv_sphere(name + "_lf", 1, seg=10, rings=6, coll=c)
        lf.scale = (r * 0.5, r * 0.22, r * 0.04)
        lf.location = (r * 0.3, 0, r * 1.05)
        lf.rotation_euler = (0, -0.4, 0.3)
        C.assign(lf, leaf_m)
        for o in (a, st, lf):
            C.apply_transform(o, loc=True)
        return C.join([a, st, lf], name)

    kit["Apple"] = apple("Apple", (0.55, 0.01, 0.01), (0.80, 0.08, 0.02))
    kit["GreenApple"] = apple("GreenApple", (0.25, 0.55, 0.03), (0.55, 0.75, 0.08))
    o = C.uv_sphere("Orange", 0.042, seg=32, rings=16, coll=c)
    C.assign(o, P.mat("OrangeMat", (0.85, 0.28, 0.01), (0.95, 0.40, 0.02), rough=0.45, scale=90, bump=0.35,
                      bump_dist=0.002))
    kit["Orange"] = o
    l = C.uv_sphere("Lemon", 0.034, seg=24, rings=16, coll=c)
    l.scale = (1, 1, 1.3)
    l.rotation_euler = (math.pi / 2, 0, 0)
    C.apply_transform(l)
    C.assign(l, P.mat("LemonMat", (0.85, 0.65, 0.01), (0.95, 0.80, 0.05), rough=0.4, scale=80, bump=0.3,
                      bump_dist=0.002))
    kit["Lemon"] = l
    t = C.uv_sphere("Tomato", 0.038, seg=32, rings=16, coll=c)
    t.scale = (1, 1, 0.8)
    C.apply_transform(t)
    C.assign(t, _fruit_mat("TomatoMat", (0.70, 0.02, 0.01), (0.85, 0.06, 0.02), rough=0.2, coat=0.8))
    cal = C.cylinder("Tomato_cal", 0.012, 0.006, loc=(0, 0, 0.03), seg=6, r2=0.003, coll=c)
    C.assign(cal, leaf_m)
    kit["Tomato"] = C.join([t, cal], "Tomato")
    pe = C.uv_sphere("Pepper", 0.04, seg=24, rings=12, coll=c)
    pe.scale = (1, 1, 1.25)
    C.apply_transform(pe)
    for v in pe.data.vertices:
        a = math.atan2(v.co.y, v.co.x)
        v.co.x *= 1 + 0.08 * math.cos(4 * a)
        v.co.y *= 1 + 0.08 * math.cos(4 * a)
    C.assign(pe, _fruit_mat("PepperMat", (0.85, 0.55, 0.01), (0.95, 0.70, 0.03), rough=0.15, coat=0.9))
    kit["Pepper"] = pe
    # alien fruit: glowing blue star-fruit and purple spiky orb
    s = C.uv_sphere("StarFruit", 0.045, seg=40, rings=20, coll=c)
    for v in s.data.vertices:
        a = math.atan2(v.co.y, v.co.x)
        f = 1 + 0.22 * max(0.0, math.cos(5 * a)) ** 3
        v.co.x *= f
        v.co.y *= f
    C.assign(s, C.principled("StarFruitMat", (0.15, 0.55, 1.0), rough=0.2, coat=0.6, sss=0.4,
                             sss_radius=(0.3, 0.6, 1.0), emission=(0.2, 0.6, 1.0), emit_strength=0.6))
    kit["StarFruit"] = s
    sp = C.ico_sphere("SpikyOrb", 0.04, subdiv=2, coll=c)
    for v in sp.data.vertices:
        v.co *= 1.0 + 0.25 * (abs(hash((round(v.co.x, 4), round(v.co.y, 4)))) % 3 == 0)
    C.add_subsurf(sp, 1, 2)
    C.assign(sp, C.principled("SpikyMat", (0.45, 0.05, 0.65), rough=0.3, coat=0.5, sss=0.2))
    kit["SpikyOrb"] = sp
    m = C.uv_sphere("Melon", 0.11, seg=32, rings=16, coll=c)
    m.scale = (1, 1, 0.9)
    C.apply_transform(m)
    C.assign(m, P.stripes_mat("MelonMat", (0.05, 0.25, 0.02), (0.20, 0.50, 0.05), freq=30, axis='X', rough=0.4,
                              sheen=0.0))
    kit["Melon"] = m
    for o in kit.values():
        o.location = (0, 0, 0)
    lc = bpy.context.view_layer.layer_collection.children.get("FruitKit")
    if lc:
        lc.exclude = True
    return kit


def instance(src, coll, loc, rot=(0, 0, 0), scale=1.0, parent=None):
    o = bpy.data.objects.new(src.name + "_i", src.data)
    coll.objects.link(o)
    o.location = loc
    o.rotation_euler = rot
    o.scale = (scale,) * 3
    if parent:
        o.parent = parent
    return o


# =====================================================================
# Crates, baskets
# =====================================================================
def crate(name, loc, rot_z=0.0, size=(0.5, 0.35, 0.22), fruit="Apple", coll=None, seed=0, heap=True, tilt=0.0):
    rnd = np.random.default_rng(seed)
    coll = coll or C.collection("Market")
    root = P.empty(name, loc, rot_z, coll)
    root.rotation_euler = (tilt, 0, rot_z)
    wm = P.wood_mat("CrateWood", (0.62, 0.42, 0.22), (0.40, 0.25, 0.12), scale=(1, 1, 10))
    sx, sy, sz = size
    t = 0.016
    # side slats
    for side in (-1, 1):
        for k in range(2):
            z = sz * (0.25 + 0.5 * k)
            sl = C.cube(name + "_s", (sx, t, sz * 0.4), loc=(0, side * (sy / 2 - t / 2), z), bevel=0.003, coll=coll)
            C.assign(sl, wm)
            sl.parent = root
            sl2 = C.cube(name + "_e", (t, sy, sz * 0.4), loc=(side * (sx / 2 - t / 2), 0, z), bevel=0.003, coll=coll)
            C.assign(sl2, wm)
            sl2.parent = root
    for xx in (-1, 1):
        for yy in (-1, 1):
            post = C.cube(name + "_p", (0.03, 0.03, sz), loc=(xx * (sx / 2 - 0.02), yy * (sy / 2 - 0.02), sz / 2),
                          bevel=0.004, coll=coll)
            C.assign(post, wm)
            post.parent = root
    bottom = C.cube(name + "_b", (sx, sy, t), loc=(0, 0, t / 2), coll=coll)
    C.assign(bottom, wm)
    bottom.parent = root
    if fruit:
        kit = fruit_kit()
        src = kit[fruit]
        r = max(src.dimensions) / 2 * 1.02
        nx, ny = max(1, int((sx - 0.04) / (2 * r))), max(1, int((sy - 0.04) / (2 * r)))
        layers = max(1, int((sz - 0.02) / (1.7 * r))) + (1 if heap else 0)
        for L in range(layers):
            for i in range(nx - (L >= layers - 1 and heap)):
                for j in range(ny - (L >= layers - 1 and heap)):
                    off = 0.5 * (L % 2)
                    x = (-sx / 2 + 0.02 + r + (i + off) * 2 * r)
                    y = (-sy / 2 + 0.02 + r + (j + off) * 2 * r)
                    if abs(x) > sx / 2 - r * 0.7 or abs(y) > sy / 2 - r * 0.7:
                        continue
                    z = t + r + L * r * 1.65
                    if heap and L == layers - 1:
                        # dome the top layer
                        z += 0.6 * r * (1 - (x / (sx / 2)) ** 2) * (1 - (y / (sy / 2)) ** 2)
                    instance(src, coll, (x + rnd.uniform(-0.004, 0.004), y + rnd.uniform(-0.004, 0.004), z),
                             rot=(rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4), rnd.uniform(0, 6.28)),
                             scale=rnd.uniform(0.92, 1.06), parent=root)
    return root


def basket(name, loc, r=0.2, h=0.14, fruit="Orange", coll=None, seed=0):
    rnd = np.random.default_rng(seed)
    coll = coll or C.collection("Market")
    root = P.empty(name, loc, 0, coll)
    b = P.lathe(name + "_b", [(0, 0.0), (r * 0.75, 0.0), (r * 0.95, h * 0.5), (r, h), (r * 0.94, h), (r * 0.9, h * 0.55),
                              (r * 0.7, 0.012), (0, 0.012)], seg=48, coll=coll)
    C.assign(b, wicker_mat())
    b.parent = root
    rim = C.torus(name + "_rim", r * 0.97, 0.012, loc=(0, 0, h), coll=coll)
    C.assign(rim, wicker_mat())
    rim.parent = root
    if fruit:
        src = fruit_kit()[fruit]
        rr = max(src.dimensions) / 2
        n = int((r / rr) ** 2 * 1.2)
        for i in range(n):
            a = rnd.uniform(0, 6.28)
            d = math.sqrt(rnd.uniform(0, 1)) * (r - rr * 1.1)
            z = h * 0.65 + rr * (1.2 - (d / r) ** 2 * 0.8) + rnd.uniform(0, rr * 0.4)
            instance(src, coll, (math.cos(a) * d, math.sin(a) * d, z),
                     rot=(rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5), rnd.uniform(0, 6.28)), parent=root)
    return root


def wicker_mat():
    m = bpy.data.materials.get("Wicker")
    if m:
        return m
    m = C.principled("Wicker", (0.55, 0.35, 0.14), rough=0.75)
    nt, L = m.node_tree.nodes, m.node_tree.links
    b = C.bsdf(m)
    tc = nt.new("ShaderNodeTexCoord")
    ck = nt.new("ShaderNodeTexChecker")
    ck.inputs["Scale"].default_value = 60
    ck.inputs["Color1"].default_value = (0.60, 0.40, 0.16, 1)
    ck.inputs["Color2"].default_value = (0.38, 0.22, 0.08, 1)
    L.new(tc.outputs["Object"], ck.inputs["Vector"])
    L.new(ck.outputs["Color"], b.inputs["Base Color"])
    bn = nt.new("ShaderNodeBump")
    bn.inputs["Strength"].default_value = 0.6
    bn.inputs["Distance"].default_value = 0.004
    L.new(ck.outputs["Fac"], bn.inputs["Height"])
    L.new(bn.outputs["Normal"], b.inputs["Normal"])
    return m


# =====================================================================
# Stall
# =====================================================================
def awning(name, width, depth, rise, coll, c1, c2, stripes=10, scallops=None):
    """Sloped striped canopy with a scalloped front valance (stall local space)."""
    nx, ny = 40, 12
    verts, faces = [], []
    for j in range(ny + 1):
        v = j / ny
        for i in range(nx + 1):
            u = i / nx
            x = (u - 0.5) * width
            y = (v - 0.5) * depth
            sag = 0.03 * math.sin(math.pi * v)
            z = rise * (v) - sag  # back (v=1) is higher
            verts.append((x, y, z))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            faces.append((a, a + 1, a + nx + 2, a + nx + 1))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    C.smooth(o)
    sol = o.modifiers.new("Solid", 'SOLIDIFY'); sol.thickness = 0.01
    m = P.stripes_mat(f"Awning_{c1}_{c2}", c1, c2, freq=stripes / width / 2, axis='X', rough=0.75, sheen=0.4)
    C.assign(o, m)
    # scalloped valance hanging from the front edge
    n = scallops or int(stripes)
    vv, ff = [], []
    seg = 8
    for k in range(n):
        for s in range(seg + 1):
            t = s / seg
            x = (-0.5 + (k + t) / n) * width
            drop = 0.07 + 0.08 * math.sin(math.pi * t)
            vv.append((x, -depth / 2, 0.0))
            vv.append((x, -depth / 2 - 0.005, -drop))
    for i in range(len(vv) // 2 - 1):
        a = 2 * i
        ff.append((a, a + 2, a + 3, a + 1))
    me2 = bpy.data.meshes.new(name + "_val")
    me2.from_pydata(vv, [], ff)
    val = bpy.data.objects.new(name + "_val", me2)
    coll.objects.link(val)
    s2 = val.modifiers.new("Solid", 'SOLIDIFY'); s2.thickness = 0.008
    C.assign(val, m)
    val.parent = o
    return o


def stall(name, loc, rot_z=0.0, width=2.0, depth=1.1, coll=None, awning_colors=((1.0, 0.75, 0.05), (1, 1, 1)),
          goods=("Tomato", "Orange", "Lemon", "GreenApple", "Apple", "Pepper"), seed=0, sign=None):
    rnd = np.random.default_rng(seed)
    coll = coll or C.collection("Market")
    root = P.empty(name, loc, rot_z, coll)
    wm = P.wood_mat("StallWood", (0.55, 0.32, 0.14), (0.32, 0.17, 0.07), scale=(1, 1, 8))
    H = 2.25
    for xx in (-1, 1):
        for yy, hh in ((-1, H - 0.25), (1, H)):
            p = C.cube(name + "_post", (0.08, 0.08, hh), loc=(xx * (width / 2 - 0.05), yy * (depth / 2 - 0.05), hh / 2),
                       bevel=0.01, coll=coll)
            C.assign(p, wm)
            p.parent = root
    # counter with sloped display tiers
    counter = C.cube(name + "_counter", (width - 0.05, depth * 0.55, 0.75), loc=(0, -depth * 0.18, 0.375),
                     bevel=0.015, coll=coll)
    C.assign(counter, P.wood_mat("CounterWood", (0.62, 0.40, 0.20), (0.38, 0.22, 0.10), scale=(1, 1, 6)))
    counter.parent = root
    # crates on the counter, tilted toward the customer
    n = 3
    cw = (width - 0.1) / n
    gi = 0
    for row, (yy, zz, tilt) in enumerate(((-depth * 0.32, 0.75, -0.25), (-depth * 0.02, 0.88, -0.25))):
        for i in range(n):
            x = -width / 2 + 0.05 + cw * (i + 0.5)
            cr = crate(f"{name}_cr{row}{i}", (x, yy, zz), 0, size=(cw * 0.95, 0.32, 0.16),
                       fruit=goods[gi % len(goods)], coll=coll, seed=seed * 10 + gi, tilt=tilt)
            cr.parent = root
            gi += 1
    # crates on the ground in front
    for i, x in enumerate((-width * 0.3, width * 0.25)):
        cr = crate(f"{name}_gc{i}", (x, -depth * 0.62, 0), rnd.uniform(-0.2, 0.2), size=(0.48, 0.34, 0.26),
                   fruit=goods[(gi + i) % len(goods)], coll=coll, seed=seed * 20 + i)
        cr.parent = root
    # back shelf with baskets
    shelf = C.cube(name + "_shelf", (width - 0.1, 0.3, 0.05), loc=(0, depth * 0.35, 1.25), coll=coll)
    C.assign(shelf, wm)
    shelf.parent = root
    for i, x in enumerate(np.linspace(-width * 0.33, width * 0.33, 3)):
        b = basket(f"{name}_bk{i}", (x, depth * 0.35, 1.275), r=0.15, h=0.1,
                   fruit=["StarFruit", "SpikyOrb", "Orange"][i % 3], coll=coll, seed=seed + i)
        b.parent = root
    # awning
    aw = awning(name + "_awning", width + 0.35, depth + 0.45, 0.3, coll, *awning_colors)
    aw.parent = root
    aw.location = (0, -0.1, H - 0.27)
    # hanging bananas-like bunch / lantern
    lamp = C.uv_sphere(name + "_lamp", 0.07, loc=(width * 0.35, -depth * 0.2, H - 0.45), coll=coll)
    C.assign(lamp, C.emission_mat("LampGlow", (1.0, 0.75, 0.35), 4.0))
    lamp.parent = root
    if sign:
        cu = bpy.data.curves.new(name + "_txt", 'FONT')
        cu.body = sign
        cu.align_x = 'CENTER'
        cu.size = 0.16
        cu.extrude = 0.006
        t = bpy.data.objects.new(name + "_sign", cu)
        coll.objects.link(t)
        t.rotation_euler = (math.pi / 2 + 0.25, 0, 0)
        t.location = (0, -depth / 2 - 0.32, H - 0.2)
        C.assign(t, C.principled("SignPaint2", (0.95, 0.95, 0.98), rough=0.5))
        t.parent = root
    return root


def bunting(name, points, coll=None, sag=0.35, colors=None, seed=0):
    rnd = np.random.default_rng(seed)
    coll = coll or C.collection("Market")
    colors = colors or [(0.95, 0.15, 0.3), (1.0, 0.75, 0.05), (0.2, 0.5, 1.0), (0.3, 0.8, 0.2), (0.7, 0.2, 0.9)]
    root = P.empty(name, coll=coll)
    for a, b in zip(points, points[1:]):
        a, b = Vector(a), Vector(b)
        n = 24
        pts = []
        for i in range(n + 1):
            t = i / n
            p = a + (b - a) * t
            p.z -= sag * 4 * t * (1 - t)
            pts.append(p)
        rope = C.curve_tube(name + "_rope", [tuple(p) for p in pts], bevel=0.006, coll=coll)
        C.assign(rope, C.principled("Rope", (0.8, 0.75, 0.6), rough=0.8))
        rope.parent = root
        L = (b - a).length
        k = int(L / 0.3)
        d = (b - a).normalized()
        for i in range(1, k):
            t = i / k
            p = a + (b - a) * t
            p.z -= sag * 4 * t * (1 - t)
            verts = [tuple(p - d * 0.1), tuple(p + d * 0.1), tuple(p + Vector((0, 0, -0.22)))]
            me = bpy.data.meshes.new("Flag")
            me.from_pydata(verts, [], [(0, 1, 2)])
            f = bpy.data.objects.new("Flag", me)
            coll.objects.link(f)
            col = colors[i % len(colors)]
            C.assign(f, P.mat(f"Flag{col}", col, rough=0.7, sheen=0.3))
            sol = f.modifiers.new("S", 'SOLIDIFY'); sol.thickness = 0.004
            f.parent = root
    return root


def pavilion(name, loc, r=2.4, coll=None, c1=(0.9, 0.1, 0.25), c2=(1, 1, 1), seed=0):
    """Round carousel-like pavilion with a striped conical roof."""
    coll = coll or C.collection("Market")
    root = P.empty(name, loc, 0, coll)
    H = 2.6
    base = C.cylinder(name + "_base", r, 0.25, loc=(0, 0, 0.125), seg=48, coll=coll)
    C.assign(base, P.mat("PavBase", (0.85, 0.75, 0.6), (0.95, 0.85, 0.7), rough=0.6, scale=3))
    base.parent = root
    gold = C.principled("Gold", (0.9, 0.65, 0.2), rough=0.25, metal=1.0)
    for i in range(10):
        a = 2 * math.pi * i / 10
        p = C.cylinder(name + "_col", 0.06, H, loc=(math.cos(a) * r * 0.9, math.sin(a) * r * 0.9, H / 2 + 0.25),
                       seg=12, coll=coll)
        C.assign(p, gold)
        p.parent = root
    roof = P.lathe(name + "_roof", [(0, H + 2.1), (r * 0.3, H + 1.5), (r * 0.8, H + 0.75), (r * 1.15, H + 0.3),
                                    (r * 1.15, H + 0.18), (0, H + 0.18)], seg=64, coll=coll)
    m = bpy.data.materials.get("PavRoof")
    if not m:
        m = C.principled("PavRoof", c1, rough=0.6, sheen=0.3)
        nt, L = m.node_tree.nodes, m.node_tree.links
        b = C.bsdf(m)
        tc = nt.new("ShaderNodeTexCoord")
        sep = nt.new("ShaderNodeSeparateXYZ")
        L.new(tc.outputs["Object"], sep.inputs[0])
        at = nt.new("ShaderNodeMath"); at.operation = 'ARCTAN2'
        L.new(sep.outputs["Y"], at.inputs[0]); L.new(sep.outputs["X"], at.inputs[1])
        mul = nt.new("ShaderNodeMath"); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 16 / math.pi
        L.new(at.outputs[0], mul.inputs[0])
        pp = nt.new("ShaderNodeMath"); pp.operation = 'PINGPONG'; pp.inputs[1].default_value = 1.0
        L.new(mul.outputs[0], pp.inputs[0])
        gt = nt.new("ShaderNodeMath"); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.5
        L.new(pp.outputs[0], gt.inputs[0])
        mix = nt.new("ShaderNodeMix"); mix.data_type = 'RGBA'
        L.new(gt.outputs[0], mix.inputs["Factor"])
        mix.inputs["A"].default_value = (*c1, 1)
        mix.inputs["B"].default_value = (*c2, 1)
        L.new(mix.outputs["Result"], b.inputs["Base Color"])
    C.assign(roof, m)
    roof.parent = root
    flag = C.cylinder(name + "_pole", 0.03, 0.8, loc=(0, 0, H + 2.4), seg=8, coll=coll)
    C.assign(flag, gold)
    flag.parent = root
    orb = C.uv_sphere(name + "_orb", 0.12, loc=(0, 0, H + 2.85), coll=coll)
    C.assign(orb, C.principled("TechGlow", (0.2, 0.9, 1.0), emission=(0.2, 0.9, 1.0), emit_strength=3.0))
    orb.parent = root
    # string lights around the rim
    for i in range(32):
        a = 2 * math.pi * i / 32
        b = C.uv_sphere(name + "_bulb", 0.035, loc=(math.cos(a) * r * 1.13, math.sin(a) * r * 1.13, H + 0.12),
                        seg=8, rings=6, coll=coll)
        C.assign(b, C.emission_mat("BulbWarm", (1.0, 0.8, 0.45), 6.0))
        b.parent = root
    return root
