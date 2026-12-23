import { LoadAssetContainerAsync, Matrix, Quaternion, Vector3, type AbstractMesh, type InstancedMesh, type Mesh } from '@babylonjs/core';
import { asset } from '../shared/asset.ts';
import { toonMeshes } from '../render/toon.ts';
import { COMER, Course, GIFTS, JUMP, KIND, KINDS, LANE, type Gift, type Item, type Lane } from './course.ts';
import { Figure } from './figure.ts';
import type { Game, Hardness } from './game.ts';
import { Place } from './place.ts';
import type { Fighter } from './player.ts';
import { sound } from './sound.ts';
import { MATES, TEAM, type Monkey } from './team.ts';

export type Who = Fighter | 'kid';
export const STREETS = ['chase', 'chase_east'] as const;

/** Who runs after whom */
const each = <T>(f: (id: Monkey) => T): Record<Monkey, T> => Object.fromEntries(TEAM.map((id) => [id, f(id)])) as Record<Monkey, T>;
export const AFTER: Record<Who, string> = { kid: 'mutant', mutant: 'ninja', sean: 'rastaman', ninja: 'sean', ...each(() => 'jan') };
export const NAME: Record<string, string> = { kid: 'The kid', mutant: 'The mutant', ninja: 'The ninja', sean: 'Sean', rastaman: 'Rastaman', jan: 'Jan', ...each((id) => MATES[id].name) };

/** The clips of whoever runs: [name, rate at rest, rate for each m/s] */
interface Legs { run: [string, number, number]; jump: string; slide: string; /** leant back so far, and so much lower, that he fits under what he slides under */ tilt?: number; sink?: number; trip: [string, number]; end: string; glad: string; tall: number; cry: () => string; pitch: number }
const LEGS: Record<Who, Legs> = {
  ...each((id): Legs => ({ run: ['run', 0.6, 0.05], jump: 'hop', slide: 'slide', trip: ['trip', 1], end: 'afraid', glad: 'cheer', tall: 1.7, cry: () => `Sean_Damage${1 + Math.floor(Math.random() * 4)}`, pitch: MATES[id].pitch })),
  kid: { run: ['run', 0.62, 0.045], jump: 'hop', slide: 'slide', trip: ['trip', 1], end: 'cower', glad: 'cheer', tall: 1.4, cry: () => 'Pal_SeanHuh', pitch: 1.35 },
  mutant: { run: ['run', 0.75, 0.055], jump: 'leap', slide: 'slide', tilt: -0.75, sink: 0.12, trip: ['trip', 1], end: 'beaten', glad: 'laugh', tall: 2.1, cry: () => `Rasta_Damage${1 + Math.floor(Math.random() * 2)}`, pitch: 0.9 },
  ninja: { run: ['charge', 0.55, 0.06], jump: 'tuck', slide: 'slide', tilt: -0.35, sink: 0.34, trip: ['trip', 1], end: 'crouch', glad: 'raise', tall: 1.85, cry: () => 'punch', pitch: 0.8 },
  sean: { run: ['run', 0.5, 0.055], jump: 'airborne', slide: 'skid', tilt: -0.8, sink: 0.3, trip: ['hurt', 0.6], end: 'crouch', glad: 'intro_pose', tall: 1.8, cry: () => `Sean_Damage${1 + Math.floor(Math.random() * 4)}`, pitch: 1 },
};
/** Whoever comes after: how he runs, how he reaches out when he is close, how he takes what is in his way, how he is glad */
const HUNT: Record<string, { run: [string, number, number]; near: string; over: string; smash: boolean; glad: string; call: string; pitch: number }> = {
  mutant: { run: ['run', 0.6, 0.05], near: 'reach', over: 'leap', smash: true, glad: 'laugh', call: 'Rasta_Laugh', pitch: 0.8 },
  ninja: { run: ['rush', 0.6, 0.055], near: 'charge', over: 'tuck', smash: false, glad: 'raise', call: 'Weapon_Flair', pitch: 0.8 },
  jan: { run: ['run', 0.6, 0.05], near: 'run', over: 'hop', smash: false, glad: 'laugh', call: 'Rasta_ComeOn', pitch: 1.25 },
  rastaman: { run: ['walk', 1.1, 0.06], near: 'walk', over: 'jump', smash: true, glad: 'laugh', call: 'Rasta_ComeOn', pitch: 1 },
  sean: { run: ['run', 0.5, 0.055], near: 'run', over: 'airborne', smash: false, glad: 'intro_pose', call: 'Weapon_Flair', pitch: 1 },
};

