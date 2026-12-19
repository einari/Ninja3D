// The alley: seven paintings of 1996 are one place seen from different cameras (blender/sets/alley.py).
// Babylon coordinates: the door is at z = -8, the open end at z = +26; actors with yaw 0 face +z.
import { Matrix, Plane, Quaternion, StandardMaterial, Texture, Vector3 } from '@babylonjs/core';
import {
  aSEQ12_NINJA, aSEQ21_CUT, aSEQ4_CHASE, aSEQ9_NINJA, aSEQ22_NINJA,
} from '../demo/files.ts';
import { animShare, clamp, mix, pictureOf, runShare, smooth } from './progress.ts';
import type { Ctx, Shot } from './shot.ts';

const V = (x: number, y: number, z: number): Vector3 => new Vector3(x, y, z);
const NIGHT = { sky: '#05061a', fog: 0.012, fogColor: '#2a3262', key: [0.35, -0.75, -0.55] as [number, number, number], keyColor: '#9aa8ff', keyPower: 1.5,
  rimColor: '#9ab0ff', rimPower: 2.0, ambient: '#4a5490', ground: '#10101c', ambientPower: 0.95, exposure: 1.1, grain: 0,
  // the people drawn lit against the dark paintings, as the sprites are (Look.fill)
  fill: 0.9 };

/** The alley at night, its door lamp on. */
function alley(c: Ctx, extra: Partial<Parameters<Ctx['stage']['look']>[0]> = {}, ...only: string[]): void {
  c.sets.use('alley', ...only);
  c.stage.look({ ...NIGHT, ...extra });
  const lamp = c.sets.mark('alley', 'door_lamp', [0, 3.08, -7.35]);
  c.stage.lamp.position.copyFrom(lamp);
  c.stage.lamp.diffuse.set(1, 0.78, 0.3);
  c.stage.lamp.intensity = 12;
  c.stage.lamp.range = 4.5;
}

/** One of the cameras of the paintings, by its name in the set. */
function camera(c: Ctx, name: string, fov: number, offset = V(0, 0, 0)): void {
  const pos = c.sets.mark('alley', `cam_${name}`).addInPlace(offset);
  const look = c.sets.mark('alley', `look_${name}`).addInPlace(offset);
  c.stage.shoot(pos, look, fov);
}

type Key = [number, number, number];

/** A point on a path of [picture, x, z] keys (Babylon ground axes), with its heading; undefined outside it. */
function path(keys: Key[], p: number): { x: number; z: number; yaw: number } | undefined {
  if (p < keys[0]![0] || p > keys[keys.length - 1]![0]) return undefined;
  const at = (q: number): [number, number] => {
    let i = 0;
    while (i < keys.length - 2 && q > keys[i + 1]![0]) i++;
    const [p0, x0, z0] = keys[i]!;
    const [p1, x1, z1] = keys[i + 1]!;
    const u = clamp((q - p0) / (p1 - p0));
    return [mix(x0, x1, u), mix(z0, z1, u)];
  };
  const [x, z] = at(p);
  const [x1, z1] = at(Math.max(keys[0]![0], p - 0.3));
  const [x2, z2] = at(Math.min(keys[keys.length - 1]![0], p + 0.3));
  return { x, z, yaw: Math.atan2(x2 - x1, z2 - z1) };
}

/**
 * aSEQ4_CHASE (28 pictures, 6 ticks each) over gSEQ4_LAYER1/2: from the side street on the left the kid
 * sprints along the foot of the end wall towards the lit door, the mutant lunging in after him; both
 * vanish behind the low roof in front on the right. The camera is fitted to the painting (the vents, the
 * door, the drainpipe line up with OVERLAY=1); the paths are the sprites' feet, put down on the ground
 * from that camera (picture, x, z).
 */
