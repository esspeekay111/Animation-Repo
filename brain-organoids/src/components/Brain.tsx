// Holographic human brain (folded hemispheres, cerebellum, brain stem) with an internal
// network of glowing connections, illuminated white-matter pathways, and the open
// "neural space" the camera dives into.
import React, {useMemo} from 'react';
import * as THREE from 'three';
import {boxPoints, brainGeo, brainPoints, network, tubes} from '../lib/bio';
import {hash} from '../lib/anim';
import {rng} from '../lib/noise';
import {V3} from '../lib/rig';
import {holo} from '../lib/shaders';
import {CurvePulses, GlowPoints, GP, rgb, useNeurite} from './Bio';

const T = (f: number) => f / 30;

// ------------------------------------------------------------------ pathways
const v = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
const PATHS = (): THREE.CatmullRomCurve3[] => {
  const out: THREE.CatmullRomCurve3[] = [];
  const r = rng(77);
  const j = (s = 0.04) => (r() - 0.5) * s;
  for (let b = 0; b < 2; b++) {
    // corpus callosum: arcs joining the two hemispheres
    for (const z of [-0.55, -0.2, 0.15, 0.5]) out.push(new THREE.CatmullRomCurve3([v(-0.78, 0.28 + j(), z + j()), v(-0.3, 0.36, z + j()), v(0, 0.3 + j(), z), v(0.3, 0.36, z + j()), v(0.78, 0.28 + j(), z + j())]));
    for (const s of [1, -1]) {
      // arcuate fasciculus: frontal lobe arching back and down into the temporal lobe
      out.push(new THREE.CatmullRomCurve3([v(s * 0.72, 0.25 + j(), 0.75), v(s * 0.86, 0.42 + j(), 0.2), v(s * 0.86, 0.3 + j(), -0.35), v(s * 0.9, -0.05, -0.2 + j()), v(s * 0.9, -0.3 + j(), 0.18)]));
      // corticospinal tract: top of the brain down into the stem
      out.push(new THREE.CatmullRomCurve3([v(s * (0.35 + j(0.2)), 0.82, 0.05 + j(0.2)), v(s * 0.3, 0.35, -0.05), v(s * 0.12, -0.1, -0.2), v(s * 0.04, -0.6, -0.38), v(0, -0.95, -0.47)]));
      // optic radiation: middle to the occipital pole
      out.push(new THREE.CatmullRomCurve3([v(s * 0.25, -0.02, 0.25), v(s * 0.55, 0.05 + j(), -0.3), v(s * 0.5, 0.15 + j(), -0.8), v(s * 0.35, 0.18, -1.2)]));
      // cingulum: along the inner wall, front to back
      out.push(new THREE.CatmullRomCurve3([v(s * 0.14, 0.15, 1.0), v(s * 0.15, 0.55 + j(), 0.45), v(s * 0.15, 0.6 + j(), -0.2), v(s * 0.15, 0.4, -0.85)]));
    }
  }
  return out;
};

