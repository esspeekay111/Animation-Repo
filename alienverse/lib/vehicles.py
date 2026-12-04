"""Hero vehicles and the escape pod for Ep.1.

hover_car: Lumi's open-top bubble hover car (turquoise, white seat and fins,
cyan hover ring, headlights, curved windshield). Local frame: the driver sits
at the origin facing -Y (same as the characters), floor at z = 0.
pod: the tiny astronaut's escape pod - white shell halves with a glowing seam
that open on hinges to release a blinding light.
"""
import math
import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from . import common as C
from .sdf import Grid, Ellipsoid, RoundBox, Sphere, RoundCone, to_blender


def _parent(o, p):
    o.parent = p
    o.matrix_parent_inverse = Matrix.Identity(4)


def car_paint(name="CarTurquoise", color=(0.02, 0.62, 0.72)):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = C.principled(name, color, rough=0.28, metal=0.08, coat=1.0)
    C.bsdf(m).inputs["Coat Roughness"].default_value = 0.03
    return m


def hover_car(name, coll, voxel=0.007):
    root = bpy.data.objects.new(name, None)
    coll.objects.link(root)
    hull_c, hull_r = np.array((0, 0.05, 0.36)), np.array((0.66, 1.38, 0.34))
    g = Grid((-0.75, -1.5, -0.05), (0.75, 1.55, 0.95), voxel)
    g.add(Ellipsoid(hull_c, hull_r), 0)
    g.sub(Ellipsoid(hull_c + (0, 0, 0.04), hull_r - (0.06, 0.07, 0.07)), 0)
    g.sub(Ellipsoid((0, 0.25, 0.92), (0.52, 0.85, 0.42)), 0.03)
    # front fender bumps + rear thrusters
    for s in (1, -1):
        g.add(Ellipsoid((0.5 * s, -0.75, 0.28), (0.2, 0.45, 0.18)), 0.06)
        g.add(RoundCone((0.32 * s, 1.15, 0.36), (0.36 * s, 1.5, 0.36), 0.13, 0.10), 0.05)
    g.sub(Sphere((0.36, 1.55, 0.36), 0.075), 0.01)
    g.sub(Sphere((-0.36, 1.55, 0.36), 0.075), 0.01)
    hull = to_blender(name + "_hull", g, coll, decimate=0.5)
    C.assign(hull, car_paint())
    _parent(hull, root)
    white = C.principled("CarWhite", (0.92, 0.92, 0.94), rough=0.3, coat=0.6)
    # seat
    sg = Grid((-0.3, -0.15, 0.15), (0.3, 0.45, 1.0), 0.006)
    sg.add(RoundBox((0, 0.12, 0.39), (0.22, 0.19, 0.11), 0.05), 0)
    sg.add(RoundBox((0, 0.36, 0.66), (0.22, 0.05, 0.26), 0.05), 0.04)
    seat = to_blender(name + "_seat", sg, coll, decimate=0.5)
    C.assign(seat, white)
    _parent(seat, root)
    # tail fins
    for s in (1, -1):
        fg = Grid((-0.2 + 0.38 * s - 0.1, 0.7, 0.45), (0.2 + 0.38 * s + 0.1, 1.45, 1.05), 0.006)
        fg.add(RoundCone((0.38 * s, 0.92, 0.60), (0.41 * s, 1.20, 0.84), 0.065, 0.03), 0)
        fin = to_blender(name + "_fin", fg, coll, decimate=0.5)
        C.assign(fin, white)
        _parent(fin, root)
    # windshield: thin curved shell above the hood
    wg = Grid((-0.62, -0.95, 0.55), (0.62, -0.2, 1.05), 0.005)
    wc, wr = np.array((0, 0.10, 0.52)), np.array((0.56, 0.80, 0.45))
    wg.add(Ellipsoid(wc, wr), 0)
    wg.sub(Ellipsoid(wc, wr - 0.012), 0)
    wg.intersect_fn(lambda P: np.maximum(P[:, 1] + 0.40, 0.655 - P[:, 2]))
    ws = to_blender(name + "_glass", wg, coll, decimate=0.5)
    C.assign(ws, C.principled("CarGlassClear", (0.75, 0.92, 1.0), rough=0.02, transmission=1.0, ior=1.3))
    _parent(ws, root)
    # chrome rim around the cockpit
    rim_pts = []
    for a in np.linspace(0, 2 * math.pi, 49)[:-1]:
        x, y = 0.47 * math.cos(a), 0.25 + 0.70 * math.sin(a)
        zt = hull_c[2] + hull_r[2] * math.sqrt(max(0.0, 1 - (x / hull_r[0]) ** 2 - ((y - hull_c[1]) / hull_r[1]) ** 2))
        rim_pts.append((x, y, zt - 0.01))
    rim = C.curve_tube(name + "_rim", rim_pts, bevel=0.022, coll=coll, cyclic=True)
    C.assign(rim, white)
    _parent(rim, root)
    # glowing hover ring + headlights + tail lights
    ring = C.torus(name + "_hover", 1.0, 0.045, loc=(0, 0.05, 0.10), coll=coll)
    ring.scale = (0.58, 1.22, 1.0)
    glow = C.emission_mat("HoverGlow", (0.3, 0.9, 1.0), 14)
    C.assign(ring, glow)
    _parent(ring, root)
    for s in (1, -1):
        hl = C.uv_sphere(name + "_headlight", 0.08, loc=(0.24 * s, -1.20, 0.39), seg=24, rings=12, coll=coll)
        hl.scale = (1.0, 0.6, 0.75)
        C.assign(hl, C.emission_mat("HeadlightGlow", (1.0, 0.95, 0.75), 18))
        _parent(hl, root)
        tl = C.uv_sphere(name + "_thruster", 0.07, loc=(0.36 * s, 1.52, 0.36), seg=16, rings=8, coll=coll)
        C.assign(tl, C.emission_mat("ThrusterGlow", (0.4, 0.85, 1.0), 25))
        _parent(tl, root)
    # pink racing stripe hugging the hood
    bm = bmesh.new()
    rows = []
    for y in np.linspace(-1.22, -0.62, 16):
        row = []
        for x in (-0.055, 0.055):
            q = 1 - (x / hull_r[0]) ** 2 - ((y - hull_c[1]) / hull_r[1]) ** 2
            row.append(bm.verts.new((x, y, hull_c[2] + hull_r[2] * math.sqrt(max(q, 0.0)) + 0.004)))
        rows.append(row)
    for r0, r1 in zip(rows[:-1], rows[1:]):
        bm.faces.new((r0[0], r0[1], r1[1], r1[0]))
    stripe = C.mesh_from_bmesh(name + "_stripe", bm, coll)
    C.smooth(stripe)
    C.assign(stripe, C.principled("CarStripe", (0.95, 0.20, 0.55), rough=0.25, coat=1.0))
    _parent(stripe, root)
    light = C.point_light(name + "_underglow", (0, 0.05, -0.05), energy=60, color=(0.3, 0.9, 1.0), radius=0.4)
    _parent(light, root)
    return root


