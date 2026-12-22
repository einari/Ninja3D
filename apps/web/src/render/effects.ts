import {
  DynamicTexture,
  Color3,
  Color4,
  Mesh,
  MeshBuilder,
  ParticleSystem,
  Quaternion,
  RawTexture,
  Scene,
  ShaderMaterial,
  StandardMaterial,
  Texture,
  TransformNode,
  Vector3,
  Vector4,
  VertexData,
} from '@babylonjs/core';
import { Cuts } from './cuts.ts';
import type { Ctx } from '../shots/shot.ts';
import { FogBank } from './fogbank.ts';
import { Moonlight } from './moonlight.ts';
import { Water } from './water.ts';
import { StormSky } from './stormsky.ts';

// The smear of a blade swung past the camera (aSEQ19), drawn as 1996 drew it: a crescent on black, in the
// picture's own 320 x 200 measure. arc: centre x, y, radius, greatest width. ang: the angle of its tail and of
// its head (radians, y down), and its heat (0 a navy glint, 1 white with a pale blue rim).
const SWIPE_VS = `
precision highp float;
attribute vec3 position;
attribute vec2 uv;
uniform mat4 worldViewProjection;
varying vec2 vUv;
void main() { vUv = uv; gl_Position = worldViewProjection * vec4(position, 1.0); }`;

const SWIPE_FS = `
precision highp float;
uniform vec4 arc;
uniform vec4 ang;
varying vec2 vUv;
void main() {
  vec2 p = vec2(vUv.x * 320.0, (1.0 - vUv.y) * 200.0);
  vec2 q = p - arc.xy;
  float a = atan(q.y, q.x);
  float span = ang.y - ang.x;
  // (the angle, brought to within half a turn of the middle of the arc)
  float mid = 0.5 * (ang.x + ang.y);
  a = mid + mod(a - mid + 3.14159265, 6.2831853) - 3.14159265;
  float u = (a - ang.x) / span;                     // 0 at the tail, 1 at the head
  // a crescent: nothing at the tail, widest two thirds of the way to the head, a point at the head
  float shape = pow(clamp(u, 0.0, 1.0), 0.8) * pow(clamp(1.0 - u, 0.0, 1.0), 0.45) * 1.9;
  float wide = arc.w * shape;
  float d = arc.z - length(q);                      // inwards from the edge the tip of the blade draws
  // the blur of its speed: sharp at the outer edge and the head, melting away inwards and towards the tail
  float soft = 1.2 + 0.25 * wide;
  float body = smoothstep(-1.0, 1.0, d) * (1.0 - smoothstep(wide - soft, wide + 0.5, d));
  body *= step(0.0, u) * step(u, 1.0) * step(0.2, wide);
  // white inside, a pale blue rim towards where it came from, navy where it is thin and cold
  float core = smoothstep(0.25, 0.6, 1.0 - d / max(wide, 0.001)) * smoothstep(0.12, 0.35, u);
  vec3 navy = vec3(0.0, 0.03, 0.2), pale = vec3(0.12, 0.2, 0.62), white = vec3(1.0);
  vec3 col = mix(navy, pale, smoothstep(0.0, 0.5, ang.z));
  col = mix(col, white, core * smoothstep(0.45, 0.9, ang.z));
  gl_FragColor = vec4(col, body);
}`;

const RUSH_FS = `
precision highp float;
uniform vec4 clock;                       // seconds, speed, 0: out from the middle / 1: straight down, how much of it (1 all)
varying vec2 vUv;
vec3 scr(float r, float g, float b) { return pow(vec3(r, g, b) / 255.0, vec3(2.2)); }
float h2(vec2 n) { return fract(sin(dot(n, vec2(127.1, 311.7))) * 43758.5453); }
// smooth noise on a grid that closes on itself after n cells across
float sn(vec2 p, float n) {
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  float x0 = mod(i.x, n), x1 = mod(i.x + 1.0, n);
  return mix(mix(h2(vec2(x0, i.y)), h2(vec2(x1, i.y)), f.x), mix(h2(vec2(x0, i.y + 1.0)), h2(vec2(x1, i.y + 1.0)), f.x), f.y);
}
// what a long exposure makes of things that fly past: thin across their way, drawn out along it. 'along' in lengths
float smears(float across, float along, float n, float t, float seed) {
  float s = 0.0, w = 0.0;
  for (int i = 0; i < 4; i++) {
    float k = n * pow(2.0, float(i)), a = pow(0.72, float(i));
    // (the finer they are the faster and the longer)
    s += a * sn(vec2(across * k, along * (1.0 - 0.13 * float(i)) + t * (1.0 + 0.22 * float(i)) + seed * 17.0 + float(i) * 5.3), k);
    w += a;
  }
  return s / w;
}
void main() {
  float t = clock.x * clock.y;
  if (clock.z > 0.5) {
    // gSEQ11_MBLURR: six close soft blues, #001b4b to #1f3777, in long upright smears that run down past him
    float a = smears(vUv.x, vUv.y * 0.75, 14.0, t * 2.2, 1.0);
    float b = smears(vUv.x + 0.31, vUv.y * 0.5, 40.0, t * 3.4, 2.0);
    float wide = sn(vec2(vUv.x * 5.0, vUv.y * 0.3 + t * 1.1), 64.0);
    float k = clamp((a * 0.50 + b * 0.32 + wide * 0.18 - 0.5) * 2.7 + 0.5, 0.0, 1.0);
    vec3 c = mix(scr(0.0, 24.0, 70.0), scr(15.0, 39.0, 99.0), smoothstep(0.0, 0.5, k));
    c = mix(c, scr(34.0, 60.0, 126.0), smoothstep(0.5, 1.0, k));
    // (as it goes, it goes in streaks: the thin places first)
    // (by their own soft, very long noise: by k they broke up into dots)
    float thin = 0.6 * sn(vec2(vUv.x * 9.0, vUv.y * 0.35 + t * 0.9), 64.0) + 0.4 * sn(vec2(vUv.x * 31.0 + 7.0, vUv.y * 0.25 + t * 1.3), 64.0);
    float gone = smoothstep(clock.w * 1.8 - 0.8, clock.w * 1.8, thin);
    gl_FragColor = vec4(c, clock.w >= 1.0 ? 1.0 : 1.0 - gone);
    return;
  }
  // aSEQ14, aSEQ16: he comes so fast that the place is smeared out from the point he comes from: flat blue #08287d,
  // dark #001c65, the brighter #10309e of what was lit, a tenth of it (counted on the screen of 1996)
  vec2 q = (vUv - vec2(0.5, 0.62)) * vec2(1.3333, 1.0) * 2.0;
  float ang = atan(q.y, q.x) / 6.2831853 + 0.5, r = length(q);
  float run = -log(r + 0.12) * 0.62;                       // the same thing further out is longer and faster
  // (he runs at us and the lens draws back before him: what we pass comes in at the edges and closes behind him, INTO that
  // point. Round 22: it streamed out of it, and he seemed to run backwards)
  float a = smears(ang, run, 18.0, -t * 1.9, 3.0);
  float b = smears(ang, run * 0.8, 46.0, -t * 2.7, 4.0);
  float k = clamp((a * 0.62 + b * 0.38 - 0.5) * 3.2 + 0.5, 0.0, 1.0);
  float open = smoothstep(0.15, 1.2, r);
  vec3 c = mix(scr(9.0, 41.0, 124.0), scr(0.0, 28.0, 101.0), smoothstep(0.45, 0.0, k) * (0.4 + 0.6 * open));
  c = mix(c, scr(24.0, 56.0, 178.0), smoothstep(0.62, 1.0, k) * open);
  gl_FragColor = vec4(c, 1.0);
}`;

