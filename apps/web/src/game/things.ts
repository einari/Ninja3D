import {
  Color3, HavokPlugin, LoadAssetContainerAsync, Matrix, Mesh, PhysicsBody, PhysicsMotionType, PhysicsShapeBox, PhysicsShapeConvexHull, PhysicsShapeCylinder, PhysicsShapeMesh, PhysicsShapeSphere,
  Quaternion, StandardMaterial, TransformNode, Vector3, VertexBuffer, VertexData, type AbstractMesh, type PhysicsShape,
} from '@babylonjs/core';
import HavokPhysics from '@babylonjs/havok';
import wasm from '@babylonjs/havok/lib/esm/HavokPhysics.wasm?url';
import { toonify, toonMeshes } from '../render/toon.ts';
import { asset } from '../shared/asset.ts';
import type { Game } from './game.ts';
import { CAP, shatter, slice, type Part } from './slice.ts';
import type { Body } from './solid.ts';
import { sound } from './sound.ts';

type Stuff = 'wood' | 'card' | 'metal' | 'rubber' | 'plastic' | 'soft';
interface Def {
  name: string; title: string; stuff: Stuff; shape: 'box' | 'cylinder' | 'ball';
  /** Half its size along x, y (up) and z */
  half: [number, number, number];
  mass: number; bounce: number; grip: number;
  /** Blows of a fist it stands; how fast it may hit something (m/s) before it goes to pieces */
  hp: number; breaks: number;
  /** What it does to somebody it is thrown at */
  damage: number;
  inside: string;
}

/** (in the order blender/levels/things.py builds them) */
const KINDS: Def[] = [
  { name: 'crate', title: 'crate', stuff: 'wood', shape: 'box', half: [0.36, 0.36, 0.36], mass: 16, bounce: 0.1, grip: 0.7, hp: 2, breaks: 9, damage: 4, inside: '#c08a50' },
  { name: 'carton', title: 'box', stuff: 'card', shape: 'box', half: [0.28, 0.21, 0.22], mass: 3, bounce: 0.05, grip: 0.7, hp: 1, breaks: 11, damage: 1, inside: '#5c4230' },
  { name: 'drum', title: 'drum', stuff: 'metal', shape: 'cylinder', half: [0.31, 0.45, 0.31], mass: 26, bounce: 0.2, grip: 0.5, hp: 4, breaks: 99, damage: 6, inside: '#2c2e18' },
  { name: 'can', title: 'dustbin', stuff: 'metal', shape: 'cylinder', half: [0.28, 0.38, 0.28], mass: 8, bounce: 0.25, grip: 0.5, hp: 3, breaks: 99, damage: 3, inside: '#23262f' },
  { name: 'cone', title: 'cone', stuff: 'plastic', shape: 'box', half: [0.2, 0.34, 0.2], mass: 2.5, bounce: 0.35, grip: 0.6, hp: 3, breaks: 99, damage: 2, inside: '#702808' },
  { name: 'tyre', title: 'tyre', stuff: 'rubber', shape: 'cylinder', half: [0.45, 0.125, 0.45], mass: 10, bounce: 0.6, grip: 0.8, hp: 5, breaks: 99, damage: 3, inside: '#0c0c12' },
  { name: 'bag', title: 'rubbish', stuff: 'soft', shape: 'box', half: [0.25, 0.23, 0.25], mass: 4, bounce: 0.0, grip: 0.9, hp: 1, breaks: 10, damage: 1, inside: '#6a5c48' },
  { name: 'ball', title: 'ball', stuff: 'rubber', shape: 'ball', half: [0.15, 0.15, 0.15], mass: 0.7, bounce: 0.82, grip: 0.6, hp: 9, breaks: 99, damage: 1, inside: '#2a1208' },
];
const BUMP: Record<Stuff, [string, number][]> = {
  wood: [['Wood_Impact', 1]], card: [['card', 1]], metal: [['Metal_Impact1', 1], ['Metal_Impact2', 0.9]], rubber: [['Wheel_Bounce', 1]], plastic: [['tock', 1]], soft: [['thud', 1.3]],
};
const BREAK: Record<Stuff, [string, number]> = { wood: ['Porch_Break', 1.15], card: ['rip', 1], metal: ['General_Crash', 1.3], rubber: ['cut', 0.7], plastic: ['crack', 1], soft: ['rip', 0.7] };
const G = 14;

