// SCENE 4 — Hank's last question. At the exit Hank turns back: "WAIT!" Suspense
// lighting as he asks about the hospital incident. The AI searches, but it has no
// access to the internal incident records ("INSUFFICIENT INFORMATION"). Hank casts the
// fictional incident dashboard to the big screen and walks through what he did;
// the lights come back up.
import React from 'react';
import {World} from '../components/World';
import {
  Cam,
  env,
  headOf,
  humanFace,
  kf,
  offset,
  orbit,
  robotFace,
  Shot,
  shotCam,
  toward,
  wf,
  withTalk,
} from '../lib/anim';
import {glow, mat, roundBox} from '../lib/geo';
import {AI_DESK, DESK_TOP, deskToWorld, EVAL_SPOT} from '../lib/layout';
import {addPose, Pose} from '../lib/rig';
import {clamp, cue, SCENES} from '../timeline';
import {
  AI_SEAT,
  aiDesk,
  alive,
  AT_EXIT,
  EVAL_NEAR,
  evalStand,
  EXIT_START,
  G,
  HANK_STAGE,
  headingTo,
  mixMood,
  MOOD_DAY,
  MOOD_FIRED,
  MOOD_SUSPENSE,
  PELVIS_STAND,
  standAt,
  turn,
  walk,
} from './cast';

const S = SCENES.s4;
const WP: [number, number, number] = [-2.3, 0, -0.95];
const ARRIVE = 818;
const TO_AI = headingTo(HANK_STAGE, [AI_SEAT[0], 0, AI_SEAT[2]]);
const TO_EVAL = headingTo(HANK_STAGE, EVAL_SPOT);
const TO_SCREEN = headingTo(HANK_STAGE, [0, 0, -4.48]);
const EXIT_FACE = headingTo(AT_EXIT, EVAL_SPOT);
const TO_SIDE = headingTo(HANK_STAGE, [0.95, 0, -1.95]);
const TO_NEAR = headingTo(HANK_STAGE, EVAL_NEAR);
const CAST = wf('h06', 'exactly') + 22; // the dashboard appears on the big screen
const LIGHTS_UP = wf('h06', 'alerts');
const EVAL_WALK = [wf('h07', 'while'), cue('h07').end - 6];
const EVAL_SIDE: [number, number, number] = [0.95, 0, -1.95];
const STEP_ASIDE = [CAST + 6, CAST + 30];
const EVAL_TO_HANK = headingTo(EVAL_NEAR, HANK_STAGE);

const FIST_PUMP: Partial<Pose> = {shR: [-0.55, 0, -0.35], elR: -2.2, wrR: [0, 0, 0], fistR: 1, pointR: 0};
const THUMB_BACK: Partial<Pose> = {shR: [0.35, 0, -1.2], elR: -1.1, wrR: [0, 0, 0], fistR: 1, pointR: 0};
const PHONE_R: Partial<Pose> = {shR: [-0.75, 0.1, -0.15], elR: -1.3, wrR: [0.2, 0, 0], fistR: 0.6, pointR: 0};

const hankHeading = (f: number) => {
  if (f < ARRIVE) return 0; // walk() derives heading from motion
  let h = turn(f, ARRIVE, ARRIVE + 10, 1.37, TO_EVAL);
  h = turn(f, wf('h05', 'what') - 2, wf('h05', 'what') + 12, h, TO_AI);
  h = turn(f, CAST - 14, CAST + 2, h, TO_SCREEN);
  h = turn(f, wf('h06', 'verified'), wf('h06', 'verified') + 14, h, TO_SIDE);
  h = turn(f, EVAL_WALK[1] - 24, EVAL_WALK[1] + 2, h, TO_NEAR);
  return h;
};

