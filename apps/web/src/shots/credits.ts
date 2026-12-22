// The credits (VGA mode 12h in 1996): the NINJA 2 logo, and eight pages of text fading in and out.
// All of it is lettering set in Blender (blender/build_logo.py): sharp at any resolution.
import { Vector3 } from '@babylonjs/core';
import { clamp, mix, smooth } from './progress.ts';
import type { Shot } from './shot.ts';

/** Metres per pixel of the 640 x 512 credits screen of 1996 */
const PX = 0.01;

/**
 * The credits' clock. 1996 stepped the text's colour through 63 levels, 35 steps a second, and went round
 * its eight pages for as long as one cared to watch. Here they are told once, in the time the music has left
 * (48 s from the first frame of the credits to its last note): the logo alone, the eight pages each fading
 * in from black, standing, and fading right out to black again, then the logo going out with the music.
 */
export const CREDITS = { length: 48.0, lead: 2.4, tail: 3.2, fade: 1.3, gap: 0.25, pages: 8,
  /** Seconds into the credits: the last page stands until `hold` (the tune ends at 48.2), all is black at `out` */
  hold: 51.0, out: 53.5 };

/**
 * An even telling of the eight pages in the tune's last 48 s (not used by the shot any more: it follows 1996's
 * own page times, see below).
 */
export function creditsAt(t: number): { page: number; text: number; logo: number } {
  const C = CREDITS;
  const each = (C.length - C.lead - C.tail) / C.pages;
  const logo = smooth(0, 1.2, t) * (1 - smooth(C.length - C.tail + 0.6, C.length - 0.2, t));
  const u = (t - C.lead) / each;
  const page = Math.floor(u);
  if (u < 0 || page >= C.pages) return { page: -1, text: 0, logo };
  const into = (u - page) * each;
  const text = smooth(C.gap, C.gap + C.fade, into) * (1 - smooth(each - C.fade, each, into));
  return { page, text, logo };
}

/** The text's level (0..1 of 63 steps on 1996's screen) as light: black at the step where 1996 stops */
const level = (text: number): number => clamp((text * 63 - 1) / 61) ** 2.2;

const credits: Shot = {
  scenes: ['Credits'],
  update(c) {
    c.stage.brightness = 1;
    c.stage.flash = 0;
    // (no bloom: it put a fog round every letter)
    c.stage.look({ sky: '#000000', fog: 0, key: [0.4, -0.5, -1], keyColor: '#dcf0ff', keyPower: 2.2, rimColor: '#5f8296', rimPower: 1.6,
      ambient: '#1c2a34', ambientPower: 0.6, bloom: 0, vignette: 1.2, grain: 0 });
    // (the tick counter of the animations stands still in the credits: the machine's own time)
    const t = Math.max(0, c.m.time - (c.m.credits?.start ?? c.m.time)) / 1000;
    // The pages are 1996's own, each for as long and with the same fade as 1996 gave it (the machine's page and
    // text level): two to six seconds a page, the story page from 183 s, and the last one - "Thanks to everybody
    // at Funcom!" - coming up at 188 s, so that it is the one standing when the tune ends at 191.8 s. 1996 then
    // went round again for as long as one cared to watch; here it ends on those words: they stand on after the
    // last note, and then the page and the logo go out together.
    const out = 1 - smooth(CREDITS.hold, CREDITS.out, t);
    const cr = { page: t < CREDITS.out ? c.m.credits?.page ?? -1 : -1, text: (c.m.credits?.text ?? 0) * out, logo: smooth(0, 1.2, t) * out };
    const l = c.logos.credits.show();
    // the card logo where the picture of 1996 has it (its centre at 280, 104), turning a little
    const logo = l.node('logo');
    if (logo) {
      logo.position.set((280 - 320) * PX, (256 - 104 - 14) * PX, 0);
      logo.rotation.set(0.04 * Math.sin(t * 0.4), 0.16 * Math.sin(t * 0.25), 0);
    }
    for (let p = 1; p <= 8; p++) {
      const page = l.node(`page${p}`);
      page?.setEnabled(p === cr.page + 1 && level(cr.text) > 0);
      if (page) page.position.y = 16 * PX;                                     // (round 22: laid over 1996's own pages, line on line)
    }
    // (1996 stops one of its 63 steps short of black and stands there for half a second; a step of its screen is next to
    // nothing, in our linear light it was a grey page that never went. So: from the first step, and by the screen's curve)
    l.fade(/credit_text/, level(cr.text));
    // the logo comes with the first notes of the credits and goes out with the last
    c.stage.brightness = clamp(cr.logo);
    // (at 1996's own size, a tenth nearer than before; the pages stand 16 rows higher so their last lines are in the picture)
    c.stage.shoot(new Vector3(0, 0.0, 7.45), new Vector3(0, 0.0, 0), 0.62);
    c.stage.lamp.position.set(mix(-5, 5, (Math.sin(t * 0.3) + 1) / 2), 3.5, 3);
    c.stage.lamp.diffuse.set(0.8, 0.85, 1);
    c.stage.lamp.intensity = 6;
    c.stage.lamp.range = 14;
  },
};

export const CREDITS_SHOTS: Shot[] = [credits];
