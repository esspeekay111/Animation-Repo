// SCENE 5 — "Yes, AI comes with serious risks. It can be misused, and it must be developed
// responsibly."
// The AI stands before a giant holographic interface. Four risks light up in red: data
// privacy, cyber threats, biased decisions, uncontrolled misuse. The human examines the
// system, activates the security controls, protective barriers lock around each risk and
// the system turns stable and secure. Slow camera move around them.
import React from 'react';
import {Android} from '../components/Android';
import {CameraRig} from '../components/CameraRig';
import {HoloPanel, HoloRing, LightShaft, Particles, Pool} from '../components/Holo';
import {PostFX} from '../components/PostFX';
import {Room} from '../components/Sets';
import {CONFIDENT, FOCUS, HERO, Stickman} from '../components/Stickman';
import {env, kf, ramp, toward} from '../lib/anim';
import {frame as holoFrame, riskIcon, neuralNet, BLUE, RED, GREEN} from '../lib/holoArt';
import {hdr} from '../lib/geo';
import {addPose, V3} from '../lib/rig';
import {E, SCENES, W} from '../timeline';
import {aface, aiAt, alive, at, G, mixFace, sface} from './cast';
import * as THREE from 'three';

const S5 = SCENES.s5;
const KINDS = ['privacy', 'cyber', 'bias', 'misuse'] as const;
const ICONS: V3[] = [
  [-1.75, 2.15, -2.0],
  [-0.62, 2.65, -2.35],
  [0.62, 2.65, -2.35],
  [1.75, 2.15, -2.0],
];

/** Protective barrier: an icosahedral wire shell that closes around a risk. */
const Barrier: React.FC<{p: V3; s: number; f: number}> = ({p, s, f}) =>
  s < 0.02 ? null : (
    <group position={p} rotation={[f * 0.01, f * 0.015, 0]} scale={0.48 * s}>
      <lineSegments>
        <edgesGeometry args={[new THREE.IcosahedronGeometry(1, 1)]} />
        <lineBasicMaterial color={new THREE.Color('#7fd6ff').multiplyScalar(2.2)} transparent opacity={0.9 * s} blending={THREE.AdditiveBlending} depthWrite={false} />
      </lineSegments>
      <mesh geometry={new THREE.IcosahedronGeometry(1, 1)} material={hdr('#5cc8ff', 0.8, 0.12 * s, true)} />
    </group>
  );

