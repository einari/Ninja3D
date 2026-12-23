import { Color3, Color4, Constants, Mesh, MeshBuilder, ParticleSystem, StandardMaterial, Vector3, VertexData, type Scene } from '@babylonjs/core';
import { dotTexture, sparkTexture } from './textures.ts';

interface Spray { n: number; size: [number, number]; speed: [number, number]; life: [number, number]; spread: number; gravity: number; color: Color4; to: Color4; add?: boolean; soft?: boolean }

const c4 = (h: string, a = 1): Color4 => { const c = Color3.FromHexString(h); return new Color4(c.r, c.g, c.b, a); };
const KINDS: Record<string, Spray> = {
  blood: { n: 46, size: [0.03, 0.13], speed: [1.5, 6.5], life: [0.35, 0.9], spread: 0.75, gravity: -11, color: c4('#c00010'), to: c4('#5a0008') },
  splash: { n: 90, size: [0.03, 0.18], speed: [2, 9], life: [0.4, 1.1], spread: 0.55, gravity: -11, color: c4('#d00014'), to: c4('#5a0008') },
  spark: { n: 26, size: [0.015, 0.05], speed: [2, 9], life: [0.12, 0.4], spread: 0.9, gravity: -7, color: c4('#fff2c0'), to: c4('#ff7020', 0), add: true },
  magic: { n: 34, size: [0.03, 0.10], speed: [1, 5], life: [0.25, 0.7], spread: 1.4, gravity: 1, color: c4('#ff90e8'), to: c4('#8030ff', 0), add: true },
  heal: { n: 40, size: [0.03, 0.09], speed: [0.6, 2.4], life: [0.4, 1.0], spread: 1.6, gravity: 2, color: c4('#a0ffb0'), to: c4('#20c060', 0), add: true },
  dust: { n: 16, size: [0.25, 0.8], speed: [0.4, 2.2], life: [0.35, 0.9], spread: 1.5, gravity: 0.3, color: c4('#8a88a0', 0.34), to: c4('#6a6880', 0), soft: true },
  fire: { n: 60, size: [0.25, 1.0], speed: [2, 10], life: [0.15, 0.5], spread: 3, gravity: 3, color: c4('#a05c18'), to: c4('#500800', 0), add: true, soft: true },
  smoke: { n: 30, size: [0.6, 1.8], speed: [0.6, 3.5], life: [0.8, 2.2], spread: 3, gravity: 1.2, color: c4('#30283a', 0.4), to: c4('#18141e', 0), soft: true },
  china: { n: 26, size: [0.03, 0.09], speed: [1.5, 6], life: [0.35, 0.9], spread: 1.1, gravity: -11, color: c4('#f8f4ec'), to: c4('#b8b0a8') },
  coffee: { n: 60, size: [0.03, 0.14], speed: [1.5, 6.5], life: [0.35, 0.9], spread: 0.8, gravity: -11, color: c4('#5a2c10'), to: c4('#241006') },
  bits: { n: 22, size: [0.03, 0.09], speed: [1.5, 6], life: [0.3, 0.8], spread: 1.1, gravity: -11, color: c4('#5468c8'), to: c4('#20284c') },
  chips: { n: 18, size: [0.02, 0.07], speed: [1.5, 5], life: [0.3, 0.7], spread: 1.1, gravity: -9, color: c4('#ffc850'), to: c4('#a06a20') },
  paper: { n: 26, size: [0.05, 0.12], speed: [1, 4.5], life: [0.6, 1.5], spread: 1.3, gravity: -2.5, color: c4('#f4f2ea'), to: c4('#c8c4bc', 0) },
  meat: { n: 14, size: [0.05, 0.14], speed: [1, 5], life: [0.4, 0.9], spread: 1.2, gravity: -10, color: c4('#d84858'), to: c4('#802030') },
};

/** Everything that flies about for a moment: blood, sparks, dust, fire; stains on the ground; rings. All of it is made once and used again. */
export class Fx {
  private readonly pools = new Map<string, ParticleSystem[]>();
  private readonly rings: { m: Mesh; t: number; life: number; r: number }[] = [];
  private readonly stains: Mesh[] = [];
  private nextStain = 0;
  private readonly red: StandardMaterial;
  private readonly brown: StandardMaterial;
  /** How hard the view shakes (0..1), fading */
  shake = 0;

