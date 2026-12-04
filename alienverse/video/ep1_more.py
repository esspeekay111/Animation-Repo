"""Episode 1, shots 4-14 (shot 15 reuses shot 1 reversed in the edit).

    python3 alienverse/video/ep1_more.py --shot 4 --out frames [--start --end] [--still F] [--preview]

Shots where Lumi moves rebuild her SDF body every frame from a time-varying
pose (anim.Rebuilder) and are rendered frame by frame (resumable). Shots with
a static pose build her once and only keyframe the mouth / wink.
"""
import os, sys, math, random
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)
import bpy
from mathutils import Vector, Euler, Matrix
from alienverse.lib import common as C
from alienverse.lib import character as CH
from alienverse.lib import vehicles as V
from alienverse.lib.astro import build_astronaut, set_visor
from alienverse.video import fx
from alienverse.video import anim as A
from alienverse.video.ep1_shots import vertical, key, ease, aim_camera, make_orb, fly, find

SHOT_FPS = {4: 24, 5: 12, 6: 24, 7: 12, 8: 12, 9: 12, 10: 12, 11: 24, 12: 12, 13: 12, 14: 12}
AUD = lambda n: os.path.join(REPO, "audio", n)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
IMPACT = Vector((-1.45, 0.05, 0.0))
LUMI_CRATER, LUMI_CRATER_RZ = Vector((-0.6, 0.08, 0)), math.radians(-76)


# ---------------------------------------------------------------- helpers
def drop_collection(name):
    c = bpy.data.collections.get(name)
    if c:
        for o in list(c.all_objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.context.view_layer.update()


def shake(cam, f0, f1, amp=0.03, seed=1):
    """Add decaying camera shake ON TOP of the camera's existing animation."""
    scene = bpy.context.scene
    base = []
    for f in range(f0, f1 + 1):
        scene.frame_set(f)
        base.append((f, cam.location.copy(), cam.rotation_euler.copy()))
    rnd = random.Random(seed)
    for f, loc, rot in base:
        decay = 1 - (f - f0) / max(1, (f1 - f0))
        cam.location = loc + Vector([rnd.uniform(-1, 1) * amp * decay for _ in range(3)])
        cam.rotation_euler = Euler([rot[i] + rnd.uniform(-1, 1) * amp * 0.5 * decay for i in range(3)])
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)
    scene.frame_set(1)


def drop_named(prefix):
    for o in list(bpy.data.objects):
        if o.name.startswith(prefix):
            bpy.data.objects.remove(o, do_unlink=True)
    bpy.context.view_layer.update()


def linear(obj):
    ease(obj, 'LINEAR')


def frames_for(shot):
    return 48 if SHOT_FPS[shot] == 24 else 24


def setup(scene, shot, preview, samples=28):
    vertical(scene, preview, samples=samples, fps=SHOT_FPS[shot], frames=frames_for(shot))


def focus_empty(name="Focus"):
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    return e


def lumi_static(pose, location, rot_z, coll_name="Lumi", wink=False, voxel=0.0022, parent=None):
    coll = C.collection(coll_name)
    root, sk = CH.build_character(pose, name="Lumi", location=tuple(location), rot_z=rot_z, coll=coll,
                                  voxel=voxel, wink=wink)
    if parent is not None:
        root.parent = parent
        root.matrix_parent_inverse = Matrix.Identity(4)
    bpy.context.view_layer.update()
    return root, sk


def head_of(root):
    return next(c for c in root.children if c.name.endswith("_Head"))


def key_wink(root, side, frames_closed):
    """Keyframe a wink (eye squash + highlight hide) for a statically built character."""
    head = head_of(root)
    sgn = 1 if side == "L" else -1
    eyes = [c for c in head.children if c.name.startswith(f"Eye_{side}")]
    hls = [c for c in head.children if c.name.startswith("EyeHL") and c.matrix_local.translation.x * sgn > 0]
    f0, f1 = frames_closed
    for e in eyes:
        s0, l0 = e.scale.copy(), e.location.copy()
        s1 = Vector((s0[0] * 0.95, s0[1] * 1.15, s0[2] * 0.16))
        l1 = l0 + Vector((0, -0.002, -0.010))
        for f, s, l in ((f0 - 2, s0, l0), (f0, s1, l1), (f1, s1, l1), (f1 + 2, s0, l0)):
            e.scale, e.location = s, l
            e.keyframe_insert("scale", frame=f)
            e.keyframe_insert("location", frame=f)
    for h in hls:
        for f, v in ((1, False), (f0 - 1, False), (f0, True), (f1 + 1, True), (f1 + 2, False)):
            h.hide_render = v
            h.keyframe_insert("hide_render", frame=f)


def emission_keyed(mat_name, color, keys, base_strength=1.0):
    m = bpy.data.materials.new(mat_name)
    m.use_nodes = True
    nt, L = m.node_tree.nodes, m.node_tree.links
    for n in list(nt):
        nt.remove(n)
    out = nt.new("ShaderNodeOutputMaterial")
    em = nt.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1)
    L.new(em.outputs[0], out.inputs[0])
    for f, v in keys:
        em.inputs["Strength"].default_value = v * base_strength
        em.inputs["Strength"].keyframe_insert("default_value", frame=f)
    return m


def text_obj(name, body, size, loc, rot, mat, coll=None):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body
    cu.size = size
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    cu.extrude = 0.002
    if os.path.exists(FONT):
        cu.font = bpy.data.fonts.load(FONT, check_existing=True)
    o = bpy.data.objects.new(name, cu)
    (coll or C.collection("FX")).objects.link(o)
    o.location = loc
    o.rotation_euler = rot
    C.assign(o, mat)
    return o


