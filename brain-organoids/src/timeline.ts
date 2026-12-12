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
// Six scenes, as in the brief. Every cut sits on a sentence gap or on the word that the
// new picture illustrates, so no image appears before its narration.
export const SCENES = {
  s1: {from: 0, to: GAP(1)}, // the lab, the hologram brain, the dive into the neurons
  s2: {from: GAP(1), to: GAP(3)}, // skin -> skin cells -> one cell -> stem cell
  s3: {from: GAP(3), to: GAP(5)}, // stem cells -> brain cells -> organoid
  s4: {from: GAP(5), to: GAP(8)}, // two organoids connect: the assembloid
  s5: {from: GAP(8), to: GAP(9)}, // research: activity, typical vs altered networks
  s6: {from: GAP(9), to: DURATION}, // possibilities, the brain, hope, sunrise, title
};

/** Shot boundaries (frames). Each shot runs until the next one starts. */
export const CUT = () => ({
  // scene 1
  lab: 0,
  face: W(1, 'grow') - 2,
  dive: W(1, 'without') - 3,
  // scene 2
  skin: SCENES.s2.from,
  sample: W(2, 'a') - 3,
  bench: GAP(2),
  tissue: W(3, 'those') - 3,
  reprogram: W(3, 'special') - 4,
  // scene 3
  colony: SCENES.s3.from,
  neurons: W(4, 'these') - 3,
  gather: GAP(4),
  inside: W(5, 'tiny') - 3,
  organoid: W(5, 'called') - 4,
  // scene 4
  scope: SCENES.s4.from,
  pair: GAP(6),
  bridge: W(7, 'allowing') - 4,
  assembloid: GAP(7),
  // scene 5
  eyepiece: SCENES.s5.from,
  activity: W(9, 'how') - 3,
  compare: W(9, 'what') - 3,
  models: W(9, 'and', 0) - 3,
  think: W(9, 'affect') - 4,
  // scene 6
  observe: SCENES.s6.from,
  spread: W(10, 'possibilities') - 3,
  brain: W(10, 'understanding') - 3,
  montage: W(10, 'and') - 3,
  hope: GAP(10),
  reveal: W(11, 'that') - 3,
  title: E(11) + 10,
  end: DURATION,
});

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
