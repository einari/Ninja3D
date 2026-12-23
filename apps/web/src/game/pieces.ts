import { Plane, Quaternion, Vector3 } from '@babylonjs/core';
import type { Stage } from '../render/stage.ts';
import { Figure, type Kind } from './figure.ts';
import type { Place } from './place.ts';

interface Part {
  f: Figure;
  t: number;
  live: boolean;
  /** Where the body stood, and the cut: a point on it, its normal towards this part */
  p0: Vector3; q0: Quaternion; cut: Vector3; n: Vector3;
  /** What it turns about, how far it has gone, how fast it goes and turns */
  c: Vector3; d: Vector3; v: Vector3; axis: Vector3; turn: number; spin: number;
  /** Tips over about its feet instead of flying */
  topple: boolean;
  ground: number;
}

/**
 * Bodies cut in two, as the ninja does it in the demo: two copies of the figure in the pose it had, each showing only its
 * side of the cut, red inside. The copies are made when the place is loaded, and used again.
 */
export class Pieces {
  private readonly parts = new Map<string, Part[]>();

  constructor(readonly stage: Stage) {}

  prepare(kind: Kind, sets = 2): void {
    if (this.parts.has(kind.id)) return;
    this.parts.set(kind.id, Array.from({ length: sets * 2 }, (_, i) => {
      const f = new Figure(kind, `${kind.id}:part${i}`);
      f.slice(new Plane(0, 1, 0, -1000));
      this.stage.castShadows(f.meshes);
      this.stage.ink?.add(f.meshes);
      f.show(false);
      const z = (): Vector3 => new Vector3();
      return { f, t: 0, live: false, p0: z(), q0: new Quaternion(), cut: z(), n: z(), c: z(), d: z(), v: z(), axis: z(), turn: 0, spin: 0, topple: false, ground: 0 };
    }));
  }

  /** Put every copy in front of the eyes once, so that the graphics card has seen it before the first cut */
  warm(at: Vector3, on: boolean): void {
    for (const l of this.parts.values()) for (const p of l) if (!p.live) { p.f.place(at, 0, 0.01); p.f.show(on); }
  }

  /** Cut the body of `from` through `point` along a plane of normal `n` (up, more or less); `push`: which way the blow goes */
  cut(from: Figure, point: Vector3, n: Vector3, push: Vector3, place: Place): boolean {
    const l = this.parts.get(from.kind.id);
    if (!l) return false;
    const upright = Math.abs(n.y) < 0.5;
    for (const side of [1, -1]) {
      const p = l.shift()!;
      l.push(p);
      p.f.copyPose(from);
      p.f.show(true);
      p.live = true;
      p.t = 0;
      p.turn = 0;
      p.p0.copyFrom(from.position);
      p.q0.copyFrom(from.root.rotationQuaternion!);
      p.cut.copyFrom(point);
      p.n.copyFrom(n).scaleInPlace(side);
      p.d.setAll(0);
      p.topple = side < 0 || upright;
      p.ground = place.solid.floor(from.position.x, from.position.z, from.position.y + 0.6);
      if (!(p.ground > from.position.y - 6)) p.ground = from.position.y;
      if (p.topple) {
        p.c.copyFrom(from.position);
        const way = upright ? new Vector3(p.n.x, 0, p.n.z).normalize() : push.scale(0.7).add(new Vector3(-n.x, 0, -n.z)).normalize();
        p.axis = Vector3.Cross(Vector3.UpReadOnly, way).normalize();
        p.spin = 0;
        p.v.setAll(0);
      } else {
        p.c.copyFrom(point).addInPlace(n.scale(0.18 * from.height));
        // (it slides down the slope of the cut first, then falls)
        const slope = new Vector3(n.x, 0, n.z);
        p.v.copyFrom(push).scaleInPlace(1.1).addInPlace(slope.scale(2.6));
        p.v.y = 1.0;
        const roll = Vector3.Cross(Vector3.UpReadOnly, p.v);
        p.axis = roll.lengthSquared() > 0.01 ? roll.normalize() : new Vector3(1, 0, 0);
        p.spin = 2.4 + Math.random() * 1.8;
      }
      this.set(p);
    }
    return true;
  }

  private set(p: Part): void {
    const q = Quaternion.RotationAxis(p.axis, p.turn);
    const off = p.p0.subtract(p.c);
    off.rotateByQuaternionToRef(q, off);
    const at = p.c.add(p.d).addInPlace(off);
    p.f.root.position.copyFrom(at);
    p.f.root.rotationQuaternion!.copyFrom(q.multiply(p.q0));
    const n = new Vector3(), c = p.cut.subtract(p.c);
    p.n.rotateByQuaternionToRef(q, n);
    c.rotateByQuaternionToRef(q, c);
    c.addInPlace(p.c).addInPlace(p.d);
    p.f.slice(new Plane(-n.x, -n.y, -n.z, Vector3.Dot(n, c)));
  }

  update(dt: number, fall: (at: Vector3, big: boolean) => void): void {
    for (const l of this.parts.values()) {
      for (const p of l) {
        if (!p.live) continue;
        p.t += dt;
        if (p.t > 9) {
          p.d.y -= dt * 0.35;
          if (p.t > 12) { p.live = false; p.f.show(false); continue; }
        } else if (p.t < 0.16) {
          // for a moment only the red line
          p.d.addInPlace(p.n.scale(dt * 0.12));
        } else if (p.topple) {
          if (p.turn < 1.5) {
            p.spin += dt * (1.2 + 9 * Math.sin(Math.max(0.12, p.turn)));
            p.turn = Math.min(1.5, p.turn + p.spin * dt);
            if (p.turn >= 1.5) fall(p.c.add(new Vector3(p.axis.z, 0, -p.axis.x).scale(-0.8)), true);
          }
        } else {
          const low = p.c.y + p.d.y - p.ground;
          if (low > 0.24 || p.v.y > 0) {
            p.v.y -= 12 * dt;
            p.d.addInPlace(p.v.scale(dt));
            p.turn += p.spin * dt;
          } else if (p.spin) {
            if (p.v.y < -2) { p.v.set(p.v.x * 0.4, -p.v.y * 0.22, p.v.z * 0.4); p.spin *= 0.45; fall(p.c.add(p.d), false); } else p.spin = 0;
          }
        }
        this.set(p);
      }
    }
  }

  clear(): void {
    for (const l of this.parts.values()) for (const p of l) { p.live = false; p.f.show(false); }
  }
}
