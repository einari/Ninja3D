import { Quaternion, Vector3 } from '@babylonjs/core';
import { Figure, type Kind } from './figure.ts';
import type { Game } from './game.ts';
import { Body } from './solid.ts';
import { sound } from './sound.ts';

interface Attack {
  clip: string;
  /** Seconds into the clip (at `rate` 1) when it lands, or lets go */
  at: number;
  /** Used between these distances */
  from: number;
  to: number;
  damage: number;
  kind: 'blow' | 'throw' | 'leap';
  what?: 'meat' | 'wheel' | 'blade' | 'case';
  rate?: number;
  /** Seconds before the next */
  rest: number;
  sound?: string;
  /** Steps into the blow this fast */
  lunge?: number;
}

export interface FoeDef {
  title: string;
  hp: number;
  speed: number;
  idle: string;
  walk: string;
  /** Metres a second its walk clip was made for */
  pace: number;
  hurt?: string;
  taunt?: string;
  laugh?: string;
  attacks: Attack[];
  /** How much it takes to make it stagger */
  poise: number;
  /** How often it wards off a blow from the front */
  block?: { chance: number; clip: string };
  radius: number;
  scale?: number;
  score: number;
  sounds: { hurt?: string; die?: string; see?: string; laugh?: string };
  boss?: boolean;
  bomb?: boolean;
}

