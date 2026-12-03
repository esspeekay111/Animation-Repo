"""Environment props for the Alien Village (mushroom houses, trees, grass,
fences, stone paths, signs, clouds...). Units are metres, Z up."""
import math
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler

from . import common as C

R = C.rng


# =====================================================================
# Geometry helpers
# =====================================================================
def lathe(name, profile, seg=64, coll=None, noise=0.0, seed=0):
    """Revolve [(r, z), ...] around Z. r == 0 collapses to a pole."""
    rnd = np.random.default_rng(seed)
    bm = bmesh.new()
    rings = []
    ph = rnd.uniform(0, 6.28, 4)
    for (r, z) in profile:
        if r <= 1e-5:
            rings.append([bm.verts.new((0, 0, z))])
            continue
        ring = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            rr = r
            if noise:
                rr *= 1 + noise * (math.sin(3 * a + ph[0]) * 0.6 + math.sin(5 * a + ph[1]) * 0.4)
            ring.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), z)))
        rings.append(ring)
    for k in range(len(rings) - 1):
        A, B = rings[k], rings[k + 1]
        if len(A) == 1 and len(B) == 1:
            continue
        if len(A) == 1:
            for i in range(seg):
                bm.faces.new((A[0], B[i], B[(i + 1) % seg]))
        elif len(B) == 1:
            for i in range(seg):
                bm.faces.new((A[i], A[(i + 1) % seg], B[0])[::-1] if False else (A[(i + 1) % seg], A[i], B[0]))
        else:
            for i in range(seg):
                bm.faces.new((A[i], A[(i + 1) % seg], B[(i + 1) % seg], B[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = C.mesh_from_bmesh(name, bm, coll)
    C.smooth(obj)
    return obj


def outline_arch(w, h, n=16):
    """Arched (round-top) outline in XZ, base at z=0, centred on x=0."""
    r = w / 2
    pts = [(-r, 0), (r, 0)]
    for i in range(n + 1):
        a = math.pi * i / n
        pts.append((r * math.cos(a), h - r + r * math.sin(a)))
    pts.append((-r, 0))
    return pts[:-1]


def extrude_outline(name, pts, depth, coll=None, bevel=0.0):
    bm = bmesh.new()
    vs = [bm.verts.new((x, 0, z)) for x, z in pts]
    f = bm.faces.new(vs)
    res = bmesh.ops.extrude_face_region(bm, geom=[f])
    ext = [e for e in res['geom'] if isinstance(e, bmesh.types.BMVert)]
    for v in ext:
        v.co.y -= depth
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = C.mesh_from_bmesh(name, bm, coll)
    if bevel:
        b = obj.modifiers.new("Bev", 'BEVEL')
        b.width = bevel
        b.segments = 3
        b.limit_method = 'ANGLE'
    return obj


def outline_tube(name, pts, radius, coll=None, closed=False):
    p3 = [(x, 0, z) for x, z in pts]
    cu = C.curve_tube(name, p3, bevel=radius, coll=coll, cyclic=closed)
    for bp in cu.data.splines[0].bezier_points:
        bp.handle_left_type = 'VECTOR'
        bp.handle_right_type = 'VECTOR'
    return cu


def place(obj, loc, rot_z=0.0, parent=None, rot=None):
    obj.location = loc
    if rot is not None:
        obj.rotation_euler = rot
    else:
        obj.rotation_euler = (0, 0, rot_z)
    if parent is not None:
        obj.parent = parent
    return obj


def empty(name, loc=(0, 0, 0), rot_z=0.0, coll=None, scale=1.0):
    e = bpy.data.objects.new(name, None)
    (coll or bpy.context.scene.collection).objects.link(e)
    e.location = loc
    e.rotation_euler = (0, 0, rot_z)
    e.scale = (scale,) * 3
    return e


def displace(obj, strength=0.1, size=0.5, kind='CLOUDS', seed=0, subdiv=0, mid=0.5):
    if subdiv:
        C.add_subsurf(obj, subdiv, subdiv)
    tex = bpy.data.textures.new(f"{obj.name}_tex", type=kind)
    if kind in ('CLOUDS',):
        tex.noise_scale = size
        tex.noise_depth = 2
    elif kind == 'VORONOI':
        tex.noise_scale = size
    m = obj.modifiers.new("Displace", 'DISPLACE')
    m.texture = tex
    m.strength = strength
    m.mid_level = mid
    m.texture_coords = 'OBJECT' if False else 'LOCAL'
    return m


# =====================================================================
# Materials
# =====================================================================
def _ramp_noise(mat, colors, scale, coord="Object", detail=4, bump=0.0, bump_dist=0.02,
                voronoi_spots=None, distortion=0.0):
    nt, L = mat.node_tree.nodes, mat.node_tree.links
    b = C.bsdf(mat)
    tc = nt.new("ShaderNodeTexCoord")
    nz = nt.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = detail
    nz.inputs["Distortion"].default_value = distortion
    L.new(tc.outputs[coord], nz.inputs["Vector"])
    ramp = nt.new("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    els[0].position = 0.3
    els[0].color = (*colors[0], 1)
    els[1].position = 0.7
    els[1].color = (*colors[1], 1)
    L.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    out = ramp.outputs["Color"]
    if voronoi_spots:
        vs, spot_col, size = voronoi_spots
        vo = nt.new("ShaderNodeTexVoronoi")
        vo.feature = 'F1'
        vo.inputs["Scale"].default_value = vs
        vo.inputs["Randomness"].default_value = 0.9
        L.new(tc.outputs[coord], vo.inputs["Vector"])
        mr = nt.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = size * 0.8
        mr.inputs["From Max"].default_value = size
        mr.inputs["To Min"].default_value = 1.0
        mr.inputs["To Max"].default_value = 0.0
        L.new(vo.outputs["Distance"], mr.inputs["Value"])
        mix = nt.new("ShaderNodeMix"); mix.data_type = 'RGBA'
        L.new(mr.outputs[0], mix.inputs["Factor"])
        L.new(out, mix.inputs["A"])
        mix.inputs["B"].default_value = (*spot_col, 1)
        out = mix.outputs["Result"]
        if bump:
            bn2 = nt.new("ShaderNodeBump")
            bn2.inputs["Strength"].default_value = 0.4
            bn2.inputs["Distance"].default_value = 0.01
            L.new(mr.outputs[0], bn2.inputs["Height"])
    L.new(out, b.inputs["Base Color"])
    if bump:
        bn = nt.new("ShaderNodeBump")
        bn.inputs["Strength"].default_value = bump
        bn.inputs["Distance"].default_value = bump_dist
        L.new(nz.outputs["Fac"], bn.inputs["Height"])
        L.new(bn.outputs["Normal"], b.inputs["Normal"])
    return mat


def mat(name, color, color2=None, rough=0.6, scale=4.0, bump=0.0, bump_dist=0.02, metal=0.0,
        sss=0.0, coat=0.0, spots=None, emission=None, emit_strength=0.0, sheen=0.0,
        detail=4, distortion=0.0, transmission=0.0, ior=1.45):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = C.principled(name, color, rough=rough, metal=metal, sss=sss, coat=coat,
                     emission=emission, emit_strength=emit_strength, sheen=sheen,
                     transmission=transmission, ior=ior)
    if color2 is not None or spots:
        _ramp_noise(m, (color, color2 or color), scale, bump=bump, bump_dist=bump_dist,
                    voronoi_spots=spots, detail=detail, distortion=distortion)
    return m


def wood_mat(name, base=(0.32, 0.15, 0.06), dark=(0.16, 0.07, 0.025), scale=(1, 1, 12), rough=0.6):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = C.principled(name, base, rough=rough)
    nt, L = m.node_tree.nodes, m.node_tree.links
    b = C.bsdf(m)
    tc = nt.new("ShaderNodeTexCoord")
    mp = nt.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    wv = nt.new("ShaderNodeTexWave")
    wv.wave_type = 'BANDS'
    wv.bands_direction = 'X'
    wv.inputs["Scale"].default_value = 1.2
    wv.inputs["Distortion"].default_value = 2.0
    wv.inputs["Detail"].default_value = 2
    wv.inputs["Detail Scale"].default_value = 1.0
    L.new(mp.outputs[0], wv.inputs["Vector"])
    nz = nt.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 8
    L.new(mp.outputs[0], nz.inputs["Vector"])
    ramp = nt.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*dark, 1)
    ramp.color_ramp.elements[1].color = (*base, 1)
    mix = nt.new("ShaderNodeMath"); mix.operation = 'MULTIPLY'
    L.new(wv.outputs["Fac"], mix.inputs[0]); L.new(nz.outputs["Fac"], mix.inputs[1])
    mr = nt.new("ShaderNodeMapRange")
    L.new(wv.outputs["Fac"], mr.inputs["Value"])
    L.new(mr.outputs[0], ramp.inputs["Fac"])
    L.new(ramp.outputs["Color"], b.inputs["Base Color"])
    bn = nt.new("ShaderNodeBump")
    bn.inputs["Strength"].default_value = 0.05
    bn.inputs["Distance"].default_value = 0.002
    L.new(wv.outputs["Fac"], bn.inputs["Height"])
    L.new(bn.outputs["Normal"], b.inputs["Normal"])
    return m


def stripes_mat(name, c1, c2, freq=8.0, axis='X', rough=0.7, sheen=0.3):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = C.principled(name, c1, rough=rough, sheen=sheen)
    nt, L = m.node_tree.nodes, m.node_tree.links
    b = C.bsdf(m)
    tc = nt.new("ShaderNodeTexCoord")
    sep = nt.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Object"], sep.inputs[0])
    mul = nt.new("ShaderNodeMath"); mul.operation = 'MULTIPLY'
    mul.inputs[1].default_value = freq
    L.new(sep.outputs[axis], mul.inputs[0])
    fr = nt.new("ShaderNodeMath"); fr.operation = 'PINGPONG'
    fr.inputs[1].default_value = 1.0
    L.new(mul.outputs[0], fr.inputs[0])
    gt = nt.new("ShaderNodeMath"); gt.operation = 'GREATER_THAN'
    gt.inputs[1].default_value = 0.5
    L.new(fr.outputs[0], gt.inputs[0])
    mix = nt.new("ShaderNodeMix"); mix.data_type = 'RGBA'
    L.new(gt.outputs[0], mix.inputs["Factor"])
    mix.inputs["A"].default_value = (*c1, 1)
    mix.inputs["B"].default_value = (*c2, 1)
    L.new(mix.outputs["Result"], b.inputs["Base Color"])
    return m


def glass_window_mat(name="WindowGlass", interior=(1.0, 0.65, 0.3), strength=0.6):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = C.principled(name, (0.05, 0.12, 0.25), rough=0.05, coat=1.0,
                     emission=interior, emit_strength=strength, spec=0.8)
    return m


# =====================================================================
# Ground, grass, flowers
# =====================================================================
def ground(size=160, res=120, hills=0.0, coll=None, color=(0.10, 0.32, 0.03),
           color2=(0.22, 0.45, 0.05), name="Ground", flat_radius=None, seed=1):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=res, y_segments=res, size=size / 2)
    rnd = np.random.default_rng(seed)
    ph = rnd.uniform(0, 6.28, 6)
    if hills:
        for v in bm.verts:
            x, y = v.co.x, v.co.y
            d = math.hypot(x, y)
            w = 1.0
            if flat_radius:
                w = min(1.0, max(0.0, (d - flat_radius) / (flat_radius * 1.5)))
            h = (math.sin(x * 0.06 + ph[0]) * math.cos(y * 0.05 + ph[1]) * 0.6 +
                 math.sin(x * 0.13 + ph[2]) * math.sin(y * 0.11 + ph[3]) * 0.3 +
                 math.sin(x * 0.27 + y * 0.21 + ph[4]) * 0.1)
            v.co.z = h * hills * w + (hills * 0.6 * w if flat_radius else 0)
    obj = C.mesh_from_bmesh(name, bm, coll)
    C.smooth(obj)
    m = mat("GroundGrass", color, color2, rough=0.9, scale=0.35, bump=0.3, bump_dist=0.05, detail=6)
    C.assign(obj, m)
    return obj


def grass_material(name="GrassBlade", c1=(0.06, 0.26, 0.015), c2=(0.30, 0.60, 0.06)):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = C.principled(name, c1, rough=0.55, sss=0.1, sss_radius=(0.3, 1.0, 0.2), sheen=0.3)
    nt, L = m.node_tree.nodes, m.node_tree.links
    b = C.bsdf(m)
    hi = nt.new("ShaderNodeHairInfo")
    ramp = nt.new("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    els[0].color = (*[c * 0.4 for c in c1], 1)
    els[1].color = (*c2, 1)
    L.new(hi.outputs["Intercept"], ramp.inputs["Fac"])
    rnd_ramp = nt.new("ShaderNodeValToRGB")
    rnd_ramp.color_ramp.elements[0].color = (0.75, 0.85, 0.6, 1)
    rnd_ramp.color_ramp.elements[1].color = (1.15, 1.1, 0.75, 1)
    L.new(hi.outputs["Random"], rnd_ramp.inputs["Fac"])
    mul = nt.new("ShaderNodeMix"); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'
    mul.inputs["Factor"].default_value = 1.0
    L.new(ramp.outputs["Color"], mul.inputs["A"])
    L.new(rnd_ramp.outputs["Color"], mul.inputs["B"])
    L.new(mul.outputs["Result"], b.inputs["Base Color"])
    return m


def grass_patch(name, size=(20, 20), loc=(0, 0, 0), density=900, length=0.12, coll=None,
                exclude=None, seed=0, mat_=None, children=12, z_fn=None, res=60):
    """Hair-particle grass on its own grid (so density stays near the camera).
    exclude: list of (x, y, radius) circles / callable(x,y)->bool where grass is removed."""
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=res, y_segments=res, size=0.5)
    for v in bm.verts:
        v.co.x *= size[0]
        v.co.y *= size[1]
        if z_fn:
            v.co.z = z_fn(v.co.x + loc[0], v.co.y + loc[1])
    obj = C.mesh_from_bmesh(name, bm, coll)
    obj.location = loc
    vg = obj.vertex_groups.new(name="density")
    for v in obj.data.vertices:
        x, y = v.co.x + loc[0], v.co.y + loc[1]
        w = 1.0
        if exclude:
            for ex in exclude:
                if callable(ex):
                    if ex(x, y):
                        w = 0.0
                else:
                    ex_x, ex_y, rr = ex
                    d = math.hypot(x - ex_x, y - ex_y)
                    w = min(w, max(0.0, min(1.0, (d - rr) / 0.3)))
        vg.add([v.index], w, 'REPLACE')
    area = size[0] * size[1]
    mod = obj.modifiers.new("Grass", 'PARTICLE_SYSTEM')
    psys = mod.particle_system
    psys.seed = seed
    st = psys.settings
    st.type = 'HAIR'
    st.count = int(area * density / max(children, 1))
    st.hair_length = length
    st.hair_step = 4
    st.use_advanced_hair = True
    st.factor_random = length / 4.0 * 0.35
    st.normal_factor = length / 4.0   # Blender hair: length = 4 x normal factor
    st.tangent_factor = length / 4.0 * 0.25
    st.tangent_phase = 0.5
    st.child_type = 'INTERPOLATED' if children > 1 else 'NONE'
    st.child_percent = children
    st.rendered_child_count = children
    st.child_length = 1.0
    st.child_length_threshold = 0.35
    st.child_radius = 0.18
    st.roughness_1 = 0.03
    st.roughness_1_size = 1.0
    st.roughness_endpoint = 0.03
    st.roughness_2 = 0.015
    st.kink = 'NO'
    st.root_radius = 1.0
    st.tip_radius = 0.0
    st.radius_scale = 0.006
    st.display_step = 2
    st.render_step = 3
    psys.vertex_group_density = "density"
    psys.vertex_group_length = "density"
    C.assign(obj, mat_ or grass_material())
    obj.show_instancer_for_render = False
    return obj


def calibrate_hair(obj, length):
    """Scale normal/tangent factors so the strands really are `length` long."""
    st = obj.particle_systems[0].settings
    bpy.context.view_layer.update()
    ps = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).particle_systems[0]
    ls = []
    for p in ps.particles[:200]:
        k = p.hair_keys
        if len(k) > 1:
            ls.append((Vector(k[-1].co) - Vector(k[0].co)).length)
    if ls:
        cur = float(np.median(ls))
        if cur > 1e-6:
            f = length / cur
            st.normal_factor *= f
            st.tangent_factor *= f


def make_flower(name, petal_color, center_color=(1.0, 0.75, 0.05), petals=6, size=0.035,
                stem=0.12, coll=None, seed=0):
    rnd = np.random.default_rng(seed)
    parts = []
    st = C.cylinder(name + "_stem", 0.0025, stem, loc=(0, 0, stem / 2), seg=6, coll=coll)
    C.assign(st, mat("FlowerStem", (0.05, 0.3, 0.02), rough=0.6))
    parts.append(st)
    cen = C.uv_sphere(name + "_c", size * 0.32, loc=(0, 0, stem), seg=12, rings=8, coll=coll)
    cen.scale = (1, 1, 0.6)
    C.assign(cen, mat(f"FlowerCenter{center_color}", center_color, rough=0.6))
    parts.append(cen)
    pm = mat(f"Petal{petal_color}", petal_color, rough=0.45, sss=0.2, sheen=0.3)
    for i in range(petals):
        a = 2 * math.pi * i / petals
        p = C.uv_sphere(name + "_p", 1.0, seg=12, rings=8, coll=coll)
        p.scale = (size * 0.5, size * 0.24, size * 0.08)
        p.location = (math.cos(a) * size * 0.5, math.sin(a) * size * 0.5, stem + 0.002)
        p.rotation_euler = (0, -0.25, a)
        C.assign(p, pm)
        parts.append(p)
    # a leaf
    lf = C.uv_sphere(name + "_leaf", 1.0, seg=10, rings=6, coll=coll)
    lf.scale = (0.022, 0.008, 0.002)
    lf.location = (0.012, 0, stem * 0.4)
    lf.rotation_euler = (0, -0.6, rnd.uniform(0, 6.28))
    C.assign(lf, mat("FlowerStem", (0.05, 0.3, 0.02)))
    parts.append(lf)
    for p in parts:
        C.apply_transform(p, loc=True)
    f = C.join(parts, name)
    f.location = (0, 0, 0)
    return f


FLOWER_COLORS = [(0.95, 0.12, 0.35), (1.0, 0.75, 0.05), (0.55, 0.12, 0.85), (0.98, 0.98, 1.0),
                 (0.95, 0.30, 0.05), (0.25, 0.45, 1.0), (1.0, 0.45, 0.7)]


def flower_collection():
    c = bpy.data.collections.get("FlowerKit")
    if c:
        return c
    c = C.collection("FlowerKit")
    for i, col in enumerate(FLOWER_COLORS):
        f = make_flower(f"Flower{i}", col, petals=5 + i % 3, size=0.03 + 0.008 * (i % 3),
                        stem=0.08 + 0.03 * (i % 4), coll=c, seed=i)
    c.hide_render = False
    lc = bpy.context.view_layer.layer_collection.children.get("FlowerKit")
    if lc:
        lc.exclude = True
    return c


def scatter_flowers(name, size, loc, count, coll=None, exclude=None, seed=0, z_fn=None, scale=1.0):
    """Particle-instanced flowers (instances of FlowerKit)."""
    kit = flower_collection()
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=30, y_segments=30, size=0.5)
    for v in bm.verts:
        v.co.x *= size[0]
        v.co.y *= size[1]
        if z_fn:
            v.co.z = z_fn(v.co.x + loc[0], v.co.y + loc[1])
    obj = C.mesh_from_bmesh(name, bm, coll)
    obj.location = loc
    vg = obj.vertex_groups.new(name="density")
    for v in obj.data.vertices:
        x, y = v.co.x + loc[0], v.co.y + loc[1]
        w = 1.0
        if exclude:
            for ex in exclude:
                if callable(ex):
                    w = min(w, 0.0 if ex(x, y) else 1.0)
                else:
                    d = math.hypot(x - ex[0], y - ex[1])
                    w = min(w, max(0.0, min(1.0, (d - ex[2]) / 0.3)))
        vg.add([v.index], w, 'REPLACE')
    mod = obj.modifiers.new("Flowers", 'PARTICLE_SYSTEM')
    ps = mod.particle_system
    ps.seed = seed
    st = ps.settings
    st.type = 'HAIR'
    st.count = count
    st.hair_length = 0.1
    st.render_type = 'COLLECTION'
    st.instance_collection = kit
    st.use_collection_pick_random = True
    st.particle_size = scale
    st.size_random = 0.4
    st.use_rotations = True
    st.rotation_mode = 'NOR'
    st.phase_factor_random = 2.0
    st.use_advanced_hair = True
    ps.vertex_group_density = "density"
    obj.show_instancer_for_render = False
    return obj


