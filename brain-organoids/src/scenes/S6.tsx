// SCENE 6 (s10, s11) — "This research could open new possibilities for understanding brain
// disorders and developing better treatments. We may finally be able to study parts of the
// human brain that were once almost impossible to investigate."
// 10A the scientist holds up a dish and looks at the organoid; the camera moves closer.
// 10B ("new possibilities") macro: glowing connections spread outward from the organoid.
// 10C ("understanding brain disorders") a human brain with its pathways lighting up.
// 10D ("and developing better treatments") montage: researchers at work.
// 11A ("We may finally be able to study...") the scientist at the hologram: curiosity, hope.
// 11B ("that were once almost impossible...") pull back to reveal the lab at sunrise; title.
import React, {useMemo} from 'react';
import {MicroWorld, Organoid, PINK, useNeurite} from '../components/Bio';
import {HoloBrain} from '../components/Brain';
import {Dish, HOLO_Y, HOOD, HOOD_SPOT, NeuroLab, PED, Pipette, SCOPE, SCOPE_SPOT, WALL, WALL_SPOT} from '../components/Lab';
import {COLLEAGUE_A, COLLEAGUE_B, COLLEAGUE_C, CURIOUS, FOCUS, HOPE, REALIZE} from '../components/Stickman';
import {mergeTrees, tree} from '../lib/bio';
import {Cam, kf, kfv, orbit, ramp, toward} from '../lib/anim';
import {randDir, rng} from '../lib/noise';
import {addPose, V3} from '../lib/rig';
import {CUT, DURATION} from '../timeline';
import {alive, at, G, headingTo, leanIn, lookUp, mixFace, POSE, sface} from './cast';
import {headOf, Lens, Scientist} from './common';
import {BRAIN_YAW, SCI1} from './S1';
import {AnalysisWall} from './S5';

const lin = (x: number) => x;
const BRAIN: V3 = [PED[0], HOLO_Y, PED[2]];

/** Neurites reaching outward from the organoid into the surrounding space. */
const Outreach: React.FC<{frame: number; grow: number}> = ({frame, grow}) => {
  const geo = useMemo(() => {
    const r = rng(404);
    const trees = Array.from({length: 22}, (_, i) => {
      const d = randDir(r);
      return tree({seed: 500 + i, origin: [d[0] * 0.8, d[1] * 0.72, d[2] * 0.8], dirs: [d], steps: 12, seg: 0.16, curl: 0.35, branchP: 0.4, maxOrder: 2, radius: 0.012, taper: 0.7, radial: 4});
    });
    return mergeTrees('outreach', trees).geo;
  }, []);
  const m = useNeurite({color: '#6fe0ff', colorI: 1.1, tip: '#eafcff', tipI: 2.6, additive: true, pulseFreq: 2.5, pulseSpeed: 1.1});
  m.uniforms.uGrow.value = grow;
  m.uniforms.uTime.value = frame / 30;
  m.uniforms.uPulse.value = 1;
  return <mesh geometry={geo} material={m} />;
};

