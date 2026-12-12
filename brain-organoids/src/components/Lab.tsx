// The neuroscience lab: a dark blue room with a hologram pedestal in the middle, a
// microscope bench, a biosafety cabinet, an analysis wall and tall windows at the back
// (city at night, later sunrise). Plus the props the scientist handles.
import React from 'react';
import * as THREE from 'three';
import {BOX, CYL, hdr, mat, PLANE, roundBox, SPHERE, torus} from '../lib/geo';
import {cityView, CYAN, labPanel, scopeView, VIOLET} from '../lib/labArt';
import {V3} from '../lib/rig';
import {HoloPanel, LightShaft, Particles, Pool} from './Holo';

export const ROOM = {w: 16, d: 13, h: 4.4};
export const PED: V3 = [0, 0, -1.4]; // hologram pedestal
export const HOLO_Y = 2.35; // hologram centre height
export const BENCH: V3 = [-4.2, 0, 0]; // microscope bench (front edge faces +z)
export const BENCH_TOP = 0.78;
export const SCOPE: V3 = [-4.2, BENCH_TOP, -0.08]; // microscope base on the bench
export const SCOPE_SPOT: V3 = [-4.2, 0, 0.56]; // where the scientist stands at the microscope
export const HOOD: V3 = [4.4, 0, -0.3];
export const HOOD_SPOT: V3 = [4.4, 0, 0.42];
export const WALL: V3 = [2.95, 1.95, -4.4]; // analysis wall (portrait screen centre)
export const WALL_W = 2.0;
export const WALL_H = 2.6;
export const WALL_SPOT: V3 = [2.5, 0, -3.0];

const metal = () => mat('#9aa6b4', {metal: 0.85, rough: 0.28});
const dark = () => mat('#121a28', {rough: 0.45, metal: 0.4});

// ------------------------------------------------------------------ props
/** Petri dish (radius r) with pink culture medium. */
export const Dish: React.FC<{position?: V3; rotation?: V3; r?: number; glow?: number}> = ({position, rotation, r = 0.05, glow = 0}) => (
  <group position={position} rotation={rotation}>
    <mesh geometry={CYL} scale={[r, r * 0.22, r]} position={[0, r * 0.11, 0]}>
      <meshPhysicalMaterial color="#dff1ff" transparent opacity={0.28} roughness={0.05} metalness={0} side={THREE.DoubleSide} depthWrite={false} />
    </mesh>
    <mesh geometry={CYL} scale={[r * 0.96, r * 0.12, r * 0.96]} position={[0, r * 0.07, 0]} material={mat('#ff7fa0', {rough: 0.15, transparent: true, opacity: 0.7, emissive: '#ff5f8f', emissiveIntensity: 0.25 + glow})} />
    {glow > 0 ? <mesh geometry={SPHERE} material={hdr('#ff9fd0', 2.5 * glow)} scale={r * 0.08} position={[0, r * 0.14, 0]} /> : null}
  </group>
);

/** Six-well culture plate. */
export const Plate: React.FC<{position?: V3; rotation?: V3}> = ({position, rotation}) => (
  <group position={position} rotation={rotation}>
    <mesh geometry={roundBox(0.13, 0.02, 0.085, 0.004)} position={[0, 0.01, 0]}>
      <meshPhysicalMaterial color="#e8f4ff" transparent opacity={0.35} roughness={0.08} depthWrite={false} />
    </mesh>
    {[0, 1, 2].map((i) =>
      [0, 1].map((j) => (
        <mesh key={`${i}${j}`} geometry={CYL} scale={[0.017, 0.012, 0.017]} position={[-0.04 + i * 0.04, 0.012, -0.02 + j * 0.04]} material={mat('#ff8fae', {transparent: true, opacity: 0.75, emissive: '#ff5f8f', emissiveIntensity: 0.3})} />
      )),
    )}
  </group>
);

