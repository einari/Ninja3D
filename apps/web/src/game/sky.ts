// The night skies of Core (Core3D, game/render/sky.ts): torn layers of cloud, drifting.
import {
  Color3,
  Constants,
  Effect,
  Mesh,
  MeshBuilder,
  Scene,
  ShaderMaterial,
  Vector3,
  type Camera,
} from '@babylonjs/core';

/** Value noise shared by the sky, cloud, fire and light shaders */
export const NOISE = `
float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float noise(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}
float fbm(vec2 p) {
  float v = 0.0, a = 0.5;
  for (int i = 0; i < 5; i++) { v += a * noise(p); p = mat2(1.6, 1.2, -1.2, 1.6) * p; a *= 0.5; }
  return v;
}
vec3 lin(vec3 c) { return pow(c, vec3(2.2)); }
`;

const VERTEX = `
precision highp float;
attribute vec3 position;
attribute vec3 normal;
attribute vec2 uv;
uniform mat4 world;
uniform mat4 viewProjection;
varying vec3 vPos;
varying vec3 vLocal;
varying vec3 vNormal;
varying vec2 vUV;
void main() {
  vec4 p = world * vec4(position, 1.0);
  vPos = p.xyz;
  vLocal = position;
  vNormal = mat3(world) * normal;
  vUV = uv;
  gl_Position = viewProjection * p;
}`;

/** A material from a fragment shader; varyings vPos, vLocal, vNormal, vUV */
export function fxMaterial(
  scene: Scene, name: string, fragment: string, uniforms: string[] = [], o: { samplers?: string[]; blend?: 'add' | 'alpha' | 'premultiplied'; twoSided?: boolean } = {},
): ShaderMaterial {
  Effect.ShadersStore[`${name}VertexShader`] = VERTEX;
  Effect.ShadersStore[`${name}FragmentShader`] = `precision highp float;
varying vec3 vPos; varying vec3 vLocal; varying vec3 vNormal; varying vec2 vUV;
uniform float time;
${NOISE}${fragment}`;
  const m = new ShaderMaterial(name, scene, name, {
    attributes: ['position', 'normal', 'uv'],
    uniforms: ['world', 'viewProjection', 'time', ...uniforms],
    samplers: o.samplers ?? [],
    needAlphaBlending: !!o.blend,
  });
  m.backFaceCulling = !o.twoSided;
  if (o.blend) {
    m.alphaMode = { add: Constants.ALPHA_ADD, alpha: Constants.ALPHA_COMBINE, premultiplied: Constants.ALPHA_PREMULTIPLIED }[o.blend];
    m.disableDepthWrite = true;
  }
  m.setFloat('time', 0);
  return m;
}

export interface SkyPalette {
  /** Colours of the cloud layers from the highest to the lowest */
  layers: [string, string, string, string, string];
  /** Light on the torn upper edges of the clouds */
  edge: string;
  /** Moon colour, or none */
  moon?: string;
  /** Direction to the moon */
  moonDir?: [number, number, number];
  stars?: number;
  strength?: number;
}

export const MAGENTA_NIGHT: SkyPalette = {
  layers: ['#4a1a42', '#3c1436', '#2a0f30', '#190924', '#0a0410'],
  edge: '#7a2c5c',
};

/**
 * The night sky of the game: torn layers of cloud, magenta above and black
 * towards the horizon, as painted for the 1996 intro and rooftops, drifting.
 */
export class NightSky {
  readonly mesh: Mesh;
  readonly material: ShaderMaterial;
  /** Wind speed of the clouds */
  wind = 1;
  private t = 0;

