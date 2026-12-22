import type { Frame, Machine } from '../demo/machine.ts';
import type { Actor } from '../render/actors.ts';
import type { Sets } from '../render/sets.ts';
import type { Stage } from '../render/stage.ts';
import type { Effects } from '../render/effects.ts';
import type { Logo, LogoId } from '../render/logos.ts';

/** Everything a shot may read and move. */
export interface Ctx {
  stage: Stage;
  ninja: Actor;
  kid: Actor;
  mutant: Actor;
  /** The mutant's upper half, when he is cut in two (a second instance, clipped) */
  mutantTop: Actor;
  /** A third of him, for what is left of him lying about (fog) */
  mutantRest: Actor;
  sets: Sets;
  fx: Effects;
  logos: Record<LogoId, Logo>;
  /** The demo of 1996, running unseen */
  m: Machine;
  /** The frame it shows now: its display list and palette */
  frame: Frame;
  /** How far the next tick has come, 0..1: the 3D picture moves between the ticks of 1996 */
  frac: number;
  /** Seconds since the last picture */
  dt: number;
  /** Ticks since this scene showed its first frame, with the fraction */
  ticks: number;
}

/**
 * One scene of 1996 seen in 3D. A shot reads the display list and the counters of the demo, and turns
 * them into a set, a camera and posed actors. It must not keep time of its own: everything follows from
 * `ctx`, so seeking anywhere gives the same picture as playing up to there.
 */
export interface Shot {
  /** The scene names (`m.scene`) it shows */
  scenes: string[];
  enter?(c: Ctx): void;
  update(c: Ctx): void;
  /** Which colour bank's fade dims the picture (default 0, the backdrop's) */
  fadeBank?: number;
}

/**
 * The ninja's colours where 1996 draws him purple-black instead of navy: against the storm (aSEQ1_NINJA,
 * #1f0023 and #270f2b, the red #470000), on the tower and in the close-ups of the fight (aSEQ14, aSEQ16).
 */
export const PURPLE: { cast: [number, number, number]; castAdd: [number, number, number] } = { cast: [0.55, 1, 0.6], castAdd: [0.075, 0.03, 0.035] };
