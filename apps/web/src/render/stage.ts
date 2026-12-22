import {
  Color3,
  Color4,
  Constants,
  DefaultRenderingPipeline,
  DirectionalLight,
  Engine,
  GlowLayer,
  HemisphericLight,
  ImageProcessingConfiguration,
  PointLight,
  SpotLight,
  Scene,
  ShadowGenerator,
  MotionBlurPostProcess,
  StandardMaterial,
  UniversalCamera,
  Vector3,
  type AbstractMesh,
} from '@babylonjs/core';
import { Ink } from './ink.ts';
import { mouthsFirst, Toon } from './toon.ts';

/** How a shot wants the picture to look. Every value has a default; a shot sets what differs. */
export interface Look {
  /** Background and fog colour */
  sky: string;
  fog: number;
  /** Fog colour, if not the sky's */
  fogColor?: string;
  /** Key light: direction it shines in, colour, strength */
  key: [number, number, number];
  keyColor: string;
  keyPower: number;
  /** Rim light from behind the characters */
  rimColor: string;
  rimPower: number;
  /** Ambient from above / below */
  ambient: string;
  ground: string;
  ambientPower: number;
  bloom: number;
  exposure: number;
  contrast: number;
  vignette: number;
  grain: number;
  /** Motion blur of what moves fast (runners, the flying logo), as 1996's MotionBlurr trails: 0 off */
  blur?: number;
  /**
   * A light from the camera on the people only: the sprites of 1996 are drawn lit, bright against the dark
   * paintings, whatever the light of the place. 0 off; its colour is the key's.
   */
  fill?: number;
  /** Near and far planes (metres); 0.05 and 2000 unless a shot sees further (the wasteland: 0.2, 30000) */
  near?: number;
  far?: number;
  /** Strength of the ink lines (render/ink.ts), 1 by default */
  ink?: number;
  /** Beyond this distance (metres) nothing is inked: 40 by default */
  inkFar?: number;
  /** Depth by shade over the whole picture (render/ink.ts `shade`), 0.6 by default; 0 for flat cards */
  shade?: number;
  /**
   * The people's colours times this (they are cels with colours of their own, render/toon.ts): the purple-black
   * the ninja is drawn in against the storm and the charged blue, where the alley's pictures have him navy.
   */
  cast?: [number, number, number];
  /** and plus this: with `cast`, navy becomes the purple-black of aSEQ1_NINJA, aSEQ14 and aSEQ16. Both in linear light. */
  castAdd?: [number, number, number];
  /** How much warm paint (skin, wraps, scarf) is spared the cast: default 1 */
  castWarm?: number;
  /** The people's shadow tone, as a share of their colour: 0.36 by default; near 0: black, as aSEQ1_NINJA is inked */
  castDark?: number;
  /** How far `castAdd` goes down with the tone: default 0, not at all */
  castDeep?: number;
  /** Lightning on the near things: where it stands (towards it) and how strong, 0 to 1 */
  bolt?: [number, number, number, number];
  /** Added to skin and wraps alone, linear light (the pale fists of the charge) */
  skinAdd?: [number, number, number];
  /** Taken off everything far away (past 40 m), linear light: 1996's far night is navy, with hardly any red or green in it */
  night?: [number, number, number];
}

const DEFAULT: Look = {
  sky: '#02030c', fog: 0.012, key: [0.4, -0.8, -0.45], keyColor: '#8aa0ff', keyPower: 2.2,
  rimColor: '#ff3a50', rimPower: 3.0, ambient: '#3a4a8a', ground: '#0a0612', ambientPower: 0.6,
  bloom: 0.45, exposure: 1.0, contrast: 1.25, vignette: 2.0, grain: 5,
};

/**
 * The 3D side: engine, scene, one camera that the shots move, the lights every shot shares, and the
 * picture effects. A shot changes the look with `look()`, never by making lights of its own; that keeps
 * the number of lights a material sees under Babylon's limit.
 */
