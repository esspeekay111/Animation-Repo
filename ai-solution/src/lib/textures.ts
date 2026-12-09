// Canvas-drawn textures: building facades (night / day), sky gradients, glow sprites,
// light-beam gradients, hologram grids and the holographic icons the scenes use.
// Everything is generated in code; no external images.
import {useEffect, useLayoutEffect, useMemo} from 'react';
import * as THREE from 'three';

export type Ctx = CanvasRenderingContext2D;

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

export const rand = (i: number) => {
  const x = Math.sin(i * 127.1 + 311.7) * 43758.5453;
  return x - Math.floor(x);
};

/** A canvas texture redrawn whenever `key` changes. */
export const useCanvasTexture = (w: number, h: number, draw: (g: Ctx, W: number, H: number) => void, key: unknown) => {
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
    g.clearRect(0, 0, w, h);
    draw(g, w, h);
    g.restore();
    tex.needsUpdate = true;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);
  useEffect(() => () => tex.dispose(), [tex]);
  return tex;
};

/** Build a value on first use (static textures must wait until the fonts are loaded). */
export const lazy = <T,>(fn: () => T) => {
  let v: T | undefined;
  return () => (v === undefined ? (v = fn()) : v);
};

export const staticTexture = (w: number, h: number, draw: (g: Ctx, W: number, H: number) => void, repeat?: [number, number], srgb = true) => {
  const c = makeCanvas(w, h);
  draw(c.getContext('2d')!, w, h);
  const t = new THREE.CanvasTexture(c);
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  if (repeat) {
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.repeat.set(repeat[0], repeat[1]);
  }
  return t;
};

// ------------------------------------------------------------------ facades
/** Facade tile = 4 windows wide x 4 floors. `lit` = share of lit windows. */
const facade = (night: boolean, seed: number, emissive: boolean) =>
  staticTexture(512, 512, (g, W, H) => {
    const cols = 8;
    const rows = 7;
    const cw = W / cols;
    const ch = H / rows;
    g.fillStyle = emissive ? '#000' : night ? '#10151f' : '#e4ebf2';
    g.fillRect(0, 0, W, H);
    for (let r = 0; r < rows; r++)
      for (let c = 0; c < cols; c++) {
        const i = seed * 100 + r * cols + c;
        const lit = rand(i) < (night ? 0.18 : 0.0);
        const x = c * cw + cw * 0.14;
        const y = r * ch + ch * 0.2;
        const w = cw * 0.72;
        const h = ch * 0.58;
        if (emissive) {
          if (lit) {
            const warm = rand(i + 7) < 0.3;
            const a = 0.25 + rand(i + 5) * 0.55;
            g.fillStyle = warm ? `rgba(255,${200 + rand(i + 3) * 30},160,${a})` : `rgba(${170 + rand(i + 2) * 50},${210 + rand(i + 4) * 30},255,${a})`;
            g.fillRect(x, y, w, h);
          }
        } else if (!night) {
          const gr = g.createLinearGradient(x, y, x + w, y + h);
          gr.addColorStop(0, '#86b0d8');
          gr.addColorStop(0.5, '#cde2f5');
          gr.addColorStop(1, '#6f9cce');
          g.fillStyle = gr;
          g.fillRect(x, y, w, h);
        } else {
          g.fillStyle = '#1b2433';
          g.fillRect(x, y, w, h);
        }
      }
    if (!emissive) {
      // structural columns and floor slabs
      g.fillStyle = night ? 'rgba(0,0,0,0.25)' : 'rgba(255,255,255,0.55)';
      for (let c = 0; c <= cols; c += 2) g.fillRect(c * cw - 3, 0, 6, H);
      for (let r = 0; r <= rows; r++) g.fillRect(0, r * ch - 2, W, 4);
    }
  }, [1, 1]);

export const FACADE = {
  nightMap: lazy(() => facade(true, 1, false)),
  nightEmissive: [lazy(() => facade(true, 1, true)), lazy(() => facade(true, 2, true)), lazy(() => facade(true, 3, true))],
  dayMap: lazy(() => facade(false, 4, false)),
};