export const Scene6: React.FC<{frame: number}> = ({frame: f}) => {
  const c = CUT();

  // ---------------------------------------------------------------- 10A holding up the dish
  if (f < c.spread) {
    const k = (f - c.observe) / (c.spread - c.observe);
    const spot: V3 = [SCOPE_SPOT[0] + 0.75, 0, SCOPE_SPOT[2] + 0.1];
    let p = alive(at(spot, Math.PI * 0.92), f, 2, 0.5);
    p = toward(p, POSE.holdUp, ramp(f, c.observe - 10, c.observe + 8));
    p = addPose(p, {neck: [-0.05, 0.18, 0], head: [-0.05, 0.15, 0]});
    const face = sface(f, {...CURIOUS, lookY: 0.3, lookX: 0.35}, 2);
    const head = headOf(spot);
    // the dish is held in the right hand at eye level; aim the camera at it
    const dishAt: V3 = [head[0] + 0.36, head[1] - 0.02, head[2] - 0.36];
    const cam: Cam = {
      pos: kfv(k, [[0, [head[0] + 0.85, head[1] + 0.05, head[2] - 1.35]], [1, [dishAt[0] + 0.12, dishAt[1] + 0.02, dishAt[2] - 0.38]]]),
      tgt: kfv(k, [[0, [head[0] + 0.1, head[1], head[2] - 0.22]], [1, dishAt]]),
      fov: 42,
      focus: kf(k, [[0, 1.3], [1, 0.45]]),
      aperture: 1.6,
    };
    return (
      <>
        <NeuroLab frame={f} />
        <Scientist pose={p} face={face} holdR={<group position={[0, -0.03, 0.03]} rotation={[0.9, 0, 0]}><Dish r={0.05} glow={0.9} /></group>} />
        <Lens cam={cam} fill={2.5} />
      </>
    );
  }

  // ---------------------------------------------------------------- 10B connections spread outward
  if (f < c.brain) {
    const k = (f - c.spread) / (c.brain - c.spread);
    const cam: Cam = {pos: kfv(k, [[0, [0.4, 0.3, 5.6]], [1, [0.25, 0.2, 4.2]]], lin), tgt: [0, 0, 0], fov: kf(k, [[0, 48], [1, 54]]), focus: kf(k, [[0, 5.4], [1, 4.0]]), aperture: 0.8};
    return (
      <>
        <MicroWorld frame={f} bg="#030918" fog={0.05} shafts={0.16} />
        <group rotation={[0.1, 0.4 + f * 0.006, 0]}>
          <Organoid frame={f} seed={3} pal={PINK} activity={0.9} />
          <Outreach frame={f} grow={ramp(f, c.spread - 2, c.brain + 2)} />
        </group>
        <Lens cam={cam} fx={{focusRange: 1.8, bloom: 1.4}} />
      </>
    );
  }

  // ---------------------------------------------------------------- 10C the human brain, pathways lit
  if (f < c.montage) {
    const k = (f - c.brain) / (c.montage - c.brain);
    const cam: Cam = {pos: kfv(k, [[0, [0.3, 1.1, 5.4]], [1, [0.6, 1.2, 4.9]]], lin), tgt: [0, 0.0, 0], fov: 44, focus: 5.1, aperture: 0.5};
    return (
      <>
        <MicroWorld frame={f} bg="#020611" fog={0.03} shafts={0} particles={200} />
        <HoloBrain frame={f} rotation={[0.22, 1.3 + k * 0.2, 0]} scale={0.88} paths={ramp(f, c.brain - 4, c.montage - 6)} net={0.5} color="#46c8ff" />
        <Lens cam={cam} fx={{focusRange: 3, bloom: 1.3}} />
      </>
    );
  }

  // ---------------------------------------------------------------- 10D montage: researchers at work
  if (f < c.hope) {
    const L = (c.hope - c.montage) / 3;
    const i = Math.min(2, Math.floor((f - c.montage) / L));
    const k = (f - c.montage - i * L) / L;
    if (i === 0) {
      let p = alive(at(SCOPE_SPOT, Math.PI), f, 5, 0.4);
      p = toward(p, POSE.scope, 1);
      p = addPose(p, leanIn(1));
      const face = sface(f, {...FOCUS, lookY: -0.8}, 5);
      const cam: Cam = {pos: kfv(k, [[0, [SCOPE[0] + 1.2, 1.25, SCOPE[2] + 1.2]], [1, [SCOPE[0] + 1.0, 1.2, SCOPE[2] + 0.95]]], lin), tgt: [SCOPE[0], 1.0, SCOPE[2] + 0.3], fov: 40, aperture: 1.3};
      return (
        <>
          <NeuroLab frame={f} />
          <Scientist pose={p} face={face} outfit={COLLEAGUE_A} />
          <Lens cam={cam} />
        </>
      );
    }
    if (i === 1) {
      const pa: V3 = [WALL_SPOT[0] - 0.35, 0, WALL_SPOT[2]];
      const pb: V3 = [WALL_SPOT[0] + 0.45, 0, WALL_SPOT[2] + 0.2];
      let a = alive(at(pa, Math.PI), f, 6, 0.6);
      a = toward(a, G.pointR, 0.9);
      let b = alive(at(pb, Math.PI + 0.35), f, 7, 0.6);
      b = toward(b, G.chin, 1);
      const cam: Cam = {pos: kfv(k, [[0, [WALL_SPOT[0] - 0.1, 1.45, WALL_SPOT[2] + 2.6]], [1, [WALL_SPOT[0] + 0.0, 1.45, WALL_SPOT[2] + 2.3]]], lin), tgt: [WALL_SPOT[0] + 0.3, 1.6, WALL[2]], fov: 52, aperture: 0.6};
      return (
        <>
          <NeuroLab frame={f} />
          <AnalysisWall frame={f} />
          <Scientist pose={a} face={sface(f, {...FOCUS, lookY: 0.4}, 6)} outfit={COLLEAGUE_B} />
          <Scientist pose={b} face={sface(f, {...CURIOUS, lookY: 0.4}, 7)} outfit={COLLEAGUE_C} />
          <Lens cam={cam} />
        </>
      );
    }
    let p = alive(at(HOOD_SPOT, Math.PI), f, 8, 0.4);
    p = toward(p, POSE.bench, 1);
    p = addPose(p, {...leanIn(0.4), elR: -0.08 * Math.sin(f * 0.3)});
    const cam: Cam = {pos: kfv(k, [[0, [HOOD[0] - 1.1, 1.3, HOOD[2] + 1.5]], [1, [HOOD[0] - 0.85, 1.3, HOOD[2] + 1.3]]], lin), tgt: [HOOD[0] + 0.05, 1.0, HOOD[2] + 0.1], fov: 42, aperture: 1.2};
    return (
      <>
        <NeuroLab frame={f} />
        <Scientist pose={p} face={sface(f, {...FOCUS, lookY: -0.6}, 8)} outfit={COLLEAGUE_C} holdR={<group rotation={[0.5, 0, 0]}><Pipette /></group>} />
        <Lens cam={cam} />
      </>
    );
  }

  // ---------------------------------------------------------------- 11A / 11B hope, sunrise, reveal
  const heading = headingTo(SCI1, PED);
  const smile = ramp(f, c.hope + 10, c.hope + 50);
  let p = alive(at(SCI1, heading), f, 2);
  p = addPose(p, lookUp(0.8));
  const face = sface(f, {...mixFace(REALIZE, HOPE, smile), lookY: 0.8, lookX: 0.1}, 2);
  const dawn = kf(f, [[c.hope, 0.12], [c.reveal, 0.4], [c.reveal + 120, 1]]);
  const head = headOf(SCI1);
  const hopeCam = (k: number) => orbit([head[0] - 0.05, head[1] + 0.1, head[2] - 0.05], heading + 0.7 - 0.15 * k, -0.18, kf(k, [[0, 1.0], [1, 0.85]]), 44, {aperture: 1.6});
  let cam: Cam;
  if (f < c.reveal) {
    cam = hopeCam((f - c.hope) / (c.reveal - c.hope));
  } else {
    // one continuous pull-back from the face to the whole lab
    const k = (f - c.reveal) / (DURATION - c.reveal);
    const a = hopeCam(1);
    const e = (x: number) => 1 - Math.pow(1 - x, 2.2);
    cam = {
      pos: kfv(k, [[0, a.pos], [0.3, [1.4, 1.6, 2.6]], [1, [0.35, 2.95, 6.05]]], e),
      tgt: kfv(k, [[0, a.tgt], [0.3, [0.4, 1.7, -0.6]], [1, [0, 1.8, -3.8]]], e),
      fov: kf(k, [[0, 44], [1, 64]], e),
      focus: kf(k, [[0, a.focus ?? 0.85], [0.3, 2.4], [1, 7.2]], e),
      aperture: kf(k, [[0, 1.6], [1, 0.25]], e),
    };
  }
  return (
    <>
      <NeuroLab frame={f} dawn={dawn} />
      <HoloBrain frame={f} position={BRAIN} rotation={[0.08, BRAIN_YAW + f * 0.003, 0]} scale={1.1} paths={1} pathColor="#ffcf86" />
      <Scientist pose={p} face={face} />
      <Lens cam={cam} fx={{exposure: 1 + 0.15 * dawn}} fill={f < c.reveal ? 3 : 0} />
    </>
  );
};