const KID_RUN: Key[] = [[-0.5, -8.9, -5.8], [0, -8.6, -5.7], [3, -6.0, -4.9], [7, -3.9, -4.45], [11, -2.35, -4.7], [15, -0.65, -5.2], [19, 0.8, -6.2], [21, 1.5, -6.7], [27, 3.6, -7.3]];
// (the mutant's pictures reach forward with his arms: his feet are 0.4 m behind the middle of them)
const MUTANT_RUN: Key[] = [[11.5, -9.0, -5.5], [13, -7.2, -5.0], [15, -4.9, -4.6], [17, -3.7, -4.55], [19, -2.1, -4.55], [21, -0.55, -4.6], [22, -0.05, -4.8], [24, 1.05, -5.6], [26, 1.6, -5.9], [27.5, 1.8, -6.0]];
const chase: Shot = {
  scenes: ['chase'],
  update(c) {
    // a sprint: the motion blur smears the limbs as MotionBlurr's trails did (checked with compare.ts BLUR=1)
    alley(c, { blur: 1.8, fill: 1.2, exposure: 1.35 }, 'chase');
    camera(c, 'chase', 1.152);
    const pic = Math.max(0, pictureOf(c.frame, aSEQ4_CHASE, 28));
    // a key is where a picture shows him, at the middle of its six ticks
    const p = pic - 0.5 + clamp((c.m.aSub + c.frac) / Math.max(1, c.m.aTicksPer));
    const t = c.ticks / 57.1;
    // drawn bigger than the place they run in, as in the pictures
    // sprinting: a stride every 0.34 s for the kid, the mutant's longer ones a little slower
    const k = path(KID_RUN, p);
    if (k) c.kid.show().place(k.x, 0, k.z, k.yaw, 1.15).pose('run', t / 0.34, c.dt);
    else c.kid.show(false);
    const m = path(MUTANT_RUN, p);
    // he slows by the door: the last pictures are him pulling up, reaching
    if (m) c.mutant.show().place(m.x, 0, m.z, m.yaw, 1.2).pose('run', (t - 0.2) / mix(0.42, 0.7, smooth(24, 27, p)), c.dt);
    else c.mutant.show(false);
  },
};

/** Where the kid is cornered, his back to the fence (aSEQ5_MKID), and where he cowers after (aSEQ6, aSEQ8) */
const KID_FENCE = V(3.85, 0, -7.85);
const KID_DOWN = V(1.05, 0, -6.3);
/** Where the mutant stands over him, in the cone of the door lamp (aSEQ6_LEGS, aSEQ8) */
const MUT_DOOR = V(0.3, 0, -6.05);

/**
 * aSEQ5_MKID (6 pictures in a loop): from behind the mutant's right shoulder, the shoulder and his arm huge
 * at the left, the gloved hand reaching in low; the kid cornered against the planks of the fence, up on his
 * toes, arms spread, screaming up at him. Nobody holds anybody: the kid stands on his own feet.
 */
const caught: Shot = {
  scenes: ['caught'],
  update(c) {
    alley(c, { keyPower: 1.6, key: [-0.6, -0.6, -0.5], ambientPower: 1.2 });
    const s = animShare(c.m, c.frac);
    const k = KID_FENCE;
    // the camera first, looking down at the kid; the mutant beside it, facing the way it looks, so that
    // only his right shoulder and arm are in the picture, at the left edge
    const cam = V(k.x - 1.15, 1.65, k.z + 3.3);
    const d = V(k.x - cam.x, 0, k.z - cam.z).normalize();
    const yaw = Math.atan2(d.x, d.z);
    const screenLeft = V(d.z, 0, -d.x);
    const m = cam.add(d.scale(0.3)).add(screenLeft.scale(0.72));
    c.mutant.show().place(m.x, 0, m.z, yaw + 0.15).pose('reach', s, c.dt);
    c.kid.show().place(k.x, 0, k.z, Math.atan2(cam.x - k.x, cam.z - k.z) * 0.6).pose('cornered', s, c.dt);
    c.stage.shoot(cam, V(k.x - 0.55, 0.6, k.z), 0.66);
  },
};

/** aSEQ6_LEGS (16 pictures, 8 ticks): the ninja's legs step into the picture; far off the mutant with the kid. */
const legs: Shot = {
  scenes: ['legs', 'stand'],
  update(c) {
    const standing = c.frame.scene === 'stand';
    alley(c, standing ? { keyPower: 2.0 } : {});
    camera(c, 'legs', 1.0);
    // (after the 16 pictures the scene runs a fade of 20 steps through the same counters: he has arrived)
    const s = standing || c.m.aWrap !== 16 ? 1 : runShare(c.m, c.frac);
    const walking = smooth(0, 0.75, s);
    // he walks past the camera on the floor and stops astride it, a metre on: his feet and legs huge, the
    // mutant far off between them (aSEQ6_LEGS)
    const p = V(mix(0.35, 0.68, walking), 0, mix(6.35, 5.1, walking));
    if (standing) {
      c.ninja.show().place(-0.6, 0, -1.5, Math.PI).pose('raise', c.ticks / 57.1 / 2, c.dt);
      c.mutant.show().place(0.7, 0, -5.0, 0).pose('stance', 0, c.dt);
      // gSEQ20_STAND: over the ninja's back, he big at the left, the sword up; the mutant at the right behind
      c.stage.shoot(V(0.1, 1.05, 3.2), V(-0.05, 1.25, -3.5), 0.8);
    } else {
      c.ninja.show().place(p.x, 0, p.z, Math.PI);
      // two strides, then he stops in mid-stride, feet apart, as the last pictures have him
      c.ninja.pose('walk', walking * 1.5, c.dt);
      // far off in the lamplight the mutant bends over the kid, cowering at his feet
      c.mutant.show().place(MUT_DOOR.x, 0, MUT_DOOR.z, 1.75).pose('loom', s, c.dt);
      c.kid.show().place(KID_DOWN.x, 0, KID_DOWN.z, -0.9).pose('cower', s * 3, c.dt);
    }
  },
};