export const FOES: Record<string, FoeDef> = {
  manolo: {
    title: 'Manolo', hp: 3, speed: 3.1, idle: 'idle', walk: 'walk', pace: 1.9, hurt: 'hurt', taunt: 'taunt', poise: 1, radius: 0.38, score: 100,
    attacks: [{ clip: 'uppercut', at: 0.3, from: 0, to: 2.1, damage: 11, kind: 'blow', rest: 1.5, rate: 0.62, sound: 'Manolo_Uppercut', lunge: 2.6 }],
    sounds: { hurt: 'Manolo_Damage', die: 'Manolo_Death', see: 'Manolo_Scream' },
  },
  scotty: {
    title: 'Scotty', hp: 6, speed: 2.4, idle: 'idle', walk: 'walk', pace: 1.7, hurt: 'hurt', poise: 3, radius: 0.45, score: 250,
    block: { chance: 0.45, clip: 'block' },
    attacks: [{ clip: 'swing', at: 0.63, from: 0, to: 3.0, damage: 22, kind: 'blow', rest: 1.9, rate: 0.95, sound: 'Scotty_SwingHit', lunge: 1.6 }],
    sounds: { hurt: 'Scotty_Damage', die: 'Scotty_Death' },
  },
  fatsy: {
    title: 'Fatsy', hp: 4, speed: 2.1, idle: 'idle', walk: 'walk', pace: 1.7, hurt: 'hurt', poise: 2, radius: 0.5, score: 150,
    attacks: [{ clip: 'throw', at: 0.27, from: 3.2, to: 17, damage: 12, kind: 'throw', what: 'meat', rest: 2.2, rate: 0.7, sound: 'Fatzy_Fly' }, { clip: 'throw', at: 0.27, from: 0, to: 2.2, damage: 10, kind: 'blow', rest: 1.8, rate: 0.6 }],
    sounds: { hurt: 'Fatzy_Damage', die: 'Fatzy_Death', see: 'Fatzy_Eat' },
  },
  willy: {
    title: 'Willy', hp: 4, speed: 2.4, idle: 'idle', walk: 'walk', pace: 1.8, hurt: 'hurt', poise: 2, radius: 0.45, score: 150,
    attacks: [{ clip: 'throw', at: 0.92, from: 3.0, to: 20, damage: 15, kind: 'throw', what: 'wheel', rest: 2.4, rate: 1.1, sound: 'Willy_Throw' }, { clip: 'throw', at: 0.92, from: 0, to: 2.2, damage: 12, kind: 'blow', rest: 1.8, rate: 1.4 }],
    sounds: { hurt: 'Willy_Damage', die: 'Willy_Death' },
  },
  stinky: {
    title: 'Stinky', hp: 1, speed: 5.6, idle: 'idle', walk: 'run', pace: 4.2, poise: 1, radius: 0.4, score: 120, bomb: true,
    attacks: [], sounds: { see: 'Pal_Match1' },
  },
  mutant: {
    title: 'The mutant', hp: 9, speed: 4.6, idle: 'stance', walk: 'run', pace: 4.4, laugh: 'laugh', poise: 4, radius: 0.6, score: 400,
    attacks: [
      { clip: 'reach', at: 0.32, from: 0, to: 2.7, damage: 20, kind: 'blow', rest: 1.5, rate: 0.6, lunge: 3 },
      { clip: 'spring', at: 0.3, from: 4.5, to: 10, damage: 24, kind: 'leap', rest: 3.4 },
    ],
    sounds: { hurt: 'Rasta_Damage1', die: 'Rasta_Die', laugh: 'Rasta_Laugh', see: 'Rasta_ComeOn' },
  },
  rastaman: {
    title: 'Rastaman', hp: 34, speed: 3.6, idle: 'guard', walk: 'walk', pace: 2.2, hurt: 'hurt', laugh: 'laugh', taunt: 'taunt', poise: 7, radius: 0.6, scale: 1.18, score: 2000, boss: true,
    attacks: [
      { clip: 'uppercut', at: 0.32, from: 0, to: 3.0, damage: 22, kind: 'blow', rest: 1.2, rate: 0.72, sound: 'Rasta_Uppercut', lunge: 4 },
      { clip: 'jump', at: 0.2, from: 4, to: 14, damage: 28, kind: 'leap', rest: 2.4, sound: 'Rasta_Jump' },
    ],
    sounds: { hurt: 'Rasta_Damage2', die: 'Rasta_Die', laugh: 'Rasta_Laugh', see: 'Rasta_ComeOn' },
  },
  // the monkeys' boss: his deadline was yesterday
  jan: {
    title: 'Jan', hp: 7, speed: 4.2, idle: 'stand', walk: 'run', pace: 5.2, hurt: 'hurt', laugh: 'laugh', poise: 2, radius: 0.4, score: 300,
    attacks: [
      { clip: 'punch', at: 0.31, from: 0, to: 2.1, damage: 12, kind: 'blow', rest: 1.4, rate: 0.8, sound: 'Sean_Throw2', lunge: 2.6 },
      { clip: 'throw', at: 0.4, from: 3.4, to: 18, damage: 13, kind: 'throw', what: 'case', rest: 2.0, rate: 0.9, sound: 'Willy_Throw' },
    ],
    sounds: { hurt: 'Scotty_Damage', die: 'Scotty_Death', see: 'Manolo_Scream' },
  },
  // the one of the two whom the player has not chosen
  sean: {
    title: 'Sean', hp: 26, speed: 5.4, idle: 'idle', walk: 'run', pace: 5.6, hurt: 'hurt', poise: 4, radius: 0.36, score: 2000, boss: true,
    block: { chance: 0.25, clip: 'skid' },
    attacks: [
      { clip: 'slash', at: 0.16, from: 0, to: 2.4, damage: 14, kind: 'blow', rest: 0.55, rate: 0.62, sound: 'Weapon_Flair', lunge: 5 },
      { clip: 'throw', at: 0.2, from: 4, to: 18, damage: 16, kind: 'throw', what: 'blade', rest: 1.6, rate: 0.6, sound: 'Sean_Throw1' },
    ],
    sounds: { hurt: 'Sean_Damage1', die: 'Sean_Die' },
  },
  ninja: {
    title: 'The ninja', hp: 26, speed: 5.4, idle: 'guard', walk: 'charge', pace: 6, poise: 4, radius: 0.4, score: 2000, boss: true,
    block: { chance: 0.35, clip: 'guard' },
    attacks: [
      { clip: 'slash', at: 0.36, from: 0, to: 3.1, damage: 18, kind: 'blow', rest: 0.7, rate: 0.95, sound: 'swish', lunge: 5 },
      { clip: 'tuck', at: 0.2, from: 5, to: 13, damage: 24, kind: 'leap', rest: 2.4 },
    ],
    sounds: {},
  },
};

