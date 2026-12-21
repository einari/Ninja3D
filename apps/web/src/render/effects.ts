import {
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
import type { Ctx } from '../shots/shot.ts';
import { FogBank } from './fogbank.ts';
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
uniform vec4 clock;
varying vec2 vUv;
float h1(float n) { return fract(sin(n * 127.1) * 43758.5453); }
// one layer of shards: wedges pointing at the middle, each flying outwards and gone
float shards(vec2 q, float count, float t, float seed) {
  float a = atan(q.y, q.x) / 6.2831853 + 0.5;
  float r = length(q);
  float k = floor(a * count), f = fract(a * count) - 0.5;
  float id = k + seed * 31.0;
  float life = fract(t * (0.7 + 0.6 * h1(id)) + h1(id + 7.0));          // 0 born near the middle .. 1 out of the picture
  float lit = step(0.7, h1(id + floor(t * (0.7 + 0.6 * h1(id)) + h1(id + 7.0)) * 13.0));
  float inner = mix(0.4, 1.5, life * life);                             // faster the further out
  float len = mix(0.25, 1.1, life);
  float along = (r - inner) / len;                                       // 0 its point .. 1 its broad end
  float half_w = 0.5 * clamp(along, 0.0, 1.0) * (0.55 + 0.45 * h1(id + 3.0));
  float edge = 0.04 + 0.25 * life;                                       // blurred by its speed
  float m = smoothstep(half_w + edge * 0.2, half_w - edge * 0.2, abs(f));
  m *= smoothstep(0.0, 0.08, along) * smoothstep(1.0, 0.75, along);
  return m * lit;
}
void main() {
  vec2 q = (vUv - vec2(0.5, 0.55)) * vec2(1.3333, 1.0) * 2.0;
  float t = clock.x * clock.y;
  vec3 deep = vec3(0.012, 0.045, 0.34), mid = vec3(0.02, 0.07, 0.45), pale = vec3(0.045, 0.085, 0.82);
  float a = shards(q, 9.0, t * 1.6, 1.0);
  float b = shards(q * 1.15, 13.0, t * 2.3, 2.0);
  vec3 c = mix(mid, deep, smoothstep(0.2, 1.6, length(q)) * 0.5);
  c = mix(c, deep * 0.8, b * 0.6);
  c = mix(c, pale, a);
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
  /** The cloud sea he rises out of (gSEQ11_CLOUDS): the same clouds, seen from above, a beam of moonlight on them */
  private seaSky?: StormSky;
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
   * The world rushing past behind someone who comes straight at the camera (aSEQ14, aSEQ16): the flat blue of
   * the pictures, and pale shards of it flying out from the middle, blurred by their speed. `time` in seconds.
   */
  rush(on: boolean, time = 0, speed = 1): void {
    if (!this.rushMesh) {
      if (!on) return;
      const m = MeshBuilder.CreatePlane('rush', { size: 1 }, this.scene);
      const mat = new ShaderMaterial('rush', this.scene, { vertexSource: SWIPE_VS, fragmentSource: RUSH_FS }, {
        attributes: ['position', 'uv'], uniforms: ['worldViewProjection', 'clock'] });
      mat.backFaceCulling = false;
      mat.disableDepthWrite = true;
      mat.metadata = { noGlow: true };
      m.material = mat;
      m.isPickable = false;
      m.alwaysSelectAsActiveMesh = true;
      this.rushMesh = m;
    }
    const m = this.rushMesh;
    m.setEnabled(on);
    if (!on) return;
    this.pane(m, 60);
    (m.material as ShaderMaterial).setVector4('clock', new Vector4(time, speed, 0, 0));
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
   * The cut through a neck, seen on what is left (gSEQ21_HEAD's backdrop, aSEQ21_GUSH): a red disc of flesh
   * in rings, the white ring of the spine in it, at `at` facing `normal`, `radius` metres.
   */
  stump(at: Vector3 | null, normal = Vector3.Up(), radius = 0.1): void {
    if (!this.stumpRoot) {
      const root = (this.stumpRoot = new TransformNode('stump', this.scene));
      const ring = (r0: number, r1: number, col: string, y: number, name: string): void => {
        const pos: number[] = [];
        const idx: number[] = [];
        const n = 40;
        for (let i = 0; i <= n; i++) {
          const a = (i / n) * Math.PI * 2;
          // a little ragged, as a cut through flesh is drawn
          const w = 1 + 0.06 * Math.sin(a * 7) + 0.04 * Math.sin(a * 13 + 1);
          pos.push(Math.cos(a) * r0 * w, y, Math.sin(a) * r0 * w, Math.cos(a) * r1 * w, y, Math.sin(a) * r1 * w);
          if (i < n) idx.push(i * 2, i * 2 + 2, i * 2 + 1, i * 2 + 1, i * 2 + 2, i * 2 + 3);
        }
        const m = new Mesh(name, this.scene);
        const vd = new VertexData();
        vd.positions = pos;
        vd.indices = idx;
        vd.applyToMesh(m);
        const mat = flat(this.scene, name, undefined, col);
        mat.backFaceCulling = false;
        m.material = mat;
        m.parent = root;
      };
      ring(0.0, 1.0, '#a00810', 0, 'stump_flesh');
      ring(0.55, 0.75, '#d81a20', 0.002, 'stump_ring1');
      ring(0.82, 0.9, '#700408', 0.002, 'stump_ring2');
      ring(0.0, 0.18, '#4a0206', 0.004, 'stump_marrow');
      const bone = MeshBuilder.CreateTorus('stump_bone', { diameter: 0.34, thickness: 0.1, tessellation: 24 }, this.scene);
      bone.material = flat(this.scene, 'stump_bone', undefined, '#d8ccb0');
      bone.position.y = 0.01;
      bone.scaling.y = 0.4;
      bone.parent = root;
    }
    const root = this.stumpRoot;
    root.setEnabled(at !== null);
    if (!at) return;
    root.position.copyFrom(at);
    root.scaling.setAll(radius);
    root.rotationQuaternion = Quaternion.FromUnitVectorsToRef(Vector3.Up(), normal.normalizeToNew(), new Quaternion());
  }
  private stumpRoot?: TransformNode;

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
        m.emissiveColor = Color3.FromHexString('#6e0308');       // (round 6: 1996's pool is a clear red, #9b0000 with darker rings)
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
  private poolDiscs: Mesh[] = [];
  private poolMat?: StandardMaterial;

  /**
   * Blood thrown on the walls (gSEQ22_LAYER1: a splash on the left pillar, a long smear with runs down the right
   * one). Each: [x, y, z, yaw, width, height]; the splash is drawn once into a small texture - a burst of drops
   * round a middle, runs hanging down from it - and stood flat on the wall.
   */
  splats(list: [number, number, number, number, number, number][] | null): void {
    const n = list?.length ?? 0;
    while (this.splatPlanes.length < n) {
      const i = this.splatPlanes.length;
      const S = 128;
      const px = new Uint8Array(S * S * 4);
      let seed = 77 + i * 131;
      const rnd = (): number => ((seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296);
      const blobs: [number, number, number][] = [[0.5, 0.32, 0.13]];
      for (let k = 0; k < 26; k++) { const a = rnd() * 6.283, r = 0.08 + rnd() * 0.24; blobs.push([0.5 + Math.cos(a) * r, 0.32 + Math.sin(a) * r * 0.9, 0.012 + rnd() * 0.04 * (1 - r * 2)]); }
      const runs: [number, number, number][] = [];
      for (let k = 0; k < 5; k++) runs.push([0.38 + rnd() * 0.24, 0.5 + rnd() * 0.45, 0.012 + rnd() * 0.012]);
      for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
        const u = (x + 0.5) / S, v = (y + 0.5) / S;
        let on = false;
        for (const [bx, by, br] of blobs) if ((u - bx) ** 2 + (v - by) ** 2 < br * br) { on = true; break; }
        if (!on) for (const [rx, ry, rw] of runs) if (Math.abs(u - rx) < rw && v > 0.3 && v < ry) { on = true; break; }
        const o = (y * S + x) * 4;
        px[o] = 150; px[o + 1] = 4; px[o + 2] = 10; px[o + 3] = on ? 255 : 0;
      }
      const tex = RawTexture.CreateRGBATexture(px, S, S, this.scene, false, true, Texture.NEAREST_SAMPLINGMODE);
      tex.hasAlpha = true;
      const m = new StandardMaterial('blood_splat' + i, this.scene);
      m.disableLighting = true;
      m.emissiveTexture = tex;
      m.opacityTexture = tex;
      m.backFaceCulling = false;
      m.zOffset = -4;
      m.metadata = { noGlow: true };
      const pl = MeshBuilder.CreatePlane('splat' + i, { size: 1 }, this.scene);
      pl.material = m;
      pl.parent = this.root;
      pl.isPickable = false;
      this.splatPlanes.push(pl);
    }
    this.splatPlanes.forEach((pl, i) => {
      const q = list?.[i];
      pl.setEnabled(!!q);
      if (!q) return;
      pl.position.set(q[0], q[1], q[2]);
      pl.rotation.y = q[3];
      pl.scaling.set(q[4], q[5], 1);
    });
  }
  private splatPlanes: Mesh[] = [];

  reset(): void {
    this.pools(null);
    this.splats(null);
    this.stormSky?.show(false);
    this.seaSky?.show(false);
    this.shadowDisc?.setEnabled(false);
    this.line?.setEnabled(false);
    this.spatter?.setEnabled(false);
    this.stumpRoot?.setEnabled(false);
    for (const l of this.lines) l.setEnabled(false);
    this.slash.setEnabled(false);
    this.blade.setEnabled(false);
    this.smearMesh?.setEnabled(false);
    this.swipeMesh?.setEnabled(false);
    this.rushMesh?.setEnabled(false);
    this.fogBank.show(null);
    this.blood.emitRate = 0;
    this.bloodOn = false;
  }

  update(_c: Ctx): void {
    if (!this.bloodOn) this.blood.emitRate = 0;
  }
}