  constructor(readonly scene: Scene) {
    for (const k of Object.keys(KINDS)) this.pools.set(k, [0, 1, 2, ...(k === 'blood' || k === 'spark' ? [3, 4] : [])].map(() => this.make(k)));
    const m = new StandardMaterial('stain', scene);
    m.disableLighting = true;
    m.emissiveColor = Color3.FromHexString('#4a0208');
    m.zOffset = -3;
    m.metadata = { noGlow: true };
    m.backFaceCulling = false;
    this.red = m;
    this.brown = m.clone('stainCoffee');
    this.brown.emissiveColor = Color3.FromHexString('#2a1206');
    this.brown.metadata = { noGlow: true };
    for (let i = 0; i < 40; i++) {
      const b = new Mesh(`stain${i}`, scene);
      const pos = [0, 0, 0], idx: number[] = [];
      const n = 22;
      for (let k = 0; k < n; k++) {
        const r = 0.55 + 0.25 * Math.sin(k * 2.7 + i) + 0.35 * (Math.sin(k * 12.9898 + i * 78.233) * 43758.5453 % 1);
        pos.push(Math.cos((k / n) * 2 * Math.PI) * r, 0, Math.sin((k / n) * 2 * Math.PI) * r);
        idx.push(0, k + 1, ((k + 1) % n) + 1);
      }
      const d = new VertexData();
      d.positions = pos;
      d.indices = idx;
      d.applyToMesh(b);
      b.material = m;
      b.isPickable = false;
      b.setEnabled(false);
      this.stains.push(b);
    }
  }

  private make(kind: string): ParticleSystem {
    const k = KINDS[kind]!;
    const p = new ParticleSystem(`fx:${kind}`, k.n * 2, this.scene);
    p.particleTexture = k.add && !k.soft ? sparkTexture(this.scene) : dotTexture(this.scene);
    p.emitter = new Vector3(0, -1000, 0);
    p.color1 = p.color2 = k.color;
    p.colorDead = k.to;
    [p.minSize, p.maxSize] = k.size;
    [p.minLifeTime, p.maxLifeTime] = k.life;
    p.minEmitPower = k.speed[0];
    p.maxEmitPower = k.speed[1];
    p.gravity = new Vector3(0, k.gravity, 0);
    p.updateSpeed = 1 / 60;
    p.blendMode = k.add ? ParticleSystem.BLENDMODE_ONEONE : ParticleSystem.BLENDMODE_STANDARD;
    p.manualEmitCount = 0;
    p.minEmitBox = p.maxEmitBox = Vector3.Zero();
    p.start();
    return p;
  }

  /** A burst of `kind` at `at`, mostly along `dir` */
  burst(kind: string, at: Vector3, dir = Vector3.UpReadOnly, amount = 1): void {
    const pool = this.pools.get(kind);
    if (!pool) return;
    const p = pool.shift()!;
    pool.push(p);
    const s = KINDS[kind]!.spread;
    (p.emitter as Vector3).copyFrom(at);
    p.direction1 = dir.add(new Vector3(-s, -s, -s));
    p.direction2 = dir.add(new Vector3(s, s, s));
    p.manualEmitCount = Math.round(KINDS[kind]!.n * amount);
  }

  /** Blood on the ground, or coffee */
  stain(x: number, y: number, z: number, size: number, coffee = false): void {
    const m = this.stains[this.nextStain++ % this.stains.length]!;
    m.material = coffee ? this.brown : this.red;
    m.position.set(x, y + 0.012, z);
    m.rotation.y = Math.random() * 6.28;
    m.scaling.setAll(size);
    m.setEnabled(true);
  }

  /** A ring of force running out over the ground */
  ring(at: Vector3, radius: number, color = '#ffd080', life = 0.45): void {
    let r = this.rings.find((q) => q.t >= q.life);
    if (!r) {
      const m = MeshBuilder.CreateTorus('ring', { diameter: 2, thickness: 0.12, tessellation: 48 }, this.scene);
      const mat = new StandardMaterial('ring', this.scene);
      mat.disableLighting = true;
      mat.alphaMode = Constants.ALPHA_ADD;
      mat.alpha = 0.9;
      m.material = mat;
      m.isPickable = false;
      this.rings.push((r = { m, t: 1, life: 1, r: 1 }));
    }
    (r.m.material as StandardMaterial).emissiveColor = Color3.FromHexString(color);
    r.m.position.copyFrom(at);
    Object.assign(r, { t: 0, life, r: radius });
  }

  /** Nothing in the air any more */
  clear(): void {
    for (const l of this.pools.values()) for (const p of l) p.reset();
  }

  /** `rate`: how fast the world runs, less than 1 when it is slowed */
  update(dt: number, rate = 1): void {
    for (const l of this.pools.values()) for (const p of l) p.updateSpeed = rate / 60;
    this.shake = Math.max(0, this.shake - dt * 2.4);
    for (const r of this.rings) {
      r.t += dt;
      const k = r.t / r.life;
      r.m.setEnabled(k < 1);
      if (k >= 1) continue;
      const s = r.r * (1 - (1 - k) ** 2.5);
      r.m.scaling.set(s, 1, s);
      r.m.material!.alpha = 0.9 * (1 - k);
    }
  }
}
