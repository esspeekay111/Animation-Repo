// Small animated props: laptop, burger, report, flying paper, calculator, batteries,
// termination letter, coffee mug and confetti.
import React, {useLayoutEffect, useMemo, useRef} from 'react';
import * as THREE from 'three';
import {BOX, capsule, CYL, glow, mat, PLANE, roundBox, SPHERE, torus} from '../lib/geo';
import {
  drawCalcDisplay,
  drawLaptop,
  lazy,
  LaptopState,
  mugLogo,
  paperPage,
  reportCover,
  terminationLetter,
  useCanvasTexture,
} from '../lib/textures';

// ------------------------------------------------------------------ laptop
export const Laptop: React.FC<{state: LaptopState; open?: number; logo?: string}> = ({state, open = 1, logo = '#9fb6dd'}) => {
  const tex = useCanvasTexture(512, 320, (g) => drawLaptop(g, state), `${state.mode}_${state.t.toFixed(3)}_${(state.p ?? 0).toFixed(3)}`);
  const alu = mat('#c9ced6', {rough: 0.32, metal: 0.65});
  // lid mesh rests pointing up; +PI/2 = closed over the keyboard, open leans back ~16 deg
  const lidAngle = Math.PI / 2 - (Math.PI / 2 + 0.28) * open;
  return (
    <group>
      <mesh geometry={roundBox(0.36, 0.018, 0.25, 0.008)} material={alu} position={[0, 0.009, 0]} castShadow receiveShadow />
      <mesh geometry={BOX} material={mat('#1d2129', {rough: 0.7})} scale={[0.31, 0.002, 0.12]} position={[0, 0.019, -0.02]} />
      <mesh geometry={BOX} material={mat('#2a2f39', {rough: 0.5})} scale={[0.1, 0.002, 0.06]} position={[0, 0.019, 0.075]} />
      {/* lid hinged on the far edge (toward -z) */}
      <group position={[0, 0.018, -0.12]} rotation={[lidAngle, 0, 0]}>
        <mesh geometry={roundBox(0.36, 0.24, 0.012, 0.006)} material={alu} position={[0, 0.12, -0.006]} castShadow />
        {/* screen faces the user (+z side of the lid when open toward the user) */}
        <mesh geometry={PLANE} position={[0, 0.122, 0.0012]} scale={[0.33, 0.205, 1]}>
          <meshBasicMaterial map={tex} toneMapped={false} />
        </mesh>
        {/* logo on the back */}
        <mesh geometry={SPHERE} material={glow(logo, 0.9)} scale={[0.022, 0.022, 0.002]} position={[0, 0.12, -0.013]} />
      </group>
    </group>
  );
};

// ------------------------------------------------------------------ burger
export const Burger: React.FC<{bites?: number}> = ({bites = 0}) => {
  const bun = mat('#d8913d', {rough: 0.55});
  return (
    <group scale={1.15}>
      <mesh geometry={SPHERE} material={bun} scale={[0.058, 0.02, 0.058]} position={[0, 0, 0]} castShadow />
      <mesh geometry={CYL} material={mat('#5a3420', {rough: 0.8})} scale={[0.06, 0.016, 0.06]} position={[0, 0.02, 0]} castShadow />
      <mesh geometry={BOX} material={mat('#ffc928', {rough: 0.45})} scale={[0.09, 0.005, 0.09]} position={[0, 0.03, 0]} rotation={[0, 0.6, 0]} />
      <mesh geometry={SPHERE} material={mat('#4fbf3b', {rough: 0.6})} scale={[0.066, 0.008, 0.066]} position={[0, 0.036, 0]} />
      <mesh geometry={CYL} material={mat('#e2412c', {rough: 0.5})} scale={[0.05, 0.006, 0.05]} position={[0, 0.043, 0]} />
      <mesh
        geometry={new THREE.SphereGeometry(1, 24, 12, 0, Math.PI * 2, 0, Math.PI / 2)}
        material={bun}
        scale={[0.06, 0.045, 0.06]}
        position={[0, 0.046, 0]}
        castShadow
      />
      {[0, 1, 2, 3, 4, 5, 6].map((i) => (
        <mesh
          key={i}
          geometry={SPHERE}
          material={mat('#fbf1d0')}
          scale={[0.005, 0.002, 0.008]}
          position={[Math.cos(i * 2.1) * 0.03 * (i % 2 ? 1 : 0.6), 0.088 - (i % 2 ? 0.006 : 0), Math.sin(i * 2.1) * 0.03 * (i % 2 ? 1 : 0.6)]}
          rotation={[0.4, i, 0]}
        />
      ))}
      {bites > 0 ? <mesh geometry={SPHERE} material={mat('#f3e2c0')} scale={[0.03, 0.05, 0.03]} position={[0.055, 0.04, 0.0]} /> : null}
    </group>
  );
};

