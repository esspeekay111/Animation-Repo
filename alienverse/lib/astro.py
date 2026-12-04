"""The tiny human astronaut (cliffhanger of Ep.1): white suit, helmet with a
gold visor that lifts, and a cute human kid face inside. ~0.42 m tall, so
Lumi (1.25 m) towers over it."""
import math
import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from . import common as C
from .sdf import Grid, RoundCone, Ellipsoid, Sphere, RoundBox, Torus, to_blender


def _mat_suit():
    return C.noise_color_mat("AstroSuit", (0.86, 0.87, 0.90), (0.95, 0.95, 0.97), scale=60, rough=0.7,
                             bump=0.12, detail=4, sheen=0.4)


def _parent(o, p):
    o.parent = p
    o.matrix_parent_inverse = Matrix.Identity(4)


def build_astronaut(coll, location=(0, 0, 0), rot_z=0.0, reach=False, visor_open=0.0, voxel=0.0011):
    root = bpy.data.objects.new("Astronaut", None)
    coll.objects.link(root)
    # ---------------- suit (sitting) -----------------
    g = Grid((-0.15, -0.22, -0.08), (0.15, 0.10, 0.40), voxel)
    g.add(Ellipsoid((0, 0.005, 0.13), (0.068, 0.056, 0.078)), 0)
    g.add(Ellipsoid((0, 0.0, 0.065), (0.06, 0.05, 0.04)), 0.03)
    for s in (1, -1):
        hip, knee = np.array((0.032 * s, 0.0, 0.06)), np.array((0.037 * s, -0.095, 0.065))
        ankle = np.array((0.038 * s, -0.11, -0.02))
        g.add(RoundCone(hip, knee, 0.031, 0.026), 0.02)
        g.add(Sphere(knee, 0.027), 0.01)
        g.add(RoundCone(knee, ankle, 0.026, 0.022), 0.01)
        sh = np.array((0.072 * s, 0.006, 0.175))
        if reach and s < 0:
            el, wr = np.array((0.088 * s, -0.065, 0.19)), np.array((0.07 * s, -0.135, 0.215))
        else:
            el, wr = np.array((0.094 * s, -0.025, 0.115)), np.array((0.08 * s, -0.08, 0.10))
        g.add(Sphere(sh, 0.028), 0.03)
        g.add(RoundCone(sh, el, 0.025, 0.021), 0.012)
        g.add(RoundCone(el, wr, 0.021, 0.018), 0.008)
    suit = to_blender("AstroSuit", g, coll, decimate=0.4)
    C.assign(suit, _mat_suit())
    _parent(suit, root)
    gray = C.principled("AstroGray", (0.35, 0.37, 0.42), rough=0.35, metal=0.6)
    # boots, gloves
    boots = []
    for s in (1, -1):
        b = C.uv_sphere("AstroBoot", 1.0, loc=(0.038 * s, -0.125, -0.035), seg=24, rings=12, coll=coll)
        b.scale = (0.028, 0.042, 0.022)
        C.assign(b, gray)
        _parent(b, root)
        wr = (0.07 * s, -0.135, 0.215) if (reach and s < 0) else (0.08 * s, -0.08, 0.10)
        d = Vector(wr) - (Vector((0.088 * s, -0.065, 0.19)) if (reach and s < 0) else Vector((0.094 * s, -0.025, 0.115)))
        d.normalize()
        gl = C.uv_sphere("AstroGlove", 0.021, loc=tuple(Vector(wr) + d * 0.016), seg=24, rings=12, coll=coll)
        gl.scale = (1.0, 1.15, 0.85)
        C.assign(gl, C.principled("AstroGloveMat", (0.94, 0.94, 0.96), rough=0.6, sheen=0.4))
        _parent(gl, root)
        th = C.uv_sphere("AstroThumb", 0.008, loc=tuple(Vector(wr) + d * 0.022 + Vector((-0.012 * s, 0, 0.008))),
                         seg=12, rings=8, coll=coll)
        th.scale = (1, 1.4, 1)
        C.assign(th, C.principled("AstroGloveMat", (0.94, 0.94, 0.96)))
        _parent(th, root)
    neck = C.torus("AstroNeckRing", 0.05, 0.011, loc=(0, -0.003, 0.207), coll=coll)
    C.assign(neck, gray)
    _parent(neck, root)
    pack = C.cube("AstroPack", (0.11, 0.05, 0.12), loc=(0, 0.075, 0.14), bevel=0.015, coll=coll)
    C.assign(pack, _mat_suit())
    _parent(pack, root)
    # chest Earth patch
    earth = C.cylinder("AstroPatch", 0.016, 0.004, loc=(0.025, -0.06, 0.155), seg=32, coll=coll)
    earth.rotation_euler = (math.pi / 2 - 0.25, 0, 0)
    em = bpy.data.materials.get("EarthPatch")
    if not em:
        em = C.principled("EarthPatch", (0.08, 0.3, 0.85), rough=0.5)
        nt, L = em.node_tree.nodes, em.node_tree.links
        tc = nt.new("ShaderNodeTexCoord")
        nz = nt.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 140
        L.new(tc.outputs["Object"], nz.inputs["Vector"])
        ramp = nt.new("ShaderNodeValToRGB"); ramp.color_ramp.interpolation = 'CONSTANT'
        ramp.color_ramp.elements[0].color = (0.08, 0.3, 0.85, 1)
        ramp.color_ramp.elements[1].position = 0.55
        ramp.color_ramp.elements[1].color = (0.15, 0.6, 0.12, 1)
        L.new(nz.outputs["Fac"], ramp.inputs["Fac"])
        L.new(ramp.outputs["Color"], C.bsdf(em).inputs["Base Color"])
    C.assign(earth, em)
    _parent(earth, root)
    # ---------------- head + face -----------------
    hc = Vector((0, -0.004, 0.272))
    skin = C.principled("HumanSkin", (0.86, 0.58, 0.44), rough=0.45, sss=0.15, sss_radius=(1.0, 0.4, 0.25))
    head = C.uv_sphere("HumanHead", 0.056, loc=tuple(hc), seg=48, rings=24, coll=coll)
    head.scale = (1.0, 0.95, 1.0)
    C.assign(head, skin)
    _parent(head, root)
    eye_m = C.principled("HumanEye", (0.02, 0.015, 0.012), rough=0.05, coat=1.0)
    hl = C.emission_mat("EyeHighlight", (1, 1, 1), 6.0)
    for s in (1, -1):
        e = C.uv_sphere("HumanEyeBall", 0.0085, loc=tuple(hc + Vector((0.02 * s, -0.049, 0.006))), seg=24, rings=12,
                        coll=coll)
        e.scale = (0.9, 0.6, 1.15)
        C.assign(e, eye_m)
        _parent(e, root)
        h = C.uv_sphere("HumanEyeHL", 0.0026, loc=tuple(hc + Vector((0.02 * s + 0.003, -0.0545, 0.010))), seg=12,
                        rings=8, coll=coll)
        C.assign(h, hl)
        _parent(h, root)
        ch = C.uv_sphere("HumanBlush", 0.009, loc=tuple(hc + Vector((0.034 * s, -0.044, -0.01))), seg=16, rings=8,
                         coll=coll)
        ch.scale = (1.2, 0.4, 0.8)
        C.assign(ch, C.principled("HumanBlushMat", (0.95, 0.42, 0.40), rough=0.6))
        _parent(ch, root)
    pts = []
    for t in np.linspace(-1, 1, 7):
        pts.append(tuple(hc + Vector((t * 0.012, -0.0545 + 0.002 * t * t, -0.022 + 0.004 * t * t))))
    smile = C.curve_tube("HumanSmile", pts, bevel=0.0014, coll=coll)
    C.assign(smile, C.principled("HumanLip", (0.45, 0.12, 0.10), rough=0.5))
    _parent(smile, root)
    hair_m = C.noise_color_mat("HumanHair", (0.18, 0.09, 0.04), (0.30, 0.16, 0.07), scale=80, rough=0.5, bump=0.3)
    hg = Grid((-0.08, -0.08, 0.20), (0.08, 0.07, 0.35), 0.0012)
    hg.add(Ellipsoid(hc + Vector((0, 0.006, 0.012)), (0.059, 0.056, 0.052)), 0)
    for i, (x, z) in enumerate(((-0.03, 0.03), (-0.01, 0.036), (0.012, 0.034), (0.032, 0.026))):
        hg.add(Ellipsoid(hc + Vector((x, -0.04, z)), (0.018, 0.014, 0.012)), 0.01)
    hg.sub(Ellipsoid(hc + Vector((0, -0.05, -0.014)), (0.05, 0.05, 0.035)), 0.008)
    hair = to_blender("HumanHairMesh", hg, coll, decimate=0.4)
    C.assign(hair, hair_m)
    _parent(hair, root)
    # ---------------- helmet shell + visor -----------------
    sg = Grid((-0.11, -0.11, 0.16), (0.11, 0.11, 0.38), 0.0012)
    sg.add(Sphere(hc, 0.088), 0)
    sg.sub(Sphere(hc, 0.081), 0)
    sg.sub(Ellipsoid(hc + Vector((0, -0.08, 0.004)), (0.062, 0.06, 0.056)), 0.006)
    sg.sub(RoundBox(hc + Vector((0, 0, -0.10)), (0.06, 0.06, 0.03), 0.01), 0.01)
    shell = to_blender("AstroHelmet", sg, coll, decimate=0.4)
    C.assign(shell, C.principled("HelmetWhite", (0.93, 0.93, 0.95), rough=0.25, coat=0.8))
    _parent(shell, root)
    pivot = bpy.data.objects.new("VisorPivot", None)
    coll.objects.link(pivot)
    _parent(pivot, root)
    pivot.location = hc
    # visor: spherical cap with a clean elliptical rim (polar grid)
    bm = bmesh.new()
    R, AX, AZ, NR, NA = 0.0895, 0.079, 0.071, 10, 64
    rings = [[bm.verts.new((0.0, -R, 0.004))]]
    for i in range(1, NR + 1):
        r = i / NR
        ring = []
        for j in range(NA):
            a = 2 * math.pi * j / NA
            x, z = AX * r * math.cos(a), AZ * r * math.sin(a) + 0.004
            ring.append(bm.verts.new((x, -math.sqrt(max(R * R - x * x - z * z, 1e-6)), z)))
        rings.append(ring)
    for j in range(NA):
        bm.faces.new((rings[0][0], rings[1][(j + 1) % NA], rings[1][j]))
    for i in range(1, NR):
        a, b = rings[i], rings[i + 1]
        for j in range(NA):
            bm.faces.new((a[j], a[(j + 1) % NA], b[(j + 1) % NA], b[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    visor = C.mesh_from_bmesh("AstroVisor", bm, coll)
    C.smooth(visor)
    sol = visor.modifiers.new("Sol", 'SOLIDIFY'); sol.thickness = 0.002
    C.assign(visor, C.principled("VisorGold", (1.0, 0.72, 0.30), rough=0.08, metal=1.0, coat=1.0))
    _parent(visor, pivot)
    set_visor(pivot, visor_open)
    root.location = location
    root.rotation_euler = (0, 0, rot_z)
    return root, pivot


def set_visor(pivot, amount):
    """0 = visor down (gold face shield), 1 = fully lifted."""
    pivot.rotation_euler = (-1.45 * amount, 0, 0)
