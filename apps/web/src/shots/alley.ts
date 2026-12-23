// The alley: seven paintings of 1996 are one place seen from different cameras (blender/sets/alley.py).
// Babylon coordinates: the door is at z = -8 and the alley runs along that wall: the fence shuts it at x = +2, at
// x = -3.5 it opens on the street (west, -x). Actors with yaw 0 face +z, with yaw -PI/2 the street.
import { Matrix, Quaternion, Vector3 } from '@babylonjs/core';
import {
  aSEQ12_NINJA, aSEQ4_CHASE, aSEQ9_NINJA,
} from '../demo/files.ts';
import { animShare, clamp, mix, pictureOf, runShare, smooth } from './progress.ts';
import { MUTANT, NINJA } from './colours.ts';
import { PURPLE, type Ctx, type Shot } from './shot.ts';
import { Toon } from '../render/toon.ts';
import type { Trace } from '../render/cuts.ts';
import type { Puddle, Stream } from '../render/water.ts';

const V = (x: number, y: number, z: number): Vector3 => new Vector3(x, y, z);
const NIGHT = { sky: '#05061a', fog: 0.012, fogColor: '#2a3262', key: [0.35, -0.75, -0.55] as [number, number, number], keyColor: '#9aa8ff', keyPower: 1.5,
  rimColor: '#9ab0ff', rimPower: 2.0, ambient: '#4a5490', ground: '#10101c', ambientPower: 0.95, exposure: 1.1, grain: 0,
  // the people drawn lit against the dark paintings, as the sprites are (Look.fill)
  fill: 1.8 };

/** The alley at night, its door lamp on. */
function alley(c: Ctx, extra: Partial<Parameters<Ctx['stage']['look']>[0]> = {}, ...only: string[]): void {
  c.sets.use('alley', ...only);
  c.stage.look({ ...NIGHT, ...extra });
  const lamp = c.sets.mark('alley', 'door_lamp', [0, 3.08, -7.35]);
  // The door lamp is a real lamp throwing a cone: full inside, falling off softly to nothing at its edge, so
  // the pool on the ground and the light on whoever stands in it have no hard rim. A little of it goes
  // round as well (the point light), on the wall and the door.
  c.stage.lamp.position.copyFrom(lamp);
  c.stage.lamp.diffuse.set(1, 0.78, 0.3);
  c.stage.lamp.intensity = 3;
  c.stage.lamp.range = 4.5;
  const spot = c.stage.spot;
  spot.position.copyFrom(lamp);
  spot.direction.set(0, -1, 0.07).normalize();
  // (round 10: the pool on the ground is this light and nothing else - hot under the lamp, falling away evenly to nothing)
  // (round 16: and as 1996 has it, gSEQ8_BACK, gSEQ5_BACK: one even yellow, right out to a rim)
  spot.angle = 0.98;           // the whole cone
  spot.innerAngle = 0.86;      // the part of it at full strength
  spot.exponent = 1;
  spot.diffuse.set(1, 0.78, 0.0);
  spot.specular.set(0, 0, 0);
  spot.intensity = 16;
  Toon.over = 1;
  Toon.pool = '#967d00';
  spot.range = 9;
  lampCone(c, true);
  // (gSEQ4_LAYER1 has only the wet at the foot of the pipe)
  c.fx.water.show(PUDDLES, c.m.time / 1000);
  c.fx.water.stream(GUTTER, c.m.time / 1000);
  c.fx.water.drip(c.sets.mark('alley', 'pipe_mouth', [-4.3, 0.25, -7.8]), c.m.time / 1000);
}

/**
 * The water on the ground, put down from gSEQ9_LAYER1 through its camera: x, z, half its size along the alley and
 * across it. What runs from the drainpipe stands at its foot, trails along the wall and spreads before the drain;
 * two small ones lie in the middle.
 */
const PUDDLES: readonly Puddle[] = [
  [-4.55, -7.62, 0.86, 0.52, 1.0], [-5.75, -6.75, 0.42, 0.26, 3.3], [-1.45, -5.14, 0.13, 0.16, 0.4],
];

/**
 * What runs from the pipe: along the foot of the wall, wider as it goes, then round into the storm drain between its spikes
 * (gSEQ9_LAYER1: one wet sheet from under the pipe to the drain). The wall's side, then the alley's; the wall's foot is at z -7.72,
 * the drain's mouth from x -2.54 to -1.18 (DRAIN in blender/sets/alley.py), and it goes back 1.35 m.
 */
const GUTTER: Stream = [
  [-4.75, -7.78, -4.70, -7.20], [-4.20, -7.76, -4.20, -7.12], [-3.65, -7.74, -3.65, -7.14], [-3.10, -7.74, -3.05, -7.06], [-2.70, -7.74, -2.35, -6.86],
  [-2.56, -7.80, -1.62, -6.84], [-2.54, -7.95, -1.12, -7.28], [-2.54, -8.20, -1.16, -7.78], [-2.54, -8.60, -1.18, -8.60], [-2.54, -9.05, -1.18, -9.05],
];

/**
 * The cone of light in the air under the door lamp, on or off. The close pictures of 1996 (aANGRY, aSEQ13, 15,
 * 17) are drawn on plain dark: no lamp, no cone behind him.
 */
