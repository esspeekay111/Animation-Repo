// The AI: a friendly-but-smug white humanoid robot with blue glowing accents.
// Shares the Pose skeleton with the humans; the face is a glossy black visor whose
// glowing eyes change shape (normal, blink, loading spinner, confused, happy, angry).
import React, {useMemo} from 'react';
import * as THREE from 'three';
import {BOX, capsule, CYL, glow, mat, roundBox, SPHERE, torus} from '../lib/geo';
import {Pose} from '../lib/rig';
import {lazy} from '../lib/textures';

export type EyeMode = 'normal' | 'loading' | 'confused' | 'happy' | 'angry' | 'scan';

export type RobotFace = {
  eye: EyeMode;
  blink: number; // 0..1
  lookX: number; // -1..1
  lookY: number;
  speak: number; // 0..1 voice level for the mouth bars
  glow: number; // 0.6..1.6 brightness of the blue accents
  question: number; // 0..1 floating "?" above the head
  tilt: number; // extra head tilt (confused)
};

export const ROBOT_FACE: RobotFace = {eye: 'normal', blink: 0, lookX: 0, lookY: 0, speak: 0, glow: 1, question: 0, tilt: 0};

const WHITE = () => mat('#eef2f6', {rough: 0.22, metal: 0.05, clearcoat: 1});
const JOINT = () => mat('#3a4250', {rough: 0.35, metal: 0.6});
const BLUE = '#3ab8ff';

const questionTexture = lazy(() => {
  const c = document.createElement('canvas');
  c.width = 128;
  c.height = 128;
  const g = c.getContext('2d')!;
  g.font = '900 110px Inter, Arial, sans-serif';
  g.textAlign = 'center';
  g.textBaseline = 'middle';
  g.lineWidth = 12;
  g.strokeStyle = '#0b2a44';
  g.strokeText('?', 64, 70);
  g.fillStyle = '#7fd6ff';
  g.fillText('?', 64, 70);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
});

const Ring: React.FC<{r: number; y?: number; level: number}> = ({r, y = 0, level}) => (
  <mesh geometry={torus(r, 0.008, Math.PI * 2, 40)} material={glow(BLUE, Math.min(1, 0.55 + 0.45 * level))} position={[0, y, 0]} rotation={[Math.PI / 2, 0, 0]} />
);

const Eyes: React.FC<{f: RobotFace; frame: number}> = ({f, frame}) => {
  const g = glow(BLUE);
  const gBright = glow('#bff0ff');
  const ox = THREE.MathUtils.clamp(f.lookX, -1, 1) * 0.018;
  const oy = THREE.MathUtils.clamp(f.lookY, -1, 1) * 0.012;
  const open = Math.max(0.08, 1 - 0.92 * f.blink);
  const eye = (x: number, side: 1 | -1) => {
    switch (f.eye) {
      case 'loading': {
        const rot = -frame * 0.32 + side * 0.4;
        return (
          <group position={[x, 0.012, 0]}>
            <mesh geometry={torus(0.022, 0.0055, Math.PI * 1.45, 32)} material={gBright} rotation={[0, 0, rot]} />
            <mesh geometry={torus(0.022, 0.004, Math.PI * 2, 32)} material={glow(BLUE, 0.35)} />
          </group>
        );
      }
      case 'happy':
        return <mesh geometry={torus(0.02, 0.0065, Math.PI, 24)} material={g} position={[x, 0.006, 0]} />;
      case 'angry':
        return <mesh geometry={capsule(0.01, 0.05)} material={g} position={[x, 0.014, 0]} rotation={[0, 0, Math.PI / 2 + side * 0.38]} />;
      case 'confused':
        return side > 0 ? (
          <mesh geometry={capsule(0.011, 0.034)} material={g} position={[x + ox, 0.02 + oy, 0]} scale={[1, open, 1]} />
        ) : (
          <mesh geometry={capsule(0.008, 0.05)} material={g} position={[x + ox, 0.008 + oy, 0]} rotation={[0, 0, Math.PI / 2 - 0.15]} />
        );
      case 'scan':
        return <mesh geometry={capsule(0.0085, 0.058)} material={gBright} position={[x + Math.sin(frame * 0.35) * 0.015, 0.012, 0]} rotation={[0, 0, Math.PI / 2]} />;
      default:
        return (
          <group position={[x + ox, 0.012 + oy, 0]} scale={[1, open, 1]}>
            <mesh geometry={capsule(0.0135, 0.05)} material={g} />
            <mesh geometry={SPHERE} material={gBright} scale={[0.005, 0.009, 0.004]} position={[0.004, 0.009, 0.006]} />
          </group>
        );
    }
  };
  return (
    <group position={[0, -0.004, 0.17]}>
      {eye(0.05, 1)}
      {eye(-0.05, -1)}
      {/* voice meter "mouth" */}
      <group position={[0, -0.046, -0.004]}>
        {[-2, -1, 0, 1, 2].map((i) => {
          const h = 0.004 + f.speak * 0.026 * (1 - Math.abs(i) * 0.18) * (0.75 + 0.25 * Math.sin(frame * 1.7 + i * 1.3));
          return <mesh key={i} geometry={BOX} material={glow(BLUE, 0.85)} scale={[0.007, h, 0.003]} position={[i * 0.012, 0, 0]} />;
        })}
      </group>
    </group>
  );
};

