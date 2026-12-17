// How far a 1996 animation has come, from the demo's own counters. This is the bridge from pictures to
// clips: a clip is posed at the share the pictures have reached, never played on a clock of its own.
import type { Draw, Frame, Machine } from '../demo/machine.ts';

/**
 * Share of the current timer-interrupt animation (`startAnim`): picture `aFrame` of `aWrap`, plus the
 * ticks it has been shown, plus the fraction of the tick. 0 at the first picture, 1 at the end of the loop.
 */
export function animShare(m: Machine, frac: number): number {
  if (!m.aWrap) return 0;
  if (m.aDone) return Math.min(1, (m.aFrame + 1) / m.aWrap);
  const sub = Math.min(1, (m.aSub + frac) / Math.max(1, m.aTicksPer));
  return (m.aFrame + sub) / m.aWrap;
}

/** Share of a whole animation that loops `wrap` pictures until `total` picture changes. */
export function runShare(m: Machine, frac: number): number {
  if (!m.aTotal) return 0;
  if (m.aDone) return 1;
  const sub = Math.min(1, (m.aSub + frac) / Math.max(1, m.aTicksPer));
  return Math.min(1, (m.aCount + sub) / m.aTotal);
}

/** The draw of a picture in [first, first + count), if the frame has one. */
export function drawOf(frame: Frame, first: number, count = 1): Draw | undefined {
  return frame.draws.find((d) => d.pic >= first && d.pic < first + count);
}

/** Which picture of a group the frame shows: 0-based, -1 if none. */
export function pictureOf(frame: Frame, first: number, count: number): number {
  const d = drawOf(frame, first, count);
  return d ? d.pic - first : -1;
}

export const clamp = (x: number, a = 0, b = 1): number => Math.max(a, Math.min(b, x));
export const mix = (a: number, b: number, t: number): number => a + (b - a) * t;
/** 0 before `a`, 1 after `b`, smooth in between */
export const smooth = (a: number, b: number, x: number): number => {
  const t = clamp((x - a) / (b - a));
  return t * t * (3 - 2 * t);
};
