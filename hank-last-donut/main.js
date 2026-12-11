// Hank: The Last Donut — 2.5D Pixel Art (hd-2d), vertical 1080×1920
import * as THREE from 'three';
import { makePost } from './post_ts.js';
import { DUR, SHOTS, T, VO, shotAt } from './story.js';
import { buildOffice, SPOTS, flick } from './office.js';
import { drawOverlay, overlayReady, texts, durOf, W, H } from './ui.js';
import { TABLES } from './chars.js';
import { clamp, seg, ss, eio, eo, lerp, track } from '/core/lib.js';

const Q = new URLSearchParams(location.search);
const SS = +(Q.get('ss') ?? 2);
const renderer = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true });
renderer.setPixelRatio(1); renderer.setSize(W, H);
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.3;
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
document.getElementById('stage').appendChild(renderer.domElement);
renderer.domElement.style.width = W + 'px'; renderer.domElement.style.height = H + 'px';
const camera = new THREE.PerspectiveCamera(30, W / H, .1, 200);

const O = buildOffice();
const { scene, hank, whisper, crowd, bot, sitters, key, hemi, fill } = O;
const E = O.elevator, P = O.printer, B = O.breakroom;
const post = makePost(renderer, scene, camera, W, H, { ssaa: SS });
post.bloom.strength = .5; post.bloom.radius = .7; post.bloom.threshold = .85;
const V = post.vig.uniforms; V.amt.value = .55; V.warm.value = .05; V.contrast.value = .22; V.sat.value = 1.08;
await overlayReady();

// —— helpers ————————————————————————————————————————————————————————————————————————————
const v3 = (a) => new THREE.Vector3(...a);
// piecewise-linear path over [[t, x, z], ...] with optional easing per leg
function path(keys) {
  return t => {
    if (t <= keys[0][0]) return [keys[0][1], keys[0][2]];
    for (let i = 0; i < keys.length - 1; i++) {
      const [ta, xa, za] = keys[i], [tb, xb, zb, ease] = keys[i + 1];
      if (t <= tb) { const u = (ease || (x => x))((t - ta) / (tb - ta)); return [lerp(xa, xb, u), lerp(za, zb, u)]; }
    }
    const k = keys[keys.length - 1]; return [k[1], k[2]];
  };
}
const _a = new THREE.Vector3(), _b = new THREE.Vector3();
function screenX(p) { _a.copy(p).project(camera); return _a.x; }
// flip a sprite so it faces a world point (sprites are drawn facing screen-right)
function faceToward(ch, target) { ch.face(camera, screenX(target) < screenX(ch.root.position)); }
const alt = (t, hz, a, b, ph = 0) => (Math.floor(t * hz + ph) % 2 ? b : a);

