import { Color3, Constants, Mesh, MeshBuilder, StandardMaterial, TransformNode, Vector3, type AbstractMesh } from '@babylonjs/core';
import type { Stage } from '../render/stage.ts';
import { Hero } from './hero.ts';
import { Figure, type Roster } from './figure.ts';
import { Foe, FOES } from './foes.ts';
import { Fx } from './fx.ts';
import type { Hud } from './hud.ts';
import type { Input } from './input.ts';
import { Pieces } from './pieces.ts';
import { Place } from './place.ts';
import { Player, type Fighter } from './player.ts';
import { sound } from './sound.ts';
import { isMonkey, MATES } from './team.ts';
import { Things } from './things.ts';
import { isToy, makeToy, TOYS } from './toys.ts';

export type Hardness = 'easy' | 'normal' | 'hard';

/** Where Jan stands instead of a Manolo */
const JAN = /^(alleys_foe_manolo_(3|6|14)|eastcity_foe_manolo_(3|7|10)|rooftops_foe_manolo_(3|8|11)|swamp_foe_manolo_(3|7|11))$/;

/** Something thrown: meat, a wheel, a blade, or what the monkeys and Jan have about them (toys.ts) */
export class Shot {
  readonly m: TransformNode;
  readonly v = new Vector3();
  t = 0;
  mine = false;
  dead = false;
  private readonly hits = new Set<Foe>();
  returning = false;

  constructor(readonly game: Game, readonly what: string, m: TransformNode, at: Vector3, readonly damage: number, readonly by: Foe | null, readonly charged = false) {
    this.m = m;
    m.position.copyFrom(at);
    m.setEnabled(true);
  }

  /** Struck back by the ninja's sword */
  back(look: Vector3): void {
    this.mine = true;
    const s = Math.max(16, this.v.length() * 1.4);
    this.v.copyFrom(look).scaleInPlace(s);
    if (this.by?.alive) this.v.copyFrom(this.by.chest.subtract(this.m.position).normalize().scale(s));
    this.t = 0;
  }

  update(dt: number): void {
    const g = this.game, p = g.player, m = this.m;
    this.t += dt;
    const boom = this.what === 'cucumber';
    const own = this.what === 'own' || boom;
    if (own) {
      if (!this.returning) {
        this.v.scaleInPlace(Math.exp(-dt * 1.5));
        // (a boomerang goes out in a curve, to his left)
        if (boom) { const a = dt * 1.5, c = Math.cos(a), s = Math.sin(a); this.v.set(this.v.x * c + this.v.z * s, this.v.y, -this.v.x * s + this.v.z * c); }
        if (this.t > (this.charged ? 0.95 : 0.7)) this.turn();
      } else {
        const d = p.eye.add(p.right.scale(0.3)).add(new Vector3(0, -0.3, 0)).subtract(m.position);
        const l = d.length();
        if (l < 0.9 || this.t > 4) { this.dead = true; if (boom) p.caughtBack(); else p.caught(); return; }
        this.v.copyFrom(d.scale(Math.min(34, 14 + this.t * 14) / l));
      }
    } else if (this.what === 'meat') this.v.y -= 9 * dt;
    else if (this.what === 'wheel') this.v.y -= 14 * dt;
    // (what he throws himself goes straight for a while: it is aimed)
    else if (isToy(this.what) && !(this.mine && this.t < 0.4)) this.v.y -= TOYS[this.what].g * dt;
    const from = m.position.clone();
    const to = from.add(this.v.scale(dt));
    // walls
    if (!this.returning) {
      const k = g.place.solid.ray(from, to.add(this.v.normalizeToNew().scale(0.15)));
      if (k < 0.999) {
        if (own) { g.fx.burst('spark', from, this.v.normalizeToNew().scale(-1)); sound.play('Weapon_Impact', { at: from, volume: 0.6 }); this.turn(); return; }
        const under = g.place.solid.floor(from.x, from.z, from.y + 0.2);
        if (this.what === 'wheel' && from.y - under < 0.8 && this.v.y < 0 && this.t < 3) {
          this.v.y = Math.abs(this.v.y) * 0.45 + 1;
          sound.play('Wheel_Bounce', { at: from });
          return;
        }
        this.end(from);
        return;
      }
    }
    m.position.copyFrom(to);
    if (isToy(this.what)) {
      const [x, y, z] = TOYS[this.what].spin;
      if (this.what === 'pencil') m.rotation.set(-Math.atan2(this.v.y, Math.hypot(this.v.x, this.v.z)), Math.atan2(this.v.x, this.v.z), 0);
      else m.rotation.addInPlaceFromFloats(x * dt, y * dt, z * dt);
    } else m.rotation.y += dt * (own ? 26 : 9);
    if (this.what === 'meat') m.rotation.x += dt * 7;
    // people
    if (this.mine) {
      for (const f of g.foes) {
        if (!f.alive || this.hits.has(f)) continue;
        const c = f.chest;
        const h = Math.hypot(c.x - to.x, c.z - to.z);
        if (h > f.def.radius + (this.charged ? 0.75 : 0.4) || to.y < f.body.pos.y - 0.1 || to.y > f.body.pos.y + f.fig.height + 0.2) continue;
        this.hits.add(f);
        const way = Vector3.Cross(Vector3.UpReadOnly, this.v).normalize().add(new Vector3(0, 0.15, 0));
        const toy = isToy(this.what);
        const r = toy ? f.hit(this.charged ? 3 : 2, from, null, this.charged, this.charged ? 7 : 4) : f.hit(own ? (this.charged ? 5 : 2) : 3, from, way, true);
        const at = new Vector3(f.body.pos.x, to.y, f.body.pos.z);
        if (!toy) g.fx.burst('blood', at, this.v.normalizeToNew());
        if (own) g.fx.burst('magic', at);
        sound.play(toy ? 'punch' : 'Weapon_Impact', { at, volume: 0.9 });
        p.gain(r === 'kill' ? 14 : 6);
        g.stop(0.04);
        if (own && !this.charged && !this.returning) { this.turn(); return; }
        if (!own) { this.end(to); return; }
      }
    } else {
      const d = to.subtract(p.eye);
      if (Math.hypot(d.x, d.z) < 0.55 && d.y < 0.35 && d.y > -1.6) {
        const r = p.hurt(this.damage, from.subtract(this.v.normalizeToNew()));
        if (r === 'parry') { this.back(p.ahead); return; }
        if (r !== 'miss') {
          if (r === 'hit' && this.what === 'wheel') sound.play('Wheel_HitSean');
          this.end(to);
          return;
        }
      }
    }
    if (this.t > 6 || to.y < g.place.info.floor) this.end(to);
  }

