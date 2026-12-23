import { Vector3 } from '@babylonjs/core';
import type { Player } from './player.ts';

const wrap = (a: number): number => Math.atan2(Math.sin(a), Math.cos(a));
/** How far off it stays, near to far, and how much it looks down from there */
const FAR = [3.3, 5.2, 7.8], DOWN = [-0.16, -0.25, -0.34];

/**
 * The camera, after the one of Super Mario 64 (n64decomp/sm64, src/game/camera.c), where somebody with a camera flies after Mario:
 * - it trails him: who runs away draws it along, who runs sideways runs round it while it turns to look, who runs at it drives it back;
 * - it follows the floor he stands on, not his jumps;
 * - what it looks at runs a little ahead of him, and slower than he does;
 * - a wall between makes it swing round to the free side first, and come nearer if that does not help;
 * - left and right turn it by an eighth of a circle, up and down take it nearer or farther; the mouse or a stick turns it freely.
 * It never rolls and never changes its lens (both make people seasick): its angles are set outright. (`setTarget` with a `rotation.z`,
 * even for one frame, left the engine an "up" that leant over as soon as he looked another way.)
 */
export class Chase {
  zoom = 1;
  /** How far it is behind him now */
  back = FAR[1]!;
  private readonly focus = new Vector3();
  private readonly lead = new Vector3();
  private readonly was = new Vector3();
  private hand = 0;
  private floor = 0;
  private swing = 0;
  private rate = 0;
  private still = 9;
  private avoid = 0;
  private avoidT = 0;
  private aimK = 0;
  /** His back is to a wall: it looks down on him from above, 0..1 */
  private steep = 0;
  private fast = 0;

  constructor(readonly p: Player) {}

  /** Behind him at once: a new place */
  cut(): void {
    const b = this.p.body.pos;
    this.focus.set(b.x, b.y + 1.35, b.z);
    this.was.copyFrom(b);
    this.floor = b.y;
    this.lead.setAll(0);
    this.swing = this.rate = this.avoid = this.aimK = 0;
    this.still = 9;
    this.p.pitch = DOWN[this.zoom]!;
    this.back = this.room(this.p.yaw, this.p.pitch, FAR[this.zoom]!);
  }

  /** Turn by an eighth of a circle: 1 to the left, -1 to the right */
  step(way: number): void {
    this.swing = Math.max(-Math.PI, Math.min(Math.PI, this.swing + (way * Math.PI) / 4));
    this.still = 0;
  }

  behind(): void {
    this.swing = wrap(this.p.facing - this.p.yaw);
    this.still = 0;
  }

  /** How far back it can go before it meets something: a small window's four corners and its middle */
  private room(yaw: number, pitch: number, far: number): number {
    const c = Math.cos(pitch), l = new Vector3(Math.sin(yaw) * c, Math.sin(pitch), Math.cos(yaw) * c);
    const side = new Vector3(-Math.cos(yaw), 0, Math.sin(yaw)), up = Vector3.Cross(side, l);
    const end = this.focus.subtract(l.scale(far)), s = this.p.game.place.sight;
    let free = 1;
    for (const [x, y] of [[0, 0], [0.24, 0.16], [-0.24, 0.16], [0.24, -0.16], [-0.24, -0.16]] as const) free = Math.min(free, s.ray(this.focus, end.add(side.scale(x)).addInPlace(up.scale(y))));
    return Math.max(0.5, free * far - (free < 1 ? 0.15 : 0));
  }

