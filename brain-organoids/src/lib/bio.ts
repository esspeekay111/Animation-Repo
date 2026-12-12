// Procedural geometry for the biology: lumpy organoid bodies, branching neurons (with a
// growth attribute so they can grow on screen), the human brain (hemispheres with folds,
// cerebellum, brain stem) and neural networks. Everything is generated once and cached.
import * as THREE from 'three';
import {mergeGeometries, mergeVertices} from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import {fbm, noise3, randDir, rng} from './noise';

type V3 = [number, number, number];
const cache = new Map<string, unknown>();
const memo = <T,>(key: string, make: () => T): T => {
  if (!cache.has(key)) cache.set(key, make());
  return cache.get(key) as T;
};

const norm = (v: V3): V3 => {
  const l = Math.hypot(v[0], v[1], v[2]) || 1;
  return [v[0] / l, v[1] / l, v[2] / l];
};
const add = (a: V3, b: V3, k = 1): V3 => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k];

/** Smooth unit sphere with shared vertices (no seams), `detail` subdivisions. */
const ballGeo = (detail: number) => {
  const g = new THREE.IcosahedronGeometry(1, detail);
  g.deleteAttribute('normal');
  g.deleteAttribute('uv');
  return mergeVertices(g);
};

// ------------------------------------------------------------------ organoid body
export type Lump = {dir: V3; amp: number; width: number};

/** Irregular rounded tissue: low-frequency noise plus a few budding lobes. Radius ~1. */
export const organoidGeo = (seed: number, detail = 40) =>
  memo(`org_${seed}_${detail}`, () => {
    const r = rng(seed);
    const lumps: Lump[] = Array.from({length: 7}, () => ({dir: randDir(r), amp: 0.1 + r() * 0.2, width: 0.25 + r() * 0.3}));
    const ax: V3 = [0.88 + r() * 0.22, 0.82 + r() * 0.18, 0.9 + r() * 0.2];
    const g = ballGeo(detail);
    const p = g.getAttribute('position') as THREE.BufferAttribute;
    const o = seed * 7.13;
    for (let i = 0; i < p.count; i++) {
      const v: V3 = [p.getX(i), p.getY(i), p.getZ(i)];
      let d = 0.92 + 0.24 * fbm(v[0] * 1.3 + o, v[1] * 1.3, v[2] * 1.3 - o, 3) + 0.045 * fbm(v[0] * 4.5 + o, v[1] * 4.5, v[2] * 4.5, 2);
      for (const l of lumps) {
        const c = v[0] * l.dir[0] + v[1] * l.dir[1] + v[2] * l.dir[2];
        d += l.amp * Math.exp(-((1 - c) * (1 - c)) / (l.width * l.width * 0.5));
      }
      p.setXYZ(i, v[0] * d * ax[0], v[1] * d * ax[1], v[2] * d * ax[2]);
    }
    g.computeVertexNormals();
    return g;
  });

// ------------------------------------------------------------------ neurons
export type Branch = {pts: V3[]; d0: number; len: number; radius: number; order: number};
export type Tree = {geo: THREE.BufferGeometry; branches: Branch[]; curves: {curve: THREE.CatmullRomCurve3; g0: number; g1: number}[]; tips: V3[]; reach: number};

export type TreeOpts = {
  seed: number;
  origin?: V3;
  primaries?: number; // number of branches leaving the soma
  dirs?: V3[]; // optional fixed primary directions
  steps?: number; // segments per primary branch
  seg?: number; // segment length
  curl?: number; // randomness of the path
  bias?: V3; // drift added to every step (e.g. toward a target)
  branchP?: number; // chance of a side branch at each step
  maxOrder?: number;
  radius?: number; // primary branch radius
  taper?: number; // 0..1 how much a branch thins toward its tip
  axon?: {dir: V3; steps: number; seg?: number}; // one long straighter branch
  radial?: number;
};

