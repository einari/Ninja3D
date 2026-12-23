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
  /**
   * How much of the light above that of a fully lit surface (`ref`) a place shows: 0, a lamp only lifts a thing to its
   * lightest tone; 1, a lamp's pool has its hot spot and its own even falling off. Reset by every `Stage.look()`.
   */
  over: 0,
  /**
   * A lamp's pool: what a place lies in of it, in the colour the picture of 1996 has on the screen for the ground there
   * (null: the lamp's own light on the thing's paint). A darker paint takes it darker, a wall aslant to it less.
   */
  pool: null as string | null,
  /** The picture's exposure and contrast (`Stage.look`), for the colours above */
  exposure: 1.1,
  contrast: 1.25,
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
  /** How far `add` goes down with the tone (`Look.castDeep`): 0 not at all, 1 the shadows go black */
  deep: 0,
  /**
   * The game's lamps, all of them that are near, worked out here instead of by Babylon's lights (which are eight at most, and so
   * went on and off as one walked): for each its place and reach, its colour, its cone (cosines of the inner and outer edge; 0: it
   * shines all round). `many` has to be on before the first material is made; the demo leaves it off, and its shaders as they were.
   */
  many: false,
  lamps: Array.from({ length: 48 }, () => new Vector4()),
  lampCount: 0,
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
   * Lightning: where it comes from (towards it) and how strong, in shares of a thing's own colour. It is over and
   * above the light the tones are measured by (`ref`), so it lifts what it falls on instead of moving the scale.
   */
  bolt: new Vector4(0, 1, 0, 0),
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

const LAMPS = 16;
/** How many paints a figure may have mixed anew for a shot (`Repaint`). */
const PAINTS = 16;

/**
 * One paint of a figure as a shot of 1996 shows it. `from`: the paint it is made with (blender/characters); `to`: the
 * colour counted on the picture, in the light, and `shade`: in the shadow - both as they stand on the screen.
 */
export interface Repaint { from: string; to: string; shade?: string }

/** What a material has to put out to stand as `c` (0..1) on the screen after the picture's exposure, tone curve and contrast (Babylon's image processing, undone; it makes the sum linear first) */
export function lightFor(c: number, exposure: number, contrast: number): number {
  let lo = 0, hi = 1;
  for (let i = 0; i < 24; i++) {
    const x = (lo + hi) / 2, k = contrast - 1;
    const y = contrast < 1 ? 0.5 + (x - 0.5) * contrast : x + (x * x * (3 - 2 * x) - x) * k;
    if (y < c) lo = x; else hi = x;
  }
  return (-Math.log2(Math.max(1e-6, 1 - Math.min(0.9999, lo ** 2.2))) / 1.590579 / exposure) ** (1 / 2.2);
}

class ToonPlugin extends MaterialPluginBase {
  /** The paints mixed anew, as light: (from, brightness), (to), (shade) */
  paints: Vector4[] | null = null;
  /** How far this one figure is sunk into the night (0..1): dimmed and greyed towards blue, warm paint and all; 2 more: towards brown and purple */
  night = 0;
  /** Seen from inside it is raw and red: a body cut in two (the game) */
  raw = false;

