// Procedural futuristic city along a central avenue running toward -z. One component
// covers the dark city of fear, the red-sky threat, the transformation into a bright
// city of opportunity, smart traffic and the sunrise: everything is driven by continuous
// parameters, so the city can morph on camera.
import React, {useLayoutEffect, useMemo} from 'react';
import * as THREE from 'three';
import {BOX, CYL, hdr, mat, roundBox, SPHERE, SPHERE_LO} from '../lib/geo';
import {V3} from '../lib/rig';
import {FACADE, rand} from '../lib/textures';
import {HoloRing, LightShaft, SkyDome} from './Holo';
import {SkyKind, SKY_TEX} from '../lib/textures';

export type CityProps = {
  frame: number;
  day: number; // 0 night .. 1 full daylight
  skyA: SkyKind; // sky at day = 0
  skyB: SkyKind; // sky at day = 1
  threat?: number; // 0..1 red tint, harsher
  flicker?: number; // 0..1 city lights flickering
  green?: number; // 0..1 trees and rooftop gardens grown in
  traffic?: number; // 0..1 autonomous pods on the avenue
  air?: number; // 0..1 flying vehicles
  hub?: number; // 0..1 central AI traffic hub
  fogNear?: number;
  fogFar?: number;
  seed?: number;
};

type Bldg = {x: number; z: number; w: number; d: number; h: number; v: number};

const buildCity = (seed: number): Bldg[] => {
  const out: Bldg[] = [];
  let i = 0;
  const r = () => rand(seed * 1000 + i++);
  // two rows along each side of the avenue, then a far skyline
  for (const side of [-1, 1]) {
    for (let z = 18; z > -230; ) {
      const d = 8 + r() * 10;
      const w = 9 + r() * 9;
      const near = Math.abs(z) < 30;
      const h = (near ? 16 : 22) + Math.pow(r(), 1.6) * (near ? 40 : 110);
      out.push({x: side * (10.5 + w / 2), z: z - d / 2, w, d, h, v: Math.floor(r() * 3)});
      const w2 = 10 + r() * 14;
      out.push({x: side * (10.5 + w + 6 + w2 / 2), z: z - d / 2 - r() * 4, w: w2, d: d + r() * 6, h: 30 + Math.pow(r(), 1.4) * 140, v: Math.floor(r() * 3)});
      z -= d + 3.5 + r() * 3;
    }
  }
  // skyline at the end of the avenue
  for (let k = 0; k < 26; k++) {
    const x = -90 + k * 7 + r() * 4;
    if (Math.abs(x) < 9) continue;
    out.push({x, z: -250 - r() * 60, w: 10 + r() * 12, d: 12 + r() * 10, h: 60 + Math.pow(r(), 1.3) * 190, v: Math.floor(r() * 3)});
  }
  return out;
};

/** Box geometry whose UVs tile the facade texture every 8 m (wide) x 12 m (tall). */
const geoCache = new Map<string, THREE.BufferGeometry>();
const facadeGeo = (w: number, h: number, d: number) => {
  const key = `${w.toFixed(1)}_${h.toFixed(1)}_${d.toFixed(1)}`;
  let g = geoCache.get(key);
  if (g) return g;
  const b = new THREE.BoxGeometry(w, h, d);
  b.translate(0, h / 2, 0);
  const uv = b.getAttribute('uv') as THREE.BufferAttribute;
  // face order: +x, -x, +y, -y, +z, -z ; 4 vertices each
  const dims: [number, number][] = [[d, h], [d, h], [0, 0], [0, 0], [w, h], [w, h]];
  for (let f = 0; f < 6; f++) {
    for (let v = 0; v < 4; v++) {
      const i = f * 4 + v;
      uv.setXY(i, uv.getX(i) * (dims[f][0] / 8), uv.getY(i) * (dims[f][1] / 12));
    }
  }
  uv.needsUpdate = true;
  geoCache.set(key, b);
  return b;
};