export interface Thing {
  def: Def;
  root: TransformNode;
  body: PhysicsBody | null;
  half: Vector3;
  mass: number;
  hp: number;
  meshes: AbstractMesh[];
  /** A piece of something: what it is made of, how long it still lies about */
  parts: Part[] | null;
  life: number;
  /** Thrown or struck by the player: hurts whom it meets, for so long */
  hot: number;
  hit: Set<unknown>;
  v: Vector3;
  quiet: number;
  size: number;
  gone: boolean;
}

/** Everything loose: it can be run into, struck, cut anywhere, smashed, picked up and thrown. The physics are Havok's. */
export class Things {
  readonly list: Thing[] = [];
  private readonly kinds = new Map<string, { def: Def; parts: Part[]; meshes: Mesh[]; inside: StandardMaterial }>();
  private readonly shapes = new Map<string, PhysicsShape>();
  private readonly grounds: { body: PhysicsBody; shape: PhysicsShape; mesh: Mesh }[] = [];
  private static plugin?: Promise<HavokPlugin>;
  private loaded?: Promise<void>;
  /** How the triangles of the file are wound */
  private front = 0;
  /** The one he is beside and could pick up */
  near: Thing | null = null;

  constructor(readonly game: Game) {}

  private async setup(): Promise<void> {
    const scene = this.game.stage.scene;
    Things.plugin ??= HavokPhysics({ locateFile: () => wasm }).then((hk) => new HavokPlugin(true, hk));
    const plugin = await Things.plugin;
    scene.enablePhysics(new Vector3(0, -G, 0), plugin);
    scene.physicsEnabled = false;                  // (the game steps it: it stands still with the game and runs slow with it)
    const c = await LoadAssetContainerAsync(asset('levels/things.glb'), scene);
    toonMeshes(c.meshes, scene);
    c.addAllToScene();
    const u = new Vector3();
    KINDS.forEach((def, i) => {
      const meshes: Mesh[] = [], parts: Part[] = [];
      for (const m of c.meshes) {
        if (!new RegExp(`@${i}_`).test(m.name) || !m.getTotalVertices()) continue;
        this.front = (m as Mesh).sideOrientation;
        const w = m.computeWorldMatrix(true).multiply(Matrix.Translation(-(30 * i + 15), 0, 15));
        const pos = [...m.getVerticesData(VertexBuffer.PositionKind)!], nor = [...m.getVerticesData(VertexBuffer.NormalKind)!];
        for (let k = 0; k < pos.length; k += 3) {
          Vector3.TransformCoordinatesFromFloatsToRef(pos[k]!, pos[k + 1]!, pos[k + 2]!, w, u).toArray(pos, k);
          Vector3.TransformNormalFromFloatsToRef(nor[k]!, nor[k + 1]!, nor[k + 2]!, w, u).toArray(nor, k);
        }
        const part: Part = { pos, nor, uv: [...(m.getVerticesData(VertexBuffer.UVKind) ?? new Array((pos.length / 3) * 2).fill(0))], idx: [...m.getIndices()!], mat: m.material! };
        parts.push(part);
        const t = this.mesh(`thing:${def.name}`, part);
        t.isVisible = false;
        meshes.push(t);
      }
      const raw = new StandardMaterial(`inside_${def.name}`, scene);
      raw.diffuseColor = Color3.FromHexString(def.inside);
      const inside = toonify(raw, scene);
      raw.dispose();
      inside.diffuseColor = Color3.FromHexString(def.inside);
      inside.backFaceCulling = false;
      this.kinds.set(def.name, { def, parts, meshes, inside });
    });
    for (const m of c.meshes) m.setEnabled(false);
    for (const m of new Set([...this.kinds.get('crate')!.parts, ...this.kinds.get('carton')!.parts].map((p) => p.mat))) if (m instanceof StandardMaterial) m.diffuseColor = m.diffuseColor.scale(1.15);
  }

  private mesh(name: string, p: Part): Mesh {
    const m = new Mesh(name, this.game.stage.scene), d = new VertexData();
    d.positions = p.pos; d.normals = p.nor; d.uvs = p.uv; d.indices = p.idx;
    d.applyToMesh(m);
    m.material = p.mat;
    // (which side of a triangle is its front: files say it of their meshes, a mesh made here has to be told, or one looks in at its back)
    m.sideOrientation = this.front;
    m.isPickable = false;
    m.receiveShadows = true;
    return m;
  }

