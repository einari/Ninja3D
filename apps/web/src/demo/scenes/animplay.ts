// The animation player of NINJA2.EXE (file offset 0xD480). An animation is a run of full-screen
// pictures in pGraphics on colours 192..255. Which one is on screen is decided by the timer interrupt.
import { SCREEN_BYTES, startAnim, retrace, show, ResetPalette, note, recall, type Machine, type Steps } from '../machine.ts';
import { DepackILBM, ILBM_Palette } from '../ilbm.ts';
import { DrawLayerVert } from '../gfx.ts';
import { file_offsets } from '../files.ts';

const ANIM_COLOURS = 0xc0;
const FOREGROUND_COLOURS = 0x40;

/**
 * @param nNumber      first picture of the animation
 * @param nFrames      pictures in one loop
 * @param nTicks       ticks per picture
 * @param nTotal       picture changes until the animation ends
 * @param pBackground  offset of a packed picture, a raw 320x256 buffer when isPacked is false, or null
 * @param pForeground  offset of a packed picture drawn over the animation on colours 64..127, or null
 * @param startsBlack  cut to black before the first picture
 * @param isPacked     background and foreground are packed pictures and bring their palette
 */
export function* AnimPlay(m: Machine, nNumber: number, nFrames: number, nTicks: number, nTotal: number,
  pBackground: number | Uint8Array | null, pForeground: number | null, startsBlack: boolean, isPacked: boolean): Steps {
  const g = m.pGraphics;
  const background = isPacked ? m.pVspace : pBackground as Uint8Array;

  function draw(frame: number): void {
    DepackILBM(g, file_offsets[nNumber + frame], m.pLayer1, ANIM_COLOURS);
    if (pBackground !== null) {
      m.screen.set(background.subarray(0, SCREEN_BYTES));
      if (isPacked) {
        note(m, 'copy', background, 0, 0, 320);
      } else {
        recall(m, background);
      }
      DrawLayerVert(m, m.pLayer1, 0);
    } else {
      m.screen.set(m.pLayer1.subarray(0, SCREEN_BYTES));
      note(m, 'copy', m.pLayer1, 0, 0, 320);
    }
    if (pForeground !== null) {
      DrawLayerVert(m, m.pLayer2, 0);
    }
  }

  startAnim(m, nFrames, nTicks, nTotal);

  if (startsBlack) {
    yield* retrace(m);
    ResetPalette(m);
    m.screen.fill(0);
    yield* show(m);
  }

  if (isPacked && pBackground !== null) {
    DepackILBM(g, pBackground as number, m.pVspace, 0);
  }
  if (pForeground !== null) {
    DepackILBM(g, pForeground, m.pLayer2, FOREGROUND_COLOURS);
  }
  draw(0);
  if (pBackground === null) {
    // With no background the first picture shown is whatever the previous scene left in pLayer3.
    m.screen.set(m.pLayer3.subarray(0, SCREEN_BYTES));
    m.drawing = [];
    note(m, 'copy', m.pLayer3, 0, 0, 320);
  }
  yield* show(m);

  if (isPacked && pBackground !== null) {
    ILBM_Palette(m, pBackground as number, 64, 0, 0);
    if (pForeground !== null) {
      // The foreground's colours are loaded from the background picture. Both carry the same palette.
      ILBM_Palette(m, pBackground as number, 64, FOREGROUND_COLOURS, 0);
    }
  }
  ILBM_Palette(m, file_offsets[nNumber], 64, ANIM_COLOURS, 0);

  while (!m.aDone) {
    draw(m.aFrame);
    yield* show(m);
  }
}
