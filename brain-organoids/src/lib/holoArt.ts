// Drawings for the holographic screens. Icons and diagrams only (no words), so the story
// reads without text: AI symbols, chaos, work tasks, corrupted code, body scan, risk icons.
import {Ctx, rand} from './textures';

const C = (r: number, g: number, b: number, a: number) => `rgba(${r},${g},${b},${a})`;
export const BLUE = [92, 200, 255] as const;
export const RED = [255, 70, 70] as const;
export const GREEN = [70, 230, 140] as const;
export const AMBER = [255, 176, 60] as const;
type RGB = readonly [number, number, number];
const col = (c: RGB, a: number) => C(c[0], c[1], c[2], a);

export const frame = (g: Ctx, W: number, H: number, c: RGB, t = 0, fill = 0.06) => {
  g.fillStyle = col(c, fill);
  g.fillRect(0, 0, W, H);
  for (let y = (t * 30) % 5; y < H; y += 5) {
    g.fillStyle = col(c, 0.03);
    g.fillRect(0, y, W, 1.5);
  }
  g.strokeStyle = col(c, 0.8);
  g.lineWidth = Math.max(2, W * 0.005);
  g.strokeRect(3, 3, W - 6, H - 6);
  const L = Math.min(W, H) * 0.1;
  g.lineWidth = Math.max(4, W * 0.012);
  for (const [x, y, dx, dy] of [[5, 5, 1, 1], [W - 5, 5, -1, 1], [5, H - 5, 1, -1], [W - 5, H - 5, -1, -1]] as const) {
    g.beginPath();
    g.moveTo(x + dx * L, y);
    g.lineTo(x, y);
    g.lineTo(x, y + dy * L);
    g.stroke();
  }
};

/** Neural network: layered nodes with animated signal pulses. */
export const neuralNet = (g: Ctx, x: number, y: number, w: number, h: number, c: RGB, t: number) => {
  const layers = [3, 5, 5, 2];
  const pts = layers.map((n, li) => Array.from({length: n}).map((_, i) => [x + (w * li) / (layers.length - 1), y + (h * (i + 1)) / (n + 1)] as [number, number]));
  g.lineWidth = Math.max(1.5, w * 0.006);
  for (let li = 0; li < pts.length - 1; li++)
    for (const a of pts[li])
      for (const b of pts[li + 1]) {
        g.strokeStyle = col(c, 0.25);
        g.beginPath();
        g.moveTo(a[0], a[1]);
        g.lineTo(b[0], b[1]);
        g.stroke();
        const p = (t * 0.8 + rand(a[1] * 3 + b[1] + li) ) % 1;
        g.fillStyle = col(c, 0.9);
        g.beginPath();
        g.arc(a[0] + (b[0] - a[0]) * p, a[1] + (b[1] - a[1]) * p, w * 0.008, 0, Math.PI * 2);
        g.fill();
      }
  for (const layer of pts)
    for (const [px, py] of layer) {
      g.fillStyle = col(c, 0.95);
      g.beginPath();
      g.arc(px, py, w * 0.025, 0, Math.PI * 2);
      g.fill();
    }
};

/** Microchip icon with traces. */
export const chip = (g: Ctx, cx: number, cy: number, s: number, c: RGB) => {
  g.strokeStyle = col(c, 0.95);
  g.lineWidth = s * 0.05;
  g.strokeRect(cx - s * 0.3, cy - s * 0.3, s * 0.6, s * 0.6);
  g.strokeRect(cx - s * 0.15, cy - s * 0.15, s * 0.3, s * 0.3);
  for (let i = -2; i <= 2; i++) {
    const o = i * s * 0.1;
    for (const [x0, y0, x1, y1] of [
      [cx + o, cy - s * 0.3, cx + o, cy - s * 0.45],
      [cx + o, cy + s * 0.3, cx + o, cy + s * 0.45],
      [cx - s * 0.3, cy + o, cx - s * 0.45, cy + o],
      [cx + s * 0.3, cy + o, cx + s * 0.45, cy + o],
    ]) {
      g.beginPath();
      g.moveTo(x0, y0);
      g.lineTo(x1, y1);
      g.stroke();
    }
  }
};