/** Metres of the lead: at the start, when he is shaken off, after that; what every slip costs */
export const LEAD = { start: 8, away: 40, again: 15, trip: 5, wall: 8, bump: 1.8, jump: 0.7, slide: 0.5, disc: 0.05 };
const HARD: Record<Hardness, { gain: number; speed: number; cost: number }> = { easy: { gain: 0.8, speed: 0.88, cost: 0.75 }, normal: { gain: 0.6, speed: 1, cost: 1 }, hard: { gain: 0.45, speed: 1.12, cost: 1.12 } };
const LASTS: Record<Gift, number> = { magnet: 10, shoes: 10, lid: 30, star: 12 };

interface Live extends Item { meshes: InstancedMesh[]; root: Vector3; half: number; taken: boolean; hit: boolean; spin: number; fly: Vector3 | null; t: number; near: boolean }

/** The chase: three lanes, straight on, whoever one is with somebody behind him. Its own little game beside the fights. */
export class Runner {
  place!: Place;
  who: Who = 'kid';
  by = 'mutant';
  hard: Hardness = 'normal';
  me!: Figure;
  him!: Figure;
  course!: Course;
  items: Live[] = [];
  state: 'run' | 'caught' | 'over' = 'run';
  t = 0;
  x = 0;
  y = 0;
  z = 0;
  vy = 0;
  v = 9;
  lane: Lane = 0;
  gap = LEAD.start;
  discs = 0;
  points = 0;
  /** How often he has been shaken off; everything counts once more for each */
  stage = 1;
  readonly gifts: Record<Gift, number> = { magnet: 0, shoes: 0, lid: 0, star: 0 };
  slideT = -1;
  tripT = -1;
  onOver?: () => void;
  private from: Lane = 0;
  private air = false;
  private want = '';
  private wantT = 0;
  private debt = 0;
  private safeT = 0;
  private lostT = -1;
  private endT = 0;
  private calledT = 0;
  private stepT = 0;
  private hisStep = 0;
  private streak = 0;
  private streakT = 0;
  private himY = 0;
  private himV = 0;
  private himZ = 0;
  private readonly trail: { x: number; y: number; z: number }[] = [];
  private angle = Math.PI;
  private camZ = 0;
  private camY = 0;
  private back = 5;
  private aside = 0;
  private readonly made = new Map<string, Mesh[]>();
  private readonly spare = new Map<string, InstancedMesh[][]>();
  private loading?: Promise<void>;

  constructor(readonly game: Game) {}

  get on(): boolean {
    return !!this.place;
  }

  get score(): number {
    return Math.floor(this.points);
  }

  get times(): number {
    return this.stage * (this.gifts.star > 0 ? 2 : 1);
  }

  /** What stands in the way, each once: what is seen are copies */
  private async setup(): Promise<void> {
    const scene = this.game.stage.scene;
    const c = await LoadAssetContainerAsync(asset('levels/hurdles.glb'), scene);
    toonMeshes(c.meshes, scene, (n) => ({ unlit: n.startsWith('unlit_') }));
    c.addAllToScene();
    for (const m of c.meshes as Mesh[]) {
      const cell = /@(-?\d+)_/.exec(m.name);
      if (!cell || !m.getTotalVertices() || /^collide/.test(m.name)) { m.isVisible = false; continue; }
      const i = +cell[1]!, k = KINDS[i];
      if (!k) continue;
      const w = m.computeWorldMatrix(true).multiply(Matrix.Translation(-(30 * i + 15), 0, 15));
      m.parent = null;
      m.position.setAll(0);
      m.rotationQuaternion = null;
      m.rotation.setAll(0);
      m.scaling.setAll(1);
      m.bakeTransformIntoVertices(w);
      m.refreshBoundingInfo();                    // (else its copies are thought to be where it stood in the file, and left out of the picture)
      m.isVisible = false;
      m.isPickable = false;
      m.receiveShadows = true;
      this.made.set(k.id, [...(this.made.get(k.id) ?? []), m]);
    }
  }

