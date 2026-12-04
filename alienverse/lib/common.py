"""Shared helpers for the Alien Village project: scene reset, materials,
render settings, and small geometry utilities. Blender 5.x (bpy module)."""
import bpy
import bmesh
import math
import random
from mathutils import Vector, Matrix, Euler, Quaternion

# --------------------------------------------------------------------------
# Palette (linear RGB). Kept in one place so every scene matches.
# --------------------------------------------------------------------------
PAL = {
    "skin": (0.30, 0.78, 0.10),
    "skin_shadow": (0.12, 0.45, 0.05),
    "hair": (0.66, 0.012, 0.20),
    "hair_tip": (0.95, 0.20, 0.30),
    "hair_root": (0.32, 0.004, 0.09),
    "eye": (0.004, 0.012, 0.012),
    "antenna_tip": (0.55, 1.0, 0.15),
    "top_white": (0.86, 0.88, 0.90),
    "trim_blue": (0.06, 0.28, 0.85),
    "logo_blue": (0.35, 0.65, 1.0),
    "denim": (0.035, 0.09, 0.55),
    "frill": (0.92, 0.92, 0.95),
    "shoe": (0.85, 0.86, 0.88),
    "shoe_accent": (0.20, 0.55, 1.0),
    "blush": (0.95, 0.25, 0.30),
    "mouth": (0.25, 0.04, 0.05),
    "brow": (0.55, 0.02, 0.15),
}


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    return scene


def setup_render(scene, res=(1920, 1080), samples=128, preview=False):
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 24 if preview else samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 16
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False
    scene.cycles.blur_glossy = 1.0
    scene.render.resolution_x = res[0]
    scene.render.resolution_y = res[1]
    scene.render.resolution_percentage = 50 if preview else 100
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = 'PNG'
    scene.render.threads_mode = 'AUTO'
    import os
    view = os.environ.get("ALIEN_VIEW", "AgX")
    scene.view_settings.view_transform = view
    if view == "AgX":
        scene.view_settings.look = os.environ.get("ALIEN_LOOK", "AgX - Punchy")
    scene.view_settings.exposure = float(os.environ.get("ALIEN_EXPOSURE", "-0.2"))


def render_to(scene, path):
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


# --------------------------------------------------------------------------
# Object helpers
# --------------------------------------------------------------------------
def link(obj, coll=None):
    (coll or bpy.context.scene.collection).objects.link(obj)
    return obj


def collection(name, parent=None):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(c)
    return c


def set_active(obj):
    for o in list(bpy.context.view_layer.objects.selected):
        if o is not None:
            o.select_set(False)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)


def smooth(obj, angle=None):
    if obj.type != 'MESH':
        return obj
    for p in obj.data.polygons:
        p.use_smooth = True
    if angle is not None:
        set_active(obj)
        try:
            bpy.ops.object.shade_auto_smooth(angle=math.radians(angle))
        except Exception:
            pass
    return obj


def mesh_from_bmesh(name, bm, coll=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    return link(obj, coll)


def add_subsurf(obj, levels=2, render=None):
    m = obj.modifiers.new("Subsurf", 'SUBSURF')
    m.levels = levels
    m.render_levels = render if render is not None else levels
    return m


def apply_modifiers(obj):
    set_active(obj)
    for m in list(obj.modifiers):
        try:
            bpy.ops.object.modifier_apply(modifier=m.name)
        except Exception as e:
            print("modifier apply failed", obj.name, m.name, e)


def apply_transform(obj, loc=False, rot=True, scale=True):
    """Bake the object's transform into its own mesh (no operator/selection)."""
    if obj.type != 'MESH':
        set_active(obj)
        bpy.ops.object.transform_apply(location=loc, rotation=rot, scale=scale)
        return
    l, r, s = obj.matrix_basis.decompose()
    M = Matrix.Identity(4)
    if loc:
        M = M @ Matrix.Translation(l)
    if rot:
        M = M @ r.to_matrix().to_4x4()
    if scale:
        M = M @ Matrix.Diagonal((*s, 1.0))
    if obj.data.users > 1:
        obj.data = obj.data.copy()
    obj.data.transform(M)
    obj.data.update()
    basis = obj.matrix_basis.copy()
    obj.matrix_basis = basis @ M.inverted()


def uv_sphere(name, radius=1.0, loc=(0, 0, 0), seg=48, rings=24, scale=(1, 1, 1), coll=None):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=radius)
    obj = mesh_from_bmesh(name, bm, coll)
    obj.location = loc
    obj.scale = scale
    smooth(obj)
    return obj


def ico_sphere(name, radius=1.0, loc=(0, 0, 0), subdiv=3, coll=None):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
    obj = mesh_from_bmesh(name, bm, coll)
    obj.location = loc
    smooth(obj)
    return obj


def cube(name, size=(1, 1, 1), loc=(0, 0, 0), bevel=0.0, seg=3, coll=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]
        v.co.y *= size[1]
        v.co.z *= size[2]
    obj = mesh_from_bmesh(name, bm, coll)
    obj.location = loc
    if bevel > 0:
        b = obj.modifiers.new("Bevel", 'BEVEL')
        b.width = bevel
        b.segments = seg
        b.limit_method = 'NONE'
        smooth(obj)
        b.harden_normals = False
    return obj