function lampCone(c: Ctx, on: boolean): void {
  for (const m of c.stage.scene.meshes) if (m.material?.name.startsWith('cone:')) m.setEnabled(on);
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
 * aSEQ4_CHASE (28 pictures, 6 ticks each) over gSEQ4_LAYER1/2. The camera hangs high over the street and looks at the corner of
 * the door's building: down its side on the street the kid sprints round the corner to the lit door, the mutant after him;
 * both vanish behind the building opposite, the dark mass at the right. Fitted to the painting by least squares, level (the
 * corner, the joint, the vents, the door, the lamp, the drain: within 8 pixels of the 320); the paths are the sprites' feet,
 * put down on the ground from that camera (picture, x, z).
 */
const KID_RUN: Key[] = [[-0.5, -7.64, -12.62], [0, -7.54, -12.36], [3, -6.49, -9.94], [7, -5.35, -7.96], [11, -3.87, -6.93], [15, -2.1, -6.03], [19, -0.26, -5.8], [21, 0.3, -5.6], [27, 0.9, -5.2]];
// (the mutant's pictures reach forward with his arms: his feet are 0.4 m behind the middle of them)
const MUTANT_RUN: Key[] = [[11.5, -8.07, -12.56], [13, -7.3, -10.94], [15, -5.98, -8.87], [17, -5.09, -7.88], [19, -3.82, -6.6], [21, -2.55, -5.6], [22, -1.98, -5.35], [24, -0.51, -5.1], [26, 0.11, -4.96], [27.5, 0.32, -4.91]];
const chase: Shot = {
  scenes: ['chase'],
  update(c) {
    // a sprint: the motion blur smears the limbs as MotionBlurr's trails did (checked with compare.ts BLUR=1)
    alley(c, { blur: 1.8, fill: 1.2, exposure: 1.35 }, 'chase');
    camera(c, 'chase', 0.6);
    const pic = Math.max(0, pictureOf(c.frame, aSEQ4_CHASE, 28));
    // a key is where a picture shows him, at the middle of its six ticks
    const p = pic - 0.5 + clamp((c.m.aSub + c.frac) / Math.max(1, c.m.aTicksPer));
    const t = c.ticks / 57.1;
    // drawn bigger than the place they run in, as in the pictures
    // sprinting: a stride every 0.34 s for the kid, the mutant's longer ones a little slower
    const k = path(KID_RUN, p);
    // (round 5, the sprites boxed by program: he does not run level - he bounds. The top of him is 20 rows higher
    // at pictures 1, 6, 11, 16 and 21 than between them, and he is drawn stretched out there (44 rows) and
    // gathered where he lands (27): a leap every five pictures, 0.53 s, some 0.8 m high, one stride to a leap.)
    const bound = Math.max(0, Math.cos((2 * Math.PI * (p - 1)) / 5));
    if (k) {
      c.kid.show().place(k.x, 0.8 * bound, k.z, k.yaw, 1.02).size('flame', 0.001).pose('run', (p - 1) / 5 + 0.25, c.dt);
      c.kid.shadow(0);
    }
    else c.kid.show(false);
    const m = path(MUTANT_RUN, p);
    // he slows by the door: the last pictures are him pulling up, reaching
    if (m) c.mutant.show().place(m.x, 0, m.z, m.yaw, 1.3).size('flame', 0.001).pose('run', (t - 0.2) / mix(0.42, 0.7, smooth(24, 27, p)), c.dt).paint(MUTANT.caught, c.stage.current);
    else c.mutant.show(false);
  },
};

/** The fence (sets/alley.py, FENCE): out of it, towards the alley and the street, and along it, away from the door's wall. */
const OUT = V(-0.974, 0, -0.227);
const ALONG = V(-0.227, 0, 0.974);
/** Where the kid stands with his back to the planks, from the moment he is caught (aSEQ5, aSEQ6, aSEQ8) */
const KID_FENCE = V(1.78, 0, -5.45);
const KID_YAW = Math.atan2(OUT.x, OUT.z);
/** Where the mutant stands over him, his back to the street (aSEQ6_LEGS, aSEQ8) */
const MUT_DOOR = V(0.55, 0, -5.7);
/** Where the ninja comes in from the street, behind him: there he stands (aSEQ8), there he jumps (aSEQ9), there he lands. */
/** Face to the street, and into the alley */
const WESTWARD = -Math.PI / 2, EASTWARD = Math.PI / 2;

/**
 * The shots that look along the alley were measured looking along the z axis; the alley runs along x. `W` turns a way,
 * `EYE` a place seen from the fence (gSEQ9_LAYER1: x to the left, z ahead, the camera at 0.3, 21).
 */
const W = (x: number, y: number, z: number): Vector3 => V(-z, y, x);
const EYE = (x: number, y: number, z: number): Vector3 => V(1.8 - (z - 21), y, -6.0 + (x - 0.3));

/** The kid against the fence, on his own two feet, terrified: the one clip of aSEQ5_MKID in every scene of it. */
function cornered(c: Ctx, s: number, scale = 1.02, at = KID_FENCE, yaw = KID_YAW): void {
  c.kid.show().place(at.x, 0, at.z, yaw, scale).pose('cornered', s, c.dt);
}

/**
 * aSEQ5_MKID (6 pictures in a loop): from behind the mutant's right shoulder, the shoulder and his arm huge
 * at the left, the gloved hand reaching in low; the kid cornered against the planks of the fence, up on his
 * toes, arms spread, screaming up at him. Nobody holds anybody: the kid stands on his own feet.
 */
const caught: Shot = {
  scenes: ['caught'],
  update(c) {
    alley(c, { keyPower: 1.35, key: [0.26, -0.6, -0.73], ambientPower: 1.0 }, 'caught');
    // (aSEQ5's ground is the grey-blue of the night: the door lamp's yellow does not reach the fence)
    c.stage.spot.intensity = 0;
    c.stage.lamp.intensity = 0.4;
    Toon.over = 0;
    lampCone(c, false);
    const s = animShare(c.m, c.frac);
    const k = KID_FENCE;
    // the camera first, looking down at the kid; the mutant beside it, facing the way it looks, so that
    // only his right shoulder and arm are in the picture, at the left edge
    // (roto.py: the kid is 135 rows of the picture's 256, low at the right)
    const cam = k.add(ALONG.scale(0.75)).add(OUT.scale(4.7)).add(V(0, 1.8, 0));
    const d = V(k.x - cam.x, 0, k.z - cam.z).normalize();
    const yaw = Math.atan2(d.x, d.z);
    const screenLeft = V(d.z, 0, -d.x);
    // (his right shoulder, a ball of 27 cm, a metre in front of the lens and left of its axis: nearer, the lens
    // was inside it)
    // (aSEQ5: the bare shoulder is a great olive ball left of the middle, a strip of the vest at the left edge,
    // the helmet just in at the top left, the grey glove at the bottom; he is stood 0.3 m up to bring the
    // shoulder that high in the picture - his feet are out of it)
    const w = [1.2, 1.98, -0.1, 0.10];
    const m = cam.add(d.scale(w[0])).add(screenLeft.scale(w[1]));
    // (round 5, beside aSEQ5 at 60 and 62.5 s: the kid a quarter bigger and 0.3 m up the picture - his head was 55
    // pixels wide for 70 and his shoes 60 rows low; the mutant a fifth bigger, his shoulder a ball over the left third)
    const cq = [1.25, -0.72, 1.1];
    c.mutant.show().place(m.x, w[3] + cq[1], m.z, yaw + w[2], cq[0]).pose('reach', s, c.dt).paint(MUTANT.caught, c.stage.current);
    // (aSEQ5: he is 135 rows of the 256 from hair to shoes, right of the middle)
    // (his hands lie ON the planks: turned a fifth of a radian and a fifth bigger, his right one went through them)
    const kp = k.add(OUT.scale(0.11));
    c.kid.show().place(kp.x, 0, kp.z, KID_YAW - 0.06, cq[2]).pose('cornered', c.ticks / 57.1 / 0.525 + 0.62, c.dt);
    c.stage.shoot(cam, k.add(ALONG.scale(-1.62)).add(OUT.scale(0.0)).add(V(0, 1.06, 0)), 0.76);
  },
};

/** aSEQ6_LEGS (16 pictures, 8 ticks): the ninja's legs step into the picture; far off the mutant with the kid. */
const legs: Shot = {
  scenes: ['legs', 'stand'],
  update(c) {
    const standing = c.frame.scene === 'stand';
    // (aSEQ6_LEGS draws his legs in the purple-black of the intro, #3b1f3f, not in navy)
    // (gSEQ20_STAND has the lit buttress at the right too, and no pillar at the left)
    if (standing) alley(c, { keyPower: 2.0, bloom: 0, vignette: 0.4 }, 'stand'); else alley(c, { ...PURPLE, cast: [0.7, 0.4, 0.4], castAdd: [0.085, 0.018, 0.045] }, 'stand');
    // (gSEQ6_BACK draws the lit doorway two fifths of the picture's height and the mutant in it a fifth: the
    // camera and the legs stand 5.5 m nearer the door than the painting's first fitting had them)
    // (round 6: the camera a metre to the right, he with it - the lit doorway with the mutant and the kid in it stood
    // hidden behind his right leg; aSEQ6_LEGS has it in the gap between his legs, two fifths across the picture)
    // Round 10: gSEQ6_BACK is drawn from the street by the drainpipe, along the wall of the door - the pipe at the left edge,
    // the drain, the door, the fence behind it, the buttress at the right. That is where the ninja comes in, behind the
    // mutant's back; there he stands in `turn`, and from there he jumps.
        // (after the 16 pictures the scene runs a fade of 20 steps through the same counters: he has arrived)
    const s = standing || c.m.aWrap !== 16 ? 1 : runShare(c.m, c.frac);
    // aSEQ6_LEGS: his feet and legs huge in front of the camera on the floor, the mutant far off between them
    if (standing) {
      // (sweep 3: 1.3 m nearer the camera through a wider lens - the mutant behind him came out more than half his
      // height and the doorway twice the picture's; 1996 draws the mutant two fifths of him)
      c.ninja.show().place(-3.45, 0, -6.35, EASTWARD - 0.45, 0.95).size('prop.R', 0.72).pose('raise', c.ticks / 57.1 / 2, c.dt).paint(NINJA.stand, c.stage.current);
      // the mutant stands where he stood, upright, his arms hanging: he does not know yet
      c.mutant.show().place(0.6, 0, -5.5, WESTWARD, 1.12).pose('beaten', c.ticks / 57.1 / 2, c.dt).paint(MUTANT.stand, c.stage.current);
      // gSEQ20_STAND: behind the ninja, he fills the height of the picture at the left, the sword up and its
      // blade down across the mutant, who is half his size behind at the right
      // (gSEQ20_STAND: all of him is in the picture - crown at a seventh of its height, soles at three quarters,
      // left of the middle - and the mutant's feet stand level with his; the ground fills the bottom quarter)
      c.stage.shoot(V(-5.9, 1.5, -5.95), V(0.5, 0.95, -5.8), 1.1);
      c.kid.show(false);        // (gSEQ20_STAND does not draw him)
    } else {
      // (the clip `stride` is the sixteen pictures: he is placed where he ends)
      // (drawn bigger than he is: his heels stand 150 pixels apart, the doorway between them)
      const lq = [-6.9, 0.35, -6.05, 6, 1.75, -6.1, 1.2, -0.72, 1.55, 1.0];
      c.stage.shoot(V(lq[0]!, lq[1]!, lq[2]!), V(lq[3]!, lq[4]!, lq[5]!), lq[9]!);
      c.ninja.show().place(lq[0]! + lq[6]!, 0, lq[2]! + lq[7]!, 0, lq[8]!).size('upperarm.L', 0.01).size('upperarm.R', 0.01).pose('stride', s, c.dt).paint(NINJA.legs, c.stage.current);       // (nothing of him but his legs: no hand at the top of the picture)
      c.ninja.root.scaling.y *= 1.55;          // (1996 has them straight and tall as pillars: shins and no more)
      // far off in the lamplight the mutant bends towards the kid, who stands with his back to the fence
      // (aSEQ6_LEGS draws him turned to the kid from the first picture to the last: he has heard nothing yet)
      c.mutant.show().place(MUT_DOOR.x, 0, MUT_DOOR.z - 0.65, 1.25, 0.76).pose('loom', s, c.dt).paint(MUTANT.legs, c.stage.current);
      cornered(c, c.ticks / 57.1 / 0.8, 0.82);
    }
  },
};

/** aANGRY: the mutant's head, close; he hears something and turns. */
const surprise: Shot = {
  scenes: ['surprise'],
  update(c) {
    // (the hood is drawn in two clear blues, lit and shaded: lifted, or it sinks into the navy of the vest)
    // (round 13, counted on aANGRY: hood #003377 lit and #00174f in shade, vest #00072b - no red in any of it)
    alley(c, { fog: 0.0, keyPower: 0.7, ambientPower: 0.45, castAdd: [0, 0.0, 0.004], cast: [0.08, 0.42, 0.62], bloom: 0 });
    // aANGRY, nine pictures (2.4 s): his head in profile, facing the left of the picture, crown to chin two thirds of
    // its height. (Round 7, read again for the mutant made anew: it is not the whole man seen from the side. He
    // faces us and has turned his head right round to his right: under the jaw the throat goes down into the open
    // vest, the vest's right panel at the bottom left; behind the head the collar's back wall stands level at the
    // height of his eyes, its left side coming forward at the right with the black of its inside showing.)
    c.mutant.show().place(MUT_DOOR.x - 2.6, 0, MUT_DOOR.z, 0.345 - 0.65).size('upperarm.R', 0.01).pose('surprise', clamp(c.ticks / 57.1 / 2.4), c.dt);
    // (his far shoulder stood beside his nose; aANGRY has only wall there: that arm is away)
    // (round 21: seen a third of a radian further round than before - the true profile, and the alley's wall
    // behind his face, dark grey-blue #141424 as aANGRY has it, where the inside of his vest had filled the picture)
    // (the lamp all but out, no cone)
    lampCone(c, false);
    c.stage.lamp.intensity = 0;
    c.stage.spot.intensity = 0;
    // the eye in front of him, a little above his eyes, aimed between the head and the collar's left side
    // (his body is turned a third of the way to where he looks: the collar's right point is clear of his face)
    const n = mutantHead(c);
    const yaw = c.mutant.root.rotationQuaternion!.toEulerAngles().y + 0.72;
    const fwd = V(Math.sin(yaw), 0, Math.cos(yaw));
    const side = V(fwd.z, 0, -fwd.x);
    const sq = [1.25, 0.10, 0.075, -0.07, 0.40];
    const aim = n.add(side.scale(sq[2])).add(V(0, sq[3], 0));
    c.stage.shoot(aim.add(fwd.scale(sq[0])).add(V(0, sq[1], 0)), aim, sq[4]);
  },
};

/**
 * The middle of the mutant's skull. His head bone stands up from the top of his neck (y the crown's way, z the
 * face's); the neck leans forward, so the skull hangs 10 cm in front of that and 8 above.
 */
function mutantHead(c: Ctx): Vector3 {
  const head = c.mutant.bone('head');
  if (!head) return V(0.7, 2, -5);
  head.computeWorldMatrix(true);
  return Vector3.TransformCoordinates(V(0, 0.078, 0.1), head.getWorldMatrix());
}

/** A camera in front of the mutant's face, `d` metres off, `side` radians round from straight on. */
function faceCam(c: Ctx, d: number, side: number, fov: number, up = 0.1, aim = 0): Vector3 {
  const h = mutantHead(c);
  const yaw = c.mutant.root.rotationQuaternion!.toEulerAngles().y + side;
  // `aim`: look that far below the head (the head high in the picture)
  c.stage.shoot(V(h.x + Math.sin(yaw) * d, h.y + up, h.z + Math.cos(yaw) * d), h.add(V(0, aim, 0)), fov);
  return h;
}

/** aSEQ8 (4 pictures, 3 times): from above; the ninja stands in the alley, the mutant turns round. */
const turn: Shot = {
  scenes: ['turn'],
  update(c) {
    alley(c, { keyPower: 1.15 }, 'turn');
    // (aSEQ8 again, sweep 3: the end wall with its two vents fills the upper half of the picture, the lit door
    // stands at its foot; the mutant and the kid are small before the door, seen from above, and the ninja stands
    // at the left as tall as half the picture - drawn bigger than the rest, nearer to us)
    // Round 16: worked out again from thirteen points of the painting (the lamp, the door, both vents, the pipe's head and
    // foot, the drain, the two boxes, the drum, both ends of the fence), the camera level and the length of its lens free: it
    // stands further off and higher than it did, over the building opposite, with a longer lens. (Free altogether it goes to
    // x 3.9 and fits closer still, but from there the planks hide the kid: this is as far round as he is seen from.)
    const yaw = 0.141, pitch = 0.391;
    const eye = V(1.15, 8.0, 6.79);
    c.stage.shoot(eye, eye.add(V(-Math.sin(yaw) * Math.cos(pitch), -Math.sin(pitch), -Math.cos(yaw) * Math.cos(pitch)).scale(16)), 0.647);
    // (both a step nearer the street than they stand in the other pictures: where aSEQ8 has their feet)
    const tq = [-4.75, -5.1, 0.55, -5.0, 1.48];
    const s = runShare(c.m, c.frac);
    // aSEQ8, four pictures: the ninja has come round the corner of the building and stands in the street by the
    // drainpipe. The mutant HAS turned: from the first picture he stands with his back to us, facing the ninja, the
    // grey fists hanging; only the ninja's tails move. The kid is still where he was, against the fence.
    // (the ninja was drawn twice his size here, to match his rows on the screen: a giant beside the other two. He is
    // a tall man, a head over the mutant's bent back, no more.)
    const N = V(tq[0]!, 0, tq[1]!);
    const M = V(tq[2]!, 0, tq[3]!);
    // (square to the mutant, as aSEQ8 and aSEQ9 have him: the clip of the next scene. `stand` twists him to one side)
    c.ninja.show().place(N.x, 0, N.z, Math.atan2(M.x - N.x, M.z - N.z), tq[4]!).pose('crouch', c.ticks / 57.1 / 0.56, c.dt).paint(NINJA.turn, c.stage.current);
    c.mutant.show().place(M.x, 0, M.z, Math.atan2(N.x - M.x, N.z - M.z), 1.34).pose('beaten', s * 0.5, c.dt).paint(MUTANT.turn, c.stage.current);
    // (the fence slants across to the near roof in this picture, `fence_turn` in blender/sets/alley.py: his back is to it still)
    cornered(c, c.ticks / 57.1 / 0.8, 1.02, V(1.42, 0, -5.62), Math.atan2(-0.918, -0.397));
  },
};

/** The ninja seen from the door, with the open end and the city behind him: aSEQ9 (jump), aSEQ12 (landing), aSEQ22 (into the fog). */
function endView(c: Ctx, fogAlpha: number, extra: Partial<Parameters<Ctx['stage']['look']>[0]> = {}): void {
  // (aSEQ12 and aSEQ22 draw his wrapped hands a clear orange-pink, #cb8363, against the night: lifted a little)
  // (round 6, counted on gSEQ9_LAYER1: the light is beyond the pillars - the ground at our feet is #101020, the
  // pillars' faces towards us dark, and the cloud over the ruins pale, #303868. The moon stood too high: the
  // ground was the lightest thing in the picture and the sky the darkest.)
  // (gSEQ9_LAYER1: the door's lamp does not reach here - the wall and the ground are the grey of the night)
  alley(c, { near: 0.2, fog: 0.008 + fogAlpha * 0.005, fogColor: '#4a5490', sky: '#0c1844', skinAdd: [0.14, 0.07, 0.04], cast: [0.7, 0.66, 0.68], key: [0.82, -0.35, -0.42], keyPower: 0.95, ambientPower: 1.0, exposure: 1.05, ...extra }, 'end');
  // (in its place a little of the night's light from the open sky over the alley, or the walls sink to black)
  Toon.over = 0;
  Toon.pool = null;
  c.stage.lamp.position.set(-0.6, 4.2, -5.4);
  c.stage.lamp.diffuse.set(0.42, 0.46, 0.78);
  c.stage.lamp.range = 9;
  c.stage.lamp.intensity = 1.6;
  c.stage.spot.intensity = 0;
  lampCone(c, false);
  camera(c, 'end', END_FOV);
  // the bank of fog over the ruins, drifting (1996 scrolls gSEQ9_FOG 12 pixels a second)
  c.fx.fogBank.show(EYE(0, 0, 74), c.m.time / 1000, fogAlpha > 0.5 ? 0.6 : 1, WESTWARD);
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
    // (roto.py: the sprite is 180 rows tall here)
    // (round 5, boxes.ts and the pictures: his crown on row 77, his soles on row 207 - he stood a fifth too small)
    const jq = [0.3, 1.0, 0.1];
    const at = EYE(jq[0], 0, AT_END + jq[1]);
    camera(c, 'end', END_FOV, V(0, jq[2], 0));
    if (crouching) {
      c.ninja.show().place(at.x, 0, at.z, EASTWARD).pose('crouch', animShare(c.m, c.frac), c.dt).paint(NINJA.alley, c.stage.current);
    } else {
      c.ninja.show().place(at.x, 0, at.z, EASTWARD).pose('leap', clamp((Math.max(0, pic) + (c.m.aFrame === pic ? clamp((c.m.aSub + c.frac) / Math.max(1, c.m.aTicksPer)) : 0.5)) / 18), c.dt).paint(NINJA.alley, c.stage.current);
    }
  },
};