export class Stage {
  readonly engine: Engine;
  readonly scene: Scene;
  readonly camera: UniversalCamera;
  readonly key: DirectionalLight;
  readonly rim: DirectionalLight;
  readonly ambient: HemisphericLight;
  /** A light a shot may put anywhere (a lamp, the kiosk, lightning) */
  readonly lamp: PointLight;
  /** A second lamp for a shot (the lamps over the bar's wall), a soft cone too. Off after every `look()`. */
  readonly lamp2: SpotLight;
  /** A lamp that throws a cone, soft at its edge (the alley's door lamp). Off after every `look()`. */
  readonly spot: SpotLight;
  /** The light on the people only (`Look.fill`), from the camera's side */
  readonly fill: DirectionalLight;
  readonly shadows: ShadowGenerator;
  /** Shadows in the spot's light: whoever runs through a lamp's pool throws one */
  readonly spotShadows: ShadowGenerator;
  readonly glow: GlowLayer;
  readonly motion: MotionBlurPostProcess;
  readonly pipeline: DefaultRenderingPipeline;
  /** Ink lines drawn on the picture (render/ink.ts); null in the low mode */
  readonly ink: Ink | null;
  /** `#cam=px,py,pz,tx,ty,tz,fov` in the URL: the camera held there, whatever the shot says (for fitting cameras) */
  override: number[] | null = null;
  /** The look now in force */
  current: Look = { ...DEFAULT };
  /** Black (0) to normal (1), from the palette fades of 1996 */
  brightness = 1;
  /** 0 to 1: the picture goes white */
  flash = 0;
  private readonly cover: HTMLDivElement;
  private filter = '';

  constructor(canvas: HTMLCanvasElement, readonly low = false) {
    this.engine = new Engine(canvas, true, { stencil: true, preserveDrawingBuffer: true }, true);
    const scene = (this.scene = new Scene(this.engine));
    // Blender's z-up right-handed metres, exported y-up: a point (x, y, z) in Blender is (x, z, -y) here
    scene.useRightHandedSystem = true;
    scene.clearColor = new Color4(0, 0, 0, 1);
    scene.fogMode = Scene.FOGMODE_EXP2;
    scene.ambientColor = new Color3(0.1, 0.1, 0.12);
    mouthsFirst(scene);

    this.camera = new UniversalCamera('camera', new Vector3(0, 1.6, 6), scene);
    this.camera.minZ = 0.05;
    this.camera.maxZ = 2000;
    this.camera.fov = 0.8;
    this.camera.inputs.clear();
    this.camera.setTarget(new Vector3(0, 1.2, 0));

    this.key = new DirectionalLight('key', new Vector3(...DEFAULT.key), scene);
    this.key.position = new Vector3(-20, 40, 30);
    this.key.shadowMinZ = 1;
    this.key.shadowMaxZ = 120;
    this.rim = new DirectionalLight('rim', new Vector3(0, -0.3, 1), scene);
    this.ambient = new HemisphericLight('ambient', new Vector3(0, 1, 0), scene);
    this.lamp = new PointLight('lamp', new Vector3(0, 3, 0), scene);
    this.lamp.intensity = 0;
    this.lamp.range = 30;
    this.lamp2 = new SpotLight('lamp2', new Vector3(0, 3, 0), new Vector3(0, -1, 0), 2.6, 8, scene);
    this.lamp2.intensity = 0;
    this.spot = new SpotLight('spot', new Vector3(0, 3, 0), new Vector3(0, -1, 0), 1.2, 1, scene);
    this.spot.intensity = 0;
    this.spot.shadowMinZ = 0.4;
    this.spot.shadowMaxZ = 14;
    Toon.cut.radius = 0;
    this.fill = new DirectionalLight('fill', new Vector3(0, -0.3, -1), scene);
    this.fill.intensity = 0;
    this.fill.includedOnlyMeshes = [];

    this.shadows = new ShadowGenerator(low ? 1024 : 2048, this.key);
    this.shadows.usePercentageCloserFiltering = true;
    this.shadows.filteringQuality = ShadowGenerator.QUALITY_MEDIUM;
    this.shadows.bias = 0.002;
    this.shadows.normalBias = 0.02;

    this.spotShadows = new ShadowGenerator(1024, this.spot);
    this.spotShadows.usePercentageCloserFiltering = true;
    this.spotShadows.filteringQuality = ShadowGenerator.QUALITY_MEDIUM;
    this.spotShadows.bias = 0.0006;
    this.spotShadows.normalBias = 0.02;

    this.glow = new GlowLayer('glow', scene, { blurKernelSize: 48 });
    this.glow.intensity = 0.8;
    // Eyes, lamps and neon glow. The paintings of 1996 on backdrops and cards are emissive too (they are unlit),
    // but must stay sharp: they don't glow, except the slash.
    this.glow.customEmissiveColorSelector = (_mesh, _sub, material, result) => {
      const m = material as StandardMaterial & { emissiveColor?: Color3 };
      // (neon tubes are unlit too, and are the one thing that must have a halo: the glass glows on the air round it)
      if ((m.disableLighting && m.name !== 'slash' && !m.name.includes('neon_')) || m.metadata?.noGlow) {
        result.set(0, 0, 0, 0);
        return;
      }
      const e = m.emissiveColor ?? Color3.Black();
      // the letters' tubes throw a halo; the thin frame and the door's strip only a breath of one, or the whole
      // board turns to pink milk
      const k = /neon_[abc]$/.test(m.name) ? 0.5 : m.name.includes('neon_') ? 0.12 : 1;
      result.set(e.r * k, e.g * k, e.b * k, 1);
    };

    const pipe = (this.pipeline = new DefaultRenderingPipeline('look', true, scene, [this.camera]));
    // object-based motion blur: smears what moves between two frames, so a runner's limbs and a flying logo
    // trail as they do in 1996 (the screen there was averaged with the last one)
    this.ink = low ? null : new Ink(scene);
    this.motion = new MotionBlurPostProcess('motion', scene, 1.0, this.camera, undefined, undefined, undefined, Constants.TEXTURETYPE_HALF_FLOAT, undefined, this.ink?.gbuffer ?? false);
    this.motion.isObjectBased = true;
    this.motion.motionBlurSamples = 16;
    this.motion.motionStrength = 0;
    pipe.samples = low ? 1 : 4;
    pipe.fxaaEnabled = true;
    pipe.bloomEnabled = !low;
    pipe.bloomKernel = 64;
    pipe.bloomScale = 0.5;
    pipe.imageProcessingEnabled = true;
    const ip = pipe.imageProcessing;
    ip.toneMappingEnabled = true;
    ip.toneMappingType = ImageProcessingConfiguration.TONEMAPPING_STANDARD;
    ip.vignetteEnabled = true;
    ip.vignetteColor = new Color4(0, 0, 0, 0);
    ip.vignetteStretch = 0.5;
    pipe.grainEnabled = !low;
    pipe.grain.animated = true;
    this.ink?.attach(this.camera);

    // Fades and flashes of the palette, as a cover over the picture
    this.cover = document.createElement('div');
    Object.assign(this.cover.style, { position: 'fixed', pointerEvents: 'none', inset: '0', zIndex: '1' });
    canvas.insertAdjacentElement('afterend', this.cover);
    this.look({});
  }

