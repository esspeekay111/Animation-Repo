"""Scene 2 - Market Place: Zuri holds up a shiny red apple in front of a
striped fruit stall; villagers shop in the background."""
import os, sys, math, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from alienverse.lib import common as C
from alienverse.lib import props as P
from alienverse.lib import market as MK
from alienverse.lib import character as CH
from alienverse.scenes.village_common import outdoor_base, warm_fill


def build(preview=False):
    scene = C.reset_scene()
    C.setup_render(scene, res=(1920, 1080), samples=160, preview=preview)
    outdoor_base(scene, seed=21, sun_az=215, sun_el=46, sky_strength=0.22, sun_energy=4.0)
    env = C.collection("Set")

    # cobbled plaza
    P.stone_path("Plaza", [(0, -6, 0), (0, 14, 0)], width=13, coll=env, seed=5, stone=0.36)
    plaza = lambda x, y: abs(x) < 6.7 and -6 < y < 14

    MK.stall("StallA", (-1.75, 1.05, 0), rot_z=math.radians(22), width=2.1, coll=env,
             awning_colors=((1.0, 0.70, 0.04), (1.0, 0.98, 0.92)),
             goods=("Tomato", "Orange", "Lemon", "GreenApple", "Apple", "Pepper"), seed=1)
    MK.stall("StallB", (3.0, 3.8, 0), rot_z=math.radians(-28), width=2.0, coll=env,
             awning_colors=((0.10, 0.35, 0.95), (1.0, 1.0, 1.0)),
             goods=("Apple", "StarFruit", "Lemon", "Orange", "SpikyOrb", "Tomato"), seed=2)
    MK.stall("StallC", (-4.8, 5.0, 0), rot_z=math.radians(38), width=2.0, coll=env,
             awning_colors=((0.90, 0.10, 0.25), (1.0, 1.0, 1.0)),
             goods=("Pepper", "GreenApple", "Orange", "Melon", "Apple", "Lemon"), seed=3)
    MK.stall("StallD", (0.6, 7.5, 0), rot_z=math.radians(-5), width=2.2, coll=env,
             awning_colors=((0.35, 0.80, 0.25), (1.0, 1.0, 0.9)), seed=4)
    MK.pavilion("Pavilion", (6.5, 10.5, 0), r=2.4, coll=env)
    for i, (x, y, f) in enumerate(((1.05, 0.95, "Orange"), (-0.3, 2.2, "Lemon"), (1.6, 2.0, "Apple"))):
        MK.crate(f"FloorCrate{i}", (x, y, 0), rot_z=0.3 * i, size=(0.5, 0.36, 0.28), fruit=f, coll=env, seed=40 + i)
    MK.basket("FloorBasket", (-0.55, 0.55, 0), r=0.2, h=0.15, fruit="Apple", coll=env, seed=7)

    # bunting between poles
    poles = [(-3.2, 2.2), (-0.6, 3.4), (1.8, 2.6), (4.2, 5.0)]
    for i, (x, y) in enumerate(poles):
        p = C.cylinder(f"Pole{i}", 0.05, 3.2, loc=(x, y, 1.6), seg=12, coll=env)
        C.assign(p, P.wood_mat("PostWood", (0.38, 0.20, 0.08), (0.20, 0.10, 0.04)))
    MK.bunting("Bunting", [(x, y, 3.1) for x, y in poles], coll=env, sag=0.35)

    houses = [("H1", (-7.5, 9.5, 0), 0.6, 1.15, "purple", "red", 10),
              ("H2", (-2.5, 13.5, 0), 0.1, 1.05, "blue", "red", 11),
              ("H3", (3.0, 15.5, 0), -0.3, 1.1, "pink", "blue", 12),
              ("H4", (11.0, 14.5, 0), -0.8, 1.2, "teal", "yellow", 13)]
    for name, loc, rz, sc, cap, fr, sd in houses:
        P.mushroom_house(name, loc, rot_z=rz, scale=sc, cap=cap, frame=fr, seed=sd, coll=env)
    P.tree("TreeL", (-9.5, 4.5, 0), height=8.0, seed=31, palette="green", coll=env, leaves=True)
    P.tree("TreeR", (9.0, 5.0, 0), height=8.5, seed=32, palette="lime", coll=env, leaves=True)
    P.tree("TreeB", (-0.5, 19, 0), height=9.5, seed=33, palette="deep", coll=env)
    P.tree("TreeP", (6.0, 18, 0), height=7.5, seed=34, palette="pink", coll=env)
    P.tower("Tower1", (10, 38, 0), height=22, seed=3, coll=env, cap="blue")
    for i, (x, y, s, col) in enumerate(((-6.9, -0.5, 0.6, (1.0, 0.3, 0.6)), (6.9, 0.5, 0.6, (1.0, 0.8, 0.1)),
                                        (7.2, 3.0, 0.5, None), (-7.0, 3.5, 0.55, (0.6, 0.2, 0.9)))):
        P.bush(f"Bush{i}", (x, y, 0), size=s, seed=50 + i, coll=env, flowers=col)
    P.grass_patch("GrassL", (8, 22), (-10.8, 4, 0), density=900, coll=env, seed=1, children=10)
    P.grass_patch("GrassR", (8, 22), (10.8, 4, 0), density=900, coll=env, seed=2, children=10)
    P.scatter_flowers("FlowersL", (7, 20), (-10.5, 4, 0), 500, coll=env, seed=3)
    P.scatter_flowers("FlowersR", (7, 20), (10.5, 4, 0), 500, coll=env, seed=4)

    # villagers shopping
    CH.villager("V1", "stand", (2.35, 2.75, 0), rot_z=math.radians(150), variant="teal")
    CH.villager("V2", "hold_basket", (-3.7, 3.9, 0), rot_z=math.radians(-130), variant="lilac")
    CH.villager("V3", "stand", (4.6, 8.0, 0), rot_z=math.radians(200), variant="mint", scale=0.72)
    CH.villager("V4", "peace_stand", (-1.4, 6.8, 0), rot_z=math.radians(170), variant="blue")

    # Zuri holding an apple
    root, sk = CH.build_character("hold_apple", location=(0.25, -0.25, 0), rot_z=math.radians(-12))
    kit = MK.fruit_kit()
    apple = MK.instance(kit["Apple"], C.collection("Zuri"), (0, 0, 0), scale=1.35)
    bpy_update()
    CH.put_in_hand(apple, root, sk, "R", lift=0.055, along=0.0, rot=(0.2, 0.3, 0.5))

    cam = C.camera(scene, (0.95, -2.35, 1.08), (-0.55, 0.9, 0.95), lens=30,
                   dof_target=(0.25, -0.3, 1.05), fstop=2.2)
    warm_fill(cam.location, (0, 4, 1.5))
    return scene


def bpy_update():
    import bpy
    bpy.context.view_layer.update()


if __name__ == "__main__":
    out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else "renders"
    t = time.time()
    scene = build(preview="--preview" in sys.argv)
    print("built in", time.time() - t)
    C.render_to(scene, os.path.join(out, "s02_market.png"))
    print("total", time.time() - t)
