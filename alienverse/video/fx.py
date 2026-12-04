"""Visual-effects toolkit for the episode shots: fading particle materials,
spark / dust / debris bursts, shockwaves, scorch craters and rigid-body
explosions. All effects are physically simulated (Blender particles + Bullet
rigid bodies) and must be pre-stepped frame by frame before rendering."""
import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix

from alienverse.lib import common as C


def fx_coll():
    return C.collection("FX")


# ---------------------------------------------------------------- materials
def fade_emission(name, color, strength=20.0, power=1.5):
    """Emission that fades out over each particle's lifetime (Particle Info)."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt, L = m.node_tree.nodes, m.node_tree.links
    for n in list(nt):
        nt.remove(n)
    out = nt.new("ShaderNodeOutputMaterial")
    pi = nt.new("ShaderNodeParticleInfo")
    div = nt.new("ShaderNodeMath"); div.operation = 'DIVIDE'
    L.new(pi.outputs["Age"], div.inputs[0]); L.new(pi.outputs["Lifetime"], div.inputs[1])
    inv = nt.new("ShaderNodeMath"); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    L.new(div.outputs[0], inv.inputs[1])
    pw = nt.new("ShaderNodeMath"); pw.operation = 'POWER'; pw.inputs[1].default_value = power
    L.new(inv.outputs[0], pw.inputs[0])
    mul = nt.new("ShaderNodeMath"); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = strength
    L.new(pw.outputs[0], mul.inputs[0])
    em = nt.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*color, 1)
    L.new(mul.outputs[0], em.inputs["Strength"])
    L.new(em.outputs[0], out.inputs[0])
    return m


def fade_glow(name, color, strength=6.0, power=1.5):
    """Glowing particle that fades to transparent (not to black) over its lifetime,
    with soft edges; keeps a saturated colour at low strength."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt, L = m.node_tree.nodes, m.node_tree.links
    for n in list(nt):
        nt.remove(n)
    out = nt.new("ShaderNodeOutputMaterial")
    pi = nt.new("ShaderNodeParticleInfo")
    div = nt.new("ShaderNodeMath"); div.operation = 'DIVIDE'
    L.new(pi.outputs["Age"], div.inputs[0]); L.new(pi.outputs["Lifetime"], div.inputs[1])
    inv = nt.new("ShaderNodeMath"); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    inv.use_clamp = True
    L.new(div.outputs[0], inv.inputs[1])
    pw = nt.new("ShaderNodeMath"); pw.operation = 'POWER'; pw.inputs[1].default_value = power
    L.new(inv.outputs[0], pw.inputs[0])
    lw = nt.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.5
    edge = nt.new("ShaderNodeMath"); edge.operation = 'SUBTRACT'; edge.inputs[0].default_value = 1.0
    L.new(lw.outputs["Facing"], edge.inputs[1])
    a = nt.new("ShaderNodeMath"); a.operation = 'MULTIPLY'; a.use_clamp = True
    L.new(pw.outputs[0], a.inputs[0]); L.new(edge.outputs[0], a.inputs[1])
    em = nt.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*color, 1)
    em.inputs["Strength"].default_value = strength
    tr = nt.new("ShaderNodeBsdfTransparent")
    mix = nt.new("ShaderNodeMixShader")
    L.new(a.outputs[0], mix.inputs[0])
    L.new(tr.outputs[0], mix.inputs[1]); L.new(em.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], out.inputs[0])
    return m


