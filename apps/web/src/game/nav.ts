import { Vector3 } from '@babylonjs/core';
import type { Solid } from './solid.ts';

/**
 * Where people can walk: the place in squares of half a metre, each with up to a few floors one over the other. A flow
 * runs out from the player over it a few times a second; whoever hunts him follows it downhill, round corners, up stairs
 * and down from walls. The squares are looked at as they are needed, and remembered.
 */
export class Nav {
  static readonly SIZE = 0.5;
  static readonly LAYERS = 4;
  readonly w: number;
  readonly d: number;
  readonly x0: number;
  readonly z0: number;
  /** Heights of the floors, LAYERS to a square; NaN: none. Not looked at yet: `seen` 0 */
  readonly y: Float32Array;
  private readonly seen: Uint8Array;
  private readonly dist: Float32Array;
  private readonly stamp: Uint32Array;
  /** Squares with something beside them: from these the way to the next one is looked at too, or it led through the walls of houses */
  private readonly tight: Uint8Array;
  private readonly known: Uint32Array;
  private readonly shut: Uint32Array;
  private readonly from = new Vector3();
  private readonly to = new Vector3();
  private readonly to2 = new Vector3();
  private readonly a = new Vector3();
  private readonly b = new Vector3();
  private round = 0;
  private readonly queue: Int32Array;
  private readonly tmp: number[] = [];
  private readonly ball = new Vector3();

  constructor(readonly solid: Solid) {
    const s = Nav.SIZE;
    this.x0 = Math.floor(solid.min.x / s) * s;
    this.z0 = Math.floor(solid.min.z / s) * s;
    this.w = Math.min(600, Math.ceil((solid.max.x - this.x0) / s) + 1);
    this.d = Math.min(600, Math.ceil((solid.max.z - this.z0) / s) + 1);
    const n = this.w * this.d;
    this.y = new Float32Array(n * Nav.LAYERS).fill(NaN);
    this.seen = new Uint8Array(n);
    this.dist = new Float32Array(n * Nav.LAYERS);
    this.stamp = new Uint32Array(n * Nav.LAYERS);
    this.queue = new Int32Array(n * Nav.LAYERS);
    this.tight = new Uint8Array(n * Nav.LAYERS);
    this.known = new Uint32Array(n * Nav.LAYERS);
    this.shut = new Uint32Array(n * Nav.LAYERS);
  }

  private look(c: number): void {
    this.seen[c] = 1;
    const x = this.x0 + ((c % this.w) + 0.5) * Nav.SIZE;
    const z = this.z0 + (Math.floor(c / this.w) + 0.5) * Nav.SIZE;
    const f = this.solid.floors(x, z, this.tmp);
    let k = 0;
    for (let i = 0; i < f.length && k < Nav.LAYERS; i++) {
      const y = f[i]!;
      if (i + 1 < f.length && f[i + 1]! - y < 0.5) continue;          // (the topmost of what lies on each other)
      if (this.solid.ceiling(x, z, y + 0.3) - y < 1.7) continue;
      this.ball.set(x, y + 0.85, z);
      if (this.solid.push(this.ball, 0.28) > 0.2) continue;
      this.ball.set(x, y + 1.4, z);
      if (this.solid.push(this.ball, 0.28) > 0.2) continue;
      this.ball.set(x, y + 0.9, z);
      if (this.solid.push(this.ball, 0.75) > 0) this.tight[c * Nav.LAYERS + k] = 1;
      this.y[c * Nav.LAYERS + k++] = y;
    }
  }

  /** Whether nothing stands between two neighbours: `n`, and `q` in direction `i`, layer `k` */
  private open(n: number, q: number, i: number, k: number): boolean {
    if (!this.tight[n] && !this.tight[q]) return true;
    const bit = 1 << (i * 4 + k);
    if (!(this.known[n]! & bit)) {
      this.known[n] = this.known[n]! | bit;
      if (!this.wide(this.at(n, this.a), this.at(q, this.b))) this.shut[n] = this.shut[n]! | bit;
    }
    return !(this.shut[n]! & bit);
  }

  /** Whether a man can go straight from one point on the ground to another: as wide as he is, so that a lamp post is in the way too */
  private wide(p: Vector3, q: Vector3): boolean {
    const l = Math.hypot(q.x - p.x, q.z - p.z) || 1, sx = (-(q.z - p.z) / l) * 0.34, sz = ((q.x - p.x) / l) * 0.34;
    const ex = sz * 0.36, ez = -sx * 0.36;       // a little past both ends: a rail exactly on one of them is in the way too
    for (const h of [0.62, 1.2]) {              // (low rails and high beams)
      for (const side of [0, 1, -1]) {
        this.from.set(p.x + sx * side - ex, p.y + h, p.z + sz * side - ez);
        this.to2.set(q.x + sx * side + ex, q.y + h, q.z + sz * side + ez);
        if (!this.solid.sees(this.from, this.to2)) return false;
      }
    }
    return true;
  }

