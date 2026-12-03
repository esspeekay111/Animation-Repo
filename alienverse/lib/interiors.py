"""Interior set pieces: rooms, pegboard tool wall, workbench, tool cart,
energy ring, lab benches, holo-screens, glowing tubes."""
import math
import bpy
import numpy as np
from mathutils import Vector

from . import common as C
from . import props as P
from . import accessories as AC


def room(name, w=8, d=6, h=3.4, wall=(0.10, 0.14, 0.24), floor=(0.25, 0.25, 0.28), coll=None, floor_scale=1.5,
         tiles=False):
    coll = coll or C.collection("Room")
    fl = C.cube(name + "_floor", (w, d, 0.1), loc=(0, 0, -0.05), coll=coll)
    if tiles:
        m = bpy.data.materials.get(name + "Tiles")
        if not m:
            m = C.principled(name + "Tiles", floor, rough=0.25, coat=0.3)
            nt, L = m.node_tree.nodes, m.node_tree.links
            tc = nt.new("ShaderNodeTexCoord")
            ck = nt.new("ShaderNodeTexChecker")
            ck.inputs["Scale"].default_value = floor_scale
            ck.inputs["Color1"].default_value = (*floor, 1)
            ck.inputs["Color2"].default_value = (*[c * 0.85 for c in floor], 1)
            L.new(tc.outputs["Object"], ck.inputs["Vector"])
            L.new(ck.outputs["Color"], C.bsdf(m).inputs["Base Color"])
    else:
        m = P.mat(name + "Floor", floor, [c * 1.2 for c in floor], rough=0.45, scale=floor_scale, bump=0.2, coat=0.2,
                  detail=6)
    C.assign(fl, m)
    wm = P.mat(name + "Wall", wall, [c * 1.15 for c in wall], rough=0.6, scale=2, bump=0.1)
    back = C.cube(name + "_back", (w, 0.1, h), loc=(0, d / 2, h / 2), coll=coll)
    left = C.cube(name + "_left", (0.1, d, h), loc=(-w / 2, 0, h / 2), coll=coll)
    right = C.cube(name + "_right", (0.1, d, h), loc=(w / 2, 0, h / 2), coll=coll)
    ceil = C.cube(name + "_ceil", (w, d, 0.1), loc=(0, 0, h), coll=coll)
    for o in (back, left, right, ceil):
        C.assign(o, wm)
    return coll


def pegboard(name, loc, w=3.2, h=1.6, coll=None):
    coll = coll or C.collection("Room")
    root = P.empty(name, loc, 0, coll)
    board = C.cube(name + "_board", (w, 0.03, h), coll=coll)
    m = bpy.data.materials.get("Pegboard")
    if not m:
        m = C.principled("Pegboard", (0.55, 0.42, 0.28), rough=0.7)
        nt, L = m.node_tree.nodes, m.node_tree.links
        tc = nt.new("ShaderNodeTexCoord")
        mp = nt.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (25, 25, 25)
        L.new(tc.outputs["Object"], mp.inputs["Vector"])
        vo = nt.new("ShaderNodeTexVoronoi"); vo.inputs["Randomness"].default_value = 0.0
        L.new(mp.outputs[0], vo.inputs["Vector"])
        mr = nt.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = 0.18; mr.inputs["From Max"].default_value = 0.22
        L.new(vo.outputs["Distance"], mr.inputs["Value"])
        mix = nt.new("ShaderNodeMix"); mix.data_type = 'RGBA'
        L.new(mr.outputs[0], mix.inputs["Factor"])
        mix.inputs["A"].default_value = (0.05, 0.04, 0.03, 1)
        mix.inputs["B"].default_value = (0.55, 0.42, 0.28, 1)
        L.new(mix.outputs["Result"], C.bsdf(m).inputs["Base Color"])
    C.assign(board, m)
    board.parent = root
    steel = C.principled("Steel", (0.75, 0.76, 0.78), rough=0.25, metal=1.0)
    red = P.mat("ToolRed", (0.8, 0.05, 0.05), rough=0.3, coat=0.5)
    blue = P.mat("ToolBlue", (0.05, 0.25, 0.85), rough=0.3, coat=0.5)
    yellow = P.mat("ToolYellow", (0.95, 0.7, 0.05), rough=0.3, coat=0.5)
    rnd = np.random.default_rng(3)
    # row of wrenches
    for i in range(7):
        wr = AC.wrench(coll, size=0.16 + i * 0.03)
        wr.location = (-w / 2 + 0.25 + i * 0.13, -0.04, h * 0.18)
        wr.parent = root
    # hammers, screwdrivers, pliers
    for i in range(4):
        x = 0.2 + i * 0.3
        handle = C.cylinder(name + "_hh", 0.015, 0.3, loc=(x, -0.04, -0.05), seg=8, coll=coll)
        C.assign(handle, [red, blue, yellow, red][i])
        handle.parent = root
        head = C.cube(name + "_hhead", (0.14, 0.04, 0.04), loc=(x, -0.04, 0.12), bevel=0.005, coll=coll)
        C.assign(head, steel)
        head.parent = root
    for i in range(8):
        x = -w / 2 + 0.25 + i * 0.12
        sd = C.cylinder(name + "_sd", 0.004, 0.14, loc=(x, -0.04, -0.4), seg=6, coll=coll)
        C.assign(sd, steel)
        sd.parent = root
        hd = C.cylinder(name + "_sdh", 0.014, 0.1, loc=(x, -0.04, -0.28), seg=8, coll=coll)
        C.assign(hd, [red, blue, yellow][i % 3])
        hd.parent = root
    for i in range(5):
        x = 0.25 + i * 0.22
        saw = C.cube(name + "_saw", (0.06, 0.01, 0.35), loc=(x, -0.04, -0.45), coll=coll)
        C.assign(saw, steel)
        saw.parent = root
        grip = C.cube(name + "_grip", (0.08, 0.03, 0.1), loc=(x, -0.04, -0.25), bevel=0.01, coll=coll)
        C.assign(grip, [yellow, blue][i % 2])
        grip.parent = root
    return root


