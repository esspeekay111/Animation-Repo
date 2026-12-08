// Canvas-drawn textures: the office's wood floor and city skyline, the big
// presentation screen, laptop screens and printed props. Screens are redrawn every
// frame from the timeline, so what they show is always in sync with the dialogue.
// All content is fictional (no real company, client or patient data).
import {useLayoutEffect, useMemo} from 'react';
import * as THREE from 'three';

type Ctx = CanvasRenderingContext2D;

export const FONT = (w: number, px: number) => `${w} ${px}px Inter, 'Helvetica Neue', Arial, sans-serif`;

const makeCanvas = (w: number, h: number) => {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  return c;
};

export const rr = (g: Ctx, x: number, y: number, w: number, h: number, r: number) => {
  g.beginPath();
  g.moveTo(x + r, y);
  g.arcTo(x + w, y, x + w, y + h, r);
  g.arcTo(x + w, y + h, x, y + h, r);
  g.arcTo(x, y + h, x, y, r);
  g.arcTo(x, y, x + w, y, r);
  g.closePath();
};

const text = (g: Ctx, s: string, x: number, y: number, px: number, color: string, w = 800, align: CanvasTextAlign = 'left') => {
  g.font = FONT(w, px);
  g.fillStyle = color;
  g.textAlign = align;
  g.textBaseline = 'middle';
  g.fillText(s, x, y);
};

// deterministic pseudo random
const rand = (i: number) => {
  const x = Math.sin(i * 127.1 + 311.7) * 43758.5453;
  return x - Math.floor(x);
};

