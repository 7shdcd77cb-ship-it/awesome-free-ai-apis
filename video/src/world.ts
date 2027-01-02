// The map the camera flies over: four lines from the dead end to the last station.
import {T, keyed} from './timeline.ts';
import {track, type Pt, type Track} from './track.ts';

export const COLOR = {
  bg: '#1d1c1b',
  river: '#22343a',
  text: '#f5f2ec',
  text2: '#c2bcb2',
  closed: '#7d776e',
  ink: '#1d1c1b',
  ok: '#5fcb8c',
  err: '#ff6b81',
  lines: ['#f2693a', '#5b9dff', '#2bb598', '#f2c53d'],
} as const;

export const HUB_OFFSET = [-39, -13, 13, 39] as const;
export type Format = 'wide' | 'tall';

/** What differs between the 16:9 map and the 9:16 one. Everything else follows from these numbers. */
const LAYOUT = {
  wide: {
    row: [-390, -130, 130, 390], // the combos
    comboSign: 470,
    column: [3500, 4130, 4780, 5330], // the tools
    signY: -1985,
    stopStep: 132,
    shelf: [-3140, -2860, -2580, -2300], // the catalogue
    numberX: [6500, 6870, 7240, 7610], // a step to the right on every line
    shelfEnd: 9170, // just outside the frame
    join: 9640,
    last: [9900, -2720],
  },
  tall: {
    row: [-495, -165, 165, 495],
    comboSign: 575,
    column: [3500, 4090, 4705, 5290],
    signY: -1985,
    stopStep: 180,
    shelf: [-3590, -3160, -2730, -2300],
    numberX: [6500, 6590, 6680, 6770],
    shelfEnd: 8600,
    join: 9420, // the bundle fills the last frame up to its left edge
    last: [9900, -2945],
  },
} as const;

const START_X = -1700;
const MAP_END_X = 3200;

export type Stop = {name: string; x: number; line: number; open: boolean; at: number};

const makeWorld = (format: Format) => {
  const {row: ROW, column: COLUMN, shelf: SHELF, signY, last: LAST, ...rest} = LAYOUT[format];

  const tracks: Track[] = [0, 1, 2, 3].map((i) => {
    const hub = HUB_OFFSET[i];
    const row = ROW[i];
    const col = COLUMN[i];
    const shelf = SHELF[i];
    const last = LAST[1] + HUB_OFFSET[i];
    // The outer lines leave the bundle first, so the lines never touch.
    const leave = i === 0 || i === 3 ? 130 : 156;
    const join = rest.join - (i === 0 || i === 3 ? 0 : 26);
    return track(
      [
        [START_X, hub],
        [leave, hub],
        [leave + Math.abs(row - hub), row],
        [col - 170, row],
        [col, row - 170],
        [col, shelf + 130],
        [col + 130, shelf],
        [join - Math.abs(shelf - last), shelf],
        [join, last],
        [LAST[0], last],
      ],
      70,
    );
  });

  const marks = tracks.map((t, i) => ({
    start: t.lengthAt([START_X + 1, HUB_OFFSET[i]]),
    hub: t.lengthAt([0, HUB_OFFSET[i]]),
    mapEnd: t.lengthAt([MAP_END_X, ROW[i]]),
    signs: t.lengthAt([COLUMN[i], signY - 70]),
    shelfEnd: t.lengthAt([rest.shelfEnd, SHELF[i]]),
    last: t.length,
  }));

  /** How much of line `i` is laid at second `t`. */
  const laid = (i: number, t: number) => {
    const m = marks[i];
    const late = i * 0.09;
    return keyed(t, [
      // The first line ends at the dead end and waits there; the others run through the new hub without a stop.
      ...(i === 0 ? ([[-0.5, m.start], [1.0, m.hub], [T.map + 0.6, m.hub]] as const) : ([[T.map, m.start]] as const)),
      [T.map + 2.5 + late, m.mapEnd],
      [T.tools + 0.1 + late, m.mapEnd],
      [T.tools + 2.1 + late, m.signs],
      [T.catalog + late, m.signs],
      [T.catalog + 2.1 + late, m.shelfEnd],
      [T.end + late, m.shelfEnd],
      [T.end + 1.5 + late, m.last],
    ]);
  };

  /** The second at which line `i` reaches a point, so that a station opens when its track arrives. */
  const reached = (i: number, p: Pt) => {
    const len = tracks[i].lengthAt(p);
    for (let t = 0; t <= T.done; t += 1 / 120) if (laid(i, t) >= len) return t;
    return T.done;
  };

  const stops = (line: number, list: readonly (readonly [string, number, boolean?])[]): Stop[] =>
    list.map(([name, x, closed]) => ({name, x, line, open: !closed, at: reached(line, [x, ROW[line]])}));

  // Members of four combos in the order of iishkorouter/presets.json, a few left out. A grey one needs a key.
  const combos = [
    {name: 'auto/coding', stops: stops(0, [['Aclide', 880, true], ['SilvR AI', 1200, true], ['Google AI', 1550, true], ['Kilo', 1890], ['Vireonix', 2230], ['FLM', 2560]])},
    {name: 'auto/smart', stops: stops(1, [['Aclide', 880, true], ['GrexLabs', 1210, true], ['OpenRouter', 1580, true], ['Kilo', 1920], ['Vireonix', 2250], ['FLM', 2560]])},
    {name: 'auto/keyless', stops: stops(2, [['Kilo', 940], ['Vireonix', 1240], ['FLM', 1520], ['Free.ai', 1800], ['APIsFreeLLM', 2140], ['FreeAPIAI', 2530]])},
    {name: 'auto/fastest', stops: stops(3, [['Kilo', 940], ['Vireonix', 1230], ['FLM', 1510], ['Free.ai', 1790], ['Groq', 2080, true]])},
  ];

  const kilo = tracks[0].lengthAt([1890, ROW[0]]);
  const vireonix = tracks[0].lengthAt([2230, ROW[0]]);

  /** The train that carries the request, as a length along the first line. */
  const requestTrain = (t: number) =>
    t < T.map
      ? keyed(t, [[0.1, marks[0].start + 200], [T.refusedAlone, marks[0].hub]], (x) => 1 - (1 - x) ** 2)
      : keyed(t, [
          [T.ride, marks[0].hub],
          [T.refused, kilo],
          [T.onward, kilo],
          [T.answered, vireonix],
        ]);

  return {
    ...rest,
    format,
    row: ROW,
    column: COLUMN,
    shelf: SHELF,
    signY,
    last: LAST,
    firstStopY: signY + (format === 'tall' ? 150 : 130),
    tracks,
    laid,
    combos,
    requestTrain,
    refusedAt: tracks[0].at(kilo),
    answeredAt: tracks[0].at(vireonix),
    signTimes: ROW.map((y, i) => reached(i, [LAYOUT[format].comboSign + 150, y])),
    columnSignTimes: COLUMN.map((x, i) => reached(i, [x, signY])),
    numberTimes: SHELF.map((y, i) => reached(i, [LAYOUT[format].numberX[i], y])),
  };
};

export type World = ReturnType<typeof makeWorld>;

export const WORLDS: Record<Format, World> = {wide: makeWorld('wide'), tall: makeWorld('tall')};
