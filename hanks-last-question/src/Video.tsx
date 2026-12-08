// Root composition: loads the fonts, renders the 3D scene for the current frame
// (switching between the six scene components), overlays subtitles / big texts /
// transitions, and places every voice clip at its cue.
import React, {useEffect, useState} from 'react';
import {AbsoluteFill, Audio, continueRender, delayRender, Sequence, staticFile, useCurrentFrame} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import * as THREE from 'three';
import {BigText, Dip, Flash, SplitFrame, Subtitles, TheEnd, Vignette} from './components/Overlays';
import {BIG_TEXTS, FREEZE_AT, inSplit, SPLIT, SPLIT3, splitTimer, THE_END_AT, vignetteAt} from './scenes/beats';
import {Scene1} from './scenes/Scene1';
import {Scene2} from './scenes/Scene2';
import {Scene3} from './scenes/Scene3';
import {Scene4} from './scenes/Scene4';
import {Scene5} from './scenes/Scene5';
import {Scene6} from './scenes/Scene6';
import {CUES, HEIGHT, SCENES, WIDTH, clamp, smooth} from './timeline';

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
      .catch((e) => {
        console.error(e);
        setReady(true);
        continueRender(handle);
      });
  }, [handle]);
  return ready;
};

/** Picks the scene component for a frame (absolute frame numbers throughout). */
const SceneSwitch: React.FC<{frame: number}> = ({frame}) => {
  if (frame < SCENES.s2.from) return <Scene1 frame={frame} />;
  if (frame < SCENES.s3.from) return <Scene2 frame={frame} />;
  if (frame < SCENES.s4.from) return <Scene3 frame={frame} />;
  if (frame < SCENES.s5.from) return <Scene4 frame={frame} />;
  if (frame < SCENES.s6.from) return <Scene5 frame={frame} />;
  return <Scene6 frame={frame} />;
};

export const HanksLastQuestion: React.FC = () => {
  const frame = useCurrentFrame();
  const ready = useFonts();
  const f3d = Math.min(frame, FREEZE_AT);
  const frozen = frame >= FREEZE_AT;
  const zoom = frozen ? 1 + 0.07 * smooth((frame - FREEZE_AT) / 14) : 1;
  const sat = frozen ? 1 - 0.35 * clamp((frame - FREEZE_AT) / 10) : 1;
  return (
    <AbsoluteFill style={{background: '#000'}}>
      <AbsoluteFill style={{transform: `scale(${zoom})`, filter: frozen ? `saturate(${sat}) contrast(1.06)` : undefined}}>
        {ready ? (
          <ThreeCanvas
            width={WIDTH}
            height={HEIGHT}
            shadows={{type: THREE.PCFSoftShadowMap}}
            gl={{antialias: true, toneMapping: THREE.ACESFilmicToneMapping, toneMappingExposure: 1.05, powerPreference: 'high-performance'}}
            camera={{fov: 40, position: [0, 1.5, 5], near: 0.03, far: 60}}
          >
            <SceneSwitch frame={f3d} />
          </ThreeCanvas>
        ) : null}
      </AbsoluteFill>
      <Vignette amount={vignetteAt(frame)} />
      <SplitFrame frame={frame} from={SPLIT.from} to={SPLIT.to} timer={splitTimer(frame)} />
      <SplitFrame frame={frame} from={SPLIT3.from} to={SPLIT3.to} />
      {BIG_TEXTS.map((b) => (
        <BigText key={b.text} frame={frame} item={b} />
      ))}
      {frame < FREEZE_AT + 2 ? <Subtitles frame={frame} y={inSplit(frame) ? 1560 : 1330} /> : null}
      <Dip frame={frame} at={SCENES.s4.from} len={9} />
      <Flash frame={frame} at={BIG_TEXTS.find((b) => b.text === 'PROMOTED!')!.from} len={7} />
      <Flash frame={frame} at={FREEZE_AT} len={5} strength={0.9} />
      <TheEnd frame={frame} from={THE_END_AT} />
      {CUES.map((c) => (
        <Sequence key={c.id} from={c.from} durationInFrames={c.dur + 4} name={`voice ${c.id}`}>
          <Audio src={staticFile(`audio/${c.id}.mp3`)} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