/** A flat, self-lit material for backdrops and effects. */
export function flat(scene: Scene, name: string, tex?: Texture, color = '#ffffff', alpha = 1): StandardMaterial {
  const m = new StandardMaterial(name, scene);
  m.disableLighting = true;
  m.emissiveColor = Color3.FromHexString(color);
  if (tex) {
    m.emissiveTexture = tex;
    m.opacityTexture = tex;
    m.diffuseTexture = tex;
  }
  m.alpha = alpha;
  m.backFaceCulling = false;
  m.fogEnabled = false;
  return m;
}

interface WallBlood {
  /** The part of gSEQ22_LAYER1 it is read off, at four times its size: left, top, right, bottom */
  box: [number, number, number, number];
  at: [number, number]; along: [number, number]; out: [number, number]; wide: number;
  line: [number, number][];
  shapes: [string, [number, number][]][];
  drops: [string, number, number, number][];
}
/** The reds counted on the walls of gSEQ22_LAYER1: #430000 over #2b0000 at the left, #3b0000 at the right */
const RED_LIT = '#430000', RED_MID = '#3b0000', RED_DARK = '#2b0000';
const WALL_BLOOD: WallBlood[] = [
  { // the pillar over the kid: burst just above the ledge, run down over its foot
    box: [58, 236, 262, 712], at: [-2.75, -4.036], along: [0, -1], out: [1, 0], wide: 0.80,
    line: [[2.22, 0], [1.36, 0], [1.08, 0.18], [0.45, 0.18]],
    shapes: [
      [RED_DARK, [[75, 455], [100, 448], [103, 430], [130, 432], [150, 418], [165, 430], [205, 425], [230, 410], [222, 425], [190, 440], [172, 470], [175, 500], [190, 515], [176, 520], [175, 555], [168, 530], [155, 530], [155, 705], [149, 705], [149, 530], [140, 570], [128, 570], [130, 525], [110, 510], [75, 480], [100, 478]]],
      [RED_LIT, [[178, 350], [195, 347], [199, 412], [230, 410], [205, 434], [176, 446], [158, 470], [140, 462], [128, 440], [178, 432]]],
      [RED_LIT, [[160, 488], [205, 520], [206, 680], [198, 684], [192, 678], [189, 530], [168, 512]]],
      [RED_LIT, [[253, 289], [256, 292], [240, 330], [236, 328]]],
    ],
    drops: [[RED_LIT, 231, 273, 5], [RED_LIT, 212, 320, 7], [RED_LIT, 212, 376, 5], [RED_LIT, 101, 402, 6], [RED_LIT, 238, 243, 3], [RED_LIT, 178, 305, 3], [RED_LIT, 136, 372, 3], [RED_LIT, 218, 392, 4]],
  },
  { // the wall at the right, high up
    box: [1188, 2, 1272, 268], at: [-2.05, -8.0], along: [1, 0], out: [0, 1], wide: 0.56, line: [[2.72, 0], [1.78, 0]],
    shapes: [
      [RED_MID, [[1212, 30], [1225, 28], [1222, 60], [1245, 70], [1245, 25], [1252, 20], [1255, 80], [1258, 8], [1263, 8], [1263, 170], [1257, 170], [1257, 95], [1250, 110], [1248, 145], [1232, 150], [1231, 258], [1225, 258], [1225, 150], [1208, 135], [1210, 100], [1203, 65]]],
      [RED_DARK, [[1226, 150], [1231, 150], [1231, 205], [1226, 205]]],
    ],
    drops: [[RED_MID, 1207, 200, 5], [RED_MID, 1195, 108, 4], [RED_MID, 1262, 150, 4]],
  },
  { // and lower down: one long run, over the ledge and down to the drain
    box: [1082, 376, 1228, 770], at: [-2.62, -8.0], along: [1, 0], out: [0, 1], wide: 1.0,
    line: [[1.58, 0], [1.28, 0], [1.05, 0.28], [0.47, 0.29], [0.40, 0.42], [0.12, 0.45]],
    shapes: [
      [RED_MID, [[1135, 455], [1155, 440], [1151, 405], [1158, 440], [1175, 445], [1175, 500], [1166, 540], [1160, 600], [1155, 620], [1155, 752], [1171, 755], [1170, 763], [1135, 763], [1145, 750], [1145, 620], [1140, 610], [1155, 540], [1150, 470]]],
      [RED_DARK, [[1146, 622], [1154, 622], [1154, 750], [1146, 750]]],
    ],
    drops: [[RED_MID, 1208, 448, 13], [RED_MID, 1130, 420, 7], [RED_MID, 1168, 395, 6], [RED_MID, 1095, 490, 6], [RED_MID, 1095, 400, 5], [RED_MID, 1147, 510, 4], [RED_MID, 1120, 452, 4], [RED_MID, 1215, 622, 3]],
  },
];