/** Concentric "eye" of the AI: rings and a pupil. */
export const aiEye = (g: Ctx, cx: number, cy: number, r: number, c: RGB, t: number) => {
  for (let i = 0; i < 3; i++) {
    g.strokeStyle = col(c, 0.85 - i * 0.2);
    g.lineWidth = r * 0.06;
    g.beginPath();
    g.arc(cx, cy, r * (1 - i * 0.25), t * (1 + i) , t * (1 + i) + Math.PI * 1.5);
    g.stroke();
  }
  g.fillStyle = col(c, 1);
  g.beginPath();
  g.arc(cx, cy, r * 0.18, 0, Math.PI * 2);
  g.fill();
};

/** City billboard: AI symbols (neural net / chip / eye) cycling. */
export const aiBillboard = (g: Ctx, W: number, H: number, t: number, variant: number, c: RGB = BLUE) => {
  frame(g, W, H, c, t);
  const v = variant % 3;
  if (v === 0) neuralNet(g, W * 0.12, H * 0.1, W * 0.76, H * 0.8, c, t);
  else if (v === 1) chip(g, W / 2, H / 2, Math.min(W, H) * 0.8, c);
  else aiEye(g, W / 2, H / 2, Math.min(W, H) * 0.36, c, t);
};

/** Destruction & chaos: collapsing skyline silhouettes, warning signs, glitch bars. */
export const chaos = (g: Ctx, W: number, H: number, t: number, amount = 1) => {
  g.fillStyle = C(40, 0, 6, 0.55 * amount);
  g.fillRect(0, 0, W, H);
  // burning horizon
  const gr = g.createLinearGradient(0, H * 0.45, 0, H);
  gr.addColorStop(0, C(255, 60, 30, 0));
  gr.addColorStop(1, C(255, 80, 40, 0.65 * amount));
  g.fillStyle = gr;
  g.fillRect(0, H * 0.45, W, H * 0.55);
  // broken skyline, leaning towers
  for (let i = 0; i < 14; i++) {
    const bw = W * (0.04 + rand(i) * 0.05);
    const bx = (i / 14) * W + rand(i + 3) * 20;
    const bh = H * (0.2 + rand(i + 5) * 0.45);
    const lean = (rand(i + 9) - 0.5) * 0.35 * (0.5 + 0.5 * Math.sin(t * 0.7 + i));
    g.save();
    g.translate(bx, H);
    g.rotate(lean);
    g.fillStyle = C(10, 0, 2, 0.9 * amount);
    g.fillRect(-bw / 2, -bh, bw, bh);
    g.restore();
  }
  // warning triangles
  for (let i = 0; i < 3; i++) {
    const cx = W * (0.22 + i * 0.28);
    const cy = H * (0.25 + 0.08 * Math.sin(t * 2 + i));
    const s = W * 0.09 * (1 + 0.1 * Math.sin(t * 6 + i));
    g.strokeStyle = C(255, 70, 60, (0.6 + 0.4 * Math.sin(t * 8 + i)) * amount);
    g.lineWidth = s * 0.12;
    g.beginPath();
    g.moveTo(cx, cy - s * 0.55);
    g.lineTo(cx + s * 0.6, cy + s * 0.45);
    g.lineTo(cx - s * 0.6, cy + s * 0.45);
    g.closePath();
    g.stroke();
    g.fillStyle = C(255, 70, 60, 0.9 * amount);
    g.fillRect(cx - s * 0.05, cy - s * 0.25, s * 0.1, s * 0.4);
    g.fillRect(cx - s * 0.05, cy + s * 0.22, s * 0.1, s * 0.1);
  }
  // glitch bars
  for (let i = 0; i < 9; i++) {
    const y = (rand(i + Math.floor(t * 12)) * H) | 0;
    g.fillStyle = C(255, 40 + rand(i) * 80, 60, 0.35 * amount);
    g.fillRect(0, y, W, 2 + rand(i + 1) * H * 0.02);
  }
  g.strokeStyle = C(255, 60, 60, 0.9 * amount);
  g.lineWidth = W * 0.008;
  g.strokeRect(4, 4, W - 8, H - 8);
};

