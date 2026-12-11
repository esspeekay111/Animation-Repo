// Cartoon human used for Hank and the Evaluator. Built from smooth primitives into a
// joint hierarchy driven by a Pose, with an expressive face driven by a Face.
import React, {useMemo} from 'react';
import * as THREE from 'three';
import {BOX, capsule, CYL, glow, mat, roundBox, SPHERE, torus} from '../lib/geo';
import {Face, Pose} from '../lib/rig';

export type HumanLook = {
  skin: string;
  hair: string;
  hairStyle: 'hank' | 'exec' | 'bob';
  temples?: string; // grey temples for the Evaluator
  iris: string;
  outfit: 'shirt' | 'suit';
  top: string; // shirt or jacket colour
  shirt?: string; // inner shirt (suit)
  tie?: string;
  pants: string;
  shoes: string;
  belly: number; // torso width scale
  browThick: number;
};

export const HANK_LOOK: HumanLook = {
  skin: '#f2c29b',
  hair: '#4a2e1c',
  hairStyle: 'hank',
  iris: '#6b4226',
  outfit: 'shirt',
  top: '#3f9b4b',
  pants: '#2a2e3b',
  shoes: '#3b2a20',
  belly: 1,
  browThick: 1,
};

export const EVAL_LOOK: HumanLook = {
  skin: '#e9b48e',
  hair: '#2f2f33',
  hairStyle: 'exec',
  temples: '#9a9aa0',
  iris: '#3c3328',
  outfit: 'suit',
  top: '#1d2944',
  shirt: '#f4f4f2',
  tie: '#b3242b',
  pants: '#1b2540',
  shoes: '#141414',
  belly: 1.12,
  browThick: 1.35,
};

// The coworker who whispers the rumour (purple cardigan, dark bob).
export const COWORKER_LOOK: HumanLook = {
  skin: '#e8b38f',
  hair: '#2b1d18',
  hairStyle: 'bob',
  iris: '#4b3a2a',
  outfit: 'shirt',
  top: '#8a5fb5',
  pants: '#3b3f52',
  shoes: '#26222a',
  belly: 0.94,
  browThick: 0.8,
};
// Two coworkers in the elevator.
export const CROWD_A: HumanLook = {
  skin: '#f0c6a4', hair: '#c99a4a', hairStyle: 'bob', iris: '#3d5a7a', outfit: 'shirt', top: '#d8c3a0',
  pants: '#4a4f60', shoes: '#3a2b22', belly: 0.95, browThick: 0.8,
};
export const CROWD_B: HumanLook = {
  skin: '#a66e4e', hair: '#1d1a1a', hairStyle: 'exec', iris: '#2b1d14', outfit: 'suit', top: '#24365e',
  shirt: '#f2f2f2', tie: '#2f7fd1', pants: '#1f2a44', shoes: '#141414', belly: 1.04, browThick: 1.2,
};

const HAIR_CAP = new THREE.SphereGeometry(1, 40, 20, 0, Math.PI * 2, 0, Math.PI * 0.56);

type Props = {
  look: HumanLook;
  pose: Pose;
  face: Face;
  frame: number;
  holdR?: React.ReactNode;
  holdL?: React.ReactNode;
  visible?: boolean;
};

const Limb: React.FC<{r: number; len: number; m: THREE.Material}> = ({r, len, m}) => (
  <mesh geometry={capsule(r, len)} material={m} position={[0, -len / 2 + r * 0.6, 0]} castShadow />
);

