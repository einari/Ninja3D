import { Color3, LoadAssetContainerAsync, Mesh, Vector3, type AbstractMesh, type StandardMaterial } from '@babylonjs/core';
import type { Look, Stage } from '../render/stage.ts';
import { asset } from '../shared/asset.ts';
import { Toon, toonMeshes } from '../render/toon.ts';
import { Beams } from './beams.ts';
import { Fire } from './fire.ts';
import { Nav } from './nav.ts';
import { NightSky, type SkyPalette } from './sky.ts';
import { Solid } from './solid.ts';
import { sound } from './sound.ts';

export interface Lamp { pos: [number, number, number]; color: string; power: number; range: number; flicker: number; fire: number; level?: number; cone?: number }

interface PlaceJson {
  id: string;
  title: string;
  marks: Record<string, { p: [number, number, number]; yaw: number }>;
  lamps: Lamp[];
  look: Partial<Look> & { clouds?: SkyPalette; over?: number; hue?: number };
  music: string;
  /** Loose things: kind, place, turn, size */
  things?: [string, number, number, number, number, number][];
  /** Below this one has fallen */
  floor: number;
  triangles: number;
  /** A street that goes round: after so many metres it is the same again */
  period?: number;
}

const NEAR = 16;
/** How long the pieces of a street are (blender/levels/chase.py) */
const PIECE = 40;

/** A level: what Blender built (blender/levels), its lamps, its sky, what one can walk on. */
export class Place {
  solid!: Solid;
  /** What the camera cannot look through: the walls, without the unseen rails and ropes */
  sight!: Solid;
  nav!: Nav;
  meshes: AbstractMesh[] = [];
  readonly fires: Fire[] = [];
  private sky?: NightSky;
  private readonly beams: Beams;
  /** What is solid, for the loose things to fall on */
  ground: AbstractMesh[] = [];
  private t = 0;

  private constructor(readonly stage: Stage, readonly info: PlaceJson) {
    this.beams = new Beams(stage.scene);
    this.fireAt = this.at((l) => l.fire > 0);
    this.lampAt = this.at((l) => !!l.cone);
  }

  /** `street`: only run along, not walked about in (runner.ts): no walls to feel, no ways to find; its pieces move on (`ahead`) */
  static async load(stage: Stage, id: string, street = false): Promise<Place> {
    const info = (await (await fetch(asset(`levels/${id}.json`))).json()) as PlaceJson;
    const scene = stage.scene;
    const p = new Place(stage, info);
    for (const l of [stage.rim, stage.lamp2, stage.spot]) l.setEnabled(false);
    // (the moon and the sky leave the dark dark: the lamps have to have something to light)
    const o = info.look;
    stage.look({ ...o, ambientPower: (o.ambientPower ?? 1) * 0.5, keyPower: (o.keyPower ?? 1) * 0.92, shade: 1.0 });
    Toon.dark = 0.17;
    Toon.mid = 0.5;
    Toon.over = info.look.over ?? 0.8;
    Toon.hue = info.look.hue ?? 0.45;
    const c = await LoadAssetContainerAsync(asset(`levels/${id}.glb`), scene);
    toonMeshes(c.meshes, scene, (n) => ({ unlit: n.startsWith('unlit_') }));
    c.addAllToScene();
    const solid: AbstractMesh[] = [];
    for (const m of c.meshes) {
      if (!m.getTotalVertices()) continue;
      m.isPickable = false;
      const n = m.name;
      if (/^collide/.test(n)) {
        solid.push(m);
        // (never drawn: its paint would only stay behind)
        m.material?.dispose();
        m.setEnabled(false);
        continue;
      }
      if (!/_soft\b|_soft\./.test(n)) solid.push(m);
      m.freezeWorldMatrix();
      m.receiveShadows = true;
      (m as Mesh).doNotSyncBoundingInfo = true;
      p.meshes.push(m);
      const mat = m.material as StandardMaterial;
      if (/^(unlit_)?(void|dark)/.test(mat?.name ?? '')) m.receiveShadows = false;
    }
    if (street) {
      for (const m of p.meshes) {
        const far = /^far_/.test(m.name), i = far ? -1 : +(/@(-?\d+)_/.exec(m.name)?.[1] ?? 0);
        (p.pieces[i + 1] ??= { at: 0, meshes: [], lamps: [] }).meshes.push(m);
      }
      info.lamps.forEach((l, k) => p.pieces[Math.max(0, Math.min(p.pieces.length - 2, Math.floor(l.pos[0] / PIECE))) + 1]?.lamps.push(k));
      p.beams.make(info.lamps, { floor: () => 0 } as unknown as Solid);
    } else {
      p.solid = new Solid(solid);
      p.sight = new Solid(solid.filter((m) => !/^collide/.test(m.name)));
      p.nav = new Nav(p.solid);
      p.ground = solid;
      p.beams.make(info.lamps, p.solid);
    }
    stage.ink?.add(p.meshes.filter((m) => !/far_|haze|city/.test(m.material?.name ?? '')));
    if (info.look.clouds) p.sky = new NightSky(scene, stage.camera, info.look.clouds);
    for (const l of info.lamps) if (l.fire) p.fires.push(new Fire(scene, new Vector3(...l.pos), l.fire, l));
    p.container = c;
    return p;
  }

