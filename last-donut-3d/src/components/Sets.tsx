// The four places of the short, in the same bright toy-like style as the meeting room of
// "Hank's Last Question": the open office, the elevator lobby, the printer corridor and the
// break room. Only one set is on stage at a time, each built around the origin.
import React, {useLayoutEffect, useMemo} from 'react';
import {useThree} from '@react-three/fiber';
import * as THREE from 'three';
import {RoomEnvironment} from 'three/examples/jsm/environments/RoomEnvironment.js';
import {BOX, CYL, CYL_LO, glow, mat, PLANE, roundBox, SPHERE, SPHERE_LO, torus} from '../lib/geo';
import {FONT, LaptopState, lazy, rr, skyline, staticTexture, woodFloor} from '../lib/textures';
import {Laptop} from './Props';
import {V3} from '../lib/rig';

// ------------------------------------------------------------------ environment and light
export const Env: React.FC<{intensity: number; bg: string; fog?: [string, number, number]}> = ({intensity, bg, fog}) => {
  const {gl, scene} = useThree();
  const env = useMemo(() => {
    const pm = new THREE.PMREMGenerator(gl);
    const t = pm.fromScene(new RoomEnvironment(), 0.04).texture;
    pm.dispose();
    return t;
  }, [gl]);
  useLayoutEffect(() => {
    scene.environment = env;
    (scene as unknown as {environmentIntensity: number}).environmentIntensity = intensity;
  }, [env, scene, intensity]);
  return (
    <>
      <color attach="background" args={[bg]} />
      {fog ? <fog attach="fog" args={fog} /> : null}
    </>
  );
};

const Sun: React.FC<{pos: V3; intensity: number; color?: string; size?: number}> = ({pos, intensity, color = '#fff3e0', size = 6}) => (
  <directionalLight
    position={pos}
    intensity={intensity}
    color={color}
    castShadow
    shadow-mapSize={[2048, 2048]}
    shadow-bias={-0.0004}
    shadow-normalBias={0.02}
    shadow-camera-left={-size}
    shadow-camera-right={size}
    shadow-camera-top={size}
    shadow-camera-bottom={-size}
    shadow-camera-near={1}
    shadow-camera-far={30}
  />
);

const DayLights: React.FC<{sun: V3; fill: V3; amb?: number}> = ({sun, fill, amb = 1}) => (
  <>
    <hemisphereLight args={['#eef4ff', '#8a7058', 1.0 * amb]} />
    <ambientLight intensity={0.25 * amb} />
    <Sun pos={sun} intensity={2.5} />
    <pointLight position={fill} intensity={7} distance={12} decay={1.6} color={'#fff8ee'} />
    <pointLight position={[0, 3.2, -1]} intensity={5} distance={10} decay={1.6} color={'#fff8ee'} />
  </>
);

// ------------------------------------------------------------------ textures
const FLOOR = lazy(woodFloor);
const SKY = lazy(skyline);
const TILES = lazy(() =>
  staticTexture(512, 512, (g) => {
    g.fillStyle = '#d9dcdf';
    g.fillRect(0, 0, 512, 512);
    for (let y = 0; y < 4; y++)
      for (let x = 0; x < 4; x++) {
        const v = 214 + ((x * 7 + y * 13) % 5) * 4;
        g.fillStyle = `rgb(${v},${v + 2},${v + 5})`;
        g.fillRect(x * 128 + 3, y * 128 + 3, 122, 122);
      }
  }, [6, 6]),
);
const CARPET = lazy(() =>
  staticTexture(256, 256, (g) => {
    g.fillStyle = '#5d6b7e';
    g.fillRect(0, 0, 256, 256);
    for (let i = 0; i < 2600; i++) {
      const v = 80 + Math.floor(Math.random() * 40);
      g.fillStyle = `rgba(${v},${v + 12},${v + 30},0.35)`;
      g.fillRect(Math.random() * 256, Math.random() * 256, 2, 2);
    }
    g.strokeStyle = 'rgba(40,48,60,0.35)';
    g.lineWidth = 2;
    for (let i = 0; i <= 256; i += 128) {
      g.beginPath(); g.moveTo(i, 0); g.lineTo(i, 256); g.stroke();
      g.beginPath(); g.moveTo(0, i); g.lineTo(256, i); g.stroke();
    }
  }, [5, 5]),
);
const NOTE = lazy(() =>
  staticTexture(256, 256, (g) => {
    g.fillStyle = '#ffe866';
    g.fillRect(0, 0, 256, 256);
    g.fillStyle = 'rgba(0,0,0,0.06)';
    g.fillRect(0, 0, 256, 34);
    g.fillStyle = '#1f2a6b';
    g.textAlign = 'center';
    g.font = FONT(900, 58);
    g.fillText('THANKS!', 128, 112);
    g.font = FONT(900, 50);
    g.fillText('– AI', 112, 182);
    g.fillStyle = '#e8334d';
    g.font = FONT(900, 52);
    g.fillText('♥', 196, 184);
  }),
);
const BOX_TOP = lazy(() =>
  staticTexture(512, 512, (g) => {
    g.fillStyle = '#ff8fb5';
    g.fillRect(0, 0, 512, 512);
    g.fillStyle = '#ffd1e1';
    for (let i = 0; i < 9; i++) {
      g.beginPath();
      g.arc(60 + (i % 3) * 196, 70 + Math.floor(i / 3) * 186, 18, 0, 7);
      g.fill();
    }
    g.fillStyle = '#ffffff';
    rr(g, 70, 190, 372, 132, 40);
    g.fill();
    g.fillStyle = '#e2407a';
    g.textAlign = 'center';
    g.font = FONT(900, 92);
    g.fillText('DONUTS', 256, 290);
  }),
);
const LIFT_DISPLAY = lazy(() =>
  staticTexture(256, 96, (g) => {
    g.fillStyle = '#121418';
    g.fillRect(0, 0, 256, 96);
    g.fillStyle = '#ffb02e';
    g.textAlign = 'center';
    g.font = FONT(900, 70);
    g.fillText('▲ 7', 128, 74);
  }),
);
const printerScreen = (jam: boolean) =>
  staticTexture(256, 128, (g) => {
    g.fillStyle = jam ? '#3a0a0a' : '#0d2a3a';
    g.fillRect(0, 0, 256, 128);
    g.fillStyle = jam ? '#ff5252' : '#7fd6ff';
    g.textAlign = 'center';
    g.font = FONT(900, 40);
    g.fillText(jam ? 'PAPER' : 'READY', 128, 58);
    g.fillText(jam ? 'JAM!' : '', 128, 104);
  });
