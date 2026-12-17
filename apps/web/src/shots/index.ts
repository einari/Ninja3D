import { ALLEY_SHOTS } from './alley.ts';
import { CITY_SHOTS } from './city.ts';
import { CREDITS_SHOTS } from './credits.ts';
import { OPENING_SHOTS } from './opening.ts';
import { paintingShot } from './painting.ts';
import type { Shot } from './shot.ts';

/** The sets the shots use, loaded at the start. */
export const SET_IDS = ['alley', 'wasteland', 'street', 'tower', 'sky'];

/** Every scene of 1996 and the shot that shows it in 3D. */
export function SHOTS(_g: Uint8Array): Shot[] {
  return [
    ...OPENING_SHOTS,
    ...CITY_SHOTS,
    ...ALLEY_SHOTS,
    ...CREDITS_SHOTS,
    paintingShot(['boot']),
  ];
}
