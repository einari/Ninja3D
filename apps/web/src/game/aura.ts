import { Color3, Mesh, MeshBuilder, ShaderMaterial, StandardMaterial, TransformNode, Vector3, type InstancedMesh, type Scene } from '@babylonjs/core';

/**
 * What hangs about Che: a few flies that never settle, and a smell one can just see: faint, greenish smoke that drifts up off him. It is a child of his figure, so it goes where he goes.
 */
const FLIES = 6, WISPS = 6;

const SMOKE_VS = `
precision highp float;
attribute vec3 position;
attribute vec2 uv;
uniform mat4 worldViewProjection;
varying vec2 vUv;
void main() { vUv = uv; gl_Position = worldViewProjection * vec4(position, 1.0); }`;

// (a plume: noise that is warped by noise and scrolls upwards, narrow at the foot and wide at the head, thin everywhere)
const SMOKE_FS = `
precision highp float;
uniform float time, seed, fade;
varying vec2 vUv;
float h(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float n(vec2 p) {
  vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + vec2(1, 1)), f.x), f.y);
}
float fbm(vec2 p) { float a = 0.5, s = 0.0; for (int i = 0; i < 4; i++) { s += a * n(p); p = p * 2.03 + 7.1; a *= 0.5; } return s; }
void main() {
  vec2 q = vec2(vUv.x - 0.5, vUv.y);
  float rise = time * 0.35;
  vec2 p = vec2(q.x * 2.6 + seed, q.y * 2.2 - rise);
  vec2 w = vec2(fbm(p + vec2(0.0, 3.1)), fbm(p + vec2(5.2, 1.7)));
  float d = fbm(p + 1.8 * (w - 0.5) + vec2(0.0, -rise * 0.4));
  float width = mix(0.10, 0.46, smoothstep(0.0, 1.0, vUv.y)) * (0.8 + 0.4 * w.x);
  float body = 1.0 - smoothstep(width * 0.35, width, abs(q.x + (w.y - 0.5) * 0.28 * vUv.y));
  float tall = smoothstep(0.0, 0.18, vUv.y) * (1.0 - smoothstep(0.55, 1.0, vUv.y));
  float a = smoothstep(0.38, 0.78, d) * body * tall * fade;
  vec3 col = mix(vec3(0.55, 0.62, 0.38), vec3(0.74, 0.78, 0.6), d);
  gl_FragColor = vec4(col, a * 0.5);
}`;

interface Fly { body: InstancedMesh; wings: InstancedMesh[]; r: Vector3; w: Vector3; p: Vector3; lift: number; dart: number }
interface Wisp { m: Mesh; mat: ShaderMaterial; at: number; x: number; z: number; rate: number; sway: number }

export class Aura {
  readonly root: TransformNode;
  private readonly flies: Fly[] = [];
  private readonly wisps: Wisp[] = [];
  private readonly parts: Mesh[] = [];
  private t = 0;

