import {
  Color3,
  Color4,
  Mesh,
  MeshBuilder,
  ParticleSystem,
  RawTexture,
  Scene,
  StandardMaterial,
  Texture,
  TransformNode,
  Vector3,
  VertexData,
} from '@babylonjs/core';
import type { Ctx } from '../shots/shot.ts';
import { pictureTexture } from './pictures.ts';

/** A flat, self-lit material for backdrops and effects. */
export function flat(scene: Scene, name: string, tex?: Texture, color = '#ffffff', alpha = 1): StandardMaterial {
  const m = new StandardMaterial(name, scene);
  m.disableLighting = true;
  m.emissiveColor = Color3.FromHexString(color);
  if (tex) {
    m.emissiveTexture = tex;
    m.opacityTexture = tex;
    m.diffuseTexture = tex;
  }
  m.alpha = alpha;
  m.backFaceCulling = false;
  m.fogEnabled = false;
  return m;
}

/**
 * Things that are not people and not places: painted skies and fog from the pictures of 1996, speed
 * lines, the white arc of the slash, blood. Shots switch them on; `reset()` at every cut switches all off.
 */
export class Effects {
  readonly root: TransformNode;
  private readonly backdrops = new Map<number, Mesh>();
  private readonly lines: Mesh[] = [];
  readonly slash: Mesh;
  readonly blood: ParticleSystem;
  /** The blood's emitter */
  readonly bleed: TransformNode;
  private bloodOn = false;

  constructor(readonly scene: Scene, readonly g: Uint8Array) {
    this.root = new TransformNode('effects', scene);
    // speed lines: long thin strips, rushing past
    const lm = flat(scene, 'speedline', undefined, '#b8c8ff', 0.55);
    lm.alphaMode = 1;
    for (let i = 0; i < 60; i++) {
      const l = MeshBuilder.CreatePlane(`line${i}`, { width: 0.05, height: 1 }, scene);
      l.material = lm;
      l.parent = this.root;
      l.billboardMode = Mesh.BILLBOARDMODE_Y;
      l.setEnabled(false);
      this.lines.push(l);
    }
    // the slash: a crescent ribbon, revealed along its length
    this.slash = this.crescent();
    // blood
    this.bleed = new TransformNode('bleed', scene);
    const ps = (this.blood = new ParticleSystem('blood', 3000, scene));
    ps.particleTexture = this.dot();
    ps.emitter = this.bleed as unknown as Vector3;
    ps.minEmitBox = new Vector3(-0.05, -0.05, -0.05);
    ps.maxEmitBox = new Vector3(0.05, 0.05, 0.05);
    ps.color1 = new Color4(0.75, 0.02, 0.04, 1);
    ps.color2 = new Color4(0.4, 0.0, 0.02, 1);
    ps.colorDead = new Color4(0.2, 0, 0, 0);
    ps.minSize = 0.015;
    ps.maxSize = 0.05;
    ps.minLifeTime = 0.25;
    ps.maxLifeTime = 0.6;
    ps.emitRate = 0;
    ps.gravity = new Vector3(0, -9.8, 0);
    ps.direction1 = new Vector3(-1.5, 2.5, 1.2);
    ps.direction2 = new Vector3(1.5, 4, 2.5);
    ps.minEmitPower = 1;
    ps.maxEmitPower = 3;
    ps.blendMode = ParticleSystem.BLENDMODE_STANDARD;
    ps.start();
  }

  private dot(): Texture {
    const size = 32;
    const data = new Uint8Array(size * size * 4);
    for (let y = 0; y < size; y++) {
      for (let x = 0; x < size; x++) {
        const d = Math.hypot(x - 15.5, y - 15.5) / 15.5;
        const k = (y * size + x) * 4;
        data[k] = data[k + 1] = data[k + 2] = 255;
        data[k + 3] = Math.max(0, Math.min(255, (1 - d) * 400));
      }
    }
    return RawTexture.CreateRGBATexture(data, size, size, this.scene, false, false, Texture.TRILINEAR_SAMPLINGMODE);
  }

  /** A crescent in the xy plane, 1 unit wide: the white arc of the slash (aSEQ19). */
  private crescent(): Mesh {
    const n = 48;
    const pos: number[] = [];
    const idx: number[] = [];
    const uv: number[] = [];
    for (let i = 0; i <= n; i++) {
      const t = i / n;
      const a = Math.PI * (0.1 + 0.8 * t);
      const w = Math.sin(Math.PI * t) ** 0.7 * 0.12;
      const r0 = 1;
      const r1 = 1 - w;
      pos.push(Math.cos(a) * r0, Math.sin(a) * r0, 0, Math.cos(a) * r1, Math.sin(a) * r1, 0);
      uv.push(t, 0, t, 1);
      if (i < n) {
        const k = i * 2;
        idx.push(k, k + 1, k + 2, k + 1, k + 3, k + 2);
      }
    }
    const mesh = new Mesh('slash', this.scene);
    const vd = new VertexData();
    vd.positions = pos;
    vd.indices = idx;
    vd.uvs = uv;
    vd.applyToMesh(mesh, true);
    const m = flat(this.scene, 'slash', undefined, '#ffffff');
    m.emissiveColor = new Color3(1.6, 1.7, 2.0);
    mesh.material = m;
    mesh.setEnabled(false);
    return mesh;
  }

