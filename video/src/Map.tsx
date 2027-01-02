import React from 'react';
import {COLOR, HUB_OFFSET, type Stop, type World} from './world.ts';
import {T, clamp01, ramp} from './timeline.ts';
import {NUMBERS} from './numbers.ts';
import {WORDS, type Lang} from './words.ts';

const LINE = 20;
const FONT = 'Geologica';

/** Grows from a smaller size while it fades in. Nothing starts from size zero. */
const pop = (t: number, at: number, length = 0.35) => {
  const k = ramp(t, at, length);
  return {opacity: clamp01((t - at) / 0.12), scale: 0.5 + 0.5 * k};
};

const At: React.FC<{x: number; y: number; scale?: number; opacity?: number; children: React.ReactNode}> = ({x, y, scale = 1, opacity = 1, children}) =>
  opacity <= 0 ? null : (
    <g transform={`translate(${x} ${y}) scale(${scale})`} opacity={opacity}>
      {children}
    </g>
  );

const Sign: React.FC<{text: string; color: string; size: number; anchor?: 'start' | 'middle'}> = ({text, color, size, anchor = 'start'}) => {
  const width = text.length * size * 0.585 + size * 1.05;
  const height = size * 1.55;
  return (
    <g transform={`translate(${anchor === 'middle' ? -width / 2 : 0} ${-height / 2})`}>
      <rect width={width} height={height} rx={size * 0.28} fill={color} />
      <text x={width / 2} y={height / 2 + size * 0.35} fontFamily={FONT} fontWeight={600} fontSize={size} fill={COLOR.ink} textAnchor="middle">
        {text}
      </text>
    </g>
  );
};

const Ring: React.FC<{r?: number; fill?: string}> = ({r = 25, fill = COLOR.bg}) => <circle r={r} fill={fill} stroke={COLOR.text} strokeWidth={r * 0.44} />;

const Cross: React.FC = () => <path d="M -10 -10 L 10 10 M 10 -10 L -10 10" stroke={COLOR.ink} strokeWidth={7} strokeLinecap="round" />;
const Check: React.FC = () => <path d="M -12 1 L -3 10 L 13 -9" fill="none" stroke={COLOR.ink} strokeWidth={7} strokeLinecap="round" strokeLinejoin="round" />;

/** A station after the request has called there. */
const Verdict: React.FC<{t: number; at: number; ok: boolean}> = ({t, at, ok}) => {
  if (t < at) return null;
  const color = ok ? COLOR.ok : COLOR.err;
  const wave = (from: number) => {
    const k = ramp(t, at + from, 1.1);
    return <circle r={30 + 110 * k} fill="none" stroke={color} strokeWidth={10 * (1 - k)} opacity={1 - k} />;
  };
  return (
    <>
      {wave(0)}
      {ok ? wave(0.3) : null}
      <g transform={`scale(${0.7 + 0.5 * ramp(t, at, 0.4)})`}>
        <Ring r={28} fill={color} />
        {ok ? <Check /> : <Cross />}
      </g>
    </>
  );
};

/** `slim` cars fit side by side where the lines run as one bundle. */
const Train: React.FC<{world: World; line: number; at: number; slim?: boolean}> = ({world, line, at, slim}) => (
  <>
    {Array.from({length: 3}, (_, i) => {
      const p = world.tracks[line].at(at - 36 - i * 78);
      return (
        <g key={i} transform={`translate(${p.x} ${p.y}) rotate(${(p.angle * 180) / Math.PI})`}>
          <rect x={-35} y={slim ? -12 : -17} width={70} height={slim ? 24 : 34} rx={i === 0 ? 12 : 7} fill="#fffdf8" stroke={COLOR.bg} strokeWidth={slim ? 3 : 5} />
          <rect x={i === 0 ? 2 : -20} y={slim ? -5 : -7} width={i === 0 ? 20 : 40} height={slim ? 10 : 14} rx={4} fill={COLOR.lines[line]} />
        </g>
      );
    })}
  </>
);

const ComboStop: React.FC<{stop: Stop; y: number; t: number}> = ({stop, y, t}) => {
  const {opacity, scale} = pop(t, stop.at);
  return (
    <At x={stop.x} y={y} opacity={opacity}>
      <g transform={`scale(${scale})`}>{stop.open ? <Ring /> : <circle r={17} fill={COLOR.closed} stroke={COLOR.bg} strokeWidth={8} />}</g>
      <text y={98 + 14 * (1 - scale)} fontFamily={FONT} fontWeight={600} fontSize={52} fill={stop.open ? COLOR.text : COLOR.closed} textAnchor="middle">
        {stop.name}
      </text>
    </At>
  );
};

