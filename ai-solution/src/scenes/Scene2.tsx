// SCENE 2 — "They worry that AI will take away their jobs, make humans more dangerous,
// and eventually become a threat to humanity itself."
// Three fast vignettes: (A) an office worker watches his tasks fly to a faster AI and his
// desk empties; (B) a reckless user spreads corrupted AI code across a wall of screens in
// a dark industrial room; (C) a giant AI towers over a flickering city as people look up.
import React from 'react';
import {Android} from '../components/Android';
import {City} from '../components/City';
import {CameraRig} from '../components/CameraRig';
import {HoloPanel, LightShaft, Particles} from '../components/Holo';
import {PostFX} from '../components/PostFX';
import {Chair, Console, Desk, Monitor, Papers, Plant, Room, ServerRack} from '../components/Sets';
import {ANXIOUS, CROWD, FEAR, RECKLESS, Stickman, WORKER, FACE} from '../components/Stickman';
import {env, hash, kf, kfv, noise, ramp, toward} from '../lib/anim';
import {BLUE, GREEN, malware, taskBoard, frame as holoFrame} from '../lib/holoArt';
import {hdr, mat, roundBox} from '../lib/geo';
import {addPose, V3} from '../lib/rig';
import {SCENES, W} from '../timeline';
import {aface, aiAt, alive, at, G, mixFace, sface, sitAt, typing} from './cast';

const S2 = SCENES.s2;
export const CUT_B = () => W(2, 'make') - 3;
export const CUT_C = () => W(2, 'and') - 3;