  private turn(): void {
    this.returning = true;
    this.hits.clear();
    this.t = 0;
  }

  private end(at: Vector3): void {
    this.dead = true;
    if (this.what === 'cucumber') this.game.player.cucumberAway = false;
    if (isToy(this.what)) {
      const g = this.game, t = TOYS[this.what];
      for (const k of t.burst) g.fx.burst(k, at, this.v.normalizeToNew().scale(-0.35).add(new Vector3(0, 0.35, 0)), this.charged ? 1.3 : 0.9);
      sound.play(t.sound[0], { at, rate: t.sound[1], vary: 0.15 });
      if (t.wet) { const y = g.place.solid.floor(at.x, at.z, at.y + 0.2); if (at.y - y < 2.5) g.fx.stain(at.x, y, at.z, 0.45, true); }
      if (this.mine) g.things.blast(at, 0.9, 0.5);
    }
    if (this.what === 'meat') { this.game.fx.burst('meat', at); sound.play('splat', { at, volume: 0.6 }); }
    if (this.what === 'wheel') { this.game.fx.burst('dust', at); sound.play('Wood_Impact', { at, volume: 0.7 }); }
    if (this.what === 'blade') this.game.fx.burst('spark', at);
  }
}

interface Heart { m: Mesh; at: Vector3; t: number; taken: boolean; stays: boolean }

/** Which levels there are, in order */
export const LEVELS = ['alleys', 'eastcity', 'rooftops', 'swamp'] as const;

/** One level being played: the place, the player, the gang, what has happened. */
export class Game {
  place!: Place;
  player!: Player;
  readonly fx: Fx;
  readonly pieces: Pieces;
  readonly things: Things;
  /** The picture trembles at hard blows: 0 or 1 (a setting) */
  tremble = 1;
  /** Something else wants the key for `use`: the kid, a gate */
  asked = false;
  foes: Foe[] = [];
  shots: Shot[] = [];
  time = 0;
  fov = 1.12;
  over = false;
  hard = false;
  /** How much of a blow is felt */
  ease = 1;
  boss: Foe | null = null;
  bossDone = false;
  kid: { fig: Figure; at: Vector3; saved: boolean; t: number } | null = null;
  kills = 0;
  total = 0;
  score = 0;
  readonly hearts: Heart[] = [];
  readonly gates: { to: string; at: Vector3; m: Mesh }[] = [];
  onGate?: (to: string) => void;
  onDone?: () => void;
  onDead?: () => void;
  private stopT = 0;
  private slowT = 0;
  private slowK = 1;
  private navT = 0;
  private lampT = 0;
  private readonly spare = new Map<string, TransformNode[]>();
  private flashT = -1;
  private start!: { p: Vector3; yaw: number };
  private respawnT = 40;
  private spawns: { kind: string; p: Vector3; yaw: number }[] = [];

  constructor(readonly stage: Stage, readonly roster: Roster, readonly input: Input, readonly hud: Hud) {
    this.fx = new Fx(stage.scene);
    this.pieces = new Pieces(stage);
    this.things = new Things(this);
    const map = stage.shadows.getShadowMap()!;
    // only what can throw a shadow into the picture is drawn into the shadow map
    map.getCustomRenderList = (_f, list, n) => {
      if (!list) return null;
      const out: AbstractMesh[] = [];
      const c = stage.camera.position;
      for (let i = 0; i < n; i++) {
        const m = list[i]!;
        const b = m.getBoundingInfo().boundingSphere;
        if (Math.hypot(b.centerWorld.x - c.x, b.centerWorld.z - c.z) < b.radiusWorld + 34) out.push(m);
      }
      return out;
    };
  }

