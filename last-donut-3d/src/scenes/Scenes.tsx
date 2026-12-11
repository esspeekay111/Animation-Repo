// The six scenes of "Hank: The Last Donut". Each one returns the World for an absolute frame.
import React from 'react';
import {FlyingPapers, PaperFlight} from '../components/Props';
import {AI_CHAIR, AI_CHAIR_ROT, BOX_POS, BreakSet, DESK2, HallSet, LobbySet, OfficeSet, SWITCH} from '../components/Sets';
import {World} from '../components/World';
import {COWORKER_LOOK, CROWD_A, CROWD_B} from '../components/Humanoid';
import {camShake, easeIn, easeOut, env, headOf, humanFace, impact, kf, linear, offset, orbit, robotFace, Shot, shotCam, toward, wf, withTalk} from '../lib/anim';
import {addPose, mixPose, Pose, V3} from '../lib/rig';
import {mat, SPHERE_LO} from '../lib/geo';
import {cue, lerp, prog, SCENES} from '../timeline';
import {alive, chairSit, deskSit, G, headingTo, local, move, PELVIS_SIT, standAt, turn, typing} from './cast';
import {FREEZE_AT} from './beats';

// ================================================================== 1. the office: the rumour
const S1 = SCENES.s1;
const HSEAT: V3 = [0, 0, -0.52];
const HANK_STAND: V3 = [0, 0, -0.62];
const CW: V3 = [-0.68, 0, -0.38];
const CW_ROT = headingTo(CW, HSEAT) - 0.15;
const ONE = wf('c01', 'ONE');
const UP0 = cue('h01').from + 6;
const UP1 = UP0 + 13;
const WHISPER_L: Partial<Pose> = {shL: [-0.65, -0.55, 0.35], elL: -2.15, wrL: [0, 0, 0.3], fistL: 0.15, pointL: 0};
const SURPRISE: Partial<Pose> = {shL: [-0.55, 0, 0.85], elL: -1.7, shR: [-0.55, 0, -0.85], elR: -1.7, fistL: 0, fistR: 0};

const hank1 = (f: number) => {
  let p = alive(deskSit(HSEAT, 0), f, 1);
  p = addPose(p, typing(f, 1.6, kf(f, [[0, 1], [22, 1], [32, 0]])));
  const listen = env(f, 20, UP0 + 4, 10, 8);
  p = addPose(p, {neck: [0, -0.3 * listen, 0], head: [0.06 * listen, -0.32 * listen, 0.06 * listen], lean: 0.05 * listen});
  const jolt = kf(f, [[ONE - 2, 0], [ONE + 4, 1]]);
  p = addPose(p, {lean: -0.1 * jolt * (1 - prog(f, UP0, UP1)), head: [-0.08 * jolt, 0.3 * jolt * listen, 0]});
  p = toward(p, SURPRISE, env(f, ONE, cue('h01').from + 4, 4, 8));
  const up = prog(f, UP0, UP1);
  if (up > 0) {
    let st = alive(standAt(HANK_STAND, 0), f, 1);
    st = toward(st, G.fistsUp, 1);
    st = toward(st, G.fistPump, env(f, wf('h01', 'mine') - 3, S1.to + 20, 4, 6));
    p = mixPose(p, st, up);
    p = addPose(p, {pos: [0, 0.06 * Math.sin(Math.PI * up), 0]});
  }
  p = withTalk(p, 'hank', f, 1.3);
  const shock = kf(f, [[ONE - 1, 0], [ONE + 4, 1], [cue('h01').from, 1], [cue('h01').from + 10, 0.3]]);
  const determined = kf(f, [[cue('h01').from + 8, 0], [cue('h01').from + 16, 1]]);
  const face = humanFace('hank', f, 1, {
    wide: 0.9 * shock,
    brow: 0.9 * shock - 0.2 * determined,
    oh: shock > 0.5 && f < cue('h01').from ? 0.7 : 0,
    mouth: shock > 0.5 && f < cue('h01').from ? 0.35 : 0,
    angry: 0.55 * determined,
    smile: lerp(0.3, 0.6, determined) * (1 - shock * 0.6),
    lookX: -0.8 * listen * (1 - determined),
    lookY: 0.05,
  });
  return {pose: p, face};
};