  /** The ground of a place, and what lies about in it */
  async load(ground: AbstractMesh[], placed: [string, number, number, number, number, number][], seed: number, keep: Vector3[]): Promise<void> {
    await (this.loaded ??= this.setup());
    const scene = this.game.stage.scene;
    const pos: number[] = [], idx: number[] = [], v = new Vector3();
    for (const m of ground) {
      const p = m.getVerticesData(VertexBuffer.PositionKind), ix = m.getIndices();
      if (!p || !ix) continue;
      const w = m.computeWorldMatrix(true), n = pos.length / 3;
      for (let i = 0; i < p.length; i += 3) { Vector3.TransformCoordinatesFromFloatsToRef(p[i]!, p[i + 1]!, p[i + 2]!, w, v); pos.push(v.x, v.y, v.z); }
      for (let i = 0; i < ix.length; i++) idx.push(ix[i]! + n);
    }
    const mesh = new Mesh('physicsGround', scene), d = new VertexData();
    d.positions = pos; d.indices = idx;
    d.applyToMesh(mesh);
    mesh.isVisible = false;
    const shape = new PhysicsShapeMesh(mesh, scene);
    shape.material = { friction: 0.7, restitution: 0.2 };
    const body = new PhysicsBody(mesh, PhysicsMotionType.STATIC, false, scene);
    body.shape = shape;
    mesh.setEnabled(false);
    this.grounds.push({ body, shape, mesh });
    for (const [kind, x, y, z, yaw, size] of placed) this.put(kind, new Vector3(x, y + this.kinds.get(kind)!.def.half[1] * size, z), yaw, size);
    this.scatter(seed, [...keep, ...this.list.map((t) => t.root.position)]);
  }

  /** One more, standing at `at` (its middle) */
  put(kind: string, at: Vector3, yaw = 0, size = 1, tip?: Quaternion): Thing {
    const k = this.kinds.get(kind)!, scene = this.game.stage.scene;
    const root = new TransformNode(`thing:${kind}`, scene);
    root.position.copyFrom(at);
    root.rotationQuaternion = tip ?? Quaternion.RotationAxis(Vector3.UpReadOnly, yaw);
    const meshes = k.meshes.map((m) => {
      const i = m.createInstance(`thing:${kind}`);
      i.parent = root;
      i.scaling.setAll(size);
      i.isPickable = false;
      return i as AbstractMesh;
    });
    const t: Thing = { def: k.def, root, body: null, half: new Vector3(...k.def.half).scale(size), mass: k.def.mass * size ** 3, hp: k.def.hp, meshes, parts: null, life: Infinity, hot: 0, hit: new Set(), v: new Vector3(), quiet: 1, size, gone: false };
    this.show(t);
    this.live(t, true);
    this.list.push(t);
    return t;
  }

  private show(t: Thing): void {
    const s = this.game.stage;
    s.castShadows(t.meshes);
    s.ink?.add(t.meshes);
  }

  /** Give it a body in the physics (it has none while it is carried) */
  private live(t: Thing, asleep = false): void {
    const scene = this.game.stage.scene, h = t.half;
    let shape: PhysicsShape | undefined;
    if (t.parts) {
      const m = this.mesh('hull', { pos: t.parts.flatMap((p) => p.pos), nor: t.parts.flatMap((p) => p.nor), uv: t.parts.flatMap((p) => p.uv), idx: [0, 1, 2], mat: t.parts[0]!.mat });
      shape = new PhysicsShapeConvexHull(m, scene);
      m.dispose();
    } else {
      const key = `${t.def.name}:${t.size}`;
      shape = this.shapes.get(key);
      if (!shape) {
        const o = Vector3.Zero();
        shape = t.def.shape === 'box' ? new PhysicsShapeBox(o, Quaternion.Identity(), h.scale(2), scene)
          : t.def.shape === 'ball' ? new PhysicsShapeSphere(o, h.x, scene)
            : new PhysicsShapeCylinder(new Vector3(0, -h.y, 0), new Vector3(0, h.y, 0), h.x, scene);
        this.shapes.set(key, shape);
      }
    }
    shape.material = { friction: t.def.grip, restitution: t.def.bounce };
    t.body = new PhysicsBody(t.root, PhysicsMotionType.DYNAMIC, asleep, scene);
    t.body.shape = shape;
    t.body.setMassProperties({ mass: t.mass });
    t.body.setLinearDamping(0.08);
    t.body.setAngularDamping(t.def.shape === 'ball' ? 0.3 : 0.6);
    t.v.setAll(0);
  }

