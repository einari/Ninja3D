import { Color3, LoadAssetContainerAsync, Material, Mesh, MeshBuilder, PBRMaterial, StandardMaterial, TransformNode, Vector3, VertexData, type Scene, type ShaderMaterial } from '@babylonjs/core';
import { asset } from '../shared/asset.ts';
import type { Stage } from '../render/stage.ts';
import { BEAM, cone, HALO } from './beams.ts';
import { Figure, type Roster } from './figure.ts';
import type { Who } from './runner.ts';
import { fxMaterial } from './sky.ts';
import { FUNCOM, MATES, MONKEYS } from './team.ts';
import { Aura } from './aura.ts';

export interface Role { id: Who; name: string; text: string; clip: string; glad: string; size: number }
/** Who can be played, floor by floor */
export const FLOORS: { title: string; name: string; cast: Role[] }[] = [
  {
    title: 'The fighters', name: 'the fighters',
    cast: [
      { id: 'ninja', name: 'The ninja', text: 'Long sword, wards off blows, jumps twice, shoots up into the air', clip: 'raise', glad: 'raise', size: 1.85 },
      { id: 'mutant', name: 'The mutant', text: 'Slow and strong: great fists, leaps at them, makes the ground jump', clip: 'stand', glad: 'laugh', size: 2.1 },
      { id: 'sean', name: 'Sean', text: 'Fast, throws his blade, calls a storm', clip: 'idle', glad: 'intro_pose', size: 1.75 },
      { id: 'kid', name: 'The kid', text: 'Does not fight. Runs, faster than anybody after him', clip: 'stand', glad: 'cheer', size: 1.45 },
    ],
  },
  { title: 'The monkeys', name: 'the monkeys', cast: MONKEYS.map((id) => ({ id, name: MATES[id].name, text: MATES[id].text, clip: 'stand', glad: 'cheer', size: 1.72 })) },
  { title: 'FunCom', name: 'FunCom', cast: FUNCOM.map((id) => ({ id, name: MATES[id].name, text: MATES[id].text, clip: 'stand', glad: 'cheer', size: 1.72 })) },
];
export const CAST: Role[] = FLOORS.flatMap((f) => f.cast);
export const floorOf = (id: Who): number => Math.max(0, FLOORS.findIndex((f) => f.cast.some((c) => c.id === id)));

/** Metres from one floor to the next, and from a floor to its lamp */
/** Which way round the triangles of the cone are drawn: those one sees from inside it */
const SIDE = Material.ClockWiseSideOrientation;
const APART = 13, LAMP = 6.4;
/** How far from the middle they stand; how wide the light falls */
const RING = [1.75, 2.75, 1.7], POOL = [6.6, 8.2, 6.6];

/** The plate's colour goes with the angle it is seen at, as in Core (Core3D, render/logo.ts): khaki, green, teal */
const PLATE = `
uniform sampler2D grain; uniform float part; uniform float gain; uniform vec3 eye;
vec3 stops(float x) {
  vec3 c = mix(vec3(.15, .33, .32), vec3(.19, .40, .37), clamp((x - 0.10) / 0.21, 0.0, 1.0));
  c = mix(c, vec3(.28, .52, .34), clamp((x - 0.31) / 0.19, 0.0, 1.0));
  c = mix(c, vec3(.39, .59, .35), clamp((x - 0.50) / 0.17, 0.0, 1.0));
  c = mix(c, vec3(.53, .66, .42), clamp((x - 0.67) / 0.14, 0.0, 1.0));
  c = mix(c, vec3(.65, .71, .48), clamp((x - 0.81) / 0.10, 0.0, 1.0));
  return mix(c, vec3(.745, .757, .541), clamp((x - 0.91) / 0.09, 0.0, 1.0));
}
void main() {
  vec3 n = normalize(vNormal), v = normalize(eye - vPos);
  if (dot(n, v) < 0.0) n = -n;
  float nv = dot(n, v);
  vec3 h = normalize(normalize(vec3(eye.x * 0.8, eye.y + 1.2, eye.z * 0.8) - vPos) + v);
  vec3 c;
  if (part < 0.5) c = mix(stops(nv), vec3(1.0, 0.94, 0.94), pow(max(dot(n, h), 0.0), 300.0) * 0.9);
  else if (part < 1.5) c = mix(vec3(.03, .06, .06), vec3(.17, .37, .36), nv) * pow(texture2D(grain, vUV).r, 0.4545) * 1.18;
  else c = vec3(0.012, 0.026, 0.024) + pow(max(dot(n, h), 0.0), 40.0) * vec3(0.03, 0.055, 0.05) + pow(1.0 - nv, 3.0) * vec3(0.05, 0.12, 0.11);
  gl_FragColor = vec4(lin(c) * gain, 1.0);
}`;

