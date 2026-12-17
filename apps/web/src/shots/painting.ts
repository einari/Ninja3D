import { Mesh, MeshBuilder, Vector3 } from '@babylonjs/core';
import { flat } from '../render/effects.ts';
import { pictureTexture } from '../render/pictures.ts';
import type { Ctx, Shot } from './shot.ts';

/**
 * The fallback: the pictures of 1996 the frame shows, as cards hung in front of the camera, in the order
 * they were drawn. Scenes without a 3D shot yet look like this.
 */
export function paintingShot(scenes: string[]): Shot {
  const cards = new Map<number, Mesh>();
  return {
    scenes,
    update(c: Ctx) {
      c.stage.look({ sky: '#000000', fog: 0 });
      c.stage.shoot(new Vector3(0, 0, 3), new Vector3(0, 0, 0), 0.8);
      for (const m of cards.values()) m.setEnabled(false);
      c.frame.draws.forEach((d, i) => {
        if (d.pic < 0) return;
        let card = cards.get(d.pic);
        if (!card) {
          card = MeshBuilder.CreatePlane(`card${d.pic}`, { width: 2.5, height: 2 }, c.stage.scene);
          card.material = flat(c.stage.scene, `card${d.pic}`, pictureTexture(c.stage.scene, c.m.pGraphics, d.pic));
          cards.set(d.pic, card);
        }
        card.position.set(0, 0, i * 0.001);
        card.setEnabled(true);
      });
    },
  };
}