def cyan_trail(orb, f0, f1, scale=1.0, count=600, smoke=120, color=(0.45, 0.85, 1.0), strength=25,
               smoke_color=(0.45, 0.55, 0.70)):
    default = color == (0.45, 0.85, 1.0)
    glow = fx.fade_emission("TrailGlow", color, strength=strength) if default else \
        fx.fade_glow("TrailGlowCyan", color, strength=strength)
    fx.burst("TrailSparkles", (0, 0, 0), f0, count, glow, kind="puff", lifetime=10, velocity=0.4 * scale,
             rand=1.0, size=0.10 * scale, size_rand=0.6, gravity=0.0, drag=0.5, parent=orb, frame_end=f1,
             emitter_radius=0.3 * scale, rotation='NOR')
    if smoke:
        sm = fx.fade_smoke("TrailSmoke" if default else "TrailSmokeCyan", smoke_color, opacity=0.28)
        fx.burst("TrailSmoke", (0, 0, 0), f0, smoke, sm, kind="puff", lifetime=30, velocity=0.25 * scale, rand=1.0,
                 size=0.35 * scale, size_rand=0.6, gravity=-0.02, drag=0.6, parent=orb, frame_end=f1,
                 emitter_radius=0.3 * scale, rotation='NOR')


def cyan_orb_look(orb, light=140):
    """Restyle the shot-3 orb as a saturated cyan glowing ball: low emission strengths
    (strong emission goes white under AgX), white-hot centre fading to cyan, additive halo,
    and a gentle light that does not bleach the ground."""
    for c in orb.children:
        if c.type == 'MESH' and c.name.startswith("OrbCore"):
            # white-hot centre fading to saturated cyan at the rim, so it reads as a glowing ball
            nt, L = c.active_material.node_tree.nodes, c.active_material.node_tree.links
            em = next(n for n in nt if n.type == 'EMISSION')
            lw = nt.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.4
            mix = nt.new("ShaderNodeMix"); mix.data_type = 'RGBA'
            L.new(lw.outputs["Facing"], mix.inputs[0])
            mix.inputs[6].default_value = (0.55, 0.93, 1.0, 1)
            mix.inputs[7].default_value = (0.0, 0.55, 1.0, 1)
            L.new(mix.outputs[2], em.inputs["Color"])
            inv = nt.new("ShaderNodeMath"); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
            L.new(lw.outputs["Facing"], inv.inputs[1])
            ma = nt.new("ShaderNodeMath"); ma.operation = 'MULTIPLY_ADD'
            ma.inputs[1].default_value = 3.0; ma.inputs[2].default_value = 1.4
            L.new(inv.outputs[0], ma.inputs[0])
            L.new(ma.outputs[0], em.inputs["Strength"])
        if c.type == 'MESH' and c.name.startswith("OrbHalo"):
            # additive glow shell (the default one is opaque in the middle and hides the core)
            nt, L = c.active_material.node_tree.nodes, c.active_material.node_tree.links
            em = next(n for n in nt if n.type == 'EMISSION')
            tr = next(n for n in nt if n.type == 'BSDF_TRANSPARENT')
            lw = next(n for n in nt if n.type == 'LAYER_WEIGHT')
            out = next(n for n in nt if n.type == 'OUTPUT_MATERIAL')
            em.inputs["Color"].default_value = (0.1, 0.7, 1.0, 1)
            inv = nt.new("ShaderNodeMath"); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
            L.new(lw.outputs["Facing"], inv.inputs[1])
            mul = nt.new("ShaderNodeMath"); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 1.8
            L.new(inv.outputs[0], mul.inputs[0])
            L.new(mul.outputs[0], em.inputs["Strength"])
            add = nt.new("ShaderNodeAddShader")
            L.new(tr.outputs[0], add.inputs[0]); L.new(em.outputs[0], add.inputs[1])
            L.new(add.outputs[0], out.inputs[0])
        if c.type == 'LIGHT':
            # this close to the stones a strong light bleaches them white: keep it gentle and cyan
            c.data.energy = light
            c.data.color = (0.1, 0.75, 1.0)
            c.data.shadow_soft_size = 0.05


# ---------------------------------------------------------------- market (after the crash)
def frozen_market(preview):
    """The shot-3 market with the physics result frozen at its last frame."""
    from alienverse.video.ep1_shots import shot3
    scene = shot3(preview)
    fx.prestep(scene, 48)
    scene.frame_set(48)
    dg = bpy.context.evaluated_depsgraph_get()
    rb = [o for o in scene.objects if o.rigid_body is not None]
    mats = {o.name: o.evaluated_get(dg).matrix_world.copy() for o in rb}
    fxc = bpy.data.collections["FX"]
    for o in list(scene.objects):
        in_fx = fxc in o.users_collection
        if (in_fx and any(m.type == 'PARTICLE_SYSTEM' for m in o.modifiers)) or \
                o.name.startswith(("BlastField", "FlashDome", "Shockwave", "ImpactFlash")):
            bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.rigidbody.world_remove()
    for name, M in mats.items():
        o = bpy.data.objects.get(name)
        if o is not None:
            o.animation_data_clear()
            o.matrix_world = M
    for o in scene.objects:
        o.animation_data_clear()
    for m in bpy.data.materials:
        if m.node_tree and m.node_tree.animation_data:
            m.node_tree.animation_data_clear()
    for d in list(bpy.data.lights) + list(bpy.data.cameras):
        d.animation_data_clear()
    drop_collection("Zuri")
    scene.frame_set(1)
    orb = bpy.data.objects["Orb"]
    # lingering smoke from the crater + energy glints around the orb
    sm = fx.fade_smoke("CraterSmoke", (0.30, 0.29, 0.30), opacity=0.22)
    fx.burst("CraterSmoke", IMPACT + Vector((0, 0, 0.05)), 1, 70, sm, kind="puff", lifetime=40, velocity=0.35,
             rand=0.6, size=0.28, size_rand=0.5, gravity=-0.04, drag=0.6, frame_end=48, emitter_radius=0.35,
             rotation='NOR')
    gl = fx.fade_emission("OrbGlints", (0.5, 0.9, 1.0), strength=40)
    fx.burst("OrbGlints", orb.matrix_world.translation, 1, 160, gl, kind="puff", lifetime=14, velocity=0.6,
             rand=0.8, size=0.012, size_rand=0.5, gravity=-0.08, frame_end=48, emitter_radius=0.1, rotation='NOR')
    return scene, orb, mats


SKID = {
    "pelvis_loc": (0, 0.03, 0.57),
    "spine": (-4, 0, 0), "chest": (6, 0, 0), "neck": (4, 0, 0), "head": (16, 0, 0),
    "hip_L": (-38, -6, 0), "knee_L": (42, 0, 0), "ankle_L": (-6, 0, 0),
    "hip_R": (22, -4, 0), "knee_R": (24, 0, 0),
    "shoulder_L": (0, 28, -18), "elbow_L": (0, 0, -30), "shoulder_R": (0, 28, -18), "elbow_R": (0, 0, -30),
    "hand_L": "open", "hand_R": "open",
}

