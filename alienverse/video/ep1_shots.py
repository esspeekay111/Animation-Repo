"""Episode 1 "Something Fell on Alien Village" — animated shots (vertical 9:16).

Each shot is 2 s. Calm shots: 24 frames at 12 fps ("on twos"); action/physics shots:
48 frames at 24 fps for smooth, realistic motion. The edit outputs 24 fps.

    python3 alienverse/video/ep1_shots.py --shot 1 --out frames [--start 1 --end 24] [--preview]
"""
import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import bpy
from mathutils import Vector, Euler
from alienverse.lib import common as C
from alienverse.video import fx

FPS = 12
SHOT_FRAMES = 24
SHOT_FPS = {1: 12, 2: 24, 3: 24}


# ---------------------------------------------------------------- helpers
def vertical(scene, preview=False, samples=28, fps=FPS, frames=SHOT_FRAMES):
    scene.render.resolution_x, scene.render.resolution_y = 720, 1280
    scene.render.resolution_percentage = 50 if preview else 100
    scene.cycles.samples = 12 if preview else samples
    scene.cycles.adaptive_threshold = 0.03
    scene.render.fps = fps
    scene.frame_start, scene.frame_end = 1, frames
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.25 if fps == 12 else 0.5
    scene.camera.data.sensor_fit = 'VERTICAL'
    scene.camera.data.sensor_height = 36


def key(obj, frame, **props):
    for k, v in props.items():
        setattr(obj, k, v)
        obj.keyframe_insert(data_path=k, frame=frame)


def ease(obj, mode='BEZIER'):
    ad = obj.animation_data
    if ad and ad.action:
        try:
            fcs = ad.action.fcurves
        except AttributeError:   # Blender 5 layered actions
            fcs = [fc for layer in ad.action.layers for strip in layer.strips
                   for bag in strip.channelbags for fc in bag.fcurves]
        for fc in fcs:
            for kp in fc.keyframe_points:
                kp.interpolation = mode


def aim_camera(cam, frame, loc, target, lens=None):
    cam.location = loc
    C.look_at(cam, target)
    cam.keyframe_insert("location", frame=frame)
    cam.keyframe_insert("rotation_euler", frame=frame)
    if lens:
        cam.data.lens = lens
        cam.data.keyframe_insert("lens", frame=frame)


def shake(cam, f0, f1, amp=0.03, seed=1):
    rnd = random.Random(seed)
    base_loc = cam.location.copy()
    base_rot = cam.rotation_euler.copy()
    for f in range(f0, f1 + 1):
        decay = 1 - (f - f0) / max(1, (f1 - f0))
        cam.location = base_loc + Vector([rnd.uniform(-1, 1) * amp * decay for _ in range(3)])
        cam.rotation_euler = Euler([base_rot[i] + rnd.uniform(-1, 1) * amp * 0.5 * decay for i in range(3)])
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)
    cam.location, cam.rotation_euler = base_loc, base_rot