  private readonly pieces: { at: number; meshes: AbstractMesh[]; lamps: number[] }[] = [];
  /** The pieces of a street that lie behind `x` go to its far end; the city on the horizon goes along */
  ahead(x: number): void {
    const round = this.info.period;
    if (!round) return;
    this.pieces.forEach((p, i) => {
      const to = i === 0 ? Math.round(x / 4) * 4 : Math.ceil((x - 50 - i * PIECE) / round) * round;
      if (to === p.at) return;
      const d = to - p.at;
      p.at = to;
      for (const m of p.meshes) {
        m.unfreezeWorldMatrix();
        m.position.x += d;
        m.freezeWorldMatrix();
        m.getBoundingInfo().update(m.computeWorldMatrix(true));
      }
      for (const k of p.lamps) {
        const l = this.info.lamps[k]!;
        l.pos[0] += d;
        this.beams.move(k, d);
        if (l.fire) this.fires[this.info.lamps.filter((o) => o.fire).indexOf(l)]?.move(new Vector3(...l.pos));
      }
      this.fireAt.splice(0, Infinity, ...this.at((l) => l.fire > 0));
      this.lampAt.splice(0, Infinity, ...this.at((l) => !!l.cone));
    });
  }

  private readonly fireAt: { x: number; y: number; z: number }[];
  private readonly lampAt: { x: number; y: number; z: number }[];
  private at(pick: (l: Lamp) => boolean): { x: number; y: number; z: number }[] {
    return this.info.lamps.filter(pick).map((l) => ({ x: l.pos[0], y: l.pos[1], z: l.pos[2] }));
  }

  private container?: { dispose(): void };

  mark(name: string): { p: Vector3; yaw: number } | undefined {
    const m = this.info.marks[name];
    return m && { p: new Vector3(...m.p), yaw: m.yaw };
  }

  /** All marks called `prefix…` */
  marks(prefix: string): { name: string; p: Vector3; yaw: number }[] {
    return Object.entries(this.info.marks).filter(([n]) => n.startsWith(prefix)).map(([name, m]) => ({ name, p: new Vector3(...m.p), yaw: m.yaw }));
  }

  /** The lamps nearest to the player light the place (render/toon.ts); the last of them come and go softly */
  update(dt: number, eye: Vector3): void {
    this.t += dt;
    const all = this.info.lamps.map((l, i) => ({ l, i, d: Math.hypot(l.pos[0] - eye.x, (l.pos[1] - eye.y) * 1.3, l.pos[2] - eye.z) })).sort((a, b) => a.d - b.d);
    const edge = all[NEAR]?.d ?? 1e9;
    Toon.lampCount = Math.min(NEAR, all.length);
    all.forEach(({ l, i, d }, n) => {
      const wave = Math.sin(this.t * 11 + i * 9) * Math.sin(this.t * 27.3 + i);
      // (a tube that is going: mostly on, now and then it stutters)
      const bad = l.flicker > 0.5 ? (Math.sin(this.t * 0.9 + i * 2.1) + Math.sin(this.t * 2.3 + i) > 0.7 ? (wave > 0.1 ? 1 : 0.12) : 1) : 1 - l.flicker * (0.5 + 0.5 * wave);
      const f = l.fire ? (l.level ?? 1) : bad;
      this.beams.level(i, f, d);
      if (n >= NEAR) return;
      const c = Color3.FromHexString(l.color), k = l.power * f * Math.min(1, (edge - d) / 7) * (l.cone ? 4.2 : 1.25);
      Toon.lamps[n * 3]!.set(l.pos[0], l.pos[1], l.pos[2], l.range * (l.cone ? 1.25 : 1.15));
      Toon.lamps[n * 3 + 1]!.set(c.r * c.r * k, c.g * c.g * k, c.b * c.b * k, 0);
      Toon.lamps[n * 3 + 2]!.set(l.cone ? 0.86 : 0, l.cone ? 0.6 : 0, 0, 0);
    });
    this.beams.update(this.t);
    sound.bed('crackle', this.fireAt, 0.9, 9);
    sound.bed('hum', this.lampAt, 0.22, 5.5);
  }

  dispose(): void {
    for (const f of this.fires) f.dispose();
    Toon.lampCount = 0;
    this.beams.dispose();
    this.sky?.mesh.dispose(false, true);
    const list = this.stage.ink?.gbuffer.renderList as AbstractMesh[] | undefined;
    if (list) for (let i = list.length - 1; i >= 0; i--) if (this.meshes.includes(list[i]!)) list.splice(i, 1);
    // (the paints made for them here are not in the file's own list: they have to be let go one by one)
    const paints = new Set(this.meshes.map((m) => m.material));
    this.container?.dispose();
    for (const m of paints) m?.dispose(false, false);
  }
}