const SCREEN_OK = lazy(() => printerScreen(false));
const SCREEN_JAM = lazy(() => printerScreen(true));

// ------------------------------------------------------------------ furniture
const WALL = () => mat('#e9e5de', {rough: 0.85});
const WALL_DARK = () => mat('#d6d0c6', {rough: 0.85});
const TRIM = () => mat('#f6f4f0', {rough: 0.6});
const FRAME = () => mat('#2b2f36', {rough: 0.35, metal: 0.6});

export const Plant: React.FC<{pos: V3; s?: number}> = ({pos, s = 1}) => {
  const leaf = mat('#3f8f46', {rough: 0.7});
  const leaf2 = mat('#2f7a3b', {rough: 0.7});
  return (
    <group position={pos} scale={s}>
      <mesh geometry={CYL} material={mat('#ece8e1', {rough: 0.5})} scale={[0.2, 0.42, 0.2]} position={[0, 0.21, 0]} castShadow receiveShadow />
      <mesh geometry={CYL} material={mat('#3b2a1e', {rough: 0.9})} scale={[0.185, 0.02, 0.185]} position={[0, 0.41, 0]} />
      {Array.from({length: 11}).map((_, i) => {
        const a = i * 2.39;
        const h = 0.55 + (i % 4) * 0.18;
        return (
          <mesh key={i} geometry={SPHERE_LO} material={i % 2 ? leaf : leaf2} scale={[0.07, 0.24, 0.025]} position={[Math.cos(a) * 0.13, h, Math.sin(a) * 0.13]} rotation={[Math.sin(a) * 0.6, a, Math.cos(a) * 0.6]} castShadow />
        );
      })}
    </group>
  );
};

export const Chair: React.FC<{pos: V3; rot: number; color?: string}> = ({pos, rot, color = '#2b2f37'}) => {
  const fabric = mat(color, {rough: 0.75});
  const metal = mat('#8d939c', {rough: 0.3, metal: 0.8});
  return (
    <group position={pos} rotation={[0, rot, 0]}>
      {Array.from({length: 5}).map((_, i) => (
        <group key={i} rotation={[0, (i / 5) * Math.PI * 2, 0]}>
          <mesh geometry={BOX} material={metal} scale={[0.04, 0.03, 0.3]} position={[0, 0.07, 0.15]} castShadow />
          <mesh geometry={SPHERE_LO} material={mat('#1b1d22')} scale={0.03} position={[0, 0.03, 0.29]} />
        </group>
      ))}
      <mesh geometry={CYL_LO} material={metal} scale={[0.03, 0.34, 0.03]} position={[0, 0.25, 0]} />
      <mesh geometry={roundBox(0.5, 0.08, 0.48, 0.035)} material={fabric} position={[0, 0.46, 0]} castShadow receiveShadow />
      <group position={[0, 0.48, -0.22]} rotation={[-0.08, 0, 0]}>
        <mesh geometry={roundBox(0.46, 0.56, 0.07, 0.035)} material={fabric} position={[0, 0.36, -0.02]} castShadow />
      </group>
    </group>
  );
};