type State = 'idle' | 'notice' | 'hunt' | 'attack' | 'leap' | 'hurt' | 'block' | 'fuse' | 'gloat' | 'dead';

const T = new Vector3(), D = new Vector3();

/** One of the gang: stands about until he sees you, hunts you over the place, strikes when it is his turn. */
export class Foe {
  readonly fig: Figure;
  readonly body: Body;
  readonly def: FoeDef;
  hp: number;
  readonly maxHp: number;
  state: State = 'idle';
  private t = 0;
  private cool = 1;
  private attack?: Attack;
  private struck = false;
  private shaken = 0;
  private white = 0;
  private strafe = Math.random() < 0.5 ? 1 : -1;
  private seenAt = -99;
  private far = 0;
  /** Its turn to attack */
  turn = false;
  lit = false;
  readonly home: Vector3;
  /** Knocked dead with no blade: falls down whole and lies there (seconds) */
  private downT = -1;
  private tilt = 0;
  private pace = 0;

  constructor(readonly game: Game, kind: Kind, at: Vector3, yaw: number, readonly guard = false, tough = 1) {
    this.def = FOES[kind.id]!;
    this.fig = new Figure(kind, `${kind.id}#${Math.random().toString(36).slice(2, 7)}`);
    this.fig.armed(kind.id === 'ninja');
    this.body = new Body(game.place.solid, this.def.radius, Math.min(1.9, kind.info.height), 0.5);
    this.body.pos.copyFrom(at);
    const y = game.place.solid.floor(at.x, at.z, at.y + 1);
    if (y > -Infinity) this.body.pos.y = y;
    this.home = this.body.pos.clone();
    this.hp = this.maxHp = Math.round(this.def.hp * tough);
    this.fig.place(this.body.pos, yaw, this.def.scale ?? (guard && !this.def.boss ? 1.16 : 1));
    this.fig.play(this.def.idle, { from: Math.random() * 2, loop: true, blend: 0 });
    this.fig.update(0);
    game.stage.castShadows(this.fig.meshes);
    game.stage.lightPeople(this.fig.meshes);
    game.stage.ink?.add(this.fig.meshes);
    this.fig.show(true);
  }

  get alive(): boolean {
    return this.state !== 'dead';
  }

  get chest(): Vector3 {
    return this.body.pos.add(new Vector3(0, this.fig.height * 0.62, 0));
  }

  get hunting(): boolean {
    return this.alive && this.state !== 'idle';
  }

  private set(s: State): void {
    this.state = s;
    this.t = 0;
    this.struck = false;
    if (s !== 'attack' && s !== 'leap') this.turn = false;
  }

  /** Has noticed the player; tells the others near him */
  alarm(spread = true): void {
    if (this.state !== 'idle') return;
    this.seenAt = this.game.time;
    this.cool = 0.4 + Math.random() * 0.9;
    this.set('notice');
    if (this.def.bomb) {
      this.fig.play('light_match', { rate: 1.6 });
      sound.play('Pal_Match1', { at: this.body.pos });
    } else if (this.def.taunt) this.fig.play(this.def.taunt, { rate: 1.2 });
    if (this.def.sounds.see && Math.random() < 0.6) sound.play(this.def.sounds.see, { at: this.body.pos, volume: 0.8 });
    if (spread) for (const f of this.game.foes) if (f !== this && Vector3.DistanceSquared(f.body.pos, this.body.pos) < 81) f.alarm(false);
  }

  private sees(): boolean {
    const p = this.game.player;
    return this.game.place.solid.sees(this.body.pos.add(new Vector3(0, 1.6, 0)), p.eye);
  }

  private face(d: Vector3, dt: number, rate = 9): void {
    if (d.x * d.x + d.z * d.z < 1e-5) return;
    let a = Math.atan2(d.x, d.z) - this.fig.yaw;
    a = Math.atan2(Math.sin(a), Math.cos(a));
    this.fig.turn(this.fig.yaw + a * Math.min(1, rate * dt));
  }

