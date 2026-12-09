// SCENE 1 — "For years, people have feared artificial intelligence."
// A lone human in a dark futuristic city. Behind him a giant AI powers up out of the fog,
// towering over him. He turns and looks up in fear while the camera glides from a wide
// shot to his face.
import React from 'react';
import {Android} from '../components/Android';
import {City} from '../components/City';
import {HoloPanel, Particles, HoloRing} from '../components/Holo';
import {CameraRig} from '../components/CameraRig';
import {PostFX} from '../components/PostFX';
import {HERO, Stickman, ANXIOUS, FEAR} from '../components/Stickman';
import {aiBillboard, BLUE} from '../lib/holoArt';
import {env, kf, kfv, ramp, toward} from '../lib/anim';
import {addPose} from '../lib/rig';
import {SCENES, W} from '../timeline';
import {aface, aiAt, alive, at, G, mixFace, sface} from './cast';

const S1 = SCENES.s1;
export const GIANT = {pos: [0, 0, -46] as [number, number, number], scale: 13};

export const Billboards: React.FC<{frame: number; color?: readonly [number, number, number]; opacity?: number}> = ({frame, color = BLUE, opacity = 1}) => (
  <group>
    {[
      {x: -10.4, y: 11, z: -6, w: 4.5, h: 6.5, v: 0},
      {x: 10.4, y: 15, z: -18, w: 5, h: 7, v: 1},
      {x: -10.4, y: 20, z: -34, w: 6, h: 8, v: 2},
      {x: 10.4, y: 9, z: 2, w: 3.5, h: 5, v: 2},
      {x: 10.4, y: 26, z: -52, w: 7, h: 9, v: 0},
      {x: -10.4, y: 7, z: -60, w: 5, h: 6, v: 1},
    ].map((b, i) => (
      <HoloPanel
        key={i}
        w={b.w}
        h={b.h}
        res={60}
        position={[b.x, b.y, b.z]}
        rotation={[0, b.x < 0 ? Math.PI / 2 : -Math.PI / 2, 0]}
        draw={(g, Wd, Hd) => aiBillboard(g, Wd, Hd, frame / 30 + i, b.v, color)}
        drawKey={`${Math.floor(frame / 2)}_${color.join()}`}
        intensity={1.4}
        opacity={opacity}
      />
    ))}
  </group>
);

export const Scene1: React.FC<{frame: number}> = ({frame: f}) => {
  const ignite = ramp(f, W(1, 'people') - 6, W(1, 'feared') + 4);
  const eyes = ramp(f, W(1, 'artificial') - 8, W(1, 'artificial') + 4);
  const startle = ramp(f, W(1, 'feared') - 6, W(1, 'feared') + 16);

  // the human: alone, facing the avenue (and the giant), head down; looks up in fear
  let p = alive(at([0, 0, 0], Math.PI), f, 1);
  p = addPose(p, {head: [0.4 * (1 - startle), 0, 0], lean: 0.05 * (1 - startle)});
  p = toward(p, {shL: [0.0, 0, 0.1], shR: [0.0, 0, -0.1], elL: -0.3, elR: -0.3}, 1 - startle);
  p = {...p, pos: [0, p.pos[1], kf(f, [[W(1, 'feared'), 0], [W(1, 'feared') + 16, 0.16]])]};
  p = addPose(p, {neck: [-0.12 * startle, 0.08 * startle, 0], head: [-0.24 * startle, 0.05 * startle, 0.04 * startle], lean: -0.06 * startle});
  p = toward(p, G.defend, 0.55 * env(f, W(1, 'feared') - 2, S1.to + 30, 10, 10));
  const face = sface(f, {...mixFace(ANXIOUS, FEAR, startle), lookX: 0.05, lookY: 0.95 * startle - 0.5 * (1 - startle)});

  // the giant AI
  const g = aiAt([GIANT.pos[0], -0.25 * (1 - ignite), GIANT.pos[2]], 0);
  const giant = {...g, pos: [g.pos[0], g.pos[1] * GIANT.scale, g.pos[2]] as [number, number, number], head: [0.18, 0, 0] as [number, number, number]};
  const gface = aface(f, {eye: 'cold', warmth: 0.15, glow: 0.05 + 0.95 * ignite, blink: 1 - eyes});

  // camera: wide shot behind the lone human, swinging around to a low close-up of his face
  const k0 = S1.from;
  const k1 = W(1, 'feared') - 2;
  const k2 = S1.to;
  const km = Math.round((k1 + k2) / 2);
  const pos = kfv(f, [[k0, [-3.2, 3.1, 9.8]], [k1, [-0.75, 1.55, 3.7]], [km, [-1.9, 1.25, -0.6]], [k2, [-0.45, 1.12, -1.25]]]);
  const tgt = kfv(f, [[k0, [0, 8, -30]], [k1, [0, 4.6, -20]], [km, [0, 1.45, 0.1]], [k2, [0, 1.3, 0.1]]]);
  const fov = kf(f, [[k0, 52], [k1, 48], [k2, 42]]);
  const focus = kf(f, [[k0, 10.5], [k1, 3.8], [km, 2.0], [k2, 1.4]]);

  return (
    <>
      <City frame={f} day={0} skyA="night" skyB="day" fogNear={10} fogFar={140} />
      <hemisphereLight args={['#3b5b9c', '#04060b', 0.45]} />
      <directionalLight position={[-25, 40, -70]} intensity={1.1} color="#7fa8ff" castShadow shadow-mapSize={[2048, 2048]} shadow-camera-left={-12} shadow-camera-right={12} shadow-camera-top={12} shadow-camera-bottom={-12} shadow-camera-far={160} />
      <pointLight position={[0, 24, -28]} intensity={140 * ignite} distance={90} decay={2} color="#8fd0ff" />
      <pointLight position={[0, 2.2, -3]} intensity={14 * ignite} distance={8} decay={2} color="#7cc4ff" />
      <spotLight position={[-3, 6, 5]} angle={0.4} penumbra={0.8} intensity={35} distance={20} decay={1.6} color="#dbe8ff" />
      <pointLight position={[-1.5, 2.2, -1.5]} intensity={4 + 10 * ignite} distance={6} color="#6fbaff" />
      <Billboards frame={f} />
      <HoloRing radius={1.1} frame={f} position={[-5.2, 3.6, -6]} rotation={[0.3, 1.2, 0]} intensity={1.5} />
      <HoloRing radius={0.8} frame={f + 40} position={[5.4, 2.8, -4]} rotation={[0.2, -1.2, 0]} intensity={1.5} />
      <Particles frame={f} count={260} box={[[-9, 0, -30], [9, 14, 8]]} size={0.09} intensity={2.4} />
      <Stickman pose={p} face={face} outfit={HERO} />
      <Android pose={giant} face={gface} scale={GIANT.scale} />
      <CameraRig cam={{pos, tgt, fov}} />
      <PostFX fx={{focus, bokeh: kf(f, [[k0, 1.2], [k2, 3.5]]), bloom: 1.35, threshold: 0.75, vignette: 0.62, grain: 0.07}} />
    </>
  );
};
