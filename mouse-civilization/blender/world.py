# The world inside the mouse, built at real scale with 1 Blender unit = 1 mm (a leader is ~1 mm tall).
# A 60 x 34 mm circuit board under the inside of the plastic shell, with one district per department:
#   Sensor (Lumo)        optical sensor chip + lens, projection screen, picture conveyor
#   Illumination (Zippy) the red LED "lighthouse", reflector panels, dimmer crank
#   Processing (Cortex)  the controller chip under a three-tier control centre full of screens
#   Click (Bloop)        the two microswitches (red plungers) with gauge and alarm lamp
#   Communication (Volt) USB header, four cable wires carrying data packets, control tower, PA horns
# Plus the outside: shell exterior, wooden desk and the fingertip for the opening shot.
import math, os, random
import bpy, bmesh
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, '..', 'render', 'tex')
os.makedirs(TEX, exist_ok=True)
R = random.Random(7)

# district anchors (mm, board centre origin, +Y toward the front/buttons)
SENSOR = (3.0, -1.0)
LED = (-5.0, -5.5)
MCU = (-18.0, -7.0)
SW_L, SW_R = (-11.0, 11.0), (11.0, 11.0)
ENC = (0.0, 10.5)
USB = (9.0, -13.0)
TOWER = (17.0, -6.0)
BW, BH = 60.0, 34.0
SENSOR_TOP = 2.6
# Cortex's wall display states: X/Y of the latest movement (still, left, right, circling, frantic)
XY_STATES = ['xy0_0', 'xy-14_2', 'xy12_-1', 'xy9_9', 'xy-9_9', 'xy-9_-9', 'xy9_-9', 'xy38_-21', 'xy-41_17', 'xy27_33']
SW_TOP = 6.5


