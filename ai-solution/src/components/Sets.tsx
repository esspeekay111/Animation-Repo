// Interior kit: rooms, desks, chairs, monitors, consoles, lab tables, scan beds,
// server racks and plants. Materials are clean and modern; lights come from the scenes.
import React from 'react';
import * as THREE from 'three';
import {BOX, CYL, CYL_LO, hdr, mat, PLANE, roundBox, SPHERE_LO} from '../lib/geo';
import {V3} from '../lib/rig';
import {Ctx} from '../lib/textures';
import {HoloPanel} from './Holo';

export const Room: React.FC<{
  w: number;
  d: number;
  h: number;
  floor: string;
  wall: string;
  floorRough?: number;
  ceilingLights?: number; // emissive panel brightness (0 = off)
  lightColor?: string;
  backWindow?: boolean;
  stripColor?: string; // glowing wall strips
  stripI?: number;
}> = ({w, d, h, floor, wall, floorRough = 0.35, ceilingLights = 1.5, lightColor = '#f4f8ff', backWindow = false, stripColor, stripI = 2}) => {
  const wm = mat(wall, {rough: 0.85});
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
        <planeGeometry args={[w, d]} />
        <meshStandardMaterial color={floor} roughness={floorRough} metalness={0.35} />
      </mesh>
      <mesh geometry={BOX} material={wm} scale={[w, h, 0.1]} position={[0, h / 2, -d / 2]} receiveShadow />
      <mesh geometry={BOX} material={wm} scale={[0.1, h, d]} position={[-w / 2, h / 2, 0]} receiveShadow />
      <mesh geometry={BOX} material={wm} scale={[0.1, h, d]} position={[w / 2, h / 2, 0]} receiveShadow />
      <mesh geometry={BOX} material={mat(wall, {rough: 0.9})} scale={[w, 0.1, d]} position={[0, h, 0]} />
      {ceilingLights > 0
        ? Array.from({length: Math.max(1, Math.floor(w / 3))}).map((_, i) =>
            Array.from({length: Math.max(1, Math.floor(d / 3))}).map((_, j) => (
              <mesh
                key={`${i}_${j}`}
                geometry={BOX}
                material={hdr(lightColor, ceilingLights)}
                scale={[1.6, 0.02, 0.5]}
                position={[-w / 2 + (i + 0.5) * (w / Math.max(1, Math.floor(w / 3))), h - 0.06, -d / 2 + (j + 0.5) * (d / Math.max(1, Math.floor(d / 3)))]}
              />
            )),
          )
        : null}
      {stripColor ? (
        <>
          <mesh geometry={BOX} material={hdr(stripColor, stripI)} scale={[w, 0.03, 0.02]} position={[0, 0.12, -d / 2 + 0.06]} />
          <mesh geometry={BOX} material={hdr(stripColor, stripI)} scale={[w, 0.03, 0.02]} position={[0, h - 0.25, -d / 2 + 0.06]} />
        </>
      ) : null}
      {backWindow ? <mesh geometry={PLANE} material={hdr('#cfe6ff', 1.1)} scale={[w * 0.8, h * 0.6, 1]} position={[0, h * 0.5, -d / 2 + 0.06]} /> : null}
    </group>
  );
};

export const Desk: React.FC<{position?: V3; rotation?: V3; w?: number; color?: string; children?: React.ReactNode}> = ({position, rotation, w = 1.3, color = '#eef1f5', children}) => (
  <group position={position} rotation={rotation}>
    <mesh geometry={roundBox(w, 0.04, 0.7, 0.015)} material={mat(color, {rough: 0.35})} position={[0, 0.72, 0]} castShadow receiveShadow />
    {[-1, 1].map((s) => (
      <mesh key={s} geometry={BOX} material={mat('#3a414c', {rough: 0.4, metal: 0.6})} scale={[0.04, 0.7, 0.6]} position={[s * (w / 2 - 0.06), 0.35, 0]} castShadow />
    ))}
    <group position={[0, 0.74, 0]}>{children}</group>
  </group>
);

