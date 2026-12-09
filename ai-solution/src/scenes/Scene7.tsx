// SCENE 7 — "Because AI doesn't have to be humanity's replacement. It could become
// humanity's most powerful tool. The future isn't about humans versus AI. It's about what
// humans can achieve with AI."
// Sunrise rooftop above the advanced city. The AI steps from in front of the human to his
// side; he drives a holographic interface while the AI assists; quick glimpses of the
// future (medicine, science, learning, smart city, clean energy, people working with AI);
// back on the rooftop the camera pulls away to reveal the whole city at sunrise.
import React, {useMemo} from 'react';
import * as THREE from 'three';
import {Android} from '../components/Android';
import {City} from '../components/City';
import {CameraRig} from '../components/CameraRig';
import {HoloPanel, HoloRing, Particles, SkyDome} from '../components/Holo';
import {PostFX} from '../components/PostFX';
import {CONFIDENT, HERO, HOPE, Stickman} from '../components/Stickman';
import {Cam, env, kf, kfv, ramp, toward} from '../lib/anim';
import {dataPanel, GREEN, neuralNet, frame as holoFrame} from '../lib/holoArt';
import {BOX, CYL, hdr, mat, roundBox, SPHERE} from '../lib/geo';
import {addPose, V3} from '../lib/rig';
import {DURATION, E, GAP, SCENES} from '../timeline';
import {aface, aiAt, alive, at, G, sface, walk} from './cast';
import {Education, Medicine, Science, Transport} from './Scene4';
import {Lab} from './Scene6';

const S7 = SCENES.s7;
const HUMAN: V3 = [-0.42, 0, -2.6];
const AI_SIDE: V3 = [0.5, 0, -2.55];
const AI_FRONT: V3 = [-0.36, 0, -3.25];

export const CUTS7 = () => ({
  roof: S7.from,
  tool: GAP(10),
  montage: GAP(11),
  ret: GAP(12),
  title: E(13) + 8,
  end: DURATION,
});

const Sun: React.FC = () => (
  <group position={[0, 18, -380]}>
    <mesh geometry={SPHERE} material={hdr('#fff1c8', 6)} scale={16} />
    <mesh geometry={SPHERE} material={hdr('#ffb36b', 1.6, 0.35, true)} scale={45} />
    <mesh geometry={SPHERE} material={hdr('#ff9a6a', 0.8, 0.18, true)} scale={110} />
  </group>
);

/** Rooftop terrace high above the city. */
const Rooftop: React.FC<{f: number}> = ({f}) => (
  <group>
    <group position={[0, -118, 6]}>
      <City frame={f} day={1} skyA="night" skyB="sunrise" green={1} traffic={1} air={1} hub={0} fogNear={60} fogFar={420} />
    </group>
    <Sun />
    <mesh geometry={roundBox(10, 0.4, 9, 0.05)} material={mat('#4a4f58', {rough: 0.85})} position={[0, -0.2, -1]} receiveShadow castShadow />
    <mesh geometry={BOX} material={hdr('#ffd9a0', 2)} scale={[10, 0.02, 0.04]} position={[0, 0.01, -5.45]} />
    {/* glass railing */}
    <mesh position={[0, 0.55, -5.4]} scale={[10, 1.1, 1]}>
      <planeGeometry />
      <meshPhysicalMaterial color="#d6ecff" transparent opacity={0.14} roughness={0.05} side={THREE.DoubleSide} depthWrite={false} />
    </mesh>
    <mesh geometry={BOX} material={mat('#c9ced6', {metal: 0.9, rough: 0.2})} scale={[10, 0.04, 0.06]} position={[0, 1.1, -5.4]} />
    {/* planters */}
    {[-4, 4].map((x) => (
      <group key={x} position={[x, 0, -4.4]}>
        <mesh geometry={roundBox(1.4, 0.5, 0.7, 0.05)} material={mat('#5a5f69', {rough: 0.6})} position={[0, 0.25, 0]} castShadow />
        <mesh geometry={SPHERE} material={mat('#3f9a5a', {rough: 0.8})} scale={[0.7, 0.45, 0.35]} position={[0, 0.65, 0]} castShadow />
      </group>
    ))}
  </group>
);

// ------------------------------------------------------------------ clean energy glimpse
const Turbine: React.FC<{p: V3; s: number; f: number; ph: number}> = ({p, s, f, ph}) => (
  <group position={p} scale={s}>
    <mesh geometry={CYL} material={mat('#f2f4f7', {rough: 0.4})} scale={[0.35, 22, 0.35]} position={[0, 11, 0]} castShadow />
    <mesh geometry={roundBox(1.6, 1.0, 2.6, 0.3)} material={mat('#f2f4f7', {rough: 0.4})} position={[0, 22.3, 0.2]} />
    <group position={[0, 22.3, 1.6]} rotation={[0, 0, f * 0.06 + ph]}>
      {[0, 1, 2].map((k) => (
        <mesh key={k} geometry={roundBox(0.5, 11, 0.12, 0.1)} material={mat('#f7f8fa', {rough: 0.35})} position={[Math.sin((k * Math.PI * 2) / 3) * 5.5, Math.cos((k * Math.PI * 2) / 3) * 5.5, 0]} rotation={[0, 0, -(k * Math.PI * 2) / 3]} castShadow />
      ))}
    </group>
  </group>
);

