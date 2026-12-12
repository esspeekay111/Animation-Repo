// Canvas drawings for the lab screens and windows. No words: the screens show tissue,
// networks and activity traces, and the windows show the city from night to sunrise.
import {Ctx, rand} from './textures';

type RGB = readonly [number, number, number];
const C = (c: RGB, a: number) => `rgba(${c[0]},${c[1]},${c[2]},${a})`;
export const CYAN: RGB = [92, 214, 255];
export const VIOLET: RGB = [178, 132, 255];
export const PINKC: RGB = [255, 130, 200];
export const GOLD: RGB = [255, 200, 120];

export const holoFrame = (g: Ctx, W: number, H: number, c: RGB, t = 0, fill = 0.05) => {
  g.fillStyle = C(c, fill);
  g.fillRect(0, 0, W, H);
  for (let y = (t * 30) % 6; y < H; y += 6) {
    g.fillStyle = C(c, 0.025);
    g.fillRect(0, y, W, 2);
  }
  g.strokeStyle = C(c, 0.7);
  g.lineWidth = Math.max(2, W * 0.003);
  g.strokeRect(3, 3, W - 6, H - 6);
  const L = Math.min(W, H) * 0.07;
  g.lineWidth = Math.max(3, W * 0.007);
  for (const [x, y, dx, dy] of [[5, 5, 1, 1], [W - 5, 5, -1, 1], [5, H - 5, 1, -1], [W - 5, H - 5, -1, -1]] as const) {
    g.beginPath();
    g.moveTo(x + dx * L, y);
    g.lineTo(x, y);
    g.lineTo(x, y + dy * L);
    g.stroke();
  }
};

// ------------------------------------------------------------------ networks
type Node = {x: number; y: number; grp: number};
const nodes = (seed: number, n: number, clustered: boolean): Node[] =>
  Array.from({length: n}, (_, i) => {
    if (!clustered) return {x: 0.08 + 0.84 * rand(seed + i * 3.1), y: 0.08 + 0.84 * rand(seed + i * 7.7), grp: 0};
    const grp = i % 4;
    const cx = [0.28, 0.72, 0.3, 0.7][grp];
    const cy = [0.28, 0.3, 0.72, 0.7][grp];
    return {x: cx + (rand(seed + i * 3.1) - 0.5) * 0.36, y: cy + (rand(seed + i * 7.7) - 0.5) * 0.36, grp};
  });

/**
 * A circuit seen as nodes and links with activity.
 * typical: evenly spread, long-range links, a smooth wave of activity sweeping across.
 * altered: the same cells wired differently (dense local clusters, few long links),
 * activity in uneven local bursts. Same calm palette: different, not "bad".
 */
export const circuit = (g: Ctx, x: number, y: number, w: number, h: number, t: number, altered: boolean, c: RGB, grow = 1) => {
  const N = nodes(altered ? 51 : 17, 34, altered);
  const P = N.map((n) => [x + n.x * w, y + n.y * h] as const);
  const link = (i: number, j: number) => {
    const d = Math.hypot(N[i].x - N[j].x, N[i].y - N[j].y);
    if (altered) return N[i].grp === N[j].grp ? d < 0.2 : d < 0.42 && rand(i * 31 + j) < 0.05;
    return d < 0.3 && rand(i * 13 + j * 7) < 0.75;
  };
  g.lineWidth = Math.max(1.5, w * 0.005);
  for (let i = 0; i < N.length; i++)
    for (let j = i + 1; j < N.length; j++) {
      if (!link(i, j)) continue;
      if (rand(i + j * 0.37) > grow) continue;
      g.strokeStyle = C(c, 0.32);
      g.beginPath();
      g.moveTo(P[i][0], P[i][1]);
      g.lineTo(P[j][0], P[j][1]);
      g.stroke();
    }
  N.forEach((n, i) => {
    let a: number;
    if (!altered) {
      const wave = (t * 0.5 - n.x * 0.9) % 1;
      a = Math.exp(-Math.pow(((wave + 1) % 1) - 0.5, 2) * 40);
    } else {
      const ph = (t * (0.6 + n.grp * 0.33) + n.grp * 0.27) % 1;
      a = Math.exp(-ph * 9) * (0.5 + 0.5 * rand(i));
    }
    const r = w * (0.012 + 0.012 * a);
    const gr = g.createRadialGradient(P[i][0], P[i][1], 0, P[i][0], P[i][1], r * 4);
    gr.addColorStop(0, C(c, 0.5 + 0.5 * a));
    gr.addColorStop(1, C(c, 0));
    g.fillStyle = gr;
    g.beginPath();
    g.arc(P[i][0], P[i][1], r * 4, 0, Math.PI * 2);
    g.fill();
    g.fillStyle = C([255, 255, 255], 0.55 + 0.45 * a);
    g.beginPath();
    g.arc(P[i][0], P[i][1], r * 0.8, 0, Math.PI * 2);
    g.fill();
  });
};