const cw1 = (f: number) => {
  let p = alive(standAt(CW, CW_ROT), f, 4);
  const w = env(f, 8, cue('c01').end + 8, 8, 10);
  p = toward(p, WHISPER_L, w);
  p = addPose(p, {lean: 0.2 * w, neck: [0.18 * w, 0, 0], head: [0.1 * w, 0.1 * w, 0.1 * w]});
  p = withTalk(p, 'coworker', f, 0.5);
  const back = env(f, cue('h01').from + 4, S1.to + 30, 5, 6);
  p = addPose(p, {lean: -0.14 * back, head: [-0.12 * back, 0, 0]});
  p = toward(p, G.shrug, back * 0.6);
  const face = humanFace('coworker', f, 4, {smile: 0.45 * (1 - back), squint: 0.4 * (1 - back), brow: 0.2 + 0.7 * back, wide: 0.5 * back, oh: 0.45 * back, lookX: 0.25, lookY: -0.3 * w});
  return {pose: p, face, look: COWORKER_LOOK};
};

const desk2Worker = (f: number) => {
  const seat = local(DESK2.pos, DESK2.rot, [0, 0, -0.52]);
  let p = alive(deskSit(seat, DESK2.rot), f, 7);
  p = addPose(p, typing(f, 1.3, 1));
  const peek = env(f, cue('h01').from + 6, S1.to + 30, 8, 8);
  p = addPose(p, {neck: [0, 0.4 * peek, 0], head: [0, 0.35 * peek, 0]});
  return {pose: p, face: humanFace('hank', f, 7, {wide: 0.4 * peek, brow: 0.5 * peek, lookX: 0.7 * peek}), look: CROWD_B};
};

const HANK_HEAD = headOf([0, 0.56, -0.52]);
const SHOTS1: Shot[] = [
  {at: 0, a: orbit([-0.3, 1.42, -0.48], 0.06, 0.07, 2.75, 38), b: orbit([-0.3, 1.42, -0.48], 0.04, 0.06, 2.35, 38)},
  {at: ONE - 2, a: orbit(offset(HANK_HEAD, [0, -0.02, 0]), 0.1, 0.03, 1.2, 34), b: orbit(offset(HANK_HEAD, [0, -0.01, 0]), 0.08, 0.03, 0.92, 34), ease: easeOut},
  {at: cue('h01').from + 3, a: orbit([0, 1.3, -0.6], -0.22, -0.1, 2.5, 42), b: orbit([0, 1.6, -0.6], -0.25, -0.12, 2.15, 42)},
];

export const Scene1: React.FC<{frame: number}> = ({frame: f}) => (
  <World
    frame={f}
    set={<OfficeSet laptop={{mode: 'doc', t: f / 30}} t={f / 30} chairBack={prog(f, UP0, UP1 + 4)} />}
    hank={hank1(f)}
    others={[cw1(f), desk2Worker(f)]}
    cam={shotCam(f, SHOTS1, S1.to)}
  />
);

// ================================================================== 2. the elevator
const S2 = SCENES.s2;
const LIFT_STOP: V3 = [0.95, 0, -0.9];
const LIFT_FACE = headingTo(LIFT_STOP, [0, 0, -1.8]);
const CLOSE0 = cue('h02').from - 8;
const CLOSE1 = cue('h02').end + 4;
const TURN0 = CLOSE1 + 24;
const doorsOpen = (f: number) => kf(f, [[S2.from, 1], [CLOSE0, 1], [CLOSE1, 0]], linear);

