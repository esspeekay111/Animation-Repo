// Shared staging for the cast: where each character sits or stands, base poses,
// reusable gestures and the walk helper. Scenes layer timing on top of these.
import {AI_DESK, EVAL_SPOT, HANK_DESK, seatOf} from '../lib/layout';
import {addPose, idle, Pose, sitPose, STAND, V3, walkCycle} from '../lib/rig';
import {clamp, smooth} from '../timeline';
import {kfv} from '../lib/anim';

export const HANK_SEAT = seatOf(HANK_DESK);
export const AI_SEAT = seatOf(AI_DESK);
export const PELVIS_SIT = 0.56;
export const PELVIS_STAND = 0.94;

/** Seated behind a desk with both forearms resting on the desk / keyboard. */
export const deskSit = (seat: V3, rot: number): Pose => ({
  ...sitPose(0.5),
  pos: [seat[0], PELVIS_SIT, seat[2]],
  rotY: rot,
  shL: [-0.62, -0.1, 0.1],
  elL: -1.2,
  wrL: [0.3, 0, 0],
  shR: [-0.62, 0.1, -0.1],
  elR: -1.2,
  wrR: [0.3, 0, 0],
  fistL: 0.15,
  fistR: 0.15,
});

export const standAt = (p: V3, rot: number): Pose => ({...STAND, pos: [p[0], PELVIS_STAND, p[2]], rotY: rot});

export const hankDesk = (): Pose => deskSit(HANK_SEAT, HANK_DESK.rot);
export const aiDesk = (): Pose => deskSit(AI_SEAT, AI_DESK.rot);
export const evalStand = (): Pose => standAt(EVAL_SPOT, 0);

/** Fast alternating finger/wrist motion over the keyboard. */
export const typing = (f: number, speed = 1, amp = 1): Partial<Pose> => ({
  elL: 0.08 * amp * Math.sin(f * 1.9 * speed),
  elR: 0.08 * amp * Math.sin(f * 1.9 * speed + 2.1),
  wrL: [0.18 * amp * Math.sin(f * 2.6 * speed + 1), 0, 0],
  wrR: [0.18 * amp * Math.sin(f * 2.6 * speed + 3), 0, 0],
  shL: [0.03 * amp * Math.sin(f * 1.3 * speed), 0, 0],
  shR: [0.03 * amp * Math.sin(f * 1.3 * speed + 1.4), 0, 0],
});

// ------------------------------------------------------------------ gestures (absolute joint values)
export const G = {
  /** Right index finger raised beside the face: "Wait!" */
  waitR: {shR: [-0.5, 0.2, -0.45], elR: -2.25, wrR: [0, 0, 0], fistR: 1, pointR: 1} as Partial<Pose>,
  /** Point forward with the right hand. */
  pointR: {shR: [-1.45, 0, -0.08], elR: -0.12, wrR: [0, 0, 0], fistR: 1, pointR: 1} as Partial<Pose>,
  pointL: {shL: [-1.45, 0, 0.08], elL: -0.12, wrL: [0, 0, 0], fistL: 1, pointL: 1} as Partial<Pose>,
  /** Both palms open, elbows out: "why?!" */
  shrug: {shL: [-0.35, 0, 0.55], elL: -1.35, wrL: [0, 0, 0], shR: [-0.35, 0, -0.55], elR: -1.35, wrR: [0, 0, 0], fistL: 0, fistR: 0} as Partial<Pose>,
  /** Arms crossed over the chest. */
  crossed: {shL: [-0.3, -0.95, 0.12], elL: -1.85, shR: [-0.3, 0.95, -0.12], elR: -1.85, fistL: 0.6, fistR: 0.6} as Partial<Pose>,
  /** Presenting toward the camera-left (screen-right of evaluator) with an open palm. */
  presentL: {shL: [-0.55, 0, 0.75], elL: -0.55, wrL: [0, 0, 0], fistL: 0} as Partial<Pose>,
  presentR: {shR: [-0.55, 0, -0.75], elR: -0.55, wrR: [0, 0, 0], fistR: 0} as Partial<Pose>,
  /** Both arms thrown up. */
  armsUp: {shL: [-0.4, 0, 2.5], elL: -0.4, shR: [-0.4, 0, -2.5], elR: -0.4, fistL: 0, fistR: 0} as Partial<Pose>,
  /** Thumb / hand to own chest ("I"). */
  chestR: {shR: [-0.55, 0.5, 0.25], elR: -2.0, fistR: 0.8, pointR: 0} as Partial<Pose>,
  /** Fists down by the hips, arms tense (angry). */
  fists: {shL: [0.05, 0, 0.42], elL: -0.55, shR: [0.05, 0, -0.42], elR: -0.55, fistL: 1, fistR: 1} as Partial<Pose>,
  /** Hand out, palm up, offering / asking (right). */
  offerR: {shR: [-1.05, 0.3, -0.25], elR: -0.65, wrR: [0, 0, 0], fistR: 0} as Partial<Pose>,
  /** Handshake arm (right) reaching forward. */
  shakeR: {shR: [-0.95, 0.25, 0.05], elR: -0.55, fistR: 0.55} as Partial<Pose>,
  /** Hands behind head (relaxed boss). */
  behindHead: {shL: [-0.2, 0, 2.6], elL: -2.4, shR: [-0.2, 0, -2.6], elR: -2.4, fistL: 0.4, fistR: 0.4} as Partial<Pose>,
  /** Arm hanging relaxed. */
  restR: {shR: [0.05, 0, -0.12], elR: -0.18, fistR: 0.3, pointR: 0} as Partial<Pose>,
  restL: {shL: [0.05, 0, 0.12], elL: -0.18, fistL: 0.3, pointL: 0} as Partial<Pose>,
};

