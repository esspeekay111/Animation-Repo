// SCENE 3 (s04, s05) — "With the right biological signals, these stem cells can develop into
// different types of brain cells. Gradually, they organize themselves into tiny
// three-dimensional structures called brain organoids."
// 4A  stem cells multiplying in the culture dish; glowing signal molecules drift down over them.
// 4B  ("these stem cells can develop") the cells become different brain cells: neurons grow
//     branching extensions, star-shaped astrocytes, progenitors.
// 5A  ("Gradually, they organize themselves") the cells gather into a small sphere.
// 5B  ("tiny three-dimensional structures") inside it: neurons and extensions growing.
// 5C  ("called brain organoids") the finished organoid floating in the culture medium.
import React from 'react';
import {ASTRO_CELL, CellInst, CellSwarm, GlowPoints, GP, MicroWorld, Neuron, NEURON_CELL, Organoid, PINK, rgb, STEM_CELL} from '../components/Bio';
import {ballPoints} from '../lib/bio';
import {Cam, hash, kf, kfv, ramp} from '../lib/anim';
import {V3} from '../lib/rig';
import {CUT, SCENES, W} from '../timeline';
import {Lens} from './common';

const lin = (x: number) => x;

// colony slots (hex packing), oldest first from the centre; each new cell buds off the nearest older one
const SLOTS = (() => {
  const out: V3[] = [];
  for (let q = -6; q <= 6; q++)
    for (let r = -6; r <= 6; r++) {
      const x = (q + r * 0.5) * 0.25;
      const z = r * 0.217;
      if (Math.hypot(x, z) < 1.55) out.push([x + (hash(q * 13 + r) - 0.5) * 0.05, 0.02 * hash(q + r * 7), z + (hash(q * 7 + r) - 0.5) * 0.05]);
    }
  out.sort((a, b) => Math.hypot(a[0], a[2]) - Math.hypot(b[0], b[2]));
  return out;
})();
const PARENT = SLOTS.map((s, i) => {
  if (i === 0) return 0;
  let best = 0;
  let bd = 1e9;
  for (let j = 0; j < i; j++) {
    const d = Math.hypot(s[0] - SLOTS[j][0], s[2] - SLOTS[j][2]);
    if (d < bd) {
      bd = d;
      best = j;
    }
  }
  return best;
});

const colony = (f: number, f0: number, f1: number): CellInst[] => {
  const n = SLOTS.length;
  const out: CellInst[] = [];
  for (let i = 0; i < n; i++) {
    const born = f0 - 60 + (i / n) * (f1 - f0 + 40); // the first ones already exist
    const t = ramp(f, born, born + 14);
    if (t <= 0) continue;
    const a = SLOTS[PARENT[i]];
    const b = SLOTS[i];
    out.push({p: [a[0] + (b[0] - a[0]) * t, b[1], a[2] + (b[2] - a[2]) * t], s: 0.12 * (0.55 + 0.45 * t), sy: 0.85, c: [1, 1, 1]});
  }
  return out;
};

// brain cells for 4B: [position, kind, seed]
const BRAIN_CELLS: [V3, 'neuron' | 'astro', number][] = [
  [[-0.42, 0.1, 0.15], 'neuron', 11],
  [[0.38, 0.12, -0.2], 'neuron', 12],
  [[0.02, -0.02, 0.55], 'astro', 13],
  [[-0.15, 0.05, -0.65], 'neuron', 14],
  [[0.72, 0.02, 0.38], 'astro', 15],
  [[-0.85, 0.02, -0.35], 'astro', 16],
  [[0.75, 0.08, -0.85], 'neuron', 17],
  [[-0.8, 0.08, 0.7], 'neuron', 18],
];
const PROGENITORS: CellInst[] = Array.from({length: 22}, (_, i) => {
  const a = hash(i * 3.3) * Math.PI * 2;
  const r = 0.4 + hash(i * 5.1) * 1.4;
  return {p: [Math.cos(a) * r, -0.02, Math.sin(a) * r * 0.9], s: 0.09, sy: 0.85, c: [1, 1, 1]};
});

