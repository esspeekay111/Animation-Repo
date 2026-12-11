// Timeline (seconds). Cuts sit on the half-bar grid of the score (96 BPM, 1 bar = 2.5 s).
export const DUR = 52.5;
export const SHOTS = [
  { id: 'office', a: 0, b: 6.25, n: 1 },
  { id: 'map', a: 6.25, b: 10.0, n: 2 },
  { id: 'run', a: 10.0, b: 15.0, n: 3 },
  { id: 'printer', a: 15.0, b: 22.5, n: 4 },
  { id: 'dark', a: 22.5, b: 27.5, n: 5 },
  { id: 'kneel', a: 27.5, b: 31.25, n: 6 },
  { id: 'lid', a: 31.25, b: 33.75, n: 7 },
  { id: 'reveal', a: 33.75, b: 38.75, n: 8 },
  { id: 'two', a: 38.75, b: 46.25, n: 9 },
  { id: 'end', a: 46.25, b: 52.5, n: 10 },
];
export const T = {
  shock: 2.55, stand: 5.0,                       // "ONE donut" -> eyes wide; hero stand-up
  run: 9.1, arrive: 12.35, hold: 12.3,           // the dash to the elevator
  close: 12.75, closed: 13.3, ding: 13.35,       // doors shut in his face
  jam: 16.4, storm: 17.0, duck: 17.5, slide: 18.9, up: 20.3, stormEnd: 21.0, door: 22.2,
  enter: 22.9, click: 24.4,                       // the break room: switch, lamp, shadows jump
  walk: 26.9, kneel: 28.3,
  lid: 31.6, lidOpen: 32.25, tuba: 32.6,
  rack: 34.1, rackEnd: 34.9,
  rise: 38.85,
  plant: 46.5,
  card: 47.5,
};
// Voices: t = start; dur comes from voices/dur.json. dlg = dialogue box with a name plate; otherwise an italic narrator subtitle.
export const VO = [
  { id: 'c1', t: 0.35, dlg: true, who: 'COWORKER', sub: 'Psst… Hank. There’s ONE donut left in the break room.' },
  { id: 'n1', t: 6.55, sub: 'And so began the greatest quest of Hank’s career.' },
  { id: 'h1', t: 12.05, dlg: true, who: 'HANK', sub: 'Hold the door!' },
  { id: 'h2', t: 29.1, dlg: true, who: 'HANK', sub: 'Finally…' },
  { id: 'a1', t: 35.0, dlg: true, who: 'AI', sub: 'Good morning, Hank. I optimized the donut.' },
  { id: 'h3', t: 39.3, dlg: true, who: 'HANK', sub: 'You don’t even EAT!' },
  { id: 'a2', t: 42.3, dlg: true, who: 'AI', sub: 'Correct. It was a very thorough optimization.' },
  { id: 'n2', t: 48.6, sub: 'Quest failed.', end: true },
];
// Chapter cards: [t in, t out, label, title]
export const CHAPTERS = [
  [6.45, 9.75, 'CHAPTER  I', 'The Quest'],
  [15.15, 18.4, 'CHAPTER  II', 'The Printer Beast'],
  [22.6, 26.0, 'CHAPTER  III', 'The Break Room'],
];
export const shotAt = t => SHOTS.find(s => t >= s.a && t < s.b) || SHOTS[SHOTS.length - 1];
