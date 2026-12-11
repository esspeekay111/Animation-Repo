// Shared staging: base poses, gestures, typing, running and turning. Scenes layer timing on top.
import {addPose, idle, Pose, sitPose, STAND, V3, walkCycle} from '../lib/rig';
import {clamp, smooth} from '../timeline';
import {kfv} from '../lib/anim';

export const PELVIS_SIT = 0.56;
export const PELVIS_STAND = 0.94;

/** Seated at a desk, forearms resting on the keyboard. */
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

/** Seated upright in a chair, hands on the thighs. */
export const chairSit = (seat: V3, rot: number): Pose => ({
  ...sitPose(0.5),
  pos: [seat[0], PELVIS_SIT, seat[2]],
  rotY: rot,
  shL: [-0.45, 0, 0.12],
  elL: -0.75,
  shR: [-0.45, 0, -0.12],
  elR: -0.75,
});

export const standAt = (p: V3, rot: number): Pose => ({...STAND, pos: [p[0], PELVIS_STAND, p[2]], rotY: rot});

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
  pointR: {shR: [-1.45, 0, -0.08], elR: -0.12, wrR: [0, 0, 0], fistR: 1, pointR: 1} as Partial<Pose>,
  /** Reaching forward with the right hand, fingers open: "hold the door!" */
  reachR: {shR: [-1.5, 0.1, -0.15], elR: -0.05, wrR: [0, 0, 0], fistR: 0, pointR: 0} as Partial<Pose>,
  /** Hand cupped beside the mouth: a whisper. */
  whisperR: {shR: [-0.65, 0.55, -0.35], elR: -2.15, wrR: [0, 0, -0.3], fistR: 0.15, pointR: 0} as Partial<Pose>,
  shrug: {shL: [-0.35, 0, 0.55], elL: -1.35, wrL: [0, 0, 0], shR: [-0.35, 0, -0.55], elR: -1.35, wrR: [0, 0, 0], fistL: 0, fistR: 0} as Partial<Pose>,
  armsUp: {shL: [-0.4, 0, 2.5], elL: -0.4, shR: [-0.4, 0, -2.5], elR: -0.4, fistL: 0, fistR: 0} as Partial<Pose>,
  /** Both fists up in front of the chest: determined. */
  fistsUp: {shL: [-0.9, -0.2, 0.25], elL: -1.9, shR: [-0.9, 0.2, -0.25], elR: -1.9, fistL: 1, fistR: 1} as Partial<Pose>,
  /** Right fist pumped high. */
  fistPump: {shR: [-0.6, 0, -2.4], elR: -1.2, fistR: 1, pointR: 0} as Partial<Pose>,
  /** Arms raised over the head to shield it (ducking under paper). */
  shield: {shL: [-2.4, 0, 0.5], elL: -1.6, shR: [-2.4, 0, -0.5], elR: -1.6, fistL: 0.4, fistR: 0.4} as Partial<Pose>,
  /** Both hands on the table edge in front. */
  handsTable: {shL: [-1.0, 0, 0.15], elL: -0.55, shR: [-1.0, 0, -0.15], elR: -0.55, fistL: 0, fistR: 0} as Partial<Pose>,
  /** Right hand lifting a lid in front, slightly raised. */
  liftR: {shR: [-1.3, 0, -0.1], elR: -0.9, wrR: [-0.4, 0, 0], fistR: 0.6} as Partial<Pose>,
  /** Waving right arm (wave offset added separately on the wrist / elbow). */
  waveR: {shR: [-0.35, 0, -2.3], elR: -0.9, fistR: 0, pointR: 0} as Partial<Pose>,
  /** Arms hanging limp: defeat. */
  limp: {shL: [0.1, 0, 0.06], elL: -0.05, shR: [0.1, 0, -0.06], elR: -0.05, fistL: 0, fistR: 0} as Partial<Pose>,
  /** Flat on the floor, arms stretched forward. */
  splat: {shL: [-2.9, 0, 0.35], elL: -0.1, shR: [-2.9, 0, -0.35], elR: -0.1, fistL: 0, fistR: 0, hipL: [0.05, 0, 0.1], hipR: [0.05, 0, -0.1], kneeL: 0.1, kneeR: 0.1} as Partial<Pose>,
  restR: {shR: [0.05, 0, -0.12], elR: -0.18, fistR: 0.3, pointR: 0} as Partial<Pose>,
  restL: {shL: [0.05, 0, 0.12], elL: -0.18, fistL: 0.3, pointL: 0} as Partial<Pose>,
};

export const alive = (p: Pose, f: number, seed: number, amount = 1): Pose => addPose(p, idle(f, seed, amount));

/**
 * Walk or run along keyed positions (y ignored). Stride phase comes from the distance
 * travelled; running adds a forward lean and pumping arms.
 */
export const move = (f: number, path: [number, V3][], base: Pose, opts: {stride?: number; face?: number; run?: boolean} = {}): Pose => {
  const stride = opts.stride ?? (opts.run ? 1.5 : 1.05);
  const ease = (x: number) => smooth(x) * 0.3 + clamp(x) * 0.7;
  const at = (t: number) => kfv(t, path, ease);
  const p = at(f);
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
  const amp = clamp(speed / (opts.run ? 2.2 : 1.1));
  const w = walkCycle(dist / stride, amp * (opts.run ? 1.25 : 1));
  let posed = addPose({...base, pos: [p[0], base.pos[1], p[2]], rotY: heading}, w.pose);
  if (opts.run) {
    const s = Math.sin((dist / stride) * Math.PI * 2);
    posed = addPose(posed, {lean: 0.16 * amp, elL: -1.1 * amp, elR: -1.1 * amp, shL: [0.35 * s * amp, 0, 0], shR: [-0.35 * s * amp, 0, 0], fistL: 0.7, fistR: 0.7});
  }
  return {...posed, pos: [p[0], base.pos[1] + w.bob * (opts.run ? 1.6 : 1) - 0.02 * amp, p[2]]};
};

/** Smoothly turn a heading from a to b between frames f0..f1 (shortest way). */
export const turn = (f: number, f0: number, f1: number, a: number, b: number) => {
  let d = b - a;
  while (d > Math.PI) d -= Math.PI * 2;
  while (d < -Math.PI) d += Math.PI * 2;
  return a + d * smooth((f - f0) / Math.max(1, f1 - f0));
};

export const headingTo = (from: V3, to: V3) => Math.atan2(to[0] - from[0], to[2] - from[2]);

/** Rotate a local offset by a heading and add it to a base point. */
export const local = (base: V3, rot: number, d: V3): V3 => [
  base[0] + d[0] * Math.cos(rot) + d[2] * Math.sin(rot),
  base[1] + d[1],
  base[2] - d[0] * Math.sin(rot) + d[2] * Math.cos(rot),
];
