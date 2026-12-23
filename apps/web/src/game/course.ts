/**
 * What comes towards one in the chase: rows of hurdles over three lanes, discs and gifts between them, dealt out as one runs.
 * There is always a way through: the course follows one lane itself, never steps more than one to the side, and only into a lane that
 * is clear from the last row on; along that lane stands nothing that cannot be jumped over or slid under. (Nothing here draws.)
 */
export type Lane = -1 | 0 | 1;
export const LANE = 2.1;
/** Jump: how high, how long; with the springs under the shoes */
export const JUMP = { high: 1.45, time: 0.64, highShoes: 2.75, timeShoes: 0.86 };

export type Way = 'low' | 'high' | 'block' | 'ramp' | 'comer' | 'disc' | 'gift';
/** The order of blender/levels/hurdles.py. `half`: along the street; `lo`..`hi`: from which height to which it is in the way; `top`: one can run on it */
export const KINDS: { id: string; way: Way; half: number; lo: number; hi: number; top?: boolean }[] = [
  { id: 'barrier', way: 'low', half: 0.3, lo: 0, hi: 0.8 },
  { id: 'boxes', way: 'low', half: 0.38, lo: 0, hi: 0.75 },
  { id: 'tyres', way: 'low', half: 0.4, lo: 0, hi: 0.8 },
  { id: 'drums', way: 'low', half: 0.36, lo: 0, hi: 0.62 },
  { id: 'scaffold', way: 'high', half: 0.4, lo: 1.2, hi: 2.45 },
  { id: 'washing', way: 'high', half: 0.15, lo: 1.24, hi: 2.45 },
  { id: 'girder', way: 'high', half: 0.38, lo: 1.22, hi: 1.9 },
  { id: 'van', way: 'block', half: 2.2, lo: 0, hi: 1.85, top: true },
  { id: 'saloon', way: 'block', half: 2.1, lo: 0, hi: 1.35, top: true },
  { id: 'long', way: 'block', half: 4.5, lo: 0, hi: 2.1, top: true },
  { id: 'ramp', way: 'ramp', half: 1.7, lo: 0, hi: 2.1, top: true },
  { id: 'comer', way: 'comer', half: 1.6, lo: 0, hi: 1.4 },
  { id: 'disc', way: 'disc', half: 0.25, lo: 0, hi: 0 },
  { id: 'magnet', way: 'gift', half: 0.4, lo: 0, hi: 0 },
  { id: 'shoes', way: 'gift', half: 0.4, lo: 0, hi: 0 },
  { id: 'lid', way: 'gift', half: 0.4, lo: 0, hi: 0 },
  { id: 'star', way: 'gift', half: 0.4, lo: 0, hi: 0 },
];
export const KIND = Object.fromEntries(KINDS.map((k) => [k.id, k]));
export const GIFTS = ['magnet', 'shoes', 'lid', 'star'] as const;
export type Gift = (typeof GIFTS)[number];

export interface Item { kind: string; x: number; lane: Lane; y: number }
/** The comer's own speed; it sets off when one is this far from where one will meet it */
export const COMER = { speed: 7, from: 55 };

const LOW = ['barrier', 'boxes', 'tyres', 'drums'], HIGH = ['scaffold', 'washing', 'girder'];

export class Course {
  /** Where the last row stood */
  x = 0;
  safe: Lane = 0;
  /** The way through, for the test and its runner: at each row the lane, and what to do there */
  readonly way: { x: number; lane: Lane; how: 'low' | 'high' | '' }[] = [];
  private readonly busy = [0, 0, 0];
  private rows = 0;
  private rest = 5;
  private gift = 130;
  private last: Gift = 'star';

  private readonly rnd: () => number;

  constructor(rnd: () => number = Math.random) {
    this.rnd = rnd;
  }

  private pick<T>(l: readonly T[]): T {
    return l[Math.min(l.length - 1, Math.floor(this.rnd() * l.length))]!;
  }

