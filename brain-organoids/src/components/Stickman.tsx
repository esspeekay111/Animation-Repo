// The human: a rounded 3D stickman with a smooth white spherical head, a compact rounded
// body, thin arms and legs, and an expressive face made only of eyes and eyebrows (plus a
// tiny mouth line for hope). The same rig plays the protagonist and the supporting cast
// (doctor, scientists, student, engineers), who differ only by outfit details.
import React, {useMemo} from 'react';
import * as THREE from 'three';
import {BOX, capsule, CYL, hdr, mat, SPHERE, torus} from '../lib/geo';
import {Pose, STAND, V3} from '../lib/rig';

export type StickFace = {
  blink: number; // 0 open .. 1 closed
  lookX: number; // pupils -1..1 (character's left = +)
  lookY: number; // -1 down .. 1 up
  brow: number; // -1 lowered .. 1 raised
  worry: number; // 0..1 inner brow ends up (fear, anxiety)
  doubt: number; // -1..1 one brow up, the other down (confusion)
  wide: number; // 0..1 wide eyes (fear, surprise)
  squint: number; // 0..1 (determination, confidence)
  smile: number; // -1 frown .. 1 smile (tiny line)
  oh: number; // 0..1 small open "o" (awe, fear)
};

export const FACE: StickFace = {blink: 0, lookX: 0, lookY: 0, brow: 0, worry: 0, doubt: 0, wide: 0, squint: 0, smile: 0.1, oh: 0};
export const FEAR: Partial<StickFace> = {brow: 0.45, worry: 1, wide: 0.9, smile: -0.45, oh: 0.35};
export const ANXIOUS: Partial<StickFace> = {brow: 0.2, worry: 0.8, wide: 0.35, smile: -0.35};
export const CONFUSED: Partial<StickFace> = {brow: 0.15, doubt: 0.8, worry: 0.3, smile: -0.15};
export const CURIOUS: Partial<StickFace> = {brow: 0.55, wide: 0.4, oh: 0.2, smile: 0.05};
export const REALIZE: Partial<StickFace> = {brow: 0.9, wide: 0.75, oh: 0.45, smile: 0.2};
export const FOCUS: Partial<StickFace> = {brow: -0.2, squint: 0.35, smile: 0};
export const CONFIDENT: Partial<StickFace> = {brow: -0.05, squint: 0.2, smile: 0.55};
export const HOPE: Partial<StickFace> = {brow: 0.35, wide: 0.15, smile: 0.7};

export type Outfit = {
  body?: string; // body/limb colour (protagonist: white)
  head?: string;
  scarf?: string; // protagonist's warm amber collar
  coat?: string; // lab / doctor coat
  stethoscope?: boolean;
  goggles?: boolean;
  headset?: boolean;
  backpack?: string;
  tie?: string;
  hood?: string; // the reckless user in the industrial scene
  gloves?: string; // lab gloves (hand colour)
  labcoat?: boolean; // long coat: adds the skirt below the waist
};

export const HERO: Outfit = {scarf: '#ff9f3a'};
/** The film's scientist: white lab coat, blue nitrile gloves. */
export const LEAD: Outfit = {body: '#eceef2', coat: '#f7f9fc', labcoat: true, gloves: '#2f7dff'};
export const COLLEAGUE_A: Outfit = {body: '#e6e9ee', coat: '#f3f6fa', labcoat: true, gloves: '#2f7dff', goggles: true};
export const COLLEAGUE_B: Outfit = {body: '#e9ebef', head: '#f1f2f4', coat: '#eef3f8', labcoat: true, gloves: '#7a5cff'};
export const COLLEAGUE_C: Outfit = {body: '#e3e6eb', coat: '#f5f7fa', labcoat: true, gloves: '#2f7dff'};

/** Stickman standing pose: pelvis 0.66 m above the floor. */
export const STICK: Pose = {...STAND, pos: [0, 0.66, 0], shL: [0.05, 0, 0.16], shR: [0.05, 0, -0.16], elL: -0.15, elR: -0.15};
export const PELVIS = 0.66;
export const HEAD_Y = 0.56; // head centre above the pelvis
export const STICK_SIT = (seat = 0.46): Pose => ({
  ...STICK,
  pos: [0, seat + 0.04, 0],
  hipL: [-1.5, 0, 0.06],
  kneeL: 1.5,
  hipR: [-1.5, 0, -0.06],
  kneeR: 1.5,
});

