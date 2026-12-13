// Shared staging helpers: poses, gestures, faces with natural blinking, walking.
import {FACE, PELVIS, STICK, STICK_SIT, StickFace} from '../components/Stickman';
import {kfv} from '../lib/anim';
import {addPose, autoBlink, idle, Pose, V3, walkCycle} from '../lib/rig';
import {clamp, smooth} from '../timeline';

export const at = (p: V3, rotY = 0): Pose => ({...STICK, pos: [p[0], PELVIS + p[1], p[2]], rotY});
export const sitAt = (p: V3, rotY = 0, seat = 0.46): Pose => ({...STICK_SIT(seat), pos: [p[0], seat + 0.04 + p[1], p[2]], rotY});

/** Stickman face with an expression and natural blinking. */
export const sface = (f: number, expr: Partial<StickFace> = {}, seed = 1): StickFace => {
  const base = {...FACE, ...expr};
  return {...base, blink: Math.max(base.blink, autoBlink(f, seed))};
};
export const mixFace = (a: Partial<StickFace>, b: Partial<StickFace>, t: number): Partial<StickFace> => {
  const out: Record<string, number> = {};
  const keys = new Set([...Object.keys(a), ...Object.keys(b)]) as Set<keyof StickFace>;
  for (const k of keys) {
    const va = a[k] ?? FACE[k];
    const vb = b[k] ?? FACE[k];
    out[k] = va + (vb - va) * clamp(t);
  }
  return out as Partial<StickFace>;
};

export const alive = (p: Pose, f: number, seed = 1, amount = 1): Pose => addPose(p, idle(f, seed, amount));

// ------------------------------------------------------------------ gestures (absolute joint values)
export const G = {
  // arms relaxed at the sides
  rest: {shL: [0.05, 0, 0.16], elL: -0.15, shR: [0.05, 0, -0.16], elR: -0.15, fistL: 0.3, fistR: 0.3} as Partial<Pose>,
  // hands raised defensively (fear)
  defend: {shL: [-1.0, 0.3, 0.35], elL: -1.5, shR: [-1.0, -0.3, -0.35], elR: -1.5, fistL: 0.2, fistR: 0.2} as Partial<Pose>,
  // hugging himself (anxiety)
  hug: {shL: [-0.55, -0.9, 0.2], elL: -1.9, shR: [-0.55, 0.9, -0.2], elR: -1.9, fistL: 0.5, fistR: 0.5} as Partial<Pose>,
  // hand to chin (thinking)
  chin: {shR: [-0.6, 0.6, 0.1], elR: -2.3, wrR: [0.3, 0, 0], fistR: 0.6} as Partial<Pose>,
  // open palm raised in front (a light appears above it)
  palmUpR: {shR: [-0.95, 0.15, -0.15], elR: -0.9, wrR: [0.9, 0, 0], fistR: 0} as Partial<Pose>,
  // reaching out to a holo interface (right)
  touchR: {shR: [-1.25, 0.2, -0.1], elR: -0.35, wrR: [0.4, 0, 0], fistR: 0.6, pointR: 1} as Partial<Pose>,
  touchL: {shL: [-1.25, -0.2, 0.1], elL: -0.35, wrL: [0.4, 0, 0], fistL: 0.6, pointL: 1} as Partial<Pose>,
  // both hands working a console
  console: {shL: [-0.85, -0.15, 0.12], elL: -0.9, wrL: [0.6, 0, 0], shR: [-0.85, 0.15, -0.12], elR: -0.9, wrR: [0.6, 0, 0], fistL: 0.2, fistR: 0.2} as Partial<Pose>,
  // typing on a desk
  type: {shL: [-0.55, -0.1, 0.08], elL: -1.25, wrL: [0.3, 0, 0], shR: [-0.55, 0.1, -0.08], elR: -1.25, wrR: [0.3, 0, 0], fistL: 0.15, fistR: 0.15} as Partial<Pose>,
  // spreading both hands to expand a hologram
  expand: {shL: [-1.05, 0, 0.75], elL: -0.35, shR: [-1.05, 0, -0.75], elR: -0.35, fistL: 0, fistR: 0} as Partial<Pose>,
  // pointing forward
  pointR: {shR: [-1.4, 0, -0.06], elR: -0.1, wrR: [0, 0, 0], fistR: 1, pointR: 1} as Partial<Pose>,
  // hands on hips (confident)
  hips: {shL: [0.15, 0, 0.55], elL: -1.6, shR: [0.15, 0, -0.55], elR: -1.6, fistL: 0.8, fistR: 0.8} as Partial<Pose>,
};

