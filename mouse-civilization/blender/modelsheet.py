# Model sheet: the five department leaders in a row (as in reference/characters.png) with
# two workers of each department in front, dark studio, glossy floor.
# usage: python3 mouse-civilization/blender/modelsheet.py out.png [samples] [scale%]
import math, os, sys
import bpy
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chars as C

OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/modelsheet.png'
SAMPLES = int(sys.argv[2]) if len(sys.argv) > 2 else 48
PCT = int(sys.argv[3]) if len(sys.argv) > 3 else 50

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
names = ['lumo', 'zippy', 'cortex', 'bloop', 'volt']
POSES = {'lumo': C.HOLD_FRONT, 'cortex': C.HOLD_FRONT, 'zippy': C.RAISE_RIGHT, 'bloop': C.RAISE_RIGHT, 'volt': C.RAISE_RIGHT}
for i, n in enumerate(names):
    root, J = C.make_leader(n)
    root.location = ((i - 2) * 0.82, 0, 0)
    C.pose(J, {**C.STANCE, **POSES[n], 'head': (math.radians(-4), 0, math.radians((2 - i) * 4)), 'root': (0, 0, math.radians((2 - i) * 6))})
    for k in range(2 if os.environ.get('WORKERS') else 0):
        w, WJ = C.make_worker(n, seed=k)
        w.scale = (0.45, 0.45, 0.45)
        w.location = ((i - 2) * 0.82 + (k - 0.5) * 0.3, -0.55, 0)
        w.rotation_euler = (0, 0, (k - 0.5) * 0.6)
        C.pose(WJ, {**C.STANCE, **(C.HOLD_FRONT if k else C.RAISE_RIGHT)})

# floor + studio
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0))
fl = bpy.context.object
fl.data.materials.append(C.M('floor', (0.01, 0.011, 0.013), metal=0.2, rough=0.45))
w = bpy.data.worlds.new('w')
w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.012, 0.013, 0.018, 1)
sc.world = w


def area(loc, rot, size, energy, color):
    bpy.ops.object.light_add(type='AREA', location=loc, rotation=rot)
    l = bpy.context.object
    l.data.size = size
    l.data.energy = energy
    l.data.color = color
    return l


area((-2.5, -4.0, 3.2), (math.radians(55), 0, math.radians(-32)), 3.0, 520, (1.0, 0.95, 0.9))   # key
area((3.5, -3.0, 1.5), (math.radians(70), 0, math.radians(50)), 3.0, 120, (0.7, 0.8, 1.0))      # fill
area((0, 3.5, 3.0), (math.radians(-55), 0, 0), 6.0, 500, (0.8, 0.85, 1.0))                     # rim
bpy.ops.object.camera_add(location=(0, -5.8, 0.95))
cam = bpy.context.object
sc.camera = cam
tgt = Vector((0, 0, 0.6))
cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
cam.data.lens = 40
cam.data.dof.use_dof = True
cam.data.dof.focus_distance = (tgt - cam.location).length
cam.data.dof.aperture_fstop = 5.6

sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = SAMPLES
sc.cycles.use_adaptive_sampling = True
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 8
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
sc.render.resolution_percentage = PCT
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.filepath = OUT
for i, n in enumerate(names):  # coloured glow pool under each leader, as in the reference
    bpy.ops.object.light_add(type='POINT', location=((i - 2) * 0.82, -0.35, 0.12))
    L = bpy.context.object
    L.data.energy = 6
    L.data.color = C.LEADERS[n]['glow']
    L.data.shadow_soft_size = 0.2
import time
t = time.time()
bpy.ops.render.render(write_still=True)
print(f'render {time.time() - t:.1f}s')
