// The modern corporate meeting room: wood floor, windows onto a city skyline, an exit
// door, the big presentation screen, two competition desks (warm light on Hank's,
// blue accents on the AI's), an executive desk for the ending, plants and lighting
// with moods (normal office day, suspense for the incident question, celebration).
import React, {useLayoutEffect, useMemo} from 'react';
import {useThree} from '@react-three/fiber';
import * as THREE from 'three';
import {RoomEnvironment} from 'three/examples/jsm/environments/RoomEnvironment.js';
import {BOX, capsule, CYL, CYL_LO, glow, mat, PLANE, roundBox, SPHERE, SPHERE_LO} from '../lib/geo';
import {AI_DESK, BACK_Z, DESK_TOP, DESK_W, EXEC_CHAIR_BACK, FRONT_Z, deskToWorld, EXEC_DESK, EXIT_POS, HANK_DESK, SCREEN_H, SCREEN_POS, SCREEN_W, Spot} from '../lib/layout';
import {companyLogo, drawScreen, lazy, exitSign, LaptopState, nameplate, ScreenState, skyline, useCanvasTexture, woodFloor} from '../lib/textures';
import {Laptop} from './Props';

export type Mood = {
  amb: number; // ambient/hemisphere
  sun: number; // window key light
  warm: number; // Hank's warm pool
  cool: number; // AI's blue pool
  screen: number; // glow from the big screen
  suspense: number; // 0..1 dark, cool, red rim
  party: number; // 0..1 warm celebration
  spot: number; // spotlight on Hank (suspense)
};

export const MOOD_DAY: Mood = {amb: 1, sun: 1, warm: 1, cool: 1, screen: 0.6, suspense: 0, party: 0, spot: 0};

const FLOOR = lazy(woodFloor);
const SKY = lazy(skyline);
const EXIT = lazy(exitSign);
const LOGO = lazy(companyLogo);
const PLATE = lazy(nameplate);
const DEPTH = FRONT_Z - BACK_Z;
const MID_Z = (FRONT_Z + BACK_Z) / 2;

const Environment: React.FC<{intensity: number}> = ({intensity}) => {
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
  return null;
};

const Plant: React.FC<{pos: [number, number, number]; s?: number}> = ({pos, s = 1}) => {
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
          <mesh
            key={i}
            geometry={SPHERE_LO}
            material={i % 2 ? leaf : leaf2}
            scale={[0.07, 0.24, 0.025]}
            position={[Math.cos(a) * 0.13, h, Math.sin(a) * 0.13]}
            rotation={[Math.sin(a) * 0.6, a, Math.cos(a) * 0.6]}
            castShadow
          />
        );
      })}
    </group>
  );
};

const Chair: React.FC<{spot: Spot; back?: number; color?: string; recline?: number}> = ({spot, back = -0.55, color = '#2b2f37', recline = 0}) => {
  const p = deskToWorld(spot, [0, 0, back]);
  const fabric = mat(color, {rough: 0.75});
  const metal = mat('#8d939c', {rough: 0.3, metal: 0.8});
  return (
    <group position={p} rotation={[0, spot.rot, 0]}>
      {Array.from({length: 5}).map((_, i) => (
        <group key={i} rotation={[0, (i / 5) * Math.PI * 2, 0]}>
          <mesh geometry={BOX} material={metal} scale={[0.04, 0.03, 0.3]} position={[0, 0.07, 0.15]} castShadow />
          <mesh geometry={SPHERE_LO} material={mat('#1b1d22')} scale={0.03} position={[0, 0.03, 0.29]} />
        </group>
      ))}
      <mesh geometry={CYL_LO} material={metal} scale={[0.03, 0.34, 0.03]} position={[0, 0.25, 0]} />
      <mesh geometry={roundBox(0.5, 0.08, 0.48, 0.035)} material={fabric} position={[0, 0.46, 0]} castShadow receiveShadow />
      <group position={[0, 0.48, -0.22]} rotation={[-0.08 - recline, 0, 0]}>
        <mesh geometry={roundBox(0.46, 0.56, 0.07, 0.035)} material={fabric} position={[0, 0.36, -0.02]} castShadow />
        <mesh geometry={BOX} material={metal} scale={[0.05, 0.12, 0.03]} position={[0, 0.04, -0.03]} />
      </group>
    </group>
  );
};