# =====================================================================
# Trees and bushes
# =====================================================================
def foliage_mat(name, c1, c2):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = C.principled(name, c1, rough=0.65, sss=0.08, sss_radius=(0.4, 1.0, 0.2), sheen=0.4)
    nt, L = m.node_tree.nodes, m.node_tree.links
    b = C.bsdf(m)
    tc = nt.new("ShaderNodeTexCoord")
    # leaf clumps via voronoi + broad noise colour variation
    vo = nt.new("ShaderNodeTexVoronoi")
    vo.inputs["Scale"].default_value = 9
    L.new(tc.outputs["Object"], vo.inputs["Vector"])
    nz = nt.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 1.2
    nz.inputs["Detail"].default_value = 3
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    ramp = nt.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*c1, 1)
    ramp.color_ramp.elements[1].color = (*c2, 1)
    L.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    # AO-ish darkening in voronoi cell edges
    mr = nt.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = 0.6
    mr.inputs["To Min"].default_value = 1.15
    mr.inputs["To Max"].default_value = 0.6
    L.new(vo.outputs["Distance"], mr.inputs["Value"])
    mul = nt.new("ShaderNodeVectorMath"); mul.operation = 'SCALE'
    L.new(ramp.outputs["Color"], mul.inputs[0])
    L.new(mr.outputs[0], mul.inputs["Scale"])
    L.new(mul.outputs[0], b.inputs["Base Color"])
    bn = nt.new("ShaderNodeBump")
    bn.inputs["Strength"].default_value = 0.6
    bn.inputs["Distance"].default_value = 0.08
    L.new(vo.outputs["Distance"], bn.inputs["Height"])
    L.new(bn.outputs["Normal"], b.inputs["Normal"])
    return m


