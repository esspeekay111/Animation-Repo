# The biomechanical insect species living inside the mouse: the five department leaders
# (Lumo, Zippy, Cortex, Bloop, Volt — matching reference/characters.png) and the smaller,
# simpler workers. Built from primitives into a jointed hierarchy (empties), so any pose can be
# set per frame from Python. Model units: a leader is ~1.0 tall, feet at the origin, facing -Y.
import math
import bpy
from mathutils import Vector

# ------------------------------------------------------------------ materials (cached)
_M = {}


def M(name, color, metal=0.0, rough=0.4, coat=0.0, emit=None, k=0.0, trans=0.0, ior=1.45, alpha=1.0, sss=0.0):
    key = (name, tuple(color), metal, rough, coat, tuple(emit) if emit else None, k, trans, alpha)
    if key in _M:
        return _M[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Coat Roughness'].default_value = 0.08
    b.inputs['Transmission Weight'].default_value = trans
    b.inputs['IOR'].default_value = ior
    b.inputs['Subsurface Weight'].default_value = sss
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = k
    _M[key] = m
    return m


def painted(color, wear=0.0):
    """Glossy painted metal armour (the leaders' shells), with a little wear."""
    m = M('paint', color, metal=0.35, rough=0.28, coat=0.7)
    if wear > 0 and 'wear' not in m:
        nt = m.node_tree
        b = nt.nodes['Principled BSDF']
        n = nt.nodes.new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value = 60
        n.inputs['Detail'].default_value = 8
        bump = nt.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = 0.06
        nt.links.new(n.outputs['Fac'], bump.inputs['Height'])
        nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
        m['wear'] = 1
    return m


GUNMETAL = lambda: M('gunmetal', (0.11, 0.115, 0.13), metal=0.95, rough=0.32)
STEEL = lambda: M('steel', (0.62, 0.64, 0.68), metal=1.0, rough=0.22)
RUBBER = lambda: M('rubber', (0.03, 0.03, 0.035), rough=0.6)
SCLERA = lambda: M('sclera', (0.93, 0.93, 0.92), rough=0.25, sss=0.2)
PUPIL = lambda: M('pupil', (0.004, 0.004, 0.005), rough=0.2)
CORNEA = lambda: M('cornea', (1, 1, 1), rough=0.0, trans=1.0, ior=1.38)
MOUTH = lambda: M('mouth', (0.16, 0.025, 0.03), rough=0.5)
TONGUE = lambda: M('tongue', (0.85, 0.32, 0.35), rough=0.45, sss=0.3)
TEETH = lambda: M('teeth', (0.95, 0.94, 0.9), rough=0.3)
GLASS_FRAME = lambda: M('frames', (0.01, 0.01, 0.012), rough=0.25, coat=0.5)


# ------------------------------------------------------------------ geometry helpers
def _finish(o, m, parent, smooth=True, subsurf=0):
    if m:
        o.data.materials.append(m)
    if smooth and hasattr(o.data, 'polygons'):
        for p in o.data.polygons:
            p.use_smooth = True
    if subsurf:
        s = o.modifiers.new('sub', 'SUBSURF')
        s.levels = subsurf
        s.render_levels = subsurf
    if parent is not None:
        o.parent = parent
    return o


def sphere(r, loc, m, parent, scale=(1, 1, 1), rot=(0, 0, 0), seg=40):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, rotation=rot, segments=seg, ring_count=seg // 2)
    o = bpy.context.object
    o.scale = scale
    return _finish(o, m, parent)


def capsule(r, length, loc, m, parent, rot=(0, 0, 0)):
    """Capsule along local Z, centred on loc."""
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=max(1e-4, length - 2 * r), location=loc, rotation=rot, vertices=24)
    o = bpy.context.object
    _finish(o, m, parent)
    for z in (-1, 1):
        cap = sphere(r, (0, 0, z * (length / 2 - r)), m, o, seg=24)
    return o


def cyl(r, h, loc, m, parent, rot=(0, 0, 0), verts=32, r2=None):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, rotation=rot, vertices=verts)
    else:
        bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r2, depth=h, location=loc, rotation=rot, vertices=verts)
    return _finish(bpy.context.object, m, parent)


