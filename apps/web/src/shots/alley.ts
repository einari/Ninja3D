// The alley: seven paintings of 1996 are one place seen from different cameras (blender/sets/alley.py).
// Babylon coordinates: the door is at z = -8, the open end at z = +26; actors with yaw 0 face +z.
import { Plane, Quaternion, StandardMaterial, Texture, Vector3 } from '@babylonjs/core';
import {
  aSEQ12_NINJA, aSEQ21_CUT, aSEQ4_CHASE, aSEQ9_NINJA, aSEQ22_NINJA,
} from '../demo/files.ts';
import { animShare, clamp, mix, pictureOf, runShare, smooth } from './progress.ts';
import type { Ctx, Shot } from './shot.ts';

const V = (x: number, y: number, z: number): Vector3 => new Vector3(x, y, z);
const NIGHT = { sky: '#05061a', fog: 0.012, fogColor: '#2a3262', key: [0.35, -0.75, -0.55] as [number, number, number], keyColor: '#9aa8ff', keyPower: 1.5,
  rimColor: '#9ab0ff', rimPower: 2.0, ambient: '#4a5490', ground: '#10101c', ambientPower: 0.95, exposure: 1.1, grain: 0 };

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
    alley(c, { blur: 1.0, fill: 1.2, exposure: 1.35 }, 'chase');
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

/** aSEQ5_MKID (6 pictures in a loop): the mutant holds the kid up by the door. */
const caught: Shot = {
  scenes: ['caught'],
  update(c) {
    alley(c, { keyPower: 1.6, key: [-0.6, -0.6, -0.5], ambientPower: 1.2 });
    const s = animShare(c.m, c.frac);
    // 1996 (aSEQ5_MKID): from behind the mutant's right shoulder, his fist huge in the left foreground, the
    // kid held up at arm's length against the fence, kicking, screaming
    c.mutant.show().place(1.2, 0, -5.6, Math.PI * 0.55).pose('hold', s, c.dt);
    c.kid.show().pose('held', s, c.dt);
    hang(c);
    const kid = c.kid.bone('head');
    kid?.computeWorldMatrix(true);
    const k = kid?.getAbsolutePosition() ?? V(2, 1.8, -5);
    const m = c.mutant.root.position;
    const back = V(m.x - k.x, 0, m.z - k.z).normalize();
    const side = V(-back.z, 0, back.x);
    const from = k.add(back.scale(2.6)).add(side.scale(-1.9)).add(V(0, -0.2, 0));
    c.stage.shoot(from, k.add(V(0, -0.45, 0)).add(side.scale(-0.75)), 0.95);
    // he faces us, as in the pictures
    c.kid.root.rotationQuaternion = Quaternion.RotationYawPitchRoll(Math.atan2(from.x - k.x, from.z - k.z), 0, 0);
  },
};

/** The kid hangs from the mutant's right fist. */
function hang(c: Ctx): void {
  const hand = c.mutant.bone('hand.R');
  if (!hand) return;
  hand.computeWorldMatrix(true);
  const p = hand.getAbsolutePosition();
  c.kid.place(p.x - 0.1, p.y - 1.5, p.z + 0.05, c.mutant.root.rotationQuaternion!.toEulerAngles().y + Math.PI * 0.6);
}

