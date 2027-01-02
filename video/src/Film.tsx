import {loadFont} from '@remotion/fonts';
import {Audio} from '@remotion/media';
import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';
import regular from '../../assets/fonts/Geologica-400.ttf';
import semibold from '../../assets/fonts/Geologica-600.ttf';
import {MetroMap} from './Map.tsx';
import soundTall from './sound-tall.wav';
import soundWide from './sound-wide.wav';
import {T, clamp01, easeInOut, mix, ramp} from './timeline.ts';
import {COLOR, WORLDS, type Format, type World} from './world.ts';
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

type Shot = {at: number; length: number; view: (t: number) => View};

/** The camera keeps to the request but takes the corners wider than the train does. */
const follow = (world: World, t: number): View => {
  let x = 0;
  let y = 0;
  const n = 24;
  for (let i = 0; i < n; i++) {
    const p = world.tracks[0].at(world.requestTrain(t - 0.45 + (i / (n - 1)) * 0.9));
    x += p.x / n;
    y += p.y / n;
  }
  // The tall frame has room for all four lines under the headline.
  return world.format === 'tall' ? {x: x + 20, y: mix(y, world.row[0], 0.6) + 250, zoom: 0.95} : {x: x + 60, y: y - 60, zoom: 1.2};
};

const SHOTS: Record<Format, Shot[]> = {
  wide: [
    {at: 0, length: 0, view: (t) => ({x: -190 + t * 12, y: -130, zoom: 1.75})},
    {at: T.map, length: 2.1, view: () => ({x: 1310, y: -240, zoom: 0.585})},
    {at: T.ride - 0.1, length: 1.5, view: (t) => follow(WORLDS.wide, t)},
    {at: T.tools, length: 2.2, view: () => ({x: 4635, y: -1665, zoom: 0.74})},
    {at: T.catalog, length: 2.0, view: () => ({x: 7690, y: -2954, zoom: 0.68})},
    {at: T.end, length: 2.0, view: (t) => ({x: WORLDS.wide.last[0] + 640, y: WORLDS.wide.last[1], zoom: 1.12 + 0.006 * (t - T.end)})},
  ],
  tall: [
    {at: 0, length: 0, view: (t) => ({x: -130 + t * 8, y: -40, zoom: 1.5})},
    {at: T.map, length: 2.1, view: (t) => ({x: 545 + 22 * Math.max(0, t - T.map), y: -130, zoom: 0.76})},
    {at: T.ride - 0.1, length: 1.5, view: (t) => follow(WORLDS.tall, t)},
    {at: T.tools, length: 2.0, view: () => ({x: 4030, y: -1455, zoom: 0.88})},
    {at: T.tools + 2.6, length: 1.0, view: () => ({x: 5235, y: -1455, zoom: 0.88})},
    {at: T.catalog, length: 2.0, view: () => ({x: 7110, y: -3305, zoom: 0.71})},
    {at: T.end, length: 2.0, view: (t) => ({x: WORLDS.tall.last[0] - 195, y: WORLDS.tall.last[1] + 215, zoom: 1.5 + 0.008 * (t - T.end)})},
  ],
};

const cameraAt = (format: Format, t: number): View =>
  SHOTS[format].reduce((view, shot) => (t > shot.at ? blend(view, shot.view(t), shot.length ? easeInOut(clamp01((t - shot.at) / shot.length)) : 1) : view), SHOTS[format][0].view(t));