def box(size, loc, m, parent, rot=(0, 0, 0), bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        b = o.modifiers.new('bv', 'BEVEL')
        b.width = bevel
        b.segments = 3
    return _finish(o, m, parent, smooth=False)


def torus(R, r, loc, m, parent, rot=(0, 0, 0), arc=None):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, location=loc, rotation=rot, major_segments=48, minor_segments=12)
    o = bpy.context.object
    if arc is not None:  # keep only part of the ring (delete vertices outside the arc around +Y)
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(o.data)
        kill = [v for v in bm.verts if abs(math.atan2(v.co.x, v.co.y)) > arc / 2]
        bmesh.ops.delete(bm, geom=kill, context='VERTS')
        bm.to_mesh(o.data)
        bm.free()
    return _finish(o, m, parent)


def dome(r, loc, m, parent, scale=(1, 1, 1), rot=(0, 0, 0), cut=0.0):
    """Upper part of a sphere (z > cut*r): helmets, shells, eyelids."""
    import bmesh
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, rotation=rot, segments=48, ring_count=24)
    o = bpy.context.object
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < cut * r - 1e-6], context='VERTS')
    bm.to_mesh(o.data)
    bm.free()
    sol = o.modifiers.new('thick', 'SOLIDIFY')
    sol.thickness = r * 0.06
    o.scale = scale
    return _finish(o, m, parent)


def curve_tube(points, radius, m, parent, glow_tip=None, tip_r=0.0, tip_mat=None):
    cd = bpy.data.curves.new('ant', 'CURVE')
    cd.dimensions = '3D'
    cd.bevel_depth = radius
    cd.bevel_resolution = 4
    cd.use_fill_caps = True
    sp = cd.splines.new('BEZIER')
    sp.bezier_points.add(len(points) - 1)
    for bp, p in zip(sp.bezier_points, points):
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = 'AUTO'
    # taper toward the tip
    for i, bp in enumerate(sp.bezier_points):
        bp.radius = 1.0 - 0.45 * i / max(1, len(points) - 1)
    o = bpy.data.objects.new('ant', cd)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(m)
    o.parent = parent
    if tip_mat is not None:
        sphere(tip_r, points[-1], tip_mat, parent, seg=24)
    return o


def joint(name, loc, parent):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = 0.03
    e.location = loc
    e.parent = parent
    bpy.context.collection.objects.link(e)
    return e


# ------------------------------------------------------------------ the species
LEADERS = {
    # colour (armour), glow (antenna tips / accents), accent (darker armour), eyes, mouth, brows, gear
    'lumo': dict(color=(0.08, 0.32, 0.95), glow=(0.2, 0.65, 1.0), accent=(0.03, 0.09, 0.32), eyes='camera', mouth='worried', brows=0.0, phones='lens', prop='scope', shell=True),
    'zippy': dict(color=(0.98, 0.72, 0.04), glow=(1.0, 0.85, 0.3), accent=(0.45, 0.28, 0.04), eyes='cartoon', iris=(0.32, 0.17, 0.05), mouth='grin', brows=0.25, phones='gold', prop='lightstick', shell=False),
    'cortex': dict(color=(0.22, 0.62, 0.08), glow=(0.45, 1.0, 0.3), accent=(0.07, 0.22, 0.03), eyes='cartoon', iris=(0.16, 0.5, 0.12), mouth='flat', brows=-0.15, phones='gold', prop='tablet', shell=True, glasses=True),
    'bloop': dict(color=(0.86, 0.06, 0.04), glow=(1.0, 0.2, 0.15), accent=(0.3, 0.02, 0.02), eyes='cartoon', iris=(0.25, 0.12, 0.06), mouth='scream', brows=0.6, phones='red', prop='mallet', shell=False, tail=True, wide=True),
    'volt': dict(color=(0.95, 0.45, 0.04), glow=(1.0, 0.6, 0.2), accent=(0.4, 0.16, 0.02), eyes='cartoon', iris=(0.35, 0.18, 0.05), mouth='frown', brows=-0.7, phones='black', prop='walkie', shell=False, lids=0.35),
}
DEPT = {'lumo': 'sensor', 'zippy': 'illumination', 'cortex': 'processing', 'bloop': 'click', 'volt': 'communication'}