const Tree: React.FC<{p: V3; s: number}> = ({p, s}) =>
  s < 0.02 ? null : (
    <group position={p} scale={s}>
      <mesh geometry={CYL} material={mat('#5b4636', {rough: 0.9})} scale={[0.12, 1.4, 0.12]} position={[0, 0.7, 0]} castShadow />
      <mesh geometry={SPHERE_LO} material={mat('#3f9a5a', {rough: 0.8})} scale={[0.9, 0.8, 0.9]} position={[0, 1.8, 0]} castShadow />
      <mesh geometry={SPHERE_LO} material={mat('#4fb36a', {rough: 0.8})} scale={[0.6, 0.55, 0.6]} position={[0.35, 2.2, 0.1]} castShadow />
    </group>
  );

export const City: React.FC<CityProps> = ({
  frame,
  day,
  skyA,
  skyB,
  threat = 0,
  flicker = 0,
  green = 0,
  traffic = 0,
  air = 0,
  hub = 0,
  fogNear = 30,
  fogFar = 260,
  seed = 3,
}) => {
  const bldgs = useMemo(() => buildCity(seed), [seed]);
  const mats = useMemo(
    () =>
      [0, 1, 2].map(
        (v) =>
          new THREE.MeshStandardMaterial({
            map: FACADE.dayMap(),
            emissiveMap: FACADE.nightEmissive[v](),
            emissive: new THREE.Color('#ffffff'),
            roughness: 0.32,
            metalness: 0.35,
          }),
      ),
    [],
  );
  const t = frame / 30;
  // per-frame material state
  useLayoutEffect(() => {
    const dark = new THREE.Color(threat > 0 ? '#120a10' : '#0b111c');
    mats.forEach((m, v) => {
      const dayTint = new THREE.Color(['#ffffff', '#cfe2ff', '#f3e5d2'][v]);
      m.color.copy(dark).lerp(dayTint, day);
      const fl = flicker > 0 ? 1 - flicker * (0.5 + 0.5 * Math.sin(t * (13 + v * 7) + v * 2)) * (Math.sin(t * 3.1 + v) > 0.2 ? 1 : 0.25) : 1;
      m.emissiveIntensity = (1 - day) * 1.1 * fl;
      m.emissive.set(threat > 0 ? new THREE.Color('#ffffff').lerp(new THREE.Color('#ff8f8f'), threat * 0.6) : new THREE.Color('#ffffff'));
      m.roughness = 0.45 - 0.2 * day;
    });
  }, [mats, day, flicker, threat, t]);

  const lane = hdr(threat > 0.3 ? '#ff5a5a' : '#5cc8ff', 2.4 * (1 - day * 0.6));
  const asphalt = mat('#0d1118', {rough: 0.28, metal: 0.35});
  const asphaltDay = mat('#5b616b', {rough: 0.55, metal: 0.1});
  const walk = mat(day > 0.5 ? '#c9ccd2' : '#1b2029', {rough: 0.6});

  return (
    <group>
      <SkyDome kind={skyA} />
      {day > 0.001 ? <SkyFade kind={skyB} opacity={day} /> : null}
      <fog attach="fog" args={[new THREE.Color(fogColor(skyA, skyB, day)), fogNear, fogFar]} />
      {/* ground: avenue, sidewalks, plaza */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, -100]} receiveShadow material={day > 0.5 ? asphaltDay : asphalt}>
        <planeGeometry args={[400, 460]} />
      </mesh>
      {[-1, 1].map((s) => (
        <mesh key={s} geometry={BOX} material={walk} scale={[4.5, 0.12, 460]} position={[s * 8.3, 0.06, -100]} receiveShadow />
      ))}
      {/* glowing lane markings */}
      {Array.from({length: 60}).map((_, k) => (
        <mesh key={k} geometry={BOX} material={lane} scale={[0.12, 0.01, 2.2]} position={[0, 0.012, 14 - k * 6]} />
      ))}
      {[-1, 1].map((s) => (
        <mesh key={`e${s}`} geometry={BOX} material={lane} scale={[0.06, 0.01, 460]} position={[s * 5.9, 0.012, -100]} />
      ))}
      {/* buildings */}
      {bldgs.map((b, k) => (
        <group key={k} position={[b.x, 0, b.z]}>
          <mesh geometry={facadeGeo(b.w, b.h, b.d)} material={mats[b.v]} castShadow={Math.abs(b.z) < 60} receiveShadow />
          {/* roof cap and beacon */}
          <mesh geometry={BOX} material={mat(day > 0.5 ? '#e9edf2' : '#0e131c', {rough: 0.5})} scale={[b.w * 0.6, 1.2, b.d * 0.6]} position={[0, b.h + 0.6, 0]} />
          {b.h > 70 ? <mesh geometry={SPHERE_LO} material={hdr(threat > 0.3 ? '#ff4d4d' : '#ff6a6a', 3 * (0.6 + 0.4 * Math.sin(t * 3 + k)))} scale={0.5} position={[0, b.h + 2, 0]} /> : null}
          {/* rooftop gardens */}
          {green > 0.02 && b.h < 80 && Math.abs(b.z) < 120 ? (
            <mesh geometry={roundBox(b.w * 0.85, 0.6, b.d * 0.85, 0.2)} material={mat('#4aa665', {rough: 0.85})} position={[0, b.h + 0.3 * green, 0]} scale={[1, green, 1]} />
          ) : null}
        </group>
      ))}
      {/* street trees */}
      {Array.from({length: 18}).map((_, k) => (
        <React.Fragment key={k}>
          <Tree p={[-7.6, 0.12, 10 - k * 9]} s={green * (0.9 + 0.2 * rand(k))} />
          <Tree p={[7.6, 0.12, 6 - k * 9]} s={green * (0.9 + 0.2 * rand(k + 50))} />
        </React.Fragment>
      ))}
      {/* street lamps with light pools */}
      {Array.from({length: 10}).map((_, k) => (
        <group key={k}>
          {[-1, 1].map((s) => (
            <group key={s} position={[s * 6.6, 0, 8 - k * 16]}>
              <mesh geometry={CYL} material={mat('#232a35', {metal: 0.6, rough: 0.4})} scale={[0.07, 6, 0.07]} position={[0, 3, 0]} />
              <mesh geometry={roundBox(0.9, 0.12, 0.3, 0.05)} material={mat('#232a35', {metal: 0.6, rough: 0.4})} position={[-s * 0.35, 6, 0]} />
              <mesh geometry={BOX} material={hdr(threat > 0.3 ? '#ffb0a0' : '#bfe6ff', 3 * (1 - day) * (flicker > 0 && Math.sin(t * 17 + k * 3 + s) > 0.6 ? 0.15 : 1))} scale={[0.8, 0.03, 0.22]} position={[-s * 0.35, 5.93, 0]} />
              {day < 0.7 ? <LightShaft from={[-s * 0.35, 5.9, 0]} length={5.9} radius={1.6} color={threat > 0.3 ? '#ffb0a0' : '#9fd8ff'} opacity={0.07 * (1 - day)} /> : null}
            </group>
          ))}
        </group>
      ))}
      {traffic > 0.01 ? <Traffic frame={frame} amount={traffic} day={day} /> : null}
      {air > 0.01 ? <AirTraffic frame={frame} amount={air} /> : null}
      {hub > 0.01 ? <TrafficHub frame={frame} amount={hub} /> : null}
    </group>
  );
};