FOLIAGE = {
    "green": ((0.04, 0.22, 0.02), (0.20, 0.50, 0.04)),
    "lime": ((0.10, 0.35, 0.02), (0.40, 0.65, 0.05)),
    "deep": ((0.02, 0.14, 0.03), (0.08, 0.32, 0.05)),
    "pink": ((0.55, 0.08, 0.25), (0.95, 0.35, 0.55)),
    "teal": ((0.02, 0.20, 0.15), (0.10, 0.45, 0.30)),
}


def leaf_object(palette="green"):
    name = f"Leaf_{palette}"
    o = bpy.data.objects.get(name)
    if o:
        return o
    kit = C.collection("LeafKit")
    bm = bmesh.new()
    n = 10
    vs = [bm.verts.new((0, 0, 0))]
    for i in range(n):
        a = 2 * math.pi * i / n
        x = math.cos(a) * 0.5 + 0.5
        y = math.sin(a) * 0.22 * (1 - 0.5 * max(0.0, math.cos(a)))
        vs.append(bm.verts.new((x, y, 0.12 * x * x)))
    for i in range(n):
        bm.faces.new((vs[0], vs[1 + i], vs[1 + (i + 1) % n]))
    o = C.mesh_from_bmesh(name, bm, kit)
    c1, c2 = FOLIAGE[palette]
    m = bpy.data.materials.get(f"LeafMat_{palette}")
    if not m:
        m = C.principled(f"LeafMat_{palette}", c2, rough=0.5, sss=0.15, sss_radius=(0.4, 1, 0.2), sheen=0.3)
        nt, L = m.node_tree.nodes, m.node_tree.links
        oi = nt.new("ShaderNodeObjectInfo")
        ramp = nt.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = (*[c * 1.4 for c in c1], 1)
        ramp.color_ramp.elements[1].color = (*[min(1.0, c * 1.15) for c in c2], 1)
        L.new(oi.outputs["Random"], ramp.inputs["Fac"])
        L.new(ramp.outputs["Color"], C.bsdf(m).inputs["Base Color"])
    C.assign(o, m)
    C.smooth(o)
    lc = bpy.context.view_layer.layer_collection.children.get("LeafKit")
    if lc:
        lc.exclude = True
    return o