  /** Where nobody has put anything: heaps of this and that along the walls, the same each time */
  private scatter(seed: number, keep: Vector3[]): void {
    const g = this.game, nav = g.place.nav, sol = g.place.solid;
    let s = seed * 7919 + 13;
    const rnd = (): number => { s = (s * 16807) % 2147483647; return s / 2147483647; };
    const S = (nav.constructor as unknown as { SIZE: number; LAYERS: number });
    const spots: Vector3[] = [];
    const total = nav.w * nav.d * S.LAYERS;
    const heaps: (() => [string, number, number, number, number?][])[] = [
      () => [['carton', 0, 0, 0], ['carton', 0.62, 0, 0.05], ['carton', 0.28, 1, 0, 0.9]],
      () => [['crate', 0, 0, 0], ['crate', 0.8, 0, 0.05], ['crate', 0.36, 1, 0, 0.8]],
      () => [['crate', 0, 0, 0], ['carton', 0, 1, 0], ['bag', 0.75, 0, 0.1]],
      () => [['drum', 0, 0, 0], ['drum', 0.72, 0, 0.12]],
      () => [['can', 0, 0, 0], ['bag', 0.62, 0, 0.1], ['bag', -0.6, 0, 0.12, 0.85]],
      () => [['tyre', 0, 0, 0], ['tyre', 0.02, 1, 0.03], ['tyre', -0.03, 2, 0], ['tyre', 0.02, 3, -0.02]],
      () => [['tyre', 0, 0, 0], ['tyre', 0, 1, 0], ['tyre', 1.0, 0, 0.1]],
      () => [['cone', 0, 0, 0], ['cone', 0.9, 0, 0.3], ['cone', -0.8, 0, 0.4]],
      () => [['ball', 0, 0, 0], ['can', 0.8, 0, 0]],
      () => [['carton', 0, 0, 0, 1.2], ['can', 0.75, 0, 0], ['carton', 0, 1, 0, 0.8]],
    ];
    const ball = new Vector3();
    for (let n = 0, tries = 0; n < 34 && tries < 24000; tries++) {
      const i = Math.floor(rnd() * total);
      if (!nav.reached(i)) continue;
      const c = Math.floor(i / S.LAYERS), y = nav.y[i]!;
      const p = new Vector3(nav.x0 + ((c % nav.w) + 0.5) * S.SIZE, y, nav.z0 + (Math.floor(c / nav.w) + 0.5) * S.SIZE);
      if (keep.some((k) => Math.hypot(k.x - p.x, k.z - p.z) < 2.6 && Math.abs(k.y - y) < 3) || spots.some((k) => Math.hypot(k.x - p.x, k.z - p.z) < 4.6 && Math.abs(k.y - y) < 3)) continue;
      // beside a wall, with room in front of it
      if (sol.push(ball.set(p.x, y + 0.6, p.z), 0.42) > 0) continue;
      let wall = -1;
      for (let a = 0; a < 8 && wall < 0; a++) {
        const w = (a / 8) * 2 * Math.PI, dx = Math.sin(w), dz = Math.cos(w);
        if (sol.ray(new Vector3(p.x, y + 0.6, p.z), new Vector3(p.x + dx * 1.0, y + 0.6, p.z + dz * 1.0)) < 1 && sol.sees(new Vector3(p.x, y + 0.9, p.z), new Vector3(p.x - dx * 2.6, y + 0.9, p.z - dz * 2.6))) wall = w;
      }
      if (wall < 0) continue;
      const ax = Math.cos(wall), az = -Math.sin(wall);
      const flat = [-0.9, -0.45, 0.45, 0.9].every((k) => Math.abs(sol.floor(p.x + ax * k, p.z + az * k, y + 0.5) - y) < 0.06);
      if (!flat || sol.push(ball.set(p.x + ax * 0.8, y + 0.6, p.z + az * 0.8), 0.4) > 0.05 || sol.push(ball.set(p.x - ax * 0.8, y + 0.6, p.z - az * 0.8), 0.4) > 0.05) continue;
      const heap = heaps[Math.floor(rnd() * heaps.length)]!();
      const high = new Map<number, number>();
      for (const [kind, along, layer, out, size = 1] of heap) {
        const h = this.kinds.get(kind)!.def.half[1] * size, base = layer ? (high.get(layer - 1) ?? 0) : 0;
        high.set(layer, Math.max(high.get(layer) ?? 0, base + 2 * h + 0.004));
        this.put(kind, new Vector3(p.x + ax * along - Math.sin(wall) * out, y + base + h + 0.004, p.z + az * along - Math.cos(wall) * out), wall + (rnd() - 0.5) * 0.35, size);
      }
      spots.push(p);
      n++;
    }
  }

  // ---------------------------------------------------------------- what is done to them

  private shove(t: Thing, v: Vector3, at?: Vector3): void {
    t.body?.applyImpulse(v.scale(t.mass), at ?? t.root.position);
  }