export const hankPose = (f: number): Pose => {
  const base = standAt(HANK_STAGE, 0);
  let p: Pose;
  if (f < 700) {
    p = walk(f, [[616, EXIT_START], [643, AT_EXIT]], base);
    if (f >= 641) p = {...p, rotY: turn(f, 643, 653, -1.75, EXIT_FACE)};
  } else if (f < ARRIVE) {
    p = walk(f, [[700, AT_EXIT], [768, WP], [ARRIVE, HANK_STAGE]], base);
  } else {
    p = {...base, rotY: hankHeading(f)};
  }
  p = alive(p, f, 1);
  // dejected walk to the door
  p = addPose(p, {head: [0.25 * kf(f, [[630, 1], [643, 1], [650, 0]]), 0, 0], lean: 0.06 * kf(f, [[630, 1], [643, 1], [650, 0]])});
  // "WAIT! One last question!"
  p = toward(p, G.waitR, env(f, cue('h04').from - 2, cue('e06').end, 4, 10));
  // arms crossed while the AI struggles
  p = toward(p, G.crossed, env(f, cue('a04').from + 6, cue('h06').from + 2, 10, 4));
  // "Exactly!" finger up, then the phone to cast the dashboard
  p = toward(p, G.waitR, env(f, cue('h06').from - 2, CAST - 10, 3, 6));
  p = toward(p, PHONE_R, env(f, CAST - 12, wf('h06', 'verified'), 6, 10));
  p = toward(p, G.presentL, env(f, wf('h06', 'identified'), wf('h06', 'verified') + 4, 8, 10));
  p = toward(p, {...G.crossed}, env(f, LIGHTS_UP + 4, cue('h07').from, 10, 4));
  // "Yes! While AI was calculating salaries, I was protecting the client!"
  p = toward(p, FIST_PUMP, env(f, cue('h07').from - 3, wf('h07', 'while') + 2, 4, 6));
  p = toward(p, THUMB_BACK, env(f, wf('h07', 'ai') - 6, wf('h07', 'i') - 4, 6, 6));
  p = addPose(p, {neck: [0, -0.45 * env(f, wf('h07', 'ai') - 6, wf('h07', 'salaries'), 6, 8), 0]});
  p = toward(p, G.chestR, env(f, wf('h07', 'i') - 3, wf('h07', 'client') - 2, 4, 5));
  p = toward(p, G.pointR, env(f, wf('h07', 'client') - 3, S.to + 10, 4, 6));
  p = withTalk(p, 'hank', f, 1.2);
  return p;
};

const hank = (f: number) => {
  const p = hankPose(f);
  const confident = kf(f, [[cue('h06').from - 4, 0], [cue('h06').from + 4, 1]]);
  const face = humanFace('hank', f, 1, {
    smile: kf(f, [[630, -0.6], [645, -0.6], [650, 0], [700, -0.1], [cue('a05').end, 0.1], [cue('h06').from, 0.65]]),
    brow: kf(f, [[640, -0.6], [646, 0.8], [690, 0.2], [710, -0.2], [cue('h06').from, 0.4]]),
    angry: env(f, 705, cue('h05').end, 20, 10) * 0.35,
    squint: env(f, cue('a05').from, cue('h06').from + 6, 10, 6) * 0.45 + confident * 0.15,
    lookY: f < 650 ? -0.6 : 0,
    lookX: f > cue('h06').end && f < cue('h07').from ? -0.3 : 0,
  });
  const phone =
    env(f, CAST - 12, wf('h06', 'verified'), 1, 1) > 0 ? (
      <group rotation={[-0.4, 0, 0]} position={[0, -0.02, 0.02]}>
        <mesh geometry={roundBox(0.075, 0.15, 0.01, 0.008)} material={mat('#15181f', {rough: 0.3, metal: 0.5})} />
        <mesh geometry={roundBox(0.066, 0.136, 0.002, 0.006)} material={glow('#5cc8ff', 0.9)} position={[0, 0, 0.0055]} />
      </group>
    ) : undefined;
  return {pose: p, face, holdR: phone};
};

const ai = (f: number) => {
  let p = aiDesk();
  // follows Hank with its head
  const hp = hankPose(f).pos;
  const rel = headingTo([AI_SEAT[0], 0, AI_SEAT[2]], hp) - AI_DESK.rot;
  let r = rel;
  while (r > Math.PI) r -= Math.PI * 2;
  while (r < -Math.PI) r += Math.PI * 2;
  const follow = f < cue('a04').from - 4 || f > cue('a05').end + 4 ? 1 : 0.35;
  const yaw = Math.max(-1.4, Math.min(1.4, r)) * follow;
  p = addPose(p, {chest: [0, yaw * 0.3, 0], neck: [0, yaw * 0.3, 0], head: [0, yaw * 0.4, 0]});
  // processing: looks down at its laptop
  const proc = env(f, cue('a04').from - 4, wf('a05', 'records') + 4, 6, 8);
  p = addPose(p, {head: [0.3 * proc, 0, 0], neck: [0.12 * proc, 0, 0]});
  p = addPose(p, {elL: 0.08 * Math.sin(f * 4) * proc, elR: 0.08 * Math.sin(f * 4 + 2) * proc});
  // embarrassed when Hank mentions "calculating salaries"
  const shame = env(f, wf('h07', 'calculating'), wf('h07', 'client'), 6, 10);
  p = addPose(p, {head: [0.28 * shame, 0, 0], chest: [0.1 * shame, 0, 0]});
  p = withTalk(p, 'ai', f, 0.5);
  const eye =
    f >= cue('a04').from - 2 && f < cue('a05').from - 2
      ? 'loading'
      : f >= wf('a05', 'records') && f < cue('h06').from + 10
        ? 'confused'
        : f >= cue('a05').from - 2 && f < wf('a05', 'records')
          ? 'normal'
          : f > 705 && f < cue('a04').from
            ? 'scan'
            : 'normal';
  const face = robotFace(f, {
    eye,
    tilt: 0.28 * env(f, wf('a05', 'insufficient') - 6, cue('h06').from + 12, 6, 8),
    question: env(f, wf('a05', 'insufficient'), cue('h06').from + 10, 5, 6),
    glow: 1.2 - 0.45 * shame + 0.3 * proc,
    lookY: -0.7 * shame - 0.4 * proc,
  });
  return {pose: p, face};
};