const CleanEnergy: React.FC<{f: number; a: number; b: number}> = ({f, a, b}) => {
  const panels = useMemo(() => {
    const out: V3[] = [];
    for (let r = 0; r < 6; r++) for (let c = 0; c < 9; c++) out.push([-14 + c * 3.4, 0.6, 6 - r * 3]);
    return out;
  }, []);
  const t = ramp(f, a, b, (x) => x);
  const cam: Cam = {pos: kfv(t, [[0, [10, 6, 22]], [1, [8, 5.5, 17]]], (x) => x), tgt: [0, 9, -40], fov: 48};
  return (
    <>
      <SkyDome kind="sunrise" />
      <Sun />
      <fog attach="fog" args={['#e7a08a', 40, 420]} />
      <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
        <planeGeometry args={[800, 800]} />
        <meshStandardMaterial color="#5f8f4e" roughness={0.9} />
      </mesh>
      <hemisphereLight args={['#ffd9b0', '#3b4a2c', 0.9]} />
      <directionalLight position={[0, 30, -120]} intensity={2.4} color="#ffc88a" castShadow />
      {panels.map((p, k) => (
        <group key={k} position={p} rotation={[-0.5, 0, 0]}>
          <mesh geometry={BOX} material={mat('#1b3a6b', {rough: 0.15, metal: 0.6, clearcoat: 1})} scale={[3, 0.06, 1.8]} castShadow />
        </group>
      ))}
      {[[-30, -40], [-10, -70], [12, -55], [32, -90], [-45, -110], [5, -130]].map(([x, z], k) => (
        <Turbine key={k} p={[x, 0, z]} s={1.4} f={f} ph={k} />
      ))}
      <CameraRig cam={cam} />
      <PostFX fx={{focus: 30, bokeh: 0.5, bloom: 1.0, threshold: 0.85, vignette: 0.45}} />
    </>
  );
};

