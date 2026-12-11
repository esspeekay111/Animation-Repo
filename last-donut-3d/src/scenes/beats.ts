// Story beats shared by the 3D scenes and the 2D overlay layer.
import {Big} from '../components/Overlays';
import {cue, DURATION, SCENES} from '../timeline';
import {wf} from '../lib/anim';

export const PLANT = SCENES.s6.from + 24; // Hank hits the floor
export const FREEZE_AT = PLANT + 52;
export const THE_END_AT = FREEZE_AT + 6;

export const BIG_TEXTS: Big[] = [
  {text: 'ONE DONUT\nLEFT!', from: wf('c01', 'ONE'), to: cue('c01').end + 10, color: '#ffd23f', size: 128, y: 250, tilt: -4},
  {text: 'DING!', from: cue('h02').end + 6, to: cue('h02').end + 32, color: '#ffb02e', size: 150, y: 300, tilt: 6},
  {text: 'PAPER JAM!', from: SCENES.s3.from + 24, to: SCENES.s3.from + 62, color: '#ff4a4a', size: 118, y: 250, glitch: true},
  {text: 'AI  1\nHANK  0', from: PLANT + 10, to: DURATION, color: '#4fc3ff', size: 140, y: 250, tilt: -3},
];

export const vignetteAt = (f: number) => (f >= SCENES.s4.from && f < SCENES.s4.from + 40 ? 0.45 : 0);
