// 2D overlay for the vertical frame: chapter plates, RPG dialogue boxes with name plates,
// narrator subtitles, and the QUEST FAILED end card. Everything sits inside the 9:16 safe area
// (clear of the top 220 px and the bottom 380 px that phone apps cover).
import { VO, CHAPTERS, T, DUR } from './story.js';

const cv = document.getElementById('ov'), g = cv.getContext('2d');
export const W = 1080, H = 1920;
let DURS = {};
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const seg = (t, a, b) => clamp((t - a) / (b - a));
const ss = x => { x = clamp(x); return x * x * (3 - 2 * x); };

export async function overlayReady() {
  await Promise.all(['500 40px Cinzel', '700 40px Cinzel', 'italic 500 40px "Cormorant Garamond"', '600 40px "Cormorant Garamond"', '500 40px "Cormorant Garamond"'].map(f => document.fonts.load(f)));
  DURS = await (await fetch('voices/dur.json')).json();
}
export const durOf = id => DURS[id] || 2;

// reading time a line needs on screen (DIRECTOR §7): chars / 15 + 1.5 s, and at least 1.8 s
const need = s => Math.max(1.8, s.replace(/\s/g, '').length / 15 + 1.5);
// when each dialogue box closes: after its voice plus a beat, and never before the reading time
export function dlgOut(v) {
  const d = durOf(v.id), i = VO.indexOf(v), next = VO.slice(i + 1).find(x => x.dlg);
  let out = v.t + Math.max(d + .9, need(v.who + ': ' + v.sub) + .1);   // the name plate is read too
  if (next) out = Math.min(out, next.t - .12);
  return out;
}

function ornament(cx, y, w, a) {
  g.save(); g.globalAlpha = a; g.fillStyle = '#e2c989'; g.lineWidth = 2;
  for (const s of [-1, 1]) {
    const gr = g.createLinearGradient(cx, 0, cx + s * w, 0); gr.addColorStop(0, 'rgba(226,201,137,1)'); gr.addColorStop(1, 'rgba(226,201,137,0)');
    g.strokeStyle = gr; g.beginPath(); g.moveTo(cx + s * 18, y); g.lineTo(cx + s * w, y); g.stroke();
    g.beginPath(); g.arc(cx + s * 30, y, 3, 0, 7); g.fill();
  }
  g.strokeStyle = '#e2c989';
  g.beginPath(); g.moveTo(cx, y - 9); g.lineTo(cx + 9, y); g.lineTo(cx, y + 9); g.lineTo(cx - 9, y); g.closePath(); g.stroke();
  g.beginPath(); g.moveTo(cx, y - 4); g.lineTo(cx + 4, y); g.lineTo(cx, y + 4); g.lineTo(cx - 4, y); g.closePath(); g.fill();
  g.restore();
}
function spacedW(text, sp) { return [...text].reduce((a, c) => a + g.measureText(c).width, 0) + sp * ([...text].length - 1); }
function spaced(text, x, y, sp) {
  const ws = [...text].map(c => g.measureText(c).width), tot = ws.reduce((a, b) => a + b, 0) + sp * (ws.length - 1);
  let cx = x - tot / 2; [...text].forEach((c, i) => { g.fillText(c, cx + ws[i] / 2, y); cx += ws[i] + sp; });
}
function glowText(fn, col, blur) { g.save(); g.shadowColor = col; g.shadowBlur = blur; fn(); g.restore(); fn(); }
function wrap(text, maxW) { const words = text.split(' '), lines = []; let cur = ''; for (const w of words) { const n = cur ? cur + ' ' + w : w; if (g.measureText(n).width > maxW && cur) { lines.push(cur); cur = w; } else cur = n; } if (cur) lines.push(cur); return lines; }

