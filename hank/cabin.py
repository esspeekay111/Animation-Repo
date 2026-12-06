"""Airplane cabin for "Hank Started a Recline War on a Plane".

Narrow-body 3-3 cabin, rows 1..N along +Y (the nose is at -Y, passengers face
-Y). Every seat has a back that pivots at the hinge, so a recline is a single
rotation. The seat back has a thin lower half and a thick headrest at the top;
when the seat in front reclines, that headrest comes down over the laptop on
the tray behind it and squeezes the lid shut (see lid_max()).
"""
import math
import os
import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from alienverse.lib import common as C
from alienverse.lib.sdf import Grid, RoundBox, to_blender
from hank.toon import srgb, mat

ROW_PITCH = 0.85
SEAT_X = {"A": -1.40, "B": -0.92, "C": -0.44, "D": 0.44, "E": 0.92, "F": 1.40}
HINGE = Vector((0.0, 0.20, 0.44))       # seat-local back pivot
CUSHION_TOP = 0.44
PELVIS = Vector((0.0, -0.02, 0.44))     # seat-local passenger pelvis
TRAY_Z = 0.72
LAPTOP_GAP = 0.19                       # front-seat hinge -> laptop lid hinge (horizontal)
LID_L, BASE_D, BASE_T = 0.20, 0.21, 0.015
SEAT_TOP = 0.68


def row_y(r):
    return (r - 1) * ROW_PITCH


def seat_origin(r, letter):
    return Vector((SEAT_X[letter], row_y(r), 0.0))


# ------------------------------------------------------------------ lid squeeze
def _rear(zp):
    if zp <= 0.40:
        return 0.03
    if zp >= 0.46:
        return 0.13
    return 0.03 + 0.10 * (zp - 0.40) / 0.06


def _lid_ok(theta, phi, m=0.006, lid_t=0.012):
    """Is a lid at `phi` deg clear of the front seat back reclined `theta` deg?
    Works in the rear seat's frame; the front hinge is at y = -PITCH + 0.20."""
    th, ph = math.radians(theta), math.radians(phi)
    hy, hz = -ROW_PITCH + HINGE.y, HINGE.z
    yl, zb = hy + LAPTOP_GAP, TRAY_Z + BASE_T
    for s in (0.0, 0.25, 0.5, 0.75, 0.9, 1.0):
        for off in (0.0, lid_t):
            py = yl + s * LID_L * math.cos(ph) - off * math.sin(ph)
            pz = zb + s * LID_L * math.sin(ph) + off * math.cos(ph)
            dy, dz = py - hy, pz - hz
            yp = dy * math.cos(th) - dz * math.sin(th)
            zp = dy * math.sin(th) + dz * math.cos(th)
            if 0 <= zp <= SEAT_TOP and yp < _rear(zp) + m:
                return False
    return True


def lid_max(theta, open_deg=102.0):
    """Largest lid angle the reclined seat in front allows (0 = closed)."""
    if _lid_ok(theta, open_deg):
        return open_deg
    if not _lid_ok(theta, 0.0):
        return 0.0
    lo, hi = 0.0, open_deg
    for _ in range(24):
        mid = (lo + hi) / 2
        if _lid_ok(theta, mid):
            lo = mid
        else:
            hi = mid
    return lo