  async load(id: string, who: Who, hard: Hardness, progress: (k: number, what: string) => void): Promise<void> {
    const g = this.game, stage = g.stage;
    g.clear();
    this.clear();
    progress(0.05, 'the street');
    this.place = await Place.load(stage, id, true);
    stage.camera.maxZ = 420;
    const key = stage.key;
    key.autoUpdateExtends = false;
    key.autoCalcShadowZBounds = false;
    [key.orthoLeft, key.orthoRight, key.orthoTop, key.orthoBottom] = [-30, 30, 30, -30];
    key.shadowMinZ = 1;
    key.shadowMaxZ = 160;
    stage.castShadows(this.place.meshes.filter((m) => !/^(unlit_|far_)|soft|haze|glow/.test(m.material?.name ?? '')));
    progress(0.4, 'what stands in the way');
    await (this.loading ??= this.setup());
    Object.assign(this, { who, by: AFTER[who], hard });
    progress(0.6, 'the two of them');
    const [a, b] = await Promise.all([g.roster.load(who), g.roster.load(this.by)]);
    this.me = new Figure(a, 'runner');
    this.him = new Figure(b, 'hunter').armed(this.by === 'ninja');
    for (const f of [this.me, this.him]) {
      stage.castShadows(f.meshes);
      stage.lightPeople(f.meshes);
      stage.ink?.add(f.meshes);
    }
    progress(0.8, 'the first stretch');
    this.reset();
    // (each kind drawn once before the curtain goes up)
    const all = KINDS.map((k, i) => this.put({ kind: k.id, x: 12 + i * 1.5, lane: ((i % 3) - 1) as Lane, y: 1 }));
    for (const k of ['spark', 'dust', 'heal', 'magic', 'smoke']) g.fx.burst(k, new Vector3(8, 1, 0), Vector3.UpReadOnly, 0.05);
    this.step(0.016);
    await stage.scene.whenReadyAsync();
    for (let i = 0; i < 3; i++) { this.step(0.016); stage.present(); await new Promise((r) => setTimeout(r, 10)); }
    for (const l of all) this.away(l);
    this.items = this.items.filter((l) => !all.includes(l));
    g.fx.clear();
    this.reset();
    this.step(0.016);
    progress(1, 'ready');
  }

  /** From the start again, on the same street */
  reset(seed?: number): void {
    for (const l of this.items) this.away(l);
    this.items = [];
    let s = seed ?? 0;
    this.course = new Course(seed === undefined ? Math.random : () => { s = (s * 16807 + 11) % 2147483647; return s / 2147483647; });
    Object.assign(this, { state: 'run', t: 0, x: 0, y: 0, z: 0, vy: 0, lane: 0, from: 0, gap: LEAD.start, discs: 0, points: 0, stage: 1, slideT: -1, tripT: -1, air: false, want: '', debt: 0, safeT: 0, lostT: -1, endT: 0, calledT: 0, angle: Math.PI, camZ: 0, camY: 0, himY: 0, himV: 0, himZ: 0 });
    for (const k of GIFTS) this.gifts[k] = 0;
    this.trail.length = 0;
    this.him.show(true);
    this.me.play(LEGS[this.who].run[0], { loop: true, blend: 0 });
    this.game.input.taps.length = 0;
    this.place.ahead(0);
  }

  clear(): void {
    if (!this.on) return;
    const g = this.game;
    for (const l of this.items) this.away(l);
    this.items = [];
    for (const f of [this.me, this.him]) { g.forget(f.meshes); f.dispose(); }
    g.forget(this.place.meshes);
    this.place.dispose();
    this.place = undefined!;
    g.fx.clear();
  }

  // ---------------------------------------------------------------- what stands there

  private put(it: Item): Live {
    const stage = this.game.stage, k = KIND[it.kind]!;
    let meshes = this.spare.get(it.kind)?.pop();
    if (!meshes) {
      meshes = (this.made.get(it.kind) ?? []).map((m) => {
        const i = m.createInstance(`way:${it.kind}`);
        i.isPickable = false;
        i.rotationQuaternion = Quaternion.Identity();
        return i;
      });
      if (k.way !== 'disc') stage.castShadows(meshes as unknown as AbstractMesh[]);
      stage.ink?.add(meshes as unknown as AbstractMesh[]);
    }
    const l: Live = { ...it, meshes, root: new Vector3(it.x, k.way === 'disc' || k.way === 'gift' ? it.y : 0, it.lane * LANE), half: k.half, taken: false, hit: false, spin: 0, fly: null, t: 0, near: false };
    if (k.way === 'comer') l.root.x = it.x + (COMER.speed * COMER.from) / this.v;
    for (const m of meshes) { m.setEnabled(true); m.position.copyFrom(l.root); m.rotationQuaternion!.copyFromFloats(0, 0, 0, 1); m.scaling.setAll(k.way === 'disc' ? 1.3 : k.way === 'gift' ? 1.45 : 1); }
    this.items.push(l);
    return l;
  }

  private away(l: Live): void {
    for (const m of l.meshes) m.setEnabled(false);
    const s = this.spare.get(l.kind) ?? [];
    s.push(l.meshes);
    this.spare.set(l.kind, s);
  }