type Props = {pose: Pose; face: RobotFace; frame: number; holdR?: React.ReactNode; holdL?: React.ReactNode};

const Limb: React.FC<{r: number; len: number; m: THREE.Material}> = ({r, len, m}) => (
  <mesh geometry={capsule(r, len)} material={m} position={[0, -len / 2 + r * 0.6, 0]} castShadow />
);

export const Robot: React.FC<Props> = ({pose, face, frame, holdL, holdR}) => {
  const white = WHITE();
  const joint = JOINT();
  const lvl = face.glow;
  const visor = useMemo(() => mat('#0b0f17', {rough: 0.12, metal: 0.4, clearcoat: 1}), []);

  const leg = (side: 1 | -1, hip: [number, number, number], knee: number, ank: number) => (
    <group position={[side * 0.1, -0.05, 0]} rotation={hip}>
      <mesh geometry={SPHERE} material={joint} scale={0.06} />
      <Limb r={0.072} len={0.44} m={white} />
      <group position={[0, -0.43, 0]} rotation={[knee, 0, 0]}>
        <mesh geometry={SPHERE} material={joint} scale={0.055} />
        <Ring r={0.062} level={lvl} />
        <Limb r={0.062} len={0.42} m={white} />
        <group position={[0, -0.41, 0]} rotation={[ank, 0, 0]}>
          <mesh geometry={roundBox(0.11, 0.07, 0.25, 0.03)} material={white} position={[0, -0.02, 0.055]} castShadow />
          <mesh geometry={BOX} material={joint} scale={[0.1, 0.015, 0.23]} position={[0, -0.055, 0.055]} />
        </group>
      </group>
    </group>
  );

  const hand = (side: 1 | -1, fist: number, point: number, hold?: React.ReactNode) => (
    <group>
      <mesh geometry={SPHERE} material={white} scale={[0.048, 0.055, 0.032]} position={[0, -0.05, 0]} castShadow />
      <mesh geometry={capsule(0.021, 0.08 - fist * 0.03)} material={joint} scale={[1.8, 1, 1]} position={[0, -0.1 + fist * 0.03, 0.01 + fist * 0.02]} rotation={[-fist * 1.3, 0, 0]} castShadow />
      {point > 0.05 ? <mesh geometry={capsule(0.011, 0.08)} material={joint} position={[side * 0.018, -0.12, 0.018]} castShadow /> : null}
      <mesh geometry={capsule(0.013, 0.05)} material={joint} position={[side * -0.042, -0.055, 0.02]} rotation={[0.4, 0, side * -0.7]} />
      <group position={[0, -0.09, 0.03]}>{hold}</group>
    </group>
  );

  const arm = (side: 1 | -1, sh: [number, number, number], el: number, wr: [number, number, number], fist: number, point: number, hold?: React.ReactNode) => (
    <group position={[side * 0.205, 0.255, 0]} rotation={sh}>
      <mesh geometry={SPHERE} material={white} scale={0.07} castShadow />
      <mesh geometry={torus(0.071, 0.009, Math.PI * 2, 40)} material={glow(BLUE, Math.min(1, 0.6 + 0.4 * lvl))} rotation={[0, 0, Math.PI / 2]} position={[side * 0.02, 0, 0]} />
      <Limb r={0.056} len={0.3} m={white} />
      <group position={[0, -0.285, 0]} rotation={[el, 0, 0]}>
        <mesh geometry={SPHERE} material={joint} scale={0.05} />
        <Ring r={0.054} level={lvl} />
        <Limb r={0.05} len={0.27} m={white} />
        <mesh geometry={CYL} material={glow(BLUE, 0.9)} scale={[0.05, 0.012, 0.05]} position={[0, -0.235, 0]} />
        <group position={[0, -0.26, 0]} rotation={wr}>
          {hand(side, fist, point, hold)}
        </group>
      </group>
    </group>
  );

  return (
    <group position={pose.pos} rotation={[0, pose.rotY, 0]}>
      <group rotation={[pose.lean, 0, 0]}>
        <mesh geometry={SPHERE} material={white} scale={[0.18, 0.11, 0.15]} position={[0, -0.03, 0]} castShadow />
        {leg(1, pose.hipL, pose.kneeL, pose.ankL)}
        {leg(-1, pose.hipR, pose.kneeR, pose.ankR)}
        <group rotation={pose.spine}>
          <mesh geometry={CYL} material={joint} scale={[0.12, 0.12, 0.1]} position={[0, 0.07, 0]} />
          <mesh geometry={capsule(0.185, 0.52)} material={white} scale={[1.05, 1, 0.82]} position={[0, 0.26, 0]} castShadow />
          {/* chest panel with glowing core */}
          <mesh geometry={roundBox(0.2, 0.15, 0.03, 0.02)} material={visor} position={[0, 0.32, 0.138]} />
          <mesh geometry={torus(0.035, 0.008, Math.PI * 2, 40)} material={glow(BLUE, Math.min(1, 0.6 + 0.4 * lvl))} position={[0, 0.325, 0.156]} />
          <mesh geometry={SPHERE} material={glow('#a8e6ff', Math.min(1, 0.5 + 0.5 * lvl))} scale={[0.016, 0.016, 0.006]} position={[0, 0.325, 0.156]} />
          <mesh geometry={BOX} material={glow(BLUE, 0.8)} scale={[0.05, 0.006, 0.004]} position={[-0.055, 0.28, 0.155]} />
          <mesh geometry={BOX} material={glow(BLUE, 0.8)} scale={[0.03, 0.006, 0.004]} position={[0.06, 0.28, 0.155]} />
          {/* side stripes */}
          <mesh geometry={BOX} material={glow(BLUE, 0.85)} scale={[0.008, 0.26, 0.05]} position={[0.19, 0.24, 0.02]} />
          <mesh geometry={BOX} material={glow(BLUE, 0.85)} scale={[0.008, 0.26, 0.05]} position={[-0.19, 0.24, 0.02]} />
          <group position={[0, 0.22, 0]} rotation={pose.chest}>
            {arm(1, pose.shL, pose.elL, pose.wrL, pose.fistL, pose.pointL, holdL)}
            {arm(-1, pose.shR, pose.elR, pose.wrR, pose.fistR, pose.pointR, holdR)}
            <group position={[0, 0.3, 0]} rotation={pose.neck}>
              <mesh geometry={CYL} material={joint} scale={[0.05, 0.12, 0.05]} position={[0, 0.03, 0]} />
              <mesh geometry={torus(0.052, 0.008)} material={glow(BLUE, 0.8)} rotation={[Math.PI / 2, 0, 0]} position={[0, 0.02, 0]} />
              <group position={[0, 0.07, 0]} rotation={[pose.head[0], pose.head[1], pose.head[2] + face.tilt]}>
                <group position={[0, 0.17, 0]}>
                  <mesh geometry={SPHERE} material={white} scale={[0.168, 0.158, 0.158]} castShadow />
                  {/* visor face */}
                  <mesh geometry={SPHERE} material={visor} scale={[0.122, 0.088, 0.06]} position={[0, -0.008, 0.112]} />
                  <Eyes f={face} frame={frame} />
                  {/* ear discs */}
                  {[1, -1].map((s) => (
                    <group key={s} position={[s * 0.163, 0, 0]} rotation={[0, 0, Math.PI / 2]}>
                      <mesh geometry={CYL} material={joint} scale={[0.045, 0.03, 0.045]} />
                      <mesh geometry={torus(0.04, 0.007, Math.PI * 2, 32)} material={glow(BLUE, Math.min(1, 0.6 + 0.4 * lvl))} rotation={[Math.PI / 2, 0, 0]} position={[0, s * 0.016, 0]} />
                    </group>
                  ))}
                  {/* antenna */}
                  <mesh geometry={CYL} material={joint} scale={[0.008, 0.09, 0.008]} position={[0, 0.195, 0]} />
                  <mesh geometry={SPHERE} material={glow(lvl > 1.2 ? '#bff0ff' : BLUE)} scale={0.02 * (0.9 + 0.2 * lvl)} position={[0, 0.245, 0]} />
                  {face.question > 0.02 ? (
                    <sprite position={[0.12, 0.34 + 0.02 * Math.sin(frame * 0.2), 0]} scale={[0.17 * face.question, 0.17 * face.question, 1]}>
                      <spriteMaterial map={questionTexture()} transparent toneMapped={false} />
                    </sprite>
                  ) : null}
                </group>
              </group>
            </group>
          </group>
        </group>
      </group>
    </group>
  );
};
