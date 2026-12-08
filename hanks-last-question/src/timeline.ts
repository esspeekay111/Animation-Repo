// One clock for the whole short. Every dialogue line, scene and beat is placed here
// in video frames (30 fps), derived from the measured length of each voice clip, so
// audio, lip sync, subtitles, animation and cameras all read the same numbers.
import voice from './data/voice.json';

export const FPS = 30;
export const WIDTH = 1080;
export const HEIGHT = 1920;
export const DURATION = 60 * FPS; // exactly 1800 frames

export type Who = 'hank' | 'ai' | 'evaluator';
export type Word = {w: string; s: number; e: number};
export type Cue = {
  id: string;
  who: Who;
  scene: number;
  text: string;
  from: number; // first frame of the clip
  dur: number; // frames
  end: number; // from + dur
  words: Word[]; // seconds, relative to the clip start
  mouth: number[]; // one value per frame of the clip, 0..1
};

type VoiceEntry = {who: Who; scene: number; text: string; dur: number; mouth: number[]; words: Word[]};
const V = voice as unknown as Record<string, VoiceEntry>;

// Line order with the pause (seconds) before each line. The pauses carry the beats:
// Hank freezing mid-chew, the calculator dying, the walk to the exit, the AI "processing".
const SEQ: [string, number][] = [
  ['e01', 0.18], ['h01', 0.2], ['a01', 0.1],
  ['e02', 0.22], ['a02', 0.2], ['h02', 0.1], ['e03', 0.12],
  ['e04', 0.22], ['a03', 0.12], ['h03', 0.1], ['e05', 0.35],
  ['h04', 0.7], ['e06', 0.15], ['h05', 0.22], ['a04', 0.22], ['a05', 0.5], ['h06', 0.2], ['e07', 0.12], ['h07', 0.1],
  ['e08', 0.2], ['h08', 0.1], ['e09', 0.1], ['a06', 0.12], ['h09', 0.1], ['a07', 0.1],
  ['h10', 0.15], ['a08', 0.1], ['h11', 0.1],
];

export const CUES: Cue[] = (() => {
  let t = 0;
  return SEQ.map(([id, gap]) => {
    const v = V[id];
    t += gap;
    const from = Math.round(t * FPS);
    t += v.dur;
    const dur = Math.round(v.dur * FPS);
    return {id, who: v.who, scene: v.scene, text: v.text, from, dur, end: from + dur, words: v.words, mouth: v.mouth};
  });
})();

const BY_ID: Record<string, Cue> = Object.fromEntries(CUES.map((c) => [c.id, c]));
export const cue = (id: string): Cue => BY_ID[id];

// Scene ranges [from, to). Cuts sit a few frames before the scene's first line.
const s2 = cue('e02').from - 4;
const s3 = cue('e04').from - 4;
const s4 = cue('e05').end + 6;
const s5 = cue('e08').from - 4;
const s6 = cue('h10').from - 4;
export const SCENES = {
  s1: {from: 0, to: s2},
  s2: {from: s2, to: s3},
  s3: {from: s3, to: s4},
  s4: {from: s4, to: s5},
  s5: {from: s5, to: s6},
  s6: {from: s6, to: DURATION},
};
export type SceneKey = keyof typeof SCENES;

/** Which voice is speaking at a frame, and the mouth openness for it (0..1). */
export const speaking = (who: Who, frame: number): number => {
  for (const c of CUES) {
    if (c.who === who && frame >= c.from && frame < c.end) {
      return c.mouth[frame - c.from] ?? 0;
    }
  }
  return 0;
};

export const isTalking = (who: Who, frame: number) =>
  CUES.some((c) => c.who === who && frame >= c.from - 2 && frame < c.end + 2);

// ---------------------------------------------------------------- easing helpers
export const clamp = (x: number, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const smooth = (x: number) => {
  const t = clamp(x);
  return t * t * (3 - 2 * t);
};
export const smoother = (x: number) => {
  const t = clamp(x);
  return t * t * t * (t * (t * 6 - 15) + 10);
};
/** Eased 0..1 progress between frames a and b. */
export const prog = (f: number, a: number, b: number, ease = smooth) => ease((f - a) / Math.max(1, b - a));
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
export const backOut = (x: number, s = 1.70158) => {
  const t = clamp(x) - 1;
  return t * t * ((s + 1) * t + s) + 1;
};
/** Damped spring overshoot 0..1 (for pops). */
export const springy = (x: number, k = 7) => {
  const t = Math.max(0, x);
  return 1 - Math.exp(-k * t) * Math.cos(t * k * 1.6);
};
