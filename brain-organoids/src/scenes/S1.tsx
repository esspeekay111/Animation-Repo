// SCENE 1 (s01) — "What if I told you that scientists can grow parts of a human brain
// without taking a brain out of someone's head?"
// 1A  dark blue neuroscience lab; a giant transparent hologram of a brain materialises above
//     the pedestal; the scientist looks up at it; slow approach.
// 1B  ("grow parts of a human brain") the scientist's face, lit by the hologram: amazement.
// 1C  ("without taking a brain out...") the camera dives into the hologram and on through a
//     space of glowing cyan neural connections.
import React from 'react';
import {HoloBrain, NeuralSpace} from '../components/Brain';
import {MicroWorld} from '../components/Bio';
import {CURIOUS, REALIZE} from '../components/Stickman';
import {HOLO_Y, NeuroLab, PED} from '../components/Lab';
import {Cam, kf, kfv, orbit, ramp} from '../lib/anim';
import {addPose, V3} from '../lib/rig';
import {CUT, SCENES} from '../timeline';
import {alive, at, headingTo, lookUp, mixFace, sface} from './cast';
import {headOf, Lens, Scientist} from './common';

export const SCI1: V3 = [1.05, 0, 0.6];
const BRAIN: V3 = [PED[0], HOLO_Y, PED[2]];
/** The hologram turns slowly, showing its side (the classic brain silhouette). */
export const BRAIN_YAW = 1.2;

export const Scene1: React.FC<{frame: number}> = ({frame: f}) => {
  const c = CUT();
  const end = SCENES.s1.to;
  const reveal = ramp(f, 4, 52);
  const yaw = BRAIN_YAW + f * 0.003;

  if (f >= c.dive) {
    // dive: approach the hologram, then a cut (flash) into the neural space
    const inside = c.dive + 30;
    if (f < inside) {
      const k = (f - c.dive) / (inside - c.dive);
      const cam: Cam = {pos: kfv(k * 30, [[0, [0.15, HOLO_Y + 0.05, 2.6]], [30, [0.05, HOLO_Y + 0.02, PED[2] + 0.35]]], (x) => x * x), tgt: BRAIN, fov: kf(k, [[0, 44], [1, 58]]), focus: 2.5};
      return (
        <>
          <NeuroLab frame={f} />
          <HoloBrain frame={f} position={BRAIN} rotation={[0.08, yaw, 0]} scale={1.1} intensity={1 + 0.6 * k} />
          <Lens cam={cam} fx={{bokeh: 1.2, bloom: 1.3}} />
        </>
      );
    }
    const k = (f - inside) / Math.max(1, end - inside);
    const z = kf(k, [[0, 3.2], [1, -6.5]], (x) => x);
    const cam: Cam = {pos: [0.2 * Math.sin(k * 2), 0.15 * Math.cos(k * 2.4), z], tgt: [0.3 * Math.sin(k * 1.4 + 0.5), 0.1, z - 4], fov: 62, roll: 0.15 * Math.sin(k * 1.8), focus: 2.2};
    return (
      <>
        <MicroWorld frame={f} bg="#010612" fog={0.09} shafts={0} particles={300} box={[[-4, -5, -12], [4, 5, 5]]} />
        <NeuralSpace frame={f} />
        <Lens cam={cam} fx={{bokeh: 2.6, bloom: 1.4, threshold: 0.7, focusRange: 1.6}} />
      </>
    );
  }

  // the scientist, facing the hologram, looking up in wonder
  const heading = headingTo(SCI1, PED);
  const wonder = ramp(f, c.face - 20, c.face + 14);
  let p = alive(at(SCI1, heading), f, 2);
  p = addPose(p, lookUp(0.75 + 0.2 * wonder));
  p = addPose(p, {lean: -0.05 * wonder, shL: [-0.15 * wonder, 0, 0.1 * wonder], shR: [-0.15 * wonder, 0, -0.1 * wonder]});
  const face = sface(f, {...mixFace(CURIOUS, REALIZE, wonder), lookY: 0.85, lookX: 0.1}, 2);

  let cam: Cam;
  if (f < c.face) {
    // 1A: slow approach from a wide, low angle
    const k = f / c.face;
    cam = {
      pos: kfv(k, [[0, [2.7, 0.95, 4.9]], [1, [2.05, 1.12, 3.55]]], (x) => x),
      tgt: kfv(k, [[0, [0.25, 1.72, -1.1]], [1, [0.3, 1.8, -1.2]]], (x) => x),
      fov: kf(k, [[0, 52], [1, 47]]),
      focus: kf(k, [[0, 4.3], [1, 3.1]]),
      aperture: 0.6,
    };
  } else {
    // 1B: three-quarter low angle on the face, the hologram glowing above
    const k = (f - c.face) / (c.dive - c.face);
    const head = headOf(SCI1);
    cam = orbit([head[0], head[1] + 0.06, head[2]], heading + 0.5 - 0.1 * k, 0.02, kf(k, [[0, 1.0], [1, 0.85]]), 44, {aperture: 1.6});
  }
  return (
    <>
      <NeuroLab frame={f} />
      <HoloBrain frame={f} position={BRAIN} rotation={[0.08, yaw, 0]} scale={1.1} reveal={reveal} intensity={0.85 + 0.15 * wonder} />
      <Scientist pose={p} face={face} />
      <Lens cam={cam} fill={f < c.face ? 2 : 3} />
    </>
  );
};
