import {
  Color3,
  Constants,
  Effect,
  Mesh,
  MeshBuilder,
  RawTexture3D,
  ShaderMaterial,
  Texture,
  Vector3,
  type Scene,
} from '@babylonjs/core';

/**
 * The storm over the wasteland (gSEQ1_LAYER1), as weather: a deck of cloud 300 to 1,100 metres up, ray
 * marched through a volume of noise, lit by the moon above it. Its underside hangs in rolling curls towards
 * the horizon; at the four breaks of the painting moonlight falls through, and the shafts are light in the
 * haze under the deck where the clouds do not shadow it (the same march, towards the moon, at every step).
 * Lightning lights the deck from inside.
 *
 * It is drawn on a sphere round the camera before everything else (`mouthsFirst` ranks it first), without
 * depth, so the land and the city stand in front of it; beyond the far plane the sky shows the haze colour
 * the fog fades the plain to.
 */
export class StormSky {
  readonly mesh: Mesh;
  /** Seconds, for the drift */
  time = 0;
  /** Lightning in the clouds, 0..1 */
  flash = 0;
  /** Light of the moon on the clouds */
  moon = Color3.FromHexString('#7c8ee0');
  /** The shadowed undersides */
  shade = Color3.FromHexString('#070a3a');
  /** The haze at the horizon (the fog colour of the shot) */
  haze = Color3.FromHexString('#1a2452');
  /** Where the moon is (towards it) */
  moonDir = new Vector3(0.1, 0.55, 0.85).normalize();
  /** The breaks in the deck, as points on the ground plane (x, z) the light falls round */
  breaks: [number, number][] = [];

  constructor(readonly scene: Scene) {
    Effect.ShadersStore['stormSkyVertexShader'] = VERT;
    Effect.ShadersStore['stormSkyFragmentShader'] = FRAG;
    this.mesh = MeshBuilder.CreateSphere('stormSky', { diameter: 3600, segments: 24, sideOrientation: Mesh.BACKSIDE }, scene);
    this.mesh.infiniteDistance = true;
    this.mesh.isPickable = false;
    this.mesh.alwaysSelectAsActiveMesh = true;
    const m = (new ShaderMaterial('stormSky', scene, { vertex: 'stormSky', fragment: 'stormSky' }, {
      attributes: ['position'],
      uniforms: ['world', 'viewProjection', 'eye', 'time', 'flash', 'moon', 'shade', 'haze', 'moonDir', 'breaks', 'nBreaks'],
      samplers: ['noise'],
    }));
    m.disableDepthWrite = true;
    m.backFaceCulling = false;
    m.setTexture('noise', noiseTexture(scene));
    m.onBindObservable.add(() => {
      const e = m.getEffect();
      const cam = scene.activeCamera;
      if (!e || !cam) return;
      e.setVector3('eye', cam.globalPosition);
      e.setFloat('time', this.time);
      e.setFloat('flash', this.flash);
      e.setColor3('moon', this.moon);
      e.setColor3('shade', this.shade);
      e.setColor3('haze', this.haze);
      e.setVector3('moonDir', this.moonDir);
      const b = new Float32Array(8);
      this.breaks.slice(0, 4).forEach(([x, z], i) => b.set([x, z], i * 2));
      e.setFloatArray2('breaks', b);
      e.setInt('nBreaks', Math.min(4, this.breaks.length));
    });
    this.mesh.material = m;
    this.mesh.setEnabled(false);
  }

  show(on = true): this {
    this.mesh.setEnabled(on);
    return this;
  }
}

/**
 * The noise the clouds are cut from: 64³, tiling. R: smooth noise of three octaves (the large forms),
 * G: inverted cellular noise of three octaves (the billows and curls of the surface).
 */
