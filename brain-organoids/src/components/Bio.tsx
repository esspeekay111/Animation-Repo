// The microscopic cast: cells (skin cells, stem cells, brain cells), growing neurons,
// brain organoids and the bridges that join two organoids into an assembloid, plus the
// culture-medium environment they float in (fog, light shafts, drifting particles).
import React, {useLayoutEffect, useMemo} from 'react';
import * as THREE from 'three';
import {ballPoints, mergeTrees, network, organoidGeo, Tree, treeCached} from '../lib/bio';
import {SPHERE} from '../lib/geo';
import {hash} from '../lib/anim';
import {rng} from '../lib/noise';
import {V3} from '../lib/rig';
import {neurite, NeuriteOpts, organic, OrganicOpts} from '../lib/shaders';
import {GLOW_SPRITE} from '../lib/textures';
import {LightShaft, Particles} from './Holo';

const T = (f: number) => f / 30;

/** A ShaderMaterial built once per component (options are fixed for its lifetime). */
export const useOrganic = (o: OrganicOpts) => useMemo(() => organic(o), [JSON.stringify(o)]); // eslint-disable-line react-hooks/exhaustive-deps
export const useNeurite = (o: NeuriteOpts) => useMemo(() => neurite(o), [JSON.stringify(o)]); // eslint-disable-line react-hooks/exhaustive-deps

// ------------------------------------------------------------------ glow points
export type GP = {p: V3; c: [number, number, number]; s: number};

/** Additive glowing points with their own colour (HDR) and size. */
export const GlowPoints: React.FC<{pts: GP[]; size?: number; position?: V3; rotation?: V3; scale?: number}> = ({pts, size = 0.1, position, rotation, scale}) => {
  const n = pts.length;
  const geo = useMemo(() => {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 3), 3));
    g.setAttribute('color', new THREE.BufferAttribute(new Float32Array(n * 3), 3));
    g.setAttribute('aSize', new THREE.BufferAttribute(new Float32Array(n), 1));
    return g;
  }, [n]);
  const material = useMemo(() => {
    const m = new THREE.PointsMaterial({map: GLOW_SPRITE(), size, sizeAttenuation: true, vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending});
    m.onBeforeCompile = (sh) => {
      sh.vertexShader = 'attribute float aSize;\n' + sh.vertexShader.replace('gl_PointSize = size;', 'gl_PointSize = size * aSize;');
    };
    return m;
  }, [size]);
  useLayoutEffect(() => {
    const P = geo.getAttribute('position') as THREE.BufferAttribute;
    const C = geo.getAttribute('color') as THREE.BufferAttribute;
    const S = geo.getAttribute('aSize') as THREE.BufferAttribute;
    pts.forEach((q, i) => {
      P.setXYZ(i, q.p[0], q.p[1], q.p[2]);
      C.setXYZ(i, q.c[0], q.c[1], q.c[2]);
      S.setX(i, q.s);
    });
    P.needsUpdate = C.needsUpdate = S.needsUpdate = true;
  });
  return <points geometry={geo} material={material} frustumCulled={false} position={position} rotation={rotation} scale={scale} />;
};

export const rgb = (hex: string, k = 1): [number, number, number] => {
  const c = new THREE.Color(hex);
  return [c.r * k, c.g * k, c.b * k];
};

// ------------------------------------------------------------------ environment
/** Culture medium: deep blue fog, soft top light, light shafts and drifting particles. */
export const MicroWorld: React.FC<{
  frame: number;
  bg?: string;
  fog?: number;
  key?: string;
  rim?: string;
  shafts?: number;
  particles?: number;
  box?: [V3, V3];
  warm?: number;
}> = ({frame, bg = '#020a16', fog = 0.12, rim = '#ff6fb5', shafts = 0.16, particles = 260, box = [[-6, -4, -8], [6, 6, 4]], warm = 0}) => (
  <>
    <color attach="background" args={[bg]} />
    <fogExp2 attach="fog" args={[bg, fog]} />
    <ambientLight intensity={0.25} color="#5a78b8" />
    <directionalLight position={[-3, 6, 4]} intensity={1.6} color="#cfe6ff" />
    <pointLight position={[3, -1, -3]} intensity={18} distance={14} color={rim} />
    <pointLight position={[-3, 2, 3]} intensity={10 + 14 * warm} distance={12} color={warm > 0 ? '#ffc58a' : '#6fd0ff'} />
    {shafts > 0 ? (
      <>
        <LightShaft from={[-1.6, 7, -3]} length={14} radius={2.4} opacity={shafts} color="#8fd0ff" tilt={[0, 0, 0.18]} />
        <LightShaft from={[2.2, 7, -5]} length={14} radius={1.8} opacity={shafts * 0.7} color="#c79bff" tilt={[0.1, 0, -0.12]} />
      </>
    ) : null}
    <Particles frame={frame} count={particles} box={box} size={0.05} intensity={1.6} color="#9fdcff" rise={0.05} seed={3} opacity={0.8} />
    <Particles frame={frame} count={Math.round(particles * 0.35)} box={box} size={0.09} intensity={1.2} color="#ff9bd2" rise={0.03} seed={9} opacity={0.55} />
  </>
);