  /** It flies out of the way in a cloud of dust */
  private smash(l: Live, side: number, hard = 1): void {
    if (l.fly) return;
    l.fly = new Vector3(6 + Math.random() * 4, 4 + 3 * hard, side * (3 + Math.random() * 3));
    l.hit = true;
    l.t = 0;
    const at = l.root.add(new Vector3(0, 0.6, 0));
    this.game.fx.burst('dust', at, Vector3.UpReadOnly, 1.3);
    this.game.fx.burst('spark', at);
    sound.play(/drums|scaffold|washing|comer|van|saloon|long/.test(l.kind) ? `Metal_Impact${1 + Math.floor(Math.random() * 2)}` : l.kind === 'tyres' ? 'Wheel_Bounce' : 'Porch_Break', { at, volume: 1 });
  }

  /** How high the ground is under (x, z) for one whose feet are at `y`: the street, a ramp, the top of a long one */
  ground(x: number, z: number, y: number): number {
    let h = 0;
    for (const l of this.items) {
      const k = KIND[l.kind]!;
      if (!k.top || l.fly || Math.abs(z - l.root.z) > 1.15) continue;
      const d = x - l.root.x;
      if (Math.abs(d) > k.half + 0.1) continue;
      const top = k.way === 'ramp' ? k.hi * Math.min(1, Math.max(0, (d + k.half) / (2 * k.half))) : k.hi;
      if (y >= top - 0.45 && top > h) h = top;
    }
    return h;
  }

  // ---------------------------------------------------------------- a step

  step(real: number): void {
    const dt = Math.min(0.05, real), g = this.game;
    this.t += dt;
    if (this.state === 'run') this.run(dt);
    else this.end(dt);
    this.things(dt);
    this.hunt(dt);
    g.fx.update(dt);
    const at = new Vector3(this.x, this.y, this.z);
    this.look(dt);
    this.place.ahead(this.x);
    this.place.update(dt, at.add(new Vector3(9, 1.5, 0)));
    const r = this.angle > 1.6 ? -1 : 1;
    sound.ear = { x: at.x, y: at.y + 1.5, z: at.z, rx: 0, rz: r };
    const key = g.stage.key, tex = (60 / 2048) * 8;
    key.position.copyFrom(new Vector3(Math.round((this.x + 14) / tex) * tex, 0, 0).subtract(key.direction.scale(70)));
  }

  private act(): void {
    const taps = this.game.input.taps;
    while (taps.length) {
      const w = taps.shift()!;
      if (w === 'left' || w === 'right') this.shift(w === 'left' ? -1 : 1);
      else { this.want = w; this.wantT = 0.22; }
    }
    if (this.want === 'up' && !this.air) {
      const s = this.gifts.shoes > 0, high = s ? JUMP.highShoes : JUMP.high, time = s ? JUMP.timeShoes : JUMP.time;
      this.vy = (4 * high) / time;
      this.fall = (8 * high) / time ** 2;
      this.air = true;
      this.slideT = -1;
      this.want = '';
      this.debt += LEAD.jump * HARD[this.hard].cost;
      sound.play(s ? 'Pal_TakeOff1' : this.who === 'mutant' ? 'Rasta_Jump' : 'Sean_Jump', { volume: 0.5, rate: LEGS[this.who].pitch });
    } else if (this.want === 'down') {
      if (this.air) this.vy = Math.min(this.vy, -13);                        // (down out of the air at once, and rolling on)
      else if (this.slideT < 0) {
        this.slideT = 0;
        this.want = '';
        this.debt += LEAD.slide * HARD[this.hard].cost;
        sound.play('SwooshOut', { volume: 0.4, rate: 1.2 });
      }
    }
  }
  private fall = 28;

  private shift(d: number): void {
    const to = Math.max(-1, Math.min(1, this.lane + d)) as Lane;
    if (to === this.lane) return;
    this.from = this.lane;
    this.lane = to;
    sound.play('swish', { volume: 0.35, rate: 1.5 });
  }

