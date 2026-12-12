// SCENE 2 (s02, s03) — "It starts with something surprisingly ordinary: a tiny sample of
// human skin. Scientists can reprogram those skin cells into special cells called stem cells."
// 2A  extreme close-up of human skin, slow push in.
// 2B  ("a tiny sample of human skin") a tiny punch sample in fine tweezers, its cut side
//     showing the layers, lowered toward the culture medium.
// 3A  ("Scientists can reprogram") the scientist working at the biosafety cabinet.
// 3B  ("those skin cells") the layers become individual cells; one skin cell lights up.
// 3C  ("into special cells called stem cells") that cell alone in a dish: reprogramming
//     factors enter, it rounds up into a stem cell, which then divides.
import React from 'react';
import {Cell, GlowPoints, GP, MicroWorld, rgb, SKIN_CELL, STEM_CELL} from '../components/Bio';
import {HOOD, HOOD_SPOT, NeuroLab, Pipette} from '../components/Lab';
import {HERO_FIBRO, SkinSample, SkinSurface, Tissue} from '../components/Skin';
import {FOCUS} from '../components/Stickman';
import {Cam, env, kf, kfv, ramp, toward} from '../lib/anim';
import {CYL} from '../lib/geo';
import {addPose, V3} from '../lib/rig';
import {CUT, SCENES, W} from '../timeline';
import {alive, at, leanIn, POSE, sface} from './cast';
import {Lens, Scientist} from './common';

const lin = (x: number) => x;

/** The dish the sample goes into: wide pink medium surface with a glass rim far away. */
const Medium: React.FC = () => (
  <group>
    <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, 0]}>
      <circleGeometry args={[9, 64]} />
      <meshPhysicalMaterial color="#ff7f9f" transparent opacity={0.75} roughness={0.08} metalness={0} emissive="#ff4f7f" emissiveIntensity={0.18} />
    </mesh>
    <mesh geometry={CYL} scale={[9, 0.6, 9]} position={[0, 0.1, 0]}>
      <meshPhysicalMaterial color="#e6f4ff" transparent opacity={0.12} roughness={0.05} side={2} depthWrite={false} />
    </mesh>
  </group>
);