export const Chair: React.FC<{position?: V3; rotation?: V3; color?: string}> = ({position, rotation, color = '#2d3440'}) => (
  <group position={position} rotation={rotation}>
    <mesh geometry={CYL_LO} material={mat('#8d939c', {metal: 0.8, rough: 0.3})} scale={[0.03, 0.4, 0.03]} position={[0, 0.22, 0]} />
    <mesh geometry={roundBox(0.46, 0.07, 0.44, 0.03)} material={mat(color, {rough: 0.7})} position={[0, 0.44, 0]} castShadow />
    <mesh geometry={roundBox(0.42, 0.5, 0.06, 0.03)} material={mat(color, {rough: 0.7})} position={[0, 0.74, -0.2]} castShadow />
  </group>
);

/** Flat monitor with a canvas-drawn screen. */
export const Monitor: React.FC<{position?: V3; rotation?: V3; w?: number; h?: number; draw: (g: Ctx, W: number, H: number) => void; drawKey: unknown; on?: number}> = ({
  position,
  rotation,
  w = 0.62,
  h = 0.38,
  draw,
  drawKey,
  on = 1,
}) => (
  <group position={position} rotation={rotation}>
    <mesh geometry={roundBox(w + 0.03, h + 0.03, 0.03, 0.01)} material={mat('#15191f', {rough: 0.3, metal: 0.4})} position={[0, h / 2 + 0.12, 0]} castShadow />
    <mesh geometry={BOX} material={mat('#2a3038', {metal: 0.6, rough: 0.4})} scale={[0.04, 0.12, 0.04]} position={[0, 0.06, -0.02]} />
    <mesh geometry={BOX} material={mat('#2a3038', {metal: 0.6, rough: 0.4})} scale={[0.22, 0.01, 0.16]} position={[0, 0.005, 0]} />
    {on > 0.02 ? <HoloPanel w={w} h={h} res={700} position={[0, h / 2 + 0.12, 0.017]} draw={draw} drawKey={drawKey} intensity={1.4 * on} /> : null}
  </group>
);

/** Angled control console with a glowing top surface. */
export const Console: React.FC<{position?: V3; rotation?: V3; w?: number; color?: string; glowColor?: string; glowI?: number}> = ({
  position,
  rotation,
  w = 1.4,
  color = '#1c222c',
  glowColor = '#5cc8ff',
  glowI = 1.5,
}) => (
  <group position={position} rotation={rotation}>
    <mesh geometry={roundBox(w, 0.85, 0.55, 0.04)} material={mat(color, {rough: 0.4, metal: 0.5})} position={[0, 0.42, 0]} castShadow receiveShadow />
    <mesh geometry={roundBox(w * 0.96, 0.05, 0.6, 0.02)} material={mat(color, {rough: 0.3, metal: 0.5})} position={[0, 0.9, 0.05]} rotation={[0.35, 0, 0]} castShadow />
    <mesh geometry={BOX} material={hdr(glowColor, glowI)} scale={[w * 0.85, 0.005, 0.42]} position={[0, 0.93, 0.05]} rotation={[0.35, 0, 0]} />
    <mesh geometry={BOX} material={hdr(glowColor, glowI * 1.3)} scale={[w * 0.96, 0.015, 0.01]} position={[0, 0.82, 0.28]} />
  </group>
);

