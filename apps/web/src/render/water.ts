// Standing water on the ground of the alley (gSEQ9_LAYER1, gSEQ8_BACK, gSEQ6_BACK): thin sheets that mirror the walls,
// the street and whoever stands by them. One mirror for all of them: they lie on the same ground.
import { AbstractMesh, Constants, Effect, Mesh, MeshBuilder, MirrorTexture, Plane, Scene, ShaderMaterial, StandardMaterial, TransformNode, Vector3, Vector4, VertexData } from '@babylonjs/core';

/** x, z of its middle; half its size along x and along z; which of the ragged outlines */
export type Puddle = readonly [x: number, z: number, rx: number, rz: number, seed: number];

/** Running water: its two banks, pair by pair the way it runs: x, z on the one side; x, z on the other. */
export type Stream = readonly (readonly [ax: number, az: number, bx: number, bz: number])[];

/** Seconds from one drop to the next. */
const DRIP = 0.62;

const VS = `
precision highp float;
attribute vec3 position;
attribute vec2 uv;
uniform mat4 world;
uniform mat4 viewProjection;
varying vec2 vUv;
varying vec4 vClip;
varying vec3 vAt;
void main() { vUv = uv * 2.0 - 1.0; vAt = (world * vec4(position, 1.0)).xyz; vClip = viewProjection * vec4(vAt, 1.0); gl_Position = vClip; }`;

const FS = `
precision highp float;
uniform sampler2D mirror;
uniform vec4 shape;
#define DRIP ${DRIP.toFixed(2)}
varying vec2 vUv;
varying vec4 vClip;
varying vec3 vAt;
uniform vec3 eye;
void main() {
  float a = atan(vUv.y, vUv.x);
  float s = shape.x;            // (from 100 up: in the open street, under the sky)
  // a ragged shore: a few long bays, some small ones
  float edge = 0.78 + 0.10 * sin(2.0 * a + s) + 0.07 * sin(3.0 * a + s * 2.3) + 0.045 * sin(7.0 * a + s * 5.1) + 0.02 * sin(15.0 * a + s);
  float d = length(vUv) / edge;
  float wet = 1.0 - smoothstep(0.95, 1.0, d);
  if (wet < 0.01) discard;
  vec2 at = vClip.xy / vClip.w * 0.5 + 0.5;
  // (all but still: the picture in it wavers by a pixel or two)
  at += 0.0022 * vec2(sin(vUv.y * 21.0 + shape.y * 1.7 + s), sin(vUv.x * 17.0 - shape.y * 1.3 + s));
  vec3 seen = texture2D(mirror, at).rgb;
  vec3 deep = vec3(0.035, 0.040, 0.085);
  // thinner towards the shore: there the wet ground shows, dark
  float full = 1.0 - smoothstep(0.45, 1.0, d);
  // where the pipe drips into it (shape.zw: that place): rings that run out and die
  float ring = 0.0;
  if (shape.z != 0.0) {
    float r = length((vUv - shape.zw) * vec2(1.0, 0.6));
    for (int i = 0; i < 2; i++) {
      float age = fract(shape.y / DRIP) + float(i);
      ring += (1.0 - age * 0.5) * smoothstep(0.045, 0.0, abs(r - 0.36 * age - 0.02));
    }
  }
  // out on the pavement the night sky lies in it, the paler the flatter one looks (gSEQ6_BACK); under the walls it stays dark
  float flat_ = pow(1.0 - abs(normalize(eye - vAt).y), 2.0);
  float sky = flat_ * (s > 199.0 ? 0.22 : s > 99.0 ? 0.8 : smoothstep(-3.3, -4.1, vAt.x));
  vec3 col = mix(deep, seen * 0.45 + deep * 0.3, 0.45 + 0.40 * full);
  col = mix(col, seen * 0.35 + vec3(0.21, 0.29, 0.47), 0.85 * sky);
  gl_FragColor = vec4(ring * vec3(0.10, 0.14, 0.26) + col, wet * max(mix(0.35, 0.85, full), 0.9 * sky));
}`;