/** Branching neuron (or bridge bundle): merged tubes with aGrow = distance from soma (0..1). */
export const tree = (o: TreeOpts): Tree => {
  const r = rng(o.seed);
  const origin = o.origin ?? [0, 0, 0];
  const seg = o.seg ?? 0.06;
  const curl = o.curl ?? 0.45;
  const bias = o.bias ?? [0, 0, 0];
  const branches: Branch[] = [];
  const grow = (start: V3, dir: V3, d0: number, order: number, radius: number, steps: number, segLen: number, c: number) => {
    const pts: V3[] = [start];
    let p = start;
    let d = dir;
    for (let i = 0; i < steps; i++) {
      d = norm(add(add(d, randDir(r), c), bias));
      p = add(p, d, segLen * (0.8 + r() * 0.4));
      pts.push(p);
      if (order < (o.maxOrder ?? 2) && i > 0 && i < steps - 1 && r() < (o.branchP ?? 0.3)) {
        const side = norm(add(d, randDir(r), 1.1));
        grow(p, side, d0 + (i + 1) * segLen, order + 1, radius * 0.62, Math.max(2, Math.floor((steps - i) * 0.75)), segLen * 0.85, c);
      }
    }
    branches.push({pts, d0, len: steps * segLen, radius, order});
  };
  const n = o.dirs?.length ?? o.primaries ?? 5;
  for (let k = 0; k < n; k++) {
    const dir = o.dirs ? norm(o.dirs[k]) : randDir(r);
    grow(origin, dir, 0, 0, o.radius ?? 0.012, o.steps ?? 6, seg, curl);
  }
  if (o.axon) grow(origin, norm(o.axon.dir), 0, 0, (o.radius ?? 0.012) * 0.8, o.axon.steps, o.axon.seg ?? seg * 1.3, curl * 0.45);
  const reach = Math.max(...branches.map((b) => b.d0 + b.len));
  const radial = o.radial ?? 5;
  const geos: THREE.BufferGeometry[] = [];
  const curves: Tree['curves'] = [];
  const tips: V3[] = [];
  for (const b of branches) {
    const curve = new THREE.CatmullRomCurve3(b.pts.map((q) => new THREE.Vector3(...q)));
    const segs = Math.max(4, (b.pts.length - 1) * 3);
    const tg = new THREE.TubeGeometry(curve, segs, b.radius, radial, false);
    const pos = tg.getAttribute('position') as THREE.BufferAttribute;
    const grow = new Float32Array(pos.count);
    const c = new THREE.Vector3();
    const v = new THREE.Vector3();
    const taper = o.taper ?? 0.65;
    for (let i = 0; i <= segs; i++) {
      const u = i / segs;
      curve.getPointAt(u, c);
      const k = 1 - taper * u;
      for (let j = 0; j <= radial; j++) {
        const idx = i * (radial + 1) + j;
        v.fromBufferAttribute(pos, idx).sub(c).multiplyScalar(k).add(c);
        pos.setXYZ(idx, v.x, v.y, v.z);
        grow[idx] = (b.d0 + u * b.len) / reach;
      }
    }
    tg.setAttribute('aGrow', new THREE.BufferAttribute(grow, 1));
    tg.deleteAttribute('uv');
    geos.push(tg);
    curves.push({curve, g0: b.d0 / reach, g1: (b.d0 + b.len) / reach});
    tips.push(b.pts[b.pts.length - 1]);
  }
  const geo = mergeGeometries(geos, false)!;
  geos.forEach((g) => g.dispose());
  return {geo, branches, curves, tips, reach};
};

export const treeCached = (key: string, o: TreeOpts) => memo(`tree_${key}`, () => tree(o));

// ------------------------------------------------------------------ brain
const smoothstep = (a: number, b: number, x: number) => {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
};