export const DESK_TOP = 0.76;
export const Desk: React.FC<{pos: V3; rot: number; laptop: LaptopState; open?: number; lamp?: boolean; mug?: boolean}> = ({pos, rot, laptop, open = 1, lamp, mug}) => {
  const top = mat('#f3f1ec', {rough: 0.35});
  const leg = mat('#30343c', {rough: 0.4, metal: 0.5});
  return (
    <group position={pos} rotation={[0, rot, 0]}>
      <mesh geometry={roundBox(1.3, 0.05, 0.78, 0.02)} material={top} position={[0, DESK_TOP - 0.025, 0]} castShadow receiveShadow />
      <mesh geometry={roundBox(1.24, 0.58, 0.04, 0.015)} material={mat('#efe6d8', {rough: 0.5})} position={[0, 0.43, 0.34]} castShadow receiveShadow />
      {[-0.6, 0.6].map((x) => (
        <mesh key={x} geometry={BOX} material={leg} scale={[0.05, DESK_TOP - 0.05, 0.7]} position={[x, (DESK_TOP - 0.05) / 2, 0]} castShadow />
      ))}
      <group position={[0.05, DESK_TOP, -0.06]} rotation={[0, Math.PI, 0]}>
        <Laptop state={laptop} open={open} logo={'#ffd8a0'} />
      </group>
      {lamp ? (
        <group position={[0.48, DESK_TOP, 0.1]}>
          <mesh geometry={CYL} material={mat('#2e2a26', {rough: 0.4, metal: 0.4})} scale={[0.07, 0.02, 0.07]} position={[0, 0.01, 0]} castShadow />
          <mesh geometry={CYL_LO} material={mat('#2e2a26', {rough: 0.4, metal: 0.4})} scale={[0.01, 0.36, 0.01]} position={[0, 0.19, 0]} rotation={[0, 0, 0.15]} />
          <mesh geometry={new THREE.ConeGeometry(0.08, 0.1, 24, 1, true)} material={mat('#e6a23c', {rough: 0.5, side: THREE.DoubleSide})} position={[0.05, 0.38, 0.02]} rotation={[0.3, 0, -0.5]} />
          <mesh geometry={SPHERE_LO} material={glow('#ffe2a8')} scale={0.03} position={[0.06, 0.35, 0.03]} />
        </group>
      ) : null}
      {mug ? (
        <group position={[-0.45, DESK_TOP, 0.05]}>
          <mesh geometry={CYL} material={mat('#e8eef5', {rough: 0.3})} scale={[0.045, 0.1, 0.045]} position={[0, 0.05, 0]} castShadow />
          <mesh geometry={torus(0.028, 0.008)} material={mat('#e8eef5', {rough: 0.3})} position={[0.05, 0.055, 0]} rotation={[0, 0, Math.PI / 2]} />
        </group>
      ) : null}
    </group>
  );
};

/** A wall of windows onto the skyline, facing +z, centred at x with width w. */
const WindowWall: React.FC<{z: number; w: number; x?: number; dim?: number}> = ({z, w, x = 0, dim = 0}) => {
  const skyTint = new THREE.Color('#ffffff').lerp(new THREE.Color('#26304d'), dim).getStyle();
  const frame = FRAME();
  const n = Math.round(w / 2.2);
  return (
    <group position={[x, 0, z]}>
      <mesh geometry={BOX} material={WALL()} scale={[w, 0.7, 0.1]} position={[0, 0.35, 0]} receiveShadow />
      <mesh geometry={BOX} material={WALL()} scale={[w, 0.6, 0.1]} position={[0, 3.4, 0]} />
      <mesh geometry={PLANE} position={[0, 1.9, -0.9]} scale={[w * 1.6, 7, 1]}>
        <meshBasicMaterial map={SKY()} color={skyTint} toneMapped={false} />
      </mesh>
      {Array.from({length: n + 1}).map((_, i) => (
        <mesh key={i} geometry={BOX} material={frame} scale={[0.08, 2.5, 0.08]} position={[-w / 2 + (i * w) / n, 1.95, 0]} castShadow />
      ))}
      <mesh geometry={BOX} material={frame} scale={[w, 0.06, 0.08]} position={[0, 0.72, 0]} />
      <mesh geometry={BOX} material={frame} scale={[w, 0.06, 0.08]} position={[0, 3.18, 0]} />
      <mesh geometry={BOX} material={frame} scale={[w, 0.03, 0.06]} position={[0, 2.2, 0]} />
    </group>
  );
};