def add_leaves(obj, palette="green", density=60, size=0.14, seed=0):
    """Instance leaf cards over a foliage blob with a hair particle system."""
    leaf = leaf_object(palette)
    bpy.context.view_layer.update()
    area = sum(p.area for p in obj.data.polygons) * (obj.scale[0] * obj.scale[1])
    if obj.modifiers:
        area *= 1.3
    mod = obj.modifiers.new("Leaves", 'PARTICLE_SYSTEM')
    ps = mod.particle_system
    ps.seed = seed
    st = ps.settings
    st.type = 'HAIR'
    st.count = max(50, int(area * density))
    st.render_type = 'OBJECT'
    st.instance_object = leaf
    st.particle_size = size
    st.size_random = 0.5
    st.use_advanced_hair = True
    st.use_rotations = True
    st.rotation_mode = 'NOR'
    st.rotation_factor_random = 0.6
    st.phase_factor_random = 2.0
    st.normal_factor = 0.25   # hair length 1.0 -> instance scale == particle_size
    st.factor_random = 0.0
    st.use_modifier_stack = True
    obj.show_instancer_for_render = True
    return obj


def blob(name, radius, loc, seed=0, coll=None, strength=0.25, squash=0.85, lod="high"):
    o = C.ico_sphere(name, radius, loc=loc, subdiv=3 if lod == "high" else 2, coll=coll)
    o.scale = (1, 1, squash)
    displace(o, strength=radius * strength, size=radius * 0.55, seed=seed)
    if lod == "high":
        C.add_subsurf(o, 1, 2)
    else:
        C.add_subsurf(o, 1, 1)
    return o


def tree(name, loc, height=6.0, seed=0, palette="green", coll=None, trunk_color=None, lean=0.0,
         canopy_scale=1.0, leaves=False, leaf_density=40, lod="high"):
    rnd = np.random.default_rng(seed)
    root = empty(name, loc, rnd.uniform(0, 6.28), coll)
    bark = mat("Bark", (0.20, 0.10, 0.04), (0.33, 0.19, 0.08), rough=0.85, scale=6, bump=0.6,
               bump_dist=0.03, detail=8, distortion=2)
    h = height
    trunk_pts = [(0, 0, -0.2), (0.05 + lean * 0.2, 0.02, h * 0.25), (0.15 * rnd.uniform(-1, 1) + lean * 0.5, 0.1, h * 0.5),
                 (0.25 * rnd.uniform(-1, 1) + lean, 0.1 * rnd.uniform(-1, 1), h * 0.72)]
    tr = C.curve_tube(name + "_trunk", trunk_pts, radii=[1.6, 1.0, 0.8, 0.6], bevel=h * 0.045, coll=coll)
    tr.data.bevel_resolution = 6
    C.assign(tr, bark)
    tr.parent = root
    fol = foliage_mat(f"Foliage_{palette}", *FOLIAGE[palette])
    top = Vector(trunk_pts[-1])
    blobs = []
    n = int(rnd.integers(6, 10))
    for i in range(n):
        a = 2 * math.pi * i / n + rnd.uniform(-0.3, 0.3)
        rr = h * rnd.uniform(0.12, 0.28) * canopy_scale
        dist = h * 0.22 * canopy_scale * rnd.uniform(0.5, 1.0)
        p = top + Vector((math.cos(a) * dist, math.sin(a) * dist, rnd.uniform(-0.05, 0.18) * h))
        b = blob(f"{name}_leaf{i}", rr, p, seed=seed * 10 + i, coll=coll, lod=lod)
        C.assign(b, fol)
        b.parent = root
        blobs.append(b)
        if leaves:
            add_leaves(b, palette, density=leaf_density, size=0.16 * h / 7, seed=seed * 10 + i)
        if lod != "high":
            continue
        # branch to the blob
        br = C.curve_tube(name + "_br", [tuple(top - Vector((0, 0, h * 0.12))), tuple(top + (p - top) * 0.5),
                                         tuple(p)], radii=[1, 0.7, 0.4], bevel=h * 0.018, coll=coll)
        C.assign(br, bark)
        br.parent = root
    b = blob(f"{name}_crown", h * 0.3 * canopy_scale, top + Vector((0, 0, h * 0.2)), seed=seed * 7 + 3, coll=coll,
             lod=lod)
    C.assign(b, fol)
    b.parent = root
    if leaves:
        add_leaves(b, palette, density=leaf_density, size=0.16 * h / 7, seed=seed * 7 + 3)
    return root


