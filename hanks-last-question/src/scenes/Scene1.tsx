// SCENE 1 — The challenge. The Evaluator announces the contest, Hank freezes mid-bite,
// protests, and the AI turns its glowing eyes on him for the burn.
import React from 'react';
import {Burger} from '../components/Props';
import {World} from '../components/World';
import {MOOD_DAY} from '../components/Office';
import {env, headOf, humanFace, kf, offset, orbit, robotFace, Shot, shotCam, toward, wf, withTalk} from '../lib/anim';
import {AI_DESK, EVAL_SPOT, HANK_DESK} from '../lib/layout';
import {Pose} from '../lib/rig';
import {cue, SCENES} from '../timeline';
import {AI_SEAT, aiDesk, alive, evalStand, G, HANK_SEAT, hankDesk, typing} from './cast';
import {addPose} from '../lib/rig';

const S = SCENES.s1;

const EAT_UP: Partial<Pose> = {shR: [-0.78, 0, 0.42], elR: -2.3, wrR: [0.25, 0, 0], fistR: 0.55};
const EAT_HOLD: Partial<Pose> = {shR: [-0.55, 0, 0.12], elR: -1.75, wrR: [0.2, 0, 0], fistR: 0.55};
const WAIT_L: Partial<Pose> = {shL: [-0.5, -0.2, 0.45], elL: -2.25, wrL: [0, 0, 0], fistL: 1, pointL: 1};

export const hankScene1 = (f: number) => {
  let p = alive(hankDesk(), f, 1);
  // eating: hold the burger up, two bites, then freeze when he hears "fired"
  p = toward(p, EAT_HOLD, kf(f, [[0, 1], [150, 1], [175, 0.6]]));
  const bite = env(f, 2, 22, 8, 8) + env(f, 34, 54, 8, 8);
  const frozen = f > wf('e01', 'fired') - 2 ? kf(f, [[wf('e01', 'fired') - 2, 0], [wf('e01', 'fired') + 4, 0.75], [cue('h01').from, 0.75], [cue('h01').from + 8, 0]]) : 0;
  p = toward(p, EAT_UP, Math.max(bite, frozen));
  // "Wait!" (left finger up), then the "why me?" shrug
  const h = cue('h01');
  p = toward(p, WAIT_L, env(f, h.from - 3, wf('h01', 'why') + 4, 5, 6));
  p = toward(p, {...G.shrug, shR: [-0.35, 0, -0.55]}, env(f, wf('h01', 'why'), h.end + 10, 6, 10));
  p = withTalk(p, 'hank', f, 1.2);
  // turn toward the AI and lean back in disbelief when it burns him
  const toAi = kf(f, [[cue('a01').from + 2, 0], [cue('a01').from + 12, 1]]);
  p = addPose(p, {lean: -0.06 * env(f, cue('a01').from + 30, S.to + 20, 10, 10), neck: [0, -0.25 * toAi, 0], head: [0, -0.3 * toAi, 0]});
  const chew = f < 74 && bite < 0.3 ? 0.18 + 0.14 * Math.sin(f * 0.9) : 0;
  const shock = kf(f, [[wf('e01', 'fired'), 0], [wf('e01', 'fired') + 6, 1]]);
  const face = humanFace('hank', f, 1, {
    mouth: chew + (bite > 0.5 ? 0.35 : 0),
    oh: bite > 0.5 ? 0.6 : 0,
    smile: kf(f, [[0, 0.6], [70, 0.6], [78, -0.35]]),
    wide: shock * (f < cue('a01').from ? 0.85 : 0.35),
    brow: shock * 0.9,
    sweat: kf(f, [[80, 0], [96, 0.7]]),
    lookX: kf(f, [[0, 0.1], [140, 0.05], [150, -0.75]]),
    lookY: kf(f, [[0, 0.1], [140, 0.15], [150, 0]]),
    angry: kf(f, [[cue('a01').from + 20, 0], [cue('a01').end, 0.55]]),
  });
  return {pose: p, face, holdR: <Burger bites={f > 22 ? 1 : 0} />};
};

export const aiScene1 = (f: number) => {
  let p = aiDesk();
  const typingW = kf(f, [[0, 1], [130, 1], [140, 0]]);
  p = addPose(p, typing(f, 1.6, typingW));
  // turn the glowing eyes on Hank
  const look = kf(f, [[cue('a01').from - 4, 0], [cue('a01').from + 8, 1]]);
  p = addPose(p, {chest: [0, 0.32 * look, 0], neck: [0, 0.32 * look, 0], head: [0.25 * (1 - look) + 0.05, 0.42 * look, -0.06 * look]});
  p = withTalk(p, 'ai', f, 0.6);
  const face = robotFace(f, {
    eye: f > wf('a01', 'intelligent') ? 'happy' : 'normal',
    lookX: 0.9 * look,
    lookY: -0.3 * (1 - look),
    glow: 1 + 0.5 * look,
  });
  return {pose: p, face};
};

