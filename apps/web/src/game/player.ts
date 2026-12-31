import { Vector3 } from '@babylonjs/core';
import { Chase } from './chase.ts';
import type { Hero, Hold, Load } from './hero.ts';
import type { Foe } from './foes.ts';
import type { Game } from './game.ts';
import { during, FISTS, FLASH, HOLDS, HURL, LIFT, LOB, mix, MOVES, QUAKE, READY, SPIN, SWORD, THROW, VOLLEY, type Move } from './moves.ts';
import { Body } from './solid.ts';
import { sound } from './sound.ts';
import { isMonkey, MATES, TEAM, type Monkey } from './team.ts';
import { Things, type Thing } from './things.ts';

export type Fighter = 'ninja' | 'sean' | 'mutant' | Monkey;

/** The ninja without his sword, nobody near: his arms hang */
const RELAX: Hold = { ...READY.ninja!, r: [0.33, -0.76, 0.12], blade: [0.1, 0.25, 0.95], edge: [0, -1, 0.2], l: [-0.33, -0.76, 0.12], fingers: [0.05, -0.97, 0.2], palm: [0.95, 0, 0.1], turn: 0, curl: 0.6 };

interface About { walk: number; run: number; jump: number; jumps: number; eye: number; reach: number }
/** The monkeys are all alike in this */
const MONKEY: About = { walk: 4.7, run: 7.9, jump: 7.7, jumps: 1, eye: 1.5, reach: 2.2 };
const ABOUT: Record<Fighter, About> = {
  ninja: { walk: 4.4, run: 7.2, jump: 7.2, jumps: 2, eye: 1.7, reach: 2.9 },
  sean: { walk: 4.9, run: 8.4, jump: 8.0, jumps: 1, eye: 1.62, reach: 2.4 },
  // (slow, but little of what hits him gets through)
  mutant: { walk: 4.3, run: 7.0, jump: 7.4, jumps: 1, eye: 1.72, reach: 2.7 },
  ...(Object.fromEntries(TEAM.map((id) => [id, MONKEY])) as Record<Monkey, About>),
};
/** What is carried over the head; the rest before the chest */
const HIGH = /crate|drum|tyre/;
interface Said { hurt: () => string; die: string; throw: () => string; rate: number }
const SAID: Record<Fighter, Said> = {
  ...(Object.fromEntries(TEAM.map((id) => [id, { hurt: () => `Sean_Damage${1 + Math.floor(Math.random() * 4)}`, die: 'Sean_Die', throw: () => 'swish', rate: MATES[id].pitch }])) as Record<Monkey, Said>),
  ninja: { hurt: () => 'punch', die: 'Sean_Die', throw: () => 'swish', rate: 0.8 },
  sean: { hurt: () => `Sean_Damage${1 + Math.floor(Math.random() * 4)}`, die: 'Sean_Die', throw: () => `Sean_Throw${1 + Math.floor(Math.random() * 3)}`, rate: 1 },
  mutant: { hurt: () => `Rasta_Damage${1 + Math.floor(Math.random() * 2)}`, die: 'Rasta_Die', throw: () => 'swish', rate: 0.9 },
};

/** The player: walks, runs, jumps, climbs, strikes; the camera goes behind him. */
export class Player {
  readonly body: Body;
  readonly hero: Hero;
  readonly about: About;
  /** One of the team: bare hands, and something to throw */
  readonly monkey: boolean;
  /** Which way the camera looks, and up or down */
  yaw = 0;
  pitch = -0.2;
  /** Which way he himself is turned */
  facing = 0;
  health = 100;
  meter = 30;
  dead = false;
  readonly eye = new Vector3();
  private lift = 0;
  private bob = 0;
  readonly chase: Chase;
  /** The sword is in his hand; if not, he has his fists, and both hands to carry with */
  armed = true;
  carry: Thing | null = null;
  private carryT = 0;
  /** Wants the sword away (or out) as soon as his hands are free: for so long still */
  private wantSword = 0;
  private readonly carryAt = new Vector3();
  /** The mutant bounds at them, and the ground shakes where he comes down */
  private bounding = false;
  /** The ninja's great leap, as in the demo: crouches, shoots up, opens his arms, wheels them, falls */
  private fly: { t: number; up: boolean } | null = null;
  private flyCool = 0;
  private onBack = false;
  /** Falling, and not of his own will: for how long already */
  private dropT = -1;
  /** Lies flat after it, and gets up */
  private flatT = -1;
  private jumps = 0;
  private coyote = 0;
  private wantJump = 0;
  private dashT = -1;
  private dashDir = new Vector3();
  dashCool = 0;
  private stroke?: Move;
  private strokeT = 0;
  private strokeFrom: Hold;
  private row = 0;
  private queued = false;
  private lastStroke = 9;
  private struck = new Set<unknown>();
  private hold: Hold;
  guard = false;
  private guardT = 0;
  charge = 0;
  bladeAway = false;
  /** The cucumber is out and has not come back yet */
  cucumberAway = false;
  private climb?: { from: Vector3; to: Vector3; t: number; long: number };
  private readonly safe = new Vector3();
  private safeT = 0;
  private hurtT = 9;
  private step = 0;
  private wasDown = true;
  private fallV = 0;
  private deadT = 0;

  constructor(readonly game: Game, readonly who: Fighter, hero: Hero, at: Vector3, yaw: number) {
    this.about = ABOUT[who];
    this.monkey = isMonkey(who);
    this.hero = hero;
    this.body = new Body(game.place.solid, who === 'mutant' ? 0.35 : 0.33, who === 'mutant' ? 1.8 : 1.72, 0.5);
    this.armed = who !== 'mutant' && !this.monkey;
    this.hold = this.strokeFrom = READY[who]!;
    this.body.more = (x, z, top) => game.things.floor(x, z, top);
    this.chase = new Chase(this);
    this.spawn(at, yaw);
  }

  spawn(at: Vector3, yaw: number): void {
    this.body.pos.copyFrom(at);
    const y = this.game.place.solid.floor(at.x, at.z, at.y + 1);
    if (y > -Infinity) this.body.pos.y = y;
    this.body.vel.setAll(0);
    this.body.grounded = true;
    this.yaw = this.facing = yaw;
    this.lift = 0;
    this.fly = null;
    this.dropT = this.flatT = -1;
    this.safe.copyFrom(this.body.pos);
    this.stroke = this.climb = undefined;
    this.dashT = -1;
    this.eyes();
    this.chase.cut();
    this.chase.update(0);
    this.pose(0, 0);
  }