const hank2 = (f: number) => {
  const arrive = cue('h02').from - 10;
  let p = move(f, [[S2.from, [3.1, 0, 2.6]], [arrive, LIFT_STOP]], standAt(LIFT_STOP, LIFT_FACE), {run: true, face: LIFT_FACE});
  if (f >= arrive) p = {...p, rotY: turn(f, arrive, arrive + 4, p.rotY, LIFT_FACE)};
  const reach = env(f, arrive - 4, CLOSE1 + 8, 4, 10);
  p = toward(p, G.reachR, reach);
  p = addPose(p, {lean: 0.12 * reach});
  const sad = kf(f, [[CLOSE1 + 4, 0], [CLOSE1 + 14, 1]]);
  p = toward(p, G.limp, sad);
  p = addPose(p, {lean: 0.06 * sad, neck: [0.25 * sad, 0, 0]});
  p = {...p, rotY: f > TURN0 ? turn(f, TURN0, TURN0 + 14, LIFT_FACE, 0.15) : p.rotY};
  p = withTalk(p, 'hank', f, 1.5);
  const face = humanFace('hank', f, 1, {
    wide: 0.7 * reach * (1 - sad),
    brow: 0.8 * reach * (1 - sad) - 0.6 * sad,
    angry: 0.25 * (1 - sad) * (f < arrive ? 1 : 0),
    smile: lerp(0.2, -0.6, sad),
    mouth: f < arrive ? 0.25 : 0,
    squint: f > TURN0 + 14 ? 0.35 : 0,
    blink: f > TURN0 + 22 && f < TURN0 + 34 ? 1 : 0,
  });
  return {pose: p, face};
};

const crowd = (f: number, who: 0 | 1) => {
  const base: V3 = who === 0 ? [-0.36, 0, -2.42] : [0.36, 0, -2.6];
  let p = alive(standAt(base, who === 0 ? 0.08 : -0.1), f, 10 + who);
  const closing = env(f, CLOSE0 - 6, S2.to, 6, 2);
  if (who === 0) {
    p = toward(p, {shR: [-0.3, 0, -2.0], elR: -1.3, fistR: 0}, closing);
    p = addPose(p, {elR: 0.25 * closing * Math.sin(f * 0.55)});
  } else p = toward(p, {shL: [-0.3, -0.95, 0.12], elL: -1.85, shR: [-0.3, 0.95, -0.12], elR: -1.85, fistL: 0.6, fistR: 0.6}, 1);
  return {pose: p, face: humanFace('hank', f, 10 + who, {smile: who === 0 ? 0.55 : 0.1, squint: who === 0 ? 0.5 : 0.25, lookX: who === 0 ? 0.2 : -0.2}), look: who === 0 ? CROWD_A : CROWD_B};
};

const LIFT_HEAD = headOf([LIFT_STOP[0], 0.94, LIFT_STOP[2]]);
const SHOTS2: Shot[] = [
  {at: S2.from, a: {pos: [1.2, 1.8, 5.6], tgt: [1.3, 1.05, 0.2], fov: 44}, b: {pos: [0.9, 1.7, 4.4], tgt: [0.45, 1.15, -1.0], fov: 42}, ease: linear},
  {at: CLOSE0 - 12, a: {pos: [-1.75, 1.55, -0.4], tgt: [0.3, 1.32, -1.25], fov: 42}, b: {pos: [-1.55, 1.55, -0.48], tgt: [0.3, 1.32, -1.25], fov: 41}},
  {at: TURN0 + 6, a: orbit(offset(LIFT_HEAD, [0, -0.05, 0]), 0.12, 0.03, 1.35, 34), b: orbit(offset(LIFT_HEAD, [0, -0.04, 0]), 0.12, 0.03, 1.15, 34)},
];

export const Scene2: React.FC<{frame: number}> = ({frame: f}) => (
  <World frame={f} set={<LobbySet open={doorsOpen(f)} cabLight={1} />} hank={hank2(f)} others={[crowd(f, 0), crowd(f, 1)]} cam={shotCam(f, SHOTS2, S2.to)} />
);

// ================================================================== 3. the printer
const S3 = SCENES.s3;
const JAM = S3.from + 18;
const STOP3: V3 = [1.0, 0, 0.5];
const STOP3_ROT = -1.0;
const DUCK0 = cue('h03').end + 2;
const DUCK1 = DUCK0 + 34;
const rnd = (i: number, k: number) => {
  const x = Math.sin(i * 127.1 + k * 311.7) * 43758.5453;
  return x - Math.floor(x);
};
const FLIGHTS: PaperFlight[] = Array.from({length: 46}, (_, i) => ({
  start: [-0.32 + (i % 5) * 0.16, 0.72, -0.64],
  vel: [(rnd(i, 1) - 0.5) * 3.2, 1.3 + rnd(i, 2) * 1.6, 1.3 + rnd(i, 3) * 1.6],
  spin: [(rnd(i, 4) - 0.5) * 9, (rnd(i, 5) - 0.5) * 9, (rnd(i, 6) - 0.5) * 9],
  t0: JAM + 6 + i * 2.6,
}));

