// SCENE 4 — "Think about it. AI can help doctors detect diseases earlier, help scientists
// discover new medicines, improve education, make transportation smarter, and solve
// problems that once seemed impossible."
// Five vignettes, each cut on its words. They are exported so the finale montage can
// revisit them.
import React, {useMemo} from 'react';
import * as THREE from 'three';
import {Android} from '../components/Android';
import {City, HUB_POS} from '../components/City';
import {CameraRig} from '../components/CameraRig';
import {HoloPanel, HoloRing, LightShaft, Particles, Pool, SkyDome} from '../components/Holo';
import {PostFX} from '../components/PostFX';
import {Desk, LabTable, Plant, Room} from '../components/Sets';
import {CONFUSED, CURIOUS, DOCTOR, FOCUS, HERO, HOPE, REALIZE, SCIENTIST, Stickman, STUDENT} from '../components/Stickman';
import {Cam, env, hash, kf, kfv, ramp, toward} from '../lib/anim';
import {bodyScan} from '../lib/holoArt';
import {GLOW_SPRITE} from '../lib/textures';
import {BOX, CYL, hdr, mat, roundBox, SPHERE, torus} from '../lib/geo';
import {addPose, V3} from '../lib/rig';
import {SCENES, W} from '../timeline';
import {aface, aiAt, alive, at, G, mixFace, sface, sitAt} from './cast';

const S4 = SCENES.s4;
export const CUTS4 = () => ({
  med: S4.from,
  sci: W(5, 'help', 1) - 3,
  edu: W(5, 'improve') - 3,
  trans: W(5, 'make') - 3,
  globe: W(5, 'and') - 3,
  end: S4.to,
});

const camOf = (f: number, a: number, b: number, from: Cam, to: Cam): Cam => {
  const t = ramp(f, a, b, (x) => x * (2 - x));
  const pos = kfv(t, [[0, from.pos], [1, to.pos]], (x) => x);
  const tgt = kfv(t, [[0, from.tgt], [1, to.tgt]], (x) => x);
  return {pos, tgt, fov: from.fov + (to.fov - from.fov) * t};
};
const dist = (c: Cam) => Math.hypot(c.pos[0] - c.tgt[0], c.pos[1] - c.tgt[1], c.pos[2] - c.tgt[2]);