  async load(id: string, who: Fighter, hardness: Hardness, progress: (k: number, what: string) => void): Promise<void> {
    this.clear();
    this.hard = hardness === 'hard';
    this.ease = { easy: 0.5, normal: 0.85, hard: 1.25 }[hardness];
    progress(0.05, 'the place');
    this.place = await Place.load(this.stage, id);
    const key = this.stage.key;
    key.autoUpdateExtends = false;
    key.autoCalcShadowZBounds = false;
    [key.orthoLeft, key.orthoRight, key.orthoTop, key.orthoBottom] = [-30, 30, 30, -30];
    key.shadowMinZ = 1;
    key.shadowMaxZ = 160;
    this.stage.castShadows(this.place.meshes.filter((m) => !/^(unlit_|far_)|soft|haze|glow/.test(m.material?.name ?? '')));
    this.start = this.place.mark('start')!;

    const list = [...this.place.marks('foe_').map((m) => ({ kind: JAN.test(`${id}_${m.name}`) ? 'jan' : m.name.split('_')[1]!, ...m }))];
    const rival = who === 'ninja' ? 'sean' : 'ninja';
    const bossMark = this.place.marks('boss_')[0];
    let bossKind = bossMark ? bossMark.name.split('_')[1]!.replace('rival', rival) : '';
    if (bossKind === who) bossKind = rival;                                  // (nobody fights himself)
    const kinds = [...new Set([who, 'kid', ...list.map((m) => m.kind), ...(bossKind ? [bossKind] : [])])];
    let n = 0;
    await Promise.all(kinds.map(async (k) => { await this.roster.load(k); progress(0.25 + (0.5 * ++n) / kinds.length, 'the people'); }));
    progress(0.78, 'the fight');
    await new Promise((r) => setTimeout(r, 20));
    for (const k of kinds) if (FOES[k]) this.pieces.prepare(await this.roster.load(k), k === bossKind ? 1 : 2);

    const mine = await this.roster.load(who);
    const hero = new Hero(this.stage, mine, isMonkey(who) ? 'fists' : ({ ninja: 'raise', sean: 'idle', mutant: 'stand' } as const)[who]);
    this.stage.lightPeople(hero.figure.meshes);
    this.stage.castShadows(hero.figure.meshes);
    this.stage.ink?.add(hero.figure.meshes);
    if (who === 'sean') hero.trailColor = new Color3(1, 0.45, 0.85);
    this.player = new Player(this, who, hero, this.start.p, this.start.yaw);

    this.spawns = list;
    for (const m of list) this.foes.push(new Foe(this, await this.roster.load(m.kind), m.p, m.yaw));
    this.total = this.foes.length;
    if (bossMark) {
      const tough = { mutant: 3.6, scotty: 5, rastaman: 1.15 }[bossKind] ?? 1;
      this.boss = new Foe(this, await this.roster.load(bossKind), bossMark.p, bossMark.yaw, true, tough * (hardness === 'easy' ? 0.7 : 1));
      this.foes.push(this.boss);
    }
    const kid = this.place.mark('kid');
    if (kid) {
      const fig = new Figure(await this.roster.load('kid'), 'thekid');
      const y = this.place.solid.floor(kid.p.x, kid.p.z, kid.p.y + 1);
      kid.p.y = y > -Infinity ? y : kid.p.y;
      fig.place(kid.p, kid.yaw);
      fig.play('cower', { loop: true });
      this.stage.castShadows(fig.meshes);
      this.stage.lightPeople(fig.meshes);
      this.stage.ink?.add(fig.meshes);
      this.kid = { fig, at: kid.p.clone(), saved: false, t: 0 };
    }
    for (const h of this.place.marks('heart_')) this.heart(h.p, true);
    for (const gt of this.place.marks('gate_')) this.gate(gt.name.slice(5), gt.p, gt.yaw);
    progress(0.88, 'the ways');
    await new Promise((r) => setTimeout(r, 20));
    this.place.nav.flood(this.player.body.pos, 1e9);
    this.hud.map(this.place.nav);
    progress(0.9, 'boxes and barrels');
    const free = Object.entries(this.place.info.marks).filter(([k]) => !k.startsWith('foe')).map(([, m]) => new Vector3(...m.p));
    await this.things.load(this.place.ground, this.place.info.things ?? [], LEVELS.indexOf(id as (typeof LEVELS)[number]) + 1, free);
    // everything drawn once before the curtain goes up: the graphics card gets its programs now, not at the first blow
    const front = this.player.eye.add(this.player.look.scale(6));
    this.pieces.warm(front, true);
    for (const k of ['blood', 'splash', 'spark', 'magic', 'heal', 'dust', 'fire', 'smoke', 'meat', 'paper', ...(isMonkey(who) ? TOYS[MATES[who].toy].burst : [])]) this.fx.burst(k, front, Vector3.UpReadOnly, 0.05);
    this.fx.ring(front, 1);
    this.fx.stain(front.x, front.y - 1, front.z, 0.5);
    this.stage.camera.maxZ = this.place.info.look.far ?? 900;
    this.step(0.016);
    await this.stage.scene.whenReadyAsync();
    progress(0.96, 'ready');
    for (let i = 0; i < 3; i++) { this.step(0.016); this.stage.present(); await new Promise((r) => setTimeout(r, 10)); }
    this.pieces.warm(front, false);
    this.fx.clear();
    for (const f of this.foes) (f.fig.show(true), f.fig.update(0));
    this.time = 0;
  }

