"""The real mouse, at human scale (draft 3): what the narrator explains before we dive into each department.

    * the glow under the mouse (the exterior mouse now stands on feet; its LED lights the desk below)
    * a cutaway mouse, sliced down the middle: LED -> light pipe -> desk -> lens -> sensor; the button,
      its actuator and the microswitch; the controller chip; the USB cable
    * the sensor die in macro: its pixel grid showing the desk surface, image after image
    * the computer on the desk: a generic desktop (the cursor moves and clicks) and an original game

Everything here is built once by build(W) and animated per frame by update(W, t).
"""
import math, os
import bpy, bmesh
from mathutils import Vector, Matrix
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import world as Wd
import inputs as I
from world import mat, box, cyl, sphere, torus, plane, tube, image_mat, look_at

CUT = Vector((700.0, 0.0, -8.0))     # the cutaway mouse stands on its own patch of the same desk
DIE = Vector((1150.0, 0.0, -8.0))    # the sensor die macro set (on a dark plinth)
MON = Vector((0.0, -430.0, -8.0))    # the computer: an all-in-one in front of the mouse
SCREEN_W, SCREEN_H = 596.0, 335.0
SCREEN_C = MON + Vector((0.0, 6.5, 120.0 + SCREEN_H / 2))
ICON_PX = (300, 1620)                # the 'Projects' folder on the 3840 x 2160 desktop
SPOT = CUT + Vector((0.0, 2.0, 0.0))  # where the LED's light lands under the lens
TEX = Wd.TEX