// ------------------------------------------------------------------ medicine
export const Medicine: React.FC<{f: number; a: number; b: number; found?: number; future?: boolean}> = ({f, a, b, found, future}) => {
  const detect = found ?? ramp(f, a + (b - a) * 0.35, a + (b - a) * 0.6);
  let doc = alive(at([-0.5, 0, 0.3], 0.7), f, 5);
  doc = toward(doc, G.chin, 1 - detect * 0.7);
  doc = toward(doc, G.touchR, detect * 0.8);
  doc = addPose(doc, {lean: 0.1 * detect, head: [0.05 + 0.12 * Math.max(0, Math.sin((f - a) * 0.25)) * env(f, a + (b - a) * 0.7, b + 20, 4, 4), 0, 0]});
  let ai = alive(aiAt([0.6, 0, 0.05], -0.75), f, 3);
  ai = toward(ai, {shR: [-1.3, 0.25, -0.15], elR: -0.3, wrR: [0.3, 0, 0], fistR: 0.3}, 1);
  const cam = camOf(f, a, b, {pos: [0.15, 1.55, 4.6], tgt: [0, 1.3, -0.3], fov: 46}, {pos: [-0.2, 1.58, 1.4], tgt: [-0.07, 1.55, -0.4], fov: 38});
  return (
    <>
      <Room w={7} d={6} h={3.1} floor="#1c2a30" wall="#24343c" floorRough={0.2} ceilingLights={0.9} stripColor="#7ee0d0" stripI={1.6} />
      <hemisphereLight args={['#bfe3ff', '#20303a', 0.55]} />
      <spotLight position={[0.5, 3.2, 3]} angle={0.6} penumbra={0.8} intensity={30} distance={10} color="#eef6ff" castShadow />
      <pointLight position={[0, 1.6, 0.3]} intensity={5} distance={4} color="#7fd6ff" />
      {/* holo projector and the body scan */}
      <mesh geometry={CYL} material={mat('#e6edf2', {rough: 0.3})} scale={[0.45, 0.2, 0.45]} position={[0, 0.1, -0.4]} castShadow />
      <mesh geometry={CYL} material={hdr('#5cc8ff', 2.4)} scale={[0.4, 0.01, 0.4]} position={[0, 0.205, -0.4]} />
      <LightShaft from={[0, 0.22, -0.4]} length={1.9} radius={0.42} color="#5cc8ff" opacity={0.12} tilt={[Math.PI, 0, 0]} />
      <HoloPanel w={0.8} h={1.75} res={420} position={[0, 1.25, -0.4]} draw={(g, Wd, Hd) => bodyScan(g, Wd, Hd, f / 30, detect)} drawKey={`${Math.floor(f / 2)}_${detect.toFixed(2)}`} intensity={1.7} />
      {detect > 0.05 ? <HoloRing radius={0.09 + 0.05 * (1 - detect)} frame={f} position={[-0.068, 1.6, -0.36]} intensity={2.4} color="#ffb04a" segments={4} width={0.006} /> : null}
      {/* the AI's scan beam to the spot */}
      <mesh geometry={CYL} material={hdr('#9fe3ff', 3, 0.6 * detect, true)} scale={[0.006, 0.6, 0.006]} position={[0.22, 1.55, -0.22]} rotation={[0.3, 0, 1.3]} />
      <Plant position={[-2.6, 0, -2.4]} s={1.2} />
      <Stickman pose={doc} face={sface(f, mixFace(FOCUS, future ? HOPE : REALIZE, detect), 5)} outfit={DOCTOR} />
      <Android pose={ai} face={aface(f, {eye: detect > 0.5 ? 'calm' : 'scan', warmth: 1, glow: 1.1})} />
      <CameraRig cam={cam} />
      <PostFX fx={{focus: dist(cam), bokeh: 2.2, bloom: 0.9, threshold: 0.9, vignette: 0.45}} />
    </>
  );
};

// ------------------------------------------------------------------ science
const Molecule: React.FC<{seed: number; color: string; i: number; position: V3; rot: number; scale?: number}> = ({seed, color, i, position, rot, scale = 1}) => {
  const atoms = useMemo(() => {
    const out: V3[] = [[0, 0, 0]];
    for (let k = 1; k < 7; k++) {
      const p = out[Math.floor(hash(seed + k) * k)];
      const th = hash(seed + k * 3) * Math.PI * 2;
      const ph = Math.acos(2 * hash(seed + k * 5) - 1);
      out.push([p[0] + 0.12 * Math.sin(ph) * Math.cos(th), p[1] + 0.12 * Math.cos(ph), p[2] + 0.12 * Math.sin(ph) * Math.sin(th)]);
    }
    return out;
  }, [seed]);
  return (
    <group position={position} rotation={[0.4, rot, 0.2]} scale={scale}>
      {atoms.map((p, k) => (
        <mesh key={k} geometry={SPHERE} material={hdr(k === 0 ? '#ffffff' : color, k === 0 ? 3 : 2, 0.95, true)} scale={k === 0 ? 0.035 : 0.025} position={p} />
      ))}
      {atoms.slice(1).map((p, k) => {
        const q = atoms[Math.floor(hash(seed + k + 1) * (k + 1))];
        const mid: V3 = [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2, (p[2] + q[2]) / 2];
        const d = new THREE.Vector3(p[0] - q[0], p[1] - q[1], p[2] - q[2]);
        const len = d.length();
        const quat = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.normalize());
        return <mesh key={`b${k}`} geometry={CYL} material={hdr(color, 1.4, 0.7, true)} scale={[0.006, len, 0.006]} position={mid} quaternion={quat} />;
      })}
      <group>{i < 0 ? null : null}</group>
    </group>
  );
};