/** A headline whose words rise out of a mask one after another. */
const Title: React.FC<{tall: boolean; text: string; sub: string; t: number; from: number; to: number}> = ({tall, text, sub, t, from, to}) => {
  if (t < from || t > to) return null;
  const leave = ramp(t, to - 0.25, 0.25, (x) => x * x);
  return (
    <div style={{position: 'absolute', left: tall ? 80 : 120, right: tall ? 60 : 0, top: tall ? 150 : 92, color: COLOR.text, opacity: 1 - leave, translate: `0 ${-24 * leave}px`}}>
      <div style={{fontWeight: 600, fontSize: tall ? 104 : 112, lineHeight: 1.14, letterSpacing: '-0.035em', whiteSpace: tall ? 'normal' : 'nowrap'}}>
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

const End: React.FC<{tall: boolean; t: number; lang: Lang}> = ({tall, t, lang}) => {
  const at = T.end + 1.7;
  if (t < at) return null;
  const [promise, site, repo, channel] = WORDS[lang].end;
  const line = (i: number): React.CSSProperties => ({opacity: ramp(t, at + 0.35 + i * 0.12, 0.4), translate: `0 ${20 * (1 - ramp(t, at + 0.35 + i * 0.12, 0.5))}px`});
  const place: React.CSSProperties = tall ? {left: 80, right: 60, top: 880} : {left: 370, top: 0, height: '100%', justifyContent: 'center'};
  return (
    <div style={{position: 'absolute', display: 'flex', flexDirection: 'column', color: COLOR.text, ...place}}>
      <div style={{overflow: 'hidden', fontWeight: 600, fontSize: tall ? 156 : 210, lineHeight: 1.2, letterSpacing: '-0.045em'}}>
        <div style={{translate: `0 ${105 * (1 - ramp(t, at, 0.7))}%`}}>iishkoRouter</div>
      </div>
      <div style={{fontSize: 52, lineHeight: 1.35, color: COLOR.text2, ...line(0)}}>{promise}</div>
      <div style={{fontSize: 44, lineHeight: 1.5, marginTop: 44, fontWeight: 600, ...line(1)}}>
        {site}
        {tall ? <br /> : null}
        {repo}
      </div>
      <div style={{fontSize: 44, lineHeight: 1.5, fontWeight: 600, ...line(2)}}>{channel}</div>
    </div>
  );
};

export const Film: React.FC<{lang: Lang; format: Format}> = ({lang, format}) => {
  const {fps, width, height} = useVideoConfig();
  const t = useCurrentFrame() / fps;
  const words = WORDS[lang];
  const tall = format === 'tall';
  const staged = ramp(t, T.ride + 0.6, 0.4) * (1 - ramp(t, T.tools, 0.4));
  return (
    <AbsoluteFill style={{backgroundColor: COLOR.bg, fontFamily: 'Geologica'}}>
      <MetroMap world={WORLDS[format]} t={t} lang={lang} camera={cameraAt(format, t)} width={width} height={height} />
      <Title tall={tall} t={t} from={0.1} to={T.refusedAlone} text={words.ask} sub="" />
      <Title tall={tall} t={t} from={T.refusedAlone} to={T.map} text={words.alone[0]} sub={words.alone[1]} />
      <Title tall={tall} t={t} from={T.map + 0.3} to={T.ride} text={words.map[0]} sub={words.map[1]} />
      <Title tall={tall} t={t} from={T.ride + 0.1} to={T.refused} text={words.ride[0]} sub={words.ride[1]} />
      <Title tall={tall} t={t} from={T.refused} to={T.answered} text={words.refused[0]} sub={words.refused[1]} />
      <Title tall={tall} t={t} from={T.answered} to={T.tools} text={words.answered[0]} sub={words.answered[1]} />
      <Title tall={tall} t={t} from={T.tools + 0.9} to={T.catalog} text={words.tools[0]} sub={words.tools[1]} />
      {/* The first number crosses the headline until the camera rests. */}
      <Title tall={tall} t={t} from={T.catalog + 1.6} to={T.end} text={words.catalog[0]} sub={words.catalog[1]} />
      <div style={{position: 'absolute', ...(tall ? {left: 80, bottom: 52} : {right: 120, top: 112, width: 330, textAlign: 'right'}), fontSize: tall ? 34 : 30, lineHeight: 1.35, color: COLOR.text2, opacity: staged}}>{words.staged}</div>
      <End tall={tall} t={t} lang={lang} />
      <Audio src={tall ? soundTall : soundWide} />
    </AbsoluteFill>
  );
};