def make_orb(radius=0.35, color=(0.35, 0.85, 1.0), intensity=1.0, halo_color=None):
    coll = C.collection("FX")
    root = bpy.data.objects.new("Orb", None)
    coll.objects.link(root)
    core = C.uv_sphere("OrbCore", radius, coll=coll)
    C.assign(core, C.emission_mat(f"OrbCoreMat{intensity}", (0.85, 0.97, 1.0), 40.0 * intensity))
    core.parent = root
    halo = C.uv_sphere("OrbHalo", radius * 1.9, coll=coll)
    m = bpy.data.materials.new("OrbHaloMat")
    m.use_nodes = True
    nt, L = m.node_tree.nodes, m.node_tree.links
    for n in list(nt):
        nt.remove(n)
    out = nt.new("ShaderNodeOutputMaterial")
    em = nt.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*(halo_color or color), 1)
    em.inputs["Strength"].default_value = 12 * intensity
    tr = nt.new("ShaderNodeBsdfTransparent")
    lw = nt.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.55
    mix = nt.new("ShaderNodeMixShader")
    L.new(lw.outputs["Facing"], mix.inputs[0])
    L.new(em.outputs[0], mix.inputs[1]); L.new(tr.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], out.inputs[0])
    halo.data.materials.append(m)
    halo.parent = root
    halo.visible_shadow = False
    # no motion blur on the head: a blurred glowing sphere smears into a "hammer" bar;
    # the particle trail provides the streak instead
    for o in (core, halo):
        o.cycles.use_motion_blur = False
    ld = bpy.data.lights.new("OrbLight", 'POINT')
    ld.energy = 4000 * intensity
    ld.color = color
    ld.shadow_soft_size = radius
    light = bpy.data.objects.new("OrbLight", ld)
    coll.objects.link(light)
    light.parent = root
    # comet trail (cone pointing back along local -Y)
    trail = C.cylinder("OrbTrail", radius * 1.6, radius * 18, seg=24, r2=0.0, cap=False, coll=coll)
    trail.rotation_euler = (math.pi / 2, 0, 0)
    trail.location = (0, radius * 9, 0)
    tm = bpy.data.materials.new("OrbTrailMat")
    tm.use_nodes = True
    nt, L = tm.node_tree.nodes, tm.node_tree.links
    for n in list(nt):
        nt.remove(n)
    out = nt.new("ShaderNodeOutputMaterial")
    em = nt.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*color, 1)
    em.inputs["Strength"].default_value = 8
    tr = nt.new("ShaderNodeBsdfTransparent")
    tc = nt.new("ShaderNodeTexCoord")
    sep = nt.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Generated"], sep.inputs[0])
    mix = nt.new("ShaderNodeMixShader")
    L.new(sep.outputs["Z"], mix.inputs[0])          # fades toward the tail
    L.new(em.outputs[0], mix.inputs[1]); L.new(tr.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], out.inputs[0])
    trail.data.materials.append(tm)
    trail.visible_shadow = False
    trail.parent = root
    return root, light, trail


def fly(orb, frames_points):
    """Keyframe orb positions and point its trail opposite to the motion."""
    for i, (f, p) in enumerate(frames_points):
        orb.location = p
        nxt = frames_points[min(i + 1, len(frames_points) - 1)][1]
        prv = frames_points[max(i - 1, 0)][1]
        d = Vector(nxt) - Vector(prv)
        if d.length > 1e-6:
            orb.rotation_euler = (-d).to_track_quat('Y', 'Z').to_euler()
        orb.keyframe_insert("location", frame=f)
        orb.keyframe_insert("rotation_euler", frame=f)


def flash(f_hit, loc, energy=30000, color=(0.6, 0.9, 1.0)):
    ld = bpy.data.lights.new("Flash", 'POINT')
    ld.color = color
    ld.shadow_soft_size = 1.0
    o = bpy.data.objects.new("Flash", ld)
    C.collection("FX").objects.link(o)
    o.location = loc
    for f, e in ((f_hit - 1, 0), (f_hit, energy), (f_hit + 3, energy * 0.25), (f_hit + 7, 0)):
        ld.energy = e
        ld.keyframe_insert("energy", frame=f)
    return o


def find(prefix, coll_name=None):
    objs = bpy.data.collections[coll_name].all_objects if coll_name else bpy.data.objects
    return [o for o in objs if o.name.startswith(prefix)]


