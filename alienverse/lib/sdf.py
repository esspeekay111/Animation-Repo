"""Tiny signed-distance-field modeller.

Shapes are combined on a voxel grid with smooth unions (each primitive only
touches the voxels inside its own bounding box, so hundreds of primitives stay
fast). The grid is turned into a Blender mesh with marching cubes.
"""
import numpy as np
from skimage import measure

FAR = 0.08  # clamp distance; only the zero crossing matters


def _norm(v):
    v = np.asarray(v, dtype=np.float64)
    n = np.linalg.norm(v)
    return v / n if n > 0 else v


# ---------------------------------------------------------------- primitives
class Prim:
    def bbox(self):
        raise NotImplementedError

    def eval(self, p):
        raise NotImplementedError


class RoundCone(Prim):
    """Capsule with different radii at each end (exact SDF, Inigo Quilez)."""

    def __init__(self, a, b, ra, rb):
        self.a = np.asarray(a, float)
        self.b = np.asarray(b, float)
        self.ra, self.rb = float(ra), float(rb)

    def bbox(self):
        r = max(self.ra, self.rb)
        return np.minimum(self.a, self.b) - r, np.maximum(self.a, self.b) + r

    def eval(self, p):
        a, b, r1, r2 = self.a, self.b, self.ra, self.rb
        ba = b - a
        l2 = ba @ ba
        if l2 < 1e-12:
            return np.linalg.norm(p - a, axis=-1) - max(r1, r2)
        rr = r1 - r2
        a2 = l2 - rr * rr
        il2 = 1.0 / l2
        pa = p - a
        y = pa @ ba
        z = y - l2
        xv = pa * l2 - y[..., None] * ba
        x2 = np.einsum('...i,...i->...', xv, xv)
        y2 = y * y * l2
        z2 = z * z * l2
        k = np.sign(rr) * rr * rr * x2
        out = np.empty_like(y)
        c1 = np.sign(z) * a2 * z2 > k
        c2 = np.sign(y) * a2 * y2 < k
        out[c1] = np.sqrt(x2[c1] + z2[c1]) * il2 - r2
        m2 = c2 & ~c1
        out[m2] = np.sqrt(x2[m2] + y2[m2]) * il2 - r1
        m3 = ~(c1 | c2)
        out[m3] = (np.sqrt(x2[m3] * a2 * il2) + y[m3] * rr) * il2 - r1
        return out


class Ellipsoid(Prim):
    def __init__(self, c, radii, rot=None):
        self.c = np.asarray(c, float)
        self.r = np.asarray(radii, float)
        self.R = np.eye(3) if rot is None else np.asarray(rot, float)

    def bbox(self):
        ext = np.abs(self.R) @ self.r
        return self.c - ext, self.c + ext

    def eval(self, p):
        q = (p - self.c) @ self.R  # into local frame
        k0 = np.linalg.norm(q / self.r, axis=-1)
        k1 = np.linalg.norm(q / (self.r * self.r), axis=-1)
        return k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)


class Sphere(Prim):
    def __init__(self, c, r):
        self.c = np.asarray(c, float)
        self.r = float(r)

    def bbox(self):
        return self.c - self.r, self.c + self.r

    def eval(self, p):
        return np.linalg.norm(p - self.c, axis=-1) - self.r


class RoundBox(Prim):
    def __init__(self, c, half, radius, rot=None):
        self.c = np.asarray(c, float)
        self.h = np.asarray(half, float)
        self.rad = float(radius)
        self.R = np.eye(3) if rot is None else np.asarray(rot, float)

    def bbox(self):
        ext = np.abs(self.R) @ (self.h + self.rad)
        return self.c - ext, self.c + ext

    def eval(self, p):
        q = np.abs((p - self.c) @ self.R) - self.h
        outside = np.linalg.norm(np.maximum(q, 0.0), axis=-1)
        inside = np.minimum(np.max(q, axis=-1), 0.0)
        return outside + inside - self.rad


class Torus(Prim):
    """Torus lying in local XY plane (axis = local Z)."""

    def __init__(self, c, R, r, rot=None):
        self.c = np.asarray(c, float)
        self.Rmaj, self.rmin = float(R), float(r)
        self.M = np.eye(3) if rot is None else np.asarray(rot, float)

    def bbox(self):
        e = self.Rmaj + self.rmin
        return self.c - e, self.c + e

    def eval(self, p):
        q = (p - self.c) @ self.M
        qx = np.linalg.norm(q[..., :2], axis=-1) - self.Rmaj
        return np.sqrt(qx * qx + q[..., 2] ** 2) - self.rmin


class Offset(Prim):
    """Wrap another primitive and inflate it by `d` (can be a callable of p)."""

    def __init__(self, prim, d):
        self.p, self.d = prim, d

    def bbox(self):
        lo, hi = self.p.bbox()
        m = self.d if not callable(self.d) else 0.04
        return lo - m, hi + m

    def eval(self, p):
        d = self.d(p) if callable(self.d) else self.d
        return self.p.eval(p) - d


# ---------------------------------------------------------------- operators
def smin(a, b, k):
    if k <= 0:
        return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0.0) / k
    return np.minimum(a, b) - h * h * k * 0.25


def smax(a, b, k):
    return -smin(-a, -b, k)


