// The office floor as one toy diorama, laid out in depth so it reads in a vertical frame:
// open office (front) -> elevator lobby -> printer hallway -> break room (back).
// Cold morning window light is the ambient key; the practicals carry the story
// (monitors, the elevator car, the printer's red error light, the break-room lamp and the
// donut box that glows like a treasure chest).
import * as THREE from 'three';
import { PX, ramp, h2, fbm, texOf, woodPlanks, glow } from './px.js';
import { mat, mesh, box } from './kit.js';
import { particles, flick } from './fx.js';
import { makeChar } from './chars.js';

// —— surfaces ————————————————————————————————————————————————————————————————————————————
function carpet(w, h, seed = 3) {
  const P = new PX(w, h), C = ramp(['#2a3448', '#38445e', '#475674', '#58688c'], .45);
  P.fill((x, y) => { let v = .45 + (fbm(x * .2, y * .2, seed) - .5) * .5 + (h2(x, y, seed) - .5) * .2; if ((x + y) % 12 === 0) v -= .12; return C(v, x, y); });
  return P.done();
}
function tiles(w, h, seed = 5) {
  const P = new PX(w, h), C = ramp(['#4c4f57', '#6b6f78', '#8a8e96', '#a9adb3'], .45);
  P.fill((x, y) => { const e = x % 12 === 0 || y % 12 === 0; let v = e ? .12 : .6 + (fbm(x * .3, y * .3, seed) - .5) * .25; if (h2(x >> 2, y >> 2, seed) > .97) v -= .2; return C(v, x, y); });
  return P.done();
}
function wallTex(w, h, cols, seed = 7) {
  const P = new PX(w, h), C = ramp(cols, .45);
  P.fill((x, y) => { let v = .55 + (fbm(x * .12, y * .12, seed) - .5) * .35; if (y > h - 6) v = .2 + (y === h - 6 ? .3 : 0); if (h2(x, y, seed) > .99) v -= .25; return C(v, x, y); });
  return P.done();
}
function metal(w, h, seed = 9) {
  const P = new PX(w, h), C = ramp(['#3a3f48', '#5c636e', '#848c97', '#aeb5bf', '#d0d6dd'], .45);
  P.fill((x, y) => C(.5 + (x % 8 < 1 ? -.25 : 0) + (fbm(x * .05, y * .4, seed) - .5) * .3, x, y));
  return P.done();
}
const pixMat = (canvas, o = {}) => mat(canvas, o);
const solid = (col, o = {}) => new THREE.MeshStandardMaterial({ color: col, roughness: o.rough ?? .85, metalness: o.metal ?? 0, emissive: new THREE.Color(o.em ?? '#000'), emissiveIntensity: o.emI ?? 1 });

// screen texture for monitors (cyan UI, pixel)
function screenTex(seed) {
  const P = new PX(24, 16), C = ramp(['#0b2a3a', '#145a7a', '#2aa0d0', '#8fe0ff'], .4);
  P.fill((x, y) => { let v = .25 + (y < 3 ? .2 : 0); if (y > 4 && y % 3 === 1 && x > 2 && x < 6 + h2(y, 0, seed) * 14) v = .8; return C(v, x, y); });
  return texOf(P.done());
}
// pink donut box with a white logo stripe
function boxTex() {
  const P = new PX(24, 24), C = ramp(['#8a2c52', '#c4467a', '#e874a2', '#ffb2cf'], .4);
  P.fill((x, y) => { let v = .55 + (h2(x, y, 4) - .5) * .15; if (y > 9 && y < 14) return [250, 244, 236]; if (x < 1 || y < 1 || x > 22 || y > 22) v = .25; return C(v, x, y); });
  return texOf(P.done());
}
// sticky note with "THANKS! - AI" in pixel letters (the one text inside the diorama)
function noteTex() {
  const P = new PX(32, 32), C = ramp(['#c9a628', '#ecd040', '#fff07a'], .4);
  P.fill((x, y) => C(.6 + (h2(x, y, 2) - .5) * .2 - (y > 28 ? .3 : 0), x, y));
  const F = { T: ['111', '010', '010', '010', '010'], H: ['101', '101', '111', '101', '101'], A: ['010', '101', '111', '101', '101'], N: ['1001', '1101', '1011', '1001', '1001'], K: ['101', '110', '100', '110', '101'], S: ['011', '100', '010', '001', '110'], '!': ['1', '1', '1', '0', '1'], '-': ['000', '000', '111', '000', '000'], I: ['111', '010', '010', '010', '111'] };
  const ink = [40, 30, 60];
  const write = (s, x0, y0) => { let x = x0; for (const ch of s) { const g = F[ch]; if (!g) { x += 2; continue; } g.forEach((row, j) => [...row].forEach((b, i) => { if (b === '1') P.set(x + i, y0 + j, ink); })); x += g[0].length + 1; } };
  write('THANKS!', 2, 7); write('-AI', 10, 17);
  for (const [hx, hy] of [[24, 17], [26, 17], [23, 18], [24, 18], [25, 18], [26, 18], [27, 18], [24, 19], [25, 19], [26, 19], [25, 20]]) P.set(hx, hy, [220, 60, 90]);   // a small heart
  return texOf(P.done());
}