const Hand: React.FC<{skin: THREE.Material; fist: number; point: number; side: 1 | -1; children?: React.ReactNode}> = ({
  skin,
  fist,
  point,
  side,
  children,
}) => {
  const fingerLen = 0.07 * (1 - 0.55 * fist);
  return (
    <group>
      {/* palm */}
      <mesh geometry={SPHERE} material={skin} scale={[0.046, 0.058, 0.03]} position={[0, -0.05, 0.004]} castShadow />
      {/* fingers (mitten) */}
      <mesh
        geometry={capsule(0.022, fingerLen + 0.03)}
        material={skin}
        position={[0, -0.1 + fist * 0.035, 0.012 + fist * 0.02]}
        rotation={[-fist * 1.4, 0, 0]}
        scale={[1.7, 1, 1]}
        castShadow
      />
      {/* index finger for pointing */}
      {point > 0.05 ? (
        <mesh geometry={capsule(0.011, 0.075)} material={skin} position={[side * 0.018, -0.115, 0.02]} rotation={[-0.15, 0, 0]} castShadow />
      ) : null}
      {/* thumb */}
      <mesh geometry={capsule(0.013, 0.05)} material={skin} position={[side * -0.04, -0.055, 0.022]} rotation={[0.4, 0, side * -0.7]} castShadow />
      <group position={[0, -0.09, 0.03]}>{children}</group>
    </group>
  );
};

const Eye: React.FC<{x: number; face: Face; iris: THREE.Material}> = ({x, face, iris}) => {
  const open = Math.max(0.06, 1 - 0.94 * face.blink - 0.42 * face.squint);
  const wide = 1 + 0.18 * face.wide;
  const R = 0.041;
  const lx = THREE.MathUtils.clamp(face.lookX, -1, 1) * 0.42;
  const ly = THREE.MathUtils.clamp(face.lookY, -1, 1) * 0.32;
  const dz = Math.sqrt(Math.max(0, 1 - lx * lx - ly * ly));
  const irisScale = 1 - 0.28 * face.wide; // shocked = small pupils
  return (
    <group position={[x, 0.024, 0.112]} scale={[wide, open * wide, wide]}>
      <mesh geometry={SPHERE} material={mat('#ffffff', {rough: 0.35})} scale={[R, R * 1.08, R * 0.82]} />
      <group position={[lx * R * 0.86, ly * R * 0.9, dz * R * 0.7]} rotation={[-ly * 0.8, lx * 0.8, 0]} scale={irisScale}>
        <mesh geometry={SPHERE} material={iris} scale={[0.0215, 0.0235, 0.007]} />
        <mesh geometry={SPHERE} material={mat('#0c0c0e', {rough: 0.25})} scale={[0.0115, 0.0125, 0.006]} position={[0, 0, 0.003]} />
        <mesh geometry={SPHERE} material={glow('#ffffff')} scale={0.0042} position={[0.007, 0.009, 0.007]} />
      </group>
    </group>
  );
};

const Mouth: React.FC<{face: Face; dark: THREE.Material; lip: THREE.Material}> = ({face, dark, lip}) => {
  const open = THREE.MathUtils.clamp(face.mouth, 0, 1);
  const oh = face.oh;
  const w = 0.05 * (1 - 0.45 * oh) * (1 + 0.15 * Math.max(0, face.smile));
  const h = 0.004 + 0.042 * open + 0.02 * oh;
  const showInside = open > 0.04 || oh > 0.1;
  const curve = face.smile;
  return (
    <group position={[0, -0.078, 0.128]} rotation={[0.5, 0, 0]}>
      {showInside ? (
        <group position={[0, curve * 0.006 - h * 0.25, 0]}>
          <mesh geometry={SPHERE} material={dark} scale={[w, h, 0.012]} />
          {open > 0.25 ? <mesh geometry={BOX} material={mat('#ffffff', {rough: 0.3})} scale={[w * 1.25, 0.008, 0.006]} position={[0, h * 0.68, 0.006]} /> : null}
          {open > 0.3 ? <mesh geometry={SPHERE} material={mat('#d9606a')} scale={[w * 0.6, h * 0.35, 0.008]} position={[0, -h * 0.55, 0.005]} /> : null}
        </group>
      ) : null}
      {/* lip line: smile arc (curve > 0) or frown (curve < 0) */}
      {open < 0.2 && oh < 0.2 ? (
        <mesh
          geometry={torus(0.042, 0.0045, 2.1)}
          material={lip}
          rotation={[0, 0, curve >= 0 ? Math.PI + (Math.PI - 2.1) / 2 : (Math.PI - 2.1) / 2]}
          position={[0, curve >= 0 ? 0.042 * Math.max(0.15, Math.abs(curve)) - 0.004 : -0.042 * Math.max(0.15, Math.abs(curve)) + 0.004, 0.004]}
          scale={[1, Math.max(0.15, Math.abs(curve)), 1]}
        />
      ) : null}
    </group>
  );
};