// —— Chapter plate (over the picture, upper third) ——
const CH_Y = 380;
function chapter(t, [a, b, label, title]) {
  const a0 = ss(seg(t, a, a + .5)), a1 = ss(seg(t, a + .35, a + 1.0)), out = 1 - ss(seg(t, b - .45, b));
  if (a0 * out <= 0) return null;
  g.save(); g.textAlign = 'center'; g.textBaseline = 'middle';
  const bg = g.createLinearGradient(0, CH_Y - 150, 0, CH_Y + 150); bg.addColorStop(0, 'rgba(4,6,14,0)'); bg.addColorStop(.3, 'rgba(4,6,14,.62)'); bg.addColorStop(.7, 'rgba(4,6,14,.62)'); bg.addColorStop(1, 'rgba(4,6,14,0)');
  g.globalAlpha = a0 * out; g.fillStyle = bg; g.fillRect(0, CH_Y - 150, W, 300);
  g.fillStyle = '#d8c28e'; g.font = '500 40px Cinzel'; spaced(label, W / 2, CH_Y - 58, 12);
  ornament(W / 2, CH_Y - 8, 230 * (.4 + .6 * a0), a0 * out);
  g.globalAlpha = a1 * out; g.fillStyle = '#f6eedb'; g.font = 'italic 500 92px "Cormorant Garamond"';
  glowText(() => g.fillText(title, W / 2, CH_Y + 62 - (1 - a1) * 10), 'rgba(255,190,110,.4)', 26);
  g.restore();
  g.font = '500 40px Cinzel'; const lw = spacedW(label, 12); g.font = 'italic 500 92px "Cormorant Garamond"'; const tw = g.measureText(title).width;
  return [{ id: 'ch' + label, text: label, x0: W / 2 - lw / 2, y0: CH_Y - 80, x1: W / 2 + lw / 2, y1: CH_Y - 36 }, { id: 'ct' + title, text: title, x0: W / 2 - tw / 2, y0: CH_Y + 16, x1: W / 2 + tw / 2, y1: CH_Y + 108 }];
}

// —— Dialogue box (dark plate, thin gold frame, name plate, typed text) ——
const BW = 940, BH = 250, BX = (W - BW) / 2, BY = H - 380 - BH;
function dialog(t, v) {
  const out = dlgOut(v), a = ss(seg(t, v.t - .18, v.t + .12)) * (1 - ss(seg(t, out - .25, out)));
  if (a <= 0) return null;
  const x = BX, y = BY + (1 - a) * 16;
  g.save(); g.globalAlpha = a;
  const bgr = g.createLinearGradient(0, y, 0, y + BH); bgr.addColorStop(0, 'rgba(14,18,34,.88)'); bgr.addColorStop(1, 'rgba(6,8,18,.92)');
  g.fillStyle = bgr; g.fillRect(x, y, BW, BH);
  g.strokeStyle = 'rgba(214,190,130,.95)'; g.lineWidth = 2.5; g.strokeRect(x + .5, y + .5, BW - 1, BH - 1);
  g.strokeStyle = 'rgba(214,190,130,.35)'; g.lineWidth = 1.2; g.strokeRect(x + 9.5, y + 9.5, BW - 19, BH - 19);
  for (const [cx, cy] of [[x, y], [x + BW, y], [x, y + BH], [x + BW, y + BH]]) { g.fillStyle = '#e2c989'; g.beginPath(); g.moveTo(cx, cy - 8); g.lineTo(cx + 8, cy); g.lineTo(cx, cy + 8); g.lineTo(cx - 8, cy); g.fill(); }
  // name plate
  g.font = '600 40px Cinzel'; const nw = spacedW(v.who, 4) + 64;
  g.fillStyle = 'rgba(10,12,24,.96)'; g.fillRect(x + 40, y - 30, nw, 58); g.strokeStyle = 'rgba(214,190,130,.95)'; g.lineWidth = 2; g.strokeRect(x + 40.5, y - 29.5, nw - 1, 57);
  g.fillStyle = v.who === 'HANK' ? '#9fe39a' : v.who === 'AI' ? '#9fe6ff' : '#e8d5a4'; g.textAlign = 'center'; g.textBaseline = 'middle'; spaced(v.who, x + 40 + nw / 2, y - 1, 4);
  // body: typed over ~90 % of the voice
  g.font = '500 58px "Cormorant Garamond"'; g.fillStyle = '#f6f1e6'; g.textAlign = 'left';
  const d = durOf(v.id), n = v.sub.length, shown = Math.floor(n * clamp((t - v.t + .05) / (d * .9)));
  const lines = wrap(v.sub, BW - 130); let k = shown;
  const y0 = y + 72 + (lines.length < 3 ? (3 - lines.length) * 34 : 0) - (lines.length === 1 ? 16 : 0);
  lines.forEach((L, i) => { const s = L.slice(0, Math.max(0, k)); k -= L.length + 1; g.fillText(s, x + 64, y0 + i * 70); });
  if (shown >= n && Math.floor(t * 2.5) % 2 === 0) { g.fillStyle = '#e2c989'; const tx = x + BW - 58, ty = y + BH - 40; g.beginPath(); g.moveTo(tx - 11, ty - 6); g.lineTo(tx + 11, ty - 6); g.lineTo(tx, ty + 7); g.fill(); }
  g.restore();
  return [{ id: 'dlg' + v.id, text: v.who + ': ' + v.sub, x0: x, y0: y - 30, x1: x + BW, y1: y + BH }];
}