// ------------------------------------------------------------------ sky
export type SkyKind = 'night' | 'threat' | 'day' | 'sunrise';
// canvas top = zenith, middle (0.5) = horizon
const SKY: Record<SkyKind, [number, string][]> = {
  night: [[0, '#010309'], [0.28, '#050d1f'], [0.44, '#0c1f40'], [0.5, '#1a3a6a'], [0.53, '#0c1830'], [1, '#04060b']],
  threat: [[0, '#040208'], [0.28, '#0d0714'], [0.44, '#26101f'], [0.5, '#4a1a26'], [0.53, '#1c0b12'], [1, '#060307']],
  day: [[0, '#1f5fc4'], [0.25, '#4d8fe0'], [0.42, '#93c4f0'], [0.5, '#e6f1fa'], [0.53, '#d0dce6'], [1, '#aebccb']],
  sunrise: [[0, '#141d45'], [0.22, '#3b3a78'], [0.36, '#8a5a8e'], [0.44, '#e47c78'], [0.48, '#ffb26a'], [0.5, '#ffe0a0'], [0.53, '#7a5a6a'], [1, '#1d1826']],
};
const skyTex = (k: SkyKind) =>
  staticTexture(16, 512, (g, W, H) => {
    const gr = g.createLinearGradient(0, 0, 0, H);
    for (const [s, c] of SKY[k]) gr.addColorStop(s, c);
    g.fillStyle = gr;
    g.fillRect(0, 0, W, H);
  });
export const SKY_TEX: Record<SkyKind, () => THREE.Texture> = {
  night: lazy(() => skyTex('night')),
  threat: lazy(() => skyTex('threat')),
  day: lazy(() => skyTex('day')),
  sunrise: lazy(() => skyTex('sunrise')),
};

// ------------------------------------------------------------------ glow sprite / beams / grid
export const GLOW_SPRITE = lazy(() =>
  staticTexture(64, 64, (g, W, H) => {
    const gr = g.createRadialGradient(W / 2, H / 2, 0, W / 2, H / 2, W / 2);
    gr.addColorStop(0, 'rgba(255,255,255,1)');
    gr.addColorStop(0.25, 'rgba(255,255,255,0.6)');
    gr.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = gr;
    g.fillRect(0, 0, W, H);
  }),
);

/** Vertical fade for volumetric light shafts (bright at the source, fading out). */
export const BEAM = lazy(() =>
  staticTexture(64, 256, (g, W, H) => {
    const gr = g.createLinearGradient(0, 0, 0, H);
    gr.addColorStop(0, 'rgba(255,255,255,0.95)');
    gr.addColorStop(0.35, 'rgba(255,255,255,0.35)');
    gr.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = gr;
    g.fillRect(0, 0, W, H);
    // soften the cone edges
    const side = g.createLinearGradient(0, 0, W, 0);
    side.addColorStop(0, 'rgba(0,0,0,1)');
    side.addColorStop(0.3, 'rgba(0,0,0,0)');
    side.addColorStop(0.7, 'rgba(0,0,0,0)');
    side.addColorStop(1, 'rgba(0,0,0,1)');
    g.globalCompositeOperation = 'destination-out';
    g.fillStyle = side;
    g.fillRect(0, 0, W, H);
  }, undefined, false),
);

export const GRID = lazy(() =>
  staticTexture(256, 256, (g, W, H) => {
    g.strokeStyle = 'rgba(255,255,255,0.55)';
    g.lineWidth = 2;
    for (let i = 0; i <= 8; i++) {
      g.beginPath();
      g.moveTo((i * W) / 8, 0);
      g.lineTo((i * W) / 8, H);
      g.stroke();
      g.beginPath();
      g.moveTo(0, (i * H) / 8);
      g.lineTo(W, (i * H) / 8);
      g.stroke();
    }
  }, [8, 8], false),
);

/** Soft radial ground glow (pools of light under lamps / holograms). */
export const POOL = lazy(() =>
  staticTexture(128, 128, (g, W, H) => {
    const gr = g.createRadialGradient(W / 2, H / 2, 0, W / 2, H / 2, W / 2);
    gr.addColorStop(0, 'rgba(255,255,255,0.9)');
    gr.addColorStop(0.4, 'rgba(255,255,255,0.3)');
    gr.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = gr;
    g.fillRect(0, 0, W, H);
  }, undefined, false),
);
