import {
  Color3,
  Constants,
  Matrix,
  Mesh,
  Quaternion,
  StandardMaterial,
  TransformNode,
  Vector3,
  VertexData,
  type AbstractMesh,
} from '@babylonjs/core';
import { turnOf } from './moves.ts';
import type { Stage } from '../render/stage.ts';
import { Figure, type Kind } from './figure.ts';
import { isMonkey, MATES } from './team.ts';
import { Aura } from './aura.ts';

type V3 = [number, number, number];
/**
 * Where the two hands are, seen from his eyes: metres to the right, up and ahead. The right hand holds the sword: where
 * its fist is, which way the blade points, which way its edge looks. The left: the hand, which way its fingers point,
 * which way its palm looks.
 */
export interface Hold { r: V3; blade: V3; edge: V3; l: V3; fingers: V3; palm: V3;
  /** How far the trunk is turned, radians to the left; left out: it goes with the right hand */
  turn?: number;
  /** The left hand made a fist: 0..1 */
  curl?: number;
}


interface Limb {
  clav: TransformNode; up: TransformNode; fore: TransformNode; hand: TransformNode;
  /** Joints and turns in the pose the clip gives at this moment, in the figure's own space */
  pu: Vector3; pf: Vector3; ph: Vector3;
  qc: Quaternion; qu: Quaternion; qf: Quaternion; qh: Quaternion;
}

/** What he carries: half its size, over his head or before his chest; where it was picked up, and how far it has come from there */
export interface Load {
  half: Vector3;
  high: boolean;
  from: Vector3;
  k: number;
  /** Drawn back or pushed out: metres ahead, up */
  out: number;
  up: number;
}

const v = (a: V3): Vector3 => new Vector3(a[0], a[1], a[2]);

/** The turn that brings the pair of directions (a, b) onto (c, d) */
function align(a: Vector3, b: Vector3, c: Vector3, d: Vector3): Quaternion {
  const basis = (f: Vector3, u: Vector3): Matrix => {
    const z = f.normalizeToNew();
    let x = Vector3.Cross(u, z);
    if (x.lengthSquared() < 1e-6) x = Vector3.Cross(Math.abs(z.y) < 0.9 ? Vector3.Up() : Vector3.Right(), z);
    x.normalize();
    const y = Vector3.Cross(z, x);
    return Matrix.FromValues(x.x, x.y, x.z, 0, y.x, y.y, y.z, 0, z.x, z.y, z.z, 0, 0, 0, 0, 1);
  };
  return Quaternion.FromRotationMatrix(basis(a, b).transpose().multiply(basis(c, d)));
}

/**
 * The player's whole figure, seen from behind. Clips move all of him; while he strikes, wards off or draws back, his hands go
 * where a `Hold` puts them (the elbows found from that) and his trunk turns with the blow.
 */
export class Hero {
  readonly figure: Figure;
  readonly root: TransformNode;
  private readonly right: Limb;
  private readonly left: Limb;
  /** Joints from the root out, in the order they have to be worked out */
  private readonly chain: TransformNode[];
  private readonly trunk: TransformNode[];
  private readonly head?: TransformNode;
  // how blade and hands lie in the wrists: fist round the grip, blade, edge, fingers, palm, in each hand's own space
  private readonly fist: Vector3;
  private readonly bladeRest: Vector3;
  private readonly edgeRest: Vector3;
  private readonly fingerRest: Vector3;
  private readonly palmRest: Vector3;
  readonly reach: number;
  private readonly eye: number;
  readonly blades: AbstractMesh[];
  /** Sigurd's */
  private readonly mug: AbstractMesh[];
  /** Che's flies and smell */
  private readonly aura?: Aura;
  private readonly trail: Mesh;
  private readonly trailData: { base: Vector3; tip: Vector3; age: number }[] = [];
  trailColor = new Color3(0.75, 0.88, 1);
  /** The sword is swung now: it leaves a trail */
  swinging = false;
  /** How far the hands follow the hold (0: the clip has them) */
  private k = 0;
  private readonly curls: { n: TransformNode; fist: Quaternion; open: Quaternion; left: boolean }[] = [];
  /** How far the hands follow what he carries, and where they last held it: wrists and turns, in the figure's own space */
  private kl = 0;
  private readonly grasp = { r: new Vector3(), l: new Vector3(), qr: new Quaternion(), ql: new Quaternion(), high: false, bow: 0 };
  private readonly fingerRestR: Vector3;
  private readonly palmRestR: Vector3;
  private readonly long: number;
  private readonly palm: number;
  /** The shoulders over the hips are wider, the arms longer than the ninja's: holds are made for him */
  private readonly wide: number;
  private readonly size: number;
  private flinch = 0;
  private flinchSide = 1;

