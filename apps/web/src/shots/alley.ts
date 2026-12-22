// The alley: seven paintings of 1996 are one place seen from different cameras (blender/sets/alley.py).
// Babylon coordinates: the door is at z = -8, the open end at z = +26; actors with yaw 0 face +z.
import { Matrix, Quaternion, StandardMaterial, Texture, Vector3 } from '@babylonjs/core';
import {
  aSEQ12_NINJA, aSEQ4_CHASE, aSEQ9_NINJA,
} from '../demo/files.ts';
import { animShare, clamp, mix, pictureOf, runShare, smooth } from './progress.ts';
import { PURPLE, type Ctx, type Shot } from './shot.ts';
import { Toon } from '../render/toon.ts';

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
  spot.angle = 1.5;            // the whole cone, out to where the light is gone
  spot.innerAngle = 0.75;      // the part of it at full strength
  spot.exponent = 1.2;
  spot.diffuse.set(1, 0.8, 0.34);
  spot.specular.set(0, 0, 0);
  spot.intensity = 26;
  spot.range = 9;
  lampCone(c, true);
}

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
    if (m) c.mutant.show().place(m.x, 0, m.z, m.yaw, 1.3).size('flame', 0.001).pose('run', (t - 0.2) / mix(0.42, 0.7, smooth(24, 27, p)), c.dt);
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
    // (aSEQ5's ground is the grey-blue of the night: the door lamp's yellow does not reach the fence)
    c.stage.spot.intensity = 0;
    c.stage.lamp.intensity = 0.4;
    const s = animShare(c.m, c.frac);
    const k = KID_FENCE;
    // the camera first, looking down at the kid; the mutant beside it, facing the way it looks, so that
    // only his right shoulder and arm are in the picture, at the left edge
    // (roto.py: the kid is 135 rows of the picture's 256, low at the right)
    const cam = V(k.x - 1.55, 1.9, k.z + 4.44);
    const d = V(k.x - cam.x, 0, k.z - cam.z).normalize();
    const yaw = Math.atan2(d.x, d.z);
    const screenLeft = V(d.z, 0, -d.x);
    // (his right shoulder, a ball of 27 cm, a metre in front of the lens and left of its axis: nearer, the lens
    // was inside it)
    // (aSEQ5: the bare shoulder is a great olive ball left of the middle, a strip of the vest at the left edge,
    // the helmet just in at the top left, the grey glove at the bottom; he is stood 0.3 m up to bring the
    // shoulder that high in the picture - his feet are out of it)
    const w = [1.05, 1.24, -0.1, 0.16];
    const m = cam.add(d.scale(w[0])).add(screenLeft.scale(w[1]));
    // (round 5, beside aSEQ5 at 60 and 62.5 s: the kid a quarter bigger and 0.3 m up the picture - his head was 55
    // pixels wide for 70 and his shoes 60 rows low; the mutant a fifth bigger, his shoulder a ball over the left third)
    const cq = [1.0, -0.2, 1.2, 0.3];
    c.mutant.show().place(m.x, w[3] + cq[1], m.z, yaw + w[2], cq[0]).pose('reach', s, c.dt);
    // (aSEQ5: he is 135 rows of the 256 from hair to shoes, right of the middle)
    c.kid.show().place(k.x - 0.05, cq[3], k.z + 0.05, Math.atan2(cam.x - k.x, cam.z - k.z) * 0.8, cq[2]).pose('cornered', s, c.dt);
    // (aSEQ5 is drawn askew: the fence's planks lean to the left, the kid with them)
    c.stage.shoot(cam, V(k.x - 1.21, 1.04, k.z - 0.42), 0.66, 0.28);
  },
};

