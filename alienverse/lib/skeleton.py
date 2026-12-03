"""Forward-kinematics skeleton and pose library for the alien girl ("Zuri").

Character space: feet on z=0, she faces -Y, +X is her left.
All offsets/rotations are written for the LEFT side; the right side is mirrored.
Rotation tuples are Euler degrees (rx, ry, rz) applied X, then Y, then Z.

Left-arm semantics (arm points +X at rest = T-pose):
  ry>0 lowers the arm, rz<0 swings it forward, rx twists it.
  elbow rz<0 bends the forearm forward.
Leg semantics (leg points -Z): hip rx<0 lifts the thigh forward, knee rx>0 bends.
Spine/neck/head: rx>0 bends forward / nods down, rz turns, ry tilts sideways.
Fingers (hand points +X, palm faces -Z at rest): ry>0 curls toward the palm.
"""
import numpy as np
from .sdf import rot_euler

FINGERS = {
    #        base offset in wrist frame       seg lengths            radii (base->tip)    spread
    "index": ((0.068, -0.0215, 0.0005), (0.025, 0.017, 0.014), (0.0074, 0.0060), -5),
    "middle": ((0.071, -0.0072, 0.0010), (0.028, 0.019, 0.015), (0.0076, 0.0062), 0),
    "ring": ((0.068, 0.0072, 0.0005), (0.026, 0.018, 0.014), (0.0072, 0.0058), 5),
    "pinky": ((0.061, 0.0205, -0.0015), (0.020, 0.014, 0.012), (0.0064, 0.0052), 11),
}
THUMB = ((0.018, -0.026, -0.006), (0.024, 0.019, 0.015), (0.0092, 0.0070))

BONES = [
    # name, parent, offset (L convention), mirrored?
    ("pelvis", None, (0, 0, 0.62), False),
    ("spine", "pelvis", (0, 0.004, 0.09), False),
    ("chest", "spine", (0, -0.004, 0.11), False),
    ("neck", "chest", (0, 0.012, 0.105), False),
    ("head", "neck", (0, -0.004, 0.062), False),
    ("clav", "chest", (0.022, 0.012, 0.080), True),
    ("shoulder", "clav", (0.093, 0.0, 0.003), True),
    ("elbow", "shoulder", (0.188, 0, 0), True),
    ("wrist", "elbow", (0.165, 0, 0), True),
    ("hip", "pelvis", (0.076, 0.0, -0.025), True),
    ("knee", "hip", (0, 0, -0.255), True),
    ("ankle", "knee", (0, 0, -0.245), True),
]

HANDS = {
    #            thumb curls        index     middle    ring      pinky   (3 segs each)
    "relaxed": dict(thumb=(10, 10, 8), index=(12, 18, 12), middle=(16, 22, 14),
                    ring=(20, 26, 16), pinky=(24, 30, 18)),
    "open": dict(thumb=(0, 0, 0), index=(2, 3, 2), middle=(3, 3, 2),
                 ring=(4, 4, 3), pinky=(5, 5, 4)),
    "fist": dict(thumb=(25, 35, 30), index=(80, 95, 60), middle=(85, 95, 60),
                 ring=(85, 95, 60), pinky=(85, 95, 60)),
    "grip": dict(thumb=(15, 25, 20), index=(55, 60, 40), middle=(60, 65, 40),
                 ring=(62, 65, 40), pinky=(65, 65, 40)),
    "hold": dict(thumb=(5, 15, 10), index=(30, 35, 25), middle=(34, 38, 25),
                 ring=(38, 40, 25), pinky=(42, 42, 28)),
    "peace": dict(thumb=(30, 40, 35), index=(0, 2, 2), middle=(0, 2, 2),
                  ring=(80, 95, 60), pinky=(80, 95, 60), spread=dict(index=-12, middle=10)),
    "point": dict(thumb=(25, 35, 30), index=(0, 2, 2), middle=(80, 95, 60),
                  ring=(85, 95, 60), pinky=(85, 95, 60)),
    "chin": dict(thumb=(10, 15, 10), index=(40, 50, 30), middle=(50, 55, 35),
                 ring=(55, 60, 35), pinky=(60, 60, 35)),
}


