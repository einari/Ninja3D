import type { Hold } from './hero.ts';
import { TEAM } from './team.ts';

type V3 = [number, number, number];
/** A moment of a stroke: when (seconds), and what of the hold has changed by then */
type Key = { t: number } & Partial<Hold>;

export interface Move {
  name: string;
  keys: Key[];
  length: number;
  /** The blade cuts between these two moments */
  cut?: [number, number];
  /** When the next stroke of a row may begin */
  next: number;
  /** Which way the blade goes over the picture: right, up */
  sweep?: [number, number];
  damage: number;
  reach?: number;
  /** Done with the bare hands */
  bare?: boolean;
  /** A clip of the figure that has this stroke in it, instead of hands led by `keys` */
  clip?: { [who: string]: { name: string; rate: number; from?: number } | undefined };
}

/** How each of them stands ready: the ninja with the long sword up, Sean low, the blade out to the side */
export const READY: Record<string, Hold> = {
  ninja: { r: [0.27, -0.37, 0.56], blade: [-0.3, 0.74, 0.55], edge: [0.05, -0.6, 0.75], l: [-0.33, -0.47, 0.5], fingers: [0.35, 0.55, 0.75], palm: [0.75, -0.35, 0.3] },
  sean: { r: [0.27, -0.29, 0.52], blade: [-0.42, 0.7, 0.58], edge: [0.05, -0.6, 0.75], l: [-0.29, -0.30, 0.46], fingers: [0.35, 0.65, 0.65], palm: [0.75, -0.35, 0.3] },
};

const STROKES: Move[] = [
  {
    name: 'down', length: 0.5, cut: [0.10, 0.23], next: 0.27, sweep: [-1, -0.75], damage: 1,
    keys: [
      { t: 0.08, r: [0.44, -0.02, 0.36], blade: [0.5, 0.82, -0.25], edge: [-0.6, 0.3, 0.7], l: [-0.36, -0.42, 0.42] },
      { t: 0.15, r: [0.18, -0.12, 0.66], blade: [0.25, 0.32, 0.9], edge: [-0.75, -0.6, 0.1] },
      { t: 0.20, r: [-0.16, -0.3, 0.6], blade: [-0.72, -0.25, 0.62], edge: [-0.5, -0.7, -0.3], l: [-0.42, -0.5, 0.3] },
      { t: 0.27, r: [-0.28, -0.4, 0.46], blade: [-0.92, -0.38, 0.05], edge: [-0.1, -0.6, -0.8] },
    ],
  },
  {
    name: 'across', length: 0.5, cut: [0.09, 0.22], next: 0.26, sweep: [1, 0.12], damage: 1,
    keys: [
      { t: 0.08, r: [-0.32, -0.2, 0.42], blade: [-0.92, 0.3, 0.05], edge: [0.2, 0.1, 0.95] },
      { t: 0.14, r: [-0.04, -0.17, 0.66], blade: [-0.35, 0.12, 0.93], edge: [0.95, 0.05, 0.3] },
      { t: 0.19, r: [0.32, -0.17, 0.56], blade: [0.82, 0.08, 0.5], edge: [0.4, 0.05, -0.9] },
      { t: 0.26, r: [0.46, -0.2, 0.36], blade: [0.93, 0.1, -0.3], edge: [-0.3, 0, -0.95] },
    ],
  },
  {
    name: 'over', clip: { ninja: { name: 'slash', rate: 1.9 } }, length: 0.66, cut: [0.15, 0.27], next: 0.42, sweep: [0.1, -1], damage: 2,
    keys: [
      { t: 0.12, r: [0.14, 0.12, 0.36], blade: [0.05, 0.62, -0.78], edge: [0, 0.72, 0.62], l: [0.02, 0.06, 0.34], fingers: [0.5, 0.5, 0.5] },
      { t: 0.19, r: [0.08, 0.02, 0.62], blade: [0, 0.5, 0.85], edge: [0, -0.85, 0.5], l: [-0.02, -0.08, 0.58] },
      { t: 0.25, r: [0.04, -0.32, 0.62], blade: [-0.06, -0.42, 0.9], edge: [0, -0.9, -0.42], l: [-0.06, -0.42, 0.52] },
      { t: 0.36, r: [0.04, -0.37, 0.58], blade: [-0.08, -0.5, 0.86], edge: [0, -0.86, -0.5], l: [-0.1, -0.46, 0.48] },
    ],
  },
];