// ------------------------------------------------------------------ single cell
export type CellLook = {membrane: string; membraneB?: string; rim: string; nucleus: string; nucleusGlow?: number; opacity?: number; rimI?: number};
export const SKIN_CELL: CellLook = {membrane: '#e9a58f', membraneB: '#d98478', rim: '#ffd2c2', nucleus: '#7d4aa8', nucleusGlow: 0.2, opacity: 0.5, rimI: 1.1};
export const STEM_CELL: CellLook = {membrane: '#8fa6ff', membraneB: '#b28cff', rim: '#bfe8ff', nucleus: '#5f6bff', nucleusGlow: 0.9, opacity: 0.45, rimI: 1.6};
export const NEURON_CELL: CellLook = {membrane: '#6f7dff', membraneB: '#a46bff', rim: '#8fe6ff', nucleus: '#3f4fd8', nucleusGlow: 0.7, opacity: 0.5, rimI: 1.7};
export const ASTRO_CELL: CellLook = {membrane: '#ff86c2', membraneB: '#d86bff', rim: '#ffc2e6', nucleus: '#8d3fae', nucleusGlow: 0.5, opacity: 0.5, rimI: 1.4};

/** A living cell: translucent wobbling membrane, nucleus and nucleoli. `stretch` makes it spindle-shaped. */
export const Cell: React.FC<{
  frame: number;
  look: CellLook;
  position?: V3;
  rotation?: V3;
  r?: number;
  stretch?: number; // 0 round .. 1 elongated spindle (skin fibroblast)
  glow?: number; // extra glow (reprogramming)
  fade?: number;
  seed?: number;
}> = ({frame, look, position, rotation, r = 0.12, stretch = 0, glow = 0, fade = 1, seed = 1}) => {
  const mem = useOrganic({color: look.membrane, colorB: look.membraneB, rim: look.rim, rimI: look.rimI ?? 1.4, opacity: look.opacity ?? 0.5, wobble: 0.05, wobbleScale: 1.6, mixScale: 1.2, cells: 0});
  const nuc = useOrganic({color: look.nucleus, rim: look.rim, rimI: 0.8, opacity: 0.85, wobble: 0.04, glow: look.nucleusGlow ?? 0.4, mixScale: 2});
  mem.uniforms.uTime.value = T(frame) + seed * 3.1;
  mem.uniforms.uGlow.value = glow * 0.8;
  mem.uniforms.uFade.value = fade;
  nuc.uniforms.uTime.value = T(frame) + seed * 1.7;
  nuc.uniforms.uGlow.value = (look.nucleusGlow ?? 0.4) + glow * 2;
  nuc.uniforms.uFade.value = fade;
  const sx = 1 + 1.9 * stretch;
  const sy = 1 - 0.45 * stretch;
  const sz = 1 - 0.3 * stretch;
  const nr = 0.42 + 0.12 * (1 - stretch);
  return (
    <group position={position} rotation={rotation} scale={r}>
      <mesh geometry={SPHERE} material={nuc} scale={[nr * (1 + 0.5 * stretch), nr * (1 - 0.25 * stretch), nr]} renderOrder={1} />
      {[0, 1].map((k) => (
        <mesh key={k} geometry={SPHERE} material={nuc} scale={0.09} position={[(k - 0.5) * 0.18, 0.08 - k * 0.1, 0.12]} renderOrder={1} />
      ))}
      <mesh geometry={SPHERE} material={mem} scale={[sx, sy, sz]} renderOrder={2} />
    </group>
  );
};