/** Work tasks: rows of cards with progress bars; `done` marks how many the AI finished. */
export const taskBoard = (g: Ctx, W: number, H: number, t: number, done: number, c: RGB = BLUE) => {
  frame(g, W, H, c, t);
  const rows = 5;
  for (let i = 0; i < rows; i++) {
    const y = H * (0.1 + i * 0.17);
    const finished = i < done;
    g.fillStyle = col(finished ? GREEN : c, 0.18);
    g.fillRect(W * 0.08, y, W * 0.84, H * 0.12);
    g.fillStyle = col(finished ? GREEN : c, 0.9);
    g.fillRect(W * 0.12, y + H * 0.035, W * 0.5 * (finished ? 1 : Math.min(1, Math.max(0, done - i + 1))), H * 0.05);
    if (finished) {
      g.strokeStyle = col(GREEN, 1);
      g.lineWidth = W * 0.015;
      g.beginPath();
      g.moveTo(W * 0.74, y + H * 0.06);
      g.lineTo(W * 0.78, y + H * 0.09);
      g.lineTo(W * 0.86, y + H * 0.025);
      g.stroke();
    }
  }
};

/** Corrupted code spreading: red blocks and broken bars growing from the left. */
export const malware = (g: Ctx, W: number, H: number, t: number, spread: number) => {
  g.fillStyle = C(20, 4, 8, 0.6);
  g.fillRect(0, 0, W, H);
  const rows = 16;
  for (let r = 0; r < rows; r++) {
    let x = W * 0.05;
    const y = H * (0.05 + (r / rows) * 0.9);
    while (x < W * 0.95) {
      const w = W * (0.03 + rand(r * 31 + x) * 0.09);
      const infected = x / W < spread * (0.8 + 0.4 * rand(r + 7));
      const flick = infected ? 0.5 + 0.5 * Math.sin(t * 20 + r * 3 + x) : 1;
      g.fillStyle = infected ? C(255, 50 + rand(r + x) * 60, 50, 0.9 * flick) : C(110, 170, 255, 0.45);
      g.fillRect(x, y, w, H * 0.025);
      x += w + W * 0.015;
    }
  }
  if (spread > 0.3) {
    g.strokeStyle = C(255, 60, 60, 0.95);
    g.lineWidth = W * 0.01;
    g.strokeRect(5, 5, W - 10, H - 10);
  }
};

/** Body scan: figure outline, lungs and organs; `focus` 0..1 reveals a small highlighted spot. */
export const bodyScan = (g: Ctx, W: number, H: number, t: number, focus: number) => {
  const cx = W / 2;
  g.strokeStyle = col(BLUE, 0.85);
  g.fillStyle = col(BLUE, 0.08);
  g.lineWidth = W * 0.012;
  // head
  g.beginPath();
  g.ellipse(cx, H * 0.1, W * 0.1, H * 0.065, 0, 0, Math.PI * 2);
  g.fill();
  g.stroke();
  // torso
  g.beginPath();
  g.moveTo(cx - W * 0.2, H * 0.2);
  g.quadraticCurveTo(cx - W * 0.24, H * 0.42, cx - W * 0.16, H * 0.58);
  g.lineTo(cx + W * 0.16, H * 0.58);
  g.quadraticCurveTo(cx + W * 0.24, H * 0.42, cx + W * 0.2, H * 0.2);
  g.closePath();
  g.fill();
  g.stroke();
  // limbs
  for (const s of [-1, 1]) {
    g.beginPath();
    g.moveTo(cx + s * W * 0.2, H * 0.22);
    g.lineTo(cx + s * W * 0.3, H * 0.5);
    g.stroke();
    g.beginPath();
    g.moveTo(cx + s * W * 0.09, H * 0.58);
    g.lineTo(cx + s * W * 0.11, H * 0.95);
    g.stroke();
  }
  // lungs
  for (const s of [-1, 1]) {
    g.fillStyle = col(BLUE, 0.22);
    g.beginPath();
    g.ellipse(cx + s * W * 0.075, H * 0.33, W * 0.065, H * 0.085, s * 0.15, 0, Math.PI * 2);
    g.fill();
    g.stroke();
  }
  // heart
  g.fillStyle = col(BLUE, 0.35);
  g.beginPath();
  g.ellipse(cx + W * 0.02, H * 0.37, W * 0.035, H * 0.03, 0.4, 0, Math.PI * 2);
  g.fill();
  // scanning line
  const sy = H * (0.05 + 0.9 * ((t * 0.6) % 1));
  g.fillStyle = col(BLUE, 0.5);
  g.fillRect(cx - W * 0.35, sy, W * 0.7, H * 0.006);
  // the abnormal spot, found by the AI
  if (focus > 0.01) {
    const px = cx - W * 0.09;
    const py = H * 0.3;
    const pulse = 0.5 + 0.5 * Math.sin(t * 8);
    g.fillStyle = C(255, 150, 60, 0.9 * focus);
    g.beginPath();
    g.arc(px, py, W * 0.018, 0, Math.PI * 2);
    g.fill();
    g.strokeStyle = C(255, 170, 70, (0.6 + 0.4 * pulse) * focus);
    g.lineWidth = W * 0.008;
    const rr = W * (0.05 + 0.03 * (1 - focus));
    g.beginPath();
    g.arc(px, py, rr, 0, Math.PI * 2);
    g.stroke();
    // target brackets
    g.lineWidth = W * 0.01;
    for (const [dx, dy] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) {
      g.beginPath();
      g.moveTo(px + dx * rr * 1.5, py + dy * rr * 0.9);
      g.lineTo(px + dx * rr * 1.5, py + dy * rr * 1.5);
      g.lineTo(px + dx * rr * 0.9, py + dy * rr * 1.5);
      g.stroke();
    }
  }
};

