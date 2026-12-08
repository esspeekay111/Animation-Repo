// SCENE 3 — The calculation. 500 employees' annual expenses: the AI answers in a blink,
// Hank's ancient calculator is still booting, dies and drops its batteries. "AI wins
// again. Hank, you're fired!" — the termination letter floats down, the lights dim.
import React from 'react';
import {Battery, Burger, Calculator, Letter, Report} from '../components/Props';
import {World} from '../components/World';
import {env, headOf, humanFace, kf, offset, orbit, robotFace, Shot, shotCam, toward, wf, withTalk} from '../lib/anim';
import {AI_DESK, DESK_TOP, deskToWorld, EVAL_SPOT, HANK_DESK} from '../lib/layout';
import {addPose, Pose} from '../lib/rig';
import {clamp, cue, SCENES} from '../timeline';
import {AI_SEAT, aiDesk, alive, evalStand, G, HANK_SEAT, hankDesk, mixMood, MOOD_DAY, MOOD_FIRED, typing} from './cast';
import {SPLIT3} from './beats';

const S = SCENES.s3;
const HOLD_UP = cue('h03').from - 4; // Hank lifts the calculator to show it
const DIES = wf('h03', 'turning') + 2;
const FIRED = wf('e05', 'hank');
const LETTER_LAND = FIRED + 22;

const POKE: Partial<Pose> = {shR: [-0.7, 0.15, -0.05], elR: -0.95, wrR: [0.5, 0, 0], fistR: 1, pointR: 1};
const SHOW_CALC: Partial<Pose> = {shL: [-1.08, 0.05, 0.1], elL: -1.15, wrL: [0, 0, 0], shR: [-1.08, -0.05, -0.1], elR: -1.15, wrR: [0, 0, 0], fistL: 0.7, fistR: 0.7, pointR: 0};
const SLUMP: Partial<Pose> = {shL: [-0.2, 0, 0.1], elL: -0.6, shR: [-0.2, 0, -0.1], elR: -0.6, fistL: 0, fistR: 0};

const hank = (f: number) => {
  let p = alive(hankDesk(), f, 1);
  // poking the calculator during the split screen
  const pokeW = env(f, SPLIT3.from - 6, HOLD_UP + 2, 6, 6);
  p = toward(p, POKE, pokeW);
  p = addPose(p, {elR: 0.15 * Math.max(0, Math.sin(f * 0.9)) * pokeW, head: [0.3 * pokeW, 0, 0]});
  // shows the calculator, shakes it when it dies
  const show = env(f, HOLD_UP, FIRED - 4, 6, 8);
  p = toward(p, SHOW_CALC, show);
  const shake = env(f, DIES, DIES + 12, 1, 3);
  p = addPose(p, {shL: [0.12 * Math.sin(f * 2.6) * shake, 0, 0], shR: [0.12 * Math.sin(f * 2.6) * shake, 0, 0]});
  p = withTalk(p, 'hank', f, 1.2);
  // fired: shock, then slump
  const slump = kf(f, [[FIRED + 14, 0], [FIRED + 30, 1]]);
  p = toward(p, SLUMP, slump);
  p = addPose(p, {lean: 0.12 * slump, head: [0.32 * slump, 0, 0], neck: [0.15 * slump, 0, 0]});
  const shock = kf(f, [[FIRED, 0], [FIRED + 4, 1]]);
  const face = humanFace('hank', f, 1, {
    smile: kf(f, [[S.from, -0.2], [FIRED, -0.2], [FIRED + 10, -0.8]]),
    wide: Math.max(shock * (1 - 0.6 * slump), env(f, DIES, DIES + 20, 2, 8) * 0.6),
    brow: shock * (1 - slump) * 0.9 - slump * 0.9,
    sweat: 0.4 + 0.5 * shock,
    lookY: -0.7 * pokeW - 0.8 * slump,
    mouth: shock * 0.4 * (1 - slump),
    oh: shock * 0.5 * (1 - slump),
  });
  return {pose: p, face};
};