  /** Everything of the level gone */
  clear(): void {
    if (!this.place) return;
    for (const f of this.foes) f.dispose();
    this.foes = [];
    for (const s of this.shots) this.put(s);
    this.shots = [];
    this.pieces.clear();
    this.things.clear();
    if (this.kid) { this.forget(this.kid.fig.meshes); this.kid.fig.dispose(); this.kid = null; }
    for (const h of this.hearts) h.m.dispose();
    this.hearts.length = 0;
    for (const g of this.gates) g.m.dispose(false, true);
    this.gates.length = 0;
    this.forget(this.player.hero.figure.meshes);
    this.player.hero.dispose();
    this.forget(this.place.meshes);
    this.place.dispose();
    Object.assign(this, { boss: null, bossDone: false, kills: 0, total: 0, over: false, slowT: 0, stopT: 0, flashT: -1, respawnT: 40 });
    this.stage.lamp.intensity = 0;
  }

  /** Out of the lists of the lights and of the ink */
  forget(meshes: AbstractMesh[]): void {
    const gone = new Set(meshes);
    const cut = (l: AbstractMesh[] | null | undefined): void => { if (l) for (let i = l.length - 1; i >= 0; i--) if (gone.has(l[i]!)) l.splice(i, 1); };
    cut(this.stage.shadows.getShadowMap()?.renderList);
    cut(this.stage.spotShadows.getShadowMap()?.renderList);
    cut(this.stage.fill.includedOnlyMeshes);
    cut(this.stage.ink?.gbuffer.renderList as AbstractMesh[] | undefined);
  }

  /** The world holds its breath */
  stop(t: number): void {
    this.stopT = Math.max(this.stopT, t);
  }

  slow(k: number, t: number): void {
    this.slowK = k;
    this.slowT = t;
  }

  say(text: string, big = false): void {
    this.hud.say(text, big);
  }

  blink(): void {
    this.hud.blink();
  }

  wound(a: number): void {
    this.hud.wound(a);
  }

  light(at: Vector3, color: string, power = 1.6): void {
    const l = this.stage.lamp;
    l.position.copyFrom(at);
    l.diffuse = Color3.FromHexString(color);
    l.range = 9;
    l.intensity = power;
    this.lampT = power;
  }

  /** The nearest foe within `reach` of the player, `cos` off the way `yaw` at most */
  nearest(reach: number, yaw = this.player.facing, cos = 0.6, tall = 1.5): Foe | null {
    let best: Foe | null = null, near = Infinity;
    for (const f of this.foes) {
      if (!f.alive) continue;
      const d = f.body.pos.subtract(this.player.body.pos);
      const l = Math.hypot(d.x, d.z);
      if (l > reach || Math.abs(d.y) > tall) continue;
      const a = (d.x * Math.sin(yaw) + d.z * Math.cos(yaw)) / Math.max(l, 0.01);
      if (a < cos) continue;
      const w = l * (2 - a);
      if (w < near) { near = w; best = f; }
    }
    return best;
  }

  /** Not all at once: two strike, two throw */
  mayAttack(who: Foe, kind: string): boolean {
    const n = this.foes.filter((f) => f !== who && f.alive && f.turn).length;
    return n < (kind === 'throw' ? 3 : 2) + (this.hard ? 1 : 0);
  }