/** One cerebral hemisphere (side +1 = left, at +x). Object space: brain length ~2.5 (z, front = +z). */
const hemisphere = (side: 1 | -1) => {
  const g = ballGeo(56);
  const p = g.getAttribute('position') as THREE.BufferAttribute;
  const fold = new Float32Array(p.count);
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i);
    const y = p.getY(i);
    const z = p.getZ(i);
    // base shape
    let X = x * 0.52;
    let Y = y * 0.66;
    let Z = z * 1.18;
    if (Y < 0) Y *= 0.72; // flatter base
    if (x * side < 0) X *= 0.3; // flat medial wall toward the midline
    Z += -0.12 * Math.max(0, -z) * (1 - y * y); // longer occipital pole
    Y += 0.12 * Math.max(0, z) * Math.max(0, y); // high rounded frontal lobe
    // temporal lobe: bulges down and out at the lower side, front half
    const tl = Math.exp(-(Math.pow(z - 0.05, 2) / 0.18 + Math.pow(y + 0.55, 2) / 0.08)) * Math.max(0, x * side);
    Y -= 0.2 * tl;
    X += side * 0.1 * tl;
    // lateral sulcus (Sylvian fissure): a groove above the temporal lobe
    const syl = Math.exp(-Math.pow(y + 0.18 - 0.25 * z, 2) / 0.006) * smoothstep(-0.2, 0.3, z) * smoothstep(0.2, 0.7, x * side);
    // gyri: meandering grooves where domain-warped noise crosses zero
    const wx = X * 3.4 + 0.6 * noise3(X * 2, Y * 2, Z * 2);
    const wy = Y * 3.4 + 0.6 * noise3(X * 2 + 5, Y * 2, Z * 2);
    const wz = Z * 3.4 + 0.6 * noise3(X * 2, Y * 2 + 9, Z * 2);
    const n = noise3(wx + side * 13, wy, wz);
    const f = smoothstep(0.0, 0.22, Math.abs(n)) * (1 - 0.9 * syl);
    const medial = x * side < 0 ? 0.35 : 1;
    const d = 0.045 * (f - 0.7) * medial;
    const l = Math.hypot(X, Y, Z) || 1;
    X += (X / l) * d;
    Y += (Y / l) * d;
    Z += (Z / l) * d;
    p.setXYZ(i, X + side * 0.545, Y + 0.12, Z);
    fold[i] = f;
  }
  g.setAttribute('aFold', new THREE.BufferAttribute(fold, 1));
  g.computeVertexNormals();
  return g;
};

const cerebellum = () => {
  const g = ballGeo(36);
  const p = g.getAttribute('position') as THREE.BufferAttribute;
  const fold = new Float32Array(p.count);
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i);
    const y = p.getY(i);
    const z = p.getZ(i);
    const f = 0.5 + 0.5 * Math.sin(y * 26 + 2 * noise3(x * 2, y * 2, z * 2));
    const k = 1 + 0.03 * f;
    p.setXYZ(i, x * 0.78 * k, y * 0.34 * k - 0.5, z * 0.42 * k - 0.82);
    fold[i] = f;
  }
  g.setAttribute('aFold', new THREE.BufferAttribute(fold, 1));
  g.computeVertexNormals();
  return g;
};

const stem = () => {
  const g = new THREE.CylinderGeometry(0.15, 0.11, 0.62, 28, 8);
  g.rotateX(0.32);
  g.translate(0, -0.76, -0.4);
  const fold = new Float32Array(g.getAttribute('position').count).fill(0.5);
  g.setAttribute('aFold', new THREE.BufferAttribute(fold, 1));
  g.deleteAttribute('uv');
  return g;
};

/** The whole brain as one geometry with the aFold attribute. Spans y ~ -1.07..0.9. */
export const brainGeo = () =>
  memo('brain', () => {
    const parts = [hemisphere(1), hemisphere(-1), cerebellum(), stem()];
    const g = mergeGeometries(parts, false)!;
    // normalise y to about -1..1 for the reveal in the hologram shader
    g.translate(0, 0.085, 0);
    return g;
  });

/** Random points inside the brain volume (approximate ellipsoids of the hemispheres). */
export const brainPoints = (n: number, seed: number): V3[] =>
  memo(`bpts_${n}_${seed}`, () => {
    const r = rng(seed);
    const out: V3[] = [];
    while (out.length < n) {
      const x = r() * 2 - 1;
      const y = r() * 2 - 1;
      const z = r() * 2 - 1;
      if (x * x + y * y + z * z > 1) continue;
      const side = x > 0 ? 1 : -1;
      out.push([side * 0.545 + x * 0.42, 0.2 + y * 0.55 * (y < 0 ? 0.75 : 1), z * 1.05]);
    }
    return out;
  });

// ------------------------------------------------------------------ networks
export type Net = {nodes: V3[]; edges: [number, number][]; lines: THREE.BufferGeometry; curves: THREE.QuadraticBezierCurve3[]};