// ------------------------------------------------------------------ A: jobs
const Jobs: React.FC<{f: number}> = ({f}) => {
  const a = S2.from;
  const b = CUT_B();
  const L = b - a;
  const fly0 = a + L * 0.18;
  const empty = ramp(f, a + L * 0.62, a + L * 0.75);
  // hero at his desk (left), the AI at the next desk (right)
  const heroSeat: V3 = [-0.55, 0, -0.45];
  let p = alive(sitAt(heroSeat, 0), f, 1);
  p = toward(p, G.type, 1 - empty);
  p = {...p, ...{}};
  p = addPose(p, typing(f, 0.6, 1 - empty));
  p = toward(p, {shL: [-0.7, 0.2, 0.35], elL: -1.2, shR: [-0.7, -0.2, -0.35], elR: -1.2, fistL: 0, fistR: 0}, empty);
  const look = env(f, a + L * 0.4, b + 10, 6, 4);
  p = addPose(p, {head: [0.38 * empty, 0.5 * look * (1 - empty), 0], neck: [0, 0.3 * look * (1 - empty), 0]});
  const face = sface(f, {...mixFace({...FACE, brow: 0.1}, ANXIOUS, Math.max(look * 0.6, empty)), lookX: look * (1 - empty) * 0.9, lookY: -0.8 * empty});

  const aiSeat: V3 = [0.95, 0, -2.05];
  let ai = {...aiAt(aiSeat, -0.25), pos: [aiSeat[0], 0.5, aiSeat[2]] as V3, hipL: [-1.5, 0, 0.06] as V3, kneeL: 1.5, hipR: [-1.5, 0, -0.06] as V3, kneeR: 1.5};
  ai = toward(ai, {shL: [-0.65, -0.1, 0.1], elL: -1.15, wrL: [0.3, 0, 0], shR: [-0.65, 0.1, -0.1], elR: -1.15, wrR: [0.3, 0, 0]}, 1);
  ai = addPose(ai, typing(f, 3.4, 1));
  const aiFace = aface(f, {eye: 'focus', warmth: 0.45});

  // task cards flying from the human's desk to the AI's board
  const cards = Array.from({length: 5}).map((_, i) => {
    const t0 = fly0 + i * (L * 0.08);
    const t = ramp(f, t0, t0 + 14);
    const from: V3 = [-0.55 + (i - 2) * 0.08, 1.08 + i * 0.03, -0.05];
    const to: V3 = [1.2, 1.7 + (i % 3) * 0.12, -2.25];
    const arc = Math.sin(t * Math.PI) * 0.35;
    const pos: V3 = [from[0] + (to[0] - from[0]) * t, from[1] + (to[1] - from[1]) * t + arc, from[2] + (to[2] - from[2]) * t];
    return t <= 0 || t >= 1 ? null : (
      <mesh key={i} geometry={roundBox(0.16, 0.1, 0.005, 0.01)} material={hdr('#5cc8ff', 2.2, 0.9, true)} position={pos} rotation={[0, -0.2, t * 0.6]} />
    );
  });
  const done = kf(f, [[fly0, 0], [b, 5]], (x) => x);
  const papersLeft = Math.round(kf(f, [[fly0, 8], [a + L * 0.62, 0]], (x) => x));

  const cam = {
    pos: kfv(f, [[a, [-1.25, 1.55, 2.4]], [a + L * 0.6, [-0.95, 1.4, 1.8]], [b, [-0.3, 1.2, 1.15]]]),
    tgt: kfv(f, [[a, [0.15, 1.15, -0.95]], [a + L * 0.6, [-0.1, 1.12, -0.8]], [b, [-0.55, 1.05, -0.45]]]),
    fov: 40,
  };
  return (
    <>
      <Room w={8} d={7} h={3.2} floor="#c9cdd3" wall="#e9ecef" ceilingLights={1.2} stripColor="#9fd8ff" stripI={1.2} backWindow />
      <hemisphereLight args={['#f2f6ff', '#9aa3ad', 0.7]} />
      <directionalLight position={[-3, 5, 4]} intensity={1.6} color="#ffffff" castShadow shadow-mapSize={[1024, 1024]} />
      <pointLight position={[1, 2.2, 0]} intensity={4} distance={5} color="#7cc8ff" />
      <Desk position={[-0.55, 0, 0]}>
        <Papers position={[0.3, 0, 0.12]} n={papersLeft} />
      </Desk>
      <Desk position={[0.95, 0, -1.6]} rotation={[0, -0.25, 0]} />
      {/* the human's task screen: fades out as his work moves to the AI */}
      {empty < 0.98 ? (
        <HoloPanel w={0.55} h={0.4} res={500} position={[-1.05, 1.08, 0.05]} rotation={[-0.2, 0.75, 0]} draw={(g, Wd, Hd) => taskBoard(g, Wd, Hd, f / 30, 0)} drawKey={Math.floor(f / 3)} intensity={1.6 * (1 - empty)} />
      ) : null}
      <Chair position={[-0.55, 0, -0.58]} />
      {/* the AI's floating task board */}
      <HoloPanel w={0.9} h={0.7} res={500} position={[1.25, 1.75, -2.35]} rotation={[0, -0.35, 0]} draw={(g, Wd, Hd) => taskBoard(g, Wd, Hd, f / 30, done)} drawKey={Math.floor(f / 2)} intensity={1.7} />
      <HoloPanel w={0.5} h={0.4} res={500} position={[1.8, 1.25, -2.1]} rotation={[0, -0.6, 0]} draw={(g, Wd, Hd) => taskBoard(g, Wd, Hd, f / 30 + 1, Math.min(5, done + 2), GREEN)} drawKey={Math.floor(f / 2)} intensity={1.5} />
      {cards}
      <Plant position={[-2.6, 0, -2.6]} s={1.3} />
      <Stickman pose={p} face={face} outfit={WORKER} />
      <Android pose={ai} face={aiFace} />
      <CameraRig cam={cam} />
      <PostFX fx={{focus: Math.hypot(cam.pos[0] - cam.tgt[0], cam.pos[1] - cam.tgt[1], cam.pos[2] - cam.tgt[2]), bokeh: 2.5, bloom: 1.0, threshold: 0.9, vignette: 0.5}} />
    </>
  );
};

