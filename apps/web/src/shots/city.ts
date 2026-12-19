// The city (gSEQ3), the chase up the street (aSEQ3_CHASE), the ninja on the tower (gSEQ7), the leap into
// the clouds (gSEQ11).
import { StandardMaterial, Texture, Vector3 } from '@babylonjs/core';
import { aSEQ11_NINJA } from '../demo/files.ts';
import { clamp, drawOf, mix, pictureOf, smooth } from './progress.ts';
import type { Ctx, Shot } from './shot.ts';

const V = (x: number, y: number, z: number): Vector3 => new Vector3(x, y, z);

function street(c: Ctx): void {
  c.sets.use('street');
  // a cold moon from behind the ruins, the pink of the neon on the tenement's corner
  c.stage.look({ sky: '#0a0e2a', fog: 0.009, fogColor: '#34487c', key: [0.35, -0.5, 0.8], keyColor: '#8a9cff', keyPower: 1.3,
    rimColor: '#9ab0ff', rimPower: 1.6, ambient: '#4a4c90', ambientPower: 1.1, exposure: 1.15, bloom: 0.45, grain: 0 });
  const neon = c.sets.mark('street', 'lamp_neon', [5, 5, -9]);
  c.stage.lamp.position.copyFrom(neon);
  c.stage.lamp.diffuse.set(1, 0.3, 0.6);
  c.stage.lamp.intensity = 16;
  c.stage.lamp.range = 14;
}

/**
 * The city: the near layer scrolls 344 rows, the middle 256, the far 94 - a camera craning down from the
 * roofs to the street. Its height follows the near layer: row 0 at the roofs, row 344 at eye height.
 */
const city: Shot = {
  scenes: ['city'],
  update(c) {
    street(c);
    // the near layer scrolls rows 29..344 of 600: the crane descends with it
    const near = drawOf(c.frame, 28)?.y ?? 29;
    const eased = clamp((near - 29) / (344 - 29));
    const top = c.sets.mark('street', 'cam_top');
    const low = c.sets.mark('street', 'cam_street');
    const pos = Vector3.Lerp(top, low, eased);
    const look = Vector3.Lerp(c.sets.mark('street', 'look_top'), c.sets.mark('street', 'look_street'), eased);
    c.stage.shoot(pos, look, 0.96);
  },
};

type Key = [number, number, number];

/** A point on a path of [share, x, y] keys (set metres, Blender ground axes), in Babylon's axes with its heading. */
function follow(keys: Key[], s: number): { x: number; z: number; yaw: number } | undefined {
  if (s < keys[0]![0] || s > keys[keys.length - 1]![0]) return undefined;
  const at = (q: number): [number, number] => {
    let i = 0;
    while (i < keys.length - 2 && q > keys[i + 1]![0]) i++;
    const [s0, x0, y0] = keys[i]!;
    const [s1, x1, y1] = keys[i + 1]!;
    const u = clamp((q - s0) / (s1 - s0));
    return [mix(x0, x1, u), mix(y0, y1, u)];
  };
  const [x, y] = at(s);
  const [x2, y2] = at(Math.min(keys[keys.length - 1]![0], s + 0.01));
  const [x1, y1] = at(Math.max(keys[0]![0], s - 0.01));
  return { x, z: -y, yaw: Math.atan2(x2 - x1, -(y2 - y1)) };
}