  /** The way he is turned, over the ground */
  get ahead(): Vector3 {
    return new Vector3(Math.sin(this.facing), 0, Math.cos(this.facing));
  }

  /** (right-handed: looking along +z, right is -x) */
  get right(): Vector3 {
    return new Vector3(-Math.cos(this.facing), 0, Math.sin(this.facing));
  }

  /** The way the camera looks */
  get look(): Vector3 {
    const c = Math.cos(this.pitch);
    return new Vector3(Math.sin(this.yaw) * c, Math.sin(this.pitch), Math.cos(this.yaw) * c);
  }

  /** Right in the picture */
  get side(): Vector3 {
    return new Vector3(-Math.cos(this.yaw), 0, Math.sin(this.yaw));
  }

  /** Where a throw goes: at whoever is near the middle of the picture, or before him; else where the camera looks */
  get aim(): Vector3 {
    const g = this.game, look = this.look, from = this.eye;
    let best: Foe | null = null, most = 0.9;
    for (const f of g.foes) {
      if (!f.alive) continue;
      const d = f.chest.subtract(from), l = d.length();
      if (l > 24) continue;
      const a = Math.max(Vector3.Dot(d, look) / l, l < 9 ? Vector3.Dot(d, this.ahead) / l - 0.02 : 0);
      if (a > most && g.place.solid.sees(from, f.chest)) { most = a; best = f; }
    }
    if (best) return best.chest.subtract(from).normalize();
    // (from his hand to what the middle of the picture shows)
    const cam = g.stage.camera.position, far = cam.add(look.scale(30));
    return Vector3.Lerp(cam, far, Math.max(0.2, g.place.solid.ray(cam.add(look.scale(this.chase.back)), far))).subtract(from).normalize();
  }

  get busy(): boolean {
    return !!this.stroke;
  }

  get climbing(): boolean {
    return !!this.climb;
  }

  get throwing(): boolean {
    return this.stroke === THROW || this.stroke === LOB;
  }

  /** Flat on the ground, or flying: nothing else can be done */
  get helpless(): boolean {
    return this.flatT >= 0 || !!this.fly || this.dropT > 0.12;
  }

  /** What came of it: hurt, warded off, or turned back on whoever struck */
  hurt(damage: number, from: Vector3, by?: Foe): 'hit' | 'block' | 'parry' | 'miss' {
    const g = this.game;
    if (this.dead || g.over || this.hurtT < 0.35 || (this.dashT >= 0 && this.dashT < 0.26) || this.stroke === FLASH || this.stroke === SPIN || this.stroke === VOLLEY) return 'miss';
    const d = from.subtract(this.body.pos);
    d.y = 0;
    d.normalize();
    const front = Vector3.Dot(d, this.ahead) > 0.2;
    if (this.guard && front) {
      g.fx.burst(this.armed ? 'spark' : 'dust', this.eye.add(this.ahead.scale(0.8)).add(new Vector3(0, -0.15, 0)), d, this.armed ? 1 : 0.4);
      sound.play(this.armed ? 'clang' : 'punch', { rate: this.guardT < 0.24 ? 1.25 : 0.9 });
      g.fx.shake = Math.max(g.fx.shake, 0.2);
      g.input.rumble(0.2, 0.7, 90);
      if (this.guardT < 0.24 && this.armed) {
        this.gain(14);
        g.stop(0.09);
        g.say('PARRY');
        return 'parry';
      }
      this.health -= damage * (this.armed ? 0.12 : 0.3);
      this.body.vel.subtractInPlace(d.scale(3));
      return this.health <= 0 ? (this.die(), 'hit') : 'block';
    }
    this.health -= damage * g.ease * (this.who === 'mutant' ? 0.7 : 1);
    this.hurtT = 0;
    this.charge = 0;
    if (this.carry) this.drop();
    g.input.rumble(0.8, 0.5, 220);
    this.hero.hit(Vector3.Dot(d, this.right) > 0 ? 1 : -1);
    this.body.vel.subtractInPlace(d.scale(by ? 4 : 3));
    g.fx.shake = Math.max(g.fx.shake, 0.55);
    g.wound(Math.atan2(Vector3.Dot(d, this.side), Vector3.Dot(d, new Vector3(Math.sin(this.yaw), 0, Math.cos(this.yaw)))));
    sound.play(SAID[this.who].hurt(), { volume: 1, rate: this.who === 'mutant' ? 1 : this.monkey ? SAID[this.who].rate : 0.75 });
    if (this.health <= 0) this.die();
    return 'hit';
  }

  private die(): void {
    this.health = 0;
    this.dead = true;
    this.deadT = 0;
    this.stroke = undefined;
    if (this.carry) this.drop();
    sound.play(SAID[this.who].die, { rate: SAID[this.who].rate });
    this.game.died();
  }

  gain(v: number): void {
    this.meter = Math.min(100, this.meter + v);
  }

  heal(v: number): void {
    this.health = Math.min(100, this.health + v);
  }

