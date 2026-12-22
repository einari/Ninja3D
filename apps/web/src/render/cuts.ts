// The cuts through the mutant (aSEQ21_CUT), as 1996 draws them: thin red lines that grow along him, then burst along
// their whole length into spikes and flying drops. Traced as curves on the picture of a camera that stands still, and
// drawn on a pane in front of him - behind his hands, which are nearer to us than it.
import { Constants, type Material, Mesh, MeshBuilder, Quaternion, type Scene, ShaderMaterial, Vector3, Vector4 } from '@babylonjs/core';

/** A curve over the picture: [x, y] from its top left corner, 0..1 */
export type Trace = readonly (readonly [number, number])[];

const MAX = 56;

const VS = `
precision highp float;
attribute vec3 position;
attribute vec2 uv;
uniform mat4 worldViewProjection;
varying vec2 vUv;
void main() { vUv = uv; gl_Position = worldViewProjection * vec4(position, 1.0); }`;

const FS = `
precision highp float;
uniform vec4 pts[${MAX}];       // x, y (in heights of the picture, y down), how far along its curve, the curve's number (-1: none)
uniform vec4 heads;             // how far each curve has grown
uniform vec4 state;             // the line's half width, the burst 0..1, a number that changes with each splash, seconds since the burst
varying vec2 vUv;
float h1(float n) { return fract(sin(n * 91.345) * 47453.545); }
void main() {
  vec2 q = vec2(vUv.x * 1.3333, 1.0 - vUv.y);
  float best = 9.0, along = 0.0, side = 1.0, id = 0.0;
  vec2 across = vec2(0.0, 1.0);
  for (int i = 0; i < ${MAX - 1}; i++) {
    vec4 a = pts[i], b = pts[i + 1];
    if (a.w < 0.0 || b.w < 0.0 || a.w != b.w) continue;
    float head = a.w < 0.5 ? heads.x : heads.y;
    if (a.z > head) continue;
    vec2 ab = b.xy - a.xy;
    float len = max(length(ab), 1e-5);
    float t = clamp(dot(q - a.xy, ab) / (len * len), 0.0, min(1.0, (head - a.z) / max(b.z - a.z, 1e-5)));
    vec2 to = q - (a.xy + ab * t);
    float d = length(to);
    if (d < best) { best = d; along = mix(a.z, b.z, t); side = sign(ab.x * to.y - ab.y * to.x); id = a.w; across = to; }
  }
  // the line, thin where it is growing
  float head = id < 0.5 ? heads.x : heads.y;
  float w = state.x * smoothstep(0.0, 0.05, head - along + 0.012);
  // the burst: a ragged wound, spikes out of it, one long one among many short, each leaning its own way
  float burst = state.y;
  if (burst > 0.0) {
    w += burst * (0.0025 + 0.0030 * h1(floor(along * 45.0) + state.z));
    for (int k = 0; k < 3; k++) {
      float cell = 0.024 + 0.023 * float(k);
      float lean = 0.7 * (h1(float(k) * 7.0 + side * 3.0 + floor(along / 0.2)) - 0.5);
      float s = (along + lean * best) / cell;
      float n = floor(s);
      float r = h1(n * 1.7 + side * 11.0 + float(k) * 31.0 + id * 53.0 + state.z);
      float reach = burst * (0.006 + 0.014 * r + (side < 0.0 ? 0.17 : 0.08) * pow(r, 8.0));
      w = max(w, best < reach && abs(fract(s) - 0.5) < (0.16 + 0.16 * h1(n + 3.0)) * pow(max(0.0, 1.0 - best / reach), 1.3) ? best + 0.001 : 0.0);
    }
  }
  float on = smoothstep(0.0012, -0.0004, best - w);
  // drops flung off: long splashes that fly out from the wound and fall
  float drops = 0.0;
  if (burst > 0.0) {
    for (int i = 0; i < ${MAX - 1}; i++) {
      vec4 a = pts[i], b = pts[i + 1];
      if (a.w < 0.0 || a.w != b.w) continue;
      float f = float(i);
      for (int j = 0; j < 2; j++) {
        float seed = f * 2.0 + float(j);
        float cyc = state.w * (1.1 + 0.9 * h1(seed + 5.0)) + (state.w > 0.55 ? h1(seed + 9.0) : 0.0);
        float turn = floor(cyc), life = fract(cyc);
        if (turn > 0.0 && h1(seed + turn * 3.0) < 0.45) continue;
        vec2 dir = normalize(b.xy - a.xy);
        vec2 out2 = vec2(dir.y, -dir.x) * (h1(seed + turn) < 0.7 ? 1.0 : -1.0) + dir * (h1(seed * 3.0 + turn) - 0.5) * 1.3;
        out2 = normalize(out2);
        float go = (0.05 + 0.22 * h1(seed + 2.0 + turn)) * (1.0 - pow(1.0 - life, 2.2));
        vec2 at = mix(a.xy, b.xy, h1(seed + 4.0)) + out2 * go + vec2(0.0, 0.10 * life * life);
        vec2 v = normalize(out2 + vec2(0.0, 0.8 * life));
        vec2 r = q - at;
        float l = dot(r, v), c = abs(dot(r, vec2(-v.y, v.x)));
        float size = (0.3 + 0.7 * h1(seed + 6.0)) * (1.0 - life);
        // a drop drawn out to a point behind
        float body = 0.0085 * size * clamp(1.0 + l / (0.075 * size + 0.001), 0.0, 1.0);
        drops = max(drops, step(c, body) * step(l, 0.004 * size));
      }
    }
  }
  float a = max(on, drops * step(0.02, burst));
  if (a < 0.02) discard;
  vec3 col = pow(mix(vec3(0.58, 0.0, 0.03), vec3(0.80, 0.0, 0.0), burst), vec3(2.2));
  gl_FragColor = vec4(col, a);
}`;

