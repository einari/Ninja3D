// The city (gSEQ3), the chase up the street (aSEQ3_CHASE), the ninja on the tower (gSEQ7), the leap into
// the clouds (gSEQ11).
import { StandardMaterial, Texture, Vector3 } from '@babylonjs/core';
import { aSEQ11_NINJA } from '../demo/files.ts';
import { clamp, drawOf, mix, pictureOf, smooth } from './progress.ts';
import { type Ctx, type Shot } from './shot.ts';

const V = (x: number, y: number, z: number): Vector3 => new Vector3(x, y, z);

function street(c: Ctx): void {
  c.sets.use('street');
  // a cold moon from behind the ruins, the pink of the neon on the tenement's corner
  // (the sky and the haze of gSEQ3_LAYER3, #071f43; the far towers are painted for 300 m of this fog)
  c.stage.look({ sky: '#082142', fog: 0.0016, fogColor: '#0a2246', key: [0.35, -0.5, 0.8], keyColor: '#8a9cff', keyPower: 1.0,
    rimColor: '#9ab0ff', rimPower: 1.2, ambient: '#4a4c90', ambientPower: 0.8, exposure: 1.15, bloom: 0.45, grain: 0, far: 8000,
    // the people drawn lit against the dark street, as the sprites are
    fill: 1.8 });
  const neon = c.sets.mark('street', 'lamp_neon', [5, 5, -9]);
  c.stage.lamp.position.copyFrom(neon);
  c.stage.lamp.diffuse.set(1, 0.3, 0.6);
  c.stage.lamp.intensity = 1.3 * (0.1 + 0.9 * neonFlicker(c));
  c.stage.lamp.range = 7;
  // the street lamp on its post by the door: white, steady, on the wall, the door and the ground under it
  c.stage.lamp2.position.copyFrom(c.sets.mark('street', 'lamp_street', [1.6, 4.4, -9.4]));
  // (gSEQ3_LAYER1: its light is a dome on the wall, a man's reach wide and to over the door; lilac; the wall
  // beyond it is as dark as the house above)
  c.stage.lamp2.diffuse.set(0.8, 0.7, 1);
  c.stage.lamp2.intensity = 1.2;
  c.stage.lamp2.range = 6.5;
}

/**
 * The Wildhorse sign is a neon sign past its best (gSEQ3_NEON1 is the sign dark, gSEQ3_NEON2 lit). A neon
 * sign is lengths of glass tube in series on a transformer; when one length ages (the gas leaks, an electrode
 * wears) it is that length that fails, not the sign: it drops out, glows a dull ember at its ends, and strikes
 * again in a stutter of short flashes before it holds, while its neighbours burn on and only dip with it.
 * Here the middle length (d-h-o) is the bad one, the last (r-s-e) blinks now and then in sympathy, the first
 * and the frame are steady but for the mains hum. All of it is a function of the demo's time, so a seek
 * shows the same flicker. Returns how much of the sign is lit (for the pink light it throws).
 */