  update(dt: number): void {
    const g = this.game, inp = g.input, b = this.body;
    if (this.dead) {
      this.deadT += dt;
      b.vel.x *= Math.exp(-dt * 5);
      b.vel.z *= Math.exp(-dt * 5);
      b.move(dt);
      this.yaw += dt * 0.12;
      this.eyes();
      this.chase.update(dt);
      this.pose(dt, 0);
      return;
    }
    this.hurtT += dt;
    this.dashCool -= dt;
    this.lastStroke += dt;
    if (this.hurtT > 6 && this.health < 40) this.health = Math.min(40, this.health + dt * 4);
    this.flyCool -= dt;
    if (this.flatT >= 0) {
      this.flatT += dt;
      // (whoever is in a hurry gets up sooner)
      if (this.flatT > 2.3 || (this.flatT > 1.35 && (Math.hypot(...inp.walk) > 0.4 || inp.pressed('jump')))) this.flatT = -1;
    }

    // ---- walking
    const [f, s] = inp.walk;
    const fast = inp.run && Math.hypot(f, s) > 0.3 && !this.guard && this.charge <= 0;
    const heavy = this.carry ? Math.max(0.55, 1 - this.carry.mass / 60) : 1;
    const speed = (fast ? this.about.run : this.about.walk) * (this.guard ? 0.5 : 1) * (this.charge > 0 ? 0.7 : 1) * heavy * (this.flatT >= 0 || (this.fly && !this.fly.up) ? 0 : 1);
    const want = new Vector3(Math.sin(this.yaw), 0, Math.cos(this.yaw)).scale(f * speed).add(this.side.scale(s * speed));
    if (this.climb) {
      const c = this.climb;
      c.t += dt;
      const k = Math.min(1, c.t / c.long);
      const up = Math.min(1, k / 0.7), fw = Math.max(0, (k - 0.45) / 0.55);
      b.pos.set(c.from.x + (c.to.x - c.from.x) * fw, c.from.y + (c.to.y - c.from.y) * (1 - (1 - up) ** 2), c.from.z + (c.to.z - c.from.z) * fw);
      if (k >= 1) {
        this.climb = undefined;
        b.pos.copyFrom(c.to);
        b.vel.copyFrom(want).scaleInPlace(0.6);
        b.grounded = true;
      }
    } else {
      if (this.dashT >= 0) {
        this.dashT += dt;
        const k = Math.max(0, 1 - this.dashT / 0.24);
        b.vel.x = this.dashDir.x * (speed + 13 * k);
        b.vel.z = this.dashDir.z * (speed + 13 * k);
        if (b.vel.y < 0) b.vel.y *= 0.5;
        if (this.dashT > 0.24) this.dashT = -1;
      } else {
        const a = b.grounded ? 14 : this.dropT > 0.12 ? 1.6 : 4.5;
        const k = Math.min(1, dt * a);
        b.vel.x += (want.x - b.vel.x) * k;
        b.vel.z += (want.z - b.vel.z) * k;
      }
      this.coyote = b.grounded ? 0.12 : this.coyote - dt;
      if (b.grounded) this.jumps = 0;
      this.wantJump = inp.pressed('jump') && !this.helpless ? 0.14 : this.wantJump - dt;
      this.soar(dt, want);
      if (this.wantJump > 0) {
        if (this.coyote > 0) this.jump(this.about.jump);
        else if (!this.tryClimb(want) && this.jumps < this.about.jumps && inp.pressed('jump')) {
          this.jump(this.about.jump * 0.95);
          this.jumps = this.about.jumps;
          sound.play('swish', { volume: 0.7, rate: 0.8 });
        }
      } else if (!b.grounded && inp.held.has('jump') && b.vel.y < 4 && !this.fly) this.tryClimb(want);
      if (inp.pressed('dash') && this.dashCool <= 0 && !this.helpless) {
        this.dashDir = want.lengthSquared() > 0.5 ? want.normalizeToNew() : this.ahead;
        this.dashT = 0;
        this.dashCool = 0.75;
        sound.play('SwooshOut', { volume: 0.5, rate: 1.3 });
      }
      this.fallV = b.vel.y;
      b.move(dt);
      this.lift += b.stepped;
      if (b.grounded && !this.wasDown) {
        const v = -this.fallV;
        if (this.bounding) this.pound();
        else if (this.who === 'ninja' && this.dropT > 0.12 && v > 10.5) this.crash();
        else {
          if (v > 3) sound.play(v > 9 ? 'E_Sean_Land' : 'step', { volume: Math.min(1, v / 9) });
          if (v > 9) { g.fx.burst('dust', b.pos); g.input.rumble(0.4, 0.1, 100); }
          if (v > 13.9 && (this.who === 'sean' || this.monkey)) this.hurt(8, b.pos.add(this.ahead));
        }
        this.dropT = -1;
        this.fly = null;
      }
      this.wasDown = b.grounded;
    }
    this.lift *= Math.exp(-dt * 14);

    // where he last stood well: from there it goes on after a fall
    this.safeT -= dt;
    if (b.grounded && this.safeT <= 0 && this.steady()) {
      this.safe.copyFrom(b.pos);
      this.safeT = 0.4;
    }
    if (b.pos.y < g.place.info.floor) {
      b.pos.copyFrom(this.safe);
      b.vel.setAll(0);
      this.hurtT = 9;
      this.dropT = -1;
      this.fly = null;
      if (this.carry) this.drop();
      this.chase.cut();
      this.health = Math.max(1, this.health - 12);
      g.blink();
    }

    // ---- steps
    const v = Math.hypot(b.vel.x, b.vel.z);
    const walks = b.grounded && v > 0.6 && this.dashT < 0;
    if (walks) {
      this.bob += dt * (3.6 + v * 0.95);
      if (Math.floor(this.bob / Math.PI) !== this.step) {
        this.step = Math.floor(this.bob / Math.PI);
        sound.play(this.who === 'sean' ? `Sean_Jog_${'abcd'[((this.step % 4) + 4) % 4]}` : 'step', { volume: fast ? 0.42 : 0.24, vary: 0.2 });
      }
    }
    this.hands(dt);
    this.fight(dt);
    this.turn(dt, want);
    this.eyes();
    this.chase.update(dt);
    this.pose(dt, v);
  }

  /** The ninja's great leap, and what comes of it; and whoever steps off a roof falls the same way */
  private soar(dt: number, want: Vector3): void {
    const b = this.body, g = this.game;
    if (this.who === 'mutant') return this.bound(want);
    if (this.who !== 'ninja') return void (g.input.pressed('fly') && g.say(`${isMonkey(this.who) ? MATES[this.who].name.toUpperCase() : 'SEAN'} CANNOT FLY`));
    if (g.input.pressed('fly') && b.grounded && !this.fly && this.flyCool <= 0 && !this.helpless && !this.stroke) {
      if (this.carry) this.drop();
      this.guard = false;
      this.fly = { t: 0, up: false };
      this.flyCool = 1;
      sound.play('Sean_Crouch', { volume: 0.7 });
    }
    const f = this.fly;
    if (f) {
      f.t += dt;
      if (!f.up && f.t > 0.34) {
        f.up = true;
        // (as high as there is air over him)
        const room = Math.min(10.5, g.place.solid.ceiling(b.pos.x, b.pos.z, b.pos.y + 1.9) - b.pos.y - 2.1);
        b.vel.y = Math.sqrt(2 * b.gravity * Math.max(1.2, room));
        b.vel.x = want.x * 0.9;
        b.vel.z = want.z * 0.9;
        b.grounded = false;
        this.coyote = 0;
        this.jumps = 9;
        sound.play('Intro_Jump', { volume: 1 });
        sound.play('swish', { rate: 0.55, volume: 1.4 });
        g.fx.burst('dust', b.pos, Vector3.UpReadOnly, 1.6);
        g.fx.ring(b.pos.add(new Vector3(0, 0.1, 0)), 2.4, '#8fb0ff', 0.35);
        g.input.rumble(0.7, 0.4, 180);
      }
      // at the top he hangs a moment, arms open
      if (f.up && b.vel.y < 2.4 && b.vel.y > -2.2) b.vel.y += b.gravity * 0.72 * dt;
      if (f.up && b.vel.y <= -2.2) { this.fly = null; this.wheel(); }
    } else if (!b.grounded && !this.climb && this.dropT < 0) {
      // stepped off an edge with nothing near below, or fell far
      const deep = b.pos.y - g.place.solid.floor(b.pos.x, b.pos.z, b.pos.y + 0.3);
      if ((this.jumps === 0 && this.coyote <= 0 && deep > 3 && b.vel.y < -1) || (b.vel.y < -9 && deep > 2)) this.wheel();
    }
    if (this.dropT >= 0) this.dropT += dt;
  }