// ------------------------------------------------------------------ B: dangerous misuse
const Misuse: React.FC<{f: number}> = ({f}) => {
  const a = CUT_B();
  const b = CUT_C();
  const spread = ramp(f, a - 10, b + 6, (x) => x);
  const alarm = 0.5 + 0.5 * Math.sin(f * 0.5);
  let p = alive(at([0, 0, 0], Math.PI), f, 2);
  p = toward(p, G.console, 1);
  p = addPose(p, typing(f, 2.5, 1.6));
  const swipe = env(f, a + 8, a + 26, 5, 8);
  p = toward(p, {shR: [-1.9, 0.2, -0.5], elR: -0.4, fistR: 0.2}, swipe);
  p = addPose(p, {lean: 0.12, head: [0.05, 0, 0]});
  const screens: [number, number][] = [];
  for (let r = 0; r < 2; r++) for (let c = 0; c < 3; c++) screens.push([c, r]);
  const shake: V3 = [noise(f * 0.9, 1) * 0.03, noise(f * 1.1, 2) * 0.03, 0];
  const cam = {
    pos: kfv(f, [[a, [0.4, 1.3, 1.9]], [b, [0.3, 1.35, 1.25]]]).map((v, i) => v + shake[i]) as V3,
    tgt: kfv(f, [[a, [0.0, 1.55, -2.5]], [b, [0.0, 1.6, -2.5]]]),
    fov: 46,
    roll: -0.12,
  };
  return (
    <>
      <Room w={9} d={8} h={4.2} floor="#101317" wall="#14181e" ceilingLights={0} floorRough={0.25} stripColor="#ff3b3b" stripI={1.5 + alarm} />
      <hemisphereLight args={['#3a1418', '#050304', 0.35]} />
      <pointLight position={[0, 2.5, -2.2]} intensity={10 + 18 * spread} distance={9} color="#ff3a3a" />
      <pointLight position={[2.5, 3.6, 1]} intensity={8 * alarm} distance={8} color="#ff2020" />
      <spotLight position={[2.2, 3.2, 1.8]} angle={0.45} penumbra={0.6} intensity={45} distance={10} color="#c9d8ee" />
      <pointLight position={[-0.6, 1.6, -1.2]} intensity={6} distance={3} color="#ff5050" />
      {[-3.2, 3.2].map((x, i) => (
        <group key={x} position={[x, 3.8, -1]} rotation={[0, (f / 30) * 4 + i * Math.PI, 0]}>
          <mesh geometry={roundBox(0.25, 0.18, 0.25, 0.05)} material={hdr('#ff3030', 2 + 2 * alarm)} />
          <LightShaft from={[0, 0, 0]} length={4} radius={1.2} color="#ff3a3a" opacity={0.12} tilt={[1.1, 0, 0]} />
        </group>
      ))}
      {screens.map(([c, r]) => (
        <group key={`${c}_${r}`} position={[(c - 1) * 1.55, 1.25 + r * 1.05, -3.1]}>
          <mesh geometry={roundBox(1.5, 1.0, 0.06, 0.02)} material={mat('#0b0d11', {rough: 0.3, metal: 0.5})} />
          <HoloPanel w={1.42} h={0.92} res={300} position={[0, 0, 0.04]} draw={(g, Wd, Hd) => malware(g, Wd, Hd, f / 30 + c + r * 3, Math.max(0, spread * 1.6 - (c + r * 0.5) * 0.25))} drawKey={Math.floor(f / 2)} intensity={1.8} />
        </group>
      ))}
      <ServerRack position={[-3.6, 0, -2.4]} frame={f} color="#ff4040" />
      <ServerRack position={[3.6, 0, -2.4]} frame={f} color="#ff4040" seed={3} />
      {/* pipes */}
      {[0.6, 1.0].map((y) => (
        <mesh key={y} geometry={roundBox(9, 0.14, 0.14, 0.06)} material={mat('#2a3038', {metal: 0.8, rough: 0.35})} position={[0, 3.6 + y * 0.3, -3.7]} />
      ))}
      <Console position={[0, 0, -0.45]} rotation={[0, Math.PI, 0]} glowColor="#ff4d4d" glowI={1.5 + spread} />
      {/* corrupted AI hologram above the console */}
      <HoloPanel w={0.8} h={0.8} res={300} position={[0, 1.75, -0.9]} draw={(g, Wd, Hd) => { holoFrame(g, Wd, Hd, [255, 70, 70], f / 30, 0.1); malware(g, Wd, Hd, f / 30, spread); }} drawKey={Math.floor(f / 2)} intensity={1.6} />
      <Particles frame={f} count={90} box={[[-1.5, 0.2, -3], [1.5, 3.5, -1.5]]} color="#ff8a3a" intensity={4} size={0.04} rise={-1.5} seed={5} />
      <Stickman pose={p} face={sface(f, {brow: -0.4, squint: 0.4, smile: -0.2}, 2)} outfit={RECKLESS} />
      <CameraRig cam={cam} />
      <PostFX fx={{focus: 1.7, bokeh: 3, bloom: 1.6, threshold: 0.7, vignette: 0.7, grain: 0.1}} />
    </>
  );
};