// Water that runs: uv.x metres down the stream, uv.y -1..1 from bank to bank. The banks stand still; what is seen in it is
// drawn out into long threads that travel, and pale flecks go by on them.
const FLOW = `
precision highp float;
uniform sampler2D mirror;
uniform vec4 shape;   // time, length
uniform vec3 eye;
varying vec2 vUv;
varying vec4 vClip;
varying vec3 vAt;
float h(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5); }
float n(vec2 p) {
  vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(h(i), h(i + vec2(1.0, 0.0)), f.x), mix(h(i + vec2(0.0, 1.0)), h(i + vec2(1.0, 1.0)), f.x), f.y);
}
void main() {
  float u = vUv.x, v = vUv.y, t = shape.x;
  float side = v < 0.0 ? 3.0 : 9.0;
  float bank = 0.72 + 0.24 * n(vec2(u * 2.2, side)) + 0.07 * (n(vec2(u * 9.0, side)) - 0.5) + 0.015 * sin(t * 2.6 + u * 11.0);
  float d = abs(v) / bank;
  float ends = smoothstep(0.0, 0.35, u) * (1.0 - smoothstep(shape.y - 0.7, shape.y - 0.1, u));
  float wet = (1.0 - smoothstep(0.95, 1.0, d)) * ends;
  if (wet < 0.01) discard;
  // quicker in the middle than at the banks: two layers, so that nothing is seen to repeat
  float run = t * 0.55;
  float a = n(vec2(u * 1.5 - run * 1.5, v * 7.0 + 0.4 * sin(u * 1.7)));
  float b = n(vec2(u * 2.6 - run * 3.3, v * 12.0 + 7.0));
  float w = a * 0.6 + b * 0.4;
  vec2 at = vClip.xy / vClip.w * 0.5 + 0.5 + 0.014 * vec2(w - 0.5, b - 0.5);
  vec3 seen = texture2D(mirror, at).rgb;
  vec3 deep = vec3(0.054, 0.052, 0.135);
  float full = 1.0 - smoothstep(0.35, 1.0, d);
  float flat_ = pow(1.0 - abs(normalize(eye - vAt).y), 2.0);
  float sky = flat_ * smoothstep(-3.3, -4.1, vAt.x);
  vec3 col = mix(deep, seen * vec3(0.24, 0.25, 0.30) + deep * 0.75, 0.45 + 0.35 * full);
  col = mix(col, seen * 0.35 + vec3(0.17, 0.23, 0.38), 0.75 * sky);
  // the threads, and the shine at the bank
  float line = smoothstep(0.60, 0.72, w) + 0.6 * smoothstep(0.80, 0.90, b) * full;
  float dark = smoothstep(0.42, 0.28, w);
  float inside = 1.0 - smoothstep(7.70, 7.98, -vAt.z);
  col += (line * vec3(0.032, 0.034, 0.066) * (1.0 + 1.2 * sky) + smoothstep(0.86, 0.95, d) * vec3(0.03, 0.035, 0.06)) * inside;
  col *= (1.0 - 0.28 * dark) * mix(0.07, 1.0, inside);
  gl_FragColor = vec4(col, wet * max(mix(0.55, 0.88, full), 0.9 * sky));
}`;

export class Water {
  private mirror?: MirrorTexture;
  private readonly sheets: Mesh[] = [];
  private readonly mats: ShaderMaterial[] = [];

  constructor(private readonly scene: Scene, private readonly root: TransformNode) {}

  private at?: Vector3;
  private run?: Mesh;
  private runMat?: ShaderMaterial;
  private runLong = 0;

