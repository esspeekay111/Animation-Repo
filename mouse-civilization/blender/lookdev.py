# Photoreal look-development test for the inside of an optical mouse (Blender Cycles, CPU).
# Real-world scale (metres): a ~60 x 34 mm circuit board with the optical sensor and lens, the
# red illumination LED and its light pipe, two microswitches, the controller chip, scroll-wheel
# encoder, USB cable header, dozens of SMD parts, the inside of the plastic shell, and a few
# stand-in worker creatures to measure the cost of a populated shot.
# usage: python3 mouse-civilization/blender/lookdev.py out.png [samples] [scale%]
import math, os, random, sys, time
import bpy
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/lookdev.png'
SAMPLES = int(sys.argv[2]) if len(sys.argv) > 2 else 96
PCT = int(sys.argv[3]) if len(sys.argv) > 3 else 100
TEX = os.path.join(os.path.dirname(OUT), 'tex')
os.makedirs(TEX, exist_ok=True)
MM = 0.001
R = random.Random(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


# ------------------------------------------------------------------ materials
def mat(name, color=(0.8, 0.8, 0.8), metal=0.0, rough=0.5, coat=0.0, emit=None, emit_k=0.0, trans=0.0, ior=1.45, sss=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Transmission Weight'].default_value = trans
    b.inputs['IOR'].default_value = ior
    b.inputs['Subsurface Weight'].default_value = sss
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = emit_k
    return m


def tex_mat(name, maps, coat=0.6):
    """PCB material from painted maps: colour, metallic, roughness, height (bump)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    def img(key, colour=True):
        n = nt.nodes.new('ShaderNodeTexImage')
        n.image = bpy.data.images.load(maps[key])
        if not colour:
            n.image.colorspace_settings.name = 'Non-Color'
        n.interpolation = 'Cubic'
        return n
    c, me, ro, he = img('color'), img('metal', False), img('rough', False), img('height', False)
    nt.links.new(c.outputs['Color'], b.inputs['Base Color'])
    nt.links.new(me.outputs['Color'], b.inputs['Metallic'])
    nt.links.new(ro.outputs['Color'], b.inputs['Roughness'])
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.6
    bump.inputs['Distance'].default_value = 0.00004
    nt.links.new(he.outputs['Color'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Coat Roughness'].default_value = 0.12
    return m


def obj(o, m, name=None):
    if name:
        o.name = name
    o.data.materials.append(m)
    for p in getattr(o.data, 'polygons', []):
        p.use_smooth = True
    return o


def box(size, loc, m, bevel=0.0, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        bv = o.modifiers.new('bv', 'BEVEL')
        bv.width = bevel
        bv.segments = 3
    return obj(o, m)


def cyl(r, h, loc, m, rot=(0, 0, 0), verts=48):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, rotation=rot, vertices=verts)
    return obj(bpy.context.object, m)


def sphere(r, loc, m, scale=(1, 1, 1), seg=32):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=seg // 2)
    o = bpy.context.object
    o.scale = scale
    return obj(o, m)


# ------------------------------------------------------------------ circuit board maps
BW, BH = 60 * MM, 34 * MM
PX = 4096
PY = int(PX * BH / BW)
s = PX / (BW / MM)  # pixels per mm


def P(xmm, ymm):  # board mm (origin centre, +y = front) -> pixel
    return (PX / 2 + xmm * s, PY / 2 - ymm * s)


# component placements (mm, board centre origin; +y toward the front of the mouse)
SENSOR = (2.0, -2.0)
LED = (-6.5, -4.5)
MCU = (-14.0, -9.0)
SW_L, SW_R = (-9.0, 11.0), (9.0, 11.0)
ENC = (0.0, 9.0)
USB = (0.0, -15.0)


def paint_maps():
    col = Image.new('RGB', (PX, PY), (12, 46, 30))
    met = Image.new('L', (PX, PY), 0)
    rou = Image.new('L', (PX, PY), 70)
    hei = Image.new('L', (PX, PY), 100)
    dc, dm, dr, dh = (ImageDraw.Draw(i) for i in (col, met, rou, hei))
    # subtle solder-mask mottling
    for _ in range(3000):
        x, y = R.uniform(0, PX), R.uniform(0, PY)
        rr = R.uniform(4, 30)
        dc.ellipse((x - rr, y - rr, x + rr, y + rr), fill=(10 + R.randint(0, 6), 42 + R.randint(0, 10), 27 + R.randint(0, 6)))
    col = col.filter(ImageFilter.GaussianBlur(6))
    dc = ImageDraw.Draw(col)
    pads = []
    def pad(xmm, ymm, wmm, hmm, gold=True):
        x, y = P(xmm, ymm)
        w, h = wmm * s / 2, hmm * s / 2
        pads.append((x, y))
        dc.rectangle((x - w, y - h, x + w, y + h), fill=(196, 156, 74) if gold else (190, 190, 186))
        dm.rectangle((x - w, y - h, x + w, y + h), fill=255)
        dr.rectangle((x - w, y - h, x + w, y + h), fill=55)
        dh.rectangle((x - w, y - h, x + w, y + h), fill=150)
    # traces: orthogonal / 45° runs between random points, copper under the mask
    def trace(pts, wmm=0.25):
        q = [P(*p) for p in pts]
        dc.line(q, fill=(22, 78, 48), width=max(2, int(wmm * s)), joint='curve')
        dh.line(q, fill=135, width=max(2, int(wmm * s)), joint='curve')
    hubs = [SENSOR, LED, MCU, SW_L, SW_R, ENC, USB]
    for _ in range(170):
        a = R.choice(hubs)
        x0, y0 = a[0] + R.uniform(-4, 4), a[1] + R.uniform(-4, 4)
        pts = [(x0, y0)]
        for _ in range(R.randint(2, 5)):
            x, y = pts[-1]
            d = R.choice(['h', 'v', 'd'])
            L = R.uniform(1.5, 9)
            if d == 'h':
                x += L * R.choice([-1, 1])
            elif d == 'v':
                y += L * R.choice([-1, 1])
            else:
                k = R.choice([-1, 1])
                x += L * 0.7 * k
                y += L * 0.7 * R.choice([-1, 1])
            pts.append((max(-29, min(29, x)), max(-16, min(16, y))))
        trace(pts, R.choice([0.18, 0.25, 0.4]))
        ex, ey = pts[-1]
        x, y = P(ex, ey)
        r1, r2 = 0.45 * s, 0.2 * s  # via: gold ring, dark hole
        dc.ellipse((x - r1, y - r1, x + r1, y + r1), fill=(196, 156, 74))
        dm.ellipse((x - r1, y - r1, x + r1, y + r1), fill=255)
        dc.ellipse((x - r2, y - r2, x + r2, y + r2), fill=(8, 8, 8))
        dh.ellipse((x - r2, y - r2, x + r2, y + r2), fill=40)
    # component footprints
    for k in range(8):
        pad(SENSOR[0] - 5.2, SENSOR[1] - 3.5 + k, 1.2, 0.6)
        pad(SENSOR[0] + 5.2, SENSOR[1] - 3.5 + k, 1.2, 0.6)
    for sw in (SW_L, SW_R):
        for dx in (-4.5, 0, 4.5):
            pad(sw[0] + dx, sw[1] - 3.8, 1.0, 1.6, gold=False)
    for k in range(6):
        for side in (-1, 1):
            pad(MCU[0] + side * 3.0, MCU[1] - 1.9 + k * 0.75, 0.6, 0.35)
            pad(MCU[0] - 1.9 + k * 0.75, MCU[1] + side * 3.0, 0.35, 0.6)
    # silkscreen
    try:
        font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', int(0.9 * s))
    except OSError:
        font = ImageFont.load_default()
    labels = [('U1', SENSOR, (-6, 6)), ('LED1', LED, (-1.5, 2.2)), ('U2', MCU, (-2, 4.5)), ('SW1', SW_L, (-2, -6.5)), ('SW2', SW_R, (-2, -6.5)),
              ('ENC1', ENC, (4.5, 0)), ('J1 USB', USB, (-3, -3)), ('R14', (12, -6), (0, 0)), ('C7', (16, 2), (0, 0)), ('C3', (-20, 4), (0, 0)), ('R2', (20, -10), (0, 0))]
    for t, (x, y), (ox, oy) in labels:
        dc.text(P(x + ox, y + oy), t, fill=(225, 228, 220), font=font)
        dh.text(P(x + ox, y + oy), t, fill=125, font=font)
    for (x, y) in (SW_L, SW_R):
        a, b = P(x - 6.8, y + 3.4), P(x + 6.8, y - 3.4)
        dc.rectangle((a[0], a[1], b[0], b[1]), outline=(225, 228, 220), width=int(0.15 * s))
    rou = rou.filter(ImageFilter.GaussianBlur(1))
    maps = {}
    for k, im in (('color', col), ('metal', met), ('rough', rou), ('height', hei.filter(ImageFilter.GaussianBlur(1.5)))):
        p = os.path.join(TEX, f'pcb_{k}.png')
        im.save(p)
        maps[k] = p
    return maps


t0 = time.time()
maps = paint_maps()
print(f'maps {time.time() - t0:.1f}s')

# ------------------------------------------------------------------ board + parts
pcb_m = tex_mat('PCB', maps)
board = box((BW, BH, 1.6 * MM), (0, 0, -0.8 * MM), pcb_m, bevel=0.2 * MM)
bpy.context.view_layer.objects.active = board
board.data.uv_layers.new()  # cube UVs are per-face; project the top face from above instead
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.cube_project(cube_size=1)
bpy.ops.object.mode_set(mode='OBJECT')
uv = board.data.uv_layers.active.data
for poly in board.data.polygons:
    for li in poly.loop_indices:
        v = board.data.vertices[board.data.loops[li].vertex_index].co
        uv[li].uv = (v.x / BW + 0.5, v.y / BH + 0.5)

black_ic = mat('IC epoxy', (0.018, 0.018, 0.02), rough=0.35, coat=0.3)
tin = mat('Tin', (0.85, 0.85, 0.83), metal=1, rough=0.25)
gold = mat('Gold', (1.0, 0.76, 0.38), metal=1, rough=0.2)
clear = mat('Clear plastic', (0.95, 0.97, 1.0), rough=0.03, trans=1, ior=1.49)
red_led = mat('LED epoxy', (1.0, 0.25, 0.2), rough=0.05, trans=0.9, ior=1.5, emit=(1.0, 0.08, 0.04), emit_k=6)
sw_body = mat('Switch body', (0.03, 0.03, 0.035), rough=0.45)
sw_plunger = mat('Switch plunger', (0.75, 0.08, 0.06), rough=0.35)
white_plastic = mat('Shell interior', (0.32, 0.33, 0.35), rough=0.6, sss=0.1)
rubber = mat('Rubber', (0.05, 0.05, 0.055), rough=0.8)
res_body = mat('Resistor', (0.02, 0.02, 0.02), rough=0.4)
cap_body = mat('Capacitor', (0.55, 0.42, 0.28), rough=0.45)

# optical sensor: black package with a lens aperture, gull-wing leads, clear lens under the board
sx, sy = SENSOR[0] * MM, SENSOR[1] * MM
box((9 * MM, 8.6 * MM, 2.6 * MM), (sx, sy, 1.3 * MM), black_ic, bevel=0.25 * MM)
cyl(1.4 * MM, 0.4 * MM, (sx, sy, 2.65 * MM), mat('Sensor window', (0.1, 0.02, 0.02), rough=0.05, emit=(1, 0.1, 0.05), emit_k=0.8))
for k in range(8):
    for side in (-1, 1):
        box((1.4 * MM, 0.35 * MM, 0.15 * MM), (sx + side * 5.0 * MM, sy + (-3.5 + k) * MM, 0.15 * MM), tin)
box((14 * MM, 11 * MM, 1.2 * MM), (sx, sy, -2.3 * MM), clear, bevel=0.4 * MM)  # lens / light-guide plate below
# LED + light pipe
lx, ly = LED[0] * MM, LED[1] * MM
cyl(1.5 * MM, 3.0 * MM, (lx, ly, 1.5 * MM), red_led)
sphere(1.5 * MM, (lx, ly, 3.0 * MM), red_led)
box((0.3 * MM, 0.3 * MM, 2.5 * MM), (lx - 0.8 * MM, ly, 0.0), tin)
box((0.3 * MM, 0.3 * MM, 2.5 * MM), (lx + 0.8 * MM, ly, 0.0), tin)
bpy.ops.object.light_add(type='POINT', location=(lx, ly, 2.2 * MM))
led_light = bpy.context.object
led_light.data.energy = 0.04
led_light.data.color = (1.0, 0.12, 0.06)
led_light.data.shadow_soft_size = 1.2 * MM
# microswitches (left/right buttons)
for sw in (SW_L, SW_R):
    x, y = sw[0] * MM, sw[1] * MM
    box((12.8 * MM, 5.8 * MM, 6.5 * MM), (x, y, 3.25 * MM), sw_body, bevel=0.3 * MM)
    box((2.6 * MM, 2.0 * MM, 1.4 * MM), (x - 2.0 * MM, y, 7.1 * MM), sw_plunger, bevel=0.3 * MM)
    for dx in (-4.5, 0, 4.5):
        box((0.6 * MM, 0.5 * MM, 2.0 * MM), (x + dx * MM, y - 3.6 * MM, 0.5 * MM), tin)
# controller chip
mx, my = MCU[0] * MM, MCU[1] * MM
box((5.2 * MM, 5.2 * MM, 0.9 * MM), (mx, my, 0.45 * MM), black_ic, bevel=0.1 * MM)
# scroll wheel: encoder + rubber-ribbed wheel standing up
ex, ey = ENC[0] * MM, ENC[1] * MM
box((6 * MM, 10 * MM, 6 * MM), (ex + 6 * MM, ey, 3 * MM), mat('Encoder', (0.7, 0.72, 0.74), metal=0.8, rough=0.35), bevel=0.3 * MM)
cyl(10 * MM, 6 * MM, (ex, ey, 9 * MM), rubber, rot=(0, math.pi / 2, 0), verts=96)
for k in range(40):  # ribs
    a = k / 40 * math.pi * 2
    box((6.4 * MM, 0.9 * MM, 0.7 * MM), (ex, ey + math.sin(a) * 10.1 * MM, 9 * MM + math.cos(a) * 10.1 * MM), rubber, rot=(-a, 0, 0))
# USB cable header
ux, uy = USB[0] * MM, USB[1] * MM
box((8 * MM, 4 * MM, 4 * MM), (ux, uy, 2 * MM), mat('Connector', (0.92, 0.92, 0.9), rough=0.5), bevel=0.2 * MM)
for k, c in enumerate([(0.7, 0.05, 0.04), (0.9, 0.9, 0.9), (0.05, 0.5, 0.15), (0.03, 0.03, 0.03)]):
    cyl(0.6 * MM, 14 * MM, (ux - 2.4 * MM + k * 1.6 * MM, uy - 9 * MM, 3.0 * MM), mat(f'wire{k}', c, rough=0.4), rot=(math.pi / 2, 0, 0), verts=16)
# SMD parts scattered (0603 resistors/caps)
for _ in range(70):
    x, y = R.uniform(-27, 27), R.uniform(-15, 15)
    if min(math.hypot(x - a, y - b) for a, b in (SENSOR, LED, MCU, SW_L, SW_R, ENC, USB)) < 7:
        continue
    rot = R.choice([0, math.pi / 2])
    body = R.choice([res_body, cap_body])
    box((1.6 * MM, 0.8 * MM, 0.45 * MM), (x * MM, y * MM, 0.23 * MM), body, bevel=0.05 * MM, rot=(0, 0, rot))
    for e in (-1, 1):
        ox, oy = (e * 0.7 * MM, 0) if rot == 0 else (0, e * 0.7 * MM)
        box((0.25 * MM, 0.82 * MM, 0.47 * MM) if rot == 0 else (0.82 * MM, 0.25 * MM, 0.47 * MM), (x * MM + ox, y * MM + oy, 0.23 * MM), tin)
# inside of the shell: a big dome with ribs and screw posts
bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(0, 0, -6 * MM), segments=96, ring_count=48)
dome = bpy.context.object
dome.scale = (40 * MM, 66 * MM, 34 * MM)
obj(dome, white_plastic, 'Shell')
for x in (-22, 22):
    cyl(2.2 * MM, 16 * MM, (x * MM, -6 * MM, 8 * MM), white_plastic)
    cyl(0.9 * MM, 16.2 * MM, (x * MM, -6 * MM, 8 * MM), mat('screw hole', (0.05, 0.05, 0.05), rough=0.8))

# ------------------------------------------------------------------ stand-in workers (cost test only)
def worker(loc, heading, colour):
    shell = mat(f'shell{colour}', colour, metal=0.85, rough=0.28, coat=0.5)
    eye = mat('eye', (0.2, 0.9, 1.0), emit=(0.4, 0.95, 1.0), emit_k=25)
    joint = mat('joint', (0.12, 0.12, 0.13), metal=0.9, rough=0.35)
    g = []
    g.append(sphere(0.55 * MM, (0, -0.2 * MM, 0.75 * MM), shell, scale=(0.8, 1.3, 0.7)))
    g.append(sphere(0.36 * MM, (0, 0.62 * MM, 0.85 * MM), shell))
    for ex_ in (-1, 1):
        g.append(sphere(0.11 * MM, (ex_ * 0.16 * MM, 0.9 * MM, 0.95 * MM), eye, seg=16))
        g.append(cyl(0.025 * MM, 0.9 * MM, (ex_ * 0.2 * MM, 0.9 * MM, 1.45 * MM), joint, rot=(0.6, ex_ * 0.3, 0), verts=8))
    for k in range(3):
        for side in (-1, 1):
            g.append(cyl(0.04 * MM, 0.9 * MM, (side * 0.55 * MM, (-0.55 + k * 0.45) * MM, 0.42 * MM), joint, rot=(0, side * 1.0, 0), verts=8))
    for o in g:
        o.location = Vector(o.location).copy()
        o.rotation_euler.z += heading
    # move the group: rotate around origin then translate
    for o in g:
        v = o.location
        c, s_ = math.cos(heading), math.sin(heading)
        o.location = (loc[0] + v.x * c - v.y * s_, loc[1] + v.x * s_ + v.y * c, loc[2] + v.z)


for k in range(24):
    a = k / 24 * math.pi * 2 + R.uniform(-0.1, 0.1)
    rr = R.uniform(6.2, 9.5)
    worker(((SENSOR[0] + math.cos(a) * rr) * MM, (SENSOR[1] + math.sin(a) * rr) * MM, 0.0), a + math.pi / 2 + R.uniform(-0.5, 0.5), (0.08, 0.32, 0.9))

# ------------------------------------------------------------------ light, camera, render
bpy.ops.object.light_add(type='AREA', location=(4 * MM, 14 * MM, 30 * MM))
key = bpy.context.object
key.data.energy = 0.22
key.data.size = 14 * MM
key.data.color = (1.0, 0.94, 0.86)
key.rotation_euler = (math.radians(25), 0, 0)
bpy.ops.object.light_add(type='AREA', location=(-18 * MM, -10 * MM, 12 * MM))
rim = bpy.context.object
rim.data.energy = 0.06
rim.data.size = 10 * MM
rim.data.color = (0.55, 0.75, 1.0)
rim.rotation_euler = (math.radians(60), math.radians(-40), 0)
w = bpy.data.worlds.new('w')
w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.01, 0.012, 0.016, 1)
sc.world = w

bpy.ops.object.camera_add(location=(9 * MM, -21 * MM, 4.2 * MM))
cam = bpy.context.object
sc.camera = cam
target = Vector(((SENSOR[0] - 0.5) * MM, (SENSOR[1] - 4.5) * MM, 1.6 * MM))
cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
cam.data.lens = 24
cam.data.sensor_width = 36
cam.data.dof.use_dof = True
cam.data.dof.focus_distance = (target - cam.location).length
cam.data.dof.aperture_fstop = 22.0
cam.data.clip_start = 0.5 * MM

sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = SAMPLES
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.02
sc.cycles.use_denoising = True
try:
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'
except TypeError:
    pass
sc.cycles.max_bounces = 6
sc.cycles.caustics_reflective = False
sc.cycles.caustics_refractive = False
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
sc.render.resolution_percentage = PCT
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Medium High Contrast'
sc.view_settings.exposure = -0.3
sc.render.filepath = OUT
sc.render.image_settings.file_format = 'PNG'
t1 = time.time()
bpy.ops.render.render(write_still=True)
print(f'render {time.time() - t1:.1f}s  samples {SAMPLES}  size {PCT}%  denoiser {sc.cycles.denoiser}')
