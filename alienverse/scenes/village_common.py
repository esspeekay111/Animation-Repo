"""Shared outdoor set dressing: ground + hills, sky, sun, clouds, distant trees."""
import math
import numpy as np
from alienverse.lib import common as C
from alienverse.lib import props as P


def outdoor_base(scene, seed=0, sun_az=235, sun_el=38, sky_strength=0.35, sun_energy=4.2,
                 ground_size=220, flat_radius=22, hills=4.0, clouds=True, ring_trees=True,
                 ring_center=(0, 10), ring_r=(32, 60)):
    rnd = np.random.default_rng(seed)
    C.sky_world(scene, sun_elev=sun_el, sun_rot=math.radians(sun_az) if False else sun_az - 90,
                strength=sky_strength)
    C.sun_dir(sun_az, sun_el, energy=sun_energy, angle=2.0)
    env = C.collection("Environment")
    g = P.ground(ground_size, 160, hills=hills, coll=env, flat_radius=flat_radius, seed=seed)
    if clouds:
        for i in range(9):
            a = math.radians(rnd.uniform(30, 150))
            d = rnd.uniform(80, 140)
            P.cloud(f"Cloud{i}", (math.cos(a) * d * 1.3, math.sin(a) * d, rnd.uniform(22, 40)),
                    size=rnd.uniform(14, 26), seed=seed + i)
    if ring_trees:
        bg = C.collection("Background")
        for i in range(46):
            a = rnd.uniform(0, 2 * math.pi)
            r = rnd.uniform(*ring_r)
            x, y = ring_center[0] + math.cos(a) * r, ring_center[1] + math.sin(a) * r
            if y < -8:
                continue
            pal = ["green", "lime", "deep", "teal", "pink"][int(rnd.integers(5))] if rnd.random() < 0.9 else "pink"
            P.tree(f"BgTree{i}", (x, y, hill_z(x, y, hills, flat_radius, seed) - 0.3),
                   height=rnd.uniform(7, 13), seed=seed * 100 + i, palette=pal, coll=bg, lod="low")
    return g


def warm_fill(cam_loc, target, energy=2500, dist=14, size=14, color=(1.0, 0.86, 0.70)):
    """Big soft warm light behind the camera (the 'bounce' animated films use)."""
    from mathutils import Vector
    c, t = Vector(cam_loc), Vector(target)
    d = (c - t)
    d.z = 0
    d.normalize()
    loc = t + d * dist + Vector((0, 0, dist * 0.45))
    return C.area_light("WarmFill", tuple(loc), tuple(t), energy=energy, size=size, color=color, shape='DISK')


def hill_z(x, y, hills, flat_radius, seed):
    """Height of the ground mesh at (x, y) (matches props.ground)."""
    rnd = np.random.default_rng(seed)
    ph = rnd.uniform(0, 6.28, 6)
    d = math.hypot(x, y)
    w = min(1.0, max(0.0, (d - flat_radius) / (flat_radius * 1.5)))
    h = (math.sin(x * 0.06 + ph[0]) * math.cos(y * 0.05 + ph[1]) * 0.6 +
         math.sin(x * 0.13 + ph[2]) * math.sin(y * 0.11 + ph[3]) * 0.3 +
         math.sin(x * 0.27 + y * 0.21 + ph[4]) * 0.1)
    return h * hills * w + hills * 0.6 * w


def run(build, fname):
    """Standard CLI: python3 sNN_x.py [--preview] [--out DIR]"""
    import sys, os, time
    out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else "renders"
    t = time.time()
    scene = build(preview="--preview" in sys.argv)
    print("built in", round(time.time() - t, 1))
    C.render_to(scene, os.path.join(out, fname))
    print("total", round(time.time() - t, 1))