def make_bug(name, spec, worker=False, seed=0):
    """Build one creature. Returns (root, joints dict). Leaders ~1.0 tall; workers are built at
    the same size with a simpler kit and scaled down by the caller."""
    col = spec['color']
    armour = painted(col, wear=0.0 if worker else 1.0)
    accent = M('accent', spec['accent'], metal=0.5, rough=0.35, coat=0.4)
    glow = M('glow', spec['glow'], emit=spec['glow'], k=2.6 if not worker else 2.0)
    dark = GUNMETAL()
    root = joint(name, (0, 0, 0), None)
    J = {'root': root}
    # ---- legs and pelvis
    pelvis = J['pelvis'] = joint('pelvis', (0, 0, 0.27), root)
    sphere(0.12, (0, 0, 0), dark, pelvis, scale=(1.1, 0.9, 0.7))
    for side in (1, -1):
        hip = J[f'hip{side}'] = joint(f'hip{side}', (side * 0.1, 0, -0.02), pelvis)
        capsule(0.068, 0.15, (0, 0, -0.06), armour, hip)
        knee = J[f'knee{side}'] = joint(f'knee{side}', (0, 0, -0.13), hip)
        sphere(0.04, (0, 0, 0), dark, knee)
        torus(0.05, 0.012, (0, 0, -0.012), accent, knee)
        capsule(0.035, 0.12, (0, 0, -0.06), dark, knee)
        ank = J[f'ankle{side}'] = joint(f'ankle{side}', (0, 0, -0.11), knee)
        sphere(0.088, (0, -0.035, -0.02), armour, ank, scale=(1.0, 1.4, 0.62))
        box((0.12, 0.17, 0.02), (0, -0.03, -0.055), RUBBER(), ank, bevel=0.008)
    # ---- torso
    spine = J['spine'] = joint('spine', (0, 0, 0.06), pelvis)
    sphere(0.17, (0, 0, 0.13), dark, spine, scale=(1.0, 0.85, 1.0))
    sphere(0.175, (0, -0.012, 0.13), armour, spine, scale=(1.0, 0.82, 0.95))
    sphere(0.16, (0, -0.02, 0.02), armour, spine, scale=(1.12, 0.9, 0.8))
    for k in range(3):  # belly segments
        torus(0.135 - k * 0.018, 0.012, (0, -0.02, 0.05 - k * 0.035), accent, spine, rot=(math.radians(8), 0, 0))
    if not worker:
        # harness straps and a chest plate
        torus(0.19, 0.011, (0, 0, 0.16), M('strap', (0.12, 0.08, 0.05), rough=0.6), spine, rot=(math.radians(90), math.radians(35), 0))
        torus(0.19, 0.011, (0, 0, 0.16), M('strap', (0.12, 0.08, 0.05), rough=0.6), spine, rot=(math.radians(90), math.radians(-35), 0))
        cyl(0.045, 0.03, (0, -0.15, 0.15), dark, spine, rot=(math.radians(80), 0, 0))
        cyl(0.03, 0.032, (0, -0.152, 0.15), M('gauge', spec['glow'], emit=spec['glow'], k=1.6), spine, rot=(math.radians(80), 0, 0))
        for a in range(6):
            sphere(0.008, (math.cos(a * 1.047) * 0.06, -0.15, 0.15 + math.sin(a * 1.047) * 0.06), STEEL(), spine, seg=10)
    if spec.get('shell'):
        dome(0.2, (0, 0.09, 0.14), accent if name.startswith('lumo') else armour, spine, scale=(1.0, 0.75, 1.15), rot=(math.radians(-95), 0, 0), cut=0.05)
    if spec.get('tail'):
        curve_tube([(0, 0.13, -0.02), (0.03, 0.26, -0.06), (0.12, 0.3, -0.12), (0.16, 0.22, -0.16)], 0.025, armour, pelvis)
    chest = J['chest'] = joint('chest', (0, 0, 0.21), spine)
    # ---- arms
    for side in (1, -1):
        sh = J[f'shoulder{side}'] = joint(f'shoulder{side}', (side * 0.17, 0, 0.0), chest)
        sphere(0.065, (0, 0, 0), armour, sh, scale=(1.0, 1.0, 0.9))
        capsule(0.03, 0.12, (0, 0, -0.06), dark, sh)
        el = J[f'elbow{side}'] = joint(f'elbow{side}', (0, 0, -0.12), sh)
        sphere(0.035, (0, 0, 0), dark, el)
        torus(0.045, 0.01, (0, 0, -0.012), accent, el)
        capsule(0.045, 0.11, (0, 0, -0.055), armour, el)
        wr = J[f'wrist{side}'] = joint(f'wrist{side}', (0, 0, -0.11), el)
        sphere(0.045, (0, 0, -0.03), M('glove', (0.75, 0.78, 0.82) if not worker else spec['accent'], metal=0.6, rough=0.3), wr, scale=(1.0, 0.8, 1.0))
        for f in range(3):
            capsule(0.016, 0.06, ((f - 1) * 0.022, -0.015, -0.075), M('glove', (0.75, 0.78, 0.82) if not worker else spec['accent'], metal=0.6, rough=0.3), wr)
        capsule(0.016, 0.05, (side * -0.035, -0.03, -0.045), M('glove', (0.75, 0.78, 0.82) if not worker else spec['accent'], metal=0.6, rough=0.3), wr, rot=(0, side * 0.7, 0))
        J[f'hand{side}'] = joint(f'hand{side}', (0, -0.02, -0.07), wr)
    # ---- head
    neck = J['neck'] = joint('neck', (0, 0, 0.06), chest)
    capsule(0.05, 0.07, (0, 0, 0.0), dark, neck)
    head = J['head'] = joint('head', (0, 0, 0.05), neck)
    hc = Vector((0, 0, 0.24))  # head centre relative to the head joint
    HR = 0.3
    sphere(HR, hc, armour, head, scale=(1.06, 0.95, 0.92))
    dome(HR * 1.03, hc + Vector((0, 0.01, 0.02)), accent if worker else armour, head, scale=(1.06, 0.98, 0.95), cut=0.35)  # helmet cap
    if not worker:
        for a in range(7):
            ang = math.radians(-60 + a * 20)
            sphere(0.009, hc + Vector((math.sin(ang) * HR * 0.62, -0.02, HR * 0.62 + math.cos(ang) * HR * 0.35)), STEEL(), head, seg=10)
        torus(HR * 0.62, 0.014, hc + Vector((0, 0.0, HR * 0.86)), accent, head, rot=(0, math.radians(90), 0), arc=math.radians(150))  # crest ridge
    # eyes
    J['eyes'] = []
    J['lids'] = []
    for side in (1, -1):
        ex = hc + Vector((side * (0.125 if spec['eyes'] != 'camera' else 0.13), -HR * 0.8, -0.005))
        eye = joint(f'eye{side}', ex, head)
        if spec['eyes'] == 'camera':
            cyl(0.12, 0.07, (0, 0, 0), dark, eye, rot=(math.radians(90), 0, 0))
            torus(0.12, 0.02, (0, -0.036, 0), M('lensring', (0.55, 0.6, 0.68), metal=1.0, rough=0.2), eye, rot=(math.radians(90), 0, 0))
            sphere(0.105, (0, -0.03, 0), M('lensglass', (0.005, 0.01, 0.03), rough=0.02, coat=1.0), eye, scale=(1, 0.45, 1))
            sphere(0.045, (0, -0.072, -0.005), M('lensglow', (0.1, 0.4, 1.0), emit=(0.15, 0.55, 1.0), k=6), eye, scale=(1, 0.3, 1))
            sphere(0.016, (0.035, -0.08, 0.04), M('catch', (1, 1, 1), emit=(1, 1, 1), k=12), eye, seg=12)
            lid = joint(f'lid{side}', (0, 0, 0), eye)
        elif worker:
            er = 0.1
            sphere(er, (0, 0, 0), M('wlens', (0.01, 0.012, 0.016), rough=0.08, coat=1.0), eye, scale=(0.95, 0.7, 1.0))
            torus(er * 0.5, er * 0.12, (0, -er * 0.64, 0), M('wiris', spec['glow'], emit=spec['glow'], k=5), eye, rot=(math.radians(90), 0, 0))
            sphere(er * 0.14, (er * 0.3, -er * 0.66, er * 0.35), M('catch', (1, 1, 1), emit=(1, 1, 1), k=12), eye, seg=12)
            lid = joint(f'lid{side}', (0, 0, 0), eye)
        else:
            er = 0.115 if not spec.get('wide') else 0.128
            sphere(er, (0, 0, 0), M('sclera', (0.95, 0.95, 0.93), rough=0.12, coat=1.0), eye, scale=(0.95, 0.72, 1.05))
            iris = M('iris', spec.get('iris', (0.2, 0.1, 0.05)), rough=0.15, coat=1.0)
            sphere(er * 0.66, (0, -er * 0.5, -er * 0.02), iris, eye, scale=(1, 0.42, 1))
            sphere(er * 0.38, (0, -er * 0.62, -er * 0.02), PUPIL(), eye, scale=(1, 0.36, 1))
            sphere(er * 0.14, (er * 0.25, -er * 0.72, er * 0.28), M('catch', (1, 1, 1), emit=(1, 1, 1), k=12), eye, seg=12)
            sphere(er * 0.06, (-er * 0.2, -er * 0.72, -er * 0.22), M('catch', (1, 1, 1), emit=(1, 1, 1), k=12), eye, seg=10)
            # upper eyelid (rotates down to blink / squint)
            lid = joint(f'lid{side}', (0, 0, 0), eye)
            dome(er * 1.06, (0, 0, 0), armour, lid, scale=(0.97, 0.76, 1.07), rot=(math.radians(-15), 0, 0), cut=0.78)
            lid.rotation_euler = (math.radians(-55 * spec.get('lids', 0.0)) * -1, 0, 0)
            J['lids'].append(lid)
        J['eyes'].append(eye)
        # brow plate
        if not worker:
            if spec['eyes'] != 'camera':
                br = joint(f'brow{side}', hc + Vector((side * 0.125, -HR * 0.86, 0.155)), head)
                capsule(0.017, 0.12, (0, 0, 0), M('brow', [c * 0.35 for c in spec['color']], metal=0.3, rough=0.4), br, rot=(0, math.radians(90), 0))
                b = spec.get('brows', 0)
                br.rotation_euler = (0, side * b * 0.45, 0)
                br.location.z += b * 0.03
                J[f'brow{side}'] = br
    # mouth: a dark recess whose height = openness; teeth and tongue inside
    mj = J['mouth'] = joint('mouth', hc + Vector((0, -HR * 0.84, -0.135)), head)
    mtype = spec.get('mouth', 'flat')
    if worker:
        mtype = 'small'
    if mtype in ('grin', 'scream'):
        big = mtype == 'scream'
        sphere(0.085 if not big else 0.08, (0, 0, 0 if not big else 0.01), MOUTH(), mj, scale=(1.25, 0.42, 0.62) if not big else (0.95, 0.45, 1.25))
        box((0.12 if not big else 0.09, 0.012, 0.02), (0, -0.028, 0.035 if not big else 0.085), TEETH(), mj, bevel=0.006)
        sphere(0.05, (0, -0.018, -0.03 if not big else -0.06), TONGUE(), mj, scale=(1.1, 0.6, 0.5))
    elif mtype == 'frown':
        torus(0.06, 0.012, (0, 0, -0.03), MOUTH(), mj, rot=(math.radians(90), 0, 0), arc=math.radians(100))
    elif mtype == 'worried':
        torus(0.04, 0.01, (0, 0, 0.035), MOUTH(), mj, rot=(math.radians(-90), 0, 0), arc=math.radians(110))
    else:
        box((0.07 if mtype == 'flat' else 0.04, 0.012, 0.014), (0, 0, 0), MOUTH(), mj, bevel=0.005)
    # antennae with glowing tips
    J['antennae'] = []
    for side in (1, -1):
        a = joint(f'antenna{side}', hc + Vector((side * 0.07, 0.0, HR * 0.85)), head)
        curve_tube([(0, 0, 0), (side * 0.04, -0.02, 0.14), (side * 0.13, 0.0, 0.3), (side * 0.22, 0.02, 0.34)], 0.013, accent if worker else dark, a,
                   tip_r=0.03 if not worker else 0.025, tip_mat=glow)
        J['antennae'].append(a)
    # headphones / ear pieces
    if not worker:
        ph = spec.get('phones')
        pc = {'gold': M('gold', (1.0, 0.72, 0.3), metal=1, rough=0.25), 'red': M('redcup', (0.55, 0.03, 0.03), metal=0.4, rough=0.3, coat=0.5),
              'black': M('blackcup', (0.03, 0.03, 0.035), metal=0.3, rough=0.35), 'lens': dark}.get(ph, dark)
        for side in (1, -1):
            cyl(0.1, 0.075, hc + Vector((side * HR * 1.0, 0.02, 0.0)), pc, head, rot=(0, math.radians(90), 0))
            cyl(0.066, 0.08, hc + Vector((side * HR * 1.02, 0.02, 0.0)), dark, head, rot=(0, math.radians(90), 0))
        if ph != 'lens':
            torus(HR * 1.02, 0.016, hc + Vector((0, 0.03, 0.02)), pc if ph != 'gold' else dark, head, rot=(0, math.radians(90), 0), arc=math.radians(200))
        if spec['prop'] == 'walkie':  # headset microphone
            curve_tube([(-HR * 1.0, 0, -0.02), (-HR * 0.85, -0.12, -0.1), (-HR * 0.45, -0.22, -0.12)], 0.008, dark, head, tip_r=0.018, tip_mat=dark)
    if spec.get('glasses'):
        for side in (1, -1):
            c = hc + Vector((side * 0.125, -HR * 0.97, -0.005))
            for (w_, h_, dx, dz) in ((0.17, 0.03, 0, 0.075), (0.17, 0.024, 0, -0.075), (0.026, 0.15, 0.085, 0), (0.026, 0.15, -0.085, 0)):
                box((w_, 0.025, h_), c + Vector((dx, 0, dz)), GLASS_FRAME(), head, bevel=0.009)
            box((0.06, 0.02, 0.024), hc + Vector((side * 0.24, -HR * 0.78, 0.04)), GLASS_FRAME(), head, rot=(0, 0, side * 0.9), bevel=0.006)
        box((0.07, 0.02, 0.022), hc + Vector((0, -HR * 1.0, 0.03)), GLASS_FRAME(), head, bevel=0.006)
    J['spec'] = spec
    return root, J