  /** The next row, for one who runs `v` metres a second; `k`: how hard it has become, 0..1 */
  next(v: number, k: number): Item[] {
    const out: Item[] = [], from = this.x, was = this.safe;
    const pause = --this.rest <= 0;
    if (pause) this.rest = 6 + Math.floor(this.rnd() * 4);
    const x = (this.x = from === 0 ? 62 : from + v * (1.6 - 0.62 * k + (pause ? 1.1 : 0)));
    this.rows++;
    // --- the way through
    const free = ([-1, 0, 1] as Lane[]).filter((l) => l === was || (Math.abs(l - was) === 1 && this.busy[l + 1]! <= from + 1));
    const other = free.filter((l) => l !== was);
    if (other.length && this.rnd() < 0.62) this.safe = this.pick(other);
    const lane = this.safe, r = this.rnd();
    const how = this.rows < 3 || pause ? '' : r < 0.26 + 0.12 * k ? 'low' : r < 0.44 + 0.22 * k ? 'high' : '';
    if (how) out.push({ kind: this.pick(how === 'low' ? LOW : HIGH), x, lane, y: 0 });
    this.way.push({ x, lane, how });
    if (this.way.length > 60) this.way.shift();
    // --- beside it
    let shut = 0;
    for (const l of [-1, 0, 1] as Lane[]) {
      if (l === lane || this.busy[l + 1]! > x - 3) continue;
      if (this.rows > 1 && this.rnd() > 0.55 + 0.4 * k) continue;
      const q = this.rnd();
      if (this.rows < 3 || q < 0.3) out.push({ kind: this.pick(this.rnd() < 0.6 ? LOW : HIGH), x, lane: l, y: 0 });
      else if (q < 0.55) out.push({ kind: this.pick(['van', 'saloon']), x: x + 1.5, lane: l, y: 0 });
      else if (q < 0.68 && this.rows > 7) { out.push({ kind: 'comer', x, lane: l, y: 0 }); this.busy[l + 1] = x + 46; continue; }
      else if (shut < 1) {
        shut++;
        // a long one, or a row of them, some with a ramp up to it and discs along the top
        const ramp = this.rnd() < 0.55, n = 1 + Math.floor(this.rnd() * (1.6 + k));
        let e = x - 1;
        if (ramp) { out.push({ kind: 'ramp', x: e + 1.7, lane: l, y: 0 }); e += 3.4; }
        for (let i = 0; i < n; i++) { out.push({ kind: 'long', x: e + 4.5, lane: l, y: 0 }); e += 9.05; }
        if (ramp) for (let d = x + 4.4; d < e - 0.8; d += 1.9) out.push({ kind: 'disc', x: d, lane: l, y: 2.95 });
        this.busy[l + 1] = e;
        continue;
      }
      this.busy[l + 1] = Math.max(this.busy[l + 1]!, x + 4);
    }
    // --- what there is to pick up, along the way through
    const a = from + (from ? v * 0.42 + 2 : 14), jump = v * JUMP.time;
    const b = how === 'low' ? x - jump / 2 - 1 : x - 2.5;
    if (x > this.gift && b - a > 3) {
      this.gift = x + 150 + this.rnd() * 90;
      this.last = this.pick(GIFTS.filter((g) => g !== this.last));
      out.push({ kind: this.last, x: (a + b) / 2, lane, y: 0.95 });
    } else if (this.rnd() < 0.72) for (let d = b; d > a && d > b - 13; d -= 1.9) out.push({ kind: 'disc', x: d, lane, y: 0.85 });
    if (how === 'low' && this.rnd() < 0.8) for (let i = 1; i < 6; i++) out.push({ kind: 'disc', x: x + (i / 6 - 0.5) * jump, lane, y: 0.85 + JUMP.high * 4 * (i / 6) * (1 - i / 6) });
    if (how === 'high' && this.rnd() < 0.7) for (const d of [-1.5, 0, 1.5]) out.push({ kind: 'disc', x: x + d, lane, y: 0.5 });
    return out;
  }
}