def T(offset):
    M = np.eye(4)
    M[:3, 3] = offset
    return M


def R4(R):
    M = np.eye(4)
    M[:3, :3] = R
    return M


class Skeleton:
    def __init__(self, pose=None):
        self.pose = dict(DEFAULT_POSE)
        if pose:
            self.pose.update(pose)
        self.M = {}
        self._solve()

    # ------------------------------------------------------------------
    def _rot(self, key, sgn):
        r = self.pose.get(key, (0, 0, 0))
        return rot_euler(r[0], sgn * r[1], sgn * r[2])

    def _solve(self):
        for name, parent, off, mirrored in BONES:
            sides = [("L", 1), ("R", -1)] if mirrored else [("", 1)]
            for side, sgn in sides:
                full = f"{name}_{side}" if side else name
                o = np.array(off, float)
                o[0] *= sgn
                if name == "pelvis":
                    o = np.array(self.pose.get("pelvis_loc", off), float)
                    PM = R4(rot_euler(*self.pose.get("root_rot", (0, 0, 0))))
                else:
                    pfull = parent if parent in ("pelvis", "spine", "chest", "neck", "head") else f"{parent}_{side}"
                    PM = self.M[pfull]
                key = full
                ik = self.pose.get(f"ik_{side}") if side else None
                if ik and name in ("shoulder", "elbow", "wrist"):
                    if name == "shoulder":
                        self._ik_arm(side, sgn, (PM @ T(o))[:3, 3], ik)
                    continue
                self.M[full] = PM @ T(o) @ R4(self._rot(key, sgn))
            if name == "wrist":
                for side, sgn in (("L", 1), ("R", -1)):
                    self._hand(side, sgn)

    def _ik_arm(self, side, sgn, S, ik):
        """Two-bone IK. ik = dict(target=(bone, local_xyz), pole=dir, hand_dir=dir, palm=dir).
        All numbers use the LEFT convention; x is mirrored for the right arm."""
        mir = np.array([sgn, 1, 1], float)
        bone, loc = ik["target"]
        loc = np.array(loc, float) * mir
        Tt = self.M[bone][:3, :3] @ loc + self.M[bone][:3, 3]
        a, b = 0.188, 0.165
        d_vec = Tt - S
        d = np.linalg.norm(d_vec)
        d_c = np.clip(d, abs(a - b) + 1e-3, (a + b) * 0.999)
        dn = d_vec / d
        pole = np.array(ik.get("pole", (0.4, 0.5, -0.8)), float) * mir
        pp = pole - dn * (pole @ dn)
        pp /= (np.linalg.norm(pp) + 1e-9)
        cos_a = (a * a + d_c * d_c - b * b) / (2 * a * d_c)
        sin_a = np.sqrt(max(0.0, 1 - cos_a * cos_a))
        E = S + a * (cos_a * dn + sin_a * pp)
        W = S + dn * d_c
        u = (E - S) / a
        f = (W - E) / np.linalg.norm(W - E)
        cr = np.cross(u, f)
        if np.linalg.norm(cr) < 1e-4:
            cr = np.cross(u, pp)
        Z = -sgn * cr / np.linalg.norm(cr)

        def frame(xdir, z):
            X = sgn * xdir
            Y = np.cross(z, X); Y /= np.linalg.norm(Y)
            Z2 = np.cross(X, Y)
            return np.stack([X, Y, Z2], axis=1)

        Ms = np.eye(4); Ms[:3, :3] = frame(u, Z); Ms[:3, 3] = S
        Me = np.eye(4); Me[:3, :3] = frame(f, Z); Me[:3, 3] = E
        self.M[f"shoulder_{side}"] = Ms
        self.M[f"elbow_{side}"] = Me
        Mw = np.eye(4); Mw[:3, 3] = W
        if "hand_dir" in ik:
            hd = np.array(ik["hand_dir"], float) * mir
            hd /= np.linalg.norm(hd)
            palm = np.array(ik.get("palm", (0, 0, -1)), float) * mir
            X = sgn * hd
            Zw = -palm
            Y = np.cross(Zw, X); Y /= np.linalg.norm(Y)
            Zw = np.cross(X, Y)
            Mw[:3, :3] = np.stack([X, Y, Zw], axis=1)
        else:
            Mw[:3, :3] = Me[:3, :3] @ self._rot(f"wrist_{side}", sgn)
        self.M[f"wrist_{side}"] = Mw

    def _hand(self, side, sgn):
        W = self.M[f"wrist_{side}"]
        g = self.pose.get(f"hand_{side}", "relaxed")
        g = HANDS[g] if isinstance(g, str) else g
        spreads = g.get("spread", {})
        for fname, (base, segs, radii, spread) in FINGERS.items():
            curls = g[fname]
            sp = spreads.get(fname, spread)
            o = np.array(base, float)
            o[0] *= sgn
            M = W @ T(o) @ R4(rot_euler(0, sgn * curls[0], sgn * sp))
            self.M[f"{fname}0_{side}"] = M
            for i in range(1, 4):
                o = np.array((segs[i - 1] * sgn, 0, 0))
                rot = rot_euler(0, sgn * curls[i], 0) if i < 3 else np.eye(3)
                M = M @ T(o) @ R4(rot)
                self.M[f"{fname}{i}_{side}"] = M
        base, segs, radii = THUMB
        curls = g["thumb"]
        o = np.array(base, float)
        o[0] *= sgn
        # thumb points forward/out of the palm side
        tr = rot_euler(-50, 25, -55)
        tr = rot_euler(-50, sgn * 25, sgn * -55) if True else tr
        M = W @ T(o) @ R4(tr) @ R4(rot_euler(0, sgn * curls[0], 0))
        self.M[f"thumb0_{side}"] = M
        for i in range(1, 3):
            o = np.array((segs[i - 1] * sgn, 0, 0))
            M = M @ T(o) @ R4(rot_euler(0, sgn * curls[i], 0))
            self.M[f"thumb{i}_{side}"] = M
        o = np.array((segs[2] * sgn, 0, 0))
        self.M[f"thumb3_{side}"] = M @ T(o)

    # ------------------------------------------------------------------
    def j(self, name):
        return self.M[name][:3, 3].copy()

    def F(self, name):
        return self.M[name][:3, :3].copy()

    def wp(self, name, local, side_sgn=None):
        """World position of a point given in a bone's local frame (L convention)."""
        l = np.array(local, float)
        if side_sgn is None:
            side_sgn = -1 if name.endswith("_R") else 1
        l[0] *= side_sgn
        return self.M[name][:3, :3] @ l + self.M[name][:3, 3]

    def palm(self, side):
        """Palm centre, palm normal (out of the palm) and hand forward axis."""
        sgn = 1 if side == "L" else -1
        Wm = self.M[f"wrist_{side}"]
        c = self.wp(f"wrist_{side}", (0.038, 0.0, -0.012))
        n = -Wm[:3, 2]
        fwd = Wm[:3, 0] * sgn
        return c, n, fwd