const Desk: React.FC<{spot: Spot; accent: 'warm' | 'blue'; laptop: LaptopState; laptopOpen?: number; children?: React.ReactNode}> = ({
  spot,
  accent,
  laptop,
  laptopOpen = 1,
  children,
}) => {
  const top = mat('#f3f1ec', {rough: 0.35});
  const panel = mat(accent === 'blue' ? '#e8edf3' : '#efe6d8', {rough: 0.5});
  const leg = mat('#30343c', {rough: 0.4, metal: 0.5});
  return (
    <group position={spot.pos} rotation={[0, spot.rot, 0]}>
      <mesh geometry={roundBox(DESK_W, 0.05, 0.78, 0.02)} material={top} position={[0, DESK_TOP - 0.025, 0]} castShadow receiveShadow />
      <mesh geometry={roundBox(DESK_W - 0.06, 0.58, 0.04, 0.015)} material={panel} position={[0, 0.43, 0.34]} castShadow receiveShadow />
      {[-(DESK_W / 2 - 0.05), DESK_W / 2 - 0.05].map((x) => (
        <mesh key={x} geometry={BOX} material={leg} scale={[0.05, DESK_TOP - 0.05, 0.7]} position={[x, (DESK_TOP - 0.05) / 2, 0]} castShadow />
      ))}
      {accent === 'blue' ? (
        <>
          <mesh geometry={BOX} material={glow('#3ab8ff')} scale={[DESK_W - 0.1, 0.018, 0.01]} position={[0, 0.17, 0.362]} />
          <mesh geometry={BOX} material={glow('#3ab8ff')} scale={[DESK_W - 0.1, 0.012, 0.01]} position={[0, DESK_TOP - 0.06, 0.39]} />
        </>
      ) : (
        <group position={[0.48, DESK_TOP, 0.1]}>
          {/* warm desk lamp */}
          <mesh geometry={CYL} material={mat('#2e2a26', {rough: 0.4, metal: 0.4})} scale={[0.07, 0.02, 0.07]} position={[0, 0.01, 0]} castShadow />
          <mesh geometry={CYL_LO} material={mat('#2e2a26', {rough: 0.4, metal: 0.4})} scale={[0.01, 0.36, 0.01]} position={[0, 0.19, 0]} rotation={[0, 0, 0.15]} />
          <mesh geometry={new THREE.ConeGeometry(0.08, 0.1, 24, 1, true)} material={mat('#e6a23c', {rough: 0.5, side: THREE.DoubleSide})} position={[0.05, 0.38, 0.02]} rotation={[0.3, 0, -0.5]} />
          <mesh geometry={SPHERE_LO} material={glow('#ffe2a8')} scale={0.03} position={[0.06, 0.35, 0.03]} />
        </group>
      )}
      {/* laptop faces the person sitting behind the desk (-z side) */}
      <group position={[0.05, DESK_TOP, -0.06]} rotation={[0, Math.PI, 0]}>
        <Laptop state={laptop} open={laptopOpen} logo={accent === 'blue' ? '#5cc8ff' : '#ffd8a0'} />
      </group>
      {children}
    </group>
  );
};

const ExecDesk: React.FC = () => {
  const wood = mat('#5a3b26', {rough: 0.45});
  const dark = mat('#3d281a', {rough: 0.5});
  return (
    <group position={EXEC_DESK.pos} rotation={[0, EXEC_DESK.rot, 0]}>
      <mesh geometry={roundBox(1.9, 0.07, 0.95, 0.025)} material={wood} position={[0, DESK_TOP + 0.005, 0]} castShadow receiveShadow />
      <mesh geometry={roundBox(1.84, 0.68, 0.05, 0.02)} material={dark} position={[0, 0.39, 0.42]} castShadow receiveShadow />
      {[-0.88, 0.88].map((x) => (
        <mesh key={x} geometry={roundBox(0.08, 0.72, 0.88, 0.02)} material={dark} position={[x, 0.36, 0]} castShadow />
      ))}
      {/* nameplate */}
      <group position={[0, DESK_TOP + 0.07, 0.36]} rotation={[-0.35, 0, 0]}>
        <mesh geometry={BOX} material={mat('#1b1b1b', {rough: 0.3})} scale={[0.5, 0.1, 0.03]} />
        <mesh geometry={PLANE} position={[0, 0, 0.0155]} scale={[0.48, 0.094, 1]}>
          <meshStandardMaterial map={PLATE()} roughness={0.3} metalness={0.2} />
        </mesh>
      </group>
    </group>
  );
};