// ------------------------------------------------------------------ hologram brain
export const HoloBrain: React.FC<{
  frame: number;
  position?: V3;
  rotation?: V3;
  scale?: number;
  reveal?: number; // 0..1 builds up from the bottom
  intensity?: number;
  color?: string;
  net?: number; // internal network brightness
  paths?: number; // 0..1 pathways light up (grow)
  pathColor?: string;
  folds?: number;
}> = ({frame, position, rotation, scale = 1, reveal = 1, intensity = 1, color = '#4fd2ff', net = 1, paths = 0, pathColor = '#ffd27a', folds = 1}) => {
  const geo = brainGeo();
  const shell = useMemo(() => holo(color), [color]);
  shell.uniforms.uTime.value = T(frame);
  shell.uniforms.uReveal.value = reveal;
  shell.uniforms.uIntensity.value = intensity;
  shell.uniforms.uFolds.value = folds;
  // internal network
  const nodes = brainPoints(170, 7);
  const nw = network('brain', nodes, 3, 0.5, 3, 0.22, 8);
  const lineMat = useMemo(() => new THREE.LineBasicMaterial({color: new THREE.Color(color).multiplyScalar(1.4), transparent: true, opacity: 0.5, blending: THREE.AdditiveBlending, depthWrite: false}), [color]);
  lineMat.opacity = 0.3 * net * intensity * Math.min(1, reveal * 1.5);
  const t = T(frame);
  const nodePts: GP[] =
    net > 0.01
      ? nodes.map((p, i) => {
          const fl = Math.exp(-(((t * (0.5 + hash(i) * 0.6) + hash(i + 3)) % 1) * 9));
          return {p, c: rgb(i % 4 === 0 ? '#ff9bea' : '#9fe8ff', (0.25 + 1.6 * fl) * net * intensity), s: 0.7 + 0.6 * fl};
        })
      : [];
  // pathways
  const curves = useMemo(PATHS, []);
  const pgeo = tubes('paths', curves, 0.0055, 40, 5);
  const pm = useNeurite({color: pathColor, colorI: 0.8, tip: '#fff3d6', tipI: 2.2, additive: true, pulseFreq: 3, pulseSpeed: 0.7});
  pm.uniforms.uGrow.value = paths;
  pm.uniforms.uTime.value = t;
  pm.uniforms.uPulse.value = paths > 0.5 ? 1 : 0;
  return (
    <group position={position} rotation={rotation} scale={scale}>
      {net > 0.01 ? <lineSegments geometry={nw.lines} material={lineMat} /> : null}
      {net > 0.01 ? <GlowPoints pts={nodePts} size={0.07} /> : null}
      {net > 0.01 ? <CurvePulses frame={frame} curves={nw.curves} color="#c8f6ff" k={2.4 * net * intensity} every={3} size={0.07} /> : null}
      {paths > 0.001 ? <mesh geometry={pgeo} material={pm} /> : null}
      {paths > 0.3 ? <CurvePulses frame={frame} curves={curves} color="#fff0c8" k={3 * (paths - 0.3)} every={2} size={0.09} speed={0.45} upto={Math.min(1, paths)} /> : null}
      <mesh geometry={geo} material={shell} />
    </group>
  );
};

// ------------------------------------------------------------------ neural space (the dive)
/** A wide 3D web of neurons and glowing connections for the camera to fly through. */
export const NeuralSpace: React.FC<{frame: number; color?: string; k?: number; position?: V3; seed?: number; box?: [V3, V3]; n?: number}> = ({
  frame,
  color = '#46d6ff',
  k = 1,
  position,
  seed = 5,
  box = [[-4, -6, -16], [4, 6, 4]],
  n = 190,
}) => {
  const nodes = boxPoints(n, seed, box[0], box[1]);
  const nw = network(`space_${seed}_${n}`, nodes, 3, 3.2, seed, 0.35, 14);
  const geo = tubes(`space_${seed}_${n}`, nw.curves, 0.018, 14, 5, 0.6);
  const m = useNeurite({color, colorI: 0.9, tip: '#d8f8ff', tipI: 2.4, additive: true, pulseFreq: 1.5, pulseSpeed: 0.9});
  m.uniforms.uTime.value = T(frame);
  m.uniforms.uPulse.value = 1;
  m.uniforms.uColor.value.set(color).multiplyScalar(0.9 * k);
  const t = T(frame);
  const pts: GP[] = nodes.map((p, i) => {
    const fl = Math.exp(-(((t * (0.6 + hash(i) * 0.5) + hash(i + 1)) % 1) * 7));
    return {p, c: rgb(i % 5 === 0 ? '#ff8fe0' : '#8fe8ff', (1.2 + 2.5 * fl) * k), s: 1 + 0.5 * fl};
  });
  return (
    <group position={position}>
      <mesh geometry={geo} material={m} />
      <GlowPoints pts={pts} size={0.28} />
      <CurvePulses frame={frame} curves={nw.curves} color="#e0fbff" k={3 * k} every={2} size={0.16} speed={0.5} />
    </group>
  );
};
