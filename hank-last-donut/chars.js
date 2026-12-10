// Pixel characters for "The Last Donut": Hank (green shirt, the film's one saturated
// costume colour), coworkers in muted greys and navies, and the office AI (white robot,
// cyan eyes). Each pose is drawn procedurally pixel by pixel (3/4 view facing right),
// packed into an atlas, and shown on a lit, shadow-casting billboard.
import * as THREE from 'three';
import { PX, ramp, hex, texOf, billboard, blob } from './px.js';

export const SPX = 1 / 30;   // character pixel -> metres
export const FW = 34, FH = 50;

const R = (cols) => ramp(cols, .22);
const PAL = {
  skin: R(['#b87a62', '#dea282', '#f3c9a6', '#ffe2c8']),
  skin2: R(['#7a4a32', '#9c6646', '#c08660', '#dcaa82']),
  hank: R(['#2a160c', '#4a2a17', '#6b3f22', '#8a5630']),
  dark: R(['#141010', '#2a2222', '#3e3434', '#544848']),
  blonde: R(['#6a4a1a', '#9a7430', '#c8a050', '#e8c878']),
  grey: R(['#2a2d33', '#454a53', '#646a74', '#868d97']),
  green: R(['#173a1e', '#24602e', '#349142', '#4fbb57', '#86e07e']),
  pants: R(['#12141b', '#1f2430', '#2e3546', '#424c62']),
  shoe: R(['#140c08', '#2a1a10', '#40291a']),
  beige: R(['#5a4a36', '#8a7556', '#b29b78', '#d4c09c']),
  navy: R(['#141a2c', '#212c4a', '#33446e', '#4a5e92']),
  slate: R(['#23262e', '#3a3f4a', '#555c69', '#727b8a']),
  robo: R(['#3e4654', '#6e7886', '#a6b0bc', '#d4dbe3', '#f4f7fa']),
  cyan: R(['#1a6a9a', '#2aa8e0', '#6ad8ff', '#c8f4ff']),
  crumb: R(['#5a3214', '#8a5426', '#b87c3a']),
};
const INK = hex('#1a1016');
const MOUTH = hex('#5e2a26');
const WHITE = hex('#f4f1ea');
const SWEAT = hex('#8fd3ff');

