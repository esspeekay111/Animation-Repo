// SCENE 5 — Promotion. "PROMOTED!" with a handshake and confetti; the AI becomes
// Hank's assistant, bows ("Congratulations, Boss."), and refuses the coffee order.
import React from 'react';
import {Confetti, Mug} from '../components/Props';
import {World} from '../components/World';
import {env, headOf, humanFace, kf, offset, orbit, robotFace, Shot, shotCam, toward, wf, withTalk} from '../lib/anim';
import {AI_DESK} from '../lib/layout';
import {addPose, mixPose, Pose} from '../lib/rig';
import {cue, SCENES} from '../timeline';
import {
  AI_SEAT,
  aiDesk,
  alive,
  EVAL_NEAR,
  G,
  HANK_STAGE,
  headingTo,
  mixMood,
  MOOD_DAY,
  MOOD_PARTY,
  PELVIS_STAND,
  standAt,
  turn,
  walk,
} from './cast';

const S = SCENES.s5;
const PROMO = wf('e08', 'promoted');
const AI_SPOT: [number, number, number] = [0.6, 0, 0.85];
const H_TO_E = headingTo(HANK_STAGE, EVAL_NEAR);
const E_TO_H = headingTo(EVAL_NEAR, HANK_STAGE);
const H_TO_AI = headingTo(HANK_STAGE, AI_SPOT);
const AI_TO_H = headingTo(AI_SPOT, HANK_STAGE);
const STAND_UP = [cue('e09').from - 2, cue('e09').from + 8];
const AI_WALK = [cue('e09').from + 8, cue('a06').from - 2];
const SHAKE = [PROMO + 4, cue('e08').end + 2];

const SHAKE_R: Partial<Pose> = {shR: [-0.95, 0.15, 0.32], elR: -0.5, wrR: [0, 0, 0], fistR: 0.55, pointR: 0};
const THUMB_BACK: Partial<Pose> = {shR: [0.35, 0, -1.2], elR: -1.1, wrR: [0, 0, 0], fistR: 1, pointR: 0};
const OFFER_MUG: Partial<Pose> = {shR: [-1.15, 0.2, -0.05], elR: -0.55, wrR: [0, 0, 0], fistR: 0.6, pointR: 0};
const BOW_HAND: Partial<Pose> = {shR: [-0.45, 0.55, 0.3], elR: -1.75, fistR: 0.1};

const hank = (f: number) => {
  let p = alive(standAt(HANK_STAGE, turn(f, cue('a06').from - 6, cue('a06').from + 6, H_TO_E, H_TO_AI)), f, 1);
  // handshake with a pump
  const sh = env(f, SHAKE[0], SHAKE[1], 6, 8);
  p = toward(p, SHAKE_R, sh);
  p = addPose(p, {shR: [0.1 * Math.sin(f * 0.75) * sh, 0, 0]});
  p = toward(p, G.armsUp, env(f, PROMO - 2, SHAKE[0] + 2, 3, 6) * 0.7);
  // "And AI?"
  p = toward(p, THUMB_BACK, env(f, cue('h08').from - 4, cue('e09').end, 5, 8));
  p = addPose(p, {neck: [0, -0.4 * env(f, cue('h08').from - 4, cue('h08').end + 4, 5, 6), 0]});
  // "Good. Bring me coffee!" — holds out his mug
  const offer = env(f, wf('h09', 'bring') - 6, S.to + 20, 6, 6);
  p = toward(p, OFFER_MUG, offer);
  p = toward(p, G.crossed, env(f, cue('a06').from + 4, wf('h09', 'bring') - 4, 8, 6) * 0.8);
  p = withTalk(p, 'hank', f, 1.1);
  const face = humanFace('hank', f, 1, {
    smile: kf(f, [[S.from, 0.5], [PROMO, 0.6], [PROMO + 6, 1], [cue('a07').from + 10, 0.9], [cue('a07').end, 0.3]]),
    brow: kf(f, [[PROMO, 0.2], [PROMO + 4, 1], [SHAKE[1], 0.5]]),
    wide: env(f, PROMO, PROMO + 30, 3, 12) * 0.5,
    squint: env(f, cue('a06').from, S.to + 10, 10, 6) * 0.5,
    lookX: f > cue('h08').from && f < cue('e09').end ? -0.6 : 0,
    angry: env(f, cue('a07').from + 15, S.to + 10, 10, 4) * 0.0,
  });
  const mug =
    offer > 0.05 ? (
      <group rotation={[1.7, 0, 0]} position={[0, 0.02, 0.02]}>
        <Mug />
      </group>
    ) : undefined;
  return {pose: p, face, holdR: mug};
};