def fade_smoke(name, color=(0.55, 0.50, 0.45), opacity=0.55):
    """Soft dust/smoke puff: diffuse + transparency, fading with particle age."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt, L = m.node_tree.nodes, m.node_tree.links
    for n in list(nt):
        nt.remove(n)
    out = nt.new("ShaderNodeOutputMaterial")
    pi = nt.new("ShaderNodeParticleInfo")
    div = nt.new("ShaderNodeMath"); div.operation = 'DIVIDE'
    L.new(pi.outputs["Age"], div.inputs[0]); L.new(pi.outputs["Lifetime"], div.inputs[1])
    inv = nt.new("ShaderNodeMath"); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    L.new(div.outputs[0], inv.inputs[1])
    # soft edges: facing ratio
    lw = nt.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.6
    edge = nt.new("ShaderNodeMath"); edge.operation = 'SUBTRACT'; edge.inputs[0].default_value = 1.0
    L.new(lw.outputs["Facing"], edge.inputs[1])
    a1 = nt.new("ShaderNodeMath"); a1.operation = 'MULTIPLY'
    L.new(inv.outputs[0], a1.inputs[0]); L.new(edge.outputs[0], a1.inputs[1])
    a2 = nt.new("ShaderNodeMath"); a2.operation = 'MULTIPLY'; a2.inputs[1].default_value = opacity
    L.new(a1.outputs[0], a2.inputs[0])
    dif = nt.new("ShaderNodeBsdfDiffuse"); dif.inputs["Color"].default_value = (*color, 1)
    tr = nt.new("ShaderNodeBsdfTransparent")
    mix = nt.new("ShaderNodeMixShader")
    L.new(a2.outputs[0], mix.inputs[0])
    L.new(tr.outputs[0], mix.inputs[1]); L.new(dif.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], out.inputs[0])
    return m


def keyed_emission(name, color, keys):
    """Emission material whose strength is keyframed: keys = [(frame, strength)]."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt, L = m.node_tree.nodes, m.node_tree.links
    for n in list(nt):
        nt.remove(n)
    out = nt.new("ShaderNodeOutputMaterial")
    em = nt.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*color, 1)
    tr = nt.new("ShaderNodeBsdfTransparent")
    add = nt.new("ShaderNodeAddShader")
    L.new(em.outputs[0], add.inputs[0]); L.new(tr.outputs[0], add.inputs[1])
    L.new(add.outputs[0], out.inputs[0])
    for f, s in keys:
        em.inputs["Strength"].default_value = s
        em.inputs["Strength"].keyframe_insert("default_value", frame=f)
    return m


# ---------------------------------------------------------------- instance meshes
def _unit_mesh(name, kind):
    o = bpy.data.objects.get(name)
    if o:
        return o
    bm = bmesh.new()
    if kind == "spark":
        bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=1.0)
        for v in bm.verts:
            v.co.x *= 4.0       # long along X -> aligned to velocity
    elif kind == "puff":
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    elif kind == "rock":
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
        rnd = random.Random(4)
        for v in bm.verts:
            v.co *= rnd.uniform(0.7, 1.2)
    o = C.mesh_from_bmesh(name, bm, C.collection("FXKit"))
    C.smooth(o)
    lc = bpy.context.view_layer.layer_collection.children.get("FXKit")
    if lc:
        lc.exclude = True
    return o


# ---------------------------------------------------------------- particle bursts
def burst(name, loc, frame, count, mat, kind="spark", lifetime=14, velocity=6.0, rand=0.6,
          size=0.01, size_rand=0.5, gravity=1.0, drag=0.0, duration=2, emitter_radius=0.15,
          parent=None, frame_end=None, rotation='VEL', damping=0.0, shape='sphere'):
    """Spherical burst of particles emitted from a small sphere at `loc`."""
    coll = fx_coll()
    bm = bmesh.new()
    if shape == 'disc':   # emits straight up (column / fountain)
        bmesh.ops.create_circle(bm, cap_ends=True, segments=24, radius=emitter_radius)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for f in bm.faces:
            if f.normal.z < 0:
                f.normal_flip()
    else:
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=emitter_radius)
    em = C.mesh_from_bmesh(name, bm, coll)
    em.location = loc
    if parent is not None:
        em.parent = parent
        em.location = (0, 0, 0)
    em.show_instancer_for_render = False
    mod = em.modifiers.new(name, 'PARTICLE_SYSTEM')
    ps = mod.particle_system
    ps.seed = abs(hash(name)) % 1000
    st = ps.settings
    st.type = 'EMITTER'
    st.count = count
    st.frame_start = frame
    st.frame_end = frame_end if frame_end is not None else frame + duration
    st.lifetime = lifetime
    st.lifetime_random = 0.5
    st.emit_from = 'FACE'
    st.use_emit_random = True
    st.normal_factor = velocity
    st.factor_random = velocity * rand
    st.physics_type = 'NEWTON'
    st.effector_weights.gravity = gravity
    st.drag_factor = drag
    st.damping = damping
    st.render_type = 'OBJECT'
    st.instance_object = _unit_mesh(f"FX_{kind}", kind)
    st.particle_size = size
    st.size_random = size_rand
    st.use_rotations = True
    st.rotation_mode = rotation
    if rotation != 'VEL':
        st.rotation_factor_random = 1.0
        st.phase_factor_random = 2.0
    _bind_material(st, mat, kind)
    st.display_method = 'DOT'
    return em


_KIND_MATS = {}