// —— people ————————————————————————————————————————————————————————————————————————————
// look: { hair, hairStyle: 'hank'|'bob'|'bald'|'bun', shirt, pants, skin }
// p: { step, bob, arm, sit, kneel, duck, flat, eyes, mouth, brow, tuft, sweat, lean }
function drawPerson(P, E, p, L) {
  if (p.flat) return drawFlat(P, L, p);
  const sk = PAL[L.skin || 'skin'], hr = PAL[L.hair], sh = PAL[L.shirt], pa = PAL[L.pants || 'pants'];
  const low = (p.sit ? 6 : 0) + (p.kneel ? 7 : 0) + (p.duck ? 9 : 0);
  const by = (p.bob || 0) + low;
  const hx = 16 + (p.duck ? 3 : 0) + (p.lean || 0), hy = 11 + by;
  const top = 20 + by;

  // legs
  if (p.sit) {
    for (let y = 33 + low - 6; y < 36 + low - 6; y++) for (let x = 13; x < 27; x++) P.set(x, y + 6, pa(x > 24 ? .35 : .55 - (y % 2) * .1, x, y));
    for (let y = 36; y < 47; y++) for (let x = 23; x < 27; x++) P.set(x, y, pa(.4 - (x === 23 ? .15 : 0), x, y));
    P.rect(23, 46, 6, 2, PAL.shoe(.5, 0, 0));
  } else if (p.kneel) {
    for (let y = 40; y < 44; y++) for (let x = 12; x < 24; x++) P.set(x, y, pa(.5, x, y));   // thigh forward
    for (let y = 44; y < 47; y++) for (let x = 10; x < 18; x++) P.set(x, y, pa(.35, x, y));   // shin on the floor
    P.rect(21, 43, 3, 5, pa(.45, 0, 0)); P.rect(20, 46, 5, 2, PAL.shoe(.4, 0, 0)); P.rect(7, 45, 4, 2, PAL.shoe(.3, 0, 0));
  } else if (p.duck) {
    for (let y = 40; y < 47; y++) for (let x = 12; x < 25; x++) { const leg = x < 17 || x > 20; if (leg) P.set(x, y, pa(x > 20 ? .5 : .35, x, y)); }
    P.rect(10, 46, 6, 2, PAL.shoe(.35, 0, 0)); P.rect(21, 46, 6, 2, PAL.shoe(.5, 0, 0));
  } else {
    const st = p.step ?? -1;
    const legs = st < 0 ? [[13, 0], [18, 0]] : [[[10, 0], [21, -1]], [[14, -1], [17, 0]], [[21, -1], [10, 0]], [[17, 0], [14, -1]]][st];
    legs.forEach(([lx, ly], i) => {
      for (let y = 33; y < 46 + ly; y++) for (let x = lx; x < lx + 4; x++) P.set(x, y, pa((i ? .55 : .85) - (x === lx ? .3 : 0) - (y > 42 ? .1 : 0), x, y));
      P.rect(lx, 45 + ly, 5, 2, PAL.shoe(i ? .3 : .6, 0, 0));
    });
  }

  // torso (shirt)
  const shL = 11, shR = 22, wL = 12, wR = 21, bot = 33 + low - (p.kneel ? 1 : 0);
  P.poly([[shL + 1, top], [shR, top], [wR + 1, bot], [wL, bot]], (x, y) => {
    const u = (y - top) / Math.max(1, bot - top), l = wL * u + (shL + 1) * (1 - u), r = (wR + 1) * u + shR * (1 - u), s = (x - l) / Math.max(1, r - l);
    let v = .45 + s * .4 - u * .1;
    if (s > .62 && s < .7) v -= .2;          // placket
    if (s < .12) v -= .15;
    return sh(v, x, y);
  });
  if (L.shirt === 'green') { P.set(19, top + 4, WHITE); P.set(19, top + 8, WHITE); P.set(19, top + 12, WHITE); }
  P.rect(wL, bot - 1, wR - wL + 1, 1, PAL.shoe(.6, 0, 0));   // belt
  // collar
  P.set(16, top, sh(.95, 0, 0)); P.set(17, top + 1, sh(.95, 0, 0)); P.set(20, top, sh(.95, 0, 0)); P.set(19, top + 1, sh(.95, 0, 0));

  // arms
  const arm = p.arm || 'low';
  const sleeve = (pts, v = .6) => pts.forEach(([x, y]) => { P.set(x, y, sh(v, x, y)); P.set(x + 1, y, sh(v - .2, x, y)); });
  const hand = (x, y) => { P.rect(x, y, 2, 2, sk(.6, 0, 0)); P.set(x + 1, y + 1, sk(.35, 0, 0)); };
  const back = (pts) => pts.forEach(([x, y]) => P.set(x, y, sh(.25, x, y)));
  if (arm === 'low') { back([[11, top + 2], [10, top + 4], [10, top + 6], [10, top + 8]]); sleeve([[21, top + 1], [22, top + 3], [22, top + 5], [22, top + 7], [22, top + 9]]); hand(22, top + 11); }
  if (arm === 'run') {
    const f = (p.step ?? 0) % 2 === 0;
    if (f) { sleeve([[21, top + 1], [23, top + 3], [24, top + 5], [25, top + 6]]); hand(26, top + 5); back([[11, top + 2], [9, top + 4], [8, top + 6]]); P.rect(6, top + 7, 2, 2, sk(.4, 0, 0)); }
    else { sleeve([[20, top + 2], [19, top + 4], [18, top + 6], [17, top + 8]]); hand(16, top + 9); back([[12, top + 2], [13, top + 5], [15, top + 7]]); }
  }
  if (arm === 'reach') { back([[11, top + 2], [10, top + 5]]); sleeve([[21, top + 1], [23, top], [25, top - 1], [27, top - 2], [29, top - 3]]); hand(31, top - 5); P.set(33, top - 5, sk(.6, 0, 0)); }
  if (arm === 'up') { sleeve([[21, top], [22, top - 2], [23, top - 4], [24, top - 6]]); hand(24, top - 9); back([[11, top], [10, top - 2], [9, top - 4], [9, top - 6]]); P.rect(8, top - 9, 2, 2, sk(.45, 0, 0)); }
  if (arm === 'whisper') { back([[11, top + 2], [10, top + 5]]); sleeve([[21, top + 2], [22, top + 4], [23, top + 6], [23, top + 4], [22, top + 2]]); hand(hx + 5, hy + 3); }
  if (arm === 'point') { back([[11, top + 2], [10, top + 5], [10, top + 8]]); sleeve([[21, top], [23, top - 2], [25, top - 4], [26, top - 6]]); hand(27, top - 8); P.set(28, top - 10, sk(.6, 0, 0)); P.set(28, top - 11, sk(.6, 0, 0)); }
  if (arm === 'fists') { sleeve([[21, top + 1], [22, top + 3], [23, top + 4]]); hand(24, top + 3); back([[11, top + 1], [10, top + 3], [9, top + 4]]); P.rect(7, top + 3, 2, 2, sk(.4, 0, 0)); }
  if (arm === 'cover') { sleeve([[21, top + 1], [22, top - 1], [22, top - 3], [21, top - 5]]); hand(hx + 1, hy - 6); back([[12, top], [12, top - 2], [13, top - 4]]); }
  if (arm === 'box') { sleeve([[21, top + 2], [23, top + 3], [25, top + 4]]); hand(26, top + 3); back([[12, top + 2], [14, top + 4], [17, top + 5]]); P.rect(19, top + 5, 2, 2, sk(.4, 0, 0)); }
  if (arm === 'type') { sleeve([[21, top + 2], [22, top + 4], [24, top + 5], [26, top + 5]]); hand(27, top + 4 + ((p.tap || 0) % 2)); back([[11, top + 2], [11, top + 4]]); }

  // neck + head
  P.rect(hx - 1, hy + 5, 4, 3, sk(.35, 0, 0));
  P.ellipse(hx + .5, hy + .5, 6, 6.4, (x, y, dx, dy) => sk(.62 - dx * .12 - dy * .25 + (dx > .6 ? -.18 : 0), x, y));
  // hair
  const hs = L.hairStyle || 'hank';
  if (hs !== 'bald') {
    for (let y = Math.floor(hy - 6); y <= hy + 4; y++) for (let x = Math.floor(hx - 6); x <= hx + 7; x++) {
      const dx = (x + .5 - (hx + .5)) / 6.4, dy = (y + .5 - (hy + .5)) / 6.8; if (dx * dx + dy * dy > 1) continue;
      const fringe = hs === 'hank' ? hy - 2.5 + (x > hx + 3 ? 1 : 0) - ((x * 3) % 4 === 0 ? 1 : 0) : hy - 2;
      const backHair = x < hx - 2 && y < hy + (hs === 'bob' ? 5 : 3);
      if (y < fringe || backHair) P.set(x, y, hr(.6 + dx * .2 - dy * .2 + ((x + y) % 5 === 0 ? -.2 : 0), x, y));
    }
    if (hs === 'bun') P.ellipse(hx - 4, hy - 6, 2.6, 2.4, (x, y, dx, dy) => hr(.55 - dy * .2, x, y));
    if (p.tuft) { P.set(hx + 1, hy - 7, hr(.7, 0, 0)); P.set(hx + 2, hy - 8, hr(.7, 0, 0)); P.set(hx, hy - 8, hr(.5, 0, 0)); }
  }
  // ear
  P.rect(hx - 2, hy, 2, 3, sk(.45, 0, 0));
  // face: eyes, brows, nose, mouth (3/4: near eye at +3, far eye at 0)
  const ey = hy + 1, nx = hx + 4, fx = hx + 1, eyes = p.eyes || 'normal';
  if (eyes === 'wide') {
    for (const ex of [nx - 1, fx - 1]) { P.rect(ex, ey - 1, 3, 3, WHITE); P.set(ex + 1, ey, INK); }
  } else if (eyes === 'closed' || eyes === 'blink') {
    P.rect(nx - 1, ey + 1, 3, 1, INK); P.rect(fx - 1, ey + 1, 2, 1, INK);
  } else if (eyes === 'happy') {
    P.set(nx - 1, ey + 1, INK); P.set(nx, ey, INK); P.set(nx + 1, ey + 1, INK); P.set(fx - 1, ey + 1, INK); P.set(fx, ey, INK);
  } else { P.rect(nx, ey - 1, 1, 2, INK); P.rect(fx, ey - 1, 1, 2, INK); }
  const brow = p.brow ?? (eyes === 'wide' ? 1 : 0);   // 1 raised, -1 angry, 2 sad
  const byy = ey - 3 - (brow === 1 ? 1 : 0);
  if (brow === -1) { P.set(nx - 1, byy, INK); P.set(nx, byy + 1, INK); P.set(fx, byy + 1, INK); P.set(fx + 1, byy, INK); }
  else if (brow === 2) { P.set(nx - 1, byy + 1, hr(.2, 0, 0)); P.set(nx, byy, hr(.2, 0, 0)); P.set(fx, byy, hr(.2, 0, 0)); P.set(fx - 1, byy + 1, hr(.2, 0, 0)); }
  else { P.rect(nx - 1, byy, 2, 1, hr(.25, 0, 0)); P.rect(fx - 1, byy, 2, 1, hr(.25, 0, 0)); }
  P.set(hx + 6, ey + 1, sk(.35, 0, 0));   // nose tip
  const mx = hx + 3, my = ey + 4, mo = p.mouth || 'flat';
  if (mo === 'o') { P.rect(mx, my, 2, 2, MOUTH); }
  else if (mo === 'open') { P.rect(mx - 1, my, 3, 2, MOUTH); P.set(mx, my + 1, hex('#c0504a')); }
  else if (mo === 'smile') { P.set(mx - 1, my, MOUTH); P.rect(mx, my + 1, 2, 1, MOUTH); P.set(mx + 2, my, MOUTH); }
  else if (mo === 'frown') { P.set(mx - 1, my + 1, MOUTH); P.rect(mx, my, 2, 1, MOUTH); P.set(mx + 2, my + 1, MOUTH); }
  else P.rect(mx, my, 2, 1, MOUTH);
  if (p.sweat) { P.set(hx - 4, hy - 3, SWEAT); P.set(hx - 4, hy - 2, SWEAT); P.set(hx - 5, hy - 2, SWEAT); }
}