def bush(name, loc, size=0.6, seed=0, palette="green", coll=None, flowers=None, leaves=True):
    rnd = np.random.default_rng(seed)
    root = empty(name, loc, rnd.uniform(0, 6.28), coll)
    fol = foliage_mat(f"Foliage_{palette}", *FOLIAGE[palette])
    for i in range(int(rnd.integers(3, 6))):
        p = (rnd.uniform(-0.5, 0.5) * size, rnd.uniform(-0.5, 0.5) * size, size * rnd.uniform(0.3, 0.6))
        b = blob(f"{name}_b{i}", size * rnd.uniform(0.45, 0.7), p, seed=seed * 13 + i, coll=coll, squash=0.8)
        C.assign(b, fol)
        b.parent = root
        if leaves:
            add_leaves(b, palette, density=500, size=0.07, seed=seed * 13 + i)
    if flowers:
        fm = mat(f"BushFlower{flowers}", flowers, rough=0.4, sss=0.2)
        for i in range(int(14 * size / 0.6)):
            a = rnd.uniform(0, 6.28)
            el = rnd.uniform(0.1, 1.2)
            r = size * 0.85
            p = (math.cos(a) * r * math.cos(el) * 0.9, math.sin(a) * r * math.cos(el) * 0.9,
                 size * 0.45 + math.sin(el) * r * 0.7)
            f = C.ico_sphere(f"{name}_fl", size * 0.06, loc=p, subdiv=1, coll=coll)
            C.assign(f, fm)
            f.parent = root
    return root


# =====================================================================
# Mushroom house
# =====================================================================
CAP_COLORS = {
    "purple": ((0.42, 0.10, 0.62), (0.62, 0.20, 0.80), (0.95, 0.85, 1.0)),
    "pink": ((0.85, 0.18, 0.45), (0.95, 0.38, 0.62), (1.0, 0.92, 0.95)),
    "blue": ((0.10, 0.30, 0.85), (0.25, 0.50, 1.0), (0.92, 0.96, 1.0)),
    "red": ((0.75, 0.05, 0.05), (0.92, 0.15, 0.10), (1.0, 0.97, 0.93)),
    "teal": ((0.03, 0.45, 0.55), (0.10, 0.65, 0.70), (0.95, 1.0, 1.0)),
    "orange": ((0.90, 0.35, 0.05), (1.0, 0.55, 0.12), (1.0, 0.95, 0.85)),
}
WALL_COLORS = [((0.92, 0.66, 0.50), (0.98, 0.76, 0.60)), ((0.95, 0.72, 0.64), (1.0, 0.80, 0.72)),
               ((0.90, 0.72, 0.48), (0.96, 0.80, 0.58))]
FRAME_COLORS = {"red": (0.70, 0.08, 0.06), "blue": (0.05, 0.22, 0.70), "green": (0.10, 0.45, 0.10),
                "purple": (0.40, 0.10, 0.60), "yellow": (0.95, 0.65, 0.05)}


def wall_radius(profile, z):
    for (r0, z0), (r1, z1) in zip(profile, profile[1:]):
        if z0 <= z <= z1:
            t = (z - z0) / (z1 - z0 + 1e-9)
            return r0 + (r1 - r0) * t
    return profile[-1][0]


def window(name, w, h, frame_col, coll, glow=0.6, box_flowers=True, seed=0):
    """Arched window facing -Y, base at z=0. Returns its root empty."""
    root = empty(name, coll=coll)
    rnd = np.random.default_rng(seed)
    pts = outline_arch(w, h)
    glass = extrude_outline(name + "_glass", pts, 0.02, coll)
    glass.location = (0, -0.004, 0)
    C.assign(glass, glass_window_mat("WindowGlass", strength=glow))
    glass.parent = root
    fm = mat(f"Frame{frame_col}", frame_col, [c * 0.8 for c in frame_col], rough=0.45, scale=8, bump=0.1, coat=0.3)
    fr = outline_tube(name + "_frame", pts, 0.035, coll, closed=True)
    fr.location = (0, -0.01, 0)
    C.assign(fr, fm)
    fr.parent = root
    # mullions
    m1 = C.cube(name + "_mv", (0.035, 0.03, h - 0.05), loc=(0, -0.005, (h - 0.05) / 2), coll=coll)
    m2 = C.cube(name + "_mh", (w, 0.03, 0.035), loc=(0, -0.005, h * 0.55), coll=coll)
    for m in (m1, m2):
        C.assign(m, fm)
        m.parent = root
    sill = C.cube(name + "_sill", (w + 0.18, 0.16, 0.06), loc=(0, -0.06, -0.03), bevel=0.015, coll=coll)
    C.assign(sill, fm)
    sill.parent = root
    if box_flowers:
        box = C.cube(name + "_box", (w + 0.1, 0.18, 0.15), loc=(0, -0.16, -0.13), bevel=0.02, coll=coll)
        C.assign(box, wood_mat("PlanterWood", (0.40, 0.20, 0.08), (0.22, 0.10, 0.04)))
        box.parent = root
        greens = foliage_mat("Foliage_green", *FOLIAGE["green"])
        for i in range(5):
            x = (i / 4 - 0.5) * w
            b = C.ico_sphere(name + "_leaf", 0.07, loc=(x, -0.16, -0.03), subdiv=2, coll=coll)
            b.scale = (1.2, 1, 0.8)
            C.assign(b, greens)
            b.parent = root
            col = FLOWER_COLORS[int(rnd.integers(len(FLOWER_COLORS)))]
            fl = C.ico_sphere(name + "_fl", 0.035, loc=(x + rnd.uniform(-0.04, 0.04), -0.20, 0.02), subdiv=1, coll=coll)
            C.assign(fl, mat(f"BoxFlower{col}", col, rough=0.4, sss=0.2))
            fl.parent = root
    return root


def door(name, w, h, frame_col, coll):
    root = empty(name, coll=coll)
    pts = outline_arch(w, h)
    d = extrude_outline(name + "_door", pts, 0.06, coll)
    d.location = (0, 0.07, 0)
    C.assign(d, wood_mat("DoorWood", (0.30, 0.10, 0.12), (0.16, 0.05, 0.06), scale=(1, 1, 3)))
    d.parent = root
    # plank grooves
    gm = mat("DoorGroove", (0.08, 0.03, 0.03), rough=0.7)
    for i in range(1, 4):
        x = -w / 2 + w * i / 4
        g = C.cube(name + "_g", (0.012, 0.01, h * 0.9), loc=(x, -0.025, h * 0.45), coll=coll)
        C.assign(g, gm)
        g.parent = root
    fm = mat("StoneFrame", (0.55, 0.50, 0.45), (0.75, 0.70, 0.62), rough=0.85, scale=6, bump=0.4)
    fr = outline_tube(name + "_frame", pts, 0.085, coll, closed=False)
    fr.location = (0, -0.02, 0)
    C.assign(fr, fm)
    fr.parent = root
    knob = C.uv_sphere(name + "_knob", 0.035, loc=(w * 0.32, -0.04, h * 0.45), seg=16, rings=8, coll=coll)
    C.assign(knob, C.principled("Brass", (0.8, 0.6, 0.3), rough=0.3, metal=1.0))
    knob.parent = root
    # small round window in the door
    win = C.torus(name + "_pw", 0.09, 0.022, loc=(0, -0.03, h * 0.72), coll=coll)
    win.rotation_euler = (math.pi / 2, 0, 0)
    C.assign(win, mat(f"Frame{frame_col}", frame_col, rough=0.45))
    win.parent = root
    gl = C.cylinder(name + "_pwg", 0.09, 0.02, loc=(0, -0.01, h * 0.72), seg=24, coll=coll)
    gl.rotation_euler = (math.pi / 2, 0, 0)
    C.assign(gl, glass_window_mat())
    gl.parent = root
    return root