/** aANGRY: the mutant's head, close; he hears something and turns. */
const surprise: Shot = {
  scenes: ['surprise'],
  update(c) {
    alley(c, { fog: 0.0, keyPower: 2.4 });
    const s = runShare(c.m, c.frac);
    // the close-up of 1996 (aANGRY) shows only his head in profile, turning to us
    c.mutant.show().place(MUT_DOOR.x, 0, MUT_DOOR.z, 1.75).pose('surprise', s, c.dt);
    faceCam(c, 1.5, 1.35, 0.5, 0.05);
  },
};

/** A camera in front of the mutant's face, `d` metres off, `side` radians round from straight on. */
function faceCam(c: Ctx, d: number, side: number, fov: number, up = 0.1, aim = 0): Vector3 {
  const head = c.mutant.bone('head');
  head?.computeWorldMatrix(true);
  const h = head?.getAbsolutePosition().clone() ?? V(0.7, 2, -5);
  const yaw = c.mutant.root.rotationQuaternion!.toEulerAngles().y + side;
  // `aim`: look that far below the head (the head high in the picture)
  c.stage.shoot(V(h.x + Math.sin(yaw) * d, h.y + up, h.z + Math.cos(yaw) * d), h.add(V(0, aim, 0)), fov);
  return h;
}

/** aSEQ8 (4 pictures, 3 times): from above; the ninja stands in the alley, the mutant turns round. */
const turn: Shot = {
  scenes: ['turn'],
  update(c) {
    alley(c);
    camera(c, 'above', 0.85);
    const s = runShare(c.m, c.frac);
    c.ninja.show().place(-2.6, 0, -5.4, Math.PI * 0.6).pose('cross', s, c.dt);
    c.mutant.show().place(MUT_DOOR.x, 0, MUT_DOOR.z, 1.75).pose('turn', s, c.dt);
    c.kid.show().place(KID_DOWN.x, 0, KID_DOWN.z, -0.9).pose('cower', s * 2, c.dt);
  },
};

/** The ninja seen from the door, with the open end and the city behind him: aSEQ9 (jump), aSEQ12 (landing), aSEQ22 (into the fog). */
function endView(c: Ctx, fogAlpha: number): void {
  alley(c, { fog: 0.008 + fogAlpha * 0.012, fogColor: '#4a5490', sky: '#0a0e2a' });
  camera(c, 'end', END_FOV);
  // the bank of fog over the ruins, drifting (1996 scrolls gSEQ9_FOG 12 pixels a second)
  c.fx.fogBank.show(V(0, 0, 74), c.m.time / 1000);
}

/** The camera of gSEQ9_LAYER1 (fitted with compare.ts OVERLAY=1 to the pillars and the landed ninja) */
const END_FOV = 0.8;

/** Where people stand at the open end of the alley, 3 m in front of the camera of the paintings */
const AT_END = 25.0;

const jump: Shot = {
  scenes: ['jump'],
  update(c) {
    endView(c, 0.3);
    const crouching = c.m.aWrap === 4;
    const pic = pictureOf(c.frame, aSEQ9_NINJA, 18);
    const at = V(0.3, 0, AT_END + 3.5);
    camera(c, 'end', END_FOV, V(0, -0.2, 0));
    if (crouching) {
      c.ninja.show().place(at.x, 0, at.z, Math.PI).pose('crouch', animShare(c.m, c.frac), c.dt);
    } else {
      c.ninja.show().place(at.x, 0, at.z, Math.PI).pose('leap', runShare(c.m, c.frac), c.dt);
    }
    void pic;
  },
};

