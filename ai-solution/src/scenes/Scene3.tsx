// SCENE 3 — "But what if we're focusing too much on what AI could destroy, instead of what
// it could create?" + "Think about it."
// The frightened human faces a giant screen of destruction. On "instead" the camera orbits
// 180° around him while a wave of light transforms the city from night into a bright city
// of innovation. On "Think about it." a glowing idea appears above his palm; the camera
// pushes into it (the transition into the solutions).
import React from 'react';
import * as THREE from 'three';
import {City} from '../components/City';
import {CameraRig} from '../components/CameraRig';
import {HoloPanel, HoloRing, Particles} from '../components/Holo';
import {PostFX} from '../components/PostFX';
import {ANXIOUS, CURIOUS, FEAR, HERO, HOPE, REALIZE, Stickman} from '../components/Stickman';
import {env, kf, kfv, lv, ramp, toward} from '../lib/anim';
import {chaos} from '../lib/holoArt';
import {hdr, SPHERE, torus} from '../lib/geo';
import {addPose, V3} from '../lib/rig';
import {E, S, SCENES, W} from '../timeline';
import {alive, at, G, mixFace, sface} from './cast';
import {Billboards} from './Scene1';
import {GREEN} from '../lib/holoArt';

const S3 = SCENES.s3;
const SCREEN: V3 = [0, 4.2, -9];

/** The idea: a small glowing orb with orbiting rings above the human's palm. */
export const IdeaOrb: React.FC<{frame: number; s: number; position: V3}> = ({frame, s, position}) =>
  s < 0.01 ? null : (
    <group position={position} scale={s}>
      <mesh geometry={SPHERE} material={hdr('#bfefff', 4.5)} scale={0.045} />
      <mesh geometry={SPHERE} material={hdr('#5cc8ff', 1.6, 0.35, true)} scale={0.09} />
      <group rotation={[frame * 0.05, frame * 0.07, 0]}>
        <mesh geometry={torus(0.12, 0.004, Math.PI * 2, 48)} material={hdr('#7fd6ff', 3, 0.9, true)} />
      </group>
      <group rotation={[frame * -0.04, 0.8, frame * 0.06]}>
        <mesh geometry={torus(0.16, 0.003, Math.PI * 2, 48)} material={hdr('#ffd27a', 3, 0.8, true)} />
      </group>
    </group>
  );

