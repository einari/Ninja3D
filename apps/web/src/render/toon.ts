import {
  Color3,
  Constants,
  MaterialPluginBase,
  PBRMaterial,
  StandardMaterial,
  type AbstractMesh,
  type Material,
  type Scene,
  type UniformBuffer,
  RegisterClass,
} from '@babylonjs/core';

/**
 * Cel shading. The drawings of 1996 have flat colour in two or three tones (shadow, lit, a highlight) and
 * dark outlines. Every material in the remake is a StandardMaterial with this plugin: after Babylon has
 * summed the light a pixel gets, the plugin snaps that light to bands, keeping its hue. The bands are
 * relative to `Toon.ref`, the light a fully lit surface gets in the current shot, so a shot can make the
 * night darker or brighter without the bands collapsing.
 */
export const Toon = {
  /** Light of a fully lit surface (set by the stage from the look every frame) */
  ref: 1,
  /** Edges between shadow / mid and mid / lit, as shares of `ref`, and the softness of an edge */
  edge1: 0.22,
  edge2: 0.62,
  soft: 0.03,
  /** Levels of the three tones, as shares of `ref` */
  dark: 0.32,
  mid: 0.68,
  lit: 1.0,
  /** A specular highlight is a hard spot of this strength above this level */
  specEdge: 0.45,
  specLevel: 0.35,
  /**
   * The people are cels (`ToonOptions.cel`): the light of the place only says which tone a spot gets; the
   * tones themselves are the character's own colours (lit: the albedo, then these shares of it), times the
   * shot's `tint`. A sprite of 1996 has the same colours on every background.
   */
  // (1996 paints two tones and a rare highlight: the main tone is the colour itself, the shadow about 0.6 of it
  // on the screen, 0.36 in linear light)
  celDark: 0.36,
  celMid: 0.9,
  tint: new Color3(1, 1, 1),
  /** Added to the people's colours after the tint (`Look.castAdd`) */
  add: new Color3(0, 0, 0),
};

class ToonPlugin extends MaterialPluginBase {
  constructor(material: StandardMaterial, readonly cel = false) {
    super(material, 'Toon', 300, undefined, true, true);
  }

  override getClassName(): string {
    return 'ToonPlugin';
  }

  override isCompatible(shaderLanguage: number): boolean {
    return shaderLanguage === 0;
  }

  override getUniforms() {
    return {
      ubo: [
        { name: 'toonA', size: 4, type: 'vec4' },
        { name: 'toonB', size: 4, type: 'vec4' },
        { name: 'toonC', size: 4, type: 'vec4' },
        { name: 'toonD', size: 4, type: 'vec4' },
      ],
      fragment: 'uniform vec4 toonA; uniform vec4 toonB; uniform vec4 toonC; uniform vec4 toonD;',
    };
  }

  override bindForSubMesh(ubo: UniformBuffer): void {
    const r = Math.max(1e-3, Toon.ref);
    ubo.updateFloat4('toonA', Toon.edge1 * r, Toon.edge2 * r, Toon.soft * r, Toon.dark * r);
    ubo.updateFloat4('toonB', Toon.mid * r, Toon.lit * r, Toon.specEdge, Toon.specLevel);
    if (this.cel) {
      // the same edges; the levels are shares of the albedo, and the light's colour is not used
      ubo.updateFloat4('toonA', Toon.edge1 * r, Toon.edge2 * r, Toon.soft * r, Toon.celDark);
      ubo.updateFloat4('toonB', Toon.celMid, 1, Toon.specEdge, Toon.specLevel);
    }
    ubo.updateFloat4('toonC', Toon.tint.r, Toon.tint.g, Toon.tint.b, this.cel ? 1 : 0);
    ubo.updateFloat4('toonD', Toon.add.r, Toon.add.g, Toon.add.b, 0);
  }

  override getCustomCode(shaderType: string): Record<string, string> | null {
    if (shaderType !== 'fragment') return null;
    return {
      // right after the loop over the lights, before anything uses the sums
      '!aggShadow=aggShadow\\/numLights;': `
        {
          float tL = dot(diffuseBase, vec3(0.299, 0.587, 0.114));
          vec3 tC = tL > 1e-4 ? diffuseBase / tL : vec3(1.0);
          float w = toonA.z;
          float q = toonA.w
            + (toonB.x - toonA.w) * smoothstep(toonA.x - w, toonA.x + w, tL)
            + (toonB.y - toonB.x) * smoothstep(toonA.y - w, toonA.y + w, tL);
          diffuseBase = toonC.w > 0.5 ? toonC.rgb * q : tC * q;
#ifdef SPECULARTERM
          float sL = dot(specularBase, vec3(0.3333));
          specularBase = vec3(smoothstep(toonB.z - 0.03, toonB.z + 0.03, sL) * toonB.w);
#endif
        }
        aggShadow=aggShadow/numLights;`,
      CUSTOM_FRAGMENT_BEFORE_FOG: 'if (toonC.w > 0.5) color.rgb += toonD.rgb;',
    };
  }
}