// Face-down on the floor (drawn lying in the lowest rows: the camera looks down on it)
function drawFlat(P, L, p) {
  const sk = PAL[L.skin || 'skin'], hr = PAL[L.hair], sh = PAL[L.shirt], pa = PAL[L.pants || 'pants'];
  for (let y = 40; y < 46; y++) for (let x = 3; x < 12; x++) P.set(x, y, pa(.5 - (y > 43 ? .15 : 0), x, y));
  P.rect(1, 41, 3, 4, PAL.shoe(.5, 0, 0));
  for (let y = 39; y < 47; y++) for (let x = 12; x < 24; x++) P.set(x, y, sh(.55 - (y > 44 ? .2 : 0) + (x === 20 ? -.2 : 0), x, y));
  P.ellipse(27, 42.5, 4.6, 4.2, (x, y, dx, dy) => hr(.6 - dy * .2, x, y));   // back of the head (face in the carpet)
  P.rect(24, 46, 3, 1, sk(.4, 0, 0));
  // arms splayed
  P.rect(13, 37, 6, 2, sh(.45, 0, 0)); P.rect(19, 36, 2, 2, sk(.55, 0, 0));
  P.rect(14, 47, 6, 1, sh(.35, 0, 0)); P.rect(20, 47, 2, 1, sk(.45, 0, 0));
  if (p.twitch) P.set(2, 40, PAL.shoe(.6, 0, 0));
}