// ------------------------------------------------------------------ the scene
export const Scene7: React.FC<{frame: number}> = ({frame: f}) => {
  const c = CUTS7();

  // montage of glimpses of the future
  if (f >= c.montage && f < c.ret) {
    const n = 6;
    const L = (c.ret - c.montage) / n;
    const k = Math.min(n - 1, Math.floor((f - c.montage) / L));
    const a = c.montage + k * L;
    const b = a + L;
    const span = 60; // run each vignette's camera move at its natural speed
    switch (k) {
      case 0:
        return <Medicine f={f} a={a - span * 0.6} b={b + span * 0.4} found={1} future />;
      case 1:
        return <Science f={f} a={a - span * 0.6} b={b + span * 0.4} future />;
      case 2:
        return <Education f={f} a={a - span * 0.6} b={b + span * 0.4} future />;
      case 3:
        return <Transport f={f} a={a - span * 0.5} b={b + span * 0.5} sky="sunrise" />;
      case 4:
        return <CleanEnergy f={f} a={a} b={b} />;
      default:
        return (
          <>
            <Lab f={f} bright={1} shield={1} />
            <CameraRig cam={{pos: kfv(ramp(f, a, b, (x) => x), [[0, [2.2, 2.0, 3.6]], [1, [1.8, 1.9, 3.0]]], (x) => x), tgt: [0, 1.2, -0.8], fov: 48}} />
            <PostFX fx={{focus: 4, bokeh: 1.6, bloom: 1.1, threshold: 0.85, vignette: 0.45, exposure: 1.1}} />
          </>
        );
    }
  }

  // rooftop
  const step = ramp(f, c.roof + 18, c.roof + 52);
  let ai = step < 1 ? walk(f, [[c.roof + 18, AI_FRONT], [c.roof + 52, AI_SIDE]], aiAt(AI_FRONT, Math.PI), {stride: 0.9, face: Math.PI}) : alive(aiAt(AI_SIDE, Math.PI), f, 3);
  if (f < c.roof + 18) ai = alive(aiAt(AI_FRONT, Math.PI), f, 3);
  if (step >= 1 || f >= c.roof + 50) ai = {...ai, rotY: Math.PI};
  let h = alive(at(HUMAN, Math.PI), f, 1);

  const toolPhase = f >= c.tool && f < c.montage;
  const finalPhase = f >= c.ret;
  // the human drives the interface, the AI assists
  if (toolPhase) {
    h = {...h, rotY: Math.PI - 0.15};
    h = toward(h, G.expand, ramp(f, c.tool, c.tool + 14));
    ai = {...ai, rotY: Math.PI + 0.35};
    ai = toward(ai, {shR: [-1.15, -0.3, 0.2], elR: -0.35, wrR: [0.3, 0, 0], fistR: 0}, ramp(f, c.tool + 6, c.tool + 18));
  }
  if (finalPhase) {
    // side by side; he looks at the AI, then both look out over the city
    const glance = env(f, c.ret + 4, c.ret + 40, 8, 10);
    h = addPose(h, {neck: [0, -0.45 * glance, 0], head: [0, -0.35 * glance, 0]});
    ai = addPose(ai, {neck: [0, 0.4 * glance, 0], head: [0, 0.3 * glance, 0]});
    h = toward(h, G.hips, ramp(f, c.ret + 30, c.ret + 50) * 0.6);
  }
  const hface = sface(f, {...(f < c.tool ? CONFIDENT : HOPE), lookX: finalPhase ? -0.6 * env(f, c.ret + 4, c.ret + 40, 8, 10) : 0, lookY: toolPhase ? -0.2 : 0.1}, 1);
  const aif = aface(f, {eye: toolPhase || finalPhase ? 'happy' : 'calm', warmth: 1});

  let cam: Cam;
  let focus: number;
  if (f < c.tool) {
    // from behind: the AI steps from in front of the human to his side, against the sunrise
    const t = ramp(f, c.roof, c.tool, (x) => x);
    cam = {pos: kfv(t, [[0, [0.35, 1.0, 1.6]], [1, [0.1, 1.15, 0.4]]], (x) => x), tgt: kfv(t, [[0, [0, 1.6, -20]], [1, [0, 1.8, -20]]], (x) => x), fov: 42};
    focus = 2.9;
  } else if (toolPhase) {
    // front: faces lit by the sunrise, the interface between them and us
    const t = ramp(f, c.tool, c.montage, (x) => x);
    cam = {pos: kfv(t, [[0, [0.35, 1.55, -5.2]], [1, [0.25, 1.5, -4.7]]], (x) => x), tgt: [0.0, 1.2, -2.6], fov: 44};
    focus = 2.2;
  } else {
    // final: slow pull back and up revealing the city at sunrise
    const t = ramp(f, c.ret, c.end, (x) => 1 - Math.pow(1 - x, 2));
    cam = {
      pos: kfv(t, [[0, [0.5, 1.3, 0.6]], [0.45, [0.3, 2.4, 4.8]], [1, [0.05, 5.0, 14]]], (x) => x),
      tgt: kfv(t, [[0, [0, 1.35, -2.6]], [0.45, [0, 1.4, -6]], [1, [0.05, 0.8, -40]]], (x) => x),
      fov: kf(t, [[0, 40], [1, 50]], (x) => x),
    };
    focus = Math.hypot(cam.pos[0] - HUMAN[0], cam.pos[1] - 1.2, cam.pos[2] - HUMAN[2]);
  }

  return (
    <>
      <Rooftop f={f} />
      <hemisphereLight args={['#ffd9b4', '#4a4552', 1.25]} />
      <directionalLight position={[0, 25, -110]} intensity={2.6} color="#ffbf80" castShadow shadow-mapSize={[2048, 2048]} shadow-camera-left={-8} shadow-camera-right={8} shadow-camera-top={8} shadow-camera-bottom={-8} shadow-camera-far={200} />
      <pointLight position={[0, 2.5, 2]} intensity={6} distance={8} color="#9fc4ff" />
      {toolPhase ? (
        <group>
          <HoloPanel w={0.95 * ramp(f, c.tool, c.tool + 14)} h={0.62} res={420} position={[-0.05, 1.05, -3.25]} rotation={[-0.25, Math.PI + 0.25, 0]} draw={(g, Wd, Hd) => { holoFrame(g, Wd, Hd, GREEN, f / 30, 0.08); neuralNet(g, Wd * 0.06, Hd * 0.12, Wd * 0.42, Hd * 0.76, [92, 200, 255], f / 30); dataPanel(g, Wd, Hd, f / 30, 1, GREEN); }} drawKey={Math.floor(f / 2)} intensity={1.6} />
          <HoloRing radius={0.16} frame={f} position={[0.3, 1.35, -3.15]} rotation={[0, Math.PI, 0]} intensity={2} />
          <mesh geometry={CYL} material={hdr('#9fe3ff', 2.6, 0.6, true)} scale={[0.006, 0.55, 0.006]} position={[0.15, 1.32, -3.1]} rotation={[0, 0, 1.4]} />
        </group>
      ) : null}
      <Particles frame={f} count={160} box={[[-4, 0, -6], [4, 4, 2]]} size={0.05} intensity={1.8} color="#ffe2a8" />
      <Stickman pose={h} face={hface} outfit={HERO} />
      <Android pose={ai} face={aif} />
      <CameraRig cam={cam} />
      <PostFX fx={{focus, bokeh: finalPhase ? 1.2 : 2.2, bloom: 1.2, threshold: 0.8, vignette: 0.5, exposure: 1.2}} />
    </>
  );
};
