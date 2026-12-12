// SCENE 5 (s09) — "Now researchers can investigate how human brain circuits develop, what goes
// wrong in certain brain disorders, and why conditions such as autism, epilepsy and
// schizophrenia affect the brain."
// 9A  the scientist examines the connected tissue at the microscope.
// 9B  ("how human brain circuits develop") activity visualisation: signals flow through the
//     assembloid, new connections light up.
// 9C  ("what goes wrong in certain brain disorders") at the analysis wall: a typical circuit
//     and an altered one side by side (wiring and activity differ; same calm palette).
// 9D  ("and why conditions such as ...") three tissue models, each with its own activity pattern.
// 9E  ("affect the brain") the scientist thinks it over.
import React from 'react';
import {BLUE, LILAC, MicroWorld, Organoid, PINK} from '../components/Bio';
import {HoloPanel} from '../components/Holo';
import {NeuroLab, SCOPE, SCOPE_SPOT, WALL, WALL_H, WALL_SPOT, WALL_W} from '../components/Lab';
import {CURIOUS, FOCUS} from '../components/Stickman';
import {Cam, kf, kfv, ramp, toward} from '../lib/anim';
import {compareWall} from '../lib/labArt';
import {addPose} from '../lib/rig';
import {CUT, SCENES} from '../timeline';
import {alive, at, G, leanIn, mixFace, POSE, sface} from './cast';
import {headOf, Lens, Scientist} from './common';
import {Pair} from './S4';

const lin = (x: number) => x;

export const AnalysisWall: React.FC<{frame: number; reveal?: number}> = ({frame, reveal = 1}) => (
  <HoloPanel w={WALL_W} h={WALL_H} res={380} position={WALL} draw={(g, Wd, Hd) => compareWall(g, Wd, Hd, frame / 30, reveal)} drawKey={`${frame}_${reveal.toFixed(2)}`} intensity={1.5} />
);