/** Activity trace over time: smooth rhythm (typical) or irregular bursts (altered). */
export const trace = (g: Ctx, x: number, y: number, w: number, h: number, t: number, altered: boolean, c: RGB) => {
  g.strokeStyle = C(c, 0.18);
  g.lineWidth = 1.5;
  g.beginPath();
  g.moveTo(x, y + h / 2);
  g.lineTo(x + w, y + h / 2);
  g.stroke();
  g.strokeStyle = C(c, 0.9);
  g.lineWidth = Math.max(2, w * 0.006);
  g.beginPath();
  for (let i = 0; i <= 160; i++) {
    const u = i / 160;
    const s = u * 6 + t * 1.2;
    let v: number;
    if (!altered) v = 0.55 * Math.sin(s * Math.PI * 2) * (0.8 + 0.2 * Math.sin(s * 1.3));
    else {
      const k = Math.floor(s * 1.7);
      const ph = s * 1.7 - k;
      v = 0.15 * Math.sin(s * 19) + (rand(k * 3.3) > 0.45 ? 0.85 * Math.exp(-ph * 7) * Math.sin(ph * 40) : 0);
    }
    const px = x + u * w;
    const py = y + h / 2 - v * h * 0.45;
    if (i === 0) g.moveTo(px, py);
    else g.lineTo(px, py);
  }
  g.stroke();
};

/** The analysis wall (portrait): typical circuit on top, altered circuit below, each with its activity trace. */
export const compareWall = (g: Ctx, W: number, H: number, t: number, reveal = 1) => {
  holoFrame(g, W, H, CYAN, t, 0.04);
  const pad = W * 0.06;
  const cw = W - pad * 2;
  const half = H / 2;
  const ch = half * 0.66;
  g.strokeStyle = C(CYAN, 0.35);
  g.lineWidth = 2;
  g.beginPath();
  g.moveTo(W * 0.05, half);
  g.lineTo(W * 0.95, half);
  g.stroke();
  circuit(g, pad, half * 0.06, cw, ch, t, false, CYAN, reveal);
  trace(g, pad, half * 0.76, cw, half * 0.18, t, false, CYAN);
  circuit(g, pad, half + half * 0.06, cw, ch, t + 0.3, true, VIOLET, reveal);
  trace(g, pad, half + half * 0.76, cw, half * 0.18, t, true, VIOLET);
};

/** Microscope monitor: live view of the tissue (two organoids joined by a bright bridge). */
export const scopeView = (g: Ctx, W: number, H: number, t: number, joined = 1) => {
  g.fillStyle = '#050a18';
  g.fillRect(0, 0, W, H);
  const blob = (cx: number, cy: number, r: number, c: RGB) => {
    const gr = g.createRadialGradient(cx, cy, r * 0.1, cx, cy, r);
    gr.addColorStop(0, C(c, 0.55));
    gr.addColorStop(0.8, C(c, 0.35));
    gr.addColorStop(1, C(c, 0));
    g.fillStyle = gr;
    g.beginPath();
    g.arc(cx, cy, r, 0, Math.PI * 2);
    g.fill();
    for (let i = 0; i < 26; i++) {
      const a = rand(i * 3 + cx) * Math.PI * 2;
      const d = rand(i * 7 + cy) * r * 0.8;
      const fl = Math.exp(-(((t * 0.7 + rand(i + cx)) % 1) * 8));
      g.fillStyle = C([200, 245, 255], 0.3 + 0.7 * fl);
      g.beginPath();
      g.arc(cx + Math.cos(a) * d, cy + Math.sin(a) * d, W * 0.006, 0, Math.PI * 2);
      g.fill();
    }
  };
  blob(W * 0.33, H * 0.5, W * 0.22, PINKC);
  blob(W * 0.67, H * 0.5, W * 0.2, VIOLET);
  if (joined > 0) {
    g.strokeStyle = C(CYAN, 0.8 * joined);
    g.lineWidth = W * 0.006;
    for (let k = 0; k < 5; k++) {
      g.beginPath();
      g.moveTo(W * 0.45, H * (0.44 + k * 0.03));
      g.bezierCurveTo(W * 0.5, H * (0.4 + k * 0.05), W * 0.52, H * (0.6 - k * 0.04), W * 0.56, H * (0.46 + k * 0.025));
      g.stroke();
    }
  }
  holoFrame(g, W, H, CYAN, t, 0);
};