  update(dt: number): void {
    if (this.state === 'dead') return this.lie(dt);
    const g = this.game, p = g.player, b = this.body;
    this.t += dt;
    this.cool -= dt;
    this.shaken = Math.max(0, this.shaken - dt * 1.2);
    const to = p.body.pos.subtract(b.pos);
    const flat = Math.hypot(to.x, to.z);
    this.far = Math.hypot(flat, to.y);
    // what is far off and has not seen anyone stands still in every sense
    if (this.state === 'idle' && this.far > 60) return this.fig.show(false);
    this.fig.show(true);
    if (this.white > 0) {
      this.white = Math.max(0, this.white - dt * 7);
      this.fig.flash(this.white);
    }
    let wx = 0, wz = 0;                         // where to, metres a second
    const speed = this.def.speed * (g.hard ? 1.15 : 1);

    switch (this.state) {
      case 'idle': {
        this.fig.play(this.def.idle, { loop: true });
        const ahead = Math.sin(this.fig.yaw) * to.x + Math.cos(this.fig.yaw) * to.z;
        const notice = this.guard ? 26 : ahead > 0 ? 19 : 9;
        if (!p.dead && this.far < notice && Math.abs(to.y) < 7 && (this.t * 10) % 3 < 1 && this.sees()) this.alarm();
        break;
      }
      case 'notice':
        this.face(to, dt);
        if (this.t > (this.def.bomb ? 0.95 : this.def.taunt ? 0.55 : 0.3)) {
          if (this.def.bomb) { this.lit = true; sound.play('Pal_StinkyRun1', { at: b.pos }); }
          this.set('hunt');
        }
        break;
      case 'hunt': {
        if (p.dead) { this.set('gloat'); break; }
        const see = flat < 24 && this.sees();
        if (see) this.seenAt = g.time;
        const throws = this.def.attacks.some((a) => a.kind === 'throw');
        const near = this.def.bomb ? 0 : throws ? 6.5 : this.turn ? 1.5 : 3.4 + (this.strafe > 0 ? 0.5 : 0);
        // which way
        const level = Math.abs(to.y) < 0.9;
        let way: Vector3 | null = null;
        if (see && level && flat < 9) way = D.set(to.x / flat, 0, to.z / flat);
        else way = g.place.nav.way(b.pos, D) ?? (see ? D.set(to.x / flat, 0, to.z / flat) : null);
        const close = see && flat < near && Math.abs(to.y) < (this.turn ? 1.2 : 2);
        if (close && way) {
          // his turn has not come: he goes round you, and gives way if you come
          const back = flat < near - 1 ? -0.8 : 0;
          const tx = to.x / flat, tz = to.z / flat;
          wx = (tz * this.strafe * 0.45 + tx * back) * speed * 0.7;
          wz = (-tx * this.strafe * 0.45 + tz * back) * speed * 0.7;
          if (this.t > 2.5) { this.t = 0; this.strafe *= Math.random() < 0.5 ? -1 : 1; }
          this.face(to, dt);
        } else if (way) {
          wx = way.x * speed;
          wz = way.z * speed;
          this.face(see && flat < 8 ? to : way, dt);
        } else this.face(to, dt);
        // keep off each other
        for (const f of g.foes) {
          if (f === this || !f.alive) continue;
          const dx = b.pos.x - f.body.pos.x, dz = b.pos.z - f.body.pos.z, d = Math.hypot(dx, dz), r = this.def.radius + f.def.radius + 0.35;
          if (d < r && d > 0.01 && Math.abs(b.pos.y - f.body.pos.y) < 2) { wx += (dx / d) * (r - d) * 5; wz += (dz / d) * (r - d) * 5; }
        }
        if (this.def.bomb) {
          if (flat < 1.7 && Math.abs(to.y) < 1.8) { this.set('fuse'); sound.play('Pal_StinkyVoice', { at: b.pos }); }
          break;
        }
        // strike?
        if (this.cool <= 0 && see) {
          const can = this.def.attacks.filter((a) => flat >= a.from && flat <= a.to + (a.kind === 'blow' ? 2 : 0) && (a.kind !== 'blow' || Math.abs(to.y) < 2));
          const a = can[Math.floor(Math.random() * can.length)];
          if (a && (a.kind !== 'blow' || flat < a.to - 0.25 || this.turn) && g.mayAttack(this, a.kind)) {
            this.turn = true;
            if (a.kind !== 'blow' || flat < a.to - 0.25) this.begin(a);
          }
        }
        // lost you: after a while he goes back to where he stood
        if (g.time - this.seenAt > 14 && !this.def.boss && this.far > 25) { this.set('idle'); }
        break;
      }
      case 'attack': {
        const a = this.attack!;
        const rate = a.rate ?? 1;
        const at = a.at / rate;
        if (this.t < at * 0.85) this.face(to, dt, 6);
        if (a.lunge && this.t > at * 0.45 && this.t < at && flat > 1.4) { wx = (to.x / flat) * a.lunge * 1.6; wz = (to.z / flat) * a.lunge * 1.6; }
        if (!this.struck && this.t >= at) {
          this.struck = true;
          if (a.kind === 'throw') g.throwAt(this, a.what!, a.damage);
          else {
            const ahead = flat > 0 ? (Math.sin(this.fig.yaw) * to.x + Math.cos(this.fig.yaw) * to.z) / flat : 1;
            sound.play('swish', { at: b.pos, rate: 0.7 });
            g.things.strike(b.pos, this.fig.yaw, a.to * 0.8, null, a.damage > 18 ? 9 : 1, new Set());
            if (flat < a.to + 0.35 && Math.abs(to.y) < 1.7 && ahead > 0.35 && this.sees()) {
              const r = p.hurt(a.damage, b.pos, this);
              if (r === 'hit' && this.def.laugh && Math.random() < 0.5) this.cool += 1;
              if (r === 'parry') { this.stagger(1.5); break; }
            }
          }
        }
        if (this.t > this.fig.kind.clips.get(a.clip)!.duration / rate && this.t > at + 0.15) {
          this.cool = a.rest * (0.7 + Math.random() * 0.7) * (g.hard ? 0.7 : 1);
          this.set('hunt');
        }
        break;
      }
      case 'leap': {
        // up and over to where the player was, and down on him
        const a = this.attack!;
        if (!this.struck && this.t >= a.at) {
          this.struck = true;
          const time = 0.78;
          b.vel.set((to.x / time) * 0.92, b.gravity * time * 0.5 + to.y / time, (to.z / time) * 0.92);
          b.pos.y += 0.06;
          b.grounded = false;
        }
        if (this.struck) {
          b.move(dt);
          this.face(to, dt, 3);
          if (b.grounded) {
            g.fx.ring(b.pos.add(new Vector3(0, 0.1, 0)), 3.6);
            g.fx.burst('dust', b.pos, Vector3.UpReadOnly, 2);
            g.things.blast(b.pos, 3, 1);
            g.fx.shake = Math.max(g.fx.shake, 0.8 / (1 + flat * 0.2));
            sound.play(this.fig.kind.id === 'rastaman' ? 'Rasta_Land' : 'thud', { at: b.pos, volume: 1.2 });
            const now = Vector3.Distance(p.body.pos, b.pos);
            if (now < 3.4 && p.body.grounded) p.hurt(a.damage * (now < 1.8 ? 1 : 0.6), b.pos, this);
            this.cool = a.rest;
            b.vel.setAll(0);
            this.set('hunt');
          }
        } else this.face(to, dt);
        this.pose(0, dt);
        return;
      }
      case 'fuse':
        this.fig.play('jump_in', { rate: 0.8 });
        this.white = Math.max(this.white, (this.t * 12) % 1 > 0.5 ? 0.7 : 0);
        if (this.t > 0.55) return g.explode(this);
        break;
      case 'hurt':
        if (this.t > 0.42 + this.shaken * 0.1) this.set('hunt');
        break;
      case 'block':
        this.face(to, dt);
        if (this.t > 0.4) { this.cool = Math.min(this.cool, 0.15); this.set('hunt'); }
        break;
      case 'gloat':
        this.face(to, dt);
        this.fig.play(this.def.laugh ?? this.def.taunt ?? this.def.idle, { loop: true });
        break;
    }

    // walking, pushed back, falling
    const slip = Math.exp(-dt * (b.grounded ? 9 : 1));
    if (this.state === 'hurt' || this.state === 'block') { b.vel.x *= slip; b.vel.z *= slip; }
    else {
      const k = Math.min(1, dt * 10);
      b.vel.x += (wx - b.vel.x) * k;
      b.vel.z += (wz - b.vel.z) * k;
    }
    // (the ledge of a roof is an edge to those who walk round you)
    if (b.grounded && this.state === 'hunt') {
      T.copyFrom(b.vel).scaleInPlace(0.18).addInPlace(b.pos);
      if (b.pos.y - g.place.solid.floor(T.x, T.z, b.pos.y + 0.5) > 2.7) { b.vel.x = b.vel.z = 0; }
    }
    b.move(dt);
    if (b.pos.y < g.place.info.floor) return this.die(null, Vector3.ZeroReadOnly, false);
    this.pose(Math.hypot(b.vel.x, b.vel.z), dt);
  }