  /** The mutant's leap: a long flat one, at whoever stands before him */
  private bound(want: Vector3): void {
    const g = this.game, b = this.body;
    if (!g.input.pressed('fly') || !b.grounded || this.stroke || this.flyCool > 0) return;
    this.flyCool = 1.6;
    this.guard = false;
    const foe = g.nearest(11, want.lengthSquared() > 1 ? Math.atan2(want.x, want.z) : this.facing, 0.5, 4), time = 0.74;
    const d = foe ? foe.body.pos.subtract(b.pos) : (want.lengthSquared() > 1 ? want.normalizeToNew() : this.ahead).scale(6.5);
    const l = Math.max(0.01, Math.hypot(d.x, d.z)), far = foe ? Math.max(0, l - 0.7) : l;
    this.facing = Math.atan2(d.x, d.z);
    b.vel.set((d.x / l) * (far / time), (b.gravity * time) / 2, (d.z / l) * (far / time));
    b.grounded = false;
    this.coyote = 0;
    this.jumps = 9;
    this.bounding = true;
    sound.play('Rasta_Jump');
    g.fx.burst('dust', b.pos, Vector3.UpReadOnly, 1.4);
    g.input.rumble(0.5, 0.3, 140);
  }

  private pound(): void {
    this.bounding = false;
    this.quake(3.6, 2, 0.6);
  }

  /** The ground jumps under everybody within `reach` */
  private quake(reach: number, damage: number, force: number): void {
    const g = this.game, b = this.body.pos, at = b.add(this.ahead.scale(0.8));
    g.fx.ring(at.add(new Vector3(0, 0.1, 0)), reach, '#ffd860', 0.4);
    g.fx.burst('dust', at, Vector3.UpReadOnly, 2.4);
    g.fx.shake = Math.max(g.fx.shake, force);
    g.input.rumble(1, 0.7, 340);
    g.things.blast(at, reach, force * 1.6);
    sound.play('Rasta_Land', { volume: 1.1 });
    sound.play('thud', { volume: 1.3, rate: 0.8 });
    for (const f of g.foes) if (f.alive && Math.abs(f.body.pos.y - b.y) < 1.6 && Vector3.Distance(f.body.pos, at) < reach) f.hit(f === g.boss ? Math.ceil(damage * 0.7) : damage, b, null, true, 7);
  }

  /** Loses his footing in the air: wheels his arms, then falls */
  private wheel(): void {
    this.dropT = 0;
    this.stroke = undefined;
    this.guard = false;
    this.hero.swinging = false;
    if (this.carry) this.drop();
    sound.play('Pal_SeanHuh', { rate: 0.85, volume: 0.7 });
  }

  /** Down flat on the stones, as he lands in the alley */
  private crash(): void {
    const g = this.game, b = this.body;
    this.flatT = 0;
    this.hero.figure.play('land', { again: true, blend: 0.03 });
    this.hero.figure.time = 0.276;
    b.vel.setAll(0);
    sound.play('Sean_DieLand');
    sound.play('thud', { volume: 1.2 });
    g.fx.burst('dust', b.pos, Vector3.UpReadOnly, 2.2);
    g.fx.ring(b.pos.add(new Vector3(0, 0.1, 0)), 3.2);
    g.fx.shake = Math.max(g.fx.shake, 0.6);
    g.input.rumble(1, 0.6, 320);
    g.things.blast(b.pos, 2.4, 1);
    for (const f of g.foes) if (f.alive && Vector3.Distance(f.body.pos, b.pos) < 2.2) f.hit(3, b.pos, null, true, 6);
  }

  // ---------------------------------------------------------------- hands full, hands empty

  private hands(dt: number): void {
    const g = this.game, inp = g.input, t = this.carry;
    if (t) {
      this.carryT += dt;
      // (where it is, his hands say: hero.ts)
    }
    // (in the demo it is on his back when he flies)
    if (this.who === 'ninja' && this.armed && this.onBack !== this.helpless) { this.onBack = this.helpless; this.hero.arm(!this.onBack); }
    if (this.helpless || this.climb) return;
    this.wantSword = inp.pressed('sword') ? 0.7 : this.wantSword - dt;
    if (this.who === 'mutant' || this.monkey) this.wantSword = 0;
    if (this.wantSword > 0 && !this.bladeAway && !this.stroke && this.charge <= 0) {
      this.wantSword = 0;
      if (this.carry) this.drop();
      this.begin(SWORD);
      sound.play(this.armed ? 'sheathe' : 'draw');
    }
    if (inp.pressed('use')) {
      if (this.carry) { if (!this.stroke) this.drop(); }
      else if (g.things.near && !g.asked) {
        if (this.armed || this.bladeAway) { g.say('PUT YOUR SWORD AWAY FIRST'); sound.play('CancelBeep', { volume: 0.4 }); }
        else if (!this.stroke) {
          this.carry = g.things.near;
          this.carryAt.copyFrom(this.carry.root.position);
          this.carryT = 0;
          this.facing = Math.atan2(this.carryAt.x - this.body.pos.x, this.carryAt.z - this.body.pos.z);
          g.things.lift(this.carry);
          this.begin(LIFT);
        }
      }
    }
  }

  /** Lets it fall before his feet */
  drop(): void {
    const t = this.carry;
    if (!t) return;
    this.carry = null;
    const to = this.body.pos.add(this.ahead.scale(0.45 + Math.max(t.half.x, t.half.z)));
    if (this.game.place.solid.sees(this.eye, to.add(new Vector3(0, 0.6, 0)))) t.root.position.set(to.x, this.body.pos.y + Math.max(0.9, t.half.y + 0.1), to.z);
    this.game.things.release(t, this.body.vel.scale(0.4), false);
  }