  private bump(t: Thing, k: number): void {
    const [name, rate] = BUMP[t.def.stuff][Math.floor(Math.random() * BUMP[t.def.stuff].length)]!;
    sound.play(name, { at: t.root.position, volume: Math.min(1, k) * (t.parts ? 0.35 : 0.8), rate: rate * (t.parts ? 1.35 : 1), vary: 0.25 });
  }

  /** A stroke of a sword: whatever it passes through is in two */
  cut(t: Thing, sweep: Vector3, push: Vector3, at: Vector3): void {
    const n = Vector3.Cross(sweep, push).normalize();
    if (!(n.lengthSquared() > 0.5)) return this.smash(t, push);
    const p = t.root.position.clone();
    p.y += Math.max(-t.half.y * 0.35, Math.min(t.half.y * 0.45, at.y - p.y));
    const two = this.split(t, n, p);
    if (!two) return this.smash(t, push);
    this.opened(t);
    two.forEach((q, i) => this.shove(q, n.scale(i ? -1.3 : 1.3).add(push.scale(2.4)).add(new Vector3(0, i ? 0.4 : 2.2, 0)), q.root.position.add(sweep.scale(0.12))));
    sound.play('cut', { at: p, volume: 0.6 });
    this.broken(t, 0.7);
  }

  /** To pieces */
  smash(t: Thing, push: Vector3, force = 1): void {
    const parts = shatter(this.local(t), t.parts ? 2 : 6);
    this.opened(t);
    const at = t.root.position;
    for (const q of parts.map((p) => this.piece(t, p)).filter((q) => !!q)) {
      const d = q.root.position.subtract(at);
      this.shove(q, d.scale(4 * force / Math.max(0.15, t.half.length())).add(push.scale(3 * force)).add(new Vector3(0, 1.6 + Math.random() * 2, 0)));
      q.body!.applyAngularImpulse(new Vector3(Math.random() - 0.5, Math.random() - 0.5, Math.random() - 0.5).scale(q.mass * 0.25));
    }
    this.broken(t, 1);
  }

  private broken(t: Thing, k: number): void {
    const [name, rate] = BREAK[t.def.stuff], at = t.root.position, g = this.game;
    sound.play(name, { at, volume: (t.parts ? 0.35 : 0.85) * k, rate: rate * (t.parts ? 1.4 : 1), vary: 0.25 });
    if (t.def.stuff === 'metal') g.fx.burst('spark', at, Vector3.UpReadOnly, 0.7);
    else g.fx.burst('dust', at, Vector3.UpReadOnly, t.parts ? 0.3 : 0.8);
    if (!t.parts) { g.score += 10; g.opened(t.def.name, at); }
    this.remove(t);
  }

  /** What stood on it falls */
  private opened(t: Thing): void {
    for (const o of this.list) if (o !== t && o.body && Vector3.DistanceSquared(o.root.position, t.root.position) < 4) this.shove(o, new Vector3(0, 0.05, 0));
  }

  private local(t: Thing): Part[] {
    if (t.parts) return t.parts;
    return this.kinds.get(t.def.name)!.parts.map((p) => ({ ...p, pos: t.size === 1 ? p.pos : p.pos.map((x) => x * t.size) }));
  }

  private split(t: Thing, n: Vector3, at: Vector3): Thing[] | null {
    const inv = Quaternion.Inverse(t.root.rotationQuaternion!);
    const ln = n.rotateByQuaternionToRef(inv, new Vector3()), lp = at.subtract(t.root.position).rotateByQuaternionToRef(inv, new Vector3());
    const [a, b] = slice(this.local(t), ln, Vector3.Dot(ln, lp), t.def.name !== 'tyre');
    if (!a.length || !b.length) return null;
    const two = [this.piece(t, a), this.piece(t, b)].filter((q) => !!q);
    return two.length ? two : null;
  }

