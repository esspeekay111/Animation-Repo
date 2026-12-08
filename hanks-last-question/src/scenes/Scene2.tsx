// SCENE 2 — The report race. The Evaluator sets a 10-second summary challenge, a giant
// report slams onto Hank's desk, split screen: the AI finishes instantly while Hank is
// still on the cover; pages fly; "AI wins!"
import React from 'react';
import {Burger, FlyingPapers, PaperFlight, Report} from '../components/Props';
import {World} from '../components/World';
import {camShake, env, headOf, humanFace, impact, kf, offset, orbit, robotFace, Shot, shotCam, toward, wf, withTalk} from '../lib/anim';
import {AI_DESK, DESK_TOP, deskToWorld, EVAL_SPOT, HANK_DESK} from '../lib/layout';
import {addPose, Pose} from '../lib/rig';
import {clamp, cue, SCENES} from '../timeline';
import {AI_SEAT, aiDesk, alive, evalStand, G, HANK_SEAT, hankDesk, MOOD_DAY, typing} from './cast';
import {SPLIT} from './beats';

const S = SCENES.s2;
const SLAM = wf('e02', 'report') + 4; // report hits the desk
const REPORT_AT: [number, number, number] = [-0.4, DESK_TOP, -0.1];
const COVER_OPEN = [SPLIT.from + 8, SPLIT.from + 22];
const THROW = wf('h02', 'opened') + 2;

const REACH_R: Partial<Pose> = {shR: [-0.95, 0.35, -0.3], elR: -0.75, wrR: [0.2, 0, 0], fistR: 0.2};
const LIFT_L: Partial<Pose> = {shL: [-0.25, 0, 2.15], elL: -0.55, wrL: [0, 0, 0], fistL: 0.5};

const flights: PaperFlight[] = Array.from({length: 14}).map((_, i) => {
  const r = (k: number) => {
    const x = Math.sin((i + 1) * 78.233 + k * 12.9898) * 43758.5453;
    return x - Math.floor(x);
  };
  const p = deskToWorld(HANK_DESK, [REPORT_AT[0], 0.95, REPORT_AT[2]]);
  return {
    start: [p[0] + (r(1) - 0.5) * 0.2, p[1], p[2] + (r(2) - 0.5) * 0.2],
    vel: [(r(3) - 0.5) * 2.6, 2.2 + r(4) * 1.6, (r(5) - 0.5) * 2.6],
    spin: [(r(6) - 0.5) * 9, (r(7) - 0.5) * 9, (r(8) - 0.5) * 9],
    t0: THROW + Math.floor(r(9) * 6),
  };
});

const hank = (f: number) => {
  let p = alive(hankDesk(), f, 1);
  // flinch at the slam
  p = addPose(p, {lean: -0.12 * env(f, SLAM, SLAM + 16, 2, 12)});
  // open the cover, stare at page one
  p = toward(p, REACH_R, env(f, COVER_OPEN[0] - 6, SPLIT.to + 4, 6, 6));
  p = addPose(p, {head: [0.35 * env(f, COVER_OPEN[1], SPLIT.to + 4, 6, 6), 0, 0]});
  // "Wait!" finger, then throws the pages up
  const h = cue('h02');
  p = toward(p, G.waitR, env(f, h.from - 3, THROW - 6, 4, 5));
  p = toward(p, G.armsUp, env(f, THROW - 4, h.end + 12, 4, 10));
  p = withTalk(p, 'hank', f, 1.3);
  const face = humanFace('hank', f, 1, {
    smile: -0.3,
    wide: Math.max(env(f, SLAM, SLAM + 40, 2, 10) * 0.9, env(f, h.from, h.end, 4, 6) * 0.5),
    brow: 0.4 + 0.5 * env(f, SLAM, SLAM + 40, 2, 10) - 0.9 * env(f, COVER_OPEN[1], SPLIT.to, 4, 4),
    sweat: 0.6,
    lookY: -0.8 * env(f, COVER_OPEN[1], SPLIT.to + 2, 4, 4),
    angry: 0.25 * env(f, h.from, h.end, 4, 6),
  });
  return {pose: p, face};
};

const ai = (f: number) => {
  let p = aiDesk();
  const fast = f > SPLIT.from - 4 && f < cue('a02').from ? 3.2 : 1.2;
  p = addPose(p, typing(f, fast, kf(f, [[S.from, 1], [cue('a02').from - 2, 1], [cue('a02').from + 2, 0]])));
  // "Completed!" — finger up
  p = toward(p, G.waitR, env(f, cue('a02').from - 2, cue('a02').end + 18, 4, 8));
  p = addPose(p, {head: [0.22 * kf(f, [[cue('a02').from - 4, 1], [cue('a02').from + 2, 0]]), 0, 0]});
  // watches Hank's paper storm
  const watch = env(f, cue('h02').from + 4, cue('e03').from + 6, 6, 6);
  p = addPose(p, {neck: [0, 0.5 * watch, 0], head: [0, 0.5 * watch, 0]});
  p = withTalk(p, 'ai', f, 0.6);
  const done = f >= cue('a02').from;
  return {pose: p, face: robotFace(f, {eye: done ? 'happy' : f > SPLIT.from - 4 ? 'scan' : 'normal', lookY: done ? 0 : -0.5, lookX: watch, glow: done ? 1.4 : 1.15})};
};

