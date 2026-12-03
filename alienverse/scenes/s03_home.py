"""Scene 3 - Home: Zuri sits on the front step of her red-spotted mushroom
home and flashes a peace sign."""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from alienverse.lib import common as C
from alienverse.lib import props as P
from alienverse.lib import character as CH
from alienverse.scenes.village_common import outdoor_base, warm_fill, run


def build(preview=False):
    scene = C.reset_scene()
    C.setup_render(scene, res=(1920, 1080), samples=160, preview=preview)
    outdoor_base(scene, seed=31, sun_az=240, sun_el=42, sky_strength=0.22, sun_energy=4.0)
    env = C.collection("Set")
    # her home right behind her (door faces the camera)
    P.mushroom_house("Home", (0.0, 1.75, 0), rot_z=0.0, scale=1.15, cap="red", frame="blue", seed=40, coll=env,
                     n_windows=2)
    P.mushroom_house("Neighbour", (-4.6, 3.6, 0), rot_z=0.5, scale=1.05, cap="pink", frame="red", seed=41, coll=env)
    P.mushroom_house("Neighbour2", (5.0, 6.0, 0), rot_z=-0.4, scale=1.1, cap="purple", frame="yellow", seed=42, coll=env)
    # wide stone step she sits on
    P.stone_wall("Step", (-0.75, 0.15, 0), (0.75, 0.15, 0), height=0.33, depth=0.55, coll=env, seed=8)
    P.stone_path("Walk", [(0, -0.2, 0), (0.3, -4, 0), (1.5, -9, 0)], width=1.2, coll=env, seed=9, stone=0.3)
    P.fence("PicketL", [(-3.2, -0.4, 0), (-1.2, -0.6, 0)], coll=env, seed=4)
    P.fence("PicketR", [(1.2, -0.6, 0), (3.4, -0.3, 0)], coll=env, seed=5)
    for i, (x, y, s, col) in enumerate(((-1.35, 0.6, 0.5, (1.0, 0.95, 1.0)), (1.4, 0.65, 0.5, (0.95, 0.2, 0.5)),
                                        (-2.3, 0.9, 0.6, (1.0, 0.8, 0.1)), (2.4, 1.0, 0.55, (0.6, 0.2, 0.9)),
                                        (-3.6, 0.4, 0.5, None), (3.7, 0.6, 0.5, (1.0, 0.4, 0.1)))):
        P.bush(f"Bush{i}", (x, y, 0), size=s, seed=60 + i, coll=env, flowers=col)
    P.tree("TreeL", (-6.5, 7.0, 0), height=8.0, seed=41, palette="green", coll=env, leaves=True)
    P.tree("TreeR", (3.0, 10.0, 0), height=9.0, seed=42, palette="lime", coll=env)
    P.tower("Tower", (-12, 40, 0), height=20, seed=4, coll=env, cap="teal")
    walk = P.path_mask([(0, -0.2, 0), (0.3, -4, 0), (1.5, -9, 0)], 1.2)
    excl = [walk, (0, 1.75, 1.9), (-4.6, 3.6, 1.7), (5.0, 6.0, 1.7), lambda x, y: -0.8 < x < 0.8 and -0.15 < y < 0.45]
    P.grass_patch("Grass", (14, 12), (0, 1.0, 0), density=1400, coll=env, exclude=excl, seed=1, children=10)
    P.scatter_flowers("Flowers", (12, 10), (0, 1.0, 0), 1100, coll=env, exclude=excl, seed=2)
    CH.build_character("sit_peace", location=(0.0, 0.12, 0), rot_z=math.radians(-6))
    cam = C.camera(scene, (0.65, -2.55, 0.85), (0.05, 0.4, 0.95), lens=34, dof_target=(0, -0.05, 0.95), fstop=2.4)
    warm_fill(cam.location, (0, 2, 1.5))
    return scene


if __name__ == "__main__":
    run(build, "s03_home.png")
