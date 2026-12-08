// Story beats shared by the 3D scenes and the 2D overlay layer.
import {Big} from '../components/Overlays';
import {cue, DURATION, SCENES} from '../timeline';
import {env, kf, wf} from '../lib/anim';

/** Split screen during the report race (top: AI, bottom: Hank). */
export const SPLIT = {from: cue('e02').end - 10, to: cue('h02').from + 2};
/** Second split during the calculation (top: AI, bottom: Hank and his calculator). */
export const SPLIT3 = {from: cue('e04').end - 35, to: wf('a03', '4.8') - 5};
export const inSplit = (f: number) => (f >= SPLIT.from && f < SPLIT.to) || (f >= SPLIT3.from && f < SPLIT3.to);

/** Countdown shown on the divider: 10 s timer starting when the Evaluator finishes. */
export const splitTimer = (f: number) => Math.max(0, 10 - Math.floor((f - (cue('e02').end - 10)) / 3.2));

export const FREEZE_AT = cue('h11').end + 2;
export const THE_END_AT = FREEZE_AT + 6;

export const BIG_TEXTS: Big[] = [
  {text: 'THE LOSER\nGETS FIRED!', from: wf('e01', 'loser'), to: cue('e01').end + 14, color: '#ff4040', size: 120, y: 250},
  {text: 'AI WINS\nAGAIN!', from: wf('e05', 'ai'), to: wf('e05', 'hank') + 9, color: '#4fc3ff', size: 140, y: 250, tilt: 3},
  {text: 'INSUFFICIENT\nINFORMATION', from: wf('a05', 'insufficient'), to: cue('a05').end + 10, color: '#ff4a4a', size: 104, y: 250, glitch: true},
  {text: 'PROMOTED!', from: wf('e08', 'promoted'), to: cue('e08').end + 6, color: '#ffd23f', size: 150, y: 260, tilt: -5},
];

/** Darkened edges during the dramatic moments. */
export const vignetteAt = (f: number) =>
  Math.max(
    0.35 * env(f, cue('e05').from + 20, SCENES.s4.from + 2, 12, 2),
    0.7 * env(f, cue('e06').end, cue('h06').end - 10, 18, 24),
    0.25 * kf(f, [[FREEZE_AT, 0], [DURATION, 1]]),
  );