/** The FunCom plaque: its parts keep their own colour, and a gloss runs over them as it turns */
const PLAQUE = `
uniform vec3 base; uniform float gloss; uniform float gain; uniform vec3 eye;
void main() {
  vec3 n = normalize(vNormal), v = normalize(eye - vPos);
  if (dot(n, v) < 0.0) n = -n;
  float nv = dot(n, v);
  vec3 h = normalize(normalize(vec3(eye.x * 0.8, eye.y + 1.2, eye.z * 0.8) - vPos) + v);
  vec3 c = base * (0.55 + 0.45 * nv) + vec3(1.0, 0.97, 0.9) * pow(max(dot(n, h), 0.0), 120.0) * gloss;
  gl_FragColor = vec4(lin(c) * gain, 1.0);
}`;
/** What the parts of the plaque are made of: colour (as drawn), how much it shines */
const PLAQUE_PARTS: Record<string, [string, number]> = {
  fc_board: ['#cfcabc', 0.5], fc_square: ['#1030c8', 0.7], fc_red: ['#ee2a08', 0.7], fc_helmet: ['#fafafa', 0.8], fc_letters: ['#1030c8', 0.7],
};

interface One { fig: Figure; angle: number; glad: number; c: Role; aura?: Aura }
interface Floor { y: number; ring: number; pool: number; root: TransformNode; ones: One[]; light: ShaderMaterial[]; wait?: Promise<void> }

/**
 * Where one chooses: all of them in a circle under a lamp, on a ground without an end that goes over into the dark; and over that another
 * floor just like it, for the monkeys, with their sign turning in the middle.
 */
export class Hall {
  private readonly floors: Floor[];
  /** What turns in the middle of a floor: the DiMaga sign (monkeys), the Funcom plaque */
  private readonly signs: { node: TransformNode; mats: ShaderMaterial[]; floor: number }[] = [];
  /** Where on the circle the camera is, how high they are, on which floor */
  private angle = 0;
  private tall = 1.8;
  private level = 0;
  private rise = 0;
  private ring = RING[0]!;
  private at: Who | null = null;
  private way = 0;
  private t = 0;
  private on = false;

  constructor(readonly stage: Stage, readonly roster: Roster, private who: Who) {
    this.floors = FLOORS.map((_, i) => this.build(i));
    this.level = floorOf(who);
    this.ring = RING[this.level]!;
    this.angle = this.place(who);
  }

  /** (one after the other to the right, so that right on the stick goes to the right-hand neighbour) */
  private place(who: Who): number {
    const l = FLOORS[floorOf(who)]!.cast;
    return (Math.max(0, l.findIndex((c) => c.id === who)) * 2 * Math.PI) / l.length;
  }

