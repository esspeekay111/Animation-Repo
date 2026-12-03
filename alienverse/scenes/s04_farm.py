"""Scene 4 - Farm: Zuri in a straw hat with a basket of fresh vegetables, in
front of the corn field, red barn and windmill."""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from alienverse.lib import common as C
from alienverse.lib import props as P
from alienverse.lib import structures as ST
from alienverse.lib import accessories as AC
from alienverse.lib import character as CH
from alienverse.scenes.village_common import outdoor_base, warm_fill, run


def build(preview=False):
    scene = C.reset_scene()
    C.setup_render(scene, res=(1920, 1080), samples=160, preview=preview)
    outdoor_base(scene, seed=41, sun_az=230, sun_el=48, sky_strength=0.24, sun_energy=4.2, ring_center=(0, 25))
    env = C.collection("Set")
    ST.corn_field("CornL", (-9.5, 0.9, 0), rows=9, cols=25, row_gap=0.62, gap=0.34, coll=env, seed=1)
    ST.corn_field("CornR", (1.4, 0.9, 0), rows=9, cols=24, row_gap=0.62, gap=0.34, coll=env, seed=2)
    ST.barn("Barn", (5.5, 19.0, 0), rot_z=math.radians(-12), coll=env)
    ST.windmill("Windmill", (-6.5, 17.0, 0), rot_z=math.radians(15), coll=env, h=8.5)
    for i, (x, y) in enumerate(((7.4, 10.5), (8.5, 11.4), (-6.0, 12.0))):
        ST.hay_bale(f"Hay{i}", (x, y, 0.55), rot_z=0.4 * i, coll=env)
    P.fence("FarmFence", [(-12, 8.5, 0), (-4, 8.6, 0), (2, 8.6, 0), (12, 8.4, 0)], coll=env, seed=6)
    P.stone_path("FarmTrack", [(-0.3, -6, 0), (0.0, 3, 0), (0.6, 9, 0), (3.0, 13, 0)], width=1.4, coll=env, seed=3,
                 stone=0.3)
    P.tree("TreeA", (-12, 15, 0), height=9, seed=51, coll=env)
    P.tree("TreeB", (14, 18, 0), height=8, seed=52, palette="lime", coll=env)
    track = P.path_mask([(-0.3, -6, 0), (0.0, 3, 0), (0.6, 9, 0), (3.0, 13, 0)], 1.4)
    P.grass_patch("Grass", (30, 12), (0, -2.5, 0), density=1100, coll=env, exclude=[track], seed=1, children=10)
    P.grass_patch("GrassBack", (34, 10), (0, 12.5, 0), density=500, coll=env, exclude=[track, (5.5, 19, 5.5)], seed=2,
                  children=8)
    P.scatter_flowers("Flowers", (28, 6), (0, -3.5, 0), 500, coll=env, exclude=[track], seed=3)
    root, sk = CH.build_character("hold_basket", location=(0.0, -0.4, 0), rot_z=math.radians(-8))
    AC.straw_hat(root)
    import bpy
    bpy.context.view_layer.update()
    bk = AC.veg_basket(C.collection("Zuri"))
    cL, _, _ = CH.hand_frame(root, sk, "L")
    cR, _, _ = CH.hand_frame(root, sk, "R")
    mid = (cL + cR) / 2
    bk.location = (mid.x, mid.y - 0.03, mid.z - 0.06)
    bk.rotation_euler = (0, 0, 0.3)
    cam = C.camera(scene, (0.75, -2.7, 1.05), (0.0, 0.6, 1.1), lens=33, dof_target=(0, -0.45, 1.05), fstop=2.6)
    warm_fill(cam.location, (0, 3, 1.5))
    return scene


if __name__ == "__main__":
    run(build, "s04_farm.png")