/** aSEQ6_LEGS (16 pictures, 8 ticks): the ninja's legs step into the picture; far off the mutant with the kid. */
const legs: Shot = {
  scenes: ['legs', 'stand'],
  update(c) {
    const standing = c.frame.scene === 'stand';
    // (aSEQ6_LEGS draws his legs in the purple-black of the intro, #3b1f3f, not in navy)
    // (gSEQ20_STAND has the lit buttress at the right too, and no pillar at the left)
    if (standing) alley(c, { keyPower: 2.0 }, 'legs', 'stand'); else alley(c, { ...PURPLE }, 'legs');
    // (gSEQ6_BACK draws the lit doorway two fifths of the picture's height and the mutant in it a fifth: the
    // camera and the legs stand 5.5 m nearer the door than the painting's first fitting had them)
    const NEAR = standing ? 0 : -4.3;
    // (round 6: the camera a metre to the right, he with it - the lit doorway with the mutant and the kid in it stood
    // hidden behind his right leg; aSEQ6_LEGS has it in the gap between his legs, two fifths across the picture)
    const lq = [0.95, 0, 1.11];
    camera(c, 'legs', 1.0, V(standing ? 0 : lq[0], standing ? 0 : lq[1], NEAR));
    // (after the 16 pictures the scene runs a fade of 20 steps through the same counters: he has arrived)
    const s = standing || c.m.aWrap !== 16 ? 1 : runShare(c.m, c.frac);
    // aSEQ6_LEGS: his feet and legs huge in front of the camera on the floor, the mutant far off between them
    if (standing) {
      // (sweep 3: 1.3 m nearer the camera through a wider lens - the mutant behind him came out more than half his
      // height and the doorway twice the picture's; 1996 draws the mutant two fifths of him)
      c.ninja.show().place(-0.55, 0, 0.1, Math.PI).pose('raise', c.ticks / 57.1 / 2, c.dt);
      // the mutant stands where he stood, upright, his arms hanging: he does not know yet
      c.mutant.show().place(0.45, 0, -4.4, 0).pose('beaten', c.ticks / 57.1 / 2, c.dt);
      // gSEQ20_STAND: behind the ninja, he fills the height of the picture at the left, the sword up and its
      // blade down across the mutant, who is half his size behind at the right
      // (gSEQ20_STAND: all of him is in the picture - crown at a seventh of its height, soles at three quarters,
      // left of the middle - and the mutant's feet stand level with his; the ground fills the bottom quarter)
      c.stage.shoot(V(0.25, 1.75, 2.9), V(0.15, 0.95, -3.5), 1.1);
    } else {
      // (the clip `stride` is the sixteen pictures: he is placed where he ends)
      // (drawn bigger than he is: his heels stand 150 pixels apart, the doorway between them)
      c.ninja.show().place(lq[2], 0, 4.95 + NEAR, Math.PI / 2, 1.25).pose('stride', s, c.dt);
      // far off in the lamplight the mutant bends over the kid, cowering at his feet
      // aSEQ6_LEGS, between his legs: the mutant bent over the kid - and when the ninja has turned to face him
      // (from picture 11) he straightens up and turns his head and then all of himself round towards us
      const hears = smooth(0.7, 0.96, s);
      c.mutant.show().place(MUT_DOOR.x, 0, MUT_DOOR.z, mix(1.75, 0.25, hears)).pose(hears > 0.35 ? 'beaten' : 'loom', s, c.dt);
      c.kid.show().place(KID_DOWN.x, 0, KID_DOWN.z, -0.9).pose('cower', s * 3, c.dt);
    }
  },
};