export const Science: React.FC<{f: number; a: number; b: number; future?: boolean}> = ({f, a, b, future}) => {
  const found = future ? 1 : ramp(f, a + (b - a) * 0.5, a + (b - a) * 0.72);
  const scan = (f - a) / 30;
  const sci = (x: number, rot: number, seed: number) => {
    let p = alive(at([x, 0, 0.05], rot), f, seed);
    p = toward(p, G.console, 0.5 * (1 - found));
    p = toward(p, {shL: [-1.3, 0, 0.5], elL: -0.6, shR: [-1.3, 0, -0.5], elR: -0.6, fistL: 0, fistR: 0}, found * (seed % 2 ? 1 : 0.4));
    p = addPose(p, {lean: 0.08 + 0.06 * found, head: [-0.2, 0, 0]});
    return <Stickman key={seed} pose={p} face={sface(f, mixFace(FOCUS, REALIZE, found), seed)} outfit={SCIENTIST} />;
  };
  const cam = camOf(f, a, b, {pos: [0.4, 1.2, 2.6], tgt: [0, 1.35, -0.5], fov: 48}, {pos: [0.2, 1.3, 1.6], tgt: [0, 1.45, -0.5], fov: 44});
  const mols = [0, 1, 2, 3, 4].map((k) => {
    const ang = scan * 0.6 + (k / 5) * Math.PI * 2;
    const isHit = k === 2;
    const r = isHit ? 0.42 * (1 - found) : 0.42;
    const pos: V3 = [Math.sin(ang) * r, 1.5 + (isHit ? 0.05 * found : Math.sin(ang * 2) * 0.05), -0.5 + Math.cos(ang) * r * 0.6];
    const color = isHit && found > 0.4 ? '#5cf2a0' : '#5cc8ff';
    return <Molecule key={k} seed={k * 11 + 3} color={color} i={k} position={pos} rot={scan * (0.8 + k * 0.1)} scale={isHit ? 1 + 0.6 * found : 1 - 0.4 * found} />;
  });
  return (
    <>
      <Room w={8} d={7} h={3.2} floor="#161d26" wall="#1f2733" floorRough={0.2} ceilingLights={0.8} stripColor="#7fd6ff" stripI={1.8} />
      <hemisphereLight args={['#bcd8ff', '#151b24', 0.5]} />
      <spotLight position={[-1, 3.2, 2.5]} angle={0.6} penumbra={0.8} intensity={28} distance={10} color="#eef6ff" castShadow />
      <pointLight position={[0, 1.6, -0.4]} intensity={6 + 6 * found} distance={3} color={found > 0.4 ? '#7cf0b0' : '#7fd6ff'} />
      <LabTable position={[0, 0, -0.5]} w={1.6} d={0.8} />
      <mesh geometry={CYL} material={hdr('#5cc8ff', 2)} scale={[0.35, 0.01, 0.35]} position={[0, 0.92, -0.5]} />
      <LightShaft from={[0, 0.93, -0.5]} length={0.8} radius={0.35} color="#5cc8ff" opacity={0.1} tilt={[Math.PI, 0, 0]} />
      {mols}
      <HoloRing radius={0.55} frame={f} position={[0, 1.5 + 0.25 * Math.sin(scan * 2.5), -0.5]} rotation={[Math.PI / 2, 0, 0]} intensity={2} width={0.006} />
      {/* the new medicine */}
      {found > 0.6 ? (
        <group position={[0, 1.55, -0.5]} rotation={[0, scan, 0.5]} scale={ramp(f, a + (b - a) * 0.68, a + (b - a) * 0.82) + (future ? 1 : 0)}>
          <mesh geometry={new THREE.CapsuleGeometry(0.035, 0.07, 8, 16)} material={hdr('#ffd27a', 2.6)} rotation={[0, 0, Math.PI / 2]} />
          <mesh geometry={SPHERE} material={hdr('#ffd27a', 1.5, 0.25, true)} scale={0.14} />
        </group>
      ) : null}
      {sci(-0.55, 0.5, 7)}
      {sci(0.58, -0.5, 8)}
      <CameraRig cam={cam} />
      <PostFX fx={{focus: dist(cam), bokeh: 2.6, bloom: 1.1, threshold: 0.85, vignette: 0.45}} />
    </>
  );
};