  constructor(
    readonly scene: Scene,
    camera: Camera,
    p: SkyPalette = MAGENTA_NIGHT,
  ) {
    const m = (this.material = fxMaterial(scene, 'nightSky', `
uniform vec3 c0; uniform vec3 c1; uniform vec3 c2; uniform vec3 c3; uniform vec3 c4;
uniform vec3 edge; uniform vec3 moon; uniform vec3 moonDir; uniform float stars; uniform float strength; uniform float lift;
void main() {
  vec3 d = normalize(vLocal);
  float az = atan(d.x, d.z);
  float e = d.y + lift;
  // seamless round the horizon
  vec2 ring = vec2(sin(az), cos(az));
  float m = max(dot(d, moonDir), 0.0);
  vec3 col = c0 * (0.75 + 0.5 * clamp(e, 0.0, 1.0));
  vec2 sp = vec2(az * 60.0, d.y * 60.0);
  float st = step(0.994, hash(floor(sp))) * smoothstep(0.45, 0.0, length(fract(sp) - 0.5)) * stars * smoothstep(0.1, 0.5, e);
  col += st;
  col += moon * (smoothstep(0.9992, 0.9995, m) * 1.6 + pow(m, 900.0) * 0.5 + pow(m, 60.0) * 0.16);
  for (int i = 0; i < 9; i++) {
    float f = float(i) / 8.0;
    float s = float(i) * 7.31;
    float h = mix(0.62, 0.02, pow(f, 0.8));
    vec2 q = ring * (1.3 + 1.7 * f) + vec2(s, time * 0.004 * (1.0 + f));
    float top = h + (fbm(q + s) - 0.5) * 0.30 * (1.0 - 0.55 * f) + (noise(ring * 17.0 + s) - 0.5) * 0.018;
    float a = smoothstep(top + 0.006 + 0.02 * (1.0 - f), top - 0.004, e);
    vec3 c = f < 0.25 ? mix(c0, c1, f * 4.0) : f < 0.5 ? mix(c1, c2, f * 4.0 - 1.0) : f < 0.75 ? mix(c2, c3, f * 4.0 - 2.0) : mix(c3, c4, f * 4.0 - 3.0);
    // streaks pulled out by the wind, light on the torn edge
    float streak = fbm(vec2(az * 3.0 + s + time * 0.01, e * 34.0 + s));
    c *= 0.72 + 0.56 * streak;
    c += (edge + moon * pow(m, 8.0) * 0.5) * exp(-max(top - e, 0.0) * 46.0) * (0.42 - 0.34 * f) * (0.4 + streak);
    col = mix(col, c, a * (0.94 - 0.2 * streak));
  }
  gl_FragColor = vec4(col * strength, 1.0);
}`, ['c0', 'c1', 'c2', 'c3', 'c4', 'edge', 'moon', 'moonDir', 'stars', 'strength', 'lift']));
    m.disableDepthWrite = true;
    const c = (h: string) => Color3.FromHexString(h).toLinearSpace();
    p.layers.forEach((h, i) => m.setColor3(`c${i}`, c(h)));
    m.setColor3('edge', c(p.edge));
    m.setColor3('moon', p.moon ? c(p.moon) : Color3.Black());
    m.setVector3('moonDir', new Vector3(...(p.moonDir ?? [0.3, 0.45, -0.84])).normalize());
    m.setFloat('stars', p.stars ?? 0);
    m.setFloat('strength', p.strength ?? 1.5);
    m.setFloat('lift', 0);
    const s = (this.mesh = MeshBuilder.CreateSphere('nightSky', { diameter: 2, segments: 24, sideOrientation: Mesh.BACKSIDE }, scene));
    s.material = m;
    s.scaling.setAll(Math.min(900, camera.maxZ * 0.94)); // inside the camera's reach
    s.isPickable = false;
    s.alwaysSelectAsActiveMesh = true;
    s.applyFog = false;
    s.renderingGroupId = 0;
    s.alphaIndex = -1;
    const tick = scene.onBeforeRenderObservable.add(() => {
      this.t += (scene.getEngine().getDeltaTime() / 1000) * this.wind;
      m.setFloat('time', this.t);
      s.position.copyFrom(camera.globalPosition);
    });
    s.onDisposeObservable.add(() => scene.onBeforeRenderObservable.remove(tick));
  }

  /** Raise (+) or lower (-) the clouds: flying up makes them sink */
  set lift(v: number) {
    this.material.setFloat('lift', v);
  }
}

// ---------------------------------------------------------------- the flight