  constructor(material: StandardMaterial, public cel = false) {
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
        { name: 'toonF', size: 4, type: 'vec4' },
        { name: 'toonN', size: 4, type: 'vec4' },
        { name: 'toonQ', size: 4, type: 'vec4' },
        ...Array.from({ length: PAINTS * 3 }, (_, i) => ({ name: `toonP${i}`, size: 4, type: 'vec4' })),
        ...(Toon.many ? ['toonLN', ...Array.from({ length: LAMPS * 3 }, (_, i) => `toonL${i}`)] : []).map((name) => ({ name, size: 4, type: 'vec4' })),
        { name: 'toonCutO', size: 4, type: 'vec4' },
        { name: 'toonCutW', size: 4, type: 'vec4' },
        { name: 'toonCutP0', size: 4, type: 'vec4' },
        { name: 'toonCutS0', size: 4, type: 'vec4' },
        { name: 'toonCutP1', size: 4, type: 'vec4' },
        { name: 'toonCutS1', size: 4, type: 'vec4' },
        { name: 'toonCutP2', size: 4, type: 'vec4' },
        { name: 'toonCutS2', size: 4, type: 'vec4' },
      ],
      fragment: 'uniform vec4 toonA; uniform vec4 toonB; uniform vec4 toonC; uniform vec4 toonD; uniform vec4 toonE; uniform vec4 toonF; uniform vec4 toonN; uniform vec4 toonQ; uniform vec4 toonCutO; uniform vec4 toonCutW;'
        + ' uniform vec4 toonCutP0; uniform vec4 toonCutS0; uniform vec4 toonCutP1; uniform vec4 toonCutS1; uniform vec4 toonCutP2; uniform vec4 toonCutS2;'
        + Array.from({ length: PAINTS * 3 }, (_, i) => ` uniform vec4 toonP${i};`).join('')
        + (Toon.many ? ' uniform vec4 toonLN;' + Array.from({ length: LAMPS * 3 }, (_, i) => ` uniform vec4 toonL${i};`).join('') : ''),
    };
  }

  override bindForSubMesh(ubo: UniformBuffer): void {
    const r = Math.max(1e-3, Toon.ref);
    ubo.updateFloat4('toonA', Toon.edge1 * r, Toon.edge2 * r, Toon.soft * r, Toon.dark * r);
    ubo.updateFloat4('toonB', Toon.mid * r, Toon.lit * r, Toon.specEdge, Toon.specLevel);
    if (this.cel) {
      // the same edges; the levels are shares of the albedo, and the light's colour is not used
      ubo.updateFloat4('toonA', Toon.edge1 * r, Toon.edge2 * r, Toon.soft * r, Toon.celDark);
      ubo.updateFloat4('toonB', Toon.celMid, 1, Toon.specEdge, Toon.specLevel * Math.min(1, Toon.celDark / 0.36));
    }
    if (this.cel) ubo.updateFloat4('toonC', Toon.tint.r, Toon.tint.g, Toon.tint.b, 1 + Toon.warm);
    else ubo.updateFloat4('toonC', Toon.over, 0, 0, 0);
    ubo.updateFloat4('toonD', Toon.add.r, Toon.add.g, Toon.add.b, this.night);
    ubo.updateFloat4('toonE', Toon.skin.r, Toon.skin.g, Toon.skin.b, this.cel ? Toon.deep : Toon.hue);
    ubo.updateVector4('toonF', Toon.bolt);
    const n = this.cel && this.paints ? this.paints.length / 3 : 0;
    ubo.updateFloat4('toonN', n, this.raw ? 1 : 0, 0, 0);
    const pool = this.cel || !Toon.pool ? null : [1, 3, 5].map((i) => lightFor(parseInt(Toon.pool!.slice(i, i + 2), 16) / 255, Toon.exposure, Toon.contrast));
    ubo.updateFloat4('toonQ', pool?.[0] ?? 0, pool?.[1] ?? 0, pool?.[2] ?? 0, pool ? 1 : 0);
    for (let i = 0; i < n * 3; i++) ubo.updateVector4(`toonP${i}`, this.paints![i]!);
    for (let i = n * 3; i < PAINTS * 3; i++) ubo.updateFloat4(`toonP${i}`, 0, 0, 0, 0);
    if (Toon.many) {
      ubo.updateFloat4('toonLN', Toon.lampCount, 0, 0, 0);
      for (let i = 0; i < LAMPS * 3; i++) ubo.updateVector4(`toonL${i}`, Toon.lamps[i]!);
    }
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
          vec3 tLamp = tC;
          float tOver = max(tL - toonB.y, 0.0);      // (evenly up to a ceiling of its own: what stands right under the lamp is not burnt out)
          // (and never less red than green: what little was left of it still made camouflage of the dark ground)
          if (toonC.w < 0.5) { tC = mix(vec3(1.0), tC, toonE.w); tC.r = max(tC.r, tC.g); }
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
          toonTone = q;
          // (the shadows of 1996 are other colours, not the same one darker: yellow goes to orange, olive skin to brown)
          float tOlive = smoothstep(0.06, 0.16, baseColor.g - baseColor.b) * smoothstep(-0.10, -0.02, baseColor.g - baseColor.r);
          vec3 tShade = mix(vec3(1.0), mix(vec3(1.15, 0.72, 0.5), vec3(1.55, 0.92, 0.4), smoothstep(0.72, 0.82, baseColor.g)), tOlive * clamp((1.0 - q) / 0.64, 0.0, 1.0));
          diffuseBase = toonC.w > 0.5 ? mix(toonC.rgb, vec3(1.0), tWarm) * q * tShade : tC * q;
          if (toonC.w < 0.5) toonOver = tLamp * tLamp * toonC.x * tOver / (1.0 + tOver / 5.0);
          ${Toon.many ? `vec3 tMany = vec3(0.0);
          ${Array.from({ length: LAMPS }, (_, i) => `if (toonLN.x > ${i}.5) tMany += toonLamp(vPositionW, normalW, toonL${i * 3}, toonL${i * 3 + 1}, toonL${i * 3 + 2});`).join('\n          ')}
          if (toonC.w > 0.5) diffuseBase += tMany * 0.5; else toonOver += tMany;` : ''}
          toonPool = smoothstep(0.1, 0.9, tOver) * clamp((tLamp.r - tLamp.b) * 0.9, 0.0, 1.0);
#ifdef SPECULARTERM
          float sL = dot(specularBase, vec3(0.3333));
          specularBase = vec3(smoothstep(toonB.z - 0.03, toonB.z + 0.03, sL) * toonB.w);
#endif
        }
        aggShadow=aggShadow/numLights;`,
      CUSTOM_FRAGMENT_DEFINITIONS: `
        float toonTone = 1.0;
        vec3 toonOver = vec3(0.0);
        float toonPool = 0.0;
        ${Toon.many ? `vec3 toonLamp(vec3 p, vec3 n, vec4 P, vec4 C, vec4 D) {
          vec3 l = P.xyz - p;
          float d2 = dot(l, l), x = d2 / (P.w * P.w);
          if (x >= 1.0) return vec3(0.0);
          l /= sqrt(d2);
          float a = (1.0 - x) * (1.0 - x) / (1.0 + 0.11 * d2) * clamp(dot(n, l) * 0.86 + 0.14, 0.0, 1.0);
          if (D.x > 0.0) a *= mix(0.12, 1.0, smoothstep(D.y, D.x, l.y));
          return C.rgb * a;
        }` : ''}
        // a paint mixed anew: the nearer this spot's paint is to one of the list, the more of that one it gets
        void toonMix(vec3 g, float l, vec4 from, vec4 to, vec4 shade, float t, inout vec4 sum, inout float near) {
          vec3 a = normalize(g + 0.03) - normalize(from.rgb + 0.03);
          float dl = length(g) - length(from.rgb);
          float d = dot(a, a) + 0.35 * dl * dl;
          near = min(near, d);
          float w = 1.0 / (d * d + 1e-7);
          sum += vec4(mix(shade.rgb, to.rgb, t) * clamp(l / from.w, 0.0, 1.6), 1.0) * w;
        }
        float toonCutLine(vec3 q, vec4 P, vec4 S, float lo, float w) {
          float d = abs(dot(q, P.xyz) - P.w);
          float a = max(fwidth(d), 1e-5);
          float t = dot(q, S.xyz);
          return (1.0 - smoothstep(w - a, w + a, d)) * step(lo, t) * step(t, S.w);
        }`,
      // (the lamp's share goes on here: Babylon cuts light times colour off at 1 before the texture is multiplied in)
      CUSTOM_FRAGMENT_BEFORE_FOG: `
        if (toonQ.w > 0.5) {
          float l = dot(baseColor.rgb * diffuseColor, vec3(0.3, 0.4, 0.3));
          color.rgb = mix(color.rgb, toonQ.rgb * clamp(l / 0.22, 0.35, 1.2), toonPool);
        }
        else if (toonC.w < 0.5) color.rgb += baseColor.rgb * diffuseColor * toonOver;
        if (toonN.x > 0.5) {
          vec3 b = max(baseColor.rgb * diffuseColor, vec3(0.0));
          vec3 g = b;
          float l = dot(b, vec3(0.3, 0.4, 0.3)) + 0.004;
          float t = clamp((toonTone - toonA.w) / max(0.01, toonB.x - toonA.w), 0.0, 1.0);
          vec4 sum = vec4(0.0);
          float near = 9.0;
          ${Array.from({ length: PAINTS }, (_, i) => `if (toonN.x > ${i}.5) toonMix(g, l, toonP${i * 3}, toonP${i * 3 + 1}, toonP${i * 3 + 2}, t, sum, near);`).join('\n          ')}
          color.rgb = mix(sum.rgb / sum.w, color.rgb, smoothstep(0.10, 0.20, near));
        }
