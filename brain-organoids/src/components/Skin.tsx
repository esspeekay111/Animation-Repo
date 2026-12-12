// Scene 2 material: human skin in extreme close-up, a tiny punch sample of skin (its
// cut side shows the layers), and a 3D cross-section of the tissue built from cells.
import React, {useMemo} from 'react';
import * as THREE from 'three';
import {BOX, CYL, mat, SPHERE} from '../lib/geo';
import {rng} from '../lib/noise';
import {V3} from '../lib/rig';
import {Ctx, lazy, rand, staticTexture} from '../lib/textures';
import {Cell, CellInst, CellSwarm, SKIN_CELL} from './Bio';

// ------------------------------------------------------------------ skin surface textures
const furrows = (g: Ctx, W: number, H: number, col: string, width: number, alpha: number) => {
  g.strokeStyle = col;
  g.lineCap = 'round';
  const dirs = [0.5, 2.05, 1.25];
  let i = 0;
  for (const a of dirs) {
    const n = a === 1.25 ? 120 : 360;
    for (let k = 0; k < n; k++) {
      i++;
      const cx = rand(i * 3.1) * W;
      const cy = rand(i * 5.7) * H;
      const L = W * (0.05 + rand(i * 1.3) * 0.12);
      const ang = a + (rand(i * 8.8) - 0.5) * 0.35;
      g.globalAlpha = alpha * (0.35 + 0.65 * rand(i * 2.2)) * (a === 1.25 ? 0.6 : 1);
      g.lineWidth = width * (0.5 + rand(i * 4.4));
      g.beginPath();
      for (let s2 = 0; s2 <= 10; s2++) {
        const u = s2 / 10 - 0.5;
        const wob = Math.sin(u * 7 + i) * W * 0.003;
        const x = cx + Math.cos(ang) * u * L - Math.sin(ang) * wob;
        const y = cy + Math.sin(ang) * u * L + Math.cos(ang) * wob;
        if (s2 === 0) g.moveTo(x, y);
        else g.lineTo(x, y);
      }
      g.stroke();
    }
  }
  g.globalAlpha = 1;
};

export const SKIN_MAP = lazy(() =>
  staticTexture(
    1024,
    1024,
    (g, W, H) => {
      g.fillStyle = '#eab49e';
      g.fillRect(0, 0, W, H);
      for (let i = 0; i < 900; i++) {
        const r = W * (0.01 + rand(i) * 0.05);
        const gr = g.createRadialGradient(rand(i * 2) * W, rand(i * 3) * H, 0, rand(i * 2) * W, rand(i * 3) * H, r);
        const warm = rand(i * 5) < 0.5;
        gr.addColorStop(0, warm ? 'rgba(240,160,140,0.16)' : 'rgba(214,150,128,0.14)');
        gr.addColorStop(1, 'rgba(0,0,0,0)');
        g.fillStyle = gr;
        g.fillRect(0, 0, W, H);
      }
      furrows(g, W, H, '#b0705e', 2.2, 0.45);
      for (let i = 0; i < 260; i++) {
        g.fillStyle = 'rgba(140,80,66,0.45)';
        g.beginPath();
        g.arc(rand(i * 9.1) * W, rand(i * 4.3) * H, 1.5 + rand(i) * 2.5, 0, Math.PI * 2);
        g.fill();
      }
    },
    [3, 3],
  ),
);

export const SKIN_BUMP = lazy(() =>
  staticTexture(
    1024,
    1024,
    (g, W, H) => {
      g.fillStyle = '#c8c8c8';
      g.fillRect(0, 0, W, H);
      for (let i = 0; i < 1400; i++) {
        g.fillStyle = `rgba(255,255,255,${0.05 + rand(i) * 0.06})`;
        g.beginPath();
        g.arc(rand(i * 7.3) * W, rand(i * 3.9) * H, W * (0.006 + rand(i * 2) * 0.02), 0, Math.PI * 2);
        g.fill();
      }
      furrows(g, W, H, '#303030', 4, 0.85);
      for (let i = 0; i < 260; i++) {
        g.fillStyle = 'rgba(0,0,0,0.8)';
        g.beginPath();
        g.arc(rand(i * 9.1) * W, rand(i * 4.3) * H, 2 + rand(i) * 2.5, 0, Math.PI * 2);
        g.fill();
      }
    },
    [3, 3],
    false,
  ),
);

/** Extreme close-up of human skin (a large plane; light it from a low angle). */
export const SkinSurface: React.FC<{position?: V3; rotation?: V3; size?: number}> = ({position, rotation, size = 8}) => {
  const m = useMemo(
    () => new THREE.MeshPhysicalMaterial({map: SKIN_MAP(), bumpMap: SKIN_BUMP(), bumpScale: 1.4, roughness: 0.5, metalness: 0, color: '#ffffff', sheen: 0.6, sheenColor: new THREE.Color('#ffd2c4'), sheenRoughness: 0.5}),
    [],
  );
  return (
    <mesh position={position} rotation={rotation} material={m} receiveShadow>
      <planeGeometry args={[size, size, 1, 1]} />
    </mesh>
  );
};