function noiseTexture(scene: Scene): RawTexture3D {
  const N = 64;
  const data = new Uint8Array(N * N * N * 4);
  const hash = (x: number, y: number, z: number, s: number): number => {
    let h = (x * 374761393 + y * 668265263 + z * 2147483647 + s * 1274126177) | 0;
    h = Math.imul(h ^ (h >>> 13), 1274126177);
    return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
  };
  const value = (x: number, y: number, z: number, P: number, s: number): number => {
    // smooth value noise on a lattice of period P cells over the tile
    const fx = (x / N) * P, fy = (y / N) * P, fz = (z / N) * P;
    const ix = Math.floor(fx), iy = Math.floor(fy), iz = Math.floor(fz);
    const ux = fx - ix, uy = fy - iy, uz = fz - iz;
    const sx = ux * ux * (3 - 2 * ux), sy = uy * uy * (3 - 2 * uy), sz = uz * uz * (3 - 2 * uz);
    const h = (a: number, b: number, c: number): number => hash(((ix + a) % P + P) % P, ((iy + b) % P + P) % P, ((iz + c) % P + P) % P, s);
    const l = (a: number, b: number, t: number): number => a + (b - a) * t;
    return l(l(l(h(0, 0, 0), h(1, 0, 0), sx), l(h(0, 1, 0), h(1, 1, 0), sx), sy),
      l(l(h(0, 0, 1), h(1, 0, 1), sx), l(h(0, 1, 1), h(1, 1, 1), sx), sy), sz);
  };
  const cells = (C: number, s: number): Float32Array => {
    const pts = new Float32Array(C * C * C * 3);
    for (let i = 0; i < C * C * C; i++) for (let k = 0; k < 3; k++) pts[i * 3 + k] = hash(i, k, C, s);
    return pts;
  };
  const worley = (x: number, y: number, z: number, C: number, pts: Float32Array): number => {
    const fx = (x / N) * C, fy = (y / N) * C, fz = (z / N) * C;
    const ix = Math.floor(fx), iy = Math.floor(fy), iz = Math.floor(fz);
    let best = 9;
    for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) for (let c = -1; c <= 1; c++) {
      const cx = ix + a, cy = iy + b, cz = iz + c;
      const w = (((cx % C) + C) % C) + ((((cy % C) + C) % C) + (((cz % C) + C) % C) * C) * C;
      const dx = cx + pts[w * 3]! - fx, dy = cy + pts[w * 3 + 1]! - fy, dz = cz + pts[w * 3 + 2]! - fz;
      best = Math.min(best, dx * dx + dy * dy + dz * dz);
    }
    return Math.sqrt(best);
  };
  const p4 = cells(4, 1), p8 = cells(8, 2), p16 = cells(16, 3);
  for (let z = 0; z < N; z++) for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    const v = value(x, y, z, 4, 7) * 0.55 + value(x, y, z, 8, 8) * 0.3 + value(x, y, z, 16, 9) * 0.15;
    const w = (1 - Math.min(1, worley(x, y, z, 4, p4))) * 0.55 + (1 - Math.min(1, worley(x, y, z, 8, p8))) * 0.3 + (1 - Math.min(1, worley(x, y, z, 16, p16))) * 0.15;
    const o = ((z * N + y) * N + x) * 4;
    data[o] = Math.round(Math.max(0, Math.min(1, v)) * 255);
    data[o + 1] = Math.round(Math.max(0, Math.min(1, w)) * 255);
    data[o + 2] = 0;
    data[o + 3] = 255;
  }
  const t = new RawTexture3D(data, N, N, N, Constants.TEXTUREFORMAT_RGBA, scene, true, false, Texture.TRILINEAR_SAMPLINGMODE);
  t.wrapU = t.wrapV = t.wrapR = Texture.WRAP_ADDRESSMODE;
  return t;
}

const VERT = /* glsl */ `
precision highp float;
attribute vec3 position;
uniform mat4 world;
uniform mat4 viewProjection;
varying vec3 vWorld;
void main() {
  vec4 w = world * vec4(position, 1.0);
  vWorld = w.xyz;
  gl_Position = viewProjection * w;
}
`;

