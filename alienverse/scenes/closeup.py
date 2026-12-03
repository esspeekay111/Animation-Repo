"""Render a close-up check of any scene: python3 closeup.py <scene_module> <out.png> x y z tx ty tz [lens]"""
import os, sys, importlib
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from alienverse.lib import common as C

mod, out = sys.argv[1], sys.argv[2]
vals = [float(v) for v in sys.argv[3:9]]
lens = float(sys.argv[9]) if len(sys.argv) > 9 else 50
m = importlib.import_module(f"alienverse.scenes.{mod}")
scene = m.build(preview=True)
C.camera(scene, tuple(vals[:3]), tuple(vals[3:6]), lens=lens, name="CloseCam")
scene.render.resolution_x, scene.render.resolution_y = 1000, 800
scene.render.resolution_percentage = 100
scene.cycles.samples = 32
C.render_to(scene, out)