const ExecChair: React.FC<{recline: number}> = ({recline}) => {
  const p = deskToWorld(EXEC_DESK, [0, 0, EXEC_CHAIR_BACK]);
  const leather = mat('#5b2e1d', {rough: 0.35, clearcoat: 0.4});
  const metal = mat('#9aa1aa', {rough: 0.25, metal: 0.9});
  return (
    <group position={p}>
      {Array.from({length: 5}).map((_, i) => (
        <group key={i} rotation={[0, (i / 5) * Math.PI * 2, 0]}>
          <mesh geometry={BOX} material={metal} scale={[0.05, 0.035, 0.34]} position={[0, 0.07, 0.17]} castShadow />
          <mesh geometry={SPHERE_LO} material={mat('#1b1d22')} scale={0.035} position={[0, 0.035, 0.33]} />
        </group>
      ))}
      <mesh geometry={CYL_LO} material={metal} scale={[0.035, 0.46, 0.035]} position={[0, 0.3, 0]} />
      <mesh geometry={roundBox(0.62, 0.12, 0.6, 0.05)} material={leather} position={[0, 0.58, 0]} castShadow receiveShadow />
      {[-0.32, 0.32].map((x) => (
        <mesh key={x} geometry={roundBox(0.07, 0.07, 0.46, 0.03)} material={leather} position={[x, 0.78, -0.02]} castShadow />
      ))}
      <group position={[0, 0.62, -0.28]} rotation={[-0.15 - recline, 0, 0]}>
        <mesh geometry={roundBox(0.6, 0.95, 0.12, 0.06)} material={leather} position={[0, 0.5, -0.03]} castShadow />
        {[0.25, 0.5, 0.75].map((y) => (
          <mesh key={y} geometry={BOX} material={mat('#4a2416', {rough: 0.5})} scale={[0.5, 0.01, 0.01]} position={[0, y, 0.035]} />
        ))}
      </group>
    </group>
  );
};