#ifdef NORMAL
        if (toonF.w > 0.0) {
          float bolt = max(dot(normalW, toonF.xyz), 0.0);
          color.rgb += sqrt(max(baseColor.rgb * diffuseColor, vec3(0.0))) * vec3(0.62, 0.72, 1.0) * toonF.w * (0.12 + smoothstep(0.15, 0.55, bolt));
        }
#endif
        if (toonC.w > 0.5 && toonN.x < 0.5) color.rgb += toonD.rgb * mix(1.0, toonTone, toonE.w) * (1.0 - (toonC.w - 1.0) * max(smoothstep(0.02, 0.12, baseColor.r - baseColor.b), smoothstep(0.5, 0.7, baseColor.g)));
        if (toonC.w > 0.5 && toonN.x < 0.5) color.rgb += toonE.rgb * smoothstep(0.02, 0.12, baseColor.r - baseColor.b) * smoothstep(0.02, 0.06, baseColor.g);
        if (toonD.w > 1.5) color.rgb = mix(color.rgb, (0.18 * color.rgb * vec3(1.0, 0.6, 0.6) + vec3(0.42, 0.22, 0.30) * dot(color.rgb, vec3(0.3, 0.59, 0.11))), toonD.w - 2.0);
        else if (toonD.w > 0.0) color.rgb = mix(color.rgb, vec3(0.5, 0.52, 0.8) * dot(color.rgb, vec3(0.3, 0.59, 0.11)), toonD.w);
        if (toonN.y > 0.5 && dot(vNormalW, vEyePosition.xyz - vPositionW) < 0.0) color.rgb = vec3(0.42, 0.0, 0.012);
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
  painted?: boolean | { own: number | [number, number, number]; lit: number };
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
    // (what it shows in no light may have a colour of its own: `own` a share for each of red, green and blue)
    m.emissiveColor = typeof share.own === 'number' ? c.scale(share.own) : c.multiply(new Color3(...share.own));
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
      const toon = src.pluginManager?.getPlugin('Toon') as ToonPlugin | null | undefined;
      if (toon && c !== src && c instanceof StandardMaterial) {
        // (Babylon copies the plugin by its class alone: that it is a cel has to be said again)
        const copy = c.pluginManager?.getPlugin('Toon') as ToonPlugin | null | undefined;
        if (copy) copy.cel = toon.cel;
        else new ToonPlugin(c, toon.cel);
      }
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