const Head: React.FC<{look: HumanLook; face: Face; frame: number}> = ({look, face, frame}) => {
  const skin = mat(look.skin, {rough: 0.6});
  const skinDark = mat(new THREE.Color(look.skin).multiplyScalar(0.9).getStyle(), {rough: 0.6});
  const hair = mat(look.hair, {rough: 0.75});
  const iris = mat(look.iris, {rough: 0.3});
  const browY = 0.088 + face.brow * 0.018 + face.wide * 0.012 - face.angry * 0.006;
  const browTilt = face.angry * 0.42 - Math.min(0, face.brow) * 0.35 * -1;
  const sweatPhase = (frame % 40) / 40;
  return (
    <group position={[0, 0.17, 0]}>
      <mesh geometry={SPHERE} material={skin} scale={[0.15, 0.158, 0.148]} castShadow />
      {/* ears */}
      <mesh geometry={SPHERE} material={skinDark} scale={[0.02, 0.042, 0.03]} position={[0.146, 0.0, -0.005]} castShadow />
      <mesh geometry={SPHERE} material={skinDark} scale={[0.02, 0.042, 0.03]} position={[-0.146, 0.0, -0.005]} castShadow />
      {/* nose */}
      <mesh geometry={SPHERE} material={skinDark} scale={[0.022, 0.02, 0.022]} position={[0, -0.028, 0.147]} />
      <Eye x={0.055} face={face} iris={iris} />
      <Eye x={-0.055} face={face} iris={iris} />
      {/* brows */}
      <mesh
        geometry={capsule(0.0085 * look.browThick, 0.058)}
        material={hair}
        position={[0.057, browY, 0.135]}
        rotation={[0, 0.35, Math.PI / 2 + browTilt]}
      />
      <mesh
        geometry={capsule(0.0085 * look.browThick, 0.058)}
        material={hair}
        position={[-0.057, browY, 0.135]}
        rotation={[0, -0.35, Math.PI / 2 - browTilt]}
      />
      <Mouth face={face} dark={mat('#4a1518', {rough: 0.6})} lip={mat('#7a3a33', {rough: 0.6})} />
      {/* cheeks blush when smiling big */}
      {face.smile > 0.6 ? (
        <>
          <mesh geometry={SPHERE} material={mat('#f09a8a', {transparent: true, opacity: 0.5})} scale={[0.022, 0.012, 0.006]} position={[0.085, -0.04, 0.12]} rotation={[0, 0.6, 0]} />
          <mesh geometry={SPHERE} material={mat('#f09a8a', {transparent: true, opacity: 0.5})} scale={[0.022, 0.012, 0.006]} position={[-0.085, -0.04, 0.12]} rotation={[0, -0.6, 0]} />
        </>
      ) : null}
      {/* hair */}
      {look.hairStyle === 'hank' ? (
        <group>
          <mesh geometry={HAIR_CAP} material={hair} scale={[0.158, 0.168, 0.158]} rotation={[-0.42, 0, 0]} position={[0, 0.006, -0.004]} castShadow />
          {/* fringe swept to the side */}
          <mesh geometry={SPHERE} material={hair} scale={[0.055, 0.03, 0.04]} position={[0.035, 0.122, 0.085]} rotation={[0.5, 0, 0.35]} castShadow />
          <mesh geometry={SPHERE} material={hair} scale={[0.05, 0.028, 0.04]} position={[-0.03, 0.128, 0.08]} rotation={[0.5, 0, 0.2]} castShadow />
          <mesh geometry={SPHERE} material={hair} scale={[0.045, 0.026, 0.036]} position={[0.085, 0.1, 0.07]} rotation={[0.4, 0.3, 0.6]} castShadow />
          <mesh geometry={SPHERE} material={hair} scale={[0.04, 0.03, 0.035]} position={[-0.08, 0.11, 0.06]} rotation={[0.4, -0.3, -0.2]} castShadow />
          {/* sideburns */}
          <mesh geometry={SPHERE} material={hair} scale={[0.012, 0.03, 0.02]} position={[0.142, 0.035, 0.03]} />
          <mesh geometry={SPHERE} material={hair} scale={[0.012, 0.03, 0.02]} position={[-0.142, 0.035, 0.03]} />
        </group>
      ) : look.hairStyle === 'bob' ? (
        <group>
          <mesh geometry={HAIR_CAP} material={hair} scale={[0.168, 0.176, 0.166]} rotation={[-0.38, 0, 0]} position={[0, 0.008, -0.006]} castShadow />
          {/* jaw-length sides and back */}
          <mesh geometry={SPHERE} material={hair} scale={[0.05, 0.13, 0.12]} position={[0.128, -0.03, -0.02]} castShadow />
          <mesh geometry={SPHERE} material={hair} scale={[0.05, 0.13, 0.12]} position={[-0.128, -0.03, -0.02]} castShadow />
          <mesh geometry={SPHERE} material={hair} scale={[0.15, 0.14, 0.07]} position={[0, -0.02, -0.1]} castShadow />
          {/* bangs */}
          <mesh geometry={SPHERE} material={hair} scale={[0.12, 0.035, 0.05]} position={[0, 0.112, 0.098]} rotation={[0.55, 0, 0]} castShadow />
        </group>
      ) : (
        <group>
          <mesh geometry={HAIR_CAP} material={hair} scale={[0.157, 0.162, 0.157]} rotation={[-0.5, 0, 0]} position={[0, 0.012, -0.006]} castShadow />
          {/* neat side-parted top */}
          <mesh geometry={SPHERE} material={hair} scale={[0.1, 0.035, 0.1]} position={[-0.01, 0.135, 0.01]} rotation={[0.15, 0, -0.08]} castShadow />
          <mesh geometry={SPHERE} material={hair} scale={[0.07, 0.028, 0.05]} position={[0.03, 0.125, 0.075]} rotation={[0.45, 0, -0.15]} castShadow />
          <mesh geometry={BOX} material={mat('#1a1a1c')} scale={[0.004, 0.004, 0.09]} position={[0.055, 0.162, 0.03]} rotation={[0.2, 0, -0.3]} />
          {look.temples ? (
            <>
              <mesh geometry={SPHERE} material={mat(look.temples, {rough: 0.8})} scale={[0.02, 0.04, 0.045]} position={[0.143, 0.045, 0.0]} />
              <mesh geometry={SPHERE} material={mat(look.temples, {rough: 0.8})} scale={[0.02, 0.04, 0.045]} position={[-0.143, 0.045, 0.0]} />
            </>
          ) : null}
        </group>
      )}
      {/* sweat */}
      {face.sweat > 0.05 ? (
        <>
          <mesh geometry={SPHERE} material={mat('#8fd3ff', {rough: 0.1, transparent: true, opacity: 0.9})} scale={[0.011, 0.017, 0.011]} position={[0.118, 0.07 - sweatPhase * 0.07, 0.085]} />
          <mesh geometry={SPHERE} material={mat('#8fd3ff', {rough: 0.1, transparent: true, opacity: 0.9})} scale={[0.009, 0.014, 0.009]} position={[-0.11, 0.09 - ((sweatPhase + 0.5) % 1) * 0.07, 0.095]} />
          {face.sweat > 0.6 ? (
            <mesh geometry={SPHERE} material={mat('#8fd3ff', {rough: 0.1, transparent: true, opacity: 0.9})} scale={[0.008, 0.013, 0.008]} position={[0.06, 0.13 - ((sweatPhase + 0.25) % 1) * 0.05, 0.12]} />
          ) : null}
        </>
      ) : null}
    </group>
  );
};