  /** Throws it: at whoever is before him, or just far */
  private hurl(): void {
    const t = this.carry, g = this.game;
    if (!t) return;
    this.carry = null;
    // (not through a wall that he stands against)
    if (!g.place.solid.sees(this.eye, t.root.position.add(this.ahead.scale(0.2)))) t.root.position.copyFrom(this.eye).addInPlaceFromFloats(0, 0.45, 0);
    const speed = Math.max(11, 18 - t.mass * 0.24) * (this.who === 'mutant' ? 1.25 : 1);
    const foe = g.nearest(17, this.facing, 0.8, 5);
    const v = foe ? Things.arc(t.root.position, foe.chest.add(foe.body.vel.scale(0.25)), speed) : this.ahead.scale(speed * 0.9).add(new Vector3(0, 3.4, 0));
    g.things.release(t, v, true);
    sound.play('SwooshOut', { volume: 0.7, rate: 0.9 });
    sound.play(SAID[this.who].throw(), { rate: this.who === 'sean' ? 1 : 0.7, volume: 0.8 });
    g.input.rumble(0.3, 0.3, 90);
  }

  /** He turns to where he runs; in a fight to whom he fights */
  private turn(dt: number, want: Vector3): void {
    if (this.flatT >= 0 || this.stroke === VOLLEY) return;
    let to = this.facing, rate = 13;
    if (this.stroke === HURL) { const foe = this.game.nearest(17, this.facing, 0.7, 5); if (foe) to = Math.atan2(foe.body.pos.x - this.body.pos.x, foe.body.pos.z - this.body.pos.z); }
    else if (this.stroke === SWORD || this.stroke === LIFT) { if (want.lengthSquared() > 0.5) to = Math.atan2(want.x, want.z); }
    else if (this.stroke || this.guard || this.charge > 0) {
      if (this.charge > 0 || this.throwing) { const a = this.aim; to = Math.atan2(a.x, a.z); }
      else {
        const foe = this.mark(this.guard ? 9 : 3.8, want);
        if (foe) to = Math.atan2(foe.body.pos.x - this.body.pos.x, foe.body.pos.z - this.body.pos.z);
        else if (this.guard) to = this.yaw;
        else if (want.lengthSquared() > 1 && this.strokeT < 0.12) to = Math.atan2(want.x, want.z);
      }
      rate = 22;
    } else if (this.dashT >= 0) to = Math.atan2(this.dashDir.x, this.dashDir.z);
    else if (want.lengthSquared() > 0.5) to = Math.atan2(want.x, want.z);
    const d = Math.atan2(Math.sin(to - this.facing), Math.cos(to - this.facing));
    this.facing += d * Math.min(1, dt * rate);
  }

  /** Whom he means: the nearest one on the side he is pushed towards, or before him */
  private mark(reach: number, want: Vector3): Foe | null {
    const way = want.lengthSquared() > 1 ? Math.atan2(want.x, want.z) : this.facing;
    return this.game.nearest(reach, way, -0.1) ?? this.game.nearest(Math.min(reach, 2.6), way, -1.1);
  }

  private jump(v: number): void {
    this.body.vel.y = v;
    this.body.grounded = false;
    this.coyote = 0;
    this.wantJump = 0;
    this.jumps++;
    if (this.jumps === 1) sound.play(this.who === 'sean' ? 'Sean_Jump' : 'step', { volume: 0.6 });
  }

  /** Ground all round, so that he does not come back to the very edge */
  private steady(): boolean {
    const p = this.body.pos, sol = this.game.place.solid;
    return [[0.7, 0], [-0.7, 0], [0, 0.7], [0, -0.7]].every(([x, z]) => Math.abs(sol.floor(p.x + x!, p.z + z!, p.y + 0.5) - p.y) < 0.5);
  }

  /** Up on whatever is before him, if it is not higher than he reaches */
  private tryClimb(want: Vector3): boolean {
    if (want.lengthSquared() < 1) return false;
    const p = this.body.pos, sol = this.game.place.solid, w = want.normalizeToNew();
    for (const d of [0.55, 0.8]) {
      const x = p.x + w.x * d, z = p.z + w.z * d;
      const y = sol.floor(x, z, p.y + 2.15);
      if (!(y > p.y + 0.45)) continue;
      if (sol.ceiling(x, z, y + 0.1) - y < 1.75 || sol.ceiling(p.x, p.z, p.y + 1.6) < y + 1.7) continue;
      const to = new Vector3(x, y, z);
      const ball = new Vector3(x, y + 0.9, z);
      if (sol.push(ball, 0.3) > 0.12) continue;
      to.x = ball.x;
      to.z = ball.z;
      this.climb = { from: p.clone(), to, t: 0, long: 0.2 + (y - p.y) * 0.11 };
      this.body.vel.setAll(0);
      this.wantJump = 0;
      this.jumps = 0;
      sound.play('E_Sean_Scrape', { volume: 0.35 });
      return true;
    }
    return false;
  }

  private begin(m: Move): void {
    this.strokeFrom = this.hold;
    this.stroke = m;
    this.strokeT = 0;
    this.struck.clear();
    this.queued = false;
  }