// —— Hank's blocking (one continuous world path, so every shot agrees) ——
const DESK = SPOTS.hankDesk;
const hankPath = path([
  [0, DESK[0], DESK[2]], [T.stand, DESK[0], DESK[2]], [T.stand + .25, DESK[0] + .05, 3.45],
  [T.run, DESK[0] + .05, 3.45], [9.5, -2.0, 2.75], [10.5, 0.3, 2.55], [10.95, 1.0, 1.6], [11.85, 3.4, .45], [T.arrive - .15, 4.8, .15, eo],
  [15.0, 4.8, .15], [15.9, 3.4, -1.55], [16.5, 2.35, -2.35, eo],
  [T.slide, 2.25, -2.45], [T.up, -0.7, -2.55, eio],
  [21.0, -0.7, -2.55], [21.6, -1.15, -3.7], [22.0, -1.25, -4.05, eo],
  [22.9, -1.25, -4.05], [23.7, -1.55, -4.6, eio],
  [T.walk, -1.55, -4.6], [27.35, -1.95, -5.2], [27.95, 0.2, -6.6], [T.kneel, SPOTS.kneel[0], SPOTS.kneel[2], eo],
  [T.rise + .1, SPOTS.kneel[0], SPOTS.kneel[2]], [39.25, -1.15, -8.05, eo],
]);
const TABLE = v3([SPOTS.table[0], .85, SPOTS.table[2]]), BOT = v3([SPOTS.bot[0], .9, SPOTS.bot[2]]);
const run4 = t => ['r0', 'r1', 'r2', 'r3'][Math.floor(t * 10) % 4];
function hankAt(t) {
  const [x, z] = hankPath(t);
  let f = 'idle0', look = null, vis = true;
  const step = Math.floor(t * 8), blink = step % 29 === 7;
  if (t < .9) f = alt(t, 4, 'sit', 'sit1');
  else if (t < T.shock) f = 'sitListen';
  else if (t < T.stand) f = alt(t, 2.2, 'sitShock', 'sitShock1');
  else if (t < T.run) f = t < T.stand + .25 ? 'stand' : (blink ? 'stand' : 'standHero');
  else if (t < T.hold) f = run4(t);
  else if (t < T.closed + .05) f = 'reach';
  else if (t < 15.0) f = alt(t, 1.6, 'sad0', 'sad1');
  else if (t < 16.5) f = run4(t * .7);
  else if (t < T.duck) f = alt(t, 3, 'awe', 'awe1');
  else if (t < T.up) f = 'duck';
  else if (t < 21.0) f = 'stand';
  else if (t < 22.0) f = run4(t);
  else if (t < 24.0) f = t > 22.9 && t < 23.7 ? run4(t * .55) : 'peek';
  else if (t < T.click + .15) f = 'reach';
  else if (t < T.walk) f = alt(t, 1.5, 'awe', 'awe1');
  else if (t < T.kneel) f = run4(t);
  else if (t < 30.6) f = 'kneel';
  else if (t < T.lidOpen) f = 'kneelOpen';
  else if (t < T.rack) f = 'kneelBlank';
  else if (t < T.rise) f = 'kneelLook';
  else if (t < 39.3 + durOf('h3')) f = t < T.rise + .1 ? 'stand' : t < 39.25 ? run4(t) : alt(t, 7, 'yell', 'yell1');
  else if (t < 42.0 + durOf('a2') + .2) f = 'stand';
  else if (t < T.plant) f = 'deflate';
  else f = Math.floor(t * 1.2) % 4 === 3 ? 'flat1' : 'flat';
  // whom he faces
  if (t >= T.run && t < T.arrive) look = v3([x + 1, 0, z - .3]);
  else if (t >= 15.0 && t < 16.5) look = v3([x - 1, 0, z - .8]);
  else if (t >= T.slide && t < 22.0) look = v3([x - 1, 0, z - .5]);
  else if (t >= 22.0 && t < 23.7) look = v3([x - .3, 0, z - 1]);
  else if (t >= 23.7 && t < T.click + .35) look = v3([SPOTS.switchP[0], 0, SPOTS.switchP[2]]);
  else if (t >= T.click + .35 && t < T.walk) look = TABLE;
  else if (t >= T.walk && t < T.rack) look = TABLE;
  else if (t >= T.rack) look = BOT;
  return { x, z, f, look, vis };
}

// —— cameras (always above, looking down) ——
const C = {
  office: { p: track([[0, [.6, 8.4, 15.4]], [6.25, [.2, 8.1, 14.7]]]), l: track([[0, [-2.7, .7, 3.7]], [6.25, [-2.8, .7, 3.7]]]), fov: 30, aper: 140, focus: 'hank' },
  map: { p: track([[6.25, [0, 32, 14]], [10, [0, 29, 12.4]]]), l: track([[6.25, [0, 0, -1.6]], [10, [0, 0, -1.4]]]), fov: 40, aper: 160, focus: 'hank' },
  run: { p: track([[10, [-3.4, 7.4, 12.0]], [11.4, [-1.0, 7.0, 10.2]], [12.4, [.2, 6.6, 8.6]], [15, [.6, 6.2, 7.8]]]), l: track([[10, [-1.0, .8, 2.3]], [11.4, [2.2, .9, 1.0]], [12.4, [4.5, 1.0, .1]], [15, [4.7, 1.0, .1]]]), fov: 30, aper: 140, focus: 'hank' },
  printer: { orbit: [v3([1.4, .6, -3.0]), 10.0, 7.2, .5, -.45], follow: .5, fov: 32, aper: 140, focus: 'hank' },
  dark: { p: track([[22.5, [-2.3, 6.6, 1.4]], [27.5, [-2.1, 6.3, 1.0]]]), l: track([[22.5, [-.8, .3, -6.0]], [27.5, [-.75, .3, -6.0]]]), fov: 30, aper: 150, focus: 'hank' },
  kneel: { p: track([[27.5, [2.3, 5.0, -1.7]], [31.25, [1.15, 3.05, -3.85]]]), l: track([[27.5, [-.3, .5, -6.8]], [31.25, [.6, .6, -7.55]]]), fov: 36, aper: 130, focus: 'hank' },
  lid: { p: track([[31.25, [.0, 1.95, -7.16]], [33.75, [.0, 1.88, -7.18]]]), l: track([[31.25, [0, .85, -7.4]], [33.75, [0, .85, -7.4]]]), fov: 44, aper: 70, focus: 'box' },
  reveal: { p: track([[33.75, [2.8, 2.15, -5.85]], [38.75, [2.6, 2.1, -5.95]]]), l: track([[33.75, [-1.5, .75, -8.25]], [38.75, [-1.5, .75, -8.25]]]), fov: 30, aper: 150, focus: 'rack' },
  two: { p: track([[38.75, [1.5, 4.5, -3.1]], [46.25, [1.3, 4.3, -3.4]]]), l: track([[38.75, [-1.9, .3, -8.8]], [46.25, [-1.95, .3, -8.85]]]), fov: 34, aper: 150, focus: 'mid' },
  end: { p: track([[46.25, [.5, 3.3, -5.3]], [47.0, [.4, 4.6, -4.2]], [49.5, [.4, 18, 6.0]], [52.5, [0, 30, 12.6]]]), l: track([[46.25, [-1.4, .3, -8.3]], [47.0, [-1.4, .3, -8.2]], [49.5, [-.4, 0, -4.6]], [52.5, [0, 0, -1.6]]]), fov: 36, aper: 150, focus: 'hank' },
};
function placeCamera(t, shot) {
  const c = C[shot.id];
  if (c.orbit) {
    const [ctr, r, h, a0, a1] = c.orbit, u = eio(seg(t, shot.a, shot.b)), az = lerp(a0, a1, u);
    const tg = _b.copy(ctr).lerp(_a.set(hank.root.position.x, .5, hank.root.position.z), c.follow || 0);
    camera.position.set(tg.x + Math.sin(az) * r, h, tg.z + Math.cos(az) * r); camera.lookAt(tg);
  } else { camera.position.set(...c.p(t)); camera.lookAt(...c.l(t)); }
  // faceplant thud: a short decaying shake
  const sh = t > T.plant && t < T.plant + .4 ? Math.exp(-(t - T.plant) * 9) * .05 : 0;
  if (sh) { camera.position.y += Math.sin(t * 90) * sh; camera.position.x += Math.cos(t * 77) * sh * .6; }
  camera.fov = c.fov; camera.updateProjectionMatrix();
  return c;
}