  /** Square and floor nearest to a point, or -1 */
  node(p: Vector3, reach = 1.2): number {
    const cx = Math.floor((p.x - this.x0) / Nav.SIZE), cz = Math.floor((p.z - this.z0) / Nav.SIZE);
    let best = -1, near = Infinity;
    for (let dz = -1; dz <= 1; dz++) {
      for (let dx = -1; dx <= 1; dx++) {
        const x = cx + dx, z = cz + dz;
        if (x < 0 || z < 0 || x >= this.w || z >= this.d) continue;
        const c = z * this.w + x;
        if (!this.seen[c]) this.look(c);
        for (let k = 0; k < Nav.LAYERS; k++) {
          const y = this.y[c * Nav.LAYERS + k]!;
          if (!(Math.abs(y - p.y) < reach)) continue;
          const e = Math.abs(y - p.y) + 0.6 * Math.hypot(dx, dz);
          if (e < near) { near = e; best = c * Nav.LAYERS + k; }
        }
      }
    }
    return best;
  }

  at(n: number, out = new Vector3()): Vector3 {
    const c = Math.floor(n / Nav.LAYERS);
    return out.set(this.x0 + ((c % this.w) + 0.5) * Nav.SIZE, this.y[n]!, this.z0 + (Math.floor(c / this.w) + 0.5) * Nav.SIZE);
  }

  /** Let the flow run out from `p`, `far` metres of walking. `all`: every square that can be reached (for the map, and to test a level) */
  flood(p: Vector3, far = 45): number {
    const start = this.node(p, 3);
    if (start < 0) return 0;
    this.round++;
    const L = Nav.LAYERS;
    let head = 0, tail = 0;
    this.queue[tail++] = start;
    this.dist[start] = 0;
    this.stamp[start] = this.round;
    while (head < tail) {
      const n = this.queue[head++]!;
      const d = this.dist[n]!;
      if (d > far) continue;
      const c = Math.floor(n / L), y = this.y[n]!;
      const cx = c % this.w, cz = Math.floor(c / this.w);
      for (let i = 0; i < 8; i++) {
        const x = cx + DX[i]!, z = cz + DZ[i]!;
        if (x < 0 || z < 0 || x >= this.w || z >= this.d) continue;
        const m = z * this.w + x;
        if (!this.seen[m]) this.look(m);
        for (let k = 0; k < L; k++) {
          const q = m * L + k, yq = this.y[q]!;
          // (from q one walks to n: a step up of half a metre at most, a jump down of two and a half)
          if (!(y - yq < 0.52 && yq - y < 2.6)) continue;
          if (this.stamp[q] === this.round || !this.open(n, q, i, k)) continue;
          this.stamp[q] = this.round;
          this.dist[q] = d + (i < 4 ? 1 : 1.414) * Nav.SIZE;
          if (tail < this.queue.length) this.queue[tail++] = q;
        }
      }
    }
    return tail;
  }

  /** Metres of walking from here to where the flow started; Infinity: no way */
  far(p: Vector3): number {
    const n = this.node(p);
    return n >= 0 && this.stamp[n] === this.round ? this.dist[n]! : Infinity;
  }

  /** The way to go from here (a unit vector on the ground), or null: no way known */
  way(p: Vector3, out: Vector3): Vector3 | null {
    const n = this.node(p);
    if (n < 0 || this.stamp[n] !== this.round) return null;
    const L = Nav.LAYERS;
    let cur = n;
    // (three squares ahead, so that the walk is not a staircase of eight directions)
    for (let s = 0; s < 4; s++) {
      const c = Math.floor(cur / L), y = this.y[cur]!, cx = c % this.w, cz = Math.floor(c / this.w);
      let best = this.dist[cur]!, to = -1;
      for (let i = 0; i < 8; i++) {
        const x = cx + DX[i]!, z = cz + DZ[i]!;
        if (x < 0 || z < 0 || x >= this.w || z >= this.d) continue;
        for (let k = 0; k < L; k++) {
          const q = (z * this.w + x) * L + k;
          if (this.stamp[q] !== this.round || !(this.y[q]! - y < 0.52 && y - this.y[q]! < 2.6) || !this.open(cur, q, i, k)) continue;
          if (this.dist[q]! < best) { best = this.dist[q]!; to = q; }
        }
      }
      if (to < 0) break;
      // (but not across the corner of a drop, off a plank)
      if (s) {
        this.at(to, this.to);
        let ground = this.wide(p, this.to);
        for (const t of [0.33, 0.66]) {
          const y = p.y + (this.to.y - p.y) * t;
          if (Math.abs(this.solid.floor(p.x + (this.to.x - p.x) * t, p.z + (this.to.z - p.z) * t, y + 0.6) - y) > 0.7) ground = false;
        }
        if (!ground) break;
      }
      else if ((this.tight[n] || this.tight[to]) && !this.wide(p, this.at(to, this.to))) {
        // something is in the way from just here: along the line between the two squares, which is free
        this.at(n, out);
        const lx = this.to.x - out.x, lz = this.to.z - out.z, l2 = lx * lx + lz * lz, l1 = Math.sqrt(l2);
        const t = Math.min(1, Math.max(0, ((p.x - out.x) * lx + (p.z - out.z) * lz) / l2) + 0.15 / l1);
        out.set(out.x + lx * t - p.x, 0, out.z + lz * t - p.z);
        return out.normalize();
      }
      cur = to;
    }
    if (cur === n) return null;
    this.at(cur, out).subtractInPlace(p);
    out.y = 0;
    const l = out.length();
    return l > 0.01 ? out.scaleInPlace(1 / l) : null;
  }

  reached(n: number): boolean {
    return this.stamp[n] === this.round;
  }
}

const DX = [1, -1, 0, 0, 1, 1, -1, -1];
const DZ = [0, 0, 1, -1, 1, -1, 1, -1];