// ------------------------------------------------------------------ many cells (instanced)
export type CellInst = {p: V3; s: number; sx?: number; sy?: number; sz?: number; rot?: V3; c?: [number, number, number]};

/** Many similar cells in one draw call (membranes + nuclei). */
export const CellSwarm: React.FC<{frame: number; cells: CellInst[]; look: CellLook; nuclei?: boolean; fade?: number; opacityK?: number}> = ({frame, cells, look, nuclei = true, fade = 1, opacityK = 1}) => {
  const n = Math.max(1, cells.length);
  const mem = useOrganic({color: look.membrane, colorB: look.membraneB, rim: look.rim, rimI: look.rimI ?? 1.4, opacity: (look.opacity ?? 0.5) * opacityK, wobble: 0.06, wobbleScale: 1.6, mixScale: 1.2});
  const nuc = useOrganic({color: look.nucleus, rim: look.rim, rimI: 0.7, opacity: 0.85, wobble: 0.04, glow: look.nucleusGlow ?? 0.4});
  mem.uniforms.uTime.value = T(frame);
  nuc.uniforms.uTime.value = T(frame);
  mem.uniforms.uFade.value = fade;
  nuc.uniforms.uFade.value = fade;
  const memMesh = useMemo(() => new THREE.InstancedMesh(SPHERE, mem, n), [mem, n]);
  const nucMesh = useMemo(() => new THREE.InstancedMesh(SPHERE, nuc, n), [nuc, n]);
  useLayoutEffect(() => {
    const m = new THREE.Matrix4();
    const q = new THREE.Quaternion();
    const e = new THREE.Euler();
    const c = new THREE.Color();
    cells.forEach((cl, i) => {
      e.set(...(cl.rot ?? [0, 0, 0]));
      q.setFromEuler(e);
      const s = cl.s;
      m.compose(new THREE.Vector3(...cl.p), q, new THREE.Vector3(s * (cl.sx ?? 1), s * (cl.sy ?? 1), s * (cl.sz ?? 1)));
      memMesh.setMatrixAt(i, m);
      m.compose(new THREE.Vector3(...cl.p), q, new THREE.Vector3(s * 0.48 * (1 + 0.4 * ((cl.sx ?? 1) - 1)), s * 0.44, s * 0.46));
      nucMesh.setMatrixAt(i, m);
      c.setRGB(...(cl.c ?? [1, 1, 1]));
      memMesh.setColorAt(i, c);
    });
    memMesh.count = nucMesh.count = cells.length;
    memMesh.instanceMatrix.needsUpdate = nucMesh.instanceMatrix.needsUpdate = true;
    if (memMesh.instanceColor) memMesh.instanceColor.needsUpdate = true;
  });
  return (
    <group>
      {nuclei ? <primitive object={nucMesh} frustumCulled={false} renderOrder={1} /> : null}
      <primitive object={memMesh} frustumCulled={false} renderOrder={2} />
    </group>
  );
};

// ------------------------------------------------------------------ neurons
export const neuronTree = (seed: number, kind: 'neuron' | 'astro' | 'tiny' = 'neuron', scale = 1): Tree =>
  treeCached(`${kind}_${seed}_${scale}`, kind === 'astro'
    ? {seed, primaries: 9, steps: 3, seg: 0.06 * scale, curl: 0.55, branchP: 0.45, maxOrder: 2, radius: 0.016 * scale, taper: 0.75}
    : kind === 'tiny'
      ? {seed, primaries: 3, steps: 4, seg: 0.07 * scale, curl: 0.5, branchP: 0.35, maxOrder: 2, radius: 0.006 * scale, taper: 0.6, radial: 4}
      : {seed, primaries: 4, steps: 6, seg: 0.055 * scale, curl: 0.5, branchP: 0.32, maxOrder: 2, radius: 0.013 * scale, taper: 0.7, axon: {dir: [1, -0.2, 0.3], steps: 11, seg: 0.075 * scale}});