export const Scene3: React.FC<{frame: number}> = ({frame: f}) => {
  const tA = W(3, 'destroy') - 2; // orbit starts
  const tB = E(3) + 8; // orbit ends
  const think = S(4);
  const day = ramp(f, tA + 2, tB - 4);
  const wave = ramp(f, tA, tA + 40, (x) => x);

  // the human
  let p = alive(at([0, 0, 0], Math.PI), f, 1);
  const lift = ramp(f, tA + 8, tB);
  p = addPose(p, {head: [0.3 * (1 - lift) - 0.2 * lift, 0, 0], lean: 0.05 * (1 - lift)});
  p = toward(p, G.hug, 0.6 * (1 - lift));
  // looks around in wonder during the transformation
  const around = env(f, tA + 6, tB + 8, 12, 12);
  p = addPose(p, {neck: [0, 0.4 * Math.sin((f - tA) * 0.045) * around, 0], head: [-0.15 * around, 0.25 * Math.sin((f - tA) * 0.05) * around, 0]});
  // "Think about it." — an idea appears above his palm
  const idea = ramp(f, think - 6, think + 8);
  p = toward(p, G.palmUpR, idea);
  p = addPose(p, {head: [0.3 * idea, 0.15 * idea, 0], neck: [0.1 * idea, 0.1 * idea, 0]});
  const expr = f < tA ? mixFace(ANXIOUS, FEAR, 0.4) : f < tB ? mixFace(CURIOUS, REALIZE, ramp(f, tA + 20, tB)) : mixFace(REALIZE, HOPE, ramp(f, tB, think));
  const face = sface(f, {...expr, lookY: idea > 0.3 ? -0.5 : f < tA ? 0.2 : 0.3, lookX: idea * -0.3});

  // camera: behind him facing the screen -> 180° orbit -> his face -> push into the idea
  const head: V3 = [0, 1.25, 0];
  const orbit = ramp(f, tA, tB, (x) => x * x * (3 - 2 * x));
  const ang = orbit * Math.PI; // 0 = behind (+z), PI = in front (-z), passing the +x side
  const R = kf(f, [[S3.from, 3.2], [tA, 2.6], [tB, 1.55]]);
  const h = kf(f, [[S3.from, 1.0], [tA, 1.15], [tB, 1.28]]);
  let pos: V3 = [Math.sin(ang) * R, h, Math.cos(ang) * R];
  let tgt: V3 = f < tA ? lv([0, 1.9, -9], head, 0.15 + ramp(f, S3.from, tA) * 0.25) : lv([0, 1.8, -6], head, ramp(f, tA, tA + 30));
  const palm: V3 = [-0.12, 1.08, -0.32]; // above his right palm (he faces -z)
  const push = ramp(f, think + 4, S3.to + 2, (x) => x * x);
  if (f >= tB) {
    pos = lv(pos, [palm[0] + 0.02, palm[1] + 0.03, palm[2] - 0.22], push);
    tgt = lv(head, palm, ramp(f, think - 4, think + 10));
  }
  const fov = kf(f, [[S3.from, 46], [tA, 44], [tB, 40], [S3.to, 34]]);
  const focus = f < tB ? Math.hypot(pos[0], pos[1] - 1.1, pos[2]) : Math.hypot(pos[0] - tgt[0], pos[1] - tgt[1], pos[2] - tgt[2]);

  return (
    <>
      <City frame={f} day={day} skyA="night" skyB="day" green={day} air={day} threat={0.35 * (1 - day)} fogNear={14} fogFar={kf(f, [[tA, 140], [tB, 300]])} />
      <hemisphereLight args={[new THREE.Color('#3b5b9c').lerp(new THREE.Color('#dfeeff'), day), new THREE.Color('#04060b').lerp(new THREE.Color('#9aa3ad'), day), 0.45 + 0.6 * day]} />
      <directionalLight position={[-30, 50, 20]} intensity={0.3 + 2.4 * day} color={new THREE.Color('#7fa8ff').lerp(new THREE.Color('#fff4e2'), day)} castShadow shadow-mapSize={[2048, 2048]} shadow-camera-left={-10} shadow-camera-right={10} shadow-camera-top={10} shadow-camera-bottom={-10} shadow-camera-far={150} />
      <pointLight position={[0, 3, -5]} intensity={45 * (1 - day)} distance={14} color="#ff4a4a" />
      <pointLight position={[0.5, 2.2, 3]} intensity={10 * (1 - day)} distance={6} color="#9fc4ff" />
      <spotLight position={[2, 6, 4]} angle={0.4} penumbra={0.8} intensity={25} distance={18} color="#e8f0ff" />
      <pointLight position={[-0.1, 1.3, -0.5]} intensity={3 * idea} distance={2} color="#9fe3ff" />
      {/* the screen of destruction, dissolving as the city transforms */}
      {day < 0.98 ? (
        <group>
          <HoloPanel w={9} h={5.6} res={110} position={SCREEN} draw={(g, Wd, Hd) => chaos(g, Wd, Hd, f / 30, 1)} drawKey={Math.floor(f / 2)} intensity={1.7} opacity={1 - day} />
        </group>
      ) : null}
      <Billboards frame={f} opacity={1} color={day > 0.5 ? GREEN : ([255, 90, 90] as const)} />
      {/* wave of light spreading from the human */}
      {wave > 0 && wave < 1 ? (
        <mesh geometry={torus(0.5 + wave * 60, 0.15 + wave * 1.5, Math.PI * 2, 96)} material={hdr('#bfefff', 2.5 * (1 - wave), 0.9, true)} rotation={[Math.PI / 2, 0, 0]} position={[0, 0.05, 0]} />
      ) : null}
      <HoloRing radius={1.1} frame={f} position={[-5.2, 3.6, -6]} rotation={[0.3, 1.2, 0]} intensity={1.5} color={day > 0.5 ? '#7cf0b0' : '#5cc8ff'} />
      <Particles frame={f} count={220} box={[[-9, 0, -20], [9, 12, 8]]} size={0.08} intensity={2} color={day > 0.5 ? '#ffe6a0' : '#5cc8ff'} />
      <Stickman pose={p} face={face} outfit={HERO} />
      <IdeaOrb frame={f} s={idea} position={palm} />
      <CameraRig cam={{pos, tgt, fov}} />
      <PostFX fx={{focus, bokeh: kf(f, [[S3.from, 1.5], [tB, 2.5], [S3.to, 4]]), bloom: 1.3 - 0.4 * day + 1.2 * push, threshold: 0.8, vignette: 0.6 - 0.2 * day, exposure: 1}} />
    </>
  );
};
