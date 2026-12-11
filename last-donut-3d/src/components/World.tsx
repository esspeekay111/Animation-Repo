// One frame of the 3D world: the set for the current scene, the characters on stage, any
// scene props, and the camera. Every scene describes its frame as a WorldState.
import React from 'react';
import {getInputProps} from 'remotion';
import {Cam} from '../lib/anim';
import {Face, Pose} from '../lib/rig';
import {CameraRig} from './CameraRig';
import {HANK_LOOK, HumanLook, Humanoid} from './Humanoid';
import {Robot, RobotFace} from './Robot';

export type HumanActor = {pose: Pose; face: Face; look?: HumanLook; holdR?: React.ReactNode; holdL?: React.ReactNode};
export type RobotActor = {pose: Pose; face: RobotFace; holdR?: React.ReactNode; holdL?: React.ReactNode};

export type WorldState = {
  frame: number;
  set: React.ReactNode;
  hank?: HumanActor;
  others?: HumanActor[];
  ai?: RobotActor;
  props?: React.ReactNode;
  cam: Cam;
};

// Optional camera override for inspection stills: --props '{"debugCam":{...}}'
const DEBUG_CAM = (getInputProps() as {debugCam?: Cam}).debugCam;

export const World: React.FC<WorldState> = (s) => (
  <>
    {s.set}
    {s.hank ? <Humanoid look={s.hank.look ?? HANK_LOOK} pose={s.hank.pose} face={s.hank.face} frame={s.frame} holdR={s.hank.holdR} holdL={s.hank.holdL} /> : null}
    {(s.others ?? []).map((o, i) => (
      <Humanoid key={i} look={o.look ?? HANK_LOOK} pose={o.pose} face={o.face} frame={s.frame} holdR={o.holdR} holdL={o.holdL} />
    ))}
    {s.ai ? <Robot pose={s.ai.pose} face={s.ai.face} frame={s.frame} holdR={s.ai.holdR} holdL={s.ai.holdL} /> : null}
    {s.props}
    <CameraRig cam={DEBUG_CAM ?? s.cam} />
  </>
);
