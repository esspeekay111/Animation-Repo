// Holographic and atmospheric effects: glowing particles, volumetric light shafts,
// hologram panels (canvas-drawn, additive), rotating holo rings, ground light pools
// and the sky dome.
import React, {useLayoutEffect, useMemo, useRef} from 'react';
import * as THREE from 'three';
import {hdr, PLANE, torus} from '../lib/geo';
import {V3} from '../lib/rig';
import {BEAM, Ctx, GLOW_SPRITE, POOL, SKY_TEX, SkyKind, useCanvasTexture} from '../lib/textures';
import {hash} from '../lib/anim';

// ------------------------------------------------------------------ particles
export const Particles: React.FC<{
  frame: number;
  count?: number;
  box: [V3, V3]; // min, max corners
  color?: string;
  intensity?: number;
  size?: number;
  rise?: number; // m/s upward drift
  seed?: number;
  opacity?: number;
}> = ({frame, count = 220, box, color = '#5cc8ff', intensity = 2.5, size = 0.05, rise = 0.12, seed = 1, opacity = 1}) => {
  const ref = useRef<THREE.Points>(null);
  const geo = useMemo(() => {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(count * 3), 3));
    return g;
  }, [count]);
  const material = useMemo(
    () =>
      new THREE.PointsMaterial({
        map: GLOW_SPRITE(),
        size,
        sizeAttenuation: true,
        transparent: true,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
        color: new THREE.Color(color).multiplyScalar(intensity),
        opacity,
      }),
    [color, intensity, size, opacity],
  );
  useLayoutEffect(() => {
    const a = geo.getAttribute('position') as THREE.BufferAttribute;
    const t = frame / 30;
    const [mn, mx] = box;
    const sy = mx[1] - mn[1];
    for (let i = 0; i < count; i++) {
      const h = (k: number) => hash(i * 7.31 + k + seed * 101);
      const x = mn[0] + h(1) * (mx[0] - mn[0]) + 0.15 * Math.sin(t * (0.3 + h(4)) + h(5) * 6);
      const y = mn[1] + ((h(2) * sy + t * rise * (0.5 + h(6))) % sy);
      const z = mn[2] + h(3) * (mx[2] - mn[2]) + 0.15 * Math.cos(t * (0.25 + h(7)) + h(8) * 6);
      a.setXYZ(i, x, y, z);
    }
    a.needsUpdate = true;
  }, [frame, geo, count, box, rise, seed]);
  return <points ref={ref} geometry={geo} material={material} frustumCulled={false} />;
};

// ------------------------------------------------------------------ light shaft
/** Volumetric-looking cone of light from `from` (apex) pointing down along -y, optionally tilted. */
export const LightShaft: React.FC<{from: V3; length: number; radius: number; color?: string; opacity?: number; tilt?: V3}> = ({
  from,
  length,
  radius,
  color = '#9fd8ff',
  opacity = 0.25,
  tilt = [0, 0, 0],
}) => {
  const geo = useMemo(() => new THREE.ConeGeometry(radius, length, 40, 1, true), [radius, length]);
  const material = useMemo(
    () =>
      new THREE.MeshBasicMaterial({
        map: BEAM(),
        color: new THREE.Color(color),
        transparent: true,
        opacity,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
        side: THREE.DoubleSide,
        fog: false,
      }),
    [color, opacity],
  );
  return (
    <group position={from} rotation={tilt}>
      <mesh geometry={geo} material={material} position={[0, -length / 2, 0]} />
    </group>
  );
};

// ------------------------------------------------------------------ hologram panel
export const HoloPanel: React.FC<{
  w: number;
  h: number;
  res?: number; // canvas pixels per metre
  draw: (g: Ctx, W: number, H: number) => void;
  drawKey: unknown;
  intensity?: number;
  opacity?: number;
  position?: V3;
  rotation?: V3;
  tint?: string;
}> = ({w, h, res = 400, draw, drawKey, intensity = 1.6, opacity = 1, position, rotation, tint = '#ffffff'}) => {
  const W = Math.min(2048, Math.round(w * res));
  const H = Math.min(2048, Math.round(h * res));
  const tex = useCanvasTexture(W, H, draw, drawKey);
  const material = useMemo(
    () =>
      new THREE.MeshBasicMaterial({
        map: tex,
        transparent: true,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
        side: THREE.DoubleSide,
        color: new THREE.Color(tint).multiplyScalar(intensity),
        opacity,
      }),
    [tex, intensity, opacity, tint],
  );
  return <mesh geometry={PLANE} material={material} scale={[w, h, 1]} position={position} rotation={rotation} />;
};

