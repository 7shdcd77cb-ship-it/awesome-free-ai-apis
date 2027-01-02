import React from 'react';
import {Composition, registerRoot} from 'remotion';
import {Film} from './Film.tsx';
import {FPS, T} from './timeline.ts';

const Root: React.FC = () => (
  <>
    <Composition id="film-ru" component={Film} durationInFrames={Math.round(T.done * FPS)} fps={FPS} width={1920} height={1080} defaultProps={{lang: 'ru' as const}} />
    <Composition id="film-en" component={Film} durationInFrames={Math.round(T.done * FPS)} fps={FPS} width={1920} height={1080} defaultProps={{lang: 'en' as const}} />
  </>
);

registerRoot(Root);