/** aSEQ12_NINJA (35 pictures): he drops in head first, lies flat, gets up and beckons. The street shakes. */
const landing: Shot = {
  scenes: ['landing'],
  update(c) {
    endView(c, 0.3);
    const pic = Math.max(0, pictureOf(c.frame, aSEQ12_NINJA, 35));
    // the picture and how far into it (1996 holds picture 0, the empty alley, for 3.6 s, then plays at 5 ticks
    // a picture): the pose runs on smoothly between pictures
    const into = pic > 0 && pic < 34 && c.m.aFrame === pic ? clamp((c.m.aSub + c.frac) / Math.max(1, c.m.aTicksPer)) : 0;
    const at = pic + into;
    // he falls from the roof he leapt off, far above, at a steady 18 m/s (1.8 m a picture): at 7 head first at
    // the top of the picture, at 8 halfway down, at 9 on the ground; before that only his shadow (pictures 1-6)
    const h = Math.max(0, (9 - at) * 1.8);
    const spot = V(0.3, 0, AT_END + 0.2);
    // (picture n is drawn for the time [n, n+1): its pose is the one in the middle of it)
    c.ninja.show(at >= 6.5).place(spot.x, h, spot.z, Math.PI).pose('land', clamp((at - 0.5) / 34), c.dt);
    const falling = at >= 1 && at < 10;
    c.fx.groundShadow(spot, 0.15 + 0.5 / (1 + h / 3), falling ? 0.9 / (1 + h / 8) : 0);
    // the 14-step shake table of 1996 moves the picture by up to 10 rows: here it moves the camera
    const d = c.frame.draws.find((x) => x.op === 'layer' && x.pic >= aSEQ12_NINJA && x.pic < aSEQ12_NINJA + 35);
    const rows = d ? d.y - 20 : 0;
    camera(c, 'end', END_FOV, V(0, rows * 0.012, 0));
  },
};