/** Standard holo frame: thin glowing border, corner brackets and faint scanlines. */
export const holoFrame = (g: Ctx, W: number, H: number, color = 'rgba(92,200,255,', t = 0) => {
  g.fillStyle = `${color}0.07)`;
  g.fillRect(0, 0, W, H);
  for (let y = (t * 40) % 6; y < H; y += 6) {
    g.fillStyle = `${color}0.035)`;
    g.fillRect(0, y, W, 2);
  }
  g.strokeStyle = `${color}0.75)`;
  g.lineWidth = Math.max(2, W * 0.004);
  g.strokeRect(4, 4, W - 8, H - 8);
  const L = Math.min(W, H) * 0.08;
  g.lineWidth = Math.max(4, W * 0.009);
  const corner = (x: number, y: number, dx: number, dy: number) => {
    g.beginPath();
    g.moveTo(x + dx * L, y);
    g.lineTo(x, y);
    g.lineTo(x, y + dy * L);
    g.stroke();
  };
  corner(6, 6, 1, 1);
  corner(W - 6, 6, -1, 1);
  corner(6, H - 6, 1, -1);
  corner(W - 6, H - 6, -1, -1);
};

// ------------------------------------------------------------------ holo ring
export const HoloRing: React.FC<{radius: number; frame: number; color?: string; intensity?: number; speed?: number; segments?: number; width?: number; position?: V3; rotation?: V3}> = ({
  radius,
  frame,
  color = '#5cc8ff',
  intensity = 2,
  speed = 0.4,
  segments = 6,
  width = 0.012,
  position,
  rotation,
}) => {
  const arc = (Math.PI * 2) / segments;
  return (
    <group position={position} rotation={rotation}>
      <group rotation={[0, 0, (frame / 30) * speed]}>
        {Array.from({length: segments}).map((_, i) => (
          <mesh key={i} geometry={torus(radius, width, arc * 0.7, 24)} material={hdr(color, intensity, 0.9, true)} rotation={[0, 0, i * arc]} />
        ))}
      </group>
      <mesh geometry={torus(radius * 0.92, width * 0.45, Math.PI * 2, 64)} material={hdr(color, intensity * 0.6, 0.7, true)} />
    </group>
  );
};

// ------------------------------------------------------------------ ground pool of light
export const Pool: React.FC<{position: V3; size: number; color?: string; intensity?: number}> = ({position, size, color = '#5cc8ff', intensity = 1}) => {
  const material = useMemo(
    () =>
      new THREE.MeshBasicMaterial({
        map: POOL(),
        color: new THREE.Color(color).multiplyScalar(intensity),
        transparent: true,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
      }),
    [color, intensity],
  );
  return <mesh geometry={PLANE} material={material} position={position} rotation={[-Math.PI / 2, 0, 0]} scale={[size, size, 1]} />;
};

// ------------------------------------------------------------------ sky dome
export const SkyDome: React.FC<{kind: SkyKind; radius?: number; brightness?: number; yaw?: number}> = ({kind, radius = 400, brightness = 1, yaw = 0}) => {
  const material = useMemo(
    () => new THREE.MeshBasicMaterial({map: SKY_TEX[kind](), side: THREE.BackSide, fog: false, depthWrite: false, color: new THREE.Color(brightness, brightness, brightness)}),
    [kind, brightness],
  );
  const geo = useMemo(() => new THREE.SphereGeometry(radius, 48, 32), [radius]);
  return <mesh geometry={geo} material={material} rotation={[0, yaw, 0]} renderOrder={-10} />;
};