/**
 * Things that are not people and not places: painted skies and fog from the pictures of 1996, speed
 * lines, the white arc of the slash, blood. Shots switch them on; `reset()` at every cut switches all off.
 */
export class Effects {
  readonly root: TransformNode;
  private readonly lines: Mesh[] = [];
  readonly slash: Mesh;
  /** The bank of fog at the alley's open end (render/fogbank.ts) */
  readonly fogBank: FogBank;
  /** The storm clouds over the wasteland (render/stormsky.ts), made when first shown */
  private stormSky?: StormSky;
  get storm(): StormSky {
    return (this.stormSky ??= new StormSky(this.scene));
  }
  /** The low moon behind the city: rays, the towers' shadows on the plain (render/moonlight.ts) */
  private moonBehind?: Moonlight;
  get moonlight(): Moonlight {
    return (this.moonBehind ??= new Moonlight(this.scene));
  }
  /** The cloud sea he rises out of (gSEQ11_CLOUDS): the same clouds, seen from above, a beam of moonlight on them */
  private seaSky?: StormSky;
  /** The cuts through the mutant (render/cuts.ts), made when first asked for */
  get cuts(): Cuts {
    return (this.cutPane ??= new Cuts(this.scene));
  }
  private cutPane?: Cuts;

  get cloudSea(): StormSky {
    if (!this.seaSky) {
      const s = (this.seaSky = new StormSky(this.scene));
      s.base = -60;
      s.top = 0;
      s.scale = 0.06;
      s.cover = 0.78;
      s.far = 1500;
      s.shaftDir.set(0.0, 1, 0.12).normalize();
      s.moon.set(0.3, 0.36, 0.7);
      s.shade.set(0.03, 0.05, 0.22);
      s.haze.set(0.04, 0.06, 0.24);
      s.cover = 0.7;
      s.beam = [0, -70, 22];
    }
    return this.seaSky;
  }
  /** A sword blade alone, lit white (aSEQ19: the blade whipping past the camera in the dark) */
  readonly blade: Mesh;
  readonly blood: ParticleSystem;
  /** The blood's emitter */
  readonly bleed: TransformNode;
  private bloodOn = false;
  private boxStart: ParticleSystem['startPositionFunction'] = null;

  constructor(readonly scene: Scene, readonly g: Uint8Array) {
    this.root = new TransformNode('effects', scene);
    this.water = new Water(scene, this.root);
    // speed lines: long thin strips, rushing past
    const lm = flat(scene, 'speedline', undefined, '#b8c8ff', 0.55);
    lm.alphaMode = 1;
    for (let i = 0; i < 60; i++) {
      const l = MeshBuilder.CreatePlane(`line${i}`, { width: 0.05, height: 1 }, scene);
      l.material = lm;
      l.parent = this.root;
      l.billboardMode = Mesh.BILLBOARDMODE_Y;
      l.setEnabled(false);
      this.lines.push(l);
    }
    // the slash: a crescent ribbon, revealed along its length
    this.slash = this.crescent();
    this.fogBank = new FogBank(scene);
    this.blade = this.makeBlade();
    // blood
    this.bleed = new TransformNode('bleed', scene);
    const ps = (this.blood = new ParticleSystem('blood', 3000, scene));
    ps.particleTexture = this.dot();
    ps.emitter = this.bleed as unknown as Vector3;
    ps.minEmitBox = new Vector3(-0.05, -0.05, -0.05);
    ps.maxEmitBox = new Vector3(0.05, 0.05, 0.05);
    ps.color1 = new Color4(0.75, 0.02, 0.04, 1);
    ps.color2 = new Color4(0.4, 0.0, 0.02, 1);
    ps.colorDead = new Color4(0.2, 0, 0, 0);
    ps.minSize = 0.006;
    ps.maxSize = 0.02;
    ps.minLifeTime = 0.25;
    ps.maxLifeTime = 0.6;
    ps.emitRate = 0;
    ps.gravity = new Vector3(0, -9.8, 0);
    ps.direction1 = new Vector3(-1.5, 2.5, 1.2);
    ps.direction2 = new Vector3(1.5, 4, 2.5);
    ps.minEmitPower = 1;
    ps.maxEmitPower = 3;
    ps.blendMode = ParticleSystem.BLENDMODE_STANDARD;
    // drops drawn as streaks along their flight, as the spurts of 1996 are drawn
    ps.billboardMode = ParticleSystem.BILLBOARDMODE_STRETCHED;
    this.boxStart = ps.startPositionFunction;
    ps.start();
  }

  private dot(): Texture {
    const size = 32;
    const data = new Uint8Array(size * size * 4);
    for (let y = 0; y < size; y++) {
      for (let x = 0; x < size; x++) {
        const d = Math.hypot(x - 15.5, y - 15.5) / 15.5;
        const k = (y * size + x) * 4;
        data[k] = data[k + 1] = data[k + 2] = 255;
        data[k + 3] = d < 0.8 ? 255 : Math.max(0, Math.min(255, (1 - d) * 1275));
      }
    }
    return RawTexture.CreateRGBATexture(data, size, size, this.scene, false, false, Texture.TRILINEAR_SAMPLINGMODE);
  }

