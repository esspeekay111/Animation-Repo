// SCENE 4 (s06, s07, s08) — "But scientists didn't stop there. They began connecting
// different brain organoids, allowing them to form neural circuits. These remarkable
// structures are called assembloids."
// 6A  the scientist places a dish on the microscope stage and leans in to look.
// 7A  ("They began connecting different brain organoids") two separate organoids (pink, blue)
//     in the dish, gently brought closer. Slow rotating macro shot.
// 7B  ("allowing them to form neural circuits") neural extensions grow from each toward the other.
// 8A  ("assembloids") the two are joined into one larger tissue; electrical signals travel across.
import React, {useMemo} from 'react';
import {BLUE, CurvePulses, MicroWorld, Organoid, PINK, useNeurite} from '../components/Bio';
import {Dish, NeuroLab, SCOPE, SCOPE_SPOT} from '../components/Lab';
import {CURIOUS, FOCUS} from '../components/Stickman';
import {mergeTrees, tree} from '../lib/bio';
import {Cam, kf, kfv, ramp, toward} from '../lib/anim';
import {organic} from '../lib/shaders';
import {rng} from '../lib/noise';
import {SPHERE} from '../lib/geo';
import {addPose, V3} from '../lib/rig';
import {CUT, SCENES, W} from '../timeline';
import {alive, at, leanIn, mixFace, POSE, sface} from './cast';
import {Lens, Scientist} from './common';

const lin = (x: number) => x;
export const GAP_D = 2.3; // centre distance once the organoids are side by side

/** Branching neurites growing from one organoid toward the other (pair frame: A at -x, B at +x). */
const bridgeTrees = (fromLeft: boolean) => {
  const r = rng(fromLeft ? 5 : 9);
  const s = fromLeft ? 1 : -1;
  const h = GAP_D / 2;
  const trees = Array.from({length: 9}, (_, i) => {
    const o: V3 = [-s * h + s * 0.62, (r() - 0.5) * 0.75, (r() - 0.5) * 0.75];
    return tree({seed: (fromLeft ? 700 : 800) + i, origin: o, dirs: [[s, (r() - 0.5) * 0.5, (r() - 0.5) * 0.5]], steps: 10, seg: 0.105, curl: 0.4, bias: [s * 0.35, -o[1] * 0.25, -o[2] * 0.25], branchP: 0.35, maxOrder: 2, radius: 0.0085, taper: 0.7, radial: 4});
  });
  return mergeTrees(fromLeft ? 'bridgeL' : 'bridgeR', trees);
};

export const Bridges: React.FC<{frame: number; grow: number; pulse: number}> = ({frame, grow, pulse}) => {
  const L = bridgeTrees(true);
  const R = bridgeTrees(false);
  const curves = useMemo(() => [...L.curves, ...R.curves].filter((_, i) => i % 2 === 0).map((c) => c.curve), [L, R]);
  const ml = useNeurite({color: '#7fe6ff', colorI: 0.75, tip: '#e6fbff', tipI: 2.2, additive: true, pulseFreq: 2, pulseSpeed: 0.9});
  const mr = useNeurite({color: '#ff9fe6', colorI: 0.75, tip: '#ffe6f8', tipI: 2.2, additive: true, pulseFreq: 2, pulseSpeed: 0.9});
  for (const m of [ml, mr]) {
    m.uniforms.uGrow.value = grow;
    m.uniforms.uTime.value = frame / 30;
    m.uniforms.uPulse.value = pulse;
  }
  return (
    <group>
      {grow > 0.001 ? <mesh geometry={L.geo} material={ml} /> : null}
      {grow > 0.001 ? <mesh geometry={R.geo} material={mr} /> : null}
      {pulse > 0.05 ? <CurvePulses frame={frame} curves={curves} color="#eafcff" k={3 * pulse} size={0.1} speed={0.7} /> : null}
    </group>
  );
};

/** A translucent tissue bridge that fills in as the two organoids join into one. */
export const Fusion: React.FC<{frame: number; k: number}> = ({frame, k}) => {
  const m = useMemo(() => organic({color: '#c46cff', colorB: '#6f8dff', colorC: '#ff6fae', rim: '#d8c2ff', rimI: 0.6, rimPow: 3, opacity: 0.12, wobble: 0.03, cells: 0.6, cellScale: 8}), []);
  m.uniforms.uTime.value = frame / 30;
  m.uniforms.uFade.value = k;
  return k > 0.01 ? <mesh geometry={SPHERE} material={m} scale={[0.95, 0.5 * k + 0.1, 0.5 * k + 0.1]} renderOrder={4} /> : null;
};

