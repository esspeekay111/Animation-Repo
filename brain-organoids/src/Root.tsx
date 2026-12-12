import React from 'react';
import {Composition} from 'remotion';
import {BrainOrganoids} from './Video';
import {DURATION, FPS, HEIGHT, WIDTH} from './timeline';

export const RemotionRoot: React.FC = () => (
  <Composition id="BrainOrganoids" component={BrainOrganoids} durationInFrames={DURATION} fps={FPS} width={WIDTH} height={HEIGHT} />
);
