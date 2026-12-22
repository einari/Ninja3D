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
  /** Radius of a break (metres) */
  breakRadius = 380;
  /** The layer: its underside and top (metres), the size of its billows, how much of the sky it covers */
  base = 300;
  top = 1100;
  scale = 1;
  cover = 0.66;
  /** Towards the light that falls through the breaks (the shafts) */
  shaftDir = new Vector3(0.62, 0.76, 0.18).normalize();
  /** How far the clouds and the haze reach (metres) */
  far = 9000;
  /**
   * A beam of light from above onto the layer (the cloud sea of gSEQ11): x, z where it falls, its radius;
   * 0 radius = none. Lights the haze above the clouds in a slanting column, and the tops under it.
   */
  beam = [0, 0, 0];
  /**
   * Above 0: not the marched clouds but the sky of gSEQ1_LAYER1 as it is painted - a dark deck over a band of clear
   * night sky, the deck's edge in billows, four openings in it where the light stands in a lattice. The number
   * is the azimuth (Blender's, radians) of the painting's left edge. `show()` sets it back to 0.
   */
  painted = 0;
  /**
   * The cloud mountain of gSEQ11_CLOUDS he rises in front of: its peak in the moon, the light fanning down from
   * it. The number is the row of the painting at the top of the 256-row screen; null: off. `show()` turns it off.
   */
  crown: number | null = null;

  constructor(readonly scene: Scene) {
    Effect.ShadersStore['stormSkyVertexShader'] = VERT;
    Effect.ShadersStore['stormSkyFragmentShader'] = FRAG;
    this.mesh = MeshBuilder.CreateSphere('stormSky', { diameter: 3600, segments: 24, sideOrientation: Mesh.BACKSIDE }, scene);
    this.mesh.infiniteDistance = true;
    this.mesh.isPickable = false;
    this.mesh.alwaysSelectAsActiveMesh = true;
    const m = (new ShaderMaterial('stormSky', scene, { vertex: 'stormSky', fragment: 'stormSky' }, {
      attributes: ['position'],
      uniforms: ['world', 'viewProjection', 'eye', 'time', 'flash', 'moon', 'shade', 'haze', 'moonDir', 'breaks', 'nBreaks',
        'layer', 'shaftDir', 'beam', 'breakRadius', 'painted', 'crown'],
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
      e.setFloat4('layer', this.base, this.top, this.scale, this.cover);
      e.setFloat4('shaftDir', this.shaftDir.x, this.shaftDir.y, this.shaftDir.z, this.far);
      e.setFloat3('beam', this.beam[0]!, this.beam[1]!, this.beam[2]!);
      e.setFloat('breakRadius', this.breakRadius);
      e.setFloat('painted', this.painted);
      e.setFloat2('crown', this.crown === null ? 0 : 1, this.crown ?? 0);
    });
    this.mesh.material = m;
    this.mesh.setEnabled(false);
  }

  show(on = true): this {
    this.painted = 0;
    this.crown = null;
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
uniform float breakRadius;
// layer: base, top, scale, cover. shaftDir: towards the light through the breaks, and how far (w).
// beam: x, z, radius of a beam from above (0: none)
uniform vec4 layer;
uniform vec4 shaftDir;
uniform vec3 beam;
uniform float painted;
uniform vec2 crown;
uniform sampler3D noise;

float hash12(vec2 p) { vec3 p3 = fract(vec3(p.xyx) * 0.1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }

/** How much of the sky is cloud at a place on the ground plane: everywhere, but at the breaks */
float coverage(vec2 xz) {
  float c = layer.w + 0.4 * (texture(noise, vec3(xz / (7000.0 * layer.z), 0.3)).r - 0.5);
  for (int i = 0; i < 4; i++) {
    if (i >= nBreaks) break;
    vec2 d = (xz - breaks[i]) / breakRadius;
    c -= 0.9 * exp(-dot(d, d));
  }
  return clamp(c, 0.0, 1.0);
}

float remap(float v, float a, float b, float c, float d) { return c + (v - a) / (b - a) * (d - c); }

/** Cloud density at p (metres); without the detail for the light march */
float density(vec3 p, float fine) {
  float S = layer.z;
  vec3 q = p + vec3(time * 6.0, 0.0, time * 2.0) * S;
  // the underside lumpy, rolling down in curls; the top billowing up
  float lumps = texture(noise, q / (vec3(1400.0, 600.0, 1400.0) * S)).g;
  float base = layer.x - 0.2 * (layer.y - layer.x) * lumps;
  float h = (p.y - base) / (layer.y - base);
  if (h < 0.0 || h > 1.0) return 0.0;
  float grad = smoothstep(0.0, 0.12, h) * smoothstep(1.0, 0.55, h);
  vec4 n = texture(noise, q / (1700.0 * S));
  float shape = n.r * 0.55 + n.g * 0.45;
  // (not a remap to 0..1 over the coverage: at a break the coverage goes to nothing and the remap to a cliff,
  // which left grains of full cloud a few metres across in the break, lit bright and hit by one ray in three)
  float cov = coverage(p.xz);
  float d = (shape * grad - (1.0 - cov)) / max(cov, 0.3);
  if (fine > 0.0 && d > 0.0) {
    float e = texture(noise, q / (640.0 * S) + vec3(0.0, time * 0.004, 0.0)).g;
    d = remap(d, (1.0 - e) * 0.25 * fine, 1.0, 0.0, 1.0);
  }
  // a soft onset: a wisp thinner than a step is either hit or missed by a ray, and its neighbour on the screen
  // decides otherwise, which drew the pattern of the jitter in every thin lit edge
  d = clamp(d, 0.0, 1.0);
  // (thin enough that the lit skin of a cloud, one mean free path deep, is deeper than a step of the march:
  // at 0.05 it was 20 m under 58 m steps, and every edge by a break sparkled with the rays that happened on it)
  return d * smoothstep(0.0, 0.22, d) * 0.02 / S;
}

/** Light reaching p through the cloud above it, towards the light (5 steps) */
float lightTo(vec3 p) {
  float od = 0.0;
  float step = 70.0 * layer.z;
  vec3 s = p;
  for (int i = 0; i < 5; i++) {
    s += shaftDir.xyz * step;
    od += density(s, 0.0) * step;
    step *= 1.7;
  }
  return exp(-od * 2.4);
}

/** Inside the beam from above at q: the column, slanting along the light */
float inBeam(vec3 q) {
  if (beam.z <= 0.0) return 0.0;
  float up = max(0.0, q.y - layer.y);
  vec2 at = q.xz - shaftDir.xz / shaftDir.y * up;
  // it narrows towards the sky it comes from, soft at its edges
  float r = length(at - beam.xy) / (beam.z * (1.0 - 0.5 * clamp(up / 300.0, 0.0, 1.0)));
  return smoothstep(1.0, 0.15, r) * (0.75 + 0.25 * texture(noise, vec3(at / 40.0, up / 200.0)).r);
}

/** A colour as the screen is to show it, to linear light */
vec3 scr(float r, float g, float b) { return pow(vec3(r, g, b) / 255.0, vec3(2.2)); }

/**
 * gSEQ1_LAYER1 as painted, by azimuth (Blender's: from +x towards +y, radians) and elevation: 700 pixels across
 * 82 degrees, 490 pixels a radian. Counted colours: the deck #07072b with curls of #070b33, #070f37, #07133f; its
 * edge in the blues #001747, #0f2753, #1b2f5b; the clear sky under it #2b3b5f; the light in the openings #3b4767
 * and #4b536b. The openings stand at pixels 130, 290, 480 and 640 of the 700: two tall (0.19 rad), two lower.
 */
vec3 paintedSky(vec3 dir) {
  // (radians along the painting from its left edge: it scrolls by itself in 1996, a little slower than the city)
  float a = painted - atan(-dir.z, dir.x);
  float e = asin(clamp(dir.y, -1.0, 1.0));
  vec3 clear = scr(43.0, 59.0, 95.0);
  if (e < 0.0) return clear;
  // curls: the edge of everything is warped by slow noise, so no line is straight
  vec3 w = texture(noise, vec3(a * 1.3, e * 2.6, 0.21)).rgb - 0.5;
  vec3 w2 = texture(noise, vec3(a * 4.1, e * 8.0, 0.63)).rgb - 0.5;
  float aw = a + 0.05 * w.r + 0.012 * w2.g;
  float ew = e + 0.035 * w.g + 0.012 * w2.r;
  // the four openings (azimuth, height, half width)
  float open = 0.0;
  float inOpen = 0.0;
  for (int i = 0; i < 4; i++) {
    vec3 m = i == 0 ? vec3(0.269, 0.19, 0.17) : i == 1 ? vec3(0.612, 0.125, 0.1) : i == 2 ? vec3(0.975, 0.19, 0.17) : vec3(1.313, 0.125, 0.1);
    float tri = max(0.0, 1.0 - abs(aw - m.x) / m.z);
    float h = m.y * pow(tri, 0.85);
    if (h > open) { open = h; inOpen = tri; }
  }
  // the deck's underside between them hangs in scallops
  float edge = max(open, 0.045 + 0.03 * sin(a * 9.0 + 1.3) * sin(a * 5.3) + 0.02 * w.b);
  float over = ew - edge;
  vec3 col;
  if (over > 0.0) {
    // the deck: darkest at the top, its billows a shade lighter where they turn down to the edge
    float curl = texture(noise, vec3(a * 2.2 + 0.3, e * 5.0, 0.8)).g;
    col = scr(7.0, 7.0, 43.0);
    if (over < 0.11 && curl > 0.52) col = scr(7.0, 11.0, 51.0);
    if (over < 0.07 && curl > 0.47) col = scr(7.0, 15.0, 55.0);
    if (over < 0.035) col = scr(7.0, 19.0, 63.0);
    if (over < 0.014) col = scr(0.0, 23.0, 71.0);
  } else {
    col = clear;
    float under = -over;
    // the rim of cloud just under the edge, in the blues
    if (under < 0.022) col = scr(15.0, 39.0, 83.0);
    else if (under < 0.04 + 0.02 * w2.b) col = scr(27.0, 47.0, 91.0);
    // strata lying along the horizon
    float strata = texture(noise, vec3(a * 1.1, e * 14.0, 0.45)).r;
    if (e < 0.07 && strata > 0.56) col = scr(27.0, 47.0, 91.0);
    // the light in an opening: a lattice of pale strokes slanting down from its top, densest high up
    if (inOpen > 0.0 && under > 0.012) {
      float lat = abs(texture(noise, vec3(a * 6.0 + e * 3.0, e * 9.0 - a * 2.0, 0.12)).r - 0.5);
      float lat2 = abs(texture(noise, vec3(a * 5.0 - e * 7.0, e * 6.0 + a * 4.0, 0.52)).g - 0.5);
      float k = smoothstep(0.0, 0.5, inOpen) * smoothstep(0.0, 0.05, e);
      if (min(lat, lat2) < 0.035 * k) col = scr(59.0, 71.0, 103.0);
      if (min(lat, lat2) < 0.014 * k && e > 0.05) col = scr(75.0, 83.0, 107.0);
    }
  }
  return col + flash * vec3(0.5, 0.55, 0.8) * (over > 0.0 ? 0.25 : 0.9);
}

/** Billows of a cloud's face at a place of the painting: large heaps with smaller ones on them */
float heaps(vec2 p) {
  vec3 q = vec3(p / 210.0, 0.37 + time * 0.0015);
  vec2 w = texture(noise, q * 0.9 + 0.13).rr - 0.5;
  q.xy += w * 0.22;
  return texture(noise, q).g * 0.62 + texture(noise, q * 2.3 + 0.4).g * 0.27 + texture(noise, q * 5.1 + 0.7).g * 0.11;
}

/**
 * gSEQ11_CLOUDS (320 x 320), in its own pixels, y down: a mountain of cloud against a plain night blue (#05143c),
 * its peak at (134, 70) white in the moon, its right shoulder falling in steps, a bank of paler cloud across its
 * foot; from the peak three rays fan down to the left, a dark one between two lit.
 */
vec3 cloudCrown(vec3 dir) {
  // (the camera of the shot: along -z, 0.27 rad down, 256 rows in 0.85 rad)
  vec3 f = vec3(0.0, -0.2667, -0.9638), u = vec3(0.0, 0.9638, -0.2667);
  float d = max(dot(dir, f), 0.05);
  vec2 p = vec2(160.0 + 283.0 * dir.x / d, crown.y + 128.0 - 283.0 * dot(dir, u) / d);
  vec2 drift = vec2(time * 1.1, 0.0);
  float edgeN = texture(noise, vec3((p + drift) / 260.0, 0.6)).r - 0.5;
  float edgeF = texture(noise, vec3((p + drift) / 90.0, 0.2)).g - 0.5;
  // the skyline of the mountain, row by column
  float x = p.x + 16.0 * edgeN;
  float ridge = 400.0;
  ridge = mix(ridge, 70.0, smoothstep(-70.0, 122.0, x) * 0.985 + 0.015 * step(118.0, x));
  if (x > 146.0) ridge = 70.0 + 28.0 * smoothstep(146.0, 160.0, x) + 14.0 * smoothstep(192.0, 204.0, x) + 44.0 * smoothstep(203.0, 236.0, x)
    + 18.0 * smoothstep(262.0, 300.0, x) + 34.0 * smoothstep(296.0, 330.0, x);
  float inside = p.y - ridge + 26.0 * edgeF;
  float body = smoothstep(-2.0, 7.0, inside);
  vec3 night = mix(scr(5.0, 20.0, 60.0), scr(4.0, 16.0, 50.0), smoothstep(0.35, 0.7, texture(noise, vec3((p + drift) / vec2(420.0, 160.0), 0.9)).r));
  // the face of it, lit from the peak: by the slope of its billows towards the light
  float h = heaps(p + drift);
  float hx = heaps(p + drift + vec2(3.0, 0.0)) - h, hy = heaps(p + drift + vec2(0.0, 3.0)) - h;
  vec2 toPeak = normalize(vec2(126.0, 40.0) - p);
  float slope = clamp(0.5 - dot(vec2(hx, hy), toPeak) * 6.5, 0.0, 1.0);
  float near = exp(-length((p - vec2(134.0, 78.0)) * vec2(1.0, 0.72)) / 74.0);
  float low = smoothstep(150.0, 250.0, p.y + 0.12 * p.x);
  vec3 dark = mix(scr(9.0, 30.0, 78.0), scr(25.0, 46.0, 92.0), low);
  vec3 lit = mix(scr(38.0, 58.0, 108.0), scr(112.0, 126.0, 146.0), clamp(near * 1.5, 0.0, 1.0));
  float crest = smoothstep(0.46, 0.90, slope) * smoothstep(0.30, 0.66, h) * (0.22 + 0.78 * clamp(near * 2.2 + 0.25 * low, 0.0, 1.0));
  vec3 cloud = mix(dark, lit, crest);
  // the snow-white peak
  float cap = smoothstep(26.0, 8.0, inside) * smoothstep(34.0, 14.0, abs(p.x - 134.0));
  cloud = mix(cloud, scr(108.0, 122.0, 138.0), cap * (0.75 + 0.25 * slope));
  // long wisps lying across its foot
  float wisp = texture(noise, vec3((p + drift * 1.6) / vec2(300.0, 74.0) + vec2(0.0, p.x / 700.0), 0.52)).g;
  cloud = mix(cloud, scr(48.0, 62.0, 106.0), smoothstep(0.56, 0.74, wisp) * low * 0.7);
  vec3 col = mix(night, cloud, body);
  // the rays
  float s = (p.y - 95.0) / 225.0;
  float soft = 1.2 + 5.0 * clamp(s, 0.0, 1.0);
  float e0 = mix(100.0, -92.0, s), e1 = mix(150.0, 53.0, s), e2 = mix(163.0, 95.0, s), e3 = mix(178.0, 145.0, s);
  float left = smoothstep(e0 - soft, e0 + soft, p.x) * smoothstep(e1 + soft, e1 - soft, p.x);
  float right = smoothstep(e2 - soft, e2 + soft, p.x) * smoothstep(e3 + soft, e3 - soft, p.x);
  float start = smoothstep(66.0, 100.0, p.y);
  float dust = 0.85 + 0.3 * (texture(noise, vec3(p.x / 90.0 + p.y / 200.0, p.y / 700.0 - time * 0.01, 0.3)).r - 0.5);
  float foot = smoothstep(160.0, 260.0, p.y);
  col += (left * (0.016 + 0.040 * foot) + right * (0.050 + 0.030 * foot)) * vec3(0.86, 0.95, 1.18) * start * dust;
  // (the shot's vignette and contrast take this much of it again)
  return col * 1.3;
}

void main() {
  vec3 dir = normalize(vWorld - eye);
  if (crown.x > 0.0) { gl_FragColor = vec4(cloudCrown(dir), 1.0); return; }
  if (painted > 0.0) { gl_FragColor = vec4(paintedSky(dir), 1.0); return; }
  float FAR = shaftDir.w;
  float el = dir.y;
  vec3 sky = mix(haze, vec3(0.012, 0.014, 0.09), smoothstep(-0.02, 0.35, el));
  bool above = eye.y > layer.y;
  if (!above && el < -0.002) { gl_FragColor = vec4(haze, 1.0); return; }
  if (above) sky = mix(haze, vec3(0.02, 0.03, 0.13), smoothstep(-0.05, 0.5, el));
  // where along its step a ray starts: interleaved gradient noise, a full step wide. (White noise half a step
  // wide left both its grain and the bands of the steps in the picture, standing still on the screen while the
  // sky scrolled behind them: a dirty window.)
  float jitter = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));

  // where the ray is inside the layer
  float tA, tB;
  if (abs(el) < 1e-4) { tA = 0.0; tB = 0.0; }
  else {
    float a = (layer.x - layer.z * 220.0 - eye.y) / el, b = (layer.y - eye.y) / el;
    tA = max(0.0, min(a, b));
    tB = min(FAR, max(a, b));
  }

  // --- the haze between us and the layer: lit where the light gets to it
  float tH = tB > tA ? tA : FAR * 0.6;
  if (!above) tH = min(tH, 5200.0);
  vec3 shaft = vec3(0.0);
  float trans = 1.0;
  {
    const int NS = 32;
    float dt = tH / float(NS);
    for (int i = 0; i < NS; i++) {
      float t = (float(i) + jitter) * dt;
      vec3 q = eye + dir * t;
      float lit, hz;
      if (above) {
        hz = 0.0012 / layer.z;
        lit = inBeam(q) * smoothstep(layer.y + 400.0, layer.y, q.y);
      } else {
        // rain and haze under the deck, in streaks; the light that comes down through the deck
        hz = 0.0005 * exp(-q.y / 500.0) * (0.5 + texture(noise, vec3(q.xz / 900.0, q.y / 3000.0)).r);
        float up = (layer.x - 100.0 - q.y) / shaftDir.y;
        vec3 e0 = q + shaftDir.xyz * max(up, 0.0);
        // light comes down where the deck is open, and that is all the shafts know of it: marched through the
        // cloud's own density, 32 steps of 160 m met its small holes by chance and dotted the sky with them
        lit = smoothstep(0.5, 0.08, coverage(e0.xz + shaftDir.xz * 300.0));
      }
      shaft += trans * hz * dt * lit * moon * 0.45;
      trans *= exp(-hz * dt * 0.12);
    }
  }

  // --- the clouds
  vec3 cl = vec3(0.0);
  float ta = 1.0;
  if (tB > tA) {
    const int NC = 176;
    float dt = (tB - tA) / float(NC);
    // the fine curls are 60 m and less: where the steps are longer than that (rays near the horizon, through
    // kilometres of cloud) they cannot be sampled, only hit by chance, so they are left out there
    float fine = smoothstep(55.0, 14.0, dt);
    for (int i = 0; i < NC; i++) {
      float t = tA + (float(i) + jitter) * dt;
      vec3 p = eye + dir * t;
      float d = density(p, fine);
      if (d > 0.0) {
        float L = lightTo(p);
        float hfrac = clamp((p.y - layer.x) / (layer.y - layer.x), 0.0, 1.0);
        float powder = 1.0 - exp(-d * 2.0 * dt);
        float b = above ? 0.35 + 3.0 * inBeam(p) : 1.0;
        vec3 c = shade * (0.3 + 0.5 * hfrac) + moon * L * L * L * (0.15 + 0.85 * powder) * 1.8 * b
               + flash * vec3(0.7, 0.75, 1.0) * (1.0 - hfrac) * 1.5;
        float a = 1.0 - exp(-d * dt);
        cl += ta * a * c;
        ta *= 1.0 - a;
        if (ta < 0.02) break;
      }
    }
    float fade = smoothstep(FAR * 0.55, FAR, tA);
    cl = mix(cl, haze * 0.7 * (1.0 - ta), fade);
  }
  vec3 col = (sky * ta + cl) * trans + shaft;
  gl_FragColor = vec4(col, 1.0);
}
`;