// ------------------------------------------------------------------ education
export const Education: React.FC<{f: number; a: number; b: number; future?: boolean}> = ({f, a, b, future}) => {
  const get = future ? 1 : ramp(f, a + (b - a) * 0.45, a + (b - a) * 0.75);
  let st = alive(sitAt([0, 0, 0], 0), f, 9);
  st = toward(st, G.type, 0.6);
  st = toward(st, {shR: [-2.4, 0.2, -0.3], elR: -0.3, fistR: 0.6, pointR: 1}, get * 0.9);
  st = addPose(st, {head: [-0.25, 0, 0], lean: 0.05});
  let ai = alive(aiAt([-0.95, 0, -0.5], 0.7), f, 3);
  ai = toward(ai, {shR: [-1.2, 0.2, -0.3], elR: -0.5, wrR: [0.4, 0, 0], fistR: 0}, 1);
  const t = (f - a) / 30;
  const model: V3 = [-0.05, 1.45, -0.45];
  const cam = camOf(f, a, b, {pos: [0.9, 1.3, 1.8], tgt: [-0.15, 1.25, -0.3], fov: 42}, {pos: [0.55, 1.2, 1.05], tgt: [-0.05, 1.22, -0.2], fov: 40});
  return (
    <>
      <Room w={7} d={6} h={3} floor="#3a2d24" wall="#3b3530" floorRough={0.4} ceilingLights={0.5} lightColor="#fff2dc" />
      <hemisphereLight args={['#ffe6c8', '#2a2018', 0.5]} />
      <spotLight position={[1.5, 3, 2.5]} angle={0.6} penumbra={0.8} intensity={26} distance={10} color="#ffe9cc" castShadow />
      <pointLight position={model} intensity={4} distance={3} color="#7fd6ff" />
      <Desk position={[0, 0, 0.45]} rotation={[0, Math.PI, 0]} color="#d9c4a8">
        <mesh geometry={roundBox(0.3, 0.02, 0.22, 0.01)} material={mat('#fbfbf7')} position={[0.2, 0.01, 0]} />
      </Desk>
      {/* the AI tutor's 3D model: a planet system the student finally understands */}
      <group position={model}>
        <mesh geometry={SPHERE} material={hdr('#ffd27a', 2.6)} scale={0.07} />
        {[0.16, 0.26, 0.36].map((r, k) => (
          <group key={r} rotation={[0.35, 0, 0]}>
            <mesh geometry={torus(r, 0.002, Math.PI * 2, 64)} material={hdr('#5cc8ff', 1.6, 0.7, true)} rotation={[Math.PI / 2, 0, 0]} />
            <mesh geometry={SPHERE} material={hdr(['#7fd6ff', '#7cf0b0', '#c792ea'][k], 2.4)} scale={0.025 + k * 0.006} position={[Math.cos(t * (1.6 - k * 0.4) + k * 2) * r, 0, Math.sin(t * (1.6 - k * 0.4) + k * 2) * r]} />
          </group>
        ))}
        <HoloRing radius={0.45} frame={f} rotation={[Math.PI / 2 + 0.35, 0, 0]} intensity={1.4} width={0.004} />
      </group>
      <Particles frame={f} count={60} box={[[-0.6, 1.0, -0.9], [0.5, 1.9, 0]]} size={0.02} intensity={2} />
      <Plant position={[2.4, 0, -2.2]} s={1.1} />
      <Stickman pose={st} face={sface(f, {...mixFace(CONFUSED, future ? HOPE : REALIZE, get), lookY: 0.5, lookX: 0.2}, 9)} outfit={STUDENT} />
      <Android pose={ai} face={aface(f, {eye: get > 0.6 ? 'happy' : 'calm', warmth: 1})} />
      <CameraRig cam={cam} />
      <PostFX fx={{focus: dist(cam), bokeh: 2.4, bloom: 1.0, threshold: 0.85, vignette: 0.45}} />
    </>
  );
};

