"""Scene 10 - Science Lab: goggles on her head, Zuri winks and shows off a
glowing purple potion among holo-screens and bubbling tubes."""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from alienverse.lib import common as C
from alienverse.lib import props as P
from alienverse.lib import interiors as IN
from alienverse.lib import accessories as AC
from alienverse.lib import character as CH
from alienverse.scenes.village_common import run


def build(preview=False):
    scene = C.reset_scene()
    C.setup_render(scene, res=(1920, 1080), samples=200, preview=preview)
    C.gradient_world(scene, top=(0.02, 0.03, 0.06), horizon=(0.03, 0.05, 0.08), strength=1.0)
    env = C.collection("Room")
    IN.room("Lab", w=9, d=7, h=3.6, wall=(0.18, 0.24, 0.38), floor=(0.55, 0.60, 0.68), coll=env, tiles=True)
    IN.lab_bench("BenchBack", (-1.3, 2.9, 0), coll=env, seed=1)
    IN.lab_bench("BenchSide", (-3.9, 1.0, 0), rot_z=math.radians(90), w=2.2, coll=env, seed=2)
    for i, (x, z, rz) in enumerate(((-2.4, 1.9, 0), (-1.1, 2.1, 0), (0.2, 1.9, 0), (2.4, 1.8, 0))):
        IN.holo_screen(f"Screen{i}", (x, 3.35, z), rot_z=rz, w=1.1, h=0.7, coll=env, seed=i)
    IN.holo_screen("ScreenBig", (3.5, 2.2, 1.9), rot_z=math.radians(-50), w=1.5, h=0.9, coll=env, seed=1)
    for i, (x, y, col) in enumerate(((1.6, 3.0, (0.6, 0.25, 1.0)), (2.3, 2.9, (0.2, 0.85, 1.0)),
                                     (3.6, 0.7, (0.3, 1.0, 0.45)))):
        IN.glow_tube(f"Tube{i}", (x, y, 0), h=1.8, color=col, coll=env)
    IN.shelf_with_jars("Jars", (-2.0, 3.35, 2.6), w=2.6, coll=env, seed=3)
    for x in (-2.5, 0.5, 3.0):
        lt = C.cube(f"CeilLight{x}", (1.6, 0.4, 0.04), loc=(x, 1.0, 3.53), coll=env)
        C.assign(lt, C.emission_mat("CeilGlow", (0.85, 0.92, 1.0), 5))
        C.area_light(f"Ceil{x}", (x, 1.0, 3.45), (x, 1.0, 0), energy=280, size=1.6, color=(0.9, 0.95, 1.0),
                     shape='RECTANGLE')
    C.area_light("Key", (-2.0, -2.4, 2.3), (0, 1, 1.0), energy=240, size=2.0, color=(1.0, 0.9, 0.8))
    C.point_light("PurpleGlow", (1.8, 2.4, 1.2), energy=60, color=(0.6, 0.3, 1.0), radius=0.4)
    root, sk = CH.build_character("hold_flask", location=(0.2, 0.5, 0), rot_z=math.radians(-6), wink=True)
    AC.goggles(root)
    import bpy
    bpy.context.view_layer.update()
    fl = AC.flask(C.collection("Zuri"), liquid=(0.55, 0.2, 1.0), r=0.055, glow=4.0)
    c, n, f = CH.hand_frame(root, sk, "L")
    fl.location = c + n * 0.035 - f * 0.01
    fl.location.z -= 0.06
    C.point_light("FlaskGlow", tuple(c + n * 0.08), energy=6, color=(0.6, 0.3, 1.0), radius=0.05)
    cam = C.camera(scene, (0.85, -1.95, 1.2), (-0.1, 1.5, 1.22), lens=30, dof_target=(0.2, 0.45, 1.15), fstop=2.4)
    return scene


if __name__ == "__main__":
    run(build, "s10_lab.png")