// ------------------------------------------------------------------ C: threat to humanity
const Threat: React.FC<{f: number}> = ({f}) => {
  const a = CUT_C();
  const b = S2.to;
  const giantScale = 58;
  const g = aiAt([0, 0, -165], 0);
  const giant = {...g, pos: [0, g.pos[1] * giantScale, -165] as V3, head: [0.25, 0, 0] as V3, shL: [0.1, 0, 0.25] as V3, shR: [0.1, 0, -0.25] as V3};
  const people = Array.from({length: 15}).map((_, i) => {
    const h = (k: number) => hash(i * 13.7 + k);
    const x = (h(1) - 0.5) * 9;
    const z = 3 - h(2) * 9;
    let p = alive(at([x, 0, z], Math.PI + (h(3) - 0.5) * 0.6), f, i + 3);
    p = addPose(p, {head: [-0.55, 0, 0], neck: [-0.2, 0, 0]});
    if (i % 4 === 0) p = toward(p, {shR: [-2.6, 0, -0.2], elR: -0.1, fistR: 1, pointR: 1}, 1);
    else if (i % 4 === 1) p = toward(p, G.defend, 0.6);
    p = {...p, pos: [p.pos[0], p.pos[1], p.pos[2] + kf(f, [[a, 0], [b, 0.35 + h(4) * 0.4]])]};
    return <Stickman key={i} pose={p} face={sface(f, {...FEAR, lookY: 1}, i + 4)} outfit={CROWD} />;
  });
  const cam = {
    pos: kfv(f, [[a, [1.2, 0.55, 9.5]], [b, [0.8, 0.7, 7.2]]]),
    tgt: kfv(f, [[a, [0, 34, -60]], [b, [0, 37, -60]]]),
    fov: 54,
  };
  return (
    <>
      <City frame={f} day={0} skyA="threat" skyB="day" threat={1} flicker={0.85} fogNear={12} fogFar={210} seed={7} />
      <hemisphereLight args={['#5a2030', '#050305', 0.4]} />
      <directionalLight position={[0, 60, -120]} intensity={1.2} color="#ff9a9a" />
      <pointLight position={[0, 90, -110]} intensity={1600} distance={220} decay={2} color="#cfe9ff" />
      <spotLight position={[0, 6, 12]} angle={0.6} penumbra={0.8} intensity={40} distance={30} color="#ffb4b4" />
      {people}
      <Android pose={giant} face={aface(f, {eye: 'cold', warmth: 0.1, glow: 1.3})} scale={giantScale} />
      <Particles frame={f} count={200} box={[[-10, 0, -40], [10, 25, 10]]} color="#ffb0a0" intensity={1.6} size={0.12} rise={0.25} />
      <CameraRig cam={cam} />
      <PostFX fx={{focus: 4.5, bokeh: 1.4, bloom: 1.4, threshold: 0.75, vignette: 0.7, grain: 0.08}} />
    </>
  );
};

export const Scene2: React.FC<{frame: number}> = ({frame: f}) => {
  if (f < CUT_B()) return <Jobs f={f} />;
  if (f < CUT_C()) return <Misuse f={f} />;
  return <Threat f={f} />;
};

void BLUE;
