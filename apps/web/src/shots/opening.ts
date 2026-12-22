// The opening: the two silent title cards, the ninja on the wasteland, the NINJA logo flying away.
import { Vector3 } from '@babylonjs/core';
import { clamp, drawOf, mix, pictureOf, smooth } from './progress.ts';
import { NINJA } from './colours.ts';
import { PURPLE, type Shot } from './shot.ts';

const V = (x: number, y: number, z: number): Vector3 => new Vector3(x, y, z);
/** The tick at which the ninja's standing pictures last began their round */
let standFrom = 0;

/** gMELONSCOOP and g2035: the cards of 1996, extruded, turning slowly towards the camera out of the dark. */
const titles: Shot = {
  scenes: ['melon', '2035'],
  update(c) {
    const id = c.frame.scene === 'melon' ? 'melonscoop' : 'year2035';
    // the cards of 1996 are flat colour on black, every line of them readable: the lettering lights itself,
    // the lamp only adds a sheen as it passes
    const logo = c.logos[id].show().glow(0.75);
    // a fade of 130 retraces up, a hold, 130 down: the turn follows the scene's own tick count
    const length = c.frame.scene === 'melon' ? 260 * 2 / 2 + 140 + 260 : 260 + 70 + 260;
    const s = clamp(c.ticks / length);
    logo.root.position.set(0, 0, mix(-0.5, 0.3, s));
    // (a slow turn of a few degrees: at half a radian the small lines closed up and could not be read)
    logo.root.rotation.set(mix(0.05, -0.02, s), mix(-0.16, 0.12, s), 0);
    c.stage.look({ sky: '#000000', fog: 0, key: [-0.4, -0.3, -1], keyColor: '#ffffff', keyPower: 2.2, rimColor: '#6a8aff', rimPower: 1,
      ambient: '#20283c', ambientPower: 0.5, bloom: 0, vignette: 0.6, contrast: 1.0, grain: 0 });
    // as big on the screen as the card of 1996
    c.stage.shoot(V(0, 0, 3.65), V(0, 0, 0), 0.75);
    // a light sweeps across the letters
    c.stage.lamp.position.set(mix(-5, 5, s), 1.2, 2.2);
    c.stage.lamp.diffuse.set(1, 0.9, 0.8);
    c.stage.lamp.intensity = 2.5;
    c.stage.lamp.range = 12;
  },
};

// The intro's camera, fitted to the layers of 1996 (to 2 pixels): it pans with the far layer's scroll and
// trucks along a line 5.2 m in front of the ninja with the near layer's, so that he and the skull on its
// pole cross the screen when and where they cross it in 1996; his size fixes the field of view.
/** Vertical field of view */
const FOV = 0.48;
/** Screen pixels per radian at the centre, for 320 pixels across a 4:3 picture */
const F = 160 / Math.tan(Math.atan(Math.tan(FOV / 2) * (4 / 3)));
/** Metres the camera trucks per pixel of near-layer scroll, and the scroll at which it is level with him */
const TRUCK = 0.007;
const NEAR0 = 1280;
const DIST = 5.25;      // (he is 87 percent of the picture's height at the end, 22 s: head on row 14, feet on row 238)
/** Height over his feet (from the horizon and his feet in 1996) */
const EYE = 0.9;
/** The camera's turn when the far layer has scrolled all the way (358 px): it looks straight at the city */
const END_YAW = Math.atan2(1900, 330);

/**
 * The breaks in the clouds where the moonlight falls through, as gSEQ1_LAYER1 has them: Blender azimuths
 * (from +x towards +y) 143, 104, 75 and 51 degrees, 2.1 km out (blender/sets/wasteland.py SHAFTS), on the
 * Babylon ground plane (x, z = -y).
 */
const BREAKS: [number, number][] = [143, 104, 75, 51].map((a) => [Math.cos((a * Math.PI) / 180) * 2100, -Math.sin((a * Math.PI) / 180) * 2100]);

/**
 * The intro (gSEQ1, aSEQ1_NINJA): three layers of 1996 scroll at three speeds, the ninja stands on the
 * nearest. In 3D all of it is modelled at real scale (blender/sets/wasteland.py): the camera pans with the
 * far layer's scroll (the city and the clouds are 2 km away, so a pan is all that moves them) and trucks so
 * that he is exactly where the near layer has him.
 * Lightning: the palette flashes; here a light from the clouds flashes instead of the whole picture.
 */
