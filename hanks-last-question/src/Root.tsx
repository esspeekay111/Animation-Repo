import React from 'react';
import {Composition} from 'remotion';
import {HanksLastQuestion} from './Video';
import {DURATION, FPS, HEIGHT, WIDTH} from './timeline';

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="HanksLastQuestion"
      component={HanksLastQuestion}
      durationInFrames={DURATION}
      fps={FPS}
      width={WIDTH}
      height={HEIGHT}
    />
  );
};