def cylinder(name, r=1.0, depth=1.0, loc=(0, 0, 0), seg=32, r2=None, cap=True, coll=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=cap, cap_tris=False, segments=seg,
                          radius1=r, radius2=(r if r2 is None else r2), depth=depth)
    obj = mesh_from_bmesh(name, bm, coll)
    obj.location = loc
    return obj


def torus(name, R=1.0, r=0.1, loc=(0, 0, 0), maj=48, mino=16, coll=None):
    bm = bmesh.new()
    for i in range(maj):
        a = 2 * math.pi * i / maj
        for j in range(mino):
            b = 2 * math.pi * j / mino
            x = (R + r * math.cos(b)) * math.cos(a)
            y = (R + r * math.cos(b)) * math.sin(a)
            z = r * math.sin(b)
            bm.verts.new((x, y, z))
    bm.verts.ensure_lookup_table()
    for i in range(maj):
        for j in range(mino):
            a = i * mino + j
            b = ((i + 1) % maj) * mino + j
            c = ((i + 1) % maj) * mino + (j + 1) % mino
            d = i * mino + (j + 1) % mino
            bm.faces.new((bm.verts[a], bm.verts[b], bm.verts[c], bm.verts[d]))
    obj = mesh_from_bmesh(name, bm, coll)
    obj.location = loc
    smooth(obj)
    return obj


def curve_tube(name, points, radii=None, bevel=0.01, res=12, coll=None, cyclic=False,
               bevel_res=6, fill_caps=True):
    """Smooth tube through points (NURBS-like via bezier auto handles)."""
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.resolution_u = res
    cu.bevel_depth = bevel
    cu.bevel_resolution = bevel_res
    cu.use_fill_caps = fill_caps
    sp = cu.splines.new('BEZIER')
    sp.bezier_points.add(len(points) - 1)
    for i, p in enumerate(points):
        bp = sp.bezier_points[i]
        bp.co = p
        bp.handle_left_type = 'AUTO'
        bp.handle_right_type = 'AUTO'
        bp.radius = radii[i] if radii else 1.0
    sp.use_cyclic_u = cyclic
    obj = bpy.data.objects.new(name, cu)
    return link(obj, coll)


def to_mesh(obj):
    """Convert curve/meta/text object to a mesh object in place (returns new obj)."""
    set_active(obj)
    bpy.ops.object.convert(target='MESH')
    return bpy.context.view_layer.objects.active


def join(objs, name=None):
    objs = [o for o in objs if o is not None]
    if not objs:
        return None
    set_active(objs[0])
    for o in objs[1:]:
        o.select_set(True)
    bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    if name:
        o.name = name
    return o


def parent_keep(child, parent):
    mw = child.matrix_world.copy()
    child.parent = parent
    child.matrix_parent_inverse = parent.matrix_world.inverted()
    child.matrix_world = mw


# --------------------------------------------------------------------------
# Materials
# --------------------------------------------------------------------------
def _nodes(mat):
    mat.use_nodes = True
    return mat.node_tree.nodes, mat.node_tree.links


def principled(name, color, rough=0.5, metal=0.0, sss=0.0, sss_radius=(1, 0.2, 0.1),
               coat=0.0, sheen=0.0, emission=None, emit_strength=0.0, alpha=1.0,
               transmission=0.0, ior=1.45, spec=0.5):
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name)
    nodes, links = _nodes(mat)
    b = nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Subsurface Weight"].default_value = sss
    b.inputs["Subsurface Radius"].default_value = sss_radius
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Sheen Weight"].default_value = sheen
    b.inputs["Transmission Weight"].default_value = transmission
    b.inputs["IOR"].default_value = ior
    b.inputs["Specular IOR Level"].default_value = spec
    b.inputs["Alpha"].default_value = alpha
    if emission is not None:
        b.inputs["Emission Color"].default_value = (*emission, 1)
        b.inputs["Emission Strength"].default_value = emit_strength
    mat.diffuse_color = (*color, 1)
    return mat


def emission_mat(name, color, strength=5.0):
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name)
    nodes, links = _nodes(mat)
    for n in list(nodes):
        nodes.remove(n)
    out = nodes.new("ShaderNodeOutputMaterial")
    em = nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1)
    em.inputs["Strength"].default_value = strength
    links.new(em.outputs[0], out.inputs[0])
    return mat


def bsdf(mat):
    return mat.node_tree.nodes.get("Principled BSDF")