/** aSEQ13 then the close-ups (aSEQ14..17), the draw (gSEQ18) and the slash (aSEQ19). */
const fight: Shot = {
  scenes: ['faceoff', 'mutant-up', 'ninja-up', 'mutant-close', 'ninja-close', 'attack', 'slash', 'flash'],
  update(c) {
    const scene = c.frame.scene;
    const s = scene === 'attack' ? clamp(c.ticks / 61) : scene === 'flash' ? 1 : runShare(c.m, c.frac);
    const ninjaAt = V(-0.2, 0, 1.2);
    const mutantAt = V(0.6, 0, -4.2);
    c.mutant.show().place(mutantAt.x, 0, mutantAt.z, 0.05);
    c.ninja.show().place(ninjaAt.x, 0, ninjaAt.z, Math.PI + 0.1);
    const blue = { sky: '#0b1a6a', fog: 0.008, keyColor: '#5a7aff', keyPower: 2.4, rimColor: '#c0d0ff', rimPower: 4, ambient: '#2a3aa0', exposure: 1.1 };
    switch (scene) {
      case 'faceoff': {
        // aSEQ13: close and low in front of him, squared up, the fists out to the sides filling the picture
        alley(c, { fill: 0.8 });
        c.mutant.pose('stance', s * 2, c.dt);
        c.ninja.show(false);
        c.stage.shoot(V(mutantAt.x - 0.1, 1.1, mutantAt.z + 2.4), V(mutantAt.x, 1.25, mutantAt.z), 1.0);
        break;
      }
      case 'mutant-up':
      case 'mutant-close': {
        alley(c, blue);
        c.mutant.pose(scene === 'mutant-up' ? 'rise' : 'roar', s, c.dt);
        c.ninja.show(false);
        // aSEQ15: head and chest, head on, snarling; aSEQ17: closer, roaring
        c.stage.look({ ...NIGHT, sky: '#0a0820', keyColor: '#e8e4ff', keyPower: 1.8, key: [-0.4, -0.5, -0.8], ambient: '#5a5890', ambientPower: 1.0,
          rimColor: '#a0a8ff', rimPower: 2.5, grain: 0 });
        // aSEQ15: head and chest, the head high in the picture; aSEQ17: the face, filling it
        if (scene === 'mutant-up') faceCam(c, 1.1, 0.0, 0.85, -0.05, -0.24);
        else faceCam(c, 0.7, 0.0, 0.62, 0.3, 0.02);
        break;
      }
      case 'ninja-up':
      case 'ninja-close': {
        // aSEQ14 and aSEQ16: he comes on, fists ready, against the charged blue of the close-ups
        c.sets.use('sky');
        c.stage.look({ ...blue, fog: 0, grain: 0 });
        c.mutant.show(false);
        const at = c.sets.mark('sky', 'at_aura');
        const step = s * (scene === 'ninja-up' ? 1.2 : 0.6);
        c.ninja.place(at.x, at.y, at.z + step, 0).pose('walk', c.ticks / 57.1 / 1.6, c.dt);
        // aSEQ14: from below, chest and head, the shoulders filling the width, the hilt over his shoulder;
        // aSEQ16: closer, the face and the fists coming at us
        const close = scene !== 'ninja-up';
        const t = V(at.x, at.y + (close ? 1.78 : 1.55), at.z + step);
        c.stage.shoot(V(t.x - 0.08, t.y - (close ? 0.45 : 0.6), t.z + (close ? 0.8 : 1.45)), t, close ? 0.9 : 0.95);
        break;
      }
      case 'attack': {
        // gSEQ18_ATTACK over gSEQ11_MBLURR: he draws the sword, the blue streaks rushing past behind him
        c.sets.use('sky');
        c.stage.look({ ...blue, fog: 0, grain: 0, keyPower: 2.0 });
        c.mutant.show(false);
        const at = c.sets.mark('sky', 'at_rise');
        c.ninja.place(at.x, at.y, at.z, 0).pose('draw', s, c.dt);
        // gSEQ18_ATTACK: from above and in front, close; he leans in, the hand reaching at us, the sword across
        c.stage.shoot(V(at.x - 0.1, at.y + 2.5, at.z + 1.25), V(at.x + 0.05, at.y + 1.25, at.z), 1.0);
        const st = c.stage.scene.getMaterialByName('streaks') as StandardMaterial | null;
        const tex = st?.emissiveTexture as Texture | null;
        const blur = c.frame.draws.find((d) => d.pic === 174);
        if (tex) tex.vOffset = (blur ? blur.y : 0) / 256;
        break;
      }
      case 'slash': {
        // aSEQ19 (17 pictures): black, and only the blade whipping past the camera, three times, each a white
        // smear with a blue rim: across the top, close past the lower right, back across the top right. Here
        // the blade alone in the dark, swung on arcs past the camera; the motion blur makes the smears.
        c.sets.use(null);
        c.stage.look({ sky: '#000000', fog: 0, keyPower: 0, rimPower: 0, ambientPower: 0, grain: 0, blur: 2.5, exposure: 1, ink: 0 });
        c.mutant.show(false);
        c.ninja.show(false);
        const eye = V(0, 60, 0);
        c.stage.shoot(eye, eye.add(V(0, 0, -1)), 0.9);
        // three white smears in 1996 (at 0.17, 0.5 and 0.84 of the scene): one across the upper middle out to
        // the right, a wide one across the bottom rising to the right, one curving down the right half; blue
        // glints of the blade between them. Pivots (the hands) are off the picture, 2 m in front of the camera.
        const swings: { from: number; to: number; at: Vector3; a0: number; a1: number; tilt: number; r: number }[] = [
          { from: 0.02, to: 0.1, at: V(-2.0, -0.9, -2.2), a0: -0.9, a1: -0.55, tilt: 0.2, r: 1.0 },          // a glint, low left
          { from: 0.1, to: 0.25, at: V(-2.6, 0.94, -2), a0: -0.05, a1: -0.5, tilt: 0.1, r: 4.1 },             // across the top
          { from: 0.3, to: 0.4, at: V(-0.4, 1.6, -2.4), a0: -0.25, a1: 0.0, tilt: 0.2, r: 1.0 },              // a glint at the top
          { from: 0.42, to: 0.58, at: V(2.6, 0.2, -2), a0: Math.PI - 0.05, a1: Math.PI + 0.45, tilt: -0.1, r: 4.2 }, // the wide one, low
          { from: 0.62, to: 0.72, at: V(0.2, 1.2, -2.4), a0: 0.1, a1: -0.1, tilt: 0.2, r: 1.0 },              // a glint
          { from: 0.75, to: 0.92, at: V(2.0, 1.4, -2), a0: Math.PI + 0.45, a1: Math.PI + 1.15, tilt: 0.15, r: 2.7 }, // down the right half
        ];
        const bl = c.fx.blade;
        const sw = swings.find((w) => s >= w.from && s < w.to);
        bl.setEnabled(!!sw);
        if (sw) {
          const u = (s - sw.from) / (sw.to - sw.from);
          const ease = (x: number): number => x * x * (3 - 2 * x);
          const a = mix(sw.a0, sw.a1, ease(u));
          // the smear: where the blade was a twentieth of a second ago
          const back = mix(sw.a0, sw.a1, ease(Math.max(0, u - 0.18)));
          for (const m of [bl, c.fx.smear(true, back, a, sw.r)]) {
            m.position.copyFrom(eye.add(sw.at));
            m.rotation.set(sw.tilt, 0, m === bl ? a : 0);
            if (m === bl) m.scaling.set(sw.r, 1.4, 1);
          }
        } else c.fx.smear(false);
        break;
      }
      case 'flash': {
        // 1996 fades the first colour banks to white here, but nothing on the screen uses them: it is black
        c.sets.use(null);
        c.stage.look({ sky: '#000000', fog: 0, grain: 0 });
        c.mutant.show(false);
        c.ninja.show(false);
        c.stage.brightness = 0;
        c.stage.flash = 0;
        break;
      }
    }
  },
};

