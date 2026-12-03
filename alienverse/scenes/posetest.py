"""Quick pose check: renders one or more poses side by side on a studio floor."""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from alienverse.lib import common as C
from alienverse.lib import character as CH

if __name__ == "__main__":
    out = sys.argv[sys.argv.index("--out") + 1]
    poses = sys.argv[sys.argv.index("--poses") + 1].split(",")
    view = sys.argv[sys.argv.index("--view") + 1] if "--view" in sys.argv else "front"
    scene = C.reset_scene()
    C.setup_render(scene, res=(500 * len(poses), 700), samples=32, preview=False)
    C.gradient_world(scene, top=(0.3, 0.35, 0.4), horizon=(0.5, 0.5, 0.5), strength=1.0)
    for i, p in enumerate(poses):
        x = (i - (len(poses) - 1) / 2) * 1.0
        CH.build_character(p, name=f"Z{i}", location=(x, 0, 0), voxel=0.003)
        if p.startswith("sit"):
            blk = C.cube(f"Seat{i}", (0.6, 0.5, 0.34), loc=(x, 0.12, 0.17))
    C.sun_dir(240, 40, energy=3.0)
    w = len(poses) * 1.0
    cam_loc = {"front": (0, -2.4 - w, 0.8), "side": (2.4 + w, -0.2, 0.8),
               "q": (1.4 + w * 0.5, -2.0 - w * 0.6, 1.0)}[view]
    C.camera(scene, cam_loc, (0, 0, 0.65), lens=40)
    C.render_to(scene, out)
