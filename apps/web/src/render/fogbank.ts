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
      { d: 0, w: 170, h: 26, y: 0, tones: ['#3a4884', '#465894', '#5468a4', '#5a74ac'], alpha: 0.66, seed: 3, speed: 0.6 },
      { d: -8, w: 150, h: 19, y: -0.5, tones: ['#34427c', '#40508c', '#4c609c', '#526ca4'], alpha: 0.56, seed: 11, speed: 1.0 },
      { d: -16, w: 130, h: 13, y: -1, tones: ['#2e3a72', '#3a4884', '#465894', '#4a649c'], alpha: 0.46, seed: 29, speed: 1.5 },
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
  show(at: Vector3 | null, t = 0, opacity = 1, turned: boolean | number = false, scale = 1): void {
    this.root.setEnabled(at !== null);
    if (!at) return;
    this.root.position.copyFrom(at);
    // (`turned`: for a camera that looks the other way, towards -z; `scale`: a bigger bank, further off)
    this.root.rotation.y = typeof turned === 'number' ? turned : turned ? Math.PI : 0;       // (or the way it looks, as a heading)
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
  // (Round 22, gSEQ9_FOG again: it is one thick mass, its edge a cauliflower of small knobs on big ones, and inside it nothing
  // but broad patches a tone apart. Heaps of separate see-through balls, as it was, looked thin.)
  const mass = (drop: number, c: string, n: number, size: number): void => {
    g.fillStyle = c;
    g.beginPath();
    g.moveTo(0, H);
    for (let x = 0; x <= W; x += 8) g.lineTo(x, top(x) + H * drop);
    g.lineTo(W, H);
    g.fill();
    for (let k = 0; k < n; k++) {
      const x = ((k + rnd()) / n) * W;
      const r = size * (0.5 + rnd() * 1.1);
      const y = top(x) + H * drop + r * 0.35;
      blob(x, y, r * 1.35, r, c);
      for (let q = 0; q < 5; q++) {                                       // the knobs on it
        const a = Math.PI * (1.05 + 0.9 * ((q + rnd()) / 5));
        const kr = r * (0.22 + rnd() * 0.24);
        blob(x + Math.cos(a) * r * 1.25, y + Math.sin(a) * r * 0.92, kr * 1.2, kr, c);
      }
    }
  };
  mass(0.05, tones[2]!, 46, H * 0.085);                                    // what the moon lights: the rim of it
  mass(0.085, tones[1]!, 46, H * 0.085);
  mass(0.30, tones[0]!, 30, H * 0.11);
  for (let k = 0; k < 34; k++) {                                          // folds: a knobbly lit edge over its own shade
    const x = rnd() * W;
    const y = top(x) + H * (0.16 + rnd() * 0.34);
    const r = H * (0.05 + rnd() * 0.07);
    for (let q = 0; q < 7; q++) {
      const u = (q / 6) * 2 - 1;
      const kr = r * (0.45 + 0.3 * rnd());
      blob(x + u * r * 2.4, y + u * u * r * 0.7 + (rnd() - 0.5) * r * 0.3, kr * 1.3, kr * 0.85, tones[rnd() < 0.3 ? 2 : 1]!);
      blob(x + u * r * 2.4 + r * 0.2, y + u * u * r * 0.7 + r * 0.42, kr * 1.5, kr * 0.85, tones[0]!);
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