/** A brain cell: soma (Cell) plus branches that grow out (grow 0..1). */
export const Neuron: React.FC<{frame: number; seed: number; kind?: 'neuron' | 'astro'; position?: V3; rotation?: V3; r?: number; grow: number; look?: CellLook; pulse?: number; fade?: number}> = ({
  frame,
  seed,
  kind = 'neuron',
  position,
  rotation,
  r = 0.1,
  grow,
  look,
  pulse = 0,
  fade = 1,
}) => {
  const L = look ?? (kind === 'astro' ? ASTRO_CELL : NEURON_CELL);
  const t = neuronTree(seed, kind, r / 0.1);
  const m = useNeurite({color: L.membraneB ?? L.membrane, colorI: 0.9, tip: L.rim, tipI: 1.8, opacity: 0.92});
  m.uniforms.uGrow.value = grow;
  m.uniforms.uTime.value = T(frame) + seed;
  m.uniforms.uPulse.value = pulse;
  m.uniforms.uOpacity.value = 0.92 * fade;
  m.transparent = true;
  return (
    <group position={position} rotation={rotation}>
      {grow > 0.001 ? <mesh geometry={t.geo} material={m} /> : null}
      <Cell frame={frame} look={L} r={r} seed={seed} fade={fade} />
    </group>
  );
};

// ------------------------------------------------------------------ organoid
export type Palette = {a: string; b: string; c: string; rim: string; neur: string; tip: string; soma: string};
export const PINK: Palette = {a: '#ff6fae', b: '#a35cff', c: '#4f78ff', rim: '#ffb8e4', neur: '#7fe2ff', tip: '#d6f6ff', soma: '#ff9be0'};
export const LILAC: Palette = {a: '#b07bff', b: '#ff7fc8', c: '#6f9bff', rim: '#e6d2ff', neur: '#ffd889', tip: '#fff3d6', soma: '#ffc98a'};
export const BLUE: Palette = {a: '#6f8dff', b: '#9b6cff', c: '#4fc4ff', rim: '#a8e8ff', neur: '#ff9fe0', tip: '#ffe0f6', soma: '#8fe6ff'};

type OrgInside = {tree: Tree; somas: V3[]; links: ReturnType<typeof network>};
const organoidInside = (seed: number): OrgInside => {
  const somas = ballPoints(52, seed * 11 + 5, 0.15).map((p) => [p[0] * 0.8, p[1] * 0.72, p[2] * 0.8] as V3);
  // all the little neurons merged into one geometry
  const r = rng(seed * 31);
  const trees = somas.map((p, i) =>
    treeCached(`orgn_${seed}_${i}`, {seed: seed * 100 + i, origin: p, primaries: 3, steps: 3 + Math.floor(r() * 3), seg: 0.06, curl: 0.6, branchP: 0.35, maxOrder: 2, radius: 0.006, taper: 0.6, radial: 4}),
  );
  const merged = mergeTrees(`org_${seed}`, trees);
  const links = network(`orglinks_${seed}`, somas, 3, 0.75, seed, 0.3, 8);
  return {tree: merged, somas, links};
};

/**
 * A brain organoid: irregular translucent tissue (pink / purple / blue) with a cell
 * texture, neurons with branching extensions inside, delicate glowing connections and
 * activity flashes. Radius ~1 at scale 1.
 */
