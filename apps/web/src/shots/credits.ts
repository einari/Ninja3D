// The credits (VGA mode 12h in 1996): the NINJA 2 logo, and eight pages of text fading in and out.
// All of it is lettering set in Blender (blender/build_logo.py): sharp at any resolution.
import { Vector3 } from '@babylonjs/core';
import { mix } from './progress.ts';
import type { Shot } from './shot.ts';

/** Metres per pixel of the 640 x 512 credits screen of 1996 */
const PX = 0.01;

const credits: Shot = {
  scenes: ['Credits'],
  update(c) {
    const cr = c.m.credits ?? { page: -1, text: 0 };
    c.stage.brightness = 1;
    c.stage.flash = 0;
    c.stage.look({ sky: '#000000', fog: 0, key: [0.4, -0.5, -1], keyColor: '#e8eeff', keyPower: 2.2, rimColor: '#7a6ad8', rimPower: 2,
      ambient: '#1c2030', ambientPower: 0.6, bloom: 0.08, vignette: 1.2, grain: 0 });
    const t = c.ticks / 57.1;
    const l = c.logos.credits.show();
    // the card logo where the picture of 1996 has it (its centre at 280, 104), turning a little
    const logo = l.node('logo');
    if (logo) {
      logo.position.set((280 - 320) * PX, (256 - 104) * PX, 0);
      logo.rotation.set(0.04 * Math.sin(t * 0.4), 0.16 * Math.sin(t * 0.25), 0);
    }
    for (let p = 1; p <= 8; p++) l.node(`page${p}`)?.setEnabled(p === cr.page + 1);
    // SetCol(4, n, n, n): the text colour fades, the logo stays
    l.fade(/credit_text/, Math.max(0, Math.min(1, cr.text)));
    c.stage.shoot(new Vector3(0, 0.16, 7.47), new Vector3(0, 0.16, 0), 0.62);
    c.stage.lamp.position.set(mix(-5, 5, (Math.sin(t * 0.3) + 1) / 2), 3.5, 3);
    c.stage.lamp.diffuse.set(0.8, 0.85, 1);
    c.stage.lamp.intensity = 20;
    c.stage.lamp.range = 14;
  },
};

export const CREDITS_SHOTS: Shot[] = [credits];