def noise_color_mat(name, c1, c2, scale=5.0, rough=0.6, bump=0.2, detail=6.0,
                    coord='Object', sss=0.0, distortion=0.0, bump_scale=None, metal=0.0,
                    coat=0.0, sheen=0.0):
    """Principled with base colour mixed between c1/c2 by noise, plus bump."""
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = principled(name, c1, rough=rough, sss=sss, metal=metal, coat=coat, sheen=sheen)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    b = bsdf(mat)
    tc = nodes.new("ShaderNodeTexCoord")
    nz = nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = detail
    nz.inputs["Distortion"].default_value = distortion
    links.new(tc.outputs[coord], nz.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.3
    ramp.color_ramp.elements[0].color = (*c1, 1)
    ramp.color_ramp.elements[1].position = 0.7
    ramp.color_ramp.elements[1].color = (*c2, 1)
    links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    if bump > 0:
        bn = nodes.new("ShaderNodeBump")
        bn.inputs["Strength"].default_value = bump
        if bump_scale is not None:
            bn.inputs["Distance"].default_value = bump_scale
        links.new(nz.outputs["Fac"], bn.inputs["Height"])
        links.new(bn.outputs["Normal"], b.inputs["Normal"])
    return mat


def assign(obj, mat, slot=None):
    if obj.type in ('MESH', 'CURVE', 'META', 'FONT', 'SURFACE'):
        if slot is None:
            obj.data.materials.clear()
            obj.data.materials.append(mat)
        else:
            obj.data.materials.append(mat)
    return obj


# --------------------------------------------------------------------------
# World / lighting / camera
# --------------------------------------------------------------------------
def sky_world(scene, sun_elev=35, sun_rot=140, strength=1.0, tint=None):
    w = bpy.data.worlds.new("Sky")
    scene.world = w
    w.use_nodes = True
    nodes, links = w.node_tree.nodes, w.node_tree.links
    bg = nodes["Background"]
    sky = nodes.new("ShaderNodeTexSky")
    sky.sky_type = 'MULTIPLE_SCATTERING'
    sky.sun_elevation = math.radians(sun_elev)
    sky.sun_rotation = math.radians(sun_rot)
    sky.sun_disc = False
    sky.air_density = 1.0
    sky.aerosol_density = 0.6
    sky.ozone_density = 1.0
    # Saturate + brighten sky so it reads "animated movie" blue
    hsv = nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Saturation"].default_value = 1.35
    hsv.inputs["Value"].default_value = 1.0
    links.new(sky.outputs[0], hsv.inputs["Color"])
    links.new(hsv.outputs[0], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = strength
    return w


def gradient_world(scene, top=(0.15, 0.4, 1.0), horizon=(0.7, 0.85, 1.0), strength=1.0):
    w = bpy.data.worlds.new("Grad")
    scene.world = w
    w.use_nodes = True
    nodes, links = w.node_tree.nodes, w.node_tree.links
    bg = nodes["Background"]
    tc = nodes.new("ShaderNodeTexCoord")
    sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(tc.outputs["Generated"], sep.inputs[0])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.5
    ramp.color_ramp.elements[0].color = (*horizon, 1)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (*top, 1)
    links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = strength
    return w


def sun(name="Sun", rot=(50, 0, 140), energy=4.0, color=(1.0, 0.95, 0.85), angle=2.0):
    ld = bpy.data.lights.new(name, 'SUN')
    ld.energy = energy
    ld.color = color
    ld.angle = math.radians(angle)
    o = bpy.data.objects.new(name, ld)
    o.rotation_euler = [math.radians(a) for a in rot]
    return link(o)


def area_light(name, loc, target, energy=200, size=2.0, color=(1, 1, 1), shape='DISK'):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy = energy
    ld.size = size
    ld.shape = shape
    ld.color = color
    o = link(bpy.data.objects.new(name, ld))
    o.location = loc
    look_at(o, target)
    return o


def point_light(name, loc, energy=50, color=(1, 1, 1), radius=0.1):
    ld = bpy.data.lights.new(name, 'POINT')
    ld.energy = energy
    ld.color = color
    ld.shadow_soft_size = radius
    o = link(bpy.data.objects.new(name, ld))
    o.location = loc
    return o


def look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def camera(scene, loc, target, lens=50, dof_target=None, fstop=2.8, name="Cam"):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.sensor_width = 36
    cd.clip_start = 0.05
    cd.clip_end = 2000
    o = link(bpy.data.objects.new(name, cd))
    o.location = loc
    look_at(o, target)
    if dof_target is not None:
        cd.dof.use_dof = True
        cd.dof.aperture_fstop = fstop
        if isinstance(dof_target, bpy.types.Object):
            cd.dof.focus_object = dof_target
        else:
            cd.dof.focus_distance = (Vector(dof_target) - Vector(loc)).length
    scene.camera = o
    return o


def rng(seed):
    return random.Random(seed)


def sun_dir(azimuth_deg, elevation_deg, energy=4.0, color=(1.0, 0.95, 0.85), angle=1.5, name="Sun"):
    """Sun shining FROM the given azimuth (deg, CCW from +X) and elevation."""
    az, el = math.radians(azimuth_deg), math.radians(elevation_deg)
    to_sun = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
    ld = bpy.data.lights.new(name, 'SUN')
    ld.energy = energy
    ld.color = color
    ld.angle = math.radians(angle)
    o = bpy.data.objects.new(name, ld)
    o.rotation_euler = (-to_sun).to_track_quat('-Z', 'Y').to_euler()
    return link(o)