function neonFlicker(c: Ctx): number {
  const t = c.m.time / 1000;
  const rnd = (n: number): number => {
    const x = Math.sin(n * 127.1 + 311.7) * 43758.5453;
    return x - Math.floor(x);
  };
  const hum = 0.94 + 0.06 * rnd(Math.floor(t * 30));
  // The bad length (dho) never holds for long. Every 2.6 s, at a moment of its own, it drops out; it sits dark
  // with only an ember at its electrodes, then tries to strike: a stutter of flashes 1/25 s long, more of them
  // lit as the gas warms, until it holds. Between the failures it buzzes: single dark frames now and then.
  const L = 2.6;
  const k = Math.floor(t / L);
  const u = t - k * L - (0.2 + 0.9 * rnd(k));
  const dark = 0.15 + 0.55 * rnd(k + 9);
  const strike = 0.5 + 0.5 * rnd(k + 17);
  let b = rnd(Math.floor(t * 25) + 3) > 0.93 ? 0.35 : hum;
  if (u >= 0 && u < 0.3 + dark + strike) {
    if (u < 0.08) b = 0.05;                                   // out
    else if (u < 0.12) b = 1;                                 // back for a blink
    else if (u < 0.25) b = 0.05;
    else if (u < 0.3) b = 0.6;
    else if (u < 0.3 + dark) b = 0.07 + 0.03 * rnd(Math.floor(t * 40));          // the ember
    else {
      const w = (u - 0.3 - dark) / strike;                    // striking again, surer as it goes
      b = rnd(k * 7 + Math.floor(u * 25)) < 0.25 + 0.6 * w ? 1 : 0.1;
    }
  }
  // the last length (rse): it sags and swells slowly, and blinks twice every seven seconds or so
  const v = t - Math.floor(t / 7.3) * 7.3 - 4.1;
  const sag = 0.8 + 0.2 * Math.sin(t * 2.1) * Math.sin(t * 0.77);
  const cc = v >= 0 && v < 0.06 ? 0.1 : v >= 0.11 && v < 0.2 ? 0.15 : v >= 0.3 && v < 0.34 ? 0.1 : hum * sag;
  // (the others dip a little when the bad one strikes: they share the transformer)
  const dip = b < 0.5 ? 0.88 : 1;
  // And the whole sign goes: 1996 has two pictures of it, lit (gSEQ3_NEON2) and dark (gSEQ3_NEON1: the tubes a
  // dull red, the board black, the wall round it dimmer), made to be swapped. Every 6 s or so the transformer
  // lets go for a moment, twice, and everything on it is the dark picture.
  const w = t - Math.floor(t / 6.1) * 6.1 - (1.3 + 2.5 * rnd(Math.floor(t / 6.1) + 31));
  const all = (w >= 0 && w < 0.09) || (w >= 0.16 && w < 0.2) || (w >= 0.5 && w < 0.72) ? 0 : 1;
  const parts: Record<string, number> = { a: hum * dip * all, b: b * all, c: cc * dip * all, frame: (0.96 + 0.04 * hum) * dip * all, door: Math.min(1, b + 0.25) * all };
  for (const [name, level] of Object.entries(parts)) {
    // (the set's loader names an unlit material unlit_<its name>, so this is unlit_unlit_neon_a: looked up by
    // the name the set gives it, the sign was never found and never flickered)
    const m = c.stage.scene.materials.find((x) => x.name.endsWith(`neon_${name}`)) as StandardMaterial | undefined;
    // dark glass, dull red, when it is out (as gSEQ3_NEON1 paints it); pink lit
    if (m) m.emissiveColor.set(mix(0.155, 1, level), mix(0.0, 0.07, level), mix(0.0, 0.46, level));
  }
  // the wall round the sign is painted in its light (unlit, as all the painting's tones are): it dims with it
  const lit = (parts.a! + parts.b! + parts.c!) / 3;
  const wall = c.stage.scene.materials.find((x) => x.name.endsWith('pink_wall')) as StandardMaterial | undefined;
  if (wall) wall.emissiveColor.setAll(0.72 + 0.28 * lit);
  return lit;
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
    // gSEQ3_LAYER3 scrolls 94 rows up the picture while the house scrolls 315: the far city turns under the
    // camera by 20 degrees, with nothing tilting (see blender/sets/street.py, overpass)
    c.sets.tiltFar('street', FAR, pos, -0.35 * (1 - eased));
  },
};

const FAR = /ruin_far|ruin_mid|plume|shaft|haze_ground/;

type Key = [number, number, number];

/** Height of the street's ground at set metres (x right, y away): the same function as `ground` in blender/sets/street.py. */
function streetGround(x: number, y: number): number {
  const sm = (a: number, b: number, v: number): number => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); };
  const t = -(x + 0.8) * 0.92 + (y - 6.3) * 0.39;
  return -6.0 * sm(0, 5, t) + 4.6 * Math.exp(-((x + 8.5) ** 2 + (y - 20.5) ** 2) / (2 * 3.4 ** 2)) * sm(3, 7, t);
}

/** A point on a path of [share, x, y] keys (set metres, Blender ground axes), in Babylon's axes with its heading. */
function follow(keys: Key[], s: number): { x: number; y: number; z: number; yaw: number } | undefined {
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
  return { x, y: streetGround(x, y), z: -y, yaw: Math.atan2(x2 - x1, -(y2 - y1)) };
}

