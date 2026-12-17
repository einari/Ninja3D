// The city (gSEQ3), the chase up the street (aSEQ3_CHASE), the ninja on the tower (gSEQ7), the leap into
// the clouds (gSEQ11).
import { Vector3 } from '@babylonjs/core';
import { aSEQ11_NINJA, gSEQ11_CLOUDS, gSEQ3_LAYER3, gSEQ7_BACK } from '../demo/files.ts';
import { clamp, drawOf, mix, pictureOf, smooth } from './progress.ts';
import type { Ctx, Shot } from './shot.ts';

const V = (x: number, y: number, z: number): Vector3 => new Vector3(x, y, z);

function street(c: Ctx): void {
  c.sets.use('street');
  c.stage.look({ sky: '#0a0c26', fog: 0.012, key: [0.5, -0.6, -0.6], keyColor: '#6a7aff', keyPower: 1.1, rimColor: '#ff5aa0', rimPower: 2.4,
    ambient: '#2a2a5a', ambientPower: 0.6, bloom: 0.4 });
  const neon = c.sets.mark('street', 'lamp_neon', [-7.5, 3.6, -4]);
  c.stage.lamp.position.copyFrom(neon);
  c.stage.lamp.diffuse.set(1, 0.25, 0.55);
  c.stage.lamp.intensity = 14;
  c.stage.lamp.range = 12;
  c.fx.backdrop(gSEQ3_LAYER3, 240, 1.4, -10, 110, { brighten: 0.9 });
}

/**
 * The city: the near layer scrolls 344 rows, the middle 256, the far 94 - a camera craning down from the
 * roofs to the street. Its height follows the near layer: row 0 at the roofs, row 344 at eye height.
 */
const city: Shot = {
  scenes: ['city'],
  update(c) {
    street(c);
    const near = drawOf(c.frame, 28)?.y ?? 0;
    const s = clamp((near + c.frac * 0.4) / 344);
    const eased = s;
    const top = c.sets.mark('street', 'cam_top');
    const low = c.sets.mark('street', 'cam_street');
    const pos = Vector3.Lerp(top, low, eased);
    const look = Vector3.Lerp(c.sets.mark('street', 'look_top'), c.sets.mark('street', 'look_street'), eased);
    c.stage.shoot(pos, look, 0.9);
  },
};

/** aSEQ3_CHASE (45 pictures, 7 ticks each): far up the street the kid runs towards us, the mutant after him. */
const chase: Shot = {
  scenes: ['city-chase'],
  update(c) {
    street(c);
    c.stage.shoot(c.sets.mark('street', 'cam_street'), c.sets.mark('street', 'look_street'), 0.9);
    const pic = Math.max(0, pictureOf(c.frame, 31, 45));
    const s = clamp((pic + c.frac) / 45);
    const far = c.sets.mark('street', 'chase_far');
    const near = c.sets.mark('street', 'chase_near');
    // the kid: from the far end to past the camera; the mutant comes into sight at picture 12, catches up
    const k = Vector3.Lerp(far, near, mix(0.62, 1.0, smooth(0.0, 1.0, s)));
    c.kid.show().place(k.x - 0.6, 0.15, k.z, 0).pose('run', c.ticks / 57.1 / 0.42, c.dt);
    const u = smooth(0.25, 1.0, s);
    if (u > 0) {
      const p = Vector3.Lerp(far, near, mix(0.5, 0.97, u));
      c.mutant.show().place(p.x + 0.8, 0.15, p.z - 3, 0).pose('run', c.ticks / 57.1 / 0.62, c.dt);
    }
  },
};

/**
 * The ninja on the tower: gSEQ7_NINJA scrolls from row 532 to 60 (his shins to his head), gSEQ7_BACK slower
 * behind him. A crane up in front of him; the head and the body move as their two sprites do (aSEQ7_*).
 */
const tower: Shot = {
  scenes: ['tower'],
  update(c) {
    c.sets.use('tower');
    c.stage.look({ sky: '#0c1030', fog: 0.006, key: [-0.3, -0.5, -0.8], keyColor: '#8a9aff', keyPower: 1.6, rimColor: '#c0c8ff', rimPower: 3.2,
      ambient: '#2a3060', ambientPower: 0.6, bloom: 0.55 });
    const row = drawOf(c.frame, 147)?.y ?? 532;
    // rows of the 800-row picture: the centre of the screen is row + 128; he is 2.09 m from sole to crown
    const centre = (row + 128) / 800;
    const at = c.sets.mark('tower', 'at_ninja');
    const h = at.y + 2.09 * (1 - centre);
    c.ninja.show().place(at.x, at.y, at.z, 0).pose('cross', c.ticks / 57.1 / 2.4, c.dt);
    c.stage.shoot(V(at.x + 0.25, h - 0.15, at.z + 2.6), V(at.x, h + 0.05, at.z), 0.6);
    c.fx.backdrop(gSEQ7_BACK, 300, 1.3, at.y - 120 + (532 - row) * 0.04, 260, { brighten: 0.8 });
  },
};

/**
 * In the air (gSEQ11_CLOUDS, gSEQ11_MBLURR, aSEQ11_NINJA): he rises towards the clouds and the light through
 * them, arms spread, the speed lines rushing past; at the end he turns over to fall.
 */
const air: Shot = {
  scenes: ['air'],
  update(c) {
    c.sets.use(null);
    c.stage.look({ sky: '#0a1a50', fog: 0.004, key: [0.1, -1, 0.2], keyColor: '#c0d0ff', keyPower: 3.0, rimColor: '#ffffff', rimPower: 2.0,
      ambient: '#3a5ab0', ground: '#0a1030', ambientPower: 0.9, bloom: 0.9, exposure: 1.1 });
    const pic = Math.max(0, pictureOf(c.frame, aSEQ11_NINJA, 30));
    const t = c.ticks / 57.1;
    const lines = drawOf(c.frame, 174);
    const turning = clamp((pic - 23) / 6);
    // he rises along y; the camera rises with him, a little below, looking up past him at the clouds
    const y = 40 + t * mix(14, 4, smooth(4, 9, t));
    c.ninja.show().place(0, y, 0, 0.2 + turning * 2.4).pose('fall', t / 1.6, c.dt);
    c.ninja.root.rotation.x = 0;
    c.stage.shoot(V(0.5, y - 0.2, 3.3), V(0, y + 1.1, 0), 0.8);
    c.fx.speedLines(!!lines, V(0, y, 0), t, 30 * (1 - turning));
    // the clouds of 1996 on a wide band all round, from below his feet to far over his head
    c.fx.backdrop(gSEQ11_CLOUDS, 50, Math.PI * 1.6, 0, 1, { brighten: 1.1 });
    const clouds = c.fx.backdrop(gSEQ11_CLOUDS, 50, Math.PI * 1.6, y - 30 - (drawOf(c.frame, gSEQ11_CLOUDS)?.y ?? 64) * 0.2, 140, { brighten: 1.1 });
    void clouds;
  },
};

export const CITY_SHOTS: Shot[] = [city, chase, tower, air];