  /** Water running along the ground between two banks; null: none. Call after `show`, whose mirror it uses. */
  stream(banks: Stream | null, t = 0): void {
    if (banks && this.mirror && !this.run) {
      const SUB = 8, ACROSS = 10;
      const at = banks.map(([ax, az, bx, bz]) => [new Vector3(ax, 0, az), new Vector3(bx, 0, bz)] as const);
      const paths: Vector3[][] = [];
      for (let i = 0; i < at.length - 1; i++)
        for (let k = 0; k < SUB + (i === at.length - 2 ? 1 : 0); k++) {
          const pick = (s: 0 | 1): Vector3 => Vector3.CatmullRom(at[Math.max(0, i - 1)]![s], at[i]![s], at[i + 1]![s], at[Math.min(at.length - 1, i + 2)]![s], k / SUB);
          const a = pick(0), b = pick(1);
          paths.push(Array.from({ length: ACROSS + 1 }, (_, j) => Vector3.Lerp(a, b, j / ACROSS)));
        }
      const positions: number[] = [], uvs: number[] = [], indices: number[] = [];
      let long = 0;
      paths.forEach((row, i) => {
        if (i) long += Vector3.Distance(row[ACROSS / 2]!, paths[i - 1]![ACROSS / 2]!);
        row.forEach((p, j) => {
          positions.push(p.x, 0.0165, p.z);
          uvs.push(long, (j / ACROSS) * 2 - 1);
          const q = i * (ACROSS + 1) + j;
          if (i < paths.length - 1 && j < ACROSS) indices.push(q, q + 1, q + ACROSS + 1, q + 1, q + ACROSS + 2, q + ACROSS + 1);
        });
      });
      this.runLong = long;
      const m = (this.run = new Mesh('waterRun', this.scene));
      const vd = new VertexData();
      vd.positions = positions; vd.uvs = uvs; vd.indices = indices;
      vd.applyToMesh(m);
      Effect.ShadersStore.waterRunVertexShader ??= VS.replace('uv * 2.0 - 1.0', 'uv');
      Effect.ShadersStore.waterRunFragmentShader ??= FLOW;
      const mat = (this.runMat = new ShaderMaterial('waterRun', this.scene, 'waterRun', {
        attributes: ['position', 'uv'], uniforms: ['world', 'viewProjection', 'shape', 'eye'], samplers: ['mirror'], needAlphaBlending: true }));
      mat.setTexture('mirror', this.mirror);
      mat.backFaceCulling = false;
      mat.disableDepthWrite = true;
      mat.zOffset = -2;
      mat.metadata = { noGlow: true };
      m.material = mat;
      m.parent = this.root;
      m.isPickable = false;
    }
    this.run?.setEnabled(!!banks);
    if (!banks || !this.runMat) return;
    if (this.scene.activeCamera) this.runMat.setVector3('eye', this.scene.activeCamera.globalPosition);
    this.runMat.setVector4('shape', new Vector4(t, this.runLong, 0, 0));
  }
  private thread?: Mesh;
  private readonly drops: Mesh[] = [];

