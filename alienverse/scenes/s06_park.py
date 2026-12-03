"""Scene 6 - Park: Zuri leaps for joy beside the swings and slide."""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from alienverse.lib import common as C
from alienverse.lib import props as P
from alienverse.lib import structures as ST
from alienverse.lib import character as CH
from alienverse.scenes.village_common import outdoor_base, warm_fill, run


def build(preview=False):
    scene = C.reset_scene()
    C.setup_render(scene, res=(1920, 1080), samples=160, preview=preview)
    outdoor_base(scene, seed=61, sun_az=220, sun_el=50, sky_strength=0.24, sun_energy=4.3)
    env = C.collection("Set")
    sand = C.cylinder("SandPit", 4.8, 0.06, loc=(1.0, 4.2, 0.0), seg=64, coll=env)
    sand.scale = (1.35, 1, 1)
    C.assign(sand, P.mat("PlaySand", (0.58, 0.40, 0.22), (0.72, 0.54, 0.33), rough=0.95, scale=30, bump=0.4))
    ST.swing_set("Swings", (-2.6, 4.2, 0), rot_z=math.radians(12), coll=env, seats=2)
    ST.slide_tower("Slide", (3.2, 4.8, 0), rot_z=math.radians(-35), coll=env)
    ST.bench("Bench", (-5.2, 1.5, 0), rot_z=math.radians(30), coll=env)
    for i, (x, y, h, pal) in enumerate(((-7.5, 7.5, 8.5, "green"), (7.5, 8.0, 9.0, "lime"), (0.5, 12, 9.5, "deep"),
                                        (-3.5, 13, 7.5, "pink"), (10.5, 3.0, 7.5, "green"))):
        P.tree(f"Tree{i}", (x, y, 0), height=h, seed=80 + i, palette=pal, coll=env, leaves=i < 3)
    for i, (x, y) in enumerate(((-6.4, 3.0), (6.2, 2.5), (-1.2, 9.2))):
        P.bush(f"Bush{i}", (x, y, 0), size=0.6, seed=90 + i, coll=env, flowers=[(1, 0.3, 0.6), (1, 0.8, 0.1), None][i])
    P.stone_path("ParkPath", [(-9, -1.0, 0), (-3, -0.6, 0), (3, -0.8, 0), (10, -0.3, 0)], width=1.5, coll=env, seed=6,
                 stone=0.3)
    CH.villager("KidSwing", "stand", (-3.0, 5.6, 0), rot_z=math.radians(190), variant="teal", scale=0.7)
    pathm = P.path_mask([(-9, -1.0, 0), (-3, -0.6, 0), (3, -0.8, 0), (10, -0.3, 0)], 1.5)
    excl = [pathm, lambda x, y: ((x - 1.0) / 1.35) ** 2 + (y - 4.2) ** 2 < 4.8 ** 2]
    P.grass_patch("Grass", (24, 18), (0, 3.0, 0), density=1100, coll=env, exclude=excl, seed=1, children=10)
    P.scatter_flowers("Flowers", (22, 16), (0, 3.0, 0), 900, coll=env, exclude=excl, seed=2)
    CH.build_character("jump", location=(0.2, 1.2, 0.18), rot_z=math.radians(-8))
    cam = C.camera(scene, (0.9, -2.6, 0.95), (0.0, 2.0, 1.25), lens=30, dof_target=(0.2, 1.1, 1.2), fstop=2.8)
    warm_fill(cam.location, (0, 3, 1.5))
    return scene


if __name__ == "__main__":
    run(build, "s06_park.png")
