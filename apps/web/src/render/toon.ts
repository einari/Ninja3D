import {
  Color3,
  Constants,
  MaterialPluginBase,
  PBRMaterial,
  StandardMaterial,
  Vector3,
  Vector4,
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
  /** Painted set materials: the share of the paint shown with no light, and how much of the light adds to it */
  paintOwn: 0.62,
  paintLit: 0.6,
  /** How much of the light's colour goes on a place's surfaces (the rest of the light is taken as white) */
  hue: 0.35,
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
  /** How much of the cast warm paint (skin, wraps, scarf) is spared: 1 all of it, 0 none (the intro: he is one
   * purple-black shape, wraps and all) */
  warm: 1,
  /** Added to the skin and wraps alone (linear light): the close pictures of the charge draw the wrapped fists a
   *  pale tan, far lighter than the same wraps in the long shots. */
  skin: new Color3(0, 0, 0),
  /**
   * Cuts drawn on the people (the mutant's, aSEQ21_CUT): up to three thin red lines, each where a plane meets
   * the skin, within `radius` of `origin`. A plane is (normal, distance from the origin); a line is drawn where
   * `lows[i] < dot(p - origin, sweep.xyz) < sweep.w`, so it can grow along the body and stay on one part of
   * it. `radius` 0: none. Reset by every `Stage.look()`.
   */
  cut: {
    origin: new Vector3(), radius: 0, width: 0.006,
    planes: [new Vector4(), new Vector4(), new Vector4()],
    sweeps: [new Vector4(), new Vector4(), new Vector4()],
    lows: [0, 0, 0],
  },
};

