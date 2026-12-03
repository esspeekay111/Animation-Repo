"""Episode 1 "Something Fell on Alien Village" — animated shots (vertical 9:16).

Each shot is 2 s = 24 frames at 12 fps (animated "on twos"; the edit outputs 24 fps).

    python3 alienverse/video/ep1_shots.py --shot 1 --out frames [--start 1 --end 24] [--preview]
"""
import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import bpy
from mathutils import Vector, Euler
from alienverse.lib import common as C

FPS = 12
SHOT_FRAMES = 24


# ---------------------------------------------------------------- helpers
def vertical(scene, preview=False, samples=28):
    scene.render.resolution_x, scene.render.resolution_y = 720, 1280
    scene.render.resolution_percentage = 50 if preview else 100
    scene.cycles.samples = 12 if preview else samples
    scene.cycles.adaptive_threshold = 0.03
    scene.render.fps = FPS
    scene.frame_start, scene.frame_end = 1, SHOT_FRAMES
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.25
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


def make_orb(radius=0.35, color=(0.35, 0.85, 1.0), intensity=1.0):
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
    em = nt.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*color, 1)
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


def shot2(preview=False):
    """Wide vertical: the glowing orb streaks over the village toward the market."""
    from alienverse.scenes import s01_village_street as S
    scene = S.build(preview=preview)
    cam = scene.camera
    vertical(scene, preview)
    cam.data.dof.use_dof = False
    aim_camera(cam, 1, Vector((1.4, -5.5, 1.2)), Vector((0.2, 8, 3.0)), lens=18)
    aim_camera(cam, 24, Vector((1.3, -5.3, 1.25)), Vector((-1.0, 8, 5.5)))
    ease(cam)
    orb, light, trail = make_orb(1.3)
    fly(orb, [(1, Vector((10, 34, 30))), (12, Vector((2, 24, 18))), (24, Vector((-4, 16, 9)))])
    return scene


def shot3(preview=False):
    """Market: the orb smashes into the fruit stall and the apples float up."""
    from alienverse.scenes import s02_market as S
    scene = S.build(preview=preview)
    # Lumi is off-screen here; hide her so the stall is clear
    for o in bpy.data.collections["Zuri"].all_objects:
        o.hide_render = True
    cam = scene.camera
    vertical(scene, preview)
    target = Vector((-1.75, 1.0, 0.95))
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = 2.6
    cam.data.dof.aperture_fstop = 3.5
    aim_camera(cam, 1, Vector((-0.55, -1.45, 1.25)), target, lens=22)
    aim_camera(cam, 24, Vector((-0.75, -1.2, 1.15)), target)
    ease(cam)
    shake(cam, 6, 16, amp=0.05, seed=3)
    hit = Vector((-1.55, 0.25, 0.85))
    orb, light, trail = make_orb(0.18, intensity=0.35)
    fly(orb, [(1, hit + Vector((3, 4, 7))), (6, hit), (7, hit + Vector((0, 0, -0.6)))])
    for f, v in ((6, False), (7, True)):
        trail.hide_render = v
        trail.keyframe_insert("hide_render", frame=f)
    flash(6, hit + Vector((0, -0.4, 0.4)), energy=6000)
    # apples (and friends) lift off from the stall's crates
    rnd = random.Random(7)
    stall = bpy.data.objects["StallA"]
    fruit = [o for o in bpy.data.objects
             if o.name.split("_i")[0] in ("Apple", "GreenApple", "Orange", "Tomato", "Lemon")
             and o.parent and o.parent.parent == stall]
    bpy.context.view_layer.update()
    for o in fruit:
        mw = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mw
        p0, r0 = o.location.copy(), o.rotation_euler.copy()
        start = 6 + rnd.randint(0, 4)
        rise = rnd.uniform(0.35, 1.1)
        key(o, start, location=p0, rotation_euler=r0)
        key(o, 24, location=p0 + Vector((rnd.uniform(-0.25, 0.25), rnd.uniform(-0.35, 0.05), rise)),
            rotation_euler=Euler((r0[0] + rnd.uniform(-2, 2), r0[1] + rnd.uniform(-2, 2), r0[2] + rnd.uniform(-2, 2))))
        ease(o)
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
    if "--still" in a:   # quick check of one frame
        f = int(a[a.index("--still") + 1])
        scene.frame_set(f)
        C.render_to(scene, os.path.join(os.path.abspath(out), f"shot{shot:02d}_check_{f:03d}.png"))
    else:
        bpy.ops.render.render(animation=True)