/** aSEQ12_NINJA (35 pictures): he drops in head first, lies flat, gets up and beckons. The street shakes. */
const landing: Shot = {
  scenes: ['landing'],
  update(c) {
    // (he is drawn in his full colours against the dim end of the alley: clear navy, red, the hands flesh)
    endView(c, 0.3, { vignette: 0.6, cast: [1.1, 1.05, 1.15], castAdd: [0.0, 0.025, 0.07] });
    const pic = Math.max(0, pictureOf(c.frame, aSEQ12_NINJA, 35));
    // the picture and how far into it (1996 holds picture 0, the empty alley, for 3.6 s, then plays at 5 ticks
    // a picture): the pose runs on smoothly between pictures
    const into = pic > 0 && pic < 34 && c.m.aFrame === pic ? clamp((c.m.aSub + c.frac) / Math.max(1, c.m.aTicksPer)) : 0;
    const at = pic + into;
    // he falls from the roof he leapt off, far above, at a steady 18 m/s (1.8 m a picture): at 7 head first at
    // the top of the picture, at 8 halfway down, at 9 on the ground; before that only his shadow (pictures 1-6)
    // (measured in the pictures: his head is 2.4 m up in the middle of picture 7, 1.2 m in 8, down in 9)
    const h = Math.max(0, (9.5 - at) * 1.2);
    // (fitted with tools/blender/roto.py to the feet and the height of the beckoning pictures, 28-34)
    // the dive and the sprawl are drawn a quarter of a metre to the left of where he stands up
    // (he is drawn a sixth bigger standing than his own length lying: he gets up a step nearer to us)
    const up = smooth(25.5, 28, at);
    const spot = EYE(0.14 + 0.22 * (1 - smooth(25.5, 27, at)) + 0.1 * up, 0, AT_END + 0.83 - 0.25 * up);
    // (picture n is drawn for the time [n, n+1): its pose is the one in the middle of it)
    c.ninja.show(at >= 6.5).place(spot.x, h, spot.z, EASTWARD).pose('land', clamp(at / 34), c.dt).paint(NINJA.alley, c.stage.current);
    // the pile: squashed flat as it hits, up again, and once more before he gathers himself (pictures 10-12 and 24-25)
    const flat = at < 10 ? 1 : at < 26 ? step(at, [[10, 0.42], [11, 0.60], [12, 0.74], [13, 0.68], [14, 0.70], [24, 0.70], [25, 0.60], [26, 0.44]]) : 1;
    c.ninja.root.scaling.y *= flat;
    c.ninja.root.scaling.x *= 1 + 0.35 * (1 - flat);
    c.fx.chips(spot, at < 10 ? -1 : (at - 10) * 0.0875);
    const falling = at >= 1 && at < 10;
    c.fx.groundShadow(spot, 0.15 + 0.5 / (1 + h / 3), falling ? 0.9 / (1 + h / 8) : 0);
    // the 14-step shake table of 1996 moves the picture by up to 10 rows: here it moves the camera
    const d = c.frame.draws.find((x) => x.op === 'layer' && x.pic >= aSEQ12_NINJA && x.pic < aSEQ12_NINJA + 35);
    const rows = d ? d.y - 20 : 0;
    camera(c, 'end', END_FOV, V(0, rows * 0.012, 0));
  },
};

