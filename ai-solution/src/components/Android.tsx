// The AI: a sleek humanoid robot with smooth brushed-metal plates, dark joints, glowing
// blue energy lines and core, and expressive digital eyes on a glossy visor. Powerful but
// never evil: in the fear scenes it is only lit coldly and its eyes are narrow and white;
// as the story turns, its glow warms to a friendly cyan and its eyes soften.
import React from 'react';
import * as THREE from 'three';
import {BOX, capsule, CYL, hdr, mat, roundBox, SPHERE, torus} from '../lib/geo';
import {Pose, STAND, V3} from '../lib/rig';

export type EyeMode = 'calm' | 'happy' | 'focus' | 'scan' | 'cold';
export type AiFace = {eye: EyeMode; blink: number; lookX: number; lookY: number; glow: number; scan: number; warmth: number};
export const AI_FACE: AiFace = {eye: 'calm', blink: 0, lookX: 0, lookY: 0, glow: 1, scan: 0, warmth: 1};

export const AI_STAND: Pose = {...STAND, pos: [0, 0.83, 0], shL: [0.04, 0, 0.13], shR: [0.04, 0, -0.13], elL: -0.12, elR: -0.12};
export const AI_PELVIS = 0.83;
export const AI_HEAD_Y = 0.78; // head centre above the pelvis

const COLD = '#cfe9ff';
const WARM = '#38c6ff';

const lerpColor = (a: string, b: string, t: number) => '#' + new THREE.Color(a).lerp(new THREE.Color(b), Math.max(0, Math.min(1, t))).getHexString();

const Glow: React.FC<{c: string; i: number; s: V3; p?: V3; r?: V3; g?: THREE.BufferGeometry}> = ({c, i, s, p = [0, 0, 0], r = [0, 0, 0], g = BOX}) => (
  <mesh geometry={g} material={hdr(c, i)} scale={s} position={p} rotation={r} />
);

const Eyes: React.FC<{f: AiFace; c: string; i: number}> = ({f, c, i}) => {
  const lx = f.lookX * 0.014;
  const ly = f.lookY * 0.01;
  const open = Math.max(0.08, 1 - f.blink);
  const eye = (x: number) => {
    switch (f.eye) {
      case 'happy':
        return <mesh geometry={torus(0.022, 0.0055, Math.PI, 24)} material={hdr(c, i)} position={[x + lx, 0.004 + ly, 0]} />;
      case 'focus':
        return <mesh geometry={roundBox(0.05, 0.012 * open, 0.004, 0.004)} material={hdr(c, i)} position={[x + lx, ly, 0]} />;
      case 'cold':
        return <mesh geometry={roundBox(0.052, 0.008 * open, 0.004, 0.003)} material={hdr(c, i * 1.4)} position={[x + lx, ly, 0]} rotation={[0, 0, x > 0 ? 0.12 : -0.12]} />;
      default:
        return <mesh geometry={SPHERE} material={hdr(c, i)} scale={[0.02, 0.026 * open, 0.004]} position={[x + lx, ly, 0]} />;
    }
  };
  return (
    <group position={[0, 0.012, 0.147]}>
      {eye(0.05)}
      {eye(-0.05)}
      {f.eye === 'scan' ? (
        <mesh geometry={BOX} material={hdr(c, i * 1.2)} scale={[0.15, 0.004, 0.004]} position={[0, -0.035 + 0.07 * (0.5 + 0.5 * Math.sin(f.scan * 6)), 0.004]} />
      ) : null}
    </group>
  );
};

type Props = {pose: Pose; face: AiFace; scale?: number; holdR?: React.ReactNode; holdL?: React.ReactNode; visible?: boolean};