  /** Down, whole: flies back, falls, lies, and is gone after a while */
  private lie(dt: number): void {
    if (this.downT < 0) return;
    const b = this.body, was = b.grounded, fell = -b.vel.y;
    this.downT += dt;
    if (this.downT < 5) {
      const k = Math.exp(-dt * (b.grounded ? 5 : 0.4));
      b.vel.x *= k;
      b.vel.z *= k;
      b.move(dt);
      if (b.grounded && !was && fell > 1.5) {
        sound.play({ manolo: 'Manolo_Land', scotty: 'Scotty_DeathLand', willy: 'Willy_DeathLand', fatsy: 'Fatzy_Land' }[this.fig.kind.id] ?? 'thud', { at: b.pos });
        this.game.fx.burst('dust', b.pos, Vector3.UpReadOnly, 0.8);
      }
    } else b.pos.y -= dt * 0.5;
    this.white = Math.max(0, this.white - dt * 7);
    this.fig.flash(this.white);
    this.fig.update(dt);
    this.fig.place(b.pos, this.fig.yaw);
    if (!this.fig.has('die') && !this.fig.has('death')) {
      this.tilt = Math.min(1.5, this.tilt + dt * (1 + this.tilt * 5) * 1.6);
      this.fig.root.rotationQuaternion = Quaternion.RotationYawPitchRoll(this.fig.yaw, -this.tilt, 0);
      this.fig.root.position.y += Math.sin(this.tilt) * 0.16;
    }
    if (this.downT > 7) this.game.bury(this);
  }

