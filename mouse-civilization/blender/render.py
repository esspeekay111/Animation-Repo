# Render the film (or the storyboard) from the shot list.
#   python3 render.py key  [pct] [spp] [shots]   -> render/board/<shot>.png (one frame per shot)
#   python3 render.py all  [pct] [spp] [shots]   -> render/frames/<frame>.png (every frame, resumable)
#   python3 render.py at   [pct] [spp] <t1,t2..> -> render/test/at_<t>.png
# an optional 5th argument is a time budget in minutes: 'all' stops cleanly (resumable) once it is used up.
# shots: comma list of shot ids, or 'all'.
import math, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import world as Wd
import crowd
import shots as SH
import realparts as RP

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]   # also works as: blender -b -P render.py -- ...
MODE = ARGS[0]
PCT = int(ARGS[1]) if len(ARGS) > 1 else 50
SPP = int(ARGS[2]) if len(ARGS) > 2 else 16
SEL = ARGS[3] if len(ARGS) > 3 else 'all'
BUDGET = float(ARGS[4]) * 60 if len(ARGS) > 4 else 0   # minutes of rendering before a clean exit (0 = no limit)
GPU = os.environ.get('MOUSE_GPU', '')   # OPTIX / CUDA / HIP / ONEAPI / METAL: render on the graphics card
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'render'))

bpy.ops.wm.read_factory_settings(use_empty=True)
t0 = time.time()
crowd.make_all_templates()
cast = SH.Cast(None)
print(f'characters {time.time() - t0:.0f}s', flush=True)
W = Wd.build()
RP.build(W)
C = crowd.Crowd(W)
bpy.ops.object.camera_add()
cam = bpy.context.object
cam.data.clip_start = 0.03
cam.data.clip_end = 4000
cam.data.sensor_width = 36
bpy.context.scene.camera = cam
Wd.render_settings(SPP, PCT)
if GPU:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = GPU
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type != 'CPU'
    bpy.context.scene.cycles.device = 'GPU'
    print('GPU:', [d.name for d in prefs.devices if d.use], flush=True)
print(f'built in {time.time() - t0:.0f}s, {len(bpy.data.objects)} objects, {len(C.workers)} workers', flush=True)

ext_hidden = [W['hand']] + list(W['hand'].children_recursive)
SH.CROWD = C


def setup(t):
    shot = SH.shot_at(t)
    kind = shot.get('kind', 'in')
    inside = kind == 'in'
    for l in W['room_lights']:
        l.hide_render = inside
    for o in ext_hidden:
        o.hide_render = kind != 'ext' or shot.get('nohand', False)
    for l in W['dome_lights'] + list(W['dept_lights'].values()):
        l.hide_render = not inside
    for l in W['real']['cut_lights']:
        l.hide_render = kind != 'cut'
    for l in W['real']['die_lights']:
        l.hide_render = kind != 'die'
    if kind == 'ext':
        SH.fingers(W, t)
    C.update(t, shot.get('mode'))
    cast.update(t, shot)
    SH.events(W, t, shot)
    SH.camera(cam, t, shot, cast)
    bpy.context.scene.view_settings.exposure = shot.get('exposure', 0.0)
    return shot


def render_to(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


sel = [s for s in SH.SHOTS if SEL == 'all' or s['id'] in SEL.split(',')]
if MODE == 'key':
    os.makedirs(os.path.join(ROOT, 'board'), exist_ok=True)
    for s in sel:
        t = SH.key_time(s)
        setup(t)
        t1 = time.time()
        render_to(os.path.join(ROOT, 'board', f'{s["id"]}.png'))
        print(f'{s["id"]} t={t:.2f} {time.time() - t1:.0f}s', flush=True)
elif MODE == 'at':
    os.makedirs(os.path.join(ROOT, 'test'), exist_ok=True)
    for ts in SEL.split(','):
        t = float(ts)
        s = setup(t)
        t1 = time.time()
        render_to(os.path.join(ROOT, 'test', f'at_{t:.2f}.png'))
        print(f'{s["id"]} t={t:.2f} {time.time() - t1:.0f}s', flush=True)
elif MODE == 'anim':
    # motion preview: every 2nd frame, small and fast (pct/spp from the command line)
    out = os.path.join(ROOT, 'anim')
    os.makedirs(out, exist_ok=True)
    for s in sel:
        f0, f1 = int(round(s['start'] * SH.FPS)), int(round(s['end'] * SH.FPS))
        for f in range(f0, f1, 2):
            p = os.path.join(out, f'{f:05d}.png')
            if os.path.exists(p):
                continue
            setup(f / SH.FPS)
            render_to(p)
        print(f'{s["id"]} anim done', flush=True)
else:
    out = os.path.join(ROOT, 'frames')
    os.makedirs(out, exist_ok=True)
    hook = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'checkpoint.sh')
    for s in sel:
        f0, f1 = int(round(s['start'] * SH.FPS)), int(round(s['end'] * SH.FPS))
        seg = os.path.join(ROOT, '..', 'segments', f'{s["id"]}.mp4')
        if os.path.exists(seg):
            print(f'{s["id"]} already checkpointed', flush=True)
            continue
        for f in range(f0, f1):
            p = os.path.join(out, f'{f:05d}.png')
            if os.path.exists(p):
                continue
            if BUDGET and time.time() - t0 > BUDGET:
                print('budget reached', flush=True)
                sys.exit(0)
            setup(f / SH.FPS)
            t1 = time.time()
            render_to(p)
            print(f'{s["id"]} frame {f} {time.time() - t1:.0f}s', flush=True)
        print(f'{s["id"]} shot done', flush=True)
        if os.path.exists(hook):
            import subprocess
            subprocess.run(['bash', hook, s['id'], str(f0), str(f1)], check=False)