/** aSEQ21_LAUGH (by the fence), aSEQ21_CUT: he laughs; the cut goes through him; he falls. */
/**
 * The camera of aSEQ21_LAUGH and aSEQ21_CUT: low and close, round at his left side (three quarters from
 * the side): his left shoulder and arm a mountain filling the right, the vest over it, the belly in profile
 * in the middle, the head thrown back small at the top, left of the middle.
 */
function cutCam(c: Ctx, at: Vector3): void {
  const yaw = 0.1;
  const left = V(Math.cos(yaw), 0, -Math.sin(yaw));
  const fwd = V(Math.sin(yaw), 0, Math.cos(yaw));
  const eye = at.add(left.scale(1.6)).add(fwd.scale(1.3)).add(V(0, 0.85, 0));
  c.stage.shoot(eye, at.add(left.scale(0.2)).add(fwd.scale(0.15)).add(V(0, 1.6, 0)), 0.95);
}

const laugh: Shot = {
  scenes: ['laugh', 'cut'],
  update(c) {
    alley(c, { keyPower: 1.9 });
    const cutting = c.frame.scene === 'cut';
    const at = V(2.6, 0, -5.6);
    c.mutant.show().place(at.x, 0, at.z, 0.1);
    if (!cutting) {
      c.mutant.pose('laugh', animShare(c.m, c.frac), c.dt);
      // aSEQ21_LAUGH is drawn from where the cut is: low and close at his left, the head thrown back at the
      // top left, the huge shoulder and arm filling the right
      cutCam(c, at);
      return;
    }
    const pic = Math.max(0, pictureOf(c.frame, aSEQ21_CUT, 11));
    // 1996, eleven pictures, the last held: he stands hunched in his laugh; a thin red line is drawn across him
    // (pictures 1-8, 1.4 s), from his right arm under the chest and up over his left shoulder; at picture 9
    // blood bursts out all along it, his hands fly open, and it gushes until the cut to his head (gSEQ21_HEAD).
    // He does not come apart here: that is the next picture's.
    const p = pic + clamp((c.m.aSub + c.frac) / Math.max(1, c.m.aTicksPer));
    const s = clamp(p / 11);
    c.mutant.pose('cut', s, c.dt);
    // the camera of aSEQ21_CUT: low, close, a little to his left; the big left shoulder fills the right
    // (fitted with compare.ts OVERLAY=1 to the shoulders, the head and the belt)
    cutCam(c, at);
    const chest = c.mutant.bone('chest');
    chest?.computeWorldMatrix(true);
    const centre = chest?.getAbsolutePosition().clone() ?? at.add(V(0, 1.4, 0));
    centre.y -= 0.3;
    // the line lies in a plane through his chest, tilted: higher at his left (screen right from the front)
    const yaw = 0.1;
    const across = V(Math.cos(yaw), 0, -Math.sin(yaw));             // his right to left
    const fwd = V(Math.sin(yaw), 0, Math.cos(yaw));                 // where he faces
    const normal = V(0, 1, 0).add(across.scale(-0.75)).add(fwd.scale(-0.3)).normalize();
    // the line: the front half of an ellipse round his arms and chest, in the plane
    const front = Vector3.Cross(across, normal).normalize();            // in the plane, towards his front
    const path: Vector3[] = [];
    for (let i = 0; i <= 48; i++) {
      const a = Math.PI * (i / 48);
      path.push(centre.add(across.scale(0.95 * Math.cos(a))).add(front.scale(0.55 * Math.sin(a))));
    }
    path.reverse();
    // drawn over pictures 1-8, in steps as the pictures show it, smoothed between them; at the burst it opens
    // into a wound with spatter round it
    const drawn = smooth(1, 8.2, p);
    const burst = smooth(8, 8.6, p);
    c.fx.cutLine(path, drawn, mix(0.007, 0.016, burst), burst, normal, front);
    // the burst: spurts out along the whole line, then a steady gush
    c.fx.bloodAlong(path, burst > 0 ? mix(900, 160, smooth(8.6, 10.5, p)) : 0, 0.02, fwd);
  },
};