  constructor(readonly stage: Stage, kind: Kind, clip: string) {
    const f = (this.figure = new Figure(kind, 'hero'));
    this.root = f.root;
    f.armed(true);
    f.play(clip, { blend: 0 });
    f.update(0);
    stage.scene.animate();
    f.settle();
    const limb = (s: string): Limb => {
      const [clav, up, fore, hand] = [`clavicle${s}`, `upperarm${s}`, `forearm${s}`, `hand${s}`].map((n) => f.bone(n)!) as [TransformNode, TransformNode, TransformNode, TransformNode];
      return { clav, up, fore, hand, pu: new Vector3(), pf: new Vector3(), ph: new Vector3(), qc: new Quaternion(), qu: new Quaternion(), qf: new Quaternion(), qh: new Quaternion() };
    };
    this.right = limb('.R');
    this.left = limb('.L');
    this.trunk = ['spine', 'chest'].map((n) => f.bone(n)).filter((n): n is TransformNode => !!n);
    this.head = f.bone('neck') ?? f.bone('head');
    const chain = new Set<TransformNode>();
    const add = (n: TransformNode): void => { if (n !== this.root && n.parent) add(n.parent as TransformNode); chain.add(n); };
    for (const n of [...this.trunk, ...(this.head ? [this.head] : []), this.right.hand, this.left.hand]) add(n);
    this.chain = [...chain];
    // (the fist round the grip, mirrored, is the fist of the other hand)
    // (open: as the hands were made)
    const made = (name: string): Quaternion => kind.container.transformNodes.find((t) => t.name === name)?.rotationQuaternion?.clone() ?? Quaternion.Identity();
    for (const f1 of ['index', 'middle', 'ring', 'pinky']) for (const i of [1, 2, 3]) {
      const a = f.bone(`${f1}${i}.R`), n = f.bone(`${f1}${i}.L`), q = a?.rotationQuaternion;
      if (!a || !n || !q) continue;
      this.curls.push({ n, fist: new Quaternion(q.x, -q.y, -q.z, q.w), open: made(`${f1}${i}.L`), left: true });
      this.curls.push({ n: a, fist: q.clone(), open: made(`${f1}${i}.R`), left: false });
    }
    this.read();
    this.eye = (this.right.pu.y + this.left.pu.y) / 2 + 0.24;
    this.long = Vector3.Distance(this.left.pu, this.left.pf) + Vector3.Distance(this.left.pf, this.left.ph);
    this.palm = Vector3.Distance(this.left.ph, f.bone('middle1.L')!.absolutePosition);
    // (the monkeys are built smaller than the ninja: his arms are 0.56 m long)
    this.size = kind.id === 'mutant' ? 1.25 : isMonkey(kind.id) ? this.long / 0.56 : 1;
    this.wide = kind.id === 'mutant' ? 1.9 : isMonkey(kind.id) ? this.size : 1;
    if (isMonkey(kind.id) && MATES[kind.id].stinks) this.aura = new Aura(stage.scene, this.root, 1.7);
    this.mug = f.meshes.filter((m) => /_(mug|cucumber)\b/i.test(`${m.name} ${m.parent?.name}`));

    // the blade, as it lies in the fist: its far end, its flat
    this.blades = f.meshes.filter((m) => m.isEnabled(true) && /_blade\b|Sean_Blade/i.test(`${m.name} ${m.parent?.name}`));
    const pts: Vector3[] = [];
    for (const m of this.blades) {
      m.skeleton?.prepare(true);
      const p = m.getPositionData(true, true)!;
      const w = m.computeWorldMatrix(true);
      for (let i = 0; i < p.length; i += 3) pts.push(Vector3.TransformCoordinates(new Vector3(p[i]!, p[i + 1]!, p[i + 2]!), w));
    }
    const wrist = this.right.ph;
    const knuckle = f.bone('middle1.R')!.absolutePosition;
    const grip = Vector3.Lerp(wrist, knuckle, 0.75);
    // (no sword: the thumb's side of the fist is the blade, the knuckles its edge)
    const thumb = f.bone('index1.R')!.absolutePosition.subtract(f.bone('pinky1.R')!.absolutePosition).normalize();
    let tip = pts[0] ?? grip.add(thumb.scale(0.1));
    for (const p of pts) if (Vector3.DistanceSquared(p, grip) > Vector3.DistanceSquared(tip, grip)) tip = p;
    // (the fist's middle lies on the line of the grip: the points of the sword nearest to the hand)
    const near = pts.filter((p) => Vector3.Distance(p, grip) < 0.12);
    const c = near.reduce((s, p) => s.addInPlace(p), new Vector3()).scaleInPlace(1 / Math.max(1, near.length));
    if (!near.length) c.copyFrom(grip);
    const line = tip.subtract(c);
    this.reach = line.length();
    const dir = line.normalizeToNew();
    const edge = pts.length ? new Vector3(0, 0, 1) : knuckle.subtract(wrist).normalize();
    let wide = 0;
    for (const p of pts) {
      const q = p.subtract(c);
      const t = Vector3.Dot(q, dir);
      if (t < this.reach * 0.35 || t > this.reach * 0.7) continue;
      const o = q.subtract(dir.scale(t));
      if (o.length() > wide) { wide = o.length(); edge.copyFrom(o).normalize(); }
    }
    const inHand = (l: Limb, d: Vector3): Vector3 => d.rotateByQuaternionToRef(Quaternion.Inverse(l.qh), new Vector3());
    this.fist = inHand(this.right, c.subtract(wrist));
    this.bladeRest = inHand(this.right, dir);
    this.edgeRest = inHand(this.right, edge);
    const fingers = f.bone('middle1.L')!.absolutePosition.subtract(this.left.ph).normalize();
    const across = f.bone('index1.L')!.absolutePosition.subtract(f.bone('pinky1.L')!.absolutePosition);
    this.fingerRest = inHand(this.left, fingers);
    this.palmRest = inHand(this.left, Vector3.Cross(fingers, across).normalize());
    const fr = knuckle.subtract(wrist).normalize();
    this.fingerRestR = inHand(this.right, fr);
    this.palmRestR = inHand(this.right, Vector3.Cross(thumb, fr).normalize());

    for (const m of f.meshes) m.alwaysSelectAsActiveMesh = true;
    this.trail = new Mesh('swordTrail', stage.scene);
    const tm = new StandardMaterial('swordTrail', stage.scene);
    tm.disableLighting = true;
    tm.emissiveColor = Color3.White();
    tm.backFaceCulling = false;
    tm.alphaMode = Constants.ALPHA_ADD;
    tm.alpha = 0.999;
    tm.fogEnabled = false;
    tm.metadata = { noGlow: true };
    this.trail.material = tm;
    this.trail.hasVertexAlpha = true;
    this.trail.useVertexColors = true;
    this.trail.isPickable = false;
    this.trail.alwaysSelectAsActiveMesh = true;
    this.trail.setEnabled(false);
  }