/** aANGRY: the mutant's head, close; he hears something and turns. */
const surprise: Shot = {
  scenes: ['surprise'],
  update(c) {
    // (the hood is drawn in two clear blues, lit and shaded: lifted, or it sinks into the navy of the vest)
    alley(c, { fog: 0.0, keyPower: 1.5, castAdd: [0, 0.02, 0.07], bloom: 0.1 });
    // aANGRY, nine pictures (2.4 s): his head in profile, facing the left of the picture, crown to chin two thirds of
    // its height. (Round 7, read again for the mutant made anew: it is not the whole man seen from the side. He
    // faces us and has turned his head right round to his right: under the jaw the throat goes down into the open
    // vest, the vest's right panel at the bottom left; behind the head the collar's back wall stands level at the
    // height of his eyes, its left side coming forward at the right with the black of its inside showing.)
    c.mutant.show().place(MUT_DOOR.x - 2.6, 0, MUT_DOOR.z, 0.345 - 0.65).pose('surprise', clamp(c.ticks / 57.1 / 2.4), c.dt);
    // (on plain black: the lamp all but out, no cone)
    lampCone(c, false);
    c.stage.lamp.intensity = 0;
    c.stage.spot.intensity = 0;
    // the eye in front of him, a little above his eyes, aimed between the head and the collar's left side
    // (his body is turned a third of the way to where he looks: the collar's right point is clear of his face)
    const n = mutantHead(c);
    const yaw = c.mutant.root.rotationQuaternion!.toEulerAngles().y + 0.65;
    const fwd = V(Math.sin(yaw), 0, Math.cos(yaw));
    const side = V(fwd.z, 0, -fwd.x);
    const sq = [1.25, 0.02, 0.1, -0.05, 0.42];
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
    alley(c);
    // (aSEQ8 again, sweep 3: the end wall with its two vents fills the upper half of the picture, the lit door
    // stands at its foot; the mutant and the kid are small before the door, seen from above, and the ninja stands
    // at the left as tall as half the picture - drawn bigger than the rest, nearer to us)
    const q = [3.2, 5.5, 3.0, -0.5, 1.8, -6.6, 0.7];
    c.stage.shoot(V(q[0]!, q[1]!, q[2]!), V(q[3]!, q[4]!, q[5]!), q[6]!);
    const s = runShare(c.m, c.frac);
    // (round 7, boxed against the separated sprites of aSEQ8: the ninja's feet at pixel (72, 197) of the 320x256
    // screen, his head at row 65; the mutant's feet at (203, 229), the top of his helmet at row 136. Both stand
    // where those pixels meet the ground of this camera - and are drawn about twice as big as that perspective
    // gives a man: the ninja 2.06 times, the mutant 1.4: the same 1.4 : 1 of the two in the picture, 134 rows
    // against 95. The mutant does not turn in aSEQ8 at all: four pictures, the same man, his back to us, upright
    // between the door and the camera, the grey fists hanging; only the ninja's tails move.)
    c.ninja.show().place(-2.73, 0, -4.56, 0.9, 2.06).pose('stand', s * 0.3, c.dt);
    // he turns his whole body round to face the ninja (at his left, towards -x), starting with his back to us as
    // aSEQ8 draws him; the head stays square on the shoulders and goes round with them, it does not look first
    const turnTo = smooth(0.15, 0.85, s);
    c.mutant.show().place(1.56, 0, -4.53, mix(Math.PI + 0.12, 1.5 * Math.PI, turnTo), 1.15).pose('turn', s, c.dt);
    c.kid.show().place(1.6, 0, -6.0, -0.9).pose('cower', s * 2, c.dt);
  },
};