/** What is seen of the inside of these is red (they are cut open by a clip plane). Give them materials of their own first. */
export function redInside(meshes: AbstractMesh[]): void {
  for (const m of new Set(meshes.map((x) => x.material))) {
    const t = m?.pluginManager?.getPlugin('Toon') as ToonPlugin | null | undefined;
    if (!m || !t) continue;
    m.backFaceCulling = false;
    t.raw = true;
  }
}

/** Mix the paints of the figure wearing these materials anew, so that they stand on the screen in the colours given (null: as they were made). */
export function repaint(meshes: AbstractMesh[], list: Repaint[] | null, exposure = 1, contrast = 1.25): void {
  const rgb = (h: string): number[] => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255);
  const lit = (h: string): Vector4 => { const [r, g, b] = rgb(h).map((c) => lightFor(c, exposure, contrast)); return new Vector4(r, g, b, 0); };
  const paints = list && list.slice(0, PAINTS).flatMap((p) => {
    // (the paints are mixed for a picture of exposure 1.1 and contrast 1.25: people.py, ink)
    const [r, g, b] = rgb(p.from).map((c) => lightFor(c, 1.1, 1.25)) as [number, number, number];
    const to = lit(p.to);
    return [new Vector4(r, g, b, 0.3 * r + 0.4 * g + 0.3 * b + 0.004), to, p.shade ? lit(p.shade) : to.scale(0.63)];
  });
  for (const m of new Set(meshes.map((x) => x.material))) {
    const t = m?.pluginManager?.getPlugin('Toon') as ToonPlugin | null | undefined;
    if (t) t.paints = paints;
  }
}