def mushroom_house(name, loc, rot_z=0.0, scale=1.0, cap="purple", frame="red", seed=0, coll=None,
                   height=2.7, radius=1.25, door_angle=0.0, n_windows=3, chimney=True, upper_windows=True):
    rnd = np.random.default_rng(seed)
    coll = coll or C.collection("Houses")
    root = empty(name, loc, rot_z, coll, scale)
    H, Rr = height, radius
    prof = [(0, 0), (Rr * 1.03, 0), (Rr * 1.06, H * 0.12), (Rr * 1.07, H * 0.35), (Rr * 1.04, H * 0.65),
            (Rr * 0.96, H * 0.88), (Rr * 0.90, H * 1.02), (0, H * 1.02)]
    wall = lathe(name + "_wall", prof, seg=72, coll=coll, noise=0.015, seed=seed)
    wc = WALL_COLORS[seed % len(WALL_COLORS)]
    wm = mat(f"Wall{seed % 3}", wc[0], wc[1], rough=0.85, scale=3, bump=0.35, bump_dist=0.03, detail=8,
             distortion=0.5)
    C.assign(wall, wm)
    wall.parent = root
    # cap
    cr = Rr * rnd.uniform(1.55, 1.75)
    ch = H * rnd.uniform(0.55, 0.7)
    zc = H * 0.86
    cap_prof = [(0, zc + 0.05), (Rr * 0.85, zc + 0.02), (cr * 0.88, zc - 0.10), (cr * 1.0, zc - 0.06),
                (cr * 1.04, zc + 0.08), (cr * 0.98, zc + ch * 0.32), (cr * 0.82, zc + ch * 0.62),
                (cr * 0.55, zc + ch * 0.88), (cr * 0.22, zc + ch * 0.995), (0, zc + ch * 1.02)]
    cp = lathe(name + "_cap", cap_prof, seg=72, coll=coll, noise=0.03, seed=seed + 1)
    C.add_subsurf(cp, 1, 2)
    c1, c2, spot = CAP_COLORS[cap]
    cm = mat(f"Cap_{cap}", c1, c2, rough=0.45, scale=1.5, bump=0.15, coat=0.25,
             spots=(2.2, spot, 0.16), sss=0.05)
    C.assign(cp, cm)
    cp.parent = root
    # gills under the cap
    under = lathe(name + "_gills", [(Rr * 0.8, zc - 0.0), (cr * 0.9, zc - 0.09), (cr * 0.9, zc - 0.07),
                                    (Rr * 0.8, zc + 0.02)], seg=72, coll=coll)
    gm = C.principled(f"Gills", (0.95, 0.85, 0.75), rough=0.8)
    C.assign(under, gm)
    under.parent = root
    # door
    dw, dh = 0.85, 1.75
    da = door_angle
    rz = max(wall_radius(prof, z) for z in np.linspace(0, dh, 12)) * 1.0 + Rr * 0.016
    d = door(name + "_door", dw, dh, FRAME_COLORS[frame], coll)
    d.parent = root
    d.location = (math.sin(da) * (rz + 0.0), -math.cos(da) * (rz + 0.0), 0.02)
    d.rotation_euler = (0, 0, da)
    # steps
    st_m = mat("StepStone", (0.50, 0.47, 0.44), (0.68, 0.64, 0.58), rough=0.9, scale=5, bump=0.4)
    for i, (r, z) in enumerate(((0.65, 0.08), (0.5, 0.2))):
        s = C.cylinder(name + "_step", r, 0.12, seg=32, coll=coll)
        s.scale = (1.0, 0.55, 1)
        s.location = (math.sin(da) * (rz + 0.25 - i * 0.15), -math.cos(da) * (rz + 0.25 - i * 0.15), z - 0.06)
        s.rotation_euler = (0, 0, da)
        bev = s.modifiers.new("Bev", 'BEVEL'); bev.width = 0.03; bev.segments = 3
        C.assign(s, st_m)
        s.parent = root
    # windows around the wall
    angs = [da + a for a in (-1.15, 1.15, 2.6)][:n_windows]
    for i, a in enumerate(angs):
        zz = 1.0
        r = max(wall_radius(prof, z) for z in np.linspace(zz, zz + 0.9, 6)) + Rr * 0.015 + 0.04
        w = window(f"{name}_win{i}", 0.62, 0.9, FRAME_COLORS[frame], coll, seed=seed + i)
        w.parent = root
        w.location = (math.sin(a) * (r - 0.03), -math.cos(a) * (r - 0.03), zz)
        w.rotation_euler = (0, 0, a)
    if upper_windows:
        a = da + rnd.choice([-0.5, 0.5])
        r = max(wall_radius(prof, z) for z in np.linspace(H * 0.62, H * 0.62 + 0.6, 5)) + Rr * 0.015 + 0.03
        w = window(f"{name}_winU", 0.45, 0.6, FRAME_COLORS[frame], coll, box_flowers=False, seed=seed + 9)
        w.parent = root
        w.location = (math.sin(a) * (r - 0.03), -math.cos(a) * (r - 0.03), H * 0.62)
        w.rotation_euler = (0, 0, a)
    if chimney:
        a = rnd.uniform(0, 6.28)
        cx, cy = math.cos(a) * cr * 0.45, math.sin(a) * cr * 0.45
        chm = C.cylinder(name + "_chim", 0.14, 0.7, loc=(cx, cy, zc + ch * 0.75), seg=24, coll=coll)
        C.assign(chm, mat("Brick", (0.55, 0.22, 0.12), (0.70, 0.32, 0.18), rough=0.9, scale=12, bump=0.4))
        chm.parent = root
        top = C.cylinder(name + "_chimtop", 0.19, 0.08, loc=(cx, cy, zc + ch * 0.75 + 0.36), seg=24, coll=coll)
        C.assign(top, mat("Brick", (0.55, 0.22, 0.12)))
        top.parent = root
    # lantern by the door
    lx = math.sin(da + 0.42) * (rz + 0.02)
    ly = -math.cos(da + 0.42) * (rz + 0.02)
    lamp = C.uv_sphere(name + "_lamp", 0.07, loc=(lx, ly, 1.65), seg=16, rings=8, coll=coll)
    C.assign(lamp, C.emission_mat("LampGlow", (1.0, 0.75, 0.35), 4.0))
    lamp.parent = root
    # little alien-tech touch: glowing ring around the chimney/top
    ring = C.torus(name + "_ring", cr * 0.2, 0.025, loc=(0, 0, zc + ch * 1.0), coll=coll)
    C.assign(ring, C.principled("TechGlow", (0.2, 0.9, 1.0), rough=0.2, emission=(0.2, 0.9, 1.0),
                                emit_strength=3.0))
    ring.parent = root
    return root


