// SCENE 6 — "But stopping progress isn't necessarily the solution. Instead, we need to
// understand this technology, build proper safeguards, and use it for the benefit of
// humanity."
// (A) The human's hand reaches for the big emergency STOP and pulls back. (B) Close-ups of
// engineers studying the AI's data. (C) A safety mechanism locks a shield around an AI
// core under test. (D) Pull back to reveal the whole lab: people and the AI working
// together, the space growing brighter.
import React from 'react';
import {Android} from '../components/Android';
import {CameraRig} from '../components/CameraRig';
import {HoloPanel, HoloRing, LightShaft, Particles} from '../components/Holo';
import {PostFX} from '../components/PostFX';
import {Console, Glass, LabTable, Plant, Room, ServerRack} from '../components/Sets';
import {CONFIDENT, ENGINEER, FOCUS, HERO, HOPE, SCIENTIST, Stickman, CURIOUS} from '../components/Stickman';
import {Cam, env, kf, kfv, ramp, toward} from '../lib/anim';
import {dataPanel, GREEN, BLUE} from '../lib/holoArt';
import {CYL, hdr, mat, roundBox, SPHERE, torus} from '../lib/geo';
import {addPose, V3} from '../lib/rig';
import {SCENES, W} from '../timeline';
import {aface, aiAt, alive, at, G, mixFace, sface, typing} from './cast';
import {Globe} from './Scene4';

const S6 = SCENES.s6;
export const CUTS6 = () => ({
  stop: S6.from,
  data: W(9, 'instead') - 3,
  safe: W(9, 'build') - 3,
  reveal: W(9, 'and') - 3,
  end: S6.to,
});

const CORE: V3 = [1.6, 1.25, -2.2];

/** The lab used by the whole scene. `bright` 0..1 raises the lighting. */
export const Lab: React.FC<{f: number; bright: number; shield: number; people?: boolean; heroPose?: React.ReactNode}> = ({f, bright, shield, people = true}) => {
  const eng = (p: V3, rot: number, seed: number, outfit = ENGINEER, gesture: 'console' | 'touch' | 'type' = 'console') => {
    let s = alive(at(p, rot), f, seed);
    s = toward(s, gesture === 'touch' ? G.touchR : gesture === 'type' ? G.type : G.console, 1);
    if (gesture !== 'touch') s = addPose(s, typing(f, 0.8, 0.6));
    s = addPose(s, {lean: 0.06, head: [-0.12, 0, 0]});
    return <Stickman key={seed} pose={s} face={sface(f, FOCUS, seed)} outfit={outfit} />;
  };
  return (
    <group>
      <Room w={14} d={12} h={4.6} floor="#1a212b" wall={bright > 0.5 ? '#2a3442' : '#1a212b'} floorRough={0.15} ceilingLights={0.6 + 1.2 * bright} stripColor="#7fd6ff" stripI={1.4 + bright} />
      <hemisphereLight args={['#cfe3ff', '#141a22', 0.35 + 0.5 * bright]} />
      <spotLight position={[0, 4.4, 3]} angle={0.7} penumbra={0.9} intensity={30 + 40 * bright} distance={16} color="#eef6ff" castShadow />
      <pointLight position={[0, 3.5, -1]} intensity={10 + 20 * bright} distance={14} color="#bfe3ff" />
      {/* stations */}
      <Console position={[-2.6, 0, -2.2]} w={1.6} />
      <Console position={[2.8, 0, 0.6]} rotation={[0, -Math.PI / 2, 0]} w={1.6} />
      <LabTable position={[0, 0, -0.6]} w={2.2} d={1.1} />
      <ServerRack position={[-5.6, 0, -4]} frame={f} />
      <ServerRack position={[-4.8, 0, -4]} frame={f} seed={2} />
      <ServerRack position={[5.4, 0, -4]} frame={f} seed={4} />
      <Glass position={[-4, 2, 1.5]} rotation={[0, Math.PI / 2, 0]} w={4} h={3.6} />
      <Plant position={[5.6, 0, 2.6]} s={1.3} />
      {/* AI core under test with its safety shield */}
      <group position={CORE}>
        <mesh geometry={CYL} material={mat('#1c232d', {rough: 0.3, metal: 0.7})} scale={[0.45, 0.5, 0.45]} position={[0, -0.95, 0]} castShadow />
        <mesh geometry={SPHERE} material={hdr('#7fd6ff', 3)} scale={0.16} />
        <mesh geometry={SPHERE} material={hdr('#5cc8ff', 1.2, 0.3, true)} scale={0.28} />
        <group rotation={[f * 0.03, f * 0.02, 0]}>
          <mesh geometry={torus(0.36, 0.008, Math.PI * 2, 48)} material={hdr('#9fe3ff', 2.4, 0.9, true)} />
        </group>
        {/* the shield closes from two halves */}
        {shield > 0.01 ? (
          <group>
            {[0, 1, 2].map((k) => (
              <mesh key={k} geometry={torus(0.55, 0.012, Math.PI * 2 * shield, 64)} material={hdr(shield > 0.98 ? '#7cf0b0' : '#5cc8ff', 2.6, 0.95, true)} rotation={[k * 1.05, k * 0.6, f * 0.01]} />
            ))}
            <mesh geometry={SPHERE} material={hdr(shield > 0.98 ? '#7cf0b0' : '#5cc8ff', 0.6, 0.12 * shield, true)} scale={0.56} />
          </group>
        ) : null}
      </group>
      <LightShaft from={[CORE[0], 4.5, CORE[2]]} length={3.2} radius={0.9} color="#9fd8ff" opacity={0.08 + 0.05 * bright} />
      {/* central holo table: the city they are building */}
      <Globe f={f} clean={1} position={[0, 1.55, -0.6]} r={0.38} />
      {people ? (
        <>
          {eng([-2.6, 0, -1.55], Math.PI, 21)}
          {eng([2.1, 0, 0.6], Math.PI / 2, 22, SCIENTIST)}
          {eng([1.0, 0, -2.0], 0.9, 23, ENGINEER, 'touch')}
          {eng([-2.6, 0, 1.6], 2.4, 24, SCIENTIST, 'touch')}
          {eng([-4.6, 0, -3.1], Math.PI, 25, ENGINEER, 'type')}
        </>
      ) : null}
      <Particles frame={f} count={120} box={[[-6, 2.4, -5], [6, 4.4, -2.6]]} size={0.035} intensity={1.6} />
    </group>
  );
};

