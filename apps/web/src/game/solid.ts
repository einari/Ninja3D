import { Vector3, VertexBuffer, type AbstractMesh } from '@babylonjs/core';

/**
 * What one can stand on and bump into: the triangles of a place, sorted into squares on the ground. (From Core3D's
 * walker, with rays and lists of floors added.) Both sides of a surface count.
 */
export class Solid {
  private readonly cells = new Map<number, Float32Array>();
  /** Ten numbers a triangle: its corners, and how far its normal points up or down (0..1) */
  private static readonly N = 10;
  readonly min = new Vector3(Infinity, Infinity, Infinity);
  readonly max = new Vector3(-Infinity, -Infinity, -Infinity);
  triangles = 0;

  constructor(meshes: AbstractMesh[], private readonly cell = 1.5) {
    const lists = new Map<number, number[]>();
    const v = [new Vector3(), new Vector3(), new Vector3()] as const;
    for (const m of meshes) {
      const pos = m.getVerticesData(VertexBuffer.PositionKind);
      const idx = m.getIndices();
      if (!pos || !idx) continue;
      const w = m.computeWorldMatrix(true);
      for (let t = 0; t < idx.length; t += 3) {
        for (let k = 0; k < 3; k++) {
          const i = idx[t + k]! * 3;
          Vector3.TransformCoordinatesFromFloatsToRef(pos[i]!, pos[i + 1]!, pos[i + 2]!, w, v[k]!);
        }
        const [a, b, c] = v;
        const nx = (b.y - a.y) * (c.z - a.z) - (b.z - a.z) * (c.y - a.y);
        const ny = (b.z - a.z) * (c.x - a.x) - (b.x - a.x) * (c.z - a.z);
        const nz = (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x);
        const l = Math.hypot(nx, ny, nz);
        if (!(l > 1e-7)) continue;
        this.triangles++;
        for (const p of v) {
          this.min.minimizeInPlace(p);
          this.max.maximizeInPlace(p);
        }
        const x1 = Math.floor(Math.max(a.x, b.x, c.x) / cell);
        const z1 = Math.floor(Math.max(a.z, b.z, c.z) / cell);
        for (let x = Math.floor(Math.min(a.x, b.x, c.x) / cell); x <= x1; x++) {
          for (let z = Math.floor(Math.min(a.z, b.z, c.z) / cell); z <= z1; z++) {
            const k = key(x, z);
            let list = lists.get(k);
            if (!list) lists.set(k, (list = []));
            list.push(a.x, a.y, a.z, b.x, b.y, b.z, c.x, c.y, c.z, Math.abs(ny) / l);
          }
        }
      }
    }
    for (const [k, list] of lists) this.cells.set(k, new Float32Array(list));
  }

  /** Every height a surface that can be stood on has over this spot, lowest first */
  floors(x: number, z: number, out: number[] = []): number[] {
    out.length = 0;
    const t = this.cells.get(key(Math.floor(x / this.cell), Math.floor(z / this.cell)));
    if (!t) return out;
    for (let i = 0; i < t.length; i += Solid.N) {
      if (t[i + 9]! < 0.55) continue;
      const y = height(t, i, x, z);
      if (y === y) out.push(y);
    }
    return out.sort((a, b) => a - b);
  }

  /** Height of the highest surface at or below `top` (-Infinity: none) */
  floor(x: number, z: number, top: number): number {
    let best = -Infinity;
    const t = this.cells.get(key(Math.floor(x / this.cell), Math.floor(z / this.cell)));
    if (!t) return best;
    for (let i = 0; i < t.length; i += Solid.N) {
      if (t[i + 9]! < 0.35) continue;
      const y = height(t, i, x, z);
      if (y <= top && y > best) best = y;
    }
    return best;
  }

  /** Lowest surface above `from` (Infinity: open sky) */
  ceiling(x: number, z: number, from: number): number {
    let best = Infinity;
    const t = this.cells.get(key(Math.floor(x / this.cell), Math.floor(z / this.cell)));
    if (!t) return best;
    for (let i = 0; i < t.length; i += Solid.N) {
      const y = height(t, i, x, z);
      if (y > from && y < best) best = y;
    }
    return best;
  }