const Hub: React.FC<{t: number}> = ({t}) => {
  // The station of the dead end stretches into the router.
  const k = ramp(t, T.map, 0.7);
  const open = pop(t, 0.35);
  const top = HUB_OFFSET[0];
  const reach = (HUB_OFFSET[3] - HUB_OFFSET[0]) * k;
  const r = 34;
  const refused = t >= T.refusedAlone && t < T.map + 0.25;
  const press = t > T.ride ? 1 + 0.12 * Math.exp(-(t - T.ride) * 6) : 1;
  return (
    <At x={0} y={0} opacity={open.opacity} scale={press}>
      <g transform={`translate(0 ${top}) scale(${open.scale})`}>
        <rect x={-r} y={-r} width={r * 2} height={r * 2 + reach} rx={r} fill={COLOR.bg} stroke={COLOR.text} strokeWidth={15} />
      </g>
      {refused ? (
        <g transform={`translate(0 ${top})`} opacity={1 - ramp(t, T.map, 0.25)}>
          <Verdict t={t} at={T.refusedAlone} ok={false} />
        </g>
      ) : null}
    </At>
  );
};

const Terminus: React.FC<{t: number; x: number; y: number}> = ({t, x, y}) => {
  const {opacity, scale} = pop(t, T.end + 1.45, 0.5);
  return (
    <At x={x} y={y} opacity={opacity} scale={scale}>
      <rect x={-34} y={-73} width={68} height={146} rx={34} fill={COLOR.bg} stroke={COLOR.text} strokeWidth={15} />
    </At>
  );
};

/** Breaks a long name into two lines of about the same length. */
const twoLines = (name: string) => {
  if (name.length <= 15 || !name.includes(' ')) return [name];
  const words = name.split(' ');
  const cuts = words.slice(1).map((_, i) => [words.slice(0, i + 1).join(' '), words.slice(i + 1).join(' ')]);
  return cuts.filter(([first]) => !/ \S{1,2}$/.test(first)).reduce((best, cut) => (Math.max(...cut.map((l) => l.length)) < Math.max(...best.map((l) => l.length)) ? cut : best));
};

