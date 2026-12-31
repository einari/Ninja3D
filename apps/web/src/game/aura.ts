import { Color3, DynamicTexture, Mesh, MeshBuilder, StandardMaterial, TransformNode, Vector3, type InstancedMesh, type Scene } from '@babylonjs/core';

/**
 * What hangs about Che: a few flies that never settle, and a smell one can see: wavy green stink lines that rise off him
 * and fade, as in every cartoon. It is a child of his figure, so it goes where he goes.
 */
const FLIES = 13, WISPS = 8;

interface Fly { body: InstancedMesh; wings: InstancedMesh[]; r: Vector3; w: Vector3; p: Vector3; lift: number; dart: number }
interface Wisp { m: Mesh; at: number; x: number; z: number; rate: number; sway: number }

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
    const body = keep(MeshBuilder.CreateSphere('fly', { diameterX: 0.085, diameterY: 0.06, diameterZ: 0.06, segments: 6 }, scene));
    body.material = dark;
    const blade = keep(MeshBuilder.CreatePlane('flyWingMesh', { width: 0.09, height: 0.04 }, scene));
    blade.material = wing;
    body.setEnabled(false);
    blade.setEnabled(false);
    for (let i = 0; i < FLIES; i++) {
      const b = body.createInstance(`fly${i}`);
      b.parent = this.root;
      const wings = [1, -1].map((s) => {
        const w = blade.createInstance(`flyWing${i}`);
        w.parent = b;
        w.position.set(0, 0.026, s * 0.03);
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
    // the smell: wavy lines on a card that turns to the viewer
    const tex = new DynamicTexture('stink', { width: 128, height: 256 }, scene, true);
    const g = tex.getContext() as unknown as CanvasRenderingContext2D;
    g.clearRect(0, 0, 128, 256);
    g.lineCap = 'round';
    for (const [x0, col, w] of [[30, 'rgba(190,230,60,1)', 9], [64, 'rgba(140,200,40,1)', 11], [98, 'rgba(170,215,50,1)', 8]] as const) {
      g.strokeStyle = col;
      g.lineWidth = w * 1.7;
      g.beginPath();
      for (let y = 246; y >= 10; y -= 4) {
        const x = x0 + Math.sin(y * 0.07 + x0) * 12;
        if (y === 246) g.moveTo(x, y); else g.lineTo(x, y);
      }
      g.stroke();
    }
    tex.hasAlpha = true;
    tex.update(true);
    const smell = new StandardMaterial('stinkLines', scene);
    smell.diffuseTexture = tex;
    smell.useAlphaFromDiffuseTexture = true;
    smell.emissiveColor = new Color3(1.0, 1.0, 0.6);
    smell.disableLighting = true;
    smell.specularColor = Color3.Black();
    smell.backFaceCulling = false;
    smell.transparencyMode = 2;
    smell.alpha = 1;
    smell.metadata = { noGlow: true };
    for (let i = 0; i < WISPS; i++) {
      const m = keep(MeshBuilder.CreatePlane(`stink${i}`, { width: 0.4, height: 0.75 }, scene));
      { const c = smell.clone(`stinkLines${i}`); c.diffuseTexture = tex; c.transparencyMode = 2; m.material = c; }
      m.billboardMode = Mesh.BILLBOARDMODE_ALL;
      const a = (i / WISPS) * Math.PI * 2 + Math.random();
      this.wisps.push({ m, at: i / WISPS, x: Math.cos(a) * (0.22 + Math.random() * 0.2), z: Math.sin(a) * (0.22 + Math.random() * 0.2), rate: 0.34 + Math.random() * 0.12, sway: Math.random() * 6 });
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
      w.m.scaling.setAll(0.7 + k * 0.7);
      w.m.visibility = 0.8 * Math.min(1, k * 4) * Math.min(1, (1 - k) * 1.4);
    }
  }

  dispose(): void {
    for (const m of this.parts) m.dispose(false, false);
    this.root.dispose();
  }
}