  /** A piece of `t`, where it was in it */
  private piece(t: Thing, parts: Part[]): Thing | null {
    const lo = new Vector3(9, 9, 9), hi = lo.scale(-1);
    let n = 0;
    for (const p of parts) for (let i = 0; i < p.pos.length; i += 3) { lo.minimizeInPlaceFromFloats(p.pos[i]!, p.pos[i + 1]!, p.pos[i + 2]!); hi.maximizeInPlaceFromFloats(p.pos[i]!, p.pos[i + 1]!, p.pos[i + 2]!); n++; }
    const half = hi.subtract(lo).scale(0.5), c = lo.add(half);
    if (n < 4 || half.length() < 0.045) return null;
    for (const p of parts) p.pos = p.pos.map((x, i) => x - (i % 3 === 0 ? c.x : i % 3 === 1 ? c.y : c.z));
    const inside = this.kinds.get(t.def.name)!.inside;
    const root = new TransformNode('piece', this.game.stage.scene);
    root.rotationQuaternion = t.root.rotationQuaternion!.clone();
    root.position.copyFrom(t.root.position).addInPlace(c.rotateByQuaternionToRef(root.rotationQuaternion, new Vector3()));
    const meshes = parts.map((p) => { if (p.mat === CAP) p.mat = inside; const m = this.mesh('piece', p); m.parent = root; return m as AbstractMesh; });
    for (const h of ['x', 'y', 'z'] as const) half[h] = Math.max(half[h], 0.02);
    const share = Math.min(1, (half.x * half.y * half.z) / (t.half.x * t.half.y * t.half.z));
    const q: Thing = { def: t.def, root, body: null, half, mass: Math.max(0.25, t.mass * share), hp: 1, meshes, parts, life: 11 + Math.random() * 4, hot: 0, hit: new Set(t.hit), v: new Vector3(), quiet: 0.15, size: 1, gone: false };
    this.show(q);
    this.live(q);
    if (t.body) q.body!.setLinearVelocity(t.body.getLinearVelocity().scale(0.5));
    this.list.push(q);
    const all = this.list.filter((o) => o.parts);
    if (all.length > 70) all[0]!.life = Math.min(all[0]!.life, 0.3);
    return q;
  }

  private remove(t: Thing): void {
    if (t.gone) return;
    t.gone = true;
    const own = t.parts ? t.body?.shape : null;
    t.body?.dispose();
    own?.dispose();
    t.body = null;
    this.game.forget(t.meshes);
    for (const m of t.meshes) m.dispose();
    t.root.dispose();
    if (this.near === t) this.near = null;
  }

  /** The nearest point of a thing to `p` */
  private closest(t: Thing, p: Vector3): Vector3 {
    const q = t.root.rotationQuaternion!, l = p.subtract(t.root.position).rotateByQuaternionToRef(Quaternion.Inverse(q), new Vector3());
    l.set(Math.max(-t.half.x, Math.min(t.half.x, l.x)), Math.max(-t.half.y, Math.min(t.half.y, l.y)), Math.max(-t.half.z, Math.min(t.half.z, l.z)));
    return l.rotateByQuaternionToRef(q, new Vector3()).addInPlace(t.root.position);
  }

  /** What of it is within a blow: `cos`, how wide */
  private reached(from: Vector3, yaw: number, reach: number, cos: number): Thing[] {
    return this.list.filter((t) => {
      if (t.gone || !t.body || (t.parts && t.quiet > 0)) return false;
      const c = this.closest(t, from.add(new Vector3(0, 0.9, 0))), dx = c.x - from.x, dz = c.z - from.z, d = Math.hypot(dx, dz);
      return d < reach && c.y < from.y + 2.3 && c.y > from.y - 0.7 && (d < 0.5 || (dx * Math.sin(yaw) + dz * Math.cos(yaw)) / d > cos);
    });
  }

  /** A blow by the player: with the sword (`sweep`) or without. Says whether anything was in its way */
  strike(from: Vector3, yaw: number, reach: number, sweep: Vector3 | null, damage: number, done: Set<unknown>): boolean {
    let any = false;
    const push = new Vector3(Math.sin(yaw), 0, Math.cos(yaw));
    for (const t of this.reached(from, yaw, reach, 0.35)) {
      if (done.has(t)) continue;
      done.add(t);
      any = true;
      if (sweep) { const n = this.list.length; this.cut(t, sweep, push, from.add(new Vector3(0, 1.05, 0))); for (const q of this.list.slice(n)) done.add(q); continue; }
      t.hp -= damage;
      this.bump(t, 1);
      if (t.hp <= 0) { this.smash(t, push); continue; }
      this.shove(t, push.scale(Math.min(9, 60 / (t.mass + 5) + 2.5)).add(new Vector3(0, 2, 0)), t.root.position.add(new Vector3(0, 0.1, 0)));
      t.hot = 1;
      t.hit.clear();
    }
    return any;
  }

  /** Everything round `at` flies, what is near goes to pieces */
  blast(at: Vector3, radius: number, power: number): void {
    for (const t of [...this.list]) {
      if (t.gone || !t.body) continue;
      const d = t.root.position.subtract(at), l = d.length();
      if (l > radius) continue;
      const k = 1 - l / radius;
      d.y = 0;
      d.normalize();
      if (!t.parts && k > 0.45 && t.def.stuff !== 'rubber') this.smash(t, d, 1 + power * 0.3);
      else { this.shove(t, d.scale(power * 6 * k + 1).add(new Vector3(0, power * 4 * k + 1, 0))); t.hot = 0.8; t.hit.clear(); }
    }
  }