# =====================================================================
# Fences, stones, paths, signs
# =====================================================================
def fence(name, points, coll=None, height=0.85, spacing=0.22, seed=0, color="wood"):
    rnd = np.random.default_rng(seed)
    coll = coll or C.collection("Fences")
    root = empty(name, coll=coll)
    wm = wood_mat("FenceWood", (0.45, 0.24, 0.10), (0.26, 0.12, 0.05), scale=(2, 2, 8))
    pts = [Vector(p) for p in points]
    picket = None
    for a, b in zip(pts, pts[1:]):
        seg = b - a
        L = seg.length
        ang = math.atan2(seg.y, seg.x)
        n = max(1, int(L / spacing))
        for i in range(n + 1):
            p = a + seg * (i / n)
            hh = height * rnd.uniform(0.92, 1.05)
            if picket is None:
                pk = C.cube("Picket", (0.09, 0.03, 1.0), loc=(0, 0, 0.0), bevel=0.012, coll=coll)
                C.apply_modifiers(pk)
                for v in pk.data.vertices:
                    v.co.z += 0.5
                # pointed top
                for v in pk.data.vertices:
                    if v.co.z > 0.9:
                        v.co.z += 0.05 * (1 - abs(v.co.x) / 0.045)
                C.assign(pk, wm)
                picket = pk.data
                ob = pk
            else:
                ob = bpy.data.objects.new("Picket", picket)
                coll.objects.link(ob)
            ob.location = (p.x, p.y, -0.05)
            ob.scale = (1, 1, hh)
            ob.rotation_euler = (rnd.uniform(-0.03, 0.03), rnd.uniform(-0.04, 0.04), ang)
            ob.parent = root
        for z in (height * 0.3, height * 0.72):
            rail = C.cube("Rail", (L + 0.05, 0.035, 0.07), loc=((a + b) / 2 + Vector((0, 0, z))), bevel=0.01, coll=coll)
            rail.rotation_euler = (0, 0, ang)
            # push rail behind the pickets
            off = Vector((-math.sin(ang), math.cos(ang), 0)) * 0.035
            rail.location += off
            C.assign(rail, wm)
            rail.parent = root
    return root


def stone_kit(n=8, seed=0):
    c = bpy.data.collections.get("StoneKit")
    if c:
        return list(c.objects)
    c = C.collection("StoneKit")
    rnd = np.random.default_rng(seed)
    out = []
    for i in range(n):
        s = C.cube(f"Stone{i}", (2, 2, 1.0), coll=c)
        C.add_subsurf(s, 3, 3)
        displace(s, strength=0.30, size=1.0, seed=i)
        C.apply_modifiers(s)
        for v in s.data.vertices:
            v.co.z *= 0.7
        C.smooth(s)
        out.append(s)
    lc = bpy.context.view_layer.layer_collection.children.get("StoneKit")
    if lc:
        lc.exclude = True
    return out


def stone_path(name, points, width=1.6, coll=None, seed=0, stone=0.32, z_fn=None):
    """Cobblestone path along a polyline."""
    rnd = np.random.default_rng(seed)
    coll = coll or C.collection("Paths")
    root = empty(name, coll=coll)
    kit = stone_kit()
    mats = [mat(f"PathStone{i}", c1, c2, rough=0.85, scale=4, bump=0.5, bump_dist=0.02, detail=6)
            for i, (c1, c2) in enumerate((((0.36, 0.32, 0.28), (0.52, 0.46, 0.38)),
                                           ((0.44, 0.36, 0.28), (0.60, 0.50, 0.40)),
                                           ((0.30, 0.29, 0.28), (0.45, 0.43, 0.40))))]
    pts = [Vector(p) for p in points]
    # dirt bed under the path (a flat ribbon)
    bed_m = mat("PathDirt", (0.30, 0.22, 0.14), (0.45, 0.36, 0.24), rough=0.95, scale=3, bump=0.5, detail=8)
    verts, faces = [], []
    dense = []
    for a, b in zip(pts, pts[1:]):
        n = max(2, int((b - a).length / 0.5))
        for i in range(n):
            dense.append(a + (b - a) * (i / n))
    dense.append(pts[-1])
    for i, c in enumerate(dense):
        dv = (dense[min(i + 1, len(dense) - 1)] - dense[max(i - 1, 0)]).normalized()
        nv = Vector((-dv.y, dv.x, 0))
        for side in (-1, 1):
            p = c + nv * side * (width / 2 + 0.12)
            z = z_fn(p.x, p.y) if z_fn else 0.0
            verts.append((p.x, p.y, z + 0.004))
    for i in range(len(dense) - 1):
        faces.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    me = bpy.data.meshes.new(name + "_bed")
    me.from_pydata(verts, [], faces)
    bed = bpy.data.objects.new(name + "_bed", me)
    coll.objects.link(bed)
    C.assign(bed, bed_m)
    bed.parent = root
    for a, b in zip(pts, pts[1:]):
        seg = b - a
        L = seg.length
        dvec = seg.normalized()
        nvec = Vector((-dvec.y, dvec.x, 0))
        steps = int(L / (stone * 0.9))
        for i in range(steps):
            t = (i + 0.5) / steps
            c = a + seg * t
            across = int(width / (stone * 0.95))
            for j in range(across):
                off = (j + 0.5) / across - 0.5
                p = c + nvec * off * width + dvec * rnd.uniform(-0.04, 0.04) + nvec * rnd.uniform(-0.03, 0.03)
                if i % 2:
                    p += nvec * stone * 0.45
                if abs(((p - c).dot(nvec))) > width / 2:
                    continue
                src = kit[int(rnd.integers(len(kit)))]
                o = bpy.data.objects.new("PathStone", src.data)
                coll.objects.link(o)
                sx = stone * rnd.uniform(0.50, 0.58)
                z = z_fn(p.x, p.y) if z_fn else 0.0
                o.location = (p.x, p.y, z + 0.01)
                o.scale = (sx, sx * rnd.uniform(0.8, 1.1), sx * 0.45)
                o.rotation_euler = (rnd.uniform(-0.04, 0.04), rnd.uniform(-0.04, 0.04), rnd.uniform(0, 6.28))
                o.material_slots  # noqa
                if not o.data.materials:
                    o.data.materials.append(mats[0])
                o.material_slots[0].link = 'OBJECT'
                o.material_slots[0].material = mats[int(rnd.integers(len(mats)))]
                o.parent = root
    return root


def path_mask(points, width):
    """Returns callable(x, y) -> True if point is on the path (for grass exclusion)."""
    pts = [np.array(p[:2]) for p in points]

    def f(x, y):
        q = np.array((x, y))
        for a, b in zip(pts, pts[1:]):
            ab = b - a
            t = np.clip(np.dot(q - a, ab) / np.dot(ab, ab), 0, 1)
            if np.linalg.norm(q - (a + ab * t)) < width / 2 + 0.1:
                return True
        return False
    return f


def stone_wall(name, start, end, height=0.36, depth=0.6, coll=None, seed=0):
    """Rugged ledge of big stone blocks (top surface at `height`)."""
    rnd = np.random.default_rng(seed)
    coll = coll or C.collection("Walls")
    root = empty(name, coll=coll)
    sm = stone_block_mat()
    a, b = Vector(start), Vector(end)
    seg = b - a
    L = seg.length
    ang = math.atan2(seg.y, seg.x)
    x = 0.0
    i = 0
    while x < L - 0.1:
        w = min(rnd.uniform(0.55, 0.85), L - x)
        p = a + seg.normalized() * (x + w / 2)
        h = height * rnd.uniform(0.94, 1.02)
        blk = C.cube(f"{name}_blk{i}", (w * 0.98, depth * rnd.uniform(0.92, 1.05), h),
                     loc=(p.x, p.y + rnd.uniform(-0.03, 0.03), h / 2), coll=coll)
        bev = blk.modifiers.new("Bev", 'BEVEL'); bev.width = 0.05; bev.segments = 3
        C.add_subsurf(blk, 2, 3)
        displace(blk, strength=0.035, size=0.18, seed=seed * 50 + i)
        displace(blk, strength=0.015, size=0.05, seed=seed * 50 + i + 1)
        blk.rotation_euler = (0, 0, ang + rnd.uniform(-0.04, 0.04))
        C.assign(blk, sm)
        blk.parent = root
        x += w
        i += 1
    return root


