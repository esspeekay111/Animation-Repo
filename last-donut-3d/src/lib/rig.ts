// Shared skeleton description for the three characters. A Pose is a set of joint
// rotations (radians, Euler XYZ) plus a root placement; a Face is the facial state.
// Characters are built as nested groups, so any pose works on Hank, the Evaluator
// and the robot alike.
//
// Conventions (character faces +Z when rotY = 0; its left side is +X):
//   shoulder  x < 0 swings the arm forward, z > 0 raises the LEFT arm sideways,
//             z < 0 raises the RIGHT arm sideways
//   elbow     < 0 bends the forearm forward/up
//   hip       x < 0 swings the thigh forward;   knee > 0 bends the shin back
//   neck/head x > 0 looks down, y > 0 turns to the character's left
import {lerp} from '../timeline';

export type V3 = [number, number, number];

export type Pose = {
  pos: V3; // root (pelvis) position in world space
  rotY: number; // root heading
  lean: number; // whole-body lean forward (+) / back (-) around the pelvis
  spine: V3;
  chest: V3;
  neck: V3;
  head: V3;
  shL: V3;
  elL: number;
  wrL: V3;
  shR: V3;
  elR: number;
  wrR: V3;
  hipL: V3;
  kneeL: number;
  ankL: number;
  hipR: V3;
  kneeR: number;
  ankR: number;
  fistL: number; // 0 open hand .. 1 fist
  fistR: number;
  pointR: number; // 1 = index finger extended (pointing)
  pointL: number;
};

export type Face = {
  blink: number; // 0 open .. 1 closed
  lookX: number; // pupils -1..1 (character's left = +)
  lookY: number; // -1 down .. 1 up
  brow: number; // -1 worried .. 0 neutral .. 1 raised (surprised)
  angry: number; // 0..1 inner brows down
  mouth: number; // 0 closed .. 1 wide open (lip sync adds to this)
  smile: number; // -1 frown .. 1 big smile
  wide: number; // 0..1 shocked eyes
  sweat: number; // 0..1 sweat drops
  squint: number; // 0..1 smug half-closed eyes
  oh: number; // 0..1 rounded "O" mouth
};

const Z: V3 = [0, 0, 0];

export const STAND: Pose = {
  pos: [0, 0.94, 0],
  rotY: 0,
  lean: 0,
  spine: Z,
  chest: Z,
  neck: Z,
  head: Z,
  shL: [0.05, 0, 0.12],
  elL: -0.18,
  wrL: Z,
  shR: [0.05, 0, -0.12],
  elR: -0.18,
  wrR: Z,
  hipL: [0, 0, 0.02],
  kneeL: 0.02,
  ankL: 0,
  hipR: [0, 0, -0.02],
  kneeR: 0.02,
  ankR: 0,
  fistL: 0.3,
  fistR: 0.3,
  pointR: 0,
  pointL: 0,
};

/** Sitting on a chair whose seat top is at y = seat (pelvis rests just above). */
export const sitPose = (seat = 0.5): Pose => ({
  ...STAND,
  pos: [0, seat + 0.06, 0],
  hipL: [-1.52, 0, 0.08],
  kneeL: 1.5,
  ankL: 0.02,
  hipR: [-1.52, 0, -0.08],
  kneeR: 1.5,
  ankR: 0.02,
  shL: [-0.35, 0, 0.12],
  elL: -0.9,
  shR: [-0.35, 0, -0.12],
  elR: -0.9,
});

export const NEUTRAL_FACE: Face = {
  blink: 0,
  lookX: 0,
  lookY: 0,
  brow: 0,
  angry: 0,
  mouth: 0,
  smile: 0.25,
  wide: 0,
  sweat: 0,
  squint: 0,
  oh: 0,
};

const lv = (a: V3, b: V3, t: number): V3 => [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)];

/** Blend two poses (t = 0 -> a, 1 -> b). */
export const mixPose = (a: Pose, b: Pose, t: number): Pose => {
  if (t <= 0) return a;
  if (t >= 1) return b;
  const out: Record<string, unknown> = {};
  for (const k of Object.keys(a) as (keyof Pose)[]) {
    const va = a[k];
    const vb = b[k];
    out[k] = Array.isArray(va) ? lv(va as V3, vb as V3, t) : lerp(va as number, vb as number, t);
  }
  return out as Pose;
};

export const mixFace = (a: Face, b: Face, t: number): Face => {
  if (t <= 0) return a;
  if (t >= 1) return b;
  const out: Record<string, number> = {};
  for (const k of Object.keys(a) as (keyof Face)[]) out[k] = lerp(a[k], b[k], t);
  return out as Face;
};

/** Add joint offsets on top of a pose (vectors are summed component-wise). */
export const addPose = (p: Pose, d: Partial<Pose>): Pose => {
  const out = {...p} as Record<string, unknown>;
  for (const k of Object.keys(d) as (keyof Pose)[]) {
    const v = d[k];
    const base = p[k];
    if (Array.isArray(v) && Array.isArray(base)) {
      out[k] = [base[0] + v[0], base[1] + v[1], base[2] + v[2]];
    } else if (typeof v === 'number' && typeof base === 'number') {
      out[k] = base + v;
    }
  }
  return out as Pose;
};

/** Deterministic natural blinking: a blink every ~2.6-3.6 s, offset per character. */
export const autoBlink = (frame: number, seed: number) => {
  const period = 84 + (seed % 5) * 7;
  const local = (frame + seed * 37) % period;
  if (local < 2) return local / 2;
  if (local < 5) return 1 - (local - 2) / 3;
  return 0;
};

/** Gentle idle breathing / sway offsets. */
export const idle = (frame: number, seed: number, amount = 1): Partial<Pose> => {
  const t = (frame + seed * 23) / 30;
  return {
    chest: [0.015 * Math.sin(t * 1.7) * amount, 0, 0],
    head: [0.02 * Math.sin(t * 1.1 + 1) * amount, 0.03 * Math.sin(t * 0.7) * amount, 0],
  };
};

/** Talking body language: small head bobs while a line plays. */
export const talkBob = (frame: number, energy: number): Partial<Pose> => ({
  head: [0.05 * Math.sin(frame * 0.55) * energy, 0.04 * Math.sin(frame * 0.31) * energy, 0.025 * Math.sin(frame * 0.23) * energy],
  chest: [0.02 * Math.sin(frame * 0.4) * energy, 0.03 * Math.sin(frame * 0.27) * energy, 0],
});

/** Walk cycle offsets (phase in cycles). Returns joint offsets and vertical bounce. */
export const walkCycle = (phase: number, amp = 1): {pose: Partial<Pose>; bob: number} => {
  const s = Math.sin(phase * Math.PI * 2);
  const c = Math.cos(phase * Math.PI * 2);
  return {
    pose: {
      hipL: [-0.45 * s * amp, 0, 0],
      hipR: [0.45 * s * amp, 0, 0],
      kneeL: Math.max(0, 0.7 * -c) * amp + 0.1,
      kneeR: Math.max(0, 0.7 * c) * amp + 0.1,
      shL: [0.35 * s * amp, 0, 0],
      shR: [-0.35 * s * amp, 0, 0],
      elL: -0.25 * amp,
      elR: -0.25 * amp,
      chest: [0, 0.06 * s * amp, 0],
    },
    bob: Math.abs(c) * 0.03 * amp,
  };
};