const Room: React.FC<{dim: number}> = ({dim}) => {
  const skyTint = new THREE.Color('#ffffff').lerp(new THREE.Color('#26304d'), dim).getStyle();
  const panel = glow(new THREE.Color('#fffaf0').lerp(new THREE.Color('#2a2f3a'), dim).getStyle());
  const wall = mat('#e9e5de', {rough: 0.85});
  const wallDark = mat('#d6d0c6', {rough: 0.85});
  const trim = mat('#f6f4f0', {rough: 0.6});
  const frame = mat('#2b2f36', {rough: 0.35, metal: 0.6});
  return (
    <group>
      {/* floor */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, MID_Z]} receiveShadow>
        <planeGeometry args={[13, DEPTH]} />
        <meshStandardMaterial map={FLOOR()} roughness={0.42} metalness={0.02} />
      </mesh>
      {/* rug under the competition area */}
      <mesh geometry={roundBox(5.4, 0.01, 3.4, 0.005)} material={mat('#3b4a63', {rough: 0.95})} position={[0, 0.005, 0.1]} receiveShadow />
      <mesh geometry={roundBox(5.1, 0.012, 3.1, 0.005)} material={mat('#46597a', {rough: 0.95})} position={[0, 0.006, 0.1]} receiveShadow />
      {/* back wall */}
      <mesh geometry={BOX} material={wall} scale={[13, 3.8, 0.1]} position={[0, 1.9, BACK_Z - 0.05]} receiveShadow />
      <mesh geometry={BOX} material={wallDark} scale={[13, 1.0, 0.04]} position={[0, 0.5, BACK_Z + 0.02]} receiveShadow />
      <mesh geometry={BOX} material={trim} scale={[13, 0.04, 0.06]} position={[0, 1.0, BACK_Z + 0.04]} />
      {/* left wall with exit door */}
      <mesh geometry={BOX} material={wall} scale={[0.1, 3.8, DEPTH]} position={[-6.05, 1.9, MID_Z]} receiveShadow />
      <mesh geometry={BOX} material={wallDark} scale={[0.04, 1.0, DEPTH]} position={[-5.98, 0.5, MID_Z]} receiveShadow />
      <group position={EXIT_POS}>
        <mesh geometry={BOX} material={mat('#6b4a33', {rough: 0.5})} scale={[0.06, 2.25, 1.05]} position={[0.03, 1.125, 0]} castShadow />
        <mesh geometry={BOX} material={frame} scale={[0.08, 2.35, 0.08]} position={[0.04, 1.175, 0.56]} />
        <mesh geometry={BOX} material={frame} scale={[0.08, 2.35, 0.08]} position={[0.04, 1.175, -0.56]} />
        <mesh geometry={BOX} material={frame} scale={[0.08, 0.08, 1.2]} position={[0.04, 2.33, 0]} />
        <mesh geometry={capsule(0.015, 0.2)} material={mat('#c9ced6', {metal: 0.9, rough: 0.2})} position={[0.09, 1.05, -0.35]} rotation={[0, 0, Math.PI / 2]} />
        <mesh geometry={PLANE} position={[0.08, 2.62, 0]} rotation={[0, Math.PI / 2, 0]} scale={[0.5, 0.19, 1]}>
          <meshBasicMaterial map={EXIT()} toneMapped={false} />
        </mesh>
      </group>
      {/* right wall: big windows onto the skyline */}
      <mesh geometry={BOX} material={wall} scale={[0.1, 0.7, DEPTH]} position={[6.05, 0.35, MID_Z]} receiveShadow />
      <mesh geometry={BOX} material={wall} scale={[0.1, 0.6, DEPTH]} position={[6.05, 3.5, MID_Z]} />
      <mesh geometry={PLANE} position={[6.8, 1.9, MID_Z]} rotation={[0, -Math.PI / 2, 0]} scale={[16, 7, 1]}>
        <meshBasicMaterial map={SKY()} color={skyTint} toneMapped={false} />
      </mesh>
      {[-3.6, -1.6, 0.4, 2.4].map((z) => (
        <mesh key={z} geometry={BOX} material={frame} scale={[0.08, 2.5, 0.08]} position={[6.0, 1.95, z]} castShadow />
      ))}
      <mesh geometry={BOX} material={frame} scale={[0.08, 0.06, DEPTH]} position={[6.0, 0.72, MID_Z]} />
      <mesh geometry={BOX} material={frame} scale={[0.08, 0.06, DEPTH]} position={[6.0, 3.18, MID_Z]} />
      <mesh geometry={BOX} material={frame} scale={[0.06, 0.03, DEPTH]} position={[6.0, 2.2, MID_Z]} />
      {/* front wall: windows too (background for shots of the contestants) */}
      <mesh geometry={BOX} material={wall} scale={[13, 0.7, 0.1]} position={[0, 0.35, FRONT_Z + 0.05]} receiveShadow />
      <mesh geometry={BOX} material={wall} scale={[13, 0.6, 0.1]} position={[0, 3.5, FRONT_Z + 0.05]} />
      <mesh geometry={PLANE} position={[-1.5, 1.9, FRONT_Z + 0.8]} rotation={[0, Math.PI, 0]} scale={[18, 7, 1]}>
        <meshBasicMaterial map={SKY()} color={skyTint} toneMapped={false} />
      </mesh>
      {[-4.5, -2.25, 0, 2.25, 4.5].map((x) => (
        <mesh key={x} geometry={BOX} material={frame} scale={[0.08, 2.5, 0.08]} position={[x, 1.95, FRONT_Z]} castShadow />
      ))}
      <mesh geometry={BOX} material={frame} scale={[13, 0.06, 0.08]} position={[0, 0.72, FRONT_Z]} />
      <mesh geometry={BOX} material={frame} scale={[13, 0.06, 0.08]} position={[0, 3.18, FRONT_Z]} />
      <mesh geometry={BOX} material={frame} scale={[13, 0.03, 0.06]} position={[0, 2.2, FRONT_Z]} />
      {/* ceiling with light panels */}
      <mesh geometry={BOX} material={mat('#f4f3f0', {rough: 0.9})} scale={[13, 0.1, DEPTH]} position={[0, 3.85, MID_Z]} />
      {[-3, 0, 3].map((x) =>
        [-3, -0.6, 1.8].map((z) => <mesh key={`${x}_${z}`} geometry={BOX} material={panel} scale={[1.2, 0.02, 0.6]} position={[x, 3.79, z]} />),
      )}
      {/* company logo on the back wall */}
      <mesh geometry={PLANE} position={[-3.6, 2.55, BACK_Z + 0.01]} scale={[1.6, 0.4, 1]}>
        <meshStandardMaterial map={LOGO()} transparent roughness={0.6} />
      </mesh>
      {/* credenza and shelf */}
      <mesh geometry={roundBox(2.6, 0.62, 0.48, 0.02)} material={mat('#6f4e37', {rough: 0.5})} position={[3.6, 0.31, BACK_Z + 0.26]} castShadow receiveShadow />
      <mesh geometry={BOX} material={mat('#e7c58a', {rough: 0.4})} scale={[2.5, 0.01, 0.42]} position={[3.6, 0.625, BACK_Z + 0.26]} />
      {[2.6, 3.0, 3.4].map((x, i) => (
        <mesh key={x} geometry={roundBox(0.06, 0.28 + i * 0.03, 0.2, 0.01)} material={mat(['#2f6fe0', '#b3242b', '#e6a23c'][i], {rough: 0.6})} position={[x, 0.77 + i * 0.015, BACK_Z + 0.26]} castShadow />
      ))}
      <mesh geometry={SPHERE} material={mat('#c9ced6', {rough: 0.2, metal: 0.9})} scale={0.09} position={[4.4, 0.72, BACK_Z + 0.26]} castShadow />
      <mesh geometry={roundBox(2.6, 0.62, 0.48, 0.02)} material={mat('#6f4e37', {rough: 0.5})} position={[-3.6, 0.31, BACK_Z + 0.26]} castShadow receiveShadow />
      <Plant pos={[-5.3, 0, -3.9]} s={1.25} />
      <Plant pos={[5.35, 0, -3.9]} s={1.3} />
      <Plant pos={[5.3, 0, 3.7]} s={1.1} />
      <Plant pos={[-5.3, 0, 3.7]} s={1.2} />
      <Plant pos={[-2.4, 0.62, BACK_Z + 0.26]} s={0.55} />
    </group>
  );
};

