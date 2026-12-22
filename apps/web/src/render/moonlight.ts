import {
  Color3, Color4, Constants, Effect, FreeCamera, Mesh, MeshBuilder, RenderTargetTexture, ShaderMaterial, StandardMaterial, Texture, Vector3,
  type AbstractMesh, type Scene,
} from '@babylonjs/core';

/**
 * The moon behind the city (the intro, gSEQ1): one low light far beyond the towers, that
 *  - stands in the haze in front of them as rays, cut into fans by the towers and by the holes in the cloud;
 *  - throws the towers' shadows down the plain towards the ninja: the dark bands of gSEQ1_LAYER2;
 *  - and gives way to the lightning, which lights the plain from above.
 *
 * All the towers stand close to one plane, two kilometres from us, so what they hide of a light behind them is
 * one picture: their silhouette from the light (`mask`, drawn once). A point in the air or on the plain is in shadow
 * when the line from the light to it goes through a dark place of that picture. One look-up tells it, with an
 * edge that softens with the distance from the towers (the picture's smaller copies).
 */
export class Moonlight {
  /** Seconds, for the drift of the holes in the cloud */
  time = 0;
  /** Lightning 0..1 */
  flash = 0;
  /** Strength of the rays in the air */
  rays = 1;
  private readonly air: Mesh;
  private mask?: RenderTargetTexture;

  constructor(readonly scene: Scene) {
    Effect.ShadersStore['moonAirVertexShader'] = VERT;
    Effect.ShadersStore['moonAirFragmentShader'] = COMMON + AIR;
    Effect.ShadersStore['moonPlainVertexShader'] = VERT;
    Effect.ShadersStore['moonPlainFragmentShader'] = COMMON + PLAIN;
    // (a shell between the near rocks and the far land: what stands nearer than it, the ninja too, hides it)
    this.air = MeshBuilder.CreateSphere('moonAir', { diameter: 110, segments: 16, sideOrientation: Mesh.BACKSIDE }, scene);
    this.air.infiniteDistance = true;
    this.air.isPickable = false;
    this.air.alwaysSelectAsActiveMesh = true;
    const m = new ShaderMaterial('moonAir', scene, { vertex: 'moonAir', fragment: 'moonAir' }, {
      attributes: ['position'], uniforms: [...UNIFORMS], samplers: ['mask'], needAlphaBlending: true });
    m.alphaMode = Constants.ALPHA_ADD;
    m.disableDepthWrite = true;
    m.backFaceCulling = false;
    m.metadata = { noGlow: true };
    this.air.material = m;
    this.air.setEnabled(false);
    m.onBindObservable.add(() => this.bind(m));
  }

  /** The set it lights (switched on by now): the towers' silhouette is taken, the plain gets its light. */
  private attach(meshes: AbstractMesh[]): void {
    const towers = meshes.filter((m) => /(^|_)tower$/.test(m.material?.name ?? ''));
    const cam = new FreeCamera('moonMask', LIGHT.clone(), this.scene);
    cam.setTarget(new Vector3(MID[0], LIGHT.y, PLANE));
    cam.rotation.set(0, 0, 0);
    const black = new StandardMaterial('moonMask', this.scene);
    black.disableLighting = true;
    black.emissiveColor = Color3.Black();
    black.backFaceCulling = false;
    black.fogEnabled = false;
    const rtt = new RenderTargetTexture('moonMask', 1024, this.scene, { generateMipMaps: true, type: Constants.TEXTURETYPE_UNSIGNED_BYTE });
    rtt.clearColor = new Color4(1, 1, 1, 1);
    rtt.renderList = towers;
    rtt.activeCamera = cam;
    rtt.wrapU = rtt.wrapV = Texture.CLAMP_ADDRESSMODE;
    for (const t of towers) rtt.setMaterialForRendering(t, black);
    // the window it looks through is a piece of the city's own plane, so a place there is a place in the picture
    const near = 100, k = near / Math.abs(PLANE - LIGHT.z);
    cam.minZ = near;
    cam.maxZ = 12000;
    this.window(cam, k);
    // (nothing in it moves: a second's worth of frames, so its shaders are surely there, and it is done)
    let drawn = 0;
    rtt.onAfterUnbindObservable.add(() => {
      if (++drawn > 60) rtt.refreshRate = RenderTargetTexture.REFRESHRATE_RENDER_ONCE;
    });
    this.scene.customRenderTargets.push(rtt);
    this.mask = rtt;
    for (const m of meshes) {
      if (!/(^|_)plain$/.test(m.material?.name ?? '')) continue;
      const old = m.material as StandardMaterial;
      const p = new ShaderMaterial('moonPlain', this.scene, { vertex: 'moonPlain', fragment: 'moonPlain' }, {
        attributes: ['position', 'uv'], uniforms: [...UNIFORMS], samplers: ['mask', 'paint'] });
      p.setTexture('paint', (old.emissiveTexture ?? old.diffuseTexture)!);
      p.backFaceCulling = false;
      p.metadata = { noGlow: true };
      p.onBindObservable.add(() => this.bind(p));
      m.material = p;
    }
  }

