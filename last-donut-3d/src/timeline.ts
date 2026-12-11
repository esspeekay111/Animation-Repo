// One clock for the whole short. Every dialogue line, scene and beat is placed here in
// video frames (30 fps), derived from the measured length of each voice clip, so audio,
// lip sync, subtitles, animation and cameras all read the same numbers.
import voice from './data/voice.json';

export const FPS = 30;
export const WIDTH = 1080;
export const HEIGHT = 1920;
export const DURATION = 38 * FPS; // 1140 frames

export type Who = 'hank' | 'ai' | 'coworker';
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

// Line order with the pause (seconds) before each line. The long pauses are the action:
// the dash to the elevator, the printer, the dark break room, the lid.
const SEQ: [string, number][] = [
  ['c01', 0.5], ['h01', 0.45],
  ['h02', 2.88],
  ['h03', 4.86],
  ['h04', 6.23],
  ['a01', 3.64], ['h05', 0.35], ['a02', 0.4],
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

// Scene ranges [from, to).
const s2 = cue('h01').end + 15;
const s3 = cue('h02').end + 75;
const s4 = cue('h03').end + 80;
const s5 = cue('a01').from - 18;
const s6 = cue('a02').end + 25;
export const SCENES = {
  s1: {from: 0, to: s2}, // the office: the rumour
  s2: {from: s2, to: s3}, // the elevator
  s3: {from: s3, to: s4}, // the printer
  s4: {from: s4, to: s5}, // the dark break room, the box
  s5: {from: s5, to: s6}, // the AI
  s6: {from: s6, to: DURATION}, // the faceplant
};
export type SceneKey = keyof typeof SCENES;

/** Mouth openness (0..1) for `who` at a frame. */
export const speaking = (who: Who, frame: number): number => {
  for (const c of CUES) {
    if (c.who === who && frame >= c.from && frame < c.end) return c.mouth[frame - c.from] ?? 0;
  }
  return 0;
};

export const isTalking = (who: Who, frame: number) => CUES.some((c) => c.who === who && frame >= c.from - 2 && frame < c.end + 2);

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
export const prog = (f: number, a: number, b: number, ease = smooth) => ease((f - a) / Math.max(1, b - a));
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
export const backOut = (x: number, s = 1.70158) => {
  const t = clamp(x) - 1;
  return t * t * ((s + 1) * t + s) + 1;
};
export const springy = (x: number, k = 7) => {
  const t = Math.max(0, x);
  return 1 - Math.exp(-k * t) * Math.cos(t * k * 1.6);
};