/** aSEQ3_CHASE (45 pictures, 7 ticks each): far up the street the kid runs towards us, the mutant after him. */
const chase: Shot = {
  scenes: ['city-chase'],
  update(c) {
    street(c);
    c.stage.motion.motionStrength = 1.8;
    c.stage.shoot(c.sets.mark('street', 'cam_street'), c.sets.mark('street', 'look_street'), 0.96);
    const pic = Math.max(0, pictureOf(c.frame, 31, 45));
    const s = clamp((pic + c.frac) / 45);
    // as in the pictures (ground positions in the set's metres, x right, y away from the camera): the kid
    // comes from far up the street on the left, over the mounds, past the camera and out at the right; the
    // mutant shows far behind him once, then lunges in after him close to the camera
    const kidPath: Key[] = [[0.1, -12, 32], [0.36, -5, 16], [0.53, -1.2, 8.0], [0.66, -0.4, 4.6], [0.77, 1.3, 4.2], [0.87, 3.4, 3.9], [0.95, 6, 3.8]];
    const mutPath: Key[] = [[0.3, -10, 26], [0.42, -8, 20], [0.7, -4.8, 7.5], [0.77, -3.2, 6.0], [0.87, 0.3, 4.6], [1.0, 5, 4]];
    const kp = follow(kidPath, s);
    if (kp) c.kid.show().place(kp.x, 0, kp.z, kp.yaw).pose('run', c.ticks / 57.1 / 0.42, c.dt);
    const mp = s < 0.42 || s > 0.7 ? follow(mutPath, s) : undefined;
    if (mp) c.mutant.show().place(mp.x, 0, mp.z, mp.yaw).pose('run', c.ticks / 57.1 / 0.62, c.dt);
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
    c.stage.look({ sky: '#141232', fog: 0.008, fogColor: '#4a4880', key: [-0.3, -0.5, -0.8], keyColor: '#9a9aff', keyPower: 1.4, rimColor: '#c0c8ff', rimPower: 2.8,
      ambient: '#3a3870', ambientPower: 0.8, bloom: 0.4, grain: 0 });
    const row = drawOf(c.frame, 147)?.y ?? 532;
    // rows of the 800-row picture: the centre of the screen is row + 128; he is 2.09 m from sole to crown
    const centre = (row + 128) / 800;
    const at = c.sets.mark('tower', 'at_ninja');
    const h = at.y + 2.09 * (1 - centre);
    c.ninja.show().place(at.x, at.y, at.z, 0).pose('cross', c.ticks / 57.1 / 2.4, c.dt);
    c.stage.shoot(V(at.x + 0.2, h - 0.12, at.z + 2.3), V(at.x, h + 0.02, at.z), 0.34);
  },
};

/**
 * In the air (gSEQ11_CLOUDS, gSEQ11_MBLURR, aSEQ11_NINJA): he rises towards the clouds and the light through
 * them, arms spread, the speed lines rushing past; at the end he turns over to fall.
 */
const air: Shot = {
  scenes: ['air'],
  update(c) {
    c.sets.use('sky');
    c.stage.look({ blur: 1.6, sky: '#0a1448', fog: 0.0, key: [0.0, -1, 0.15], keyColor: '#c0d0ff', keyPower: 2.2, rimColor: '#e0e8ff', rimPower: 3.0,
      ambient: '#3a5ab0', ground: '#0a1030', ambientPower: 0.9, bloom: 0.5, exposure: 1.1, grain: 0 });
    const pic = Math.max(0, pictureOf(c.frame, aSEQ11_NINJA, 30));
    const t = c.ticks / 57.1;
    // 1996: while gSEQ11_MBLURR scrolls (its rows count down) he shoots up through the streaks; then he is
    // out above the cloud sea, slows, turns and begins to fall
    const blur = drawOf(c.frame, 174);
    const turning = clamp((pic - 23) / 6);
    const out = smooth(5.0, 6.5, t);
    const y = mix(-100 + t * 14, 8 + 4 * Math.sin(Math.min(1, Math.max(0, t - 5.5) / 4) * Math.PI * 0.5), out);
    c.ninja.show().place(0, y, 0, Math.PI + turning * Math.PI * 0.7).pose('fall', t / 1.6, c.dt);
    // from in front and a little below, he rising towards the top of the picture
    const chest = c.ninja.bone('chest');
    chest?.computeWorldMatrix(true);
    const at = chest?.getAbsolutePosition().clone() ?? V(0, y + 1.4, 0);
    // close behind him, as aSEQ11 draws him: big, his back and the sword to us, a little left of the middle.
    // While rising: from a little below; out above the clouds: from a little above, the cloud sea below him
    c.stage.shoot(at.add(V(0.5, mix(-0.9, 0.9, out), 2.9)), at.add(V(0.35, mix(0.1, 0.25, out), 0)), 0.85);
    // the streaks rush down past him
    const st = c.stage.scene.getMaterialByName('streaks') as StandardMaterial | null;
    const tex = st?.emissiveTexture as Texture | null;
    if (tex) tex.vOffset = (blur ? blur.y : 0) / 256;
    c.fx.speedLines(!!blur, V(0, y, 0), t, 30 * (1 - turning));
    // the cloud sea: volumetric, he bursts out of its top; the beam of moonlight falls on it behind him
    const sea = c.fx.cloudSea.show();
    sea.time = c.m.time / 1000;
  },
};

export const CITY_SHOTS: Shot[] = [city, chase, tower, air];