def steering_wheel(name, coll, center, normal, radius=0.11):
    w = C.torus(name, radius, 0.014, loc=tuple(center), coll=coll)
    spoke = C.cube(name + "_spoke", (radius * 2, 0.02, 0.012), coll=coll)
    spoke.parent = w
    hub = C.cylinder(name + "_hub", 0.03, 0.03, seg=16, coll=coll)
    hub.parent = w
    m = C.principled("WheelBlack", (0.03, 0.03, 0.04), rough=0.4, coat=0.5)
    for o in (w, spoke, hub):
        C.assign(o, m)
    w.rotation_euler = Vector(normal).to_track_quat('Z', 'Y').to_euler()
    return w


# ---------------------------------------------------------------- escape pod
def pod(name, coll, radius=0.30):
    """Returns (root, top_hinge, bottom_half, inner_light_mat_node). The pod opens by
    rotating top_hinge about its local X (positive = opens backwards)."""
    root = bpy.data.objects.new(name, None)
    coll.objects.link(root)
    shell_m = C.principled("PodShell", (0.93, 0.94, 0.97), rough=0.38, metal=0.1, coat=0.5)
    seam_m = C.emission_mat("PodSeam", (0.35, 0.9, 1.0), 30)
    inner_m = C.principled("PodInterior", (0.05, 0.08, 0.16), rough=0.35, metal=0.5, coat=0.6)
    halves = []
    for top in (True, False):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32, radius=radius)
        kill = [v for v in bm.verts if (v.co.z < -1e-4 if top else v.co.z > 1e-4)]
        bmesh.ops.delete(bm, geom=kill, context='VERTS')
        o = C.mesh_from_bmesh(name + ("_top" if top else "_bottom"), bm, coll)
        C.smooth(o)
        sol = o.modifiers.new("Sol", 'SOLIDIFY'); sol.thickness = 0.02; sol.offset = -1
        sol.material_offset = 1
        sol.material_offset_rim = 0
        o.data.materials.append(shell_m)
        o.data.materials.append(inner_m)
        halves.append(o)
    hinge = bpy.data.objects.new(name + "_hinge", None)
    coll.objects.link(hinge)
    _parent(hinge, root)
    hinge.location = (0, radius, 0)
    top = halves[0]
    _parent(top, hinge)
    top.location = (0, -radius, 0)
    _parent(halves[1], root)
    # seam rings (glow) on both halves
    for h, z in ((top, 0.004), (halves[1], -0.004)):
        s = C.torus(name + "_seam", radius * 1.005, 0.008, loc=(0, 0, z), coll=coll)
        C.assign(s, seam_m)
        s.parent = h
        s.matrix_parent_inverse = Matrix.Identity(4)
    # window band + small fins/lights
    for i in range(6):
        a = 2 * math.pi * i / 6
        l = C.uv_sphere(name + "_lamp", 0.022, loc=(radius * 0.93 * math.cos(a), radius * 0.93 * math.sin(a),
                                                     -radius * 0.35), seg=12, rings=6, coll=coll)
        C.assign(l, seam_m)
        _parent(l, halves[1])
    # inner light: emissive disc + strong point light inside
    inner = C.uv_sphere(name + "_inner", radius * 0.9, seg=32, rings=16, coll=coll)
    inner.scale = (1, 1, 0.25)
    im = bpy.data.materials.new(name + "_InnerMat")
    im.use_nodes = True
    nt, L = im.node_tree.nodes, im.node_tree.links
    for n in list(nt):
        nt.remove(n)
    out = nt.new("ShaderNodeOutputMaterial")
    em = nt.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.75, 0.95, 1.0, 1)
    em.inputs["Strength"].default_value = 0.0
    L.new(em.outputs[0], out.inputs[0])
    inner.data.materials.append(im)
    _parent(inner, root)
    inner.visible_shadow = False
    ld = bpy.data.lights.new(name + "_light", 'POINT')
    ld.color = (0.6, 0.9, 1.0)
    ld.shadow_soft_size = radius * 0.6
    ld.energy = 0
    lo = bpy.data.objects.new(name + "_light", ld)
    coll.objects.link(lo)
    _parent(lo, root)
    lo.location = (0, 0, radius * 0.25)
    return root, hinge, halves[1], em, inner, ld