/** Connect each node to its k nearest neighbours with gently curved links. */
export const network = (key: string, nodes: V3[], k: number, maxDist: number, seed = 1, bend = 0.25, segs = 10): Net =>
  memo(`net_${key}`, () => {
    const r = rng(seed);
    const edges: [number, number][] = [];
    const seen = new Set<string>();
    nodes.forEach((a, i) => {
      const near = nodes
        .map((b, j) => ({j, d: Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2])}))
        .filter((e) => e.j !== i && e.d < maxDist)
        .sort((x, y) => x.d - y.d)
        .slice(0, k);
      for (const e of near) {
        const key2 = i < e.j ? `${i}_${e.j}` : `${e.j}_${i}`;
        if (seen.has(key2)) continue;
        seen.add(key2);
        edges.push([i, e.j]);
      }
    });
    const pos: number[] = [];
    const curves: THREE.QuadraticBezierCurve3[] = [];
    for (const [i, j] of edges) {
      const a = new THREE.Vector3(...nodes[i]);
      const b = new THREE.Vector3(...nodes[j]);
      const m = a.clone().add(b).multiplyScalar(0.5);
      const d = a.distanceTo(b);
      m.add(new THREE.Vector3(...randDir(r)).multiplyScalar(d * bend));
      const c = new THREE.QuadraticBezierCurve3(a, m, b);
      curves.push(c);
      const pts = c.getPoints(segs);
      for (let s = 0; s < segs; s++) pos.push(pts[s].x, pts[s].y, pts[s].z, pts[s + 1].x, pts[s + 1].y, pts[s + 1].z);
    }
    const lines = new THREE.BufferGeometry();
    lines.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    return {nodes, edges, lines, curves};
  });

/** Random points in a box. */
export const boxPoints = (n: number, seed: number, min: V3, max: V3): V3[] =>
  memo(`box_${n}_${seed}_${min}_${max}`, () => {
    const r = rng(seed);
    return Array.from({length: n}, () => [min[0] + r() * (max[0] - min[0]), min[1] + r() * (max[1] - min[1]), min[2] + r() * (max[2] - min[2])] as V3);
  });

/** Random points inside a unit ball scaled by s (optionally hollow: rMin..1). */
export const ballPoints = (n: number, seed: number, rMin = 0): V3[] =>
  memo(`ball_${n}_${seed}_${rMin}`, () => {
    const r = rng(seed);
    const out: V3[] = [];
    while (out.length < n) {
      const v: V3 = [r() * 2 - 1, r() * 2 - 1, r() * 2 - 1];
      const l = Math.hypot(...v);
      if (l > 1 || l < rMin) continue;
      out.push(v);
    }
    return out;
  });

/** Several trees as one draw call (curves and tips kept for pulses). */
export const mergeTrees = (key: string, trees: Tree[]): Tree =>
  memo(`merged_${key}`, () => ({
    geo: mergeGeometries(trees.map((t) => t.geo), false)!,
    branches: trees.flatMap((t) => t.branches),
    curves: trees.flatMap((t) => t.curves),
    tips: trees.flatMap((t) => t.tips),
    reach: Math.max(...trees.map((t) => t.reach)),
  }));

/** Thin tubes along curves, one geometry, aGrow = position along each curve (0..1). */
export const tubes = (key: string, curves: THREE.Curve<THREE.Vector3>[], radius: number, segs = 16, radial = 5, taper = 0) =>
  memo(`tubes_${key}`, () => {
    const geos = curves.map((curve) => {
      const tg = new THREE.TubeGeometry(curve, segs, radius, radial, false);
      const pos = tg.getAttribute('position') as THREE.BufferAttribute;
      const grow = new Float32Array(pos.count);
      const c = new THREE.Vector3();
      const v = new THREE.Vector3();
      for (let i = 0; i <= segs; i++) {
        const u = i / segs;
        curve.getPointAt(u, c);
        const k = 1 - taper * Math.abs(u - 0.5) * 2;
        for (let j = 0; j <= radial; j++) {
          const idx = i * (radial + 1) + j;
          if (taper > 0) {
            v.fromBufferAttribute(pos, idx).sub(c).multiplyScalar(k).add(c);
            pos.setXYZ(idx, v.x, v.y, v.z);
          }
          grow[idx] = u;
        }
      }
      tg.setAttribute('aGrow', new THREE.BufferAttribute(grow, 1));
      tg.deleteAttribute('uv');
      return tg;
    });
    const g = mergeGeometries(geos, false)!;
    geos.forEach((x) => x.dispose());
    return g;
  });
