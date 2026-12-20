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
    // (gSEQ9_FOG: blue-grey heaps, their lit tops a greener blue; laid over the ruins half transparent, so the
    // city shows through the whole bank)
    const spec = [
      { d: 0, w: 170, h: 26, y: 0, tones: ['#3a4884', '#465894', '#5468a4', '#5a74ac'], alpha: 0.55, seed: 3, speed: 0.6 },
      { d: -8, w: 150, h: 19, y: -0.5, tones: ['#34427c', '#40508c', '#4c609c', '#526ca4'], alpha: 0.5, seed: 11, speed: 1.0 },
      { d: -16, w: 130, h: 13, y: -1, tones: ['#2e3a72', '#3a4884', '#465894', '#4a649c'], alpha: 0.45, seed: 29, speed: 1.5 },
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
  show(at: Vector3 | null, t = 0, opacity = 1, turned = false, scale = 1): void {
    this.root.setEnabled(at !== null);
    if (!at) return;
    this.root.position.copyFrom(at);
    // (`turned`: for a camera that looks the other way, towards -z; `scale`: a bigger bank, further off)
    this.root.rotation.y = turned ? Math.PI : 0;
    this.root.scaling.setAll(scale);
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
  // the top of the bank is a skyline of its own: heaps piled high here, low there (three slow waves), and on
  // it puffs of every size, so no two are alike and none stand in a row
  const top = (x: number): number => {
    const u = (x / W) * Math.PI * 2;
    return H * (0.42 - 0.16 * Math.sin(u + seed) - 0.1 * Math.sin(2 * u + seed * 1.7) - 0.05 * Math.sin(5 * u + seed * 0.6));
  };
  g.fillStyle = tones[0]!;
  g.beginPath();
  g.moveTo(0, H);
  for (let x = 0; x <= W; x += 8) g.lineTo(x, top(x) + H * 0.06);
  g.lineTo(W, H);
  g.fill();
  // back to front: the body tone, a lighter cap on what faces up and left, a thin lit rim on the tops
  for (let row = 0; row < 3; row++) {
    const n = 26 + row * 10;
    for (let k = 0; k < n; k++) {
      const x = rnd() * W;
      const size = (0.35 + rnd() * rnd() * 1.6) * (1 - row * 0.2);
      const rx = W * 0.022 * size * (1 + rnd() * 0.6);
      const ry = H * 0.13 * size;
      const y = top(x) + H * (0.02 + row * 0.13) + (rnd() - 0.3) * H * 0.08;
      blob(x, y, rx, ry, tones[0]!);
      g.save();
      g.beginPath();
      g.rect(0, 0, W, y + ry * 0.1);
      g.clip();
      blob(x - rx * 0.08, y - ry * 0.1, rx * 0.9, ry * 0.9, tones[1]!);
      if (rnd() < 0.6) blob(x - rx * 0.16, y - ry * 0.28, rx * 0.66, ry * 0.7, tones[2]!);
      if (row === 0 && rnd() < 0.5) blob(x - rx * 0.2, y - ry * 0.55, rx * 0.4, ry * 0.42, tones[3]!);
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