  constructor(scene: Scene, parent: TransformNode, private readonly tall = 1.7) {
    this.root = new TransformNode('aura', scene);
    this.root.parent = parent;
    const keep = (m: Mesh): Mesh => { m.isPickable = false; m.parent = this.root; this.parts.push(m); return m; };
    // the flies: a black body and two pale wings
    const dark = new StandardMaterial('flyBody', scene);
    dark.diffuseColor = Color3.FromHexString('#0c0a08');
    dark.emissiveColor = Color3.FromHexString('#1a1612');
    dark.specularColor = Color3.Black();
    dark.metadata = { noGlow: true };
    const wing = new StandardMaterial('flyWing', scene);
    wing.diffuseColor = wing.emissiveColor = Color3.FromHexString('#cfe4ee');
    wing.specularColor = Color3.Black();
    wing.alpha = 0.7;
    wing.backFaceCulling = false;
    wing.metadata = { noGlow: true };
    const body = keep(MeshBuilder.CreateSphere('fly', { diameterX: 0.04, diameterY: 0.028, diameterZ: 0.028, segments: 6 }, scene));
    body.material = dark;
    const blade = keep(MeshBuilder.CreatePlane('flyWingMesh', { width: 0.045, height: 0.02 }, scene));
    blade.material = wing;
    body.setEnabled(false);
    blade.setEnabled(false);
    for (let i = 0; i < FLIES; i++) {
      const b = body.createInstance(`fly${i}`);
      b.parent = this.root;
      const wings = [1, -1].map((s) => {
        const w = blade.createInstance(`flyWing${i}`);
        w.parent = b;
        w.position.set(0, 0.013, s * 0.015);
        return w;
      });
      this.flies.push({
        body: b, wings,
        r: new Vector3(0.28 + Math.random() * 0.42, 0.18 + Math.random() * 0.4, 0.28 + Math.random() * 0.42),
        w: new Vector3(2.2 + Math.random() * 3.4, 1.7 + Math.random() * 3.0, 2.6 + Math.random() * 3.6),
        p: new Vector3(Math.random() * 6.3, Math.random() * 6.3, Math.random() * 6.3),
        lift: 0.35 + Math.random() * 0.95, dart: Math.random() * 6,
      });
    }
    // the smell: thin smoke. Soft, drifting plumes drawn by a shader (warped noise that rises and thins out), on cards that turn to the viewer
    for (let i = 0; i < WISPS; i++) {
      const m = keep(MeshBuilder.CreatePlane(`stink${i}`, { width: 0.5, height: 0.9 }, scene));
      const mat = new ShaderMaterial(`smoke${i}`, scene, { vertexSource: SMOKE_VS, fragmentSource: SMOKE_FS }, {
        attributes: ['position', 'uv'], uniforms: ['worldViewProjection', 'time', 'seed', 'fade'], needAlphaBlending: true });
      mat.backFaceCulling = false;
      mat.disableDepthWrite = true;
      mat.metadata = { noGlow: true };
      mat.setFloat('seed', Math.random() * 40);
      mat.setFloat('fade', 0);
      m.material = mat;
      m.billboardMode = Mesh.BILLBOARDMODE_ALL;
      const a = (i / WISPS) * Math.PI * 2 + Math.random();
      this.wisps.push({ m, mat, at: i / WISPS, x: Math.cos(a) * (0.2 + Math.random() * 0.2), z: Math.sin(a) * (0.2 + Math.random() * 0.2), rate: 0.14 + Math.random() * 0.06, sway: Math.random() * 6 });
    }
  }

  show(on: boolean): void {
    this.root.setEnabled(on);
  }

  update(dt: number): void {
    this.t += dt;
    const t = this.t, h = this.tall;
    for (const f of this.flies) {
      f.dart -= dt;
      // (now and then it darts off somewhere else)
      const k = f.dart < 0 ? (f.dart = 0.6 + Math.random() * 1.4, Math.random() * 6) : 0;
      if (k) f.p.x += k;
      const x = Math.sin(t * f.w.x + f.p.x) * f.r.x, y = h * 0.55 + f.lift * 0.25 + Math.sin(t * f.w.y + f.p.y) * f.r.y * 1.2, z = Math.cos(t * f.w.z + f.p.z) * f.r.z;
      const was = f.body.position;
      const dx = x - was.x, dz = z - was.z;
      f.body.position.set(x, y, z);
      if (dx * dx + dz * dz > 1e-8) f.body.rotation.y = Math.atan2(-dz, dx);
      const flap = Math.sin(t * 90 + f.p.x) * 0.9;
      f.wings[0]!.rotation.x = 0.4 + flap;
      f.wings[1]!.rotation.x = -0.4 - flap;
    }
    for (const w of this.wisps) {
      w.at = (w.at + dt * w.rate) % 1;
      const k = w.at;
      w.m.position.set(w.x + Math.sin(t * 1.6 + w.sway) * 0.08, h * (0.18 + 0.9 * k), w.z + Math.cos(t * 1.3 + w.sway) * 0.08);
      w.m.scaling.setAll(0.8 + k * 0.6);
      w.mat.setFloat('time', t + w.sway * 3);
      w.mat.setFloat('fade', Math.min(1, k * 3) * Math.min(1, (1 - k) * 1.6));
    }
  }

  dispose(): void {
    for (const m of this.parts) m.dispose(false, false);
    this.root.dispose();
  }
}