const fogColor = (a: SkyKind, b: SkyKind, day: number) => {
  const c: Record<SkyKind, string> = {night: '#0b1830', threat: '#2a0f1a', day: '#cfe2f3', sunrise: '#e7a08a'};
  return '#' + new THREE.Color(c[a]).lerp(new THREE.Color(c[b]), day).getHexString();
};

const SkyFade: React.FC<{kind: SkyKind; opacity: number}> = ({kind, opacity}) => {
  // second dome, cross-faded over the first
  const radius = 395;
  const geo = useMemo(() => new THREE.SphereGeometry(radius, 48, 32), []);
  const material = useMemo(() => new THREE.MeshBasicMaterial({side: THREE.BackSide, fog: false, transparent: true, depthWrite: false}), []);
  const tex = useMemo(() => SkyDomeTexture(kind), [kind]);
  material.map = tex;
  material.opacity = opacity;
  material.needsUpdate = true;
  return <mesh geometry={geo} material={material} renderOrder={-9} />;
};
const SkyDomeTexture = (k: SkyKind) => SKY_TEX[k]();

// ------------------------------------------------------------------ traffic
const POD = roundBox(1.9, 1.0, 3.6, 0.45);
const Traffic: React.FC<{frame: number; amount: number; day: number}> = ({frame, amount, day}) => {
  const t = frame / 30;
  const body = mat('#eef2f7', {rough: 0.2, metal: 0.6, clearcoat: 1});
  const glass = mat('#0b1320', {rough: 0.05, metal: 0.5, clearcoat: 1});
  const pods = [];
  for (let k = 0; k < 18; k++) {
    const lane = k % 4; // two lanes each way
    const dir = lane < 2 ? -1 : 1;
    const x = [-4.2, -1.8, 1.8, 4.2][lane];
    const speed = 9 + (k % 3);
    const z = (((k * 23.7 + t * speed * -dir) % 220) + 220) % 220;
    const zz = dir < 0 ? 20 - z : -200 + z;
    if (rand(k + 9) > amount * 1.05) continue;
    pods.push(
      <group key={k} position={[x, 0.55, zz]} rotation={[0, dir < 0 ? Math.PI : 0, 0]}>
        <mesh geometry={POD} material={body} castShadow />
        <mesh geometry={roundBox(1.7, 0.45, 2.2, 0.2)} material={glass} position={[0, 0.3, 0.2]} />
        <mesh geometry={BOX} material={hdr('#5cc8ff', 3)} scale={[1.7, 0.06, 0.05]} position={[0, -0.05, 1.8]} />
        <mesh geometry={BOX} material={hdr('#ff5a5a', 2.5 * (1 - day * 0.5))} scale={[1.7, 0.06, 0.05]} position={[0, -0.05, -1.8]} />
      </group>,
    );
  }
  return <group>{pods}</group>;
};

