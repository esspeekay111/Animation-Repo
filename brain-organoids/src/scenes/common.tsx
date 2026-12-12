// Shared scene plumbing: the camera + post-processing for a shot, and the lead scientist.
import React from 'react';
import {CameraRig} from '../components/CameraRig';
import {FX, PostFX} from '../components/PostFX';
import {LEAD, Outfit, Stickman, StickFace} from '../components/Stickman';
import {Cam} from '../lib/anim';
import {Pose, V3} from '../lib/rig';

const dist = (a: V3, b: V3) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);

/** Camera for the shot plus the film look (DoF focused at the camera's focus distance). */
export const Lens: React.FC<{cam: Cam; fx?: Partial<FX>; fill?: number}> = ({cam, fx, fill = 0}) => (
  <>
    <CameraRig cam={cam} />
    {fill > 0 ? <pointLight position={[cam.pos[0], cam.pos[1] + 0.35, cam.pos[2]]} intensity={fill} distance={4} decay={1.6} color="#dce9ff" /> : null}
    <PostFX fx={{focus: cam.focus ?? dist(cam.pos, cam.tgt), bokeh: 2 * (cam.aperture ?? 1), bloom: 1.15, threshold: 0.78, vignette: 0.6, grain: 0.05, ...fx}} />
  </>
);

export const Scientist: React.FC<{pose: Pose; face: StickFace; outfit?: Outfit; holdR?: React.ReactNode; holdL?: React.ReactNode}> = ({pose, face, outfit = LEAD, holdR, holdL}) => (
  <Stickman pose={pose} face={face} outfit={outfit} holdR={holdR} holdL={holdL} />
);

/** Head position (centre) of a standing stickman whose pelvis is at p (no lean). */
export const headOf = (p: V3): V3 => [p[0], p[1] + 0.66 + 0.56, p[2]];