export const MetroMap: React.FC<{world: World; t: number; lang: Lang; camera: {x: number; y: number; zoom: number}; width: number; height: number}> = ({world, t, lang, camera, width, height}) => {
  const words = WORDS[lang];
  const {tracks, laid, row, column, shelf, numberX} = world;
  const tall = world.format === 'tall';
  const request = world.requestTrain(t);
  const alone = t < T.map;
  const refusal = pop(t, T.refusedAlone + 0.08);
  const refusal2 = pop(t, T.refused + 0.08);
  const riding = t >= T.ride && t < T.tools + 1.2;

  return (
    <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} style={{position: 'absolute', inset: 0}}>
      <g transform={`translate(${width / 2} ${height / 2}) scale(${camera.zoom}) translate(${-camera.x} ${-camera.y})`}>
        <path
          d="M 900 2600 C 900 1500 2150 1100 1950 250 S 700 -900 1500 -1750 S 5900 -2300 6900 -1500 S 8300 -3100 7500 -4700"
          fill="none"
          stroke={COLOR.river}
          strokeWidth={250}
          opacity={ramp(t, T.map, 1.4)}
        />

        {[3, 2, 1, 0].map((i) => (
          <path key={i} d={tracks[i].d} fill="none" stroke={COLOR.lines[i]} strokeWidth={LINE} strokeLinejoin="round" strokeDasharray={`${Math.max(0, laid(i, t))} ${tracks[i].length + 10}`} />
        ))}

        {world.combos.map((combo, i) => {
          const s = pop(t, world.signTimes[i]);
          return (
            <React.Fragment key={combo.name}>
              <At x={world.comboSign} y={row[i] - 72} opacity={s.opacity} scale={s.scale}>
                <Sign text={combo.name} color={COLOR.lines[i]} size={54} />
              </At>
              {combo.stops.map((stop) => (
                <ComboStop key={stop.name} stop={stop} y={row[i]} t={t} />
              ))}
            </React.Fragment>
          );
        })}

        {column.map((x, i) => {
          const s = pop(t, world.columnSignTimes[i]);
          return (
            <React.Fragment key={x}>
              {words.stops[i].map((name, j) => {
                const y = world.firstStopY + j * world.stopStep;
                // The line climbs, so the lowest stop opens first.
                const at = world.columnSignTimes[i] - 0.1 - j * 0.07;
                const lines = tall ? twoLines(name) : [name];
                const size = tall ? 48 : 39;
                const p = pop(t, at);
                return (
                  <At key={name} x={x} y={y} opacity={p.opacity}>
                    <g transform={`scale(${p.scale})`}>
                      <Ring r={20} />
                    </g>
                    <text x={46 + 20 * (1 - p.scale)} y={size * (0.36 - 0.55 * (lines.length - 1))} fontFamily={FONT} fontWeight={600} fontSize={size} letterSpacing={-0.6} fill={COLOR.text}>
                      {lines.map((l, k) => (
                        <tspan key={l} x={46 + 20 * (1 - p.scale)} dy={k ? size * 1.1 : 0}>
                          {l}
                        </tspan>
                      ))}
                    </text>
                  </At>
                );
              })}
              <At x={x - 26} y={world.signY} opacity={s.opacity} scale={s.scale}>
                <Sign text={words.signs[i]} color={COLOR.lines[i]} size={tall ? 46 : 42} />
              </At>
            </React.Fragment>
          );
        })}

        {shelf.map((y, i) => {
          const p = pop(t, world.numberTimes[i], 0.5);
          const number = NUMBERS[i].toLocaleString(words.locale).replace(/\s/g, '\u00a0');
          return (
            <React.Fragment key={y}>
              <At x={numberX[i]} y={y} opacity={p.opacity} scale={p.scale}>
                <Ring r={30} />
              </At>
              <At x={numberX[i] - 30} y={y - 80 + 40 * (1 - ramp(t, world.numberTimes[i] + 0.05, 0.5))} opacity={ramp(t, world.numberTimes[i] + 0.05, 0.3)}>
                <text fontFamily={FONT} fontWeight={600} fontSize={tall ? 250 : 200} letterSpacing={-7} fill={COLOR.text}>
                  {number}
                  {/* On the tall map the caption stands above its number. */}
                  <tspan {...(tall ? {x: 4, dy: -222, fontSize: 88} : {dx: 40, fontSize: 76})} letterSpacing={-1} fontWeight={400} fill={COLOR.text2}>
                    {words.numbers[i]}
                  </tspan>
                </text>
              </At>
            </React.Fragment>
          );
        })}

        <Terminus t={t} x={world.last[0]} y={world.last[1]} />

        {/* A train leads every line while its track is being laid. */}
        {[0, 1, 2, 3].map((i) => {
          const now = laid(i, t);
          const speed = (laid(i, t + 0.02) - laid(i, t - 0.02)) / 0.04;
          const show = clamp01((speed - 150) / 500) * clamp01((t - T.map) / 0.2) * clamp01((T.end + 1.55 - t) / 0.15);
          return show > 0 ? (
            <g key={i} opacity={show}>
              <Train world={world} line={i} at={now} slim />
            </g>
          ) : null;
        })}

        {t > 0.1 && t < T.map + 0.35 ? (
          <g opacity={1 - ramp(t, T.map, 0.35)}>
            <Train world={world} line={0} at={world.requestTrain(Math.min(t, T.map - 0.01)) - 42 + 60 * ramp(t, T.map, 0.35)} />
          </g>
        ) : null}
        {riding ? (
          <g opacity={clamp01((t - T.ride) / 0.15) * (1 - ramp(t, T.tools + 0.6, 0.5))}>
            <Train world={world} line={0} at={request - 40} />
          </g>
        ) : null}

        <Hub t={t} />

        {alone ? (
          <At x={0} y={HUB_OFFSET[0] + 104} opacity={refusal.opacity * (1 - clamp01((t - T.map + 0.2) / 0.2))} scale={refusal.scale}>
            <Sign text={words.refusal} color={COLOR.err} size={44} anchor="middle" />
          </At>
        ) : null}

        <At x={world.refusedAt.x} y={row[0]}>
          <Verdict t={t} at={T.refused} ok={false} />
        </At>
        <At x={world.refusedAt.x} y={row[0] - 92} opacity={refusal2.opacity} scale={refusal2.scale}>
          <Sign text={words.refusal} color={COLOR.err} size={44} anchor="middle" />
        </At>
        <At x={world.answeredAt.x} y={row[0]}>
          <Verdict t={t} at={T.answered} ok />
        </At>
      </g>
    </svg>
  );
};

