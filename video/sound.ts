// Writes the scores, src/sound-wide.wav and src/sound-tall.wav. Every sound sits on a moment of src/timeline.ts:
// a station that opens is a note, a refusal is a low buzz, an answer is a bell.
import {writeFileSync} from 'node:fs';
import {BEAT, T, clamp01} from './src/timeline.ts';
import {WORLDS, type Format} from './src/world.ts';

const RATE = 48000;
const N = Math.round(T.done * RATE);
const hz = (midi: number) => 440 * 2 ** ((midi - 69) / 12);
let seed = 7;
const noise = () => {
  seed = (seed * 16807) % 2147483647;
  return (seed / 2147483647) * 2 - 1;
};

const compose = (format: Format) => {
  const world = WORLDS[format];
  seed = 7;
  const dry = [new Float32Array(N), new Float32Array(N)];
  const wet = [new Float32Array(N), new Float32Array(N)];

  /** Adds `wave(seconds since the start)` at `at`. `pan` runs from -1 to 1, `room` is the share sent to the reverb. */
  const play = (at: number, length: number, gain: number, pan: number, room: number, wave: (t: number) => number) => {
    const from = Math.round(at * RATE);
    const left = Math.cos(((pan + 1) * Math.PI) / 4);
    const right = Math.sin(((pan + 1) * Math.PI) / 4);
    for (let i = 0; i < length * RATE && from + i < N; i++) {
      if (from + i < 0) continue;
      const v = wave(i / RATE) * gain;
      dry[0][from + i] += v * left;
      dry[1][from + i] += v * right;
      wet[0][from + i] += v * left * room;
      wet[1][from + i] += v * right * room;
    }
  };

  const sin = (f: number, t: number) => Math.sin(2 * Math.PI * f * t);
  const fade = (t: number, length: number, attack: number, release: number) => clamp01(t / attack) * clamp01((length - t) / release);

  const pluck = (at: number, midi: number, gain: number, pan = 0) =>
    play(at, 1.4, gain, pan, 0.5, (t) => {
      const f = hz(midi);
      return clamp01(t / 0.004) * Math.exp(-t * 5.5) * (sin(f, t) + 0.35 * sin(2 * f, t) * Math.exp(-t * 9) + 0.12 * sin(4 * f, t) * Math.exp(-t * 18));
    });

  const bell = (at: number, midi: number, gain: number, pan = 0) =>
    play(at, 3, gain, pan, 0.8, (t) => {
      const f = hz(midi);
      return clamp01(t / 0.003) * Math.exp(-t * 2.2) * Math.sin(2 * Math.PI * f * t + 1.1 * Math.exp(-t * 5) * sin(f * 2.0, t));
    });

  const buzz = (at: number, gain: number) =>
    [0, 0.16].forEach((later, i) =>
      play(at + later, 0.3, gain, 0, 0.25, (t) => {
        const f = hz(i ? 42 : 45);
        let v = 0;
        for (let h = 1; h <= 7; h += 2) v += sin(f * h, t) / h ** 1.35;
        return v * fade(t, i ? 0.3 : 0.14, 0.006, i ? 0.22 : 0.03);
      }),
    );

  const pad = (at: number, length: number, notes: number[], gain: number) =>
    notes.forEach((midi, i) =>
      play(at, length + 0.9, gain, (i / (notes.length - 1)) * 1.2 - 0.6, 0.5, (t) => {
        const f = hz(midi);
        return fade(t, length + 0.9, 0.5, 0.9) * (sin(f, t) + sin(f * 1.004, t) + 0.22 * sin(f * 2.001, t));
      }),
    );

  const bass = (at: number, midi: number, gain: number) =>
    play(at, 0.6, gain, 0, 0.05, (t) => clamp01(t / 0.008) * Math.exp(-t * 6) * (sin(hz(midi), t) + 0.3 * sin(hz(midi + 12), t)));

  /** Wheels over a rail joint: two soft ticks. */
  const wheels = (at: number, gain: number, pan: number) =>
    [0, 0.11].forEach((later) => {
      let low = 0;
      play(at + later, 0.07, gain, pan, 0.15, (t) => {
        low += 0.28 * (noise() - low);
        return low * Math.exp(-t * 75);
      });
    });

  const rush = (at: number, length: number, gain: number) => {
    for (const pan of [-0.7, 0.7]) {
      let a = 0;
      let b = 0;
      play(at, length, gain, pan, 0.4, (t) => {
        const k = Math.sin((Math.PI * t) / length) ** 2;
        const open = 0.015 + 0.09 * k;
        a += open * (noise() - a);
        b += open * (a - b);
        return b * k * 2.2;
      });
    }
  };

  // Chords change on the cuts: [second, root of the bass, notes of the pad].
  const CHORDS: [number, number, number[]][] = [
    [0, 33, [57, 60, 64]], // A minor, waiting
    [T.map, 29, [53, 57, 60, 64]],
    [T.map + 4 * BEAT, 31, [55, 59, 62, 64]],
    [T.ride, 33, [57, 60, 64, 67]],
    [T.refused, 26, [53, 57, 60, 62]],
    [T.answered, 36, [55, 60, 64, 67]],
    [T.tools, 29, [53, 57, 60, 64]],
    [T.tools + 4 * BEAT, 31, [55, 59, 62, 67]],
    [T.catalog, 33, [57, 60, 64, 67]],
    [T.catalog + 4 * BEAT, 29, [53, 57, 60, 64]],
    [T.end, 31, [55, 59, 62, 67]],
    [T.end + 3 * BEAT, 36, [55, 60, 64, 67, 72]],
  ];
  CHORDS.forEach(([at, root, notes], i) => {
    const until = CHORDS[i + 1]?.[0] ?? T.done - 0.9;
    pad(at, until - at, notes, at === 0 ? 0.022 : 0.027);
    if (at === 0) return;
    for (let b = at; b < until - 0.01 && b < T.end + 3.5 * BEAT; b += BEAT) bass(b, root, 0.3);
  });

  // Wheels turn while a train moves and stop when it stops.
  for (let b = 0.3; b < T.end + 2.4 * BEAT; b += BEAT / 2) {
    const still = (b > T.refusedAlone - 0.1 && b < T.map + 0.5) || (b > T.refused - 0.05 && b < T.onward - 0.05) || (b > T.answered - 0.05 && b < T.tools);
    if (!still) wheels(b, 0.5, Math.sin(b) * 0.4);
  }

  const SCALE = [60, 62, 64, 67, 69]; // C pentatonic fits every chord above
  const note = (step: number) => SCALE[step % 5] + 12 * Math.floor(step / 5);
  const onGrid = (at: number) => Math.round(at / (BEAT / 8)) * (BEAT / 8);

  world.combos.forEach((combo, line) => combo.stops.forEach((stop, i) => pluck(onGrid(stop.at), note(3 + i + (3 - line)), stop.open ? 0.1 : 0.045, (stop.x - 1700) / 1500)));
  world.columnSignTimes.forEach((at, i) => {
    for (let j = 0; j < 6; j++) pluck(onGrid(at - 0.1 - j * 0.07), note(12 - j + i), 0.06, i * 0.4 - 0.6);
  });
  world.numberTimes.forEach((at, i) => bell(onGrid(at), note(10 - 2 * i), 0.11, 0.3 - i * 0.2));

  pluck(0.3, 57, 0.12, -0.3);
  buzz(T.refusedAlone, 0.26);
  buzz(T.refused, 0.22);
  bell(T.answered, 79, 0.2, -0.15);
  bell(T.answered + BEAT / 4, 84, 0.22, 0.15);
  rush(T.map - 0.1, 2.2, 0.5);
  rush(T.ride, 1.4, 0.25);
  rush(T.tools - 0.1, 2.2, 0.5);
  rush(T.catalog - 0.1, 2.1, 0.5);
  rush(T.end - 0.1, 1.9, 0.5);
  [72, 76, 79, 84].forEach((midi, i) => bell(T.end + 3 * BEAT + i * 0.05, midi, 0.13, i * 0.3 - 0.45));

  // A small room: four combs and two all-passes for each ear.
  const room = (input: Float32Array, spread: number) => {
    const out = new Float32Array(N);
    for (const [ms, back] of [[29.7, 0.8], [37.1, 0.78], [41.1, 0.76], [43.7, 0.74]]) {
      const size = Math.round(((ms + spread) * RATE) / 1000);
      const line = new Float32Array(size);
      let damp = 0;
      for (let i = 0; i < N; i++) {
        const y = line[i % size];
        damp += 0.45 * (y - damp);
        line[i % size] = input[i] + damp * back;
        out[i] += y * 0.25;
      }
    }
    for (const ms of [5, 1.7]) {
      const size = Math.round((ms * RATE) / 1000);
      const line = new Float32Array(size);
      for (let i = 0; i < N; i++) {
        const y = line[i % size];
        const v = out[i] + y * 0.6;
        line[i % size] = v;
        out[i] = y - v * 0.6;
      }
    }
    return out;
  };
  const mixed = [0, 1].map((ear) => {
    const tail = room(wet[ear], ear * 0.9);
    return dry[ear].map((v, i) => v + tail[i] * 0.5);
  });

  const peak = mixed.reduce((m, c) => c.reduce((n, v) => Math.max(n, Math.abs(v)), m), 0);
  const wav = Buffer.alloc(44 + N * 4);
  wav.write('RIFF', 0);
  wav.writeUInt32LE(36 + N * 4, 4);
  wav.write('WAVEfmt ', 8);
  wav.writeUInt32LE(16, 16);
  wav.writeUInt16LE(1, 20);
  wav.writeUInt16LE(2, 22);
  wav.writeUInt32LE(RATE, 24);
  wav.writeUInt32LE(RATE * 4, 28);
  wav.writeUInt16LE(4, 32);
  wav.writeUInt16LE(16, 34);
  wav.write('data', 36);
  wav.writeUInt32LE(N * 4, 40);
  for (let i = 0; i < N; i++) {
    const out = clamp01((T.done - i / RATE) / 0.8);
    // tanh rounds the loudest moments off instead of clipping them
    mixed.forEach((c, ear) => wav.writeInt16LE(Math.round(Math.tanh((c[i] / peak) * 1.3) * 0.72 * out * 32767), 44 + i * 4 + ear * 2));
  }
  writeFileSync(new URL(`./src/sound-${format}.wav`, import.meta.url), wav);
  console.log(`sound-${format}.wav: ${T.done} s, peak before scaling ${peak.toFixed(2)}`);
};

compose('wide');
compose('tall');