def stone_block_mat():
    m = bpy.data.materials.get("StoneBlock")
    if m:
        return m
    m = C.principled("StoneBlock", (0.5, 0.47, 0.43), rough=0.9)
    nt, L = m.node_tree.nodes, m.node_tree.links
    b = C.bsdf(m)
    tc = nt.new("ShaderNodeTexCoord")
    nz = nt.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 4
    nz.inputs["Detail"].default_value = 10
    nz.inputs["Roughness"].default_value = 0.65
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    ramp = nt.new("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    els[0].position = 0.35; els[0].color = (0.32, 0.27, 0.22, 1)
    els[1].position = 0.65; els[1].color = (0.62, 0.55, 0.45, 1)
    L.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    # mossy patches
    nz2 = nt.new("ShaderNodeTexNoise")
    nz2.inputs["Scale"].default_value = 2.5
    nz2.inputs["Detail"].default_value = 6
    L.new(tc.outputs["Object"], nz2.inputs["Vector"])
    sep = nt.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Normal"], sep.inputs[0])
    mr = nt.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.58
    mr.inputs["From Max"].default_value = 0.68
    L.new(nz2.outputs["Fac"], mr.inputs["Value"])
    up = nt.new("ShaderNodeMath"); up.operation = 'MULTIPLY'
    L.new(mr.outputs[0], up.inputs[0])
    L.new(sep.outputs["Z"], up.inputs[1])
    mix = nt.new("ShaderNodeMix"); mix.data_type = 'RGBA'
    L.new(up.outputs[0], mix.inputs["Factor"])
    L.new(ramp.outputs["Color"], mix.inputs["A"])
    mix.inputs["B"].default_value = (0.12, 0.30, 0.04, 1)
    L.new(mix.outputs["Result"], b.inputs["Base Color"])
    bn = nt.new("ShaderNodeBump")
    bn.inputs["Strength"].default_value = 0.5
    bn.inputs["Distance"].default_value = 0.01
    L.new(nz.outputs["Fac"], bn.inputs["Height"])
    L.new(bn.outputs["Normal"], b.inputs["Normal"])
    return m


def wooden_sign(name, text, loc, rot_z=0.0, coll=None, width=1.5, height=0.85, post_h=1.5, tilt=0.06):
    coll = coll or C.collection("Signs")
    root = empty(name, loc, rot_z, coll)
    wm = wood_mat("SignWood", (0.55, 0.30, 0.12), (0.30, 0.15, 0.05), scale=(1, 6, 1))
    pm = wood_mat("PostWood", (0.38, 0.20, 0.08), (0.20, 0.10, 0.04))
    for x in (-width * 0.38, width * 0.38):
        p = C.cylinder(name + "_post", 0.07, post_h, loc=(x, 0.03, post_h / 2 - 0.1), seg=12, coll=coll)
        C.assign(p, pm)
        p.parent = root
    board = C.cube(name + "_board", (width, 0.07, height), loc=(0, -0.04, post_h - height / 2 - 0.05), bevel=0.03, coll=coll)
    displace(board, strength=0.012, size=0.2, subdiv=2)
    board.rotation_euler = (0, tilt, 0)
    C.assign(board, wm)
    board.parent = root
    # carved/painted text
    cu = bpy.data.curves.new(name + "_txt", 'FONT')
    cu.body = text
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    cu.size = height * 0.36
    cu.space_line = 0.85
    cu.extrude = 0.008
    cu.bevel_depth = 0.003
    t = bpy.data.objects.new(name + "_text", cu)
    coll.objects.link(t)
    t.rotation_euler = (math.pi / 2, tilt, 0)
    t.location = (0, -0.083, post_h - height / 2 - 0.05)
    C.assign(t, C.principled("SignPaint", (0.12, 0.05, 0.02), rough=0.7))
    t.parent = root
    return root


# =====================================================================
# Sky dressing
# =====================================================================
def cloud(name, loc, size=6.0, seed=0, coll=None):
    rnd = np.random.default_rng(seed)
    coll = coll or C.collection("Sky")
    m = C.principled("Cloud", (1.0, 1.0, 1.0), rough=1.0, sss=0.3, sss_radius=(1, 1, 1), sheen=0.4)
    C.bsdf(m).inputs["Subsurface Scale"].default_value = 1.0
    parts = []
    n = int(rnd.integers(6, 11))
    for i in range(n):
        x = rnd.uniform(-1, 1) * size * 0.5
        y = rnd.uniform(-0.3, 0.3) * size * 0.3
        r = size * rnd.uniform(0.15, 0.3) * (1 - abs(x) / size * 0.8)
        b = C.ico_sphere(f"{name}_p", r, loc=(x, y, r * 0.4), subdiv=2, coll=coll)
        parts.append(b)
    o = C.join(parts, name)
    for v in o.data.vertices:
        if v.co.z < 0:
            v.co.z *= 0.25
    C.add_subsurf(o, 1, 1)
    o.location = loc
    C.assign(o, m)
    o.visible_shadow = False
    return o


def tower(name, loc, height=14, seed=0, coll=None, cap="blue"):
    """Slim background tower with a mushroom dome and a glowing tip."""
    rnd = np.random.default_rng(seed)
    coll = coll or C.collection("Background")
    root = empty(name, loc, 0, coll)
    h = height
    prof = [(0, 0), (1.1, 0), (0.9, h * 0.15), (0.65, h * 0.5), (0.55, h * 0.8), (0.7, h * 0.86), (0, h * 0.86)]
    body = lathe(name + "_b", prof, seg=32, coll=coll)
    C.assign(body, mat("TowerWall", (0.92, 0.82, 0.70), (0.98, 0.90, 0.80), rough=0.8, scale=2))
    body.parent = root
    c1, c2, spot = CAP_COLORS[cap]
    cp = lathe(name + "_cap", [(0, h * 0.84), (1.8, h * 0.82), (1.9, h * 0.86), (1.4, h * 0.93), (0.6, h * 0.99), (0, h)],
               seg=32, coll=coll)
    C.add_subsurf(cp, 1, 1)
    C.assign(cp, mat(f"Cap_{cap}", c1, c2, rough=0.45, scale=1.5, spots=(2.2, spot, 0.16)))
    cp.parent = root
    sp = C.cylinder(name + "_spire", 0.08, h * 0.15, loc=(0, 0, h * 1.07), seg=8, r2=0.01, coll=coll)
    C.assign(sp, C.principled("Metal", (0.8, 0.8, 0.85), rough=0.3, metal=1.0))
    sp.parent = root
    orb = C.uv_sphere(name + "_orb", 0.25, loc=(0, 0, h * 1.0 + 0.3), coll=coll)
    C.assign(orb, C.principled("TechGlow", (0.2, 0.9, 1.0), emission=(0.2, 0.9, 1.0), emit_strength=3.0))
    orb.parent = root
    for k in range(3):
        z = h * (0.3 + 0.18 * k)
        rr = wall_radius(prof, z) + 0.02
        ring = C.torus(name + "_band", rr, 0.06, loc=(0, 0, z), coll=coll)
        C.assign(ring, mat(f"Frame{'purple'}", FRAME_COLORS["purple"]))
        ring.parent = root
    return root