  private run(dt: number): void {
    const H = HARD[this.hard], g = this.game, way = Math.min(1, this.x / 1700);
    this.v = (9.5 + 6.5 * way) * H.speed;
    this.wantT -= dt;
    if (this.wantT < 0 && !(this.want === 'down' && this.air)) this.want = '';
    this.act();
    // --- on he goes: slower for a moment after a knock
    this.tripT = this.tripT >= 0 && this.tripT < 0.85 ? this.tripT + dt : -1;
    this.safeT -= dt;
    const pace = this.tripT >= 0 ? 0.55 + 0.45 * (this.tripT / 0.85) : 1;
    const x0 = this.x, z0 = this.z;
    this.x += this.v * pace * dt;
    const dz = this.lane * LANE - this.z;
    this.z += Math.sign(dz) * Math.min(Math.abs(dz), 11.5 * dt * Math.max(1, this.v / 13));
    if (this.slideT >= 0 && (this.slideT += dt) > 0.62) this.slideT = -1;
    // --- up and down
    if (this.air) { this.vy -= this.fall * dt; this.y += this.vy * dt; }
    const h = this.ground(this.x, this.z, this.y);
    if (this.air ? this.vy <= 0 && this.y <= h : this.y <= h + 0.35) {
      if (this.air) { sound.play(this.who === 'mutant' ? 'thud' : 'Sean_Land', { volume: 0.45 }); g.fx.burst('dust', new Vector3(this.x, h + 0.05, this.z), Vector3.UpReadOnly, 0.4); }
      this.air = false;
      this.y = h;
      this.vy = 0;
    } else if (!this.air) { this.air = true; this.vy = 0; this.fall = 28; }     // (off the end of a long one)
    this.meet(x0, z0);
    // --- the lead
    const pay = Math.min(this.debt, 6.5 * dt);
    this.debt -= pay;
    if (this.lostT < 0) {
      this.gap += H.gain * dt * (this.tripT >= 0 ? 0 : 1) * 0.9 ** (this.stage - 1) - pay;
      if (this.gap >= LEAD.away) {
        this.lostT = 0;
        this.points += 1000 * this.stage;
        this.stage++;
        this.debt = 0;
        g.say('SHAKEN OFF', true);
        sound.play('SelectionComplete');
      } else if (this.gap < 1.1) return this.caught();
    } else if ((this.lostT += dt) > 5) {
      this.lostT = -1;
      this.gap = LEAD.again;
      this.debt = 0;
      g.say(`${NAME[this.by]!.toUpperCase()} IS BACK`);
      sound.play(HUNT[this.by]!.call, { rate: HUNT[this.by]!.pitch });
    }
    if ((this.calledT -= dt) < 0 && this.gap < 4 && this.lostT < 0) {
      this.calledT = 7;
      sound.play(HUNT[this.by]!.call, { volume: 0.9, rate: HUNT[this.by]!.pitch, at: { x: this.x - this.gap, y: 1, z: this.z } });
      g.input.rumble(0.5, 0.2, 180);
    }
    this.points += (this.x - x0) * this.times;
    for (const k of GIFTS) this.gifts[k] = Math.max(0, this.gifts[k] - dt);
    this.streakT -= dt;
    if (this.streakT < 0) this.streak = 0;
    // --- how it looks
    const L = LEGS[this.who];
    const [clip, rate, loop] = this.tripT >= 0 ? [L.trip[0], L.trip[1], false] as const : this.slideT >= 0 ? [L.slide, 1, true] as const : this.air ? [L.jump, 1, true] as const : [L.run[0], L.run[1] + L.run[2] * this.v, true] as const;
    this.me.play(clip, { rate, loop, blend: clip === L.run[0] ? 0.12 : 0.07 });
    this.me.position.set(this.x, this.y, this.z);
    this.me.turn(Math.PI / 2 - Math.max(-0.5, Math.min(0.5, dz * 0.3)));
    // (leant over quickly, and up again at the end)
    const low = this.slideT < 0 ? 0 : Math.min(1, this.slideT / 0.09, Math.max(0, 0.62 - this.slideT) / 0.12);
    if (low && L.sink) this.me.position.y -= L.sink * low;
    if (low && L.tilt) this.me.root.rotationQuaternion!.multiplyInPlace(Quaternion.RotationAxis(new Vector3(1, 0, 0), L.tilt * low));
    this.me.update(dt);
    if (!this.air && this.slideT < 0 && (this.stepT -= dt * rate) < 0) {
      this.stepT = 0.23;
      sound.play(this.who === 'mutant' ? 'thud' : 'step', { volume: this.who === 'mutant' ? 0.3 : 0.6, rate: L.pitch, vary: 0.3 });
    }
  }