RECOIL = {
    "pelvis_loc": (0, 0.08, 0.56),
    "spine": (-14, 0, 0), "chest": (-6, 0, 0), "head": (-12, 0, 0),
    "hip_L": (-14, -5, 0), "knee_L": (26, 0, 0), "hip_R": (6, -4, 0), "knee_R": (18, 0, 0),
    "ik_L": dict(target=("head", (0.11, -0.17, 0.04)), pole=(0.8, 0.2, -0.6), hand_dir=(-0.3, 0.1, 1.0),
                 palm=(0, -1, 0.2)),
    "ik_R": dict(target=("head", (0.11, -0.17, 0.04)), pole=(0.8, 0.2, -0.6), hand_dir=(-0.3, 0.1, 1.0),
                 palm=(0, -1, 0.2)),
    "hand_L": "open", "hand_R": "open",
}


def shot4(preview=False):
    """Low angle in the wrecked market: Lumi sprints right-to-left through the
    scattered fruit toward the glowing crater while apples start to float."""
    scene, orb, mats = frozen_market(preview)
    setup(scene, 4, preview)
    cam = scene.camera
    cam.data.dof.use_dof = True
    foc = focus_empty()
    cam.data.dof.focus_object = foc
    cam.data.dof.aperture_fstop = 3.2
    aim_camera(cam, 1, Vector((0.75, -3.05, 0.42)), Vector((1.2, -0.2, 0.62)), lens=24)
    aim_camera(cam, 30, Vector((0.45, -2.9, 0.44)), Vector((-0.4, -0.05, 0.62)), lens=24)
    aim_camera(cam, 48, Vector((0.35, -2.8, 0.45)), Vector((-0.75, 0.0, 0.58)), lens=25)
    ease(cam)
    # floating apples near the crater
    rnd = random.Random(4)
    apples = [bpy.data.objects[n] for n in mats if n.split("_i")[0] in ("Apple", "GreenApple", "Orange")]
    apples = [o for o in apples if (o.matrix_world.translation - IMPACT).length < 2.2]
    rnd.shuffle(apples)
    for i, o in enumerate(apples[:9]):
        base = o.location.copy()
        r0 = o.rotation_euler.copy()
        delay = rnd.randint(1, 18)
        rise = rnd.uniform(0.35, 0.9)
        for f in range(1, 49, 3):
            t = max(0.0, (f - delay) / (48 - delay))
            o.location = base + Vector((0.05 * math.sin(f * 0.2 + i), 0, rise * A.smooth(t)))
            o.rotation_euler = (r0[0] + 0.9 * t, r0[1] + 0.5 * t, r0[2] + 1.2 * t)
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
    # Lumi's path: run in from the right, skid to a stop at the crater's edge
    p0, p1 = Vector((2.55, -0.25, 0)), Vector((-0.55, 0.05, 0))
    rz = math.radians(-76)

    def pos(f):
        if f <= 26:
            u = (f - 1) / 25 * 0.78
        else:
            u = 0.78 + 0.22 * A.smooth((f - 26) / 12)
        return p0.lerp(p1, min(1.0, u))

    rb = A.Rebuilder("Lumi", voxel=0.0026)

    def per_frame(f):
        if f <= 28:
            pose = A.run_pose(0.4 * f, lean=14)
        else:
            pose = A.lerp_pose(A.run_pose(0.4 * 28, lean=14), SKID, A.smooth((f - 28) / 8))
        loc = pos(f)
        rb.build(pose, loc, rz)
        foc.location = loc + Vector((0, 0, 0.9))
    return scene, per_frame


def shot5(preview=False):
    """Crater close-up: the orb pulses and knocks three times from inside;
    Lumi crouches at the edge and whispers '...Hello?'."""
    scene, orb, mats = frozen_market(preview)
    drop_named("CraterSmoke")   # the camera sits right at the crater here: keep the lens clear
    setup(scene, 5, preview)
    cam = scene.camera
    lumi_loc, rz = LUMI_CRATER, LUMI_CRATER_RZ
    root, sk = lumi_static(A.CROUCH, lumi_loc, rz)
    A.key_mouth(root, A.Talk(AUD("ep1_l03_hello.mp3"), 1.0), 12, 24)
    cam.data.dof.use_dof = True
    cam.data.dof.focus_object = head_of(root)
    cam.data.dof.aperture_fstop = 4.0
    # camera pulled back and a bit higher: the orb sits small in the lower third,
    # Lumi crouches behind it, both readable
    aim_camera(cam, 1, Vector((-2.6, -0.78, 0.52)), Vector((-0.95, 0.05, 0.40)), lens=28)
    aim_camera(cam, 24, Vector((-2.48, -0.70, 0.50)), Vector((-0.92, 0.05, 0.44)), lens=31)
    ease(cam)
    orb.scale = (0.55,) * 3
    cyan_orb_look(orb, light=140)
    # three knocks: orb jolts, light spikes, a little ring and dust puff
    core = [c for c in orb.children if c.type == 'LIGHT'][0]
    base_loc = orb.location.copy()
    e0 = core.data.energy
    for f in range(1, 25):
        core.data.energy = e0 * (1.0 + 0.25 * math.sin(f * 0.9))
        core.data.keyframe_insert("energy", frame=f)
    for i, fk in enumerate((3, 6, 9)):
        for f, dz, e in ((fk - 1, 0.0, 1.0), (fk, 0.035, 3.0), (fk + 1, -0.01, 1.6), (fk + 2, 0.0, 1.0)):
            orb.location = base_loc + Vector((0, 0, dz))
            orb.keyframe_insert("location", frame=f)
            core.data.energy = e0 * e
            core.data.keyframe_insert("energy", frame=f)
        fx._ring(base_loc + Vector((0, 0, 0.02)), fk, 0.9, (0.5, 0.9, 1.0), 3, 25, C.collection("FX"))
        dust = fx.fade_smoke("KnockDust", (0.40, 0.35, 0.30), opacity=0.2)
        fx.burst(f"KnockDust{i}", base_loc, fk, 10, dust, kind="puff", lifetime=8, velocity=0.5, rand=0.5,
                 size=0.04, size_rand=0.5, gravity=-0.02, drag=1.0, duration=1, emitter_radius=0.12, rotation='NOR')
    return scene, None