// ------------------------------------------------------------------ report stack
const coverTex = lazy(reportCover);
const pagesSide = (() => {
  const m = mat('#f4f1e8', {rough: 0.8});
  return m;
})();
export const Report: React.FC<{thickness?: number; open?: number}> = ({thickness = 0.12, open = 0}) => (
  <group>
    <mesh geometry={BOX} material={pagesSide} scale={[0.3, thickness, 0.4]} position={[0, thickness / 2, 0]} castShadow receiveShadow />
    {[0.25, 0.5, 0.75].map((k) => (
      <mesh key={k} geometry={BOX} material={mat('#d9d4c6', {rough: 0.8})} scale={[0.302, 0.002, 0.402]} position={[0, thickness * k, 0]} />
    ))}
    {/* cover, hinged on the left edge */}
    <group position={[-0.15, thickness + 0.002, 0]} rotation={[0, 0, open * 2.6]}>
      <mesh geometry={PLANE} position={[0.15, 0.001, 0]} rotation={[-Math.PI / 2, 0, 0]} scale={[0.3, 0.4, 1]}>
        <meshStandardMaterial map={coverTex()} roughness={0.6} side={THREE.DoubleSide} />
      </mesh>
    </group>
  </group>
);

// ------------------------------------------------------------------ flying papers
const PAGE_TEX = lazy(() => [paperPage(1), paperPage(2), paperPage(3)]);
export type PaperFlight = {start: [number, number, number]; vel: [number, number, number]; spin: [number, number, number]; t0: number};

/** Pages launched at frame t0 from `start` with velocity (m/s) and spin (rad/s); gravity + drag. */
export const FlyingPapers: React.FC<{flights: PaperFlight[]; frame: number; floor?: number}> = ({flights, frame, floor = 0.78}) => (
  <group>
    {flights.map((f, i) => {
      const t = (frame - f.t0) / 30;
      if (t < 0) return null;
      const drag = 1.6;
      const k = (1 - Math.exp(-drag * t)) / drag;
      let x = f.start[0] + f.vel[0] * k;
      let y = f.start[1] + f.vel[1] * k - 1.2 * t * t * 0.5 + 0.05 * Math.sin(t * 7 + i);
      let z = f.start[2] + f.vel[2] * k;
      const landed = y < floor;
      if (landed) y = floor + 0.003 * (i % 5);
      const spinK = landed ? Math.min(t, 0.6) : t;
      return (
        <mesh
          key={i}
          geometry={PLANE}
          position={[x, y, z]}
          rotation={landed ? [-Math.PI / 2, 0, f.spin[1] * 0.6] : [f.spin[0] * spinK, f.spin[1] * spinK, f.spin[2] * spinK]}
          scale={[0.21, 0.28, 1]}
          castShadow
        >
          <meshStandardMaterial map={PAGE_TEX()[i % 3]} roughness={0.7} side={THREE.DoubleSide} />
        </mesh>
      );
    })}
  </group>
);

// ------------------------------------------------------------------ calculator & batteries
export const Calculator: React.FC<{display: 'off' | 'loading' | 'digits'; t: number; pressed?: number}> = ({display, t, pressed = -1}) => {
  const tex = useCanvasTexture(256, 96, (g) => drawCalcDisplay(g, display, t), `${display}_${t.toFixed(2)}`);
  return (
    <group>
      <mesh geometry={roundBox(0.1, 0.018, 0.16, 0.008)} material={mat('#2d3340', {rough: 0.5})} position={[0, 0.009, 0]} castShadow receiveShadow />
      <mesh geometry={PLANE} rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.0185, -0.048]} scale={[0.08, 0.03, 1]}>
        <meshBasicMaterial map={tex} toneMapped={false} />
      </mesh>
      {Array.from({length: 16}).map((_, i) => {
        const cx = (i % 4) - 1.5;
        const cz = Math.floor(i / 4) - 1.5;
        const down = i === pressed ? -0.003 : 0;
        return (
          <mesh
            key={i}
            geometry={roundBox(0.016, 0.006, 0.014, 0.003)}
            material={mat(i % 4 === 3 ? '#f08a24' : '#cfd5de', {rough: 0.45})}
            position={[cx * 0.021, 0.02 + down, 0.012 + cz * 0.02]}
          />
        );
      })}
    </group>
  );
};

export const Battery: React.FC = () => (
  <group rotation={[0, 0, Math.PI / 2]}>
    <mesh geometry={CYL} material={mat('#b87333', {rough: 0.3, metal: 0.8})} scale={[0.008, 0.05, 0.008]} castShadow />
    <mesh geometry={CYL} material={mat('#1a1a1a', {rough: 0.4})} scale={[0.0082, 0.018, 0.0082]} position={[0, -0.016, 0]} />
    <mesh geometry={CYL} material={mat('#d0d0d0', {rough: 0.2, metal: 1})} scale={[0.003, 0.006, 0.003]} position={[0, 0.028, 0]} />
  </group>
);