def workbench(name, loc, rot_z=0.0, w=2.4, coll=None):
    coll = coll or C.collection("Room")
    root = P.empty(name, loc, rot_z, coll)
    top = C.cube(name + "_top", (w, 0.75, 0.07), loc=(0, 0, 0.92), bevel=0.01, coll=coll)
    C.assign(top, P.wood_mat("BenchTop", (0.50, 0.30, 0.13), (0.30, 0.16, 0.06), scale=(1, 1, 6)))
    top.parent = root
    metal = C.principled("BenchMetal", (0.25, 0.28, 0.32), rough=0.4, metal=0.8)
    for x in (-w / 2 + 0.06, w / 2 - 0.06):
        for y in (-0.3, 0.3):
            lg = C.cube(name + "_leg", (0.06, 0.06, 0.9), loc=(x, y, 0.45), coll=coll)
            C.assign(lg, metal)
            lg.parent = root
    shelf = C.cube(name + "_shelf", (w - 0.1, 0.65, 0.04), loc=(0, 0, 0.25), coll=coll)
    C.assign(shelf, metal)
    shelf.parent = root
    vise = C.cube(name + "_vise", (0.18, 0.2, 0.15), loc=(w / 2 - 0.25, -0.3, 1.03), bevel=0.01, coll=coll)
    C.assign(vise, P.mat("ToolBlue", (0.05, 0.25, 0.85), rough=0.3, coat=0.5))
    vise.parent = root
    return root


def tool_cart(name, loc, rot_z=0.0, color=(0.8, 0.06, 0.05), coll=None):
    coll = coll or C.collection("Room")
    root = P.empty(name, loc, rot_z, coll)
    body = C.cube(name + "_body", (0.8, 0.5, 0.95), loc=(0, 0, 0.55), bevel=0.02, coll=coll)
    C.assign(body, P.mat(f"Cart{color}", color, rough=0.25, coat=0.8, metal=0.2))
    body.parent = root
    steel = C.principled("Steel", (0.75, 0.76, 0.78), rough=0.25, metal=1.0)
    for i in range(5):
        z = 0.2 + i * 0.17
        dr = C.cube(name + "_drw", (0.74, 0.02, 0.005), loc=(0, -0.255, z), coll=coll)
        C.assign(dr, P.mat("Groove", (0.1, 0.02, 0.02)))
        dr.parent = root
        hd = C.cube(name + "_hdl", (0.3, 0.03, 0.02), loc=(0, -0.27, z + 0.06), bevel=0.005, coll=coll)
        C.assign(hd, steel)
        hd.parent = root
    for x in (-0.33, 0.33):
        for y in (-0.2, 0.2):
            wh = C.cylinder(name + "_wheel", 0.05, 0.04, loc=(x, y, 0.05), seg=16, coll=coll)
            wh.rotation_euler = (0, math.pi / 2, 0)
            C.assign(wh, P.mat("Rubber", (0.03, 0.03, 0.03), rough=0.7))
            wh.parent = root
    return root