  /** Set the look of a shot: everything not given goes back to the default. */
  look(l: Partial<Look>): void {
    this.spot.intensity = 0;
    this.lamp2.intensity = 0;
    const o = (this.current = { ...DEFAULT, ...l });
    const sky = Color3.FromHexString(o.sky);
    this.scene.clearColor = new Color4(sky.r, sky.g, sky.b, 1);
    this.scene.fogColor = o.fogColor ? Color3.FromHexString(o.fogColor) : sky;
    this.scene.fogDensity = o.fog;
    this.key.direction = new Vector3(...o.key).normalize();
    this.key.position = this.key.direction.scale(-60);
    this.key.diffuse = Color3.FromHexString(o.keyColor);
    this.key.intensity = o.keyPower;
    this.rim.diffuse = Color3.FromHexString(o.rimColor);
    this.rim.intensity = o.rimPower;
    // (the intro aims it for itself: left there, it lit every wall after the intro blue from the wrong side)
    this.rim.direction = new Vector3(0, -0.3, 1);
    this.ambient.diffuse = Color3.FromHexString(o.ambient);
    this.ambient.groundColor = Color3.FromHexString(o.ground);
    this.ambient.intensity = o.ambientPower;
    this.pipeline.bloomWeight = o.bloom;
    this.motion.motionStrength = o.blur ?? 0;
    this.fill.intensity = o.fill ?? 0;
    this.camera.minZ = o.near ?? 0.05;
    this.camera.maxZ = o.far ?? 2000;
    if (this.ink) {
      this.ink.strength = o.ink ?? 1;
      this.ink.far = o.inkFar ?? 40;
      this.ink.shade = o.shade ?? 0.6;
      this.ink.night = o.night ?? [0, 0, 0];
    }
    Toon.tint.set(...(o.cast ?? [1, 1, 1]));
    Toon.add.set(...(o.castAdd ?? [0, 0, 0]));
    Toon.warm = o.castWarm ?? 1;
    Toon.celDark = o.castDark ?? 0.36;
    Toon.deep = o.castDeep ?? 0;
    Toon.bolt.set(...(o.bolt ?? [0, 1, 0, 0]));
    Toon.skin.set(...(o.skinAdd ?? [0, 0, 0]));
    this.fill.diffuse = Color3.FromHexString(o.keyColor).add(new Color3(0.25, 0.25, 0.25));
    this.pipeline.bloomThreshold = 0.7;
    const ip = this.pipeline.imageProcessing;
    ip.exposure = o.exposure;
    ip.contrast = o.contrast;
    ip.vignetteWeight = o.vignette;
    this.pipeline.grain.intensity = o.grain;
    // the light a fully lit surface gets: the cel bands are shares of it
    const lum = (c: Color3): number => c.r * 0.299 + c.g * 0.587 + c.b * 0.114;
    Toon.over = 0;
    Toon.pool = null;
    Toon.exposure = o.exposure;
    Toon.contrast = 1.25;
    Toon.ref = lum(this.key.diffuse) * o.keyPower + lum(this.ambient.diffuse) * o.ambientPower;
  }