/** Hand-held micropipette (held in the right hand, tip pointing down). */
export const Pipette: React.FC = () => (
  <group rotation={[0, 0, 0]}>
    <mesh geometry={roundBox(0.03, 0.15, 0.03, 0.01)} material={mat('#eef2f6', {rough: 0.4})} position={[0, 0.02, 0]} />
    <mesh geometry={CYL} material={mat('#5aa9ff', {rough: 0.4})} scale={[0.008, 0.04, 0.008]} position={[0, 0.115, 0]} />
    <mesh geometry={CYL} material={mat('#d9e2ea', {rough: 0.3})} scale={[0.007, 0.06, 0.007]} position={[0, -0.085, 0]} />
    <mesh geometry={new THREE.ConeGeometry(0.006, 0.06, 12)} material={mat('#fff6d6', {transparent: true, opacity: 0.7})} position={[0, -0.145, 0]} rotation={[Math.PI, 0, 0]} />
  </group>
);

/** Upright research microscope (eyepieces toward +z), base at the origin. */
export const Microscope: React.FC<{position?: V3; rotation?: V3; light?: number}> = ({position, rotation, light = 1}) => {
  const body = mat('#e9edf2', {rough: 0.35, clearcoat: 0.4});
  const blk = mat('#1b2230', {rough: 0.4, metal: 0.4});
  return (
    <group position={position} rotation={rotation}>
      <mesh geometry={roundBox(0.24, 0.05, 0.3, 0.02)} material={body} position={[0, 0.025, -0.01]} castShadow receiveShadow />
      <mesh geometry={roundBox(0.07, 0.36, 0.08, 0.025)} material={body} position={[0, 0.2, -0.12]} rotation={[0.08, 0, 0]} castShadow />
      <mesh geometry={roundBox(0.09, 0.07, 0.24, 0.025)} material={body} position={[0, 0.37, -0.04]} castShadow />
      {/* stage */}
      <mesh geometry={roundBox(0.17, 0.014, 0.15, 0.004)} material={blk} position={[0, 0.17, 0.02]} castShadow />
      <mesh geometry={CYL} material={hdr('#bfe6ff', 2.2 * light)} scale={[0.018, 0.004, 0.018]} position={[0, 0.179, 0.02]} />
      {/* objective turret and lenses */}
      <mesh geometry={CYL} material={blk} scale={[0.045, 0.03, 0.045]} position={[0, 0.315, 0.04]} />
      {[0, 1, 2].map((k) => (
        <mesh key={k} geometry={CYL} material={metal()} scale={[0.012, 0.07, 0.012]} position={[Math.sin(k * 2.1) * 0.025, 0.27, 0.04 + Math.cos(k * 2.1) * 0.025]} rotation={[Math.cos(k * 2.1) * 0.25, 0, -Math.sin(k * 2.1) * 0.25]} />
      ))}
      {/* binocular head */}
      <mesh geometry={roundBox(0.1, 0.06, 0.09, 0.02)} material={body} position={[0, 0.42, 0.02]} castShadow />
      {[1, -1].map((s) => (
        <group key={s} position={[s * 0.026, 0.46, 0.06]} rotation={[-0.75, 0, 0]}>
          <mesh geometry={CYL} material={blk} scale={[0.013, 0.1, 0.013]} position={[0, 0.05, 0]} />
          <mesh geometry={CYL} material={blk} scale={[0.017, 0.02, 0.017]} position={[0, 0.1, 0]} />
        </group>
      ))}
      {/* focus knobs */}
      {[1, -1].map((s) => (
        <mesh key={s} geometry={CYL} material={blk} scale={[0.03, 0.015, 0.03]} position={[s * 0.045, 0.12, -0.11]} rotation={[0, 0, Math.PI / 2]} />
      ))}
      {light > 0 ? <LightShaft from={[0, 0.3, 0.02]} length={0.13} radius={0.02} opacity={0.35 * light} color="#d8f2ff" /> : null}
    </group>
  );
};