/** Ready to box: the fists before the chin, thumbs up */
export const FISTS: Hold = { r: [0.17, -0.24, 0.36], blade: [-0.25, 0.95, -0.1], edge: [0, 0.1, 1], l: [-0.16, -0.18, 0.46], fingers: [0.15, 0.2, 0.95], palm: [0.95, 0.1, -0.1], turn: 0.18, curl: 1 };

/** Bare hands: left, right, and one from below that lifts them off their feet */
const BLOWS: Move[] = [
  {
    name: 'jab', bare: true, length: 0.34, cut: [0.07, 0.15], next: 0.19, sweep: [0.2, 0], damage: 1, reach: 1.75,
    keys: [
      { t: 0.03, l: [-0.2, -0.2, 0.34], turn: 0.3 },
      { t: 0.09, l: [-0.02, -0.12, 0.82], fingers: [0.05, 0, 1], palm: [0.2, -0.95, 0], turn: -0.35, r: [0.2, -0.2, 0.28] },
      { t: 0.15, l: [-0.02, -0.12, 0.8], turn: -0.35 },
    ],
  },
  {
    name: 'cross', bare: true, length: 0.38, cut: [0.09, 0.17], next: 0.22, sweep: [-0.2, 0], damage: 1, reach: 1.8,
    keys: [
      { t: 0.04, r: [0.27, -0.2, 0.22], turn: -0.25, l: [-0.2, -0.16, 0.34] },
      { t: 0.11, r: [0.0, -0.10, 0.84], blade: [-0.98, 0.15, 0], edge: [0, 0, 1], turn: 0.62 },
      { t: 0.17, r: [0.0, -0.10, 0.82], turn: 0.62 },
    ],
  },
  {
    name: 'upper', bare: true, length: 0.56, cut: [0.14, 0.26], next: 0.42, sweep: [0, 1], damage: 2, reach: 1.8,
    keys: [
      { t: 0.10, r: [0.3, -0.66, 0.16], blade: [-0.2, 0.3, 0.9], edge: [0, 1, 0], turn: -0.45, l: [-0.2, -0.16, 0.36] },
      { t: 0.18, r: [0.08, -0.2, 0.62], blade: [-0.9, 0.1, 0.3], edge: [0, 1, 0.2], turn: 0.35 },
      { t: 0.25, r: [0.02, 0.22, 0.5], blade: [-0.95, 0.2, 0], edge: [0, 1, 0.1], turn: 0.6 },
      { t: 0.33, r: [0.02, 0.24, 0.44], turn: 0.55 },
    ],
  },
];

/** The mutant's: whole clips (blender/characters/mutant.py), one arm, the other arm, then both fists down on them */
const HOOKS: Move[] = [
  { name: 'hook', bare: true, keys: [], clip: { mutant: { name: 'hook', rate: 1.35 } }, length: 0.5, cut: [0.18, 0.30], next: 0.38, sweep: [-1, 0], damage: 2, reach: 2.5 },
  { name: 'hookl', bare: true, keys: [], clip: { mutant: { name: 'hookl', rate: 1.35 } }, length: 0.5, cut: [0.18, 0.30], next: 0.38, sweep: [1, 0], damage: 2, reach: 2.5 },
  { name: 'pound', bare: true, keys: [], clip: { mutant: { name: 'slam', rate: 1.35 } }, length: 0.72, cut: [0.32, 0.42], next: 0.6, sweep: [0, -1], damage: 4, reach: 2.9 },
];
/** And his great blow: the ground jumps, and everybody on it */
export const QUAKE: Move = { name: 'quake', bare: true, keys: [], clip: { mutant: { name: 'slam', rate: 1.0 } }, length: 1.0, next: 1.0, damage: 6 };

