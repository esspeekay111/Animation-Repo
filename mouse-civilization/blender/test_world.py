# quick look + timing of the world: python3 test_world.py out.png samples pct view
import sys, time, math
sys.path.insert(0, __import__('os').path.dirname(__file__))
import bpy
from mathutils import Vector
import world
bpy.ops.wm.read_factory_settings(use_empty=True)
t0 = time.time()
W = world.build()
print('build', round(time.time() - t0, 1), 's  objects', len(bpy.data.objects))
out, spp, pct, view = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
views = {
 'wide': ((6, -30, 19), (-3, 0, 0), 16),
 'proc': ((-10, -20, 7), (-18, -7, 3), 24),
 'scr': ((-18, -13, 7.8), (-18, -4.4, 7.6), 35),
 'click': ((-4, 2, 9), (-11, 11, 6), 22),
 'comms': ((20, -22, 6), (11, -12, 2), 24),
 'sensor': ((8, -9, 4.5), (3, -1, 3), 22),
 'ext': ((-70, 150, 6), (-8, 10, 10), 55),
}
loc, tgt, lens = views[view]
bpy.ops.object.camera_add(location=loc)
cam = bpy.context.object
world.look_at(cam, tgt)
cam.data.lens = lens
cam.data.clip_start = 0.05
cam.data.clip_end = 3000
bpy.context.scene.camera = cam
if view == 'ext':
    W['finger'].location = (-12, 34, 34)
    for l in W['dome_lights'] + list(W['dept_lights'].values()): l.hide_render = True
else:
    for l in W['room_lights']: l.hide_render = True
import os
k = float(os.environ.get('LK', '1'))
for o in bpy.data.objects:
    if o.type == 'LIGHT': o.data.energy *= k
world.render_settings(spp, pct, exposure=float(os.environ.get('EXP', '0')))
bpy.context.scene.render.filepath = __import__('os').path.abspath(out)
t1 = time.time()
bpy.ops.render.render(write_still=True)
print('render', round(time.time() - t1, 1), 's')
