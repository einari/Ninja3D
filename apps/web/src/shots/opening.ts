// The opening: the two silent title cards, the ninja on the wasteland, the NINJA logo flying away.
import { Vector3 } from '@babylonjs/core';
import { gSEQ1_LAYER1, gSEQ1_LAYER2 } from '../demo/files.ts';
import { clamp, drawOf, mix, smooth } from './progress.ts';
import type { Shot } from './shot.ts';

const V = (x: number, y: number, z: number): Vector3 => new Vector3(x, y, z);

/** gMELONSCOOP and g2035: the cards of 1996, extruded, turning slowly towards the camera out of the dark. */
const titles: Shot = {
  scenes: ['melon', '2035'],
  update(c) {
    const id = c.frame.scene === 'melon' ? 'melonscoop' : 'year2035';
    const logo = c.logos[id].show().glow(0.08);
    // a fade of 130 retraces up, a hold, 130 down: the turn follows the scene's own tick count
    const length = c.frame.scene === 'melon' ? 260 * 2 / 2 + 140 + 260 : 260 + 70 + 260;
    const s = clamp(c.ticks / length);
    logo.root.position.set(0, 0, mix(-1.2, 0.4, s));
    logo.root.rotation.set(mix(0.12, -0.04, s), mix(-0.5, 0.35, s), 0);
    c.stage.look({ sky: '#000000', fog: 0, key: [-0.4, -0.3, -1], keyColor: '#ffffff', keyPower: 3.2, rimColor: '#6a8aff', rimPower: 2,
      ambient: '#20283c', ambientPower: 0.5, bloom: 0.6, vignette: 3 });
    c.stage.shoot(V(0, 0, 5.2), V(0, 0, 0), 0.75);
    // a light sweeps across the letters
    c.stage.lamp.position.set(mix(-5, 5, s), 1.2, 2.2);
    c.stage.lamp.diffuse.set(1, 0.9, 0.8);
    c.stage.lamp.intensity = 25;
    c.stage.lamp.range = 12;
  },
};

/** Ninja pixels per metre at his depth: his sprite is about 300 pixels from crown to sole, he is 2.09 m. */
const K = 0.0075;
/** Where he stands on the near layer, in its pixels: there the 3D camera is centred on him, as the 1996 screen is. */
const NINJA_AT = 1127;

/**
 * The intro (gSEQ1, aSEQ1_NINJA): three layers scroll past at three speeds, the ninja stands on the
 * nearest. In 3D that is a camera trucking right past him; the far layers get their parallax for free.
 * Lightning: the palette flashes; here the sky and a light from it flash instead of the whole picture.
 */
const intro: Shot = {
  scenes: ['intro'],
  fadeBank: 0,
  update(c) {
    c.sets.use('wasteland');
    const near = drawOf(c.frame, 2)?.x ?? 0;
    const lightning = c.stage.flash;
    c.stage.flash = 0;
    c.stage.look({ sky: '#0a1030', fog: 0.012, key: [0.2, -0.5, 1], keyColor: '#9ab0ff', keyPower: 1.2 + lightning * 14, rimColor: '#aab8ff',
      rimPower: 2.5 + lightning * 10, ambient: '#2a3468', ambientPower: 0.7 + lightning * 2, exposure: 1.25 + lightning * 0.6, bloom: 0.5 });
    // camera: behind him, trucking along x as the near layer scrolls
    const x = (near - NINJA_AT) * K;
    c.stage.shoot(V(x + 0.15, 1.42, 2.9), V(x + 0.15, 1.5, -40), 0.66);
    c.ninja.show().place(0, 0.02, -0.2, Math.PI).pose('stand', c.ticks / 57.1 / 3.6, c.dt);
    // the sky and the sea with the city, painted in 1996, hung far behind
    // Each backdrop turns with its own layer's scroll of 1996, so the far layers keep their parallax exactly:
    // the 320 pixels on screen are centred on the camera's axis.
    const turn = (pic: number, arc: number): number => {
      const d = drawOf(c.frame, pic);
      return d ? ((d.x + 160) / 700 - 0.5) * arc : 0;
    };
    c.fx.backdrop(gSEQ1_LAYER1, 260, 1.9, -30, 150, { brighten: 0.8 + lightning * 3, yaw: turn(gSEQ1_LAYER1, 1.9) }).position.x = x;
    c.fx.backdrop(gSEQ1_LAYER2, 200, 2.2, -70, 162, { brighten: 0.8 + lightning * 1.5, yaw: turn(gSEQ1_LAYER2, 2.2) }).position.x = x;
  },
};

/**
 * The logo (gSEQ2_LOGO): BitmapZoom from 7,600 pixels wide down to about 54, with motion blur. In 3D the
 * logo flies away from the camera, its width on screen exactly the zoomed width of 1996.
 */
const logo: Shot = {
  scenes: ['logo'],
  update(c) {
    const z = c.frame.draws.find((d) => d.op === 'zoom')?.zoom;
    const w = z?.w ?? 320;
    const l = c.logos.ninja.show().glow(0.15);
    c.stage.look({ sky: '#000000', fog: 0, key: [0.3, -0.4, -1], keyColor: '#ffe0d0', keyPower: 3.5, rimColor: '#ff5040', rimPower: 3,
      ambient: '#301818', ambientPower: 0.4, bloom: 0.8, vignette: 2.5 });
    const fov = 0.7;
    const aspect = c.stage.width / Math.max(1, c.stage.height);
    const half = Math.tan(fov / 2) * aspect;
    // the logo (4 m) is w/320 of the screen width: its distance from the camera
    const dist = 2 / ((w / 320) * half);
    const cy = z ? (z.oy + z.h / 2 - 128) / 128 : 0;
    l.root.position.set(0, -cy * dist * Math.tan(fov / 2) * 0.0, -dist + 6);
    const spin = smooth(0, 1, 1 - w / 7600);
    l.root.rotation.set(0, 0.25 * (1 - spin) * Math.sin(c.ticks / 30), 0);
    c.stage.shoot(V(0, 0, 6), V(0, 0, -100), fov);
    // the shine of aSEQ2_LOGO: a light passing over the letters at the end
    const shine = drawOf(c.frame, 19, 8);
    c.stage.lamp.position.set(shine ? mix(-6, 6, (shine.pic - 19) / 7) : -20, 1, l.root.position.z + 3);
    c.stage.lamp.diffuse.set(1, 1, 1);
    c.stage.lamp.intensity = shine ? 80 : 0;
    c.stage.lamp.range = 20;
  },
};

export const OPENING_SHOTS: Shot[] = [titles, intro, logo];