const Floor: React.FC<{w: number; d: number; z?: number; kind: 'wood' | 'tile' | 'carpet'}> = ({w, d, z = 0, kind}) => (
  <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, z]} receiveShadow>
    <planeGeometry args={[w, d]} />
    <meshStandardMaterial map={kind === 'wood' ? FLOOR() : kind === 'tile' ? TILES() : CARPET()} roughness={kind === 'tile' ? 0.3 : 0.45} />
  </mesh>
);

const SideWall: React.FC<{x: number; d: number; z?: number}> = ({x, d, z = 0}) => (
  <group>
    <mesh geometry={BOX} material={WALL()} scale={[0.1, 3.8, d]} position={[x, 1.9, z]} receiveShadow />
    <mesh geometry={BOX} material={WALL_DARK()} scale={[0.04, 1.0, d]} position={[x - Math.sign(x) * 0.07, 0.5, z]} receiveShadow />
  </group>
);

// ------------------------------------------------------------------ 1. the open office
export const HANK_DESK = {pos: [0, 0, 0] as V3, rot: 0};
export const HANK_SEAT: V3 = [0, 0, -0.52];
export const DESK2 = {pos: [2.1, 0, -1.6] as V3, rot: -0.25};
export const DESK3 = {pos: [-2.2, 0, -1.8] as V3, rot: 0.2};

export const OfficeSet: React.FC<{laptop: LaptopState; t: number; chairBack?: number}> = ({laptop, t, chairBack = 0}) => (
  <group>
    <Env intensity={0.45} bg={'#e9e5de'} />
    <DayLights sun={[3, 6.5, 4]} fill={[0, 2.6, 3.2]} />
    <pointLight position={[-0.3, 2.2, 0.4]} intensity={4.5} distance={4.5} decay={1.7} color={'#ffbe7a'} />
    <Floor w={12} d={10} z={-0.5} kind="wood" />
    <mesh geometry={roundBox(5.4, 0.01, 3.6, 0.005)} material={mat('#46597a', {rough: 0.95})} position={[0, 0.005, -0.6]} receiveShadow />
    <WindowWall z={-3.4} w={10} />
    <SideWall x={-4.6} d={9} z={-0.5} />
    <SideWall x={4.6} d={9} z={-0.5} />
    <Desk pos={HANK_DESK.pos} rot={HANK_DESK.rot} laptop={laptop} lamp mug />
    <Chair pos={[HANK_SEAT[0], 0, HANK_SEAT[2] - 0.03 - 0.5 * chairBack]} rot={0.3 * chairBack} />
    <Desk pos={DESK2.pos} rot={DESK2.rot} laptop={{mode: 'code', t}} />
    <Chair pos={[DESK2.pos[0] + 0.13, 0, DESK2.pos[2] - 0.5]} rot={DESK2.rot} color={'#2a3442'} />
    <Desk pos={DESK3.pos} rot={DESK3.rot} laptop={{mode: 'off', t}} open={0.15} />
    <Chair pos={[DESK3.pos[0] - 0.1, 0, DESK3.pos[2] - 0.5]} rot={DESK3.rot} />
    <Plant pos={[-4.0, 0, -2.9]} s={1.25} />
    <Plant pos={[4.0, 0, -2.9]} s={1.3} />
    <Plant pos={[-3.9, 0, 2.6]} s={1.1} />
  </group>
);