const ai = (f: number) => {
  let p = aiDesk();
  p = addPose(p, typing(f, f > SPLIT3.from ? 3.4 : 1.2, kf(f, [[S.from, 1], [cue('a03').from - 2, 1], [cue('a03').from + 2, 0]])));
  p = toward(p, G.waitR, env(f, cue('a03').from - 2, wf('a03', '4.8') + 2, 4, 6));
  p = toward(p, G.presentR, env(f, wf('a03', '4.8') - 2, cue('a03').end + 8, 6, 8));
  p = addPose(p, {head: [0.22 * kf(f, [[cue('a03').from - 4, 1], [cue('a03').from + 2, 0]]), 0, 0]});
  // turns to watch Hank fumble
  const watch = env(f, cue('h03').from, cue('e05').from + 10, 8, 8);
  p = addPose(p, {neck: [0, 0.5 * watch, 0], head: [0, 0.55 * watch, -0.12 * watch]});
  p = withTalk(p, 'ai', f, 0.6);
  const done = f >= cue('a03').from;
  return {
    pose: p,
    face: robotFace(f, {eye: done ? (watch > 0.5 ? 'happy' : 'normal') : f > SPLIT3.from ? 'scan' : 'normal', lookY: done ? 0 : -0.5, lookX: watch, glow: done ? 1.35 : 1.1}),
  };
};

const evaluator = (f: number) => {
  let p = alive(evalStand(), f, 2);
  p = toward(p, G.presentR, env(f, cue('e04').from - 4, cue('e04').end + 6, 6, 8));
  p = toward(p, G.crossed, env(f, cue('e04').end + 6, cue('e05').from - 2, 10, 6));
  p = toward(p, G.presentL, env(f, cue('e05').from - 3, FIRED - 2, 5, 5));
  p = toward(p, G.pointR, env(f, FIRED - 3, S.to + 10, 4, 6));
  p = addPose(p, {lean: 0.08 * env(f, FIRED - 3, S.to + 10, 4, 6)});
  p = withTalk(p, 'evaluator', f, 1);
  const face = humanFace('evaluator', f, 2, {smile: -0.2, angry: kf(f, [[FIRED - 6, 0.2], [FIRED + 2, 0.75]]), squint: 0.15});
  return {pose: p, face};
};

const HANK_HEAD = headOf([HANK_SEAT[0], 0.56, HANK_SEAT[2]]);
const AI_HEAD = headOf([AI_SEAT[0], 0.56, AI_SEAT[2]], 0, 0.76);
const EVAL_HEAD = headOf([EVAL_SPOT[0], 0.94, EVAL_SPOT[2]]);
const HR = HANK_DESK.rot;
const AR = AI_DESK.rot;

export const SHOTS3: Shot[] = [
  // question 2 on the big screen
  {at: S.from, a: {pos: [0.25, 1.65, 2.7], tgt: [0, 2.05, -4.4], fov: 44}, b: {pos: [0.15, 1.85, 1.0], tgt: [0, 2.15, -4.4], fov: 42}},
  // (split screen 418-476)
  // the AI: "4.8 million dollars!"
  {at: SPLIT3.to, a: orbit(offset(AI_HEAD, [0, -0.12, 0]), AR + 0.3, 0.06, 1.5, 38), b: orbit(offset(AI_HEAD, [0, -0.1, 0]), AR + 0.35, 0.05, 1.2, 38)},
  // Hank shows the booting calculator
  {at: HOLD_UP + 2, a: orbit(offset(HANK_HEAD, [0, -0.18, 0]), HR - 0.2, 0.05, 1.35, 40), b: orbit(offset(HANK_HEAD, [0, -0.15, 0]), HR - 0.2, 0.04, 1.15, 40)},
  // "AI wins again. Hank, you're fired!"
  {at: cue('e05').from - 2, a: orbit(offset(EVAL_HEAD, [0, -0.08, 0]), -0.3, -0.05, 2.0, 40), b: orbit(offset(EVAL_HEAD, [0, -0.05, 0]), -0.25, -0.06, 1.6, 40)},
  // Hank is fired: the letter floats down, lights dim
  {at: FIRED + 6, a: orbit(offset(HANK_HEAD, [0, -0.12, 0]), HR - 0.2, 0.22, 1.35, 40), b: orbit(offset(HANK_HEAD, [0, -0.18, 0]), HR - 0.2, 0.3, 1.05, 40)},
];

const splitCams = (f: number): [ReturnType<typeof orbit>, ReturnType<typeof orbit>] => {
  const t = clamp((f - SPLIT3.from) / (SPLIT3.to - SPLIT3.from));
  return [
    orbit(offset(AI_HEAD, [0, -0.2, 0]), AR + 0.45, 0.2, 1.5 - 0.2 * t, 40),
    orbit(offset(HANK_HEAD, [0, -0.35, 0]), HR - 0.35, 0.5, 1.35 - 0.15 * t, 40),
  ];
};

