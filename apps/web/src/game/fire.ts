import { Color4, Mesh, MeshBuilder, ParticleSystem, Scene, ShaderMaterial, TransformNode, Vector3, type Observer } from '@babylonjs/core';
import { fxMaterial } from './sky.ts';
import { dotTexture, sparkTexture } from './textures.ts';
/** A light the flames carry */
export interface LightDef { pos: [number, number, number]; level?: number }

/**
 * Flames: tongues of hot gas torn by rising turbulence.  Each layer is a
 * camera facing sheet; its colour follows the temperature (white-yellow in
 * the bed, orange, deep red where the tips cool), bright enough to bloom.
 */
const FLAMES = `
uniform float seed; uniform float gain; uniform float wind;
void main() {
  float x = (vUV.x - 0.5) * 2.0;
  float y = vUV.y;
  float t = time * 1.55 + seed * 9.0;
  // everything rises, and is pushed around more the higher it gets
  float sway = (fbm(vec2(y * 1.3 - t * 0.8, seed * 5.0)) - 0.5) * 1.1 + wind * y * 0.35;
  float curl = (fbm(vec2(x * 2.3 + seed * 3.0, y * 2.4 - t * 1.7)) - 0.5);
  float px = x - sway * y * 0.75 - curl * (0.18 + y * 0.75);
  // tongues of different, changing height
  float h = 0.42 + 0.62 * noise(vec2(px * 2.6 + seed * 11.0, t * 0.9)) + 0.16 * noise(vec2(px * 7.0, t * 2.3));
  float v = y / h;
  float width = 0.60 * pow(clamp(1.0 - v, 0.0, 1.0), 0.62) * (0.82 + 0.18 * smoothstep(0.0, 0.12, y));
  float body = smoothstep(-0.02, 0.34, width - abs(px));
  // holes and licks, stretched upwards
  float lick = fbm(vec2(px * 4.2 + seed * 7.0, y * 2.1 - t * 2.4));
  float fine = fbm(vec2(px * 10.0 - seed, y * 4.6 - t * 4.2));
  float d = body * (1.18 - 0.75 * y) - (1.0 - lick) * (0.62 + 0.95 * y) - fine * (0.16 + 0.42 * y) + 0.20;
  // flamelets that have torn loose above the rest
  float loose = smoothstep(0.66, 0.80, fbm(vec2(px * 3.4 + seed * 2.0, y * 2.6 - t * 2.6))) * smoothstep(0.3, 0.5, y) * smoothstep(1.0, 0.62, y) * smoothstep(0.5, 0.1, abs(px));
  d = max(d, loose * 0.42);
  d = clamp(d, 0.0, 1.0);
  float temp = clamp(d * 1.55 * (1.12 - 0.62 * y), 0.0, 1.0);
  vec3 c = mix(vec3(0.30, 0.012, 0.0), vec3(1.0, 0.11, 0.008), smoothstep(0.02, 0.30, temp));
  c = mix(c, vec3(1.0, 0.30, 0.03), smoothstep(0.26, 0.60, temp));
  c = mix(c, vec3(1.0, 0.62, 0.16), smoothstep(0.62, 1.0, temp));
  float a = smoothstep(0.015, 0.17, d) * smoothstep(0.0, 0.035, y) * smoothstep(1.0, 0.9, y) * smoothstep(1.0, 0.86, abs(x));
  // hot gas hides what is behind it
  float cover = a * (0.35 + 0.5 * smoothstep(0.05, 0.5, temp));
  gl_FragColor = vec4(c * a * gain * (0.8 + 1.1 * temp), cover);
}`;

const GLOW = `
uniform float gain;
void main() {
  float r = length(vUV - 0.5) * 2.0;
  gl_FragColor = vec4(vec3(1.0, 0.30, 0.06) * pow(max(1.0 - r, 0.0), 2.4) * gain, 1.0);
}`;

/** Slow noise in -1..1 */
function wobble(t: number, s: number): number {
  return Math.sin(t * 1.0 + s) * 0.45 + Math.sin(t * 2.31 + s * 1.7) * 0.3 + Math.sin(t * 4.73 + s * 2.9) * 0.25;
}

/** A burning fire: flames, embers, smoke, and the light it gives */
export class Fire {
  readonly root: TransformNode;
  private readonly mats: ShaderMaterial[] = [];
  private readonly layers: Mesh[] = [];
  private readonly embers: ParticleSystem;
  private readonly smoke: ParticleSystem;
  private readonly observer: Observer<Scene>;
  private t: number;
  private gust = 0;
  private on = true;
  private static count = 0;
  /** Brightness right now, around 1 */
  level = 1;