/**
 * gSEQ21_HEAD over aSEQ21_GUSH (3.7 s). 1996: close over what is left of him, from above at his front: the
 * collar of the vest round the cut through his neck, a red disc of flesh with the white ring of the spine,
 * gushing; in front of it his head, in profile, facing left, thrown back, the mouth wide open in a scream,
 * drifts slowly down and to the left out of the picture.
 */
const head: Shot = {
  scenes: ['head'],
  update(c) {
    // no place round them: a dark blue ground, as 1996 sets its backdrop colour by hand
    c.sets.use(null);
    c.stage.look({ sky: '#000020', fog: 0, key: [0.5, -0.7, -0.5], keyColor: '#d8dcff', keyPower: 2.0, rimColor: '#8090ff', rimPower: 2.5,
      ambient: '#3a3a80', ambientPower: 0.9, grain: 0, fill: 0.6 });
    const t = clamp(c.ticks / (80 * 60 / 57.1 * 0.95));
    const at = V(2.6, 0, -5.6);
    const yaw = 0.1;
    // what is left: he stands as the cut left him
    c.mutant.show().place(at.x, 0, at.z, yaw).pose('cut', 1, c.dt);
    const headBone = c.mutant.bone('head');
    const neckBone = c.mutant.bone('neck');
    headBone?.computeWorldMatrix(true);
    neckBone?.computeWorldMatrix(true);
    const h = headBone?.getAbsolutePosition().clone() ?? at.add(V(0, 1.6, 0));
    const n = neckBone?.getAbsolutePosition().clone() ?? h.add(V(0, -0.1, 0));
    const up = h.subtract(n).normalize();
    const cutAt = Vector3.Lerp(n, h, 0.2);
    c.mutant.slice(Plane.FromPositionAndNormal(cutAt, up), -1);
    c.fx.stump(cutAt.add(up.scale(-0.004)), up, 0.075);
    c.fx.bloodFrom(cutAt.add(up.scale(0.01)), 220, 0.03);
    // the camera: over his front and to his left, looking down at the cut
    const fwd = V(Math.sin(yaw), 0, Math.cos(yaw));
    const across = V(Math.cos(yaw), 0, -Math.sin(yaw));
    // looking down the neck, so the cut is seen nearly face on, the collar of the vest round it
    const eye = cutAt.add(up.scale(0.6)).add(fwd.scale(0.16)).add(across.scale(0.2));
    // the cut sits right of the middle and low (gSEQ21_HEAD: x 205 of 320, y 170 of 256)
    const right = across.scale(-1);
    const look = cutAt.add(right.scale(-0.12)).add(fwd.scale(0.08));
    c.stage.shoot(eye, look, 0.9);
    // the head: cut at the same place, a box round it, then carried in front of the camera
    const top = c.mutantTop.show().place(at.x, 0, at.z, yaw).pose('roar', 0.9, c.dt);
    const th = top.bone('head');
    const tn = top.bone('neck');
    th?.computeWorldMatrix(true);
    tn?.computeWorldMatrix(true);
    const th0 = th?.getAbsolutePosition().clone() ?? h;
    const tn0 = tn?.getAbsolutePosition().clone() ?? n;
    const tup = th0.subtract(tn0).normalize();
    const tcut = Vector3.Lerp(tn0, th0, 0.4);
    const mid = th0.add(tup.scale(0.09));
    const before = top.root.computeWorldMatrix(true).clone();
    top.root.scaling.setAll(1);
    const toLocal = before.clone().invert();
    const camF = look.subtract(eye).normalize();
    // (the scene is right-handed)
    const camR = Vector3.Cross(camF, Vector3.Up()).normalize();
    const camU = Vector3.Cross(camR, camF).normalize();
    // he faces the left of the picture, thrown back, a little towards us; and turns slowly as he goes. The
    // head's frame as posed (its face: his forward, square to the neck) is turned onto the wanted one.
    const eyes = top.meshes.find((m) => /_eyes/.test(m.material?.name ?? ''));
    const ep = eyes?.getPositionData(true) ?? null;
    let toEyes = fwd;
    if (eyes && ep) {
      const sum = Vector3.Zero();
      for (let i = 0; i < ep.length; i += 3) sum.addInPlaceFromFloats(ep[i]!, ep[i + 1]!, ep[i + 2]!);
      toEyes = Vector3.TransformCoordinates(sum.scale(3 / ep.length), eyes.computeWorldMatrix(true)).subtract(th0);
    }
    const face0 = toEyes.subtract(tup.scale(Vector3.Dot(toEyes, tup))).normalize();
    const side = Vector3.Cross(tup, face0).normalize();
    const box = [
      Plane.FromPositionAndNormal(mid.add(side.scale(-0.13)), side), Plane.FromPositionAndNormal(mid.add(side.scale(0.13)), side.scale(-1)),
      Plane.FromPositionAndNormal(mid.add(face0.scale(-0.11)), face0), Plane.FromPositionAndNormal(mid.add(face0.scale(0.2)), face0.scale(-1)),
    ];
    const face = camR.scale(-0.6).add(camU.scale(0.45)).add(camF.scale(-0.8)).normalize();
    const top1 = camU.add(camR.scale(0.7)).normalize();
    const frame = (f: Vector3, u: Vector3): Matrix => {
      const x = Vector3.Cross(u, f).normalize();
      const y = Vector3.Cross(f, x).normalize();
      return Matrix.FromValues(x.x, x.y, x.z, 0, y.x, y.y, y.z, 0, f.x, f.y, f.z, 0, 0, 0, 0, 1);
    };
    const turn = frame(face0, tup).transpose().multiply(frame(face, top1));
    const spin = Matrix.RotationAxis(camF, 0.08 * t);
    const rot = Quaternion.FromRotationMatrix(before.getRotationMatrix().multiply(turn).multiply(spin));
    top.root.rotationQuaternion = rot;
    top.root.position.setAll(0);
    const turned = top.root.computeWorldMatrix(true);
    const headNow = Vector3.TransformCoordinates(Vector3.TransformCoordinates(mid, toLocal), turned);
    // where it is: near the camera, up and left, drifting down and left (the picture's 1/3 px a tick)
    const want = eye.add(camF.scale(0.5)).add(camR.scale(-0.08 - 0.16 * t)).add(camU.scale(0.03 - 0.14 * t));
    top.root.position.copyFrom(want.subtract(headNow));
    const world = top.root.computeWorldMatrix(true);
    const move = toLocal.multiply(world);
    // the cut runs under the jaw: low at the front, up at the nape
    const under = tup.add(face0.scale(0.9)).normalize();
    top.slice(Plane.FromPositionAndNormal(tcut, under).transform(move), 1, box.map((p) => p.transform(move)));
  },
};