/** Idle breathing on a pose. */
export const alive = (p: Pose, f: number, seed: number, amount = 1): Pose => addPose(p, idle(f, seed, amount));

// ------------------------------------------------------------------ walking
/**
 * Walk along keyed positions (y ignored). Returns the pose root, heading and a
 * walking body pose layered on `base` with stride phase from distance travelled.
 */
export const walk = (f: number, path: [number, V3][], base: Pose, opts: {stride?: number; face?: number} = {}): Pose => {
  const stride = opts.stride ?? 1.05;
  const ease = (x: number) => smooth(x) * 0.35 + clamp(x) * 0.65;
  const at = (t: number) => kfv(t, path, ease);
  const p = at(f);
  // distance travelled and current speed
  let dist = 0;
  let prev = at(path[0][0]);
  for (let t = path[0][0] + 1; t <= f; t++) {
    const q = at(t);
    dist += Math.hypot(q[0] - prev[0], q[2] - prev[2]);
    prev = q;
  }
  const ahead = at(f + 1);
  const behind = at(f - 1);
  const vx = ahead[0] - behind[0];
  const vz = ahead[2] - behind[2];
  const speed = (Math.hypot(vx, vz) / 2) * 30; // m/s
  const heading = speed > 0.05 ? Math.atan2(vx, vz) : opts.face ?? base.rotY;
  const amp = clamp(speed / 1.1);
  const w = walkCycle(dist / stride, amp);
  const posed = addPose({...base, pos: [p[0], base.pos[1], p[2]], rotY: heading}, w.pose);
  return {...posed, pos: [p[0], base.pos[1] + w.bob - 0.02 * amp, p[2]]};
};

/** Smoothly turn a heading from a to b between frames f0..f1 (shortest way). */
export const turn = (f: number, f0: number, f1: number, a: number, b: number) => {
  let d = b - a;
  while (d > Math.PI) d -= Math.PI * 2;
  while (d < -Math.PI) d += Math.PI * 2;
  return a + d * smooth((f - f0) / Math.max(1, f1 - f0));
};

/** Heading that makes a character at `from` face point `to`. */
export const headingTo = (from: V3, to: V3) => Math.atan2(to[0] - from[0], to[2] - from[2]);

// ------------------------------------------------------------------ lighting moods
import {Mood, MOOD_DAY} from '../components/Office';
import {lerp} from '../timeline';
export {MOOD_DAY};
export const MOOD_FIRED: Mood = {amb: 0.45, sun: 0.25, warm: 0.55, cool: 0.7, screen: 1.3, suspense: 0.35, party: 0, spot: 0.55};
export const MOOD_SUSPENSE: Mood = {amb: 0.32, sun: 0.1, warm: 0.45, cool: 1.25, screen: 0.9, suspense: 1, party: 0, spot: 1};
export const MOOD_PARTY: Mood = {amb: 1.05, sun: 1, warm: 1.25, cool: 0.8, screen: 1.1, suspense: 0, party: 1, spot: 0};
export const mixMood = (a: Mood, b: Mood, t: number): Mood => {
  const out = {} as Record<string, number>;
  for (const k of Object.keys(a) as (keyof Mood)[]) out[k] = lerp(a[k], b[k], clamp(t));
  return out as Mood;
};

// ------------------------------------------------------------------ stage marks (scenes 4-5)
export const EXIT_START: V3 = [-3.7, 0, 1.15];
export const AT_EXIT: V3 = [-4.55, 0, 1.0];
export const HANK_STAGE: V3 = [-0.55, 0, -0.6];
export const EVAL_NEAR: V3 = [0.02, 0, -1.48];
export const AI_STAND: V3 = [AI_SEAT[0] + 0.05, 0, AI_SEAT[2] + 0.05];
