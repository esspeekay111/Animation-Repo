// One frame of the 3D world: the office, the three characters, scene props and the
// camera (or two cameras for split screen). Every scene describes its frame as a
// WorldState and renders <World/>.
import React from 'react';
import {getInputProps} from 'remotion';
import {Cam} from '../lib/anim';
import {Face, Pose} from '../lib/rig';
import {LaptopState, ScreenState} from '../lib/textures';
import {CameraRig, SplitRenderer} from './CameraRig';
import {EVAL_LOOK, HANK_LOOK, Humanoid} from './Humanoid';
import {Mood, Office} from './Office';
import {Robot, RobotFace} from './Robot';

export type HumanActor = {pose: Pose; face: Face; holdR?: React.ReactNode; holdL?: React.ReactNode; visible?: boolean};
export type RobotActor = {pose: Pose; face: RobotFace; holdR?: React.ReactNode; holdL?: React.ReactNode; visible?: boolean};

export type WorldState = {
  frame: number;
  layout: 'competition' | 'exec';
  mood: Mood;
  screen: ScreenState;
  hankLaptop: LaptopState;
  aiLaptop: LaptopState;
  hank: HumanActor;
  evaluator: HumanActor;
  ai: RobotActor;
  hankDesk?: React.ReactNode;
  aiDesk?: React.ReactNode;
  extras?: React.ReactNode;
  cam: Cam;
  split?: [Cam, Cam];
  execRecline?: number;
};

// Optional camera override for inspection stills: --props '{"debugCam":{...}}'
const DEBUG_CAM = (getInputProps() as {debugCam?: Cam}).debugCam;

export const World: React.FC<WorldState> = (s) => (
  <>
    <Office
      frame={s.frame}
      mood={s.mood}
      screen={s.screen}
      hankLaptop={s.hankLaptop}
      aiLaptop={s.aiLaptop}
      layout={s.layout}
      hankDeskExtras={s.hankDesk}
      aiDeskExtras={s.aiDesk}
      execRecline={s.execRecline}
    />
    {s.hank.visible === false ? null : <Humanoid look={HANK_LOOK} pose={s.hank.pose} face={s.hank.face} frame={s.frame} holdR={s.hank.holdR} holdL={s.hank.holdL} />}
    {s.evaluator.visible === false ? null : (
      <Humanoid look={EVAL_LOOK} pose={s.evaluator.pose} face={s.evaluator.face} frame={s.frame} holdR={s.evaluator.holdR} holdL={s.evaluator.holdL} />
    )}
    {s.ai.visible === false ? null : <Robot pose={s.ai.pose} face={s.ai.face} frame={s.frame} holdR={s.ai.holdR} holdL={s.ai.holdL} />}
    {s.extras}
    {DEBUG_CAM ? <CameraRig cam={DEBUG_CAM} /> : s.split ? <SplitRenderer top={s.split[0]} bottom={s.split[1]} /> : <CameraRig cam={s.cam} />}
  </>
);