// —— lighting states ——
function setLights(t, shot) {
  let k = 2.0, hm = 1.0, exp = 1.3, warm = .06;
  if (shot.id === 'printer') { k = 1.5; hm = .8; }
  const lampOn = t >= T.click ? 1 : 0;
  if (t >= 22.5 && t < 46.25) {
    const dark = t < T.click; k = dark ? .16 : .5; hm = dark ? .16 : .42; exp = dark ? 1.15 : 1.3; warm = dark ? 0 : .12;
  }
  if (shot.id === 'end') { const u = ss(seg(t, 47.2, 50.0)); k = lerp(.5, 2.0, u); hm = lerp(.42, 1.0, u); warm = lerp(.12, .06, u); }
  key.intensity = k; hemi.intensity = hm; renderer.toneMappingExposure = exp; V.warm.value = warm;
  // break-room lamp and the treasure
  const pop = lampOn ? 1 + Math.max(0, 1 - (t - T.click) / .18) * .6 : 0;
  B.lamp.intensity = 4.2 * lampOn * pop; B.lampGlow.material.opacity = .85 * lampOn; B.lampShade.material.emissiveIntensity = 1.3 * lampOn;
  const tre = ss(seg(t, T.click + .25, T.click + 1.1)) * (1 - ss(seg(t, T.lidOpen, T.lidOpen + .5)));
  B.treasure.material.opacity = tre * (.7 + .12 * Math.sin(t * 5)); B.treasureLight.intensity = 1.8 * tre;
  const close = shot.id === 'lid' ? .1 : 1;   // the insert camera sits right above the box: keep the halo from washing out the frame
  B.treasure.material.opacity *= close; B.treasureLight.intensity *= close; B.rays.visible = shot.id !== 'lid';
  B.rays.children.forEach((r, i) => { r.material.opacity = tre * (.2 + .1 * Math.sin(t * 2.2 + i * 1.7)); });
  B.rays.lookAt(camera.position.x, B.rays.getWorldPosition(_b).y, camera.position.z);
  // elevator cab
  E.cabLight.intensity = t < T.closed + .2 ? 3.2 : 0;
  // printer beast
  const jam = t >= T.jam && t < 22.5, blinkOn = jam && Math.floor(t * 4) % 2 === 0;
  P.errLed.material.emissiveIntensity = blinkOn ? 4 : .2; P.errLight.intensity = blinkOn ? 2.6 : (jam ? .5 : 0); P.errGlow.material.opacity = blinkOn ? .75 : 0;
  P.PAPER.k = ss(seg(t, T.storm, T.storm + .4)) * (1 - ss(seg(t, T.stormEnd - .4, T.stormEnd)));
  const storm = t >= T.storm && t < T.stormEnd;
  P.hallLamps.forEach((L, i) => { const off = storm && ((Math.floor(t * 9.6 + i * 3) % 5 === 1) || (Math.floor(t * 4.8) % 2 === 1 && i === 0)); L.l.intensity = off ? .15 : 2.2; L.fx.material.emissiveIntensity = off ? .1 : 1.6; });
  O.monLights.forEach((l, i) => l.intensity = .9 * (1 + .05 * Math.sin(t * 7 + i)));
}