// —— the AI ————————————————————————————————————————————————————————————————————————————
// p: { eyes: 'oval'|'happy'|'blink'|'scan', talk, crumbs, tilt, sit }
function drawBot(P, E, p) {
  const ro = PAL.robo, cy = PAL.cyan;
  const glowPx = (x, y, v) => { const c = cy(v, x, y); P.set(x, y, c); E.set(x, y, c); };
  const by = p.sit ? 6 : 0;
  // legs
  if (p.sit) {
    for (let y = 33; y < 36; y++) for (let x = 12; x < 26; x++) P.set(x, y, ro(.55 - (y - 33) * .1, x, y));
    for (let y = 36; y < 46; y++) for (let x = 22; x < 26; x++) P.set(x, y, ro(.45 - (x === 22 ? .15 : 0), x, y));
    P.rect(21, 45, 7, 2, ro(.25, 0, 0)); glowPx(24, 38, .6);
  } else {
    for (const lx of [13, 18]) { for (let y = 34; y < 46; y++) for (let x = lx; x < lx + 4; x++) P.set(x, y, ro(.55 - (x === lx ? .2 : 0), x, y)); P.rect(lx - 1, 45, 6, 2, ro(.25, 0, 0)); glowPx(lx + 2, 39, .6); }
  }
  // torso: rounded white shell + chest core
  const top = 19 + by - (p.sit ? 6 : 0) + (p.sit ? 6 : 0);
  P.ellipse(17, top + 7, 7.5, 8.5, (x, y, dx, dy) => ro(.72 + dx * .15 - dy * .2 - (dx < -.75 ? .3 : 0), x, y));
  P.rect(13, top + 13, 9, 2, ro(.35, 0, 0));
  for (let y = top + 3; y < top + 7; y++) for (let x = 18; x < 22; x++) { const d = Math.hypot(x - 19.5, y - (top + 4.5)); if (d < 2.3) glowPx(x, y, d < 1 ? .95 : .6); }
  if (p.crumbs) for (const [x, y] of [[15, top + 9], [17, top + 11], [20, top + 10], [16, top + 6], [21, top + 13], [14, top + 12]]) P.set(x, y, PAL.crumb(((x + y) % 3) / 3 + .2, 0, 0));
  // arms
  for (let y = top + 2; y < top + 12; y++) { P.set(9, y, ro(.4, 0, 0)); P.set(10, y, ro(.55, 0, 0)); P.set(24, y, ro(.75, 0, 0)); P.set(25, y, ro(.55, 0, 0)); }
  if (p.wave) { for (let k = 0; k < 6; k++) { P.set(25 + (k >> 1), top + 1 - k, ro(.75, 0, 0)); P.set(26 + (k >> 1), top + 1 - k, ro(.55, 0, 0)); } P.rect(27, top - 8, 3, 3, ro(.85, 0, 0)); }
  else P.rect(24, top + 12, 3, 2, ro(.8, 0, 0));
  P.rect(8, top + 12, 3, 2, ro(.6, 0, 0));
  // neck + head
  const tl = p.tilt || 0, hx = 17 + tl, hy = 9 + by;
  P.rect(15, hy + 6, 4, 3, ro(.3, 0, 0));
  P.ellipse(hx, hy, 8, 6.8, (x, y, dx, dy) => ro(.78 + dx * .12 - dy * .2 - (dx < -.8 ? .3 : 0), x, y));
  // visor
  P.ellipse(hx + 1.5, hy + .5, 5.6, 3.8, (x, y, dx, dy) => hex(dy < -.6 ? '#1c2230' : '#0b0e16'));
  // eyes (glowing)
  const ey = hy, ex1 = hx - 1, ex2 = hx + 3, eyes = p.eyes || 'oval';
  if (eyes === 'happy') { for (const ex of [ex1, ex2]) { glowPx(ex - 1, ey + 1, .7); glowPx(ex, ey, .95); glowPx(ex + 1, ey + 1, .7); } }
  else if (eyes === 'blink') { for (const ex of [ex1, ex2]) { glowPx(ex - 1, ey + 1, .7); glowPx(ex, ey + 1, .7); glowPx(ex + 1, ey + 1, .7); } }
  else { for (const ex of [ex1, ex2]) { glowPx(ex, ey - 1, .8); glowPx(ex, ey, .95); glowPx(ex, ey + 1, .8); glowPx(ex + 1, ey, .7); } }
  if (p.talk) { glowPx(hx, ey + 3, .7); glowPx(hx + 1, ey + 3, .9); glowPx(hx + 2, ey + 3, .7); }
  // antenna
  P.set(hx - 2, hy - 7, ro(.5, 0, 0)); P.set(hx - 2, hy - 8, ro(.5, 0, 0)); glowPx(hx - 2, hy - 9, .95); glowPx(hx - 3, hy - 9, .6);
  // ear disc
  P.rect(hx - 8, hy - 1, 2, 3, ro(.35, 0, 0)); glowPx(hx - 8, hy, .6);
}

