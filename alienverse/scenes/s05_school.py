"""Scene 5 - School: Zuri with her purple backpack makes a peace sign in front
of the village school with its big clock."""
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
    outdoor_base(scene, seed=51, sun_az=225, sun_el=45, sky_strength=0.24, sun_energy=4.2, ring_center=(0, 20))
    env = C.collection("Set")
    ST.school("School", (-2.5, 9.5, 0), rot_z=math.radians(8), coll=env)
    P.stone_path("SchoolPath", [(0.5, -6, 0), (0, 0, 0), (-1.6, 5.0, 0)], width=2.4, coll=env, seed=4, stone=0.34)
    for i, (x, y) in enumerate(((-9, 5.5), (5.5, 4.5), (8.5, 9), (-12, 10))):
        P.tree(f"Tree{i}", (x, y, 0), height=7.5 + i, seed=60 + i, palette=["green", "lime", "pink", "deep"][i], coll=env,
               leaves=i < 2)
    for i, (x, y) in enumerate(((-5.5, 4.6), (-3.8, 4.8), (1.2, 5.6), (2.8, 5.7), (4.4, 5.9))):
        P.bush(f"Hedge{i}", (x, y, 0), size=0.55, seed=70 + i, coll=env, flowers=[(1, 0.8, 0.1), None, (0.95, 0.2, 0.5)][i % 3])
    ST.bench("Bench", (3.6, 2.2, 0), rot_z=math.radians(-20), coll=env)
    CH.villager("Kid1", "stand", (-4.0, 6.2, 0), rot_z=math.radians(160), variant="mint", scale=0.75)
    CH.villager("Kid2", "hold_basket", (3.0, 6.8, 0), rot_z=math.radians(200), variant="blue", scale=0.72)
    path = P.path_mask([(0.5, -6, 0), (0, 0, 0), (-1.6, 5.0, 0)], 2.4)
    excl = [path, lambda x, y: y > 4.9 and -11 < x < 6]
    P.grass_patch("Lawn", (24, 14), (0, 0.0, 0), density=1100, coll=env, exclude=excl, seed=1, children=10)
    P.scatter_flowers("Flowers", (22, 12), (0, 0.0, 0), 700, coll=env, exclude=excl, seed=2)
    root, sk = CH.build_character("peace_stand", location=(0.6, -0.3, 0), rot_z=math.radians(-10))
    AC.backpack(root, sk)
    cam = C.camera(scene, (1.6, -3.1, 1.05), (-0.2, 1.5, 1.45), lens=30, dof_target=(0.6, -0.35, 1.1), fstop=2.8)
    warm_fill(cam.location, (0, 4, 2))
    return scene


if __name__ == "__main__":
    run(build, "s05_school.png")