  step(real: number): void {
    const dt0 = Math.min(0.05, real);
    this.time += dt0;
    let dt = dt0, own = dt0;
    if (this.stopT > 0) { this.stopT -= dt0; dt = own = dt0 * 0.04; }
    else if (this.slowT > 0) { this.slowT -= dt0; dt = dt0 * this.slowK; }
    if (this.over && this.player.dead) dt = dt0 * 0.5;
    this.navT -= dt0;
    if (this.navT <= 0) {
      this.navT = 0.3;
      if (this.player.body.grounded || this.time < 1) this.place.nav.flood(this.player.body.pos, 48);
    }
    this.player.update(own);
    const e = this.player.eye, r = this.player.side;
    sound.ear = { x: e.x, y: e.y, z: e.z, rx: r.x, rz: r.z };
    for (const f of [...this.foes]) f.update(dt);
    for (const s of this.shots) s.update(s.what === 'own' ? own : dt);
    for (const s of this.shots) if (s.dead) this.put(s);
    this.shots = this.shots.filter((s) => !s.dead);
    this.things.update(dt);
    this.keepApart();
    this.pieces.update(dt, (at, big) => { sound.play('thud', { at, volume: big ? 0.8 : 0.4 }); if (big) this.fx.stain(at.x, this.place.solid.floor(at.x, at.z, at.y + 0.6), at.z, 1.2); });
    this.fx.update(dt0, dt0 > 0 ? dt / dt0 : 1);
    this.place.update(dt0, e);
    this.world(dt0);
    if (this.lampT > 0) { this.lampT = Math.max(0, this.lampT - dt0 * 9); this.stage.lamp.intensity = this.lampT; }
    // the moon's shadows go with him, in whole steps of the map so that they do not swim
    const key = this.stage.key, d = key.direction;
    const tex = 60 / 2048 * 8;
    const c = new Vector3(Math.round(e.x / tex) * tex, Math.round(e.y / tex) * tex, Math.round(e.z / tex) * tex);
    key.position.copyFrom(c.subtract(d.scale(70)));
    this.after(dt0);
    this.hud.update(this, dt0);
  }

  private keepApart(): void {
    const p = this.player.body.pos;
    if (this.player.dead) return;
    for (const f of this.foes) {
      if (!f.alive) continue;
      const dx = p.x - f.body.pos.x, dz = p.z - f.body.pos.z, d = Math.hypot(dx, dz), r = f.def.radius + 0.42;
      if (d < r && d > 0.01 && Math.abs(p.y - f.body.pos.y) < 1.6) {
        const k = (r - d) / d;
        f.body.pos.x -= dx * k * 0.7;
        f.body.pos.z -= dz * k * 0.7;
        p.x += dx * k * 0.3;
        p.z += dz * k * 0.3;
      }
    }
  }

  /** Hearts, the kid, the gates, new gangs */
  private world(dt: number): void {
    const p = this.player;
    for (const h of this.hearts) {
      h.t += dt;
      if (h.taken) { if (h.stays && h.t > 60) { h.taken = false; h.m.setEnabled(true); } continue; }
      h.m.position.y = h.at.y + 0.75 + Math.sin(h.t * 2.4) * 0.07;
      h.m.rotation.y = h.t * 2;
      if (p.health < 99.5 && !p.dead && Vector3.DistanceSquared(h.at, p.body.pos) < 1.7) {
        h.taken = true;
        h.t = 0;
        h.m.setEnabled(false);
        p.heal(h.stays ? 45 : 22);
        this.fx.burst('heal', h.m.position);
        sound.play('Pickup_Health');
      }
    }
    let hint = '';
    const key = this.input.name('use');
    this.asked = false;
    const k = this.kid;
    if (k) {
      k.t += dt;
      const d = Vector3.Distance(k.at, p.body.pos);
      if (d < 50) k.fig.update(dt);
      if (k.saved && p.who === 'mutant' && k.fig.root.isEnabled()) {
        // away over whatever way leads away from him
        const w = k.at.subtract(p.body.pos);
        w.y = 0;
        w.normalize().scaleInPlace(7 * dt);
        const to = k.fig.position.add(w), y = this.place.solid.floor(to.x, to.z, to.y + 0.6);
        if (y > -Infinity && this.place.solid.sees(k.fig.position.add(new Vector3(0, 0.6, 0)), to.add(new Vector3(0, 0.6, 0)).addInPlace(w.scale(4)))) { to.y = y; k.fig.place(to, Math.atan2(w.x, w.z)); }
        else k.fig.show(false);
      }
      if (!k.saved && d < 2.6) {
        const guards = this.foes.some((f) => f.alive && f.hunting && Vector3.Distance(f.body.pos, k.at) < 7);
        const mutant = p.who === 'mutant';
        hint = guards ? 'Beat the gang first' : `[${key}]${mutant ? 'Roar at the kid' : 'Take the kid out of here'}`;
        this.asked = true;
        if (!guards && this.input.pressed('use')) {
          k.saved = true;
          k.fig.play(mutant ? 'run' : 'cheer', { loop: true });
          if (mutant) sound.play('Rasta_Laugh');
          this.score += 1000;
          p.heal(100);
          this.fx.burst('heal', k.at.add(new Vector3(0, 0.8, 0)));
          sound.play('Pickup_Score');
          this.say(mutant ? 'THE KID RUNS FOR IT' : 'THE KID IS SAFE', true);
          this.check();
        }
      }
    }
    for (const g of this.gates) {
      const d = Vector3.Distance(g.at, p.body.pos);
      (g.m.material as StandardMaterial).alpha = 0.32 + 0.12 * Math.sin(this.time * 3);
      if (d < 2.4) {
        hint = `[${key}]Go to ${this.hud.title(g.to)}`;
        this.asked = true;
        if (this.input.pressed('use')) { sound.play('Pal_DoorClose'); this.onGate?.(g.to); }
      }
    }
    const t = this.things.near;
    if (!hint && p.carry) hint = `[${this.input.name('attack')}]Throw it [${key}]Put it down`;
    else if (!hint && t && !p.busy && !p.helpless) hint = p.armed ? `[${this.input.name('sword')}]Put the sword away to pick up the ${t.def.title}` : `[${key}]Pick up the ${t.def.title}`;
    this.hud.hint(hint, this.input.by === 'pad');
    // the place does not stay empty: where nobody is looking, others come
    if (this.bossDone || this.kills > this.total * 0.6) {
      this.respawnT -= dt;
      const alive = this.foes.filter((f) => f.alive).length;
      if (this.respawnT <= 0 && alive < Math.min(12, this.total) && !this.over) {
        this.respawnT = 7;
        const far = this.spawns.filter((s) => Vector3.Distance(s.p, p.body.pos) > 32 && !this.foes.some((f) => f.alive && Vector3.Distance(f.body.pos, s.p) < 1.5));
        const s = far[Math.floor(Math.random() * far.length)];
        if (s) void this.roster.load(s.kind).then((kind) => { if (this.spawns.includes(s)) this.foes.push(new Foe(this, kind, s.p, s.yaw)); });
      }
    }
  }