// —— pose tables ————————————————————————————————————————————————————————————————————————
export const HANK_LOOK = { hair: 'hank', hairStyle: 'hank', shirt: 'green' };
const HANK = {
  idle0: { arm: 'low' }, idle1: { arm: 'low', bob: 1 }, blink: { arm: 'low', eyes: 'blink' },
  sit: { sit: 1, arm: 'type' }, sit1: { sit: 1, arm: 'type', tap: 1 }, sitListen: { sit: 1, arm: 'low', eyes: 'normal' },
  sitShock: { sit: 1, arm: 'up', eyes: 'wide', mouth: 'o', tuft: 1 }, sitShock1: { sit: 1, arm: 'up', eyes: 'wide', mouth: 'o', tuft: 1, bob: -1 },
  stand: { arm: 'fists', brow: -1, mouth: 'flat' }, standHero: { arm: 'fists', brow: -1, mouth: 'smile' },
  r0: { step: 0, arm: 'run', mouth: 'open', brow: -1 }, r1: { step: 1, arm: 'run', bob: -1, mouth: 'open', brow: -1 }, r2: { step: 2, arm: 'run', mouth: 'open', brow: -1 }, r3: { step: 3, arm: 'run', bob: -1, mouth: 'open', brow: -1 },
  reach: { step: 0, arm: 'reach', eyes: 'wide', mouth: 'open' },
  sad0: { arm: 'low', eyes: 'closed', mouth: 'frown', brow: 2, bob: 1 }, sad1: { arm: 'low', eyes: 'closed', mouth: 'frown', brow: 2, bob: 2 },
  duck: { duck: 1, arm: 'cover', eyes: 'closed', mouth: 'frown', sweat: 1 },
  peek: { arm: 'low', eyes: 'wide', mouth: 'flat', lean: 1 },
  awe: { arm: 'low', eyes: 'wide', mouth: 'o', brow: 1 }, awe1: { arm: 'low', eyes: 'wide', mouth: 'o', brow: 1, bob: 1 },
  kneel: { kneel: 1, arm: 'box', eyes: 'wide', mouth: 'smile', brow: 1 }, kneelOpen: { kneel: 1, arm: 'box', eyes: 'happy', mouth: 'smile' },
  kneelBlank: { kneel: 1, arm: 'box', eyes: 'normal', mouth: 'flat', brow: 2 }, kneelLook: { kneel: 1, arm: 'low', eyes: 'wide', mouth: 'o', brow: 1 },
  yell: { arm: 'point', eyes: 'wide', mouth: 'open', brow: -1, tuft: 1 }, yell1: { arm: 'point', eyes: 'wide', mouth: 'open', brow: -1, tuft: 1, bob: -1 },
  deflate: { arm: 'low', eyes: 'closed', mouth: 'flat', brow: 2, bob: 2 },
  flat: { flat: 1 }, flat1: { flat: 1, twitch: 1 },
};
const COWORKERS = {
  greyBob: { hair: 'dark', hairStyle: 'bob', shirt: 'grey' },
  beigeBun: { hair: 'blonde', hairStyle: 'bun', shirt: 'beige', skin: 'skin' },
  navy: { hair: 'dark', hairStyle: 'hank', shirt: 'navy', skin: 'skin2' },
  slateBald: { hair: 'grey', hairStyle: 'bald', shirt: 'slate' },
};
const COWORK = {
  idle0: { arm: 'low' }, idle1: { arm: 'low', bob: 1 }, blink: { arm: 'low', eyes: 'blink' },
  whisper: { arm: 'whisper', eyes: 'normal', mouth: 'o', lean: 1 }, whisper1: { arm: 'whisper', eyes: 'normal', mouth: 'flat', lean: 1 },
  sit: { sit: 1, arm: 'type' }, sit1: { sit: 1, arm: 'type', tap: 1 },
  smug: { arm: 'low', eyes: 'happy', mouth: 'smile' },
};
const BOT = {
  sit: { sit: 1, crumbs: 1 }, sitBlink: { sit: 1, crumbs: 1, eyes: 'blink' }, sitHappy: { sit: 1, crumbs: 1, eyes: 'happy' },
  sitTalk: { sit: 1, crumbs: 1, eyes: 'happy', talk: 1 }, sitTalkOval: { sit: 1, crumbs: 1, talk: 1 }, sitWave: { sit: 1, crumbs: 1, eyes: 'happy', wave: 1 },
  sitTilt: { sit: 1, crumbs: 1, eyes: 'happy', tilt: 1 },
};