def _bind_material(st, mat, kind):
    """Each burst uses its own instance-object copy so materials don't clash."""
    base = st.instance_object
    key = (kind, mat.name)
    if key not in _KIND_MATS:
        dup = base.copy()
        dup.data = base.data.copy()
        dup.name = f"FX_{kind}_{mat.name}"
        C.collection("FXKit").objects.link(dup)
        dup.data.materials.clear()
        dup.data.materials.append(mat)
        _KIND_MATS[key] = dup
    st.instance_object = _KIND_MATS[key]


def add_collider(obj, damping=0.4, friction=0.6):
    m = obj.modifiers.new("Collision", 'COLLISION')
    obj.collision.damping_factor = damping
    obj.collision.friction_factor = friction
    obj.collision.use_particle_kill = False
    return m


# ---------------------------------------------------------------- shockwave, crater
def shockwave(loc, frame, radius=3.5, color=(0.55, 0.9, 1.0), frames=8, strength=60, ring=True,
              dome_strength=None):
    coll = fx_coll()
    ring_ob = None
    if ring:
        ring_ob = _ring(loc, frame, radius, color, frames, strength, coll)
    dome = C.uv_sphere("FlashDome", 1.0, loc=loc, coll=coll)
    dome.scale = (0.05,) * 3
    dome.keyframe_insert("scale", frame=frame)
    dome.scale = (radius * 0.45,) * 3
    dome.keyframe_insert("scale", frame=frame + 5)
    ds = dome_strength if dome_strength is not None else strength * 0.15
    C.assign(dome, keyed_emission("DomeMat", (0.85, 0.95, 1.0), [(frame - 1, 0), (frame, ds), (frame + 6, 0)]))
    dome.visible_shadow = False
    return ring_ob, dome


def _ring(loc, frame, radius, color, frames, strength, coll):
    ring = C.torus("Shockwave", 1.0, 0.06, loc=loc, coll=coll)
    ring.scale = (0.05, 0.05, 0.4)
    ring.keyframe_insert("scale", frame=frame)
    ring.scale = (radius, radius, 0.4)
    ring.keyframe_insert("scale", frame=frame + frames)
    C.assign(ring, keyed_emission("ShockMat", color, [(frame - 1, 0), (frame, strength), (frame + frames, 0)]))
    ring.visible_shadow = False
    return ring


def crater(loc, frame, radius=0.7, glow=(0.3, 0.85, 1.0)):
    coll = fx_coll()
    disc = C.cylinder("Scorch", radius, 0.01, loc=loc, seg=48, coll=coll)
    m = bpy.data.materials.new("ScorchMat")
    m.use_nodes = True
    nt, L = m.node_tree.nodes, m.node_tree.links
    b = nt["Principled BSDF"]
    tc = nt.new("ShaderNodeTexCoord")
    grad = nt.new("ShaderNodeTexGradient"); grad.gradient_type = 'SPHERICAL'
    mp = nt.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / radius,) * 3
    L.new(tc.outputs["Object"], mp.inputs["Vector"]); L.new(mp.outputs[0], grad.inputs["Vector"])
    nz = nt.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 6
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    vo = nt.new("ShaderNodeTexVoronoi"); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs["Scale"].default_value = 5
    L.new(tc.outputs["Object"], vo.inputs["Vector"])
    crack = nt.new("ShaderNodeMapRange")
    crack.inputs["From Min"].default_value = 0.0; crack.inputs["From Max"].default_value = 0.04
    crack.inputs["To Min"].default_value = 1.0; crack.inputs["To Max"].default_value = 0.0
    L.new(vo.outputs["Distance"], crack.inputs["Value"])
    mulg = nt.new("ShaderNodeMath"); mulg.operation = 'MULTIPLY'
    L.new(crack.outputs[0], mulg.inputs[0]); L.new(grad.outputs["Fac"], mulg.inputs[1])
    glow_k = nt.new("ShaderNodeMath"); glow_k.operation = 'MULTIPLY'
    L.new(mulg.outputs[0], glow_k.inputs[0])
    for f, s in ((frame, 25), (frame + 20, 8), (frame + 40, 4)):
        glow_k.inputs[1].default_value = s
        glow_k.inputs[1].keyframe_insert("default_value", frame=f)
    b.inputs["Emission Color"].default_value = (*glow, 1)
    L.new(glow_k.outputs[0], b.inputs["Emission Strength"])
    ramp = nt.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.02, 0.015, 0.01, 1)
    ramp.color_ramp.elements[1].color = (0.12, 0.09, 0.07, 1)
    L.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    L.new(ramp.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.95
    # alpha: fade the scorch edge into the ground
    inv = nt.new("ShaderNodeMath"); inv.operation = 'GREATER_THAN'; inv.inputs[1].default_value = 0.02
    L.new(grad.outputs["Fac"], inv.inputs[0])
    L.new(grad.outputs["Fac"], b.inputs["Alpha"])
    C.assign(disc, m)
    for f, v in ((frame - 1, True), (frame, False)):
        disc.hide_render = v
        disc.keyframe_insert("hide_render", frame=f)
    return disc


def flash_light(loc, frame, energy=60000, color=(0.6, 0.9, 1.0), decay=10, radius=1.0):
    ld = bpy.data.lights.new("ImpactFlash", 'POINT')
    ld.color = color
    ld.shadow_soft_size = radius
    o = bpy.data.objects.new("ImpactFlash", ld)
    fx_coll().objects.link(o)
    o.location = loc
    for f, e in ((frame - 1, 0), (frame, energy), (frame + 2, energy * 0.5), (frame + decay, energy * 0.05),
                 (frame + decay * 3, 0)):
        ld.energy = e
        ld.keyframe_insert("energy", frame=f)
    return o


# ---------------------------------------------------------------- rigid bodies
def ensure_rigid_world(scene, frame_end):
    if scene.rigidbody_world is None:
        bpy.ops.rigidbody.world_add()
    rw = scene.rigidbody_world
    rw.point_cache.frame_start = 1
    rw.point_cache.frame_end = frame_end
    rw.substeps_per_frame = 12
    rw.solver_iterations = 20
    return rw


def _select_only(objs):
    for o in list(bpy.context.view_layer.objects.selected):
        if o is not None:
            o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]