export const Scene5: React.FC<{frame: number}> = ({frame: f}) => {
  const c = CUT();
  const end = SCENES.s5.to;

  // ---------------------------------------------------------------- 9A at the eyepieces
  if (f < c.activity) {
    const k = (f - c.eyepiece) / (c.activity - c.eyepiece);
    const up = ramp(f, c.activity - 22, c.activity - 4);
    let p = alive(at(SCOPE_SPOT, Math.PI), f, 2, 0.4);
    p = toward(p, POSE.scope, 1);
    p = addPose(p, leanIn(1 - 0.45 * up));
    const face = sface(f, {...mixFace(FOCUS, CURIOUS, up), lookY: -0.8 + 0.9 * up, blink: up < 0.2 ? 0.55 : 0}, 2);
    const head = headOf(SCOPE_SPOT);
    const cam: Cam = {pos: kfv(k, [[0, [SCOPE[0] + 0.42, 1.42, SCOPE[2] - 0.62]], [1, [SCOPE[0] + 0.32, 1.38, SCOPE[2] - 0.5]]], lin), tgt: [head[0] - 0.02, head[1] - 0.1, SCOPE_SPOT[2] - 0.18], fov: 40, aperture: 1.6};
    return (
      <>
        <NeuroLab frame={f} />
        <Scientist pose={p} face={face} />
        <Lens cam={cam} fill={2.5} />
      </>
    );
  }

  // ---------------------------------------------------------------- 9B activity in the assembloid
  if (f < c.compare) {
    const k = (f - c.activity) / (c.compare - c.activity);
    const yaw = kf(k, [[0, 0.75], [1, 0.45]], lin);
    const dist = kf(k, [[0, 5.4], [1, 4.6]]);
    const cam: Cam = {pos: [Math.sin(yaw) * dist, kf(k, [[0, -0.4], [1, -0.2]]), Math.cos(yaw) * dist], tgt: [0, 0, 0], fov: 48, focus: dist, aperture: 0.8};
    return (
      <>
        <MicroWorld frame={f} bg="#020716" fog={0.05} shafts={0.1} particles={260} />
        <Pair frame={f} d={2.3} grow={1} pulse={1} fuse={1} activity={0.95} rot={0.3 + (f - c.activity) * 0.004} />
        <Lens cam={cam} fx={{focusRange: 2.2, bloom: 1.45, threshold: 0.7}} />
      </>
    );
  }

  // ---------------------------------------------------------------- 9C the analysis wall
  if (f < c.models) {
    const k = (f - c.compare) / (c.models - c.compare);
    const reach = ramp(f, c.compare + 18, c.compare + 34);
    let p = alive(at(WALL_SPOT, Math.PI), f, 2, 0.6);
    p = toward(p, G.touchR, 0.85 * reach);
    p = addPose(p, {neck: [-0.12, 0.1, 0], head: [-0.1, 0.12 * reach, 0]});
    const face = sface(f, {...FOCUS, lookY: 0.4}, 2);
    const cam: Cam = {pos: kfv(k, [[0, [WALL_SPOT[0] + 0.55, 1.45, WALL_SPOT[2] + 1.95]], [1, [WALL_SPOT[0] + 0.5, 1.48, WALL_SPOT[2] + 1.6]]], lin), tgt: [WALL[0] - 0.22, WALL[1] - 0.25, WALL[2]], fov: 56, aperture: 0.7};
    return (
      <>
        <NeuroLab frame={f} />
        <AnalysisWall frame={f} reveal={ramp(f, c.compare - 4, c.compare + 20)} />
        <Scientist pose={p} face={face} />
        <Lens cam={cam} fill={2} />
      </>
    );
  }

  // ---------------------------------------------------------------- 9D three tissue models
  if (f < c.think) {
    const k = (f - c.models) / (c.think - c.models);
    const cam: Cam = {pos: [kf(k, [[0, -0.8], [1, 0.8]], lin), kf(k, [[0, 0.4], [1, -0.3]], lin), 7.2], tgt: [0, 0, 0], fov: 44, focus: 7.2, aperture: 0.5};
    return (
      <>
        <MicroWorld frame={f} bg="#020716" fog={0.04} shafts={0.12} particles={260} box={[[-5, -5, -6], [5, 5, 4]]} />
        <Organoid frame={f} seed={3} pal={PINK} position={[-0.15, 1.95, 0]} scale={0.72} rotation={[0.1, f * 0.006, 0]} activity={0.85} rhythm="cluster" />
        <Organoid frame={f} seed={8} pal={BLUE} position={[0.2, 0, 0]} scale={0.72} rotation={[0.2, 1 + f * 0.005, 0]} activity={0.85} rhythm="sync" />
        <Organoid frame={f} seed={12} pal={LILAC} position={[-0.1, -1.95, 0]} scale={0.72} rotation={[0, 2 + f * 0.007, 0.1]} activity={0.85} rhythm="sparse" />
        <Lens cam={cam} fx={{focusRange: 3, bloom: 1.3}} />
      </>
    );
  }

  // ---------------------------------------------------------------- 9E the scientist thinks it over
  const k = (f - c.think) / (end - c.think);
  let p = alive(at(WALL_SPOT, Math.PI), f, 2, 0.5);
  p = toward(p, G.chin, ramp(f, c.think - 4, c.think + 10));
  p = addPose(p, {neck: [-0.1, 0, 0], head: [-0.06, -0.08, 0.04]});
  const face = sface(f, {...mixFace(FOCUS, CURIOUS, 0.5), lookY: 0.35, lookX: -0.15}, 2);
  const head = headOf(WALL_SPOT);
  const cam: Cam = {pos: kfv(k, [[0, [head[0] - 0.35, head[1] + 0.02, head[2] - 0.95]], [1, [head[0] - 0.28, head[1] + 0.02, head[2] - 0.8]]], lin), tgt: [head[0], head[1] - 0.05, head[2]], fov: 40, aperture: 1.7};
  return (
    <>
      <NeuroLab frame={f} />
      <AnalysisWall frame={f} />
      <pointLight position={[head[0], head[1] + 0.2, head[2] - 0.8]} intensity={2.5} distance={2.5} color="#8fd8ff" />
      <Scientist pose={p} face={face} />
      <Lens cam={cam} />
    </>
  );
};
