"""Character animation helpers for the episode.

Lumi is an SDF-built character, so motion is done by rebuilding her body for
each frame from a time-varying pose (run cycles, crouch -> reach, ...). Shots
where she only talks are built once and only the mouth is animated.
"""
import math
import subprocess
import numpy as np
import bpy
from mathutils import Matrix, Vector

from alienverse.lib import common as C
from alienverse.lib import character as CH

SR_ENV = 200  # envelope samples per second


# ---------------------------------------------------------------- poses
def lerp_pose(a, b, t):
    """Blend two pose dicts (numeric tuples only; others switch at t=0.5)."""
    out = {}
    for k in set(a) | set(b):
        va, vb = a.get(k), b.get(k)
        if va is None or vb is None:
            out[k] = vb if (t >= 0.5 and vb is not None) or va is None else va
        elif isinstance(va, tuple) and isinstance(vb, tuple) and all(isinstance(x, (int, float)) for x in va + vb):
            out[k] = tuple(x + (y - x) * t for x, y in zip(va, vb))
        else:
            out[k] = vb if t >= 0.5 else va
    return out


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def _run_arm(f):
    """IK arm for running; f in [-1, 1] = how far forward the hand swings (left convention)."""
    return dict(target=("chest", (0.165, -0.05 - 0.17 * f, -0.13 + 0.06 * f)), pole=(0.35, 1.0, -0.35),
                hand_dir=(-0.1, -1.0, 0.3), palm=(-1, 0, 0))


def run_pose(phase, lean=12):
    """Procedural run cycle; phase in radians."""
    s, c = math.sin(phase), math.cos(phase)
    return {
        "pelvis_loc": (0, 0, 0.60 + 0.035 * abs(math.sin(phase))),
        "spine": (lean, 0, 4 * s), "chest": (4, 0, -6 * s), "head": (-lean * 0.7, 0, 4 * s),
        "hip_L": (-42 * s, -3, 0), "hip_R": (42 * s, -3, 0),
        "knee_L": (18 + 70 * max(0.0, -c), 0, 0), "knee_R": (18 + 70 * max(0.0, c), 0, 0),
        "ankle_L": (-10 * s, 0, 0), "ankle_R": (10 * s, 0, 0),
        "ik_L": _run_arm(-s), "ik_R": _run_arm(s),
        "hand_L": "grip", "hand_R": "grip",
    }


CROUCH = {
    "pelvis_loc": (0, 0.05, 0.36),
    "spine": (38, 0, 0), "chest": (12, 0, 0), "neck": (-10, 0, 0), "head": (-22, 0, 0),
    "hip_L": (-105, -12, 0), "knee_L": (128, 0, 0), "ankle_L": (-20, 0, 0),
    "hip_R": (-105, -12, 0), "knee_R": (128, 0, 0), "ankle_R": (-20, 0, 0),
    "ik_L": dict(target=("pelvis", (0.15, -0.36, 0.05)), pole=(0.7, 0.3, -0.6), hand_dir=(0, -1, -0.4), palm=(0, 0, -1)),
    "ik_R": dict(target=("pelvis", (0.15, -0.36, 0.05)), pole=(0.7, 0.3, -0.6), hand_dir=(0, -1, -0.4), palm=(0, 0, -1)),
    "hand_L": "relaxed", "hand_R": "relaxed",
}

REACH_UP = {
    "pelvis_loc": (0, 0, 0.62),
    "spine": (-10, 0, 0), "chest": (-6, 0, 0), "neck": (-12, 0, 0), "head": (-28, 0, 0),
    "hip_L": (4, -4, 0), "hip_R": (-8, -3, 0), "knee_R": (12, 0, 0),
    "ik_R": dict(target=("head", (0.12, -0.18, 0.38)), pole=(0.8, 0.3, -0.4), hand_dir=(0.1, -0.3, 1.0),
                 palm=(0, -1, 0.2)),
    "hand_R": "open",
    "ik_L": dict(target=("chest", (0.32, -0.12, -0.05)), pole=(0.5, 0.5, -0.8), hand_dir=(1.0, -0.4, -0.3),
                 palm=(0, -1, 0)),
    "hand_L": "open",
}

SHOCKED = {
    "spine": (-4, 0, 0), "head": (-4, 0, 6),
    "ik_L": dict(target=("head", (0.115, -0.07, 0.0)), pole=(0.8, 0.4, -0.6), hand_dir=(-0.1, 0.0, 1.0),
                 palm=(-1, 0.3, 0)),
    "ik_R": dict(target=("head", (0.115, -0.07, 0.0)), pole=(0.8, 0.4, -0.6), hand_dir=(-0.1, 0.0, 1.0),
                 palm=(-1, 0.3, 0)),
    "hand_L": "open", "hand_R": "open",
}