  /** Something has been broken open: now and then there is a heart in it */
  opened(kind: string, at: Vector3): void {
    if (/crate|carton|can/.test(kind) && Math.random() < (this.player.health < 60 ? 0.3 : 0.12)) this.heart(at, false);
  }

  /** Gone for good */
  bury(f: Foe): void {
    if (!this.foes.includes(f)) return;
    this.foes = this.foes.filter((x) => x !== f);
    f.dispose();
  }

  /** `whole`: he lies there in one piece, and goes by himself */
  killed(f: Foe, near: boolean, whole = false): void {
    if (near) { this.kills++; this.score += f.def.score; }
    if (f === this.boss) {
      this.bossDone = true;
      this.boss = null;
      this.score += 1500;
      this.slow(0.2, 1.6);
      this.say(`${f.def.title.toUpperCase()} IS BEATEN`, true);
      sound.play('SelectionComplete');
      this.check();
    } else if (near && Math.random() < 0.3) this.heart(f.body.pos, false);
    if (!whole) setTimeout(() => this.bury(f), 400);
  }

  private check(): void {
    if (this.bossDone && (!this.kid || this.kid.saved)) this.onDone?.();
  }

  died(): void {
    this.over = true;
    this.onDead?.();
  }

  /** On again from the start of the level, or the kid's place once he is safe */
  again(): void {
    const p = this.player;
    this.over = false;
    p.dead = false;
    p.health = 100;
    p.meter = Math.max(p.meter, 30);
    p.spawn(this.start.p, this.start.yaw);
    for (const s of this.shots) this.put(s);
    this.shots = [];
    if (p.bladeAway) p.caught();
    for (const f of this.foes) if (f.alive) f.home0();
  }

  private heart(at: Vector3, stays: boolean): void {
    const y = this.place.solid.floor(at.x, at.z, at.y + 0.8);
    const m = MeshBuilder.CreateSphere('heart', { diameter: 0.3, segments: 12 }, this.stage.scene);
    const pos = m.getVerticesData('position')!;
    for (let i = 0; i < pos.length; i += 3) {
      const [x, yy, z] = [pos[i]! / 0.15, pos[i + 1]! / 0.15, pos[i + 2]! / 0.15];
      pos[i] = x * 0.17;
      pos[i + 1] = (yy * 0.95 + Math.sqrt(Math.abs(x)) * 0.72 - 0.35) * 0.15;
      pos[i + 2] = z * 0.09;
    }
    m.setVerticesData('position', pos);
    const mat = new StandardMaterial('heart', this.stage.scene);
    mat.emissiveColor = new Color3(0.75, 0.02, 0.08);
    mat.diffuseColor = new Color3(0.6, 0.05, 0.1);
    mat.disableLighting = true;
    m.material = mat;
    m.isPickable = false;
    this.stage.ink?.add([m]);
    const p = new Vector3(at.x, y > -Infinity ? y : at.y, at.z);
    m.position.copyFrom(p);
    m.onDisposeObservable.add(() => { this.forget([m]); mat.dispose(); });
    this.hearts.push({ m, at: p, t: 0, taken: false, stays });
  }

  private gate(to: string, at: Vector3, yaw: number): void {
    const m = MeshBuilder.CreatePlane(`gate_${to}`, { width: 2.2, height: 2.9, sideOrientation: Mesh.DOUBLESIDE }, this.stage.scene);
    m.position.copyFrom(at).addInPlaceFromFloats(0, 1.45, 0);
    m.rotation.y = yaw;
    const mat = new StandardMaterial('gate', this.stage.scene);
    mat.disableLighting = true;
    mat.emissiveColor = Color3.FromHexString('#6ab0ff');
    mat.alphaMode = Constants.ALPHA_ADD;
    mat.alpha = 0.4;
    mat.metadata = { noGlow: true };
    m.material = mat;
    m.isPickable = false;
    this.gates.push({ to, at: at.clone(), m });
  }