  /** Where the arms are now, in the figure's own space */
  private read(): void {
    this.root.computeWorldMatrix(true);
    for (const n of this.chain) n.computeWorldMatrix(true);
    const back = Matrix.Invert(this.root.getWorldMatrix()), m = new Matrix();
    const at = (n: TransformNode, q: Quaternion, p?: Vector3): void => { n.getWorldMatrix().multiplyToRef(back, m); m.decompose(undefined, q, p); };
    for (const l of [this.right, this.left]) {
      at(l.clav, l.qc);
      at(l.up, l.qu, l.pu);
      at(l.fore, l.qf, l.pf);
      at(l.hand, l.qh, l.ph);
    }
  }

  /** Turn a joint, whatever hangs on it with it, by `q` in the figure's own space */
  private twist(n: TransformNode, q: Quaternion): void {
    const back = Matrix.Invert(this.root.getWorldMatrix());
    const own = new Quaternion(), up = new Quaternion();
    n.getWorldMatrix().multiply(back).decompose(undefined, own);
    (n.parent as TransformNode).getWorldMatrix().multiply(back).decompose(undefined, up);
    n.rotationQuaternion = Quaternion.Inverse(up).multiply(q.multiply(own));
    for (const c of this.chain) c.computeWorldMatrix(true);
  }