/** aSEQ22_NINJA (27 pictures) on gSEQ22_BACK: he walks away into the fog, past what is left. */
const fog: Shot = {
  scenes: ['fog'],
  update(c) {
    endView(c, 0.8);
    // gSEQ22: further back, the bodies in the foreground (the mutant big at the right, the kid at the left)
    camera(c, 'end', 0.95, V(0, 0.2, -2.6));
    const pic = Math.max(0, pictureOf(c.frame, aSEQ22_NINJA, 27));
    const s = clamp((pic + c.frac) / 27);
    const walk = c.ticks / 57.1;
    const p = V(0.1, 0, mix(AT_END - 1.2, AT_END + 14, clamp(walk / 14)));
    // he walks away from us into the fog (the camera looks along +z; +x is the left of the picture)
    c.ninja.show().place(p.x, 0, p.z, 0).pose('walk', walk / 1.3, c.dt);
    // the headless mutant big in the right foreground, the kid curled up at the left
    c.mutant.show().place(-1.4, 0, AT_END - 2.4, -2.2).pose('dead', 0, c.dt);
    const neck = c.mutant.bone('neck');
    const head = c.mutant.bone('head');
    neck?.computeWorldMatrix(true);
    head?.computeWorldMatrix(true);
    if (neck && head) {
      const n = neck.getAbsolutePosition(), h = head.getAbsolutePosition();
      const up = h.subtract(n).normalize();
      const cut = Vector3.Lerp(n, h, 0.3);
      c.mutant.slice(Plane.FromPositionAndNormal(cut, up), -1);
      c.fx.stump(cut, up, 0.075);
    }
    c.kid.show().place(1.5, 0, AT_END - 1.6, 2.4).pose('lie', walk / 2, c.dt);
    void s;
  },
};

export const ALLEY_SHOTS: Shot[] = [chase, caught, legs, surprise, turn, jump, landing, fight, laugh, head, fog];