const EVAL_TO_SCREEN = headingTo(EVAL_SIDE, [0, 0, -4.48]);
const SIDE_TO_HANK = headingTo(EVAL_SIDE, HANK_STAGE);

const evaluator = (f: number) => {
  let p: Pose;
  if (f < STEP_ASIDE[0]) {
    p = evalStand();
  } else if (f < EVAL_WALK[0]) {
    p = walk(f, [[STEP_ASIDE[0], EVAL_SPOT], [STEP_ASIDE[1], EVAL_SIDE]], evalStand(), {face: EVAL_TO_SCREEN});
    if (f >= STEP_ASIDE[1] - 3) p = {...p, rotY: turn(f, STEP_ASIDE[1] - 3, STEP_ASIDE[1] + 8, p.rotY, EVAL_TO_SCREEN)};
    if (f >= LIGHTS_UP - 6) p = {...p, rotY: turn(f, LIGHTS_UP - 6, LIGHTS_UP + 12, EVAL_TO_SCREEN, SIDE_TO_HANK)};
  } else {
    p = walk(f, [[EVAL_WALK[0], EVAL_SIDE], [EVAL_WALK[1], EVAL_NEAR]], {...evalStand(), rotY: EVAL_TO_HANK}, {face: EVAL_TO_HANK});
    if (f > EVAL_WALK[1] - 2) p = {...p, rotY: turn(f, EVAL_WALK[1] - 2, EVAL_WALK[1] + 6, p.rotY, EVAL_TO_HANK)};
  }
  p = alive(p, f, 2);
  p = toward(p, G.crossed, kf(f, [[S.from, 1], [cue('e07').from - 4, 1], [cue('e07').from + 4, 0]]));
  p = toward(p, G.shrug, env(f, cue('e07').from - 2, cue('e07').end + 10, 4, 10));
  // watches Hank / the AI with the head
  const hp = hankPose(f).pos;
  let rel = headingTo([p.pos[0], 0, p.pos[2]], hp) - p.rotY;
  while (rel > Math.PI) rel -= Math.PI * 2;
  while (rel < -Math.PI) rel += Math.PI * 2;
  const onAi = env(f, cue('a04').from - 4, cue('a05').end + 4, 8, 8);
  const lookAt = Math.max(-1.3, Math.min(1.3, rel)) * (1 - onAi) + 0.45 * onAi;
  const screenTime = env(f, STEP_ASIDE[1] - 4, LIGHTS_UP + 6, 8, 10);
  p = addPose(p, {chest: [0, lookAt * 0.35 * (1 - screenTime), 0], head: [-0.15 * screenTime, lookAt * 0.45 * (1 - screenTime), 0]});
  p = withTalk(p, 'evaluator', f, 1);
  const face = humanFace('evaluator', f, 2, {
    smile: kf(f, [[S.from, -0.25], [LIGHTS_UP, -0.1], [cue('e07').from, 0.1]]),
    angry: kf(f, [[S.from, 0.4], [700, 0.25], [cue('a05').end, 0.1], [LIGHTS_UP, 0]]),
    brow: Math.max(env(f, cue('e06').from - 2, cue('e06').end + 6, 4, 8) * 0.5, env(f, cue('e07').from - 2, cue('e07').end + 14, 3, 10) * 1),
    wide: env(f, cue('e07').from - 2, cue('e07').end + 14, 3, 10) * 0.6,
    oh: env(f, cue('e07').end - 6, cue('e07').end + 14, 3, 8) * 0.6,
    squint: 0.25 * (1 - env(f, cue('e07').from - 2, cue('e07').end + 14, 3, 10)),
    lookY: screenTime * 0.4,
  });
  return {pose: p, face};
};