/** aSEQ6_LEGS (16 pictures, 8 ticks): the ninja's legs step into the picture; far off the mutant with the kid. */
const legs: Shot = {
  scenes: ['legs', 'stand'],
  update(c) {
    const standing = c.frame.scene === 'stand';
    alley(c, standing ? { keyPower: 2.0 } : {});
    camera(c, 'legs', 1.0);
    const s = standing ? 1 : runShare(c.m, c.frac);
    const walking = smooth(0, 0.75, s);
    const p = V(mix(1.1, 0.75, walking), 0, mix(4.4, 3.3, walking));
    if (standing) {
      c.ninja.show().place(-0.6, 0, -1.5, Math.PI).pose('raise', c.ticks / 57.1 / 2, c.dt);
      c.mutant.show().place(0.7, 0, -5.0, 0).pose('stance', 0, c.dt);
    } else {
      c.ninja.show().place(p.x, 0, p.z, Math.PI);
      if (s < 0.8) c.ninja.pose('walk', s * 2.24 / 1.3, c.dt);
      else c.ninja.pose('stand', (s - 0.8) * 2, c.dt);
      c.mutant.show().place(0.7, 0, -5.0, 0.3).pose('hold', s * 4, c.dt);
      c.kid.show().pose('held', s * 4, c.dt);
      hang(c);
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
    c.mutant.show().place(0.7, 0, -5.0, 0.3).pose('surprise', s, c.dt);
    faceCam(c, 1.5, 1.35, 0.5, 0.05);
  },
};

/** A camera in front of the mutant's face, `d` metres off, `side` radians round from straight on. */
function faceCam(c: Ctx, d: number, side: number, fov: number, up = 0.1): Vector3 {
  const head = c.mutant.bone('head');
  head?.computeWorldMatrix(true);
  const h = head?.getAbsolutePosition().clone() ?? V(0.7, 2, -5);
  const yaw = c.mutant.root.rotationQuaternion!.toEulerAngles().y + side;
  c.stage.shoot(V(h.x + Math.sin(yaw) * d, h.y + up, h.z + Math.cos(yaw) * d), h, fov);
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
    c.mutant.show().place(0.9, 0, -6.6, 0.3).pose('turn', s, c.dt);
    c.kid.show().pose('held', s * 3, c.dt);
    hang(c);
  },
};

/** The ninja seen from the door, with the open end and the city behind him: aSEQ9 (jump), aSEQ12 (landing), aSEQ22 (into the fog). */
function endView(c: Ctx, fogAlpha: number): void {
  alley(c, { fog: 0.008 + fogAlpha * 0.012, fogColor: '#4a5490', sky: '#0a0e2a' });
  camera(c, 'end', 0.72);
}

/** Where people stand at the open end of the alley, 3 m in front of the camera of the paintings */
const AT_END = 25.0;

const jump: Shot = {
  scenes: ['jump'],
  update(c) {
    endView(c, 0.3);
    const crouching = c.m.aWrap === 4;
    const pic = pictureOf(c.frame, aSEQ9_NINJA, 18);
    const at = V(0.3, 0, AT_END + 3.5);
    camera(c, 'end', 0.72, V(0, -0.2, 0));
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
    const s = clamp((pic + c.frac * 0.5) / 34);
    c.ninja.show().place(0.3, 0, AT_END + 0.2, Math.PI).pose('land', s, c.dt);
    // the 14-step shake table of 1996 moves the picture by up to 10 rows: here it moves the camera
    const d = c.frame.draws.find((x) => x.op === 'layer' && x.pic >= aSEQ12_NINJA && x.pic < aSEQ12_NINJA + 35);
    const rows = d ? d.y - 20 : 0;
    camera(c, 'end', 0.72, V(0, -0.3 + rows * 0.012, 0));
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
        alley(c);
        c.mutant.pose('stance', s * 2, c.dt);
        c.ninja.pose('guard', s * 2, c.dt);
        c.stage.shoot(V(-0.9, 1.0, 0.6), V(0.6, 1.9, -4.2), 0.75);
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
        if (scene === 'mutant-up') faceCam(c, 2.0, 0.0, 0.72, -0.35);
        else faceCam(c, 1.3, 0.0, 0.55, -0.2);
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
        const close = scene !== 'ninja-up';
        const t = V(at.x, at.y + (close ? 1.75 : 1.5), at.z + step);
        c.stage.shoot(V(t.x - 0.25, t.y - (close ? 0.25 : 0.35), t.z + (close ? 1.9 : 2.1)), t, close ? 0.62 : 0.72);
        break;
      }
      case 'attack': {
        // gSEQ18_ATTACK over gSEQ11_MBLURR: he draws the sword, the blue streaks rushing past behind him
        c.sets.use('sky');
        c.stage.look({ ...blue, fog: 0, grain: 0, keyPower: 2.0 });
        c.mutant.show(false);
        const at = c.sets.mark('sky', 'at_rise');
        c.ninja.place(at.x, at.y, at.z, 0).pose('draw', s, c.dt);
        c.stage.shoot(V(at.x + 0.4, at.y + 1.3, at.z + 2.6), V(at.x, at.y + 1.55, at.z), 0.75);
        const st = c.stage.scene.getMaterialByName('streaks') as StandardMaterial | null;
        const tex = st?.emissiveTexture as Texture | null;
        const blur = c.frame.draws.find((d) => d.pic === 174);
        if (tex) tex.vOffset = (blur ? blur.y : 0) / 256;
        break;
      }
      case 'flash':
      case 'slash': {
        // 1996 shows only the white arc on black: the alley goes dark, the ninja is a rim of light
        alley(c, { ...blue, sky: '#000004', fog: 0.06, keyPower: 0.25, ambientPower: 0.05, rimPower: 5, exposure: 0.7 });
        c.stage.lamp.intensity = 0;
        c.mutant.show(false);
        c.ninja.pose('slash', s, c.dt);
        c.stage.shoot(V(ninjaAt.x + 0.5, 1.4, ninjaAt.z - 3.4), V(ninjaAt.x, 1.2, ninjaAt.z), 0.8);
        // the white arc of aSEQ19: drawn across the picture as the blade comes down
        const sl = c.fx.slash;
        sl.position.set(ninjaAt.x, 1.25, ninjaAt.z - 0.7);
        sl.rotation.set(0, Math.PI, -0.6);
        sl.scaling.setAll(1.3);
        c.fx.slashAt(smooth(0.25, 0.5, s), smooth(0.55, 0.95, s));
        break;
      }
    }
  },
};