  /** A crescent in the xy plane, 1 unit wide: the white arc of the slash (aSEQ19). */
  private crescent(): Mesh {
    const n = 48;
    const pos: number[] = [];
    const idx: number[] = [];
    const uv: number[] = [];
    for (let i = 0; i <= n; i++) {
      const t = i / n;
      const a = Math.PI * (0.1 + 0.8 * t);
      const w = Math.sin(Math.PI * t) ** 0.7 * 0.12;
      const r0 = 1;
      const r1 = 1 - w;
      pos.push(Math.cos(a) * r0, Math.sin(a) * r0, 0, Math.cos(a) * r1, Math.sin(a) * r1, 0);
      uv.push(t, 0, t, 1);
      if (i < n) {
        const k = i * 2;
        idx.push(k, k + 1, k + 2, k + 1, k + 3, k + 2);
      }
    }
    const mesh = new Mesh('slash', this.scene);
    const vd = new VertexData();
    vd.positions = pos;
    vd.indices = idx;
    vd.uvs = uv;
    vd.applyToMesh(mesh, true);
    const m = flat(this.scene, 'slash', undefined, '#ffffff');
    m.emissiveColor = new Color3(1.6, 1.7, 2.0);
    mesh.material = m;
    mesh.setEnabled(false);
    return mesh;
  }

  /**
   * A katana blade along +x from the origin (the hilt end), 1 unit long, its edge towards +y, slightly
   * curved; white, the back a cold blue as the edges of the smears of aSEQ19.
   */
  private makeBlade(): Mesh {
    const n = 24;
    const pos: number[] = [];
    const col: number[] = [];
    const idx: number[] = [];
    for (let i = 0; i <= n; i++) {
      const t = i / n;
      const x = t;
      const bend = 0.04 * t * t;
      const w = 0.03 * (1 - 0.55 * t ** 3) * (t > 0.94 ? (1 - t) / 0.06 : 1);
      // back, edge
      pos.push(x, bend - w * 0.4, 0, x, bend + w * 0.6, 0);
      col.push(0.35, 0.5, 1.0, 1, 1, 1, 1, 1);
      if (i < n) idx.push(i * 2, i * 2 + 2, i * 2 + 1, i * 2 + 1, i * 2 + 2, i * 2 + 3);
    }
    const mesh = new Mesh('blade', this.scene);
    const vd = new VertexData();
    vd.positions = pos;
    vd.colors = col;
    vd.indices = idx;
    vd.applyToMesh(mesh);
    const m = flat(this.scene, 'blade', undefined, '#ffffff');
    m.backFaceCulling = false;
    m.emissiveColor = new Color3(1.3, 1.35, 1.5);
    mesh.material = m;
    mesh.useVertexColors = true;
    mesh.setEnabled(false);
    return mesh;
  }

  /**
   * The smear a fast blade leaves (aSEQ19, drawn as MotionBlurr trails in 1996): the fan the blade swept
   * between angles `from` and `to` (radians about z, the blade along +x, `length` long), its inner `inner`
   * share left out.
   * The newest edge is white, the oldest a cold blue fading out. Placed like the blade (same parent space).
   */
  swipe(on: boolean, centre: [number, number] = [0, 0], radius = 1, tail = 0, head = 0, width = 10, heat = 1): void {
    if (!this.swipeMesh) {
      if (!on) return;
      const m = MeshBuilder.CreatePlane('swipe', { size: 1 }, this.scene);
      const mat = new ShaderMaterial('swipe', this.scene, { vertexSource: SWIPE_VS, fragmentSource: SWIPE_FS }, {
        attributes: ['position', 'uv'], uniforms: ['worldViewProjection', 'arc', 'ang'], needAlphaBlending: true });
      mat.backFaceCulling = false;
      mat.disableDepthWrite = true;
      mat.metadata = { noGlow: true };
      m.material = mat;
      m.isPickable = false;
      m.renderingGroupId = 1;
      m.alwaysSelectAsActiveMesh = true;
      this.swipeMesh = m;
    }
    const m = this.swipeMesh;
    m.setEnabled(on);
    if (!on) return;
    this.pane(m, 1);
    const mat = m.material as ShaderMaterial;
    mat.setVector4('arc', new Vector4(centre[0], centre[1], radius, width));
    mat.setVector4('ang', new Vector4(tail, head, heat, 0));
  }
  private swipeMesh?: Mesh;

  /** Put a 1 x 1 plane over the whole picture, `dist` metres in front of the camera. */
  private pane(m: Mesh, dist: number): void {
    const cam = this.scene.activeCamera;
    if (!cam) return;
    const h = 2 * Math.tan(cam.fov / 2) * dist, w = h * this.scene.getEngine().getAspectRatio(cam);
    // (placed by the view itself: the camera of the shots is aimed by its view matrix, a child of it does not
    // follow)
    const inv = cam.getViewMatrix(true).clone().invert();
    const rot = m.rotationQuaternion ?? (m.rotationQuaternion = new Quaternion());
    const at = new Vector3();
    inv.decompose(undefined, rot, at);
    m.position.copyFrom(at).addInPlace(Vector3.TransformNormal(new Vector3(0, 0, (this.scene.useRightHandedSystem ? -1 : 1) * dist), inv));
    m.scaling.set(w, h, 1);
  }