export const Organoid: React.FC<{
  frame: number;
  seed: number;
  pal?: Palette;
  position?: V3;
  rotation?: V3;
  scale?: number;
  grow?: number; // neurite growth inside
  activity?: number; // 0..1 flashing somas + pulses
  rhythm?: 'calm' | 'sync' | 'sparse' | 'cluster';
  shell?: number; // shell opacity multiplier (0 = cells only)
  fade?: number;
  links?: number; // brightness of the faint connection web
}> = ({frame, seed, pal = PINK, position, rotation, scale = 1, grow = 1, activity = 0.4, rhythm = 'calm', shell = 1, fade = 1, links = 1}) => {
  const geo = organoidGeo(seed);
  const inside = useMemo(() => organoidInside(seed), [seed]);
  const front = useOrganic({color: pal.a, colorB: pal.b, colorC: pal.c, rim: pal.rim, rimI: 1.1, rimPow: 2.6, opacity: 0.2, wobble: 0.012, wobbleScale: 2.4, cells: 1, cellScale: 7.5, mixScale: 1.4});
  const back = useOrganic({color: pal.b, colorB: pal.c, rim: pal.rim, rimI: 0.4, opacity: 0.4, wobble: 0.012, wobbleScale: 2.4, side: THREE.BackSide, mixScale: 1.3});
  const nm = useNeurite({color: pal.neur, colorI: 0.85, tip: pal.tip, tipI: 1.0, opacity: 1, pulseFreq: 2, pulseSpeed: 0.9});
  const t = T(frame);
  for (const m of [front, back]) {
    m.uniforms.uTime.value = t + seed;
    m.uniforms.uFade.value = fade * shell;
  }
  nm.uniforms.uGrow.value = grow;
  nm.uniforms.uTime.value = t + seed * 0.37;
  nm.uniforms.uPulse.value = activity;
  nm.uniforms.uColor.value.set(pal.neur).multiplyScalar(0.85);
  nm.uniforms.uOpacity.value = fade;
  nm.transparent = fade < 1;
  const lineMat = useMemo(
    () => new THREE.LineBasicMaterial({color: new THREE.Color(pal.neur).multiplyScalar(0.5), transparent: true, opacity: 0.35, blending: THREE.AdditiveBlending, depthWrite: false}),
    [pal.neur],
  );
  lineMat.opacity = 0.35 * links * fade * Math.min(1, grow * 1.4);
  // soma activity: calcium-imaging style flashes
  const flash = (i: number) => {
    const h = hash(i * 3.7 + seed);
    if (rhythm === 'sync') {
      const ph = (t * 0.9 + h * 0.08) % 1; // whole network fires together
      return Math.exp(-ph * 9);
    }
    if (rhythm === 'sparse') {
      const ph = (t * (0.25 + h * 0.3) + h * 7) % 1;
      return h > 0.55 ? Math.exp(-ph * 14) : 0;
    }
    if (rhythm === 'cluster') {
      const grp = Math.floor(h * 3);
      const ph = (t * (0.7 + grp * 0.35) + grp * 0.31) % 1;
      return Math.exp(-ph * 10) * (grp === 1 ? 1 : 0.65);
    }
    const ph = (t * (0.45 + h * 0.5) + h * 5) % 1;
    return Math.exp(-ph * 10);
  };
  const somaPts: GP[] = inside.somas.map((p, i) => {
    const k = 0.6 + 3.2 * activity * flash(i);
    return {p, c: rgb(i % 3 === 0 ? pal.neur : pal.soma, k * fade), s: 0.9 + 0.5 * activity * flash(i)};
  });
  // pulses travelling along a few branches
  const pulses: GP[] = [];
  if (activity > 0.02) {
    inside.tree.curves.forEach((c, i) => {
      if (i % 3 !== 0) return;
      const u = (t * (0.35 + hash(i) * 0.4) + hash(i + 9)) % 1;
      const g = c.g0 + (c.g1 - c.g0) * u;
      if (g > grow) return;
      const q = c.curve.getPointAt(u);
      pulses.push({p: [q.x, q.y, q.z], c: rgb(pal.tip, 2.6 * activity * fade), s: 0.45});
    });
  }
  return (
    <group position={position} rotation={rotation} scale={scale}>
      <mesh geometry={geo} material={back} renderOrder={0} />
      <mesh geometry={inside.tree.geo} material={nm} renderOrder={1} />
      <lineSegments geometry={inside.links.lines} material={lineMat} renderOrder={1} />
      <GlowPoints pts={somaPts} size={0.26} />
      {pulses.length ? <GlowPoints pts={pulses} size={0.12} /> : null}
      <mesh geometry={geo} material={front} renderOrder={3} />
    </group>
  );
};

// ------------------------------------------------------------------ pulses along curves
export const CurvePulses: React.FC<{frame: number; curves: THREE.Curve<THREE.Vector3>[]; color: string; k?: number; speed?: number; size?: number; every?: number; upto?: number}> = ({
  frame,
  curves,
  color,
  k = 2.5,
  speed = 0.6,
  size = 0.12,
  every = 1,
  upto = 1,
}) => {
  const t = T(frame);
  const pts: GP[] = [];
  curves.forEach((c, i) => {
    if (i % every !== 0) return;
    for (let j = 0; j < 2; j++) {
      const u = (t * speed * (0.8 + hash(i) * 0.4) + hash(i * 3 + j) + j * 0.5) % 1;
      if (u > upto) continue;
      const q = c.getPointAt(u);
      pts.push({p: [q.x, q.y, q.z], c: rgb(color, k), s: 1});
    }
  });
  return pts.length ? <GlowPoints pts={pts} size={size} /> : null;
};