  /** ``at``: the bed of the fire; ``size``: width of the bed in metres; ``light`` follows the flames */
  constructor(
    readonly scene: Scene,
    readonly at: Vector3,
    readonly size = 0.56,
    readonly light?: LightDef,
  ) {
    const k = size / 0.56;
    const seed = (Fire.count++ * 0.618) % 1;
    this.t = seed * 50;
    this.root = new TransformNode('fire', scene);
    const layer = (w: number, h: number, z: number, gain: number, s: number) => {
      const mat = fxMaterial(scene, 'flames', FLAMES, ['seed', 'gain', 'wind'], { blend: 'premultiplied', twoSided: true });
      mat.setFloat('seed', s);
      mat.setFloat('gain', gain);
      mat.setFloat('wind', 0);
      const m = MeshBuilder.CreatePlane('flames', { width: w * k, height: h * k }, scene);
      m.material = mat;
      m.parent = this.root;
      m.position.set(0, (h * k) / 2 - 0.05 * k, z * k);
      m.billboardMode = Mesh.BILLBOARDMODE_Y;
      m.isPickable = false;
      this.mats.push(mat);
      this.layers.push(m);
    };
    layer(1.02, 1.62, -0.10, 0.95, seed);
    layer(0.86, 1.28, 0.02, 0.8, seed + 0.37);
    layer(0.66, 0.86, 0.12, 0.7, seed + 0.71);
    const glow = fxMaterial(scene, 'fireGlow', GLOW, ['gain'], { blend: 'add', twoSided: true });
    const g = MeshBuilder.CreatePlane('fireGlow', { size: 3.4 * k }, scene);
    g.material = glow;
    g.parent = this.root;
    g.position.y = 0.45 * k;
    g.billboardMode = Mesh.BILLBOARDMODE_ALL;
    g.isPickable = false;
    this.mats.push(glow);
    this.layers.push(g);

    const ps = (this.embers = new ParticleSystem('embers', 60, scene));
    ps.particleTexture = sparkTexture(scene);
    ps.emitter = this.root.position;
    ps.minEmitBox = new Vector3(-0.2 * k, 0.1, -0.2 * k);
    ps.maxEmitBox = new Vector3(0.2 * k, 0.4 * k, 0.2 * k);
    ps.color1 = new Color4(1, 0.75, 0.3, 1);
    ps.color2 = new Color4(1, 0.35, 0.08, 1);
    ps.colorDead = new Color4(0.5, 0.04, 0, 0);
    ps.minSize = 0.012;
    ps.maxSize = 0.034;
    ps.minLifeTime = 0.7;
    ps.maxLifeTime = 2.4;
    ps.emitRate = 15 * k;
    ps.direction1 = new Vector3(-0.35, 1.0, -0.3);
    ps.direction2 = new Vector3(0.45, 2.2, 0.3);
    ps.gravity = new Vector3(0.12, 0.5, 0);
    ps.noiseStrength = new Vector3(2.5, 1.5, 2.5);
    ps.blendMode = ParticleSystem.BLENDMODE_ADD;
    const sm = (this.smoke = new ParticleSystem('fireSmoke', 40, scene));
    sm.particleTexture = dotTexture(scene);
    sm.emitter = this.root.position;
    sm.minEmitBox = new Vector3(-0.12 * k, 0.75 * k, -0.1 * k);
    sm.maxEmitBox = new Vector3(0.12 * k, 1.0 * k, 0.1 * k);
    // lit from below by the fire, then just dark against the sky
    sm.addColorGradient(0, new Color4(0.30, 0.09, 0.04, 0));
    sm.addColorGradient(0.15, new Color4(0.20, 0.07, 0.05, 0.20));
    sm.addColorGradient(0.45, new Color4(0.07, 0.04, 0.06, 0.16));
    sm.addColorGradient(1, new Color4(0.03, 0.02, 0.04, 0));
    sm.addSizeGradient(0, 0.35 * k);
    sm.addSizeGradient(1, 1.9 * k);
    sm.minLifeTime = 1.8;
    sm.maxLifeTime = 3.6;
    sm.emitRate = 8;
    sm.direction1 = new Vector3(-0.1, 0.7, -0.1);
    sm.direction2 = new Vector3(0.3, 1.2, 0.1);
    sm.minAngularSpeed = -0.6;
    sm.maxAngularSpeed = 0.6;
    sm.blendMode = ParticleSystem.BLENDMODE_STANDARD;
    this.move(at);
    ps.start();
    sm.start();
    this.observer = scene.onBeforeRenderObservable.add(() => this.update(Math.min(0.1, scene.getEngine().getDeltaTime() / 1000)))!;
  }

  move(p: Vector3): void {
    this.at.copyFrom(p);
    this.root.position.copyFrom(p);
  }

  private update(dt: number): void {
    const cam = this.scene.activeCamera;
    const near = !cam || Vector3.DistanceSquared(cam.globalPosition, this.at) < 45 * 45;
    if (near !== this.on) {
      this.on = near;
      this.root.setEnabled(near);
      if (near) {
        this.embers.start();
        this.smoke.start();
      } else {
        this.embers.stop();
        this.smoke.stop();
      }
    }
    if (!near) return;
    this.t += dt;
    const t = this.t;
    // now and then a gust makes it flare up and lean over
    if (Math.random() < dt * 0.35) this.gust = 1;
    this.gust *= Math.exp(-2.2 * dt);
    const flare = this.gust * (1 - this.gust) * 2;
    this.level = 1 + 0.17 * wobble(t * 5.1, 0) + 0.10 * wobble(t * 13.7, 2) + 0.5 * flare;
    const wind = 0.5 * wobble(t * 0.7, 4) + 1.4 * flare;
    for (const m of this.mats) {
      m.setFloat('time', t);
      m.setFloat('wind', wind);
    }
    const glow = this.mats[this.mats.length - 1]!;
    glow.setFloat('gain', 0.10 * this.level);
    this.layers[0]!.scaling.y = 0.94 + 0.12 * this.level;
    const l = this.light;
    if (l) {
      // the light sits in the flames and moves with them, so shadows dance
      const k = this.size / 0.56;
      l.level = this.level;
      l.pos = [
        this.at.x + (0.05 * wobble(t * 6.3, 1) + 0.06 * wind) * k,
        this.at.y + (0.52 + 0.07 * wobble(t * 4.9, 3) + 0.15 * flare) * k,
        this.at.z + 0.05 * wobble(t * 5.7, 5) * k,
      ];
    }
  }

  dispose(): void {
    this.scene.onBeforeRenderObservable.remove(this.observer);
    this.root.dispose(false, true);
    for (const p of [this.embers, this.smoke]) {
      p.stop();
      setTimeout(() => p.dispose(false), 3000);
    }
  }
}