  /**
   * The world gone to motion blur behind him: streaming in towards the middle, behind him, as he runs at the camera (aSEQ14, aSEQ16),
   * or straight down as he shoots up through the night (`up`: gSEQ11_MBLURR). `time` in seconds; `alpha` below 1 lets
   * what is behind it through, streak by streak.
   */
  rush(on: boolean, time = 0, speed = 1, up = false, alpha = 1): void {
    if (!this.rushMesh) {
      if (!on) return;
      const m = MeshBuilder.CreatePlane('rush', { size: 1 }, this.scene);
      const mat = new ShaderMaterial('rush', this.scene, { vertexSource: SWIPE_VS, fragmentSource: RUSH_FS }, {
        attributes: ['position', 'uv'], uniforms: ['worldViewProjection', 'clock'], needAlphaBlending: true });
      mat.backFaceCulling = false;
      mat.disableDepthWrite = true;
      mat.metadata = { noGlow: true };
      m.material = mat;
      m.isPickable = false;
      m.alwaysSelectAsActiveMesh = true;
      this.rushMesh = m;
    }
    const m = this.rushMesh;
    m.setEnabled(on && alpha > 0.001);
    if (!on) return;
    this.pane(m, 60);
    (m.material as ShaderMaterial).setVector4('clock', new Vector4(time, speed, up ? 1 : 0, alpha));
  }
  private rushMesh?: Mesh;


  smear(on: boolean, from = 0, to = 0, length = 1, inner = 0.3): Mesh {
    if (!this.smearMesh) {
      const m = new Mesh('smear', this.scene);
      const mat = flat(this.scene, 'smear', undefined, '#ffffff');
      mat.backFaceCulling = false;
      mat.emissiveColor = new Color3(1.3, 1.35, 1.5);
      mat.alpha = 0.999;
      m.material = mat;
      m.hasVertexAlpha = true;
      m.useVertexColors = true;
      this.smearMesh = m;
    }
    const m = this.smearMesh;
    m.setEnabled(on);
    if (!on) return m;
    const n = 24;
    const pos: number[] = [];
    const col: number[] = [];
    const idx: number[] = [];
    for (let i = 0; i <= n; i++) {
      const u = i / n;                       // 0 oldest .. 1 newest
      const a = from + (to - from) * u;
      const c = Math.cos(a), s = Math.sin(a);
      // the tip runs ahead: the smear is widest out at the tip, as the blade's speed is
      const r0 = inner + (1 - inner) * (1 - u) * 0.6;
      const bend = 0.04;
      const L = length;
      pos.push(L * (c * r0 - s * bend * r0 * r0), L * (s * r0 + c * bend * r0 * r0), 0, L * (c - s * bend), L * (s + c * bend), 0);
      // white, flat as drawn; only the oldest end goes blue and thins out
      const k = Math.min(1, u / 0.35);
      col.push(0.25 + 0.75 * k, 0.4 + 0.6 * k, 1, Math.min(1, u / 0.15), 0.25 + 0.75 * k, 0.4 + 0.6 * k, 1, Math.min(1, u / 0.15));
      if (i < n) idx.push(i * 2, i * 2 + 2, i * 2 + 1, i * 2 + 1, i * 2 + 2, i * 2 + 3);
    }
    const vd = new VertexData();
    vd.positions = pos;
    vd.colors = col;
    vd.indices = idx;
    vd.applyToMesh(m, true);
    return m;
  }
  private smearMesh?: Mesh;

  /** Show the slash arc up to `reveal` (0..1) of its length. */
  slashAt(reveal: number, fadeOut: number): void {
    this.slash.setEnabled(reveal > 0 && fadeOut < 1);
    const m = this.slash.material as StandardMaterial;
    m.alpha = 1 - fadeOut;
    // reveal by scaling the arc's sweep: cheap and good enough at this speed
    this.slash.scaling.x = Math.max(0.001, reveal);
  }

  /** Speed lines rushing past the camera (aSEQ11: the fall through the clouds). `speed` in m/s, along -y. */
  speedLines(on: boolean, around: Vector3, time: number, speed = 40, spread = 6): void {
    this.lines.forEach((l, i) => {
      l.setEnabled(on);
      if (!on) return;
      const r = (i * 0.618034) % 1;
      const a = i * 2.39996;
      const len = 2 + 4 * r;
      const y = ((-time * speed * (0.6 + 0.8 * r) + i * 7.3) % 40) + 20;
      l.position.set(around.x + Math.cos(a) * spread * (0.4 + r), around.y + y - 20, around.z + Math.sin(a) * spread * (0.4 + r) - 2);
      l.scaling.y = len;
    });
  }

  /** Blood from a point, `rate` drops a second. */
  bloodFrom(at: Vector3, rate: number, spread = 0.05): void {
    this.blood.startPositionFunction = this.boxStart;
    this.blood.direction1 = new Vector3(-1.5, 2.5, 1.2);
    this.blood.direction2 = new Vector3(1.5, 4, 2.5);
    this.blood.minEmitPower = 1;
    this.blood.maxEmitPower = 3;
    this.bleed.position.copyFrom(at);
    this.blood.minEmitBox.setAll(-spread);
    this.blood.maxEmitBox.setAll(spread);
    this.blood.emitRate = rate;
    this.bloodOn = rate > 0;
  }

  /**
   * Blood spurting from all along `path` (world points), `rate` drops a second, thrown out along `out`
   * and up, `spread` metres round the line.
   */
  bloodAlong(path: Vector3[], rate: number, spread: number, out: Vector3): void {
    this.along = path;
    const ps = this.blood;
    ps.emitRate = rate;
    this.bloodOn = rate > 0;
    ps.direction1 = out.scale(1.5).add(new Vector3(-1.2, 0.8, -1.2));
    ps.direction2 = out.scale(4).add(new Vector3(1.2, 3.2, 1.2));
    ps.minEmitPower = 0.4;
    ps.maxEmitPower = 1.6;
    ps.startPositionFunction = (_m, pos) => {
      const p = this.along!;
      const k = Math.random() * (p.length - 1);
      const a = p[Math.floor(k)]!, b = p[Math.ceil(k)]!;
      Vector3.LerpToRef(a, b, k % 1, pos);
      pos.addInPlaceFromFloats((Math.random() - 0.5) * spread, (Math.random() - 0.5) * spread, (Math.random() - 0.5) * spread);
    };
  }
  private along?: Vector3[];