/** Generic lab data panel: bars, a ring gauge and a small graph. */
export const labPanel = (g: Ctx, W: number, H: number, t: number, c: RGB = CYAN, seed = 1) => {
  holoFrame(g, W, H, c, t, 0.05);
  for (let i = 0; i < 6; i++) {
    const v = 0.3 + 0.6 * (0.5 + 0.5 * Math.sin(t * (0.6 + i * 0.2) + seed + i));
    g.fillStyle = C(c, 0.55);
    g.fillRect(W * 0.08 + i * W * 0.07, H * 0.9 - v * H * 0.4, W * 0.04, v * H * 0.4);
  }
  g.strokeStyle = C(c, 0.85);
  g.lineWidth = W * 0.012;
  g.beginPath();
  g.arc(W * 0.75, H * 0.35, W * 0.12, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * (0.55 + 0.3 * Math.sin(t * 0.4 + seed)));
  g.stroke();
  g.lineWidth = Math.max(1.5, W * 0.005);
  g.beginPath();
  for (let i = 0; i <= 60; i++) {
    const u = i / 60;
    const px = W * 0.55 + u * W * 0.38;
    const py = H * 0.8 - (0.5 + 0.4 * Math.sin(u * 9 + t * 1.5 + seed)) * H * 0.18;
    if (i === 0) g.moveTo(px, py);
    else g.lineTo(px, py);
  }
  g.stroke();
};

// ------------------------------------------------------------------ windows
const mix = (a: RGB, b: RGB, k: number) => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k] as const;
/** City view through the lab windows, from deep night (0) to sunrise (1). */
export const cityView = (g: Ctx, W: number, H: number, dawn: number) => {
  const top = mix([4, 8, 22], [38, 44, 104], dawn);
  const mid = mix([10, 24, 52], [226, 128, 132], dawn);
  const hor = mix([22, 46, 86], [255, 214, 150], dawn);
  const gr = g.createLinearGradient(0, 0, 0, H);
  gr.addColorStop(0, C(top, 1));
  gr.addColorStop(0.5, C(mid, 1));
  gr.addColorStop(0.78, C(hor, 1));
  gr.addColorStop(1, C(mix(hor, [40, 30, 50], 0.5), 1));
  g.fillStyle = gr;
  g.fillRect(0, 0, W, H);
  if (dawn > 0.02) {
    const sg = g.createRadialGradient(W * 0.55, H * 0.8, 0, W * 0.55, H * 0.8, W * 0.5);
    sg.addColorStop(0, `rgba(255,236,190,${0.95 * dawn})`);
    sg.addColorStop(0.15, `rgba(255,196,130,${0.6 * dawn})`);
    sg.addColorStop(1, 'rgba(255,160,120,0)');
    g.fillStyle = sg;
    g.fillRect(0, 0, W, H);
  }
  // skyline
  for (let layer = 0; layer < 2; layer++) {
    let x = 0;
    let i = layer * 100;
    while (x < W) {
      const bw = W * (0.03 + rand(i) * 0.05);
      const bh = H * (layer ? 0.12 + rand(i + 1) * 0.2 : 0.06 + rand(i + 1) * 0.12);
      const base = H * (layer ? 1.0 : 0.94);
      g.fillStyle = layer ? C(mix([6, 10, 22], [52, 40, 70], dawn), 1) : C(mix([12, 20, 40], [120, 90, 120], dawn), 0.9);
      g.fillRect(x, base - bh, bw, bh);
      for (let k = 0; k < 6; k++) {
        if (rand(i * 9 + k) < 0.4 * (1 - dawn * 0.7)) {
          g.fillStyle = 'rgba(255,220,160,0.7)';
          g.fillRect(x + bw * 0.2 + (k % 2) * bw * 0.4, base - bh + bh * 0.15 + Math.floor(k / 2) * bh * 0.2, bw * 0.15, bh * 0.06);
        }
      }
      x += bw + W * 0.004;
      i++;
    }
  }
};