  // ---------------------------------------------------------------- what is thrown

  private make(what: string): TransformNode {
    const sc = this.stage.scene;
    const root = new TransformNode(`shot:${what}`, sc);
    const paint = (name: string, hex: string, glow = false): StandardMaterial => {
      const m = new StandardMaterial(name, sc);
      m.diffuseColor = Color3.FromHexString(hex);
      m.specularColor = Color3.Black();
      if (glow) { m.emissiveColor = Color3.FromHexString(hex); m.disableLighting = true; } else m.emissiveColor = m.diffuseColor.scale(0.25);
      return m;
    };
    const add = (m: Mesh, mat: StandardMaterial): Mesh => { m.material = mat; m.parent = root; m.isPickable = false; return m; };
    if (isToy(what)) makeToy(sc, what, root);
    else if (what === 'meat') {
      const m = add(MeshBuilder.CreateIcoSphere('m', { radius: 0.15, subdivisions: 2 }, sc), paint('shot_meat', '#c04a50'));
      m.scaling.set(1.2, 0.8, 1);
      const b = add(MeshBuilder.CreateCylinder('b', { height: 0.4, diameter: 0.06 }, sc), paint('shot_bone', '#efe6d0'));
      b.rotation.z = 1.4;
    } else if (what === 'wheel') {
      add(MeshBuilder.CreateTorus('w', { diameter: 0.6, thickness: 0.2, tessellation: 20 }, sc), paint('shot_tyre', '#26262e'));
      add(MeshBuilder.CreateCylinder('h', { height: 0.12, diameter: 0.42 }, sc), paint('shot_hub', '#9aa2b4'));
    } else {
      for (let i = 0; i < 2; i++) {
        const b = add(MeshBuilder.CreateCylinder('b', { height: 0.62, diameterTop: 0, diameterBottom: 0.13, tessellation: 4 }, sc), paint('shot_blade', '#ffd8f6', true));
        b.scaling.z = 0.35;
        b.rotation.z = Math.PI / 2 + i * Math.PI;
        b.position.x = (i ? 1 : -1) * 0.3;
      }
      const t = add(MeshBuilder.CreateTorus('t', { diameter: 1.1, thickness: 0.05, tessellation: 28 }, sc), paint('shot_trail', '#ff70d8', true));
      (t.material as StandardMaterial).alpha = 0.55;
      (t.material as StandardMaterial).alphaMode = Constants.ALPHA_ADD;
    }
    this.stage.ink?.add(root.getChildMeshes().filter((m) => m.name !== 't'));
    return root;
  }

  private take(what: string): TransformNode {
    return this.spare.get(what)?.pop() ?? this.make(what);
  }

  private put(s: Shot): void {
    s.m.setEnabled(false);
    const k = s.what === 'own' ? 'blade' : s.what;
    this.spare.set(k, [...(this.spare.get(k) ?? []), s.m]);
  }

  throwAt(f: Foe, what: string, damage: number): void {
    const from = f.chest.add(new Vector3(Math.sin(f.fig.yaw) * 0.6, 0.25, Math.cos(f.fig.yaw) * 0.6));
    const p = this.player;
    const s = new Shot(this, what, this.take(what), from, damage, f);
    const speed = what === 'blade' ? 17 : 13;
    const v = p.body.vel;
    let to = p.eye.add(new Vector3(0, -0.45, 0));
    const t = Vector3.Distance(to, from) / speed;
    // (he aims at where you are going, but not all the way: who keeps moving is missed)
    to = to.add(new Vector3(v.x, 0, v.z).scale(t * (this.hard ? 0.8 : 0.4)));
    s.v.copyFrom(to.subtract(from).scale(1 / t));
    if (what === 'meat') s.v.y += 4.5 * t;
    if (what === 'wheel') s.v.y += 7 * t;
    if (isToy(what)) s.v.y += (TOYS[what].g / 2) * t;
    s.m.rotation.set(what === 'wheel' ? 0.2 : 0, 0, 0);
    this.shots.push(s);
    if (what === 'blade') sound.play('Weapon_Flair', { at: from });
  }

  /** What the monkeys have in their hands goes off along `aim`; drawn far back it hits harder */
  toss(aim: Vector3, charged: boolean, volley = false): void {
    const p = this.player;
    if (!isMonkey(p.who)) return;
    const what = MATES[p.who].toy;
    const s = new Shot(this, what, this.take(what), p.eye.add(aim.scale(0.55)).add(p.right.scale(0.2)), 2, null, charged);
    s.mine = true;
    s.v.copyFrom(aim.scale(charged ? 32 : 25));
    s.m.rotation.set(0, Math.random() * 6, 0);
    this.shots.push(s);
    // (his one cucumber is out: he has none until it is back, but for the volley, where each comes back to nobody in particular)
    if (MATES[p.who].boomerang && !volley) p.cucumberAway = true;
  }

