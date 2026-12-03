"""Character turnaround sheet (front / side / back) + face close-up."""
import os, sys, math, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from alienverse.lib import common as C
from alienverse.lib import character as CH


def main(out_dir, preview=False, pose="stand"):
    scene = C.reset_scene()
    C.setup_render(scene, res=(1600, 1100), samples=96, preview=preview)
    C.gradient_world(scene, top=(0.02, 0.02, 0.03), horizon=(0.05, 0.05, 0.06), strength=1.0)
    t = time.time()
    for i, (x, rz) in enumerate(((-0.75, 0), (0.0, -90), (0.75, 180))):
        CH.build_character(pose, name=f"Zuri{i}", location=(x, 0, 0), rot_z=math.radians(rz))
    print("build", time.time() - t)
    floor = C.cylinder("Floor", 6, 0.02, loc=(0, 0, -0.01), seg=64)
    C.assign(floor, C.principled("Floor", (0.02, 0.02, 0.025), rough=0.25))
    C.area_light("Key", (-2.0, -3.0, 2.6), (0, 0, 0.7), energy=380, size=2.5)
    C.area_light("Fill", (2.5, -2.5, 1.4), (0, 0, 0.7), energy=140, size=3)
    C.area_light("Rim", (0, 3, 2.5), (0, 0, 0.9), energy=300, size=2)
    C.camera(scene, (0, -3.5, 0.72), (0, 0, 0.68), lens=50)
    C.render_to(scene, os.path.join(out_dir, "turnaround.png"))
    # face close-up
    C.camera(scene, (-0.75 + 0.15, -1.25, 1.25), (-0.75, 0, 1.19), lens=85,
             dof_target=(-0.75, -0.1, 1.15), fstop=4)
    scene.render.resolution_x, scene.render.resolution_y = 1100, 1100
    C.render_to(scene, os.path.join(out_dir, "face.png"))


if __name__ == "__main__":
    out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else "renders"
    main(out, preview="--preview" in sys.argv,
         pose=sys.argv[sys.argv.index("--pose") + 1] if "--pose" in sys.argv else "stand")