# ---------------------------------------------------------------- shots
def shot1(preview=False):
    """Extreme close-up: the orb's streak reflects in Lumi's eye, BOOM."""
    from alienverse.scenes import s01_village_street as S
    scene = S.build(preview=preview)
    cam = scene.camera
    eye = sorted(find("Eye_R", "Zuri"), key=lambda o: o.name)[0]
    head = find("Zuri_Head")[0]
    bpy.context.view_layer.update()
    e = eye.matrix_world.translation.copy()
    R = head.matrix_world.to_3x3().normalized()
    fwd, up, side = R @ Vector((0, -1, 0)), R @ Vector((0, 0, 1)), R @ Vector((1, 0, 0))
    vertical(scene, preview)
    cam.data.dof.use_dof = True
    cam.data.dof.focus_object = eye
    cam.data.dof.aperture_fstop = 2.0
    aim_camera(cam, 1, e + fwd * 0.45 + up * 0.02 + side * 0.04, e + side * 0.03, lens=55)
    aim_camera(cam, 14, e + fwd * 0.32 + up * 0.02 + side * 0.03, e + side * 0.02)
    ease(cam)
    shake(cam, 14, 24, amp=0.006)
    # eye widens just before the boom
    s0 = eye.scale.copy()
    key(eye, 1, scale=s0)
    key(eye, 8, scale=s0)
    key(eye, 12, scale=(s0[0] * 1.06, s0[1], s0[2] * 1.14))
    # orb streaks across the sky behind the camera (seen as a reflection)
    orb, light, trail = make_orb(0.5, intensity=1.5)
    bpy.context.scene.frame_set(8)
    cdir = (cam.matrix_world.translation - e).normalized()
    cside = cdir.cross(Vector((0, 0, 1))).normalized()
    base = e + cdir * 2.5 + Vector((0, 0, 0.3))
    fly(orb, [(1, base - cside * 3), (8, base), (14, base + cside * 3 - Vector((0, 0, 0.4)))])
    flash(14, e + fwd * 3 + up * 2, energy=2500)
    return scene


def ancestor(o, name):
    while o is not None:
        if o.name == name:
            return True
        o = o.parent
    return False


def orb_trail(orb, frame_end, scale=1.0, count=1200, smoke=400, fiery=False):
    """Glowing sparkle trail + drifting smoke trail emitted from the moving orb."""
    glow = fx.fade_emission("TrailGlowFire" if fiery else "TrailGlow",
                            (1.0, 0.6, 0.25) if fiery else (0.45, 0.85, 1.0), strength=25)
    fx.burst("TrailSparkles", (0, 0, 0), 1, count, glow, kind="puff", lifetime=10, velocity=0.4 * scale,
             rand=1.0, size=0.10 * scale, size_rand=0.6, gravity=0.0, drag=0.5, parent=orb, frame_end=frame_end,
             emitter_radius=0.3 * scale, rotation='NOR')
    sm = fx.fade_smoke("TrailSmokeDark" if fiery else "TrailSmoke",
                       (0.22, 0.22, 0.26) if fiery else (0.45, 0.55, 0.70), opacity=0.45 if fiery else 0.28)
    fx.burst("TrailSmoke", (0, 0, 0), 1, smoke, sm, kind="puff", lifetime=36, velocity=0.25 * scale, rand=1.0,
             size=0.35 * scale, size_rand=0.6, gravity=-0.02, drag=0.6, parent=orb, frame_end=frame_end,
             emitter_radius=0.3 * scale, rotation='NOR')


def shot2(preview=False):
    """Wide vertical: a blazing energy comet tears across the sky and crashes
    behind the houses - flash lights up the village, dust plume, spark fountain."""
    from alienverse.scenes import s01_village_street as S
    scene = S.build(preview=preview)
    cam = scene.camera
    vertical(scene, preview, fps=24, frames=48)
    cam.data.dof.use_dof = False
    HIT = 34
    aim_camera(cam, 1, Vector((1.4, -5.5, 1.2)), Vector((0.6, 8, 5.5)), lens=18)
    aim_camera(cam, HIT, Vector((1.3, -5.3, 1.25)), Vector((-1.2, 8, 3.2)))
    ease(cam)
    shake(cam, HIT, 48, amp=0.05, seed=5)
    orb, light, trail = make_orb(1.5, intensity=1.4, halo_color=(1.0, 0.55, 0.2))
    trail.hide_render = True
    land = Vector((-5.0, 14.0, 0.3))
    # starts well outside the top-right of the frame, so it only ever streaks IN
    fly(orb, [(1, Vector((30, 47, 135))), (9, Vector((12, 34, 50))), (18, Vector((4, 27, 26))),
              (26, Vector((-1.5, 20, 11))), (31, Vector((-4, 16, 3))), (HIT, land)])
    for f, v in ((HIT, False), (HIT + 1, True)):
        for o in orb.children:
            if o.type == 'MESH' and o is not trail:
                o.hide_render = v
                o.keyframe_insert("hide_render", frame=f)
    orb_trail(orb, HIT, scale=3.5, count=3200, smoke=600, fiery=True)
    # impact behind the rooftops: glow dome, towering dust column, spark fountain
    fx.flash_light(land + Vector((0, -2, 3)), HIT, energy=600000, decay=6, radius=3.0)
    fx.shockwave(land + Vector((0, 0, 0.5)), HIT, radius=16, frames=6, ring=False, dome_strength=12)
    dust = fx.fade_smoke("PlumeDust", (0.30, 0.26, 0.23), opacity=0.9)
    fx.burst("Plume", land, HIT, 320, dust, kind="puff", lifetime=80, velocity=15.0, rand=0.3, size=2.4,
             size_rand=0.5, gravity=-0.3, drag=0.8, duration=5, emitter_radius=1.8, rotation='NOR', shape='disc')
    sparks = fx.fade_emission("SparkFountain", (1.0, 0.42, 0.10), strength=28, power=2.0)
    fx.burst("Fountain", land + Vector((0, 0, 0.5)), HIT, 700, sparks, kind="spark", lifetime=26, velocity=17,
             rand=0.45, size=0.035, gravity=1.0, duration=2, emitter_radius=1.0, shape='disc')
    return scene