  /** An off-centre lens: the picture's edges are SPAN on the city's plane, whatever the light's height. */
  private window(cam: FreeCamera, k: number): void {
    const l = (SPAN[0] - LIGHT.x) * k, r = (SPAN[1] - LIGHT.x) * k, b = (SPAN[2] - LIGHT.y) * k, t = (SPAN[3] - LIGHT.y) * k;
    const n = cam.minZ, f = cam.maxZ;
    // the light looks along +z (from behind the city towards us): the view is ours alone, so x keeps its sign
    const view = cam.getViewMatrix().clone();
    view.setRowFromFloats(0, 1, 0, 0, 0);
    view.setRowFromFloats(1, 0, 1, 0, 0);
    view.setRowFromFloats(2, 0, 0, 1, 0);
    view.setRowFromFloats(3, -LIGHT.x, -LIGHT.y, -LIGHT.z, 1);
    const p = view.clone();
    p.setRowFromFloats(0, 2 * n / (r - l), 0, 0, 0);
    p.setRowFromFloats(1, 0, 2 * n / (t - b), 0, 0);
    p.setRowFromFloats(2, -(r + l) / (r - l), -(t + b) / (t - b), (f + n) / (f - n), 1);
    p.setRowFromFloats(3, 0, 0, -2 * f * n / (f - n), 0);
    cam.getViewMatrix = () => view;
    cam.freezeProjectionMatrix(p);
  }

  show(set: AbstractMesh[] = []): this {
    if (!this.mask) this.attach(set);
    this.air.setEnabled(true);
    return this;
  }

  hide(): void {
    this.air.setEnabled(false);
  }

  private bind(m: ShaderMaterial): void {
    const e = m.getEffect();
    const cam = this.scene.activeCamera;
    if (!e || !cam || !this.mask) return;
    e.setTexture('mask', this.mask);
    e.setVector3('eye', cam.globalPosition);
    e.setFloat4('state', this.time, this.flash, this.rays, 0);
    e.setVector3('light', LIGHT);
  }
}

/** The light: behind the city and a little to its left, where gSEQ1_LAYER1 has its brightest cloud; low enough that a tower's shadow reaches us */
const LIGHT = new Vector3(420, 1000, -7200);
/** The city's plane (z), its middle (x), and the piece of the plane the silhouette shows: x from, to, y from, to */
const PLANE = -1900;
const MID = [330];
const SPAN = [-500, 1160, -110, 450];

const UNIFORMS = ['world', 'viewProjection', 'eye', 'state', 'light'];

const VERT = /* glsl */ `
precision highp float;
attribute vec3 position;
#ifdef UV1
attribute vec2 uv;
#endif
uniform mat4 world;
uniform mat4 viewProjection;
varying vec3 vP;
void main() {
  vec4 p = world * vec4(position, 1.0);
  vP = p.xyz;
  gl_Position = viewProjection * p;
}`;