const FRAG = /* glsl */ `
precision highp float;
precision highp sampler3D;
varying vec3 vWorld;
uniform vec3 eye;
uniform float time;
uniform float flash;
uniform vec3 moon;
uniform vec3 shade;
uniform vec3 haze;
uniform vec3 moonDir;
uniform vec2 breaks[4];
uniform int nBreaks;
uniform sampler3D noise;

const float BASE = 300.0;
const float TOP = 1100.0;
const float FAR = 9000.0;
/** The light that falls through the breaks: the moon high above the deck */
// (from high on the left as we look out over the plain, so the shafts slant down to the right, as painted)
const vec3 SHAFT = vec3(0.62, 0.76, 0.18);

float hash12(vec2 p) { vec3 p3 = fract(vec3(p.xyx) * 0.1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }

/** How much of the sky is cloud at a place on the ground plane: everywhere, but at the breaks */
float coverage(vec2 xz) {
  float c = 0.66 + 0.4 * (texture(noise, vec3(xz / 7000.0, 0.3)).r - 0.5);
  for (int i = 0; i < 4; i++) {
    if (i >= nBreaks) break;
    vec2 d = (xz - breaks[i]) / vec2(380.0, 380.0);
    c -= 0.9 * exp(-dot(d, d));
  }
  return clamp(c, 0.0, 1.0);
}

float remap(float v, float a, float b, float c, float d) { return c + (v - a) / (b - a) * (d - c); }

/** Cloud density at p (metres); cheap: without the detail (for the light march) */
float density(vec3 p, bool detail) {
  vec3 wind = vec3(time * 6.0, 0.0, time * 2.0);
  vec3 q = p + wind;
  // the underside: lower and lumpier, rolling down in curls; the deck rises a little with distance
  float lumps = texture(noise, q / vec3(1400.0, 600.0, 1400.0)).g;
  float base = BASE - 180.0 * lumps;
  float h = (p.y - base) / (TOP - base);
  if (h < 0.0 || h > 1.0) return 0.0;
  float grad = smoothstep(0.0, 0.12, h) * smoothstep(1.0, 0.55, h);
  vec4 n = texture(noise, q / 1700.0);
  float shape = n.r * 0.55 + n.g * 0.45;
  float cov = coverage(p.xz);
  float d = remap(shape * grad, 1.0 - cov, 1.0, 0.0, 1.0);
  if (detail && d > 0.0) {
    float e = texture(noise, q / 640.0 + vec3(0.0, time * 0.004, 0.0)).g;
    d = remap(d, (1.0 - e) * 0.25, 1.0, 0.0, 1.0);
  }
  return clamp(d, 0.0, 1.0) * 0.05;
}

/** Light reaching p from the moon, through the cloud above (4 steps) */
float lightTo(vec3 p) {
  float od = 0.0;
  float step = 70.0;
  vec3 s = p;
  for (int i = 0; i < 5; i++) {
    s += SHAFT * step;
    od += density(s, false) * step;
    step *= 1.7;
  }
  return exp(-od * 0.9);
}

void main() {
  vec3 dir = normalize(vWorld - eye);
  // the sky behind the clouds: the haze at the horizon to the night above
  float el = dir.y;
  vec3 sky = mix(haze, vec3(0.012, 0.014, 0.09), smoothstep(-0.02, 0.35, el));
  vec3 col = sky;
  if (el < -0.002) { gl_FragColor = vec4(haze, 1.0); return; }
  float jitter = hash12(gl_FragCoord.xy);

  // --- the haze under the deck: moonlight where the clouds let it through (the shafts)
  float tBase = (BASE - 150.0 - eye.y) / max(el, 0.004);
  float tH = min(tBase, 5200.0);
  vec3 shaft = vec3(0.0);
  float trans = 1.0;
  {
    const int NS = 20;
    float dt = tH / float(NS);
    for (int i = 0; i < NS; i++) {
      float t = (float(i) + jitter) * dt;
      vec3 q = eye + dir * t;
      // rain and haze under the deck, in streaks
      float hz = 0.0005 * exp(-q.y / 500.0) * (0.5 + texture(noise, vec3(q.xz / 900.0, q.y / 3000.0)).r);
      // the light falling to q: up through the deck towards the moon (where it enters the deck, three looks)
      float up = (BASE - 100.0 - q.y) / SHAFT.y;
      vec3 e0 = q + SHAFT * max(up, 0.0);
      float od = density(e0 + SHAFT * 120.0, false) * 300.0 + density(e0 + SHAFT * 420.0, false) * 400.0
               + density(e0 + SHAFT * 820.0, false) * 400.0;
      float lit = exp(-od * 1.5);
      shaft += trans * hz * dt * lit * moon * 0.9;
      trans *= exp(-hz * dt * 0.12);
    }
  }

  // --- the clouds
  vec3 cl = vec3(0.0);
  float ta = 1.0;
  if (el > 0.0) {
    float t0 = max(0.0, (BASE - 170.0 - eye.y) / el);
    float t1 = min(FAR, (TOP - eye.y) / el);
    if (t1 > t0) {
      const int NC = 96;
      float dt = (t1 - t0) / float(NC);
      for (int i = 0; i < NC; i++) {
        float t = t0 + (float(i) + jitter) * dt;
        vec3 p = eye + dir * t;
        float d = density(p, true);
        if (d > 0.0) {
          float L = lightTo(p);
          // light scattered towards us: the moon through the cloud above, a powder darkening deep inside,
          // the dark blue of the night in the shadows, lightning from within
          float hfrac = clamp((p.y - BASE) / (TOP - BASE), 0.0, 1.0);
          float powder = 1.0 - exp(-d * 2.0 * dt);
          vec3 c = shade * (0.3 + 0.5 * hfrac) + moon * L * L * L * (0.15 + 0.85 * powder) * 1.8 + flash * vec3(0.7, 0.75, 1.0) * (1.0 - hfrac) * 1.5;
          float a = 1.0 - exp(-d * dt);
          cl += ta * a * c;
          ta *= 1.0 - a;
          if (ta < 0.02) break;
        }
      }
      // far off the deck fades into the haze
      float fade = smoothstep(FAR * 0.55, FAR, t0);
      cl = mix(cl, haze * 0.7 * (1.0 - ta), fade);
    }
  }
  col = (col * ta + cl) * trans + shaft;
  gl_FragColor = vec4(col, 1.0);
}
`;