const LIMB_R = 0.027;
// knee-length lab coat below the waist: an open, slightly flared tube
const COAT_SKIRT = (() => {
  const g = new THREE.CylinderGeometry(0.128, 0.15, 0.36, 32, 1, true, 0, Math.PI * 2);
  g.translate(0, -0.18, 0);
  g.scale(1, 1, 0.86);
  return g;
})();
const LEG_R = 0.031;
const HEAD_R = 0.165;

const Limb: React.FC<{r: number; len: number; m: THREE.Material}> = ({r, len, m}) => (
  <mesh geometry={capsule(r, len)} material={m} position={[0, -len / 2, 0]} castShadow />
);

const Eye: React.FC<{x: number; f: StickFace}> = ({x, f}) => {
  const open = Math.max(0.06, (1 - f.blink) * (1 - 0.45 * f.squint) * (1 + 0.25 * f.wide));
  const s = 1 + 0.22 * f.wide;
  const lx = f.lookX * 0.012;
  const ly = f.lookY * 0.012;
  return (
    <group position={[x, 0.025, HEAD_R * 0.93]} rotation={[-0.12, x * 1.5, 0]}>
      <group scale={[s, open * s, s]}>
        <mesh geometry={SPHERE} material={mat('#15171c', {rough: 0.12, clearcoat: 1})} scale={[0.026, 0.036, 0.012]} position={[lx, ly, 0]} />
        <mesh geometry={SPHERE} material={hdr('#ffffff', 1.4)} scale={0.0065} position={[lx + 0.008, ly + 0.012, 0.011]} />
      </group>
    </group>
  );
};

const Brow: React.FC<{side: 1 | -1; f: StickFace}> = ({side, f}) => {
  // side: +1 = character's left brow (at +x)
  const raise = 0.02 * f.brow + 0.012 * f.wide + 0.014 * f.doubt * side - 0.006 * f.squint;
  // positive = inner end (toward the nose) raised: worry; negative = frown/determination
  const tilt = -side * (0.5 * f.worry - 0.25 * Math.max(0, -f.brow) - 0.15 * f.squint);
  return (
    <mesh
      geometry={capsule(0.0065, 0.04)}
      material={mat('#1b1d22', {rough: 0.5})}
      position={[side * 0.052, 0.082 + raise, HEAD_R * 0.9]}
      rotation={[-0.2, side * 0.35, Math.PI / 2 + tilt]}
    />
  );
};

const Mouth: React.FC<{f: StickFace}> = ({f}) => {
  if (f.oh > 0.15) {
    const s = 0.4 + f.oh;
    return <mesh geometry={SPHERE} material={mat('#2a1d1f', {rough: 0.6})} scale={[0.011 * s, 0.014 * s, 0.006]} position={[0, -0.072, HEAD_R * 0.955]} rotation={[-0.35, 0, 0]} />;
  }
  const arc = 0.9 + Math.abs(f.smile) * 1.2;
  return (
    <mesh
      geometry={torus(0.024, 0.0035, arc, 20)}
      material={mat('#2a1d1f', {rough: 0.6})}
      position={[0, -0.06 + (f.smile > 0 ? 0.006 : -0.012), HEAD_R * 0.94]}
      rotation={[-0.32, 0, (f.smile >= 0 ? -Math.PI / 2 : Math.PI / 2) - arc / 2]}
    />
  );
};

type Props = {pose: Pose; face: StickFace; outfit?: Outfit; holdR?: React.ReactNode; holdL?: React.ReactNode; scale?: number; visible?: boolean};