export const Android: React.FC<Props> = ({pose, face, scale = 1, holdL, holdR, visible = true}) => {
  const c = lerpColor(COLD, WARM, face.warmth);
  const gi = 2.2 * face.glow;
  const plate = mat('#d7dee7', {rough: 0.24, metal: 0.82, clearcoat: 0.6});
  const dark = mat('#1a212b', {rough: 0.32, metal: 0.7});
  const visor = mat('#05070b', {rough: 0.08, metal: 0.5, clearcoat: 1});

  const leg = (side: 1 | -1, hip: V3, knee: number, ank: number) => (
    <group position={[side * 0.095, -0.04, 0]} rotation={hip}>
      <mesh geometry={SPHERE} material={dark} scale={0.058} />
      <mesh geometry={capsule(0.062, 0.3)} material={plate} position={[0, -0.19, 0]} castShadow />
      <Glow c={c} i={gi} s={[0.006, 0.22, 0.012]} p={[side * 0.062, -0.19, 0.0]} />
      <group position={[0, -0.38, 0]} rotation={[knee, 0, 0]}>
        <mesh geometry={SPHERE} material={dark} scale={0.05} />
        <mesh geometry={torus(0.053, 0.006, Math.PI * 2, 32)} material={hdr(c, gi * 0.9)} rotation={[0, Math.PI / 2, 0]} />
        <mesh geometry={capsule(0.052, 0.3)} material={plate} position={[0, -0.19, 0]} castShadow />
        <Glow c={c} i={gi} s={[0.005, 0.2, 0.01]} p={[0, -0.18, 0.05]} />
        <group position={[0, -0.39, 0]} rotation={[ank, 0, 0]}>
          <mesh geometry={roundBox(0.1, 0.06, 0.21, 0.025)} material={plate} position={[0, -0.025, 0.045]} castShadow />
          <mesh geometry={BOX} material={dark} scale={[0.092, 0.012, 0.19]} position={[0, -0.055, 0.045]} />
        </group>
      </group>
    </group>
  );

  const arm = (side: 1 | -1, sh: V3, el: number, wr: V3, fist: number, point: number, hold?: React.ReactNode) => (
    <group position={[side * 0.2, 0.235, 0]} rotation={sh}>
      <mesh geometry={SPHERE} material={plate} scale={[0.068, 0.064, 0.064]} castShadow />
      <mesh geometry={torus(0.066, 0.006, Math.PI * 2, 32)} material={hdr(c, gi)} rotation={[0, 0, Math.PI / 2]} position={[side * 0.012, 0, 0]} />
      <mesh geometry={capsule(0.045, 0.2)} material={plate} position={[0, -0.14, 0]} castShadow />
      <group position={[0, -0.27, 0]} rotation={[el, 0, 0]}>
        <mesh geometry={SPHERE} material={dark} scale={0.043} />
        <mesh geometry={capsule(0.04, 0.19)} material={plate} position={[0, -0.12, 0]} castShadow />
        <Glow c={c} i={gi} s={[0.05, 0.008, 0.05]} p={[0, -0.215, 0]} g={CYL} />
        <group position={[0, -0.245, 0]} rotation={wr}>
          <mesh geometry={roundBox(0.06, 0.075, 0.03, 0.012)} material={plate} position={[0, -0.04, 0]} castShadow />
          <mesh geometry={capsule(0.012, 0.05 - fist * 0.02)} material={dark} scale={[2.2, 1, 1]} position={[0, -0.095 + fist * 0.02, 0.004 + fist * 0.012]} rotation={[-fist * 1.2, 0, 0]} />
          {point > 0.05 ? <mesh geometry={capsule(0.008, 0.05)} material={dark} position={[side * -0.016, -0.11, 0.012]} /> : null}
          <mesh geometry={capsule(0.009, 0.03)} material={dark} position={[side * -0.035, -0.045, 0.012]} rotation={[0.4, 0, side * 0.7]} />
          <group position={[0, -0.09, 0.03]}>{hold}</group>
        </group>
      </group>
    </group>
  );

  return (
    <group position={pose.pos} rotation={[0, pose.rotY, 0]} scale={scale} visible={visible}>
      <group rotation={[pose.lean, 0, 0]}>
        {/* pelvis */}
        <mesh geometry={roundBox(0.25, 0.12, 0.16, 0.05)} material={plate} position={[0, -0.01, 0]} castShadow />
        <Glow c={c} i={gi * 0.8} s={[0.2, 0.008, 0.005]} p={[0, 0.01, 0.081]} />
        {leg(1, pose.hipL, pose.kneeL, pose.ankL)}
        {leg(-1, pose.hipR, pose.kneeR, pose.ankR)}
        <group rotation={pose.spine}>
          {/* waist segments */}
          <mesh geometry={CYL} material={dark} scale={[0.09, 0.1, 0.075]} position={[0, 0.09, 0]} />
          {[0.07, 0.11].map((y) => (
            <mesh key={y} geometry={torus(0.092, 0.006, Math.PI * 2, 36)} material={hdr(c, gi * 0.7)} rotation={[Math.PI / 2, 0, 0]} scale={[1, 0.82, 1]} position={[0, y, 0]} />
          ))}
          <group position={[0, 0.2, 0]} rotation={pose.chest}>
            {/* chest plate */}
            <mesh geometry={SPHERE} material={plate} scale={[0.19, 0.16, 0.12]} position={[0, 0.1, 0]} castShadow receiveShadow />
            <mesh geometry={SPHERE} material={dark} scale={[0.165, 0.12, 0.105]} position={[0, 0.02, -0.004]} />
            {/* energy core */}
            <mesh geometry={CYL} material={dark} scale={[0.045, 0.02, 0.045]} rotation={[Math.PI / 2, 0, 0]} position={[0, 0.12, 0.112]} />
            <mesh geometry={SPHERE} material={hdr(c, gi * 1.6)} scale={[0.026, 0.026, 0.01]} position={[0, 0.12, 0.122]} />
            <mesh geometry={torus(0.04, 0.005, Math.PI * 2, 36)} material={hdr(c, gi)} position={[0, 0.12, 0.118]} />
            {[-1, 1].map((s) => (
              <Glow key={s} c={c} i={gi * 0.8} s={[0.07, 0.006, 0.006]} p={[s * 0.09, 0.17, 0.095]} r={[0, s * 0.5, s * -0.35]} />
            ))}
            {arm(1, pose.shL, pose.elL, pose.wrL, pose.fistL, pose.pointL, holdL)}
            {arm(-1, pose.shR, pose.elR, pose.wrR, pose.fistR, pose.pointR, holdR)}
            <group position={[0, 0.27, 0]} rotation={pose.neck}>
              <mesh geometry={CYL} material={dark} scale={[0.04, 0.08, 0.04]} position={[0, 0.02, 0]} />
              <mesh geometry={torus(0.042, 0.005, Math.PI * 2, 32)} material={hdr(c, gi * 0.8)} rotation={[Math.PI / 2, 0, 0]} position={[0, 0.03, 0]} />
              <group position={[0, 0.07, 0]} rotation={pose.head}>
                <group position={[0, 0.14, 0]}>
                  {/* helmet */}
                  <mesh geometry={SPHERE} material={plate} scale={[0.145, 0.16, 0.155]} castShadow receiveShadow />
                  {/* visor */}
                  <mesh geometry={SPHERE} material={visor} scale={[0.128, 0.085, 0.1]} position={[0, 0.0, 0.062]} />
                  <Eyes f={face} c={face.eye === 'cold' ? COLD : c} i={gi * 1.3} />
                  {/* crest light and ear discs */}
                  <mesh geometry={torus(0.158, 0.004, Math.PI * 0.8, 48)} material={hdr(c, gi * 0.9)} rotation={[0, Math.PI / 2, Math.PI * 0.1]} />
                  {[-1, 1].map((s) => (
                    <group key={s} position={[s * 0.146, 0, 0]} rotation={[0, 0, Math.PI / 2]}>
                      <mesh geometry={CYL} material={dark} scale={[0.045, 0.025, 0.045]} />
                      <mesh geometry={torus(0.036, 0.005, Math.PI * 2, 32)} material={hdr(c, gi)} position={[0, s * 0.014, 0]} rotation={[Math.PI / 2, 0, 0]} />
                    </group>
                  ))}
                </group>
              </group>
            </group>
          </group>
        </group>
      </group>
    </group>
  );
};