class ToonPlugin extends MaterialPluginBase {
  /** How far this one figure is sunk into the night (0..1): dimmed and greyed towards blue, warm paint and all */
  night = 0;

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
        { name: 'toonE', size: 4, type: 'vec4' },
        { name: 'toonCutO', size: 4, type: 'vec4' },
        { name: 'toonCutW', size: 4, type: 'vec4' },
        { name: 'toonCutP0', size: 4, type: 'vec4' },
        { name: 'toonCutS0', size: 4, type: 'vec4' },
        { name: 'toonCutP1', size: 4, type: 'vec4' },
        { name: 'toonCutS1', size: 4, type: 'vec4' },
        { name: 'toonCutP2', size: 4, type: 'vec4' },
        { name: 'toonCutS2', size: 4, type: 'vec4' },
      ],
      fragment: 'uniform vec4 toonA; uniform vec4 toonB; uniform vec4 toonC; uniform vec4 toonD; uniform vec4 toonE; uniform vec4 toonCutO; uniform vec4 toonCutW;'
        + ' uniform vec4 toonCutP0; uniform vec4 toonCutS0; uniform vec4 toonCutP1; uniform vec4 toonCutS1; uniform vec4 toonCutP2; uniform vec4 toonCutS2;',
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
    ubo.updateFloat4('toonC', Toon.tint.r, Toon.tint.g, Toon.tint.b, this.cel ? 1 + Toon.warm : 0);
    ubo.updateFloat4('toonD', Toon.add.r, Toon.add.g, Toon.add.b, this.night);
    ubo.updateFloat4('toonE', Toon.skin.r, Toon.skin.g, Toon.skin.b, (globalThis as { HUE?: number }).HUE ?? Toon.hue);
    const k = Toon.cut;
    ubo.updateFloat4('toonCutO', k.origin.x, k.origin.y, k.origin.z, this.cel ? k.radius : 0);
    ubo.updateFloat4('toonCutW', k.width, k.lows[0], k.lows[1], k.lows[2]);
    for (let i = 0; i < 3; i++) {
      ubo.updateVector4(`toonCutP${i}`, k.planes[i]);
      ubo.updateVector4(`toonCutS${i}`, k.sweeps[i]);
    }
  }

  override getCustomCode(shaderType: string): Record<string, string> | null {
    if (shaderType !== 'fragment') return null;
    return {
      // right after the loop over the lights, before anything uses the sums
      '!aggShadow=aggShadow\\/numLights;': `
        {
          float tL = dot(diffuseBase, vec3(0.299, 0.587, 0.114));
          vec3 tC = tL > 1e-4 ? diffuseBase / tL : vec3(1.0);
          // (a place keeps its painted colours: only this share of the light's own colour goes on it. With all of it,
          // the blue night took the red out of every dark wall and left it teal - 1996 has no green in its stone)
          if (toonC.w < 0.5) tC = mix(vec3(1.0), tC, toonE.w);
          // (the people are cels with hard edges between their tones; a place is shaded smoothly: the same three
          // tones, but run into each other, so a wall turns from lit to dark as a wall does)
          float w = toonC.w > 0.5 ? toonA.z : max(toonA.z, 0.2);
          float q = toonA.w
            + (toonB.x - toonA.w) * smoothstep(toonA.x - w, toonA.x + w, tL)
            + (toonB.y - toonB.x) * smoothstep(toonA.y - w, toonA.y + w, tL);
          // (the cast of a shot is for cloth and steel; paint that is warm - skin, the wraps of hands and shins,
          // the red scarf - is never darkened or turned by it: 1996 keeps the wraps pink-tan on the purple ninja)
          // (nor is bright steel: the blade stays white-blue)
          float tWarm = (toonC.w - 1.0) * max(smoothstep(0.02, 0.12, baseColor.r - baseColor.b), smoothstep(0.5, 0.7, baseColor.g));
          diffuseBase = toonC.w > 0.5 ? mix(toonC.rgb, vec3(1.0), tWarm) * q : tC * q;
#ifdef SPECULARTERM
          float sL = dot(specularBase, vec3(0.3333));
          specularBase = vec3(smoothstep(toonB.z - 0.03, toonB.z + 0.03, sL) * toonB.w);
#endif
        }
        aggShadow=aggShadow/numLights;`,
      CUSTOM_FRAGMENT_DEFINITIONS: `
        float toonCutLine(vec3 q, vec4 P, vec4 S, float lo, float w) {
          float d = abs(dot(q, P.xyz) - P.w);
          float a = max(fwidth(d), 1e-5);
          float t = dot(q, S.xyz);
          return (1.0 - smoothstep(w - a, w + a, d)) * step(lo, t) * step(t, S.w);
        }`,
      CUSTOM_FRAGMENT_BEFORE_FOG: `if (toonC.w > 0.5) color.rgb += toonD.rgb * (1.0 - (toonC.w - 1.0) * max(smoothstep(0.02, 0.12, baseColor.r - baseColor.b), smoothstep(0.5, 0.7, baseColor.g)));
        if (toonC.w > 0.5) color.rgb += toonE.rgb * smoothstep(0.02, 0.12, baseColor.r - baseColor.b) * smoothstep(0.02, 0.06, baseColor.g);
        if (toonD.w > 0.0) color.rgb = mix(color.rgb, vec3(0.5, 0.52, 0.8) * dot(color.rgb, vec3(0.3, 0.59, 0.11)), toonD.w);
        if (toonCutO.w > 0.0) {
          vec3 cq = vPositionW - toonCutO.xyz;
          if (dot(cq, cq) < toonCutO.w * toonCutO.w) {
            float cm = max(toonCutLine(cq, toonCutP0, toonCutS0, toonCutW.y, toonCutW.x),
              max(toonCutLine(cq, toonCutP1, toonCutS1, toonCutW.z, toonCutW.x), toonCutLine(cq, toonCutP2, toonCutS2, toonCutW.w, toonCutW.x)));
            color.rgb = mix(color.rgb, vec3(0.62, 0.0, 0.01), cm);
          }
        }`,
    };
  }
}

// materials with the plugin can be cloned (Material.clone copies plugins by class name)
RegisterClass('BABYLON.ToonPlugin', ToonPlugin);

export interface ToonOptions {
  /** Glows by itself, no light */
  unlit?: boolean;
  /**
   * Painted, and shaded: the paint's own colours are what it shows in no light at all (`Toon.paintOwn` of them),
   * and light adds to that smoothly - the moon on what faces it, a lamp's colour on what is near it - and
   * shadows take it away. For the near, solid parts of a place that are painted in the counted colours of 1996:
   * purely unlit they were flat cut-outs, no wall told from the ground it stands on.
   */
  painted?: boolean | { own: number; lit: number };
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
  if (o.painted) {
    const c = m.diffuseTexture ? new Color3(1, 1, 1) : m.diffuseColor;
    const share = typeof o.painted === 'object' ? o.painted : { own: Toon.paintOwn, lit: Toon.paintLit };
    m.emissiveColor = c.scale(share.own);
    m.diffuseColor = c.scale(share.lit);
    m.emissiveTexture = null;
    m.metadata = { noGlow: true, painted: true };
  } else if (o.unlit) {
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

/** Sink the figure wearing these materials into the night by `k` (0..1); see `ToonPlugin.night`. */
export function nightOf(meshes: AbstractMesh[], k: number): void {
  for (const m of meshes) {
    const t = m.material?.pluginManager?.getPlugin('Toon') as ToonPlugin | null | undefined;
    if (t) t.night = k;
  }
}