/** Bench with its top at BENCH_TOP; front edge toward +z. */
export const Bench: React.FC<{position?: V3; rotation?: V3; w?: number; d?: number}> = ({position, rotation, w = 2.8, d = 0.8}) => (
  <group position={position} rotation={rotation}>
    <mesh geometry={roundBox(w, 0.05, d, 0.015)} material={mat('#e7ecf2', {rough: 0.22, clearcoat: 0.5})} position={[0, BENCH_TOP - 0.025, 0]} castShadow receiveShadow />
    <mesh geometry={roundBox(w - 0.1, BENCH_TOP - 0.08, d - 0.12, 0.03)} material={mat('#1a2434', {rough: 0.5, metal: 0.3})} position={[0, (BENCH_TOP - 0.08) / 2 + 0.02, -0.03]} castShadow receiveShadow />
    <mesh geometry={BOX} material={hdr('#4fd2ff', 2.2)} scale={[w - 0.12, 0.008, 0.008]} position={[0, BENCH_TOP - 0.055, d / 2 - 0.02]} />
  </group>
);

/** Biosafety cabinet: glowing interior behind a raised glass sash. */
export const Hood: React.FC<{position?: V3}> = ({position}) => (
  <group position={position}>
    <mesh geometry={roundBox(1.7, BENCH_TOP - 0.04, 0.85, 0.03)} material={mat('#1a2434', {rough: 0.5, metal: 0.3})} position={[0, (BENCH_TOP - 0.04) / 2, 0]} castShadow receiveShadow />
    <mesh geometry={roundBox(1.7, 1.25, 0.85, 0.04)} material={mat('#9aa6b4', {rough: 0.45, side: THREE.BackSide})} position={[0, BENCH_TOP + 0.62, 0]} />
    <mesh geometry={BOX} material={mat('#e4e9ef', {rough: 0.3})} scale={[1.7, 0.05, 0.85]} position={[0, BENCH_TOP + 1.25, 0]} castShadow />
    {[1, -1].map((s) => (
      <mesh key={s} geometry={BOX} material={mat('#d8dee6', {rough: 0.35})} scale={[0.05, 1.25, 0.85]} position={[s * 0.85, BENCH_TOP + 0.62, 0]} castShadow />
    ))}
    <mesh geometry={BOX} material={mat('#7d8a99', {rough: 0.4})} scale={[1.7, 1.25, 0.05]} position={[0, BENCH_TOP + 0.62, -0.42]} />
    <mesh geometry={BOX} material={hdr('#f2f8ff', 1.6)} scale={[1.5, 0.02, 0.1]} position={[0, BENCH_TOP + 1.2, -0.1]} />
    <mesh geometry={PLANE} scale={[1.6, 0.6, 1]} position={[0, BENCH_TOP + 0.95, 0.43]} rotation={[-0.08, 0, 0]}>
      <meshPhysicalMaterial color="#cfe8ff" transparent opacity={0.16} roughness={0.05} side={THREE.DoubleSide} depthWrite={false} />
    </mesh>
    <mesh geometry={BOX} material={mat('#c3ccd6', {metal: 0.7, rough: 0.3})} scale={[1.6, 0.03, 0.03]} position={[0, BENCH_TOP + 0.66, 0.45]} />
    <pointLight position={[0, BENCH_TOP + 0.9, 0.1]} intensity={1.6} distance={2.0} color="#eaf4ff" />
    <Dish position={[-0.2, BENCH_TOP, 0.05]} />
    <Dish position={[0.05, BENCH_TOP, 0.12]} />
    <Plate position={[0.35, BENCH_TOP, 0.0]} />
    {[0, 1, 2].map((k) => (
      <mesh key={k} geometry={CYL} scale={[0.04, 0.14, 0.04]} position={[-0.55 + k * 0.1, BENCH_TOP + 0.07, -0.2]} material={mat(k === 1 ? '#ff7f9e' : '#ffd0de', {transparent: true, opacity: 0.8, rough: 0.1})} />
    ))}
  </group>
);