/** Where the mutant squares up, and is cut: his back to the fence (gSEQ13_BACK) */
const FACE_AT = V(0.35, 0, -5.6);

/** aSEQ13 then the close-ups (aSEQ14..17), the draw (gSEQ18) and the slash (aSEQ19). */
const fight: Shot = {
  scenes: ['faceoff', 'mutant-up', 'ninja-up', 'mutant-close', 'ninja-close', 'attack', 'slash', 'flash'],
  update(c) {
    const scene = c.frame.scene;
    const s = scene === 'attack' ? clamp(c.ticks / 61) : scene === 'flash' ? 1 : runShare(c.m, c.frac);
    const ninjaAt = V(-0.2, 0, 1.2);
    const mutantAt = V(0.6, 0, -4.2);
    c.mutant.show().place(mutantAt.x, 0, mutantAt.z, 0.05);
    c.mutant.paint(MUTANT.fight, c.stage.current);
    c.ninja.show().place(ninjaAt.x, 0, ninjaAt.z, Math.PI + 0.1);
    const blue = { sky: '#0b1a6a', fog: 0.008, keyColor: '#5a7aff', keyPower: 2.4, rimColor: '#c0d0ff', rimPower: 4, ambient: '#2a3aa0', exposure: 1.1 };
    switch (scene) {
      case 'faceoff': {
        // aSEQ13: close and low in front of him, squared up, the fists out to the sides filling the picture
        // (gSEQ13_BACK is near black: the lamp over the door behind him is all but out here, and he is drawn in
        // full colour against it)
        alley(c, { cast: [1.2, 1.2, 1.3], castAdd: [0.03, 0.045, 0.09], bloom: 0.1 });
        c.stage.lamp.intensity = 0.6;
        c.stage.spot.intensity = 0;
        lampCone(c, false);
        // (gSEQ13_BACK: a wall of brown planks in the dark, nothing lit in it: sets/alley.py, face_wall)
        mutantAt.copyFrom(FACE_AT);
        c.mutant.place(mutantAt.x, 0, mutantAt.z, WESTWARD + 0.05);
        // (lit as the laugh is, in the same place: with 3.2 of fill his blue went pale and the yellow glowed)
        c.stage.look({ sky: '#060209', fog: 0, cast: [1.2, 1.2, 1.3], castAdd: [0.03, 0.045, 0.09], bloom: 0, vignette: 0, fill: 0.8, keyPower: 2.8, key: [0.45, -0.5, -0.8], ambient: '#b0b0d0', ambientPower: 0.4 });
        // (the four pictures change at 0.3, 0.8 and 1.6 s of the scene's 1.9: the clip's keys are set to that)
        c.sets.night(0.92, true);    // (gSEQ13_BACK: browns and purples, no blue in it: the fence, the drum and the cartons are there, sunk in the dark)
        c.mutant.pose('stance', clamp(c.ticks / 57.1 / 1.9), c.dt);
        c.ninja.show(false);
        // (round 7, the mutant made anew: from the knees to the top of the collar, his shoulders three quarters of
        // the picture's width)
        const fq = [0.1, 0.9, 1.95, 0.0, 1.35, 0.86];
        c.stage.shoot(mutantAt.add(W(fq[0]!, fq[1]!, fq[2]!)), mutantAt.add(W(fq[3]!, fq[4]!, 0)), fq[5]!);
        break;
      }
      case 'mutant-up':
      case 'mutant-close': {
        alley(c, blue);
        // (the vest and the shoulders fill the picture from edge to edge, the head small before them)
        const broad = scene === 'mutant-up' ? 1.2 : 1.08;
        // (Round 24: the belly as broad as the chest over it - 1996 draws him a wedge, widest at the foot of the picture)
        const belly = scene === 'mutant-up' ? 1.55 : 1.3;
        c.mutant.size('spine', belly).size('chest', broad / belly).size('head', 0.95 / broad).pose(scene === 'mutant-up' ? 'rise' : 'roar', s, c.dt).settle();
        c.ninja.show(false);
        // aSEQ15: head and chest, head on, snarling; aSEQ17: closer, roaring
        c.stage.look({ ...NIGHT, sky: '#03020a', fog: 0, keyColor: '#e8e4ff', keyPower: 2.8, key: [-0.2, -0.66, -0.74], ambient: '#5a5890', ambientPower: 0.3, fill: 0.15,
          // (lit steeply from above: the pictures draw a hard shadow under the brow, the jaw and each muscle of the chest)
          // (the lift was 0.03/0.045/0.09: it turned the dark behind him to a pale violet and his shadows blue,
          // where 1996 has a deep navy and olive-brown shadows)
          cast: [1.2, 1.2, 1.3], castAdd: [0.012, 0.011, 0.04],
          rimColor: '#a0a8ff', rimPower: 2.5, grain: 0, bloom: 0, vignette: 0 });
        // aSEQ15: head and chest, the head high in the picture; aSEQ17: the face, filling it
        // (aSEQ15: his head a fifth of the picture wide, a quarter down from the top, the bare chest two thirds
        // of the picture wide under it)
        lampCone(c, false);
        // (nothing of the alley behind him: 1996 fills the picture with the dark of his collar)
        c.sets.use(null);
        // (round 5: a wider lens from lower down - the chest down to the first of the belly is in the picture, as aSEQ15)
        if (scene === 'mutant-up') faceCam(c, 1.05, 0.0, 0.8, -0.24, -0.165);
        else faceCam(c, 0.7, 0.0, 0.62, -0.06, -0.066);
        break;
      }
      case 'ninja-up':
      case 'ninja-close': {
        // aSEQ14 and aSEQ16: he comes straight at us, so fast that the place is gone: a flat blue with pale
        // shards of it flying past (the six pictures each have other shards). He is bent far forward, the head
        // low between the shoulders, looking into the lens, and his fists swing right up to it.
        c.sets.use(null);
        // (aSEQ14: his body is a lit purple, #3f2353 and #57336b, not near black)
        c.stage.look({ ...blue, sky: '#07144f', fog: 0, grain: 0, fill: 2.2, ...PURPLE, cast: [0.75, 0.5, 0.6], castAdd: [0.11, 0.026, 0.045], castWarm: 0.6, skinAdd: [-0.02, 0.05, 0.03], blur: 0.6, near: 0.05, vignette: 0,
          key: [0.25, -0.55, -1], keyPower: 2.6 });
        c.mutant.show(false);
        const close = scene !== 'ninja-up';
        const secs = c.ticks / 57.1;
        c.fx.rush(true, secs + (close ? 7 : 0), close ? 2.2 : 1.8);
        const at = V(0, 60, 0);
        // (six pictures a cycle, 0.63 s, in 1996; the user wants him faster than that: 0.42)
        c.ninja.place(at.x, at.y, at.z, 0).size('spine', close ? 1.22 : 1).size('chest', close ? 0.98 : 1.12).size('neck', close ? 0.88 : 0.95).size('head', 0.88).size('upperarm.L', close ? 1.15 : 1.25).size('upperarm.R', close ? 1.15 : 1.25).pose(close ? 'rush' : 'charge', secs / 0.42 + 0.5, c.dt).paint(NINJA.charge, c.stage.current);
        // The camera: a wide lens close in front of his chest, level with his face and aimed at the chest: what is near
        // (the fists) is big, and the head sits low between the shoulders.
        const hb = c.ninja.bone('chest');
        hb?.computeWorldMatrix(true);
        const ch = hb?.getAbsolutePosition().clone() ?? V(at.x, at.y + 1.3, at.z);
        // (aSEQ14: shoulders from edge to edge of the picture, the fists at its foot, nothing of him under the sash;
        // aSEQ16: nearer still, the shoulders out of the picture. A longer lens from further off than before: the
        // wide one made a small body behind two big hands.)
        const cq = close ? [0.46, 0.33, 3.0, 0.325] : [0.45, 0.17, 3.2, 0.48];
        c.stage.shoot(V(ch.x, ch.y + cq[0], ch.z + cq[2]), V(ch.x, ch.y + cq[1], ch.z), cq[3]);
        break;
      }
      case 'attack': {
        // gSEQ18_ATTACK over gSEQ11_MBLURR: he draws the sword, the blue streaks rushing past behind him
        c.sets.use(null);
        // (lit as the charge is: gSEQ18_ATTACK draws him a clear purple, #3b2757, not a black shape)
        c.stage.look({ ...blue, fog: 0, grain: 0, fill: 2.2, ...PURPLE, cast: [0.75, 0.5, 0.65], castAdd: [0.12, 0.032, 0.06], castWarm: 0.6, skinAdd: [-0.02, 0.05, 0.03], key: [0.25, -0.55, -1], keyPower: 2.6 });
        c.mutant.show(false);
        const at = c.sets.mark('sky', 'at_rise');
        c.ninja.place(at.x, at.y, at.z, 0).size('chest', 1.15).size('neck', 1.0).size('head', 0.8).size('hand.L', 1.18).pose('draw', s, c.dt).paint(NINJA.charge, c.stage.current);
        // gSEQ18_ATTACK: from above and in front, close; he leans in, the hand reaching at us, the sword across
        const hb = c.ninja.bone('head');
        hb?.computeWorldMatrix(true);
        const hd = hb?.getAbsolutePosition().clone() ?? V(at.x, at.y + 1.6, at.z);
        const aq = [0.24, 0.84, 1.50, 0.16, 0.34, 0, 0.86];
        c.stage.shoot(V(hd.x + aq[0], hd.y + aq[1], hd.z + aq[2]), V(hd.x + aq[3], hd.y + aq[4], hd.z + aq[5]), aq[6]);
        c.fx.rush(true, c.ticks / 57.1 + 3, 1.2, true);
        break;
      }
      case 'slash': {
        // aSEQ19 (17 pictures): black, and only the blade whipping past the camera, three times, each a white
        // smear with a blue rim: across the top, close past the lower right, back across the top right. Here
        // the blade alone in the dark, swung on arcs past the camera; the motion blur makes the smears.
        c.sets.use(null);
        c.stage.look({ sky: '#000000', fog: 0, keyPower: 0, rimPower: 0, ambientPower: 0, grain: 0, blur: 1.2, exposure: 1, ink: 0, bloom: 0.25 });
        c.mutant.show(false);
        c.ninja.show(false);
        const eye = V(0, 60, 0);
        c.stage.shoot(eye, eye.add(V(0, 0, -1)), 0.9);
        // Four swings in the seventeen pictures, each a crescent on black: a navy glint where the blade comes
        // into the light, growing white with a pale blue rim as it whips past, navy again as it leaves. Measured
        // in the pictures (320 x 200, y down): the circle each tip runs on, from which angle to which, and how
        // wide the smear gets.
        const D = Math.PI / 180;
        const swings = [
          { from: 0.0, to: 0.34, c: [300, -200], r: 337, a0: 152 * D, a1: 78 * D, w: 22 },      // from the top left down across to the right
          { from: 0.42, to: 0.66, c: [100, -300], r: 482, a0: 58 * D, a1: 104 * D, w: 84 },      // back along the bottom, right to left
          { from: 0.66, to: 0.74, c: [120, 900], r: 775, a0: -78 * D, a1: -101 * D, w: 20 },    // level across the middle to the left
          { from: 0.71, to: 0.93, c: [50, -50], r: 285, a0: 80 * D, a1: 8 * D, w: 64 },          // up from the bottom and out to the right
        ] as const;
        c.fx.blade.setEnabled(false);
        c.fx.smear(false);
        // (by the clock: seventeen pictures in the scene's 0.9 s)
        const now = clamp(c.ticks / 57.1 / 0.88);
        const sw = swings.find((w) => now >= w.from && now < w.to);
        if (sw) {
          const u = (now - sw.from) / (sw.to - sw.from);
          // the head runs ahead, the tail follows half the swing behind
          const head = mix(sw.a0, sw.a1, smooth(0, 0.55, u));
          const tail = mix(sw.a0, sw.a1, smooth(0.62, 1.0, u));
          c.fx.swipe(true, [sw.c[0], sw.c[1]], sw.r, tail, head, sw.w * (0.45 + 0.55 * Math.sin(Math.PI * u)), Math.sin(Math.PI * Math.min(1, u * 1.15)));
        } else c.fx.swipe(false);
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
// The two cuts traced on the picture (x, y from the top left, 0..1), as aSEQ21_CUT draws them on him: while he stands
// still, and with his hands flung open.
const CUT_STILL: readonly [Trace, Trace] = [
  [[-0.06, 0.35], [0.01, 0.40], [0.08, 0.46], [0.15, 0.52], [0.27, 0.555], [0.38, 0.56], [0.50, 0.535], [0.595, 0.475], [0.63, 0.41], [0.65, 0.29], [0.69, 0.19], [0.735, 0.15]],
  [[0.26, 0.98], [0.32, 0.88], [0.40, 0.82], [0.515, 0.80]],
];
const CUT_OPEN: readonly [Trace, Trace] = [
  [[-0.06, 0.34], [0.01, 0.39], [0.08, 0.46], [0.15, 0.52], [0.27, 0.56], [0.37, 0.56], [0.50, 0.52], [0.59, 0.47], [0.625, 0.40], [0.645, 0.29], [0.69, 0.19], [0.735, 0.15]],
  [[0.25, 0.98], [0.31, 0.88], [0.39, 0.82], [0.50, 0.80]],
];

/** The value at `p` of a line through [p, value] points */
function step(p: number, keys: [number, number][]): number {
  if (p <= keys[0]![0]) return keys[0]![1];
  for (let i = 1; i < keys.length; i++) {
    const [a, x] = keys[i - 1]!, [b, y] = keys[i]!;
    if (p < b) return mix(x, y, (p - a) / (b - a));
  }
  return keys[keys.length - 1]![1];
}

function cutCam(c: Ctx, at: Vector3, front = 0): void {
  const yaw = WESTWARD + 0.1;
  const left = V(Math.cos(yaw), 0, -Math.sin(yaw));
  const fwd = V(Math.sin(yaw), 0, Math.cos(yaw));
  // (in front of him, a third of the way round to his left, below his chest and looking up: the face and the
  // belly are seen, the left shoulder is the mountain at the right, the right fist comes in at the lower left.
  // From further round, as it was, the arm hid all of him.)
  // (closer and further round: the pictures have his left shoulder a third of the picture wide, the belly in
  // three-quarter profile, the head small at the top left)
  // (`front`: aSEQ21_CUT is drawn from more in front of him and a step further off than the laugh)
  const eye = at.add(left.scale(mix(1.02, 0.95, front))).add(fwd.scale(mix(2.25, 2.35, front))).add(V(0, mix(1.25, 1.3, front), 0));
  c.stage.shoot(eye, at.add(left.scale(0.24)).add(V(0, mix(1.62, 1.52, front), 0)), 0.56);
}

const laugh: Shot = {
  scenes: ['laugh', 'cut'],
  update(c) {
    // (aSEQ21 stands on the same dark as the face-off, gSEQ13_BACK: no lit doorway behind him, and no glare on
    // the yellow of his face)
    alley(c, { keyPower: 1.9 });
    lampCone(c, false);
    // (round 13: lit from the upper left, his right-hand side in deep olive shade, as aSEQ21_LAUGH)
    c.stage.look({ sky: '#060209', fog: 0, bloom: 0, vignette: 0, fill: 0.8, keyPower: 2.8, key: [0.45, -0.5, -0.8], ambient: '#b0b0d0', ambientPower: 0.4,
      cast: [1.2, 1.2, 1.3], castAdd: [0.03, 0.045, 0.09] });
    const cutting = c.frame.scene === 'cut';
    const at = FACE_AT;
    c.sets.night(0.92, true);
    c.mutant.show().place(at.x, 0, at.z, WESTWARD + 0.1);
    c.mutant.paint(MUTANT.laugh, c.stage.current);
    const secs = c.ticks / 57.1;
    if (!cutting) {
      // (two pictures, six ticks each, turning about: a shake every 0.21 s; the clip holds two of them)
      c.mutant.size('head', 0.8).size('upperarm.L', 1.12).pose('laugh', secs / 0.42 + 0.25, c.dt);
      cutCam(c, at);
      return;
    }
    // 1996, eleven pictures 0.1755 s (ten ticks) apart, then the last two turn about: he stops laughing and sinks forward
    // while thin red lines are drawn on him (pictures 1-8): one across both arms and the chest, one up across the
    // belly, one over his left shoulder; at picture 9 blood bursts out all along them and his hands fly open,
    // and it gushes until the cut to his head (gSEQ21_HEAD). He does not come apart here.
    // (by the clock, not by the picture: the last two pictures turning about made him jump)
    const p = Math.min(secs / 0.1755, 10.5);
    // (1996 holds him quite still from picture 2 to picture 8, while the lines are drawn; at 9 the hands are open)
    const burst = smooth(9.0, 9.3, p);
    const share = p < 9.0 ? 0.0578 * p : mix(0.52, 0.57, burst) + 0.43 * clamp((secs - 1.63) / 1.9);
    c.mutant.size('head', 0.78).pose('cut', share, c.dt);
    cutCam(c, at, 1);
    // One line, begun on his right arm at the left of the picture: over the arm (picture 3), across the vest to the
    // middle of the chest (4), its far side (5), along the vest's band (6), up into the armpit (7), and over the left
    // shoulder (8). From 5 to 7 another, up from the groin over the left hip.
    const grown = [step(p, [[2.5, 0], [3.2, 0.12], [4, 0.27], [5, 0.38], [6, 0.63], [7, 0.76], [8, 1]]), step(p, [[4.6, 0], [5, 0.25], [6, 0.62], [7, 1]])] as const;
    c.fx.cuts.show(burst < 0.5 ? CUT_STILL : CUT_OPEN, grown, burst, Math.max(0, secs - 1.58), 1.62);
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
    // (lit flat from the camera: the pictures have no shadow side)
    c.stage.look({ sky: '#00000c', fog: 0, key: [0.2, -0.75, -0.6], keyColor: '#d8dcff', keyPower: 2.0, rimColor: '#8090ff', rimPower: 1.0,
      ambient: '#8a8ac0', ambientPower: 2.2, grain: 0, fill: 1.6,
      // gSEQ21_HEAD and aSEQ21_GUSH are painted in the blues of the night: the vest #002347, the skin a dull #5b4300
      // (round 13, counted again: hood and vest both #003f6f lit, #00234b in shade)
      cast: [0.05, 0.46, 0.45], castAdd: [0, 0.015, 0.072], skinAdd: [-0.05, -0.085, -0.03], bloom: 0 });
    // (he slides, evenly, the whole scene long: by the clock, up to the cut to the fog)
    const secs = (c.ticks + c.frac) / 57.1;
    const at = V(2.6, 0, -5.6);
    const yaw = 0.1;
    const fwd = V(Math.sin(yaw), 0, Math.cos(yaw));
    const across = V(Math.cos(yaw), 0, -Math.sin(yaw));
    // what is left: he stands as the cut left him, the head gone, the collar whole round the cut
    c.mutant.show().place(at.x, 0, at.z, yaw).pose('cut', 1, c.dt).part('body').paint(MUTANT.head, c.stage.current);
    const neckBone = c.mutant.bone('neck');
    const headBone = c.mutant.bone('head');
    neckBone?.computeWorldMatrix(true);
    headBone?.computeWorldMatrix(true);
    const n = neckBone?.getAbsolutePosition().clone() ?? at.add(V(0, 1.5, 0));
    const cutAt = headBone?.getAbsolutePosition().clone() ?? n.add(V(0, 0.1, 0));
    const up = cutAt.subtract(n).normalize();
    // the camera: over his front, looking down into the collar; the cut sits right of the middle and low
    // (gSEQ21_HEAD: x 205 of 320, y 170 of 256)
    const eye = cutAt.add(up.scale(0.45)).add(fwd.scale(0.32)).add(across.scale(0.16)).add(V(0, 0.22, 0));
    const camF0 = cutAt.subtract(eye).normalize();
    const camR0 = Vector3.Cross(camF0, Vector3.Up()).normalize();
    const camU0 = Vector3.Cross(camR0, camF0).normalize();
    const look = cutAt.add(camR0.scale(-0.11)).add(camU0.scale(0.07));
    c.stage.shoot(eye, look, 0.9);
    const camF = look.subtract(eye).normalize();
    const camR = Vector3.Cross(camF, Vector3.Up()).normalize();
    const camU = Vector3.Cross(camR, camF).normalize();
    // the cut: an oval right of the middle, slanting up to the right, its face up and to the left - where the head came off
    const face0n = camU.scale(0.72).add(camR.scale(-0.58)).add(camF.scale(-0.40)).normalize();
    c.fx.stump(cutAt.add(camF.scale(-0.02)).add(camU.scale(0.035)).add(face0n.scale(0.03)), face0n, 0.175);
    c.fx.bloodFrom(cutAt.add(camF.scale(-0.06)), 160, 0.05);
    // the head alone, roaring; carried in front of the camera: in profile, facing the left of the picture,
    // thrown back, a little towards us, drifting slowly down and to the left out of the picture
    const top = c.mutantTop.show().pose('roar', 0.9, c.dt).part('head').paint(MUTANT.head, c.stage.current);
    // (the head bone's y is the crown's way, its z the face's: turn those onto where the picture has them)
    // (gSEQ21_HEAD: the yellow face three quarters to us at the left, mouth wide, the ear in the middle of the
    // picture, the helmet's dome away to the right; the cut shows right of it)
    // (sweep 3: in profile, facing left, as drawn - the first fitting showed the top of the helmet)
    // (sweep 3, after the face was repainted: three quarters to us, the face at the left looking down past us, the
    // crown up and to the left, the ear disc up at the right, as gSEQ21_HEAD has it. q: face right/up/away,
    // crown up/right/away, size, up, right)
    // (round 11: thrown back, so that we see the nostrils from below and into the mouth)
    // (round 13: tipped back until we look up into the scream, the upper teeth lying across, the ear behind)
    // (round 14, with the lip in two halves: turned more to us, so that the mouth gapes across)
    const q = [-0.6, 0.42, -0.7, 0.8, -0.05, 0.6, 1.2, 0.01, -0.09];
    const face = camR.scale(q[0]).add(camU.scale(q[1])).add(camF.scale(q[2])).normalize();
    const crown = camU.scale(q[3]).add(camR.scale(q[4])).add(camF.scale(q[5])).normalize();
    const frame = (f: Vector3, u: Vector3): Matrix => {
      const x = Vector3.Cross(u, f).normalize();
      const y = Vector3.Cross(f, x).normalize();
      return Matrix.FromValues(x.x, x.y, x.z, 0, y.x, y.y, y.z, 0, f.x, f.y, f.z, 0, 0, 0, 0, 1);
    };
    // the head's axes and the hips' joint in the actor's own space, read before it is moved (the bone's y is the
    // crown's way, its z the face's; with the body shrunk to nothing the head sits at the hips' joint)
    const th = top.bone('head');
    // (every joint from the root down worked out afresh: read as they lay, the head's place was the last
    // picture's and the root's this one's, and the head wandered off behind the camera)
    const line: { computeWorldMatrix(force?: boolean): unknown; parent: unknown }[] = [];
    for (let n = th as unknown as (typeof line)[0] | null; n; n = n.parent as (typeof line)[0] | null) line.unshift(n);
    for (const n of line) n.computeWorldMatrix(true);
    const toLocal = top.root.getWorldMatrix().clone().invert();
    const hm = th?.getWorldMatrix();
    const up0 = hm ? Vector3.TransformNormal(Vector3.TransformNormal(V(0, 1, 0), hm), toLocal).normalize() : Vector3.Up();
    const face0 = hm ? Vector3.TransformNormal(Vector3.TransformNormal(V(0, 0, 1), hm), toLocal).normalize() : V(0, 0, 1);
    // (with the body shrunk to nothing the head sits at the hips' joint: that is the place to go by)
    const hipsBone = top.bone('hips');
    const headLocal = hipsBone ? Vector3.TransformCoordinates(hipsBone.getAbsolutePosition(), toLocal) : Vector3.Zero();
    const turn = frame(face0, up0).transpose().multiply(frame(face, crown)).multiply(Matrix.RotationAxis(camF, 0.02 * secs));
    const far = q[6];
    // (shorter and wider than he is: gSEQ21_HEAD draws the scream as a gape across the face)
    const wide = V(1.32, 0.84, 1.06).scale(far);
    top.root.scaling.copyFrom(wide);
    top.root.rotationQuaternion = Quaternion.FromRotationMatrix(turn);
    // where the head's joint comes with the root at nought, and the root moved by what is missing (the joint is at
    // the base of the skull; the middle of the head is a little up the crown's way and out the face's)
    // (the middle of the head as measured, in the actor's own space: 0.107 above the hips' joint, 0.034 behind)
    // (round 7: the skull's middle is 7.8 cm up the head bone and 10 cm out the face's way - the bone stands on the
    // top of the neck, behind and below the skull)
    const joint = Vector3.TransformNormal(headLocal.add(up0.scale(0.078)).add(face0.scale(0.1)).multiply(wide), turn);
    const mid = joint;
    const want = eye.add(camF.scale(0.56)).add(camR.scale(q[8] - 0.040 * secs)).add(camU.scale(q[7] - 0.036 * secs));
    top.root.position.copyFrom(want.subtract(mid));
  },
};

/** How tall the ninja is in each picture of aSEQ22_NINJA, in rows of the 256: he is that much further off. */
const FOG_ROWS = [138, 140, 141, 144, 138, 131, 123, 116, 111, 106, 102, 98, 95, 92, 88, 84, 80, 75, 70, 66, 63, 59, 55, 50, 45, 40, 30, 22];

/**
 * NinjaIntoFog() of 1996: the background and the camera of the landing (gSEQ9_LAYER1) with the fog drifting
 * over the ruins, in front what is left of the mutant and the kid (gSEQ22_LAYER1), blood on the pillars.
 * The ninja stands in the middle of it, his back to us, looking back over his shoulder, for the first six
 * seconds (picture 0 of aSEQ22_NINJA until the fog has drifted 101 pixels); then he turns his head and walks
 * away, straight into the fog: 27 pictures in three seconds, each smaller than the last, the last ones
 * dissolving. The alley stays empty of him until the fade, six seconds later. He is put where each picture
 * has him (its height says how far), and steps at the pace of the pictures.
 */
const fog: Shot = {
  scenes: ['fog'],
  update(c) {
    const cam = { x: 0.3, z: 21 };          // (the measures below are from there: see EYE)
    // the fog's drift in pixels (0.25 a tick), and the picture of the walk with its fraction
    const drift = (c.ticks + c.frac) * 0.2503;
    const p = clamp((drift - 101) * 0.48, 0, 27);
    const walking = p > 0;
    // he goes into it: the haze thickens round him and the ink lets go of him
    // He walks away, at a walk: 1996 shrinks his picture as if he ran thirty metres in four seconds, which in
    // a real alley is the camera zooming. Here he starts where the first picture has him (150 rows tall) and
    // walks into the fog at a little over a metre a second, a step of the clip to a step on the ground; the
    // fog takes him within eight metres, well before the picture fades.
    const rows0 = FOG_ROWS[0]!;
    // (2.09 m tall, `rows` of the 256 rows the camera sees)
    const dist0 = 2.09 / (2 * Math.tan(END_FOV / 2) * (rows0 / 256));
    const since = Math.max(0, (drift - 101) / 0.2503 / 57.1);          // seconds since he set off
    const CYCLE = 1.3, STRIDE = 1.45;                                   // the walk clip: seconds and metres a cycle
    // (Round 24, by 1996's pictures: two thirds his size after 2.3 s, less than half after 3.1, clear and dark all that way; the
    // fog takes him in the last second)
    const gone = since / CYCLE * STRIDE + 0.25 * since * since;
    // (the ink lets go of him as the fog takes him: its reach draws in to just short of where he is)
    endView(c, 0.8, { inkFar: mix(16, dist0 + gone - 0.9, smooth(2.3, 2.75, since)), fog: 0.03 });
    // (the fog that takes him is near; the ruins behind it stay to be seen through the bank, as in gSEQ22_BACK)
    c.sets.fogRuins(false);
    camera(c, 'end', END_FOV);
    const at = EYE(cam.x - 0.05, 0, cam.z + dist0 + gone);
    c.ninja.show(since < 3.7).place(at.x, 0, at.z, WESTWARD, 0.95);
    if (walking) c.ninja.pose('walk', 0.1 + (since / CYCLE + gone / STRIDE) / 2, c.dt).dissolve(1 - smooth(2.6, 3.7, since));
    else c.ninja.pose('lookback', c.ticks / 57.1 / 4, c.dt);
    c.ninja.paint(NINJA.alley, c.stage.current);
    // What is left of the mutant (gSEQ22_LAYER1), in pieces across the foreground: at the lower left the fingers of a
    // glove reach into the picture; right of the middle an arm lies pointing away from us, its cut end huge and round
    // towards us, the glove's fingers up beyond it; at the right a leg, the sole of its boot standing up, the trouser
    // bent away to the right edge and cut off there.
    const arm = { at: EYE(0.09, 0.34, cam.z + 2.25), dir: W(-0.3, 0.3, 1), bend: W(-0.5, 0.5, -0.1), scale: 1.0 };
    c.mutantTop.show().pose('dead', 0, c.dt).paint(MUTANT.fog, c.stage.current).limb('upperarm.R', 'forearm.R', 'hand.R', arm);
    c.fx.stump(arm.at.add(W(0.02, 0.0, -0.24)), W(0.1, 0.12, -1), 0.31);
    const hand = { at: EYE(2.45, 0.2, cam.z + 2.5), dir: W(-1, 0.05, 0.10), bend: W(0, 1, -0.4), scale: 1.2 };
    c.mutantRest.show().pose('dead', 0, c.dt).paint(MUTANT.fog, c.stage.current).limb('upperarm.L', 'forearm.L', 'hand.L', hand);
    const leg = { at: EYE(-1.3, 0.3, cam.z + 3.0), dir: W(0.95, 0.0, -0.5), bend: W(-0.2, 1, 0), scale: 1.0 };
    c.mutant.show().pose('dead', 0, c.dt).paint(MUTANT.fog, c.stage.current).limb('thigh.L', 'shin.L', 'foot.L', leg);
    c.fx.stump(leg.at.add(W(-0.02, 0, -0.03)), W(-0.5, 0.1, -0.8), 0.17, 1);
    // one great pool across the middle of the foreground, from the kid to the boot, and blood up both pillars
    c.fx.splats(true);
    c.fx.pools(([[0.45, cam.z + 2.75, 0.62], [0.95, cam.z + 3.3, 0.34], [0.1, cam.z + 2.6, 0.5], [-0.65, cam.z + 2.8, 0.3], [1.2, cam.z + 2.7, 0.16]] as [number, number, number][]).map(([x, z, r]) => { const p = EYE(x, 0, z); return [p.x, p.z, r]; }));
    // the kid at the left, further off than the mutant: on his back, feet towards us, arms out. Dead: quite still,
    // his eyes shut (the clip `lie` lets the eyelids out).
    // (gSEQ22_LAYER1: near the camera at the lower left, at the edge of the blood)
    // (he is small there, 80 pixels of the 320 across, and in the dark: dull browns and greys, only the hair pale)
    // (worked out from the camera: 3.4 m off puts him on row 230 of the 256, 0.98 m left of the axis at column 73;
    // his feet point at the lens)
    const boy = EYE(1.22, 0, cam.z + 3.15);
    c.kid.show().place(boy.x, 0, boy.z, EASTWARD - 0.12, 0.56).pose('lie', 0, 1).night(0.42);       // (a step of 1 s: the clip is in at once. With 0 the blend from `cower` never moved when the demo played through - he lay there cowering, eyes open)
  },
};

export const ALLEY_SHOTS: Shot[] = [chase, caught, legs, surprise, turn, jump, landing, fight, laugh, head, fog];