  /** Water running from the lip of a pipe at `at` down to the ground (gSEQ6_BACK, gSEQ9_LAYER1): it never stops, only swells and thins. */
  drip(at: Vector3 | null, t = 0): void {
    this.at = at ?? undefined;
    if (at && !this.thread) {
      const mat = new StandardMaterial('waterDrip', this.scene);
      mat.disableLighting = true;
      mat.emissiveColor.set(0.30, 0.38, 0.62);
      mat.alpha = 0.8;
      mat.metadata = { noGlow: true };
      const own = (m: Mesh): Mesh => { m.material = mat; m.parent = this.root; m.isPickable = false; return m; };
      this.thread = own(MeshBuilder.CreateCylinder('waterThread', { height: 1, diameterTop: 0.085, diameterBottom: 0.050, tessellation: 10 }, this.scene));
      for (let i = 0; i < 4; i++) this.drops.push(own(MeshBuilder.CreateSphere(`waterDrop${i}`, { diameter: 0.034, segments: 8 }, this.scene)));
    }
    this.thread?.setEnabled(!!at);
    for (const d of this.drops) d.setEnabled(!!at);
    if (!at) return;
    const fall = Math.sqrt((2 * at.y) / 9.8);
    const phase = (((t / DRIP) % 1) + 1) % 1;
    const long = at.y + 0.012;
    const swell = 1 + 0.10 * Math.sin(t * 9.1) + 0.07 * Math.sin(t * 23.0);
    this.thread!.scaling.set(swell, long, swell);
    this.thread!.position.set(at.x - 0.015, at.y + 0.012 - long / 2, at.z);
    this.drops.forEach((d, i) => {
      // the first is the drop itself, let go so that it lands as the next begins; the others are what it throws up
      if (i === 0) {
        const s = Math.max(0, phase * DRIP - (DRIP - fall)) / fall;
        d.position.set(at.x - 0.015 - 0.07 * s, Math.max(0.02, at.y * (1 - s * s)), at.z);
        d.scaling.set(1, 1.2 + 0.9 * s, 1);
      } else {
        const s = (phase * DRIP) / 0.24;
        const a = i * 2.2 + Math.floor(t / DRIP) * 1.7;
        d.setEnabled(s < 1);
        d.position.set(at.x - 0.085 + 0.10 * s * Math.cos(a), 0.02 + 0.26 * s * (1 - s), at.z + 0.10 * s * Math.sin(a));
        d.scaling.setAll(0.45);
      }
    });
  }

  show(list: readonly Puddle[] | null, t = 0): void {
    if (!list) { this.drip(null); this.stream(null); }
    const n = list?.length ?? 0;
    if (n && !this.mirror) {
      const size = 768;
      const m = (this.mirror = new MirrorTexture('water', size, this.scene, false, Constants.TEXTURETYPE_HALF_FLOAT));
      m.mirrorPlane = new Plane(0, -1, 0, 0.012);
      m.renderList = null;
      m.renderListPredicate = (x: AbstractMesh) => !/^(water|pool|splat|groundShadow)/.test(x.name);
    }
    const targets = this.scene.customRenderTargets;
    const on = this.mirror ? targets.indexOf(this.mirror) : -1;
    if (n && on < 0) targets.push(this.mirror!);
    if (!n && on >= 0) targets.splice(on, 1);
    while (this.sheets.length < n) {
      const i = this.sheets.length;
      Effect.ShadersStore.waterVertexShader ??= VS;
      Effect.ShadersStore.waterFragmentShader ??= FS;
      const mat = new ShaderMaterial(`water${i}`, this.scene, 'water', {
        attributes: ['position', 'uv'], uniforms: ['world', 'viewProjection', 'shape', 'eye'], samplers: ['mirror'], needAlphaBlending: true });
      mat.setTexture('mirror', this.mirror!);
      mat.backFaceCulling = false;
      mat.disableDepthWrite = true;
      mat.zOffset = -2;
      mat.metadata = { noGlow: true };
      const s = MeshBuilder.CreateGround(`water${i}`, { width: 2, height: 2 }, this.scene);
      s.material = mat;
      s.parent = this.root;
      s.isPickable = false;
      this.sheets.push(s);
      this.mats.push(mat);
    }
    this.sheets.forEach((s, i) => {
      const q = list?.[i];
      s.setEnabled(!!q);
      if (!q) return;
      s.position.set(q[0], 0.012 + 0.0006 * i, q[1]);
      s.scaling.set(q[2] / 0.8, 1, q[3] / 0.8);
      if (this.scene.activeCamera) this.mats[i]!.setVector3('eye', this.scene.activeCamera.globalPosition);
      this.mats[i]!.setVector4('shape', new Vector4(q[4], t, i || !this.at ? 0 : (this.at.x - 0.09 - q[0]) / (q[2] / 0.8), i || !this.at ? 0 : (this.at.z - q[1]) / (q[3] / 0.8)));
    });
  }
}