/** Round projector that the holograms float above. */
export const Pedestal: React.FC<{position?: V3; on?: number; frame: number}> = ({position, on = 1, frame}) => (
  <group position={position}>
    <mesh geometry={CYL} material={mat('#141c2b', {rough: 0.35, metal: 0.6})} scale={[0.95, 0.26, 0.95]} position={[0, 0.13, 0]} castShadow receiveShadow />
    <mesh geometry={CYL} material={mat('#0d1320', {rough: 0.3, metal: 0.7})} scale={[0.75, 0.06, 0.75]} position={[0, 0.29, 0]} />
    <mesh geometry={torus(0.86, 0.012, Math.PI * 2, 96)} material={hdr('#4fd2ff', 3 * on)} rotation={[Math.PI / 2, 0, 0]} position={[0, 0.262, 0]} />
    <mesh geometry={torus(0.62, 0.008, Math.PI * 2, 96)} material={hdr('#4fd2ff', 2.5 * on)} rotation={[Math.PI / 2, 0, frame * 0.01]} position={[0, 0.322, 0]} />
    <mesh geometry={CYL} material={hdr('#9fe6ff', 2.2 * on)} scale={[0.3, 0.01, 0.3]} position={[0, 0.325, 0]} />
    {on > 0.02 ? <LightShaft from={[0, 0.33, 0]} length={3.2} radius={1.15} opacity={0.1 * on} color="#6fd8ff" tilt={[Math.PI, 0, 0]} /> : null}
    <Pool position={[0, 0.012, 0]} size={4.2} color="#3fb8ff" intensity={0.45 * on} />
  </group>
);

// ------------------------------------------------------------------ room
const Shelf: React.FC<{position: V3; rotation?: V3}> = ({position, rotation}) => (
  <group position={position} rotation={rotation}>
    {[0.9, 1.45, 2.0].map((y, i) => (
      <group key={i}>
        <mesh geometry={BOX} material={mat('#1d2738', {rough: 0.4, metal: 0.5})} scale={[2.2, 0.04, 0.4]} position={[0, y, 0]} castShadow />
        <mesh geometry={BOX} material={hdr('#4fd2ff', 1.2)} scale={[2.2, 0.006, 0.006]} position={[0, y - 0.025, 0.2]} />
        {Array.from({length: 7}).map((_, k) => {
          const h = 0.14 + ((k * 37 + i * 11) % 5) * 0.03;
          const pink = (k + i) % 3 === 0;
          return (
            <mesh key={k} geometry={CYL} scale={[0.055, h, 0.055]} position={[-0.9 + k * 0.3, y + h / 2 + 0.02, 0]} material={mat(pink ? '#ff6f98' : '#cfe3f2', {transparent: true, opacity: pink ? 0.85 : 0.5, rough: 0.08, emissive: pink ? '#ff3f78' : '#000000', emissiveIntensity: 0.35})} />
          );
        })}
      </group>
    ))}
  </group>
);

const Incubator: React.FC<{position: V3; rotation?: V3; frame: number}> = ({position, rotation, frame}) => (
  <group position={position} rotation={rotation}>
    <mesh geometry={roundBox(0.9, 1.9, 0.8, 0.04)} material={mat('#d9e0e8', {rough: 0.35})} position={[0, 0.95, 0]} castShadow receiveShadow />
    <mesh geometry={BOX} material={mat('#b9c3ce', {metal: 0.7, rough: 0.3})} scale={[0.03, 0.6, 0.04]} position={[0.36, 1.0, 0.42]} />
    <HoloPanel w={0.32} h={0.18} res={500} position={[-0.1, 1.55, 0.405]} draw={(g, W, H) => labPanel(g, W, H, frame / 30, CYAN, 3)} drawKey={Math.floor(frame / 4)} intensity={1.3} />
  </group>
);