  /** Show the slash arc up to `reveal` (0..1) of its length. */
  slashAt(reveal: number, fadeOut: number): void {
    this.slash.setEnabled(reveal > 0 && fadeOut < 1);
    const m = this.slash.material as StandardMaterial;
    m.alpha = 1 - fadeOut;
    // reveal by scaling the arc's sweep: cheap and good enough at this speed
    this.slash.scaling.x = Math.max(0.001, reveal);
  }

  /**
   * A painting of 1996 on a big curved backdrop around the camera: `index` the picture, `radius` the
   * distance, `arc` the angle it covers, `y`, `height` where it hangs.
   */
  backdrop(index: number, radius: number, arc: number, y: number, height: number, opts: { brighten?: number; yaw?: number } = {}): Mesh {
    let mesh = this.backdrops.get(index);
    if (!mesh) {
      const seg = 48;
      const pos: number[] = [];
      const uv: number[] = [];
      const idx: number[] = [];
      for (let i = 0; i <= seg; i++) {
        const a = -arc / 2 + (arc * i) / seg;
        const x = Math.sin(a) * radius;
        const z = -Math.cos(a) * radius;
        pos.push(x, 0, z, x, 1, z);
        uv.push(i / seg, 0, i / seg, 1);
        if (i < seg) idx.push(i * 2, i * 2 + 2, i * 2 + 1, i * 2 + 1, i * 2 + 2, i * 2 + 3);
      }
      mesh = new Mesh(`backdrop${index}`, this.scene);
      const vd = new VertexData();
      vd.positions = pos;
      vd.uvs = uv;
      vd.indices = idx;
      vd.applyToMesh(mesh);
      const tex = pictureTexture(this.scene, this.g, index);
      const m = flat(this.scene, `backdrop${index}`, tex);
      m.useAlphaFromDiffuseTexture = true;
      mesh.material = m;
      mesh.parent = this.root;
      mesh.isPickable = false;
      this.backdrops.set(index, mesh);
    }
    (mesh.material as StandardMaterial).emissiveColor.setAll(opts.brighten ?? 1);
    mesh.position.set(0, y, 0);
    mesh.scaling.set(1, height, 1);
    mesh.rotation.y = opts.yaw ?? 0;
    mesh.setEnabled(true);
    return mesh;
  }

  /** Speed lines rushing past the camera (aSEQ11: the fall through the clouds). `speed` in m/s, along -y. */
  speedLines(on: boolean, around: Vector3, time: number, speed = 40, spread = 6): void {
    this.lines.forEach((l, i) => {
      l.setEnabled(on);
      if (!on) return;
      const r = (i * 0.618034) % 1;
      const a = i * 2.39996;
      const len = 2 + 4 * r;
      const y = ((-time * speed * (0.6 + 0.8 * r) + i * 7.3) % 40) + 20;
      l.position.set(around.x + Math.cos(a) * spread * (0.4 + r), around.y + y - 20, around.z + Math.sin(a) * spread * (0.4 + r) - 2);
      l.scaling.y = len;
    });
  }

  /** Blood from a point, `rate` drops a second. */
  bloodFrom(at: Vector3, rate: number, spread = 0.05): void {
    this.bleed.position.copyFrom(at);
    this.blood.minEmitBox.setAll(-spread);
    this.blood.maxEmitBox.setAll(spread);
    this.blood.emitRate = rate;
    this.bloodOn = rate > 0;
  }

  /**
   * The red line of the cut (aSEQ21_CUT): drawn along `path` (world points), revealed from its start to
   * `share` of its length, `width` metres thick.
   */
  cutLine(path: Vector3[], share: number, width = 0.012): void {
    const n = path.length;
    const k = Math.max(1, share * (n - 1));
    const pts = path.map((p, i) => (i <= k ? p : Vector3.Lerp(path[Math.floor(k)]!, path[Math.min(n - 1, Math.ceil(k))]!, k % 1)));
    if (!this.line) {
      this.line = MeshBuilder.CreateTube('cut', { path: pts, radius: width, tessellation: 6, updatable: true }, this.scene);
      const m = new StandardMaterial('cut', this.scene);
      m.disableLighting = true;
      m.emissiveColor = new Color3(0.85, 0.02, 0.06);
      this.line.material = m;
    } else MeshBuilder.CreateTube('cut', { path: pts, radius: width, instance: this.line }, this.scene);
    this.line.setEnabled(share > 0);
  }
  private line?: Mesh;

  reset(): void {
    this.line?.setEnabled(false);
    for (const b of this.backdrops.values()) b.setEnabled(false);
    for (const l of this.lines) l.setEnabled(false);
    this.slash.setEnabled(false);
    this.blood.emitRate = 0;
    this.bloodOn = false;
  }

  update(_c: Ctx): void {
    if (!this.bloodOn) this.blood.emitRate = 0;
  }
}