# ----------------------------------------------------------------------
# Pose library (degrees). Values for *_R are written in LEFT convention and
# mirrored automatically, so symmetric poses use identical numbers.
# ----------------------------------------------------------------------
DEFAULT_POSE = {
    "pelvis_loc": (0, 0, 0.62),
    "shoulder_L": (0, 72, -6), "shoulder_R": (0, 72, -6),
    "elbow_L": (0, 0, -12), "elbow_R": (0, 0, -12),
    "wrist_L": (-10, 0, 0), "wrist_R": (-10, 0, 0),
    "hip_L": (0, -2, 0), "hip_R": (0, -2, 0),
    "hand_L": "relaxed", "hand_R": "relaxed",
}

POSES = {
    "tpose": {
        "shoulder_L": (0, 0, 0), "shoulder_R": (0, 0, 0),
        "elbow_L": (0, 0, 0), "elbow_R": (0, 0, 0),
        "wrist_L": (0, 0, 0), "wrist_R": (0, 0, 0),
        "hand_L": "open", "hand_R": "open",
    },
    "apose": {
        "shoulder_L": (0, 45, 0), "shoulder_R": (0, 45, 0),
        "elbow_L": (0, 0, -5), "elbow_R": (0, 0, -5),
        "hand_L": "relaxed", "hand_R": "relaxed",
    },
    "stand": {},
    # Village street: sitting on a stone ledge, cheek resting on her right hand.
    "sit_chin": {
        "pelvis_loc": (0, 0.0, 0.43),
        "spine": (16, 0, 0), "chest": (10, 0, 0), "neck": (-4, 0, 0), "head": (-8, -10, 14),
        "hip_L": (-82, -4, -6), "knee_L": (88, 0, 0), "ankle_L": (-4, 0, 0),
        "hip_R": (-84, -6, -4), "knee_R": (86, 0, 0), "ankle_R": (-2, 0, 0),
        "ik_R": dict(target=("head", (0.035, -0.085, -0.075)), pole=(0.1, -0.2, -1.0),
                     hand_dir=(-0.35, 0.25, 1.0), palm=(-0.2, 1.0, 0.25)),
        "hand_R": "chin",
        "ik_L": dict(target=("pelvis", (0.06, -0.24, -0.02)), pole=(0.6, 0.3, -0.6),
                     hand_dir=(-0.3, -1.0, -0.2), palm=(0, 0, -1)),
        "hand_L": "relaxed",
    },
    # Market: standing, holding an apple up in her right hand.
    "hold_apple": {
        "spine": (0, 0, 4), "head": (4, 6, -8),
        "hip_L": (0, -4, 4), "hip_R": (-4, -1, 0), "knee_R": (8, 0, 0),
        "ik_R": dict(target=("chest", (0.17, -0.21, 0.06)), pole=(0.5, 0.2, -1.0),
                     hand_dir=(-0.3, -0.6, 0.6), palm=(0.3, -0.35, 0.9)),
        "hand_R": "hold",
        "shoulder_L": (0, 74, -2), "elbow_L": (0, 0, -15), "hand_L": "relaxed",
    },
    # Garage: wrench raised in the right hand next to her head, wink.
    "hold_wrench": {
        "spine": (0, 0, -4), "head": (2, 6, -16),
        "ik_R": dict(target=("head", (0.20, -0.08, 0.02)), pole=(0.8, 0.2, -0.6),
                     hand_dir=(-0.2, -0.3, 1.0), palm=(1.0, 0.0, 0.2)),
        "hand_R": "grip",
        "ik_L": dict(target=("pelvis", (0.16, -0.06, 0.04)), pole=(0.8, 0.5, -0.3),
                     hand_dir=(0.1, -0.3, -1.0), palm=(-1.0, 0.0, 0)),
        "hand_L": "relaxed",
    },
    # Home: sitting on steps, peace sign.
    "sit_peace": {
        "pelvis_loc": (0, 0.0, 0.40),
        "spine": (6, 0, 0), "head": (0, -8, 0),
        "hip_L": (-85, -10, -10), "knee_L": (95, 0, 0),
        "hip_R": (-85, -10, -10), "knee_R": (95, 0, 0),
        "ik_R": dict(target=("head", (0.17, -0.12, 0.02)), pole=(0.8, 0.2, -0.6),
                     hand_dir=(0.15, 0.1, 1.0), palm=(0.0, -1.0, 0.1)),
        "hand_R": "peace",
        "ik_L": dict(target=("pelvis", (0.14, -0.24, 0.03)), pole=(0.8, 0.2, -0.6),
                     hand_dir=(0.0, -1.0, -0.3), palm=(0, 0, -1)),
        "hand_L": "relaxed",
    },
    # Farm: holding a basket with both hands in front of her waist.
    "hold_basket": {
        "spine": (4, 0, 0), "head": (6, 0, 0),
        "ik_L": dict(target=("pelvis", (0.13, -0.20, 0.10)), pole=(0.7, 0.4, -0.6),
                     hand_dir=(-0.3, -1.0, 0.0), palm=(-0.8, 0, 0.5)),
        "ik_R": dict(target=("pelvis", (0.13, -0.20, 0.10)), pole=(0.7, 0.4, -0.6),
                     hand_dir=(-0.3, -1.0, 0.0), palm=(-0.8, 0, 0.5)),
        "hand_L": "grip", "hand_R": "grip",
    },
    # School: peace sign by her face, other hand on the backpack strap.
    "peace_stand": {
        "head": (0, 8, 0), "hip_L": (0, -4, 0), "hip_R": (-3, -2, 0), "knee_R": (6, 0, 0),
        "ik_L": dict(target=("head", (0.18, -0.10, 0.03)), pole=(0.8, 0.2, -0.6),
                     hand_dir=(0.1, 0.1, 1.0), palm=(0.0, -1.0, 0.1)),
        "hand_L": "peace",
        "ik_R": dict(target=("chest", (0.075, -0.075, 0.05)), pole=(0.8, 0.3, -0.6),
                     hand_dir=(-0.2, 0.0, -1.0), palm=(-0.3, 1, 0)),
        "hand_R": "grip",
    },
    # Lab: holding a flask up in her left hand.
    "hold_flask": {
        "head": (2, 6, 8),
        "ik_L": dict(target=("chest", (0.17, -0.22, 0.08)), pole=(0.6, 0.2, -1.0),
                     hand_dir=(0.2, -0.6, 0.6), palm=(-0.8, 0.0, 0.3)),
        "hand_L": "hold",
        "shoulder_R": (0, 72, -8), "elbow_R": (0, 0, -15), "hand_R": "relaxed",
    },
    # Park: joyful jump with arms out.
    "jump": {
        "pelvis_loc": (0, 0, 0.70),
        "spine": (-6, 0, 0), "head": (-10, 0, 0),
        "hip_L": (-20, -8, 0), "knee_L": (40, 0, 0),
        "hip_R": (-60, -4, 0), "knee_R": (95, 0, 0),
        "ik_L": dict(target=("chest", (0.45, -0.08, 0.22)), pole=(0.0, 0.3, -1.0),
                     hand_dir=(1.0, -0.1, 0.4), palm=(0, -1, 0.2)),
        "ik_R": dict(target=("chest", (0.45, -0.08, 0.22)), pole=(0.0, 0.3, -1.0),
                     hand_dir=(1.0, -0.1, 0.4), palm=(0, -1, 0.2)),
        "hand_L": "open", "hand_R": "open",
    },
    # Beach: sitting on the sand hugging her knees.
    "sit_hug": {
        "pelvis_loc": (0, 0.05, 0.10),
        "spine": (18, 0, 0), "chest": (8, 0, 0), "head": (-20, 0, 0),
        "hip_L": (-120, -6, 0), "knee_L": (135, 0, 0),
        "hip_R": (-120, -6, 0), "knee_R": (135, 0, 0),
        "ik_L": dict(target=("pelvis", (0.02, -0.30, 0.22)), pole=(1.0, 0.2, -0.3),
                     hand_dir=(-1.0, -0.2, 0.0), palm=(0, 1, 0)),
        "ik_R": dict(target=("pelvis", (0.02, -0.30, 0.22)), pole=(1.0, 0.2, -0.3),
                     hand_dir=(-1.0, -0.2, 0.0), palm=(0, 1, 0)),
        "hand_L": "relaxed", "hand_R": "relaxed",
    },
}