const hank3 = (f: number) => {
  const toPrinter = STOP3_ROT;
  let p: Pose;
  if (f < DUCK0) {
    p = move(f, [[S3.from, [4.7, 0, 0.7]], [S3.from + 42, STOP3]], standAt(STOP3, toPrinter), {run: true, face: toPrinter});
    if (f > S3.from + 42) p = {...p, rotY: turn(f, S3.from + 42, S3.from + 50, -Math.PI / 2, toPrinter)};
  } else {
    p = move(f, [[DUCK0, STOP3], [DUCK1, [-1.8, 0, 0.62]], [DUCK1 + 40, [-5.2, 0, 0.9]]], standAt(STOP3, -Math.PI / 2), {run: true});
  }
  p = alive(p, f, 1, 0.6);
  const startle = env(f, JAM + 8, cue('h03').from, 4, 6);
  p = addPose(p, {lean: -0.12 * startle});
  p = toward(p, SURPRISE, startle * 0.7);
  p = toward(p, G.pointR, env(f, cue('h03').from - 4, cue('h03').end + 2, 4, 4));
  const duck = env(f, DUCK0 - 2, DUCK1 + 2, 6, 6);
  p = toward(p, G.shield, duck);
  p = addPose(p, {pos: [0, -0.22 * duck, 0], lean: 0.35 * duck, kneeL: 0.55 * duck, kneeR: 0.55 * duck, hipL: [-0.45 * duck, 0, 0], hipR: [-0.45 * duck, 0, 0]});
  p = withTalk(p, 'hank', f, 1.4);
  const face = humanFace('hank', f, 1, {
    wide: 0.8 * startle + 0.4 * duck,
    brow: 0.9 * startle,
    oh: startle > 0.5 ? 0.6 : 0,
    angry: 0.7 * env(f, cue('h03').from - 6, DUCK0 + 6, 4, 6),
    smile: -0.2,
    sweat: 0.9 * duck,
    squint: 0.5 * duck,
  });
  return {pose: p, face};
};

const SHOTS3: Shot[] = [
  {at: S3.from, a: {pos: [2.3, 1.7, 5.4], tgt: [1.1, 0.95, -0.3], fov: 46}, b: {pos: [2.0, 1.65, 4.8], tgt: [0.9, 1.0, -0.3], fov: 45}},
  {at: S3.from + 46, a: {pos: [-0.35, 1.5, 3.6], tgt: [0.6, 1.15, -0.1], fov: 42}, b: {pos: [-0.25, 1.5, 3.2], tgt: [0.62, 1.18, -0.1], fov: 41}},
  {at: DUCK0 - 2, a: {pos: [0.6, 1.35, 3.7], tgt: [0.4, 0.85, -0.1], fov: 46}, b: {pos: [-1.6, 1.35, 3.4], tgt: [-1.8, 0.85, 0.1], fov: 46}, ease: linear},
];

export const Scene3: React.FC<{frame: number}> = ({frame: f}) => {
  const jam = f >= JAM;
  const storm = env(f, JAM + 6, S3.to, 6, 6);
  const flicker = storm > 0.1 && (Math.floor(f / 3) * 7) % 5 === 1 ? 0.35 : 1;
  const cam = camShake(shotCam(f, SHOTS3, S3.to), impact(f, JAM, 0.02, 10));
  return (
    <World
      frame={f}
      set={<HallSet jam={jam} led={Math.floor(f / 5) % 2 === 0} flicker={flicker} shake={storm} />}
      hank={hank3(f)}
      props={<FlyingPapers flights={FLIGHTS} frame={f} floor={0.012} />}
      cam={cam}
    />
  );
};

// ================================================================== 4. the dark break room
const S4 = SCENES.s4;
const IN4: V3 = [1.82, 0, 0.98];
const CLICK = S4.from + 38;
const TABLE_SPOT: V3 = [0.66, 0, -0.28];
const LID0 = cue('h04').end + 8;
const LID1 = LID0 + 16;
const toBox = headingTo(TABLE_SPOT, BOX_POS);
const lampAt = (f: number) => (f < CLICK ? 0 : f < CLICK + 9 ? (Math.floor(f / 2) % 2 ? 0.45 : 1) : 1);