  private build(i: number): Floor {
    const { stage } = this, scene = stage.scene, root = new TransformNode(`hall${i}`, scene), y = i * APART, pool = POOL[i]!;
    root.position.y = y;
    const ground = disc(scene, pool);
    ground.parent = root;
    const m = new StandardMaterial('hall', scene);
    m.diffuseColor = Color3.FromHexString(['#7a6c9c', '#6d8a72', '#6a7fae'][i]!);
    m.specularColor = Color3.Black();
    ground.material = m;
    ground.receiveShadows = true;
    ground.isPickable = false;
    // (only the lamp lights it: the light that the people have from the front would show where it ends)
    stage.lampOnly([ground]);
    const light: ShaderMaterial[] = [];
    const mat = (code: string, name: string): ShaderMaterial => {
      const s = fxMaterial(scene, name, code, ['color', 'gain', 'eye'], { blend: 'add', twoSided: true });
      s.setColor3('color', Color3.FromHexString(['#ffe0f4', '#d8ffd8', '#d8e6ff'][i]!));
      light.push(s);
      return s;
    };
    const beam = cone(scene, LAMP, 0.22, pool * 0.62), air = mat(BEAM, 'lampBeam');
    // (only its far side: the near one laid its colour over the people)
    air.backFaceCulling = true;
    air.sideOrientation = SIDE;
    beam.material = air;
    const halo = MeshBuilder.CreatePlane('halo', { size: 3.4 }, scene);
    halo.billboardMode = Mesh.BILLBOARDMODE_ALL;
    halo.material = mat(HALO, 'lampHalo');
    const can = MeshBuilder.CreateCylinder('can', { height: 0.5, diameterTop: 0.26, diameterBottom: 0.52, tessellation: 24 }, scene);
    const iron = new StandardMaterial('hallLamp', scene);
    iron.diffuseColor = Color3.FromHexString('#2a2838');
    iron.specularColor = Color3.Black();
    can.material = iron;
    for (const [n, h] of [[beam, LAMP], [halo, LAMP - 0.05], [can, LAMP + 0.26]] as const) { n.parent = root; n.position.y = h; n.isPickable = false; }
    root.setEnabled(false);
    return { y, ring: RING[i]!, pool, root, ones: [], light };
  }

  /** Its people, one after the other so that the picture does not stand still for long; the chosen one first */
  load(i: number): Promise<void> {
    const f = this.floors[i]!;
    return (f.wait ??= (async () => {
      const cast = FLOORS[i]!.cast, first = cast.findIndex((c) => c.id === this.who);
      const order = cast.map((c, k) => ({ c, k })).sort((a, b) => +(b.k === first) - +(a.k === first));
      const sign = i === 1 ? this.sign() : i === 2 ? this.plaque() : undefined;
      for (const { c, k } of order) {
        const fig = new Figure(await this.roster.load(c.id), `hall:${c.id}`), angle = (k * 2 * Math.PI) / cast.length;
        fig.place(new Vector3(Math.sin(angle) * f.ring, f.y, Math.cos(angle) * f.ring), angle);
        fig.armed(c.id === 'ninja').play(c.clip, { loop: true, from: k * 0.7 });
        fig.update(0);
        this.stage.castShadows(fig.meshes);
        this.stage.lightPeople(fig.meshes);
        this.stage.ink?.add(fig.meshes);
        const aura = id(c) && MATES[c.id as keyof typeof MATES]?.stinks ? new Aura(this.stage.scene, fig.root, 1.7) : undefined;
        fig.root.setEnabled(this.on && this.near(f) > 0);
        f.ones.push({ fig, angle, glad: 0, c, aura });
        await new Promise((r) => setTimeout(r, i ? 40 : 0));
      }
      await sign;
    })());
  }