// ------------------------------------------------------------------ 2. the elevator lobby
export const LIFT_Z = -1.8;
export const LobbySet: React.FC<{open: number; cabLight: number}> = ({open, cabLight}) => {
  const steel = mat('#b8c0ca', {rough: 0.25, metal: 0.85});
  const frame = mat('#7d858f', {rough: 0.3, metal: 0.8});
  const cab = mat('#e8d9bf', {rough: 0.6});
  const dx = 0.36 + 0.7 * open; // door centre offset from the middle
  return (
    <group>
      <Env intensity={0.5} bg={'#e9e5de'} />
      <DayLights sun={[3, 6.5, 4.5]} fill={[-0.5, 2.6, 3]} />
      <Floor w={10} d={8} z={1.5} kind="tile" />
      {/* back wall with the opening (x -0.72..0.72, up to 2.25) */}
      <mesh geometry={BOX} material={mat('#9fb4c7', {rough: 0.8})} scale={[4.3, 3.8, 0.12]} position={[-2.87, 1.9, LIFT_Z]} receiveShadow />
      <mesh geometry={BOX} material={mat('#9fb4c7', {rough: 0.8})} scale={[4.3, 3.8, 0.12]} position={[2.87, 1.9, LIFT_Z]} receiveShadow />
      <mesh geometry={BOX} material={mat('#9fb4c7', {rough: 0.8})} scale={[1.44, 1.55, 0.12]} position={[0, 3.025, LIFT_Z]} receiveShadow />
      <mesh geometry={BOX} material={WALL_DARK()} scale={[10, 1.0, 0.04]} position={[0, 0.5, LIFT_Z + 0.08]} receiveShadow />
      {/* steel portal */}
      <mesh geometry={BOX} material={frame} scale={[0.12, 2.35, 0.2]} position={[-0.78, 1.175, LIFT_Z + 0.04]} castShadow />
      <mesh geometry={BOX} material={frame} scale={[0.12, 2.35, 0.2]} position={[0.78, 1.175, LIFT_Z + 0.04]} castShadow />
      <mesh geometry={BOX} material={frame} scale={[1.68, 0.12, 0.2]} position={[0, 2.31, LIFT_Z + 0.04]} castShadow />
      {/* doors */}
      <mesh geometry={roundBox(0.72, 2.22, 0.05, 0.01)} material={steel} position={[-dx, 1.11, LIFT_Z + 0.1]} castShadow />
      <mesh geometry={roundBox(0.72, 2.22, 0.05, 0.01)} material={steel} position={[dx, 1.11, LIFT_Z + 0.1]} castShadow />
      {/* floor display and call buttons */}
      <mesh geometry={PLANE} position={[0, 2.6, LIFT_Z + 0.07]} scale={[0.6, 0.22, 1]}>
        <meshBasicMaterial map={LIFT_DISPLAY()} toneMapped={false} />
      </mesh>
      <group position={[1.05, 1.15, LIFT_Z + 0.07]}>
        <mesh geometry={roundBox(0.14, 0.3, 0.02, 0.01)} material={frame} />
        <mesh geometry={CYL} material={glow('#ffcf6a')} scale={[0.03, 0.01, 0.03]} position={[0, 0.06, 0.015]} rotation={[Math.PI / 2, 0, 0]} />
        <mesh geometry={CYL} material={mat('#d0d6dc', {metal: 0.8, rough: 0.2})} scale={[0.03, 0.01, 0.03]} position={[0, -0.06, 0.015]} rotation={[Math.PI / 2, 0, 0]} />
      </group>
      {/* the cab behind the doors */}
      <mesh geometry={BOX} material={cab} scale={[1.7, 2.4, 0.08]} position={[0, 1.2, LIFT_Z - 1.5]} receiveShadow />
      <mesh geometry={BOX} material={cab} scale={[0.08, 2.4, 1.5]} position={[-0.85, 1.2, LIFT_Z - 0.75]} receiveShadow />
      <mesh geometry={BOX} material={cab} scale={[0.08, 2.4, 1.5]} position={[0.85, 1.2, LIFT_Z - 0.75]} receiveShadow />
      <mesh geometry={BOX} material={mat('#8a7a66', {rough: 0.6})} scale={[1.7, 0.04, 1.5]} position={[0, 0.0, LIFT_Z - 0.75]} receiveShadow />
      <mesh geometry={BOX} material={glow('#fff2d6')} scale={[1.2, 0.02, 0.9]} position={[0, 2.38, LIFT_Z - 0.75]} />
      <pointLight position={[0, 2.1, LIFT_Z - 0.7]} intensity={5 * cabLight} distance={3.2} decay={1.6} color={'#ffe2b0'} />
      <SideWall x={-4.6} d={8} z={1.5} />
      <SideWall x={4.6} d={8} z={1.5} />
      <Plant pos={[-2.4, 0, LIFT_Z + 0.45]} s={1.2} />
      <Plant pos={[2.5, 0, LIFT_Z + 0.45]} s={1.1} />
    </group>
  );
};