def shot3(preview=False):
    """Market: the orb slams into the ground by the fruit stall. Blinding flash,
    shockwave, sparks, dust and debris; crates burst and the fruit is blasted
    outward by real rigid-body physics, then bounces and rolls."""
    from alienverse.scenes import s02_market as S
    scene = S.build(preview=preview)
    for o in bpy.data.collections["Zuri"].all_objects:   # Lumi is off-screen here
        o.hide_render = True
    cam = scene.camera
    END, HIT = 48, 10
    vertical(scene, preview, fps=24, frames=END)
    impact = Vector((-1.45, 0.05, 0.0))
    target = Vector((-1.7, 0.8, 0.75))
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = 3.6
    cam.data.dof.aperture_fstop = 4.0
    target = Vector((-1.75, 0.9, 0.75))
    target = Vector((-1.7, 0.6, 0.55))
    aim_camera(cam, 1, Vector((0.15, -3.1, 1.95)), target, lens=23)
    aim_camera(cam, HIT, Vector((0.1, -3.0, 1.9)), target, lens=23)
    aim_camera(cam, HIT + 2, Vector((0.1, -3.0, 1.9)), target, lens=20)
    aim_camera(cam, HIT + 8, Vector((0.08, -2.95, 1.88)), target, lens=22)
    aim_camera(cam, END, Vector((-0.1, -2.6, 1.7)), impact + Vector((-0.15, 0.4, 0.25)), lens=24)
    ease(cam)
    shake(cam, HIT, HIT + 16, amp=0.07, seed=3)
    # the orb dives in, accelerating, then sits glowing in the crater
    orb, light, trail = make_orb(0.16, intensity=0.45)
    trail.hide_render = True
    start = impact + Vector((2.2, 3.2, 7.5))
    fly(orb, [(1, start), (6, start.lerp(impact, 0.4)), (HIT, impact + Vector((0, 0, 0.12)))])
    orb.keyframe_insert("location", frame=END)
    for f, sc in ((HIT, 1.0), (HIT + 4, 0.55), (END, 0.55)):
        orb.scale = (sc,) * 3
        orb.keyframe_insert("scale", frame=f)
    orb_trail(orb, HIT, scale=0.6, count=500, smoke=90)
    # impact FX
    fx.flash_light(impact + Vector((0.2, -0.5, 0.6)), HIT, energy=6000, decay=6, radius=0.6)
    fx.shockwave(impact + Vector((0, 0, 0.04)), HIT, radius=3.0, frames=8, strength=12)
    fx.crater(impact + Vector((0, 0, 0.012)), HIT, radius=0.75)
    hot = fx.fade_emission("SparkHot", (1.0, 0.72, 0.38), strength=80)
    cyan = fx.fade_emission("SparkCyan", (0.45, 0.85, 1.0), strength=60)
    fx.burst("SparksHot", impact + Vector((0, 0, 0.15)), HIT, 380, hot, kind="spark", lifetime=18, velocity=7,
             rand=0.6, size=0.012, gravity=1.0)
    fx.burst("SparksCyan", impact + Vector((0, 0, 0.15)), HIT, 160, cyan, kind="spark", lifetime=14, velocity=9,
             rand=0.5, size=0.010, gravity=0.6)
    dust = fx.fade_smoke("ImpactDust", (0.36, 0.30, 0.24), opacity=0.32)
    fx.burst("Dust", impact + Vector((0, 0, 0.05)), HIT, 55, dust, kind="puff", lifetime=30, velocity=2.2,
             rand=0.6, size=0.14, size_rand=0.5, gravity=-0.02, drag=1.2, duration=2, rotation='NOR')
    rock_m = C.principled("DebrisRock", (0.42, 0.38, 0.33), rough=0.9)
    fx.burst("Debris", impact + Vector((0, 0, 0.1)), HIT, 90, rock_m, kind="rock", lifetime=60, velocity=5,
             rand=0.6, size=0.03, size_rand=0.6, gravity=1.0, rotation='GLOB_Z')
    # physics: invisible ground + counter colliders, crates and fruit become active
    fx.ensure_rigid_world(scene, END)
    ground = C.cube("PhysGround", (40, 40, 0.2), loc=(0, 0, -0.1))
    ground.hide_render = True
    fx.add_collider(ground, damping=0.5, friction=0.6)
    counter = bpy.data.objects["StallA_counter"]
    bpy.context.view_layer.update()
    cbox = C.cube("PhysCounter", tuple(counter.dimensions))
    cbox.matrix_world = counter.matrix_world.copy()
    cbox.hide_render = True
    fx.make_passive([ground, cbox])
    stall = "StallA"
    fruit_names = ("Apple", "GreenApple", "Orange", "Tomato", "Lemon", "Pepper", "StarFruit", "SpikyOrb", "Melon")
    fruit = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.split("_i")[0] in fruit_names
             and (ancestor(o, stall) or ancestor(o, "FloorBasket"))]
    slats = [o for o in bpy.data.objects if o.type == 'MESH'
             and (o.name.startswith("StallA_cr") or o.name.startswith("StallA_gc"))
             and o.name.split(".")[0][-2:] in ("_s", "_e", "_p", "_b")]
    fx.make_active(slats, HIT, shape='BOX', mass=0.35, friction=0.7, bounce=0.2)
    fx.make_active(fruit, HIT, shape='SPHERE', mass=0.15, friction=0.5, bounce=0.45)
    # blast centre sits inside the stall so fruit and planks fly outward and toward camera
    fx.blast_field(Vector((-1.75, 0.95, 0.65)), HIT, strength=300.0, radius=3.5, frames=2)
    print("physics objects:", len(fruit), "fruit,", len(slats), "crate pieces")
    return scene


SHOTS = {1: shot1, 2: shot2, 3: shot3}

if __name__ == "__main__":
    a = sys.argv
    shot = int(a[a.index("--shot") + 1])
    out = a[a.index("--out") + 1] if "--out" in a else "frames"
    preview = "--preview" in a
    scene = SHOTS[shot](preview)
    if "--start" in a:
        scene.frame_start = int(a[a.index("--start") + 1])
    if "--end" in a:
        scene.frame_end = int(a[a.index("--end") + 1])
    os.makedirs(out, exist_ok=True)
    scene.render.filepath = os.path.join(os.path.abspath(out), f"shot{shot:02d}_")
    scene.render.use_overwrite = False      # resume: skip frames already rendered
    scene.render.use_placeholder = True
    if SHOT_FPS.get(shot) == 24:
        fx.prestep(scene, scene.frame_end)   # run particles + rigid bodies in order
    if "--still" in a:   # quick check of one frame
        f = int(a[a.index("--still") + 1])
        scene.frame_set(f)
        C.render_to(scene, os.path.join(os.path.abspath(out), f"shot{shot:02d}_check_{f:03d}.png"))
    else:
        bpy.ops.render.render(animation=True)
