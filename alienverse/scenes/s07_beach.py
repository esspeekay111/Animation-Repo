"""Scene 7 - Beach: Zuri relaxes on her towel with sunglasses on her head;
umbrella, palms, beach ball and the turquoise sea."""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from alienverse.lib import common as C
from alienverse.lib import props as P
from alienverse.lib import structures as ST
from alienverse.lib import accessories as AC
from alienverse.lib import character as CH
from alienverse.scenes.village_common import warm_fill, run


def build(preview=False):
    scene = C.reset_scene()
    C.setup_render(scene, res=(1920, 1080), samples=160, preview=preview)
    C.sky_world(scene, sun_elev=40, sun_rot=150, strength=0.24)
    C.sun_dir(230, 40, energy=4.4)
    env = C.collection("Set")
    sand = P.ground(240, 160, hills=0.0, coll=env, name="Sand")
    C.assign(sand, P.mat("BeachSand", (0.80, 0.62, 0.40), (0.92, 0.78, 0.55), rough=0.95, scale=12, bump=0.5,
                         bump_dist=0.01, detail=8))
    for v in sand.data.vertices:
        # slope down into the sea beyond y = 6
        if v.co.y > 5:
            v.co.z = -(v.co.y - 5) * 0.06
        v.co.z += 0.05 * math.sin(v.co.x * 0.7) * math.cos(v.co.y * 0.5)
    ST.ocean("Sea", size=800, coll=env, loc=(0, 400 + 7.0, -0.05))
    # wet sand strip
    wet = C.cube("WetSand", (240, 3.0, 0.02), loc=(0, 7.3, -0.12), coll=env)
    C.assign(wet, P.mat("WetSand", (0.45, 0.33, 0.20), (0.55, 0.42, 0.28), rough=0.25, scale=8))
    # headland cliffs on the left
    for i in range(7):
        r = C.ico_sphere(f"Cliff{i}", 4 + i * 0.8, loc=(-28 - i * 6, 30 + i * 9, -1), subdiv=3, coll=env)
        r.scale = (1.4, 1, 0.9)
        P.displace(r, strength=1.5, size=2.0, seed=i)
        C.assign(r, P.mat("CliffRock", (0.40, 0.30, 0.22), (0.55, 0.45, 0.32), rough=0.9, scale=0.6, bump=0.6, detail=8))
        top = C.ico_sphere(f"CliffGreen{i}", 3 + i * 0.6, loc=(-28 - i * 6, 30 + i * 9, 2.5 + i * 0.6), subdiv=3, coll=env)
        top.scale = (1.4, 1, 0.5)
        P.displace(top, strength=0.8, size=1.5, seed=10 + i)
        C.assign(top, P.foliage_mat("Foliage_green", *P.FOLIAGE["green"]))
    for i, (x, y, h, lean) in enumerate(((-4.5, 3.5, 6.5, (0.9, 0.3)), (-6.0, 6.0, 7.5, (0.6, -0.4)),
                                         (6.5, 4.0, 6.0, (-0.8, 0.2)), (11, 2, 7, (-0.5, 0.5)))):
        ST.palm(f"Palm{i}", (x, y, 0), h=h, lean=lean, coll=env, seed=i)
    ST.beach_umbrella("Umbrella", (1.6, 1.4, 0), coll=env, tilt=(0.12, -0.15))
    towel = C.cube("Towel", (1.0, 1.9, 0.01), loc=(0.0, 0.55, 0.01), coll=env)
    towel.rotation_euler = (0, 0, math.radians(-10))
    C.assign(towel, P.stripes_mat("TowelStripes", (0.15, 0.55, 0.95), (1, 1, 1), freq=6, axis='X'))
    ST.beach_ball("Ball", (1.35, -0.75, 0.18), coll=env)
    for i, (x, y, c) in enumerate(((-1.6, -0.6, (0.9, 0.3, 0.1)), (2.6, 0.2, (0.95, 0.85, 0.1)))):
        sh = C.uv_sphere(f"Shell{i}", 0.05, loc=(x, y, 0.02), coll=env)
        sh.scale = (1.2, 1, 0.4)
        C.assign(sh, P.mat(f"Shell{c}", c, rough=0.3, coat=0.5))
    chair = C.cube("Lounger", (0.7, 1.8, 0.08), loc=(3.2, 2.6, 0.35), bevel=0.02, coll=env)
    chair.rotation_euler = (0, 0, math.radians(15))
    C.assign(chair, P.stripes_mat("LoungerStripes", (0.95, 0.4, 0.1), (1, 1, 1), freq=5, axis='Y'))
    root, sk = CH.build_character("sit_hug", location=(0.0, 0.3, 0.02), rot_z=math.radians(-8))
    AC.goggles(root, tint=(0.05, 0.05, 0.08), sunglasses=True)
    cam = C.camera(scene, (0.55, -2.4, 0.75), (0.0, 1.5, 0.75), lens=32, dof_target=(0, 0.2, 0.6), fstop=2.6)
    warm_fill(cam.location, (0, 2, 1.0), energy=1800)
    return scene


if __name__ == "__main__":
    run(build, "s07_beach.png")