export const Humanoid: React.FC<Props> = ({look, pose, face, frame, holdL, holdR, visible = true}) => {
  const skin = mat(look.skin, {rough: 0.6});
  const top = mat(look.top, {rough: 0.72});
  const pants = mat(look.pants, {rough: 0.78});
  const shoes = mat(look.shoes, {rough: 0.45});
  const darkTop = useMemo(() => mat(new THREE.Color(look.top).multiplyScalar(0.78).getStyle(), {rough: 0.7}), [look.top]);
  const b = look.belly;

  const leg = (side: 1 | -1, hip: [number, number, number], knee: number, ank: number) => (
    <group position={[side * 0.095, -0.04, 0]} rotation={hip}>
      <Limb r={0.074} len={0.45} m={pants} />
      <group position={[0, -0.43, 0]} rotation={[knee, 0, 0]}>
        <Limb r={0.062} len={0.44} m={pants} />
        <group position={[0, -0.42, 0]} rotation={[ank, 0, 0]}>
          <mesh geometry={roundBox(0.1, 0.07, 0.24, 0.03)} material={shoes} position={[0, -0.02, 0.06]} castShadow />
        </group>
      </group>
    </group>
  );

  const arm = (side: 1 | -1, sh: [number, number, number], el: number, wr: [number, number, number], fist: number, point: number, hold?: React.ReactNode) => (
    <group position={[side * 0.19 * b, 0.25, 0]} rotation={sh}>
      <mesh geometry={SPHERE} material={top} scale={[0.064, 0.064, 0.064]} castShadow />
      <Limb r={0.058} len={0.31} m={top} />
      <group position={[0, -0.285, 0]} rotation={[el, 0, 0]}>
        <Limb r={0.051} len={0.28} m={top} />
        <mesh geometry={CYL} material={darkTop} scale={[0.052, 0.025, 0.052]} position={[0, -0.24, 0]} />
        <group position={[0, -0.265, 0]} rotation={wr}>
          <Hand skin={skin} fist={fist} point={point} side={side}>
            {hold}
          </Hand>
        </group>
      </group>
    </group>
  );

  return (
    <group position={pose.pos} rotation={[0, pose.rotY, 0]} visible={visible}>
      <group rotation={[pose.lean, 0, 0]}>
        {/* hips / trousers seat */}
        <mesh geometry={SPHERE} material={pants} scale={[0.185 * b, 0.12, 0.15 * b]} position={[0, -0.02, 0]} castShadow />
        {leg(1, pose.hipL, pose.kneeL, pose.ankL)}
        {leg(-1, pose.hipR, pose.kneeR, pose.ankR)}
        <group rotation={pose.spine}>
          {/* torso */}
          <mesh geometry={capsule(0.175, 0.6)} material={top} scale={[b, 1, 0.86 * b]} position={[0, 0.2, 0]} castShadow />
          {/* belt */}
          <mesh geometry={torus(0.162 * b, 0.018)} material={look.outfit === 'suit' ? pants : mat('#3a2617', {rough: 0.5})} rotation={[Math.PI / 2, 0, 0]} scale={[1, 0.86, 1]} position={[0, 0.02, 0]} />
          {look.outfit === 'shirt' ? (
            <group>
              <mesh geometry={BOX} material={darkTop} scale={[0.03, 0.34, 0.01]} position={[0, 0.22, 0.152 * b]} />
              {[0.33, 0.24, 0.15, 0.06].map((y) => (
                <mesh key={y} geometry={SPHERE} material={mat('#f5f5f0', {rough: 0.3})} scale={0.009} position={[0, y, 0.158 * b]} />
              ))}
              {/* pocket */}
              <mesh geometry={BOX} material={darkTop} scale={[0.07, 0.07, 0.008]} position={[0.085, 0.3, 0.145 * b]} rotation={[0, 0.25, 0]} />
            </group>
          ) : (
            <group>
              {/* white shirt V and tie */}
              <mesh geometry={BOX} material={mat(look.shirt ?? '#ffffff', {rough: 0.5})} scale={[0.11, 0.2, 0.01]} position={[0, 0.36, 0.148 * b]} />
              <mesh geometry={BOX} material={mat(look.tie ?? '#b3242b', {rough: 0.45})} scale={[0.04, 0.24, 0.012]} position={[0, 0.27, 0.156 * b]} />
              <mesh geometry={BOX} material={mat(look.tie ?? '#b3242b', {rough: 0.45})} scale={[0.05, 0.035, 0.016]} position={[0, 0.405, 0.152 * b]} />
              {/* lapels */}
              <mesh geometry={BOX} material={darkTop} scale={[0.05, 0.26, 0.012]} position={[0.07, 0.33, 0.15 * b]} rotation={[0, 0, 0.32]} />
              <mesh geometry={BOX} material={darkTop} scale={[0.05, 0.26, 0.012]} position={[-0.07, 0.33, 0.15 * b]} rotation={[0, 0, -0.32]} />
              {[0.16, 0.06].map((y) => (
                <mesh key={y} geometry={SPHERE} material={mat('#0e1220', {rough: 0.3})} scale={0.01} position={[0.03, y, 0.155 * b]} />
              ))}
              <mesh geometry={BOX} material={glow('#ffffff')} scale={[0.04, 0.012, 0.004]} position={[0.1, 0.33, 0.143 * b]} rotation={[0, 0.25, 0]} />
            </group>
          )}
          <group position={[0, 0.22, 0]} rotation={pose.chest}>
            {arm(1, pose.shL, pose.elL, pose.wrL, pose.fistL, pose.pointL, holdL)}
            {arm(-1, pose.shR, pose.elR, pose.wrR, pose.fistR, pose.pointR, holdR)}
            <group position={[0, 0.285, 0]} rotation={pose.neck}>
              {/* collar */}
              {look.outfit === 'shirt' ? (
                <>
                  <mesh geometry={BOX} material={top} scale={[0.07, 0.05, 0.012]} position={[0.04, 0.005, 0.07]} rotation={[-0.3, 0.5, -0.5]} />
                  <mesh geometry={BOX} material={top} scale={[0.07, 0.05, 0.012]} position={[-0.04, 0.005, 0.07]} rotation={[-0.3, -0.5, 0.5]} />
                </>
              ) : (
                <>
                  <mesh geometry={BOX} material={mat(look.shirt ?? '#fff')} scale={[0.06, 0.045, 0.012]} position={[0.035, 0.0, 0.075]} rotation={[-0.3, 0.5, -0.5]} />
                  <mesh geometry={BOX} material={mat(look.shirt ?? '#fff')} scale={[0.06, 0.045, 0.012]} position={[-0.035, 0.0, 0.075]} rotation={[-0.3, -0.5, 0.5]} />
                </>
              )}
              <mesh geometry={CYL} material={skin} scale={[0.056, 0.12, 0.056]} position={[0, 0.03, 0]} castShadow />
              <group position={[0, 0.055, 0]} rotation={pose.head}>
                <Head look={look} face={face} frame={frame} />
              </group>
            </group>
          </group>
        </group>
      </group>
    </group>
  );
};