const evaluator = (f: number) => {
  const e = cue('e02');
  let p = alive(evalStand(), f, 2);
  p = toward(p, G.presentR, env(f, e.from - 4, wf('e02', '100') + 2, 6, 6));
  p = toward(p, LIFT_L, env(f, wf('e02', '100') - 4, SLAM - 4, 5, 3));
  p = toward(p, G.crossed, env(f, SLAM, cue('e03').from - 2, 10, 6));
  p = toward(p, G.pointL, env(f, cue('e03').from - 3, S.to + 10, 4, 6));
  p = withTalk(p, 'evaluator', f, 1);
  const face = humanFace('evaluator', f, 2, {smile: -0.1, angry: 0.2, squint: 0.15, brow: f > cue('e03').from ? 0.3 : 0});
  const holdL = f >= wf('e02', '100') - 2 && f < SLAM - 4 ? (
    <group rotation={[Math.PI / 2, 0, 0]} position={[0, -0.05, 0.05]}>
      <Report thickness={0.16} />
    </group>
  ) : undefined;
  return {pose: p, face, holdL};
};

const reportY = (f: number) => {
  if (f < SLAM - 7) return 2.2;
  if (f < SLAM) return DESK_TOP + 1.4 * Math.pow(1 - (f - (SLAM - 7)) / 7, 2);
  return DESK_TOP + Math.max(0, 0.05 * Math.sin(((f - SLAM) / 6) * Math.PI)) * (f < SLAM + 6 ? 1 : 0);
};

const HANK_HEAD = headOf([HANK_SEAT[0], 0.56, HANK_SEAT[2]]);
const AI_HEAD = headOf([AI_SEAT[0], 0.56, AI_SEAT[2]], 0, 0.76);
const EVAL_HEAD = headOf([EVAL_SPOT[0], 0.94, EVAL_SPOT[2]]);
const HR = HANK_DESK.rot;
const AR = AI_DESK.rot;

export const SHOTS2: Shot[] = [
  // low angle on the Evaluator with the challenge on the screen
  {at: S.from, a: {pos: [0.6, 1.3, 0.25], tgt: [-0.55, 1.9, -2.6], fov: 50}, b: {pos: [0.55, 1.25, -0.25], tgt: [-0.55, 1.9, -2.6], fov: 50}},
  // the report slams onto Hank's desk
  {at: SLAM - 10, a: orbit(offset(HANK_HEAD, [0, -0.3, 0]), HR - 0.55, 0.28, 1.7, 42), b: orbit(offset(HANK_HEAD, [0, -0.25, 0]), HR - 0.5, 0.24, 1.45, 42)},
  // Hank: "Wait! I haven't even opened page two!" (wider for the paper storm)
  {at: SPLIT.to, a: orbit(offset(HANK_HEAD, [0, -0.05, 0]), HR - 0.3, 0.12, 1.5, 42), b: orbit(offset(HANK_HEAD, [0, 0.05, 0]), HR - 0.25, 0.16, 1.9, 46)},
  // "AI wins!" over Hank's shoulder to the Evaluator and the screen
  {at: cue('e03').from - 2, a: {pos: [-1.75, 1.8, 1.6], tgt: [-0.35, 1.85, -2.6], fov: 48}, b: {pos: [-1.6, 1.75, 1.3], tgt: [-0.35, 1.85, -2.6], fov: 46}},
];

const splitCams = (f: number): [ReturnType<typeof orbit>, ReturnType<typeof orbit>] => {
  const t = clamp((f - SPLIT.from) / (SPLIT.to - SPLIT.from));
  const top = orbit(offset(AI_HEAD, [0, -0.2, 0]), AR + 0.35, 0.18, 1.55 - 0.25 * t, 40);
  const bottom = orbit(offset(HANK_HEAD, [0, -0.22, 0]), HR - 0.4, 0.3, 1.5 - 0.2 * t, 40);
  return [top, bottom];
};

export const Scene2: React.FC<{frame: number}> = ({frame: f}) => {
  const coverOpen = kf(f, [[COVER_OPEN[0], 0], [COVER_OPEN[1], 1]]);
  const shot = camShake(shotCam(f, SHOTS2, S.to), impact(f, SLAM, 0.035, 10));
  const inSplit = f >= SPLIT.from && f < SPLIT.to;
  const aiProgress = clamp((f - SPLIT.from) / (cue('a02').from - SPLIT.from));
  return (
    <World
      frame={f}
      layout="competition"
      mood={MOOD_DAY}
      screen={{mode: f >= cue('e03').from ? 'q1win' : 'q1', t: clamp((f - SPLIT.from) / 32)}}
      hankLaptop={{mode: 'doc', t: f / 30}}
      aiLaptop={{mode: f >= cue('a02').from ? 'done' : f >= SPLIT.from - 4 ? 'progress' : 'code', t: f / 30, p: aiProgress}}
      hank={hank(f)}
      evaluator={evaluator(f)}
      ai={ai(f)}
      hankDesk={
        <>
          <group position={[REPORT_AT[0], reportY(f), REPORT_AT[2]]} rotation={[0, 0.15, 0]}>
            <Report thickness={f >= THROW ? 0.1 : 0.16} open={coverOpen} />
          </group>
          <group position={[0.42, DESK_TOP, -0.22]}>
            <Burger bites={1} />
          </group>
        </>
      }
      extras={<FlyingPapers flights={flights} frame={f} floor={0.01} />}
      cam={shot}
      split={inSplit ? splitCams(f) : undefined}
    />
  );
};