# ------------------------------------------------------------------ props
def prop(kind, spec, parent):
    dark = GUNMETAL()
    parent = joint('propscale', (0, 0, 0), parent)
    parent.scale = (1.4, 1.4, 1.4)
    parent.rotation_euler = {'camera': (math.radians(90), 0, 0), 'scope': (math.radians(90), 0, 0), 'tablet': (math.radians(90), 0, 0)}.get(kind, (math.radians(180), 0, 0))
    if kind == 'camera':
        box((0.16, 0.1, 0.1), (0, -0.02, 0.0), M('cam', (0.02, 0.02, 0.025), metal=0.4, rough=0.3), parent, bevel=0.012)
        cyl(0.05, 0.1, (0, -0.11, 0.0), dark, parent, rot=(math.radians(90), 0, 0))
        torus(0.05, 0.008, (0, -0.16, 0.0), M('ring', spec['glow'], emit=spec['glow'], k=12), parent, rot=(math.radians(90), 0, 0))
        sphere(0.042, (0, -0.155, 0.0), M('lens', (0.02, 0.05, 0.12), rough=0.02, coat=1), parent, scale=(1, 0.35, 1))
    elif kind == 'scope':   # draft 3: a handheld monitor showing the sensor's live image (no camera, no shutter)
        box((0.2, 0.05, 0.15), (0, -0.02, 0.0), M('scopebody', (0.02, 0.02, 0.025), metal=0.4, rough=0.3), parent, bevel=0.018)
        box((0.165, 0.004, 0.115), (0, -0.047, 0.0), M('scopescreen', (0.55, 0.32, 0.12), emit=(0.85, 0.55, 0.25), k=3.0), parent)
        torus(0.012, 0.004, (0.07, -0.047, 0.065), M('ring', spec['glow'], emit=spec['glow'], k=12), parent, rot=(math.radians(90), 0, 0))
        cyl(0.012, 0.09, (-0.07, -0.02, 0.11), dark, parent)
    elif kind == 'lightstick':
        cyl(0.018, 0.08, (0, 0, -0.02), dark, parent)
        cyl(0.03, 0.24, (0, 0, 0.14), M('stick', (1.0, 0.8, 0.3), emit=(1.0, 0.7, 0.15), k=9), parent)
    elif kind == 'tablet':
        box((0.26, 0.012, 0.17), (0.06, -0.03, 0.0), M('tabframe', (0.05, 0.12, 0.16), metal=0.5, rough=0.3), parent, bevel=0.006)
        box((0.24, 0.004, 0.15), (0.06, -0.038, 0.0), M('screen', (0.05, 0.5, 0.9), emit=(0.05, 0.55, 1.0), k=2.2, alpha=0.9), parent)
    elif kind == 'mallet':
        cyl(0.012, 0.28, (0, 0, 0.1), M('wood', (0.35, 0.05, 0.04), rough=0.4), parent)
        cyl(0.04, 0.09, (0, 0, 0.25), M('malhead', (0.05, 0.05, 0.05), metal=0.3, rough=0.4), parent, rot=(0, math.radians(90), 0))
    elif kind == 'walkie':
        box((0.07, 0.04, 0.14), (0, 0, 0.04), M('walkie', (0.03, 0.03, 0.03), rough=0.4), parent, bevel=0.008)
        cyl(0.008, 0.12, (0.02, 0, 0.17), dark, parent)
        box((0.05, 0.004, 0.035), (0, -0.022, 0.07), M('wscreen', (0.4, 1.0, 0.5), emit=(0.4, 1.0, 0.5), k=4), parent)