const BigScreen: React.FC<{state: ScreenState}> = ({state}) => {
  const tex = useCanvasTexture(1280, 720, (g) => drawScreen(g, state), `${state.mode}_${state.t.toFixed(3)}_${(state.p ?? 0).toFixed(3)}_${(state.flash ?? 0).toFixed(2)}`);
  return (
    <group position={SCREEN_POS}>
      <mesh geometry={roundBox(SCREEN_W + 0.14, SCREEN_H + 0.14, 0.08, 0.03)} material={mat('#16191f', {rough: 0.3, metal: 0.5})} castShadow />
      <mesh geometry={PLANE} position={[0, 0, 0.042]} scale={[SCREEN_W, SCREEN_H, 1]}>
        <meshBasicMaterial map={tex} toneMapped={false} />
      </mesh>
    </group>
  );
};

const Lights: React.FC<{mood: Mood}> = ({mood}) => {
  const sus = mood.suspense;
  const party = mood.party;
  const sunColor = new THREE.Color('#fff3e0').lerp(new THREE.Color('#7f9cff'), sus * 0.6);
  return (
    <>
      <hemisphereLight args={[new THREE.Color('#eef4ff').lerp(new THREE.Color('#3a4f8a'), sus), new THREE.Color('#8a7058').lerp(new THREE.Color('#1b1420'), sus), 1.0 * mood.amb]} />
      <ambientLight intensity={0.25 * mood.amb} color={'#ffffff'} />
      <directionalLight
        position={[5.5, 6.5, 4]}
        intensity={2.6 * mood.sun}
        color={sunColor}
        castShadow
        shadow-mapSize={[2048, 2048]}
        shadow-bias={-0.0004}
        shadow-normalBias={0.02}
        shadow-camera-left={-6}
        shadow-camera-right={6}
        shadow-camera-top={6}
        shadow-camera-bottom={-6}
        shadow-camera-near={1}
        shadow-camera-far={25}
      />
      {/* ceiling fill */}
      <pointLight position={[0, 3.5, 1.5]} intensity={6 * mood.amb * (1 - 0.6 * sus)} distance={12} decay={1.6} color={'#fff8ee'} />
      <pointLight position={[0, 3.5, -2.5]} intensity={5 * mood.amb * (1 - 0.6 * sus)} distance={12} decay={1.6} color={'#fff8ee'} />
      {/* Hank's warm pool and the AI's cool pool */}
      <pointLight position={[HANK_DESK.pos[0] - 0.3, 2.3, HANK_DESK.pos[2] + 0.4]} intensity={5.5 * mood.warm} distance={5} decay={1.7} color={'#ffbe7a'} />
      <pointLight position={[AI_DESK.pos[0] + 0.3, 2.3, AI_DESK.pos[2] + 0.4]} intensity={6 * mood.cool} distance={5} decay={1.7} color={'#5aa8ff'} />
      {/* screen glow */}
      <pointLight position={[SCREEN_POS[0], SCREEN_POS[1], SCREEN_POS[2] + 0.8]} intensity={4 * mood.screen} distance={6} decay={1.8} color={sus > 0.5 ? '#ff5a5a' : '#7fb2ff'} />
      {/* suspense: cold rim from the front-left, spotlight on Hank */}
      {sus > 0.01 ? (
        <>
          <pointLight position={[-4, 2.5, 3]} intensity={6 * sus} distance={10} decay={1.5} color={'#4a6dff'} />
          <spotLight position={[0, 4.5, 3.5]} angle={0.45} penumbra={0.6} intensity={30 * mood.spot} distance={14} decay={1.4} color={'#fff1d6'} />
        </>
      ) : null}
      {party > 0.01 ? <pointLight position={[0, 3.2, 0.5]} intensity={8 * party} distance={10} decay={1.4} color={'#ffd27a'} /> : null}
    </>
  );
};