// —— cast ——
function setCast(t, shot) {
  const h = hankAt(t);
  hank.root.position.set(h.x, 0, h.z); hank.root.visible = h.vis; hank.frame(h.f);
  if (h.look) faceToward(hank, h.look); else hank.face(camera, false);
  // whisperer
  const ct = VO[0].t, cd = durOf('c1');
  whisper.frame(t > ct && t < ct + cd ? alt(t, 5, 'whisper', 'whisper1') : t < T.run && t >= ct + cd ? 'smug' : (Math.floor(t * 8) % 31 === 4 ? 'blink' : alt(t, 1.3, 'idle0', 'idle1')));
  whisper.root.position.set(...SPOTS.whisper); faceToward(whisper, hank.root.position);
  sitters.forEach((s, i) => { s.frame(alt(t, 4 + i, 'sit', 'sit1', i * .5)); s.face(camera, false); });
  crowd.forEach((c, i) => { c.frame(i === 1 && t > 12.6 ? 'smug' : (Math.floor(t * 8 + i * 5) % 27 === 3 ? 'blink' : alt(t, 1.2, 'idle0', 'idle1', i * .4))); faceToward(c, v3([4.0, 0, 0])); });
  // the AI
  let bf = 'sit';
  const a1 = VO.find(v => v.id === 'a1'), a2 = VO.find(v => v.id === 'a2');
  const talking = (v) => t >= v.t && t < v.t + durOf(v.id);
  if (talking(a1)) bf = t < a1.t + .9 ? 'sitWave' : alt(t, 7, 'sitTalk', 'sitHappy');
  else if (talking(a2)) bf = alt(t, 7, 'sitTalkOval', 'sit');
  else if (t >= a2.t + durOf('a2')) bf = t > T.plant + .6 ? alt(t, 1.4, 'sitHappy', 'sitWave') : 'sitTilt';
  else if (t >= T.rack) bf = Math.floor(t * 8) % 23 === 5 ? 'sitBlink' : 'sitHappy';
  else bf = Math.floor(t * 8) % 31 === 9 ? 'sitBlink' : 'sit';
  bot.frame(bf); faceToward(bot, hank.root.position); bot.root.visible = t >= 31.25;   // kept out of sight until the reveal
  // elevator doors
  const cl = eio(seg(t, T.close, T.closed)), open = t < 10 ? 1 : 1 - cl;
  E.doorL.position.z = -.5 - open * .98; E.doorR.position.z = .5 + open * .98;
  // donut box lid
  B.lidPivot.rotation.x = -1.95 * eo(seg(t, T.lid, T.lidOpen));
  B.crumbs.visible = B.note.visible = t >= T.lid;
}

// —— tilt-shift band follows Hank's head on screen ——
const _v = new THREE.Vector3();
function tiltCenter(ch, dy = .9) {
  ch.root.getWorldPosition(_v); _v.y += dy; _v.project(camera);
  return clamp(_v.y * .5 + .5, .2, .8);
}
function focusDist(c, t) {
  const d = p => camera.position.distanceTo(p);
  const hk = _a.copy(hank.root.position).setY(.8);
  if (c.focus === 'box') return d(TABLE);
  if (c.focus === 'rack') return lerp(d(TABLE), d(BOT), eio(seg(t, T.rack, T.rackEnd)));
  if (c.focus === 'mid') return (d(hk) + d(BOT)) / 2;
  return d(hk);
}