// ------------------------------------------------------------------ risk icons (secured: 0 red .. 1 safe)
const riskCol = (secured: number): RGB => (secured > 0.5 ? (secured > 0.95 ? GREEN : BLUE) : RED);

export const riskIcon = (g: Ctx, W: number, H: number, t: number, kind: 'privacy' | 'cyber' | 'bias' | 'misuse', secured: number) => {
  const c = riskCol(secured);
  const glitch = (1 - secured) * (Math.sin(t * 18) > 0.6 ? 1 : 0);
  g.save();
  g.translate(glitch * W * 0.02, 0);
  g.fillStyle = col(c, 0.1);
  g.beginPath();
  g.arc(W / 2, H / 2, W * 0.46, 0, Math.PI * 2);
  g.fill();
  g.strokeStyle = col(c, 0.95);
  g.lineWidth = W * 0.035;
  g.beginPath();
  g.arc(W / 2, H / 2, W * 0.46, 0, Math.PI * 2);
  g.stroke();
  g.lineWidth = W * 0.05;
  g.lineCap = 'round';
  g.lineJoin = 'round';
  const cx = W / 2;
  const cy = H / 2;
  const s = W * 0.5;
  switch (kind) {
    case 'privacy': {
      // eye with a padlock: data privacy
      g.beginPath();
      g.ellipse(cx, cy - s * 0.1, s * 0.5, s * 0.25, 0, 0, Math.PI * 2);
      g.stroke();
      g.beginPath();
      g.arc(cx, cy - s * 0.1, s * 0.12, 0, Math.PI * 2);
      g.fillStyle = col(c, 0.95);
      g.fill();
      g.strokeRect(cx - s * 0.18, cy + s * 0.28, s * 0.36, s * 0.26);
      g.beginPath();
      // open shackle when unsecured
      const open = (1 - secured) * s * 0.12;
      g.arc(cx, cy + s * 0.28 - open, s * 0.12, Math.PI, 0);
      g.stroke();
      break;
    }
    case 'cyber': {
      // shield, cracked when unsecured
      g.beginPath();
      g.moveTo(cx, cy - s * 0.55);
      g.lineTo(cx + s * 0.42, cy - s * 0.38);
      g.quadraticCurveTo(cx + s * 0.4, cy + s * 0.35, cx, cy + s * 0.6);
      g.quadraticCurveTo(cx - s * 0.4, cy + s * 0.35, cx - s * 0.42, cy - s * 0.38);
      g.closePath();
      g.stroke();
      if (secured < 0.5) {
        g.beginPath();
        g.moveTo(cx + s * 0.05, cy - s * 0.5);
        g.lineTo(cx - s * 0.1, cy - s * 0.1);
        g.lineTo(cx + s * 0.1, cy + s * 0.05);
        g.lineTo(cx - s * 0.05, cy + s * 0.5);
        g.stroke();
      } else {
        g.beginPath();
        g.moveTo(cx - s * 0.18, cy + s * 0.02);
        g.lineTo(cx - s * 0.03, cy + s * 0.17);
        g.lineTo(cx + s * 0.22, cy - s * 0.15);
        g.stroke();
      }
      break;
    }
    case 'bias': {
      // balance scales: tilted when unsecured, level when secured
      const tilt = (1 - secured) * 0.35;
      g.beginPath();
      g.moveTo(cx, cy - s * 0.5);
      g.lineTo(cx, cy + s * 0.45);
      g.moveTo(cx - s * 0.25, cy + s * 0.45);
      g.lineTo(cx + s * 0.25, cy + s * 0.45);
      g.stroke();
      g.save();
      g.translate(cx, cy - s * 0.35);
      g.rotate(tilt);
      g.beginPath();
      g.moveTo(-s * 0.5, 0);
      g.lineTo(s * 0.5, 0);
      g.stroke();
      for (const d of [-1, 1]) {
        g.beginPath();
        g.moveTo(d * s * 0.5, 0);
        g.lineTo(d * s * 0.5 - s * 0.15, s * 0.3);
        g.lineTo(d * s * 0.5 + s * 0.15, s * 0.3);
        g.closePath();
        g.stroke();
      }
      g.restore();
      break;
    }
    case 'misuse': {
      // hazard triangle; becomes a check when secured
      if (secured < 0.5) {
        g.beginPath();
        g.moveTo(cx, cy - s * 0.5);
        g.lineTo(cx + s * 0.55, cy + s * 0.45);
        g.lineTo(cx - s * 0.55, cy + s * 0.45);
        g.closePath();
        g.stroke();
        g.beginPath();
        g.moveTo(cx, cy - s * 0.18);
        g.lineTo(cx, cy + s * 0.15);
        g.stroke();
        g.beginPath();
        g.arc(cx, cy + s * 0.3, s * 0.03, 0, Math.PI * 2);
        g.stroke();
      } else {
        g.beginPath();
        g.moveTo(cx - s * 0.3, cy);
        g.lineTo(cx - s * 0.08, cy + s * 0.22);
        g.lineTo(cx + s * 0.32, cy - s * 0.22);
        g.stroke();
      }
      break;
    }
  }
  g.restore();
};