/** Fast fingers on a keyboard. */
export const typing = (f: number, speed = 1, amp = 1): Partial<Pose> => ({
  elL: 0.09 * amp * Math.sin(f * 1.9 * speed),
  elR: 0.09 * amp * Math.sin(f * 1.9 * speed + 2.1),
  wrL: [0.2 * amp * Math.sin(f * 2.6 * speed + 1), 0, 0],
  wrR: [0.2 * amp * Math.sin(f * 2.6 * speed + 3), 0, 0],
});

/** Walk along keyed ground positions; heading follows the motion. */
export const walk = (f: number, path: [number, V3][], base: Pose, opts: {stride?: number; face?: number} = {}): Pose => {
  const stride = opts.stride ?? 0.75;
  const ease = (x: number) => smooth(x) * 0.4 + clamp(x) * 0.6;
  const pos = (t: number) => kfv(t, path, ease);
  const p = pos(f);
  let dist = 0;
  let prev = pos(path[0][0]);
  for (let t = path[0][0] + 1; t <= f; t++) {
    const q = pos(t);
    dist += Math.hypot(q[0] - prev[0], q[2] - prev[2]);
    prev = q;
  }
  const a = pos(f + 1);
  const b = pos(f - 1);
  const speed = (Math.hypot(a[0] - b[0], a[2] - b[2]) / 2) * 30;
  const heading = speed > 0.05 ? Math.atan2(a[0] - b[0], a[2] - b[2]) : opts.face ?? base.rotY;
  const amp = clamp(speed / 0.9);
  const w = walkCycle(dist / stride, amp);
  const posed = addPose({...base, pos: [p[0], base.pos[1], p[2]], rotY: heading}, w.pose);
  return {...posed, pos: [p[0], base.pos[1] + w.bob * 0.6, p[2]]};
};

export const turn = (f: number, f0: number, f1: number, a: number, b: number) => {
  let d = b - a;
  while (d > Math.PI) d -= Math.PI * 2;
  while (d < -Math.PI) d += Math.PI * 2;
  return a + d * smooth((f - f0) / Math.max(1, f1 - f0));
};

export const headingTo = (from: V3, to: V3) => Math.atan2(to[0] - from[0], to[2] - from[2]);

// ------------------------------------------------------------------ the scientist
/** Look up (e.g. at a hologram): neck and head tilted back by k (0..1). */
export const lookUp = (k: number): Partial<Pose> => ({neck: [-0.22 * k, 0, 0], head: [-0.28 * k, 0, 0]});
/** Lean over a bench / microscope: forward lean with the head bowed. */
export const leanIn = (k: number): Partial<Pose> => ({lean: 0.32 * k, neck: [0.18 * k, 0, 0], head: [0.22 * k, 0, 0]});

export const POSE = {
  // hands working at a bench or hood (both forearms forward)
  bench: {shL: [-0.75, -0.2, 0.1], elL: -1.05, wrL: [0.4, 0, 0], shR: [-0.8, 0.2, -0.1], elR: -1.0, wrR: [0.3, 0, 0], fistL: 0.4, fistR: 0.6} as Partial<Pose>,
  // right hand raised to eye level, holding something up to look at it
  holdUp: {shR: [-1.25, 0.15, -0.55], elR: -0.75, wrR: [0.35, 0, 0], fistR: 0.7} as Partial<Pose>,
  // both hands at the microscope focus knobs
  scope: {shL: [-0.55, -0.3, 0.25], elL: -1.25, wrL: [0.3, 0, 0], shR: [-0.55, 0.3, -0.25], elR: -1.25, wrR: [0.3, 0, 0], fistL: 0.5, fistR: 0.5} as Partial<Pose>,
  // placing something down in front (right hand low and forward)
  place: {shR: [-0.95, 0.15, -0.05], elR: -0.55, wrR: [0.3, 0, 0], fistR: 0.7} as Partial<Pose>,
};