/** aSEQ21_LAUGH (by the fence), aSEQ21_CUT: he laughs; the cut goes through him; he falls. */
const laugh: Shot = {
  scenes: ['laugh', 'cut'],
  update(c) {
    alley(c, { keyPower: 1.9 });
    const cutting = c.frame.scene === 'cut';
    const at = V(2.6, 0, -5.6);
    c.mutant.show().place(at.x, 0, at.z, 0.1);
    if (!cutting) {
      c.mutant.pose('laugh', animShare(c.m, c.frac), c.dt);
      faceCam(c, 2.6, -0.35, 0.75, -0.4);
      return;
    }
    const pic = Math.max(0, pictureOf(c.frame, aSEQ21_CUT, 11));
    const s = clamp((pic + c.frac) / 11);
    // 1996, eleven pictures: he stands; a thin red line is drawn across him, from his left arm over the
    // chest to his right arm (pictures 1-8); blood bursts out along it (9-10) and his arms drop with
    // the gauntlets. Here: the same line, along a plane through his upper arms and chest; at the burst
    // the part above the plane (head, shoulders, arms) slides off forward and down.
    c.mutant.pose('cut', s, c.dt);
    c.stage.shoot(V(at.x - 0.55, 1.35, at.z + 2.5), V(at.x - 0.05, 1.72, at.z), 0.9);
    const chest = c.mutant.bone('chest');
    chest?.computeWorldMatrix(true);
    const centre = chest?.getAbsolutePosition().clone() ?? at.add(V(0, 1.6, 0));
    centre.y -= 0.05;
    // the plane: tilted, higher at his left (screen right from the front), facing up
    const yaw = 0.1;
    const across = V(Math.cos(yaw), 0, -Math.sin(yaw));             // his right to left
    const fwd = V(Math.sin(yaw), 0, Math.cos(yaw));                 // where he faces
    const normal = V(0, 1, 0).add(across.scale(-0.28)).normalize();
    const plane = Plane.FromPositionAndNormal(centre, normal);
    // the line: the front half of an ellipse round his upper arms and chest, in the plane
    const up = Vector3.Cross(across, normal).normalize();               // in the plane, towards the front
    const path: Vector3[] = [];
    for (let i = 0; i <= 32; i++) {
      const a = Math.PI * (i / 32);
      path.push(centre.add(across.scale(0.78 * Math.cos(a))).add(up.scale(-0.42 * Math.sin(a))).add(fwd.scale(0.06)));
    }
    if (up.dot(fwd) < 0) for (const p of path) p.addInPlace(fwd.scale(0));
    const drawn = smooth(0.08, 0.75, s);
    c.fx.cutLine(path.reverse(), drawn, 0.014);
    const off = smooth(0.8, 1.0, s);
    if (off > 0) {
      // the two halves
      c.mutant.slice(plane, -1);
      const top = c.mutantTop.show().place(at.x, 0, at.z, 0.1).pose('cut', s, c.dt).slice(plane, 1);
      top.root.position.addInPlace(fwd.scale(0.35 * off)).addInPlace(V(0, -0.5 * off * off, 0));
      top.root.addRotation(0.5 * off * off, 0, 0);
      c.fx.bloodFrom(centre.add(fwd.scale(0.1)), 700, 0.4);
    } else {
      c.mutant.slice(null);
      c.mutantTop.show(false);
      c.fx.bloodFrom(centre.add(fwd.scale(0.1)), drawn > 0.7 ? 160 : 0, 0.35);
    }
  },
};