READY.mutant = FISTS;
for (const id of TEAM) READY[id] = FISTS;
export const MOVES: Record<string, Move[]> = {
  mutant: HOOKS,
  fists: BLOWS,
  ninja: STROKES,
  // (Sean is quicker with his short blade)
  sean: STROKES.map((m) => ({ ...m, length: m.length * 0.82, next: m.next * 0.82, cut: [m.cut![0] * 0.82, m.cut![1] * 0.82] as [number, number], keys: m.keys.map((k) => ({ ...k, t: k.t * 0.82 })) })),
};

/** The sword goes over his shoulder, or comes from there (halfway through it changes hands) */
export const SWORD: Move = {
  name: 'sword', length: 0.44, next: 0.44, damage: 0,
  keys: [
    { t: 0.17, r: [0.24, 0.16, -0.06], blade: [-0.2, -0.75, -0.6], edge: [0, 0.4, -0.8], turn: -0.1, l: [-0.3, -0.5, 0.3] },
    { t: 0.24, r: [0.24, 0.17, -0.05], turn: -0.1 },
  ],
};
/** What he carries leaves his hands (which go with it, hero.ts: the keys are only for what comes after) */
export const HURL: Move = {
  name: 'hurl', length: 0.42, next: 0.42, damage: 0,
  keys: [
    { t: 0.08, r: [0.27, 0.40, -0.12], l: [-0.27, 0.40, -0.12], turn: 0 },
    { t: 0.16, r: [0.24, 0.22, 0.6], l: [-0.24, 0.22, 0.6], turn: 0 },
    { t: 0.26, r: [0.22, -0.1, 0.66], l: [-0.22, -0.1, 0.66], turn: 0 },
  ],
};
/** Bends down for it */
export const LIFT: Move = {
  name: 'lift', length: 0.36, next: 0.36, damage: 0,
  keys: [
    { t: 0.10, r: [0.3, -0.72, 0.5], blade: [0, 0.2, 1], edge: [1, 0, 0], l: [-0.3, -0.72, 0.5], fingers: [0.4, -0.2, 0.8], palm: [0.9, 0.3, 0], turn: 0, curl: 0 },
    { t: 0.24, r: [0.3, 0.0, 0.5], l: [-0.3, 0.0, 0.5], turn: 0 },
  ],
};

export const FLASH: Move = {
  name: 'flash', clip: { ninja: { name: 'slash', rate: 0.95 } }, length: 1.1, next: 1.1, damage: 99, cut: [0.0, 0.0], sweep: [1, 0.3],
  keys: [
    { t: 0.22, r: [-0.3, -0.24, 0.36], blade: [-0.95, -0.2, 0.1], edge: [0.1, 0.1, 0.95], l: [-0.3, -0.12, 0.44], fingers: [0.8, 0.5, 0.2] },
    { t: 0.40, r: [-0.3, -0.24, 0.36], blade: [-0.95, -0.2, 0.1], edge: [0.1, 0.1, 0.95] },
    { t: 0.47, r: [0.0, -0.12, 0.7], blade: [-0.2, 0.2, 0.95], edge: [0.95, 0.1, 0.2] },
    { t: 0.53, r: [0.46, 0.02, 0.5], blade: [0.8, 0.55, 0.1], edge: [0.3, 0.2, -0.9], l: [-0.4, -0.4, 0.36] },
    { t: 0.85, r: [0.46, 0.0, 0.46], blade: [0.76, 0.6, 0.0], edge: [0.3, 0.2, -0.9] },
  ],
};

export const THROW: Move = {
  name: 'throw', clip: { sean: { name: 'throw', rate: 1.1 } }, length: 0.46, next: 0.4, damage: 2, cut: [0.16, 0.16],
  keys: [
    { t: 0.09, r: [0.46, 0.02, 0.24], blade: [0.7, 0.65, -0.35], edge: [-0.5, 0.2, 0.8], l: [-0.2, -0.24, 0.52] },
    { t: 0.17, r: [0.0, -0.12, 0.72], blade: [-0.4, 0.1, 0.9], edge: [-0.8, -0.1, 0.2] },
    { t: 0.28, r: [-0.16, -0.24, 0.62], blade: [-0.9, -0.1, 0.4], edge: [-0.4, -0.1, -0.8] },
  ],
};