// ------------------------------------------------------------------ punch sample (layers on its side)
const LAYERS = lazy(() =>
  staticTexture(1024, 512, (g, W, H) => {
    const y0 = H * 0.04;
    const y1 = H * 0.3;
    const y2 = H * 0.84;
    // stratum corneum
    g.fillStyle = '#f0c9b8';
    g.fillRect(0, 0, W, y0);
    for (let k = 0; k < 4; k++) {
      g.strokeStyle = 'rgba(160,100,90,0.6)';
      g.beginPath();
      for (let x = 0; x <= W; x += 8) g.lineTo(x, (k + 1) * (y0 / 5) + Math.sin(x * 0.05 + k) * 1.5);
      g.stroke();
    }
    // epidermis: packed cells, purple nuclei, a columnar basal row
    g.fillStyle = '#e7a6b4';
    g.fillRect(0, y0, W, y1 - y0);
    for (let row = 0; row < 7; row++) {
      const cy = y0 + (row + 0.5) * ((y1 - y0) / 7);
      for (let i = 0; i < 70; i++) {
        const cx = (i + (row % 2) * 0.5) * (W / 70);
        g.strokeStyle = 'rgba(170,90,120,0.55)';
        g.lineWidth = 1.2;
        g.beginPath();
        g.ellipse(cx, cy, W / 140, (y1 - y0) / 14, 0, 0, Math.PI * 2);
        g.stroke();
        g.fillStyle = 'rgba(96,52,140,0.85)';
        g.beginPath();
        g.ellipse(cx, cy, row === 6 ? 2.2 : 3.2, row === 6 ? 4.4 : 2.6, 0, 0, Math.PI * 2);
        g.fill();
      }
    }
    // dermis: wavy collagen with scattered fibroblast nuclei and capillaries
    g.fillStyle = '#f2c4cc';
    g.fillRect(0, y1, W, y2 - y1);
    for (let k = 0; k < 120; k++) {
      g.strokeStyle = `rgba(214,140,160,${0.35 + rand(k) * 0.3})`;
      g.lineWidth = 2 + rand(k * 3) * 3;
      const yy = y1 + rand(k * 7) * (y2 - y1);
      g.beginPath();
      for (let x = 0; x <= W; x += 10) g.lineTo(x, yy + Math.sin(x * 0.02 + k) * 6);
      g.stroke();
    }
    for (let k = 0; k < 90; k++) {
      g.fillStyle = 'rgba(110,56,150,0.9)';
      g.beginPath();
      g.ellipse(rand(k * 5.5) * W, y1 + 8 + rand(k * 2.5) * (y2 - y1 - 16), 7, 2, rand(k) * 0.4 - 0.2, 0, Math.PI * 2);
      g.fill();
    }
    for (let k = 0; k < 14; k++) {
      g.strokeStyle = 'rgba(200,60,80,0.75)';
      g.lineWidth = 3;
      g.beginPath();
      g.arc(rand(k * 8.1) * W, y1 + 20 + rand(k * 1.7) * (y2 - y1 - 40), 6, 0, Math.PI * 2);
      g.stroke();
    }
    // fat layer
    g.fillStyle = '#f7e3c8';
    g.fillRect(0, y2, W, H - y2);
    for (let i = 0; i < 40; i++) {
      g.strokeStyle = 'rgba(214,180,140,0.9)';
      g.lineWidth = 2;
      g.beginPath();
      g.arc(i * (W / 40) + 12, y2 + (H - y2) / 2 + Math.sin(i) * 8, (H - y2) * 0.42, 0, Math.PI * 2);
      g.stroke();
    }
  }),
);