/** The ninja seen from the door, with the open end and the city behind him: aSEQ9 (jump), aSEQ12 (landing), aSEQ22 (into the fog). */
function endView(c: Ctx, fogAlpha: number, extra: Partial<Parameters<Ctx['stage']['look']>[0]> = {}): void {
  // (aSEQ12 and aSEQ22 draw his wrapped hands a clear orange-pink, #cb8363, against the night: lifted a little)
  // (round 6, counted on gSEQ9_LAYER1: the light is beyond the pillars - the ground at our feet is #101020, the
  // pillars' faces towards us dark, and the cloud over the ruins pale, #303868. The moon stood too high: the
  // ground was the lightest thing in the picture and the sky the darkest.)
  alley(c, { fog: 0.008 + fogAlpha * 0.012, fogColor: '#4a5490', sky: '#0c1844', skinAdd: [0.14, 0.07, 0.04], cast: [0.7, 0.66, 0.68], key: [0.3, -0.22, -0.92], keyPower: 1.3, ...extra });
  camera(c, 'end', END_FOV);
  // the bank of fog over the ruins, drifting (1996 scrolls gSEQ9_FOG 12 pixels a second)
  c.fx.fogBank.show(V(0, 0, 74), c.m.time / 1000, 0.4);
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
    const at = V(jq[0], 0, AT_END + jq[1]);
    camera(c, 'end', END_FOV, V(0, jq[2], 0));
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
    // (he is drawn in his full colours against the dim end of the alley: clear navy, red, the hands flesh)
    endView(c, 0.3, { cast: [1.1, 1.05, 1.15], castAdd: [0.0, 0.025, 0.07] });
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
    const spot = V(0.14 + 0.22 * (1 - smooth(25.5, 27, at)) + 0.1 * up, 0, AT_END + 0.83 - 0.8 * up);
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
        // (gSEQ13_BACK is near black: the lamp over the door behind him is all but out here, and he is drawn in
        // full colour against it)
        alley(c, { cast: [1.2, 1.2, 1.3], castAdd: [0.03, 0.045, 0.09], bloom: 0.1 });
        c.stage.lamp.intensity = 1.2;
        c.stage.spot.intensity = 3;
        lampCone(c, false);
        // (gSEQ13_BACK: a wall of brown planks in the dark, nothing lit in it: sets/alley.py, face_wall)
        mutantAt.copyFrom(c.sets.mark('alley', 'at_face'));
        c.mutant.place(mutantAt.x, 0, mutantAt.z, 0.05);
        c.stage.look({ sky: '#060209', fog: 0, cast: [1.2, 1.2, 1.3], castAdd: [0.03, 0.045, 0.09], bloom: 0.1, fill: 3.2, keyPower: 3.2, key: [0.2, -0.5, -1], ambient: '#b0b0d0', ambientPower: 1.6 });
        // (the four pictures change at 0.3, 0.8 and 1.6 s of the scene's 1.9: the clip's keys are set to that)
        c.mutant.pose('stance', clamp(c.ticks / 57.1 / 1.9), c.dt);
        c.ninja.show(false);
        // (round 7, the mutant made anew: from the knees to the top of the collar, his shoulders three quarters of
        // the picture's width)
        const fq = [0.1, 0.9, 1.95, 0.0, 1.35, 0.9];
        c.stage.shoot(V(mutantAt.x + fq[0], fq[1], mutantAt.z + fq[2]), V(mutantAt.x + fq[3], fq[4], mutantAt.z), fq[5]);
        break;
      }
      case 'mutant-up':
      case 'mutant-close': {
        alley(c, blue);
        c.mutant.pose(scene === 'mutant-up' ? 'rise' : 'roar', s, c.dt);
        c.ninja.show(false);
        // aSEQ15: head and chest, head on, snarling; aSEQ17: closer, roaring
        c.stage.look({ ...NIGHT, sky: '#03020a', fog: 0, keyColor: '#e8e4ff', keyPower: 2.2, key: [-0.25, -0.9, -0.35], ambient: '#5a5890', ambientPower: 1.0,
          // (lit steeply from above: the pictures draw a hard shadow under the brow, the jaw and each muscle of the chest)
          // (the lift was 0.03/0.045/0.09: it turned the dark behind him to a pale violet and his shadows blue,
          // where 1996 has a deep navy and olive-brown shadows)
          cast: [1.2, 1.2, 1.3], castAdd: [0.012, 0.011, 0.04],
          rimColor: '#a0a8ff', rimPower: 2.5, grain: 0, bloom: 0 });
        // aSEQ15: head and chest, the head high in the picture; aSEQ17: the face, filling it
        // (aSEQ15: his head a fifth of the picture wide, a quarter down from the top, the bare chest two thirds
        // of the picture wide under it)
        lampCone(c, false);
        // (nothing of the alley behind him: 1996 fills the picture with the dark of his collar)
        c.sets.use(null);
        // (round 5: a wider lens from lower down - the chest down to the first of the belly is in the picture, as aSEQ15)
        if (scene === 'mutant-up') faceCam(c, 0.98, 0.0, 0.8, -0.25, -0.16);
        else faceCam(c, 0.7, 0.0, 0.62, -0.06, -0.035);
        break;
      }
      case 'ninja-up':
      case 'ninja-close': {
        // aSEQ14 and aSEQ16: he comes straight at us, so fast that the place is gone: a flat blue with pale
        // shards of it flying past (the six pictures each have other shards). He is bent far forward, the head
        // low between the shoulders, looking into the lens, and his fists swing right up to it.
        c.sets.use(null);
        // (aSEQ14: his body is a lit purple, #3f2353 and #57336b, not near black)
        c.stage.look({ ...blue, sky: '#07144f', fog: 0, grain: 0, fill: 2.2, ...PURPLE, cast: [0.75, 0.5, 0.6], castAdd: [0.11, 0.026, 0.045], castWarm: 0.6, skinAdd: [-0.02, 0.05, 0.03], blur: 0.6, near: 0.05,
          key: [0.25, -0.55, -1], keyPower: 2.6 });
        c.mutant.show(false);
        const close = scene !== 'ninja-up';
        const secs = c.ticks / 57.1;
        c.fx.rush(true, secs + (close ? 7 : 0), close ? 1.3 : 1);
        const at = V(0, 60, 0);
        // (six pictures a cycle, 0.63 s: by the clock)
        c.ninja.place(at.x, at.y, at.z, 0).size('neck', 0.92).pose('charge', secs / 0.63, c.dt);
        // The camera: a wide lens close in front of his chest, level with his face and aimed at the chest: what is near
        // (the fists) is big, and the head sits low between the shoulders.
        const hb = c.ninja.bone('chest');
        hb?.computeWorldMatrix(true);
        const ch = hb?.getAbsolutePosition().clone() ?? V(at.x, at.y + 1.3, at.z);
        // (aSEQ14: shoulders from edge to edge of the picture, the fists at its foot, nothing of him under the sash;
        // aSEQ16: nearer still, the shoulders out of the picture. A longer lens from further off than before: the
        // wide one made a small body behind two big hands.)
        const cq = close ? [0.45, 0.13, 3.0, 0.31] : [0.5, 0.06, 3.2, 0.38];
        c.stage.shoot(V(ch.x, ch.y + cq[0], ch.z + cq[2]), V(ch.x, ch.y + cq[1], ch.z), cq[3]);
        break;
      }
      case 'attack': {
        // gSEQ18_ATTACK over gSEQ11_MBLURR: he draws the sword, the blue streaks rushing past behind him
        c.sets.use('sky');
        // (lit as the charge is: gSEQ18_ATTACK draws him a clear purple, #3b2757, not a black shape)
        c.stage.look({ ...blue, fog: 0, grain: 0, fill: 2.2, ...PURPLE, cast: [0.75, 0.5, 0.65], castAdd: [0.12, 0.032, 0.06], castWarm: 0.6, skinAdd: [-0.02, 0.05, 0.03], key: [0.25, -0.55, -1], keyPower: 2.6 });
        c.mutant.show(false);
        const at = c.sets.mark('sky', 'at_rise');
        c.ninja.place(at.x, at.y, at.z, 0).pose('draw', s, c.dt);
        // gSEQ18_ATTACK: from above and in front, close; he leans in, the hand reaching at us, the sword across
        const hb = c.ninja.bone('head');
        hb?.computeWorldMatrix(true);
        const hd = hb?.getAbsolutePosition().clone() ?? V(at.x, at.y + 1.6, at.z);
        const aq = [0.52, 0.72, 1.2, 0.2, 0.04, 0, 0.72];
        c.stage.shoot(V(hd.x + aq[0], hd.y + aq[1], hd.z + aq[2]), V(hd.x + aq[3], hd.y + aq[4], hd.z + aq[5]), aq[6]);
        const st = c.stage.scene.getMaterialByName('unlit_streaks') as StandardMaterial | null;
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
          { from: 0.0, to: 0.35, c: [300, -200], r: 337, a0: 152 * D, a1: 78 * D, w: 22 },      // from the top left down across to the right
          { from: 0.35, to: 0.59, c: [100, -300], r: 500, a0: 58 * D, a1: 97 * D, w: 46 },      // back along the bottom, right to left
          { from: 0.59, to: 0.76, c: [120, 900], r: 775, a0: -78 * D, a1: -101 * D, w: 20 },    // level across the middle to the left
          { from: 0.76, to: 1.0, c: [50, -50], r: 285, a0: 80 * D, a1: 8 * D, w: 64 },          // up from the bottom and out to the right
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
          const tail = mix(sw.a0, sw.a1, smooth(0.45, 1.0, u));
          c.fx.swipe(true, [sw.c[0], sw.c[1]], sw.r, tail, head, sw.w * (0.35 + 0.65 * Math.sin(Math.PI * u)), Math.sin(Math.PI * Math.min(1, u * 1.15)));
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
// the three cuts' planes, measured from the chest bone (metres): the height of the first, the offsets of the others
const CUT_A = -0.1;
const CUT_B = -0.42;
const CUT_C = 0.6;

function cutCam(c: Ctx, at: Vector3, front = 0): void {
  const yaw = 0.1;
  const left = V(Math.cos(yaw), 0, -Math.sin(yaw));
  const fwd = V(Math.sin(yaw), 0, Math.cos(yaw));
  // (in front of him, a third of the way round to his left, below his chest and looking up: the face and the
  // belly are seen, the left shoulder is the mountain at the right, the right fist comes in at the lower left.
  // From further round, as it was, the arm hid all of him.)
  // (closer and further round: the pictures have his left shoulder a third of the picture wide, the belly in
  // three-quarter profile, the head small at the top left)
  // (`front`: aSEQ21_CUT is drawn from more in front of him and a step further off than the laugh)
  const eye = at.add(left.scale(mix(0.74, 0.62, front))).add(fwd.scale(mix(1.4, 1.5, front))).add(V(0, mix(1.25, 1.3, front), 0));
  c.stage.shoot(eye, at.add(left.scale(0.24)).add(V(0, mix(1.62, 1.58, front), 0)), 0.74);
}

const laugh: Shot = {
  scenes: ['laugh', 'cut'],
  update(c) {
    // (aSEQ21 stands on the same dark as the face-off, gSEQ13_BACK: no lit doorway behind him, and no glare on
    // the yellow of his face)
    alley(c, { keyPower: 1.9 });
    lampCone(c, false);
    c.stage.look({ sky: '#060209', fog: 0, bloom: 0, fill: 3.2, keyPower: 3.2, key: [0.2, -0.5, -1], ambient: '#b0b0d0', ambientPower: 1.6,
      cast: [1.2, 1.2, 1.3], castAdd: [0.03, 0.045, 0.09] });
    const cutting = c.frame.scene === 'cut';
    const at = c.sets.mark('alley', 'at_face');      // (the wall of brown planks: sets/alley.py, face_wall)
    c.mutant.show().place(at.x, 0, at.z, 0.1);
    const secs = c.ticks / 57.1;
    if (!cutting) {
      // (the two pictures change five times a second in 1996, a shudder; in the round he laughs twice a second)
      c.mutant.pose('laugh', secs, c.dt);
      cutCam(c, at);
      return;
    }
    // 1996, eleven pictures 0.165 s apart, then the last two turn about: he stops laughing and sinks forward
    // while thin red lines are drawn on him (pictures 1-8): one across both arms and the chest, one up across the
    // belly, one over his left shoulder; at picture 9 blood bursts out all along them and his hands fly open,
    // and it gushes until the cut to his head (gSEQ21_HEAD). He does not come apart here.
    // (by the clock, not by the picture: the last two pictures turning about made him jump)
    const p = Math.min(secs / 0.165, 10.5);
    c.mutant.pose('cut', clamp(secs / 2.6), c.dt);
    cutCam(c, at, 1);
    const chest = c.mutant.bone('chest');
    chest?.computeWorldMatrix(true);
    const centre = chest?.getAbsolutePosition().clone() ?? at.add(V(0, 1.4, 0));
    const yaw = 0.1;
    const across = V(Math.cos(yaw), 0, -Math.sin(yaw));             // his right to left
    const fwd = V(Math.sin(yaw), 0, Math.cos(yaw));                 // where he faces
    const up = V(0, 1, 0);
    // The lines are drawn on his skin: each is where a plane meets him (render/toon.ts), growing along him.
    const burst = smooth(8.6, 9.2, p);
    const k = Toon.cut;
    k.origin.copyFrom(centre);
    k.radius = 2.2;
    k.width = mix(0.004, 0.009, burst);
    const plane = (i: number, n: Vector3, d: number, along: Vector3, lo: number, hi: number): void => {
      n.normalize();
      k.planes[i].set(n.x, n.y, n.z, d);
      k.sweeps[i].set(along.x, along.y, along.z, hi);
      k.lows[i] = lo;
    };
    // across the arms and the chest, sagging a little to his left: from his right arm over to the left
    plane(0, up.add(across.scale(0.1)), CUT_A, across, -2, mix(-1.3, 1.3, smooth(1, 6, p)));
    // up across the belly, from his right hip towards the left ribs
    plane(1, up.subtract(across.scale(0.55)), CUT_B, across, -0.28, mix(-0.28, 0.3, smooth(3, 8, p)));
    // over the left shoulder, from the first line up and over
    plane(2, across.add(up.scale(0.25)), CUT_C, up, CUT_A - 0.02, mix(CUT_A, 1.2, smooth(4, 8.5, p)));
    // the burst: spurts out along the first line, then a steady gush
    const path: Vector3[] = [];
    for (let i = 0; i <= 24; i++) {
      const a = Math.PI * (i / 24);
      path.push(centre.add(up.scale(CUT_A)).add(across.scale(-0.9 * Math.cos(a))).add(fwd.scale(0.5 * Math.sin(a))));
    }
    c.fx.bloodAlong(path, burst > 0 ? mix(900, 160, smooth(9.2, 10.5, p)) : 0, 0.02, fwd);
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
    c.stage.look({ sky: '#000020', fog: 0, key: [0.2, -0.75, -0.6], keyColor: '#d8dcff', keyPower: 2.0, rimColor: '#8090ff', rimPower: 1.0,
      ambient: '#8a8ac0', ambientPower: 2.2, grain: 0, fill: 1.6,
      // gSEQ21_HEAD and aSEQ21_GUSH are painted in the blues of the night: the vest #002347, the skin a dull #5b4300
      cast: [1.5, 1.25, 1.1], castAdd: [0, 0.05, 0.14], bloom: 0 });
    const t = clamp(c.ticks / (80 * 60 / 57.1 * 0.95));
    const at = V(2.6, 0, -5.6);
    const yaw = 0.1;
    const fwd = V(Math.sin(yaw), 0, Math.cos(yaw));
    const across = V(Math.cos(yaw), 0, -Math.sin(yaw));
    // what is left: he stands as the cut left him, the head gone, the collar whole round the cut
    c.mutant.show().place(at.x, 0, at.z, yaw).pose('cut', 1, c.dt).part('body');
    const neckBone = c.mutant.bone('neck');
    const headBone = c.mutant.bone('head');
    neckBone?.computeWorldMatrix(true);
    headBone?.computeWorldMatrix(true);
    const n = neckBone?.getAbsolutePosition().clone() ?? at.add(V(0, 1.5, 0));
    const cutAt = headBone?.getAbsolutePosition().clone() ?? n.add(V(0, 0.1, 0));
    const up = cutAt.subtract(n).normalize();
    c.fx.stump(cutAt.add(up.scale(0.01)), up, 0.1);
    c.fx.bloodFrom(cutAt.add(up.scale(0.03)), 220, 0.03);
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
    // the head alone, roaring; carried in front of the camera: in profile, facing the left of the picture,
    // thrown back, a little towards us, drifting slowly down and to the left out of the picture
    const top = c.mutantTop.show().pose('roar', 0.9, c.dt).part('head');
    // (the head bone's y is the crown's way, its z the face's: turn those onto where the picture has them)
    // (gSEQ21_HEAD: the yellow face three quarters to us at the left, mouth wide, the ear in the middle of the
    // picture, the helmet's dome away to the right; the cut shows right of it)
    // (sweep 3: in profile, facing left, as drawn - the first fitting showed the top of the helmet)
    // (sweep 3, after the face was repainted: three quarters to us, the face at the left looking down past us, the
    // crown up and to the left, the ear disc up at the right, as gSEQ21_HEAD has it. q: face right/up/away,
    // crown up/right/away, size, up, right)
    const q = [-0.68, 0.12, -0.72, 0.9, -0.12, 0.35, 1.1, 0.1, -0.12];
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
    const turn = frame(face0, up0).transpose().multiply(frame(face, crown)).multiply(Matrix.RotationAxis(camF, 0.08 * t));
    const far = q[6];
    top.root.scaling.setAll(far);
    top.root.rotationQuaternion = Quaternion.FromRotationMatrix(turn);
    // where the head's joint comes with the root at nought, and the root moved by what is missing (the joint is at
    // the base of the skull; the middle of the head is a little up the crown's way and out the face's)
    // (the middle of the head as measured, in the actor's own space: 0.107 above the hips' joint, 0.034 behind)
    // (round 7: the skull's middle is 7.8 cm up the head bone and 10 cm out the face's way - the bone stands on the
    // top of the neck, behind and below the skull)
    const joint = Vector3.TransformNormal(headLocal.add(up0.scale(0.078)).add(face0.scale(0.1)), turn).scale(far);
    const mid = joint;
    const want = eye.add(camF.scale(0.56)).add(camR.scale(q[8] - 0.07 * t)).add(camU.scale(q[7] - 0.09 * t));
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
    const cam = c.sets.mark('alley', 'cam_end');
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
    const gone = since / CYCLE * STRIDE;
    // (the ink lets go of him as the fog takes him: its reach draws in to just short of where he is)
    endView(c, 0.8, { inkFar: mix(16, dist0 + gone - 0.4, smooth(1.2, 2.6, gone)), fog: 0.03 });
    camera(c, 'end', END_FOV);
    const at = V(cam.x - 0.05, 0, cam.z + dist0 + gone);
    c.ninja.show(gone < 4.7).place(at.x, 0, at.z, 0);
    if (walking) c.ninja.pose('walk', 0.1 + since / CYCLE, c.dt).dissolve(1 - smooth(1.5, 4.6, gone));
    else c.ninja.pose('lookback', c.ticks / 57.1 / 4, c.dt);
    // what is left of the mutant, on his back, his boots towards us at the right; the kid lying at the left
    // (gSEQ22_LAYER1: what is left of him lies in the dark of the foreground - greys and a dull olive, only the
    // cut red)
    c.mutant.show().place(-0.35, 0, cam.z + 3.6, 0.35).pose('dead', 0, c.dt).night(0.6);
    c.mutant.part('body');
    const neck = c.mutant.bone('neck');
    const head = c.mutant.bone('head');
    neck?.computeWorldMatrix(true);
    head?.computeWorldMatrix(true);
    // (round 6, gSEQ22_LAYER1: one great pool across the middle of the foreground, from the kid to the mutant's
    // boot, and blood up both pillars)
    const pools: [number, number, number][] = [[-0.1, cam.z + 2.9, 1.05], [0.9, cam.z + 3.3, 0.45], [-1.2, cam.z + 2.9, 0.4], [-0.6, cam.z + 3.9, 0.5]];
    c.fx.splats([[-1.77, 1.7, 25.7, Math.PI / 2, 1.6, 1.9], [2.37, 2.0, 25.9, Math.PI / 2, 1.5, 2.4]]);
    if (neck && head) {
      const n = neck.getAbsolutePosition(), h = head.getAbsolutePosition();
      c.fx.stump(h, h.subtract(n).normalize(), 0.1);
      pools.push([h.x, h.z, 0.45]);
    }
    c.fx.pools(pools);
    // the kid at the left, further off than the mutant: on his back, feet towards us, arms out. Dead: quite still,
    // his eyes shut (the clip `lie` lets the eyelids out).
    // (gSEQ22_LAYER1: near the camera at the lower left, at the edge of the blood)
    // (he is small there, 80 pixels of the 320 across, and in the dark: dull browns and greys, only the hair pale)
    // (worked out from the camera: 3.4 m off puts him on row 230 of the 256, 0.98 m left of the axis at column 73;
    // his feet point at the lens)
    c.kid.show().place(1.5, 0, cam.z + 3.0, Math.PI + 0.28, 0.84).pose('lie', 0, 1).night(0.5);       // (a step of 1 s: the clip is in at once. With 0 the blend from `cower` never moved when the demo played through - he lay there cowering, eyes open)
  },
};

export const ALLEY_SHOTS: Shot[] = [chase, caught, legs, surprise, turn, jump, landing, fight, laugh, head, fog];