  /** What he runs into, and what he picks up */
  private meet(x0: number, z0: number): void {
    const g = this.game, tall = this.slideT >= 0 ? 0.85 : 1.5;
    for (const l of this.items) {
      const k = KIND[l.kind]!, dx = this.x - l.root.x, dz = this.z - l.root.z;
      if (k.way === 'disc' || k.way === 'gift') {
        if (l.taken) continue;
        const far = this.gifts.magnet > 0 && k.way === 'disc' && l.root.x - this.x < 9 && dx < 2;
        if (far) l.near = true;
        const c = this.y + tall * 0.55;
        if (dx > -0.8 && x0 - l.root.x < 0.8 && Math.abs(dz) < 0.95 && l.root.y - c < 1.05 && c - l.root.y < 1.0) this.take(l);
        continue;
      }
      if (l.hit || l.fly || Math.abs(dz) > 1.12 || Math.abs(dx) > k.half + 0.3) continue;
      if (k.way === 'ramp') {
        const top = k.hi * Math.min(1, Math.max(0, (dx + k.half) / (2 * k.half)));
        if (this.y >= top - 0.6) continue;
      } else if (this.y >= k.hi - (k.top ? 0.45 : 0.14) || this.y + tall < k.lo) continue;
      if (this.safeT > 0 && k.way !== 'block' && k.way !== 'ramp') { this.smash(l, dz >= 0 ? -1 : 1); continue; }
      // from the side: he only bumps against it, and is back where he came from
      if (Math.abs(z0 - l.root.z) > 1.12 && Math.abs(x0 - l.root.x) < k.half + 0.2 && (k.way === 'block' || k.way === 'ramp')) {
        [this.lane, this.from] = [this.from, this.lane];
        this.z = z0;
        this.debt += LEAD.bump * HARD[this.hard].cost;
        this.shaken(0.3);
        sound.play('Metal_Impact1', { volume: 0.6 });
        continue;
      }
      if (this.gifts.lid > 0) {
        this.gifts.lid = 0;
        this.safeT = 1;
        this.smash(l, dz >= 0 ? -1 : 1, 1.5);
        g.fx.ring(new Vector3(this.x, this.y + 0.8, this.z), 3, '#60b0ff');
        sound.play('clang', { volume: 1.2 });
        g.say('THE LID TOOK IT');
        this.shaken(0.5);
        continue;
      }
      l.hit = true;
      this.slideT = -1;
      this.tripT = 0;
      this.safeT = 1.1;
      this.streak = 0;
      sound.play(LEGS[this.who].cry(), { rate: LEGS[this.who].pitch, volume: 0.9 });
      if (k.way === 'low' || k.way === 'high') {
        this.debt += LEAD.trip * HARD[this.hard].cost;
        this.smash(l, Math.random() < 0.5 ? -1 : 1, 0.6);
        this.shaken(0.6);
      } else {
        // head on: thrown back, and round it on whichever side is free
        this.debt += LEAD.wall * HARD[this.hard].cost;
        this.x = l.root.x - k.half - 0.45;
        const free = ([this.lane - 1, this.lane + 1] as Lane[]).filter((q) => Math.abs(q) < 2).sort((a, b) => this.shut(a) - this.shut(b));
        this.from = this.lane;
        this.lane = free[0]!;
        this.shaken(1);
        g.fx.burst('dust', new Vector3(this.x, 1, this.z));
        sound.play('General_Crash', { volume: 0.9 });
      }
    }
  }

  /** How much stands in that lane beside him */
  private shut(q: Lane): number {
    return this.items.filter((l) => l.lane === q && !l.fly && !/disc|gift/.test(KIND[l.kind]!.way) && l.root.x + l.half > this.x - 1 && l.root.x - l.half < this.x + 7).reduce((n, l) => n + (KIND[l.kind]!.top ? 3 : 1), 0);
  }

  private shaken(k: number): void {
    const g = this.game;
    g.fx.shake = Math.max(g.fx.shake, k * 0.6);
    g.input.rumble(k, k * 0.6, 120 + 160 * k);
  }

  private take(l: Live): void {
    const g = this.game;
    l.taken = true;
    for (const m of l.meshes) m.setEnabled(false);
    if (l.kind === 'disc') {
      this.discs++;
      this.points += 10 * this.times;
      if (this.lostT < 0) this.gap += LEAD.disc;
      this.streak = Math.min(14, this.streak + 1);
      this.streakT = 1.1;
      sound.play('ring', { volume: 0.32, rate: 0.8 + this.streak * 0.045, vary: 0 });
      g.fx.burst('spark', l.root, new Vector3(1.5, 0.6, 0), 0.25);
      return;
    }
    const k = l.kind as Gift;
    this.gifts[k] = LASTS[k];
    this.points += 100 * this.times;
    g.fx.burst('heal', l.root);
    sound.play('Pickup_Health');
    g.say({ magnet: 'MAGNET', shoes: 'SPRING SHOES', lid: 'DUSTBIN LID', star: 'POINTS TWICE' }[k]);
  }