  update(dt: number): void {
    const p = this.p, g = p.game, inp = g.input, b = p.body, cam = g.stage.camera;
    const ease = (k: number): number => 1 - Math.exp(-dt * k);

    // ---- what it looks at
    const v = new Vector3(b.vel.x, 0, b.vel.z), speed = v.length();
    const ahead = v.scale(speed > 1 ? Math.min(1, speed / 7) * 0.16 : 0);
    let hunted = 0;
    const mid = new Vector3();
    for (const f of g.foes) {
      if (!f.hunting) continue;
      const d = f.body.pos.subtract(b.pos);
      if (Math.hypot(d.x, d.z) < 7 && Math.abs(d.y) < 2.5) { mid.addInPlaceFromFloats(d.x, 0, d.z); hunted++; }
    }
    if (hunted) ahead.addInPlace(mid.scale(0.16 / hunted));
    this.lead.addInPlace(ahead.subtract(this.lead).scaleInPlace(ease(1.8)));
    // the floor under him; a jump leaves the picture still, unless he goes out of it
    const air = p.helpless && !b.grounded;
    if (b.grounded || p.climbing || air) this.floor = b.pos.y;
    else if (b.pos.y < this.floor) this.floor = b.pos.y;
    else if (b.pos.y > this.floor + 2.1) this.floor = b.pos.y - 2.1;
    const f = this.focus;
    if (Vector3.DistanceSquared(b.pos, this.was) > 16) this.cut();
    f.x += (b.pos.x + this.lead.x - f.x) * ease(9);
    f.z += (b.pos.z + this.lead.z - f.z) * ease(9);
    const y = this.floor + 1.35 - (p.dead ? 0.7 : 0);
    f.y += (y - f.y) * ease(air ? 12 : y < f.y - 1 ? 9 : 4.5);

    // (never into a wall he runs along)
    const head = new Vector3(b.pos.x, Math.min(f.y, b.pos.y + 1.6), b.pos.z), out = f.subtract(head), l0 = out.length();
    if (l0 > 0.05) {
      const k = g.place.sight.ray(head, f.add(out.scale(0.35 / l0)));
      if (k < 1) f.copyFrom(head).addInPlace(out.scale(Math.max(0, (k * (l0 + 0.35) - 0.35) / l0)));
    }

    // ---- which way it looks
    const dx = b.pos.x - this.was.x, dz = b.pos.z - this.was.z;
    this.was.copyFrom(b.pos);
    if (inp.pressed('camLeft')) this.step(1);
    if (inp.pressed('camRight')) this.step(-1);
    if (inp.pressed('behind')) this.behind();
    if (inp.pressed('nearer') || inp.pressed('farther')) {
      this.zoom = Math.max(0, Math.min(2, this.zoom + (inp.pressed('farther') ? 1 : -1)));
      this.still = 9;
      p.pitch += (DOWN[this.zoom]! - p.pitch) * 0.6;
    }
    if (inp.dx || inp.dy) { this.still = 0; this.swing = 0; } else this.still += dt;
    p.yaw -= inp.dx;
    p.pitch = Math.max(-1.25, Math.min(0.55, p.pitch - inp.dy));
    if (this.swing) {
      const s = Math.sign(this.swing) * Math.min(Math.abs(this.swing), Math.min(3.4, 0.35 + Math.abs(this.swing) * 5) * dt);
      p.yaw += s;
      this.swing -= s;
      if (Math.abs(this.swing) < 1e-3) this.swing = 0;
    }
    const aiming = p.charge > 0 || p.throwing;
    let want = 0;
    if (dt && !this.swing && this.still > 1 && !p.dead) {
      const busy = aiming || p.guard || p.busy ? 0 : hunted ? 0.45 : 1;
      // it stays where it is and turns to look after him,
      const across = (dx * -Math.cos(p.yaw) + dz * Math.sin(p.yaw)) / dt;
      want = (-across / Math.max(3, this.back)) * 0.62;
      // and comes round behind him, unless he runs towards it
      const d = wrap(p.facing - p.yaw);
      if (speed > 2) want += Math.sin(d) * (Math.abs(d) < 2.4 ? 0.5 : 0.15) * Math.min(1, speed / 6);
      want *= busy;
      if (speed > 2 && this.still > 2) p.pitch += (DOWN[this.zoom]! + (b.grounded ? Math.max(-0.12, Math.min(0.1, this.slope)) : 0) - p.pitch) * ease(0.9);
    }
    if (dt) this.slope += ((b.grounded && speed > 1 ? (b.pos.y - this.lastY) / dt / speed : 0) * 0.35 - this.slope) * ease(3);
    this.lastY = b.pos.y;

    // ---- walls
    const far = p.dead ? 4.4 : (FAR[this.zoom]! + (hunted > 2 ? 0.7 : 0) + (air ? 1.6 : 0)) * (1 - this.aimK) + 3.0 * this.aimK;
    this.fast += (far - this.fast) * (dt ? ease(3) : 1);
    let free = this.room(p.yaw, p.pitch, this.fast);
    this.avoidT -= dt;
    if (this.avoidT <= 0) {
      this.avoidT = 0.16;
      this.avoid = 0;
      if (free < this.fast * 0.62 && this.still > 1) {
        let most = free + 0.9;
        for (const a of [0.35, 0.7, 1.05]) for (const s of [1, -1]) {
          const r = this.room(p.yaw + a * s, p.pitch, this.fast) - a * 0.4;
          if (r > most) { most = r; this.avoid = a * s; }
        }
      }
    }
    if (this.avoid) want += Math.sign(this.avoid) * Math.min(1.1, 0.4 + Math.abs(this.avoid)) * (free < 1.8 ? 2 : 1);
    const most = free < 1.8 ? 2.2 : 1.15;
    want = Math.max(-most, Math.min(most, want));
    this.rate += (want - this.rate) * ease(4);
    if (this.still <= 1) this.rate *= 1 - ease(12);
    p.yaw += this.rate * dt;
    // (it draws in before a wall is quite between them)
    this.steep += ((free < 1.8 ? 1 : 0) - this.steep) * (dt ? ease(free < 1.8 ? 7 : 2.5) : 1);
    const pitch = p.pitch + (Math.min(p.pitch, -0.95) - p.pitch) * this.steep;
    const soon = Math.min(this.room(p.yaw + 0.3, pitch, this.fast), this.room(p.yaw - 0.3, pitch, this.fast));
    free = this.room(p.yaw, pitch, this.fast);
    const goal = Math.min(free, free * 0.6 + Math.max(soon, free * 0.4) * 0.4);
    this.back += (goal - this.back) * (dt ? ease(goal < this.back ? 11 : 2.6) : 1);
    if (this.back > free) this.back = free;

    // ---- there it is
    this.aimK += ((aiming ? 1 : 0) - this.aimK) * ease(7);
    this.hand += ((aiming ? 0.6 : 0) - this.hand) * ease(7);
    const c = Math.cos(pitch), l = new Vector3(Math.sin(p.yaw) * c, Math.sin(pitch), Math.cos(p.yaw) * c), side = p.side;
    const sh = g.fx.shake ** 2 * 0.07 * g.tremble, t = g.time * 34;
    cam.position.copyFrom(f).subtractInPlace(l.scale(this.back));
    if (this.hand > 0.01) cam.position.addInPlace(side.scale(this.hand * g.place.sight.ray(cam.position, cam.position.add(side.scale(this.hand + 0.25))) ** 2));
    cam.position.y += 0.1 * this.back / 5 + sh * Math.sin(t);
    cam.rotation.set(pitch, p.yaw - Math.PI, 0);
    cam.fov = g.fov * 0.88;
  }
  private slope = 0;
  private lastY = 0;
}
