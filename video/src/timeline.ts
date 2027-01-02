// Every moment of the film in seconds. One beat is 0.6 s (100 BPM), and every cut sits on a beat,
// so that sound.ts can score the same moments.
export const BEAT = 0.6;
export const FPS = 60;

export const T = {
  refusedAlone: 1.8, // the only gateway refuses
  map: 4.2, // the map unfolds from the dead end
  ride: 8.4, // the request leaves the hub
  refused: 10.8, // the first gateway on the line refuses
  onward: 11.4,
  answered: 12.0, // the next one answers
  tools: 13.8,
  catalog: 18.6,
  end: 23.4,
  done: 28.8,
} as const;

export const clamp01 = (x: number) => Math.min(1, Math.max(0, x));
export const easeOut = (x: number) => 1 - (1 - x) ** 4;
export const easeInOut = (x: number) => x * x * x * (x * (x * 6 - 15) + 10);

/** 0 before `at`, 1 after `at + length`, eased in between. */
export const ramp = (t: number, at: number, length: number, ease = easeOut) => ease(clamp01((t - at) / length));

export const mix = (a: number, b: number, k: number) => a + (b - a) * k;

/** Values held at keyframes with an ease between each pair. */
export const keyed = (t: number, keys: readonly (readonly [number, number])[], ease = easeInOut) => {
  if (t <= keys[0][0]) return keys[0][1];
  for (let i = 1; i < keys.length; i++) {
    const [t1, v1] = keys[i];
    const [t0, v0] = keys[i - 1];
    if (t < t1) return mix(v0, v1, ease((t - t0) / (t1 - t0)));
  }
  return keys[keys.length - 1][1];
};