/** A canvas texture redrawn whenever `key` changes. */
export const useCanvasTexture = (w: number, h: number, draw: (g: Ctx) => void, key: unknown) => {
  const {canvas, tex} = useMemo(() => {
    const canvas = makeCanvas(w, h);
    const tex = new THREE.CanvasTexture(canvas);
    tex.colorSpace = THREE.SRGBColorSpace;
    tex.anisotropy = 4;
    return {canvas, tex};
  }, [w, h]);
  useLayoutEffect(() => {
    const g = canvas.getContext('2d')!;
    g.save();
    draw(g);
    g.restore();
    tex.needsUpdate = true;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);
  return tex;
};

/** Build a value on first use (static textures must wait until the fonts are loaded). */
export const lazy = <T,>(fn: () => T) => {
  let v: T | undefined;
  return () => (v === undefined ? (v = fn()) : v);
};

/** Static texture built once. */
export const staticTexture = (w: number, h: number, draw: (g: Ctx) => void, repeat?: [number, number]) => {
  const c = makeCanvas(w, h);
  draw(c.getContext('2d')!);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  if (repeat) {
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.repeat.set(repeat[0], repeat[1]);
  }
  return t;
};

// ------------------------------------------------------------------ static textures
export const woodFloor = () =>
  staticTexture(
    1024,
    1024,
    (g) => {
      const plankH = 1024 / 8;
      for (let r = 0; r < 8; r++) {
        let x = -rand(r) * 400;
        let i = 0;
        while (x < 1024) {
          const w = 380 + rand(r * 13 + i) * 260;
          const base = 150 + rand(r * 7 + i * 3) * 35;
          g.fillStyle = `rgb(${base + 40},${base - 2},${base - 48})`;
          g.fillRect(x, r * plankH, w, plankH);
          // grain
          for (let k = 0; k < 14; k++) {
            const yy = r * plankH + rand(r * 31 + i * 7 + k) * plankH;
            g.strokeStyle = `rgba(90,55,30,${0.05 + rand(k + i) * 0.08})`;
            g.lineWidth = 1 + rand(k * 3 + r) * 2;
            g.beginPath();
            g.moveTo(x, yy);
            g.bezierCurveTo(x + w * 0.3, yy + 6, x + w * 0.6, yy - 6, x + w, yy + 2);
            g.stroke();
          }
          g.fillStyle = 'rgba(60,35,20,0.55)';
          g.fillRect(x, r * plankH, 3, plankH);
          x += w;
          i++;
        }
        g.fillStyle = 'rgba(60,35,20,0.6)';
        g.fillRect(0, r * plankH, 1024, 3);
      }
    },
    [3, 3],
  );

export const skyline = () =>
  staticTexture(1536, 768, (g) => {
    const sky = g.createLinearGradient(0, 0, 0, 768);
    sky.addColorStop(0, '#7fb6e8');
    sky.addColorStop(0.65, '#cfe5f5');
    sky.addColorStop(1, '#eef4f7');
    g.fillStyle = sky;
    g.fillRect(0, 0, 1536, 768);
    // soft clouds
    for (let i = 0; i < 9; i++) {
      const cx = rand(i + 4) * 1536;
      const cy = 80 + rand(i + 9) * 200;
      for (let k = 0; k < 6; k++) {
        g.fillStyle = 'rgba(255,255,255,0.35)';
        g.beginPath();
        g.ellipse(cx + (k - 3) * 40, cy + rand(i * 6 + k) * 20, 70, 26, 0, 0, Math.PI * 2);
        g.fill();
      }
    }
    // far buildings
    const layer = (n: number, yBase: number, hMin: number, hMax: number, col: string, win: string, seed: number) => {
      let x = 0;
      let i = 0;
      while (x < 1536) {
        const w = 60 + rand(seed + i) * 120;
        const h = hMin + rand(seed + i * 3) * (hMax - hMin);
        g.fillStyle = col;
        g.fillRect(x, yBase - h, w - 6, h);
        g.fillStyle = win;
        for (let yy = yBase - h + 14; yy < yBase - 10; yy += 18) {
          for (let xx = x + 8; xx < x + w - 16; xx += 14) {
            if (rand(xx * 0.1 + yy * 0.37 + seed) > 0.35) g.fillRect(xx, yy, 7, 9);
          }
        }
        x += w;
        i++;
      }
    };
    layer(1, 768, 220, 420, '#9fb4c8', 'rgba(230,240,250,0.55)', 3);
    layer(2, 768, 160, 330, '#7f97ae', 'rgba(240,248,255,0.6)', 17);
  });

const paperLines = (g: Ctx, x: number, y: number, w: number, h: number, seed: number, color = 'rgba(40,50,70,0.55)') => {
  let yy = y;
  let i = 0;
  while (yy < y + h) {
    const lw = w * (0.55 + rand(seed + i) * 0.45);
    g.fillStyle = color;
    rr(g, x, yy, lw, 9, 4);
    g.fill();
    yy += 22;
    i++;
    if (rand(seed + i * 7) > 0.85) yy += 18;
  }
};

export const reportCover = () =>
  staticTexture(512, 660, (g) => {
    g.fillStyle = '#f6f3ea';
    g.fillRect(0, 0, 512, 660);
    g.fillStyle = '#1f3b73';
    g.fillRect(0, 0, 512, 170);
    text(g, 'ANNUAL', 256, 62, 54, '#ffffff', 900, 'center');
    text(g, 'BUSINESS REPORT', 256, 122, 38, '#ffd23f', 900, 'center');
    text(g, '100 PAGES', 256, 240, 64, '#1f3b73', 900, 'center');
    paperLines(g, 60, 300, 392, 300, 5);
    text(g, 'CONFIDENTIAL', 256, 625, 26, '#b3242b', 800, 'center');
  });

export const paperPage = (seed: number) =>
  staticTexture(256, 330, (g) => {
    g.fillStyle = '#fbfaf6';
    g.fillRect(0, 0, 256, 330);
    g.fillStyle = '#1f3b73';
    g.fillRect(24, 20, 120, 14);
    paperLines(g, 24, 50, 208, 260, seed);
  });

export const terminationLetter = () =>
  staticTexture(512, 660, (g) => {
    g.fillStyle = '#fbfaf6';
    g.fillRect(0, 0, 512, 660);
    text(g, 'NOTICE OF', 256, 80, 44, '#222', 900, 'center');
    text(g, 'TERMINATION', 256, 135, 52, '#b3242b', 900, 'center');
    paperLines(g, 60, 200, 392, 320, 11);
    g.strokeStyle = '#b3242b';
    g.lineWidth = 10;
    g.beginPath();
    g.arc(390, 570, 54, 0, Math.PI * 2);
    g.stroke();
    text(g, 'FIRED', 390, 572, 30, '#b3242b', 900, 'center');
  });

export const nameplate = () =>
  staticTexture(1024, 200, (g) => {
    const gr = g.createLinearGradient(0, 0, 0, 200);
    gr.addColorStop(0, '#f6d77a');
    gr.addColorStop(1, '#b8892c');
    g.fillStyle = gr;
    g.fillRect(0, 0, 1024, 200);
    g.fillStyle = '#1b1b1b';
    rr(g, 18, 18, 988, 164, 18);
    g.fill();
    text(g, 'HANK', 512, 72, 64, '#f6d77a', 900, 'center');
    text(g, 'HEAD OF AI OPERATIONS', 512, 140, 44, '#ffffff', 800, 'center');
  });

export const exitSign = () =>
  staticTexture(256, 96, (g) => {
    g.fillStyle = '#0f7a3b';
    g.fillRect(0, 0, 256, 96);
    text(g, 'EXIT', 150, 50, 58, '#ffffff', 900, 'center');
    g.fillStyle = '#ffffff';
    g.beginPath();
    g.moveTo(30, 48);
    g.lineTo(62, 24);
    g.lineTo(62, 72);
    g.fill();
    g.fillRect(58, 40, 30, 16);
  });

export const mugLogo = () =>
  staticTexture(512, 200, (g) => {
    g.fillStyle = '#ffffff';
    g.fillRect(0, 0, 512, 200);
    text(g, "WORLD'S", 256, 62, 48, '#1f3b73', 900, 'center');
    text(g, 'BEST BOSS', 256, 132, 62, '#b3242b', 900, 'center');
  });

export const companyLogo = () =>
  staticTexture(512, 128, (g) => {
    g.clearRect(0, 0, 512, 128);
    g.fillStyle = '#2f6fe0';
    g.beginPath();
    g.arc(64, 64, 44, 0, Math.PI * 2);
    g.fill();
    g.fillStyle = '#ffffff';
    g.beginPath();
    g.arc(64, 64, 20, 0, Math.PI * 2);
    g.fill();
    text(g, 'NOVA SYSTEMS', 300, 66, 48, '#2a3448', 900, 'center');
  });

// ------------------------------------------------------------------ big screen
export type ScreenMode =
  | 'title'
  | 'q1'
  | 'q1win'
  | 'q2'
  | 'q2result'
  | 'q2win'
  | 'fired'
  | 'standby'
  | 'incident'
  | 'promoted';

export type ScreenState = {mode: ScreenMode; t: number; p?: number; flash?: number};

const screenBg = (g: Ctx, W: number, H: number, top = '#0d1a33', bottom = '#071022') => {
  const gr = g.createLinearGradient(0, 0, 0, H);
  gr.addColorStop(0, top);
  gr.addColorStop(1, bottom);
  g.fillStyle = gr;
  g.fillRect(0, 0, W, H);
  g.strokeStyle = 'rgba(80,140,255,0.08)';
  g.lineWidth = 1;
  for (let x = 0; x < W; x += 40) {
    g.beginPath();
    g.moveTo(x, 0);
    g.lineTo(x, H);
    g.stroke();
  }
  for (let y = 0; y < H; y += 40) {
    g.beginPath();
    g.moveTo(0, y);
    g.lineTo(W, y);
    g.stroke();
  }
};

const scoreBar = (g: Ctx, W: number, human: number, ai: number) => {
  rr(g, W / 2 - 330, 600, 660, 90, 20);
  g.fillStyle = 'rgba(255,255,255,0.08)';
  g.fill();
  text(g, 'HUMAN', W / 2 - 280, 645, 34, '#7ee08a', 900);
  text(g, `${human}`, W / 2 - 50, 645, 54, '#ffffff', 900, 'center');
  text(g, ':', W / 2, 642, 54, '#ffffff', 900, 'center');
  text(g, `${ai}`, W / 2 + 50, 645, 54, '#ffffff', 900, 'center');
  text(g, 'AI', W / 2 + 230, 645, 34, '#5cc8ff', 900, 'center');
};

const check = (g: Ctx, x: number, y: number, s: number, color: string) => {
  g.strokeStyle = color;
  g.lineWidth = s * 0.18;
  g.lineCap = 'round';
  g.lineJoin = 'round';
  g.beginPath();
  g.moveTo(x - s * 0.45, y);
  g.lineTo(x - s * 0.12, y + s * 0.32);
  g.lineTo(x + s * 0.5, y - s * 0.35);
  g.stroke();
};

export const drawScreen = (g: Ctx, s: ScreenState) => {
  const W = 1280;
  const H = 720;
  switch (s.mode) {
    case 'title': {
      screenBg(g, W, H);
      text(g, 'THE CHALLENGE', W / 2, 150, 46, '#9fb6dd', 800, 'center');
      text(g, 'HUMAN', W / 2 - 260, 330, 120, '#7ee08a', 900, 'center');
      text(g, 'vs', W / 2, 330, 70, '#ffffff', 800, 'center');
      text(g, 'AI', W / 2 + 230, 330, 130, '#5cc8ff', 900, 'center');
      text(g, 'LOSER GETS FIRED', W / 2, 500, 60, '#ff5b5b', 900, 'center');
      scoreBar(g, W, 0, 0);
      break;
    }
    case 'q1':
    case 'q1win': {
      screenBg(g, W, H);
      text(g, 'QUESTION 1', 80, 90, 44, '#ffd23f', 900);
      text(g, 'Summarize this', 80, 190, 70, '#ffffff', 800);
      text(g, '100-page report', 80, 280, 86, '#ffffff', 900);
      // timer
      const left = Math.max(0, 10 - Math.floor(s.t * 10));
      rr(g, 900, 120, 300, 200, 30);
      g.fillStyle = 'rgba(255,255,255,0.08)';
      g.fill();
      text(g, `0:${left.toString().padStart(2, '0')}`, 1050, 225, 110, left <= 3 ? '#ff5b5b' : '#ffffff', 900, 'center');
      text(g, 'TIME LIMIT 10s', 1050, 345, 30, '#9fb6dd', 800, 'center');
      if (s.mode === 'q1win') {
        rr(g, 80, 400, 1120, 150, 30);
        g.fillStyle = '#1b6fd6';
        g.fill();
        text(g, 'AI WINS!', W / 2, 478, 96, '#ffffff', 900, 'center');
        scoreBar(g, W, 0, 1);
      } else {
        paperLines(g, 80, 420, 700, 120, 3, 'rgba(160,190,240,0.35)');
        scoreBar(g, W, 0, 0);
      }
      break;
    }
    case 'q2':
    case 'q2result':
    case 'q2win': {
      screenBg(g, W, H);
      text(g, 'QUESTION 2', 80, 90, 44, '#ffd23f', 900);
      text(g, 'Annual expenses', 80, 180, 72, '#ffffff', 900);
      text(g, 'for 500 employees', 80, 262, 64, '#ffffff', 800);
      text(g, '500 × $9,600 = ?', 80, 380, 64, '#9fd0ff', 800);
      if (s.mode !== 'q2') {
        rr(g, 640, 330, 560, 110, 24);
        g.fillStyle = '#12a150';
        g.fill();
        text(g, '$4,800,000', 920, 388, 76, '#ffffff', 900, 'center');
      }
      if (s.mode === 'q2win') {
        rr(g, 80, 470, 1120, 110, 26);
        g.fillStyle = '#1b6fd6';
        g.fill();
        text(g, 'AI WINS AGAIN!', W / 2, 526, 76, '#ffffff', 900, 'center');
        scoreBar(g, W, 0, 2);
      } else {
        scoreBar(g, W, 0, 1);
      }
      break;
    }
    case 'fired': {
      screenBg(g, W, H, '#2a0b10', '#14050a');
      text(g, 'HANK', W / 2, 250, 120, '#ffffff', 900, 'center');
      text(g, 'FIRED', W / 2, 410, 170, '#ff3d3d', 900, 'center');
      scoreBar(g, W, 0, 2);
      break;
    }
    case 'standby': {
      screenBg(g, W, H, '#05080f', '#020306');
      const a = 0.25 + 0.15 * Math.sin(s.t * 6);
      text(g, 'NOVA SYSTEMS', W / 2, H / 2, 70, `rgba(120,160,230,${a})`, 900, 'center');
      break;
    }
    case 'promoted': {
      screenBg(g, W, H, '#2b1d02', '#120c01');
      for (let i = 0; i < 18; i++) {
        const ang = (i / 18) * Math.PI * 2 + s.t;
        g.strokeStyle = 'rgba(255,210,63,0.12)';
        g.lineWidth = 40;
        g.beginPath();
        g.moveTo(W / 2, H / 2);
        g.lineTo(W / 2 + Math.cos(ang) * 1200, H / 2 + Math.sin(ang) * 1200);
        g.stroke();
      }
      text(g, 'CONGRATULATIONS', W / 2, 170, 56, '#ffffff', 900, 'center');
      text(g, 'HANK', W / 2, 310, 150, '#ffd23f', 900, 'center');
      text(g, 'HEAD OF AI OPERATIONS', W / 2, 470, 66, '#ffffff', 900, 'center');
      break;
    }
    case 'incident': {
      drawIncident(g, W, H, s.p ?? 0, s.t);
      break;
    }
  }
  if (s.flash && s.flash > 0) {
    g.fillStyle = `rgba(255,255,255,${s.flash})`;
    g.fillRect(0, 0, W, H);
  }
};

/** Fictional incident dashboard. p: 0 connecting, 1 failure found, 2 rollback, 3 restored (fractions animate). */
export const drawIncident = (g: Ctx, W: number, H: number, p: number, t: number) => {
  screenBg(g, W, H, '#0b1424', '#060b14');
  g.fillStyle = '#0f1e38';
  g.fillRect(0, 0, W, 86);
  text(g, 'INCIDENT 4127  ·  HOSPITAL ALERT SERVICE', 40, 44, 34, '#e6eefc', 900);
  const status = p < 1 ? 'INVESTIGATING' : p < 2 ? 'ROOT CAUSE FOUND' : p < 3 ? 'ROLLBACK IN PROGRESS' : 'RESOLVED';
  const stCol = p < 2 ? '#ff5b5b' : p < 3 ? '#ffb020' : '#2fd36b';
  rr(g, W - 420, 20, 380, 48, 24);
  g.fillStyle = stCol;
  g.fill();
  text(g, status, W - 230, 45, 26, '#0b1424', 900, 'center');

  // left: delivery chart
  rr(g, 40, 110, 740, 330, 18);
  g.fillStyle = 'rgba(255,255,255,0.05)';
  g.fill();
  text(g, 'Critical alert delivery rate', 64, 145, 28, '#9fb6dd', 800);
  const x0 = 70;
  const x1 = 760;
  const yTop = 190;
  const yBot = 410;
  g.strokeStyle = 'rgba(255,255,255,0.12)';
  g.lineWidth = 2;
  for (let k = 0; k <= 4; k++) {
    const yy = yTop + ((yBot - yTop) * k) / 4;
    g.beginPath();
    g.moveTo(x0, yy);
    g.lineTo(x1, yy);
    g.stroke();
  }
  const deployX = x0 + (x1 - x0) * 0.42;
  const rollX = x0 + (x1 - x0) * 0.72;
  const reveal = Math.min(1, 0.55 + p * 0.25);
  const xEnd = x0 + (x1 - x0) * reveal;
  const val = (x: number) => {
    if (x < deployX) return 0.97 + 0.02 * Math.sin(x * 0.08);
    if (x < rollX || p < 2.4) return 0.04 + 0.02 * Math.sin(x * 0.2);
    return Math.min(0.99, 0.04 + (x - rollX) * 0.02);
  };
  g.lineWidth = 6;
  g.lineJoin = 'round';
  g.beginPath();
  for (let x = x0; x <= xEnd; x += 4) {
    const y = yBot - (yBot - yTop) * val(x);
    if (x === x0) g.moveTo(x, y);
    else g.lineTo(x, y);
  }
  g.strokeStyle = p >= 3 ? '#2fd36b' : '#5cc8ff';
  g.stroke();
  g.setLineDash([10, 8]);
  g.strokeStyle = '#ff5b5b';
  g.lineWidth = 3;
  g.beginPath();
  g.moveTo(deployX, yTop - 10);
  g.lineTo(deployX, yBot);
  g.stroke();
  g.setLineDash([]);
  text(g, 'software update', deployX + 10, yTop - 2, 22, '#ff8a8a', 800);
  if (p >= 2) {
    g.setLineDash([10, 8]);
    g.strokeStyle = '#ffb020';
    g.beginPath();
    g.moveTo(rollX, yTop - 10);
    g.lineTo(rollX, yBot);
    g.stroke();
    g.setLineDash([]);
    text(g, 'rollback', rollX + 10, yTop + 24, 22, '#ffcf70', 800);
  }

  // right: root cause / action / verification cards
  const card = (y: number, title: string, body: string, col: string, on: boolean, done: boolean) => {
    rr(g, 810, y, 430, 100, 16);
    g.fillStyle = on ? 'rgba(255,255,255,0.07)' : 'rgba(255,255,255,0.025)';
    g.fill();
    g.fillStyle = on ? col : 'rgba(255,255,255,0.15)';
    rr(g, 810, y, 12, 100, 6);
    g.fill();
    text(g, title, 840, y + 32, 24, on ? col : 'rgba(255,255,255,0.3)', 900);
    text(g, body, 840, y + 70, 24, on ? '#e6eefc' : 'rgba(255,255,255,0.25)', 800);
    if (done) check(g, 1200, y + 50, 46, '#2fd36b');
  };
  const blink = Math.sin(t * 9) > 0 ? 1 : 0.55;
  card(110, 'ROOT CAUSE', 'Alert-routing config faulty', '#ff5b5b', p >= 1, p >= 3);
  card(225, 'ACTION', 'Rollback configuration', '#ffb020', p >= 2, p >= 3);
  card(340, 'VERIFICATION', p >= 3 ? 'Alerts restored  100%' : 'Pending…', '#2fd36b', p >= 3, p >= 3);

  // bottom banner
  if (p < 1) {
    rr(g, 40, 470, 1200, 130, 20);
    g.fillStyle = 'rgba(92,200,255,0.12)';
    g.fill();
    text(g, 'Connecting Hank’s laptop…', W / 2, 535, 44, `rgba(160,220,255,${blink})`, 900, 'center');
  } else if (p < 2) {
    rr(g, 40, 470, 1200, 130, 20);
    g.fillStyle = `rgba(255,70,70,${0.18 + 0.12 * blink})`;
    g.fill();
    text(g, '⚠  ALERT-ROUTING FAILURE', W / 2, 535, 50, '#ff6b6b', 900, 'center');
  } else if (p < 3) {
    const k = Math.min(1, p - 2);
    rr(g, 40, 470, 1200, 130, 20);
    g.fillStyle = 'rgba(255,176,32,0.14)';
    g.fill();
    text(g, 'ROLLING BACK CONFIGURATION', W / 2, 510, 36, '#ffcf70', 900, 'center');
    rr(g, 140, 548, 1000, 26, 13);
    g.fillStyle = 'rgba(255,255,255,0.12)';
    g.fill();
    rr(g, 140, 548, 1000 * k, 26, 13);
    g.fillStyle = '#ffb020';
    g.fill();
  } else {
    rr(g, 40, 470, 1200, 130, 20);
    g.fillStyle = 'rgba(47,211,107,0.2)';
    g.fill();
    check(g, 300, 520, 50, '#2fd36b');
    text(g, 'CONFIG RESTORED', W / 2 + 40, 515, 40, '#7dffb0', 900, 'center');
    text(g, 'ALERTS VERIFIED', W / 2 + 40, 565, 40, '#7dffb0', 900, 'center');
  }
  text(g, 'Fictional demo data · no patient information', W / 2, 660, 22, 'rgba(255,255,255,0.35)', 800, 'center');
};

// ------------------------------------------------------------------ laptop screens
export type LaptopMode = 'off' | 'doc' | 'code' | 'progress' | 'done' | 'calc' | 'search' | 'denied' | 'cast' | 'dash';
export type LaptopState = {mode: LaptopMode; t: number; p?: number};

export const drawLaptop = (g: Ctx, s: LaptopState) => {
  const W = 512;
  const H = 320;
  switch (s.mode) {
    case 'off':
      g.fillStyle = '#05070b';
      g.fillRect(0, 0, W, H);
      return;
    case 'doc': {
      g.fillStyle = '#e9edf3';
      g.fillRect(0, 0, W, H);
      g.fillStyle = '#ffffff';
      g.fillRect(96, 16, 320, 300);
      g.fillStyle = '#1f3b73';
      g.fillRect(120, 34, 150, 14);
      paperLines(g, 120, 62, 270, 230, Math.floor(s.t * 3));
      text(g, `Page ${1 + Math.floor((s.p ?? 0) * 1)} / 100`, 470, 300, 18, '#5a6b85', 800, 'right');
      return;
    }
    case 'code': {
      g.fillStyle = '#0b1220';
      g.fillRect(0, 0, W, H);
      const off = (s.t * 220) % 22;
      for (let i = 0; i < 16; i++) {
        const y = 14 + i * 22 - off;
        const w1 = 40 + rand(i + Math.floor(s.t * 10)) * 160;
        g.fillStyle = ['#5cc8ff', '#7ee08a', '#ffd23f', '#c792ea'][i % 4];
        rr(g, 20 + (i % 3) * 18, y, w1, 9, 4);
        g.fill();
        g.fillStyle = 'rgba(230,240,255,0.5)';
        rr(g, 30 + w1 + (i % 3) * 18, y, 60 + rand(i * 5) * 160, 9, 4);
        g.fill();
      }
      return;
    }
    case 'progress':
    case 'done': {
      g.fillStyle = '#0b1220';
      g.fillRect(0, 0, W, H);
      const k = s.mode === 'done' ? 1 : Math.min(1, s.p ?? 0);
      text(g, s.mode === 'done' ? 'COMPLETED' : 'SUMMARIZING…', W / 2, 90, 40, s.mode === 'done' ? '#2fd36b' : '#5cc8ff', 900, 'center');
      rr(g, 56, 150, 400, 26, 13);
      g.fillStyle = 'rgba(255,255,255,0.12)';
      g.fill();
      rr(g, 56, 150, 400 * k, 26, 13);
      g.fillStyle = s.mode === 'done' ? '#2fd36b' : '#5cc8ff';
      g.fill();
      text(g, `${Math.round(k * 100)}%`, W / 2, 215, 30, '#ffffff', 900, 'center');
      if (s.mode === 'done') check(g, W / 2, 270, 60, '#2fd36b');
      return;
    }
    case 'calc': {
      g.fillStyle = '#0b1220';
      g.fillRect(0, 0, W, H);
      text(g, '500 × 9,600', W / 2, 90, 40, '#9fd0ff', 800, 'center');
      rr(g, 40, 140, 432, 110, 20);
      g.fillStyle = '#12a150';
      g.fill();
      text(g, '$4,800,000', W / 2, 197, 62, '#ffffff', 900, 'center');
      return;
    }
    case 'search': {
      g.fillStyle = '#0b1220';
      g.fillRect(0, 0, W, H);
      text(g, 'SEARCHING RECORDS…', W / 2, 70, 34, '#5cc8ff', 900, 'center');
      const a = -s.t * 8;
      g.lineWidth = 14;
      g.lineCap = 'round';
      g.strokeStyle = 'rgba(92,200,255,0.2)';
      g.beginPath();
      g.arc(W / 2, 190, 60, 0, Math.PI * 2);
      g.stroke();
      g.strokeStyle = '#5cc8ff';
      g.beginPath();
      g.arc(W / 2, 190, 60, a, a + 4.2);
      g.stroke();
      return;
    }
    case 'denied': {
      g.fillStyle = '#1a0a0e';
      g.fillRect(0, 0, W, H);
      // lock icon
      g.strokeStyle = '#ff5b5b';
      g.lineWidth = 16;
      g.beginPath();
      g.arc(W / 2, 92, 34, Math.PI, 0);
      g.stroke();
      rr(g, W / 2 - 56, 90, 112, 82, 14);
      g.fillStyle = '#ff5b5b';
      g.fill();
      text(g, 'ACCESS DENIED', W / 2, 220, 44, '#ff6b6b', 900, 'center');
      text(g, 'Internal incident records', W / 2, 270, 26, '#ffb3b3', 800, 'center');
      return;
    }
    case 'cast': {
      g.fillStyle = '#0b1220';
      g.fillRect(0, 0, W, H);
      g.strokeStyle = '#5cc8ff';
      g.lineWidth = 10;
      rr(g, 150, 70, 212, 140, 14);
      g.stroke();
      for (let i = 0; i < 3; i++) {
        g.beginPath();
        g.arc(160, 210, 30 + i * 26, -Math.PI / 2, 0);
        g.stroke();
      }
      text(g, 'SHARING SCREEN', W / 2, 270, 32, '#9fd0ff', 900, 'center');
      return;
    }
    case 'dash': {
      g.save();
      g.scale(W / 1280, H / 720);
      drawIncident(g, 1280, 720, s.p ?? 0, s.t);
      g.restore();
      return;
    }
  }
};

export const drawCalcDisplay = (g: Ctx, mode: 'off' | 'loading' | 'digits', t: number) => {
  g.fillStyle = mode === 'off' ? '#2c3328' : '#a9c48f';
  g.fillRect(0, 0, 256, 96);
  if (mode === 'loading') {
    const dots = '.'.repeat(1 + (Math.floor(t * 4) % 3));
    text(g, `LOADING${dots}`, 18, 50, 34, '#1d2a16', 900);
  } else if (mode === 'digits') {
    text(g, '0.', 236, 50, 52, '#1d2a16', 900, 'right');
  }
};