  private bend(l: Limb, hand: Vector3, qh: Quaternion, pole: Vector3, k: number): void {
    const a = Vector3.Distance(l.pu, l.pf), b = Vector3.Distance(l.pf, l.ph);
    const d = hand.subtract(l.pu);
    const far = Math.min(d.length(), (a + b) * 0.999);
    d.normalize();
    const x = (a * a - b * b + far * far) / (2 * far);
    const y = Math.sqrt(Math.max(0, a * a - x * x));
    const side = pole.subtract(d.scale(Vector3.Dot(pole, d))).normalize();
    const elbow = l.pu.add(d.scale(x)).add(side.scale(y));
    const wrist = l.pu.add(d.scale(far));
    const u0 = l.pf.subtract(l.pu), f0 = l.ph.subtract(l.pf);
    const u1 = elbow.subtract(l.pu), f1 = wrist.subtract(elbow);
    const n0 = Vector3.Cross(u0, f0), n1 = Vector3.Cross(u1, f1);
    const qu = align(u0, n0, u1, n1).multiply(l.qu);
    const qf = align(f0, n0, f1, n1).multiply(l.qf);
    const set = (n: TransformNode, q: Quaternion): void => { n.rotationQuaternion = Quaternion.Slerp(n.rotationQuaternion!, q, k); };
    set(l.up, Quaternion.Inverse(l.qc).multiply(qu));
    set(l.fore, Quaternion.Inverse(qu).multiply(qf));
    set(l.hand, Quaternion.Inverse(qf).multiply(qh));
  }

  /** From the eyes' space (right, up, ahead) to the figure's own, who looks along +z with his right at -x */
  private own(p: Vector3): Vector3 {
    return new Vector3(-p.x * this.wide, p.y * this.size + this.eye, p.z * this.size);
  }
  private dir(p: Vector3): Vector3 {
    return new Vector3(-p.x, p.y, p.z);
  }

  /** He was hit from his right (1) or left (-1) */
  hit(side: number): void {
    this.flinch = 1;
    this.flinchSide = side;
  }

  /**
   * Where a thing is that he has in his arms, in his own space: over his head on straight arms, or before his chest. It goes with his
   * shoulders, so it rides up and down as he runs.
   */
  private bear(o: Load): Vector3 {
    const s = this.right.pu.add(this.left.pu).scaleInPlace(0.5), t = 0.045 * this.size;
    if (o.high) {
      const dx = this.spread(o) - Math.abs(this.left.pu.x - this.right.pu.x) / 2, l = this.long * 0.93;
      return new Vector3(0, s.y + Math.sqrt(l * l - Math.min(dx * dx, l * l * 0.5)) + t + o.half.y + o.up, s.z * 0.5 + 0.07 + o.out);
    }
    return new Vector3(0, s.y - 0.52 * this.long + o.up, s.z + 0.21 * this.size + o.half.z + o.out);
  }

  /** How far from the middle the hands are under it */
  private spread(o: Load): number {
    return Math.min(o.half.x * 0.72, 0.34 * this.size);
  }

  /** Hands to where it is now: under it, or at both its sides */
  private seize(o: Load, c: Vector3): void {
    const g = this.grasp, t = 0.04 * this.size;
    for (const [w, q, s, fr, pr] of [[g.l, g.ql, 1, this.fingerRest, this.palmRest], [g.r, g.qr, -1, this.fingerRestR, this.palmRestR]] as const) {
      const fingers = o.high ? new Vector3(0.45 * s, 0.05, -0.88) : new Vector3(-0.22 * s, 0.1, 0.96);
      const palm = o.high ? new Vector3(0, 1, 0) : new Vector3(-0.97 * s, 0.22, 0);
      fingers.normalize();
      const at = o.high ? new Vector3(c.x + s * this.spread(o), c.y - o.half.y - t, c.z) : new Vector3(c.x + s * (o.half.x + t), c.y - o.half.y * 0.3, c.z + 0.02);
      w.copyFrom(at).subtractInPlace(fingers.scale(this.palm * 0.75));
      q.copyFrom(align(fr, pr, fingers, palm));
    }
    g.high = o.high;
  }