// ------------------------------------------------------------------ letter & mug
const LETTER_TEX = lazy(terminationLetter);
export const Letter: React.FC = () => (
  <mesh geometry={PLANE} scale={[0.21, 0.28, 1]} castShadow>
    <meshStandardMaterial map={LETTER_TEX()} roughness={0.7} side={THREE.DoubleSide} />
  </mesh>
);

const MUG_TEX = lazy(mugLogo);
export const Mug: React.FC<{steam?: number; frame?: number}> = ({steam = 0, frame = 0}) => (
  <group>
    <mesh geometry={new THREE.CylinderGeometry(0.04, 0.036, 0.1, 32, 1, true)} position={[0, 0.05, 0]} castShadow>
      <meshStandardMaterial map={MUG_TEX()} roughness={0.35} side={THREE.DoubleSide} />
    </mesh>
    <mesh geometry={CYL} material={mat('#ffffff', {rough: 0.35})} scale={[0.036, 0.004, 0.036]} position={[0, 0.002, 0]} />
    <mesh geometry={CYL} material={mat('#3b2412', {rough: 0.2})} scale={[0.037, 0.002, 0.037]} position={[0, 0.088, 0]} />
    <mesh geometry={torus(0.024, 0.007, Math.PI * 1.3, 24)} material={mat('#ffffff', {rough: 0.35})} position={[0.045, 0.05, 0]} rotation={[0, 0, -Math.PI * 0.65]} />
    {steam > 0
      ? [0, 1, 2].map((i) => {
          const t = ((frame + i * 12) % 36) / 36;
          return (
            <mesh key={i} geometry={SPHERE} material={mat('#ffffff', {transparent: true, opacity: 0.35 * (1 - t) * steam})} scale={0.012 + t * 0.02} position={[0.008 * Math.sin(t * 6 + i), 0.11 + t * 0.12, 0]} />
          );
        })
      : null}
  </group>
);

// ------------------------------------------------------------------ confetti
const CONFETTI_COLORS = ['#ffd23f', '#ff5b5b', '#5cc8ff', '#7ee08a', '#c792ea', '#ff9f43', '#ffffff'];
export const Confetti: React.FC<{frame: number; t0: number; count?: number; area?: [number, number, number, number]; top?: number}> = ({
  frame,
  t0,
  count = 260,
  area = [-2.6, 2.6, -3.2, 1.6],
  top = 3.4,
}) => {
  const ref = useRef<THREE.InstancedMesh>(null);
  const seeds = useMemo(
    () =>
      Array.from({length: count}).map((_, i) => {
        const r = (k: number) => {
          const x = Math.sin((i + 1) * 91.7 + k * 13.3) * 43758.5453;
          return x - Math.floor(x);
        };
        return {
          x: area[0] + r(1) * (area[1] - area[0]),
          z: area[2] + r(2) * (area[3] - area[2]),
          delay: r(3) * 1.4,
          speed: 0.55 + r(4) * 0.5,
          sway: 0.15 + r(5) * 0.25,
          spin: 2 + r(6) * 6,
          phase: r(7) * 6.28,
          color: CONFETTI_COLORS[i % CONFETTI_COLORS.length],
        };
      }),
    [count, area],
  );
  const geo = useMemo(() => new THREE.PlaneGeometry(0.035, 0.022), []);
  const material = useMemo(() => new THREE.MeshStandardMaterial({side: THREE.DoubleSide, roughness: 0.5}), []);
  useLayoutEffect(() => {
    const m = ref.current;
    if (!m) return;
    const o = new THREE.Object3D();
    const c = new THREE.Color();
    seeds.forEach((s, i) => {
      const t = (frame - t0) / 30 - s.delay;
      if (t < 0) {
        o.position.set(0, -10, 0);
      } else {
        const y = Math.max(0.01, top - s.speed * t);
        o.position.set(s.x + Math.sin(t * 2 + s.phase) * s.sway, y, s.z + Math.cos(t * 1.7 + s.phase) * s.sway * 0.6);
        if (y <= 0.011) o.rotation.set(-Math.PI / 2, 0, s.phase);
        else o.rotation.set(t * s.spin, t * s.spin * 0.7 + s.phase, t * s.spin * 0.4);
      }
      o.updateMatrix();
      m.setMatrixAt(i, o.matrix);
      m.setColorAt(i, c.set(s.color));
    });
    m.instanceMatrix.needsUpdate = true;
    if (m.instanceColor) m.instanceColor.needsUpdate = true;
  }, [frame, seeds, t0, top]);
  return <instancedMesh ref={ref} args={[geo, material, count]} castShadow={false} />;
};

export {capsule};