// materials with the plugin can be cloned (Material.clone copies plugins by class name)
RegisterClass('BABYLON.ToonPlugin', ToonPlugin);

export interface ToonOptions {
  /** Glows by itself, no light */
  unlit?: boolean;
  /** Strength of a hard highlight (0: none) */
  shine?: number;
  /** Shows its own colours this much even unlit (clouds, painted skies) */
  glow?: number;
  /** A cel: its own colours whatever the light (the people) */
  cel?: boolean;
}

/** A cel-shaded StandardMaterial with the colours and textures of a glTF material. */
export function toonify(src: Material, scene: Scene, o: ToonOptions = {}): StandardMaterial {
  const m = new StandardMaterial(src.name, scene);
  m.maxSimultaneousLights = 8;
  m.specularColor = Color3.Black();
  if (src instanceof PBRMaterial) {
    m.diffuseColor = src.albedoColor.clone();
    m.diffuseTexture = src.albedoTexture;
    m.emissiveColor = src.emissiveColor.clone();
    m.emissiveTexture = src.emissiveTexture;
    m.alpha = src.alpha;
    m.backFaceCulling = src.backFaceCulling;
    if (src.transparencyMode === Constants.ALPHA_COMBINE || src.transparencyMode === 1) {
      m.transparencyMode = src.transparencyMode;
      if (m.diffuseTexture) m.diffuseTexture.hasAlpha = true;
      m.useAlphaFromDiffuseTexture = true;
      m.alphaCutOff = src.alphaCutOff;
    }
  }
  if (o.unlit) {
    m.disableLighting = true;
    m.emissiveColor = m.diffuseColor.clone();
    m.emissiveTexture = m.diffuseTexture;
  } else {
    if (o.glow) {
      m.emissiveTexture = m.diffuseTexture;
      m.emissiveColor = m.diffuseTexture ? new Color3(1, 1, 1).scale(o.glow) : m.diffuseColor.scale(o.glow);
      m.metadata = { noGlow: true };
    }
    if (o.shine) m.specularColor = new Color3(1, 1, 1).scale(o.shine);
    m.specularPower = 48;
    new ToonPlugin(m, !!o.cel);
  }
  return m;
}

/** Give these meshes materials of their own (clones, cel shading and all), e.g. to clip one actor alone. */
export function ownMaterials(meshes: AbstractMesh[], suffix: string): void {
  const made = new Map<Material, Material>();
  for (const mesh of meshes) {
    const src = mesh.material;
    if (!src) continue;
    let c = made.get(src);
    if (!c) {
      c = src.clone(`${src.name}${suffix}`) ?? src;
      if (c !== src && c instanceof StandardMaterial && src.pluginManager?.getPlugin('Toon') && !c.pluginManager?.getPlugin('Toon')) new ToonPlugin(c, (src.pluginManager.getPlugin('Toon') as ToonPlugin).cel);
      made.set(src, c);
    }
    mesh.material = c;
  }
}

/** Swap every material of these meshes for its cel-shaded twin (shared by name). */
export function toonMeshes(meshes: AbstractMesh[], scene: Scene, pick: (name: string) => ToonOptions = () => ({})): void {
  const made = new Map<Material, StandardMaterial>();
  for (const mesh of meshes) {
    const src = mesh.material;
    if (!src || src instanceof StandardMaterial) continue;
    let t = made.get(src);
    if (!t) {
      t = toonify(src, scene, pick(src.name));
      made.set(src, t);
    }
    mesh.material = t;
  }
  for (const src of made.keys()) src.dispose(false, false);
}

/**
 * Draw the insides of mouths and the eyeballs (the `<id>_eyes` materials) before everything else. The ink
 * hull of a face writes its depth into the hole of an open mouth after the face is drawn, and a mouth drawn
 * after that is hidden there: the hole showed a ring of whatever was behind the head.
 */
export function mouthsFirst(scene: Scene): void {
  // (the storm sky first of all: it is drawn without depth, behind everything)
  const rank = (s: { getMaterial(): Material | null }): number => {
    const n = s.getMaterial()?.name ?? '';
    return n === 'stormSky' ? -1 : /_(eyes|mouth)(@|$)/.test(n) ? 0 : 1;
  };
  scene.setRenderingOrder(0, (a, b) => rank(a) - rank(b));
}

/** Ink lines round a character: the inverted hull Babylon draws for `renderOutline`. */
export function ink(meshes: AbstractMesh[], width = 0.012, color = '#0a0612'): void {
  const c = Color3.FromHexString(color);
  for (const m of meshes) {
    if (!m.getTotalVertices()) continue;
    // the inside of a mouth and the eyeballs (all of the `<id>_eyes` material) sit in holes of the face: an
    // outline round them is a ring drawn across the face
    if (/_(eyes|mouth)(@|$)/.test(m.material?.name ?? '')) continue;
    m.renderOutline = true;
    m.outlineWidth = width;
    m.outlineColor = c;
  }
}
