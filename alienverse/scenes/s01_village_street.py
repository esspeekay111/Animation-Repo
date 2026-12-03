"""Scene 1 - Village Street: Zuri sits on a stone ledge by the 'Alien Village'
sign, mushroom houses, fences and trees behind her."""
import os, sys, math, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import numpy as np
from alienverse.lib import common as C
from alienverse.lib import props as P
from alienverse.lib import character as CH
from alienverse.scenes.village_common import outdoor_base, warm_fill


def build(preview=False):
    scene = C.reset_scene()
    C.setup_render(scene, res=(1920, 1080), samples=160, preview=preview)
    outdoor_base(scene, seed=11, sun_az=230, sun_el=44, sky_strength=0.22, sun_energy=4.0)
    env = C.collection("Set")

    # street running from front-right to the back, curving left
    path_pts = [(3.4, -7, 0), (2.5, -1.0, 0), (2.2, 4, 0), (1.2, 9, 0), (-1.5, 16, 0), (-3, 24, 0)]
    P.stone_path("Street", path_pts, width=2.0, coll=env, seed=2, stone=0.34)
    on_path = P.path_mask(path_pts, 2.0)

    # stone ledge she sits on + the sign
    P.stone_wall("Ledge", (-1.35, 0.05, 0), (1.3, 0.05, 0), height=0.35, depth=0.6, coll=env, seed=3)
    P.wooden_sign("Sign", "Alien\nVillage", (-1.75, 0.75, 0), rot_z=math.radians(26), coll=env,
                  width=1.25, height=0.82, post_h=1.35)

    houses = [("H1", (-3.4, 5.6, 0), 0.45, 1.15, "purple", "red", 0),
              ("H2", (4.4, 7.8, 0), -0.6, 1.0, "pink", "blue", 1),
              ("H3", (-0.2, 11.0, 0), 0.10, 1.05, "blue", "red", 2),
              ("H4", (7.5, 14.0, 0), -0.7, 1.2, "purple", "yellow", 3),
              ("H5", (-8.0, 10.0, 0), 0.6, 1.1, "teal", "purple", 4),
              ("H6", (3.0, 18.5, 0), -0.2, 1.0, "orange", "green", 5),
              ("H7", (-6.0, 19.0, 0), 0.3, 1.25, "pink", "blue", 6),
              ("H8", (-12.5, 16.0, 0), 0.7, 1.0, "red", "green", 7)]
    for name, loc, rz, sc, cap, fr, sd in houses:
        P.mushroom_house(name, loc, rot_z=rz, scale=sc, cap=cap, frame=fr, seed=sd, coll=env)

    P.fence("Fence1", [(-6.5, 2.6, 0), (-4.5, 2.4, 0), (-2.0, 2.5, 0), (0.9, 2.7, 0)], coll=env, seed=1)
    P.fence("Fence2", [(3.5, 3.8, 0), (5.5, 3.5, 0), (7.8, 3.8, 0)], coll=env, seed=2)
    P.fence("Fence3", [(-1.8, 14.0, 0), (-4.0, 14.4, 0)], coll=env, seed=3)

    P.tree("TreeL", (-6.8, 6.0, 0), height=7.5, seed=4, palette="green", coll=env, leaves=True)
    P.tree("TreeR", (7.5, 9.0, 0), height=8.5, seed=5, palette="lime", coll=env, leaves=True)
    P.tree("TreeB", (2.5, 13.5, 0), height=9.0, seed=6, palette="deep", coll=env, leaves=True)
    P.tree("TreeP", (-10.5, 13, 0), height=7.0, seed=7, palette="pink", coll=env, leaves=True)
    P.tree("TreeR2", (11.5, 18, 0), height=9.5, seed=8, palette="green", coll=env)
    bushes = [(-4.6, 3.1, 0.55, (0.95, 0.2, 0.5)), (-1.8, 3.2, 0.5, None), (0.2, 3.3, 0.45, (1.0, 0.8, 0.1)),
              (5.8, 4.4, 0.6, (0.6, 0.2, 0.9)), (-2.2, 0.75, 0.42, (1.0, 0.95, 1.0)),
              (1.75, 0.85, 0.36, None), (-7.2, 3.5, 0.7, (0.95, 0.4, 0.1)), (7.6, 4.7, 0.55, None)]
    for i, (x, y, sz, col) in enumerate(bushes):
        P.bush(f"Bush{i}", (x, y, 0), size=sz, seed=20 + i, palette=["green", "lime"][i % 2], coll=env,
               flowers=col)

    P.tower("Tower1", (14, 42, 0), height=22, seed=1, coll=env, cap="blue")
    P.tower("Tower2", (-20, 48, 0), height=17, seed=2, coll=env, cap="purple")

    excl = [on_path] + [(h[1][0], h[1][1], 1.5 * h[3]) for h in houses]
    ledge = lambda x, y: (-1.45 < x < 1.4) and (-0.3 < y < 0.4)
    P.grass_patch("GrassNear", (14, 12), (0.5, 1.5, 0), density=1500, length=0.13, coll=env,
                  exclude=excl + [ledge], seed=1, children=10)
    P.grass_patch("GrassFar", (36, 26), (0, 19.5, 0), density=300, length=0.16, coll=env,
                  exclude=excl, seed=2, children=8, res=50)
    P.scatter_flowers("FlowersNear", (12, 10), (0.5, 2.0, 0), 800, coll=env, exclude=excl + [ledge], seed=3)
    P.scatter_flowers("FlowersFar", (30, 18), (0, 17, 0), 1500, coll=env, exclude=excl, seed=4, scale=1.3)

    CH.build_character("sit_chin", location=(-0.1, 0.06, 0), rot_z=math.radians(-14))
    cam = C.camera(scene, (1.05, -2.85, 0.92), (0.45, 0.4, 0.86), lens=32,
                   dof_target=(-0.1, -0.1, 0.95), fstop=2.2)
    warm_fill(cam.location, (0, 4, 1.5))
    return scene


if __name__ == "__main__":
    out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else "renders"
    t = time.time()
    scene = build(preview="--preview" in sys.argv)
    print("built in", time.time() - t)
    if "--blend" in sys.argv:
        import bpy
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, "s01_village_street.blend"))
    C.render_to(scene, os.path.join(out, "s01_village_street.png"))
    print("total", time.time() - t)