def shot6(preview=False):
    """RE-HOOK: the orb blasts off into the sky. Lumi is thrown back, then
    reaches up after it: 'HEY! Come back!'. Camera whips up with the orb."""
    scene, orb, mats = frozen_market(preview)
    setup(scene, 6, preview)
    cam = scene.camera
    BL = 8
    lumi_loc, rz = LUMI_CRATER, LUMI_CRATER_RZ
    start = orb.location.copy()
    up = [(BL, start), (BL + 2, start + Vector((0.05, -0.05, 0.7))), (BL + 4, start + Vector((0.12, -0.15, 3.0))),
          (BL + 6, start + Vector((0.2, -0.3, 7.5))), (BL + 9, start + Vector((0.3, -0.5, 16))),
          (BL + 14, start + Vector((0.5, -0.8, 40)))]
    for f in (1, BL - 1):
        orb.keyframe_insert("location", frame=f)
    for f, s in ((1, 0.55), (BL - 1, 0.8), (BL, 1.0)):
        orb.scale = (s,) * 3
        orb.keyframe_insert("scale", frame=f)
    fly(orb, up)
    for c in orb.children:
        if c.name.startswith("OrbTrail"):
            c.hide_render = True
    # same cyan orb as the shot-5 close-up; the light only swells once it is off the ground
    cyan_orb_look(orb, light=140)
    ol = next(c for c in orb.children if c.type == 'LIGHT')
    for f, e in ((1, 140), (BL - 1, 160), (BL, 1500), (BL + 4, 700)):
        ol.data.energy = e
        ol.data.keyframe_insert("energy", frame=f)
    cyan_trail(orb, BL, BL + 14, scale=0.8, count=700, smoke=150, color=(0.1, 0.72, 1.0), strength=7,
               smoke_color=(0.35, 0.62, 0.88))
    fx.flash_light(start + Vector((0.3, -0.6, 0.6)), BL, energy=9000, decay=5, radius=0.6)
    fx.shockwave(start + Vector((0, 0, 0.04)), BL, radius=3.5, frames=8, strength=14)
    dust = fx.fade_smoke("BlastDust", (0.36, 0.31, 0.26), opacity=0.35)
    fx.burst("BlastDust", start + Vector((0, 0, 0.05)), BL, 60, dust, kind="puff", lifetime=30, velocity=2.4,
             rand=0.6, size=0.16, size_rand=0.5, gravity=-0.03, drag=1.1, duration=2, rotation='NOR')
    hot = fx.fade_emission("SparkCyan", (0.45, 0.85, 1.0), strength=60)
    fx.burst("BlastSparks", start + Vector((0, 0, 0.1)), BL, 220, hot, kind="spark", lifetime=16, velocity=6,
             rand=0.6, size=0.010, gravity=1.0)
    # camera low behind Lumi, whips up after the orb
    cam.data.dof.use_dof = False
    aim_camera(cam, 1, Vector((0.55, -0.55, 0.40)), Vector((-1.45, 0.1, 0.45)), lens=21)
    aim_camera(cam, BL, Vector((0.55, -0.55, 0.40)), Vector((-1.45, 0.1, 0.6)), lens=21)
    aim_camera(cam, BL + 7, Vector((0.62, -0.6, 0.38)), Vector((-1.05, -0.15, 3.4)), lens=19)
    aim_camera(cam, 48, Vector((0.66, -0.62, 0.38)), Vector((-0.92, -0.1, 3.0)), lens=19)
    ease(cam)
    shake(cam, BL, BL + 12, amp=0.05, seed=6)
    talk = A.Talk(AUD("ep1_l04_comeback.mp3"), 0.45)
    rb = A.Rebuilder("Lumi", voxel=0.0026)
    cache = {}

    def pose_at(f):
        if f < BL:
            return A.CROUCH, 0
        if f <= BL + 4:
            return A.lerp_pose(A.CROUCH, RECOIL, A.smooth((f - BL) / 4)), 1
        if f <= BL + 12:
            return A.lerp_pose(RECOIL, A.REACH_UP, A.smooth((f - BL - 4) / 8)), 2
        return A.REACH_UP, 3

    def per_frame(f):
        pose, phase = pose_at(f)
        k = f if phase in (1, 2) else phase
        if cache.get("k") != k:
            rb.build(pose, lumi_loc, rz)
            cache["k"] = k
        A.mouth_open(rb.root, talk.amount((f - 1) / 24))
    return scene, per_frame