# ------------------------------------------------------------------ cutaway helpers
def bake(o):
    """replace an object's mesh with its evaluated (modifiers applied) world-space mesh."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    me.transform(o.matrix_world)
    if o.type != 'MESH':          # curves (the light pipe, cables): swap in a mesh object
        mats = [m for m in o.data.materials]
        name = o.name
        bpy.data.objects.remove(o, do_unlink=True)
        o = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(o)
        if not me.materials:
            for m in mats:
                me.materials.append(m)
        return o
    o.modifiers.clear()
    o.parent = None
    o.data = me
    o.matrix_world = Matrix.Identity(4)
    return o


def boolean(o, cutter, op='DIFFERENCE'):
    if o.type != 'MESH':
        o = bake(o)
    m = o.modifiers.new('bool', 'BOOLEAN')
    m.operation = op
    m.object = cutter
    m.solver = 'EXACT'
    try:
        m.material_mode = 'TRANSFER'   # faces made by the cutter take the cutter's material
    except Exception:
        pass
    return bake(o)


def section(o, cap, x=None):
    """slice an object at the plane x = CUT.x and keep the -x half; the cut face gets `cap`."""
    x = CUT.x + 0.0137 if x is None else x    # just off the sphere's meridian: coplanar faces upset the boolean
    o = bake(o)
    cutter = box((400, 400, 400), (x + 200, 0, 0), cap, name='sectioner')
    o = boolean(o, cutter)
    bpy.data.objects.remove(cutter, do_unlink=True)
    return o


def subtract(o, cutter):
    return boolean(o, cutter)


def glow_mat(name, color, k, alpha=0.35):
    """a soft, see-through beam of light (a cinematic stand-in for the LED's light): bright through the middle,
    fading to nothing at the edges, so a cone reads as a shaft of light rather than a solid."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    lw = nt.nodes.new('ShaderNodeLayerWeight')
    lw.inputs['Blend'].default_value = 0.5
    inv = nt.nodes.new('ShaderNodeMath')
    inv.operation = 'SUBTRACT'
    inv.inputs[0].default_value = 1.0
    pw = nt.nodes.new('ShaderNodeMath')
    pw.operation = 'POWER'
    pw.inputs[1].default_value = 2.5
    K = nt.nodes.new('ShaderNodeValue')
    K.name = 'K'
    K.outputs[0].default_value = k
    A = nt.nodes.new('ShaderNodeValue')
    A.name = 'A'
    A.outputs[0].default_value = alpha
    mk = nt.nodes.new('ShaderNodeMath')
    mk.operation = 'MULTIPLY'
    ma = nt.nodes.new('ShaderNodeMath')
    ma.operation = 'MULTIPLY'
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (*color, 1)
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mix = nt.nodes.new('ShaderNodeMixShader')
    L_ = nt.links.new
    L_(lw.outputs['Facing'], inv.inputs[1])
    L_(inv.outputs[0], pw.inputs[0])
    L_(pw.outputs[0], mk.inputs[0])
    L_(K.outputs[0], mk.inputs[1])
    L_(pw.outputs[0], ma.inputs[0])
    L_(A.outputs[0], ma.inputs[1])
    L_(mk.outputs[0], em.inputs['Strength'])
    L_(ma.outputs[0], mix.inputs['Fac'])
    L_(tr.outputs[0], mix.inputs[1])
    L_(em.outputs[0], mix.inputs[2])
    L_(mix.outputs[0], out.inputs['Surface'])
    return m


def set_glow(m, k=None, alpha=None):
    nt = m.node_tree
    if k is not None:
        nt.nodes['K'].outputs[0].default_value = k
    if alpha is not None:
        nt.nodes['A'].outputs[0].default_value = alpha


def cone(p0, p1, r0, r1, m, name):
    """a tapered shaft of light from p0 (radius r0) to p1 (radius r1)."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    bpy.ops.mesh.primitive_cone_add(radius1=r0, radius2=r1, depth=d.length, vertices=48, location=(p0 + p1) / 2, end_fill_type='NOTHING')
    o = bpy.context.object
    o.name = name
    o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    o.data.materials.append(m)
    for poly in o.data.polygons:
        poly.use_smooth = True
    return o


def emit_k(m, k):
    m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = k


def wedge(p0, p1, w0, w1, m, name, thick=0.02):
    """a flat tapered beam from p0 (width w0) to p1 (width w1), standing in the cut plane."""
    p0, p1 = Vector(p0), Vector(p1)
    d = (p1 - p0).normalized()
    side = Vector((0, -d.z, d.y)).normalized()   # in the y-z plane, perpendicular to the beam
    vs = [p0 - side * w0 / 2, p0 + side * w0 / 2, p1 + side * w1 / 2, p1 - side * w1 / 2]
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    for dx in (-thick, thick):
        for v in vs:
            bm.verts.new(v + Vector((dx, 0, 0)))
    bm.verts.ensure_lookup_table()
    V = bm.verts
    for f in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
        bm.faces.new([V[i] for i in f])
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    me.materials.append(m)
    return o


def area(loc, size, energy, color, target, name):
    bpy.ops.object.light_add(type='AREA', location=loc)
    l = bpy.context.object
    l.name = name
    l.data.energy = energy
    l.data.size = size
    l.data.color = color
    look_at(l, Vector(target))
    l.visible_camera = False
    return l


# ------------------------------------------------------------------ painted screens
def _font(size, bold=False):
    try:
        return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf' % ('-Bold' if bold else ''), size)
    except OSError:
        return ImageFont.load_default()


def paint_desktop():
    """an original, generic desktop: soft dusk wallpaper, a column of icons, a slim bottom bar."""
    p = os.path.join(TEX, 'desktop_v3.png')
    if os.path.exists(p):
        return p
    Wp, Hp = 3840, 2160
    im = Image.new('RGB', (Wp, Hp))
    px = im.load()
    for y in range(Hp):
        k = y / Hp
        c = (int(28 + 60 * k), int(70 + 40 * (1 - k)), int(120 + 50 * (1 - k)))
        for x in range(0, Wp):
            px[x, y] = c
    d = ImageDraw.Draw(im)
    for i, (amp, base, col) in enumerate(((120, 1500, (40, 60, 110)), (90, 1680, (30, 45, 90)), (70, 1850, (22, 32, 66)))):
        pts = [(x, base + amp * math.sin(x / 520 + i * 1.7) + 40 * math.sin(x / 170 + i)) for x in range(0, Wp + 40, 40)]
        d.polygon(pts + [(Wp, Hp), (0, Hp)], fill=col)
    d.ellipse((2700, 260, 3060, 620), fill=(250, 214, 160))
    im = im.filter(ImageFilter.GaussianBlur(2))
    d = ImageDraw.Draw(im)
    f = _font(44)
    icons = [('Photos', 'photo'), ('Notes', 'note'), ('Music', 'music'), ('Homework', 'folder'), ('Projects', 'folder')]
    for i, (label, kind) in enumerate(icons):
        cx, cy = 300, 300 + i * 330
        if kind == 'folder':
            d.rounded_rectangle((cx - 110, cy - 70, cx + 110, cy + 90), 22, fill=(250, 196, 70))
            d.rounded_rectangle((cx - 110, cy - 100, cx - 10, cy - 50), 18, fill=(240, 176, 50))
            d.rounded_rectangle((cx - 110, cy - 50, cx + 110, cy + 90), 22, fill=(255, 210, 95))
        elif kind == 'photo':
            d.rounded_rectangle((cx - 100, cy - 90, cx + 100, cy + 90), 20, fill=(245, 245, 250))
            d.polygon([(cx - 80, cy + 70), (cx - 20, cy - 10), (cx + 30, cy + 40), (cx + 55, cy + 15), (cx + 80, cy + 70)], fill=(70, 150, 90))
            d.ellipse((cx + 30, cy - 70, cx + 70, cy - 30), fill=(250, 190, 60))
        elif kind == 'note':
            d.rounded_rectangle((cx - 90, cy - 100, cx + 90, cy + 100), 18, fill=(255, 245, 170))
            for k in range(5):
                d.line([(cx - 60, cy - 55 + k * 32), (cx + 60, cy - 55 + k * 32)], fill=(150, 140, 90), width=6)
        else:
            d.ellipse((cx - 100, cy - 100, cx + 100, cy + 100), fill=(230, 80, 110))
            d.ellipse((cx - 30, cy - 30, cx + 30, cy + 30), fill=(250, 250, 250))
        w = d.textlength(label, font=f)
        d.text((cx - w / 2 + 3, cy + 128), label, fill=(0, 0, 0), font=f)
        d.text((cx - w / 2, cy + 125), label, fill=(255, 255, 255), font=f)
    d.rectangle((0, Hp - 110, Wp, Hp), fill=(18, 22, 34))
    for i in range(6):
        d.rounded_rectangle((1560 + i * 130, Hp - 92, 1650 + i * 130, Hp - 18), 16, fill=(60 + 25 * i, 90, 150 - 10 * i))
    d.text((Wp - 260, Hp - 84), '10:24', fill=(230, 230, 240), font=_font(52, True))
    im.save(p)
    return p


def paint_game():
    """an original arcade game: neon grid arena, drifting targets, a HUD."""
    p = os.path.join(TEX, 'game_v3.png')
    if os.path.exists(p):
        return p
    import random
    rr = random.Random(9)
    Wp, Hp = 3840, 2160
    im = Image.new('RGB', (Wp, Hp), (6, 4, 20))
    d = ImageDraw.Draw(im)
    for _ in range(900):
        x, y, r = rr.uniform(0, Wp), rr.uniform(0, Hp), rr.choice((1, 1, 2, 3))
        c = rr.randint(120, 255)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(c, c, 255))
    hz = 1250
    for k in range(-20, 21):
        d.line([(Wp / 2 + k * 60, hz), (Wp / 2 + k * 420, Hp)], fill=(170, 40, 200), width=4)
    for k in range(14):
        y = hz + (Hp - hz) * (k / 14) ** 1.8
        d.line([(0, y), (Wp, y)], fill=(170, 40, 200), width=4)
    for _ in range(7):   # targets: glowing rings with a core
        x, y, r = rr.uniform(500, Wp - 500), rr.uniform(350, 1150), rr.uniform(60, 120)
        for k in range(4):
            d.ellipse((x - r + k * r / 4, y - r + k * r / 4, x + r - k * r / 4, y + r - k * r / 4),
                      outline=[(60, 240, 255), (255, 80, 200)][k % 2], width=10)
    im = im.filter(ImageFilter.GaussianBlur(1.5))
    d = ImageDraw.Draw(im)
    d.text((80, 60), 'SCORE  004210', fill=(120, 255, 240), font=_font(110, True))
    d.text((Wp - 820, 60), 'COMBO  x7', fill=(255, 120, 220), font=_font(110, True))
    d.text((80, Hp - 170), 'NEON ARENA', fill=(255, 240, 120), font=_font(90, True))
    im.save(p)
    return p


def paint_cursor():
    p = os.path.join(TEX, 'cursor_v3.png')
    if os.path.exists(p):
        return p
    im = Image.new('RGBA', (128, 192), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pts = [(8, 6), (8, 150), (44, 116), (68, 176), (92, 166), (68, 108), (116, 108)]
    d.polygon(pts, fill=(0, 0, 0, 255))
    d.polygon([(16, 24), (16, 128), (44, 100), (70, 160), (80, 156), (56, 98), (96, 98)], fill=(255, 255, 255, 255))
    im.save(p)
    return p


def paint_crosshair():
    p = os.path.join(TEX, 'crosshair_v3.png')
    if os.path.exists(p):
        return p
    im = Image.new('RGBA', (256, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((40, 40, 216, 216), outline=(120, 255, 240, 255), width=12)
    for a, b in (((128, 4), (128, 70)), ((128, 186), (128, 252)), ((4, 128), (70, 128)), ((186, 128), (252, 128))):
        d.line([a, b], fill=(120, 255, 240, 255), width=12)
    d.ellipse((116, 116, 140, 140), fill=(255, 90, 200, 255))
    im.save(p)
    return p


def alpha_mat(name, path, k=1.0):
    m = image_mat(name, path, emit_k=k, rough=0.6)
    nt = m.node_tree
    tex = [n for n in nt.nodes if n.type == 'TEX_IMAGE'][0]
    tex.interpolation = 'Linear'
    nt.links.new(tex.outputs['Alpha'], nt.nodes['Principled BSDF'].inputs['Alpha'])
    return m


# ------------------------------------------------------------------ the build
def build(W):
    M = W['M']
    R = {}
    W['real'] = R
    skin = bpy.data.materials.get('Skin')
    wood = bpy.data.materials.get('Desk wood')
    desk = W.get('desk')
    if desk is not None:   # one big desk: the city's mouse, the cutaway, the die and the computer all sit on it
        desk.scale = (3.4, 3.4, 1)
        desk.location = (450, -300, -8.0)

    # ---- the exterior mouse stands on four feet; its LED lights the desk under it
    base = bpy.data.objects.get('Base plate') or next((o for o in bpy.data.objects if o.data and o.active_material and o.active_material.name == 'Base plate'), None)
    if base is not None:
        base.location.z = -5.2
        base.scale = (base.scale.x, base.scale.y, 0.7)    # 2.8 mm thick: -6.6 .. -3.8
    feet = mat('PTFE feet', (0.9, 0.9, 0.88), rough=0.35)
    for (x, y) in ((-26, -48), (26, -48), (-28, 44), (28, 44)):
        box((14, 8, 1.8), (x, y, -7.1), feet, bevel=0.5)    # 1.4 mm of air under the base
    window = mat('Lens window', (0.4, 0.02, 0.02), rough=0.05, emit=(1, 0.08, 0.04), k=0.0, trans=0.6)
    R['window_mat'] = window
    cyl(5.0, 0.4, (3.0, -1.0, -6.75), window, name='LensWindow')
    bpy.ops.object.light_add(type='POINT', location=(3.0, -1.0, -7.4))
    ug = bpy.context.object
    ug.name = 'Underglow'
    ug.data.energy = 0
    ug.data.color = (1.0, 0.07, 0.03)
    ug.data.shadow_soft_size = 3.0
    ug.visible_camera = False
    R['underglow'] = ug

    # ---- the cable leaves the front of the mouse and runs to the computer
    cable_m = mat('Cable', (0.02, 0.02, 0.022), rough=0.45, coat=0.2)
    cpts = [(2.5, -64.0, -3.5), (2.0, -82.0, -6.8), (-6.0, -150.0, -6.9), (-20.0, -260.0, -6.9), (-30.0, -360.0, -6.9),
            (-40.0, -405.0, 2.0), (-45.0, -418.0, 30.0)]
    cpts[-1] = (-22.0, -452.0, 45.0)
    cpts[-2] = (-30.0, -440.0, 4.0)
    tube(cpts, 1.9, cable_m, 'ExtCable', res=12)
    R['ext_cable'] = cpts
    ring_m = mat('Cable pulse', (1.0, 0.55, 0.15), emit=(1.0, 0.5, 0.1), k=60)
    R['ext_pulses'] = [torus(2.6, 0.9, (0, 0, -300), ring_m, name=f'ExtPulse{k}') for k in range(14)]

    # ---- the computer (generic all-in-one): bezel, screen, stand
    dark = mat('Monitor', (0.015, 0.015, 0.017), rough=0.3, coat=0.3)
    alu = mat('Stand', (0.6, 0.6, 0.62), metal=1.0, rough=0.3)
    box((SCREEN_W + 18, 22, SCREEN_H + 40), (MON.x, MON.y - 6, SCREEN_C.z - 6), dark, bevel=4, name='MonitorBody')
    box((60, 20, 140), (MON.x, MON.y - 30, MON.z + 70), alu, bevel=4, name='MonitorNeck')
    box((240, 170, 8), (MON.x, MON.y - 40, MON.z + 4), alu, bevel=3, name='MonitorFoot')
    scr = plane((SCREEN_W, SCREEN_H), (SCREEN_C.x, SCREEN_C.y + 0.2, SCREEN_C.z), None, rot=(math.radians(90), 0, math.pi), name='Screen')
    R['desk_mat'] = image_mat('Desktop', paint_desktop(), emit_k=1.4, rough=0.25)
    R['game_mat'] = image_mat('Game', paint_game(), emit_k=1.6, rough=0.25)
    scr.data.materials.append(R['desk_mat'])
    R['screen'] = scr
    R['cursor'] = plane((7.0, 10.5), (0, 0, 0), alpha_mat('Cursor', paint_cursor(), 1.6), rot=(math.radians(90), 0, math.pi), name='Cursor')
    R['crosshair'] = plane((26, 26), (0, 0, 0), alpha_mat('Crosshair', paint_crosshair(), 3.0), rot=(math.radians(90), 0, math.pi), name='Crosshair')
    hl = mat('Icon select', (0.35, 0.6, 1.0), emit=(0.35, 0.6, 1.0), k=1.5, alpha=0.45)
    R['icon_hl'] = plane((46, 52), (0, 0, 0), hl, rot=(math.radians(90), 0, math.pi), name='IconSelect')
    R['hit'] = cyl(7.0, 0.2, (0, 0, -300), mat('Hit', (1.0, 0.6, 0.9), emit=(1.0, 0.5, 0.9), k=12), rot=(math.radians(90), 0, 0), verts=32, name='HitFlash')   # a round burst

    # ---- the cutaway mouse (sliced at x = CUT.x; the cut faces are a soft grey so the section reads)
    cut_shell = mat('Cut face', (0.55, 0.55, 0.56), rough=0.7)
    cut_pcb = mat('Cut PCB', (0.62, 0.66, 0.38), rough=0.6)
    cut_dark = mat('Cut chip', (0.18, 0.18, 0.2), rough=0.6)
    shell_m = mat('Cut shell', (0.025, 0.026, 0.03), rough=0.3, coat=0.2)
    clear = mat('Clear lens', (0.95, 0.97, 1.0), rough=0.02, trans=1.0, ior=1.49)
    clear_cut = mat('Clear cut', (0.85, 0.9, 0.95), rough=0.1, trans=0.7, ior=1.49)
    fr4 = mat('FR4', (0.03, 0.22, 0.1), rough=0.35, coat=0.4)
    gold = mat('Gold', (1.0, 0.75, 0.35), metal=1.0, rough=0.25)
    ic = M['ic']
    C = CUT
    R['cut'] = []

    def keep(o):
        R['cut'].append(o)
        return o
    # shell: half of an ellipsoid dome (x <= 0), 2 mm wall; the solidify rim is the cut face. The button (front, top)
    # is a separate piece that pivots.
    split_y = C.y + 10.0
    top_z = C.z + 24.0

    def half_dome(name, keep_vert):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=96, ring_count=48, location=(0, 0, 0))
        o = bpy.context.object
        o.name = name
        me = o.data
        for v in me.vertices:   # to world size first, so the region tests are in mm
            v.co = Vector((v.co.x * 32, v.co.y * 60, v.co.z * 34)) + C + Vector((0, 0, 4.0))
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < C.z + 4.0 - 0.02 or v.co.x > C.x + 1e-3 or not keep_vert(v.co)],
                         context='VERTS')
        bm.to_mesh(me)
        bm.free()
        me.materials.append(shell_m)
        me.materials.append(cut_shell)
        for poly in me.polygons:
            poly.use_smooth = True
        sol = o.modifiers.new('wall', 'SOLIDIFY')
        sol.thickness = 2.0
        sol.offset = -1
        sol.use_rim = True
        sol.material_offset_rim = 1
        return bake(o)
    body = keep(half_dome('CutShell', lambda co: not (co.y > split_y + 0.3 and co.z > top_z + 0.3)))
    btn = keep(half_dome('CutButton', lambda co: co.y > split_y + 0.9 and co.z > top_z + 0.9))
    # the button pivots about a hinge at its back edge
    hinge = bpy.data.objects.new('CutButtonHinge', None)
    bpy.context.collection.objects.link(hinge)
    hinge.location = (C.x, split_y, C.z + 36.5)
    btn.parent = hinge
    btn.matrix_parent_inverse = hinge.matrix_world.inverted()
    R['cut_hinge'] = hinge
    # base plate with the lens opening, and the feet
    base_c = cyl(1, 3.0, C + Vector((0, 0, 2.5)), shell_m, verts=96, name='CutBase')
    base_c.scale = (30, 57, 1)
    hole = box((14, 23, 10), C + Vector((0, -3.5, 2.5)), None, name='cutter')   # the opening for the lens + light pipe
    base_c = subtract(base_c, hole)
    bpy.data.objects.remove(hole, do_unlink=True)
    keep(section(base_c, cut_shell))
    for y in (-46, 44):
        keep(section(box((14, 8, 1.0), C + Vector((-20, y, 0.5)), feet, bevel=0.4), cut_shell))
    # PCB with holes for the LED and the sensor's aperture
    pcb = box((60, 96, 1.6), C + Vector((0, 0, 6.8)), fr4, name='CutPCB')
    for (y, r_) in ((2.0, 1.6),):
        hc = cyl(r_, 6, C + Vector((0, y, 6.8)), None, name='cutter')
        pcb = subtract(pcb, hc)
        bpy.data.objects.remove(hc, do_unlink=True)
    keep(section(pcb, cut_pcb))
    for (y0, y1) in ((2.0, 42.0), (30.0, 42.0)):   # copper traces just behind the cut (the pulses ride on them)
        keep(box((0.5, abs(y1 - y0), 0.06), C + Vector((-1.2, (y0 + y1) / 2, 7.63)), gold))
    # sensor chip on top, its aperture looking down through the PCB; the die at the top of the channel
    sen = box((12, 12, 4.0), C + Vector((0, 2.0, 9.6)), ic, bevel=0.3, name='CutSensor')
    ch = cyl(1.0, 6, C + Vector((0, 2.0, 8.2)), None, name='cutter')
    sen = subtract(sen, ch)
    bpy.data.objects.remove(ch, do_unlink=True)
    keep(section(sen, cut_dark))
    die_m = mat('Sensor die', (0.15, 0.2, 0.35), metal=0.6, rough=0.2, emit=(0.6, 0.1, 0.06), k=0.0)
    R['cut_die_mat'] = die_m
    keep(section(box((3.0, 3.0, 0.3), C + Vector((0, 2.0, 11.0)), die_m), cut_dark))
    for k in range(5):
        keep(section(box((0.6, 1.0, 1.2), C + Vector((-6.3, -3.0 + k * 2.5, 7.6)), M['tin']), cut_dark))
    # imaging lens + light pipe (clear plastic), under the PCB, in the base's opening
    lens = sphere(2.4, C + Vector((0, 2.0, 2.6)), clear, scale=(1, 1, 0.75), seg=48, name='CutLens')
    keep(section(lens, clear_cut))
    keep(section(box((11, 12, 0.9), C + Vector((0, 2.0, 4.6)), clear, name='CutLensPlate'), clear_cut))
    pipe = tube([tuple(C + Vector((0, -12.0, 2.3))), tuple(C + Vector((0, -12.0, 1.5))), tuple(C + Vector((0, -9.0, 0.95))), tuple(C + Vector((0, -6.2, 0.95)))], 1.25, clear, 'CutPipe', res=16)
    keep(section(pipe, clear_cut))
    # the LED: pointing down into the light pipe from under the PCB
    led_m = mat('LED epoxy', (0.9, 0.05, 0.03), rough=0.05, trans=0.7, emit=(1.0, 0.06, 0.03), k=0.0)
    R['cut_led_mat'] = led_m
    led_b = cyl(1.5, 2.4, C + Vector((0, -12.0, 4.8)), led_m, name='CutLED')
    keep(section(led_b, led_m))
    keep(section(sphere(1.5, C + Vector((0, -12.0, 3.6)), led_m, seg=32), led_m))
    for dx in (-0.6, 0.6):
        tube([tuple(C + Vector((dx - 0.6, -12.0, 5.8))), tuple(C + Vector((dx - 0.6, -12.0, 8.2)))], 0.2, M['tin'], 'leg')
    # the light: LED -> pipe -> a low, raking beam onto the desk -> scattered up through the lens -> sensor
    beam = glow_mat('Beam', (1.0, 0.08, 0.04), 0.0, 0.0)
    up = glow_mat('Beam up', (1.0, 0.25, 0.18), 0.0, 0.0)
    R['beam_mats'] = (beam, up)
    keep(cone(C + Vector((0, -12.0, 2.2)), C + Vector((0, -12.0, 1.4)), 0.8, 1.0, beam, 'BeamA'))
    keep(cone(C + Vector((0, -11.6, 1.2)), C + Vector((0, -6.4, 0.95)), 0.8, 0.9, beam, 'BeamB'))
    keep(cone(C + Vector((0, -6.2, 0.9)), C + Vector((0, 2.0, 0.05)), 0.9, 1.8, beam, 'BeamC'))
    keep(cone(C + Vector((0, 2.0, 0.1)), C + Vector((0, 2.0, 7.6)), 2.0, 0.6, up, 'BeamUp'))
    bpy.ops.object.light_add(type='SPOT', location=C + Vector((0, -6.2, 0.95)))
    sp = bpy.context.object
    sp.name = 'CutSpot'
    sp.data.energy = 0
    sp.data.color = (1.0, 0.06, 0.03)
    sp.data.spot_size = math.radians(40)
    sp.data.shadow_soft_size = 0.2
    look_at(sp, SPOT)
    sp.visible_camera = False
    R['cut_spot'] = sp
    # microswitch under the button: a hollow body (the cut shows the spring inside), plunger, contacts
    sw = C + Vector((0, 32.0, 7.6))
    swb = mat('Switch body', (0.05, 0.05, 0.055), rough=0.4)
    for (sz, off) in (((6, 13, 0.8), (0, 0, 0.4)), ((6, 13, 0.8), (0, 0, 5.6)), ((6, 0.8, 6), (0, -6.1, 3.0)), ((6, 0.8, 6), (0, 6.1, 3.0)), ((0.8, 13, 6), (-2.6, 0, 3.0))):
        keep(section(box(sz, sw + Vector(off), swb), cut_dark))
    plunger = box((1.6, 1.6, 2.4), sw + Vector((0, -2.0, 6.6)), mat('Plunger', (0.85, 0.08, 0.05), rough=0.35), bevel=0.15, name='CutPlunger')
    R['cut_plunger'] = (plunger, plunger.location.copy())
    copper = mat('Spring', (0.95, 0.6, 0.35), metal=1.0, rough=0.2)
    keep(box((0.4, 0.5, 3.0), sw + Vector((-0.6, -4.5, 2.3)), copper))   # fixed post
    leaf_p = bpy.data.objects.new('CutLeafPivot', None)
    bpy.context.collection.objects.link(leaf_p)
    leaf_p.location = sw + Vector((-0.6, -4.5, 3.6))
    leaf = box((0.35, 8.5, 0.18), sw + Vector((-0.6, -0.25, 3.6)), copper, name='CutLeaf')
    leaf.parent = leaf_p
    leaf.matrix_parent_inverse = leaf_p.matrix_world.inverted()
    R['cut_leaf'] = leaf_p
    keep(box((0.4, 0.8, 1.6), sw + Vector((-0.6, 3.6, 1.6)), copper))       # the contact it snaps onto
    R['contact_glow'] = sphere(0.35, sw + Vector((-0.6, 3.6, 2.6)), mat('Contact spark', (1, 0.9, 0.6), emit=(1, 0.85, 0.5), k=0.0), name='ContactSpark')
    act = cyl(0.9, 15.9, sw + Vector((0, -2.0, 16.05)), shell_m, name='CutActuator')
    act.parent = hinge
    act.matrix_parent_inverse = hinge.matrix_world.inverted()
    # controller chip near the cable, and the cable itself leaving through the strain relief
    keep(section(box((7, 7, 1.0), C + Vector((0, 44.0, 8.1)), ic, bevel=0.15, name='CutController'), cut_dark))
    mk = os.path.join(TEX, 'ctrl_mark_v4.png')
    if not os.path.exists(mk):     # laser-etched top marking, reading along +Y (the cut half of the chip)
        im = Image.new('RGB', (660, 340), (14, 14, 16))
        d = ImageDraw.Draw(im)
        d.text((60, 70), 'USB', fill=(170, 170, 176), font=_font(120, True))
        d.text((64, 220), 'CONTROLLER', fill=(130, 130, 136), font=_font(52))
        d.ellipse((24, 24, 52, 52), fill=(60, 60, 64))
        im.save(mk)
    keep(plane((6.6, 3.4), C + Vector((-1.75, 44.0, 8.62)), image_mat('Ctrl mark', mk, rough=0.5), rot=(0, 0, math.pi / 2)))
    keep(section(cyl(3.0, 10, C + Vector((0, 59.0, 9.0)), M['rubber'], rot=(math.pi / 2, 0, 0), name='CutStrain'), cut_dark))
    ccp = [tuple(C + Vector((0, 63.0, 9.0))), tuple(C + Vector((0, 80.0, 5.0))), tuple(C + Vector((-6, 110.0, 2.0))), tuple(C + Vector((-20, 170.0, 2.0)))]
    tube(ccp, 2.0, cable_m, 'CutCable', res=10)
    R['cut_cable'] = ccp
    pulse_m = mat('Cut pulse', (1.0, 0.6, 0.2), emit=(1.0, 0.55, 0.15), k=45)
    R['cut_pulses'] = [sphere(0.7, (0, 0, -300), pulse_m, scale=(1, 2.4, 0.6), seg=16, name=f'CutPulse{k}') for k in range(24)]
    R['cut_cable_pulses'] = [torus(2.4, 0.5, (0, 0, -300), ring_m, name=f'CutCablePulse{k}') for k in range(10)]
    # the finger that presses the cutaway's button
    fm = skin or mat('Skin2', (0.7, 0.5, 0.44), sss=0.5)
    fing = bpy.data.objects.new('CutFinger', None)
    bpy.context.collection.objects.link(fing)
    sphere(1, (0, 0, 0), fm, scale=(8, 9.5, 7.5), seg=48, parent=fing)
    sh_ = cyl(8.4, 70, (0, -35, 3.0), fm, rot=(math.pi / 2, 0, 0), verts=48)
    sh_.parent = fing
    fing.location = C + Vector((-9.0, 34.0, 38.0))
    fing.rotation_euler = (math.radians(-14), 0, 0)
    R['cut_finger'] = (fing, fing.location.copy())
    # studio light for the cutaway
    R['cut_lights'] = [area(C + Vector((160, -40, 120)), 160, 3.5e5, (1.0, 0.95, 0.9), C + Vector((0, 0, 12)), 'CutKey'),
                       area(C + Vector((120, 150, 40)), 120, 1.0e5, (0.75, 0.85, 1.0), C + Vector((0, 10, 10)), 'CutRim'),
                       area(C + Vector((34, 30, 34)), 30, 9.0e3, (1.0, 0.97, 0.92), C + Vector((-1, 46, 8.5)), 'CutCtrlFill')]

    # ---- the sensor die in macro: a tiny camera-chip whose pixel grid shows the desk, image after image
    D_ = DIE
    plinth = mat('Die plinth', (0.03, 0.03, 0.035), rough=0.6)
    box((60, 60, 4), D_ + Vector((0, 0, 2)), plinth)
    silicon = mat('Silicon', (0.08, 0.1, 0.16), metal=0.7, rough=0.18)
    box((14, 14, 0.6), D_ + Vector((0, 0, 4.3)), silicon, name='Die')
    for k in range(10):
        for side in range(4):
            a = side * math.pi / 2
            u = -5.4 + k * 1.2
            px_, py_ = (u, -6.3) if side == 0 else (6.3, u) if side == 1 else (-u, 6.3) if side == 2 else (-6.3, -u)
            box((0.6, 0.6, 0.05), D_ + Vector((px_, py_, 4.62)), gold)
            ox, oy = px_ * 1.55, py_ * 1.55
            tube([tuple(D_ + Vector((px_, py_, 4.65))), tuple(D_ + Vector(((px_ + ox) / 2, (py_ + oy) / 2, 6.0))), tuple(D_ + Vector((ox, oy, 4.1)))], 0.05, gold, 'bond', res=8)
            box((1.2, 1.2, 0.2), D_ + Vector((ox, oy, 4.05)), gold)
    pix = bpy.data.materials.new('Pixel array')
    pix.use_nodes = True
    nt = pix.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sn = nt.nodes.new('ShaderNodeVectorMath')
    sn.operation = 'SNAP'
    sn.inputs[1].default_value = (1 / 24, 1 / 24, 1)
    off = nt.nodes.new('ShaderNodeMapping')     # where on the desk the sensor is looking (set per frame)
    off.inputs['Scale'].default_value = (6.0, 6.0, 1.0)
    noi = nt.nodes.new('ShaderNodeTexNoise')
    noi.inputs['Scale'].default_value = 2.2
    noi.inputs['Detail'].default_value = 6
    noi.inputs['Roughness'].default_value = 0.62
    wav = nt.nodes.new('ShaderNodeTexWave')
    wav.inputs['Scale'].default_value = 0.35
    wav.inputs['Distortion'].default_value = 5
    mixv = nt.nodes.new('ShaderNodeMix')
    mixv.data_type = 'FLOAT'
    mixv.inputs['Factor'].default_value = 0.45
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.3
    ramp.color_ramp.elements[0].color = (0.02, 0.0, 0.0, 1)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = (1.0, 0.32, 0.2, 1)
    grid = nt.nodes.new('ShaderNodeVectorMath')   # dark gaps between the pixels
    grid.operation = 'FRACTION'
    sc_ = nt.nodes.new('ShaderNodeVectorMath')
    sc_.operation = 'SCALE'
    sc_.inputs['Scale'].default_value = 24
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    mx_ = nt.nodes.new('ShaderNodeMath')
    mx_.operation = 'MINIMUM'
    mn2 = nt.nodes.new('ShaderNodeMath')
    mn2.operation = 'MINIMUM'
    inv = nt.nodes.new('ShaderNodeMath')   # 1 - x for the far edges
    inv.operation = 'SUBTRACT'
    inv.inputs[0].default_value = 1.0
    inv2 = nt.nodes.new('ShaderNodeMath')
    inv2.operation = 'SUBTRACT'
    inv2.inputs[0].default_value = 1.0
    mn3 = nt.nodes.new('ShaderNodeMath')
    mn3.operation = 'MINIMUM'
    edge = nt.nodes.new('ShaderNodeMath')
    edge.operation = 'GREATER_THAN'
    edge.inputs[1].default_value = 0.08
    mul = nt.nodes.new('ShaderNodeMixRGB')
    mul.blend_type = 'MULTIPLY'
    mul.inputs['Fac'].default_value = 1.0
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Strength'].default_value = 3.0
    L_ = nt.links.new
    L_(tc.outputs['UV'], sn.inputs[0])
    L_(sn.outputs[0], off.inputs['Vector'])
    L_(off.outputs['Vector'], noi.inputs['Vector'])
    L_(off.outputs['Vector'], wav.inputs['Vector'])
    L_(noi.outputs['Fac'], mixv.inputs['A'])
    L_(wav.outputs['Fac'], mixv.inputs['B'])
    L_(mixv.outputs['Result'], ramp.inputs['Fac'])
    L_(tc.outputs['UV'], sc_.inputs[0])
    L_(sc_.outputs[0], grid.inputs[0])
    L_(grid.outputs[0], sep.inputs[0])
    L_(sep.outputs['X'], mx_.inputs[0])
    L_(sep.outputs['Y'], mx_.inputs[1])
    L_(sep.outputs['X'], inv.inputs[1])
    L_(sep.outputs['Y'], inv2.inputs[1])
    L_(inv.outputs[0], mn2.inputs[0])
    L_(inv2.outputs[0], mn2.inputs[1])
    L_(mx_.outputs[0], mn3.inputs[0])
    L_(mn2.outputs[0], mn3.inputs[1])
    L_(mn3.outputs[0], edge.inputs[0])
    L_(ramp.outputs['Color'], mul.inputs['Color1'])
    L_(edge.outputs[0], mul.inputs['Color2'])
    L_(mul.outputs['Color'], em.inputs['Color'])
    L_(em.outputs[0], out.inputs['Surface'])
    R['pix_map'] = off
    R['pix_em'] = em
    plane((7.2, 7.2), D_ + Vector((0, 0, 4.62)), pix, name='PixelArray')
    R['die_lights'] = [area(D_ + Vector((-40, -60, 80)), 60, 2.5e4, (0.8, 0.85, 1.0), D_ + Vector((0, 0, 4)), 'DieKey'),
                       area(D_ + Vector((60, 40, 30)), 40, 8e3, (1.0, 0.6, 0.4), D_ + Vector((0, 0, 4)), 'DieRim')]
    return R


# ------------------------------------------------------------------ per frame
def led_level(t):
    """the LED: dimmed by the sensor's power saving while the mouse rests, full when it moves."""
    on = 0.18 + 0.82 * Wd_smooth((t - I.LED_ON) / 0.15)
    return on


def Wd_smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def along(pts, u):
    pts = [Vector(p) for p in pts]
    segs = list(zip(pts, pts[1:]))
    lens = [(b - a).length for a, b in segs]
    s = max(0.0, min(1.0, u)) * sum(lens)
    for (a, b), L in zip(segs, lens):
        if s <= L:
            return a.lerp(b, s / L if L else 0), (b - a).normalized()
        s -= L
    a, b = segs[-1]
    return b, (b - a).normalized()


def screen_point(sx, sy, dz=0.6):
    """screen pixel (3840 x 2160, origin top-left) -> world point just in front of the glass."""
    u = sx / 3840 - 0.5
    v = 0.5 - sy / 2160
    return Vector((SCREEN_C.x - u * SCREEN_W, SCREEN_C.y + 0.2 + dz, SCREEN_C.z + v * SCREEN_H))


def cursor_px(t):
    """where the cursor is: it moves with the hand (mouse right -> cursor right as the user sees it)."""
    dx0, dy0 = I.desk_offset(I.CLICK_3)
    dx, dy = I.desk_offset(t)
    k = 3.0   # screen pixels per mm of mouse travel
    x = ICON_PX[0] - k * (dx - dx0)     # the user faces -y: mouse toward +x is toward their left
    y = ICON_PX[1] + k * (dy - dy0)     # mouse toward the user (+y) -> cursor down
    return min(3760.0, max(60.0, x)), min(2040.0, max(60.0, y))


def crosshair_px(t):
    dx0, dy0 = I.desk_offset(I.GAME_SCREEN + 0.7)
    dx, dy = I.desk_offset(t)
    k = 9.0
    return 1920 - k * (dx - dx0), 980 + k * (dy - dy0)


def update(W, t, reports):
    R = W['real']
    # the controller's fill light only comes up for step 5 (the controller close-ups)
    R['cut_lights'][2].data.energy = 9.0e3 if t >= I.MOVE_2 - 4.0 else 0.0
    lv = led_level(t)
    pr = I.pressure(t)
    if pr > 0:
        lv *= 1 - 0.3 * pr * abs(math.sin(t * 23))
    R['underglow'].data.energy = 9e3 * lv
    emit_k(R['window_mat'], 6.0 * lv)
    # cutaway: LED, beam, spot on the desk, light scattered up into the sensor
    emit_k(R['cut_led_mat'], 25.0 * lv)
    beam, up = R['beam_mats']
    set_glow(beam, k=3.2 * lv, alpha=0.4 * lv)
    set_glow(up, k=1.4 * lv, alpha=0.28 * lv)
    R['cut_spot'].data.energy = 90.0 * lv
    emit_k(R['cut_die_mat'], 4.0 * lv)
    # cutaway: the button pivots, its actuator presses the plunger, the leaf snaps onto the contact
    p = I.press(t)
    R['cut_hinge'].rotation_euler = (math.radians(-3.0) * p, 0, 0)
    pl, base = R['cut_plunger']
    pl.location = base - Vector((0, 0, 0.55 * p))
    snap = 1.0 if p > 0.6 else 0.0
    R['cut_leaf'].rotation_euler = (math.radians(-6.0) * snap, 0, 0)
    since = min([t - c for c in I.CLICKS if c <= t] or [9])
    emit_k(R['contact_glow'].active_material, 40.0 * math.exp(-since / 0.06) if since < 0.4 else 0.0)
    fing, f0 = R['cut_finger']
    show = I.SLOW_PRESS - 3.0 < t < I.CLICK_1 + 2.5          # the finger only joins the cutaway for the click
    for o in [fing] + list(fing.children):
        o.hide_render = not show
    fing.location = f0 - Vector((0, 0, 1.4 * p))
    # pulses: movement + button information to the controller, then down the cable
    C = CUT
    pool = R['cut_pulses']
    for o in pool:
        o.location = (0, 0, -300)
    k = 0
    for r in reports:
        u = (t - (r - 0.45)) / 0.45
        if 0 <= u < 1 and k < len(pool):
            pos, d = along([C + Vector((-1.2, 2.0, 7.75)), C + Vector((-1.2, 42.0, 7.75))], u)
            pool[k].location = pos
            k += 1
    for c in I.CLICKS:
        u = (t - c) / 0.3
        if 0 <= u < 1 and k < len(pool):
            pos, d = along([C + Vector((-1.2, 30.0, 7.75)), C + Vector((-1.2, 42.0, 7.75))], u)
            pool[k].location = pos
            k += 1
    for o in R['cut_cable_pulses'] + R['ext_pulses']:
        o.location = (0, 0, -300)
    live = [r for r in reports if 0 <= t - r < 0.6]
    for j, r in enumerate(live[-len(R['cut_cable_pulses']):]):
        pos, d = along(R['cut_cable'], (t - r) / 0.6)
        o = R['cut_cable_pulses'][j]
        o.location = pos
        o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    live = [r for r in reports if 0 <= t - r < 0.9]
    for j, r in enumerate(live[-len(R['ext_pulses']):]):
        pos, d = along(R['ext_cable'], (t - r) / 0.9)
        o = R['ext_pulses'][j]
        o.location = pos
        o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    # the sensor die: a new image of the desk about ten times a second (the real chip takes thousands)
    tq = math.floor(t * 10) / 10
    dx, dy = I.desk_offset(tq)
    R['pix_map'].inputs['Location'].default_value = (0.05 * dx, 0.05 * dy, 0)
    R['pix_em'].inputs['Strength'].default_value = (1.0 + 2.6 * lv) * (1.15 if (t * 10) % 1 < 0.25 else 1.0)
    # the computer: desktop with the cursor, then the game with the crosshair
    gaming = t >= I.SHAKE_START - 0.1
    scr = R['screen']
    want = R['game_mat'] if gaming else R['desk_mat']
    if scr.data.materials[0] != want:
        scr.data.materials[0] = want
    if gaming:
        R['cursor'].location = (0, 0, -300)
        R['icon_hl'].location = (0, 0, -300)
        cx, cy = crosshair_px(t)
        R['crosshair'].location = screen_point(cx, cy, 0.8)
        hit = any(0 <= t - c < 0.07 for c in I.RAPID_CLICKS)
        R['hit'].location = screen_point(cx, cy, 0.5) if hit else Vector((0, 0, -300))
    else:
        R['crosshair'].location = (0, 0, -300)
        R['hit'].location = (0, 0, -300)
        cx, cy = cursor_px(t)
        tip = screen_point(cx, cy, 0.9)
        R['cursor'].location = tip + Vector((-3.0, 0, -4.6))   # the plane's centre sits below-right of the tip
        sel = I.CLICK_3 <= t
        R['icon_hl'].location = screen_point(ICON_PX[0], ICON_PX[1] + 40, 0.3) if sel else Vector((0, 0, -300))