const evaluator = (f: number) => {
  let p = alive(standAt(EVAL_NEAR, E_TO_H), f, 2);
  p = toward(p, G.presentR, env(f, cue('e08').from - 3, PROMO + 2, 5, 5));
  p = toward(p, SHAKE_R, env(f, SHAKE[0], SHAKE[1], 6, 8));
  p = addPose(p, {shR: [0.1 * Math.sin(f * 0.75) * env(f, SHAKE[0], SHAKE[1], 6, 8), 0, 0]});
  p = toward(p, G.presentL, env(f, cue('e09').from - 3, cue('e09').end + 14, 4, 8));
  p = addPose(p, {neck: [0, 0.45 * env(f, cue('e09').from - 3, cue('a07').end, 6, 8), 0]});
  p = withTalk(p, 'evaluator', f, 1.1);
  const face = humanFace('evaluator', f, 2, {
    smile: kf(f, [[S.from, 0.2], [PROMO, 0.75], [cue('a07').from, 0.6]]),
    brow: env(f, cue('a07').from, S.to + 20, 6, 4) * 0.6,
    lookX: f > cue('e09').from ? 0.6 : 0,
  });
  return {pose: p, face};
};

const ai = (f: number) => {
  const stand = standAt([AI_SEAT[0], 0, AI_SEAT[2]], AI_DESK.rot);
  let p: Pose;
  if (f < STAND_UP[1]) {
    p = mixPose(aiDesk(), stand, kf(f, [[STAND_UP[0], 0], [STAND_UP[1], 1]]));
  } else {
    p = walk(f, [[AI_WALK[0], [AI_SEAT[0], 0, AI_SEAT[2]]], [AI_WALK[1], AI_SPOT]], stand, {face: AI_TO_H});
    if (f > AI_WALK[1] - 2) p = {...p, rotY: turn(f, AI_WALK[1] - 2, AI_WALK[1] + 4, p.rotY, AI_TO_H)};
  }
  // look at Hank / the Evaluator when seated
  const seatedLook = 1 - kf(f, [[STAND_UP[0], 0], [STAND_UP[1], 1]]);
  p = addPose(p, {neck: [0, 0.45 * seatedLook, 0], head: [0, 0.4 * seatedLook, 0]});
  // the bow: "Congratulations, Boss."
  const bow = env(f, wf('a06', 'boss') - 6, cue('a06').end + 10, 6, 10);
  p = toward(p, BOW_HAND, env(f, cue('a06').from - 2, cue('a06').end + 10, 6, 10));
  p = addPose(p, {lean: 0.55 * bow, head: [0.2 * bow, 0, 0]});
  // angry stance: "I am an AI, not a coffee machine!"
  const angry = env(f, cue('a07').from - 3, S.to + 30, 4, 4);
  p = toward(p, G.fists, angry);
  p = addPose(p, {lean: 0.1 * angry, head: [0, 0.18 * Math.sin(f * 0.7) * env(f, wf('a07', 'not') - 2, wf('a07', 'coffee'), 3, 3), 0]});
  p = withTalk(p, 'ai', f, 0.7);
  const face = robotFace(f, {
    eye: angry > 0.3 ? 'angry' : f >= cue('a06').from ? 'happy' : 'normal',
    glow: 1.1 + 0.5 * angry,
    lookX: seatedLook * 0.8,
  });
  return {pose: p, face};
};