// —— props ————————————————————————————————————————————————————————————————————————————
function desk(x, z, seed) {
  const g = new THREE.Group();
  const top = box(1.5, .06, .8, pixMat(woodPlanks(36, 20, { pw: 20, len: 36, seed, nails: false, cols: ['#4a3426', '#6a4b34', '#8a6646', '#a8835c'] })));
  top.position.y = .72; g.add(top);
  for (const sx of [-.68, .68]) { const l = box(.06, .72, .7, solid('#c9ced6', { rough: .5, metal: .4 })); l.position.set(sx, 0, 0); g.add(l); }
  const mon = box(.62, .38, .05, solid('#15191f', { rough: .4 })); mon.position.set(0, .86, -.18); g.add(mon);
  const scr = new THREE.Mesh(new THREE.PlaneGeometry(.56, .32), new THREE.MeshStandardMaterial({ map: screenTex(seed), emissiveMap: screenTex(seed), emissive: new THREE.Color('#ffffff'), emissiveIntensity: 1.4 }));
  scr.position.set(0, 1.05, -.15); g.add(scr);
  const stand = box(.06, .14, .06, solid('#2a2f38')); stand.position.set(0, .78, -.2); g.add(stand);
  g.position.set(x, 0, z); g.rotation.y = -Math.PI / 2; return g;
}
function chair(x, z, col = '#2d3440') {
  const g = new THREE.Group();
  const seat = box(.46, .08, .44, solid(col)); seat.position.y = .44; g.add(seat);
  const back = box(.42, .5, .07, solid(col)); back.position.set(0, .5, -.2); g.add(back);
  const post = box(.05, .44, .05, solid('#8d939c', { metal: .6, rough: .4 })); g.add(post);
  g.position.set(x, 0, z); return g;
}
function plant(x, z, s = 1) {
  const g = new THREE.Group();
  const pot = box(.36, .4, .36, solid('#e8e4dc')); g.add(pot);
  const P = new PX(24, 32), C = ramp(['#12301a', '#1f5228', '#2f7a38', '#4ea550'], .45);
  P.fill((x2, y) => { const cx = 12 + Math.sin(y * .5) * 2, w = 10 * Math.sin(Math.PI * Math.min(1, y / 30)); if (Math.abs(x2 - cx) < w * (.6 + .4 * fbm(x2 * .3, y * .3, 3))) return C(.3 + fbm(x2 * .4, y * .4, 5) * .7, x2, y); return null; });
  const tex = texOf(P.done());
  for (const r of [0, Math.PI / 2]) { const m = new THREE.Mesh(new THREE.PlaneGeometry(.75, 1), new THREE.MeshStandardMaterial({ map: tex, alphaTest: .5, side: THREE.DoubleSide })); m.position.y = .85; m.rotation.y = r; m.castShadow = true; g.add(m); }
  g.position.set(x, 0, z); g.scale.setScalar(s); return g;
}