const hank4 = (f: number) => {
  const toSwitch = headingTo(IN4, SWITCH);
  const walk1 = CLICK + 40;
  let p: Pose;
  if (f < walk1) {
    p = move(f, [[S4.from, [3.1, 0, 0.66]], [S4.from + 24, IN4]], standAt(IN4, toSwitch), {face: toSwitch});
    if (f > S4.from + 24) p = {...p, rotY: f < CLICK + 4 ? turn(f, S4.from + 24, S4.from + 32, -Math.PI / 2, toSwitch) : turn(f, CLICK + 4, CLICK + 12, toSwitch, headingTo(IN4, BOX_POS))};
  } else {
    p = move(f, [[walk1, IN4], [walk1 + 24, TABLE_SPOT]], standAt(TABLE_SPOT, toBox), {face: toBox});
    if (f > walk1 + 24) p = {...p, rotY: turn(f, walk1 + 24, walk1 + 30, p.rotY, toBox)};
  }
  p = alive(p, f, 1);
  p = toward(p, {shR: [-1.35, 0, -0.35], elR: -0.5, fistR: 0.6, pointR: 1}, env(f, CLICK - 8, CLICK + 6, 6, 6));
  const awe = env(f, CLICK + 14, walk1 + 4, 6, 6);
  p = toward(p, {shL: [-0.55, -0.3, 0.3], elL: -2.2, shR: [-0.55, 0.3, -0.3], elR: -2.2, fistL: 0, fistR: 0}, awe);
  const lean = env(f, walk1 + 26, S4.to + 20, 10, 2);
  p = toward(p, G.handsTable, lean * (1 - env(f, LID0 - 4, S4.to + 20, 4, 2)));
  p = toward(p, G.liftR, env(f, LID0 - 4, S4.to + 20, 4, 2));
  p = addPose(p, {lean: 0.32 * lean, neck: [0.2 * lean, 0, 0]});
  p = withTalk(p, 'hank', f, 0.5);
  const blank = kf(f, [[LID1 + 2, 0], [LID1 + 10, 1]]);
  const face = humanFace('hank', f, 1, {
    wide: 0.8 * awe + 0.5 * blank,
    brow: 0.9 * awe + 0.3 * lean * (1 - blank),
    oh: 0.6 * awe,
    smile: lerp(0.2, 0.9, lean) * (1 - blank) - 0.1 * blank,
    squint: 0.55 * lean * (1 - blank),
    lookY: -0.6 * lean,
  });
  return {pose: p, face};
};

const SHOTS4: Shot[] = [
  {at: S4.from, a: {pos: [-1.1, 1.75, 2.9], tgt: [1.7, 1.15, 0.75], fov: 42}, b: {pos: [-0.9, 1.7, 2.7], tgt: [1.7, 1.15, 0.8], fov: 42}},
  {at: CLICK + 14, a: {pos: [0.5, 1.45, 0.05], tgt: [1.8, 1.55, 0.95], fov: 38}, b: {pos: [0.7, 1.47, 0.22], tgt: [1.8, 1.55, 0.95], fov: 37}},
  {at: CLICK + 40, a: {pos: [-1.05, 1.55, -1.35], tgt: [0.7, 0.95, 0.35], fov: 44}, b: {pos: [-0.95, 1.45, -1.25], tgt: [0.55, 0.95, 0.1], fov: 42}},
  {at: CLICK + 66, a: {pos: [-1.45, 1.38, -0.95], tgt: [0.45, 1.12, -0.3], fov: 38}, b: {pos: [-1.25, 1.36, -0.85], tgt: [0.45, 1.14, -0.3], fov: 37}},
  {at: LID1 + 2, a: {pos: [BOX_POS[0], BOX_POS[1] + 0.8, BOX_POS[2] + 0.34], tgt: [BOX_POS[0], BOX_POS[1] + 0.06, BOX_POS[2] - 0.02], fov: 32}, b: {pos: [BOX_POS[0], BOX_POS[1] + 0.68, BOX_POS[2] + 0.28], tgt: [BOX_POS[0], BOX_POS[1] + 0.06, BOX_POS[2] - 0.02], fov: 32}},
];

