import React from 'react';
import {Composition, registerRoot} from 'remotion';
import {Film} from './Film.tsx';
import {FPS, T} from './timeline.ts';

const length = Math.round(T.done * FPS);

const Root: React.FC = () => (
  <>
    <Composition id="film-ru" component={Film} durationInFrames={length} fps={FPS} width={1920} height={1080} defaultProps={{lang: 'ru' as const, format: 'wide' as const}} />
    <Composition id="film-en" component={Film} durationInFrames={length} fps={FPS} width={1920} height={1080} defaultProps={{lang: 'en' as const, format: 'wide' as const}} />
    <Composition id="film-tall-ru" component={Film} durationInFrames={length} fps={FPS} width={1080} height={1920} defaultProps={{lang: 'ru' as const, format: 'tall' as const}} />
    <Composition id="film-tall-en" component={Film} durationInFrames={length} fps={FPS} width={1080} height={1920} defaultProps={{lang: 'en' as const, format: 'tall' as const}} />
  </>
);

registerRoot(Root);