export const evalScene1 = (f: number) => {
  const e = cue('e01');
  let p = alive(evalStand(), f, 2);
  p = toward(p, {...G.presentL, ...G.presentR}, env(f, e.from, wf('e01', 'ai') + 4, 6, 6));
  p = toward(p, G.presentL, env(f, wf('e01', 'ai'), wf('e01', 'against') + 4, 4, 6));
  p = toward(p, G.presentR, env(f, wf('e01', 'against'), wf('e01', 'the') + 4, 5, 6));
  p = toward(p, G.pointR, env(f, wf('e01', 'loser') - 4, e.end + 8, 5, 8));
  p = addPose(p, {lean: 0.07 * env(f, wf('e01', 'loser') - 4, e.end + 8, 6, 8)});
  p = toward(p, G.crossed, kf(f, [[e.end + 4, 0], [e.end + 18, 1]]));
  // watch Hank, then the AI
  const toHank = env(f, cue('h01').from - 4, cue('a01').from + 4, 6, 6);
  const toAi = kf(f, [[cue('a01').from, 0], [cue('a01').from + 8, 1]]);
  p = addPose(p, {head: [0.05, -0.35 * toHank + 0.35 * toAi, 0]});
  p = withTalk(p, 'evaluator', f, 1);
  const face = humanFace('evaluator', f, 2, {
    smile: -0.15,
    angry: kf(f, [[0, 0.15], [wf('e01', 'loser'), 0.15], [wf('e01', 'fired'), 0.55], [e.end + 10, 0.2]]),
    brow: env(f, cue('a01').from + 20, S.to + 10, 6, 6) * 0.5,
    lookX: -0.6 * toHank + 0.6 * toAi,
    squint: 0.15,
  });
  return {pose: p, face};
};

const HANK_HEAD = headOf([HANK_SEAT[0], 0.56, HANK_SEAT[2]]);
const AI_HEAD = headOf([AI_SEAT[0], 0.56, AI_SEAT[2]], 0, 0.76);
const EVAL_HEAD = headOf([EVAL_SPOT[0], 0.94, EVAL_SPOT[2]]);
const HR = HANK_DESK.rot;
const AR = AI_DESK.rot;

export const SHOTS1: Shot[] = [
  // wide: over the contestants toward the Evaluator and the big screen
  {at: 0, a: {pos: [-1.55, 3.1, 4.25], tgt: [0.1, 1.0, -0.6], fov: 62}, b: {pos: [-1.35, 2.9, 3.85], tgt: [0.1, 1.05, -0.7], fov: 60}},
  // Hank happily chewing ("...against Hank.")
  {at: 30, a: orbit(offset(HANK_HEAD, [0, -0.18, 0]), HR - 0.35, 0.12, 1.75, 38), b: orbit(offset(HANK_HEAD, [0, -0.15, 0]), HR - 0.3, 0.1, 1.55, 38)},
  // the Evaluator: "The loser gets fired!"
  {at: 48, a: orbit(offset(EVAL_HEAD, [0, -0.05, 0]), 0.08, -0.03, 2.1, 38), b: orbit(offset(EVAL_HEAD, [0, -0.03, 0]), 0.05, -0.04, 1.45, 38)},
  // Hank freezes, then protests
  {at: 86, a: orbit(offset(HANK_HEAD, [0, -0.08, 0]), HR - 0.3, 0.1, 1.35, 36), b: orbit(offset(HANK_HEAD, [0, -0.05, 0]), HR - 0.25, 0.08, 1.05, 36)},
  // the AI turns its glowing eyes on Hank
  {at: 138, a: orbit(offset(AI_HEAD, [0, -0.06, 0]), AR + 0.8, 0.06, 1.45, 36), b: orbit(offset(AI_HEAD, [0, -0.04, 0]), AR + 0.85, 0.05, 1.1, 36)},
];

export const Scene1: React.FC<{frame: number}> = ({frame: f}) => (
  <World
    frame={f}
    layout="competition"
    mood={MOOD_DAY}
    screen={{mode: 'title', t: f / 30}}
    hankLaptop={{mode: 'doc', t: f / 30}}
    aiLaptop={{mode: 'code', t: f / 30}}
    hank={hankScene1(f)}
    evaluator={evalScene1(f)}
    ai={aiScene1(f)}
    cam={shotCam(f, SHOTS1, S.to)}
  />
);