export const Scene4: React.FC<{frame: number}> = ({frame: f}) => {
  const lamp = lampAt(f);
  const glowAmt = kf(f, [[CLICK + 6, 0], [CLICK + 24, 1], [LID0 + 2, 1], [LID1 + 4, 0]]);
  return (
    <World
      frame={f}
      set={<BreakSet lamp={lamp} glowAmt={glowAmt} lid={kf(f, [[LID0, 0], [LID1, 1]], easeOut)} inside={f >= LID0} frame={f} />}
      hank={f >= LID1 + 2 ? undefined : hank4(f)}
      cam={shotCam(f, SHOTS4, S4.to)}
    />
  );
};

// ================================================================== 5. the AI, and 6. the faceplant
const S5 = SCENES.s5;
const S6 = SCENES.s6;
const AI_SEAT: V3 = local(AI_CHAIR, AI_CHAIR_ROT, [0, 0, -0.04]);
const AI_HEAD: V3 = local([AI_SEAT[0], PELVIS_SIT, AI_SEAT[2]], AI_CHAIR_ROT, [0, 0.77, 0.02]);
const toAi = headingTo(TABLE_SPOT, AI_SEAT);
const PLANT0 = S6.from + 12;
const PLANT1 = PLANT0 + 12;

const ai5 = (f: number) => {
  let p = chairSit(AI_SEAT, AI_CHAIR_ROT);
  p = alive(p, f, 3, 0.7);
  const wave = env(f, cue('a01').from - 6, wf('a01', 'hank') + 12, 6, 8) + env(f, PLANT1 + 8, 99999, 8, 2);
  p = toward(p, G.waveR, Math.min(1, wave));
  p = addPose(p, {elR: 0.35 * Math.min(1, wave) * Math.sin(f * 0.5), head: [0, 0, 0.08 * Math.sin(f * 0.12)]});
  const nod = env(f, wf('a02', 'correct') - 2, wf('a02', 'correct') + 14, 4, 6);
  p = addPose(p, {neck: [0.18 * nod, 0, 0]});
  p = withTalk(p, 'ai', f, 0.6);
  const deadpan = env(f, wf('a02', 'correct') - 2, wf('a02', 'very'), 2, 4);
  const face = robotFace(f, {eye: deadpan > 0.5 ? 'normal' : 'happy', glow: 1.2, lookX: 0.15, tilt: 0.1 * Math.sin(f * 0.08)});
  return {pose: p, face};
};

const crumbs = (() => {
  const chest = local([AI_SEAT[0], PELVIS_SIT, AI_SEAT[2]], AI_CHAIR_ROT, [0, 0.3, 0.17]);
  return Array.from({length: 9}, (_, i) => local(chest, AI_CHAIR_ROT, [(rnd(i, 7) - 0.5) * 0.2, (rnd(i, 8) - 0.5) * 0.16, 0.01 + rnd(i, 9) * 0.02]));
})();
const Crumbs: React.FC = () => (
  <group>
    {crumbs.map((c, i) => (
      <mesh key={i} geometry={SPHERE_LO} material={mat(i % 3 ? '#b8783a' : '#ff7aa8', {rough: 0.8})} scale={[0.012, 0.008, 0.01]} position={c} />
    ))}
  </group>
);