const CALC_DESK: [number, number, number] = [-0.02, DESK_TOP, -0.3];
const CALC_SHOW: [number, number, number] = [0, 0.98, -0.24];

export const Scene3: React.FC<{frame: number}> = ({frame: f}) => {
  const lift = kf(f, [[HOLD_UP, 0], [HOLD_UP + 7, 1], [FIRED - 4, 1], [FIRED + 6, 0]]);
  const shake = env(f, DIES, DIES + 12, 1, 3) * 0.025 * Math.sin(f * 2.6);
  const calcPos: [number, number, number] = [
    CALC_DESK[0] + (CALC_SHOW[0] - CALC_DESK[0]) * lift + shake,
    CALC_DESK[1] + (CALC_SHOW[1] - CALC_DESK[1]) * lift,
    CALC_DESK[2] + (CALC_SHOW[2] - CALC_DESK[2]) * lift,
  ];
  const display = f >= DIES ? 'off' : f >= SPLIT3.from ? 'loading' : 'off';
  const pressed = f > SPLIT3.from && f < HOLD_UP ? Math.floor(f / 4) % 16 : -1;
  // batteries drop out of the back when it dies
  const bat = (k: number) => {
    const t0 = DIES + 4 + k * 3;
    if (f < t0) return null;
    const t = (f - t0) / 30;
    const y = Math.max(DESK_TOP + 0.008, CALC_SHOW[1] - 0.05 - 4.9 * t * t);
    const landed = y <= DESK_TOP + 0.009;
    return (
      <group key={k} position={[CALC_SHOW[0] - 0.02 + k * 0.035 + (landed ? k * 0.03 : 0), y, CALC_SHOW[2] - 0.02 + t * 0.15]} rotation={[0, landed ? 0.6 + k : t * 9, landed ? 0 : t * 6]}>
        <Battery />
      </group>
    );
  };
  const letterT = clamp((f - (FIRED + 2)) / (LETTER_LAND - FIRED - 2));
  const letterPos = deskToWorld(HANK_DESK, [0.1 + 0.08 * Math.sin(letterT * 7), DESK_TOP + 0.003 + (1 - letterT) * 1.25, -0.25]);
  const mood = mixMood(MOOD_DAY, MOOD_FIRED, kf(f, [[FIRED + 4, 0], [FIRED + 20, 1]]));
  const inSplit = f >= SPLIT3.from && f < SPLIT3.to;
  const screenMode = f >= FIRED ? 'fired' : f >= cue('e05').from ? 'q2win' : f >= wf('a03', '4.8') ? 'q2result' : 'q2';
  return (
    <World
      frame={f}
      layout="competition"
      mood={mood}
      screen={{mode: screenMode, t: f / 30}}
      hankLaptop={{mode: 'doc', t: f / 30}}
      aiLaptop={{mode: f >= cue('a03').from ? 'done' : f >= SPLIT3.from ? 'progress' : 'code', t: f / 30, p: clamp((f - SPLIT3.from) / (cue('a03').from - SPLIT3.from))}}
      hank={hank(f)}
      evaluator={evaluator(f)}
      ai={ai(f)}
      hankDesk={
        <>
          <group position={calcPos} rotation={[(Math.PI / 2) * lift, 0, 0]}>
            <Calculator display={display} t={(f - SPLIT3.from) / 30} pressed={pressed} />
          </group>
          {bat(0)}
          {bat(1)}
          <group position={[-0.42, DESK_TOP, 0.05]} rotation={[0, 0.4, 0]}>
            <Report thickness={0.1} />
          </group>
          <group position={[0.42, DESK_TOP, -0.22]}>
            <Burger bites={1} />
          </group>
        </>
      }
      extras={
        f > FIRED ? (
          <group position={letterPos} rotation={letterT >= 1 ? [-Math.PI / 2, 0, HANK_DESK.rot + 0.3] : [-Math.PI / 2 + 0.5 * Math.sin(letterT * 9), letterT * 2, 0.4 * Math.sin(letterT * 6)]}>
            <Letter />
          </group>
        ) : null
      }
      cam={shotCam(f, SHOTS3, S.to)}
      split={inSplit ? splitCams(f) : undefined}
    />
  );
};