/** The curve through the points, smooth, in `n` steps, each with how far along it lies */
function smoothed(t: Trace, n: number): [number, number, number][] {
  const p = (i: number): readonly [number, number] => t[Math.max(0, Math.min(t.length - 1, i))]!;
  const out: [number, number, number][] = [];
  let s = 0;
  for (let k = 0; k <= n; k++) {
    const u = (k / n) * (t.length - 1), i = Math.min(t.length - 2, Math.floor(u)), f = u - i;
    const q = [0, 1].map((c) => {
      const a = p(i - 1)[c]!, b = p(i)[c]!, d = p(i + 1)[c]!, e = p(i + 2)[c]!;
      return 0.5 * (2 * b + (d - a) * f + (2 * a - 5 * b + 4 * d - e) * f * f + (3 * b - a - 3 * d + e) * f * f * f);
    });
    const x = q[0]! * (4 / 3), y = q[1]!;
    const last = out[k - 1];
    if (last) s += Math.hypot(x - last[0], y - last[1]);
    out.push([x, y, s]);
  }
  return out;
}

const BODY = 1;

/** Whatever wears this material leaves its mark in the stencil: the cuts are painted there and nowhere else. */
export function bodyMask(m: Material): void {
  Object.assign(m.stencil, { enabled: true, func: Constants.ALWAYS, funcRef: BODY, funcMask: 0xff, mask: 0xff,
    opStencilFail: Constants.KEEP, opDepthFail: Constants.KEEP, opStencilDepthPass: Constants.REPLACE });
}

export class Cuts {
  readonly mesh: Mesh;
  private readonly mat: ShaderMaterial;

  constructor(readonly scene: Scene) {
    this.mesh = MeshBuilder.CreatePlane('cuts', { size: 1 }, scene);
    this.mat = new ShaderMaterial('cuts', scene, { vertexSource: VS, fragmentSource: FS }, {
      attributes: ['position', 'uv'], uniforms: ['worldViewProjection', 'pts', 'heads', 'state'], needAlphaBlending: true });
    this.mat.backFaceCulling = false;
    this.mat.disableDepthWrite = true;
    this.mat.metadata = { noGlow: true };
    // (only where his body was drawn: see bodyMask)
    Object.assign(this.mat.stencil, { enabled: true, func: Constants.EQUAL, funcRef: BODY, funcMask: 0xff, mask: 0, opStencilDepthPass: Constants.KEEP });
    this.mesh.material = this.mat;
    this.mesh.isPickable = false;
    this.mesh.alwaysSelectAsActiveMesh = true;
    this.mesh.setEnabled(false);
  }

  hide(): void {
    this.mesh.setEnabled(false);
  }

  /**
   * Two curves, each grown to a share of its length (`grown`), `burst` 0..1 of the wound opened, `secs` since it did;
   * the pane stands `dist` metres in front of the camera.
   */
  show(curves: readonly [Trace, Trace], grown: readonly [number, number], burst: number, secs: number, dist: number): void {
    const cam = this.scene.activeCamera;
    if (!cam) return;
    const h = 2 * Math.tan(cam.fov / 2) * dist;
    const inv = cam.getViewMatrix(true).clone().invert();
    const rot = this.mesh.rotationQuaternion ?? (this.mesh.rotationQuaternion = new Quaternion());
    const at = new Vector3();
    inv.decompose(undefined, rot, at);
    this.mesh.position.copyFrom(at).addInPlace(Vector3.TransformNormal(new Vector3(0, 0, (this.scene.useRightHandedSystem ? -1 : 1) * dist), inv));
    this.mesh.scaling.set(h * this.scene.getEngine().getAspectRatio(cam), h, 1);
    const data: number[] = [];
    const heads = [0, 0];
    curves.forEach((t, i) => {
      const c = smoothed(t, i === 0 ? 37 : 16);
      heads[i] = grown[i]! * c[c.length - 1]![2] - (grown[i]! <= 0 ? 0.02 : 0);
      for (const [x, y, s] of c) data.push(x, y, s, i);
    });
    while (data.length < MAX * 4) data.push(0, 0, 0, -1);
    this.mat.setArray4('pts', data);
    this.mat.setVector4('heads', new Vector4(heads[0], heads[1], 0, 0));
    this.mat.setVector4('state', new Vector4(0.0022, burst, Math.floor(secs * 6) % 2, secs));
    this.mesh.setEnabled(true);
  }
}