const hank5 = (f: number) => {
  let p = alive(standAt(TABLE_SPOT, toBox), f, 1);
  const t0 = cue('a01').from + 4;
  p = {...p, rotY: turn(f, t0, t0 + 14, toBox, toAi)};
  const yell = env(f, cue('h05').from - 5, cue('h05').end + 6, 4, 8);
  p = toward(p, G.pointR, yell);
  p = addPose(p, {lean: 0.14 * yell});
  const deflate = kf(f, [[cue('a02').end + 2, 0], [cue('a02').end + 16, 1]]);
  p = toward(p, G.limp, deflate);
  p = addPose(p, {neck: [0.18 * deflate, 0, 0], lean: 0.04 * deflate});
  // the faceplant (scene 6)
  const fall = prog(f, PLANT0, PLANT1, easeIn);
  if (fall > 0) {
    p = toward(p, G.splat, fall);
    const bounce = f > PLANT1 ? 0.06 * Math.exp(-(f - PLANT1) / 4) * Math.abs(Math.sin((f - PLANT1) * 0.9)) : 0;
    p = {...p, lean: lerp(p.lean, 1.48 - bounce, fall), pos: [p.pos[0], lerp(0.94, 0.17, fall) + bounce * 0.3, p.pos[2]]};
  }
  p = withTalk(p, 'hank', f, 1.6);
  const shocked = kf(f, [[t0 + 6, 0], [t0 + 14, 1]]);
  const angry = env(f, cue('h05').from - 6, cue('h05').end + 10, 4, 8);
  const face = humanFace('hank', f, 1, {
    wide: 0.8 * shocked * (1 - angry) * (1 - deflate),
    brow: 0.8 * shocked * (1 - angry) - 0.5 * deflate,
    angry: 0.95 * angry,
    oh: shocked > 0.5 && f < cue('h05').from - 6 ? 0.5 : 0,
    smile: -0.4 - 0.4 * deflate,
    blink: deflate > 0.5 ? 0.55 : 0,
    lookX: 0,
  });
  return {pose: p, face};
};

const HANK5_HEAD = headOf([TABLE_SPOT[0], 0.94, TABLE_SPOT[2]]);
const SHOTS5: Shot[] = [
  {at: S5.from, a: {pos: [-0.3, 1.42, 1.0], tgt: [BOX_POS[0], BOX_POS[1] + 0.12, BOX_POS[2]], fov: 38}, b: {pos: [-0.25, 1.45, 0.9], tgt: offset(AI_HEAD, [0, -0.12, 0]), fov: 30}},
  {at: cue('a01').from + 30, a: orbit(offset(AI_HEAD, [0, -0.22, 0]), AI_CHAIR_ROT + 0.18, 0.08, 2.0, 36), b: orbit(offset(AI_HEAD, [0, -0.2, 0]), AI_CHAIR_ROT + 0.14, 0.08, 1.75, 36)},
  {at: cue('h05').from - 8, a: orbit(offset(HANK5_HEAD, [0, -0.08, 0]), toAi - 0.45, 0.03, 1.55, 36), b: orbit(offset(HANK5_HEAD, [0, -0.06, 0]), toAi - 0.42, 0.03, 1.3, 36)},
  {at: cue('a02').from - 4, a: orbit(offset(AI_HEAD, [0, -0.08, 0]), AI_CHAIR_ROT - 0.12, 0.04, 1.3, 34), b: orbit(offset(AI_HEAD, [0, -0.06, 0]), AI_CHAIR_ROT - 0.12, 0.04, 1.1, 34)},
  {at: cue('a02').end + 4, a: {pos: [1.95, 1.85, 2.65], tgt: [-0.75, 0.95, -0.8], fov: 46}},
];
const SHOTS6: Shot[] = [
  {at: S6.from, a: {pos: [1.95, 1.85, 2.65], tgt: [-0.75, 0.9, -0.8], fov: 46}, b: {pos: [1.9, 1.85, 2.6], tgt: [-0.7, 0.8, -0.8], fov: 46}},
  {at: PLANT1 + 6, a: {pos: [1.9, 1.85, 2.6], tgt: [-0.7, 0.8, -0.8], fov: 46}, b: {pos: [0.9, 4.4, 2.0], tgt: [-0.55, 0.2, -0.65], fov: 46}},
];

const Room5: React.FC<{f: number}> = ({f}) => <BreakSet lamp={1} glowAmt={0} lid={1} inside frame={f} />;

export const Scene5: React.FC<{frame: number}> = ({frame: f}) => (
  <World frame={f} set={<Room5 f={f} />} hank={hank5(f)} ai={ai5(f)} props={<Crumbs />} cam={shotCam(f, SHOTS5, S5.to)} />
);

export const Scene6: React.FC<{frame: number}> = ({frame: f}) => {
  const cam = camShake(shotCam(f, SHOTS6, FREEZE_AT + 1), impact(f, PLANT1, 0.035, 12));
  return <World frame={f} set={<Room5 f={f} />} hank={hank5(f)} ai={ai5(f)} props={<Crumbs />} cam={cam} />;
};