/** Data readout for the lab: bars and a waveform, with a check when verified. */
export const dataPanel = (g: Ctx, W: number, H: number, t: number, verified: number, c: RGB = BLUE) => {
  frame(g, W, H, c, t);
  for (let i = 0; i < 8; i++) {
    const v = 0.3 + 0.6 * (0.5 + 0.5 * Math.sin(t * 2 + i * 1.3));
    g.fillStyle = col(c, 0.85);
    g.fillRect(W * (0.08 + i * 0.07), H * (0.9 - v * 0.45), W * 0.045, H * v * 0.45);
  }
  g.strokeStyle = col(c, 0.95);
  g.lineWidth = W * 0.008;
  g.beginPath();
  for (let x = 0; x <= 1; x += 0.01) {
    const y = H * (0.28 + 0.1 * Math.sin(x * 18 + t * 4) * Math.exp(-((x - 0.5) ** 2) * 6));
    if (x === 0) g.moveTo(W * (0.08 + x * 0.84), y);
    else g.lineTo(W * (0.08 + x * 0.84), y);
  }
  g.stroke();
  if (verified > 0.01) {
    g.strokeStyle = col(GREEN, verified);
    g.lineWidth = W * 0.03;
    g.beginPath();
    g.arc(W * 0.8, H * 0.65, W * 0.1, 0, Math.PI * 2);
    g.stroke();
    g.beginPath();
    g.moveTo(W * 0.75, H * 0.65);
    g.lineTo(W * 0.79, H * 0.7);
    g.lineTo(W * 0.86, H * 0.59);
    g.stroke();
  }
};
