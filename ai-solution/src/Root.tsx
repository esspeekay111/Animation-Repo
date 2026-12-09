import React from 'react';
import {Composition} from 'remotion';
import {AiSolution} from './Video';
import {DURATION, FPS, HEIGHT, WIDTH} from './timeline';

export const RemotionRoot: React.FC = () => (
  <Composition id="AiSolution" component={AiSolution} durationInFrames={DURATION} fps={FPS} width={WIDTH} height={HEIGHT} />
);