export const SPOTS = {
  hankDesk: [-3.05, 0, 4.1], whisper: [-3.95, 0, 3.85],
  elevator: [4.95, 0, 0.1], hallStart: [3.4, 0, -1.1], printer: [1.4, 0, -3.4], hallEnd: [-1.2, 0, -3.0],
  door: [-2.0, 0, -5.0], switchP: [-1.25, .78, -4.9], table: [0.0, 0, -7.4], kneel: [0.75, 0, -7.6],
  bot: [-3.0, 0, -9.1],
};

export function buildOffice() {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color('#0b0f1a');
  scene.fog = new THREE.FogExp2('#18223a', .007);

  // —— floors ——
  const fCarpet = pixMat(carpet(96, 96)), fTile = pixMat(tiles(96, 96)), fWood = pixMat(woodPlanks(96, 96, { pw: 8, len: 48, seed: 7, cols: ['#3a2618', '#5a3a24', '#7a5234', '#946a44'] }));
  const slab = (w, d, x, z, m) => { const s = box(w, .2, d, m); s.position.set(x, -.2, z); return s; };
  scene.add(slab(12, 6.5, 0, 4.75, fCarpet), slab(12, 3, 0, 0, fTile), slab(12, 3.5, 0, -3.25, fTile), slab(12, 5, 0, -7.5, fWood));
  // diorama base (the "table" the model stands on)
  const base = box(13, .6, 19.4, solid('#141822')); base.position.set(0, -.8, -1); scene.add(base);

  // —— walls ——
  const wGrey = pixMat(wallTex(48, 64, ['#59606c', '#737b88', '#8e96a2', '#a8afb9'])), wWarm = pixMat(wallTex(48, 64, ['#6b5a4a', '#8a7660', '#a6907a', '#c0a990'], 11));
  const wall = (w, h, d, x, z, m) => { const b = box(w, h, d, m); b.position.set(x, 0, z); return b; };
  scene.add(wall(.2, 2.8, 18, -6.1, -1, wGrey));                 // left wall (windows cut in below)
  scene.add(wall(.2, 2.8, 9, 6.1, -5.5, wGrey), wall(.2, 2.8, 7, 6.1, 4.5, wGrey));   // right wall, split for the elevator
  const lint = wall(.2, .5, 2, 6.1, 0, wGrey); lint.position.y = 2.3; scene.add(lint);
  scene.add(wall(12.4, 2.8, .2, 0, -10.1, wWarm));               // break room back wall
  // low partitions between zones (cutaway height so the high camera sees in)
  scene.add(wall(4.6, .8, .14, -3.7, 1.5, wGrey), wall(4.6, .8, .14, 3.7, 1.5, wGrey));
  scene.add(wall(7.6, .75, .14, -2.2, -1.5, wGrey), wall(1.2, .75, .14, 5.4, -1.5, wGrey));   // lobby | hallway, gap near the elevator
  scene.add(wall(3.5, .95, .16, -4.25, -5.0, wWarm), wall(7.5, .95, .16, 2.25, -5.0, wWarm));   // break room front wall, door gap at x -2

  // —— windows (cold morning daylight) ——
  const winM = new THREE.MeshStandardMaterial({ color: '#cfe0ff', emissive: new THREE.Color('#bcd4ff'), emissiveIntensity: 1.6 });
  for (const z of [6.4, 4.2, 2.2]) { const w = new THREE.Mesh(new THREE.PlaneGeometry(1.6, 1.4), winM); w.position.set(-5.98, 1.6, z); w.rotation.y = Math.PI / 2; scene.add(w); const fr = box(.08, .1, 1.7, solid('#2a2f38')); fr.position.set(-5.95, 2.32, z); scene.add(fr); }
  const bwin = new THREE.Mesh(new THREE.PlaneGeometry(1.8, 1.1), new THREE.MeshStandardMaterial({ color: '#9fb8e8', emissive: new THREE.Color('#7d9ad6'), emissiveIntensity: 1.1 }));
  bwin.position.set(3.2, 1.7, -9.98); scene.add(bwin);

  // —— open office ——
  const desks = [[-2.3, 4.1, 1], [0.2, 4.1, 2], [2.7, 4.1, 3], [-2.3, 6.6, 4], [0.2, 6.6, 5], [2.7, 6.6, 6]];
  desks.forEach(([x, z, s]) => { scene.add(desk(x, z, s)); const c = chair(x - .75, z); c.rotation.y = Math.PI / 2; scene.add(c); });
  scene.add(plant(-5.4, 7.4, 1.2), plant(5.3, 7.3, 1.1), plant(-5.4, 2.0, 1), plant(5.4, 2.2, .9));
  const warmL = [[-2.3, 5.35], [2.7, 5.35], [0.2, 2.9]].map(([x, z]) => { const l = new THREE.PointLight('#ffc98a', 3.2, 6.5, 1.8); l.position.set(x, 2.5, z); scene.add(l); return l; });
  const monLights = desks.slice(0, 3).map(([x, z]) => { const l = new THREE.PointLight('#6fc8ff', .9, 2.4, 2); l.position.set(x - .2, 1.1, z); scene.add(l); return l; });

  // —— elevator (right wall) ——
  const eM = pixMat(metal(32, 64));
  const cabM = solid('#d8cfbf', { rough: .6 });
  const cabFloor = box(1.7, .1, 2, solid('#7a6a58')); cabFloor.position.set(7.05, -.1, 0);
  const cabBack = box(.1, 2.5, 2, cabM); cabBack.position.set(7.9, 0, 0);
  const cabS1 = box(1.7, 2.5, .1, cabM), cabS2 = box(1.7, 2.5, .1, cabM); cabS1.position.set(7.05, 0, -1); cabS2.position.set(7.05, 0, 1);
  const cabTop = box(1.7, .1, 2, cabM); cabTop.position.set(7.05, 2.5, 0);
  scene.add(cabFloor, cabBack, cabS1, cabS2, cabTop);
  const cabLight = new THREE.PointLight('#ffe6b8', 3.2, 3.5, 2); cabLight.position.set(6.6, 2.1, 0); scene.add(cabLight);
  for (const z of [-1.04, 1.04]) { const j = box(.3, 2.3, .12, eM); j.position.set(5.98, 0, z); scene.add(j); }
  const head = box(.3, .2, 2.2, eM); head.position.set(5.98, 2.2, 0); scene.add(head);
  const doorL = box(.06, 2.2, 1.0, eM), doorR = box(.06, 2.2, 1.0, eM); doorL.position.set(6.08, 0, -.5); doorR.position.set(6.08, 0, .5); scene.add(doorL, doorR);
  const floorInd = box(.04, .14, .5, solid('#101010', { em: '#ff8a3a', emI: 1.5 })); floorInd.position.set(5.82, 2.45, 0); scene.add(floorInd);
  const callBtn = box(.04, .1, .06, solid('#101010', { em: '#ffcf6a', emI: 2 })); callBtn.position.set(5.96, 1.1, -1.32); scene.add(callBtn);

  // —— hallway: the printer beast ——
  const printer = new THREE.Group(); printer.position.set(...SPOTS.printer); scene.add(printer);
  const pBody = box(1.5, 1.15, 1.0, solid('#d9dde2', { rough: .55 })); printer.add(pBody);
  const pTop = box(1.4, .16, .9, solid('#8a929c')); pTop.position.y = 1.15; printer.add(pTop);
  const mouth = box(1.1, .14, .04, solid('#0c0e12')); mouth.position.set(.05, .72, .5); printer.add(mouth);
  const tray = box(.9, .04, .5, solid('#c2c8d0')); tray.position.set(.05, .62, .72); printer.add(tray);
  const stack = box(.6, .08, .4, solid('#f4f2ec')); stack.position.set(.05, .66, .7); printer.add(stack);
  const feet = box(1.3, .12, .8, solid('#3a3f48')); feet.position.y = -.0; printer.add(feet);
  const errLed = box(.14, .1, .02, solid('#300', { em: '#ff2a2a', emI: 3 })); errLed.position.set(-.5, .98, .51); printer.add(errLed);
  const panel = box(.36, .2, .03, solid('#2a2f38', { em: '#3a8aff', emI: .6 })); panel.position.set(.4, .95, .5); printer.add(panel);
  const errLight = new THREE.PointLight('#ff3030', 0, 4, 2); errLight.position.set(SPOTS.printer[0] - .4, 1.3, SPOTS.printer[2] + 1.3); scene.add(errLight);
  const errGlow = glow('#ff4040', .32, 1); errGlow.position.set(SPOTS.printer[0] - .5, 1.03, SPOTS.printer[2] + .55); errGlow.material.opacity = 0; scene.add(errGlow);
  // hallway ceiling fixtures (they flicker during the printer fight)
  const hallLamps = [[-1.0, -2.6], [2.3, -3.4]].map(([x, z]) => {
    const fx = box(.9, .06, .25, solid('#e8eef8', { em: '#dfe9ff', emI: 1.6 })); fx.position.set(x, 2.5, z); fx.visible = false; scene.add(fx);
    const l = new THREE.PointLight('#dfe9ff', 2.2, 5, 2); l.position.set(x, 2.3, z); scene.add(l);
    return { fx, l };
  });
  // paper storm: real sheets (thin lit planes) that tumble out of the printer's mouth
  const PAPER = { k: 0 };
  const sheetTex = (() => { const P = new PX(8, 10), C = ramp(['#c9c6bc', '#e6e3da', '#f8f6f0'], .3); P.fill((x, y) => (y % 3 === 1 && x > 0 && x < 7 ? [150, 150, 160] : C(.7 - (x === 0 ? .2 : 0), x, y))); return texOf(P.done()); })();
  const NP = 46, paper = new THREE.InstancedMesh(new THREE.PlaneGeometry(.21, .27), new THREE.MeshStandardMaterial({ map: sheetTex, side: THREE.DoubleSide, roughness: .8, emissive: new THREE.Color('#ffffff'), emissiveIntensity: .12 }), NP);
  paper.castShadow = true; paper.frustumCulled = false;
  const _m = new THREE.Object3D();
  paper.userData.update = t => {
    for (let i = 0; i < NP; i++) {
      const k = (i * 0.618) % 1, life = (t * .8 + k) % 1, a = .3 + (i * 2.399) % 2.6;
      const on = PAPER.k > .01 && life < .96;
      _m.position.set(SPOTS.printer[0] + Math.cos(a) * life * 2.8 + Math.sin(t * 3 + i) * .2,
        .75 + Math.sin(life * Math.PI) * (1.1 + (i % 5) * .22) - life * .35,
        SPOTS.printer[2] + .55 + Math.sin(a) * life * 2.4);
      _m.rotation.set(t * (3 + i % 4) + i, t * (2 + i % 3) + i * 2, t * 1.7 + i);
      _m.scale.setScalar(on ? Math.min(1, life * 8) * PAPER.k : 0.0001);
      _m.updateMatrix(); paper.setMatrixAt(i, _m.matrix);
    }
    paper.instanceMatrix.needsUpdate = true;
  };
  scene.add(paper);

  // —— break room ——
  const table = new THREE.Group(); table.position.set(...SPOTS.table); scene.add(table);
  const tTop = new THREE.Mesh(new THREE.CylinderGeometry(.75, .75, .07, 20), pixMat(woodPlanks(40, 40, { pw: 40, len: 80, seed: 3, nails: false, cols: ['#5a3a24', '#7a5234', '#946a44', '#b08460'] })));
  tTop.position.y = .74; tTop.castShadow = tTop.receiveShadow = true; table.add(tTop);
  const tLeg = new THREE.Mesh(new THREE.CylinderGeometry(.06, .2, .74, 10), solid('#2a2f38')); tLeg.position.y = .37; table.add(tLeg);
  [[-.25, -1.05], [1.05, .35]].forEach(([x, z]) => { const c = chair(SPOTS.table[0] + x, SPOTS.table[2] + z, '#6a4a34'); c.rotation.y = Math.atan2(-x, -z); scene.add(c); });
  // donut box: base + hinged lid
  const dbox = new THREE.Group(); dbox.position.set(0, .78, 0); table.add(dbox);
  const bMat = new THREE.MeshStandardMaterial({ map: boxTex(), roughness: .7 });
  const bBase = new THREE.Mesh(new THREE.BoxGeometry(.5, .14, .5).translate(0, .07, 0), bMat); bBase.castShadow = true; dbox.add(bBase);
  const lidPivot = new THREE.Group(); lidPivot.position.set(0, .14, -.25); dbox.add(lidPivot);
  const lid = new THREE.Mesh(new THREE.BoxGeometry(.52, .03, .52).translate(0, .015, .26), bMat); lid.castShadow = true; lidPivot.add(lid);
  const inside = new THREE.Mesh(new THREE.PlaneGeometry(.46, .46), new THREE.MeshStandardMaterial({ color: '#cdbba0', roughness: .95 })); inside.rotation.x = -Math.PI / 2; inside.position.y = .141; dbox.add(inside);
  const crumbs = new THREE.Group(); dbox.add(crumbs);
  for (let i = 0; i < 16; i++) { const a = i / 16 * 6.283 + h2(i, 3), r = .17 + h2(i, 1) * .04; const c = box(.018, .01, .018, solid(i % 3 ? '#b87c3a' : '#e874a2')); c.position.set(Math.cos(a) * r, .142, Math.sin(a) * r); crumbs.add(c); }
  const note = new THREE.Mesh(new THREE.PlaneGeometry(.2, .2), new THREE.MeshStandardMaterial({ map: noteTex(), roughness: .9 }));
  note.rotation.x = -Math.PI / 2; note.rotation.z = .12; note.position.set(.0, .146, .02); dbox.add(note);
  const treasure = glow('#ffd27a', 1.8, 1.0); treasure.position.set(0, 1.0, 0); table.add(treasure);
  const treasureLight = new THREE.PointLight('#ffd08a', 0, 3.5, 2); treasureLight.position.set(0, 1.25, .3); table.add(treasureLight);
  // god rays from the box (billboard cards)
  const rayTex = (() => { const c = document.createElement('canvas'); c.width = 16; c.height = 64; const x = c.getContext('2d'); const gr = x.createLinearGradient(0, 64, 0, 0); gr.addColorStop(0, 'rgba(255,220,140,.9)'); gr.addColorStop(1, 'rgba(255,220,140,0)'); x.fillStyle = gr; x.fillRect(0, 0, 16, 64); const s = x.createLinearGradient(0, 0, 16, 0); s.addColorStop(0, 'rgba(0,0,0,1)'); s.addColorStop(.35, 'rgba(0,0,0,0)'); s.addColorStop(.65, 'rgba(0,0,0,0)'); s.addColorStop(1, 'rgba(0,0,0,1)'); x.globalCompositeOperation = 'destination-out'; x.fillStyle = s; x.fillRect(0, 0, 16, 64); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; })();
  const rays = new THREE.Group(); rays.position.set(0, .9, 0); table.add(rays);
  for (let i = 0; i < 5; i++) { const r = new THREE.Mesh(new THREE.PlaneGeometry(.18, 1.4).translate(0, .7, 0), new THREE.MeshBasicMaterial({ map: rayTex, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, opacity: 0, fog: false })); r.rotation.z = (i - 2) * .32; rays.add(r); }
  // fridge, counter, coffee machine, light switch, hanging lamp
  const fridge = box(.8, 1.9, .7, solid('#e6e9ee', { rough: .4 })); fridge.position.set(4.9, 0, -9.4); scene.add(fridge);
  const counter = box(3.2, .9, .6, solid('#7a6a5a')); counter.position.set(1.2, 0, -9.65); scene.add(counter);
  const coffee = box(.4, .45, .35, solid('#20242c', { em: '#ff7a2a', emI: .0 })); coffee.position.set(.2, .9, -9.65); scene.add(coffee);
  const sw = box(.08, .12, .02, solid('#f2f2f2')); sw.position.set(...SPOTS.switchP); scene.add(sw);
  const lampShade = new THREE.Mesh(new THREE.ConeGeometry(.32, .26, 16, 1, true), new THREE.MeshStandardMaterial({ color: '#e0a040', side: THREE.DoubleSide, emissive: new THREE.Color('#ffb050'), emissiveIntensity: 0 }));
  lampShade.position.set(0, 2.25, -7.4); scene.add(lampShade);
  const cord = box(.02, .5, .02, solid('#1a1a1a')); cord.position.set(0, 2.35, -7.4); scene.add(cord);
  const lamp = new THREE.PointLight('#ffc070', 0, 7, 1.6); lamp.position.set(0, 2.05, -7.0); lamp.castShadow = true; lamp.shadow.mapSize.set(1024, 1024); lamp.shadow.bias = -.004; scene.add(lamp);
  const lampGlow = glow('#ffc070', 1.0, 1.2); lampGlow.position.set(0, 2.1, -7.4); scene.add(lampGlow);
  scene.add(plant(5.2, -6.0, 1.0));

  // —— lights ——
  const key = new THREE.DirectionalLight('#d8e4ff', 2.0); key.position.set(-14, 16, 8); key.target.position.set(0, 0, -1);
  key.castShadow = true; key.shadow.mapSize.set(2048, 2048); const sc = key.shadow.camera; sc.left = -12; sc.right = 12; sc.top = 14; sc.bottom = -14; sc.near = 1; sc.far = 60; key.shadow.bias = -.0006;
  scene.add(key, key.target);
  const hemi = new THREE.HemisphereLight('#a9bde8', '#3a2c22', 1.0); scene.add(hemi);
  const fill = new THREE.PointLight('#b4c6f0', 1.6, 6, 2); scene.add(fill);   // front fill that travels with Hank

  // —— cast ——
  const hank = makeChar('hank');
  const whisper = makeChar('greyBob');
  const crowd = [makeChar('beigeBun'), makeChar('navy'), makeChar('slateBald')];
  const bot = makeChar('bot');
  const sitters = [[0.2, 4.1, 'navy'], [2.7, 6.6, 'beigeBun'], [-2.3, 6.6, 'slateBald']].map(([x, z, k]) => { const c = makeChar(k); c.root.position.set(x - .75, 0, z); return c; });
  scene.add(hank.root, whisper.root, bot.root, ...crowd.map(c => c.root), ...sitters.map(c => c.root));
  crowd.forEach((c, i) => c.root.position.set([6.4, 6.85, 6.45][i], 0, [-.62, -.15, .3][i]));
  bot.root.position.set(...SPOTS.bot);
  const botChair = chair(SPOTS.bot[0] - .05, SPOTS.bot[2] - .12, '#6a4a34'); scene.add(botChair);

  // dust in the window light
  const dust = particles(90, (i, t, o) => { o.x = -5 + ((i * 3.7) % 9) + Math.sin(t * .3 + i) * .2; o.y = .3 + ((i * 1.91 + t * .06) % 2.4); o.z = 1.5 + ((i * 5.3) % 6.5); o.a = .22; o.s = .03; o.r = .85; o.g = .9; o.b = 1; }, { soft: 1 });
  scene.add(dust);

  return {
    scene, hank, whisper, crowd, bot, sitters, key, hemi, fill, monLights,
    elevator: { doorL, doorR, cabLight }, printer: { errLed, errLight, errGlow, hallLamps, paper, PAPER },
    breakroom: { lamp, lampGlow, lampShade, lidPivot, crumbs, note, treasure, treasureLight, rays, coffee },
    dust,
  };
}
export { flick };