// ------------------------------------------------------------------ transportation
export const Transport: React.FC<{f: number; a: number; b: number; sky?: 'day' | 'sunrise'}> = ({f, a, b, sky = 'day'}) => {
  const cam = camOf(f, a, b, {pos: [9, 26, 28], tgt: [0, 2, -40], fov: 50}, {pos: [6, 20, 12], tgt: [0, 6, -55], fov: 48});
  const t = f / 30;
  // data links from the hub to the pods
  const links = Array.from({length: 6}).map((_, k) => {
    const z = -10 - ((k * 23 + t * 10) % 50);
    const x = [-4.2, -1.8, 1.8, 4.2][k % 4];
    const from = new THREE.Vector3(HUB_POS[0], 55, HUB_POS[2]);
    const to = new THREE.Vector3(x, 1.2, z);
    const mid = from.clone().add(to).multiplyScalar(0.5);
    const d = to.clone().sub(from);
    const quat = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.clone().normalize());
    return <mesh key={k} geometry={CYL} material={hdr('#7fd6ff', 2.2, 0.35, true)} scale={[0.05, d.length(), 0.05]} position={[mid.x, mid.y, mid.z]} quaternion={quat} />;
  });
  return (
    <>
      <City frame={f} day={1} skyA="night" skyB={sky} green={1} traffic={1} air={1} hub={1} fogNear={40} fogFar={330} />
      <hemisphereLight args={['#e6f2ff', '#8a96a3', 1.0]} />
      <directionalLight position={[-40, 60, 30]} intensity={2.6} color="#fff4e2" castShadow shadow-mapSize={[2048, 2048]} shadow-camera-left={-40} shadow-camera-right={40} shadow-camera-top={40} shadow-camera-bottom={-40} shadow-camera-far={220} />
      {links}
      <CameraRig cam={cam} />
      <PostFX fx={{focus: 40, bokeh: 0.6, bloom: 0.9, threshold: 0.9, vignette: 0.45}} />
    </>
  );
};

// ------------------------------------------------------------------ the globe: solving problems
const GLOBE_N = 2600;
const land = (x: number, y: number, z: number) =>
  Math.sin(x * 3.1 + 1.3) * Math.cos(y * 2.7 - 0.4) + Math.sin(z * 3.7 + y * 1.9) * 0.8 + Math.sin(x * 7.1 + z * 5.3) * 0.25;

export const Globe: React.FC<{f: number; clean: number; position?: V3; r?: number}> = ({f, clean, position = [0, 0, 0], r = 1}) => {
  const {geo, polluted} = useMemo(() => {
    const g = new THREE.BufferGeometry();
    const pos = new Float32Array(GLOBE_N * 3);
    const isLand: boolean[] = [];
    const pol: number[] = [];
    for (let i = 0; i < GLOBE_N; i++) {
      const yy = 1 - (i / (GLOBE_N - 1)) * 2;
      const rad = Math.sqrt(1 - yy * yy);
      const th = i * 2.39996;
      const x = Math.cos(th) * rad;
      const z = Math.sin(th) * rad;
      pos.set([x, yy, z], i * 3);
      const l = land(x, yy, z) > 0.35;
      isLand.push(l);
      pol.push(l && hash(i * 0.37) < 0.55 ? hash(i * 1.7) : -1);
    }
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    g.setAttribute('color', new THREE.BufferAttribute(new Float32Array(GLOBE_N * 3), 3));
    return {geo: g, polluted: pol, land: isLand};
  }, []);
  useMemo(() => {
    const c = geo.getAttribute('color') as THREE.BufferAttribute;
    const p = geo.getAttribute('position') as THREE.BufferAttribute;
    for (let i = 0; i < GLOBE_N; i++) {
      const l = land(p.getX(i), p.getY(i), p.getZ(i)) > 0.35;
      if (!l) {
        c.setXYZ(i, 0.12, 0.35, 0.7);
        continue;
      }
      const pv = polluted[i];
      const healed = pv < 0 || clean > pv;
      if (healed) c.setXYZ(i, 0.35, 1.6, 0.8);
      else c.setXYZ(i, 1.8, 0.35, 0.2);
    }
    c.needsUpdate = true;
  }, [geo, polluted, clean]);
  const material = useMemo(
    () => new THREE.PointsMaterial({size: 0.05, vertexColors: true, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, map: GLOW_SPRITE()}),
    [],
  );
  const t = f / 30;
  return (
    <group position={position} scale={r}>
      <group rotation={[0.35, t * 0.25, 0]}>
        <points geometry={geo} material={material} />
        <mesh geometry={SPHERE} material={hdr('#0d3a66', 0.6, 0.25, true)} scale={0.98} />
        {/* energy links between regions, appearing as the world heals */}
        {Array.from({length: 7}).map((_, k) => (
          <mesh key={k} geometry={torus(1.02, 0.004, Math.PI * (0.25 + 0.1 * (k % 3)) * Math.min(1, clean * 1.4), 32)} material={hdr('#ffd27a', 2.4, 0.9, true)} rotation={[hash(k) * 3, hash(k + 9) * 3, hash(k + 4) * 3]} />
        ))}
      </group>
      <HoloRing radius={1.35} frame={f} rotation={[Math.PI / 2 + 0.25, 0, 0]} intensity={2} width={0.008} />
      <group rotation={[0, 0, t * 0.6]}>
        <mesh geometry={torus(1.18, 0.006, Math.PI * 2, 96)} material={hdr('#5cc8ff', 1.8, 0.8, true)} rotation={[0.2 + Math.sin(t) * 0.4, 0, 0]} />
      </group>
    </group>
  );
};