def make_leader(name):
    spec = LEADERS[name]
    root, J = make_bug(name, spec)
    prop(spec['prop'], spec, J['hand1' if spec['prop'] in ('lightstick', 'mallet', 'walkie') else 'hand-1'])
    return root, J


def make_worker(dept_leader, seed=0):
    spec = dict(LEADERS[dept_leader])
    spec['shell'] = seed % 2 == 0
    spec['tail'] = False
    root, J = make_bug(f'{dept_leader}_w{seed}', spec, worker=True, seed=seed)
    return root, J


# ------------------------------------------------------------------ posing
def pose(J, p):
    """p: dict joint -> (rx, ry, rz) in radians (absolute local rotations); 'lift' raises the root."""
    for k, v in p.items():
        if k in J and hasattr(J[k], 'rotation_euler'):
            J[k].rotation_euler = v


# Joint conventions (character faces -Y; side 1 = the character's left, at +X):
#   shoulder rx < 0 swings the arm forward; ry < 0 raises the left arm sideways (ry > 0 the right)
#   elbow rx < 0 bends the forearm forward; elbow ry continues a sideways raise (lifts the forearm)
#   hip rx < 0 swings the leg forward; knee rx > 0 bends the shin back
D = math.radians
HOLD_FRONT = {'shoulder1': (D(-62), D(-12), 0), 'elbow1': (D(-55), 0, 0),
              'shoulder-1': (D(-62), D(12), 0), 'elbow-1': (D(-55), 0, 0)}
RAISE_RIGHT = {'shoulder1': (D(-25), D(-62), 0), 'elbow1': (D(0), D(-95), 0),
               'shoulder-1': (D(-18), D(22), 0), 'elbow-1': (D(-35), 0, 0)}
STANCE = {'hip1': (D(-6), D(-12), 0), 'knee1': (D(18), 0, 0), 'ankle1': (D(-12), D(12), 0),
          'hip-1': (D(-6), D(12), 0), 'knee-1': (D(18), 0, 0), 'ankle-1': (D(-12), D(-12), 0)}