const AirTraffic: React.FC<{frame: number; amount: number}> = ({frame, amount}) => {
  const t = frame / 30;
  const items = [];
  for (let k = 0; k < 10; k++) {
    if (rand(k + 30) > amount) continue;
    const y = 22 + (k % 4) * 9;
    const x = -30 + rand(k + 40) * 60;
    const z = -40 - (((k * 37 + t * (12 + k)) % 200));
    items.push(
      <group key={k} position={[x, y, z]}>
        <mesh geometry={roundBox(2.4, 0.7, 4, 0.35)} material={mat('#f4f6fa', {rough: 0.2, metal: 0.6})} />
        <mesh geometry={BOX} material={hdr('#7fd6ff', 3)} scale={[2.2, 0.08, 0.08]} position={[0, -0.1, 2]} />
      </group>,
    );
  }
  return <group>{items}</group>;
};

/** Slender AI traffic hub at the end of the avenue with rotating rings and data beams. */
export const HUB_POS: V3 = [0, 0, -70];
const TrafficHub: React.FC<{frame: number; amount: number}> = ({frame, amount}) => {
  const h = 70;
  return (
    <group position={HUB_POS} scale={[1, Math.max(0.001, amount), 1]}>
      <mesh geometry={CYL} material={mat('#e9eef4', {rough: 0.25, metal: 0.6})} scale={[2.2, h, 2.2]} position={[0, h / 2, 0]} castShadow />
      <mesh geometry={CYL} material={hdr('#5cc8ff', 2.6)} scale={[2.25, 1.2, 2.25]} position={[0, h * 0.82, 0]} />
      <mesh geometry={SPHERE} material={hdr('#9fe3ff', 3)} scale={2.6} position={[0, h + 2, 0]} />
      {[0.55, 0.7, 0.85].map((y, i) => (
        <HoloRing key={y} radius={7 + i * 3} frame={frame + i * 20} speed={0.3 + i * 0.15} intensity={2.4} width={0.12} position={[0, h * y, 0]} rotation={[Math.PI / 2, 0, 0]} />
      ))}
    </group>
  );
};