  private caught(): void {
    const g = this.game;
    this.state = 'caught';
    this.endT = 0;
    this.gap = 1.1;
    this.shaken(0.8);
    this.me.play(LEGS[this.who].trip[0], { loop: false, blend: 0.08, rate: LEGS[this.who].trip[1] });
    sound.play(LEGS[this.who].cry(), { rate: LEGS[this.who].pitch });
    sound.play(HUNT[this.by]!.call, { rate: HUNT[this.by]!.pitch });
    g.say('CAUGHT', true);
  }

  /** He has him: both come to a stand */
  private end(dt: number): void {
    this.endT += dt;
    const go = Math.max(0, 1 - this.endT / 0.75);
    this.x += this.v * 0.6 * go * dt;
    this.y = Math.max(this.ground(this.x, this.z, this.y), this.y - 9 * dt);
    this.gap += (1.5 - this.gap) * Math.min(1, dt * 3);
    if (this.endT > 0.7) this.me.play(LEGS[this.who].end, { loop: true, blend: 0.25 });
    // (he turns round to look at who has caught him)
    this.me.position.set(this.x, this.y, this.z);
    this.me.turn(Math.PI / 2 - Math.min(1, Math.max(0, (this.endT - 0.7) * 1.6)) * Math.PI);
    this.me.update(dt);
    if (this.state === 'caught' && this.endT > 3.2) { this.state = 'over'; this.onOver?.(); }
  }

  /** What comes, what lies behind, what turns and flies */
  private things(dt: number): void {
    if (this.state === 'run') while (this.course.x < this.x + 135) for (const it of this.course.next(this.v, Math.min(1, this.course.x / 1900))) this.put(it);
    const last = Math.min(this.x - 12, this.x - Math.min(this.gap, 40) - 8);
    const q = new Quaternion();
    for (const l of this.items) {
      const w = KIND[l.kind]!.way;
      if (l.fly) {
        l.t += dt;
        l.fly.y -= 16 * dt;
        l.root.addInPlace(l.fly.scale(dt));
        const s = Math.max(0, 1 - Math.max(0, l.t - 0.5) * 2);
        for (const m of l.meshes) { m.position.copyFrom(l.root); m.rotationQuaternion!.multiplyInPlace(Quaternion.RotationAxis(new Vector3(0.6, 0.3, -0.8).normalize(), 7 * dt)); m.scaling.setAll(s); }
        if (s <= 0) l.root.x = -1e6;
        continue;
      }
      if (w === 'disc' || w === 'gift') {
        if (l.taken) continue;
        if (l.near && this.state === 'run') l.root.addInPlace(new Vector3(this.x + 0.6, this.y + 0.9, this.z).subtract(l.root).scale(Math.min(1, dt * 11)));
        const y = l.root.y + Math.sin(this.t * 3 + l.x * 0.5) * 0.05;
        Quaternion.RotationAxisToRef(Vector3.UpReadOnly, this.t * 3.2 + l.x * 0.22, q);
        for (const m of l.meshes) { m.position.set(l.root.x, y, l.root.z); q.multiplyToRef(DISC[w === 'disc' ? 0 : 1]!, m.rotationQuaternion!); }
      } else if (w === 'comer' && !l.hit) {
        if (l.x - this.x > COMER.from) continue;
        if (!l.near) { l.near = true; l.root.x = l.x + (COMER.speed * (l.x - this.x)) / this.v; sound.play('Floater_Engine', { volume: 0.5, at: l.root }); }
        l.root.x -= COMER.speed * dt;
        for (const m of l.meshes) m.position.copyFrom(l.root);
      }
    }
    if (this.items.some((l) => l.root.x + l.half < last || l.taken)) {
      const gone = (l: Live): boolean => l.taken || l.root.x + l.half < last;
      for (const l of this.items) if (gone(l)) this.away(l);
      this.items = this.items.filter((l) => !gone(l));
    }
  }