const intro: Shot = {
  scenes: ['intro'],
  fadeBank: 0,
  update(c) {
    c.sets.use('wasteland');
    const far = drawOf(c.frame, 1)?.x ?? 0;
    const near = drawOf(c.frame, 2)?.x ?? 0;
    const lightning = c.stage.flash;
    c.stage.flash = 0;
    c.stage.look({ sky: '#04051a', fog: 0.00012, fogColor: '#1a2452', key: [0.7, -1.35, -0.38], keyColor: '#a4aadc', keyPower: 0.85,
      rimColor: '#ff5a8a', rimPower: 0.12, ambient: '#2c3878', ambientPower: 0.36,
      // (the lightning stands in the clouds to the left behind the city, high: it lights the rock and his shoulders from there)
      bolt: [-0.45, 0.78, -0.35, lightning * 0.9],
      exposure: 1.1, contrast: 1.15, bloom: 0.35, grain: 0, vignette: 1.5, near: 0.2, far: 30000, ...PURPLE,
      // (aSEQ1_NINJA: wraps and all in the purples #1f0023, #270f2b, #3b1f3f; only the scarf and sash red)
      night: [0.025, 0.022, 0.014], castWarm: 0, castAdd: [0.10, 0.022, 0.05], cast: [0.45, 0.5, 0.4], skinAdd: [-0.6, -0.6, -0.4], castDark: 0.04, castDeep: 1 });
    // Blender azimuth (from +x towards +y) of the camera's axis: pans right as the far layer scrolls
    const az = END_YAW + (358 - far) / F;
    const dir = (a: number): Vector3 => V(Math.cos(a), 0, -Math.sin(a));
    const pos = V(TRUCK * (near - NEAR0), EYE + 0.02, DIST);
    // the horizon sits at 59% down the 1996 screen: the camera looks a little up
    const look = pos.add(dir(az).scale(100));
    look.y += 100 * Math.tan(0.042);
    c.stage.shoot(pos, look, FOV);
    c.stage.aimRim(V(0, 1.2, 0));
    // aSEQ1_NINJA: sixteen pictures, five ticks each, round and round: the clip is as long, and keeps in step with
    // them (the heavy breath falls on the last six), running on smoothly between
    const pic = pictureOf(c.frame, 3, 16);
    let turn = (c.ticks - standFrom) / 80;
    if (pic >= 0) {
      const off = (((turn - pic / 16) % 1) + 1.5) % 1 - 0.5;
      if (Math.abs(off) > 0.1) {
        standFrom = c.ticks - pic * 5;
        turn = pic / 16;
      }
    }
    // (he stands turned to the left of the picture: we see his broad back, his right side, his face away to the left)
    c.ninja.show().place(0.0, 0.0, 0, Math.PI + 0.14, 0.955).paint(NINJA.intro, c.stage.current).pose('stand', turn, c.dt);
    // the storm: volumetric clouds, the moonlight through the four breaks of the painting
    const storm = c.fx.storm.show();
    storm.time = c.m.time / 1000;
    storm.flash = lightning;
    // (round 10: the night of gSEQ1_LAYER1 again: the deck #07072b, the clear band under it #2b3b5f. The rays were
    // laid over all of it and lifted the whole sky to a pale violet)
    storm.haze.set(0.010, 0.032, 0.115);
    storm.shade.set(0.004, 0.004, 0.066);
    storm.breaks = BREAKS;
    // a heavy, dark deck, as painted: little of the moon gets through it but at the breaks
    storm.moon.set(0.13, 0.31, 0.88);
    storm.cover = 0.74;
    // DO NOT CHANGE (user, round 5): the marched, volumetric clouds are the sky the intro keeps. A sweep replaced
    // them with gSEQ1_LAYER1 drawn flat (`StormSky.painted`); it looked worse and was taken back.
    storm.painted = 0;
    const moon = c.fx.moonlight.show(c.sets.current?.meshes);
    moon.time = storm.time;
    moon.flash = lightning;
    moon.rays = 0.26;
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
    // DO NOT CHANGE (user, round 5): the zooming logo stays lit, glossy and at this size. A sweep made it flat
    // self-lit red and 0.77 of the size after gSEQ2_LOGO; it looked worse and was taken back.
    const l = c.logos.ninja.show().glow(0.05);
    c.stage.look({ blur: 1.5, sky: '#000000', fog: 0, key: [0.3, -0.4, -1], keyColor: '#ffe0d0', keyPower: 3.5, rimColor: '#ff5040', rimPower: 3,
      ambient: '#301818', ambientPower: 0.4, bloom: 0, vignette: 2.5 });       // (bloom 0.08 until the motion blur kept light above white: 0 gives the same picture as before)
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
    // the 2 is painted on behind the letters in one brush stroke over seven pictures (aSEQ2_LOGO): in 3D
    // the stroke grows between them, as far along as the picture (and the tick into the next) has it
    l.reveal(shine ? Math.min(1, (shine.pic - 19 + (shine.pic < 26 ? c.frac : 0)) / 7) : 0);
    c.stage.lamp.position.set(shine ? mix(-6, 6, (shine.pic - 19) / 7) : -20, 1, l.root.position.z + 3);
    c.stage.lamp.diffuse.set(1, 1, 1);
    c.stage.lamp.intensity = shine ? 80 : 0;
    c.stage.lamp.range = 20;
  },
};

export const OPENING_SHOTS: Shot[] = [titles, intro, logo];
