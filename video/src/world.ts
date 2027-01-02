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
export const ROW = [-390, -130, 130, 390] as const; // the combos
export const COLUMN = [3500, 4130, 4780, 5330] as const; // the tools
export const SIGN_Y = -1985;
export const FIRST_STOP_Y = -1855;
export const STOP_STEP = 132;
export const SHELF = [-3140, -2860, -2580, -2300] as const; // the catalogue
export const NUMBER_X = [6500, 6870, 7240, 7610] as const; // a step to the right on every line
export const LAST: Pt = [9900, -2720];

const START_X = -1700;
const MAP_END_X = 3200;
const SHELF_END_X = 9170;

export const TRACKS: Track[] = [0, 1, 2, 3].map((i) => {
  const hub = HUB_OFFSET[i];
  const row = ROW[i];
  const col = COLUMN[i];
  const shelf = SHELF[i];
  const last = LAST[1] + HUB_OFFSET[i];
  // The outer lines leave the bundle first, so the lines never touch.
  const leave = i === 0 || i === 3 ? 130 : 156;
  const join = 9640 - (i === 0 || i === 3 ? 0 : 26);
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

const marks = TRACKS.map((t, i) => ({
  start: t.lengthAt([START_X + 1, HUB_OFFSET[i]]),
  hub: t.lengthAt([0, HUB_OFFSET[i]]),
  mapEnd: t.lengthAt([MAP_END_X, ROW[i]]),
  signs: t.lengthAt([COLUMN[i], SIGN_Y - 70]),
  shelfEnd: t.lengthAt([SHELF_END_X, SHELF[i]]),
  last: t.length,
}));

/** How much of line `i` is laid at second `t`. */
export const laid = (i: number, t: number) => {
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
export const reached = (i: number, p: Pt) => {
  const len = TRACKS[i].lengthAt(p);
  for (let t = 0; t <= T.done; t += 1 / 120) if (laid(i, t) >= len) return t;
  return T.done;
};

export type Stop = {name: string; x: number; line: number; open: boolean; at: number};

const stops = (line: number, list: readonly (readonly [string, number, boolean?])[]): Stop[] =>
  list.map(([name, x, closed]) => ({name, x, line, open: !closed, at: reached(line, [x, ROW[line]])}));

// Members of four combos in the order of iishkorouter/presets.json, a few left out. A grey one needs a key.
export const COMBOS = [
  {name: 'auto/coding', stops: stops(0, [['Aclide', 880, true], ['SilvR AI', 1200, true], ['Google AI', 1550, true], ['Kilo', 1890], ['Vireonix', 2230], ['FLM', 2560]])},
  {name: 'auto/smart', stops: stops(1, [['Aclide', 880, true], ['GrexLabs', 1210, true], ['OpenRouter', 1580, true], ['Kilo', 1920], ['Vireonix', 2250], ['FLM', 2560]])},
  {name: 'auto/keyless', stops: stops(2, [['Kilo', 940], ['Vireonix', 1240], ['FLM', 1520], ['Free.ai', 1800], ['APIsFreeLLM', 2140], ['FreeAPIAI', 2530]])},
  {name: 'auto/fastest', stops: stops(3, [['Kilo', 940], ['Vireonix', 1230], ['FLM', 1510], ['Free.ai', 1790], ['Groq', 2080, true]])},
] as const;

export const KILO = TRACKS[0].lengthAt([1890, ROW[0]]);
export const VIREONIX = TRACKS[0].lengthAt([2230, ROW[0]]);
const TO_GATEWAY = marks[0].hub;

/** The train that carries the request, as a length along the first line. */
export const requestTrain = (t: number) =>
  t < T.map
    ? keyed(t, [[0.1, marks[0].start + 200], [T.refusedAlone, TO_GATEWAY]], (x) => 1 - (1 - x) ** 2)
    : keyed(t, [
        [T.ride, marks[0].hub],
        [T.refused, KILO],
        [T.onward, KILO],
        [T.answered, VIREONIX],
      ]);
