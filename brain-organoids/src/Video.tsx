// Root composition: one ThreeCanvas switching between the six scenes, the narration,
// transitions between shots (dips, light flashes, warm glows) and the end title.
import React, {useEffect, useState} from 'react';
import {AbsoluteFill, Audio, continueRender, delayRender, staticFile, useCurrentFrame} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import * as THREE from 'three';
import {Scene1} from './scenes/S1';
import {Scene2} from './scenes/S2';
import {Scene3} from './scenes/S3';
import {Scene4} from './scenes/S4';
import {Scene5} from './scenes/S5';
import {Scene6} from './scenes/S6';
import {clamp, CUT, DURATION, HEIGHT, SCENES, WIDTH} from './timeline';
import SUBS from './data/subtitles.json';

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
  return <Scene6 frame={frame} />;
};

type Tr = {at: number; kind: 'dip' | 'flash' | 'warm' | 'pink'; len: number};
const transitions = (): Tr[] => {
  const c = CUT();
  const m = (c.hope - c.montage) / 3;
  return [
    {at: c.dive + 30, kind: 'flash', len: 7},
    {at: c.skin, kind: 'dip', len: 7},
    {at: c.sample, kind: 'dip', len: 4},
    {at: c.bench, kind: 'dip', len: 5},
    {at: c.tissue, kind: 'pink', len: 5},
    {at: c.reprogram, kind: 'flash', len: 5},
    {at: c.colony, kind: 'dip', len: 6},
    {at: c.neurons, kind: 'flash', len: 4},
    {at: c.gather, kind: 'dip', len: 5},
    {at: c.inside, kind: 'flash', len: 4},
    {at: c.organoid, kind: 'flash', len: 4},
    {at: c.scope, kind: 'dip', len: 6},
    {at: c.pair, kind: 'flash', len: 5},
    {at: c.bridge, kind: 'flash', len: 3},
    {at: c.assembloid, kind: 'flash', len: 5},
    {at: c.eyepiece, kind: 'dip', len: 6},
    {at: c.activity, kind: 'flash', len: 4},
    {at: c.compare, kind: 'dip', len: 4},
    {at: c.models, kind: 'flash', len: 4},
    {at: c.think, kind: 'dip', len: 3},
    {at: c.observe, kind: 'dip', len: 6},
    {at: c.spread, kind: 'flash', len: 4},
    {at: c.brain, kind: 'flash', len: 8},
    {at: c.montage, kind: 'flash', len: 4},
    {at: Math.round(c.montage + m), kind: 'flash', len: 3},
    {at: Math.round(c.montage + 2 * m), kind: 'flash', len: 3},
    {at: c.hope, kind: 'warm', len: 8},
  ];
};

const Transitions: React.FC<{frame: number}> = ({frame}) => {
  const layers = transitions().map((t, i) => {
    const d = Math.abs(frame - t.at);
    if (d > t.len) return null;
    const k = 1 - d / t.len;
    if (t.kind === 'dip') return <AbsoluteFill key={i} style={{background: '#000', opacity: k}} />;
    if (t.kind === 'flash') return <AbsoluteFill key={i} style={{background: '#bfefff', opacity: 0.75 * k * k, mixBlendMode: 'screen'}} />;
    if (t.kind === 'pink') return <AbsoluteFill key={i} style={{background: '#ffc2e0', opacity: 0.7 * k * k, mixBlendMode: 'screen'}} />;
    return <AbsoluteFill key={i} style={{background: '#ffd9a8', opacity: 0.75 * k * k, mixBlendMode: 'screen'}} />;
  });
  return <>{layers}</>;
};

const EndTitle: React.FC<{frame: number}> = ({frame}) => {
  const t = frame - CUT().title;
  if (t < 0) return null;
  const a = clamp(t / 20);
  const b = clamp((t - 12) / 20);
  const style = (o: number, y: number): React.CSSProperties => ({
    opacity: o,
    transform: `translateY(${(1 - o) * y}px)`,
    fontFamily: "Inter, 'Helvetica Neue', Arial, sans-serif",
    fontWeight: 900,
    textAlign: 'center',
    color: '#ffffff',
    whiteSpace: 'nowrap',
  });
  return (
    <AbsoluteFill style={{justifyContent: 'flex-start', alignItems: 'center', paddingTop: 290}}>
      <div style={{...style(a, 28), fontSize: 92, lineHeight: 1.05, letterSpacing: 3, textShadow: '0 0 30px rgba(120,220,255,0.6), 0 4px 18px rgba(0,0,0,0.6)'}}>THE HUMAN BRAIN</div>
      <div style={{...style(b, 22), fontSize: 46, lineHeight: 1.25, marginTop: 24, letterSpacing: 2, color: '#ffe2b8', textShadow: '0 0 24px rgba(255,200,140,0.55), 0 3px 14px rgba(0,0,0,0.6)'}}>UNDERSTOOD, ONE CELL AT A TIME.</div>
    </AbsoluteFill>
  );
};

// Burned-in subtitles: one phrase at a time, key terms in cyan. Placed in the lower third,
// clear of the YouTube Shorts title area at the bottom and the buttons on the right.
type Sub = {text: string; from: number; to: number};
const Subtitles: React.FC<{frame: number}> = ({frame}) => {
  const c = (SUBS as Sub[]).find((s) => frame >= s.from && frame < s.to);
  if (!c) return null;
  const a = clamp((frame - c.from + 1) / 4);
  const parts = c.text.split(/(\{[^}]+\})/).filter(Boolean);
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      <div style={{position: 'absolute', top: 1250, left: 90, width: 820, textAlign: 'center', opacity: a, transform: `translateY(${(1 - a) * 10}px) scale(${0.97 + 0.03 * a})`}}>
        <span
          style={{
            fontFamily: "Inter, 'Helvetica Neue', Arial, sans-serif",
            fontWeight: 800,
            fontSize: 58,
            lineHeight: 1.32,
            color: '#ffffff',
            background: 'rgba(4, 10, 22, 0.52)',
            padding: '6px 22px',
            borderRadius: 16,
            boxDecorationBreak: 'clone',
            WebkitBoxDecorationBreak: 'clone',
            textShadow: '0 2px 10px rgba(0,0,0,0.6)',
          }}
        >
          {parts.map((p, i) => (p.startsWith('{') ? <span key={i} style={{color: '#7fe3ff'}}>{p.slice(1, -1)}</span> : <span key={i}>{p}</span>))}
        </span>
      </div>
    </AbsoluteFill>
  );
};

export const BrainOrganoids: React.FC = () => {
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
      <Subtitles frame={frame} />
      <EndTitle frame={frame} />
      <AbsoluteFill style={{background: '#000', opacity: fadeOut}} />
      <Audio src={staticFile('narration.mp3')} />
    </AbsoluteFill>
  );
};