  /**
   * Stand at `at` facing `yaw`, `lean` radians forward, the clip `dt` further. `hold`: the hands go there; null: the clip has them.
   * `load`: what he carries; his hands go to it, and `thing` is put where they have it.
   */
  pose(at: Vector3, yaw: number, lean: number, hold: Hold | null, dt: number, load?: Load, thing?: TransformNode): void {
    const f = this.figure;
    f.position.copyFrom(at);
    f.yaw = yaw;
    Quaternion.RotationYawPitchRollToRef(yaw, lean, 0, this.root.rotationQuaternion!);
    f.update(dt);
    this.aura?.update(dt);
    this.stage.scene.animate();                 // (the clips' mixture reaches the joints only here)
    this.k += ((hold ? 1 : 0) - this.k) * Math.min(1, dt * (hold ? 30 : 11));
    if (hold) this.last = hold;
    this.flinch *= Math.exp(-dt * 7);
    this.read();
    const h = this.last;
    if (h && this.k > 0.01) {
      // the trunk goes with the sword arm, and forward with a blow downwards
      const turn = turnOf(h) * this.k, bow = Math.max(-0.12, Math.min(0.3, (-0.22 - h.r[1]) * 0.9)) * this.k;
      for (const n of this.trunk) this.twist(n, Quaternion.RotationYawPitchRoll(turn / this.trunk.length, bow / this.trunk.length, 0));
      if (this.head) this.twist(this.head, Quaternion.RotationYawPitchRoll(-turn * 0.8, 0, 0));
      this.read();
    }
    if (this.flinch > 0.02) {
      for (const n of this.trunk) this.twist(n, Quaternion.RotationYawPitchRoll(this.flinchSide * this.flinch * 0.35, -this.flinch * 0.22, 0));
      this.read();
    }
    this.kl += ((load ? 1 : 0) - this.kl) * Math.min(1, dt * (load ? 20 : 10));
    if (this.kl < 0.01 && !load) this.kl = 0;
    if (load || this.kl > 0) this.carryPose(load, thing);
    if (h && this.k > 0.01 && this.kl < 0.99) {
      const blade = this.dir(v(h.blade)).normalize(), edge = this.dir(v(h.edge));
      const qr = align(this.bladeRest, this.edgeRest, blade, edge);
      const fist = this.fist.rotateByQuaternionToRef(qr, new Vector3());
      const k = this.k * (1 - this.kl);
      this.bend(this.right, this.own(v(h.r)).subtract(fist), qr, new Vector3(-0.8, -1, -0.3), k);
      const ql = align(this.fingerRest, this.palmRest, this.dir(v(h.fingers)), this.dir(v(h.palm)));
      this.bend(this.left, this.own(v(h.l)), ql, new Vector3(0.8, -1, -0.3), k);
      const c = (h.curl ?? 0) * k;
      if (c > 0.02) for (const { n, fist, left } of this.curls) if (left) n.rotationQuaternion = Quaternion.Slerp(n.rotationQuaternion!, fist, c);
    }

    // the trail, in the world: wherever the blade really went
    for (const s of this.trailData) s.age += dt;
    while (this.trailData.length && this.trailData[0]!.age > 0.15) this.trailData.shift();
    if (this.swinging) {
      for (const n of this.chain) n.computeWorldMatrix(true);
      const m = this.right.hand.getWorldMatrix(), q = new Quaternion(), p = new Vector3();
      m.decompose(undefined, q, p);
      const grip = p.add(this.fist.rotateByQuaternionToRef(q, new Vector3())), way = this.bladeRest.rotateByQuaternionToRef(q, new Vector3());
      this.trailData.push({ base: grip.add(way.scale(this.reach * 0.45)), tip: grip.add(way.scale(this.reach)), age: 0 });
    }
    this.drawTrail();
  }

  private last: Hold | null = null;