# ------------------------------------------------------------------ textures
def _font(size, bold=True):
    from PIL import ImageFont
    for p in ("/usr/share/fonts/opentype/inter/Inter-Black.otf" if bold else "/usr/share/fonts/opentype/inter/Inter-Medium.otf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def make_textures(outdir):
    """Laptop screens, keyboard, sky window, signs -> PNG files."""
    from PIL import Image, ImageDraw
    os.makedirs(outdir, exist_ok=True)
    out = {}

    def doc(path, title, sub, accent, lines=7, sent=False, heart=False):
        W, H = 600, 400
        im = Image.new("RGB", (W, H), (245, 246, 250))
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, W, 34), fill=accent)
        for i, c in enumerate(((255, 95, 87), (255, 189, 46), (39, 201, 63))):
            d.ellipse((12 + i * 22, 10, 26 + i * 22, 24), fill=c)
        if sent:
            d.rectangle((0, 34, W, H), fill=(236, 252, 240))
            cx, cy = W // 2, 170
            d.ellipse((cx - 70, cy - 70, cx + 70, cy + 70), fill=(39, 186, 90))
            d.line((cx - 38, cy + 2, cx - 10, cy + 32, cx + 42, cy - 30), fill=(255, 255, 255), width=18, joint="curve")
            f = _font(54)
            tw = d.textlength(title, font=f)
            d.text(((W - tw) / 2, 262), title, font=f, fill=(25, 120, 60))
            f2 = _font(26, bold=False)
            tw = d.textlength(sub, font=f2)
            d.text(((W - tw) / 2, 330), sub, font=f2, fill=(60, 110, 80))
        else:
            f = _font(50)
            d.text((34, 58), title, font=f, fill=(25, 30, 45))
            f2 = _font(26)
            d.text((36, 122), sub, font=f2, fill=(220, 60, 55))
            for i in range(lines):
                y = 178 + i * 28
                w = [480, 520, 440, 500, 360, 470, 300][i % 7]
                d.rounded_rectangle((36, y, 36 + w, y + 12), 6, fill=(190, 196, 210))
            d.rectangle((36 + 300 + 6, 178 + 6 * 28 - 6, 36 + 300 + 10, 178 + 6 * 28 + 18), fill=(40, 90, 230))
            if heart:
                f3 = _font(60)
                d.text((480, 40), "♥", font=_font(70), fill=(235, 70, 110))
        im.save(path)

    out["report"] = os.path.join(outdir, "screen_report.png")
    doc(out["report"], "REPORT", "DUE 9AM  ·  1 HOUR LEFT", (60, 110, 220))
    out["sent"] = os.path.join(outdir, "screen_sent.png")
    doc(out["sent"], "REPORT SENT", "on time. somehow.", (60, 110, 220), sent=True)
    out["granny"] = os.path.join(outdir, "screen_granny.png")
    doc(out["granny"], "MY BLOG", "KNITTING TIPS  ·  DUE 9AM", (200, 90, 160), heart=True)

    # keyboard
    im = Image.new("RGB", (600, 420), (54, 58, 66))
    d = ImageDraw.Draw(im)
    for r in range(5):
        for c in range(13):
            x, y = 22 + c * 43, 18 + r * 46
            d.rounded_rectangle((x, y, x + 37, y + 38), 6, fill=(28, 30, 35))
    d.rounded_rectangle((150, 18 + 5 * 46, 450, 18 + 5 * 46 + 38), 6, fill=(28, 30, 35))
    d.rounded_rectangle((200, 300, 400, 400), 12, fill=(64, 68, 77))
    out["keys"] = os.path.join(outdir, "keyboard.png")
    im.save(out["keys"])

    # sky through the windows
    W, H = 256, 384
    sky = np.zeros((H, W, 3), np.float32)
    top, hor = np.array((70, 140, 235)), np.array((185, 220, 250))
    for y in range(H):
        t = y / H
        sky[y] = top * (1 - t) + hor * t
    rng = np.random.default_rng(5)
    yy, xx = np.mgrid[0:H, 0:W]
    for _ in range(14):
        cx, cy, r = rng.uniform(0, W), rng.uniform(H * 0.45, H * 0.95), rng.uniform(18, 46)
        m = np.clip(1.2 - np.hypot((xx - cx) / 1.6, yy - cy) / r, 0, 1)[..., None]
        sky = sky * (1 - m) + np.array((250, 252, 255)) * m
    out["sky"] = os.path.join(outdir, "sky.png")
    Image.fromarray(np.clip(sky, 0, 255).astype(np.uint8)).save(out["sky"])

    # the sign
    W, H = 900, 260
    im = Image.new("RGB", (W, H), (255, 214, 40))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((10, 10, W - 10, H - 10), 22, outline=(20, 20, 20), width=12)
    f = _font(78)
    for i, line in enumerate(("THIS SEAT", "DOES NOT RECLINE")):
        tw = d.textlength(line, font=f)
        d.text(((W - tw) / 2, 30 + i * 100), line, font=f, fill=(20, 20, 20))
    out["sign"] = os.path.join(outdir, "sign.png")
    im.save(out["sign"])

    # exit sign
    im = Image.new("RGB", (300, 120), (20, 150, 70))
    d = ImageDraw.Draw(im)
    f = _font(80)
    tw = d.textlength("EXIT", font=f)
    d.text(((300 - tw) / 2, 6), "EXIT", font=f, fill=(240, 255, 240))
    out["exit"] = os.path.join(outdir, "exit.png")
    im.save(out["exit"])
    return out


