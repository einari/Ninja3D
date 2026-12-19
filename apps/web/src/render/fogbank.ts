import { Color3, DynamicTexture, Mesh, MeshBuilder, StandardMaterial, Texture, TransformNode, Vector3, type Scene } from '@babylonjs/core';

/**
 * The bank of fog over the ruins at the open end of the alley (gSEQ9_FOG, gSEQ22_FOG): in 1996 a wide band
 * of rolling billows, painted in three or four flat blues, lit on their tops, laid over the city half
 * transparent and drifting sideways. Here layered soft cards, back to front, each a band of billows drawn
 * procedurally (no picture of 1996 in it), its top edge rolling, its foot streaked; they drift at different
 * speeds, so the bank has depth when the camera or the fog moves. Not lit, not fogged: they are the fog.
 */
export class FogBank {
  readonly root: TransformNode;
  private readonly layers: { mesh: Mesh; tex: Texture; speed: number }[] = [];

  constructor(scene: Scene) {
    this.root = new TransformNode('fogbank', scene);
    // back to front: further layers paler and higher, the near ones darker and lower
    const spec = [
      { d: 0, w: 170, h: 22, y: 1, tones: ['#5a64a8', '#6e7ab8', '#8690c8', '#a0a8d8'], alpha: 0.8, seed: 3, speed: 0.6 },
      { d: -8, w: 150, h: 17, y: -0.5, tones: ['#4c5698', '#606cac', '#7a86c0', '#98a2d4'], alpha: 0.78, seed: 11, speed: 1.0 },
      { d: -16, w: 130, h: 12, y: -1, tones: ['#424c8c', '#56609e', '#6c78b4', '#8a94c8'], alpha: 0.7, seed: 29, speed: 1.5 },
    ];
    for (const [i, s] of spec.entries()) {
      const tex = billows(scene, `fog${i}`, s.tones, s.seed);
      const m = new StandardMaterial(`fog_card${i}`, scene);
      m.disableLighting = true;
      m.emissiveTexture = tex;
      m.opacityTexture = tex;
      m.diffuseColor = Color3.Black();
      m.alpha = s.alpha;
      m.backFaceCulling = false;
      m.fogEnabled = false;
      m.disableDepthWrite = true;
      const mesh = MeshBuilder.CreatePlane(`fog_card${i}`, { width: s.w, height: s.h }, scene);
      mesh.material = m;
      mesh.parent = this.root;
      mesh.position.set(0, s.y + s.h / 2, s.d);
      // the cards face back along -z, towards the alley (the scene is right-handed: a plane faces -z)
      mesh.rotation.y = Math.PI;
      mesh.alphaIndex = 100 + i;
      this.layers.push({ mesh, tex, speed: s.speed });
    }
    this.root.setEnabled(false);
  }

  /** Show the bank with its back card at `at` (its foot on the ground), drifted to time `t` seconds. */
  show(at: Vector3 | null, t = 0, opacity = 1): void {
    this.root.setEnabled(at !== null);
    if (!at) return;
    this.root.position.copyFrom(at);
    for (const l of this.layers) {
      l.tex.uOffset = (t * l.speed) / 170;
      l.mesh.visibility = opacity;
    }
  }
}

/** A band of billows in flat tones, seamless left to right, the top edge rolling, the foot streaked. */
function billows(scene: Scene, name: string, tones: string[], seed: number): DynamicTexture {
  const W = 2048;
  const H = 256;
  const tex = new DynamicTexture(name, { width: W, height: H }, scene, true);
  const g = tex.getContext() as unknown as CanvasRenderingContext2D;
  g.clearRect(0, 0, W, H);
  let s = seed * 9301 + 49297;
  const rnd = (): number => ((s = (s * 9301 + 49297) % 233280) / 233280);
  const blob = (x: number, y: number, rx: number, ry: number, c: string): void => {
    g.fillStyle = c;
    for (const dx of [-W, 0, W]) {
      g.beginPath();
      g.ellipse(x + dx, y, rx, ry, 0, 0, Math.PI * 2);
      g.fill();
    }
  };
  // the body of the band: solid below the billows
  g.fillStyle = tones[0]!;
  g.fillRect(0, H * 0.55, W, H * 0.45);
  // rows of billows, back (high, small) to front (low, big); each lit on top: a darker body, a lighter cap
  // up and to the left, a lit rim on the very top of the front rows
  for (let row = 0; row < 4; row++) {
    const n = 18 + row * 4;
    for (let k = 0; k < n; k++) {
      const x = ((k + rnd() * 0.8) / n) * W;
      const rx = (W / n) * (0.7 + rnd() * 0.6);
      const ry = H * (0.12 + 0.05 * row) * (0.7 + rnd() * 0.5);
      const y = H * (0.3 + row * 0.1) + (rnd() - 0.5) * H * 0.12;
      // a puff: its shadowed body, then the lit top as a cap cut off by the next row (drawn over it)
      blob(x, y, rx, ry, tones[Math.min(tones.length - 1, row === 0 ? 1 : 0)]!);
      g.save();
      g.beginPath();
      g.rect(0, 0, W, y - ry * 0.15);
      g.clip();
      blob(x - rx * 0.1, y - ry * 0.05, rx * 0.92, ry * 0.95, tones[Math.min(tones.length - 1, 1 + (row > 1 ? 1 : 0))]!);
      if (row >= 2) blob(x - rx * 0.2, y - ry * 0.2, rx * 0.6, ry * 0.75, tones[Math.min(tones.length - 1, 3)]!);
      g.restore();
    }
  }
  // long streaks across the foot, as the painting's wisps
  for (let k = 0; k < 26; k++) {
    const y = H * (0.6 + rnd() * 0.32);
    const x = rnd() * W;
    const len = W * (0.05 + rnd() * 0.15);
    g.fillStyle = tones[1 + Math.floor(rnd() * 2)]!;
    for (const dx of [-W, 0, W]) {
      g.beginPath();
      g.ellipse(x + dx, y, len, 2 + rnd() * 4, 0, 0, Math.PI * 2);
      g.fill();
    }
  }
  // the foot fades into the ground haze
  const fade = g.createLinearGradient(0, H * 0.8, 0, H);
  fade.addColorStop(0, 'rgba(0,0,0,0)');
  fade.addColorStop(1, 'rgba(0,0,0,1)');
  g.globalCompositeOperation = 'destination-out';
  g.fillStyle = fade;
  g.fillRect(0, H * 0.8, W, H * 0.2);
  g.globalCompositeOperation = 'source-over';
  tex.update();
  tex.hasAlpha = true;
  tex.wrapU = Texture.WRAP_ADDRESSMODE;
  tex.wrapV = Texture.CLAMP_ADDRESSMODE;
  return tex;
}