# ------------------------------------------------------------------ materials
def mat(name, color=(0.8, 0.8, 0.8), metal=0.0, rough=0.5, coat=0.0, emit=None, k=0.0, trans=0.0, ior=1.45, sss=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Coat Roughness'].default_value = 0.1
    b.inputs['Transmission Weight'].default_value = trans
    b.inputs['IOR'].default_value = ior
    b.inputs['Subsurface Weight'].default_value = sss
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = k
    return m


def noise_bump(m, scale=40.0, strength=0.15, dist=0.02, rough_var=0.0):
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = scale
    n.inputs['Detail'].default_value = 10
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = strength
    bump.inputs['Distance'].default_value = dist
    nt.links.new(n.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    if rough_var:
        mr = nt.nodes.new('ShaderNodeMapRange')
        base = b.inputs['Roughness'].default_value
        mr.inputs['To Min'].default_value = max(0, base - rough_var)
        mr.inputs['To Max'].default_value = min(1, base + rough_var)
        nt.links.new(n.outputs['Fac'], mr.inputs['Value'])
        nt.links.new(mr.outputs['Result'], b.inputs['Roughness'])
    return m


def tread(m, scale=3.2, strength=0.3):
    """Diamond tread-plate relief (two crossed wave bands, rotated 45 deg) + scuffed roughness."""
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Rotation'].default_value = (0, 0, math.radians(45))
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    waves = []
    for d in ('X', 'Y'):
        w = nt.nodes.new('ShaderNodeTexWave')
        w.wave_type = 'BANDS'
        w.bands_direction = d
        w.inputs['Scale'].default_value = scale
        w.inputs['Distortion'].default_value = 0.0
        nt.links.new(mp.outputs['Vector'], w.inputs['Vector'])
        waves.append(w)
    mul = nt.nodes.new('ShaderNodeMath')
    mul.operation = 'MULTIPLY'
    nt.links.new(waves[0].outputs['Fac'], mul.inputs[0])
    nt.links.new(waves[1].outputs['Fac'], mul.inputs[1])
    pw = nt.nodes.new('ShaderNodeMath')
    pw.operation = 'POWER'
    pw.inputs[1].default_value = 3.0
    nt.links.new(mul.outputs['Value'], pw.inputs[0])
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = strength
    bump.inputs['Distance'].default_value = 0.03
    nt.links.new(pw.outputs['Value'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = 2.0
    n.inputs['Detail'].default_value = 8
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['To Min'].default_value = 0.3
    mr.inputs['To Max'].default_value = 0.6
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    nt.links.new(n.outputs['Fac'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], b.inputs['Roughness'])
    return m


def image_mat(name, path, emit_k=0.0, rough=0.4, uv_obj=None, alpha=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = bpy.data.images.load(path, check_existing=True)
    t.interpolation = 'Cubic'
    nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    b.inputs['Specular IOR Level'].default_value = 0.05  # screens: the picture, not reflections
    if emit_k:
        nt.links.new(t.outputs['Color'], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = emit_k
    return m


# ------------------------------------------------------------------ geometry helpers
def finish(o, m, name=None, smooth=True, parent=None):
    if name:
        o.name = name
    if m is not None:
        o.data.materials.append(m)
    if smooth and hasattr(o.data, 'polygons'):
        for p in o.data.polygons:
            p.use_smooth = True
    if parent is not None:
        o.parent = parent
    return o


def box(size, loc, m, bevel=0.0, rot=(0, 0, 0), name=None, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        bv = o.modifiers.new('bv', 'BEVEL')
        bv.width = bevel
        bv.segments = 3
        bv.limit_method = 'ANGLE'
    return finish(o, m, name, smooth=False, parent=parent)


def cyl(r, h, loc, m, rot=(0, 0, 0), verts=40, name=None, r2=None, parent=None):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, rotation=rot, vertices=verts)
    else:
        bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r2, depth=h, location=loc, rotation=rot, vertices=verts)
    o = bpy.context.object
    o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons))
    for p in o.data.polygons:  # keep the caps flat
        if abs(p.normal.z) > 0.99 and rot == (0, 0, 0):
            p.use_smooth = False
    if m is not None:
        o.data.materials.append(m)
    if name:
        o.name = name
    if parent is not None:
        o.parent = parent
    return o


def sphere(r, loc, m, scale=(1, 1, 1), seg=32, name=None, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=seg // 2)
    o = bpy.context.object
    o.scale = scale
    return finish(o, m, name, parent=parent)


def torus(Rr, r, loc, m, rot=(0, 0, 0), name=None, parent=None):
    bpy.ops.mesh.primitive_torus_add(major_radius=Rr, minor_radius=r, location=loc, rotation=rot, major_segments=48, minor_segments=12)
    return finish(bpy.context.object, m, name, parent=parent)


def plane(size, loc, m, rot=(0, 0, 0), name=None, parent=None):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object
    o.scale = (size[0], size[1], 1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o, m, name, smooth=False, parent=parent)


def tube(points, r, m, name='tube', res=6):
    cd = bpy.data.curves.new(name, 'CURVE')
    cd.dimensions = '3D'
    cd.bevel_depth = r
    cd.bevel_resolution = 3
    cd.resolution_u = res
    cd.use_fill_caps = True
    sp = cd.splines.new('BEZIER')
    sp.bezier_points.add(len(points) - 1)
    for bp, p in zip(sp.bezier_points, points):
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = 'AUTO'
    o = bpy.data.objects.new(name, cd)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(m)
    return o


def look_at(o, target):
    o.rotation_euler = (Vector(target) - o.location).to_track_quat('-Z', 'Y').to_euler()


def hide_from_camera(o):
    o.visible_camera = False


# ------------------------------------------------------------------ painted textures (cached)
PX = 4096
PY = int(PX * BH / BW)
S = PX / BW  # pixels per mm


def P(x, y):
    return (PX / 2 + x * S, PY / 2 - y * S)


def paint_pcb():
    paths = {k: os.path.join(TEX, f'pcb2_{k}.png') for k in ('color', 'metal', 'rough', 'height')}
    if all(os.path.exists(p) for p in paths.values()):
        return paths
    col = Image.new('RGB', (PX, PY), (12, 46, 30))
    met = Image.new('L', (PX, PY), 0)
    rou = Image.new('L', (PX, PY), 70)
    hei = Image.new('L', (PX, PY), 100)
    dc, dm, dr, dh = (ImageDraw.Draw(i) for i in (col, met, rou, hei))
    for _ in range(3000):
        x, y = R.uniform(0, PX), R.uniform(0, PY)
        rr = R.uniform(4, 30)
        dc.ellipse((x - rr, y - rr, x + rr, y + rr), fill=(10 + R.randint(0, 6), 42 + R.randint(0, 10), 27 + R.randint(0, 6)))
    col = col.filter(ImageFilter.GaussianBlur(6))
    dc = ImageDraw.Draw(col)

    def pad(x, y, w, h, gold=True):
        a, b = P(x - w / 2, y + h / 2), P(x + w / 2, y - h / 2)
        dc.rectangle((a, b), fill=(196, 156, 74) if gold else (190, 190, 186))
        dm.rectangle((a, b), fill=255)
        dr.rectangle((a, b), fill=55)
        dh.rectangle((a, b), fill=150)

    def trace(pts, w=0.25):
        q = [P(*p) for p in pts]
        dc.line(q, fill=(22, 78, 48), width=max(2, int(w * S)), joint='curve')
        dh.line(q, fill=135, width=max(2, int(w * S)), joint='curve')

    hubs = [SENSOR, LED, MCU, SW_L, SW_R, ENC, USB, TOWER]
    for _ in range(200):
        a = R.choice(hubs)
        pts = [(a[0] + R.uniform(-4, 4), a[1] + R.uniform(-4, 4))]
        for _ in range(R.randint(2, 5)):
            x, y = pts[-1]
            d = R.choice('hvd')
            L = R.uniform(1.5, 9)
            if d == 'h':
                x += L * R.choice([-1, 1])
            elif d == 'v':
                y += L * R.choice([-1, 1])
            else:
                x += L * 0.7 * R.choice([-1, 1])
                y += L * 0.7 * R.choice([-1, 1])
            pts.append((max(-29, min(29, x)), max(-16, min(16, y))))
        trace(pts, R.choice([0.18, 0.25, 0.4]))
        x, y = P(*pts[-1])
        r1, r2 = 0.45 * S, 0.2 * S
        dc.ellipse((x - r1, y - r1, x + r1, y + r1), fill=(196, 156, 74))
        dm.ellipse((x - r1, y - r1, x + r1, y + r1), fill=255)
        dc.ellipse((x - r2, y - r2, x + r2, y + r2), fill=(8, 8, 8))
        dh.ellipse((x - r2, y - r2, x + r2, y + r2), fill=40)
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
    try:
        font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', int(0.9 * S))
    except OSError:
        font = ImageFont.load_default()
    for t, (x, y), (ox, oy) in [('U1', SENSOR, (-6.5, 6)), ('LED1', LED, (-2, 2.4)), ('U2', MCU, (-2, 6.5)), ('SW1', SW_L, (-2, -6.8)),
                                ('SW2', SW_R, (-2, -6.8)), ('ENC1', ENC, (5, 0)), ('J1 USB', USB, (-3, 3.5)), ('R14', (12, -1), (0, 0)),
                                ('C7', (22, 3), (0, 0)), ('C3', (-24, 4), (0, 0)), ('R2', (24, -12), (0, 0)), ('Y1', (-10, -13), (0, 0))]:
        dc.text(P(x + ox, y + oy), t, fill=(225, 228, 220), font=font)
        dh.text(P(x + ox, y + oy), t, fill=125, font=font)
    for (x, y) in (SW_L, SW_R):
        dc.rectangle((P(x - 6.8, y + 3.4), P(x + 6.8, y - 3.4)), outline=(225, 228, 220), width=int(0.15 * S))
    for k, im in (('color', col), ('metal', met), ('rough', rou.filter(ImageFilter.GaussianBlur(1))), ('height', hei.filter(ImageFilter.GaussianBlur(1.5)))):
        im.save(paths[k])
    return paths


def paint_picture(kind, n=0):
    """What the sensor 'sees': grayscale-ish macro photos of the desk (wood grain, a crumb)."""
    p = os.path.join(TEX, f'pic_{kind}_{n}.png')
    if os.path.exists(p):
        return p
    rr = random.Random(100 + n)
    W, H = 512, 384
    im = Image.new('RGB', (W, H), (120, 78, 44))
    d = ImageDraw.Draw(im)
    off = n * 40  # the pattern moves between frames (that's how the mouse measures motion)
    for y in range(-40, H + 40, 3):
        w = int(8 * math.sin((y + off) * 0.035) + 5 * math.sin((y + off) * 0.11))
        c = 100 + int(40 * math.sin((y + off) * 0.21) ** 2)
        d.line([(0, y + w), (W, y + w + int(6 * math.sin(y * 0.02)))], fill=(c + 40, int(c * 0.62) + 10, int(c * 0.32)), width=2)
    if kind == 'crumb':
        cx, cy = 260 - n * 30, 190 + n * 10
        for _ in range(60):
            a = rr.uniform(0, 6.28)
            r = rr.uniform(10, 60)
            d.ellipse((cx + math.cos(a) * r * 0.6 - 14, cy + math.sin(a) * r * 0.5 - 14, cx + math.cos(a) * r * 0.6 + 14, cy + math.sin(a) * r * 0.5 + 14),
                      fill=(200 + rr.randint(0, 40), 150 + rr.randint(0, 40), 80 + rr.randint(0, 30)))
    im = im.filter(ImageFilter.GaussianBlur(1.2)).convert('L').convert('RGB')
    im = Image.merge('RGB', [c.point(lambda v, f=f: int(v * f)) for c, f in zip(im.split(), (0.75, 0.95, 1.15))])
    d = ImageDraw.Draw(im)
    for x in range(0, W, 32):  # pixel grid of the sensor
        d.line([(x, 0), (x, H)], fill=(40, 90, 140), width=1)
    for y in range(0, H, 32):
        d.line([(0, y), (W, y)], fill=(40, 90, 140), width=1)
    d.rectangle((2, 2, W - 3, H - 3), outline=(120, 200, 255), width=4)
    im.save(p)
    return p


def paint_screen(kind, n=0):
    """Processing-centre screens: compare two frames, motion vectors, graphs, code."""
    p = os.path.join(TEX, f'scr_{kind}_{n}.png')
    if os.path.exists(p):
        return p
    rr = random.Random(200 + n * 7 + hash(kind) % 100)
    W, H = 640, 400
    im = Image.new('RGB', (W, H), (4, 22, 10))
    d = ImageDraw.Draw(im)
    try:
        f1 = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf', 34)
        f2 = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf', 20)
    except OSError:
        f1 = f2 = ImageFont.load_default()
    G = (90, 255, 120)
    if kind == 'compare':
        for i, x0 in enumerate((30, 340)):
            pic = Image.open(paint_picture('wood', i + n)).resize((270, 200))
            im.paste(pic, (x0, 60))
            d.rectangle((x0, 60, x0 + 270, 260), outline=G, width=3)
        d.text((30, 14), 'FRAME 4801', fill=G, font=f2)
        d.text((340, 14), 'FRAME 4802', fill=G, font=f2)
        d.line([(300, 160), (330, 160)], fill=(255, 220, 80), width=6)
        d.text((30, 290), 'dX = -3   dY = +1', fill=(255, 230, 90), font=f1)
        d.text((30, 345), 'MATCH 97.4%   ->  CURSOR', fill=G, font=f2)
    elif kind == 'vectors':
        for _ in range(140):
            x, y = rr.uniform(20, W - 20), rr.uniform(20, H - 20)
            d.line([(x, y), (x - 18, y - 6)], fill=G, width=2)
            d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(200, 255, 200))
        d.text((20, 10), 'OPTICAL FLOW', fill=G, font=f2)
    elif kind == 'graph':
        pts = [(x, H / 2 + 120 * math.sin(x * 0.03 + n) * math.exp(-x / 900)) for x in range(0, W, 6)]
        d.line(pts, fill=G, width=3)
        for x in range(0, W, 64):
            d.line([(x, 0), (x, H)], fill=(20, 70, 30))
        d.text((20, 10), 'DPI 1600  POLL 1000Hz', fill=G, font=f2)
    elif kind == 'illum':
        Y = (255, 215, 80)
        im.paste((24, 16, 2), (0, 0, W, H))
        d.text((24, 16), 'ILLUMINATION  LED-1', fill=Y, font=f2)
        d.ellipse((60, 90, 200, 230), outline=Y, width=6)
        for k in range(12):
            ang = k / 12 * math.tau
            d.line([(130 + 85 * math.cos(ang), 160 + 85 * math.sin(ang)), (130 + 110 * math.cos(ang), 160 + 110 * math.sin(ang))], fill=Y, width=5)
        d.text((260, 90), 'LEVEL   98%', fill=Y, font=f1)
        d.text((260, 150), 'CURRENT 21 mA', fill=Y, font=f2)
        d.text((260, 190), 'ANGLE   LOW', fill=Y, font=f2)
        d.text((24, 330), 'SURFACE: WOOD  CONTRAST OK', fill=Y, font=f2)
    elif kind == 'tx':
        O = (255, 170, 70)
        im.paste((26, 10, 2), (0, 0, W, H))
        d.text((24, 16), 'USB  ->  COMPUTER', fill=O, font=f1)
        for i in range(9):
            h = 40 + (rr.random() * 170)
            d.rectangle((40 + i * 62, 330 - h, 80 + i * 62, 330), fill=O)
        d.text((24, 350), 'REPORTS SENT  1000 / s', fill=O, font=f2)
    elif kind.startswith('xy'):
        # Cortex's wall: two consecutive images side by side, the matched patch in both, the shift and the result
        dxv, dyv = (int(v) for v in kind[2:].split('_'))
        base = Image.open(paint_picture('wood', 0)).convert('RGB')
        bw, bh = base.size
        cw, ch = int(bw * 0.62), int(bh * 0.62)
        ox, oy = (bw - cw) // 2, (bh - ch) // 2
        sc = 2.6
        prev = base.crop((ox, oy, ox + cw, oy + ch)).resize((270, 200))
        nxt = base.crop((int(ox + dxv * sc), int(oy - dyv * sc), int(ox + dxv * sc) + cw, int(oy - dyv * sc) + ch)).resize((270, 200))
        for i, (x0, pic) in enumerate(((30, prev), (340, nxt))):
            im.paste(pic, (x0, 60))
            d.rectangle((x0, 60, x0 + 270, 260), outline=G, width=3)
        k = 270 / cw
        px, py = 30 + 105, 60 + 70
        d.rectangle((px, py, px + 60, py + 60), outline=(255, 220, 80), width=4)
        qx, qy = 340 + 105 - dxv * sc * k, 60 + 70 + dyv * sc * k
        d.rectangle((qx, qy, qx + 60, qy + 60), outline=(255, 220, 80), width=4)
        d.text((30, 14), 'PREVIOUS IMAGE', fill=G, font=f2)
        d.text((340, 14), 'NEW IMAGE', fill=G, font=f2)
        cx0, cy0 = 470, 330
        if dxv or dyv:
            L_ = math.hypot(dxv, dyv)
            ex, ey = cx0 + 60 * dxv / L_, cy0 - 60 * dyv / L_
            d.line([(cx0, cy0), (ex, ey)], fill=(255, 220, 80), width=8)
            ang = math.atan2(ey - cy0, ex - cx0)
            d.polygon([(ex + 18 * math.cos(ang), ey + 18 * math.sin(ang)), (ex + 14 * math.cos(ang + 2.4), ey + 14 * math.sin(ang + 2.4)),
                       (ex + 14 * math.cos(ang - 2.4), ey + 14 * math.sin(ang - 2.4))], fill=(255, 220, 80))
        d.text((30, 290), f'X {dxv:+d}   Y {dyv:+d}', fill=(255, 230, 90), font=f1)
        d.text((30, 345), 'DIRECTION + DISTANCE', fill=G, font=f2)
    else:  # code
        for i in range(15):
            s = ''.join(rr.choice('0123456789ABCDEF ') for _ in range(36))
            d.text((16, 10 + i * 25), s, fill=G if i % 4 else (255, 230, 90), font=f2)
    im = im.filter(ImageFilter.GaussianBlur(0.6))
    im.save(p)
    return p


# ------------------------------------------------------------------ the build
def build(exterior=True):
    W = {}
    M = {}
    maps = paint_pcb()
    # PCB material
    pcb = bpy.data.materials.new('PCB')
    pcb.use_nodes = True
    nt = pcb.node_tree
    b = nt.nodes['Principled BSDF']

    def img(key, colour=True):
        n = nt.nodes.new('ShaderNodeTexImage')
        n.image = bpy.data.images.load(maps[key], check_existing=True)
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
    bump.inputs['Distance'].default_value = 0.04
    nt.links.new(he.outputs['Color'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Coat Weight'].default_value = 0.6
    b.inputs['Coat Roughness'].default_value = 0.12

    M['ic'] = noise_bump(mat('IC epoxy', (0.02, 0.02, 0.022), rough=0.45, coat=0.2), scale=8, strength=0.05, rough_var=0.12)
    M['tin'] = mat('Tin', (0.85, 0.85, 0.83), metal=1, rough=0.25)
    M['gold'] = mat('Gold', (1.0, 0.76, 0.38), metal=1, rough=0.2)
    M['clear'] = mat('Clear plastic', (0.95, 0.97, 1.0), rough=0.03, trans=1, ior=1.49)
    M['led'] = mat('LED epoxy', (1.0, 0.25, 0.2), rough=0.05, trans=0.85, ior=1.5, emit=(1.0, 0.08, 0.04), k=5)
    M['swbody'] = noise_bump(mat('Switch body', (0.03, 0.03, 0.035), rough=0.5), scale=10, strength=0.04)
    M['plunger'] = mat('Switch plunger', (0.75, 0.07, 0.05), rough=0.35)
    M['rubber'] = mat('Rubber', (0.05, 0.05, 0.055), rough=0.8)
    M['res'] = mat('Resistor', (0.02, 0.02, 0.02), rough=0.4)
    M['cap'] = mat('Capacitor', (0.55, 0.42, 0.28), rough=0.45)
    M['tant'] = mat('Tantalum', (0.85, 0.62, 0.08), rough=0.4)
    M['steel'] = mat('Steel', (0.62, 0.64, 0.68), metal=1, rough=0.22)
    M['dark'] = mat('Gunmetal', (0.1, 0.105, 0.12), metal=0.9, rough=0.35)
    M['white'] = mat('Connector', (0.92, 0.92, 0.9), rough=0.5)
    M['scaffold'] = noise_bump(mat('Scaffold', (0.55, 0.56, 0.6), metal=0.9, rough=0.4), scale=30, strength=0.05)
    M['deck'] = tread(mat('Deck plate', (0.2, 0.21, 0.23), metal=0.8, rough=0.45))

    # board
    board = box((BW, BH, 1.6), (0, 0, -0.8), pcb, bevel=0.2, name='Board')
    me_ = board.data
    me_.uv_layers.new()
    uv = me_.uv_layers.active.data
    for poly in me_.polygons:
        for li in poly.loop_indices:
            v = me_.vertices[me_.loops[li].vertex_index].co
            uv[li].uv = (v.x / BW + 0.5, v.y / BH + 0.5)
    W['board'] = board

    # ---------------- Sensor district
    sx, sy = SENSOR
    box((9, 8.6, SENSOR_TOP), (sx, sy, SENSOR_TOP / 2), M['ic'], bevel=0.25, name='SensorChip')
    W['sensor_window'] = cyl(1.4, 0.4, (sx, sy + 0.8, SENSOR_TOP + 0.05),
                             mat('Sensor window', (0.1, 0.02, 0.02), rough=0.05, emit=(1, 0.1, 0.05), k=0.8), name='SensorWindow')
    for k in range(8):
        for side in (-1, 1):
            box((1.4, 0.35, 0.15), (sx + side * 5.0, sy - 3.5 + k, 0.15), M['tin'])
    box((14, 11, 1.2), (sx, sy, -2.3), M['clear'], bevel=0.4, name='LensPlate')
    # ramp up to the chip roof + railing
    ramp = box((2.2, 7.0, 0.15), (sx - 5.7, sy - 1.0, 1.3), M['deck'], rot=(0, math.radians(-21), 0), name='SensorRamp')
    for k in range(9):  # rail posts on the roof edge
        cyl(0.06, 0.7, (sx - 4.3 + k * 1.07, sy - 4.2, SENSOR_TOP + 0.35), M['scaffold'], verts=8)
    tube([(sx - 4.3, sy - 4.2, SENSOR_TOP + 0.7), (sx + 4.3, sy - 4.2, SENSOR_TOP + 0.7)], 0.05, M['scaffold'], 'rail')
    # projection screen: a hologram frame above the lens showing what the sensor sees
    frame = box((5.4, 0.12, 4.0), (sx + 0.3, sy + 3.2, SENSOR_TOP + 3.6), M['dark'], bevel=0.05, name='ProjFrame')
    frame.rotation_euler = (math.radians(-12), 0, 0)
    W['proj'] = []
    for i, (kind, n) in enumerate([('wood', 0), ('wood', 1), ('crumb', 2), ('crumb', 3), ('wood', 4), ('crumb', 5)]):
        pm = image_mat(f'pic{i}', paint_picture(kind, n), emit_k=2.2, rough=0.6)
        pl = plane((5.0, 3.6), (0, -0.07, 0), pm, rot=(math.radians(90), 0, 0), name=f'ProjPic{i}', parent=frame)
        pl.hide_render = i != 0
        W['proj'].append(pl)
    for side in (-1, 1):
        cyl(0.08, 3.2, (sx + 0.3 + side * 2.5, sy + 3.7, SENSOR_TOP + 1.6), M['scaffold'], verts=8)
    # monitoring row between the sensor and the processing centre (draft 3: no conveyor; the images travel
    # as signals along the board's traces, and the blue team watches them arrive on these displays)
    c0, c1 = Vector((sx - 4.8, sy + 0.5, 0.0)), Vector((MCU[0] + 7.0, MCU[1] + 4.5, 0.0))
    d = c1 - c0
    L = d.length
    ang = math.atan2(d.y, d.x)
    W['belt'] = (c0 + Vector((0, 0, 0.85)), c1 + Vector((0, 0, 0.85)))   # the row's line (the crowd layout uses it)
    W['row_screens'] = []
    for k in range(3):
        p = c0 + d * (0.2 + 0.3 * k)
        stand = box((2.7, 0.14, 1.75), (p.x, p.y, 1.45), M['dark'], bevel=0.04, rot=(0, 0, ang), name=f'RowMonitor{k}')
        cyl(0.07, 0.6, (p.x, p.y, 0.3), M['scaffold'], verts=8)
        box((1.2, 0.5, 0.08), (p.x, p.y, 0.04), M['deck'], rot=(0, 0, ang))
        faces = []
        for side in (-1, 1):   # a display on both faces, one for each side of the row
            nx, ny = -math.sin(ang) * side * 0.075, math.cos(ang) * side * 0.075
            pics = []
            for i, (kind, n) in enumerate([('wood', 0), ('wood', 1), ('crumb', 2), ('crumb', 3), ('wood', 4), ('crumb', 5)]):
                pm = image_mat(f'pic{i}', paint_picture(kind, n), emit_k=2.0, rough=0.6)
                pl = plane((2.5, 1.55), (p.x + nx, p.y + ny, 1.45), pm, rot=(math.radians(90), 0, ang + (math.pi if side > 0 else 0)),
                           name=f'RowPic{k}_{side}_{i}')
                pl.hide_render = i != 0
                pics.append(pl)
            faces.append(pics)
        W['row_screens'].append(faces)
    # signal traces on the board: sensor -> processing (images), processing -> controller (movement),
    # switch -> controller (button), controller -> USB header
    W['trace_sensor'] = [(sx - 4.6, sy - 1.1, 0.1), (sx - 9.0, sy - 1.1, 0.1), (MCU[0] + 6.8, MCU[1] + 2.5, 0.1), (MCU[0] + 2.6, MCU[1] + 0.2, 0.1)]   # beside the monitoring row
    # ---------------- Illumination district
    lx, ly = LED
    cyl(1.5, 3.0, (lx, ly, 1.5), M['led'], name='LED')
    sphere(1.5, (lx, ly, 3.0), M['led'], name='LEDdome')
    box((0.3, 0.3, 2.5), (lx - 0.8, ly, 0.0), M['tin'])
    box((0.3, 0.3, 2.5), (lx + 0.8, ly, 0.0), M['tin'])
    bpy.ops.object.light_add(type='POINT', location=(lx, ly, 2.6))
    W['led_light'] = bpy.context.object
    W['led_light'].data.energy = 2.5e3
    W['led_light'].data.color = (1.0, 0.12, 0.06)
    W['led_light'].data.shadow_soft_size = 1.2
    W['led_light'].visible_camera = False
    W['led_mat'] = M['led']
    torus(2.6, 0.08, (lx, ly, 1.8), M['scaffold'], name='LEDring')
    cyl(2.5, 0.1, (lx, ly, 1.75), M['deck'], name='LEDdeck', verts=48)
    for k in range(6):
        a = k / 6 * math.tau
        cyl(0.07, 1.8, (lx + math.cos(a) * 2.45, ly + math.sin(a) * 2.45, 0.9), M['scaffold'], verts=8)
    W['mirrors'] = []
    mirror = mat('Mirror', (0.95, 0.95, 0.95), metal=1, rough=0.04)
    for k, a in enumerate((0.0, 3.4, 4.2, 4.75)):   # (the 4th clear of the illumination console)
        px, py = lx + math.cos(a) * 4.5, ly + math.sin(a) * 4.5
        cyl(0.07, 1.4, (px, py, 0.7), M['scaffold'], verts=8)
        m = box((1.6, 0.06, 1.2), (px, py, 1.9), mirror, bevel=0.03, name=f'Mirror{k}')
        m.rotation_euler = (0, 0, a + math.pi / 2)
        W['mirrors'].append(m)
    # illumination monitoring station (draft 3: replaces the crank): a console with an illumination meter
    cx_, cy_ = lx + 3.2, ly - 3.0
    a = math.radians(30)

    def lw(u, v):   # console-local (along, across) -> world
        return cx_ + u * math.cos(a) - v * math.sin(a), cy_ + u * math.sin(a) + v * math.cos(a)
    box((2.2, 0.9, 1.0), (cx_, cy_, 0.5), M['dark'], bevel=0.06, rot=(0, 0, a), name='IllumConsole')
    W['illum_bars'] = []
    for k in range(8):
        col = (1.0, 0.85, 0.2) if k < 6 else (1.0, 0.35, 0.1)
        bm_ = mat(f'Bar{k}', col, rough=0.3, emit=col, k=0.0)
        x_, y_ = lw(-0.75 + k * 0.215, -0.22)
        h_ = 0.08 + 0.04 * k
        box((0.15, 0.12, h_), (x_, y_, 1.0 + h_ / 2), bm_, rot=(0, 0, a), name=f'IllumBar{k}')
        W['illum_bars'].append(bm_)
    x_, y_ = lw(0.0, 0.3)
    box((2.0, 0.08, 1.0), (x_, y_, 1.55), M['dark'], bevel=0.03, rot=(0, 0, a), name='IllumScreenFrame')
    x_, y_ = lw(0.0, 0.25)
    plane((1.85, 0.88), (x_, y_, 1.55), image_mat('illum screen', paint_screen('illum'), emit_k=1.8, rough=0.5),
          rot=(math.radians(90), 0, a), name='IllumScreen')

    # ---------------- Processing centre (three tiers over the controller chip)
    mx, my = MCU
    box((5.2, 5.2, 0.9), (mx, my, 0.45), M['ic'], bevel=0.1, name='MCU')
    W['tiers'] = [0.0, 1.5, 3.0, 4.5]
    for lvl, (w_, h_, z) in enumerate(((13, 10, 1.5), (9.5, 7, 3.0), (6, 4.2, 4.5))):
        deck = box((w_, h_, 0.12), (mx, my, z - 0.06), M['deck'], bevel=0.03, name=f'Tier{lvl + 1}')
        for cx in (-1, 1):
            for cy in (-1, 1):
                cyl(0.1, z, (mx + cx * (w_ / 2 - 0.3), my + cy * (h_ / 2 - 0.3), z / 2), M['scaffold'], verts=8)
        # railing along the front edge
        tube([(mx - w_ / 2 + 0.2, my - h_ / 2 + 0.1, z + 0.45), (mx + w_ / 2 - 0.2, my - h_ / 2 + 0.1, z + 0.45)], 0.04, M['scaffold'], 'rail')
    # stairs between tiers
    for lvl, (x0, y0, z0) in enumerate(((mx + 6.5, my - 5.5, 0.0), (mx + 4.75, my - 3.6, 1.5), (mx + 3.0, my - 2.2, 3.0))):
        for s in range(6):
            box((1.0, 0.25, 0.06), (x0 - 0.3 - s * 0.0, y0 + s * 0.25, z0 + 0.25 * (s + 1)), M['deck'])
    W['screens'] = []
    kinds = ['compare', 'vectors', 'graph', 'code']
    scr_rng = random.Random(3)
    def screen(loc, size, rot_z, kind, n, tilt=10):
        fr = box((size[0] + 0.12, 0.08, size[1] + 0.12), loc, M['dark'], bevel=0.02, name='ScreenFrame')
        fr.rotation_euler = (math.radians(-tilt), 0, rot_z)
        pl = plane(size, (0, -0.045, 0), image_mat(f'scr{kind}{n}', paint_screen(kind, n), emit_k=1.5, rough=0.6), rot=(math.radians(90), 0, 0), name='Screen', parent=fr)
        W['screens'].append(fr)
        return fr
    # desks with screens along the front edge of every level, workers face +Y (screens face the camera side)
    W['desks'] = []
    for (n, y, z, w_) in ((5, my - 6.6, 0.0, 12.0), (4, my - 4.2, 1.5, 8.5), (3, my - 2.75, 3.0, 5.2)):
        for i in range(n):
            x = mx - w_ / 2 + w_ * (i + 0.5) / n
            box((1.4, 0.6, 0.45), (x, y + 0.15, z + 0.225), M['dark'], bevel=0.03)
            screen((x, y + 0.45, z + 0.95), (1.2, 0.75), 0, kinds[(i + n) % 4], i + n)
            W['desks'].append((x, y, z))
    # the big wall display above the top tier
    W['bigscreen'] = screen((mx, my + 2.6, 7.6), (6.0, 3.6), 0, 'compare', 0, tilt=6)
    # draft 3: the wall shows the real comparison: previous vs new image, the matched patch, X/Y and direction
    W['xy_states'] = {}
    base_pl = [c for c in W['bigscreen'].children if c.name.startswith('Screen')][0]
    base_pl.hide_render = True
    for key in XY_STATES:
        pl = plane((6.0, 3.6), (0, -0.046, 0), image_mat(f'scr{key}', paint_screen(key), emit_k=1.6, rough=0.6),
                   rot=(math.radians(90), 0, 0), name=f'XY_{key}', parent=W['bigscreen'])
        pl.hide_render = key != 'xy0_0'
        W['xy_states'][key] = pl
    cyl(0.12, 6.0, (mx - 2.8, my + 2.8, 4.6), M['scaffold'], verts=8)
    cyl(0.12, 6.0, (mx + 2.8, my + 2.8, 4.6), M['scaffold'], verts=8)
    # crystal oscillator nearby
    W['xtal'] = box((3.2, 1.4, 1.0), (-10.0, -13.5, 0.5), mat('Crystal can', (0.8, 0.8, 0.82), metal=1, rough=0.18), bevel=0.4)

    # ---------------- Click district (microswitches)
    W['plungers'] = []
    for i, sw in enumerate((SW_L, SW_R)):
        x, y = sw
        box((12.8, 5.8, SW_TOP), (x, y, SW_TOP / 2), M['swbody'], bevel=0.3, name=f'Switch{i}')
        pl = box((2.6, 2.0, 1.4), (x - 2.0, y, SW_TOP + 0.6), M['plunger'], bevel=0.3, name=f'Plunger{i}')
        W['plungers'].append(pl)
        for dx in (-4.5, 0, 4.5):
            box((0.6, 0.5, 2.0), (x + dx, y - 3.6, 0.5), M['tin'])
        # the button's actuator post hanging down from the shell
        post = cyl(0.9, 14.0, (x - 2.0, y, SW_TOP + 1.3 + 7.0), mat('Actuator', (0.3, 0.31, 0.33), rough=0.5), name=f'Actuator{i}')
        W.setdefault('actuators', []).append(post)
        # a ramp up the side of the switch
        stair = box((1.4, 0.12, 7.0), (x + 7.0, y - 1.2, SW_TOP / 2 - 0.2), M['deck'], rot=(math.radians(0), math.radians(-28), 0))
    sx_, sy_ = SW_L
    # click gauge on a pole and alarm lamp on the left switch roof
    cyl(0.1, 3.0, (sx_ + 4.5, sy_ + 1.5, SW_TOP + 1.5), M['scaffold'], verts=8)
    gauge = cyl(1.0, 0.25, (sx_ + 4.5, sy_ + 1.2, SW_TOP + 3.3), M['dark'], rot=(math.radians(90), 0, 0), name='Gauge')
    cyl(0.85, 0.27, (sx_ + 4.5, sy_ + 1.2, SW_TOP + 3.3), mat('Gauge face', (0.9, 0.88, 0.8), rough=0.4, emit=(1, 0.95, 0.85), k=0.4), rot=(math.radians(90), 0, 0))
    W['needle'] = box((0.06, 0.05, 0.75), (0, 0, 0.33), mat('Needle', (0.9, 0.05, 0.03), rough=0.4), name='Needle')
    piv = bpy.data.objects.new('NeedlePivot', None)
    bpy.context.collection.objects.link(piv)
    piv.location = (sx_ + 4.5, sy_ + 1.0, SW_TOP + 3.3)
    W['needle'].parent = piv
    piv.rotation_euler = (math.radians(90), math.radians(-50), 0)
    W['needle_pivot'] = piv
    W['alarm_mat'] = mat('Alarm', (0.9, 0.05, 0.03), rough=0.2, emit=(1, 0.06, 0.03), k=0.5)
    sphere(0.28, (sx_ + 5.5, sy_ - 2.3, SW_TOP + 0.28), W['alarm_mat'], name='AlarmLamp')
    bpy.ops.object.light_add(type='POINT', location=(sx_ + 5.5, sy_ - 2.3, SW_TOP + 1.0))
    W['alarm_light'] = bpy.context.object
    W['alarm_light'].data.energy = 0
    W['alarm_light'].data.color = (1, 0.08, 0.04)
    W['alarm_light'].data.shadow_soft_size = 0.6
    W['alarm_light'].visible_camera = False

    # ---------------- Scroll wheel
    ex, ey = ENC
    box((6, 10, 6), (ex + 6, ey, 3), mat('Encoder', (0.7, 0.72, 0.74), metal=0.8, rough=0.35), bevel=0.3)
    W['wheel'] = cyl(9.5, 6, (ex, ey, 11.5), M['rubber'], rot=(0, math.pi / 2, 0), verts=96, name='Wheel')
    bpy.context.view_layer.update()
    winv = W['wheel'].matrix_world.inverted()
    for k in range(40):
        a = k / 40 * math.tau
        rb = box((6.4, 0.9, 0.7), (ex, ey + math.sin(a) * 9.6, 11.5 + math.cos(a) * 9.6), M['rubber'], rot=(-a, 0, 0))
        rb.parent = W['wheel']
        rb.matrix_parent_inverse = winv

    # ---------------- Communication district (USB header, cable wires, packets, tower, PA horns)
    ux, uy = USB
    box((8, 4, 4), (ux, uy, 2), M['white'], bevel=0.2, name='USBheader')
    W['wires'] = []
    wire_cols = [(0.7, 0.05, 0.04), (0.9, 0.9, 0.9), (0.05, 0.5, 0.15), (0.03, 0.03, 0.03)]
    for k, c in enumerate(wire_cols):
        x = ux - 2.4 + k * 1.6
        pts = [(x, uy - 1.8, 2.6), (x, uy - 6, 1.6), (x * 0.6 + 2, uy - 14, 1.2), (1.5 + k * 0.5, -40, 2.0)]
        tube(pts, 0.55, mat(f'wire{k}', c, rough=0.4), f'Wire{k}')
        W['wires'].append(pts)
    cyl(3.2, 6, (2.5, -44, 2.0), M['rubber'], rot=(math.pi / 2, 0, 0), name='StrainRelief')
    W['packet_mat'] = mat('Packet', (1.0, 0.55, 0.15), rough=0.3, emit=(1.0, 0.5, 0.1), k=8)
    pulse_mat = mat('Signal', (0.45, 0.9, 1.0), rough=0.3, emit=(0.45, 0.9, 1.0), k=30)
    W['pulses'] = [box((1.0, 0.22, 0.1), (0, 0, -50), pulse_mat, bevel=0.04, name=f'Pulse{k}') for k in range(48)]
    W['trace_click'] = [(SW_L[0] - 2.0, SW_L[1] - 3.2, 0.1), (-8.0, 2.0, 0.1), (-1.2, -8.9, 0.1), (0.9, -12.0, 0.1)]
    W['trace_report'] = [(-11.3, -9.2, 0.1), (-6.8, -11.7, 0.1), (0.6, -12.6, 0.1)]
    W['trace_usb'] = [(3.9, -12.6, 0.1), (5.2, -12.9, 0.1)]
    # report pulses racing down the cable wires (draft 3: glowing signals, not boxes)
    W['wire_pulses'] = [box((1.1, 0.3, 0.3), (0, 0, -50), W['packet_mat'], bevel=0.12, name=f'WirePulse{k}') for k in range(40)]
    # the controller chip beside the USB header (Volt's step): it gathers movement + button and talks USB
    box((3.0, 3.0, 0.7), (2.25, -12.6, 0.35), M['ic'], bevel=0.08, name='Controller')
    for k in range(6):
        for side in (-1, 1):
            box((0.5, 0.18, 0.12), (2.25 + side * 1.7, -13.85 + k * 0.5, 0.06), M['tin'])
    sphere(0.12, (1.25, -11.6, 0.72), mat('Pin1', (0.6, 0.6, 0.6), rough=0.4), scale=(1, 1, 0.3))
    # transmission console (draft 3: replaces the packing table): Volt's team watches every report go out
    box((1.4, 5.0, 0.9), (17.0, -13.0, 0.45), M['dark'], bevel=0.05, name='TxConsole')
    W['tx_screens'] = []
    for k in range(3):
        scr = box((0.06, 1.35, 0.85), (17.55, -14.6 + k * 1.6, 1.45), mat(f'TxScreen{k}', (0.02, 0.02, 0.02), rough=0.3,
                  emit=(1.0, 0.55, 0.15), k=0.6), name=f'TxScreen{k}')
        W['tx_screens'].append(scr)
    W['tx_bars'] = []
    for k in range(10):   # live traffic bars on the console top: light up with each report
        bm_ = mat(f'TxBar{k}', (1.0, 0.55, 0.15), rough=0.3, emit=(1.0, 0.5, 0.1), k=0.0)
        box((0.14, 0.32, 0.05), (16.8, -15.0 + k * 0.45, 0.93), bm_, name=f'TxBar{k}')
        W['tx_bars'].append(bm_)
    # control tower (Volt's post)
    tx, ty = TOWER
    box((3.2, 3.2, 2.4), (tx, ty, 1.2), M['dark'], bevel=0.1, name='Tower')
    box((3.6, 3.6, 0.12), (tx, ty, 2.46), M['deck'], bevel=0.03)
    tube([(tx - 1.7, ty - 1.7, 3.0), (tx + 1.7, ty - 1.7, 3.0)], 0.04, M['scaffold'], 'rail')
    tube([(tx - 1.7, ty - 1.7, 3.0), (tx - 1.7, ty + 1.7, 3.0)], 0.04, M['scaffold'], 'rail')
    cyl(0.06, 5.0, (tx + 1.3, ty + 1.3, 5.0), M['scaffold'], verts=8)
    W['beacon_mat'] = mat('Beacon', (1.0, 0.5, 0.1), emit=(1.0, 0.45, 0.08), k=6)
    sphere(0.22, (tx + 1.3, ty + 1.3, 7.6), W['beacon_mat'], name='Beacon')
    for k in range(4):  # console lights
        box((0.5, 0.05, 0.3), (tx - 1.0 + k * 0.65, ty - 1.62, 1.6), mat(f'console{k}', (0.2, 1, 0.4) if k % 2 else (1, 0.6, 0.1), emit=(0.2, 1, 0.4) if k % 2 else (1, 0.6, 0.1), k=3))
    stair = box((1.2, 0.12, 3.0), (tx - 2.6, ty, 1.2), M['deck'], rot=(0, math.radians(-38), 0))
    # PA horns on poles around the board
    W['horns'] = []
    for (hx, hy, az) in ((-26, 0, -0.4), (26, 4, 3.6), (0, -16, 1.57), (-22, 14, -1.0), (22, -14, 2.4)):
        cyl(0.12, 9.0, (hx, hy, 4.5), M['scaffold'], verts=8)
        h = cyl(0.9, 1.8, (hx, hy, 9.0), mat('Horn', (0.75, 0.76, 0.78), metal=0.9, rough=0.3), r2=0.25, rot=(math.radians(80), 0, az), verts=24)
        W['horns'].append(h)

    # ---------------- SMD parts scattered (the city blocks)
    for _ in range(140):
        x, y = R.uniform(-28, 28), R.uniform(-16, 16)
        if min(math.hypot(x - a, y - b) for a, b in (SENSOR, LED, MCU, SW_L, SW_R, ENC, USB, TOWER)) < 7.5:
            continue
        if abs(y - (SENSOR[1] + MCU[1]) / 2) < 3 and MCU[0] < x < SENSOR[0]:
            continue
        rot = R.choice([0, math.pi / 2])
        big = R.random() < 0.15
        body = M['tant'] if big else R.choice([M['res'], M['cap']])
        sz = (3.2, 1.6, 1.2) if big else (1.6, 0.8, 0.45)
        box(sz, (x, y, sz[2] / 2), body, bevel=0.05, rot=(0, 0, rot))
        for e in (-1, 1):
            ox, oy = (e * sz[0] * 0.44, 0) if rot == 0 else (0, e * sz[0] * 0.44)
            box((0.25, sz[1] * 1.02, sz[2] * 1.04) if rot == 0 else (sz[1] * 1.02, 0.25, sz[2] * 1.04), (x + ox, y + oy, sz[2] / 2), M['tin'])

    # ---------------- shell (exterior glossy black plastic, interior moulded grey), base plate
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(0, 0, 0), segments=128, ring_count=64)
    sh = bpy.context.object
    bm = bmesh.new()
    bm.from_mesh(sh.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.02], context='VERTS')
    bm.to_mesh(sh.data)
    bm.free()
    sh.scale = (40, 66, 34)
    sh.location = (0, 0, -6)
    bpy.ops.object.transform_apply(scale=True)
    sh.name = 'Shell'
    for p in sh.data.polygons:
        p.use_smooth = True
    outside = noise_bump(mat('Shell outside', (0.025, 0.026, 0.03), rough=0.32, coat=0.15), scale=120, strength=0.05, dist=0.02, rough_var=0.06)
    inside = noise_bump(mat('Shell inside', (0.06, 0.062, 0.068), rough=0.55, emit=(0.82, 0.88, 1.0), k=0.012), scale=6, strength=0.12, dist=0.3)
    sh.data.materials.append(outside)
    sh.data.materials.append(inside)
    sol = sh.modifiers.new('wall', 'SOLIDIFY')
    sol.thickness = 1.6
    sol.offset = -1
    sol.material_offset = 1
    sol.material_offset_rim = 1
    W['shell'] = sh
    for (x, y) in ((-27, -14), (27, 14)):  # screw posts through the board corners, ending under the shell
        cyl(1.8, 20.4, (x, y, 6.2), inside, verts=32)
    cyl(45, 4, (0, 0, -6), mat('Base plate', (0.03, 0.03, 0.035), rough=0.5), verts=96).scale = (0.9, 1.45, 1)

    # ---------------- interior lighting: the dome glows faintly (light through the plastic) + work lamps
    def area(loc, size, energy, color, target=(0, 0, 0), name='lamp', cam=False):
        bpy.ops.object.light_add(type='AREA', location=loc)
        l = bpy.context.object
        l.name = name
        l.data.energy = energy
        l.data.size = size
        l.data.color = color
        look_at(l, target)
        if not cam:
            l.visible_camera = False
        return l
    W['dome_lights'] = [area((0, -6, 24), 40, 4e4, (0.85, 0.9, 1.0), (0, -4, 0), 'DomeGlow'),
                        area((0, 18, 20), 26, 1.25e4, (0.9, 0.93, 1.0), (0, 8, 0), 'DomeGlowFront')]
    W['dept_lights'] = {}
    def point(loc, energy, color, size=0.8, name='work'):
        bpy.ops.object.light_add(type='POINT', location=loc)
        l = bpy.context.object
        l.name = name
        l.data.energy = energy
        l.data.color = color
        l.data.shadow_soft_size = size
        l.visible_camera = False  # a lamp, not a glowing ball in the shot
        return l
    W['dept_lights']['sensor'] = point((SENSOR[0] - 1, SENSOR[1] - 6, 7), 6e3, (0.55, 0.75, 1.0), 2.0, 'SensorLamp')
    W['dept_lights']['processing'] = point((MCU[0] + 1, MCU[1] - 8, 8), 7.5e3, (0.6, 1.0, 0.65), 2.5, 'ProcLamp')
    W['dept_lights']['click'] = point((SW_L[0] + 1, SW_L[1] - 7, 12), 9e3, (1.0, 0.72, 0.6), 2.5, 'ClickLamp')
    W['dept_lights']['comms'] = point((USB[0] + 4, USB[1] + 2, 8), 6e3, (1.0, 0.75, 0.45), 2.5, 'CommsLamp')
    W['dept_lights']['illum'] = point((LED[0] + 2, LED[1] - 5, 6), 4e3, (1.0, 0.9, 0.6), 1.5, 'IllumLamp')

    # ---------------- outside: desk, finger, desk lamp light (the first shot)
    if exterior:
        wood = bpy.data.materials.new('Desk wood')
        wood.use_nodes = True
        nt = wood.node_tree
        b = nt.nodes['Principled BSDF']
        tc = nt.nodes.new('ShaderNodeTexCoord')
        mp = nt.nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (0.004, 0.05, 0.004)
        wave = nt.nodes.new('ShaderNodeTexWave')
        wave.wave_type = 'RINGS'
        wave.inputs['Scale'].default_value = 3.0
        wave.inputs['Distortion'].default_value = 6.0
        wave.inputs['Detail'].default_value = 6
        noise = nt.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = 0.08
        ramp_ = nt.nodes.new('ShaderNodeValToRGB')
        ramp_.color_ramp.elements[0].color = (0.16, 0.07, 0.025, 1)
        ramp_.color_ramp.elements[1].color = (0.42, 0.22, 0.09, 1)
        nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
        nt.links.new(mp.outputs['Vector'], wave.inputs['Vector'])
        nt.links.new(wave.outputs['Fac'], ramp_.inputs['Fac'])
        nt.links.new(ramp_.outputs['Color'], b.inputs['Base Color'])
        b.inputs['Roughness'].default_value = 0.38
        b.inputs['Coat Weight'].default_value = 0.4
        bmp = nt.nodes.new('ShaderNodeBump')
        bmp.inputs['Strength'].default_value = 0.1
        nt.links.new(wave.outputs['Fac'], bmp.inputs['Height'])
        nt.links.new(bmp.outputs['Normal'], b.inputs['Normal'])
        desk = plane((900, 900), (0, 0, -8.0), wood, name='Desk')
        W['desk'] = desk
        W['desk_map'] = mp
        # the fingertip: rounded capsule with skin SSS + nail
        skin = bpy.data.materials.new('Skin')
        skin.use_nodes = True
        sb = skin.node_tree.nodes['Principled BSDF']
        sb.inputs['Base Color'].default_value = (0.70, 0.50, 0.44, 1)
        sb.inputs['Subsurface Weight'].default_value = 0.55
        sb.inputs['Subsurface Radius'].default_value = (1.0, 0.35, 0.2)
        sb.inputs['Subsurface Scale'].default_value = 3.0
        sb.inputs['Roughness'].default_value = 0.48
        noise_bump(skin, scale=1.5, strength=0.25, dist=0.25)
        nail_m = mat('Nail', (0.86, 0.66, 0.6), rough=0.22, coat=0.8, sss=0.2)

        def make_finger(name, length=80, r=8.0):
            fing = bpy.data.objects.new(name, None)
            bpy.context.collection.objects.link(fing)
            bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=64, ring_count=32)
            tip = bpy.context.object
            tip.scale = (r, r * 1.19, r)
            bpy.ops.object.transform_apply(scale=True)
            finish(tip, skin, name + 'Tip', parent=fing)
            # slightly tapered shaft (thicker toward the knuckle)
            bpy.ops.mesh.primitive_cone_add(radius1=r * 1.1, radius2=r * 0.98, depth=length, location=(0, length / 2, 0),
                                            rotation=(math.pi / 2, 0, 0), vertices=64)
            shaft = bpy.context.object
            shaft.scale = (1.0, 1.0, 0.95)
            finish(shaft, skin, name + 'Shaft', parent=fing)
            # the nail: a sliver of a slightly larger fingertip, so it hugs the curve of the tip
            bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=64, ring_count=32)
            nail = bpy.context.object
            nail.scale = (r * 1.018, r * 1.19 * 1.012, r * 1.02)
            bpy.ops.object.transform_apply(scale=True)
            bpy.ops.mesh.primitive_cylinder_add(radius=1, depth=r * 2, location=(0, -r * 0.5, r), vertices=48)
            cutter = bpy.context.object
            cutter.scale = (r * 0.56, r * 0.55, 1)
            bpy.ops.object.transform_apply(scale=True)
            mod = nail.modifiers.new('cut', 'BOOLEAN')
            mod.operation = 'INTERSECT'
            mod.object = cutter
            bpy.context.view_layer.objects.active = nail
            bpy.ops.object.modifier_apply(modifier='cut')
            bpy.data.objects.remove(cutter, do_unlink=True)
            finish(nail, nail_m, name + 'Nail', parent=fing)
            return fing
        # the hand: an empty at the index fingertip; index + middle fingers on the buttons, palm over the back,
        # thumb on the left side
        hand = bpy.data.objects.new('Hand', None)
        bpy.context.collection.objects.link(hand)
        hand.location = (-14.2, 34.2, 29.3)
        f1 = make_finger('Finger', 78)
        f1.parent = hand
        f1.rotation_euler = (math.radians(22), 0, math.radians(-4))
        f2 = make_finger('Finger2', 88, 8.2)
        f2.parent = hand
        f2.location = (28.8, 3.3, -0.3)
        f2.rotation_euler = (math.radians(20), 0, math.radians(4))
        palm = sphere(1, (14.0, 108.0, 33.0), skin, scale=(36, 40, 15), seg=48, name='Palm', parent=hand)
        palm.rotation_euler = (math.radians(16), 0, 0)
        for dx in (-9.5, 9.2):  # knuckles
            sphere(9.5, (14.2 + dx, 74.0, 30.0), skin, name='Knuckle', parent=hand)
        thumb_pts = [(-16.0, 92.0, 20.0), (-22.0, 52.0, -2.0), (-17.0, 8.0, -15.0)]
        th = tube([tuple(Vector(p) + Vector(hand.location)) for p in thumb_pts], 9.2, skin, 'Thumb')
        th.parent = hand
        th.matrix_parent_inverse = hand.matrix_world.inverted()
        sphere(9.2, (-17.0, 8.0, -15.0), skin, name='ThumbTip', parent=hand)
        sphere(9.2, (-16.0, 92.0, 20.0), skin, name='ThumbBase', parent=hand)
        W['hand'] = hand
        W['finger'] = f1
        W['finger2'] = f2
        # the room light: big warm softbox + cool window fill (exterior only, hidden from the interior by the shell)
        W['room_lights'] = [area((-160, 60, 260), 220, 2.0e6, (1.0, 0.9, 0.78), (0, 0, 0), 'RoomKey'),
                            area((240, 160, 140), 260, 6e5, (0.7, 0.8, 1.0), (0, 0, 0), 'RoomFill')]
    world = bpy.data.worlds.new('w')
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.02, 0.022, 0.026, 1)
    world.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.0
    bpy.context.scene.world = world
    # ---------------- earthquake props: dust that the first click kicks up, warning lamps, loose kit that rattles
    import random as _r
    RD = _r.Random(5)
    dust_m = mat('Dust', (0.55, 0.52, 0.47), rough=0.95, emit=(0.9, 0.85, 0.78), k=0.12)
    bpy.ops.mesh.primitive_ico_sphere_add(radius=1, subdivisions=1, location=(0, 0, -60))
    mote = bpy.context.object
    mote.name = 'DustMote'
    mote.data.materials.append(dust_m)
    W['dust'] = []
    spots = [(SW_L[0] - 2.0, SW_L[1], SW_TOP, 3.5, 160), (SW_L[0], SW_L[1] - 5, 0.0, 6.0, 70), (SENSOR[0], SENSOR[1], SENSOR_TOP, 4.0, 45),
             (MCU[0], MCU[1] - 4, 0.0, 8.0, 60), (LED[0], LED[1], 1.8, 3.0, 25), (TOWER[0], TOWER[1] - 5, 0.0, 6.0, 40)]
    for (cx, cy, cz, rad, n) in spots:
        for _ in range(n):
            a, r_ = RD.uniform(0, math.tau), rad * math.sqrt(RD.random())
            o = mote.copy()
            bpy.context.collection.objects.link(o)
            sc = RD.uniform(0.008, 0.022) * (1.3 if cz == SW_TOP else 1.0)   # fine grit, not popcorn
            o.scale = (sc, sc, sc)
            o.location = (0, 0, -60)
            o['base'] = (cx + math.cos(a) * r_, cy + math.sin(a) * r_, cz)
            o['rise'] = RD.uniform(0.4, 2.2) * (1.6 if cz == SW_TOP else 1.0)
            o['drift'] = (RD.uniform(-0.6, 0.6), RD.uniform(-0.6, 0.6))
            o['seed'] = RD.uniform(0, 100)
            W['dust'].append(o)
    W['warn_mat'] = mat('Warning lamp', (0.9, 0.06, 0.03), rough=0.25, emit=(1, 0.07, 0.03), k=0.4)
    W['warn'] = []
    for (x, y, z) in ((SENSOR[0] - 4.2, SENSOR[1] - 3.9, SENSOR_TOP), (SENSOR[0] + 4.2, SENSOR[1] - 3.9, SENSOR_TOP),
                      (MCU[0] - 5.5, MCU[1] - 4.5, 4.5), (MCU[0] + 5.0, MCU[1] - 4.5, 4.5), (LED[0] + 2.4, LED[1] - 1.0, 1.8),
                      (TOWER[0] - 1.6, TOWER[1] - 1.6, 2.52), (TOWER[0] + 1.6, TOWER[1] - 1.6, 2.52), (SW_L[0] - 5.8, SW_L[1] - 2.6, SW_TOP)):
        W['warn'].append(sphere(0.16, (x, y, z + 0.12), W['warn_mat'], scale=(1, 1, 0.75), name='WarnLamp'))
    rattle = list(W.get('screens', [])) + list(W.get('mirrors', [])) + list(W.get('horns', [])) + list(W.get('warn', []))
    rattle += [o for o in bpy.data.objects if o.name.startswith(('Gauge', 'RowMonitor', 'IllumConsole', 'TxConsole'))]
    W['rattle'] = [(o, tuple(o.location)) for o in rattle if o.parent is None]
    W['M'] = M
    return W


def render_settings(samples=16, pct=100, w=720, h=1280, exposure=0.0):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.03
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except TypeError:
        pass
    sc.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    sc.cycles.max_bounces = 5
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 3
    sc.cycles.transmission_bounces = 4
    sc.cycles.transparent_max_bounces = 4
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.cycles.blur_glossy = 1.0
    sc.render.use_persistent_data = True
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = pct
    sc.render.fps = 24
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = exposure
    sc.render.image_settings.file_format = 'PNG'
