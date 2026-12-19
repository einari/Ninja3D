import {
  Color3,
  Effect,
  GeometryBufferRenderer,
  PostProcess,
  type AbstractMesh,
  type Camera,
  type Scene,
} from '@babylonjs/core';

/**
 * Ink drawn on the picture, as the animators of 1996 inked their cels: one even line, a couple of pixels wide
 * whatever the distance, round every shape (where the depth jumps) and along its creases (where the surface
 * folds: the edge of a muscle, a fold of cloth, the rim of a socket). It works on the depth and normals of
 * what is drawn (a geometry buffer of the people and the solid parts of the sets), so a person behind a wall
 * has no lines drawn over the wall. Clouds, fog, skies and lights are left soft: they are not in the buffer
 * (and so have no motion blur of their own; the people and the logos have).
 *
 * An inverted hull (the first version's ink) scales its lines with the distance and cannot draw creases.
 */
export class Ink {
  private readonly list: AbstractMesh[] = [];
  readonly gbuffer: GeometryBufferRenderer;
  post!: PostProcess;
  /** Strength 0..1 (a shot may lighten it: the slash in the dark) */
  strength = 1;
  /** Width in pixels at a 600 pixel high picture */
  width = 0.85;
  /** Beyond this distance (metres) the lines fade out, so far cities do not turn to scribble */
  far = 40;
  color = Color3.FromHexString('#0a0612');

  /**
   * The geometry buffer is the scene's, made before the motion blur's would be; the motion blur takes its velocities
   * from it too (it is given to the MotionBlurPostProcess instead of the prepass renderer).
   */
  constructor(readonly scene: Scene) {
    Effect.ShadersStore['inkFragmentShader'] = INK;
    const g = (this.gbuffer = scene.enableGeometryBufferRenderer(1.0)!);
    g.renderList = this.list;
  }

  /** Draw the lines after the camera's other effects. */
  attach(camera: Camera): void {
    const g = this.gbuffer;
    this.post = new PostProcess('ink', 'ink', ['texel', 'inkColor', 'far', 'strength'], ['depthSampler', 'normalSampler'], 1.0, camera);
    this.post.onApply = (e) => {
      // (the indices move when the motion blur adds its velocities)
      const t = g.getGBuffer().textures;
      e.setTexture('depthSampler', t[g.getTextureIndex(GeometryBufferRenderer.DEPTH_TEXTURE_TYPE)]!);
      e.setTexture('normalSampler', t[g.getTextureIndex(GeometryBufferRenderer.NORMAL_TEXTURE_TYPE)]!);
      const w = (this.width * this.post.height) / 600;
      e.setFloat2('texel', w / this.post.width, w / this.post.height);
      e.setColor3('inkColor', this.color);
      e.setFloat('far', this.far);
      e.setFloat('strength', this.strength);
    };
  }


  /** Meshes that get ink (and motion blur: what is not in the buffer has no velocity either). */
  add(meshes: AbstractMesh[]): void {
    for (const m of meshes) if (m.getTotalVertices() > 0 && !this.list.includes(m)) this.list.push(m);
  }

  /** Before a frame: the buffer is rebuilt when the motion blur switches its velocities on, list and all. */
  sync(): void {
    if (this.gbuffer.renderList !== this.list) this.gbuffer.renderList = this.list;
  }
}

const INK = /* glsl */ `
precision highp float;
varying vec2 vUV;
uniform sampler2D textureSampler;
uniform sampler2D depthSampler;
uniform sampler2D normalSampler;
uniform vec2 texel;
uniform vec3 inkColor;
uniform float far;
uniform float strength;

// inverse depth is linear across a flat surface on the screen: its second difference is zero on a plane and
// jumps at an edge, so grazing floors do not ink themselves
// (view depth: negative in front of a right-handed camera; 0 where nothing was drawn)
float depth(vec2 uv) { return abs(texture2D(depthSampler, uv).r); }
float inv(vec2 uv) { float z = depth(uv); return z > 0.0 ? 1.0 / z : 0.0; }

void main(void) {
  vec4 c = texture2D(textureSampler, vUV);
  float z0 = depth(vUV);
  vec2 dx = vec2(texel.x, 0.0), dy = vec2(0.0, texel.y);
  float zl = depth(vUV - dx), zr = depth(vUV + dx);
  float zd = depth(vUV - dy), zu = depth(vUV + dy);
  float zn = z0;
  if (zl > 0.0 && (zn <= 0.0 || zl < zn)) zn = zl;
  if (zr > 0.0 && (zn <= 0.0 || zr < zn)) zn = zr;
  if (zd > 0.0 && (zn <= 0.0 || zd < zn)) zn = zd;
  if (zu > 0.0 && (zn <= 0.0 || zu < zn)) zn = zu;
  if (zn <= 0.0) { gl_FragColor = c; return; }
  // the outline: the depth jumps (against the background too)
  float w0 = z0 > 0.0 ? 1.0 / z0 : 0.0;
  float lap = abs(inv(vUV - dx) + inv(vUV + dx) - 2.0 * w0) + abs(inv(vUV - dy) + inv(vUV + dy) - 2.0 * w0);
  float outline = smoothstep(0.04, 0.12, lap / (1.0 / zn));
  // creases: the surface turns sharply between neighbours
  vec3 n0 = texture2D(normalSampler, vUV).xyz;
  float crease = 0.0;
  if (z0 > 0.0) {
    float k = 0.0;
    k = max(k, 1.0 - dot(n0, texture2D(normalSampler, vUV - dx).xyz));
    k = max(k, 1.0 - dot(n0, texture2D(normalSampler, vUV + dx).xyz));
    k = max(k, 1.0 - dot(n0, texture2D(normalSampler, vUV - dy).xyz));
    k = max(k, 1.0 - dot(n0, texture2D(normalSampler, vUV + dy).xyz));
    crease = 0.6 * smoothstep(0.3, 0.55, k);
  }
  float a = max(outline, crease) * strength * smoothstep(far, far * 0.55, zn);
  // the lines of 1996 are not black: each is a darker tone of the colour it borders (the olive of the mutant's
  // arm has a dark olive line, the ninja's suit a darker navy one)
  vec3 line = mix(c.rgb * 0.32, inkColor, 0.25);
  gl_FragColor = vec4(mix(c.rgb, line, a), c.a);
  if (strength > 5.0) gl_FragColor = vec4(fract(abs(texture2D(depthSampler, vUV).r)), texture2D(normalSampler, vUV).y * 0.5 + 0.5, a, 1.0);
}
`;