// ------------------------------------------------------------------ cameras
const EVAL_HEAD = headOf([EVAL_SPOT[0], PELVIS_STAND, EVAL_SPOT[2]]);
const AI_HEAD = headOf([AI_SEAT[0], 0.56, AI_SEAT[2]], 0, 0.76);
const STAGE_HEAD = headOf([HANK_STAGE[0], PELVIS_STAND, HANK_STAGE[2]]);
const SIDE_HEAD = headOf([EVAL_SIDE[0], PELVIS_STAND, EVAL_SIDE[2]]);
const AR = AI_DESK.rot;
const LAPTOP_SCREEN = deskToWorld(AI_DESK, [0.05, DESK_TOP + 0.13, 0.09]);
const POV = deskToWorld(AI_DESK, [0.05, 1.1, -0.38]);
const POV2 = deskToWorld(AI_DESK, [0.05, 1.07, -0.3]);

export const SHOTS4: Shot[] = [
  // at the exit door; he turns back: "WAIT!"
  {at: S.from, a: {pos: [-2.35, 1.58, -0.5], tgt: [-4.3, 1.4, 0.95], fov: 44}, b: {pos: [-2.95, 1.62, -0.1], tgt: [-4.45, 1.5, 0.95], fov: 42}},
  // "Go ahead." — arms crossed
  {at: cue('e06').from - 2, a: orbit(offset(EVAL_HEAD, [0, -0.08, 0]), -0.8, -0.02, 1.55, 38), b: orbit(offset(EVAL_HEAD, [0, -0.06, 0]), -0.78, -0.02, 1.4, 38)},
  // 700-772: tracking Hank (computed below)
  {at: 700, a: orbit(STAGE_HEAD, 2, 0, 2, 42)},
  // the AI's eyes glowing in the dark, listening
  {at: 772, a: orbit(offset(AI_HEAD, [0, -0.06, 0]), AR + 0.8, 0.02, 1.65, 36), b: orbit(offset(AI_HEAD, [0, -0.04, 0]), AR + 0.78, 0.02, 1.3, 36)},
  // extreme close-up: "What caused the failure..."
  {at: wf('h05', 'what'), a: orbit(offset(STAGE_HEAD, [0, -0.1, 0]), TO_AI + 0.22, 0.0, 1.05, 32), b: orbit(offset(STAGE_HEAD, [0, -0.1, 0]), TO_AI + 0.2, 0.0, 0.85, 30)},
  // "Processing..."
  {at: cue('h05').end + 2, a: orbit(offset(AI_HEAD, [0, -0.04, 0]), AR + 0.4, 0.04, 1.15, 34), b: orbit(offset(AI_HEAD, [0, -0.04, 0]), AR + 0.4, 0.04, 0.9, 34)},
  // the AI's point of view: ACCESS DENIED on its laptop
  {at: cue('a05').from - 2, a: {pos: POV, tgt: LAPTOP_SCREEN, fov: 52}, b: {pos: POV2, tgt: LAPTOP_SCREEN, fov: 50}},
  // "Insufficient information." — confused tilt
  {at: wf('a05', 'records') + 6, a: orbit(offset(AI_HEAD, [0, -0.1, 0]), AR + 0.35, 0.06, 1.55, 38), b: orbit(offset(AI_HEAD, [0, -0.08, 0]), AR + 0.35, 0.05, 1.25, 38)},
  // "Exactly!"
  {at: cue('h06').from - 4, a: orbit(offset(STAGE_HEAD, [0, -0.12, 0]), 2.2, -0.05, 1.55, 40), b: orbit(offset(STAGE_HEAD, [0, -0.1, 0]), 2.25, -0.06, 1.35, 40)},
  // wide behind Hank: the dashboard on the big screen
  {at: CAST + 4, a: {pos: [-0.28, 1.92, 0.85], tgt: [0.05, 2.0, -4.48], fov: 50}, b: {pos: [-0.22, 1.96, 0.3], tgt: [0.05, 2.02, -4.48], fov: 50}},
  // the cards: root cause / rollback / verified
  {at: wf('h06', 'verified') - 4, a: {pos: [1.0, 2.25, -1.85], tgt: [1.05, 2.22, -4.45], fov: 50}, b: {pos: [1.0, 2.25, -2.3], tgt: [1.05, 2.22, -4.45], fov: 50}},
  // lights back up: Hank, confident
  {at: LIGHTS_UP + 16, a: orbit(offset(STAGE_HEAD, [0, -0.15, 0]), TO_EVAL - 0.35, -0.12, 1.5, 40), b: orbit(offset(STAGE_HEAD, [0, -0.12, 0]), TO_EVAL - 0.35, -0.12, 1.35, 40)},
  // "You handled that incident?!"
  {at: cue('e07').from - 2, a: orbit(offset(SIDE_HEAD, [0, -0.05, 0]), SIDE_TO_HANK + 0.15, 0.0, 1.35, 36), b: orbit(offset(SIDE_HEAD, [0, -0.04, 0]), SIDE_TO_HANK + 0.15, 0.0, 1.1, 36)},
  // hero: "Yes! While AI was calculating salaries..."
  {at: cue('h07').from - 2, a: orbit(offset(STAGE_HEAD, [0, -0.2, 0]), TO_EVAL - 0.3, -0.2, 1.7, 40), b: orbit(offset(STAGE_HEAD, [0, -0.18, 0]), TO_EVAL - 0.3, -0.2, 1.4, 40)},
  // the AI, embarrassed
  {at: wf('h07', 'calculating') + 2, a: orbit(offset(AI_HEAD, [0, -0.08, 0]), AR + 0.6, 0.06, 1.25, 36), b: orbit(offset(AI_HEAD, [0, -0.08, 0]), AR + 0.6, 0.06, 1.1, 36)},
  // "...I was protecting the client!"
  {at: wf('h07', 'i') - 2, a: orbit(offset(STAGE_HEAD, [0, -0.12, 0]), TO_EVAL - 0.72, -0.08, 1.3, 36), b: orbit(offset(STAGE_HEAD, [0, -0.1, 0]), TO_EVAL - 0.72, -0.08, 1.12, 36)},
];