  // ---------------------------------------------------------------- picking up and throwing

  /** What he could pick up from where he stands */
  find(b: Body, yaw: number): Thing | null {
    let best: Thing | null = null, near = 1.15;
    for (const t of this.list) {
      if (t.gone || !t.body || (t.parts && t.half.length() < 0.2)) continue;
      const c = this.closest(t, b.pos.add(new Vector3(0, 0.7, 0))), dx = c.x - b.pos.x, dz = c.z - b.pos.z, d = Math.hypot(dx, dz);
      if (c.y > b.pos.y + 2 || c.y < b.pos.y - 0.6) continue;
      const w = d * (1.35 - 0.35 * ((dx * Math.sin(yaw) + dz * Math.cos(yaw)) / Math.max(d, 0.01)));
      // (the topmost of a heap first)
      const v = w - Math.max(0, t.root.position.y - b.pos.y) * 0.25;
      if (w < 1.5 && v < near) { near = v; best = t; }
    }
    return best;
  }

  lift(t: Thing): void {
    this.opened(t);
    const own = t.parts ? t.body?.shape : null;
    t.body?.dispose();
    own?.dispose();
    t.body = null;
    t.life = Infinity;
    sound.play('grab', { at: t.root.position });
    this.bump(t, 0.35);
  }

  /** Let go of it: with this speed */
  release(t: Thing, v: Vector3, thrown: boolean): void {
    this.live(t);
    t.body!.setLinearVelocity(v);
    if (t.parts) t.life = 12;
    if (thrown) {
      t.hot = 2.5;
      t.hit.clear();
      const side = new Vector3(v.z, 0, -v.x).normalize();
      t.body!.setAngularVelocity(t.def.name === 'tyre' ? new Vector3(0, 9, 0) : side.scale(5));
      t.v.copyFrom(v);
    }
  }

  /** How it has to leave his hands to come down on `to` */
  static arc(from: Vector3, to: Vector3, speed: number): Vector3 {
    const d = to.subtract(from), t = Math.max(0.12, Math.hypot(d.x, d.z) / speed);
    return new Vector3(d.x / t, d.y / t + 0.5 * G * t, d.z / t);
  }

  /** The top of whatever lies still under this spot, for him to stand on; not higher than `top` */
  floor(x: number, z: number, top: number): number {
    let best = -Infinity;
    for (const t of this.list) {
      if (!t.body || t.parts || t.gone || t.def.shape === 'ball' || t.def.name === 'cone') continue;
      const p = t.root.position, r = Math.max(t.half.x, t.half.z) + 0.1;
      if (Math.abs(x - p.x) > r * 1.5 || Math.abs(z - p.z) > r * 1.5 || p.y > top) continue;
      const m = t.root.rotationQuaternion!, up = [Vector3.RightReadOnly, Vector3.UpReadOnly, Vector3.Forward()].map((a) => Math.abs(a.rotateByQuaternionToRef(m, new Vector3()).y));
      const y = p.y + t.half.x * up[0]! + t.half.y * up[1]! + t.half.z * up[2]!;
      if (y > top || y < best) continue;
      const c = this.closest(t, new Vector3(x, p.y, z));
      if (Math.hypot(c.x - x, c.z - z) < 0.16) best = y;
    }
    return best;
  }

  // ---------------------------------------------------------------- every frame

  /** Somebody walks into them: they go out of the way, the heavy ones not so easily */
  private meet(b: Body, dt: number, weight: number): void {
    const p = b.pos;
    for (const t of this.list) {
      if (!t.body || t.gone) continue;
      const q = t.root.position;
      if (Math.abs(q.x - p.x) > 1.3 || Math.abs(q.z - p.z) > 1.3 || q.y > p.y + 2.4 || q.y < p.y - 0.8) continue;
      const c = this.closest(t, new Vector3(p.x, Math.max(p.y + 0.12, Math.min(p.y + 1.6, q.y)), p.z));
      if (c.y > p.y + b.tall || c.y < p.y + 0.02) continue;
      // (he stands on it)
      if (q.y + t.half.y * 0.6 < p.y) continue;
      let dx = p.x - c.x, dz = p.z - c.z, d = Math.hypot(dx, dz);
      if (d >= b.radius) continue;
      if (d < 1e-3) { dx = p.x - q.x; dz = p.z - q.z; d = Math.hypot(dx, dz) || 1; }
      const deep = Math.max(0, b.radius - (d < 1 ? d : 0)), nx = dx / d, nz = dz / d;
      const own = Math.min(0.85, t.mass / (t.mass + weight));
      p.x += nx * deep * own;
      p.z += nz * deep * own;
      const v = t.body.getLinearVelocity();
      const into = -(b.vel.x * nx + b.vel.z * nz), away = -(v.x * nx + v.z * nz);
      const dv = Math.max(0, into * (1 - own * 0.75) - away) + (deep * (1 - own)) / Math.max(dt, 1 / 120) * 0.25;
      if (dv > 0.02) this.shove(t, new Vector3(-nx * dv, t.mass < 6 ? dv * 0.18 : 0, -nz * dv), new Vector3(c.x, (c.y + q.y) / 2, c.z));
      if (into > 1.5) { b.vel.x += nx * into * own * 0.8; b.vel.z += nz * into * own * 0.8; }
      if (into > 2.2 && t.quiet <= 0) { this.bump(t, into / 9); t.quiet = 0.3; }
    }
  }