// ------------------------------------------------------------------ 3. the printer corridor
export const PRINTER: V3 = [0, 0, -1.05];
export const HallSet: React.FC<{jam: boolean; led: boolean; flicker: number; shake: number}> = ({jam, led, flicker, shake}) => {
  const body = mat('#cfd5dc', {rough: 0.4});
  const grey = mat('#4a515b', {rough: 0.45});
  const dark = mat('#2a2f38', {rough: 0.5});
  const sx = shake * Math.sin(shake * 60) * 0.012;
  return (
    <group>
      <Env intensity={0.45} bg={'#dfe3e6'} />
      <hemisphereLight args={['#eef4ff', '#7a6a58', 0.9]} />
      <ambientLight intensity={0.22} />
      <Sun pos={[2.5, 6.5, 5]} intensity={2.0} />
      <pointLight position={[0, 2.7, 1.8]} intensity={6.5 * flicker} distance={10} decay={1.6} color={'#f4f8ff'} />
      <pointLight position={[0, 2.6, -0.2]} intensity={4.5 * flicker} distance={6} decay={1.6} color={'#f4f8ff'} />
      {jam && led ? <pointLight position={[-0.25, 1.15, -0.4]} intensity={3.5} distance={2.6} decay={1.8} color={'#ff3030'} /> : null}
      <Floor w={12} d={7} z={1.2} kind="carpet" />
      <mesh geometry={BOX} material={mat('#bfe0d6', {rough: 0.85})} scale={[12, 3.8, 0.12]} position={[0, 1.9, -1.7]} receiveShadow />
      <mesh geometry={BOX} material={mat('#9cc7ba', {rough: 0.85})} scale={[12, 1.0, 0.04]} position={[0, 0.5, -1.62]} receiveShadow />
      <mesh geometry={BOX} material={TRIM()} scale={[12, 0.04, 0.06]} position={[0, 1.0, -1.6]} />
      {/* ceiling fixtures */}
      {[-2.4, 0, 2.4].map((x) => (
        <mesh key={x} geometry={BOX} material={glow(flicker > 0.5 ? '#ffffff' : '#9aa3ad')} scale={[1.2, 0.03, 0.25]} position={[x, 3.3, 0.6]} />
      ))}
      {/* the printer */}
      <group position={[PRINTER[0] + sx, 0, PRINTER[2]]}>
        <mesh geometry={roundBox(1.15, 0.9, 0.78, 0.05)} material={body} position={[0, 0.45, 0]} castShadow receiveShadow />
        <mesh geometry={roundBox(1.1, 0.12, 0.72, 0.03)} material={grey} position={[0, 0.96, -0.02]} castShadow />
        <mesh geometry={roundBox(1.12, 0.1, 0.76, 0.03)} material={dark} position={[0, 0.06, 0]} />
        {/* paper mouth and output tray */}
        <mesh geometry={BOX} material={mat('#11151b')} scale={[0.8, 0.07, 0.02]} position={[0, 0.7, 0.39]} />
        <mesh geometry={roundBox(0.8, 0.03, 0.34, 0.01)} material={grey} position={[0, 0.6, 0.52]} rotation={[0.12, 0, 0]} castShadow />
        <mesh geometry={BOX} material={mat('#fafaf7', {rough: 0.8})} scale={[0.5, 0.04, 0.28]} position={[0, 0.63, 0.5]} />
        {/* drawers */}
        {[0.2, 0.36].map((y) => (
          <mesh key={y} geometry={BOX} material={mat('#cfd4da', {rough: 0.4})} scale={[1.0, 0.012, 0.01]} position={[0, y, 0.395]} />
        ))}
        {/* control panel */}
        <group position={[0.32, 0.92, 0.32]} rotation={[-0.5, 0, 0]}>
          <mesh geometry={roundBox(0.36, 0.18, 0.03, 0.01)} material={dark} />
          <mesh geometry={PLANE} position={[-0.03, 0, 0.017]} scale={[0.2, 0.11, 1]}>
            <meshBasicMaterial map={jam ? SCREEN_JAM() : SCREEN_OK()} toneMapped={false} />
          </mesh>
          <mesh geometry={SPHERE} material={glow(jam ? (led ? '#ff2a2a' : '#5a1010') : '#3ad06a')} scale={0.018} position={[0.13, 0.03, 0.02]} />
        </group>
      </group>
      <Plant pos={[2.6, 0, -1.25]} s={1.15} />
      {/* water cooler */}
      <group position={[-2.4, 0, -1.3]}>
        <mesh geometry={roundBox(0.38, 1.0, 0.36, 0.03)} material={mat('#f1f3f5', {rough: 0.4})} position={[0, 0.5, 0]} castShadow />
        <mesh geometry={CYL} material={mat('#8fd0ff', {rough: 0.05, transparent: true, opacity: 0.55})} scale={[0.15, 0.4, 0.15]} position={[0, 1.22, 0]} />
      </group>
    </group>
  );
};

// ------------------------------------------------------------------ 4. the break room
export const TABLE: V3 = [0, 0, -0.35];
export const BOX_POS: V3 = [0, 0.765, -0.35];
export const SWITCH: V3 = [2.12, 1.2, 1.32];
export const AI_CHAIR: V3 = [-2.15, 0, -1.75];
export const AI_CHAIR_ROT = 0.72;

