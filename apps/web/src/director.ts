import type { Machine } from './demo/machine.ts';
import type { Ctx, Shot } from './shots/shot.ts';

/**
 * Turns the running demo of 1996 into 3D pictures: finds the shot for the scene the demo shows, gives it
 * the display list and the counters, and dims or whitens the picture as the palette of 1996 is faded.
 */
export class Director {
  private readonly byScene = new Map<string, Shot>();
  private currentScene = '';

  constructor(shots: Shot[], readonly base: Omit<Ctx, 'frame' | 'frac' | 'dt' | 'ticks' | 'm'>) {
    for (const shot of shots) for (const s of shot.scenes) this.byScene.set(s, shot);
  }

  /** Draw the 3D picture of the moment the machine is at; `frac` is how far into the next tick. */
  update(m: Machine, frac: number, dt: number): void {
    const frame = m.shown;
    const shot = this.byScene.get(frame.scene);
    const c: Ctx = { ...this.base, m, frame, frac, dt, ticks: Math.max(0, m.gTick - m.sceneTick) + frac };
    if (frame.scene !== this.currentScene) {
      this.currentScene = frame.scene;
      c.sets.use(null);
      for (const a of [c.ninja, c.kid, c.mutant, c.mutantTop, c.mutantRest]) a.show(false).cut().slice(null);
      c.fx.reset();
      for (const l of Object.values(c.logos)) l.show(false);
      c.stage.lamp.intensity = 0;
      shot?.enter?.(c);
    }
    const stage = c.stage;
    // The palette fade of 1996 dims the 3D picture: -64 is black, 0 normal, above 0 towards white.
    // The palette fade of the colour banks the frame draws with (live, not from the frame: the fades of 1996
    // change the palette between two shows). The brightest of them wins: a scene that fades one layer in over
    // a black one is not black.
    const used = shot?.fadeBank !== undefined ? new Set([shot.fadeBank]) : new Set(frame.draws.map((d) => (d.bank >> 6) & 3));
    if (!used.size) used.add(0);
    const fade = Math.max(...[...used].map((b) => m.banks[b]?.fade ?? -64));
    stage.brightness = fade < 0 ? (64 + fade) / 64 : 1;
    stage.flash = fade > 0 ? fade / 63 : 0;
    if (shot) {
      shot.update(c);
    } else {
      stage.brightness = 0;
    }
    c.fx.update(c);
    stage.present();
  }
}