  /** Push a ball out of whatever it touches, sideways only. Returns how far it was moved. */
  push(p: Vector3, r: number): number {
    const c = this.cell;
    let moved = 0;
    for (let x = Math.floor((p.x - r) / c); x <= Math.floor((p.x + r) / c); x++) {
      for (let z = Math.floor((p.z - r) / c); z <= Math.floor((p.z + r) / c); z++) {
        const t = this.cells.get(key(x, z));
        if (!t) continue;
        for (let i = 0; i < t.length; i += Solid.N) {
          const ay = t[i + 1]!, by = t[i + 4]!, cy = t[i + 7]!;
          if ((ay < p.y - r && by < p.y - r && cy < p.y - r) || (ay > p.y + r && by > p.y + r && cy > p.y + r)) continue;
          const ax = t[i]!, bx = t[i + 3]!, cx = t[i + 6]!;
          if ((ax < p.x - r && bx < p.x - r && cx < p.x - r) || (ax > p.x + r && bx > p.x + r && cx > p.x + r)) continue;
          const az = t[i + 2]!, bz = t[i + 5]!, cz = t[i + 8]!;
          if ((az < p.z - r && bz < p.z - r && cz < p.z - r) || (az > p.z + r && bz > p.z + r && cz > p.z + r)) continue;
          nearest(p, t, i);
          const dx = p.x - hit.x, dz = p.z - hit.z, dy = p.y - hit.y;
          const flat = Math.hypot(dx, dz);
          if (!(flat > 1e-5) || flat * flat + dy * dy >= r * r) continue;
          const want = Math.sqrt(r * r - dy * dy) - flat;
          p.x += (dx / flat) * want;
          p.z += (dz / flat) * want;
          moved += want;
        }
      }
    }
    return moved;
  }

  /** How much of the way from `a` to `b` is free (0..1) */
  ray(a: Vector3, b: Vector3): number {
    const c = this.cell;
    const dx = b.x - a.x, dy = b.y - a.y, dz = b.z - a.z;
    let x = Math.floor(a.x / c), z = Math.floor(a.z / c);
    const x1 = Math.floor(b.x / c), z1 = Math.floor(b.z / c);
    const sx = Math.sign(dx), sz = Math.sign(dz);
    let tx = dx ? ((x + (sx > 0 ? 1 : 0)) * c - a.x) / dx : Infinity;
    let tz = dz ? ((z + (sz > 0 ? 1 : 0)) * c - a.z) / dz : Infinity;
    const ex = dx ? Math.abs(c / dx) : Infinity, ez = dz ? Math.abs(c / dz) : Infinity;
    let best = 1;
    for (let n = 0; n < 400; n++) {
      const t = this.cells.get(key(x, z));
      if (t) {
        for (let i = 0; i < t.length; i += Solid.N) {
          const s = cross(t, i, a, dx, dy, dz);
          if (s < best) best = s;
        }
      }
      if (best < Math.min(tx, tz) || (x === x1 && z === z1)) break;
      if (tx < tz) { x += sx; tx += ex; } else { z += sz; tz += ez; }
      if (Math.min(tx - ex, tz - ez) > 1) break;
    }
    return best;
  }

  /** Nothing solid between the two */
  sees(a: Vector3, b: Vector3): boolean {
    return this.ray(a, b) >= 0.999;
  }
}

function key(x: number, z: number): number {
  return (x + 4096) * 8192 + (z + 4096);
}

/** Height of triangle `i` over (x, z), or NaN */
function height(t: Float32Array, i: number, x: number, z: number): number {
  const ax = t[i]!, az = t[i + 2]!, bx = t[i + 3]!, bz = t[i + 5]!, cx = t[i + 6]!, cz = t[i + 8]!;
  const det = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz);
  if (Math.abs(det) < 1e-9) return NaN;
  const u = ((bz - cz) * (x - cx) + (cx - bx) * (z - cz)) / det;
  const v = ((cz - az) * (x - cx) + (ax - cx) * (z - cz)) / det;
  if (u < -1e-5 || v < -1e-5 || u + v > 1.00001) return NaN;
  return u * t[i + 1]! + v * t[i + 4]! + (1 - u - v) * t[i + 7]!;
}

/** Where the line a + s d goes through triangle `i` (Möller-Trumbore), or Infinity */
function cross(t: Float32Array, i: number, a: Vector3, dx: number, dy: number, dz: number): number {
  const ax = t[i]!, ay = t[i + 1]!, az = t[i + 2]!;
  const e1x = t[i + 3]! - ax, e1y = t[i + 4]! - ay, e1z = t[i + 5]! - az;
  const e2x = t[i + 6]! - ax, e2y = t[i + 7]! - ay, e2z = t[i + 8]! - az;
  const px = dy * e2z - dz * e2y, py = dz * e2x - dx * e2z, pz = dx * e2y - dy * e2x;
  const det = e1x * px + e1y * py + e1z * pz;
  if (Math.abs(det) < 1e-9) return Infinity;
  const qx = a.x - ax, qy = a.y - ay, qz = a.z - az;
  const u = (qx * px + qy * py + qz * pz) / det;
  if (u < 0 || u > 1) return Infinity;
  const rx = qy * e1z - qz * e1y, ry = qz * e1x - qx * e1z, rz = qx * e1y - qy * e1x;
  const v = (dx * rx + dy * ry + dz * rz) / det;
  if (v < 0 || u + v > 1) return Infinity;
  const s = (e2x * rx + e2y * ry + e2z * rz) / det;
  return s > 1e-4 ? s : Infinity;
}