  /** The rim light shines from behind the subject, towards the camera. */
  aimRim(subject: Vector3): void {
    const d = this.camera.position.subtract(subject);
    d.y = -Math.abs(d.length()) * 0.25;
    this.rim.direction = d.normalize().scale(-1).multiplyInPlace(new Vector3(1, -1, 1));
  }

  /** Point the camera from `pos` at `target`, with a vertical field of view in radians. It is always level: no shot tilts it. */
  shoot(pos: Vector3, target: Vector3, fov = 0.8): void {
    const o = this.override;
    if (o) [pos, target, fov] = [new Vector3(o[0], o[1], o[2]), new Vector3(o[3], o[4], o[5]), o[6] ?? fov];
    this.camera.position.copyFrom(pos);
    this.camera.setTarget(target);
    this.camera.fov = fov;
    this.camera.rotation.z = 0;
  }

  /** The people the fill light lights. */
  /**
   * What only the lamps light (the bar's wall and door): out of the moon's, the sky's and the rim's light, so that
   * it shows the lamp's dome and the neon's pink on it and is dark beyond them, as painted.
   */
  lampOnly(meshes: AbstractMesh[]): void {
    for (const l of [this.key, this.rim, this.ambient]) l.excludedMeshes.push(...meshes);
  }

  lightPeople(meshes: AbstractMesh[]): void {
    this.fill.includedOnlyMeshes.push(...meshes);
  }

  castShadows(meshes: AbstractMesh[]): void {
    for (const m of meshes) this.shadows.addShadowCaster(m, false);
    // (a lamp stands inside its own hood and post: they do not shade it)
    for (const m of meshes) if (!/post|metal|lamp|steel|iron|capsule/.test(`${m.name} ${m.material?.name}`)) this.spotShadows.addShadowCaster(m, false);
  }

  /** Called once a frame after the shot has done its work. */
  present(): void {
    this.ink?.sync();
    // (no light, no shadow map to draw)
    const map = this.spotShadows.getShadowMap();
    if (map) map.refreshRate = this.spot.intensity > 0 ? 1 : 0;
    if (this.fill.intensity > 0) {
      // from over the camera's left shoulder, a little above, as the sprites are lit
      const f = this.camera.getForwardRay(1).direction;
      const r = Vector3.Cross(f, Vector3.Up()).normalize();
      this.fill.direction = f.add(r.scale(0.45)).add(new Vector3(0, -0.45, 0)).normalize();
    }
    const b = Math.max(0, Math.min(1, this.brightness));
    const f = Math.max(0, Math.min(1, this.flash));
    // 1996 fades by ADDING to every colour of the palette, clamped (ILBM_Palette: value + fade): a fade to black
    // takes the same amount off every colour, so a dark picture is gone long before the fade is through (the
    // night scenes come in late and go out early), and a flash to white lifts everything and keeps every shape.
    // On the canvas: brightness(1/c) then contrast(c) with c = 1 + 2s is x - s; between two inversions, x + s.
    const sub = 1 - b;
    const canvas = this.engine.getRenderingCanvas();
    if (canvas) {
      const off = (k: number): string => `brightness(${(1 / (1 + 2 * k)).toFixed(4)}) contrast(${(1 + 2 * k).toFixed(4)})`;
      const filter = f > 0.001 ? `invert(1) ${off(f)} invert(1)` : sub > 0.001 ? off(sub) : '';
      if (filter !== this.filter) canvas.style.filter = this.filter = filter;
    }
    // (and quite black at the end of a fade, whatever glows)
    this.cover.style.background = `rgba(0,0,0,${b < 0.02 && f <= 0.001 ? 1 : 0})`;
    this.scene.render();
  }

  get width(): number {
    return this.engine.getRenderWidth();
  }

  get height(): number {
    return this.engine.getRenderHeight();
  }
}