  /**
   * The red line of the cut (aSEQ21_CUT): drawn along `path` (world points), revealed from its start to
   * `share` of its length, `width` metres thick; `splash` 0..1 grows the spatter of the burst round it, spikes
   * of blood thrown out across the line (`across`: the normal of the cut).
   */
  cutLine(path: Vector3[], share: number, width = 0.012, splash = 0, across = Vector3.Up(), out = Vector3.Zero()): void {
    const n = path.length;
    const k = Math.max(1, share * (n - 1));
    const pts = path.map((p, i) => (i <= k ? p : Vector3.Lerp(path[Math.floor(k)]!, path[Math.min(n - 1, Math.ceil(k))]!, k % 1)));
    if (!this.line) {
      this.line = MeshBuilder.CreateTube('cut', { path: pts, radius: width, tessellation: 6, updatable: true }, this.scene);
      this.line.material = this.red();
    } else MeshBuilder.CreateTube('cut', { path: pts, radius: width, instance: this.line }, this.scene);
    this.line.setEnabled(share > 0);
    // the spatter: thin spikes from the line, both ways across it, fixed per point (a seeded shuffle)
    if (!this.spatter) {
      this.spatter = new Mesh('spatter', this.scene);
      this.spatter.material = this.red();
    }
    this.spatter.setEnabled(splash > 0);
    if (splash <= 0) return;
    const pos: number[] = [];
    const idx: number[] = [];
    let seed = 7;
    const rnd = (): number => ((seed = (seed * 16807) % 2147483647) / 2147483647);
    for (let i = 1; i < n - 1; i++) {
      const p = path[i]!;
      const along = path[i + 1]!.subtract(path[i - 1]!).normalize();
      for (let j = 0; j < 2; j++) {
        const side = rnd() < 0.5 ? -1 : 1;
        const len = (0.03 + 0.16 * rnd() ** 2.5) * splash;
        const dir = across.scale(side).add(along.scale((rnd() - 0.5) * 1.2)).add(out.scale(0.5)).normalize();
        const w = 0.006 + 0.006 * rnd();
        const tip = p.add(dir.scale(len));
        const b0 = p.add(along.scale(w)), b1 = p.subtract(along.scale(w));
        const o = pos.length / 3;
        pos.push(b0.x, b0.y, b0.z, b1.x, b1.y, b1.z, tip.x, tip.y, tip.z);
        idx.push(o, o + 1, o + 2);
      }
    }
    const vd = new VertexData();
    vd.positions = pos;
    vd.indices = idx;
    vd.applyToMesh(this.spatter, true);
  }
  private spatter?: Mesh;

  /**
   * Where he is cut through: flesh in rings (gSEQ22_LAYER1: dark and bright red going round like the rings of a tree),
   * the bone's pale ring in the middle, black marrow. `which`: several at a time, each its own number; null: none.
   */
  stump(at: Vector3 | null, normal = Vector3.Up(), radius = 0.1, which = 0): void {
    if (!at) {
      for (const [i, r] of this.stumps.entries()) if (which === 0 || i === which) r?.setEnabled(false);
      return;
    }
    const root = this.stumps[which] ?? (this.stumps[which] = this.makeStump(which));
    root.setEnabled(true);
    root.position.copyFrom(at);
    root.scaling.setAll(radius);
    root.rotationQuaternion = Quaternion.FromUnitVectorsToRef(Vector3.Up(), normal.normalizeToNew(), new Quaternion());
  }
  /** The cut faces made beforehand (the ink has to know them: else the lines of what lies behind show through) */
  stumpMeshes(): Mesh[] {
    return [0, 1].flatMap((i) => {
      const root = (this.stumps[i] ??= this.makeStump(i));
      root.setEnabled(false);
      return root.getChildMeshes() as Mesh[];
    });
  }
  private readonly stumps: (TransformNode | undefined)[] = [];

  private makeStump(which: number): TransformNode {
    const root = new TransformNode(`stump${which}`, this.scene);
    const red = (col: string): StandardMaterial => {
      const name = `stump_${col}`;
      let m = this.scene.getMaterialByName(name) as StandardMaterial | null;
      if (!m) {
        m = flat(this.scene, name, undefined, col);
        m.metadata = { noGlow: true };
      }
      return m;
    };
    // (a band of a ring, from one angle to another, its edges ragged and its ends drawn to points)
    const band = (r0: number, r1: number, a0: number, a1: number, col: string, y: number): void => {
      const pos: number[] = [], idx: number[] = [];
      const n = Math.max(6, Math.round((a1 - a0) * 9));
      const whole = a1 - a0 > 6.2;
      for (let i = 0; i <= n; i++) {
        const u = i / n, a = a0 + (a1 - a0) * u;
        const w = 1 + 0.022 * Math.sin(a * 5 + which) + 0.014 * Math.sin(a * 11 + 1);
        const t = whole ? 1 : Math.sin(Math.PI * u) ** 0.6;
        const m = (r0 + r1) / 2, d = ((r1 - r0) / 2) * t;
        pos.push(Math.cos(a) * (m - d) * w, y, Math.sin(a) * (m - d) * w, Math.cos(a) * (m + d) * w, y, Math.sin(a) * (m + d) * w);
        if (i < n) idx.push(i * 2, i * 2 + 2, i * 2 + 1, i * 2 + 1, i * 2 + 2, i * 2 + 3);
      }
      const m = new Mesh(`stump${which}`, this.scene);
      const vd = new VertexData();
      vd.positions = pos;
      vd.indices = idx;
      vd.applyToMesh(m);
      m.material = red(col);
      m.parent = root;
    };
    band(0, 1, 0, 6.2832, '#8a0206', 0);
    band(0.10, 0.92, 0, 6.2832, '#ac0204', 0.004);
    const h = (n: number): number => { const v = Math.sin((n + which * 17) * 127.1) * 43758.5; return v - Math.floor(v); };
    for (let i = 0; i < 26; i++) {
      const r0 = 0.24 + 0.66 * h(i), a = 6.2832 * h(i + 40), len = 0.9 + 2.4 * h(i + 80);
      band(r0, r0 + 0.03 + 0.05 * h(i + 20), a, a + len, i % 3 === 0 ? '#4a0306' : i % 3 === 1 ? '#b80c0e' : '#dc181c', 0.008 + i * 0.0006);
    }
    band(0, 0.17, 0, 6.2832, '#160102', 0.03);
    const bone = MeshBuilder.CreateTorus(`stump${which}_bone`, { diameter: 0.40, thickness: 0.09, tessellation: 28 }, this.scene);
    bone.material = red('#5a2a2e');          // (dull and bloody, as gSEQ22_LAYER1 has it; white, it was an eye looking at us)
    bone.position.y = 0.03;
    bone.scaling.y = 0.6;
    bone.parent = root;
    return root;
  }