export const Solve: React.FC<{f: number; a: number; b: number}> = ({f, a, b}) => {
  const clean = ramp(f, a + (b - a) * 0.2, b - 8, (x) => x);
  const hero = addPose(alive(at([-0.45, 0, 1.6], Math.PI), f, 1), {head: [-0.35, 0, 0]});
  const ai = addPose(alive(aiAt([0.5, 0, 1.6], Math.PI), f, 3), {head: [-0.3, 0, 0]});
  const ang = kf(f, [[a, -0.25], [b, 0.25]], (x) => x);
  const cam: Cam = {pos: [Math.sin(ang) * 4.6, 0.9, 1.6 + Math.cos(ang) * 4.6 * 0.6 + 1.2], tgt: [0, 2.4, -0.5], fov: 50};
  return (
    <>
      <SkyDome kind="night" brightness={0.6} />
      <fog attach="fog" args={['#05101f', 6, 30]} />
      <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
        <planeGeometry args={[60, 60]} />
        <meshStandardMaterial color="#070b12" roughness={0.2} metalness={0.6} />
      </mesh>
      <Pool position={[0, 0.01, -0.5]} size={6} intensity={0.7} />
      <hemisphereLight args={['#2a4a7a', '#020306', 0.4]} />
      <pointLight position={[0, 2.5, -0.5]} intensity={30} distance={10} color="#5cc8ff" />
      <Globe f={f} clean={clean} position={[0, 2.5, -0.5]} r={1.55} />
      <Particles frame={f} count={160} box={[[-4, 0, -4], [4, 5, 3]]} size={0.05} intensity={2} />
      <Stickman pose={hero} face={sface(f, {...CURIOUS, lookY: 1}, 1)} outfit={HERO} />
      <Android pose={ai} face={aface(f, {eye: 'scan', warmth: 1})} />
      <CameraRig cam={cam} />
      <PostFX fx={{focus: 4.2, bokeh: 2.2, bloom: 1.5, threshold: 0.75, vignette: 0.6}} />
    </>
  );
};

export const Scene4: React.FC<{frame: number}> = ({frame: f}) => {
  const c = CUTS4();
  if (f < c.sci) return <Medicine f={f} a={c.med} b={c.sci} />;
  if (f < c.edu) return <Science f={f} a={c.sci} b={c.edu} />;
  if (f < c.trans) return <Education f={f} a={c.edu} b={c.trans} />;
  if (f < c.globe) return <Transport f={f} a={c.trans} b={c.globe} />;
  return <Solve f={f} a={c.globe} b={c.end} />;
};

void BOX;
void HERO;