/** The lab. dawn 0 = night outside, 1 = sunrise; holo = pedestal power. */
export const NeuroLab: React.FC<{frame: number; dawn?: number; holo?: number; wall?: boolean}> = ({frame, dawn = 0, holo = 1, wall = true}) => {
  const {w, d, h} = ROOM;
  const wallM = mat('#0c1526', {rough: 0.7, metal: 0.2});
  const dq = Math.round(dawn * 40) / 40;
  return (
    <group>
      <color attach="background" args={['#02050c']} />
      <fog attach="fog" args={['#040a16', 9, 30]} />
      {/* floor */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
        <planeGeometry args={[w, d]} />
        <meshStandardMaterial color="#0a111e" roughness={0.22} metalness={0.55} />
      </mesh>
      {Array.from({length: 9}).map((_, i) => (
        <mesh key={i} geometry={BOX} material={hdr('#2a6fa8', 0.35)} scale={[w, 0.002, 0.01]} position={[0, 0.002, -d / 2 + 1 + i * 1.4]} />
      ))}
      {/* walls */}
      <mesh geometry={BOX} material={wallM} scale={[0.1, h, d]} position={[-w / 2, h / 2, 0]} receiveShadow />
      <mesh geometry={BOX} material={wallM} scale={[0.1, h, d]} position={[w / 2, h / 2, 0]} receiveShadow />
      <mesh geometry={BOX} material={wallM} scale={[w, h, 0.1]} position={[0, h / 2, d / 2]} />
      <mesh geometry={BOX} material={mat('#080e1a', {rough: 0.8})} scale={[w, 0.1, d]} position={[0, h, 0]} />
      {[-1, 1].map((s) =>
        Array.from({length: 5}).map((_, i) => (
          <mesh key={`${s}${i}`} geometry={BOX} material={hdr('#3fc4ff', 1.6)} scale={[0.02, h - 0.8, 0.03]} position={[s * (w / 2 - 0.06), h / 2, -d / 2 + 1.6 + i * 2.4]} />
        )),
      )}
      {/* ceiling light strips */}
      {[-4, 0, 4].map((x) => (
        <mesh key={x} geometry={BOX} material={hdr('#cfe6ff', 1.4)} scale={[0.12, 0.02, d - 2]} position={[x, h - 0.06, 0]} />
      ))}
      {/* back wall with tall windows */}
      <mesh geometry={BOX} material={wallM} scale={[w, 0.6, 0.12]} position={[0, 0.3, -d / 2]} />
      <mesh geometry={BOX} material={wallM} scale={[w, 0.5, 0.12]} position={[0, h - 0.25, -d / 2]} />
      {Array.from({length: 7}).map((_, i) => (
        <mesh key={i} geometry={BOX} material={mat('#141c2a', {rough: 0.4, metal: 0.6})} scale={[0.12, h - 1.1, 0.16]} position={[-w / 2 + 0.06 + (i * (w - 0.12)) / 6, 0.6 + (h - 1.1) / 2, -d / 2]} />
      ))}
      <HoloPanel w={w * 1.25} h={(h - 1.1) * 1.4} res={90} position={[0, 0.6 + (h - 1.1) / 2 + 0.25, -d / 2 - 2.2]} draw={(g, W, H) => cityView(g, W, H, dq)} drawKey={dq} intensity={0.75 + 0.6 * dawn} />
      {dawn > 0.02 ? (
        <>
          <directionalLight position={[2, 3.5, -14]} intensity={2.6 * dawn} color="#ffb27a" />
          {[-4.5, -1.5, 1.5, 4.5].map((x) => (
            <LightShaft key={x} from={[x, 3.6, -6.4]} length={7} radius={1.1} opacity={0.08 * dawn} color="#ffc58c" tilt={[-1.05, 0, 0]} />
          ))}
        </>
      ) : null}
      {/* stations */}
      <Pedestal position={PED} on={holo} frame={frame} />
      <Bench position={BENCH} />
      <Microscope position={SCOPE} light={1} />
      <Dish position={[BENCH[0] + 0.5, BENCH_TOP, BENCH[2] + 0.1]} />
      <Dish position={[BENCH[0] + 0.62, BENCH_TOP, BENCH[2] - 0.05]} />
      <Plate position={[BENCH[0] - 0.55, BENCH_TOP, BENCH[2] + 0.05]} rotation={[0, 0.3, 0]} />
      <group position={[BENCH[0] - 0.95, BENCH_TOP, BENCH[2] - 0.15]} rotation={[0, 0.35, 0]}>
        <mesh geometry={roundBox(0.62, 0.38, 0.03, 0.01)} material={mat('#121820', {rough: 0.3, metal: 0.4})} position={[0, 0.33, 0]} castShadow />
        <mesh geometry={BOX} material={mat('#2a3038', {metal: 0.6, rough: 0.4})} scale={[0.04, 0.14, 0.04]} position={[0, 0.07, -0.02]} />
        <HoloPanel w={0.58} h={0.34} res={700} position={[0, 0.33, 0.017]} draw={(g, W, H) => scopeView(g, W, H, frame / 30, 1)} drawKey={Math.floor(frame / 2)} intensity={1.4} />
      </group>
      <spotLight position={[BENCH[0], 3.6, BENCH[2] + 1.2]} angle={0.5} penumbra={0.7} intensity={22} distance={7} decay={1.6} color="#e6f1ff" castShadow shadow-mapSize={[1024, 1024]} />
      <Hood position={HOOD} />
      <Shelf position={[-w / 2 + 0.25, 0, -2.8]} rotation={[0, Math.PI / 2, 0]} />
      <Shelf position={[w / 2 - 0.25, 0, 2.4]} rotation={[0, -Math.PI / 2, 0]} />
      <Incubator position={[-w / 2 + 0.6, 0, 1.4]} rotation={[0, Math.PI / 2, 0]} frame={frame} />
      <Incubator position={[-w / 2 + 0.6, 0, 2.45]} rotation={[0, Math.PI / 2, 0]} frame={frame + 30} />
      {wall ? (
        <group>
          <mesh geometry={roundBox(WALL_W + 0.25, WALL_H + 0.25, 0.06, 0.03)} material={dark()} position={[WALL[0], WALL[1], WALL[2] - 0.08]} />
          <HoloPanel w={1.3} h={0.8} res={420} position={[WALL[0] - 2.2, WALL[1] + 0.25, WALL[2] + 0.4]} rotation={[0, 0.45, 0]} draw={(g, W, H) => labPanel(g, W, H, frame / 30, VIOLET, 5)} drawKey={Math.floor(frame / 3)} intensity={1.2} />
        </group>
      ) : null}
      {/* lights */}
      <hemisphereLight args={['#3d5fa8', '#04060c', 0.55 + 0.3 * dawn]} />
      <ambientLight intensity={0.12 + 0.25 * dawn} color={dawn > 0 ? '#ffd2b0' : '#4a64a8'} />
      <pointLight position={[PED[0], 1.4, PED[2]]} intensity={9 * holo} distance={7} decay={1.6} color="#4fcfff" />
      <pointLight position={[HOOD[0], 2.6, HOOD[2] + 1.4]} intensity={8} distance={6} decay={1.6} color="#d8e8ff" />
      <pointLight position={[WALL[0], 2.0, WALL[2] + 1.2]} intensity={7} distance={6} decay={1.6} color="#7fd4ff" />
      <Particles frame={frame} count={160} box={[[-7, 0.2, -6], [7, 4, 6]]} size={0.03} intensity={1.2} color="#8fd6ff" rise={0.03} seed={2} opacity={0.6} />
    </group>
  );
};