/** A tiny cylindrical skin sample held in fine tweezers above the dish. Radius ~0.5. */
export const SkinSample: React.FC<{position?: V3; rotation?: V3; grip?: number}> = ({position, rotation, grip = 1}) => {
  const side = useMemo(() => new THREE.MeshStandardMaterial({map: LAYERS(), roughness: 0.5}), []);
  const top = useMemo(() => new THREE.MeshStandardMaterial({map: SKIN_MAP(), bumpMap: SKIN_BUMP(), bumpScale: 1.2, roughness: 0.55}), []);
  const geo = useMemo(() => new THREE.CylinderGeometry(0.5, 0.5, 0.9, 64, 1, true), []);
  const tw = mat('#c7d0da', {metal: 0.95, rough: 0.2});
  return (
    <group position={position} rotation={rotation}>
      <mesh geometry={geo} material={side} castShadow />
      <mesh geometry={CYL} material={top} scale={[0.5, 0.002, 0.5]} position={[0, 0.45, 0]} />
      <mesh geometry={CYL} material={mat('#f5dcc0', {rough: 0.7})} scale={[0.5, 0.002, 0.5]} position={[0, -0.45, 0]} />
      {[1, -1].map((sd) => (
        <group key={sd} position={[sd * (0.52 + 0.05 * (1 - grip)), 0.25, 0]} rotation={[0, 0, sd * 0.2]}>
          <mesh geometry={BOX} material={tw} scale={[0.05, 3.2, 0.12]} position={[0, 1.6, 0]} castShadow />
          <mesh geometry={BOX} material={tw} scale={[0.07, 0.3, 0.14]} position={[-sd * 0.01, 0.12, 0]} castShadow />
        </group>
      ))}
    </group>
  );
};

// ------------------------------------------------------------------ tissue cross-section (3D cells)
type Tissue = {corneum: CellInst[]; epi: CellInst[]; fibro: CellInst[]; fibres: {p: V3; rot: V3; len: number}[]};
const tissue = lazy((): Tissue => {
  const r = rng(21);
  const corneum: CellInst[] = [];
  const epi: CellInst[] = [];
  const fibro: CellInst[] = [];
  const fibres: Tissue['fibres'] = [];
  const X = 4.2;
  const Z = 1.6;
  for (let x = -X / 2; x < X / 2; x += 0.2)
    for (let z = -Z / 2; z < Z / 2; z += 0.2) {
      corneum.push({p: [x + r() * 0.05, 1.68 + r() * 0.03, z + r() * 0.05], s: 0.13, sx: 1.1, sy: 0.18, sz: 1.0, rot: [0, r() * 3, 0], c: [1.05, 1.0, 0.95]});
      for (let L = 0; L < 5; L++) {
        const flat = L / 4; // 0 basal (columnar) .. 1 top (flattened)
        epi.push({
          p: [x + (L % 2) * 0.1 + (r() - 0.5) * 0.04, 0.88 + L * 0.17, z + (L % 2) * 0.1 + (r() - 0.5) * 0.04],
          s: 0.1,
          sx: 1 + 0.25 * flat,
          sy: 1.35 - 0.7 * flat,
          sz: 1 + 0.25 * flat,
          rot: [0, r() * 3, 0],
          c: [1, 0.9 + 0.1 * flat, 1],
        });
      }
    }
  for (let k = 0; k < 220; k++)
    fibres.push({p: [(r() - 0.5) * X, -1.4 + r() * 2.1, (r() - 0.5) * Z], rot: [0.2 * (r() - 0.5), r() * 3.1, Math.PI / 2 + 0.4 * (r() - 0.5)], len: 0.6 + r() * 1.2});
  for (let k = 0; k < 34; k++)
    fibro.push({p: [(r() - 0.5) * X, -1.3 + r() * 1.9, (r() - 0.5) * Z], s: 0.085, sx: 2.6, sy: 0.55, sz: 0.7, rot: [0, r() * 3.1, 0.25 * (r() - 0.5)]});
  return {corneum, epi, fibro, fibres};
});

export const HERO_FIBRO: V3 = [0.35, -0.35, 0.45];

/** 3D cross-section of skin: corneum, epidermis (cells in layers), dermis (fibres + fibroblasts). */
export const Tissue: React.FC<{frame: number; highlight?: number; isolate?: number}> = ({frame, highlight = 0, isolate = 0}) => {
  const T = tissue();
  const fib = mat('#f3b7c4', {rough: 0.6, transparent: true, opacity: 0.55});
  const fade = 1 - isolate;
  return (
    <group>
      <CellSwarm frame={frame} cells={T.corneum} look={{...SKIN_CELL, membrane: '#f2cdb9', membraneB: '#e8b7a5', nucleus: '#e8b7a5'}} nuclei={false} fade={fade} />
      <CellSwarm frame={frame} cells={T.epi} look={{...SKIN_CELL, membrane: '#e7a0b2', membraneB: '#d68aa8', rim: '#ffd0dc', nucleus: '#6a3c9e'}} fade={fade} />
      <CellSwarm frame={frame} cells={T.fibro} look={SKIN_CELL} fade={fade} />
      {fade > 0.02
        ? T.fibres.map((f, i) => (
            <mesh key={i} geometry={SPHERE} material={fib} position={f.p} rotation={f.rot} scale={[0.025, f.len / 2, 0.025]} />
          ))
        : null}
      <Cell frame={frame} look={SKIN_CELL} r={0.09} stretch={1} position={HERO_FIBRO} rotation={[0, 0.4, 0.1]} glow={highlight} seed={4} />
    </group>
  );
};
