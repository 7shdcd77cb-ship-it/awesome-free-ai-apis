// A metro line: a polyline with rounded corners that knows the place of any point along its length.
export type Pt = readonly [number, number];
export type Place = {x: number; y: number; angle: number};

type Seg =
  | {kind: 'line'; a: Pt; b: Pt; len: number}
  | {kind: 'arc'; c: Pt; r: number; from: number; sweep: number; len: number};

export type Track = {
  d: string;
  length: number;
  at: (len: number) => Place;
  /** The length at which the line passes a point that lies on one of its straight parts. */
  lengthAt: (p: Pt) => number;
};

export const track = (points: readonly Pt[], radius: number): Track => {
  const segs: Seg[] = [];
  let d = `M ${points[0][0]} ${points[0][1]}`;
  let from: Pt = points[0];
  const line = (to: Pt) => {
    segs.push({kind: 'line', a: from, b: to, len: Math.hypot(to[0] - from[0], to[1] - from[1])});
    d += ` L ${to[0]} ${to[1]}`;
    from = to;
  };
  for (let i = 1; i < points.length - 1; i++) {
    const [p, q, n] = [points[i - 1], points[i], points[i + 1]];
    const a0 = Math.atan2(q[1] - p[1], q[0] - p[0]);
    const a1 = Math.atan2(n[1] - q[1], n[0] - q[0]);
    const turn = Math.atan2(Math.sin(a1 - a0), Math.cos(a1 - a0));
    if (Math.abs(turn) < 1e-6) {
      line(q);
      continue;
    }
    const cut = radius * Math.tan(Math.abs(turn) / 2);
    const side = Math.sign(turn);
    line([q[0] - cut * Math.cos(a0), q[1] - cut * Math.sin(a0)]);
    const c: Pt = [from[0] - side * radius * Math.sin(a0), from[1] + side * radius * Math.cos(a0)];
    segs.push({kind: 'arc', c, r: radius, from: a0 - (side * Math.PI) / 2, sweep: turn, len: radius * Math.abs(turn)});
    from = [q[0] + cut * Math.cos(a1), q[1] + cut * Math.sin(a1)];
    d += ` A ${radius} ${radius} 0 0 ${side > 0 ? 1 : 0} ${from[0]} ${from[1]}`;
  }
  line(points[points.length - 1]);

  const at = (len: number): Place => {
    let rest = Math.max(0, len);
    for (let i = 0; i < segs.length; i++) {
      const s = segs[i];
      if (rest > s.len && i < segs.length - 1) {
        rest -= s.len;
        continue;
      }
      if (s.kind === 'line') {
        const k = s.len ? Math.min(1, rest / s.len) : 0;
        return {
          x: s.a[0] + (s.b[0] - s.a[0]) * k,
          y: s.a[1] + (s.b[1] - s.a[1]) * k,
          angle: Math.atan2(s.b[1] - s.a[1], s.b[0] - s.a[0]),
        };
      }
      const a = s.from + s.sweep * (rest / s.len);
      return {
        x: s.c[0] + s.r * Math.cos(a),
        y: s.c[1] + s.r * Math.sin(a),
        angle: a + (Math.sign(s.sweep) * Math.PI) / 2,
      };
    }
    throw new Error('empty track');
  };

  const lengthAt = ([x, y]: Pt) => {
    let before = 0;
    for (const s of segs) {
      if (s.kind === 'line') {
        const k = ((x - s.a[0]) * (s.b[0] - s.a[0]) + (y - s.a[1]) * (s.b[1] - s.a[1])) / (s.len * s.len || 1);
        const off = Math.hypot(s.a[0] + (s.b[0] - s.a[0]) * k - x, s.a[1] + (s.b[1] - s.a[1]) * k - y);
        if (off < 1 && k > -0.001 && k < 1.001) return before + k * s.len;
      }
      before += s.len;
    }
    throw new Error(`no straight part of the line passes ${x}, ${y}`);
  };

  return {d, length: segs.reduce((n, s) => n + s.len, 0), at, lengthAt};
};