# ---------------------------------------------------------------- farm
def shot7(preview=False):
    """Farm: the orb streaks low over the corn - stalks whip around in a spiral
    and the windmill spins backwards. Caption: IT WENT THIS WAY."""
    from alienverse.scenes import s04_farm as S
    scene = S.build(preview=preview)
    drop_collection("Zuri")
    setup(scene, 7, preview)
    cam = scene.camera
    cam.data.dof.use_dof = False
    aim_camera(cam, 1, Vector((0.35, -2.2, 1.25)), Vector((1.2, 8.0, 2.2)), lens=19)
    aim_camera(cam, 10, Vector((0.32, -2.1, 1.25)), Vector((-1.0, 8.0, 2.4)), lens=19)
    aim_camera(cam, 24, Vector((0.2, -1.9, 1.3)), Vector((-3.6, 10.0, 3.6)), lens=19)
    ease(cam)
    shake(cam, 7, 14, amp=0.035, seed=7)
    orb, light, trail = make_orb(0.32, intensity=1.0)
    trail.hide_render = True
    cyan_orb_look(orb, light=1200)
    path = [(1, Vector((10.5, -0.5, 3.2))), (4, Vector((5.5, 1.0, 1.75))), (8, Vector((1.5, 2.6, 1.6))),
            (12, Vector((-2.6, 4.2, 1.7))), (16, Vector((-5.4, 8.5, 3.4))), (20, Vector((-7.2, 15.0, 7.0))),
            (24, Vector((-9.5, 22.0, 11.0)))]
    fly(orb, path)
    linear(orb)
    cyan_trail(orb, 1, 24, scale=1.2, count=900, smoke=160, color=(0.1, 0.72, 1.0), strength=7, smoke_color=(0.35, 0.62, 0.88))
    # orb positions on half frames for the corn wave
    samples = []
    for i in range(0, 49):
        f = 1 + i * 0.5
        scene.frame_set(int(f), subframe=f - int(f))
        samples.append((f, orb.matrix_world.translation.copy()))
    scene.frame_set(1)
    corn = [o for o in bpy.data.objects if o.parent is not None and o.parent.name in ("CornL", "CornR")
            and o.name.startswith("Corn") and o.type == 'MESH' and "_" not in o.name]
    nk = 0
    for o in corn:
        wp = o.parent.matrix_world @ o.location
        top = wp + Vector((0, 0, 1.2))
        fc, dmin, pc = min(((f, (p - top).length, p) for f, p in samples), key=lambda t: t[1])
        amp = 0.8 * math.exp(-(dmin / 3.0) ** 2)
        if amp < 0.03:
            continue
        d = Vector((wp.x - pc.x, wp.y - pc.y, 0))
        if d.length < 1e-3:
            d = Vector((1, 0, 0))
        d.normalize()
        d = Matrix.Rotation(math.radians(40), 3, 'Z') @ d
        axis = Vector((0, 0, 1)).cross(d).normalized()
        R0 = o.rotation_euler.to_matrix()
        prev = o.rotation_euler.copy()
        for f in range(1, 25):
            t = f - fc
            if t < -1.5:
                th, sw = 0.0, 0.0
            elif t < 0:
                th, sw = amp * 0.4 * (t + 1.5) / 1.5, 0.0
            else:
                th = amp * (0.4 + 0.6 * (1 - math.exp(-t / 0.8))) * math.exp(-t / 9) * (1 + 0.3 * math.cos(t * 1.1))
                sw = amp * 1.6 * (1 - math.exp(-t / 2.5))
            R = Matrix.Rotation(th, 3, axis) @ Matrix.Rotation(sw, 3, 'Z') @ R0
            o.rotation_euler = R.to_euler('XYZ', prev)
            prev = o.rotation_euler.copy()
            o.keyframe_insert("rotation_euler", frame=f)
        nk += 1
    print("corn animated:", nk, "of", len(corn))
    # windmill: lazy spin, stalls as the orb passes, then whirls backwards
    rotor = bpy.data.objects["Windmill_rotor"]
    ry = rotor.rotation_euler[1]
    for f in range(1, 25):
        if f <= 12:
            ry += 0.10
        elif f <= 15:
            ry += 0.10 * (15 - f) / 3
        else:
            ry -= min(0.75, 0.15 * (f - 15))
        rotor.rotation_euler[1] = ry
        rotor.keyframe_insert("rotation_euler", frame=f)
    linear(rotor)
    # leaves ripped off the corn follow the orb
    leaf_m = C.principled("FlyLeaf", (0.20, 0.50, 0.06), rough=0.5)
    fx.burst("CornBits", (0, 0, 0), 4, 220, leaf_m, kind="rock", lifetime=20, velocity=1.6, rand=0.8,
             size=0.025, size_rand=0.5, gravity=0.4, drag=0.5, parent=orb, frame_end=14, emitter_radius=0.6,
             rotation='GLOB_Z')
    return scene, None


# ---------------------------------------------------------------- park
def shot8(preview=False):
    """Park: the empty swings are still swinging wildly; a villager kid points
    at the orb's trail in the sky: 'It went to the city!'"""
    from alienverse.scenes import s06_park as S
    scene = S.build(preview=preview)
    drop_collection("Zuri")
    drop_collection("KidSwing")
    setup(scene, 8, preview)
    cam = scene.camera
    # swings: pivot each seat + chains about the top bar
    sw = bpy.data.objects["Swings"]
    sw.rotation_euler = (0, 0, math.radians(78))
    sw.location = (-2.2, 3.6, 0)
    bpy.context.view_layer.update()
    seats = sorted([o for o in sw.children if o.name.startswith("Swings_seat")], key=lambda o: o.location.x)
    chains = [o for o in sw.children if o.name.startswith("Swings_chain")]
    for i, seat in enumerate(seats):
        piv = bpy.data.objects.new(f"SwingPivot{i}", None)
        C.collection("Set").objects.link(piv)
        piv.parent = sw
        piv.location = (seat.location.x, 0, 2.3)
        bpy.context.view_layer.update()
        mine = [seat] + [c for c in chains if abs(c.data.splines[0].bezier_points[0].co.x - seat.location.x) < 0.3]
        for o in mine:
            mw = o.matrix_world.copy()
            o.parent = piv
            o.matrix_world = mw
        amp, ph = (0.75, 0.0) if i == 0 else (0.55, 2.2)
        for f in range(1, 25):
            piv.rotation_euler = (amp * math.sin(2 * math.pi * f / 15 + ph) * (1 - 0.15 * f / 24), 0, 0)
            piv.keyframe_insert("rotation_euler", frame=f)
    kid, ksk = CH.villager("Kid", A.POINT_UP, (0.45, 0.6, 0), rot_z=math.radians(-20), variant="teal", scale=0.78,
                           voxel=0.0024)
    bpy.context.view_layer.update()
    A.key_mouth(kid, A.Talk(AUD("ep1_k01_city.mp3"), 0.3), 12, 24)
    # the orb, far away, still streaking toward the city on the horizon
    orb, light, trail = make_orb(0.6, intensity=1.2)
    trail.hide_render = True
    fly(orb, [(1, Vector((-6, 20, 14))), (24, Vector((-22, 70, 22)))])
    linear(orb)
    cyan_trail(orb, 1, 24, scale=2.0, count=500, smoke=0)
    cam.data.dof.use_dof = True
    cam.data.dof.focus_object = head_of(kid)
    cam.data.dof.aperture_fstop = 3.5
    aim_camera(cam, 1, Vector((1.05, -0.95, 0.72)), Vector((-0.45, 3.5, 1.75)), lens=24)
    aim_camera(cam, 24, Vector((0.98, -0.82, 0.74)), Vector((-0.55, 3.5, 1.9)), lens=25)
    ease(cam)
    return scene, None