const camAt = (f: number): Cam => {
  if (f >= 700 && f < 772) {
    // walk-back tracking shot: low angle ahead of Hank
    const p = hankPose(f).pos;
    const head: [number, number, number] = [p[0], p[1] + 0.68, p[2]];
    const yaw = kf(f, [[700, 2.05], [772, 1.55]]);
    return orbit(head, yaw, -0.1, 2.2 - 0.3 * clamp((f - 700) / 72), 42);
  }
  return shotCam(f, SHOTS4, S.to);
};

export const Scene4: React.FC<{frame: number}> = ({frame: f}) => {
  const sus = kf(f, [[692, 0], [722, 1], [LIGHTS_UP - 4, 1], [LIGHTS_UP + 14, 0]]);
  const fired = kf(f, [[S.from, 1], [700, 1], [722, 0]]);
  const mood = mixMood(mixMood(MOOD_DAY, MOOD_FIRED, fired), MOOD_SUSPENSE, sus);
  const p = kf(
    f,
    [
      [CAST, 0],
      [wf('h06', 'identified'), 0.4],
      [wf('h06', 'faulty'), 1],
      [wf('h06', 'coordinated'), 1.1],
      [wf('h06', 'rollback') + 4, 2],
      [wf('h06', 'verified'), 2.4],
      [wf('h06', 'alerts'), 3],
    ],
    (x) => clamp(x),
  );
  const screen = f >= CAST ? {mode: 'incident' as const, t: f / 30, p} : f >= 700 ? {mode: 'standby' as const, t: f / 30} : {mode: 'fired' as const, t: f / 30};
  const aiLaptop =
    f >= wf('a05', 'access')
      ? {mode: 'denied' as const, t: f / 30}
      : f >= cue('a04').from - 2
        ? {mode: 'search' as const, t: f / 30, p: clamp((f - cue('a04').from) / (wf('a05', 'access') - cue('a04').from))}
        : {mode: 'code' as const, t: f / 30};
  return (
    <World
      frame={f}
      layout="competition"
      mood={mood}
      screen={screen}
      hankLaptop={{mode: f >= CAST - 6 && f < S.to ? 'cast' : 'doc', t: f / 30}}
      aiLaptop={aiLaptop}
      hank={hank(f)}
      evaluator={evaluator(f)}
      ai={ai(f)}
      cam={camAt(f)}
    />
  );
};