// 5A: cells gather from scattered positions into a ball
const GATHER = (() => {
  const target = ballPoints(130, 41, 0.35);
  return target.map((t, i) => {
    const a = hash(i * 1.7) * Math.PI * 2;
    const r = 1.6 + hash(i * 2.9) * 2.2;
    const start: V3 = [Math.cos(a) * r, (hash(i * 4.1) - 0.5) * 2.4, Math.sin(a) * r];
    const tint: [number, number, number] = i % 3 === 0 ? [1.25, 0.8, 1.05] : i % 3 === 1 ? [0.85, 0.9, 1.25] : [1.05, 0.85, 1.25];
    return {start, end: [t[0] * 0.85, t[1] * 0.8, t[2] * 0.85] as V3, delay: hash(i * 6.1), tint};
  });
})();

export const Scene3: React.FC<{frame: number}> = ({frame: f}) => {
  const c = CUT();
  const end = SCENES.s3.to;

  // ---------------------------------------------------------------- 4A colony + signals
  if (f < c.neurons) {
    const k = (f - c.colony) / (c.neurons - c.colony);
    const cells = colony(f, c.colony, c.neurons);
    const sig0 = W(4, 'right') - 6;
    const sig: GP[] = Array.from({length: 70}, (_, i) => {
      const t = Math.max(0, (f - sig0 - hash(i) * 25) / 45);
      const x = (hash(i * 2.3) - 0.5) * 3.4 + 0.2 * Math.sin(f * 0.04 + i);
      const z = (hash(i * 3.7) - 0.5) * 2.6;
      const y = 2.2 - 2.0 * Math.min(1, t) + 0.05 * Math.sin(f * 0.1 + i);
      const col = ['#ffd36b', '#7dffb2', '#ff8fe0', '#8fe0ff'][i % 4];
      const a = t <= 0 ? 0 : Math.min(1, t * 3) * (t > 1 ? Math.max(0, 1.6 - t) : 1);
      return {p: [x, y, z], c: rgb(col, 2.4 * a), s: 0.8 + 0.4 * hash(i * 9)};
    });
    const cam: Cam = {pos: kfv(k, [[0, [-1.5, 2.6, 2.9]], [1, [0.4, 2.3, 3.0]]], lin), tgt: kfv(k, [[0, [-0.1, 0.25, -0.1]], [1, [0.2, 0.3, -0.2]]], lin), fov: 44, focus: kf(k, [[0, 3.8], [1, 3.6]]), aperture: 1.0};
    return (
      <>
        <MicroWorld frame={f} bg="#030a18" fog={0.09} />
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.13, 0]}>
          <circleGeometry args={[7, 48]} />
          <meshStandardMaterial color="#16263e" roughness={0.3} metalness={0.2} transparent opacity={0.55} />
        </mesh>
        <CellSwarm frame={f} cells={cells} look={STEM_CELL} />
        <GlowPoints pts={sig} size={0.09} />
        <Lens cam={cam} fx={{focusRange: 0.9, bloom: 1.25}} />
      </>
    );
  }

  // ---------------------------------------------------------------- 4B brain cells
  if (f < c.gather) {
    const k = (f - c.neurons) / (c.gather - c.neurons);
    const g0 = W(4, 'develop') - 4;
    const cam: Cam = {pos: kfv(k, [[0, [0.9, 1.25, 1.55]], [1, [-0.3, 1.35, 1.7]]], lin), tgt: kfv(k, [[0, [0.05, 0.05, -0.05]], [1, [-0.05, 0.05, 0]]], lin), fov: 50, focus: kf(k, [[0, 2.0], [1, 2.1]]), aperture: 1.1};
    return (
      <>
        <MicroWorld frame={f} bg="#030a18" fog={0.085} />
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.13, 0]}>
          <circleGeometry args={[7, 48]} />
          <meshStandardMaterial color="#16263e" roughness={0.3} metalness={0.2} transparent opacity={0.55} />
        </mesh>
        <CellSwarm frame={f} cells={PROGENITORS} look={STEM_CELL} />
        {BRAIN_CELLS.map(([p, kind, seed], i) => {
          const grow = ramp(f, g0 + i * 5, g0 + i * 5 + 70);
          return <Neuron key={i} frame={f} seed={seed} kind={kind} position={p} rotation={[0, hash(seed) * 6, 0]} r={kind === 'astro' ? 0.13 : 0.15} grow={grow} look={kind === 'astro' ? ASTRO_CELL : NEURON_CELL} pulse={grow > 0.9 ? 0.6 : 0} />;
        })}
        <Lens cam={cam} fx={{focusRange: 1.2, bloom: 1.25}} />
      </>
    );
  }

  // ---------------------------------------------------------------- 5A cells gather into a sphere
  if (f < c.inside) {
    const k = (f - c.gather) / (c.inside - c.gather);
    const span = c.inside - c.gather;
    const cells: CellInst[] = GATHER.map((g) => {
      const t = ramp(f, c.gather - 10 + g.delay * span * 0.45, c.gather + span * 0.55 + g.delay * span * 0.45);
      const sw = Math.sin(t * Math.PI) * 0.4;
      return {p: [g.start[0] + (g.end[0] - g.start[0]) * t + sw * 0.3, g.start[1] + (g.end[1] - g.start[1]) * t, g.start[2] + (g.end[2] - g.start[2]) * t - sw * 0.3], s: 0.11, sy: 0.9, c: g.tint};
    });
    const shell = ramp(f, c.inside - 22, c.inside + 6);
    const cam: Cam = {pos: kfv(k, [[0, [0.0, 0.9, 6.4]], [1, [0.4, 0.5, 4.4]]], lin), tgt: [0, 0, 0], fov: 44, focus: kf(k, [[0, 6.4], [1, 4.4]]), aperture: 0.8};
    return (
      <>
        <MicroWorld frame={f} bg="#030a18" fog={0.06} shafts={0.18} />
        <group rotation={[0.1, f * 0.006, 0]}>
          <CellSwarm frame={f} cells={cells} look={NEURON_CELL} fade={1 - 0.6 * shell} />
          {shell > 0.01 ? <Organoid frame={f} seed={3} scale={0.95} grow={0.25} activity={0.1} shell={shell * 0.8} links={0} /> : null}
        </group>
        <Lens cam={cam} fx={{focusRange: 2.2, bloom: 1.25}} />
      </>
    );
  }

  // ---------------------------------------------------------------- 5B inside the forming organoid
  if (f < c.organoid) {
    const k = (f - c.inside) / (c.organoid - c.inside);
    const cam: Cam = {pos: kfv(k, [[0, [0.9, 0.45, 2.5]], [1, [0.55, 0.3, 1.65]]], lin), tgt: kfv(k, [[0, [0.1, 0.05, 0]], [1, [0.05, 0, -0.1]]], lin), fov: 46, focus: kf(k, [[0, 2.2], [1, 1.5]]), aperture: 1.5};
    return (
      <>
        <MicroWorld frame={f} bg="#030a18" fog={0.06} shafts={0.14} />
        <Organoid frame={f} seed={3} rotation={[0.1, f * 0.006, 0]} grow={kf(k, [[0, 0.35], [1, 1]])} activity={0.55} />
        <Lens cam={cam} fx={{focusRange: 0.9, bloom: 1.25}} />
      </>
    );
  }

  // ---------------------------------------------------------------- 5C the finished organoid
  const k = (f - c.organoid) / (end - c.organoid);
  const yaw = kf(k, [[0, 0.5], [1, 0.15]], lin);
  const cam: Cam = {pos: [Math.sin(yaw) * 4.7, 0.6, Math.cos(yaw) * 4.7], tgt: [0, -0.05, 0], fov: 42, focus: 4.7, aperture: 0.8};
  return (
    <>
      <MicroWorld frame={f} bg="#030a18" fog={0.06} shafts={0.2} particles={320} />
      <Organoid frame={f} seed={3} rotation={[0.1, f * 0.006, 0]} scale={0.9} grow={1} activity={0.6} />
      <Lens cam={cam} fx={{focusRange: 1.8, bloom: 1.3}} />
    </>
  );
};