  private pose(v: number, dt: number): void {
    // (their steps, when they are near)
    if (this.body.grounded && v > 0.6 && this.far < 14) {
      this.pace += v * dt;
      if (this.pace > (this.def.radius > 0.44 ? 1.25 : 1.0)) { this.pace = 0; sound.play(`Pal_Foot${1 + Math.floor(Math.random() * 4)}`, { at: this.body.pos, volume: 0.3, rate: this.def.radius > 0.44 ? 0.75 : 1 }); }
    }
    if (this.state === 'hunt') {
      if (v > 0.35) this.fig.play(this.def.walk, { rate: Math.max(0.5, Math.min(2.2, v / this.def.pace)), loop: true });
      else this.fig.play(this.def.idle, { loop: true });
    }
    this.fig.place(this.body.pos, this.fig.yaw);
    this.fig.update(dt);
  }

  private begin(a: Attack): void {
    this.attack = a;
    this.set(a.kind === 'leap' ? 'leap' : 'attack');
    this.turn = true;
    this.fig.play(a.clip, { rate: a.rate ?? 1, again: true, blend: 0.08, loop: a.kind === 'leap' && this.fig.kind.id !== 'rastaman' });
    if (a.sound) sound.play(a.sound, { at: this.body.pos });
  }

  private stagger(time: number): void {
    this.set('hurt');
    this.t = -time + 0.42;
    this.fig.play(this.def.hurt ?? (this.fig.has('beaten') ? 'beaten' : this.def.idle), { again: true, blend: 0.05, rate: 0.7, loop: !this.def.hurt });
  }