const COMMON = /* glsl */ `
precision highp float;
varying vec3 vP;
uniform vec3 eye;
uniform vec4 state;       // seconds, lightning, strength of the rays
uniform vec3 light;
uniform sampler2D mask;

float h1(float n) { return fract(sin(n * 127.1) * 43758.5453); }
float n1(float x) { float i = floor(x), f = x - i; f = f * f * (3.0 - 2.0 * f); return mix(h1(i), h1(i + 1.0), f); }

/** How much of the light gets to q: past the towers, and through the holes in the cloud */
float lit(vec3 q) {
  float s = (${PLANE.toFixed(1)} - light.z) / max(q.z - light.z, 1.0);
  vec2 at = light.xy + (q.xy - light.xy) * s;
  vec2 uv = (at - vec2(${SPAN[0]!.toFixed(1)}, ${SPAN[2]!.toFixed(1)})) / vec2(${(SPAN[1]! - SPAN[0]!).toFixed(1)}, ${(SPAN[3]! - SPAN[2]!).toFixed(1)});
  float open = 1.0;
  if (q.z > ${PLANE.toFixed(1)}) {
    // (the further from the towers, the softer the edge)
    float lod = clamp(0.5 + (q.z - (${PLANE.toFixed(1)})) / 520.0, 0.0, 4.5);
    float inside = step(0.0, uv.x) * step(uv.x, 1.0) * step(uv.y, 1.0) * step(0.0, uv.y);
    open = mix(1.0, textureLod(mask, uv, lod).r, inside);
  }
  return open;
}

/**
 * The holes in the cloud the light comes through: beams of many widths. A beam is a slice round the line from the light
 * to us, so on the screen it runs straight out from where the light stands, however the camera pans; they drift.
 */
float beams(vec3 q) {
  vec3 d = q - light;
  vec2 c = d.xy - vec2(0.0, -light.y) * (d.z / -light.z);
  float a = atan(c.y, c.x);
  float t = state.x * 0.035;
  // (round the back, where the angle jumps, up in the cloud: hidden by a seam of plain shadow)
  float k = n1(a * 5.0 + t) * 0.42 + n1(a * 13.0 - t * 1.6 + 7.0) * 0.36 + n1(a * 31.0 + t * 2.1 + 19.0) * 0.22;
  return smoothstep(0.44, 0.66, k) * smoothstep(3.14, 2.9, abs(a));
}
`;

const AIR = /* glsl */ `
void main() {
  vec3 dir = normalize(vP - eye);
  // as far as the plain, or as the city
  float far = 5200.0;
  if (dir.y < -0.0005) far = min(far, (-110.0 - eye.y) / dir.y);
  float toCity = dir.z < -0.001 ? (${PLANE.toFixed(1)} + 40.0 - eye.z) / dir.z : 1e6;
  far = min(far, toCity);
  const int N = 40;
  float jitter = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
  float sum = 0.0;
  float dt = far / float(N);
  for (int i = 0; i < N; i++) {
    vec3 q = eye + dir * (float(i) + jitter) * dt;
    float haze = exp(-max(q.y + 110.0, 0.0) / 420.0);
    sum += haze * lit(q) * (0.03 + beams(q)) * dt;
  }
  sum /= 1900.0;
  // haze throws light forward: brightest looking towards where it comes from
  float c = max(dot(dir, normalize(light - eye)), 0.0);
  float phase = 0.02 + 0.40 * pow(c, 7.0) + 0.55 * pow(c, 40.0);
  vec3 col = vec3(0.26, 0.46, 0.95) * sum * phase * state.z * 0.85;
  col += vec3(0.5, 0.6, 1.0) * state.y * 0.02 * sum;
  gl_FragColor = vec4(col, 1.0);
}`;

const PLAIN = /* glsl */ `
uniform sampler2D paint;
void main() {
  vec3 base = texture2D(paint, vP.xz / 1500.0).rgb;
  base = pow(base, vec3(2.2));
  float l = lit(vP);
  float b = beams(vP);
  float d = length(vP - eye);
  // moonlight on the flat land, grazing: the shadows of the towers lie in it down to our feet
  vec3 col = base * vec3(0.34, 0.80, 1.05) * (0.34 + l * (0.75 + 0.8 * b));
  // lightning from above, and no shadow of the city in it
  col += base * state.y * vec3(4.2, 4.4, 5.0) * exp(-d / 6500.0);
  // the shot's haze
  float f = exp(-pow(d * 0.00012, 2.0));
  col = mix(vec3(0.0066, 0.0134, 0.0826), col, f);
  gl_FragColor = vec4(col, 1.0);
}`;