  /** Both arms round what he carries (or, for a moment after he let go of it, still where they had it) */
  private carryPose(load?: Load, thing?: TransformNode): void {
    const g = this.grasp, k = this.kl, w = this.root.getWorldMatrix();
    if (load) {
      let c = this.bear(load);
      if (load.k < 1) {
        const s = load.k * load.k * (3 - 2 * load.k), low = Vector3.TransformCoordinates(load.from, Matrix.Invert(w));
        // (up along his front, not through him)
        const mid = Vector3.Lerp(low, c, s);
        mid.z += Math.sin(Math.PI * s) * (load.half.z + 0.3 * this.size);
        c = mid;
      }
      // he bows to it, as far as it lies below his arms
      g.bow = Math.max(0, Math.min(0.85, (this.eye - 0.24 - c.y - this.long * 0.75) * 1.3));
      this.seize(load, c);
      if (thing) {
        thing.position.copyFrom(Vector3.TransformCoordinates(c, w));
        const q = this.root.rotationQuaternion!;
        thing.rotationQuaternion = Quaternion.Slerp(thing.rotationQuaternion ?? q, q, load.k < 1 ? load.k * 0.4 : 1);
        thing.computeWorldMatrix(true);
      }
    }
    if (g.bow > 0.02) {
      for (const n of this.trunk) this.twist(n, Quaternion.RotationAxis(Vector3.Right(), (g.bow * k) / this.trunk.length));
      if (this.head) this.twist(this.head, Quaternion.RotationAxis(Vector3.Right(), -0.6 * g.bow * k));
      this.read();
    }
    if (g.high) {
      // the shoulders go up with the arms
      this.twist(this.left.clav, Quaternion.RotationAxis(Vector3.Forward(), 0.24 * k));
      this.twist(this.right.clav, Quaternion.RotationAxis(Vector3.Forward(), -0.24 * k));
      this.read();
    }
    const y = g.high ? 0.1 : -1, z = g.high ? 0.5 : -0.5;
    this.bend(this.left, g.l, g.ql, new Vector3(1, y, z), k);
    this.bend(this.right, g.r, g.qr, new Vector3(-1, y, z), k);
    for (const { n, fist, open } of this.curls) n.rotationQuaternion = Quaternion.Slerp(n.rotationQuaternion!, Quaternion.Slerp(open, fist, g.high ? 0.1 : 0.22), k);
  }

  private drawTrail(): void {
    const s = this.trailData;
    if (s.length < 2) return this.trail.setEnabled(false);
    // (rounded: between two frames a swing goes a long way)
    const pos: number[] = [], col: number[] = [], idx: number[] = [];
    const P = (k: number): (typeof s)[0] => s[Math.max(0, Math.min(s.length - 1, k))]!;
    const SUB = 4;
    for (let i = 0; i < s.length - 1; i++) {
      for (let j = 0; j < SUB; j++) {
        const t = j / SUB;
        const cr = (k: 'base' | 'tip'): Vector3 => Vector3.CatmullRom(P(i - 1)[k], P(i)[k], P(i + 1)[k], P(i + 2)[k], t);
        const a = cr('base'), b = cr('tip');
        const age = P(i).age + (P(i + 1).age - P(i).age) * t;
        const al = Math.max(0, 1 - age / 0.15) ** 1.6 * 0.34;
        pos.push(a.x, a.y, a.z, b.x, b.y, b.z);
        const c = this.trailColor;
        col.push(c.r, c.g, c.b, 0, c.r, c.g, c.b, al);
        const n = pos.length / 3;
        if (n >= 4) idx.push(n - 4, n - 3, n - 2, n - 3, n - 1, n - 2);
      }
    }
    if (idx.length < 3) return this.trail.setEnabled(false);
    const d = new VertexData();
    d.positions = pos;
    d.colors = col;
    d.indices = idx;
    d.applyToMesh(this.trail, true);
    this.trail.setEnabled(true);
  }

  /** The sword drawn, or put away: the ninja's on his back, Sean's out of sight */
  arm(on: boolean): void {
    if (this.figure.sword) this.figure.armed(on);
    else this.showBlade(on);
  }

  showBlade(on: boolean): void {
    for (const m of this.blades) if (!/_aura$/.test(m.material?.name ?? '')) m.setEnabled(on);
  }

  showMug(on: boolean): void {
    for (const m of this.mug) if (m.isEnabled(false) !== on) m.setEnabled(on);
  }

  show(on: boolean): void {
    this.figure.show(on);
    this.aura?.show(on);
  }

  dispose(): void {
    this.aura?.dispose();
    this.trail.material?.dispose();
    this.trail.dispose();
    this.figure.dispose();
  }
}