// ?from=a&to=b renders only [a, b) (shot-sized chunks, so a long render can resume chunk by chunk)
const FROM = +(Q.get('from') ?? 0), TO = +(Q.get('to') ?? DUR);
window.DUR = TO - FROM;
window.render = t => drawAt(t + FROM);
function drawAt(t) {
  t = clamp(t, 0, DUR - 1e-4);
  const shot = shotAt(t);
  const h0 = hankAt(t); hank.root.position.set(h0.x, 0, h0.z);
  const c = placeCamera(t, shot);
  setCast(t, shot); setLights(t, shot);
  fill.position.copy(hank.root.position).add(_b.copy(camera.position).sub(hank.root.position).setY(0).normalize().multiplyScalar(2)).setY(1.7);
  fill.intensity = shot.id === 'map' || shot.id === 'end' && t > 48 ? 0 : (t >= 22.5 && t < T.click ? .5 : 1.5);
  O.dust.userData.update(t); P.paper.userData.update(t);
  scene.updateMatrixWorld();
  // depth of field + tilt-shift
  const D = post.dof;
  D.focus = focusDist(c, t); D.aper = c.aper; D.maxCoc = 16;
  const wide = shot.id === 'map' || (shot.id === 'end' && t > 48.5);
  D.tiltAmt = shot.id === 'lid' ? 0 : wide ? 12 : 8; D.tiltW = wide ? .08 : .13; D.tiltF = .3;
  D.tiltC = shot.id === 'reveal' || shot.id === 'two' ? lerp(tiltCenter(hank), tiltCenter(bot, .7), .5) : shot.id === 'lid' ? .5 : tiltCenter(hank);
  if (shot.id === 'two' || shot.id === 'reveal') D.tiltW = .16;
  if (Q.has('nodof')) { D.maxCoc = 0; D.tiltAmt = 0; }
  if (Q.has('sheet')) { renderer.setRenderTarget(null); renderer.setClearColor('#0b0d14'); renderer.clear(); drawSheet(); return; }
  if (!Q.has('textonly')) post.composer.render();   // ?textonly=1: overlay only, for the reading-time check
  drawOverlay(t); lastT = t;
}
let lastT = null;
window.TEXTS = t => { if (lastT !== t + FROM) window.render(t); return texts(); };

// —— model sheet (?sheet=1): every pose of every sprite, enlarged with nearest-neighbour ——
import { atlas, drawPerson, drawBot, HANK_LOOK } from './chars.js';
function drawSheet() {
  const cv = document.getElementById('ov'), g = cv.getContext('2d');
  g.clearRect(0, 0, W, H); g.fillStyle = '#0b0d14'; g.fillRect(0, 0, W, H); g.imageSmoothingEnabled = false;
  const S = 4, FW = 34, FH = 50, per = 7, cw = FW * S + 10, chH = FH * S + 34;
  let y = 60;
  g.font = '600 34px Cinzel'; g.fillStyle = '#e2c989'; g.textAlign = 'center'; g.fillText('THE LAST DONUT · MODEL SHEET', W / 2, y); y += 40;
  const block = (title, A, names) => {
    g.font = '600 26px Cinzel'; g.fillStyle = '#d8c28e'; g.textAlign = 'left'; g.fillText(title, 40, y + 4); y += 18;
    names.forEach((n, i) => {
      const col = i % per, row = Math.floor(i / per), x = 40 + col * cw, yy = y + row * chH;
      const k = A.names.indexOf(n);
      g.fillStyle = '#161a26'; g.fillRect(x, yy, FW * S, FH * S);
      g.drawImage(A.canvas, k * FW, 0, FW, FH, x, yy, FW * S, FH * S);
      g.font = '500 18px "Cormorant Garamond"'; g.fillStyle = '#b8b0a0'; g.textAlign = 'center'; g.fillText(n, x + FW * S / 2, yy + FH * S + 20);
    });
    y += Math.ceil(names.length / per) * chH + 22;
  };
  block('HANK', hank.atlas, Object.keys(TABLES.HANK));
  block('THE AI', bot.atlas, Object.keys(TABLES.BOT));
  const cw2 = [whisper, ...crowd];
  g.font = '600 26px Cinzel'; g.fillStyle = '#d8c28e'; g.textAlign = 'left'; g.fillText('COWORKERS', 40, y + 4); y += 18;
  const picks = [[whisper, 'whisper'], [whisper, 'smug'], [crowd[0], 'idle0'], [crowd[1], 'idle0'], [crowd[1], 'smug'], [crowd[2], 'idle0'], [sitters[0], 'sit']];
  picks.forEach(([c, n], i) => { const x = 40 + i * cw, k = c.atlas.names.indexOf(n); g.fillStyle = '#161a26'; g.fillRect(x, y, FW * S, FH * S); g.drawImage(c.atlas.canvas, k * FW, 0, FW, FH, x, y, FW * S, FH * S); g.font = '500 18px "Cormorant Garamond"'; g.fillStyle = '#b8b0a0'; g.textAlign = 'center'; g.fillText(c.kind + ' ' + n, x + FW * S / 2, y + FH * S + 20); });
}
window.READY = true;