  /** The DiMaga sign of 1996, in the middle of the monkeys' floor */
  private async sign(): Promise<void> {
    const scene = this.stage.scene, c = await LoadAssetContainerAsync(asset('core3d/logos/dimaga.glb'), scene);
    const grain = c.materials.map((m) => (m instanceof PBRMaterial ? m.albedoTexture : null)).find((x) => x);
    c.addAllToScene();
    const root = new TransformNode('dimaga', scene), mats: ShaderMaterial[] = [];
    this.signs.push({ node: root, mats, floor: 1 });
    root.parent = this.floors[1]!.root;
    root.position.y = 2.36;
    root.scaling.setAll(0.98);
    for (const n of c.rootNodes) (n as TransformNode).parent = root;
    for (const m of c.meshes) {
      if (!m.getTotalVertices()) continue;
      const name = m.material?.name ?? '', part = name.includes('recess') ? 1 : name.includes('letters') ? 2 : 0;
      const s = fxMaterial(scene, `dimaga${part}`, PLATE, ['part', 'gain', 'eye'], { samplers: ['grain'], twoSided: true });
      s.setFloat('part', part);
      if (grain) s.setTexture('grain', grain);
      m.material = s;
      m.isPickable = false;
      mats.push(s);
    }
  }

  /** The Funcom viking helmet of 1994, as a plaque (blender/build_plaque.py), in the middle of their floor */
  private async plaque(): Promise<void> {
    const scene = this.stage.scene, c = await LoadAssetContainerAsync(asset('logos/funcom.glb'), scene);
    c.addAllToScene();
    const root = new TransformNode('funcom', scene), mats: ShaderMaterial[] = [], made = new Map<string, ShaderMaterial>();
    this.signs.push({ node: root, mats, floor: 2 });
    root.parent = this.floors[2]!.root;
    root.position.y = 2.45;
    root.scaling.setAll(0.72);
    for (const n of c.rootNodes) (n as TransformNode).parent = root;
    for (const m of c.meshes) {
      if (!m.getTotalVertices()) continue;
      const name = m.material?.name ?? 'fc_board', [hex, gloss] = PLAQUE_PARTS[name] ?? PLAQUE_PARTS.fc_board!;
      let s = made.get(name);
      if (!s) {
        s = fxMaterial(scene, `funcom_${name}`, PLAQUE, ['base', 'gloss', 'gain', 'eye'], { twoSided: true });
        const k = Color3.FromHexString(hex);
        s.setVector3('base', new Vector3(k.r, k.g, k.b));
        s.setFloat('gloss', gloss);
        made.set(name, s);
        mats.push(s);
      }
      m.material = s;
      m.isPickable = false;
    }
  }

  /** How much of a floor's light one sees from where the camera is: 1 on it, 0 halfway to the next */
  private near(f: Floor): number {
    const k = Math.max(0, 1 - Math.abs(this.rise - f.y) / (APART * 0.62));
    return k * k * (3 - 2 * k);
  }

  private light(): void {
    const s = this.stage;
    // (white on the people, so that they show their own colours: the floor's colour is in its ground and in the cone behind them)
    s.look({ sky: '#07040d', fog: 0.004, key: [-0.45, -0.75, -0.6], keyColor: '#fffaf4', keyPower: 2.1, ambient: '#b2b2b8', ground: '#58585e', ambientPower: 0.8, rimPower: 0, fill: 0.55, castDark: 0.55, exposure: 1.5, bloom: 0.18, near: 0.05, far: 200 });
    s.lamp2.setEnabled(false);
    s.lamp.intensity = 0;
    s.spot.setEnabled(true);
    s.spot.direction.set(0, -1, 0);
    s.spot.angle = 2.2;
    s.spot.exponent = 2;
    s.spot.range = 40;
  }

  show(on: boolean): void {
    this.on = on;
    if (on) { this.rise = this.floors[this.level]!.y; this.light(); }
    else this.stage.spot.setEnabled(false);
    for (const f of this.floors) this.seen(f, on ? this.near(f) : 0);
  }

  private seen(f: Floor, k: number): void {
    f.root.setEnabled(k > 0);
    for (const o of f.ones) { o.fig.show(k > 0); o.aura?.show(k > 0); }
  }

