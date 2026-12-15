import sys, os, time, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import world, crowd, chars
bpy.ops.wm.read_factory_settings(use_empty=True)
t0 = time.time()
W = world.build()
t1 = time.time()
C = crowd.Crowd(W)
t2 = time.time()
lead = {}
homes = {'lumo': ((world.SENSOR[0] - 2.5, world.SENSOR[1] - 2.8, world.SENSOR_TOP), 0.3),
         'zippy': ((world.LED[0] + 0.3, world.LED[1] - 2.1, 1.8), 0.0),
         'cortex': ((world.MCU[0], world.MCU[1] - 1.0, 4.5), 0.0),
         'bloop': ((world.SW_L[0] + 1.6, world.SW_L[1] - 1.8, world.SW_TOP), -0.4),
         'volt': ((world.TOWER[0] - 0.2, world.TOWER[1] - 0.7, 2.52), 0.5)}
for n, (loc, rz) in homes.items():
    r, J = chars.make_leader(n)
    r.location = loc
    r.rotation_euler = (0, 0, rz)
    lead[n] = (r, J)
t3 = time.time()
C.update(1.3)
print(f'world {t1-t0:.1f}s crowd {t2-t1:.1f}s ({len(C.workers)} workers) leaders {t3-t2:.1f}s objects {len(bpy.data.objects)}')
view = sys.argv[4]
views = {'proc': ((-9, -22, 8), (-18, -7, 2.5), 26), 'wide': ((-24, -24, 14), (0, 0, 0), 16),
         'sensor': ((9, -10, 5.5), (3, 0, 2.5), 28), 'comms': ((22, -21, 6), (12, -10, 1.5), 24)}
loc, tgt, lens = views[view]
bpy.ops.object.camera_add(location=loc)
cam = bpy.context.object
world.look_at(cam, tgt)
cam.data.lens = lens
cam.data.clip_start = 0.05
bpy.context.scene.camera = cam
for l in W['room_lights']:
    l.hide_render = True
world.render_settings(int(sys.argv[2]), int(sys.argv[3]))
bpy.context.scene.render.filepath = os.path.abspath(sys.argv[1])
t4 = time.time()
bpy.ops.render.render(write_still=True)
print(f'render {time.time()-t4:.1f}s')