export const LabTable: React.FC<{position?: V3; rotation?: V3; w?: number; d?: number; glow?: string}> = ({position, rotation, w = 1.8, d = 0.9, glow = '#5cc8ff'}) => (
  <group position={position} rotation={rotation}>
    <mesh geometry={roundBox(w, 0.06, d, 0.02)} material={mat('#f2f5f8', {rough: 0.25})} position={[0, 0.88, 0]} castShadow receiveShadow />
    <mesh geometry={roundBox(w - 0.1, 0.8, d - 0.1, 0.03)} material={mat('#dfe4ea', {rough: 0.4})} position={[0, 0.43, 0]} castShadow receiveShadow />
    <mesh geometry={BOX} material={hdr(glow, 2)} scale={[w - 0.08, 0.012, 0.012]} position={[0, 0.85, d / 2 - 0.04]} />
  </group>
);

/** Medical pedestal that projects the holographic body scan. */
export const ScanBed: React.FC<{position?: V3; glow?: string}> = ({position, glow = '#5cc8ff'}) => (
  <group position={position}>
    <mesh geometry={roundBox(0.9, 0.5, 2.0, 0.08)} material={mat('#eef3f6', {rough: 0.3})} position={[0, 0.25, 0]} castShadow receiveShadow />
    <mesh geometry={BOX} material={hdr(glow, 2.2)} scale={[0.8, 0.01, 1.9]} position={[0, 0.505, 0]} />
  </group>
);

export const ServerRack: React.FC<{position?: V3; rotation?: V3; frame: number; color?: string; seed?: number}> = ({position, rotation, frame, color = '#5cc8ff', seed = 0}) => (
  <group position={position} rotation={rotation}>
    <mesh geometry={roundBox(0.7, 2.1, 0.8, 0.03)} material={mat('#141920', {rough: 0.35, metal: 0.6})} position={[0, 1.05, 0]} castShadow />
    {Array.from({length: 14}).map((_, i) => (
      <mesh
        key={i}
        geometry={BOX}
        material={hdr(color, 1.2 + 1.6 * (Math.sin(frame * 0.4 + i * 1.7 + seed) > 0.2 ? 1 : 0.2))}
        scale={[0.4, 0.015, 0.01]}
        position={[0, 0.25 + i * 0.13, 0.405]}
      />
    ))}
  </group>
);

export const Plant: React.FC<{position?: V3; s?: number}> = ({position, s = 1}) => (
  <group position={position} scale={s}>
    <mesh geometry={CYL} material={mat('#e9ecef', {rough: 0.5})} scale={[0.18, 0.36, 0.18]} position={[0, 0.18, 0]} castShadow />
    {Array.from({length: 9}).map((_, i) => {
      const a = i * 2.39;
      return (
        <mesh
          key={i}
          geometry={SPHERE_LO}
          material={mat(i % 2 ? '#3f9a5a' : '#2f8048', {rough: 0.7})}
          scale={[0.06, 0.22, 0.02]}
          position={[Math.cos(a) * 0.1, 0.5 + (i % 3) * 0.12, Math.sin(a) * 0.1]}
          rotation={[Math.sin(a) * 0.6, a, Math.cos(a) * 0.6]}
          castShadow
        />
      );
    })}
  </group>
);

/** Paper stack (the human's work) on a desk. */
export const Papers: React.FC<{position?: V3; n?: number}> = ({position, n = 6}) => (
  <group position={position}>
    {Array.from({length: n}).map((_, i) => (
      <mesh key={i} geometry={BOX} material={mat('#fbfbf7', {rough: 0.8})} scale={[0.21, 0.004, 0.29]} position={[0, 0.002 + i * 0.005, 0]} rotation={[0, (i % 3) * 0.04 - 0.04, 0]} castShadow />
    ))}
  </group>
);

export const Glass: React.FC<{position?: V3; rotation?: V3; w: number; h: number; tint?: string; opacity?: number}> = ({position, rotation, w, h, tint = '#bfe3ff', opacity = 0.12}) => (
  <mesh position={position} rotation={rotation} scale={[w, h, 1]} geometry={PLANE}>
    <meshPhysicalMaterial color={tint} transparent opacity={opacity} roughness={0.05} metalness={0.1} side={THREE.DoubleSide} depthWrite={false} />
  </mesh>
);