  private red(): StandardMaterial {
    let m = this.scene.getMaterialByName('cut') as StandardMaterial | null;
    if (!m) {
      m = new StandardMaterial('cut', this.scene);
      m.disableLighting = true;
      m.backFaceCulling = false;
      m.emissiveColor = new Color3(0.85, 0.02, 0.06);
    }
    return m;
  }
  private line?: Mesh;

  private shadowDisc?: Mesh;

  /**
   * The soft shadow on the ground under someone high above it (the sky's light, not the moon's): `radius`
   * metres, `alpha` 0..1. aSEQ12: before he drops into the picture his shadow grows where he will land.
   */
  groundShadow(at: Vector3, radius: number, alpha: number): void {
    if (!this.shadowDisc) {
      const size = 64;
      const data = new Uint8Array(size * size * 4);
      for (let y = 0; y < size; y++) {
        for (let x = 0; x < size; x++) {
          const d = Math.hypot(x - 31.5, y - 31.5) / 31.5;
          const k = (y * size + x) * 4;
          data[k] = data[k + 1] = data[k + 2] = 0;
          // dense in the middle, a soft rim: the umbra and penumbra of a body in a sky's light
          data[k + 3] = Math.round(255 * Math.max(0, Math.min(1, (1 - d) / 0.45)) ** 1.5);
        }
      }
      const tex = RawTexture.CreateRGBATexture(data, size, size, this.scene, false, false, Texture.TRILINEAR_SAMPLINGMODE);
      tex.hasAlpha = true;
      const m = new StandardMaterial('groundShadow', this.scene);
      m.disableLighting = true;
      m.emissiveColor = new Color3(0.02, 0.02, 0.06);
      m.diffuseTexture = tex;
      m.useAlphaFromDiffuseTexture = true;
      m.zOffset = -2;
      this.shadowDisc = MeshBuilder.CreateGround('groundShadow', { width: 2, height: 2 }, this.scene);
      this.shadowDisc.material = m;
      this.shadowDisc.parent = this.root;
      this.shadowDisc.isPickable = false;
    }
    const d = this.shadowDisc;
    d.setEnabled(alpha > 0.01);
    d.position.set(at.x, at.y + 0.01, at.z);
    // seen from low in front, a round shadow is a flat ellipse, as drawn
    d.scaling.set(radius, 1, radius * 0.8);
    d.visibility = Math.min(1, alpha);
  }

  /**
   * Chips of the paving knocked up where he hits the ground (aSEQ12, pictures 10 to 16): low, out to both sides,
   * bouncing once. `t` seconds since the blow; before it, or once they lie still for good, nothing.
   */
  chips(at: Vector3, t: number): void {
    const on = t >= 0 && t < 1.1;
    if (!on && !this.chipMeshes.length) return;
    while (this.chipMeshes.length < 18) {
      const i = this.chipMeshes.length;
      const m = MeshBuilder.CreatePolyhedron(`chip${i}`, { type: i % 3, size: 1 }, this.scene);
      if (!this.chipPaint) {
        this.chipPaint = new StandardMaterial('chip', this.scene);
        this.chipPaint.disableLighting = true;
        this.chipPaint.emissiveColor = new Color3(0.62, 0.6, 0.62);
      }
      m.material = this.chipPaint;
      m.parent = this.root;
      m.isPickable = false;
      this.chipMeshes.push(m);
    }
    const h = (n: number): number => { const x = Math.sin(n * 127.1) * 43758.5453; return x - Math.floor(x); };
    this.chipMeshes.forEach((m, i) => {
      m.setEnabled(on);
      if (!on) return;
      const side = i % 2 ? 1 : -1, out = 0.8 + 1.7 * h(i + 1), up = 0.7 + 1.5 * h(i + 31);
      const land = (2 * up) / 9.8, y = t < land ? up * t - 4.9 * t * t : Math.max(0, 0.3 * up * (t - land) - 4.9 * (t - land) ** 2);
      const run = Math.min(t, land) + 0.4 * Math.max(0, Math.min(t, 0.8) - land);
      m.position.set(at.x + side * (0.5 + out * run), 0.02 + y, at.z + (h(i + 61) - 0.5) * 0.7 * (0.3 + run));
      m.rotation.set(9 * t * h(i), 7 * t, i);
      m.scaling.setAll((0.012 + 0.026 * h(i + 91) ** 2) * (1 - Math.max(0, (t - 0.8) / 0.3)));
    });
  }

  private readonly chipMeshes: Mesh[] = [];
  private chipPaint: StandardMaterial | null = null;