const camOf = (f: number, a: number, b: number, from: Cam, to: Cam, ease = (x: number) => x * (2 - x)): Cam => {
  const t = ramp(f, a, b, ease);
  return {pos: kfv(t, [[0, from.pos], [1, to.pos]], (x) => x), tgt: kfv(t, [[0, from.tgt], [1, to.tgt]], (x) => x), fov: from.fov + (to.fov - from.fov) * t};
};
const dist = (c: Cam) => Math.hypot(c.pos[0] - c.tgt[0], c.pos[1] - c.tgt[1], c.pos[2] - c.tgt[2]);

export const Scene6: React.FC<{frame: number}> = ({frame: f}) => {
  const c = CUTS6();
  const bright = ramp(f, c.reveal, c.end);
  const shield = ramp(f, c.safe + 8, c.reveal - 2);

  // the human by the central table; the emergency STOP on the console beside him
  const STOP: V3 = [-1.2, 0.95, 0.05];
  const reach = env(f, c.stop + 6, c.data - 4, 14, 16);
  let h = alive(at([-1.27, 0, 0.6], Math.PI - 0.2), f, 1);
  h = toward(h, {shR: [-1.05, 0.25, -0.05], elR: -0.45, wrR: [0.5, 0, 0], fistR: 0.1, pointR: 0}, reach);
  h = addPose(h, {head: [0.3 * reach - 0.05, 0.1 * Math.sin((f - c.stop) * 0.25) * env(f, c.stop + 40, c.data, 6, 6), 0]});
  h = toward(h, G.expand, env(f, c.reveal, c.end + 20, 10, 10) * 0.8);
  const hface = sface(f, {...mixFace(mixFace(CURIOUS, FOCUS, reach), HOPE, bright), lookY: -0.4 * reach}, 1);

  let ai = alive(aiAt([0.55, 0, 0.25], -2.6), f, 3);
  ai = toward(ai, {shL: [-1.15, -0.2, 0.1], elL: -0.4, wrL: [0.3, 0, 0], fistL: 0.2}, ramp(f, c.data, c.data + 10));
  const aif = aface(f, {eye: f > c.reveal ? 'happy' : 'calm', warmth: 1});

  let cam: Cam;
  let focus: number;
  if (f < c.data) {
    // close on the STOP lever, tilting up to his face as he pulls back
    cam = camOf(f, c.stop, c.data, {pos: [-0.7, 1.12, -0.6], tgt: [-1.21, 0.98, 0.15], fov: 42}, {pos: [-0.75, 1.3, -0.55], tgt: [-1.27, 1.25, 0.6], fov: 40});
    focus = dist(cam);
  } else if (f < c.safe) {
    // engineer studying the AI's data
    cam = camOf(f, c.data, c.safe, {pos: [-1.75, 1.42, -2.75], tgt: [-2.55, 1.32, -1.8], fov: 42}, {pos: [-1.95, 1.4, -2.55], tgt: [-2.58, 1.32, -1.8], fov: 40});
    focus = dist(cam);
  } else if (f < c.reveal) {
    // safety mechanism locking around the AI core
    cam = camOf(f, c.safe, c.reveal, {pos: [0.6, 1.4, -0.9], tgt: CORE, fov: 40}, {pos: [0.95, 1.35, -1.25], tgt: CORE, fov: 38});
    focus = dist(cam);
  } else {
    // pull back to reveal the whole lab
    cam = camOf(f, c.reveal, c.end + 10, {pos: [0.2, 1.5, 2.0], tgt: [0, 1.3, 0], fov: 44}, {pos: [1.8, 3.6, 7.2], tgt: [0, 1.0, -1.2], fov: 52}, (x) => x * x * (3 - 2 * x));
    focus = dist(cam) * 0.8;
  }
  return (
    <>
      <Lab f={f} bright={bright} shield={shield} />
      {/* emergency stop */}
      <group position={STOP}>
        <mesh geometry={roundBox(0.3, 0.12, 0.3, 0.03)} material={mat('#2a2f38', {rough: 0.4, metal: 0.6})} position={[0, -0.12, 0]} castShadow />
        <mesh geometry={CYL} material={mat('#c82020', {rough: 0.3, clearcoat: 1})} scale={[0.085, 0.06, 0.085]} position={[0, -0.03, 0]} castShadow />
        <mesh geometry={torus(0.12, 0.008, Math.PI * 2, 48)} material={hdr('#ff4040', 2.4)} rotation={[Math.PI / 2, 0, 0]} position={[0, -0.055, 0]} />
        <mesh geometry={CYL} material={mat('#3a4048', {metal: 0.7, rough: 0.3})} scale={[0.04, 0.8, 0.04]} position={[0, -0.6, 0]} />
      </group>
      {/* data panel the engineer studies */}
      <HoloPanel w={0.75} h={0.5} res={500} position={[-2.6, 1.42, -2.1]} rotation={[0, 0, 0]} draw={(g, Wd, Hd) => dataPanel(g, Wd, Hd, f / 30, ramp(f, c.data + 18, c.safe), BLUE)} drawKey={Math.floor(f / 2)} intensity={1.7} />
      <HoloPanel w={0.5} h={0.34} res={500} position={[-1.95, 1.3, -1.9]} rotation={[0, -0.4, 0]} draw={(g, Wd, Hd) => dataPanel(g, Wd, Hd, f / 30 + 2, 0, GREEN)} drawKey={Math.floor(f / 2)} intensity={1.4} />
      {f >= c.safe - 2 && f < c.reveal + 20 ? <HoloRing radius={0.75} frame={f} position={CORE} intensity={2.2 * env(f, c.safe, c.reveal + 20, 6, 10)} color="#7cf0b0" width={0.008} /> : null}
      <Stickman pose={h} face={hface} outfit={HERO} />
      <Android pose={ai} face={aif} />
      <CameraRig cam={cam} />
      <PostFX fx={{focus, bokeh: f < c.reveal ? 2.8 : 1.6, bloom: 1.1 + 0.2 * bright, threshold: 0.8, vignette: 0.55 - 0.15 * bright, exposure: 1 + 0.15 * bright}} />
    </>
  );
};

void CONFIDENT;