  private fight(dt: number): void {
    const g = this.game, inp = g.input;
    const [wf, ws] = inp.walk;
    const calm = !this.helpless && !this.climb;
    const near = this.mark(3.8, new Vector3(Math.sin(this.yaw), 0, Math.cos(this.yaw)).scale(wf * 2).add(this.side.scale(ws * 2)));
    if (inp.pressed('attack') && calm) {
      if (this.carry) { if (!this.stroke) this.begin(HURL); }
      else if (!this.stroke) {
        if (!this.bladeAway) {
          this.row = this.lastStroke < 0.35 ? (this.row + 1) % 3 : 0;
          this.begin(this.set[this.row]!);
          this.face(near);
          this.lunge(near);
        }
      } else this.queued = true;
    }
    const mutant = this.who === 'mutant';
    if (inp.pressed('special') && calm && !this.armed && !mutant && !this.monkey && !this.stroke) g.say('DRAW YOUR SWORD FIRST');
    if (inp.pressed('special') && calm && (this.armed || ((mutant || this.monkey) && !this.carry)) && this.meter >= 50 && !this.bladeAway && this.stroke !== FLASH && this.stroke !== SPIN && this.stroke !== QUAKE && this.stroke !== VOLLEY) {
      this.meter -= 50;
      this.begin(this.monkey ? VOLLEY : mutant ? QUAKE : this.who === 'ninja' ? FLASH : SPIN);
      this.charge = 0;
      this.face(near);
      if (this.who === 'ninja') {
        g.slow(0.1, 1.0);
        sound.play('Intro_Slash', { volume: 0.9 });
      } else sound.play(mutant ? 'Rasta_ComeOn' : 'Sean_Charging', { rate: this.monkey ? 1.3 : 1 });
    }
    // the ninja wards off; Sean draws back for a throw
    if (this.monkey) {
      // the monkeys draw back too, with what they have in their hand; full hands, or none on the ground: nothing
      if (!calm || this.carry || this.cucumberAway) this.charge = 0;
      else if (!this.stroke) {
        if (inp.held.has('second')) this.charge += dt;
        else if (this.charge > 0) this.begin(LOB);
      }
    } else if (this.who === 'ninja' || !this.armed) {
      const on = calm && !this.carry && inp.held.has('second') && (!this.stroke || this.strokeT > (this.stroke.cut?.[1] ?? 0));
      if (on && !this.guard) { this.guardT = 0; if (this.stroke && this.stroke !== FLASH) this.stroke = undefined; }
      this.guard = on && !this.stroke;
      this.guardT += dt;
    } else if (!this.bladeAway && !this.stroke) {
      if (inp.held.has('second')) {
        if (this.charge === 0) sound.play('Sean_Charging', { volume: 0.5 });
        this.charge += dt;
      } else if (this.charge > 0) {
        this.begin(THROW);
      }
    }
    const m = this.stroke;
    if (!m) return;
    const before = this.strokeT;
    this.strokeT += dt;
    const passed = (t: number): boolean => before < t && this.strokeT >= t;
    this.hero.swinging = !!m.cut && !m.bare && this.strokeT > m.cut[0] - 0.03 && this.strokeT < m.cut[1] + 0.05 && m !== FLASH;
    if (m === SWORD) {
      if (passed(0.2)) { this.armed = !this.armed; this.hero.arm(this.armed); if (this.who === 'sean') g.fx.burst('magic', this.eye.add(new Vector3(0, 0.1, 0)), Vector3.UpReadOnly, 0.5); }
    } else if (m === HURL) {
      if (passed(0.15)) this.hurl();
    } else if (m === FLASH) {
      if (passed(0.45)) { this.hero.swinging = true; sound.play('swish', { rate: 0.6, volume: 1.4 }); g.flash(); }
    } else if (m === QUAKE) {
      if (passed(0.48)) this.quake(7.5, 6, 1);
    } else if (m === THROW) {
      if (passed(m.cut![0])) {
        g.throwBlade(this.charge > 0.75);
        this.charge = 0;
        this.bladeAway = true;
        this.hero.showBlade(false);
        sound.play(`Sean_Throw${1 + Math.floor(Math.random() * 3)}`);
      }
    } else if (m === LOB) {
      if (passed(0.175)) {
        g.toss(this.aim, this.charge > 0.6);
        this.charge = 0;
        sound.play('SwooshOut', { volume: 0.55, rate: 1.4 });
      }
    } else if (m === VOLLEY) {
      this.facing += dt * 4 * Math.PI;
      for (let i = 0; i < 14; i++) if (passed(0.12 + i * 0.062)) {
        const near = g.foes.filter((f) => f.alive && Vector3.Distance(f.chest, this.eye) < 16 && g.place.solid.sees(this.eye, f.chest));
        const foe = i % 2 ? near[(i >> 1) % Math.max(1, near.length)] : undefined;
        g.toss(foe ? foe.chest.subtract(this.eye).normalize() : new Vector3(Math.sin(this.facing), 0.12, Math.cos(this.facing)).normalize(), true, true);
        if (i % 2) sound.play('swish', { rate: 1.4, vary: 0.3, volume: 0.8 });
      }
    } else if (m === SPIN) {
      if (passed(0.25)) { sound.play('Pal_FlamesSpread', { volume: 0.8 }); }
      for (let t = 0.3; t <= 1.1; t += 0.2) if (passed(t)) g.storm(t > 1.05);
    } else if (m.cut) {
      if (m.bare) { if (passed(m.cut[0] - 0.02)) sound.play('swish', { volume: 0.6, rate: 1.7, vary: 0.2 }); }
      else if (passed(m.cut[0] - 0.02)) sound.play(this.who === 'sean' ? 'Weapon_Flair' : 'swish', { volume: this.who === 'sean' ? 0.55 : 1, rate: m.name === 'over' ? 0.8 : 1.05, vary: 0.15 });
      if (this.strokeT >= m.cut[0] && this.strokeT <= m.cut[1] + 0.02) this.cut(m);
    }
    if (this.queued && this.strokeT >= m.next && !this.bladeAway && !this.carry && m !== SPIN && m !== FLASH && m !== QUAKE && m !== VOLLEY && m !== LOB && m !== SWORD && m !== LIFT && m !== HURL) {
      this.row = (this.row + 1) % 3;
      this.begin(this.set[this.row]!);
      this.face(near);
      this.lunge(near);
      return;
    }
    if (this.strokeT >= m.length) {
      this.stroke = undefined;
      this.lastStroke = 0;
      this.hero.swinging = false;
    }
  }

  /** The three blows he has now */
  private get set(): Move[] {
    return MOVES[(this.armed && !this.monkey) || this.who === 'mutant' ? this.who : 'fists']!;
  }

  private face(foe: Foe | null): void {
    if (foe) this.facing = Math.atan2(foe.body.pos.x - this.body.pos.x, foe.body.pos.z - this.body.pos.z);
  }

  /** A step into the blow, towards whoever is meant */
  private lunge(foe: Foe | null): void {
    if (!this.body.grounded) return;
    if (!foe) return void this.body.vel.addInPlace(this.ahead.scale(1.4));
    const d = foe.body.pos.subtract(this.body.pos);
    d.y = 0;
    const l = d.length();
    const to = this.armed ? 1.5 : 1.05;
    if (l > to + 0.2) this.body.vel.addInPlace(d.scale(Math.min(5.5, (l - to) * 6) / l));
  }