// ------------------------------------------------------------------ cameras
const STAGE_HEAD = headOf([HANK_STAGE[0], PELVIS_STAND, HANK_STAGE[2]]);
const EVAL_HEAD = headOf([EVAL_NEAR[0], PELVIS_STAND, EVAL_NEAR[2]]);
const AI_HEAD = headOf([AI_SPOT[0], PELVIS_STAND, AI_SPOT[2]], 0, 0.76);
const OFFER_MID: [number, number, number] = [HANK_STAGE[0] + Math.sin(H_TO_AI) * 0.3, 1.5, HANK_STAGE[2] + Math.cos(H_TO_AI) * 0.3];

export const SHOTS5: Shot[] = [
  // profile two-shot: promotion and handshake
  {at: S.from, a: orbit(offset(STAGE_HEAD, [0.12, -0.3, -0.12]), H_TO_E + 0.45, 0.04, 2.35, 44), b: orbit(offset(STAGE_HEAD, [0.12, -0.28, -0.12]), H_TO_E + 0.5, 0.04, 2.05, 44)},
  // "And AI?" over the Evaluator's shoulder
  {at: cue('h08').from - 4, a: orbit(offset(STAGE_HEAD, [0, -0.08, 0]), H_TO_E - 0.38, 0.02, 1.55, 38), b: orbit(offset(STAGE_HEAD, [0, -0.08, 0]), H_TO_E - 0.38, 0.02, 1.45, 38)},
  // "Your assistant!" reverse
  {at: cue('e09').from - 2, a: orbit(offset(EVAL_HEAD, [0, -0.08, 0]), E_TO_H + 0.38, 0.02, 1.55, 38), b: orbit(offset(EVAL_HEAD, [0, -0.08, 0]), E_TO_H + 0.38, 0.02, 1.45, 38)},
  // the AI bows, over Hank's shoulder
  {at: cue('a06').from - 2, a: orbit(offset(AI_HEAD, [0, -0.45, 0]), AI_TO_H + 0.3, 0.04, 2.2, 42), b: orbit(offset(AI_HEAD, [0, -0.5, 0]), AI_TO_H + 0.3, 0.04, 2.05, 42)},
  // "Good. Bring me coffee!"
  {at: cue('h09').from - 2, a: orbit(OFFER_MID, H_TO_AI + 1.25, 0.05, 2.1, 42), b: orbit(OFFER_MID, H_TO_AI + 1.2, 0.05, 1.9, 42)},
  // "I am an AI, not a coffee machine!"
  {at: cue('a07').from - 2, a: orbit(offset(AI_HEAD, [0, -0.1, 0]), AI_TO_H + 0.32, 0.02, 1.3, 38), b: orbit(offset(AI_HEAD, [0, -0.08, 0]), AI_TO_H + 0.32, 0.02, 1.0, 38)},
];

export const Scene5: React.FC<{frame: number}> = ({frame: f}) => {
  const party = kf(f, [[PROMO - 2, 0], [PROMO + 4, 1], [cue('e09').end, 1], [cue('a06').end, 0.35]]);
  return (
    <World
      frame={f}
      layout="competition"
      mood={mixMood(MOOD_DAY, MOOD_PARTY, party)}
      screen={f >= PROMO ? {mode: 'promoted', t: f / 30, flash: Math.max(0, 1 - (f - PROMO) / 8)} : {mode: 'incident', t: f / 30, p: 3}}
      hankLaptop={{mode: 'dash', t: f / 30}}
      aiLaptop={{mode: 'code', t: f / 30}}
      hank={hank(f)}
      evaluator={evaluator(f)}
      ai={ai(f)}
      extras={<Confetti frame={f} t0={PROMO} area={[-2.4, 1.8, -2.8, 1.0]} top={3.6} />}
      cam={shotCam(f, SHOTS5, S.to)}
    />
  );
};