function atlas(table, draw) {
  const names = Object.keys(table), n = names.length;
  const P = new PX(FW * n, FH), E = new PX(FW * n, FH);
  names.forEach((k, i) => {
    const p1 = new PX(FW, FH), e1 = new PX(FW, FH);
    draw(p1, e1, table[k]); p1.outline(.3);
    for (let y = 0; y < FH; y++) for (let x = 0; x < FW; x++) { const c = p1.get(x, y); if (c) P.set(i * FW + x, y, c); const e = e1.get(x, y); if (e) E.set(i * FW + x, y, e); }
  });
  const tex = texOf(P.done()), em = texOf(E.done());
  for (const t of [tex, em]) t.repeat.set(1 / n, 1);
  return { tex, em, names, n, canvas: P.c, emCanvas: E.c };
}

/** kind: 'hank' | 'bot' | one of COWORKERS keys */
export function makeChar(kind) {
  const isBot = kind === 'bot', isHank = kind === 'hank';
  const table = isBot ? BOT : isHank ? HANK : COWORK;
  const look = isHank ? HANK_LOOK : COWORKERS[kind];
  const A = isBot ? atlas(table, drawBot) : atlas(table, (P, E, p) => drawPerson(P, E, p, look));
  const mesh = billboard(A.tex, FW * SPX, FH * SPX, { em: A.em, emCol: '#ffffff', emI: 2.4 });
  const root = new THREE.Group(); root.add(mesh); root.userData.char = kind;
  const sh = blob(.36, .5); sh.position.y = .015; root.add(sh);
  return {
    root, mesh, atlas: A, kind,
    frame(name) { const i = A.names.indexOf(name); if (i < 0) throw new Error(`${kind}: no frame ${name}`); A.tex.offset.x = A.em.offset.x = i / A.n; },
    face(cam, flip = false) { root.rotation.y = Math.atan2(cam.position.x - root.position.x, cam.position.z - root.position.z); mesh.scale.x = flip ? -1 : 1; },
  };
}
export const TABLES = { HANK, COWORK, BOT, COWORKERS };
export { atlas, drawPerson, drawBot };