def make_active(objs, frame_release, shape='SPHERE', mass=0.15, friction=0.6, bounce=0.35):
    """Objects stay put (kinematic) until frame_release, then fall under physics."""
    if not objs:
        return
    for o in objs:
        if o.parent is not None:
            mw = o.matrix_world.copy()
            o.parent = None
            o.matrix_world = mw
    _select_only(objs)
    bpy.ops.rigidbody.objects_add(type='ACTIVE')
    for o in objs:
        rb = o.rigid_body
        rb.collision_shape = shape
        rb.mass = mass
        rb.friction = friction
        rb.restitution = bounce
        rb.linear_damping = 0.05
        rb.angular_damping = 0.1
        rb.use_margin = True
        rb.collision_margin = 0.002
        rb.kinematic = True
        o.keyframe_insert("rigid_body.kinematic", frame=1)
        o.keyframe_insert("rigid_body.kinematic", frame=frame_release - 1)
        rb.kinematic = False
        o.keyframe_insert("rigid_body.kinematic", frame=frame_release)


def make_passive(objs, shape='BOX', friction=0.7, bounce=0.3):
    _select_only(objs)
    bpy.ops.rigidbody.objects_add(type='PASSIVE')
    for o in objs:
        o.rigid_body.collision_shape = shape
        o.rigid_body.friction = friction
        o.rigid_body.restitution = bounce


def blast_field(loc, frame, strength=80.0, radius=3.0, frames=2):
    """Short radial push that throws active rigid bodies (and particles) outward."""
    bpy.ops.object.effector_add(type='FORCE', location=loc)
    f = bpy.context.object
    f.name = "BlastField"
    fs = f.field
    fs.shape = 'POINT'
    fs.falloff_type = 'SPHERE'
    fs.falloff_power = 1.0
    fs.use_max_distance = True
    fs.distance_max = radius
    for fr, s in ((frame - 1, 0), (frame, strength), (frame + frames - 1, strength), (frame + frames, 0)):
        fs.strength = s
        f.keyframe_insert("field.strength", frame=fr)
    fc = f.animation_data.action
    try:
        curves = fc.fcurves
    except AttributeError:
        curves = [c for layer in fc.layers for strip in layer.strips for bag in strip.channelbags
                  for c in bag.fcurves]
    for c in curves:
        for k in c.keyframe_points:
            k.interpolation = 'CONSTANT'
    return f


def prestep(scene, frame_end):
    """Simulate all physics in order so every frame can be rendered (or resumed)."""
    for f in range(scene.frame_start, frame_end + 1):
        scene.frame_set(f)
    scene.frame_set(scene.frame_start)
