// The credits (VGA mode 12h in 1996): the NINJA 2 logo, and eight pages of text fading in and out.
import { Mesh, MeshBuilder, StandardMaterial, Vector3 } from '@babylonjs/core';
import { gCREDITS1 } from '../demo/files.ts';
import { flat } from '../render/effects.ts';
import { pictureTexture } from '../render/pictures.ts';
import { mix } from './progress.ts';
import type { Ctx, Shot } from './shot.ts';

const pages = new Map<number, Mesh>();

/** A page of text: the picture of 1996 (640x512, white on black) on a card under the logo. */
function page(c: Ctx, index: number): Mesh {
  let p = pages.get(index);
  if (!p) {
    p = MeshBuilder.CreatePlane(`credits${index}`, { width: 6.4, height: 5.12 }, c.stage.scene);
    const m = flat(c.stage.scene, `credits${index}`, pictureTexture(c.stage.scene, c.m.pGraphics, gCREDITS1 + index, { brighten: 1.2 }));
    m.useAlphaFromDiffuseTexture = true;
    p.material = m;
    pages.set(index, p);
  }
  return p;
}

const credits: Shot = {
  scenes: ['Credits'],
  update(c) {
    const cr = c.m.credits ?? { page: -1, text: 0 };
    c.stage.brightness = 1;
    c.stage.flash = 0;
    c.stage.look({ sky: '#000000', fog: 0, key: [0.4, -0.5, -1], keyColor: '#e8eeff', keyPower: 2.6, rimColor: '#7a6ad8', rimPower: 3,
      ambient: '#1c2030', ambientPower: 0.5, bloom: 0.5, vignette: 2.5 });
    const t = c.ticks / 57.1;
    const l = c.logos.credits.show().glow(0.05);
    l.root.position.set(0, 1.35, 0);
    l.root.rotation.set(0.05 * Math.sin(t * 0.4), 0.22 * Math.sin(t * 0.25), 0);
    c.stage.shoot(new Vector3(0, 0.2, 8.5), new Vector3(0, 0.2, 0), 0.7);
    c.stage.lamp.position.set(mix(-6, 6, (Math.sin(t * 0.3) + 1) / 2), 2.5, 3);
    c.stage.lamp.diffuse.set(0.8, 0.85, 1);
    c.stage.lamp.intensity = 30;
    for (const [i, p] of pages) p.setEnabled(i === cr.page);
    if (cr.page >= 0) {
      const p = page(c, cr.page);
      p.setEnabled(true);
      // the logo takes the top of the picture; the text lies below it
      p.position.set(0, -1.3, 0.3);
      (p.material as StandardMaterial).alpha = cr.text;
    }
  },
};

export const CREDITS_SHOTS: Shot[] = [credits];