  /**
   * Pools of blood on the ground (gSEQ22_LAYER1): flat dark red, a lighter middle, as painted. Each is
   * [x, z, radius]; null or nothing takes them away.
   */
  pools(list: [number, number, number][] | null): void {
    const n = list?.length ?? 0;
    while (this.poolDiscs.length < n) {
      const i = this.poolDiscs.length;
      const d = MeshBuilder.CreateDisc(`pool${i}`, { radius: 1, tessellation: 28 }, this.scene);
      if (!this.poolMat) {
        const m = (this.poolMat = new StandardMaterial('blood_pool', this.scene));
        m.disableLighting = true;
        m.emissiveColor = Color3.FromHexString('#4e0206');       // (round 6: 1996's pool is a clear red, #9b0000 with darker rings)
        m.zOffset = -3;
        m.metadata = { noGlow: true };
      }
      d.material = this.poolMat;
      d.rotation.x = Math.PI / 2;
      d.parent = this.root;
      d.isPickable = false;
      this.poolDiscs.push(d);
    }
    this.poolDiscs.forEach((d, i) => {
      const q = list?.[i];
      d.setEnabled(!!q);
      if (!q) return;
      d.position.set(q[0], 0.012 + i * 0.001, q[1]);
      // not round: each a little longer one way, turned differently
      d.scaling.set(q[2] * (1.25 - 0.1 * (i % 3)), q[2] * (0.8 + 0.1 * (i % 2)), 1);
      d.rotation.y = i * 1.3;
    });
  }
  /** Standing water that mirrors the place: render/water.ts */
  water!: Water;

  private poolDiscs: Mesh[] = [];
  private poolMat?: StandardMaterial;

  /**
   * The blood on the walls at the end (gSEQ22_LAYER1), three splashes painted after its shapes and in its reds. Each
   * is a sheet that follows its wall down over the ledge of its foot: `line` is the wall's face from the top down
   * ([height, how far out]), `at` the middle of the sheet, `along` the way its right-hand side goes, `out` out of the wall.
   */
  splats(show: boolean): void {
    if (show && !this.splatPlanes.length) for (const b of WALL_BLOOD) this.splatPlanes.push(this.bloodSheet(b));
    for (const pl of this.splatPlanes) pl.setEnabled(show);
  }

  private bloodSheet(b: WallBlood): Mesh {
    const [x0, y0, x1, y1] = b.box;
    const S = 3;
    const tex = new DynamicTexture('blood_wall', { width: (x1 - x0) * S, height: (y1 - y0) * S }, this.scene, true);
    const g = tex.getContext() as CanvasRenderingContext2D;
    g.setTransform(S, 0, 0, S, -x0 * S, -y0 * S);
    g.lineJoin = 'round';
    g.lineWidth = 2;
    for (const [color, pts] of b.shapes) {
      g.fillStyle = g.strokeStyle = color;
      g.beginPath();
      // (thrown, not cut out: every edge longer than a few pixels is broken up into little teeth, always the same ones)
      pts.forEach(([x, y], i) => {
        const [u, v] = pts[(i + 1) % pts.length]!;
        const n = Math.max(1, Math.round(Math.hypot(u - x, v - y) / 5));
        for (let k = 0; k < n; k++) {
          const r = Math.sin((x + k * 7.3) * 12.9898 + (y + k * 3.1) * 78.233) * 43758.5453, j = k ? (r - Math.floor(r) - 0.5) * 5 : 0;
          g.lineTo(x + ((u - x) * k) / n + j * (Math.abs(v - y) > Math.abs(u - x) ? 0.45 : 0.2), y + ((v - y) * k) / n + j * (Math.abs(v - y) > Math.abs(u - x) ? 0.2 : 1));
        }
      });
      g.closePath();
      g.fill();
      g.stroke();
    }
    for (const [color, x, y, r] of b.drops) {
      g.fillStyle = color;
      g.beginPath();
      g.ellipse(x, y, r * 0.8, r * 1.25, 0.25, 0, Math.PI * 2);
      g.fill();
    }
    tex.hasAlpha = true;
    tex.update(true);
    const m = new StandardMaterial('blood_wall', this.scene);
    m.disableLighting = true;
    m.emissiveTexture = tex;
    m.opacityTexture = tex;
    m.backFaceCulling = false;
    m.zOffset = -2;
    m.metadata = { noGlow: true };
    const pos: number[] = [], uv: number[] = [], idx: number[] = [];
    const top = b.line[0]![0], bottom = b.line[b.line.length - 1]![0];
    b.line.forEach(([y, o], i) => {
      for (const side of [-0.5, 0.5]) {
        pos.push(b.at[0] + b.along[0] * side * b.wide + b.out[0] * (o + 0.012), y, b.at[1] + b.along[1] * side * b.wide + b.out[1] * (o + 0.012));
        uv.push(side + 0.5, (y - bottom) / (top - bottom));
      }
      if (i) idx.push(2 * i - 2, 2 * i - 1, 2 * i, 2 * i - 1, 2 * i + 1, 2 * i);
    });
    const pl = new Mesh('blood_wall', this.scene);
    const data = new VertexData();
    data.positions = pos;
    data.uvs = uv;
    data.indices = idx;
    data.applyToMesh(pl);
    pl.material = m;
    pl.parent = this.root;
    pl.isPickable = false;
    return pl;
  }
  private splatPlanes: Mesh[] = [];

  reset(): void {
    this.moonBehind?.hide();
    this.pools(null);
    this.splats(false);
    this.water?.show(null);
    for (const m of this.chipMeshes) m.setEnabled(false);
    this.stormSky?.show(false);
    this.seaSky?.show(false);
    this.shadowDisc?.setEnabled(false);
    this.line?.setEnabled(false);
    this.spatter?.setEnabled(false);
    this.stump(null);
    for (const l of this.lines) l.setEnabled(false);
    this.slash.setEnabled(false);
    this.blade.setEnabled(false);
    this.smearMesh?.setEnabled(false);
    this.swipeMesh?.setEnabled(false);
    this.rushMesh?.setEnabled(false);
    this.cutPane?.hide();
    this.fogBank.show(null);
    this.blood.emitRate = 0;
    this.bloodOn = false;
  }

  update(_c: Ctx): void {
    if (!this.bloodOn) this.blood.emitRate = 0;
  }
}