  throwBlade(charged: boolean): void {
    const p = this.player;
    const aim = p.aim;
    const s = new Shot(this, 'own', this.take('blade'), p.eye.add(aim.scale(0.7)).add(p.right.scale(0.12)), 2, null, charged);
    s.mine = true;
    s.v.copyFrom(aim.scale(charged ? 40 : 30));
    s.m.rotation.set(0, 0, 0);
    s.m.scaling.setAll(charged ? 1.7 : 1);
    this.shots.push(s);
    if (charged) this.fx.burst('magic', s.m.position);
  }

  // ---------------------------------------------------------------- the great blows

  /** The ninja's: he passes through them all in one stroke; for a moment nothing, then they come apart */
  flash(): void {
    const p = this.player;
    const seen = this.foes.filter((f) => f.alive && this.inView(f, 12));
    this.hud.slash();
    this.stage.flash = 0.35;
    this.flashT = 0.3;
    this.things.strike(p.body.pos, p.facing, 7, p.right.add(new Vector3(0, 0.25, 0)).normalize(), 9, new Set());
    seen.forEach((f, i) => setTimeout(() => {
      if (!f.alive) return;
      const a = Math.random() * 0.9 - 0.45;
      const way = p.right.scale(Math.cos(a)).add(new Vector3(0, Math.sin(a), 0));
      f.hit(f === this.boss ? 9 : 12, p.body.pos, way, true);
      this.fx.burst('splash', f.chest, way);
      sound.play('cut', { at: f.chest });
      this.stop(0.03);
    }, 420 + i * 90));
  }

  private inView(f: Foe, reach: number): boolean {
    const p = this.player, d = f.chest.subtract(p.eye), l = d.length();
    return l < reach && (l < 2 || Vector3.Dot(d, p.ahead) / l > 0.3) && this.place.solid.sees(p.eye, f.chest);
  }

  /** Sean's: a wave of force all round him */
  storm(last: boolean): void {
    const p = this.player;
    this.fx.ring(p.body.pos.add(new Vector3(0, 0.6, 0)), last ? 8 : 5, last ? '#ff60d0' : '#a060ff', 0.4);
    this.fx.burst('magic', p.body.pos.add(new Vector3(0, 0.8, 0)), new Vector3(0, 1, 0), 1.5);
    this.fx.shake = Math.max(this.fx.shake, last ? 0.8 : 0.35);
    this.things.blast(p.body.pos, last ? 8 : 5, last ? 1.6 : 0.7);
    this.light(p.eye, '#ff70e0', 2.2);
    sound.play(last ? 'Final_Explosion' : 'Pal_FlamesSpread', { volume: last ? 0.6 : 0.5 });
    for (const f of this.foes) {
      const d = f.body.pos.subtract(p.body.pos), l = d.length();
      if (!f.alive || l > (last ? 8 : 5.5) || Math.abs(d.y) > 3) continue;
      const w = Vector3.Cross(Vector3.UpReadOnly, d).normalize().add(new Vector3(0, 0.3, 0));
      f.hit(last ? 4 : 2, p.body.pos, w, true);
      this.fx.burst('magic', f.chest);
    }
  }

  /** Stinky goes up, and whoever stands near with him */
  explode(f: Foe): void {
    if (!f.alive) return;
    const at = f.chest.clone();
    f.fig.show(false);
    f.die(null, Vector3.ZeroReadOnly, false);
    this.kills++;
    this.score += f.def.score;
    this.fx.burst('fire', at, new Vector3(0, 0.6, 0), 1.3);
    this.fx.burst('smoke', at, new Vector3(0, 0.7, 0));
    this.fx.burst('splash', at, new Vector3(0, 1, 0));
    this.fx.ring(at.add(new Vector3(0, -0.8, 0)), 5.5, '#ffb050');
    this.things.blast(f.body.pos, 6, 2);
    this.input.rumble(1, 1, 300);
    this.light(at, '#ffb050', 5);
    sound.play('Pal_Explode', { at, volume: 1.3 });
    const p = this.player, d = Vector3.Distance(p.body.pos, f.body.pos);
    this.fx.shake = Math.max(this.fx.shake, Math.min(1, 6 / (2 + d)));
    if (d < 4.2 && this.place.solid.sees(at, p.eye)) p.hurt(34 * (1 - d / 5.5), at);
    for (const o of this.foes) {
      const l = Vector3.Distance(o.body.pos, f.body.pos);
      if (o !== f && o.alive && l < 4.5) setTimeout(() => { if (o.alive) o.hit(o === this.boss ? 4 : 6, at, null, true); }, 60 + l * 30);
    }
  }

  /** Flash of the picture itself, fading */
  private after(dt: number): void {
    if (this.flashT > 0) { this.flashT -= dt; this.stage.flash = Math.max(0, this.flashT / 0.3) * 0.35; }
  }
}