export const Stickman: React.FC<Props> = ({pose, face, outfit = HERO, holdL, holdR, scale = 1, visible = true}) => {
  const bodyCol = outfit.body ?? '#f6f6f3';
  const body = mat(bodyCol, {rough: 0.38, clearcoat: 0.35});
  const head = mat(outfit.head ?? '#fbfbf9', {rough: 0.3, clearcoat: 0.6});
  const joint = body;
  const coat = useMemo(() => (outfit.coat ? mat(outfit.coat, {rough: 0.7}) : null), [outfit.coat]);
  const glove = outfit.gloves ? mat(outfit.gloves, {rough: 0.42, clearcoat: 0.4}) : null;
  const hand = glove ?? body;

  const leg = (side: 1 | -1, hip: V3, knee: number, ank: number) => (
    <group position={[side * 0.068, -0.03, 0]} rotation={hip}>
      <Limb r={LEG_R} len={0.29} m={body} />
      <group position={[0, -0.29, 0]} rotation={[knee, 0, 0]}>
        <mesh geometry={SPHERE} material={joint} scale={LEG_R} />
        <Limb r={LEG_R} len={0.29} m={body} />
        <group position={[0, -0.3, 0]} rotation={[ank, 0, 0]}>
          <mesh geometry={SPHERE} material={body} scale={[0.042, 0.03, 0.068]} position={[0, -0.006, 0.03]} castShadow />
        </group>
      </group>
    </group>
  );

  const arm = (side: 1 | -1, sh: V3, el: number, wr: V3, fist: number, point: number, hold?: React.ReactNode) => (
    <group position={[side * 0.122, 0.13, 0]} rotation={sh}>
      <mesh geometry={SPHERE} material={joint} scale={LIMB_R * 1.25} />
      {coat ? <mesh geometry={capsule(0.04, 0.13)} material={coat} position={[0, -0.075, 0]} castShadow /> : null}
      <Limb r={LIMB_R} len={0.25} m={body} />
      <group position={[0, -0.25, 0]} rotation={[el, 0, 0]}>
        <mesh geometry={SPHERE} material={joint} scale={LIMB_R} />
        <Limb r={LIMB_R} len={0.23} m={body} />
        <group position={[0, -0.235, 0]} rotation={wr}>
          <mesh geometry={SPHERE} material={hand} scale={[0.036, 0.04 - fist * 0.006, 0.03]} position={[0, -0.025, 0]} castShadow />
          {glove ? <mesh geometry={capsule(0.03, 0.06)} material={hand} position={[0, 0.0, 0]} castShadow /> : null}
          {point > 0.05 ? <mesh geometry={capsule(0.009, 0.035)} material={hand} position={[0, -0.07, 0.008]} castShadow /> : null}
          <group position={[0, -0.05, 0.02]}>{hold}</group>
        </group>
      </group>
    </group>
  );

  return (
    <group position={pose.pos} rotation={[0, pose.rotY, 0]} scale={scale} visible={visible}>
      <group rotation={[pose.lean, 0, 0]}>
        {leg(1, pose.hipL, pose.kneeL, pose.ankL)}
        {leg(-1, pose.hipR, pose.kneeR, pose.ankR)}
        <group rotation={pose.spine}>
          {/* compact rounded body */}
          <mesh geometry={SPHERE} material={body} scale={[0.115, 0.17, 0.095]} position={[0, 0.14, 0]} castShadow receiveShadow />
          {coat ? (
            <group>
              <mesh geometry={SPHERE} material={coat} scale={[0.128, 0.19, 0.108]} position={[0, 0.115, 0]} castShadow />
              <mesh geometry={BOX} material={mat('#c9d3de', {rough: 0.7})} scale={[0.008, 0.2, 0.01]} position={[0, 0.1, 0.105]} />
              {outfit.labcoat ? (
                <group>
                  <mesh geometry={COAT_SKIRT} material={mat(outfit.coat ?? "#f7f9fc", {rough: 0.7, side: THREE.DoubleSide})} position={[0, -0.02, 0]} castShadow />
                  <mesh geometry={BOX} material={mat('#c9d3de', {rough: 0.7})} scale={[0.008, 0.3, 0.01]} position={[0, -0.16, 0.128]} rotation={[0.12, 0, 0]} />
                  {[1, -1].map((sd) => (
                    <mesh key={sd} geometry={BOX} material={mat('#e2e8ef', {rough: 0.7})} scale={[0.045, 0.13, 0.012]} position={[sd * 0.04, 0.24, 0.1]} rotation={[-0.35, 0, sd * 0.35]} />
                  ))}
                  <mesh geometry={BOX} material={mat('#5aa9ff', {rough: 0.5})} scale={[0.006, 0.05, 0.006]} position={[0.07, 0.19, 0.112]} />
                </group>
              ) : null}
            </group>
          ) : null}
          {outfit.tie ? <mesh geometry={BOX} material={mat(outfit.tie, {rough: 0.5})} scale={[0.03, 0.12, 0.01]} position={[0, 0.2, 0.093]} rotation={[-0.25, 0, 0]} /> : null}
          {outfit.backpack ? <mesh geometry={SPHERE} material={mat(outfit.backpack, {rough: 0.6})} scale={[0.1, 0.13, 0.06]} position={[0, 0.17, -0.1]} castShadow /> : null}
          {outfit.stethoscope ? (
            <group position={[0, 0.27, 0.06]} rotation={[0.5, 0, 0]}>
              <mesh geometry={torus(0.075, 0.006, Math.PI * 1.3, 32)} material={mat('#2c3440', {rough: 0.4})} rotation={[0, 0, -Math.PI * 0.15 - Math.PI]} />
              <mesh geometry={CYL} material={mat('#c0c8d2', {metal: 0.9, rough: 0.2})} scale={[0.014, 0.008, 0.014]} position={[0.04, -0.09, 0.02]} rotation={[Math.PI / 2, 0, 0]} />
            </group>
          ) : null}
          <group position={[0, 0.22, 0]} rotation={pose.chest}>
            {arm(1, pose.shL, pose.elL, pose.wrL, pose.fistL, pose.pointL, holdL)}
            {arm(-1, pose.shR, pose.elR, pose.wrR, pose.fistR, pose.pointR, holdR)}
            {outfit.scarf ? <mesh geometry={torus(0.06, 0.02, Math.PI * 2, 32)} material={mat(outfit.scarf, {rough: 0.65})} position={[0, 0.155, 0]} rotation={[Math.PI / 2 - 0.15, 0, 0]} castShadow /> : null}
            <group position={[0, 0.17, 0]} rotation={pose.neck}>
              <mesh geometry={capsule(0.024, 0.05)} material={body} position={[0, 0.02, 0]} />
              <group position={[0, 0.17, 0]} rotation={pose.head}>
                <mesh geometry={SPHERE} material={head} scale={HEAD_R} castShadow receiveShadow />
                <Eye x={0.052} f={face} />
                <Eye x={-0.052} f={face} />
                <Brow side={1} f={face} />
                <Brow side={-1} f={face} />
                <Mouth f={face} />
                {outfit.goggles ? (
                  <mesh geometry={torus(HEAD_R * 1.01, 0.014, Math.PI * 2, 48)} material={mat('#26313d', {rough: 0.4})} rotation={[Math.PI / 2 - 0.1, 0, 0]} position={[0, 0.1, 0]} />
                ) : null}
                {outfit.goggles ? <mesh geometry={SPHERE} material={hdr('#7fd6ff', 1.2, 0.85)} scale={[0.1, 0.03, 0.02]} position={[0, 0.11, HEAD_R * 0.92]} /> : null}
                {outfit.headset ? (
                  <group>
                    <mesh geometry={torus(HEAD_R * 1.02, 0.008, Math.PI, 32)} material={mat('#2b2f36', {rough: 0.4})} rotation={[0, Math.PI / 2, 0]} />
                    <mesh geometry={CYL} material={mat('#2b2f36')} scale={[0.035, 0.03, 0.035]} position={[HEAD_R, 0, 0]} rotation={[0, 0, Math.PI / 2]} />
                    <mesh geometry={CYL} material={hdr('#5cc8ff', 2)} scale={[0.02, 0.032, 0.02]} position={[HEAD_R + 0.003, 0, 0]} rotation={[0, 0, Math.PI / 2]} />
                  </group>
                ) : null}
                {outfit.hood ? (
                  <mesh geometry={new THREE.SphereGeometry(HEAD_R * 1.18, 32, 16, 0, Math.PI * 2, 0, Math.PI * 0.62)} material={mat(outfit.hood, {rough: 0.8, side: THREE.DoubleSide})} rotation={[-0.55, 0, 0]} position={[0, 0.01, -0.02]} castShadow />
                ) : null}
              </group>
            </group>
          </group>
        </group>
      </group>
    </group>
  );
};