/** gSEQ21_HEAD: the head, screaming, drifting across a dark blue ground. */
const head: Shot = {
  scenes: ['head'],
  update(c) {
    // gSEQ21_HEAD: his head alone, cut off at the neck, mouth open in a scream, drifting through the dark
    // blue, blood running from the neck. Here: the mutant sliced at the neck, only the head shown, tumbling.
    c.sets.use('sky');
    c.stage.look({ sky: '#00001a', fog: 0, key: [0.6, -0.4, -0.7], keyColor: '#e0e4ff', keyPower: 2.2, rimColor: '#8090ff', rimPower: 2.5,
      ambient: '#3a3a80', ambientPower: 0.9, grain: 0 });
    const at = V(-200, 0, 0);
    const drift = clamp(c.ticks / (80 * 3));
    c.mutant.show().place(at.x, at.y, at.z, 0.2).pose('roar', 0.9, c.dt);
    const head = c.mutant.bone('head');
    const neck = c.mutant.bone('neck');
    head?.computeWorldMatrix(true);
    neck?.computeWorldMatrix(true);
    const h = head?.getAbsolutePosition().clone() ?? at.add(V(0, 2, 0));
    const n = neck?.getAbsolutePosition().clone() ?? h.add(V(0, -0.15, 0));
    const cutAt = Vector3.Lerp(n, h, 0.35);
    // the neck, and a box round the head so the shoulders and the vest's collar stay behind
    const up = h.subtract(n).normalize();
    const across = Vector3.Cross(up, V(0, 0, 1)).normalize();
    const fwd = Vector3.Cross(across, up).normalize();
    const mid = h.add(up.scale(0.12));
    c.mutant.slice(Plane.FromPositionAndNormal(cutAt, up), 1, [
      Plane.FromPositionAndNormal(mid.add(across.scale(-0.2)), across), Plane.FromPositionAndNormal(mid.add(across.scale(0.2)), across.scale(-1)),
      Plane.FromPositionAndNormal(mid.add(fwd.scale(-0.22)), fwd), Plane.FromPositionAndNormal(mid.add(fwd.scale(0.22)), fwd.scale(-1)),
    ]);
    // it drifts up and to the right across the picture, as in 1996: the camera drifts the other way
    // the clip planes were made before the drift moved him: aim at where the head was
    c.mutant.root.position.subtractInPlace(V(drift * 0.4, drift * 0.3, 0));
    c.mutant.root.rotationQuaternion = Quaternion.RotationYawPitchRoll(0.2, 0, 0);
    c.stage.shoot(mid.add(V(0.95 - drift * 0.3, -0.05 - drift * 0.2, 0.35)), mid.add(V(0.12, 0, 0)), 0.7);
    c.fx.bloodFrom(cutAt, 300, 0.06);
  },
};

/** aSEQ22_NINJA (27 pictures) on gSEQ22_BACK: he walks away into the fog, past what is left. */
const fog: Shot = {
  scenes: ['fog'],
  update(c) {
    endView(c, 0.8);
    camera(c, 'end', 0.95, V(0, 0.5, 1.2));
    const pic = Math.max(0, pictureOf(c.frame, aSEQ22_NINJA, 27));
    const s = clamp((pic + c.frac) / 27);
    const walk = c.ticks / 57.1;
    const p = V(0.1, 0, mix(AT_END - 1.2, AT_END + 14, clamp(walk / 14)));
    c.ninja.show().place(p.x, 0, p.z, 0).pose('walk', walk / 1.3, c.dt);
    c.mutant.show().place(1.3, 0, AT_END - 2.6, 0.9).pose('dead', 0, c.dt);
    c.kid.show().place(-1.2, 0, AT_END - 2.2, -0.8).pose('lie', walk / 2, c.dt);
    void s;
  },
};

export const ALLEY_SHOTS: Shot[] = [chase, caught, legs, surprise, turn, jump, landing, fight, laugh, head, fog];