export const DonutBox: React.FC<{lid: number; inside: boolean}> = ({lid, inside}) => {
  const pink = mat('#ff8fb5', {rough: 0.55});
  return (
    <group>
      <mesh geometry={roundBox(0.42, 0.1, 0.42, 0.012)} material={pink} position={[0, 0.05, 0]} castShadow receiveShadow />
      <mesh geometry={BOX} material={mat('#ffffff', {rough: 0.6})} scale={[0.425, 0.025, 0.425]} position={[0, 0.05, 0]} />
      {inside ? (
        <group position={[0, 0.114, 0]}>
          <mesh geometry={PLANE} rotation={[-Math.PI / 2, 0, 0]} scale={[0.39, 0.39, 1]}>
            <meshStandardMaterial color={'#f4e8d6'} roughness={0.9} />
          </mesh>
          {Array.from({length: 18}).map((_, i) => {
            const a = i * 2.39;
            const r = 0.09 + (i % 5) * 0.022;
            return <mesh key={i} geometry={SPHERE_LO} material={mat(i % 3 ? '#b8783a' : '#ff7aa8', {rough: 0.8})} scale={[0.0065, 0.004, 0.0065]} position={[Math.cos(a) * r, 0.004, Math.sin(a) * r]} />;
          })}
          <mesh geometry={PLANE} rotation={[-Math.PI / 2, 0, 0.15]} position={[0, 0.003, 0.01]} scale={[0.17, 0.17, 1]}>
            <meshStandardMaterial map={NOTE()} roughness={0.85} />
          </mesh>
        </group>
      ) : null}
      {/* lid hinged at the back edge */}
      <group position={[0, 0.116, -0.21]} rotation={[-1.95 * lid, 0, 0]}>
        <mesh geometry={roundBox(0.43, 0.02, 0.43, 0.008)} material={pink} position={[0, 0.01, 0.215]} castShadow />
        <mesh geometry={PLANE} rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.021, 0.215]} scale={[0.41, 0.41, 1]}>
          <meshStandardMaterial map={BOX_TOP()} roughness={0.6} />
        </mesh>
      </group>
    </group>
  );
};