# ---------------------------------------------------------------- lab
def shot9(preview=False):
    """Lab: the scanner screams NOT FROM OUR PLANET in flashing red behind a
    shocked Lumi: 'An alien... from ANOTHER planet?!'"""
    from alienverse.scenes import s10_lab as S
    scene = S.build(preview=preview)
    drop_collection("Zuri")
    setup(scene, 9, preview)
    cam = scene.camera
    root, sk = lumi_static(A.SHOCKED, (0.2, 0.45, 0), math.radians(-6))
    A.key_mouth(root, A.Talk(AUD("ep1_l05_alien.mp3"), 0.0), 12, 24)
    fx_c = C.collection("FX")
    flash = [(f, (1.0 if (f // 3) % 2 == 0 else 0.25)) for f in range(1, 26)]
    panel = C.cube("AlertPanel", (1.9, 0.04, 1.05), loc=(0.05, 2.25, 1.78), coll=fx_c)
    C.assign(panel, emission_keyed("AlertRed", (1.0, 0.06, 0.04), flash, base_strength=2.2))
    inner = C.cube("AlertInner", (1.78, 0.01, 0.93), loc=(0.05, 2.225, 1.78), coll=fx_c)
    C.assign(inner, C.principled("AlertGlass", (0.03, 0.0, 0.0), rough=0.2, emission=(0.25, 0.0, 0.0), emit_strength=1))
    white = C.emission_mat("AlertText", (1.0, 0.95, 0.9), 6)
    yellow = emission_keyed("AlertYellow", (1.0, 0.8, 0.1), flash, base_strength=8)
    rot = (math.pi / 2, 0, 0)
    text_obj("AlertTitle", "⚠ ALERT ⚠", 0.16, (0.05, 2.21, 2.12), rot, yellow, fx_c)
    text_obj("AlertMsg1", "NOT FROM", 0.2, (0.05, 2.21, 1.86), rot, white, fx_c)
    text_obj("AlertMsg2", "OUR PLANET", 0.2, (0.05, 2.21, 1.62), rot, white, fx_c)
    # scanned orb icon
    ring = C.torus("ScanRing", 0.13, 0.01, loc=(-0.62, 2.21, 1.45), coll=fx_c)
    ring.rotation_euler = rot
    C.assign(ring, C.emission_mat("ScanCyan", (0.4, 0.9, 1.0), 10))
    dot = C.uv_sphere("ScanDot", 0.06, loc=(-0.62, 2.20, 1.45), coll=fx_c)
    C.assign(dot, C.emission_mat("ScanCyan", (0.4, 0.9, 1.0), 10))
    ld = bpy.data.lights.new("AlarmRed", 'POINT')
    ld.color = (1.0, 0.1, 0.05)
    ld.shadow_soft_size = 0.5
    alarm = bpy.data.objects.new("AlarmRed", ld)
    fx_c.objects.link(alarm)
    alarm.location = (0.05, 1.7, 1.9)
    for f, v in flash:
        ld.energy = 260 * v
        ld.keyframe_insert("energy", frame=f)
    cam.data.dof.use_dof = True
    cam.data.dof.focus_object = head_of(root)
    cam.data.dof.aperture_fstop = 2.6
    aim_camera(cam, 1, Vector((0.62, -1.55, 1.22)), Vector((0.12, 1.0, 1.32)), lens=27)
    aim_camera(cam, 24, Vector((0.55, -1.2, 1.2)), Vector((0.12, 1.0, 1.3)), lens=29)
    ease(cam)
    shake(cam, 1, 6, amp=0.012, seed=9)
    return scene, None


# ---------------------------------------------------------------- garage
def car_with_lumi(coll_name="Car", loc=(0, 0, 0), rot_z=0.0, wink=False):
    coll = C.collection(coll_name)
    car = V.hover_car("HoverCar", coll)
    car.location = loc
    car.rotation_euler = (0, 0, rot_z)
    bpy.context.view_layer.update()
    root, sk = lumi_static(A.DRIVE, (0, 0.12, 0.14), 0.0, coll_name="Lumi", wink=wink, parent=car)
    bpy.context.view_layer.update()
    cL, _, _ = CH.hand_frame(root, sk, "L")
    cR, _, _ = CH.hand_frame(root, sk, "R")
    mid = (cL + cR) / 2
    inv = car.matrix_world.inverted()
    lc = inv @ mid
    wheel = V.steering_wheel("Wheel", coll, lc + Vector((0, -0.02, 0)), (0, 0.55, 0.85), radius=0.10)
    wheel.parent = car
    return car, root, sk


def shot10(preview=False):
    """Garage: Lumi in her hover car winks - 'Let's go!' - and the car lifts off."""
    from alienverse.scenes import s09_garage as S
    scene = S.build(preview=preview)
    drop_collection("Zuri")
    setup(scene, 10, preview)
    cam = scene.camera
    car, root, sk = car_with_lumi(loc=(0.35, 0.95, 0.0), rot_z=math.radians(28))
    key_wink(root, "R", (6, 10))
    A.key_mouth(root, A.Talk(AUD("ep1_l06_letsgo.mp3"), 0.6), 12, 24)
    for f, z, rx in ((1, 0.0, 0.0), (12, 0.0, 0.0), (16, 0.22, math.radians(5)), (24, 0.75, math.radians(9))):
        car.location = (0.35, 0.95, z)
        car.rotation_euler = (rx, 0, math.radians(28))
        car.keyframe_insert("location", frame=f)
        car.keyframe_insert("rotation_euler", frame=f)
    glow = bpy.data.materials["HoverGlow"].node_tree.nodes["Emission"].inputs["Strength"]
    for f, v in ((1, 6), (11, 6), (14, 30), (24, 40)):
        glow.default_value = v
        glow.keyframe_insert("default_value", frame=f)
    dust = fx.fade_smoke("LiftDust", (0.5, 0.5, 0.55), opacity=0.3)
    fx.burst("LiftDust", (0.35, 0.95, 0.05), 12, 70, dust, kind="puff", lifetime=16, velocity=1.6, rand=0.5,
             size=0.12, size_rand=0.5, gravity=-0.02, drag=1.2, frame_end=20, emitter_radius=0.6,
             rotation='NOR', shape='disc')
    cam.data.dof.use_dof = True
    cam.data.dof.focus_object = head_of(root)
    cam.data.dof.aperture_fstop = 2.8
    aim_camera(cam, 1, Vector((1.2, -0.45, 1.75)), Vector((0.32, 1.0, 1.0)), lens=31)
    aim_camera(cam, 12, Vector((1.15, -0.35, 1.75)), Vector((0.32, 1.0, 1.05)), lens=33)
    aim_camera(cam, 24, Vector((1.2, -0.5, 1.85)), Vector((0.32, 1.0, 1.55)), lens=30)
    ease(cam)
    shake(cam, 13, 24, amp=0.01, seed=10)
    return scene, None


# ---------------------------------------------------------------- beach
def shot11(preview=False):
    """The hover car rockets low over the sea after the orb, kicking up spray."""
    from alienverse.scenes import s07_beach as S
    scene = S.build(preview=preview)
    drop_collection("Zuri")
    bpy.data.objects["Sea"].location.y = 400 + 5.0
    setup(scene, 11, preview)
    cam = scene.camera
    car, root, sk = car_with_lumi()
    car.scale = (1, 1, 1)
    a, b = Vector((-19.0, 20.0, 1.4)), Vector((12.0, 9.3, 1.0))
    d = (b - a).normalized()
    rz = math.atan2(d.x, -d.y)   # car nose (-Y) along the flight direction
    for f in range(1, 49, 3):
        t = (f - 1) / 47
        p = a.lerp(b, t) + Vector((0, 0, 0.06 * math.sin(f * 0.5)))
        car.location = p
        car.rotation_euler = (math.radians(-4), math.radians(-10), rz)
        car.keyframe_insert("location", frame=f)
        car.keyframe_insert("rotation_euler", frame=f)
    car.location = b
    car.keyframe_insert("location", frame=48)
    linear(car)
    orb, light, trail = make_orb(0.45, intensity=1.2)
    trail.hide_render = True
    cyan_orb_look(orb, light=1500)
    fly(orb, [(1, a + d * 12 + Vector((0, 0, 1.0))), (48, b + d * 16 + Vector((0, 0, 1.6)))])
    linear(orb)
    cyan_trail(orb, 1, 48, scale=1.4, count=900, smoke=0, color=(0.1, 0.72, 1.0), strength=7, smoke_color=(0.35, 0.62, 0.88))
    # spray: rooster tail behind the car + droplets, emitted at the water line
    sp = bpy.data.objects.new("SprayAnchor", None)
    C.collection("FX").objects.link(sp)
    sp.parent = car
    sp.location = (0, 0.9, -1.0)
    mist = fx.fade_smoke("SprayMist", (0.92, 0.95, 1.0), opacity=0.55)
    fx.burst("SprayMist", (0, 0, 0), 1, 1400, mist, kind="puff", lifetime=18, velocity=2.4, rand=0.7, size=0.26,
             size_rand=0.6, gravity=0.6, drag=0.7, parent=sp, frame_end=48, emitter_radius=0.35, rotation='NOR',
             shape='disc')
    cam.data.dof.use_dof = False
    cl = Vector((2.0, 3.9, 1.05))
    for f in range(1, 49, 2):
        t = (f - 1) / 47
        tgt = a.lerp(b, min(1.0, t + 0.04)) + Vector((0, 0, 0.5))
        aim_camera(cam, f, cl, tgt, lens=24)
    linear(cam)
    return scene, None


# ---------------------------------------------------------------- city / pod
POD_LOC = Vector((0.05, 4.0, 1.55))


def city_with_pod(preview, keep_lumi=True):
    from alienverse.scenes import s08_city as S
    scene = S.build(preview=preview)
    if not keep_lumi:
        drop_collection("Zuri")
    coll = C.collection("Pod")
    root, hinge, bottom, inner_em, inner, plight = V.pod("Pod", coll)
    root.location = POD_LOC
    root.rotation_euler = (0, 0, math.radians(16))
    inner.location = (0, 0, -0.18)
    return scene, root, hinge, inner_em, plight


def shot12(preview=False):
    """City deck at sunset: the glowing orb swoops in and stops by the tallest
    tower, right in front of Lumi - then it starts to open. DON'T BLINK..."""
    scene, pod, hinge, inner_em, plight = city_with_pod(preview)
    setup(scene, 12, preview)
    cam = scene.camera
    # arrival path, then a gentle hover bob
    pts = [(1, Vector((-22, 70, 26))), (5, Vector((-7, 22, 8))), (9, POD_LOC + Vector((0, 0.6, 0.25))),
           (11, POD_LOC)]
    for f, p in pts:
        pod.location = p
        pod.keyframe_insert("location", frame=f)
    for f in range(13, 25, 3):
        pod.location = POD_LOC + Vector((0, 0, 0.03 * math.sin(f * 0.7)))
        pod.keyframe_insert("location", frame=f)
    orb, light, trail = make_orb(0.30, intensity=1.0)
    trail.hide_render = True
    cyan_orb_look(orb, light=0)
    orb.parent = pod
    orb.location = (0, 0, 0)
    core = next(c for c in orb.children if c.name.startswith("OrbCore"))
    halo = next(c for c in orb.children if c.name.startswith("OrbHalo"))
    for f, v in ((1, False), (11, False), (12, True)):
        core.hide_render = v
        core.keyframe_insert("hide_render", frame=f)
    for f, s in ((1, 1.0), (11, 1.0), (14, 0.0)):
        halo.scale = (max(s, 0.001),) * 3
        halo.keyframe_insert("scale", frame=f)
        light.data.energy = 1500 * s
        light.data.keyframe_insert("energy", frame=f)
    cyan_trail(orb, 1, 10, scale=1.0, count=500, smoke=0, color=(0.1, 0.72, 1.0), strength=7, smoke_color=(0.35, 0.62, 0.88))
    for f, a, e, w in ((1, 0, 0, 0), (14, 0, 0, 0), (16, -0.12, 6, 60), (24, -1.0, 45, 500)):
        hinge.rotation_euler = (a, 0, 0)
        hinge.keyframe_insert("rotation_euler", frame=f)
        inner_em.inputs["Strength"].default_value = e
        inner_em.inputs["Strength"].keyframe_insert("default_value", frame=f)
        plight.energy = w
        plight.keyframe_insert("energy", frame=f)
    cam.data.dof.use_dof = True
    cam.data.dof.focus_object = pod
    cam.data.dof.aperture_fstop = 4.0
    aim_camera(cam, 1, Vector((1.7, -0.35, 1.3)), Vector((-1.5, 12, 4.0)), lens=30)
    aim_camera(cam, 11, Vector((1.65, -0.25, 1.28)), POD_LOC + Vector((0, 0, 0.1)), lens=32)
    aim_camera(cam, 24, Vector((1.55, 0.0, 1.3)), POD_LOC + Vector((0, 0, 0.1)), lens=36)
    ease(cam)
    shake(cam, 10, 14, amp=0.01, seed=12)
    return scene, None


def pod_open(hinge, inner_em, plight, angle=-1.75, strength=30, watts=350):
    hinge.rotation_euler = (angle, 0, 0)
    inner_em.inputs["Strength"].default_value = strength
    plight.energy = watts


def shot13(preview=False):
    """Close-up: out of the blinding light, a tiny gloved hand reaches out."""
    scene, pod, hinge, inner_em, plight = city_with_pod(preview, keep_lumi=False)
    setup(scene, 13, preview)
    pod_open(hinge, inner_em, plight)
    for f, e, w in ((1, 60, 700), (8, 30, 380), (24, 9, 140)):
        inner_em.inputs["Strength"].default_value = e
        inner_em.inputs["Strength"].keyframe_insert("default_value", frame=f)
        plight.energy = w
        plight.keyframe_insert("energy", frame=f)
    astro, piv = build_astronaut(C.collection("Astro"), reach=True)
    astro.parent = pod
    for f, z, y in ((1, -0.30, 0.0), (6, -0.24, -0.02), (16, -0.135, -0.05), (24, -0.12, -0.06)):
        astro.location = (0, y, z)
        astro.keyframe_insert("location", frame=f)
    # back light glow volume around the opening
    bpy.context.view_layer.update()
    pw = pod.matrix_world.translation
    cam = scene.camera
    cam.data.dof.use_dof = True
    glove = [o for o in bpy.data.objects if o.name.startswith("AstroGlove")]
    cam.data.dof.focus_object = max(glove, key=lambda o: o.matrix_world.translation.z)
    cam.data.dof.aperture_fstop = 2.2
    aim_camera(cam, 1, pw + Vector((0.25, -0.95, 0.12)), pw + Vector((0.0, 0, 0.0)), lens=50)
    aim_camera(cam, 24, pw + Vector((0.2, -0.8, 0.1)), pw + Vector((-0.02, 0, 0.02)), lens=52)
    ease(cam)
    C.area_light("FaceKey", tuple(pw + Vector((0.6, -1.0, 0.5))), tuple(pw), energy=18, size=0.6,
                 color=(1.0, 0.85, 0.7))
    return scene, None


def shot14(preview=False):
    """CLIFFHANGER: the gold visor lifts - a tiny HUMAN astronaut smiles back."""
    scene, pod, hinge, inner_em, plight = city_with_pod(preview, keep_lumi=False)
    setup(scene, 14, preview)
    pod_open(hinge, inner_em, plight, strength=5, watts=80)
    astro, piv = build_astronaut(C.collection("Astro"), reach=False)
    astro.parent = pod
    astro.location = (0, -0.06, -0.13)
    for f, v in ((1, 0.0), (5, 0.0), (14, 1.0), (24, 1.0)):
        set_visor(piv, v)
        piv.keyframe_insert("rotation_euler", frame=f)
    bpy.context.view_layer.update()
    head = astro.matrix_world @ Vector((0, -0.004, 0.272))
    cam = scene.camera
    cam.data.dof.use_dof = True
    cam.data.dof.focus_object = next(o for o in bpy.data.objects if o.name.startswith("HumanHead"))
    cam.data.dof.aperture_fstop = 2.0
    d = (pod.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized()
    aim_camera(cam, 1, head + d * 0.75 + Vector((0.05, 0, 0.12)), head + Vector((0, 0, -0.03)), lens=50)
    aim_camera(cam, 24, head + d * 0.58 + Vector((0.04, 0, 0.08)), head + Vector((0, 0, -0.01)), lens=52)
    ease(cam)
    C.area_light("FaceKey", tuple(head + d * 0.8 + Vector((0.5, 0, 0.4))), tuple(head), energy=10, size=0.5,
                 color=(1.0, 0.88, 0.75))
    C.area_light("FaceFill", tuple(head + d * 0.8 + Vector((-0.5, 0, 0.1))), tuple(head), energy=4, size=0.6,
                 color=(0.7, 0.85, 1.0))
    return scene, None


SHOTS = {4: shot4, 5: shot5, 6: shot6, 7: shot7, 8: shot8, 9: shot9, 10: shot10, 11: shot11,
         12: shot12, 13: shot13, 14: shot14}


def render_frame(scene, path):
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    a = sys.argv
    shot = int(a[a.index("--shot") + 1])
    out = os.path.abspath(a[a.index("--out") + 1] if "--out" in a else "frames")
    preview = "--preview" in a
    scene, per_frame = SHOTS[shot](preview)
    if "--start" in a:
        scene.frame_start = int(a[a.index("--start") + 1])
    if "--end" in a:
        scene.frame_end = int(a[a.index("--end") + 1])
    os.makedirs(out, exist_ok=True)
    first, last = scene.frame_start, scene.frame_end
    scene.frame_start = 1
    fx.prestep(scene, last)          # particles must be simulated in order
    scene.frame_start = first
    if "--still" in a:
        frames = [int(x) for x in a[a.index("--still") + 1].split(",")]
        for f in frames:
            scene.frame_set(f)
            if per_frame:
                per_frame(f)
            render_frame(scene, os.path.join(out, f"shot{shot:02d}_check_{f:03d}.png"))
    else:
        for f in range(first, last + 1):
            path = os.path.join(out, f"shot{shot:02d}_{f:04d}.png")
            if os.path.exists(path) and os.path.getsize(path) > 0:
                continue
            scene.frame_set(f)
            if per_frame:
                per_frame(f)
            render_frame(scene, path)
            print(f"SHOT{shot} frame {f} done", flush=True)