/** The pair of organoids at centre distance d; `join` brings in the bridges and fusion. */
/** The pair is shown on a steep diagonal so both organoids fit the vertical frame. */
export const PAIR_ROLL = 1.15;
export const Pair: React.FC<{frame: number; d: number; grow: number; pulse: number; fuse: number; activity: number; rot?: number}> = ({frame, d, grow, pulse, fuse, activity, rot = 0}) => (
  <group rotation={[0, 0, PAIR_ROLL]}>
  <group rotation={[0.12, rot, 0]}>
    <Organoid frame={frame} seed={3} pal={PINK} position={[-d / 2, 0, 0]} scale={0.88} activity={activity} rotation={[0.2, 0.4, 0]} />
    <Organoid frame={frame} seed={8} pal={BLUE} position={[d / 2, 0.05, 0]} scale={0.82} activity={activity} rotation={[-0.1, 2.0, 0.2]} rhythm="calm" />
    <Bridges frame={frame} grow={grow} pulse={pulse} />
    <Fusion frame={frame} k={fuse} />
  </group>
  </group>
);

export const Scene4: React.FC<{frame: number}> = ({frame: f}) => {
  const c = CUT();
  const end = SCENES.s4.to;

  // ---------------------------------------------------------------- 6A scientist at the microscope
  if (f < c.pair) {
    const k = (f - c.scope) / (c.pair - c.scope);
    const place = ramp(f, c.scope, c.scope + 22);
    const lean = ramp(f, c.scope + 20, c.scope + 40);
    let p = alive(at(SCOPE_SPOT, Math.PI), f, 2, 0.5);
    p = toward(p, POSE.place, 1 - lean);
    p = toward(p, POSE.scope, lean);
    p = addPose(p, leanIn(0.25 + 0.75 * lean));
    const face = sface(f, {...mixFace(CURIOUS, FOCUS, lean), lookY: -0.7}, 2);
    const dishPos: V3 = [SCOPE[0] + 0.02 * (1 - place), SCOPE[1] + 0.185 + 0.08 * (1 - place), SCOPE[2] + 0.02 + 0.22 * (1 - place)];
    const cam: Cam = {pos: kfv(k, [[0, [SCOPE[0] + 0.75, 1.5, SCOPE[2] - 0.95]], [1, [SCOPE[0] + 0.55, 1.45, SCOPE[2] - 0.75]]], lin), tgt: [SCOPE[0] - 0.02, 1.1, SCOPE[2] + 0.42], fov: 42, aperture: 1.2};
    return (
      <>
        <NeuroLab frame={f} />
        <Dish position={dishPos} r={0.045} glow={0.3} />
        <Scientist pose={p} face={face} />
        <Lens cam={cam} fill={2.5} />
      </>
    );
  }

  // ---------------------------------------------------------------- 7A / 7B / 8A the pair
  const rot = (f - c.pair) * 0.004;
  let d = GAP_D;
  let grow = 0;
  let pulse = 0;
  let fuse = 0;
  let activity = 0.35;
  let cam: Cam;
  if (f < c.bridge) {
    const k = (f - c.pair) / (c.bridge - c.pair);
    d = kf(k, [[0, 3.9], [0.15, 3.9], [1, GAP_D]]);
    const yaw = kf(k, [[0, -0.35], [1, -0.1]], lin);
    cam = {pos: [Math.sin(yaw) * 6.4, 0.6, Math.cos(yaw) * 6.4], tgt: [0, 0, 0], fov: 50, focus: 6.4, aperture: 0.6};
  } else if (f < c.assembloid) {
    const k = (f - c.bridge) / (c.assembloid - c.bridge);
    grow = ramp(f, c.bridge - 2, c.assembloid + 18);
    const yaw = kf(k, [[0, 0.25], [1, 0.45]], lin);
    cam = {pos: [Math.sin(yaw) * 3.0, 0.3, Math.cos(yaw) * 3.0], tgt: [0, 0.02, 0], fov: 48, focus: 3.0, aperture: 1.1};
  } else {
    const k = (f - c.assembloid) / (end - c.assembloid);
    grow = ramp(f, c.bridge - 2, c.assembloid + 18);
    fuse = ramp(f, c.assembloid, W(8, 'assembloids') + 10);
    pulse = ramp(f, W(8, 'called') - 8, W(8, 'assembloids'));
    activity = 0.35 + 0.45 * pulse;
    const yaw = kf(k, [[0, -0.55], [1, -0.15]], lin);
    cam = {pos: [Math.sin(yaw) * 5.4, kf(k, [[0, 1.0], [1, 0.6]]), Math.cos(yaw) * 5.4], tgt: [0, 0, 0], fov: 48, focus: 5.4, aperture: 0.7};
  }
  return (
    <>
      <MicroWorld frame={f} bg="#030918" fog={0.05} shafts={0.18} particles={300} />
      <Pair frame={f} d={d} grow={grow} pulse={pulse} fuse={fuse} activity={activity} rot={rot} />
      <Lens cam={cam} fx={{focusRange: 2.0, bloom: 1.3}} />
    </>
  );
};
