import {loadFont} from '@remotion/fonts';
import {Audio} from '@remotion/media';
import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';
import regular from '../../assets/fonts/Geologica-400.ttf';
import semibold from '../../assets/fonts/Geologica-600.ttf';
import {MetroMap} from './Map.tsx';
import sound from './sound.wav';
import {T, clamp01, easeInOut, mix, ramp} from './timeline.ts';
import {COLOR, LAST, TRACKS, requestTrain} from './world.ts';
import {WORDS, type Lang} from './words.ts';

// loadFont holds the render until the font is there.
loadFont({family: 'Geologica', url: regular, weight: '400', format: 'truetype'});
loadFont({family: 'Geologica', url: semibold, weight: '600', format: 'truetype'});

type View = {x: number; y: number; zoom: number};

const blend = (a: View, b: View, k: number): View => ({
  x: mix(a.x, b.x, k),
  y: mix(a.y, b.y, k),
  zoom: Math.exp(mix(Math.log(a.zoom), Math.log(b.zoom), k)), // equal steps of zoom look equal
});

const VIEWS: {at: number; length: number; view: View | ((t: number) => View)}[] = [
  {at: 0, length: 0, view: (t) => ({x: -190 + t * 12, y: -130, zoom: 1.75})},
  {at: T.map, length: 2.1, view: {x: 1310, y: -240, zoom: 0.585}},
  {at: T.ride - 0.1, length: 1.5, view: (t) => follow(t)},
  {at: T.tools, length: 2.2, view: {x: 4635, y: -1665, zoom: 0.74}},
  {at: T.catalog, length: 2.0, view: {x: 7690, y: -2954, zoom: 0.68}},
  {at: T.end, length: 2.0, view: (t) => ({x: LAST[0] + 640, y: LAST[1], zoom: 1.12 + 0.006 * (t - T.end)})},
];

/** The camera keeps to the request but takes the corners wider than the train does. */
const follow = (t: number): View => {
  let x = 0;
  let y = 0;
  const n = 24;
  for (let i = 0; i < n; i++) {
    const p = TRACKS[0].at(requestTrain(t - 0.45 + (i / (n - 1)) * 0.9));
    x += p.x / n;
    y += p.y / n;
  }
  return {x: x + 60, y: y - 60, zoom: 1.2};
};

const cameraAt = (t: number): View => {
  const get = (v: (typeof VIEWS)[number]) => (typeof v.view === 'function' ? v.view(t) : v.view);
  let view = get(VIEWS[0]);
  for (const v of VIEWS.slice(1)) if (t > v.at) view = blend(view, get(v), easeInOut(clamp01((t - v.at) / v.length)));
  return view;
};

/** A headline whose words rise out of a mask one after another. */
const Title: React.FC<{text: string; sub: string; t: number; from: number; to: number}> = ({text, sub, t, from, to}) => {
  if (t < from || t > to) return null;
  const leave = ramp(t, to - 0.25, 0.25, (x) => x * x);
  return (
    <div style={{position: 'absolute', left: 120, top: 92, color: COLOR.text, opacity: 1 - leave, translate: `0 ${-24 * leave}px`}}>
      <div style={{fontWeight: 600, fontSize: 112, lineHeight: 1.14, letterSpacing: '-0.035em', whiteSpace: 'nowrap'}}>
        {text.split(' ').map((word, i) => (
          <span key={i} style={{display: 'inline-block', overflow: 'hidden', verticalAlign: 'top', paddingRight: '0.24em', marginRight: '-0.02em'}}>
            <span style={{display: 'inline-block', translate: `0 ${105 * (1 - ramp(t, from + i * 0.06, 0.55))}%`}}>{word}</span>
          </span>
        ))}
      </div>
      {sub ? (
        <div style={{fontSize: 50, lineHeight: 1.3, marginTop: 8, color: COLOR.text2, opacity: ramp(t, from + 0.3, 0.4), translate: `0 ${16 * (1 - ramp(t, from + 0.3, 0.5))}px`}}>{sub}</div>
      ) : null}
    </div>
  );
};

const End: React.FC<{t: number; lang: Lang}> = ({t, lang}) => {
  const at = T.end + 1.7;
  if (t < at) return null;
  const [promise, repo, channel] = WORDS[lang].end;
  const line = (i: number): React.CSSProperties => ({opacity: ramp(t, at + 0.35 + i * 0.12, 0.4), translate: `0 ${20 * (1 - ramp(t, at + 0.35 + i * 0.12, 0.5))}px`});
  return (
    <div style={{position: 'absolute', left: 370, top: 0, height: '100%', display: 'flex', flexDirection: 'column', justifyContent: 'center', color: COLOR.text}}>
      <div style={{overflow: 'hidden', fontWeight: 600, fontSize: 210, lineHeight: 1.2, letterSpacing: '-0.045em'}}>
        <div style={{translate: `0 ${105 * (1 - ramp(t, at, 0.7))}%`}}>iishkoRouter</div>
      </div>
      <div style={{fontSize: 52, lineHeight: 1.35, color: COLOR.text2, ...line(0)}}>{promise}</div>
      <div style={{fontSize: 44, lineHeight: 1.5, marginTop: 44, fontWeight: 600, ...line(1)}}>{repo}</div>
      <div style={{fontSize: 44, lineHeight: 1.5, fontWeight: 600, ...line(2)}}>{channel}</div>
    </div>
  );
};

export const Film: React.FC<{lang: Lang}> = ({lang}) => {
  const {fps, width, height} = useVideoConfig();
  const t = useCurrentFrame() / fps;
  const words = WORDS[lang];
  const staged = ramp(t, T.ride + 0.6, 0.4) * (1 - ramp(t, T.tools, 0.4));
  return (
    <AbsoluteFill style={{backgroundColor: COLOR.bg, fontFamily: 'Geologica'}}>
      <MetroMap t={t} lang={lang} camera={cameraAt(t)} width={width} height={height} />
      <Title t={t} from={0.1} to={T.refusedAlone} text={words.ask} sub="" />
      <Title t={t} from={T.refusedAlone} to={T.map} text={words.alone[0]} sub={words.alone[1]} />
      <Title t={t} from={T.map + 0.3} to={T.ride} text={words.map[0]} sub={words.map[1]} />
      <Title t={t} from={T.ride + 0.1} to={T.refused} text={words.ride[0]} sub={words.ride[1]} />
      <Title t={t} from={T.refused} to={T.answered} text={words.refused[0]} sub={words.refused[1]} />
      <Title t={t} from={T.answered} to={T.tools} text={words.answered[0]} sub={words.answered[1]} />
      <Title t={t} from={T.tools + 0.9} to={T.catalog} text={words.tools[0]} sub={words.tools[1]} />
      <Title t={t} from={T.catalog + 0.9} to={T.end} text={words.catalog[0]} sub={words.catalog[1]} />
      <div style={{position: 'absolute', right: 120, top: 112, width: 330, textAlign: 'right', fontSize: 30, lineHeight: 1.35, color: COLOR.text2, opacity: staged}}>{words.staged}</div>
      <End t={t} lang={lang} />
      <Audio src={sound} />
    </AbsoluteFill>
  );
};