  update(dt: number): void {
    const g = this.game, p = g.player, scene = g.stage.scene;
    if (dt <= 0) return;
    if (!p.dead && !p.climbing) this.meet(p.body, dt, 34);
    for (const f of g.foes) if (f.alive && Vector3.DistanceSquared(f.body.pos, p.body.pos) < 1600) this.meet(f.body, dt, 30 * (f.def.radius / 0.38) ** 2);
    (scene.getPhysicsEngine() as unknown as { _step(dt: number): void })._step(dt);
    const now = new Vector3();
    for (const t of [...this.list]) {
      if (t.gone || !t.body) continue;
      const pos = t.root.position;
      const far = Math.hypot(pos.x - p.body.pos.x, pos.z - p.body.pos.z);
      t.root.setEnabled(far < 60);
      t.quiet -= dt;
      t.hot -= dt;
      if (t.life < Infinity) {
        t.life -= dt;
        if (t.life < 0.5) { t.body.disablePreStep = true; for (const m of t.meshes) m.scaling.setAll(Math.max(0.01, t.life * 2)); }
        if (t.life <= 0) { this.remove(t); continue; }
      }
      if (pos.y < g.place.info.floor - 4) { this.remove(t); continue; }
      t.body.getLinearVelocityToRef(now);
      const dv = Vector3.Distance(now, t.v), was = t.v.length();
      if (dv > 1.8 && t.quiet <= 0 && far < 40) { this.bump(t, (dv - 1) / 8); t.quiet = 0.14; }
      if (t.hot > 0 && was > 4.5) this.hurts(t, was);
      if (!t.gone && dv > t.def.breaks && !t.parts) { this.smash(t, t.v.normalizeToNew().scale(0.4)); continue; }
      t.v.copyFrom(now);
    }
    for (let i = this.list.length - 1; i >= 0; i--) if (this.list[i]!.gone) this.list.splice(i, 1);
    this.near = p.dead || p.carry ? null : this.find(p.body, p.facing);
  }

  /** Something thrown meets somebody */
  private hurts(t: Thing, speed: number): void {
    const g = this.game, at = t.root.position;
    for (const f of g.foes) {
      if (!f.alive || t.hit.has(f)) continue;
      const c = this.closest(t, new Vector3(f.body.pos.x, at.y, f.body.pos.z));
      if (Math.hypot(c.x - f.body.pos.x, c.z - f.body.pos.z) > f.def.radius + 0.18 || at.y - t.half.y > f.body.pos.y + f.fig.height || at.y + t.half.y < f.body.pos.y) continue;
      t.hit.add(f);
      const way = t.v.normalizeToNew();
      const r = f.hit(Math.max(1, Math.round((t.parts ? 1 : t.def.damage) * Math.min(1.2, speed / 10))), at.subtract(way), null, true, 3 + speed * 0.35);
      g.fx.burst('dust', at, Vector3.UpReadOnly, 0.5);
      sound.play('punch', { at, rate: 0.8 });
      this.bump(t, 1);
      g.player.gain(r === 'kill' ? 14 : 6);
      g.stop(0.05);
      g.fx.shake = Math.max(g.fx.shake, 0.3);
      g.input.rumble(0.5, 0.3, 120);
      if (!t.parts && t.def.breaks < 90) return this.smash(t, way.scale(0.5));
      t.body!.setLinearVelocity(new Vector3(-t.v.x * 0.25, 2.4, -t.v.z * 0.25));
    }
  }

  clear(): void {
    for (const t of this.list) this.remove(t);
    this.list.length = 0;
    for (const g of this.grounds) { g.body.dispose(); g.shape.dispose(); g.mesh.dispose(); }
    this.grounds.length = 0;
    this.near = null;
  }
}