DRIVE = {
    "pelvis_loc": (0, 0.0, 0.40),
    "spine": (4, 0, 0), "head": (2, 0, 0),
    "hip_L": (-85, -6, -6), "knee_L": (85, 0, 0), "hip_R": (-85, -6, -6), "knee_R": (85, 0, 0),
    "ik_L": dict(target=("chest", (0.13, -0.30, -0.06)), pole=(0.7, 0.4, -0.6), hand_dir=(0, -1, 0.3), palm=(-0.6, 0, -0.6)),
    "ik_R": dict(target=("chest", (0.13, -0.30, -0.06)), pole=(0.7, 0.4, -0.6), hand_dir=(0, -1, 0.3), palm=(-0.6, 0, -0.6)),
    "hand_L": "grip", "hand_R": "grip",
}

POINT_UP = {
    "head": (-14, 0, 0), "hip_L": (0, -4, 0),
    "ik_R": dict(target=("head", (0.25, -0.20, 0.27)), pole=(0.8, 0.3, -0.5), hand_dir=(0.3, -0.4, 1.0),
                 palm=(-1, 0, 0)),
    "hand_R": "point",
}


# ---------------------------------------------------------------- audio envelope
def envelope(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "s16le", "-ac", "1", "-ar", "16000", "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32767
    hop = 16000 // SR_ENV
    n = len(x) // hop
    rms = np.sqrt(np.mean(x[: n * hop].reshape(n, hop) ** 2, axis=1))
    rms = np.convolve(rms, np.ones(8) / 8, mode="same")
    peak = np.percentile(rms, 98) or 1
    return np.clip(rms / peak, 0, 1)


class Talk:
    """amount(t) -> mouth openness 0..1 for one voice line starting at `start` seconds (shot-local)."""

    def __init__(self, path, start):
        self.env = envelope(path)
        self.start = start

    def amount(self, t):
        i = int((t - self.start) * SR_ENV)
        if i < 0 or i >= len(self.env):
            return 0.0
        return float(self.env[i])


# ---------------------------------------------------------------- mouth
def mouth_open(root, amount, name="MouthOpen"):
    """Add/update a dark open-mouth shape on a character's head (amount 0..1)."""
    head = next((c for c in root.children if c.name.endswith("_Head")), None)
    if head is None:
        return None
    mo = next((c for c in head.children if c.name.startswith(name)), None)
    if mo is None:
        mo = C.uv_sphere(name, 1.0, seg=24, rings=12, coll=root.users_collection[0])
        C.assign(mo, C.principled("MouthInside", (0.22, 0.02, 0.04), rough=0.5))
        mo.parent = head
        mo.matrix_parent_inverse = Matrix.Identity(4)
        smile = next((c for c in head.children if c.name.startswith("Mouth") and c.type == 'CURVE'), None)
        if smile is not None:
            pts = smile.data.splines[0].bezier_points
            mid = pts[len(pts) // 2].co
            mo.location = (mid.x, mid.y + 0.0015, mid.z - 0.003)
        else:
            mo.location = (0, -0.118, 0.012)
    a = max(0.0, min(1.0, amount))
    mo.scale = (0.012 + 0.005 * a, 0.007, 0.001 + 0.014 * a)
    mo.hide_render = a < 0.06
    return mo


def key_mouth(root, talk, fps, frames, frame_offset=0):
    """Keyframe mouth openness for a statically built character."""
    mo = mouth_open(root, 0.0)
    for f in range(1, frames + 1):
        a = talk.amount((f - 1 + frame_offset) / fps)
        mouth_open(root, a)
        mo.keyframe_insert("scale", frame=f)
        mo.keyframe_insert("hide_render", frame=f)
    return mo


# ---------------------------------------------------------------- per-frame rebuild
class Rebuilder:
    """Rebuilds a character each frame (body motion) and cleans up the previous one."""

    def __init__(self, name="Lumi", voxel=0.0025, accessories=None):
        self.name, self.voxel, self.acc = name, voxel, accessories
        self.coll = C.collection(f"{name}_anim")
        self.root = None
        self.sk = None

    def clear(self):
        for o in list(self.coll.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        for m in list(bpy.data.meshes):
            if m.users == 0:
                bpy.data.meshes.remove(m)
        for c in list(bpy.data.curves):
            if c.users == 0:
                bpy.data.curves.remove(c)
        bpy.context.view_layer.update()

    def build(self, pose, location, rot_z, mouth=0.0, wink=False):
        self.clear()
        self.root, self.sk = CH.build_character(pose, name=self.name, location=tuple(location), rot_z=rot_z,
                                                coll=self.coll, voxel=self.voxel, wink=wink)
        if self.acc:
            self.acc(self.root, self.sk)
        if mouth > 0:
            mouth_open(self.root, mouth)
        bpy.context.view_layer.update()
        return self.root, self.sk