def energy_ring(name, loc, r=0.9, color=(0.2, 0.85, 1.0), coll=None, rot=(math.pi / 2, 0, 0)):
    coll = coll or C.collection("Room")
    root = P.empty(name, loc, 0, coll)
    root.rotation_euler = rot
    frame = C.torus(name + "_frame", r, 0.08, coll=coll)
    C.assign(frame, C.principled("RingMetal", (0.2, 0.22, 0.28), rough=0.3, metal=0.9))
    frame.parent = root
    glow = C.torus(name + "_glow", r - 0.08, 0.03, coll=coll)
    C.assign(glow, C.principled("RingGlow", color, emission=color, emit_strength=12))
    glow.parent = root
    disc = C.cylinder(name + "_disc", r - 0.1, 0.01, seg=64, coll=coll)
    dm = bpy.data.materials.get("RingDisc")
    if not dm:
        dm = C.principled("RingDisc", color, rough=0.2, emission=color, emit_strength=1.5, alpha=0.6)
        nt, L = dm.node_tree.nodes, dm.node_tree.links
        tc = nt.new("ShaderNodeTexCoord")
        wv = nt.new("ShaderNodeTexWave"); wv.wave_type = 'RINGS'
        wv.inputs["Scale"].default_value = 3; wv.inputs["Distortion"].default_value = 4
        L.new(tc.outputs["Object"], wv.inputs["Vector"])
        mr = nt.new("ShaderNodeMapRange")
        mr.inputs["To Min"].default_value = 0.3; mr.inputs["To Max"].default_value = 3.0
        L.new(wv.outputs["Fac"], mr.inputs["Value"])
        L.new(mr.outputs[0], C.bsdf(dm).inputs["Emission Strength"])
    C.assign(disc, dm)
    disc.parent = root
    for i in range(8):
        a = 2 * math.pi * i / 8
        b = C.cube(name + "_bolt", (0.08, 0.08, 0.2), loc=(math.cos(a) * r, math.sin(a) * r, 0), bevel=0.01, coll=coll)
        b.rotation_euler = (0, 0, a)
        C.assign(b, C.principled("RingMetal", (0.2, 0.22, 0.28), rough=0.3, metal=0.9))
        b.parent = root
    return root


def holo_screen(name, loc, rot_z=0.0, w=1.0, h=0.65, color=(0.2, 0.75, 1.0), coll=None, seed=0):
    coll = coll or C.collection("Room")
    root = P.empty(name, loc, rot_z, coll)
    frame = C.cube(name + "_frame", (w + 0.06, 0.05, h + 0.06), bevel=0.01, coll=coll)
    C.assign(frame, C.principled("ScreenFrame", (0.12, 0.13, 0.18), rough=0.3, metal=0.6))
    frame.parent = root
    scr = C.cube(name + "_scr", (w, 0.01, h), loc=(0, -0.03, 0), coll=coll)
    m = bpy.data.materials.get(f"Holo{seed % 3}")
    if not m:
        m = C.emission_mat(f"Holo{seed % 3}", color, 1.0)
        nt, L = m.node_tree.nodes, m.node_tree.links
        em = [n for n in nt if n.type == 'EMISSION'][0]
        tc = nt.new("ShaderNodeTexCoord")
        mp = nt.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (30, 30, 30)
        L.new(tc.outputs["Object"], mp.inputs["Vector"])
        br = nt.new("ShaderNodeTexBrick")
        br.inputs["Mortar Size"].default_value = 0.03
        br.inputs["Color1"].default_value = (*[c * 0.06 for c in color], 1)
        br.inputs["Color2"].default_value = (*[c * 0.10 for c in color], 1)
        br.inputs["Mortar"].default_value = (*[c * 0.5 for c in color], 1)
        L.new(mp.outputs[0], br.inputs["Vector"])
        wv = nt.new("ShaderNodeTexWave"); wv.bands_direction = 'Z'
        wv.wave_profile = 'SIN'
        wv.inputs["Scale"].default_value = 2 + seed; wv.inputs["Distortion"].default_value = 1.5
        L.new(tc.outputs["Object"], wv.inputs["Vector"])
        mr = nt.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = 0.96; mr.inputs["From Max"].default_value = 1.0
        L.new(wv.outputs["Fac"], mr.inputs["Value"])
        mix = nt.new("ShaderNodeMix"); mix.data_type = 'RGBA'; mix.blend_type = 'ADD'
        L.new(mr.outputs[0], mix.inputs["Factor"])
        L.new(br.outputs["Color"], mix.inputs["A"])
        mix.inputs["B"].default_value = (*color, 1)
        L.new(mix.outputs["Result"], em.inputs["Color"])
        em.inputs["Strength"].default_value = 4.0
    C.assign(scr, m)
    scr.parent = root
    return root


