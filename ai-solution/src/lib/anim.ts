// Keyframes, envelopes and camera helpers used by the scenes.
import {clamp, lerp, smooth} from '../timeline';
import {Pose, V3} from './rig';

export type Ease = (x: number) => number;
export const linear: Ease = (x) => clamp(x);
export const easeOut: Ease = (x) => 1 - Math.pow(1 - clamp(x), 3);
export const easeIn: Ease = (x) => Math.pow(clamp(x), 3);
export const easeInOut: Ease = smooth;
/** Slow camera drift: starts moving at once, settles softly. */
export const drift: Ease = (x) => {
  const t = clamp(x);
  return t * (1.5 - 0.5 * t * t);
};

/** Keyframed number. keys: [frame, value][] sorted by frame. */
export const kf = (f: number, keys: [number, number][], ease: Ease = smooth): number => {
  if (f <= keys[0][0]) return keys[0][1];
  for (let i = 0; i < keys.length - 1; i++) {
    const [f0, v0] = keys[i];
    const [f1, v1] = keys[i + 1];
    if (f < f1) return lerp(v0, v1, ease(clamp((f - f0) / Math.max(1, f1 - f0))));
  }
  return keys[keys.length - 1][1];
};

export const lv = (a: V3, b: V3, t: number): V3 => [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)];

export const kfv = (f: number, keys: [number, V3][], ease: Ease = smooth): V3 => [
  kf(f, keys.map(([k, v]) => [k, v[0]]), ease),
  kf(f, keys.map(([k, v]) => [k, v[1]]), ease),
  kf(f, keys.map(([k, v]) => [k, v[2]]), ease),
];

/** 0..1 window: rises over `att` frames from a, holds, and is back to 0 at b. */
export const env = (f: number, a: number, b: number, att = 6, rel = 8, ease: Ease = smooth) => {
  if (f <= a || f >= b) return 0;
  return Math.min(ease(clamp((f - a) / Math.max(1, att))), ease(clamp((b - f) / Math.max(1, rel))));
};

/** 0 before a, 1 after b, eased in between. */
export const ramp = (f: number, a: number, b: number, ease: Ease = smooth) => ease(clamp((f - a) / Math.max(1, b - a)));

/** Mix a pose toward a variant (partial absolute values) by weight w. */
export const toward = (p: Pose, variant: Partial<Pose>, w: number): Pose => {
  if (w <= 0) return p;
  const out = {...p} as Record<string, unknown>;
  for (const k of Object.keys(variant) as (keyof Pose)[]) {
    const a = p[k];
    const b = variant[k];
    if (Array.isArray(a) && Array.isArray(b)) out[k] = lv(a as V3, b as V3, Math.min(1, w));
    else if (typeof a === 'number' && typeof b === 'number') out[k] = lerp(a, b, Math.min(1, w));
  }
  return out as Pose;
};

// deterministic noise for organic motion
export const noise = (t: number, seed = 0) =>
  Math.sin(t * 1.31 + seed * 12.9) * 0.5 + Math.sin(t * 2.17 + seed * 7.3) * 0.3 + Math.sin(t * 3.71 + seed * 3.1) * 0.2;

export const hash = (i: number) => {
  const x = Math.sin(i * 127.1 + 311.7) * 43758.5453;
  return x - Math.floor(x);
};

// ------------------------------------------------------------------ camera
export type Cam = {pos: V3; tgt: V3; fov: number; roll?: number; focus?: number; aperture?: number};
export type Shot = {at: number; a: Cam; b?: Cam; ease?: Ease; shake?: number};

/** Camera around a target: yaw 0 = in front (+z), pitch > 0 = above. Focus defaults to the target. */
export const orbit = (tgt: V3, yaw: number, pitch: number, dist: number, fov: number, extra: Partial<Cam> = {}): Cam => ({
  pos: [tgt[0] + Math.sin(yaw) * Math.cos(pitch) * dist, tgt[1] + Math.sin(pitch) * dist, tgt[2] + Math.cos(yaw) * Math.cos(pitch) * dist],
  tgt,
  fov,
  focus: dist,
  ...extra,
});

export const offset = (p: V3, d: V3): V3 => [p[0] + d[0], p[1] + d[1], p[2] + d[2]];
const dist3 = (a: V3, b: V3) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);

/** Pick the active shot and interpolate it, with a subtle hand-held drift. */
export const shotCam = (f: number, shots: Shot[], end: number): Cam => {
  let k = shots.length - 1;
  while (k > 0 && f < shots[k].at) k--;
  const s = shots[k];
  const to = shots[k + 1]?.at ?? end;
  const t = (s.ease ?? drift)((f - s.at) / Math.max(1, to - s.at));
  const b = s.b ?? s.a;
  const shake = s.shake ?? 1;
  const n = (a: number, ph: number) => Math.sin(f * a + ph) * 0.6 + Math.sin(f * a * 2.3 + ph * 1.7) * 0.4;
  const hand: V3 = [n(0.045, 1) * 0.008 * shake, n(0.038, 2) * 0.006 * shake, 0];
  const pos = offset(lv(s.a.pos, b.pos, t), hand);
  const tgt = offset(lv(s.a.tgt, b.tgt, t), [hand[0] * 0.5, hand[1] * 0.5, 0]);
  const fa = s.a.focus ?? dist3(s.a.pos, s.a.tgt);
  const fb = b.focus ?? dist3(b.pos, b.tgt);
  return {
    pos,
    tgt,
    fov: lerp(s.a.fov, b.fov, t),
    roll: lerp(s.a.roll ?? 0, b.roll ?? 0, t),
    focus: lerp(fa, fb, t),
    aperture: lerp(s.a.aperture ?? 1, b.aperture ?? 1, t),
  };
};

/** Blend two cameras (for cross-dissolves / continuous moves across shots). */
export const mixCam = (a: Cam, b: Cam, t: number): Cam => ({
  pos: lv(a.pos, b.pos, t),
  tgt: lv(a.tgt, b.tgt, t),
  fov: lerp(a.fov, b.fov, t),
  roll: lerp(a.roll ?? 0, b.roll ?? 0, t),
  focus: lerp(a.focus ?? dist3(a.pos, a.tgt), b.focus ?? dist3(b.pos, b.tgt), t),
  aperture: lerp(a.aperture ?? 1, b.aperture ?? 1, t),
});