export type OfficeProps = {
  frame: number;
  mood: Mood;
  screen: ScreenState;
  hankLaptop: LaptopState;
  aiLaptop: LaptopState;
  layout: 'competition' | 'exec';
  hankDeskExtras?: React.ReactNode; // desk-local children (report, calculator...)
  aiDeskExtras?: React.ReactNode;
  execRecline?: number;
  hankChairBack?: number;
};

export const Office: React.FC<OfficeProps> = ({mood, screen, hankLaptop, aiLaptop, layout, hankDeskExtras, aiDeskExtras, execRecline = 0, hankChairBack = -0.55}) => {
  const bg = new THREE.Color('#e9e5de').lerp(new THREE.Color('#0d1220'), mood.suspense * 0.8);
  return (
    <>
      <Environment intensity={0.45 * (0.15 + 0.85 * mood.amb) * (1 - 0.5 * mood.suspense)} />
      <color attach="background" args={[bg.getStyle()]} />
      {mood.suspense > 0.05 ? <fog attach="fog" args={['#0a0f1e', 6, 18 - 6 * mood.suspense]} /> : null}
      <Lights mood={mood} />
      <Room dim={Math.max(mood.suspense * 0.9, (1 - mood.amb) * 0.6)} />
      <BigScreen state={screen} />
      {layout === 'competition' ? (
        <>
          <Desk spot={HANK_DESK} accent="warm" laptop={hankLaptop}>
            {hankDeskExtras}
          </Desk>
          <Desk spot={AI_DESK} accent="blue" laptop={aiLaptop}>
            {aiDeskExtras}
          </Desk>
          <Chair spot={HANK_DESK} back={hankChairBack} />
          <Chair spot={AI_DESK} color="#2a3442" />
        </>
      ) : (
        <>
          <ExecDesk />
          <ExecChair recline={execRecline} />
        </>
      )}
    </>
  );
};