  /** A blow. `sweep`: which way the blade went (world); null: not a blade. `blunt`: a fist or something thrown, that knocks him back so fast */
  hit(damage: number, from: Vector3, sweep: Vector3 | null, heavy = false, blunt = 0): 'hit' | 'block' | 'kill' {
    const g = this.game;
    if (this.state === 'dead') return 'hit';
    this.alarm();
    const push = this.body.pos.subtract(from);
    push.y = 0;
    push.normalize();
    const front = Math.sin(this.fig.yaw) * push.x + Math.cos(this.fig.yaw) * push.z < -0.2;
    if (this.def.block && !heavy && front && (this.state === 'hunt' || this.state === 'notice') && Math.random() < this.def.block.chance) {
      this.set('block');
      this.fig.play(this.def.block.clip, { again: true, blend: 0.05 });
      this.body.vel.copyFrom(push.scale(3));
      return 'block';
    }
    this.hp -= damage;
    this.white = 1;
    this.shaken += damage + (blunt > 5 ? 2 : 0);
    if (this.hp <= 0) {
      if (this.lit) { g.explode(this); return 'kill'; }
      if (blunt) this.fall(push, blunt);
      else this.die(sweep, push, true);
      return 'kill';
    }
    sound.play(this.def.sounds.hurt ?? 'thud', { at: this.body.pos, vary: 0.2 });
    if (this.shaken >= this.def.poise && this.state !== 'leap') {
      this.shaken = 0;
      this.stagger(this.def.boss ? 0.35 : 0.5);
      this.body.vel.copyFrom(push.scale(this.def.boss ? 2 : Math.max(4.5, blunt)));
      if (blunt > 5 && !this.def.boss) { this.body.vel.y = 3.2; this.body.grounded = false; }
    }
    return 'hit';
  }

  /** Beaten with no blade: knocked off his feet */
  private fall(push: Vector3, hard: number): void {
    this.state = 'dead';
    this.turn = false;
    this.downT = 0;
    this.body.vel.set(push.x * Math.max(3, hard), 3.4, push.z * Math.max(3, hard));
    this.body.grounded = false;
    this.fig.play(this.fig.has('die') ? 'die' : this.fig.has('death') ? 'death' : this.def.idle, { again: true, blend: 0.06 });
    sound.play(this.def.sounds.die ?? 'thud', { at: this.body.pos });
    this.game.killed(this, true, true);
  }

  die(sweep: Vector3 | null, push: Vector3, near: boolean): void {
    if (this.state === 'dead') return;
    const g = this.game;
    this.state = 'dead';
    this.turn = false;
    this.fig.flash(0);
    if (near) {
      sound.play(this.def.sounds.die ?? 'splat', { at: this.body.pos });
      const chest = this.chest;
      // the cut runs along the way the blade went, seen edge on from the player
      const s = sweep ?? Vector3.Cross(Vector3.UpReadOnly, push).normalize();
      const view = push.lengthSquared() > 0.01 ? push : new Vector3(0, 0, 1);
      const n = Vector3.Cross(s, view).normalize();
      if (n.y < 0) n.scaleInPlace(-1);
      this.fig.settle();
      if (g.pieces.cut(this.fig, chest.add(new Vector3(0, -0.12 * Math.random(), 0)), n, push, g.place)) this.fig.show(false);
      g.fx.burst('splash', chest, push.scale(0.6).add(s.scale(0.5)).add(new Vector3(0, 0.6, 0)));
      g.fx.stain(this.body.pos.x + push.x * 0.4, this.body.pos.y, this.body.pos.z + push.z * 0.4, 0.9 + Math.random() * 0.5);
      sound.play('splat', { at: this.body.pos });
    }
    g.killed(this, near);
  }

  /** The player begins again: back to his post, whole */
  home0(): void {
    this.body.pos.copyFrom(this.home);
    this.body.vel.setAll(0);
    this.hp = this.maxHp;
    this.lit = false;
    this.fig.flash(0);
    this.fig.play(this.def.idle, { loop: true });
    this.set('idle');
    this.fig.place(this.body.pos);
  }

  dispose(): void {
    const g = this.game;
    g.forget(this.fig.meshes);
    this.fig.dispose();
  }
}