  update(dt: number, who: Who): void {
    const { stage } = this, level = floorOf(who), f = this.floors[level]!;
    this.t += dt;
    this.who = who;
    const now = f.ones.find((o) => o.c.id === who);
    if (level !== this.level) { this.level = level; void this.load(level); }
    if (this.at !== who) {
      // (whoever is chosen shows it)
      if (this.at && now) now.glad = now.c.glad === now.c.clip ? 0 : 2.1;
      this.at = who;
    }
    const to = this.place(who), d = Math.atan2(Math.sin(to - this.angle), Math.cos(to - this.angle));
    this.way += (d * 4.5 - this.way) * Math.min(1, dt * 7);
    this.angle += this.way * dt;
    this.tall += (CAST.find((c) => c.id === who)!.size - this.tall) * Math.min(1, dt * 4);
    this.rise += (f.y - this.rise) * (1 - Math.exp(-dt * 3.4));
    if (Math.abs(f.y - this.rise) < 0.004) this.rise = f.y;
    this.ring += (f.ring - this.ring) * Math.min(1, dt * 3.4);
    // (the light from the front goes round with the camera)
    const s = Math.sin(this.angle), c = Math.cos(this.angle), h = this.tall, y = this.rise;
    const away = Math.min(1, Math.abs(f.y - y) / 4);
    const far = 3.1 + h * 1.85 + (level === 1 ? 0.5 : 0) + Math.min(1.4, Math.abs(d) * 0.9) + away * 1.6;
    stage.key.direction.set(-s * 0.75 + c * 0.42, -0.75, -c * 0.75 - s * 0.42).normalize();
    stage.key.position = stage.key.direction.scale(-60).addInPlaceFromFloats(0, y, 0);
    // (he stands above the lists of the menu)
    stage.shoot(new Vector3(s * (this.ring + far), y + h * 0.62 + 0.55, c * (this.ring + far)), new Vector3(s * (this.ring - 0.95), y + h * 0.12 + (level === 1 ? 0.22 : 0), c * (this.ring - 0.95)), 0.66);
    let best = 0;
    for (const g of this.floors) {
      const k = this.near(g);
      this.seen(g, k);
      if (!k) continue;
      for (const o of g.ones) {
        o.glad -= dt;
        o.fig.play(o.glad > 0 ? o.c.glad : o.c.clip, { loop: true, blend: 0.2 });
        o.fig.update(dt);
        o.aura?.update(dt);
      }
      g.light.forEach((m, i) => { m.setFloat('time', this.t); m.setFloat('gain', k * (i ? 0.7 : 0.42)); m.setVector3('eye', stage.camera.position); });
      if (k > best) {
        best = k;
        stage.spot.position.set(0, g.y + LAMP, 0);
        stage.spot.intensity = 1.35 * k;
      }
    }
    for (const g of this.signs) {
      g.node.rotation.y = this.t * 0.45;
      for (const m of g.mats) { m.setVector3('eye', stage.camera.position); m.setFloat('gain', 0.25 + 0.75 * this.near(this.floors[g.floor]!)); }
    }
  }
}

/** The ground: it gets thinner towards its rim until it is not there, so that nobody sees where it ends */
const id = (c: Role): boolean => c.id in MATES;
function disc(scene: Scene, pool: number): Mesh {
  const m = new Mesh('hallGround', scene), d = new VertexData();
  const pos: number[] = [], nor: number[] = [], col: number[] = [], idx: number[] = [], N = 72, R = 30, far = pool * 1.25;
  for (let j = 0; j <= R; j++) for (let i = 0; i <= N; i++) {
    const a = (i / N) * 2 * Math.PI, r = (j / R) * far, k = Math.max(0, 1 - r / far), s = k * k * (3 - 2 * k);
    pos.push(Math.cos(a) * r, 0, Math.sin(a) * r);
    nor.push(0, 1, 0);
    col.push(1, 1, 1, s);
    if (i < N && j < R) { const q = j * (N + 1) + i; idx.push(q, q + N + 1, q + 1, q + 1, q + N + 1, q + N + 2); }
  }
  Object.assign(d, { positions: pos, normals: nor, colors: col, indices: idx });
  d.applyToMesh(m);
  m.hasVertexAlpha = true;
  m.useVertexColors = true;
  return m;
}