  private cut(m: Move): void {
    const g = this.game, reach = m.reach ?? this.about.reach;
    const way = this.right.scale(m.sweep![0]).add(Vector3.UpReadOnly.scale(m.sweep![1])).normalize();
    for (const f of g.foes) {
      if (!f.alive || this.struck.has(f) || !this.reaches(f.body.pos, f.fig.height, f.def.radius, reach)) continue;
      this.struck.add(f);
      const r = f.hit(m.damage + (this.dashT >= 0 ? 1 : 0), this.body.pos, m.bare ? null : way, m.damage > 1, m.bare ? (m.damage > 1 ? 7 : 2.5) + (this.who === 'mutant' ? 2 : 0) : 0);
      const at = Vector3.Lerp(f.chest, this.eye, 0.22);
      if (r === 'block') {
        g.fx.burst('spark', at, this.ahead.scale(-1));
        sound.play('Scotty_Block', { at });
        g.stop(0.05);
        continue;
      }
      this.gain(r === 'kill' ? 16 : 7);
      g.input.rumble(m.damage > 1 ? 0.6 : 0.3, 0.4, 90);
      if (m.bare) {
        g.fx.burst('dust', at, this.ahead, 0.35);
        sound.play('punch', { at, rate: m.damage > 1 ? 0.8 : 1.05, vary: 0.2 });
      } else {
        g.fx.burst('blood', at, way.scale(0.9).add(new Vector3(0, 0.25, 0)));
        sound.play('cut', { at });
        sound.play('Weapon_Hit', { at, volume: 0.5 });
      }
      g.stop(r === 'kill' ? 0.11 : 0.06);
      if (!m.bare) g.light(at, this.who === 'sean' ? '#ff80e0' : '#cfe4ff');
      g.fx.shake = Math.max(g.fx.shake, r === 'kill' ? 0.4 : 0.22);
    }
    if (g.things.strike(this.body.pos, this.facing, reach * 0.92, m.bare ? null : way, m.damage, this.struck)) {
      g.stop(0.03);
      g.input.rumble(0.3, 0.3, 70);
      this.struck.add('wall');
    }
    for (const s of g.shots) {
      if (s.mine || this.struck.has(s) || !this.reaches(s.m.position.add(new Vector3(0, -0.9, 0)), 1.8, 0.4, reach + 0.5)) continue;
      this.struck.add(s);
      g.fx.burst('spark', s.m.position, this.ahead);
      sound.play('clang', { at: s.m.position });
      this.gain(6);
      s.back(this.ahead);
      g.stop(0.05);
    }
    // the wall gets it too, once a stroke
    if (!this.struck.has('wall')) {
      const to = this.eye.add(this.ahead.scale(m.bare ? 1.0 : 1.9));
      const k = g.place.solid.ray(this.eye, to);
      if (k < 0.999 && this.struck.size === 0) {
        this.struck.add('wall');
        g.fx.burst(m.bare ? 'dust' : 'spark', Vector3.Lerp(this.eye, to, k * 0.95), this.ahead.scale(-0.5), m.bare ? 0.2 : 0.6);
        sound.play(m.bare ? 'thud' : `Metal_Impact${1 + Math.floor(Math.random() * 2)}`, { volume: 0.3 });
      }
    }
  }

  /** Within the sweep of the sword, and nothing between */
  reaches(p: Vector3, tall: number, radius: number, reach: number): boolean {
    const d = p.subtract(this.body.pos);
    const flat = Math.hypot(d.x, d.z);
    if (flat > reach + radius) return false;
    const top = d.y + tall - (this.about.eye + 0.6);
    if (d.y > this.about.eye + 0.9 || top < -tall - 1.4) return false;
    if (flat > 0.8 && (d.x * Math.sin(this.facing) + d.z * Math.cos(this.facing)) / flat < 0.45) return false;
    return this.game.place.solid.sees(this.eye, p.add(new Vector3(0, tall * 0.62, 0)));
  }

  /** Badla's cucumber, in the hand again */
  caughtBack(): void {
    this.cucumberAway = false;
    sound.play('Weapon_Flair', { volume: 0.4, rate: 1.6 });
  }

  caught(): void {
    this.bladeAway = false;
    this.hero.showBlade(true);
    sound.play('Weapon_Flair', { volume: 0.4, rate: 1.3 });
  }

  private eyes(): void {
    const down = this.dead ? Math.min(1.1, this.deadT * this.deadT * 2) : 0;
    this.eye.copyFrom(this.body.pos);
    this.eye.y += this.about.eye - this.lift - down;
    this.hero.figure.show(this.chase.back > 0.8);
  }

  private clip(v: number): { name: string; rate?: number; loop?: boolean; from?: number; blend?: number } {
    const ninja = this.who === 'ninja', b = this.body, fig = this.hero.figure;
    if (this.who === 'mutant') return this.mutant(v);
    if (this.monkey) return this.mate(v);
    if (this.dead) return ninja ? { name: 'land', from: 1.0, rate: fig.clip === 'land' && fig.time > 2.0 ? 0 : 1.1, loop: false, blend: 0.18 } : { name: 'death', loop: false, blend: 0.08 };
    if (this.flatT >= 0) return { name: 'land', from: 0.276, rate: this.flatT < 0.5 ? 2 : 2.2, loop: false, blend: 0.04 };
    if (this.fly) {
      if (!this.fly.up) return { name: 'leap', rate: 1.55, loop: false, blend: 0.06 };
      return b.vel.y > 3.2 ? { name: 'tuck', loop: true, blend: 0.08 } : { name: 'fall', rate: 1.3, loop: false, blend: 0.14 };
    }
    // (the first pictures of his landing are those of his fall, head first: the last of the way down)
    if (this.dropT >= 0) return this.dropT < 0.3 || (b.pos.y - this.game.place.solid.floor(b.pos.x, b.pos.z, b.pos.y + 0.3)) / Math.max(1, -b.vel.y) > 0.42 ? { name: 'tumble', loop: true, blend: 0.08 } : { name: 'land', from: 0.0, rate: fig.clip === 'land' && fig.time > 0.12 ? 0 : 0.6, loop: false, blend: 0.16 };
    const m = this.stroke, c = m?.clip?.[this.who];
    if (m && c) return { name: c.name, from: c.from ?? 0, rate: c.rate, loop: false, blend: 0.05 };
    // (hands led by the hold: a wide stance under them, unless he strikes as he runs)
    if ((m || this.guard) && b.grounded && v < 3.2 && m !== LIFT && m !== SWORD) return ninja ? { name: 'raise', loop: true, blend: 0.09 } : { name: 'slash', from: 0.12, rate: 0.25, loop: false, blend: 0.07 };
    if (this.charge > 0) return { name: 'charging', loop: true, blend: 0.1 };
    if (this.climb) return ninja ? { name: 'tuck', loop: false, blend: 0.08 } : { name: 'airborne', loop: true, blend: 0.08 };
    if (this.dashT >= 0) return ninja ? { name: 'rush', rate: 1.6, loop: true, blend: 0.05 } : { name: 'run_jump', from: 0.08, rate: 0.5, loop: false, blend: 0.05 };
    if (!b.grounded && this.airT > 0.09) {
      if (ninja) return this.jumps > 1 && b.vel.y > -4 ? { name: 'tumble', rate: 1.2, loop: true, blend: 0.08 } : { name: b.vel.y < -7 ? 'fall' : 'tuck', loop: false, blend: 0.14 };
      return b.vel.y > 1 ? { name: 'run_jump', loop: false, blend: 0.08 } : { name: 'airborne', loop: true, blend: 0.16 };
    }
    if (v > 0.7) return ninja ? { name: 'charge', rate: 0.3 + v / 9, loop: true, blend: 0.12 } : { name: 'run', rate: 0.22 + v / 9.5, loop: true, blend: 0.12 };
    return { name: ninja ? 'guard' : 'idle', loop: true, blend: 0.18 };
  }