export const BreakSet: React.FC<{lamp: number; glowAmt: number; lid: number; inside: boolean; frame: number}> = ({lamp, glowAmt, lid, inside, frame}) => {
  const wall = mat('#e8dccb', {rough: 0.85});
  const wood = mat('#8a5a3a', {rough: 0.45});
  const dark = 1 - lamp;
  return (
    <group>
      <Env intensity={0.08 + 0.37 * lamp} bg={new THREE.Color('#e8dccb').lerp(new THREE.Color('#0b0f19'), dark * 0.9).getStyle()} />
      <hemisphereLight args={[new THREE.Color('#eef4ff').lerp(new THREE.Color('#2a3a66'), dark).getStyle(), '#3a2a20', 0.18 + 0.7 * lamp]} />
      <ambientLight intensity={0.06 + 0.16 * lamp} />
      {/* cool light through the doorway, always on */}
      <pointLight position={[3.6, 2.0, 0.9]} intensity={6} distance={6} decay={1.6} color={'#cfdcff'} />
      {/* the pendant lamp over the table */}
      <pointLight position={[TABLE[0], 1.95, TABLE[2] + 0.1]} intensity={14 * lamp} distance={7} decay={1.5} color={'#ffd29a'} castShadow shadow-mapSize={[1024, 1024]} shadow-bias={-0.002} />
      <pointLight position={[0.6, 2.4, 2.4]} intensity={5 * lamp} distance={8} decay={1.6} color={'#fff1dc'} />
      {/* treasure glow from the closed box */}
      <pointLight position={[BOX_POS[0], BOX_POS[1] + 0.3, BOX_POS[2] + 0.2]} intensity={5 * glowAmt} distance={2.6} decay={1.8} color={'#ffcf6a'} />
      <Floor w={8} d={7} z={0.6} kind="wood" />
      <mesh geometry={BOX} material={wall} scale={[8, 3.8, 0.12]} position={[0, 1.9, -2.6]} receiveShadow />
      <mesh geometry={BOX} material={wall} scale={[0.12, 3.8, 7]} position={[-3.2, 1.9, 0.6]} receiveShadow />
      {/* right wall with the doorway (z 0.2..1.1) */}
      <mesh geometry={BOX} material={wall} scale={[0.12, 3.8, 2.8]} position={[2.3, 1.9, -1.2]} receiveShadow />
      <mesh geometry={BOX} material={wall} scale={[0.12, 3.8, 2.6]} position={[2.3, 1.9, 2.45]} receiveShadow />
      <mesh geometry={BOX} material={wall} scale={[0.12, 1.5, 1.0]} position={[2.3, 3.05, 0.65]} receiveShadow />
      <mesh geometry={BOX} material={mat('#6b4a33', {rough: 0.5})} scale={[0.14, 2.3, 0.06]} position={[2.3, 1.15, 0.13]} />
      <mesh geometry={BOX} material={mat('#6b4a33', {rough: 0.5})} scale={[0.14, 2.3, 0.06]} position={[2.3, 1.15, 1.17]} />
      {/* light switch beside the doorway */}
      <group position={SWITCH}>
        <mesh geometry={roundBox(0.02, 0.12, 0.08, 0.006)} material={mat('#f5f5f2', {rough: 0.4})} />
        <mesh geometry={BOX} material={mat('#dcdcd6')} scale={[0.02, 0.04, 0.025]} position={[-0.012, lamp > 0.5 ? 0.012 : -0.012, 0]} />
      </group>
      {/* counter, fridge, coffee machine, window with blinds */}
      <mesh geometry={roundBox(2.4, 0.9, 0.6, 0.02)} material={mat('#f2efe8', {rough: 0.5})} position={[0.2, 0.45, -2.25]} castShadow receiveShadow />
      <mesh geometry={BOX} material={mat('#b9a58c', {rough: 0.35})} scale={[2.44, 0.04, 0.64]} position={[0.2, 0.92, -2.25]} />
      <mesh geometry={roundBox(0.8, 1.9, 0.7, 0.04)} material={mat('#eef1f4', {rough: 0.3})} position={[1.75, 0.95, -2.2]} castShadow />
      <mesh geometry={BOX} material={mat('#9aa2ac', {metal: 0.6, rough: 0.3})} scale={[0.03, 0.5, 0.03]} position={[1.43, 1.25, -1.84]} />
      <group position={[-0.4, 0.94, -2.3]}>
        <mesh geometry={roundBox(0.32, 0.42, 0.3, 0.03)} material={mat('#23262d', {rough: 0.35})} position={[0, 0.21, 0]} castShadow />
        <mesh geometry={SPHERE_LO} material={glow(lamp > 0.5 ? '#ff7a2a' : '#401808')} scale={0.012} position={[0.1, 0.33, 0.16]} />
      </group>
      <group position={[-1.6, 1.75, -2.53]}>
        <mesh geometry={BOX} material={FRAME()} scale={[1.3, 1.0, 0.04]} />
        {Array.from({length: 9}).map((_, i) => (
          <mesh key={i} geometry={BOX} material={mat('#c9c3b4', {rough: 0.7})} scale={[1.22, 0.09, 0.02]} position={[0, -0.42 + i * 0.105, 0.03]} rotation={[0.5, 0, 0]} />
        ))}
      </group>
      {/* table and chairs */}
      <group position={TABLE}>
        <mesh geometry={CYL} material={wood} scale={[0.62, 0.05, 0.62]} position={[0, 0.74, 0]} castShadow receiveShadow />
        <mesh geometry={CYL} material={mat('#2a2f38', {rough: 0.4, metal: 0.4})} scale={[0.06, 0.72, 0.06]} position={[0, 0.37, 0]} castShadow />
        <mesh geometry={CYL} material={mat('#2a2f38', {rough: 0.4, metal: 0.4})} scale={[0.3, 0.03, 0.3]} position={[0, 0.015, 0]} />
      </group>
      <Chair pos={[-0.95, 0, -0.55]} rot={Math.PI / 2 + 0.2} color={'#b35b3a'} />
      <Chair pos={[0.1, 0, -1.3]} rot={0.1} color={'#b35b3a'} />
      <Chair pos={AI_CHAIR} rot={AI_CHAIR_ROT} color={'#3a4250'} />
      <group position={BOX_POS}>
        <DonutBox lid={lid} inside={inside} />
        {glowAmt > 0.01 ? (
          <>
            <mesh geometry={SPHERE} material={glow('#ffd27a', 0.3 * glowAmt)} scale={[0.36, 0.26, 0.36]} position={[0, 0.12, 0]} />
            <mesh geometry={SPHERE} material={glow('#fff0b8', 0.16 * glowAmt)} scale={[0.6, 0.45, 0.6]} position={[0, 0.14, 0]} />
            {Array.from({length: 6}).map((_, i) => {
              const a = i * 1.05 + frame * 0.03;
              const tw = 0.5 + 0.5 * Math.sin(frame * 0.25 + i * 2);
              return <mesh key={i} geometry={SPHERE_LO} material={glow('#fff3c4', Math.min(1, glowAmt * tw))} scale={0.02 + 0.014 * tw} position={[Math.cos(a) * 0.32, 0.24 + 0.12 * Math.sin(a * 2 + frame * 0.05), Math.sin(a) * 0.32]} />;
            })}
          </>
        ) : null}
      </group>
      {/* pendant lamp */}
      <group position={[TABLE[0], 0, TABLE[2]]}>
        <mesh geometry={CYL_LO} material={mat('#1a1a1a')} scale={[0.006, 1.6, 0.006]} position={[0, 3.0, 0]} />
        <mesh geometry={new THREE.ConeGeometry(0.28, 0.24, 32, 1, true)} material={mat('#2f6f62', {rough: 0.45, side: THREE.DoubleSide})} position={[0, 2.12, 0]} castShadow />
        <mesh geometry={SPHERE} material={lamp > 0.05 ? glow('#fff1cf') : mat('#6b6252', {rough: 0.4})} scale={0.06} position={[0, 2.03, 0]} />
      </group>
      <Plant pos={[-2.7, 0, 1.9]} s={1.1} />
    </group>
  );
};