const hit = new Vector3();
const A = new Vector3(), AB = new Vector3(), AC = new Vector3(), Q = new Vector3();

/** Closest point of a triangle to p (Ericson, Real-Time Collision Detection) */
function nearest(p: Vector3, t: Float32Array, i: number): void {
  A.set(t[i]!, t[i + 1]!, t[i + 2]!);
  AB.set(t[i + 3]! - A.x, t[i + 4]! - A.y, t[i + 5]! - A.z);
  AC.set(t[i + 6]! - A.x, t[i + 7]! - A.y, t[i + 8]! - A.z);
  p.subtractToRef(A, Q);
  const at = (v: number, w: number): void => void hit.set(A.x + AB.x * v + AC.x * w, A.y + AB.y * v + AC.y * w, A.z + AB.z * v + AC.z * w);
  const d1 = Vector3.Dot(AB, Q), d2 = Vector3.Dot(AC, Q);
  if (d1 <= 0 && d2 <= 0) return at(0, 0);
  const bb = Vector3.Dot(AB, AB), bc = Vector3.Dot(AB, AC), cc = Vector3.Dot(AC, AC);
  const d3 = d1 - bb, d4 = d2 - bc;
  if (d3 >= 0 && d4 <= d3) return at(1, 0);
  const vc = d1 * d4 - d3 * d2;
  if (vc <= 0 && d1 >= 0 && d3 <= 0) return at(d1 / (d1 - d3), 0);
  const d5 = d1 - bc, d6 = d2 - cc;
  if (d6 >= 0 && d5 <= d6) return at(0, 1);
  const vb = d5 * d2 - d1 * d6;
  if (vb <= 0 && d2 >= 0 && d6 <= 0) return at(0, d2 / (d2 - d6));
  const va = d3 * d6 - d5 * d4;
  if (va <= 0 && d4 - d3 >= 0 && d5 - d6 >= 0) {
    const w = (d4 - d3) / (d4 - d3 + (d5 - d6));
    return at(1 - w, w);
  }
  const k = va + vb + vc;
  if (Math.abs(k) < 1e-12) return at(0, 0);
  return at(vb / k, vc / k);
}

/** A walking body: balls stacked over its feet, pushed out of walls, standing on floors. Shared by the player and the foes. */
export class Body {
  readonly pos = new Vector3();
  readonly vel = new Vector3();
  grounded = false;
  /** How far it dropped or was lifted onto a step in the last move: the eyes follow slower */
  stepped = 0;
  /** Ran into something in the last move */
  blocked = 0;
  gravity = 18;
  /** Floors that are not the place's: whatever loose thing he can stand on, not higher than `top` */
  more?: (x: number, z: number, top: number) => number;
  private readonly ball = new Vector3();

  constructor(readonly solid: Solid, readonly radius = 0.32, readonly tall = 1.75, readonly step = 0.54) {}

  move(dt: number): void {
    const p = this.pos, v = this.vel, r = this.radius;
    this.stepped = 0;
    this.blocked = 0;
    const n = Math.max(1, Math.ceil((Math.hypot(v.x, v.z) * dt) / (r * 0.4)));
    for (let i = 0; i < n; i++) {
      const x0 = p.x, z0 = p.z;
      p.x += (v.x * dt) / n;
      p.z += (v.z * dt) / n;
      for (const h of [this.step + r, (this.step + this.tall) / 2, this.tall - r]) {
        this.ball.set(p.x, p.y + h, p.z);
        this.blocked += this.solid.push(this.ball, r);
        p.x = this.ball.x;
        p.z = this.ball.z;
      }
      if (Math.hypot(p.x - x0, p.z - z0) > r) {
        p.x = x0;
        p.z = z0;
      }
      if (this.grounded) {
        const y = Math.max(this.solid.floor(p.x, p.z, p.y + this.step), this.more?.(p.x, p.z, p.y + 0.16) ?? -Infinity);
        if (y > p.y - this.step) {
          this.stepped += y - p.y;
          p.y = y;
        }
      }
    }
    v.y -= this.gravity * dt;
    const under = Math.max(this.solid.floor(p.x, p.z, p.y + this.step), this.more?.(p.x, p.z, p.y + 0.16) ?? -Infinity);
    if (v.y > 0) {
      const c = this.solid.ceiling(p.x, p.z, p.y + this.tall - 0.3);
      if (p.y + v.y * dt + this.tall > c) v.y = 0;
    }
    p.y += v.y * dt;
    this.grounded = p.y <= under && v.y <= 0;
    if (this.grounded) {
      p.y = under;
      v.y = 0;
    }
  }
}