  private mutant(v: number): { name: string; rate?: number; loop?: boolean; from?: number; blend?: number } {
    const b = this.body, m = this.stroke, c = m?.clip?.mutant;
    if (this.dead) return { name: 'dead', loop: true, blend: 0.35 };
    if (m && c) return { name: c.name, rate: c.rate, loop: false, blend: 0.05 };
    if (this.dashT >= 0) return { name: 'lunge', rate: 1.5, loop: true, blend: 0.05 };
    if (this.climb || (!b.grounded && this.airT > 0.09)) return { name: 'leap', loop: true, blend: 0.1 };
    if (v > 0.7) return v < 2.4 ? { name: 'walk', rate: Math.max(0.7, v / 1.5), loop: true, blend: 0.16 } : { name: this.carry ? 'bound' : 'run', rate: 0.35 + v / 7, loop: true, blend: 0.14 };
    return { name: 'stand', loop: true, blend: 0.18 };
  }

  private mate(v: number): { name: string; rate?: number; loop?: boolean; from?: number; blend?: number } {
    const b = this.body, m = this.stroke, c = m?.clip?.[this.who];
    if (this.dead) return { name: 'die', loop: false, blend: 0.08 };
    if (m && c) return { name: c.name, from: c.from ?? 0, rate: c.rate, loop: false, blend: 0.05 };
    if (this.dashT >= 0) return { name: 'run', rate: 2, loop: true, blend: 0.05 };
    if (this.climb) return { name: 'hop', loop: true, blend: 0.08 };
    if (!b.grounded && this.airT > 0.09) return { name: b.vel.y > -3 ? 'hop' : 'fall', loop: true, blend: 0.12 };
    if (this.charge > 0 && v < 0.7) return { name: 'wind', loop: true, blend: 0.1 };
    if (m && v < 3.2 && m !== LIFT) return { name: 'fists', loop: true, blend: 0.08 };
    if (v > 0.7) return v < 2.6 ? { name: 'walk', rate: Math.max(0.7, v / 1.6), loop: true, blend: 0.14 } : { name: 'run', rate: 0.35 + v / 9, loop: true, blend: 0.12 };
    return { name: 'stand', loop: true, blend: 0.2 };
  }

  /** What he has in his arms, and how far he has it back or out as he throws it */
  private get load(): Load | undefined {
    const t = this.carry;
    if (!t) return undefined;
    const o: Load = { half: t.half, high: HIGH.test(t.def.name), from: this.carryAt, k: Math.min(1, this.carryT / 0.36), out: 0, up: 0 };
    if (this.stroke === HURL) {
      const back = Math.min(1, this.strokeT / 0.08), on = Math.max(0, Math.min(1, (this.strokeT - 0.08) / 0.07));
      o.out = -0.2 * back * (1 - on) + 0.38 * on;
      o.up = (o.high ? -0.06 : 0.05) * back + (o.high ? -0.08 : 0.12) * on;
    }
    return o;
  }

  private pose(dt: number, v: number): void {
    this.airT = this.body.grounded ? 0 : this.airT + dt;
    const fig = this.hero.figure, m = this.stroke, own = !!m?.clip?.[this.who];
    const c = this.clip(v);
    fig.play(c.name, { ...c, again: own && this.strokeT <= dt * 1.01 });
    const ready = READY[this.who]!;
    const still = this.body.grounded && v < 0.7 && !this.climb;
    const alert = !this.armed && this.who !== 'mutant' && this.game.foes.some((f) => f.hunting && Vector3.DistanceSquared(f.body.pos, this.body.pos) < 30);
    // what his arms do when they do nothing else; null: what the clip says
    const idle = this.carry || m === HURL || m === LIFT ? null : this.helpless || this.climb || this.charge > 0 ? null
      : this.guard ? { ...ready, ...HOLDS[this.armed ? 'guard' : 'arms'] } as Hold
        : !this.armed ? (alert && v < 5 ? FISTS : still && this.who === 'ninja' ? RELAX : null)
          : still && this.who === 'ninja' ? { ...ready, ...HOLDS.rest } as Hold : null;
    const rest: Hold = idle ?? (this.armed ? ready : FISTS);
    if (m) this.hold = during(m, this.strokeT, this.strokeFrom, rest);
    else this.hold = mix(this.hold, rest, 1 - Math.exp(-dt * (this.guard ? 26 : 13)));
    // (the mug is gone for a moment after each throw; there is always another)
    this.mugT = m === LOB && this.strokeT > 0.17 ? 0.35 : m === VOLLEY ? 0.35 : this.mugT - dt;
    this.hero.showMug(this.mugT <= 0 && !this.carry && !this.cucumberAway);
    const hands = !this.dead && !own && !this.carry && m !== HURL && (m || idle) ? this.hold : null;
    const lean = this.dead ? 0 : this.dashT >= 0 ? 0.42 : this.body.grounded && !m ? Math.max(0, v - 5) * 0.035 : 0;
    this.lean += (lean - this.lean) * (1 - Math.exp(-dt * 14));
    this.hero.pose(this.body.pos.add(new Vector3(0, -this.lift, 0)), this.facing, this.lean, hands, dt, this.load, this.carry?.root);
  }
  private airT = 0;
  private mugT = 0;
  private lean = 0;
}
