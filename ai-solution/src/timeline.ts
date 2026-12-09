// One clock for the whole film. Every scene, cut and beat is placed relative to the
// narration's sentence and word timings (src/data/narration.json, produced by
// voice/process.py), so recording a new narration re-times the whole video.
import narration from './data/narration.json';

export const FPS = 30;
export const WIDTH = 1080;
export const HEIGHT = 1920;

type Word = {w: string; s: number; e: number};
type Sentence = {id: string; text: string; start: number; end: number; words: Word[]};
const N = narration as unknown as {duration: number; frames: number; sentences: Sentence[]};

export const DURATION = N.frames;
export const SENTENCES = N.sentences;

const f = (sec: number) => Math.round(sec * FPS);

/** Start / end frame of sentence n (1-based, as numbered in the script). */
export const S = (n: number) => f(SENTENCES[n - 1].start);
export const E = (n: number) => f(SENTENCES[n - 1].end);

const norm = (x: string) => x.toLowerCase().replace(/[^a-z0-9'\-]/g, '');

/** Frame where a word of sentence n starts. `nth` picks a later occurrence (0-based). */
export const W = (n: number, word: string, nth = 0): number => {
  const ws = SENTENCES[n - 1].words;
  const exact = ws.filter((x) => norm(x.w) === norm(word));
  const hit = exact[nth] ?? ws.filter((x) => norm(x.w).includes(norm(word)))[nth];
  if (!hit) throw new Error(`"${word}" not found in sentence ${n}`);
  return f(hit.s);
};
/** Frame where a word of sentence n ends. */
export const WE = (n: number, word: string, nth = 0): number => {
  const ws = SENTENCES[n - 1].words;
  const exact = ws.filter((x) => norm(x.w) === norm(word));
  const hit = exact[nth] ?? ws.filter((x) => norm(x.w).includes(norm(word)))[nth];
  if (!hit) throw new Error(`"${word}" not found in sentence ${n}`);
  return f(hit.e);
};

/** Midpoint between the end of sentence n and the start of n+1: where cuts usually go. */
export const GAP = (n: number) => Math.round((E(n) + S(n + 1)) / 2);

// ---------------------------------------------------------------- scenes (frames)
export const SCENES = {
  s1: {from: 0, to: GAP(1)}, // fear of AI
  s2: {from: GAP(1), to: GAP(2)}, // jobs / misuse / threat
  s3: {from: GAP(2), to: GAP(4)}, // change the perspective + "Think about it."
  s4: {from: GAP(4), to: GAP(5)}, // AI as a solution
  s5: {from: GAP(5), to: GAP(7)}, // the risks
  s6: {from: GAP(7), to: GAP(9)}, // responsible development
  s7: {from: GAP(9), to: DURATION}, // the future
};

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
export const prog = (fr: number, a: number, b: number, ease = smooth) => ease((fr - a) / Math.max(1, b - a));
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
export const backOut = (x: number, s = 1.70158) => {
  const t = clamp(x) - 1;
  return t * t * ((s + 1) * t + s) + 1;
};
