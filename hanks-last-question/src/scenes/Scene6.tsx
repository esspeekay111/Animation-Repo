// SCENE 6 — The new boss. Hank leans back in the executive chair with his feet on the
// desk; his AI assistant stands beside him holding the coffee (it brought it after
// all). Last exchange, Hank looks into the camera, freeze frame, THE END.
import React from 'react';
import {Mug} from '../components/Props';
import {World} from '../components/World';
import {env, humanFace, kf, orbit, robotFace, Shot, shotCam, toward, wf, withTalk} from '../lib/anim';
import {EXEC_CHAIR_BACK, EXEC_DESK} from '../lib/layout';
import {addPose, Pose, STAND} from '../lib/rig';
import {cue, SCENES} from '../timeline';
import {alive, G, MOOD_DAY, PELVIS_STAND, standAt} from './cast';

const S = SCENES.s6;
const SEAT: [number, number, number] = [EXEC_DESK.pos[0], 0.72, EXEC_DESK.pos[2] + EXEC_CHAIR_BACK];
const AI_POS: [number, number, number] = [EXEC_DESK.pos[0] + 0.9, 0, EXEC_DESK.pos[2] + EXEC_CHAIR_BACK + 0.15];
const AI_HEADING = -0.6;

/** Reclined, feet up on the desk, ankles crossed. */
const BOSS: Pose = {
  ...STAND,
  pos: SEAT,
  rotY: 0,
  lean: -0.32,
  spine: [-0.05, 0, 0],
  hipL: [-1.74, 0, -0.07],
  kneeL: 0.55,
  ankL: -0.3,
  hipR: [-1.8, 0, 0.11],
  kneeR: 0.5,
  ankR: -0.3,
  ...G.behindHead,
} as Pose;

const POINT_AI: Partial<Pose> = {shL: [-1.2, 0, 0.55], elL: -0.15, wrL: [0, 0, 0], fistL: 1, pointL: 1};

const hank = (f: number) => {
  let p = alive(BOSS, f, 1, 0.8);
  // "Double it!" — points at his assistant
  const point = env(f, wf('h10', 'double') - 5, cue('h10').end + 10, 4, 8);
  p = toward(p, POINT_AI, point);
  p = addPose(p, {chest: [0, 0.3 * point, 0], head: [0, 0.4 * point, 0]});
  // looks at the AI while it answers, then into the camera
  const toAi = env(f, cue('a08').from - 4, cue('h11').from, 6, 6);
  p = addPose(p, {neck: [0, 0.35 * toAi, 0], head: [0, 0.35 * toAi, 0]});
  const toCam = kf(f, [[cue('h11').from - 2, 0], [cue('h11').from + 6, 1]]);
  p = addPose(p, {head: [0.12 * toCam, 0, -0.08 * toCam]});
  p = withTalk(p, 'hank', f, 1);
  const face = humanFace('hank', f, 1, {
    smile: kf(f, [[S.from, 0.75], [cue('a08').from, 0.75], [cue('a08').from + 8, 0.2], [cue('h11').from, 0.4], [cue('h11').from + 6, 1]]),
    squint: 0.35 + 0.2 * toCam,
    brow: kf(f, [[cue('a08').from, 0.2], [cue('a08').from + 8, -0.4], [cue('h11').from, -0.2], [cue('h11').from + 6, 0.7]]),
    lookX: toAi * 0.7,
    lookY: toCam * 0.1,
  });
  return {pose: p, face};
};

const MUG_HOLD: Partial<Pose> = {shR: [-0.75, 0.25, 0.05], elR: -1.15, wrR: [0, 0, 0], fistR: 0.6};

const ai = (f: number) => {
  let p = alive(standAt(AI_POS, AI_HEADING), f, 3);
  p = toward(p, MUG_HOLD, 1);
  const calc = env(f, wf('a08', 'mathematically') - 4, wf('a08', 'unjustified') + 6, 4, 6);
  p = addPose(p, {head: [-0.08 * calc, 0, 0.12 * calc]});
  // glances at Hank when spoken to
  p = addPose(p, {neck: [0, 0.35 * env(f, cue('h10').from, cue('a08').end + 6, 8, 8), 0]});
  p = withTalk(p, 'ai', f, 0.5);
  const face = robotFace(f, {
    eye: calc > 0.4 ? 'scan' : f > cue('h11').from ? 'confused' : 'normal',
    tilt: 0.22 * env(f, cue('h11').from + 6, S.to + 40, 8, 4),
    question: env(f, cue('h11').end - 4, S.to + 40, 6, 4),
    lookX: 0.5,
  });
  const mug = (
    <group rotation={[1.9, 0, 0]} position={[0, 0.02, 0.02]}>
      <Mug steam={1} frame={f} />
    </group>
  );
  return {pose: p, face, holdR: mug};
};

const evaluator = (f: number) => ({
  pose: {...standAt([-3, 0, -3], 0), pos: [-30, -10, -30]} as Pose,
  face: humanFace('evaluator', f, 2),
  visible: false,
});

const HANK_HEAD: [number, number, number] = [SEAT[0], SEAT[1] + 0.68, SEAT[2] - 0.22];
const AI_HEAD: [number, number, number] = [AI_POS[0], PELVIS_STAND + 0.76, AI_POS[2]];

export const SHOTS6: Shot[] = [
  // the new boss, feet on the desk, assistant with the coffee
  {at: S.from, a: {pos: [0.5, 1.2, 1.5], tgt: [0.35, 1.12, -2.0], fov: 42}, b: {pos: [0.45, 1.18, 1.0], tgt: [0.33, 1.14, -2.0], fov: 42}},
  // "That is mathematically unjustified."
  {at: cue('a08').from - 2, a: orbit([AI_HEAD[0], AI_HEAD[1] - 0.15, AI_HEAD[2]], AI_HEADING + 0.2, 0.02, 1.55, 38), b: orbit([AI_HEAD[0], AI_HEAD[1] - 0.13, AI_HEAD[2]], AI_HEADING + 0.2, 0.02, 1.3, 38)},
  // "Neither was firing me!" — into the camera, freeze
  {at: cue('h11').from - 2, a: orbit(HANK_HEAD, 0.1, 0.1, 1.2, 34), b: orbit(HANK_HEAD, 0.08, 0.08, 0.92, 34)},
];

export const Scene6: React.FC<{frame: number}> = ({frame: f}) => (
  <World
    frame={f}
    layout="exec"
    mood={MOOD_DAY}
    screen={{mode: 'promoted', t: f / 30}}
    hankLaptop={{mode: 'off', t: 0}}
    aiLaptop={{mode: 'off', t: 0}}
    hank={hank(f)}
    evaluator={evaluator(f)}
    ai={ai(f)}
    cam={shotCam(f, SHOTS6, cue('h11').end + 2)}
  />
);