export const Scene2: React.FC<{frame: number}> = ({frame: f}) => {
  const c = CUT();
  const end = SCENES.s2.to;

  // ---------------------------------------------------------------- 2A skin
  if (f < c.sample) {
    const k = (f - c.skin) / (c.sample - c.skin);
    const cam: Cam = {pos: kfv(k, [[0, [0.0, 1.0, 2.1]], [1, [0.1, 0.62, 1.3]]], lin), tgt: kfv(k, [[0, [0.05, 0, -0.4]], [1, [0.12, 0, -0.45]]], lin), fov: 40, focus: kf(k, [[0, 2.15], [1, 1.45]]), aperture: 2.0};
    return (
      <>
        <color attach="background" args={['#1a0c0a']} />
        <fog attach="fog" args={['#3a1e18', 2.5, 7]} />
        <SkinSurface rotation={[-Math.PI / 2, 0, 0.3]} size={16} />
        <ambientLight intensity={0.45} color="#ffd6c8" />
        <directionalLight position={[-5, 1.4, -3]} intensity={2.2} color="#ffe6d6" />
        <directionalLight position={[3, 3, 4]} intensity={0.9} color="#ffd0c0" />
        <Lens cam={cam} fx={{focusRange: 0.45, bloom: 0.6, threshold: 0.95, vignette: 0.65}} />
      </>
    );
  }

  // ---------------------------------------------------------------- 2B sample
  if (f < c.bench) {
    const k = (f - c.sample) / (c.bench - c.sample);
    const y = kf(k, [[0, 1.6], [1, 0.95]]);
    const cam: Cam = {pos: kfv(k, [[0, [1.7, 2.3, 3.4]], [1, [1.45, 1.85, 2.9]]], lin), tgt: [0, kf(k, [[0, 1.7], [1, 1.25]]), 0], fov: 42, focus: kf(k, [[0, 3.8], [1, 3.3]]), aperture: 1.2};
    return (
      <>
        <MicroWorld frame={f} bg="#140a14" fog={0.05} shafts={0.1} particles={120} rim="#ff8fb5" />
        <Medium />
        <SkinSample position={[0, y, 0]} rotation={[0.1, 0.5 + k * 0.3, 0.05]} />
        <directionalLight position={[3, 4, 3]} intensity={1.6} color="#fff0e6" />
        <Lens cam={cam} fx={{focusRange: 1.0, bloom: 0.9}} />
      </>
    );
  }

  // ---------------------------------------------------------------- 3A the scientist at work
  if (f < c.tissue) {
    const k = (f - c.bench) / (c.tissue - c.bench);
    let p = alive(at(HOOD_SPOT, Math.PI), f, 2, 0.5);
    p = toward(p, POSE.bench, 1);
    p = addPose(p, {...leanIn(0.45), elR: -0.08 * Math.sin(f * 0.3)});
    const face = sface(f, {...FOCUS, lookY: -0.6}, 2);
    const cam: Cam = {pos: kfv(k, [[0, [HOOD[0] + 1.3, 1.42, HOOD[2] + 0.95]], [1, [HOOD[0] + 1.12, 1.38, HOOD[2] + 0.85]]], lin), tgt: [HOOD[0] - 0.05, 1.0, HOOD[2] + 0.25], fov: 42, aperture: 1.2};
    return (
      <>
        <NeuroLab frame={f} />
        <Scientist pose={p} face={face} holdR={<group rotation={[0.5, 0, 0]}><Pipette /></group>} />
        <Lens cam={cam} fill={2.5} />
      </>
    );
  }

  // ---------------------------------------------------------------- 3B tissue -> one skin cell
  if (f < c.reprogram) {
    const k = (f - c.tissue) / (c.reprogram - c.tissue);
    const hl = ramp(f, W(3, 'cells') - 4, W(3, 'cells') + 8);
    const cam: Cam = {
      pos: kfv(k, [[0, [-1.2, 1.75, 2.6]], [0.55, [-0.2, 0.4, 1.9]], [1, [HERO_FIBRO[0] + 0.1, HERO_FIBRO[1] + 0.12, HERO_FIBRO[2] + 0.75]]]),
      tgt: kfv(k, [[0, [0, 1.1, 0]], [0.55, [0.2, -0.1, 0.2]], [1, HERO_FIBRO]]),
      fov: 44,
      focus: kf(k, [[0, 2.8], [0.55, 2.0], [1, 0.75]]),
      aperture: 1.6,
    };
    return (
      <>
        <MicroWorld frame={f} bg="#12070f" fog={0.1} shafts={0.08} particles={140} rim="#ff8fb5" />
        <Tissue frame={f} highlight={hl} />
        <Lens cam={cam} fx={{focusRange: 0.5}} />
      </>
    );
  }

  // ---------------------------------------------------------------- 3C reprogramming -> stem cell -> divides
  const k = (f - c.reprogram) / (end - c.reprogram);
  const enter = ramp(f, c.reprogram + 4, W(3, 'called'));
  const morph = ramp(f, W(3, 'special') + 6, W(3, 'stem') + 2);
  const divide = ramp(f, W(3, 'stem') + 8, end + 4);
  // four reprogramming factors (glowing) drift in and enter the cell
  const factors: GP[] = ['#ffd36b', '#7dffb2', '#ff7fd8', '#7fd8ff'].map((col, i) => {
    const a = i * 1.57 + 0.6;
    const r = 1.6 * (1 - enter) + 0.05;
    const p: V3 = [Math.cos(a + enter * 2) * r, 0.2 * Math.sin(i * 2 + f * 0.05) + 0.6 * (1 - enter) * (i % 2 ? 1 : -1), Math.sin(a + enter * 2) * r * 0.6];
    return {p, c: rgb(col, 3 * (1 - 0.6 * morph)), s: 1};
  });
  const split = 0.34 * divide;
  const cam: Cam = {pos: kfv(k, [[0, [0.25, 0.35, 2.3]], [1, [0.1, 0.45, 2.7]]], lin), tgt: [0, 0.02, 0], fov: 40, focus: kf(k, [[0, 2.3], [1, 2.7]]), aperture: 1.4};
  const stemFade = morph;
  return (
    <>
      <MicroWorld frame={f} bg="#030a18" fog={0.08} />
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.55, 0]}>
        <circleGeometry args={[6, 48]} />
        <meshStandardMaterial color="#1a2a44" roughness={0.3} metalness={0.2} transparent opacity={0.5} />
      </mesh>
      {stemFade < 0.999 ? <Cell frame={f} look={SKIN_CELL} r={0.32} stretch={1 - morph} glow={env(f, c.reprogram + 10, W(3, 'stem') + 6, 10, 10)} fade={1 - stemFade} seed={4} rotation={[0, 0.3, 0.12]} /> : null}
      {stemFade > 0.001 ? (
        <>
          <Cell frame={f} look={STEM_CELL} r={0.3 * (1 - 0.18 * divide)} position={[-split, 0, 0]} glow={0.6 * (1 - divide)} fade={stemFade} seed={6} />
          {divide > 0.02 ? <Cell frame={f} look={STEM_CELL} r={0.3 * (1 - 0.18 * divide)} position={[split, 0.02, 0]} fade={stemFade} seed={7} /> : null}
        </>
      ) : null}
      {enter < 0.999 || morph < 0.98 ? <GlowPoints pts={factors} size={0.16} /> : null}
      <Lens cam={cam} fx={{focusRange: 0.8, bloom: 1.3}} />
    </>
  );
};
