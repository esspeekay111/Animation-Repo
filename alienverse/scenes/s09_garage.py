"""Scene 9 - Mechanic Garage: Zuri winks, wrench raised, in her tool-filled
workshop lit by a humming alien energy ring."""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from alienverse.lib import common as C
from alienverse.lib import props as P
from alienverse.lib import interiors as IN
from alienverse.lib import accessories as AC
from alienverse.lib import character as CH
from alienverse.lib import market as MK
from alienverse.scenes.village_common import run


def build(preview=False):
    scene = C.reset_scene()
    C.setup_render(scene, res=(1920, 1080), samples=200, preview=preview)
    C.gradient_world(scene, top=(0.02, 0.03, 0.05), horizon=(0.03, 0.04, 0.06), strength=1.0)
    env = C.collection("Room")
    IN.room("Garage", w=9, d=7, h=3.6, wall=(0.07, 0.10, 0.20), floor=(0.22, 0.22, 0.25), coll=env)
    IN.pegboard("Pegboard", (-1.6, 3.4, 1.75), w=3.4, h=1.7, coll=env)
    IN.workbench("Bench", (-1.6, 2.9, 0), coll=env)
    IN.tool_cart("CartRed", (-3.6, 2.4, 0), rot_z=math.radians(20), coll=env)
    IN.tool_cart("CartYellow", (0.9, 2.9, 0), rot_z=math.radians(-10), color=(0.95, 0.65, 0.05), coll=env)
    IN.energy_ring("Ring", (2.6, 3.35, 1.7), r=0.85, coll=env)
    IN.shelf_with_jars("Parts", (3.4, 3.3, 0.4), w=1.4, coll=env, seed=2)
    # tyres and crates
    for i, (x, y) in enumerate(((3.6, 1.6), (3.9, 1.0))):
        t = C.torus(f"Tyre{i}", 0.3, 0.12, loc=(x, y, 0.12 + i * 0.0), coll=env)
        C.assign(t, P.mat("Rubber", (0.03, 0.03, 0.03), rough=0.7))
    MK.crate("PartsCrate", (-3.4, 0.9, 0), size=(0.6, 0.45, 0.35), fruit=None, coll=env)
    # strip lights
    for x in (-2.5, 0.5, 3.0):
        lt = C.cube(f"StripLight{x}", (1.6, 0.12, 0.05), loc=(x, 1.0, 3.52), coll=env)
        C.assign(lt, C.emission_mat("StripGlow", (0.85, 0.92, 1.0), 6))
        C.area_light(f"Strip{x}", (x, 1.0, 3.45), (x, 1.0, 0), energy=150, size=1.6, color=(0.9, 0.95, 1.0),
                     shape='RECTANGLE')
    C.point_light("RingLight", (2.6, 2.8, 1.7), energy=120, color=(0.3, 0.85, 1.0), radius=0.5)
    C.area_light("Key", (-2.2, -2.5, 2.4), (0, 1, 1.0), energy=260, size=2.0, color=(1.0, 0.85, 0.7))
    C.area_light("Rim", (2.5, 2.0, 2.2), (0.3, 0.6, 1.2), energy=150, size=1.0, color=(0.4, 0.85, 1.0))
    root, sk = CH.build_character("hold_wrench", location=(0.3, 0.6, 0), rot_z=math.radians(-8), wink=True)
    AC.tool_belt(root, sk)
    import bpy
    bpy.context.view_layer.update()
    w = AC.wrench(C.collection("Zuri"), size=0.42)
    c, n, f = CH.hand_frame(root, sk, "R")
    w.location = c + n * 0.02
    w.rotation_euler = (0.25, -0.35, 0.2)
    cam = C.camera(scene, (0.75, -1.45, 1.15), (0.05, 1.5, 1.15), lens=30, dof_target=(0.3, 0.55, 1.15), fstop=2.4)
    return scene


if __name__ == "__main__":
    run(build, "s09_garage.png")