def image_mat(name, path, emit=0.0, rough=0.4, emit_only=False):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt, L = m.node_tree.nodes, m.node_tree.links
    b = nt.get("Principled BSDF")
    tex = nt.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(path)
    tex.extension = 'CLIP'
    if emit_only:
        for n in list(nt):
            if n.type not in ('OUTPUT_MATERIAL', 'TEX_IMAGE'):
                nt.remove(n)
        em = nt.new("ShaderNodeEmission")
        em.inputs["Strength"].default_value = emit
        L.new(tex.outputs["Color"], em.inputs["Color"])
        L.new(em.outputs[0], nt.get("Material Output").inputs[0])
        return m
    L.new(tex.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    if emit > 0:
        L.new(tex.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = emit
    return m


def textured_plane(name, coll, w, h, material):
    """Plane in its local XZ plane facing -Y, UV 0..1."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[i].uv = c
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    C.assign(o, material)
    return o


# ------------------------------------------------------------------ seat parts (built once)
_MESH = {}


def _sdf_mesh(key, coll, build, voxel, decimate=0.35):
    if key in _MESH:
        return _MESH[key]
    lo, hi, prims = build()
    g = Grid(lo, hi, voxel)
    for p, k in prims:
        g.add(p, k)
    o = to_blender("tmp_" + key, g, coll, decimate=decimate)
    me = o.data
    bpy.data.objects.remove(o)
    me.name = key
    _MESH[key] = me
    return me


def RB(c, half, r):
    """Round box whose OUTER half-extents are `half` (the sdf RoundBox adds r)."""
    return RoundBox(c, tuple(h - r for h in half), r)


def seat_meshes(coll):
    back = _sdf_mesh("SeatBack", coll, lambda: ((-0.24, -0.13, -0.04), (0.24, 0.18, 0.72), [
        (RB((0, -0.03, 0.24), (0.215, 0.06, 0.24), 0.035), 0),
        (RB((0, 0.02, 0.56), (0.215, 0.11, 0.11), 0.06), 0.05)]), 0.0075)
    cushion = _sdf_mesh("SeatCushion", coll, lambda: ((-0.24, -0.29, 0.30), (0.24, 0.23, 0.47), [
        (RB((0, -0.035, 0.385), (0.215, 0.235, 0.05), 0.045), 0)]), 0.0075)
    arm = _sdf_mesh("Armrest", coll, lambda: ((-0.05, -0.27, 0.40), (0.05, 0.18, 0.68), [
        (RB((0, -0.04, 0.635), (0.026, 0.20, 0.026), 0.022), 0),
        (RB((0, 0.10, 0.52), (0.018, 0.04, 0.11), 0.015), 0.02)]), 0.006)
    # split the seat back material: fabric on the front, plastic shell at the rear
    if len(back.materials) == 0:
        back.materials.append(mat("SeatFabric", srgb(44, 88, 186), rough=0.85))
        back.materials.append(mat("SeatShell", srgb(206, 210, 218), rough=0.35, coat=0.2))
        for p in back.polygons:
            p.material_index = 1 if (p.normal.y > 0.35 and p.center.y > 0.0) else 0
        cushion.materials.append(mat("SeatFabric", srgb(44, 88, 186), rough=0.85))
        arm.materials.append(mat("ArmPlastic", srgb(70, 74, 86), rough=0.4))
    return back, cushion, arm


class Seat:
    def __init__(self, r, letter):
        self.r, self.letter = r, letter
        self.base = self.pivot = None


def _obj(name, me, coll, parent, loc=(0, 0, 0)):
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    o.parent = parent
    o.location = loc
    return o


def build_seat(coll, r, letter, tray_down=False, small=False):
    back_me, cush_me, _ = seat_meshes(coll)
    s = Seat(r, letter)
    base = bpy.data.objects.new(f"Seat{r}{letter}", None)
    coll.objects.link(base)
    base.location = seat_origin(r, letter)
    s.base = base
    _obj(f"Cush{r}{letter}", cush_me, coll, base)
    piv = bpy.data.objects.new(f"Pivot{r}{letter}", None)
    coll.objects.link(piv)
    piv.parent = base
    piv.location = HINGE
    piv.rotation_mode = 'XYZ'
    s.pivot = piv
    _obj(f"Back{r}{letter}", back_me, coll, piv)
    if not small:
        hr = _part("Headrest", coll, lambda: C.cube("Headrest", (0.34, 0.016, 0.17), bevel=0.008, coll=coll),
                   mat("HeadrestCloth", srgb(236, 238, 242), rough=0.9))
        _obj(f"HR{r}{letter}", hr, coll, piv, (0, -0.093, 0.565))
        if not tray_down:
            tr = _part("TrayClosed", coll, lambda: C.cube("TrayClosed", (0.33, 0.010, 0.22), bevel=0.012, coll=coll),
                       mat("TrayPlastic", srgb(178, 184, 196), rough=0.35))
            _obj(f"TrayC{r}{letter}", tr, coll, piv, (0, 0.034, 0.24))
            la = _part("Latch", coll, lambda: C.cube("Latch", (0.05, 0.012, 0.016), bevel=0.004, coll=coll),
                       mat("ArmPlastic", srgb(70, 74, 86)))
            _obj(f"Latch{r}{letter}", la, coll, piv, (0, 0.041, 0.37))
        pk = _part("Pocket", coll, lambda: C.cube("Pocket", (0.32, 0.012, 0.10), bevel=0.008, coll=coll),
                   mat("PocketDark", srgb(40, 50, 80), rough=0.9))
        _obj(f"Pocket{r}{letter}", pk, coll, piv, (0, 0.034, 0.065))
    leg = _part("SeatLeg", coll, lambda: C.cube("SeatLeg", (0.035, 0.40, 0.33), bevel=0.01, coll=coll),
                mat("SeatMetal", srgb(90, 94, 104), rough=0.35, metal=0.6))
    _obj(f"Leg{r}{letter}", leg, coll, base, (0, -0.02, 0.17))
    return s


def _part(key, coll, make, material):
    if key in _MESH:
        return _MESH[key]
    o = make()
    C.apply_modifiers(o) if hasattr(C, "apply_modifiers") else None
    C.assign(o, material)
    me = o.data
    bpy.data.objects.remove(o)
    _MESH[key] = me
    return me


def build_armrests(coll, r):
    _, _, arm_me = seat_meshes(coll)
    out = {}
    for x in (-1.64, -1.16, -0.68, -0.20, 0.20, 0.68, 1.16, 1.64):
        o = _obj(f"Arm{r}_{x:+.2f}", arm_me, coll, None, (x, row_y(r), 0.0))
        out[x] = o
    # recline buttons on the aisle armrests
    btn = _part("Button", coll, lambda: C.cylinder("Button", r=0.011, depth=0.006, seg=16, coll=coll),
                mat("ButtonSilver", srgb(200, 204, 214), rough=0.25, metal=0.7))
    for x in (-0.20, 0.20):
        _obj(f"Btn{r}_{x:+.2f}", btn, coll, None, (x - 0.012 * (1 if x > 0 else -1), row_y(r) - 0.17, 0.663))
    return out


# ------------------------------------------------------------------ laptop on a tray
class Laptop:
    pass


def build_tray_laptop(coll, r, letter, screen_path, keys_path, name="Laptop"):
    """Tray down + laptop for the passenger in row r (fixed to the floor frame)."""
    o = seat_origin(r, letter)
    lp = Laptop()
    tray_me = _part("TrayDown", coll, lambda: C.cube("TrayDown", (0.42, 0.28, 0.02), bevel=0.012, coll=coll),
                    mat("TrayPlastic", srgb(178, 184, 196), rough=0.35))
    hy = -ROW_PITCH + HINGE.y
    tray = _obj(f"Tray{r}{letter}", tray_me, coll, None, o + Vector((0, hy + LAPTOP_GAP + 0.14, TRAY_Z - 0.01)))
    lp.tray = tray
    body_m = mat("LaptopAlu", srgb(176, 182, 192), rough=0.3, metal=0.75)
    base = bpy.data.objects.new(f"{name}Base", None)
    coll.objects.link(base)
    base.location = o + Vector((0, hy + LAPTOP_GAP, TRAY_Z))
    lp.base = base
    bm = C.cube(f"{name}Body", (0.30, BASE_D, BASE_T), bevel=0.004, coll=coll)
    C.assign(bm, body_m)
    bm.parent = base
    bm.location = (0, BASE_D / 2, BASE_T / 2)
    kb = textured_plane(f"{name}Keys", coll, 0.27, 0.185, image_mat("KeysMat", keys_path, rough=0.6))
    kb.parent = base
    kb.rotation_euler = (math.radians(-90), 0, math.radians(180))
    kb.location = (0, BASE_D / 2 + 0.002, BASE_T + 0.0007)
    lid = bpy.data.objects.new(f"{name}Lid", None)
    coll.objects.link(lid)
    lid.parent = base
    lid.location = (0, 0.002, BASE_T)
    lid.rotation_mode = 'XYZ'
    lp.lid = lid
    shell = C.cube(f"{name}LidShell", (0.30, LID_L, 0.008), bevel=0.004, coll=coll)
    shell.data.transform(Matrix.Translation((0, LID_L / 2, 0.007)))
    C.assign(shell, body_m)
    shell.parent = lid
    # screen: on the lid face that faces the keyboard when closed (-Z in lid space)
    scr = textured_plane(f"{name}Screen", coll, 0.27, 0.175, image_mat(f"{name}ScreenMat", screen_path, emit=1.6, emit_only=True))
    scr.parent = lid
    scr.rotation_euler = (math.radians(90), 0, math.radians(180))
    scr.location = (0, LID_L / 2 + 0.006, 0.0010)
    lp.screen = scr
    bez = C.cube(f"{name}Bezel", (0.29, LID_L - 0.006, 0.0015), coll=coll)
    bez.data.transform(Matrix.Translation((0, LID_L / 2, 0.00225)))
    C.assign(bez, mat("Bezel", (0.01, 0.01, 0.012), rough=0.3))
    bez.parent = lid
    return lp


def set_screen(lp, path, frame):
    """Swap the screen image from `frame` on (keyed image_user frame offset trick:
    two screen planes, toggled)."""
    pass


# ------------------------------------------------------------------ cabin shell
def build_shell(coll, rows, tex):
    y0, y1 = row_y(1) - 1.55, row_y(rows) + 0.42
    prof = [(1.70, 0.0), (1.80, 0.22), (1.86, 0.62), (1.86, 1.30), (1.80, 1.50),
            (1.72, 1.60), (1.00, 2.18), (0.55, 2.26), (0.0, 2.28)]
    wall_m = mat("CabinWall", srgb(236, 236, 230), rough=0.55)
    for side, sx in (("R", 1), ("L", -1)):
        bm = bmesh.new()
        a = [bm.verts.new((sx * x, y0, z)) for x, z in prof]
        b = [bm.verts.new((sx * x, y1, z)) for x, z in prof]
        for i in range(len(prof) - 1):
            bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
        sh = C.mesh_from_bmesh("CabinShell" + side, bm, coll)
        sh.data.materials.append(wall_m)
        for p in sh.data.polygons:
            c = p.center
            if p.normal.dot(Vector((0, c.y, 1.0)) - c) < 0:
                p.flip()
    fl = C.cube("CabinFloor", (3.42, y1 - y0, 0.02), (0, (y0 + y1) / 2, -0.01), coll=coll)
    C.assign(fl, mat("Carpet", srgb(52, 62, 96), rough=0.95))
    # aisle runner
    ai = C.cube("AisleRunner", (0.40, y1 - y0, 0.004), ((0, (y0 + y1) / 2, 0.002)), coll=coll)
    C.assign(ai, C.noise_color_mat("AisleCarpet", srgb(70, 82, 130), srgb(56, 66, 108), scale=40, rough=0.95, bump=0.15))
    # overhead bins (both sides): long rounded boxes
    for s in (1, -1):
        bn = C.cube(f"Bins{s}", (0.78, y1 - y0, 0.44), (s * 1.38, (y0 + y1) / 2, 1.82), bevel=0.06, coll=coll)
        C.assign(bn, mat("BinWhite", srgb(240, 240, 236), rough=0.4, coat=0.2))
        # bin door grooves + handles
        for k in range(int((y1 - y0) / 1.7) + 1):
            y = y0 + 0.2 + k * 1.7
            g = C.cube("BinGroove", (0.012, 0.01, 0.40), (s * 0.99, y, 1.82), coll=coll)
            C.assign(g, mat("Groove", srgb(150, 150, 150), rough=0.5))
            h = C.cube("BinHandle", (0.012, 0.18, 0.03), (s * 0.985, y + 0.85, 1.66), bevel=0.008, coll=coll)
            C.assign(h, mat("ArmPlastic", srgb(70, 74, 86)))
        # passenger service strip under the bins with reading lights
        ps = C.cube(f"PSU{s}", (0.70, y1 - y0, 0.03), (s * 1.38, (y0 + y1) / 2, 1.585), coll=coll)
        C.assign(ps, mat("PSU", srgb(210, 212, 216), rough=0.5))
        # cove light strip on top of the bins
        cv = C.cube(f"Cove{s}", (0.04, y1 - y0, 0.02), (s * 0.97, (y0 + y1) / 2, 2.05), coll=coll)
        C.assign(cv, C.emission_mat("CoveLight", (1.0, 0.93, 0.82), 1.5))
    for r in range(1, rows + 1):
        y = row_y(r)
        for s in (1, -1):
            for dx in (0.0, 0.48):
                rl = C.cylinder("ReadLight", r=0.018, depth=0.01, seg=16, coll=coll)
                rl.location = (s * (0.95 + 0.18 + dx), y - 0.05, 1.568)
                C.assign(rl, mat("ReadLightOff", srgb(235, 235, 225), rough=0.2))
    # windows
    sky_m = image_mat("SkyWindow", tex["sky"], emit=1.2, emit_only=True)
    bezel_m = mat("WindowBezel", srgb(232, 232, 226), rough=0.45)
    shade_m = mat("WindowShade", srgb(245, 245, 240), rough=0.6)
    rng = np.random.default_rng(11)
    for r in range(1, rows + 1):
        y = row_y(r) + 0.05
        for s in (1, -1):
            w = textured_plane(f"Win{r}{s}", coll, 0.22, 0.32, sky_m)
            w.location = (s * 1.858, y, 1.0)
            w.rotation_euler = (0, 0, math.radians(-90 * s))
            bz = C.torus(f"WinBezel{r}{s}", 1.0, 0.07, maj=32, mino=8, coll=coll)
            bz.scale = (0.175, 0.125, 0.32)
            bz.location = (s * 1.85, y, 1.0)
            bz.rotation_euler = (0, math.radians(90), 0)
            C.assign(bz, bezel_m)
            sh = rng.uniform()
            if sh < 0.35:
                p = C.cube("Shade", (0.006, 0.23, 0.17), (s * 1.852, y, 1.08), coll=coll)
                C.assign(p, shade_m)
    # bulkheads
    fw = C.cube("FrontWall", (3.8, 0.05, 2.4), (0, y0 + 0.02, 1.2), coll=coll)
    C.assign(fw, mat("Bulkhead", srgb(226, 228, 232), rough=0.5))
    cur = C.cube("Curtain", (1.1, 0.03, 1.95), (0, y0 + 0.06, 0.98), bevel=0.01, coll=coll)
    C.assign(cur, mat("Curtain", srgb(48, 80, 170), rough=0.9))
    ex = textured_plane("ExitSign", coll, 0.30, 0.12, image_mat("ExitMat", tex["exit"], emit=2.5, emit_only=True))
    ex.location = (0, y0 + 0.09, 2.05)
    ex.rotation_euler = (0, 0, math.radians(180))
    rw = C.cube("RearWall", (3.8, 0.05, 2.4), (0, y1 + 0.02, 1.2), coll=coll)
    C.assign(rw, mat("Bulkhead", srgb(226, 228, 232)))
    ex2 = textured_plane("ExitSign2", coll, 0.30, 0.12, image_mat("ExitMat", tex["exit"]))
    ex2.location = (0, y1 - 0.01, 2.05)
    return y0, y1


def build_sign(coll, tex, r, letter):
    """THIS SEAT DOES NOT RECLINE placard on the rear wall above the last-row seat."""
    o = seat_origin(r, letter)
    y1 = row_y(r) + 0.42
    sg = textured_plane("NoReclineSign", coll, 0.46, 0.133, image_mat("SignMat", tex["sign"], emit=0.35, rough=0.4))
    sg.location = (o.x, y1 - 0.012, 1.37)
    return sg
