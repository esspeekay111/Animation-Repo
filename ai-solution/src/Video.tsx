// Root composition: one ThreeCanvas switching between the seven scenes, the narration,
// cinematic transitions between shots, and the end title.
import React, {useEffect, useState} from 'react';
import {AbsoluteFill, Audio, continueRender, delayRender, staticFile, useCurrentFrame} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import * as THREE from 'three';
import {Scene1} from './scenes/Scene1';
import {CUT_B, CUT_C, Scene2} from './scenes/Scene2';
import {Scene3} from './scenes/Scene3';
import {CUTS4, Scene4} from './scenes/Scene4';
import {Scene5} from './scenes/Scene5';
import {CUTS6, Scene6} from './scenes/Scene6';
import {CUTS7, Scene7} from './scenes/Scene7';
import {clamp, DURATION, HEIGHT, SCENES, WIDTH} from './timeline';

const useFonts = () => {
  const [ready, setReady] = useState(false);
  const [handle] = useState(() => delayRender('Loading Inter fonts'));
  useEffect(() => {
    const faces = [
      new FontFace('Inter', `url(${staticFile('fonts/Inter-ExtraBold.otf')})`, {weight: '100 850'}),
      new FontFace('Inter', `url(${staticFile('fonts/Inter-Black.otf')})`, {weight: '851 1000'}),
    ];
    Promise.all(faces.map((f) => f.load()))
      .then((loaded) => {
        loaded.forEach((f) => (document.fonts as unknown as {add: (x: FontFace) => void}).add(f));
        setReady(true);
        continueRender(handle);
      })
      .catch(() => {
        setReady(true);
        continueRender(handle);
      });
  }, [handle]);
  return ready;
};

const SceneSwitch: React.FC<{frame: number}> = ({frame}) => {
  if (frame < SCENES.s2.from) return <Scene1 frame={frame} />;
  if (frame < SCENES.s3.from) return <Scene2 frame={frame} />;
  if (frame < SCENES.s4.from) return <Scene3 frame={frame} />;
  if (frame < SCENES.s5.from) return <Scene4 frame={frame} />;
  if (frame < SCENES.s6.from) return <Scene5 frame={frame} />;
  if (frame < SCENES.s7.from) return <Scene6 frame={frame} />;
  return <Scene7 frame={frame} />;
};

type Tr = {at: number; kind: 'dip' | 'flash' | 'glitch' | 'warm'; len: number};
const transitions = (): Tr[] => {
  const c4 = CUTS4();
  const c6 = CUTS6();
  const c7 = CUTS7();
  const n = 6;
  const L = (c7.ret - c7.montage) / n;
  return [
    {at: SCENES.s2.from, kind: 'dip', len: 6},
    {at: CUT_B(), kind: 'glitch', len: 5},
    {at: CUT_C(), kind: 'glitch', len: 5},
    {at: SCENES.s3.from, kind: 'dip', len: 7},
    {at: SCENES.s4.from, kind: 'flash', len: 9},
    {at: c4.sci, kind: 'flash', len: 5},
    {at: c4.edu, kind: 'flash', len: 5},
    {at: c4.trans, kind: 'flash', len: 5},
    {at: c4.globe, kind: 'dip', len: 6},
    {at: SCENES.s5.from, kind: 'dip', len: 7},
    {at: SCENES.s6.from, kind: 'dip', len: 6},
    {at: c6.data, kind: 'flash', len: 4},
    {at: c6.safe, kind: 'flash', len: 4},
    {at: c6.reveal, kind: 'flash', len: 4},
    {at: SCENES.s7.from, kind: 'warm', len: 10},
    {at: c7.tool, kind: 'warm', len: 5},
    ...Array.from({length: n}).map((_, k) => ({at: Math.round(c7.montage + k * L), kind: 'flash' as const, len: 4})),
    {at: c7.ret, kind: 'warm', len: 8},
  ];
};

const Transitions: React.FC<{frame: number}> = ({frame}) => {
  const layers = transitions().map((t, i) => {
    const d = Math.abs(frame - t.at);
    if (d > t.len) return null;
    const k = 1 - d / t.len;
    if (t.kind === 'dip') return <AbsoluteFill key={i} style={{background: '#000', opacity: k}} />;
    if (t.kind === 'flash') return <AbsoluteFill key={i} style={{background: '#eaf6ff', opacity: 0.7 * k * k, mixBlendMode: 'screen'}} />;
    if (t.kind === 'warm') return <AbsoluteFill key={i} style={{background: '#ffd9a8', opacity: 0.75 * k * k, mixBlendMode: 'screen'}} />;
    // glitch: offset colour bars and a quick dark frame
    return (
      <AbsoluteFill key={i} style={{opacity: k}}>
        <AbsoluteFill style={{background: '#000', opacity: 0.55}} />
        {[0.12, 0.33, 0.58, 0.81].map((y, j) => (
          <div key={j} style={{position: 'absolute', left: 0, right: 0, top: `${y * 100 + ((frame * 7 + j * 13) % 9)}%`, height: 18 + j * 9, background: j % 2 ? 'rgba(255,60,60,0.7)' : 'rgba(90,200,255,0.6)', transform: `translateX(${((frame + j) % 3) * 30 - 30}px)`}} />
        ))}
      </AbsoluteFill>
    );
  });
  return <>{layers}</>;
};

const EndTitle: React.FC<{frame: number}> = ({frame}) => {
  const c7 = CUTS7();
  const t = frame - c7.title;
  if (t < 0) return null;
  const a = clamp(t / 18);
  const b = clamp((t - 10) / 18);
  const style = (o: number, y: number): React.CSSProperties => ({
    opacity: o,
    transform: `translateY(${(1 - o) * y}px)`,
    fontFamily: "Inter, 'Helvetica Neue', Arial, sans-serif",
    fontWeight: 900,
    textAlign: 'center',
    color: '#ffffff',
    textShadow: '0 0 28px rgba(255,214,160,0.55), 0 4px 18px rgba(0,0,0,0.55)',
    letterSpacing: 6,
  });
  return (
    <AbsoluteFill style={{justifyContent: 'flex-start', alignItems: 'center', paddingTop: 300}}>
      <div style={{...style(a, 30), fontSize: 118, lineHeight: 1.05}}>
        <span style={{color: '#ffc27a'}}>HUMANITY</span> + <span style={{color: '#7fd8ff'}}>AI</span>
      </div>
      <div style={{...style(b, 24), fontSize: 52, lineHeight: 1.25, marginTop: 26, letterSpacing: 4, whiteSpace: 'nowrap'}}>
        = A MORE POWERFUL FUTURE
      </div>
    </AbsoluteFill>
  );
};

export const AiSolution: React.FC = () => {
  const frame = useCurrentFrame();
  const ready = useFonts();
  const fadeOut = clamp((frame - (DURATION - 10)) / 10);
  return (
    <AbsoluteFill style={{background: '#000'}}>
      {ready ? (
        <ThreeCanvas width={WIDTH} height={HEIGHT} shadows={{type: THREE.PCFSoftShadowMap}} gl={{antialias: false, powerPreference: 'high-performance'}} camera={{fov: 40, position: [0, 1.5, 5], near: 0.08, far: 1000}}>
          <SceneSwitch frame={frame} />
        </ThreeCanvas>
      ) : null}
      <Transitions frame={frame} />
      <EndTitle frame={frame} />
      <AbsoluteFill style={{background: '#000', opacity: fadeOut}} />
      <Audio src={staticFile('narration.mp3')} />
    </AbsoluteFill>
  );
};
