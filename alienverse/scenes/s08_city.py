"""Scene 8 - Futuristic City: Zuri, seen from behind, gazes at the glittering
skyline of the alien capital while flying cars zip past."""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import numpy as np
from alienverse.lib import common as C
from alienverse.lib import props as P
from alienverse.lib import structures as ST
from alienverse.lib import character as CH
from alienverse.scenes.village_common import warm_fill, run


def build(preview=False):
    scene = C.reset_scene()
    C.setup_render(scene, res=(1920, 1080), samples=160, preview=preview)
    C.sky_world(scene, sun_elev=22, sun_rot=200, strength=0.26)
    C.sun_dir(200, 24, energy=3.6, color=(1.0, 0.88, 0.75))
    env = C.collection("Set")
    rnd = np.random.default_rng(8)
    # observation deck
    deck = C.cube("Deck", (12, 6, 0.3), loc=(0, 0.5, -0.15), coll=env)
    C.assign(deck, P.mat("DeckTile", (0.75, 0.75, 0.82), (0.85, 0.85, 0.92), rough=0.55, scale=2, coat=0.1))
    rail = C.cube("Rail", (12, 0.06, 0.06), loc=(0, 3.4, 1.0), coll=env)
    C.assign(rail, C.principled("CityTrim", (0.92, 0.93, 0.98), rough=0.25, metal=0.6, coat=0.5))
    for i in range(13):
        post = C.cube(f"RailPost{i}", (0.05, 0.05, 1.0), loc=(-6 + i, 3.4, 0.5), coll=env)
        C.assign(post, C.principled("CityTrim", (0.92, 0.93, 0.98), rough=0.25, metal=0.6))
    glow = C.cube("DeckGlow", (12, 0.05, 0.03), loc=(0, 3.38, 0.03), coll=env)
    C.assign(glow, C.principled("CityGlow0", (0.4, 0.8, 1.0), emission=(0.4, 0.8, 1.0), emit_strength=6))
    # city below/behind
    ground = C.cube("CityGround", (600, 600, 1), loc=(0, 300, -30), coll=env)
    C.assign(ground, P.mat("CityFloor", (0.30, 0.35, 0.50), (0.40, 0.45, 0.60), rough=0.5, scale=0.05))
    k = 0
    for ring, (dmin, dmax, n, hmin, hmax) in enumerate(((55, 90, 14, 40, 75), (90, 150, 22, 50, 110),
                                                        (150, 260, 30, 60, 150))):
        for i in range(n):
            a = math.radians(rnd.uniform(35, 145))
            d = rnd.uniform(dmin, dmax)
            x, y = math.cos(a) * d * 1.5, math.sin(a) * d
            h = rnd.uniform(hmin, hmax)
            r = rnd.uniform(2.5, 5) * (1 + ring * 0.3)
            ST.city_tower(f"Tower{k}", (x, y, -30), h, r, seed=k, coll=env)
            k += 1
    # sky bridges + rings
    for i in range(6):
        y = rnd.uniform(40, 110)
        z = rnd.uniform(10, 50)
        br = C.cylinder(f"Bridge{i}", 0.8, rnd.uniform(30, 70), loc=(rnd.uniform(-60, 60), y, z), seg=12, coll=env)
        br.rotation_euler = (0, math.pi / 2, rnd.uniform(-0.3, 0.3))
        C.assign(br, C.principled("CityTrim", (0.92, 0.93, 0.98), rough=0.25, metal=0.6))
    cols = [(0.95, 0.3, 0.6), (0.3, 0.6, 1.0), (1.0, 0.75, 0.2), (0.6, 0.3, 0.95)]
    for i in range(10):
        ST.flying_car(f"Car{i}", (rnd.uniform(-40, 50), rnd.uniform(25, 90), rnd.uniform(3, 18)),
                      rot_z=rnd.uniform(-0.5, 0.5), color=cols[i % 4], coll=env)
    for i in range(5):
        P.cloud(f"Cloud{i}", (rnd.uniform(-150, 150), rnd.uniform(180, 260), rnd.uniform(40, 80)),
                size=rnd.uniform(25, 40), seed=i)
    # planters on the deck
    for i, x in enumerate((-4.5, 4.8)):
        pl = C.cylinder(f"Planter{i}", 0.5, 0.6, loc=(x, 2.4, 0.3), seg=32, coll=env)
        C.assign(pl, C.principled("CityTrim", (0.92, 0.93, 0.98), rough=0.25, metal=0.6))
        P.bush(f"PlantBush{i}", (x, 2.4, 0.55), size=0.55, seed=200 + i, coll=env, palette="teal",
               flowers=(0.9, 0.4, 1.0))
    CH.build_character("stand", location=(0.6, 1.2, 0), rot_z=math.radians(180 + 12),
                       extra_pose={"head": (-8, 0, 10)})
    cam = C.camera(scene, (1.6, -1.9, 1.3), (-0.4, 40, 5), lens=30, dof_target=(0.6, 1.2, 1.0), fstop=4.0)
    return scene


if __name__ == "__main__":
    run(build, "s08_city.png")