/** aSEQ3_CHASE (45 pictures, 7 ticks each): far up the street the kid runs towards us, the mutant after him. */
const chase: Shot = {
  scenes: ['city-chase'],
  update(c) {
    street(c);
    c.stage.motion.motionStrength = 1.8;
    c.stage.shoot(c.sets.mark('street', 'cam_street'), c.sets.mark('street', 'look_street'), 0.96);
    c.sets.tiltFar('street', FAR, c.sets.mark('street', 'cam_street'), 0);
    const pic = Math.max(0, pictureOf(c.frame, 31, 45));
    // (how far into its picture too: counted by pictures alone the two of them moved eight times a second, in jerks)
    const s = clamp((pic + clamp((c.m.aSub + c.frac) / Math.max(1, c.m.aTicksPer))) / 45);
    // Read from the 45 pictures (where the sprites are and how big; set metres, x right, y away): the kid comes
    // down the far ground from the left, a speck (0-10); over the far hill and into the hollow, where the near
    // hill hides him (14-22); his head comes up over the edge of the near hill (23), he is up on it (27) and
    // runs past us to the right (31-41). The mutant shows whole on the far hill (11-15), sinks into the hollow
    // (16-21), comes up over the edge behind the kid (32-36) and after him. The ground hides them, nothing else.
    // Near the camera both are measured on the pictures, one by one (hair and sweater of the kid, the olive of
    // the mutant: where on the screen, how tall): they run across the hill top six metres from the camera, left
    // to right - the kid comes up over the edge at the left (23-26), is across by 39; the mutant comes up behind
    // him (32-33) and is across by 43.
    const P = (pic: number, x: number, y: number): Key => [pic / 45, x, y];
    const kidPath: Key[] = [[0, -31, 80], [0.22, -15, 32], [0.29, -9.5, 22], [0.33, -8, 19], [0.42, -5, 13], P(22.5, -2.2, 8.6), P(24, -0.79, 5.9),
      P(26, -0.74, 5.8), P(27, -0.61, 5.8), P(28, -0.45, 5.8), P(29, -0.19, 5.8), P(30, 0.37, 5.8), P(32, 0.6, 5.8), P(33, 1.15, 5.8), P(35, 1.8, 5.8),
      P(37, 2.7, 5.8), P(39, 4.0, 5.8), P(41, 5.7, 5.8), P(45, 9.0, 5.8)];
    const mutPath: Key[] = [[0.2, -13, 30], [0.28, -10, 24], [0.32, -8.5, 20], [0.47, -5.5, 14], P(31, -3.0, 9.5), P(32.5, -1.8, 7.5), P(34.5, -1.9, 7.5),
      P(35.5, -1.75, 7.5), P(36.5, -1.2, 7.5), P(37.5, -0.6, 7.5), P(38.5, -0.6, 7.2), P(39.5, -0.25, 7.0), P(40.5, 0.35, 7.0), P(41.5, 1.6, 7.0), P(42.5, 2.4, 7.0),
      P(45, 6.0, 7.0)];
    // (round 5: both measured again, picture by picture, by program - the sprites' own colours boxed in the 45
    // pictures against where our joints fall on the screen (/tmp/n3d/proj.mjs). The mutant stood 40 pixels too
    // far left while he came up; 1996 draws him taller and narrower than ours, so he stands 7 m off at 1.75; the kid's leaps are the 0.8 m first measured.)
    const kp = follow(kidPath, s);
    // (the boy is drawn a third bigger than his 1.3 m beside the lamp post and the door)
    // He does not only run: he leaps up over the edge of the hill (pictures 24-29) and goes on in bounds (32-35,
    // 38-): measured on the pictures, the top of his sweater is up to 35 rows (0.8 m) above where it is when he
    // runs on the ground. In the air he is in the clip `hop`.
    const HOPS: [number, number][] = [[24, 0], [25, 0.35], [26, 0.62], [27, 0.8], [28, 0.8], [29, 0.6], [30, 0], [31, 0.05], [32, 0.45], [33, 0.8],
      [34, 0.78], [35, 0.4], [36, 0.03], [37, 0.15], [38, 0.5], [39, 0.6], [40, 0.3]];
    const at = s * 45;
    let up = 0;
    for (let i = 0; i + 1 < HOPS.length; i++) {
      const [p0, h0] = HOPS[i]!, [p1, h1] = HOPS[i + 1]!;
      if (at >= p0 && at < p1) up = mix(h0, h1, (at - p0) / (p1 - p0));
    }
    // (85 rows tall at six metres, half as big again as he is; drawn turned a little towards us as he runs across)
    const near = smooth(0.48, 0.56, s);
    // (picture 23 shows only his hair over the dark mounds in front; he is whole by 26: he comes up from 1.7 m
    // under where our hill has him. And the leaps measured 0.8 m were measured on a boy drawn half as big again:
    // against the pictures he flew 40 rows too high.)
    const sink = -1.7 * (1 - smooth(22.6, 25.6, at));
    // (round 5, by the boxes: 0.3 of the table left him 20 rows low in the leaps of pictures 27, 33 and 39)
    up *= 0.8;
    // (tucked up only in the first leap over the edge; after that he is off the ground in full stride, as drawn.
    // Against the pictures: 110 rows tall, his feet 20 rows over the lamp's pool at the most.)
    const tucked = up > 0.15 && at < 30;
    if (kp) c.kid.show().place(kp.x, kp.y + up + sink, kp.z, kp.yaw - 0.45 * near, mix(1.4, 1.46, near)).pose(tucked ? 'hop' : 'run', c.ticks / 57.1 / (tucked ? 0.6 : 0.42), c.dt);
    // (the sprites of 1996 carry their shadows: a black oval on the ground under each of them)
    if (kp) c.kid.shadow(kp.y);
    const mp = follow(mutPath, s);
    // (pictures 39-41: he lunges, bent double)
    const lunge = at >= 38 && at < 41;
    // (pictures 32-35: he comes up over the edge facing us, chest first, as the kid did - from 1.6 m under where
    // our hill has him - and turns after the kid)
    // (the top of his olive in the pictures: row 178 at picture 32, 154 at 33, 108 at 34, 76 from 35 on - he is
    // hunched as he is in `loom`, that is 0.9 and 0.3 m under the ground at 32 and 33)
    const UNDER: [number, number][] = [[30, 3.6], [32.5, 0.9], [33.5, 0.3], [34.5, 0], [35.5, 0]];
    let under = 0;
    for (let i = 0; i + 1 < UNDER.length; i++) {
      const [p0, h0] = UNDER[i]!, [p1, h1] = UNDER[i + 1]!;
      if (at >= p0 && at < p1) under = mix(h0, h1, (at - p0) / (p1 - p0));
    }
    const rise = 1 - smooth(36.8, 38.2, at);
    const towards = mp ? Math.atan2(-mp.x, -mp.z) : 0;
    // (round 6: where he bounds - pictures 33-37 - his feet are clear of the ground and show; he sat in it to the hips)
    const clear = 0.45 * smooth(32.5, 34, at) * (1 - smooth(37, 38.5, at));
    // (the lunge is drawn from the side, going to the right)
    if (mp) c.mutant.show().place(mp.x, mp.y - under + clear, mp.z, mix(lunge ? 1.15 : mp.yaw - 0.35 * smooth(0.66, 0.72, s), towards, at > 30 ? smooth(0, 0.6, rise) : 0),
      // (pictures 32-37: he comes up and stands hunched, facing us, the arms hanging in front of him - not
      // running with them flung wide)
      // (as big on the screen wherever he stands: he is drawn taller than ours, so further off and bigger)
      mix(1.3, 0.2 * -mp.z, smooth(0.66, 0.74, s)) * (lunge ? 1.18 : 1)).pose(lunge ? 'lunge' : at >= 30 && at < 38 ? 'bound' : 'run', c.ticks / 57.1 / 0.62, c.dt);
    if (mp) c.mutant.shadow(mp.y, 0.8);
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
    c.stage.look({ sky: '#141232', fog: 0.005, fogColor: '#2c2e66', key: [-0.3, -0.5, -0.8], keyColor: '#9a9aff', keyPower: 1.4, rimColor: '#c0c8ff', rimPower: 2.8,
      ambient: '#3a3870', ambientPower: 0.8, bloom: 0.4, grain: 0, 
      // (round 6, counted on gSEQ7_NINJA: his chest is #140828 and the legs #00001c - bluer than the intro's purple)
      cast: [0.4, 0.5, 0.5], castAdd: [0.03, 0.006, 0.03], castWarm: 0.6 });
    const row = drawOf(c.frame, 147)?.y ?? 532;
    // rows of the 800-row picture: the centre of the screen is row + 128; he is 2.09 m from sole to crown
    // his crown is at row 70 of the picture and his soles near row 720: he is drawn long in the leg, and from crown
    // to sash it is 3.9 mm a row, over all 3.2: 3.4 mm a row here; the screen shows 256 rows, its middle at row + 128
    const at = c.sets.mark('tower', 'at_ninja');
    // (and his head is high in the picture at the end)
    // gSEQ7_NINJA, the drawing the picture pans up (800 rows): where the parts of him are in it, and how high
    // they are on ours. Soles at row 700, knees 510, sash 305, the folded arms 215, eyes 140, crown 120: about
    // 3.4 mm a row up to the arms, 5 mm a row over the head (it is drawn small, from below). The screen shows
    // 256 rows from `row`: the camera looks at the middle of what those rows hold and stands off far enough to
    // hold just that. (A straight line from a crown at row 70 ran a second ahead of 1996 all the way up.)
    const MARKS: [number, number][] = [[120, 2.09], [140, 1.95], [215, 1.58], [305, 1.265], [510, 0.56], [700, 0]];
    const high = (r: number): number => {
      if (r <= 120) return 2.09 + (120 - r) * 0.005;
      if (r >= 700) return (700 - r) * 0.0029;
      let k = 0;
      while (r > MARKS[k + 1]![0]) k++;
      const [r0, h0] = MARKS[k]!, [r1, h1] = MARKS[k + 1]!;
      return mix(h0, h1, (r - r0) / (r1 - r0));
    };
    const top = high(row), foot = high(row + 256);
    // (at the end nearer: his arms and shoulders from edge to edge of the picture)
    const seen = (top - foot) * mix(0.8, 1, smooth(180, 360, row + 128));
    const h = at.y + (top + foot) / 2;
    c.ninja.show().place(at.x, at.y, at.z, 0).pose('cross', c.ticks / 57.1 / 2.4, c.dt);
    // from in front of him and round to his left, level: his left shoulder near and big at the right of the
    // picture, the head turned away to the left (aSEQ7_HEAD)
    // (0.5 until sweep 3: beside aSEQ7_HEAD he was turned too far away; his chest is nearly square to us)
    const a = 0.3;
    const d = seen / (2 * Math.tan(0.374 / 2));
    // (he stands left of the middle of the picture: the camera and its aim are a fifth of the view to his left)
    const off = seen * mix(0.02, 0.2, smooth(150, 330, row + 128));        // (at the top he is in the middle)
    const sx = Math.cos(a) * off, sz = -Math.sin(a) * off;
    // How far the camera tilts is read off 1996's own scroll of the backdrop: the kerb in front of the houses is row
    // 576 of gSEQ7_BACK, the screen shows 256 rows of it from its own row, and that is where the kerb is here.
    const back = drawOf(c.frame, 132)?.y ?? 480;
    const kerb = Math.atan2(h - at.y, 109 + d);                       // below the level, from here
    const down = Math.tan(kerb - ((576 - back - 128) / 256) * 0.374) * d;
    c.stage.shoot(V(at.x + Math.sin(a) * d + sx, h + down, at.z + Math.cos(a) * d + sz), V(at.x + sx, h, at.z + sz), 0.374);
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
    c.stage.look({ blur: 0.45, sky: '#0a1448', fog: 0.0, key: [0.0, -1, 0.15], keyColor: '#c0d0ff', keyPower: 2.2, rimColor: '#e0e8ff', rimPower: 3.0,
      ambient: '#3a5ab0', ground: '#0a1030', ambientPower: 0.9, bloom: 0.5, exposure: 1.1, grain: 0,
      // (he is drawn in his full colours against the streaks and the clouds, not as a shadow)
      // (round 6: counted on aSEQ11 the suit is half #000030, half #082060 - he was one bright blue all over, far
      // brighter than the moment before in the alley)
      fill: 1.7, cast: [1.5, 1.5, 1.7], castAdd: [0, 0.03, 0.09], vignette: 0.6 });
    const pic = Math.max(0, pictureOf(c.frame, aSEQ11_NINJA, 30));
    const t = c.ticks / 57.1;
    // 1996: while gSEQ11_MBLURR scrolls (its rows count down) he shoots up through the streaks; then he is
    // out above the cloud sea, slows, turns and begins to fall
    const blur = drawOf(c.frame, 174);
    // (cut where 1996 cuts: the streaks go and the cloud is there from one picture to the next)
    const clouds = drawOf(c.frame, 175);
    const y = clouds ? 8 + 4 * Math.sin(Math.min(1, Math.max(0, t - 5.5) / 4) * Math.PI * 0.5) : Math.min(-26, -100 + t * 14);
    // 1996 plays the 30 pictures like this: 0-2 over and over for 4.3 s (drawn in on himself, shooting up), then
    // 3 to 28 once (he opens his arms, holds them out, begins to flail), then 24-28 over and over (wheeling his
    // left arm right round, pedalling, twice a second). Three clips, each as long as its pictures.
    const into = c.m.aFrame === pic ? clamp((c.m.aSub + c.frac) / Math.max(1, c.m.aTicksPer)) : 0;
    const pin = Math.min(27.99, pic + into);
    c.ninja.show();
    // aSEQ11 is drawn from in FRONT of him and above: he comes up at us. The hilt stands up behind his right
    // shoulder at the LEFT of the picture and the sheath runs down to the right (from behind, as in the intro,
    // it is the other way round); his head is in front of his chest; the legs trail away small below.
    if (t < 4.35) c.ninja.place(0, y, 0, 0).pose('tuck', t / 0.9, c.dt);
    else if (pin < 24) c.ninja.place(0, y, 0, 0).pose('fall', clamp((pin - 3) / 21), c.dt);
    else c.ninja.place(0, y, 0, 0).pose('tumble', (Math.min(28.99, pic + into) - 24.5) / 5, c.dt);
    const turning = clamp((pin - 23) / 4);
    // from in front and a little below, he rising towards the top of the picture
    const chest = c.ninja.bone('chest');
    chest?.computeWorldMatrix(true);
    const at = chest?.getAbsolutePosition().clone() ?? V(0, y + 1.4, 0);
    // from in front and above, close: he is two thirds of the picture tall, left of the middle, coming up at us
    // (aSEQ11: from in front and only a little above - the body hangs long under the shoulders, his feet near the
    // foot of the picture)
    // (and he hangs in the lower left of the picture, his feet out of it)
    // (round 5, boxes.ts: he hung 40 pixels left of the sprite and 35 rows short of it at head and foot)
    c.stage.shoot(at.add(V(0.45, 0.8, 3.0)), at.add(V(0.40 + 0.15 * turning, -0.02, 0)), 0.85);
    // the streaks rush down past him
    const st = c.stage.scene.getMaterialByName('unlit_streaks') as StandardMaterial | null;
    const tex = st?.emissiveTexture as Texture | null;
    if (tex) tex.vOffset = (blur ? blur.y : 0) / 256;
    // (1996 has no white lines: only the soft blue streaks)
    c.fx.speedLines(false, V(0, y, 0), t, 30 * (1 - turning));
    // the mountain of cloud behind him, its peak in the moon, the light fanning down from it (stormsky.ts, `crown`)
    if (clouds) {
      const sky = c.fx.cloudSea.show();
      sky.time = c.m.time / 1000;
      sky.crown = clouds.y;
    }
  },
};

export const CITY_SHOTS: Shot[] = [city, chase, tower, air];
