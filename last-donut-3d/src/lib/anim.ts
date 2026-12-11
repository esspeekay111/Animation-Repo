// Keyframes, envelopes and camera helpers used by the six scenes.
import {cue, clamp, lerp, smooth, speaking, Who} from '../timeline';
import {addPose, autoBlink, Face, NEUTRAL_FACE, Pose, talkBob, V3} from './rig';
import {ROBOT_FACE, RobotFace} from '../components/Robot';

export type Ease = (x: number) => number;
export const linear: Ease = (x) => clamp(x);
export const easeOut: Ease = (x) => 1 - Math.pow(1 - clamp(x), 3);
export const easeIn: Ease = (x) => Math.pow(clamp(x), 3);
export const easeInOut: Ease = smooth;
/** Gentle drift used for slow camera moves (starts moving immediately, settles softly). */
export const drift: Ease = (x) => {
  const t = clamp(x);
  return t * (1.5 - 0.5 * t * t) / 1.0;
};

/** Keyframed number. keys: [frame, value][] sorted by frame. */
export const kf = (f: number, keys: [number, number][], ease: Ease = smooth): number => {
  if (f <= keys[0][0]) return keys[0][1];
  for (let i = 0; i < keys.length - 1; i++) {
    const [f0, v0] = keys[i];
    const [f1, v1] = keys[i + 1];
    if (f < f1) return lerp(v0, v1, ease((f - f0) / Math.max(1, f1 - f0)));
  }
  return keys[keys.length - 1][1];
};

export const kfv = (f: number, keys: [number, V3][], ease: Ease = smooth): V3 => [
  kf(f, keys.map(([k, v]) => [k, v[0]]), ease),
  kf(f, keys.map(([k, v]) => [k, v[1]]), ease),
  kf(f, keys.map(([k, v]) => [k, v[2]]), ease),
];

export const lv = (a: V3, b: V3, t: number): V3 => [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)];

/** 0..1 window: rises over `att` frames from a, holds, and is back to 0 at b. */
export const env = (f: number, a: number, b: number, att = 6, rel = 8, ease: Ease = smooth) => {
  if (f <= a || f >= b) return 0;
  return Math.min(ease((f - a) / Math.max(1, att)), ease((b - f) / Math.max(1, rel)));
};

/** Frame where a word of a line starts (first word containing `w`, case-insensitive). */
export const wf = (id: string, w: string): number => {
  const c = cue(id);
  const n = (x: string) => x.toLowerCase().replace(/[^a-z0-9.\-]/g, '').replace(/\.+$/, '');
  const word = c.words.find((x) => n(x.w) === n(w)) ?? c.words.find((x) => x.w.toLowerCase().includes(w.toLowerCase()));
  if (!word) throw new Error(`word "${w}" not in ${id}`);
  return Math.round(c.from + word.s * 30);
};

/** Mix a pose toward a variant (partial absolute values) by weight w. */
export const toward = (p: Pose, variant: Partial<Pose>, w: number): Pose => {
  if (w <= 0) return p;
  const out = {...p} as Record<string, unknown>;
  for (const k of Object.keys(variant) as (keyof Pose)[]) {
    const a = p[k];
    const b = variant[k];
    if (Array.isArray(a) && Array.isArray(b)) out[k] = lv(a as V3, b as V3, w);
    else if (typeof a === 'number' && typeof b === 'number') out[k] = lerp(a, b, w);
  }
  return out as Pose;
};

/** Scale an additive offset. */
export const scaled = (d: Partial<Pose>, w: number): Partial<Pose> => {
  const out: Record<string, unknown> = {};
  for (const k of Object.keys(d) as (keyof Pose)[]) {
    const v = d[k];
    out[k] = Array.isArray(v) ? (v as V3).map((x) => x * w) : (v as number) * w;
  }
  return out as Partial<Pose>;
};