// —— Narrator subtitle (italic, soft band) ——
function subtitle(t, v) {
  const d = durOf(v.id), out = v.t + Math.max(d + .8, need(v.sub)), a = ss(seg(t, v.t - .35, v.t)) * (1 - ss(seg(t, out - .35, out)));
  if (a <= 0) return;
  g.save(); g.globalAlpha = a; g.textAlign = 'center'; g.textBaseline = 'alphabetic'; g.font = 'italic 500 56px "Cormorant Garamond"';
  const lines = wrap(v.sub, 860), y = H - 430 - (lines.length - 1) * 66;
  const sh = g.createLinearGradient(0, y - 80, 0, y + lines.length * 66 + 10); sh.addColorStop(0, 'rgba(0,0,0,0)'); sh.addColorStop(.5, 'rgba(0,0,0,.42)'); sh.addColorStop(1, 'rgba(0,0,0,0)');
  g.fillStyle = sh; g.fillRect(0, y - 80, W, lines.length * 66 + 90);
  g.shadowColor = 'rgba(0,0,0,.9)'; g.shadowBlur = 10; g.shadowOffsetY = 2; g.fillStyle = '#f6f0e2';
  lines.forEach((L, i) => g.fillText(L, W / 2, y + i * 66));
  g.restore();
}

// —— End card: QUEST FAILED ——
function endCard(t) {
  const a = ss(seg(t, T.card, T.card + .5)), out = 1 - ss(seg(t, DUR - 1.0, DUR - .1));
  if (a <= 0) return null;
  g.save(); g.textAlign = 'center'; g.textBaseline = 'middle';
  g.globalAlpha = a * out * .55; g.fillStyle = '#05060c'; g.fillRect(0, 0, W, H);
  const cy = 760, pop = 1 + (1 - ss(seg(t, T.card, T.card + .35))) * .25;
  g.globalAlpha = a * out; g.font = '700 150px Cinzel';
  g.save(); g.translate(W / 2, cy); g.scale(pop, pop);
  const gr = g.createLinearGradient(0, -160, 0, 160); gr.addColorStop(0, '#ffd9cf'); gr.addColorStop(.5, '#e0705a'); gr.addColorStop(1, '#8a2a22');
  g.fillStyle = gr; glowText(() => { spaced('QUEST', 0, -88, 14); spaced('FAILED', 0, 82, 14); }, 'rgba(255,90,60,.55)', 44);
  g.restore();
  ornament(W / 2, cy + 210, 300 * (.3 + .7 * a), a * out);
  const b = ss(seg(t, T.card + .9, T.card + 1.5));
  g.globalAlpha = b * out; g.font = 'italic 500 64px "Cormorant Garamond"'; g.fillStyle = '#f3ead6'; g.fillText('Donuts collected: 0', W / 2, cy + 300);
  g.restore();
  g.font = '700 150px Cinzel'; const qw = spacedW('FAILED', 14); g.font = 'italic 500 64px "Cormorant Garamond"'; const dw = g.measureText('Donuts collected: 0').width;
  const r = [{ id: 'qf', text: 'QUEST FAILED', x0: W / 2 - qw / 2, y0: cy - 175, x1: W / 2 + qw / 2, y1: cy + 165 }];
  if (b > 0) r.push({ id: 'dc', text: 'Donuts collected: 0', x0: W / 2 - dw / 2, y0: cy + 265, x1: W / 2 + dw / 2, y1: cy + 335 });
  return r;
}

// quick dips to black on the chapter jumps
const DIPS = [[15.0, .18, .3], [22.5, .2, .55]];
function dips(t) {
  let a = 0;
  for (const [c, o, i] of DIPS) { if (t < c && t > c - o) a = Math.max(a, ss((t - (c - o)) / o)); if (t >= c && t < c + i) a = Math.max(a, 1 - ss((t - c) / i)); }
  a = Math.max(a, 1 - ss(seg(t, 0, .35)), ss(seg(t, DUR - .9, DUR)));
  if (a > 0) { g.fillStyle = `rgba(0,0,0,${a})`; g.fillRect(0, 0, W, H); }
}

let LAST = [];
export function drawOverlay(t) {
  g.clearRect(0, 0, W, H); LAST = [];
  for (const c of CHAPTERS) { const r = chapter(t, c); if (r) LAST.push(...r); }
  for (const v of VO) { if (v.dlg) { const r = dialog(t, v); if (r) LAST.push(...r); } else if (!v.end) subtitle(t, v); }
  const e = endCard(t); if (e) LAST.push(...e);
  dips(t);
}
export const texts = () => LAST;