  /** Whoever comes after: along the way the runner took, over or through what still stands there */
  private hunt(dt: number): void {
    const h = HUNT[this.by]!, him = this.him, x = this.x - this.gap;
    const tr = this.trail;
    if (!tr.length || this.x - tr[tr.length - 1]!.x > 0.3) tr.push({ x: this.x, y: this.air ? this.ground(this.x, this.z, this.y) : this.y, z: this.z });
    while (tr.length > 2 && tr[1]!.x < x) tr.shift();
    const p = tr[0]!, seen = this.lostT < 0 || this.lostT < 1;
    him.show(seen);
    if (!seen) return;
    const to = p.x <= x + 1 ? p : { y: 0, z: 0 };
    this.himZ += (to.z - this.himZ) * Math.min(1, dt * 12);
    // what is in his way
    for (const l of this.items) {
      const w = KIND[l.kind]!.way;
      if ((w !== 'low' && w !== 'high') || l.fly || Math.abs(l.root.z - this.himZ) > 1.1) continue;
      const d = l.root.x - x;
      if (h.smash || w === 'high' ? d < 0.9 && d > -0.6 : false) this.smash(l, Math.random() < 0.5 ? -1 : 1, 1.4);
      else if (!h.smash && w === 'low' && d > 0 && d < this.v * 0.26 && this.himV === 0 && this.himY <= to.y + 0.05) this.himV = 8;
    }
    if (this.himV || this.himY > to.y + 0.01) { this.himV -= 27 * dt; this.himY += this.himV * dt; }
    if (this.himY <= to.y) { this.himY += (to.y - this.himY) * Math.min(1, dt * 14); if (this.himV < 0) this.himV = 0; }
    const up = this.himV !== 0 && this.himY > to.y + 0.15;
    const stand = this.state !== 'run' && this.endT > 0.75;
    const [clip, rate] = stand ? [h.glad, 1] : up ? [h.over, 1] : this.gap < 3.2 ? [h.near, h.run[1] + h.run[2] * this.v] : [h.run[0], h.run[1] + h.run[2] * this.v];
    him.play(clip, { rate, loop: true, blend: 0.14 });
    him.position.set(x, Math.max(0, this.himY), this.himZ);
    him.turn(Math.PI / 2);
    him.update(dt);
    if (!stand && !up && (this.hisStep -= dt) < 0) {
      this.hisStep = 0.27;
      sound.play(h.smash ? 'thud' : 'step', { at: { x, y: 0, z: this.himZ }, volume: h.smash ? 0.9 : 0.8, vary: 0.2 });
    }
  }

  // ---------------------------------------------------------------- the camera

  /** Behind him, a little above; at the start and at the end from in front, so that one sees who is after him. It never rolls. */
  private look(dt: number): void {
    const g = this.game, stage = g.stage, L = LEGS[this.who], k = Math.sqrt(L.tall / 1.8);
    const back = (g.input.held.has('behind') || g.input.held.has('second')) && this.state === 'run';
    const start = this.t < 2.6 && this.state === 'run';
    const want = this.state !== 'run' ? 1.85 : start ? Math.PI * 0.94 : 0;
    this.angle += (want - this.angle) * (1 - Math.exp(-dt * (this.state !== 'run' ? 2.6 : 3.4)));
    const a = back ? Math.PI * 0.96 : this.angle;
    // he is close: farther back, so that both are in the picture
    const close = Math.max(0, Math.min(1, (6 - this.gap) / 3)) * (this.lostT < 0 ? 1 : 0);
    const far = (this.state !== 'run' ? 5.8 : start || back ? 4.4 : 4.7 + 2.9 * close) * k;
    this.back += (far - this.back) * Math.min(1, dt * 2.6);
    // (and to the side of the two, or he would stand before the one one is)
    this.aside += ((this.z > 0.5 ? -1 : 1) * (this.by === 'mutant' ? 2.9 : 2) * close * (this.state === 'run' ? 1 : 0) - this.aside) * Math.min(1, dt * 2.6);
    this.camZ += (this.z * 0.78 - this.camZ) * Math.min(1, dt * 9);
    const floor = this.ground(this.x, this.z, this.y);
    this.camY += (floor - this.camY) * Math.min(1, dt * 5);
    const c = Math.cos(a), s = Math.sin(a), front = (1 - c) / 2;
    const high = (2.75 + 1.25 * close) * k * (1 - front) + 1.5 * k * front;
    const sh = g.fx.shake * g.tremble * 0.10;
    const pos = new Vector3(this.x - c * this.back, this.camY + high + Math.sin(this.t * 47) * sh, this.camZ + this.aside * (1 - front) + s * this.back * 0.8);
    const at = new Vector3(this.x + 5.5 * (1 - front) - 1.2 * front - (this.state !== 'run' ? 0.5 : 0) * Math.min(1, this.endT), this.camY + 0.95 * k + 0.15, this.camZ + (this.z - this.camZ) * front * 0.6);
    stage.shoot(pos, at, g.fov * (1 - 0.18 * front));
  }
}

/** A disc stands up and shows its face; a gift stands as it was made, its face to him */
const DISC = [Quaternion.RotationAxis(new Vector3(0, 0, 1), Math.PI / 2), Quaternion.Identity()];