/** The monkeys': whatever they have to throw, one after the other */
export const LOB: Move = { name: 'lob', bare: true, keys: [], clip: {}, length: 0.44, next: 0.44, damage: 2 };
/** and all of it at once, whirling round */
export const VOLLEY: Move = { name: 'volley', bare: true, keys: [], clip: {}, length: 1.05, next: 1.05, damage: 3 };
for (const id of TEAM) {
  LOB.clip![id] = { name: 'throw', rate: 1.6, from: 0.12 };
  VOLLEY.clip![id] = { name: 'throw', rate: 0.75 };
}

export const SPIN: Move = {
  name: 'spin', clip: { sean: { name: 'super_attack', rate: 0.5 } }, length: 1.3, next: 1.3, damage: 6, cut: [0.3, 1.1],
  keys: [
    { t: 0.2, r: [0.1, 0.08, 0.5], blade: [0.0, 0.95, 0.2], edge: [0, -0.2, 0.95], l: [-0.1, 0.02, 0.46], fingers: [0.4, 0.8, 0.3] },
    { t: 1.1, r: [0.1, 0.10, 0.5], blade: [0.05, 0.95, 0.15], edge: [0, -0.2, 0.95], l: [-0.1, 0.04, 0.46], fingers: [0.4, 0.8, 0.3] },
  ],
};

/** Other ways to hold the arms: guarding */
export const HOLDS: Record<string, Partial<Hold>> = {
  // (at rest: the long blade low and away from him; up over the shoulder it went through his scarf)
  rest: { r: [0.37, -0.62, 0.24], blade: [0.42, -0.42, 0.8], edge: [0.1, -0.88, -0.4], l: [-0.36, -0.6, 0.2], fingers: [0.05, -0.8, 0.55], palm: [0.95, 0, 0.1], turn: 0, curl: 0.55 },
  arms: { r: [0.1, -0.08, 0.36], blade: [-0.3, 0.95, 0.05], edge: [0, 0, 1], l: [-0.1, -0.06, 0.4], fingers: [0.2, 0.9, 0.2], palm: [0.3, -0.1, -0.95], turn: 0, curl: 1 },
  guard: { r: [0.26, -0.13, 0.5], blade: [-0.95, 0.26, 0.12], edge: [0.05, 0.1, 0.98], l: [-0.42, -0.14, 0.52], fingers: [0.2, 0.9, 0.25], palm: [0.1, -0.1, 0.98] },
};

const lerp = (a: V3, b: V3, k: number): V3 => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k];

/** How far the trunk turns with it: told, or as the sword arm goes */
export const turnOf = (h: Hold): number => h.turn ?? -h.r[0] * 1.25;

export function mix(a: Hold, b: Hold, k: number): Hold {
  const num = (x: number, y: number): number => x + (y - x) * k;
  return { turn: num(turnOf(a), turnOf(b)), curl: num(a.curl ?? 0, b.curl ?? 0), r: lerp(a.r, b.r, k), blade: lerp(a.blade, b.blade, k), edge: lerp(a.edge, b.edge, k), l: lerp(a.l, b.l, k), fingers: lerp(a.fingers, b.fingers, k), palm: lerp(a.palm, b.palm, k) };
}

/** The hold `t` seconds into a stroke that began in `from` and comes back to `rest` */
export function during(m: Move, t: number, from: Hold, rest: Hold): Hold {
  let a = from, ta = 0;
  let cur = from;
  for (const k of m.keys) {
    // (a stroke that says nothing of the trunk takes it along with the sword arm)
    cur = { ...cur, turn: undefined, ...k };
    if (t < k.t) {
      const s = (t - ta) / Math.max(1e-4, k.t - ta);
      return mix(a, cur, s * s * (3 - 2 * s) * 0.4 + s * 0.6);
    }
    a = cur;
    ta = k.t;
  }
  const s = Math.min(1, (t - ta) / Math.max(1e-4, m.length - ta));
  return mix(a, rest, s * s * (3 - 2 * s));
}