/** Human face with lip sync and blinking on top of an expression. */
export const humanFace = (who: Who, f: number, seed: number, p: Partial<Face> = {}): Face => {
  const base = {...NEUTRAL_FACE, ...p};
  const m = speaking(who, f);
  return {...base, mouth: Math.max(base.mouth, m * 0.95), blink: Math.max(base.blink, autoBlink(f, seed))};
};

export const robotFace = (f: number, p: Partial<RobotFace> = {}): RobotFace => {
  const base = {...ROBOT_FACE, ...p};
  return {...base, speak: Math.max(base.speak, speaking('ai', f)), blink: Math.max(base.blink, base.eye === 'normal' ? autoBlink(f, 3) : 0)};
};

/** Add talking head/chest motion while `who` speaks. */
export const withTalk = (p: Pose, who: Who, f: number, energy = 1): Pose => {
  const m = speaking(who, f);
  if (m <= 0.001) return p;
  return addPose(p, talkBob(f, energy * Math.min(1, 0.4 + m)));
};

// ------------------------------------------------------------------ camera
export type Cam = {pos: V3; tgt: V3; fov: number; roll?: number};
export type Shot = {at: number; a: Cam; b?: Cam; ease?: Ease; shake?: number};

/** Camera placed around a target: yaw 0 = in front (+z), pitch > 0 = above. */
export const orbit = (tgt: V3, yaw: number, pitch: number, dist: number, fov: number, roll = 0): Cam => ({
  pos: [tgt[0] + Math.sin(yaw) * Math.cos(pitch) * dist, tgt[1] + Math.sin(pitch) * dist, tgt[2] + Math.cos(yaw) * Math.cos(pitch) * dist],
  tgt,
  fov,
  roll,
});

/** Approximate head centre of a character standing/sitting at `pos` (pelvis). */
export const headOf = (pos: V3, rotY = 0, h = 0.73, fwd = 0.02): V3 => [pos[0] + Math.sin(rotY) * fwd, pos[1] + h, pos[2] + Math.cos(rotY) * fwd];

export const offset = (p: V3, d: V3): V3 => [p[0] + d[0], p[1] + d[1], p[2] + d[2]];

/** Pick the active shot and interpolate it. Adds a subtle hand-held drift. */
export const shotCam = (f: number, shots: Shot[], end: number): Cam => {
  let k = shots.length - 1;
  while (k > 0 && f < shots[k].at) k--;
  const s = shots[k];
  const to = shots[k + 1]?.at ?? end;
  const t = (s.ease ?? drift)((f - s.at) / Math.max(1, to - s.at));
  const b = s.b ?? s.a;
  const shake = s.shake ?? 1;
  const n = (a: number, b2: number) => Math.sin(f * a + b2) * 0.6 + Math.sin(f * a * 2.3 + b2 * 1.7) * 0.4;
  const hand: V3 = [n(0.05, 1) * 0.006 * shake, n(0.043, 2) * 0.005 * shake, 0];
  return {
    pos: offset(lv(s.a.pos, b.pos, t), hand),
    tgt: offset(lv(s.a.tgt, b.tgt, t), [hand[0] * 0.5, hand[1] * 0.5, 0]),
    fov: lerp(s.a.fov, b.fov, t),
    roll: lerp(s.a.roll ?? 0, b.roll ?? 0, t),
  };
};

/** Short camera shake (impacts), decaying from frame a. */
export const impact = (f: number, a: number, amp = 0.03, len = 12): V3 => {
  if (f < a || f > a + len) return [0, 0, 0];
  const d = 1 - (f - a) / len;
  return [Math.sin(f * 2.7) * amp * d, Math.cos(f * 3.3) * amp * d, 0];
};

export const camShake = (c: Cam, s: V3): Cam => ({...c, pos: offset(c.pos, s), tgt: offset(c.tgt, [s[0] * 0.6, s[1] * 0.6, 0])});