def glow_tube(name, loc, h=1.6, r=0.18, color=(0.5, 0.3, 1.0), coll=None):
    coll = coll or C.collection("Room")
    root = P.empty(name, loc, 0, coll)
    metal = C.principled("RingMetal", (0.2, 0.22, 0.28), rough=0.3, metal=0.9)
    for z in (0.08, h - 0.08):
        cap = C.cylinder(name + "_cap", r * 1.25, 0.16, loc=(0, 0, z), seg=32, coll=coll)
        C.assign(cap, metal)
        cap.parent = root
    gl = C.cylinder(name + "_glass", r, h - 0.3, loc=(0, 0, h / 2), seg=32, coll=coll)
    C.assign(gl, C.principled("TubeGlass", (0.9, 0.95, 1.0), rough=0.02, transmission=1.0))
    gl.parent = root
    liq = C.cylinder(name + "_liq", r * 0.9, h - 0.4, loc=(0, 0, h / 2 - 0.02), seg=32, coll=coll)
    C.assign(liq, C.principled(f"TubeLiquid{color}", color, rough=0.1, emission=color, emit_strength=4.0,
                               transmission=0.5))
    liq.parent = root
    for i in range(10):
        b = C.uv_sphere(name + "_bub", 0.015 + 0.01 * (i % 3), loc=(0.05 * math.cos(i * 2.3), 0.05 * math.sin(i * 2.3),
                                                                    0.3 + 0.11 * i), seg=8, rings=6, coll=coll)
        C.assign(b, C.emission_mat("BubbleGlow", (0.9, 0.95, 1.0), 3))
        b.parent = root
    return root


def lab_bench(name, loc, rot_z=0.0, w=2.6, coll=None, seed=0):
    rnd = np.random.default_rng(seed)
    coll = coll or C.collection("Room")
    root = P.empty(name, loc, rot_z, coll)
    top = C.cube(name + "_top", (w, 0.8, 0.06), loc=(0, 0, 0.92), bevel=0.01, coll=coll)
    C.assign(top, C.principled("LabTop", (0.12, 0.14, 0.18), rough=0.25, coat=0.5))
    top.parent = root
    cab = C.cube(name + "_cab", (w - 0.05, 0.75, 0.88), loc=(0, 0.02, 0.45), bevel=0.01, coll=coll)
    C.assign(cab, C.principled("LabCab", (0.85, 0.88, 0.92), rough=0.4))
    cab.parent = root
    cols = [(0.6, 0.2, 1.0), (0.2, 0.8, 1.0), (0.3, 1.0, 0.4), (1.0, 0.4, 0.7), (1.0, 0.75, 0.2)]
    for i in range(7):
        x = -w / 2 + 0.25 + i * (w - 0.5) / 6
        fl = AC.flask(coll, liquid=cols[i % len(cols)], r=rnd.uniform(0.035, 0.06), glow=2.5)
        fl.location = (x, rnd.uniform(-0.15, 0.2), 0.95)
        fl.parent = root
    for i in range(6):
        tt = C.cylinder(name + "_tt", 0.012, 0.14, loc=(0.2 + i * 0.04, 0.25, 1.02), seg=12, coll=coll)
        C.assign(tt, C.principled("TubeGlass", (0.9, 0.95, 1.0), rough=0.02, transmission=1.0))
        tt.parent = root
    mic = C.cube(name + "_micro", (0.25, 0.3, 0.35), loc=(-0.2, 0.2, 1.12), bevel=0.03, coll=coll)
    C.assign(mic, C.principled("LabCab", (0.85, 0.88, 0.92)))
    mic.parent = root
    return root


def shelf_with_jars(name, loc, w=2.0, coll=None, seed=0):
    rnd = np.random.default_rng(seed)
    coll = coll or C.collection("Room")
    root = P.empty(name, loc, 0, coll)
    metal = C.principled("BenchMetal", (0.25, 0.28, 0.32), rough=0.4, metal=0.8)
    cols = [(0.6, 0.2, 1.0), (0.2, 0.8, 1.0), (0.3, 1.0, 0.4), (1.0, 0.4, 0.7)]
    for k in range(3):
        z = k * 0.45
        sh = C.cube(name + "_sh", (w, 0.3, 0.03), loc=(0, 0, z), coll=coll)
        C.assign(sh, metal)
        sh.parent = root
        for i in range(int(w / 0.18)):
            x = -w / 2 + 0.1 + i * 0.18
            h = rnd.uniform(0.12, 0.25)
            jar = C.cylinder(name + "_jar", 0.05, h, loc=(x, 0, z + h / 2 + 0.015), seg=16, coll=coll)
            col = cols[int(rnd.integers(len(cols)))]
            C.assign(jar, C.principled(f"JarLiquid{col}", col, rough=0.1, emission=col, emit_strength=1.5,
                                       transmission=0.4))
            jar.parent = root
    return root