def rot_from_axes(x=None, y=None, z=None):
    """Build a rotation matrix whose columns are local axes in world space."""
    if z is not None and y is not None:
        z = _norm(z)
        x = _norm(np.cross(y, z))
        y = np.cross(z, x)
    elif x is not None and z is not None:
        x = _norm(x)
        y = _norm(np.cross(z, x))
        z = np.cross(x, y)
    elif x is not None and y is not None:
        x = _norm(x)
        z = _norm(np.cross(x, y))
        y = np.cross(z, x)
    return np.stack([x, y, z], axis=1)


def rot_euler(rx=0, ry=0, rz=0, deg=True):
    if deg:
        rx, ry, rz = np.radians([rx, ry, rz])
    cx, sx, cy, sy, cz, sz = np.cos(rx), np.sin(rx), np.cos(ry), np.sin(ry), np.cos(rz), np.sin(rz)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


# ---------------------------------------------------------------- grid
class Grid:
    def __init__(self, lo, hi, voxel):
        self.voxel = float(voxel)
        self.lo = np.asarray(lo, float) - 2 * voxel
        hi = np.asarray(hi, float) + 2 * voxel
        self.shape = tuple(int(np.ceil((hi[i] - self.lo[i]) / voxel)) + 1 for i in range(3))
        self.d = np.full(self.shape, FAR, dtype=np.float32)

    def _block(self, lo, hi, margin):
        i0 = np.floor((np.asarray(lo) - margin - self.lo) / self.voxel).astype(int)
        i1 = np.ceil((np.asarray(hi) + margin - self.lo) / self.voxel).astype(int) + 1
        i0 = np.clip(i0, 0, self.shape)
        i1 = np.clip(i1, 0, self.shape)
        if np.any(i1 <= i0):
            return None
        xs = self.lo[0] + np.arange(i0[0], i1[0]) * self.voxel
        ys = self.lo[1] + np.arange(i0[1], i1[1]) * self.voxel
        zs = self.lo[2] + np.arange(i0[2], i1[2]) * self.voxel
        P = np.stack(np.meshgrid(xs, ys, zs, indexing='ij'), axis=-1)
        sl = tuple(slice(i0[i], i1[i]) for i in range(3))
        return sl, P

    def add(self, prim, k=0.0):
        lo, hi = prim.bbox()
        blk = self._block(lo, hi, k + 4 * self.voxel)
        if blk is None:
            return self
        sl, P = blk
        v = np.minimum(prim.eval(P), FAR).astype(np.float32)
        self.d[sl] = smin(self.d[sl], v, k)
        return self

    def sub(self, prim, k=0.0):
        lo, hi = prim.bbox()
        blk = self._block(lo, hi, k + 4 * self.voxel)
        if blk is None:
            return self
        sl, P = blk
        v = np.minimum(prim.eval(P), FAR).astype(np.float32)
        self.d[sl] = smax(self.d[sl], -v, k)
        return self

    def points(self):
        xs = self.lo[0] + np.arange(self.shape[0]) * self.voxel
        ys = self.lo[1] + np.arange(self.shape[1]) * self.voxel
        zs = self.lo[2] + np.arange(self.shape[2]) * self.voxel
        return np.stack(np.meshgrid(xs, ys, zs, indexing='ij'), axis=-1)

    def intersect_fn(self, fn, k=0.0, chunk=24):
        """Intersect with an implicit fn(P)->dist, evaluated in x-slabs and only
        where the shape exists (memory friendly)."""
        ys = self.lo[1] + np.arange(self.shape[1]) * self.voxel
        zs = self.lo[2] + np.arange(self.shape[2]) * self.voxel
        for i0 in range(0, self.shape[0], chunk):
            i1 = min(self.shape[0], i0 + chunk)
            sub = self.d[i0:i1]
            mask = sub < (k + 4 * self.voxel)
            if not mask.any():
                continue
            xs = self.lo[0] + np.arange(i0, i1) * self.voxel
            idx = np.nonzero(mask)
            P = np.stack([xs[idx[0]], ys[idx[1]], zs[idx[2]]], axis=-1)
            v = fn(P).astype(np.float32)
            sub[idx] = smax(sub[idx], v, k)
        return self

    def offset(self, amount):
        self.d = self.d - amount
        return self

    def copy(self):
        g = Grid.__new__(Grid)
        g.voxel, g.lo, g.shape, g.d = self.voxel, self.lo.copy(), self.shape, self.d.copy()
        return g

    def mesh(self, step=1):
        if self.d.min() > 0:
            return None, None
        verts, faces, normals, _ = measure.marching_cubes(
            self.d, level=0.0, spacing=(self.voxel,) * 3, step_size=step,
            allow_degenerate=False)
        verts = verts + self.lo
        # marching_cubes winding gives inward normals for negative-inside data
        faces = faces[:, ::-1]
        return verts, faces


def to_blender(name, grid, coll=None, step=1, smooth_iters=0, decimate=None):
    import bpy
    verts, faces = grid.mesh(step)
    if verts is None:
        return None
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts.tolist(), [], faces.tolist())
    me.validate()
    me.update()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    (coll or bpy.context.scene.collection).objects.link(obj)
    if decimate:
        m = obj.modifiers.new("Decimate", 'DECIMATE')
        m.ratio = decimate
        m.use_collapse_triangulate = True
        for o in list(bpy.context.view_layer.objects.selected):
            if o is not None:
                o.select_set(False)
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.modifier_apply(modifier=m.name)
        for p in obj.data.polygons:
            p.use_smooth = True
    if smooth_iters:
        m = obj.modifiers.new("Smooth", 'SMOOTH')
        m.factor = 0.5
        m.iterations = smooth_iters
    return obj