export const Scene5: React.FC<{frame: number}> = ({frame: f}) => {
  const appear = (k: number) => ramp(f, S5.from + 4 + k * 8, S5.from + 16 + k * 8);
  const alarm = env(f, W(6, 'serious') - 6, W(7, 'must') + 6, 8, 12);
  const misuse = env(f, W(7, 'misused') - 4, W(7, 'must') + 4, 4, 10);
  const activate = W(7, 'must') - 2;
  const secured = (k: number) => ramp(f, activate + 10 + k * 7, activate + 24 + k * 7);
  const allSafe = ramp(f, activate + 30, E(7) + 6);

  // the human examines, then activates the security controls
  let h = alive(at([-0.78, 0, 0.05], Math.PI - 0.62), f, 1);
  h = toward(h, {shR: [-0.6, 0.6, 0.1], elR: -2.2, wrR: [0.3, 0, 0], fistR: 0.6}, env(f, S5.from + 10, activate - 4, 10, 6));
  h = toward(h, G.touchR, env(f, activate - 6, E(7) + 30, 6, 10));
  h = addPose(h, {head: [-0.18, -0.15 * env(f, S5.from, activate, 10, 10), 0], lean: 0.04});
  const hface = sface(f, {...mixFace(FOCUS, CONFIDENT, allSafe), lookY: 0.5, lookX: -0.2}, 1);

  let ai = alive(aiAt([0.25, 0, -0.8], -0.55), f, 3);
  ai = toward(ai, {shL: [-0.4, 0, 0.9], elL: -0.3, fistL: 0, shR: [-0.4, 0, -0.9], elR: -0.3, fistR: 0}, env(f, S5.from, activate + 20, 12, 14) * 0.6);
  const jitter = (1 - allSafe) * alarm * 0.04 * Math.sin(f * 1.7);
  ai = addPose(ai, {head: [jitter, jitter * 2, 0]});
  const aif = aface(f, {eye: allSafe > 0.5 ? 'calm' : 'scan', warmth: 0.6 + 0.4 * allSafe, glow: 0.9 + 0.4 * alarm * (0.5 + 0.5 * Math.sin(f * 0.9)) * (1 - allSafe)});

  // console under his right hand
  const consoleP: V3 = [-0.42, 1.08, -0.38];

  // camera: slow move around the human and the AI
  const yaw = kf(f, [[S5.from, 1.3], [S5.to, 0.8]], (x) => x);
  const R = kf(f, [[S5.from, 3.7], [S5.to, 3.1]], (x) => x);
  const center: V3 = [-0.3, 1.45, -0.5];
  const pos: V3 = [center[0] + Math.sin(yaw) * R, 1.55, center[2] + Math.cos(yaw) * R];
  const red = (1 - allSafe) * (0.35 + 0.65 * alarm);

  return (
    <>
      <Room w={9} d={8} h={4.2} floor="#0c1118" wall="#111823" floorRough={0.18} ceilingLights={0.3} stripColor={allSafe > 0.5 ? '#5cc8ff' : '#ff4a4a'} stripI={1.2 + alarm} />
      <hemisphereLight args={['#2c4670', '#05070b', 0.45]} />
      <spotLight position={[2.2, 3.6, 2.6]} angle={0.55} penumbra={0.8} intensity={34} distance={10} color="#e8f1ff" castShadow />
      <pointLight position={[0, 2.4, -1.6]} intensity={14 * red} distance={8} color="#ff3a3a" />
      <pointLight position={[0, 2.4, -1.6]} intensity={14 * allSafe} distance={8} color="#5cc8ff" />
      <Pool position={[0, 0.01, -1.0]} size={5} intensity={0.6} color={allSafe > 0.5 ? '#5cc8ff' : '#ff5a5a'} />
      {/* the giant interface: core panel and the four risk icons */}
      <HoloPanel w={2.2} h={1.5} res={260} position={[0, 1.4, -2.6]} draw={(g, Wd, Hd) => { holoFrame(g, Wd, Hd, allSafe > 0.5 ? BLUE : RED, f / 30, 0.08); neuralNet(g, Wd * 0.12, Hd * 0.12, Wd * 0.76, Hd * 0.76, allSafe > 0.5 ? BLUE : RED, f / 30); }} drawKey={`${Math.floor(f / 2)}_${allSafe > 0.5}`} intensity={1.3} />
      {ICONS.map((p, k) => {
        const s = appear(k);
        if (s < 0.02) return null;
        const sec = secured(k);
        const glitchX = misuse * (1 - sec) * 0.06 * Math.sin(f * 2.3 + k);
        return (
          <group key={k}>
            <HoloPanel w={0.78 * s} h={0.78 * s} res={300} position={[p[0] + glitchX, p[1], p[2]]} rotation={[0, -p[0] * 0.28, 0]} draw={(g, Wd, Hd) => riskIcon(g, Wd, Hd, f / 30 + k, KINDS[k], sec)} drawKey={`${Math.floor(f / 2)}_${sec.toFixed(2)}`} intensity={1.7 + 0.8 * alarm * (1 - sec)} />
            <Barrier p={p} s={sec} f={f} />
            {sec > 0.95 ? <HoloRing radius={0.5} frame={f} position={p} intensity={1.6} color="#7cf0b0" segments={6} width={0.006} /> : null}
          </group>
        );
      })}
      {/* security console */}
      <group position={consoleP} rotation={[-0.9, -0.6, 0]}>
        <HoloPanel w={0.36} h={0.24} res={600} draw={(g, Wd, Hd) => { holoFrame(g, Wd, Hd, allSafe > 0.3 ? GREEN : BLUE, f / 30, 0.15); g.strokeStyle = 'rgba(160,240,200,0.95)'; g.lineWidth = Wd * 0.03; g.beginPath(); g.arc(Wd / 2, Hd / 2, Hd * 0.3 * (1 + 0.15 * env(f, activate, activate + 12, 2, 8)), 0, Math.PI * 2); g.stroke(); }} drawKey={Math.floor(f / 2)} intensity={1.8} />
      </group>
      {env(f, activate, activate + 26, 2, 20) > 0.02 ? (
        <HoloRing radius={0.08 + 0.6 * ramp(f, activate, activate + 26)} frame={f} position={consoleP} rotation={[-0.9, -0.6, 0]} intensity={2.4 * env(f, activate, activate + 26, 2, 20)} color="#7cf0b0" segments={8} width={0.006} />
      ) : null}
      <LightShaft from={[0, 4.1, -1.2]} length={4} radius={1.6} color={allSafe > 0.5 ? '#9fd8ff' : '#ff8080'} opacity={0.08} />
      <Particles frame={f} count={140} box={[[-3, 0, -3], [3, 4, 1]]} size={0.04} intensity={2} color={allSafe > 0.5 ? '#7fd6ff' : '#ff8a8a'} />
      <Stickman pose={h} face={hface} outfit={HERO} />
      <Android pose={ai} face={aif} />
      <CameraRig cam={{pos, tgt: center, fov: 52}} />
      <PostFX fx={{focus: R, bokeh: 2.2, bloom: 1.25, threshold: 0.78, vignette: 0.6}} />
    </>
  );
};
