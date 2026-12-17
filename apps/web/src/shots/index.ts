import { ALLEY_SHOTS } from './alley.ts';
import { paintingShot } from './painting.ts';
import type { Shot } from './shot.ts';

/** The sets the shots use, loaded at the start. */
export const SET_IDS = ['alley'];

/** Every scene of 1996 and the shot that shows it in 3D. */
export function SHOTS(_g: Uint8Array): Shot[] {
  return [
    ...ALLEY_SHOTS,
    paintingShot(['melon', '2035', 'intro', 'logo', 'city', 'city-chase', 'tower', 'air', 'flash', 'Credits', 'boot']),
  ];
}
