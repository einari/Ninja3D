import {
  Color3,
  LoadAssetContainerAsync,
  MaterialPluginBase,
  PBRMaterial,
  RegisterClass,
  Scene,
  StandardMaterial,
  TransformNode,
  type AbstractMesh,
  type UniformBuffer,
} from '@babylonjs/core';
import '@babylonjs/loaders/glTF';
import { asset } from '../shared/asset.ts';
import { Toon } from './toon.ts';

/**
 * Light on lettering, smooth (no bands), but measured like the toon's: relative to the light a fully lit
 * surface gets in the shot (`Toon.ref`), so a letter facing the light has the colour it had in 1996
 * whatever the look of the shot, the bevels turning away darker, and a sheen on top.
 */
class EnamelPlugin extends MaterialPluginBase {
  constructor(material: StandardMaterial) {
    super(material, 'Enamel', 300, undefined, true, true);
  }
  override getClassName(): string {
    return 'EnamelPlugin';
  }
  override isCompatible(shaderLanguage: number): boolean {
    return shaderLanguage === 0;
  }
  override getUniforms() {
    return { ubo: [{ name: 'enamelRef', size: 1, type: 'float' }], fragment: 'uniform float enamelRef;' };
  }
  override bindForSubMesh(ubo: UniformBuffer): void {
    ubo.updateFloat('enamelRef', Math.max(1e-3, Toon.ref));
  }
  override getCustomCode(shaderType: string): Record<string, string> | null {
    if (shaderType !== 'fragment') return null;
    return {
      '!aggShadow=aggShadow\\/numLights;': `
        diffuseBase = min(diffuseBase / enamelRef, vec3(1.15));
#ifdef SPECULARTERM
        specularBase = specularBase / enamelRef;
#endif
        aggShadow=aggShadow/numLights;`,
    };
  }
}
RegisterClass('BABYLON.EnamelPlugin', EnamelPlugin);

/**
 * Painting on the 2 of the logo: its UV (u) is how far along the brush stroke a point is
 * (blender/build_logo.py `reveal_uv`); what is further than `limit` is not painted yet.
 */
class RevealPlugin extends MaterialPluginBase {
  limit = 1;
  constructor(material: StandardMaterial) {
    super(material, 'Reveal', 310, { REVEAL: false }, true, true);
  }
  override getClassName(): string {
    return 'RevealPlugin';
  }
  override isCompatible(shaderLanguage: number): boolean {
    return shaderLanguage === 0;
  }
  override prepareDefinesBeforeAttributes(defines: Record<string, unknown> & { _needUVs: boolean }): void {
    defines['REVEAL'] = true;
    defines._needUVs = true;
  }
  override getUniforms() {
    return { ubo: [{ name: 'revealLimit', size: 1, type: 'float' }], fragment: 'uniform float revealLimit;' };
  }
  override bindForSubMesh(ubo: UniformBuffer): void {
    ubo.updateFloat('revealLimit', this.limit);
  }
  override getCustomCode(shaderType: string): Record<string, string> | null {
    if (shaderType === 'vertex') return { CUSTOM_VERTEX_DEFINITIONS: 'varying float vReveal;', CUSTOM_VERTEX_MAIN_END: 'vReveal = uv.x;' };
    return { CUSTOM_FRAGMENT_DEFINITIONS: 'varying float vReveal;', CUSTOM_FRAGMENT_MAIN_BEGIN: 'if (vReveal > revealLimit) discard;' };
  }
}
RegisterClass('BABYLON.RevealPlugin', RevealPlugin);

export const LOGO_IDS = ['ninja', 'melonscoop', 'year2035', 'credits'] as const;
export type LogoId = (typeof LOGO_IDS)[number];

/**
 * A logo, title card or the credits: vector lettering extruded in Blender (blender/build_logo.py),
 * facing +z, centred on its root. Its parts are nodes (`logo`, and for the credits `page1`..`page8`).
 */
export class Logo {
  readonly root: TransformNode;
  readonly meshes: AbstractMesh[];
  readonly materials: StandardMaterial[];
  readonly nodes = new Map<string, TransformNode>();
  private readonly reveals: RevealPlugin[] = [];

  constructor(readonly id: LogoId, root: TransformNode) {
    this.root = root;
    this.meshes = root.getChildMeshes(false);
    this.materials = [...new Set(this.meshes.map((m) => m.material).filter((m): m is StandardMaterial => m instanceof StandardMaterial))];
    for (const n of root.getChildTransformNodes(false)) this.nodes.set(n.name, n);
    for (const m of this.materials) {
      const r = m.pluginManager?.getPlugin<RevealPlugin>('Reveal');
      if (r) this.reveals.push(r);
    }
    root.setEnabled(false);
  }

  /** How much of the painted 2 shows: 0 none, 1 all (the order along its brush stroke). */
  reveal(share: number): this {
    for (const r of this.reveals) r.limit = share <= 0 ? -1 : share;
    return this;
  }

  show(on = true): this {
    this.root.setEnabled(on);
    return this;
  }

  node(name: string): TransformNode | undefined {
    return this.nodes.get(name);
  }

  /** Make the lettering light itself a little (`k` 0..): the pictures of 1996 glow on black. */
  glow(k: number): this {
    for (const m of this.materials) {
      if (m.disableLighting) continue;
      m.emissiveColor = m.diffuseColor.scale(k);
      // lettering that lights itself to be read must stay sharp: no halo from the glow layer round it
      m.metadata = { ...(m.metadata ?? {}), noGlow: k > 0.3 };
    }
    return this;
  }

  /** Fade materials whose name matches (0..1). */
  fade(re: RegExp, a: number): this {
    for (const m of this.materials) if (re.test(m.name)) m.alpha = a;
    return this;
  }
}

export async function loadLogos(scene: Scene): Promise<Record<LogoId, Logo>> {
  const out = {} as Record<LogoId, Logo>;
  await Promise.all(LOGO_IDS.map(async (id) => {
    const c = await LoadAssetContainerAsync(asset(`logos/${id}.glb`), scene);
    c.addAllToScene();
    const root = new TransformNode(`logo:${id}`, scene);
    for (const n of c.rootNodes) n.parent = root;
    lettering(c.meshes, scene);
    out[id] = new Logo(id, root);
  }));
  return out;
}

export const WHITE = Color3.White();

/**
 * The lettering's materials: smooth light, no bands and no ink (those are for the drawn world; letters
 * have to read). Enamel: the colour of 1996 in the light, a soft sheen on the bevels. The 2's material
 * gets the brush reveal.
 */
function lettering(meshes: AbstractMesh[], scene: Scene): void {
  const made = new Map<string, StandardMaterial>();
  const old = new Set(meshes.map((m) => m.material).filter((m) => m !== null));
  for (const mesh of meshes) {
    const src = mesh.material;
    if (!src) continue;
    let m = made.get(src.name);
    if (!m) {
      m = new StandardMaterial(src.name, scene);
      const base = src instanceof PBRMaterial ? src.albedoColor : Color3.White();
      m.diffuseColor = base.clone();
      m.maxSimultaneousLights = 8;
      if (src.name.startsWith('unlit_')) {
        m.disableLighting = true;
        m.emissiveColor = base.clone();
      } else {
        const rough = src instanceof PBRMaterial ? (src.roughness ?? 0.5) : 0.5;
        m.specularColor = Color3.White().scale(0.55 * (1 - rough));
        m.specularPower = 8 + (1 - rough) * 120;
        new EnamelPlugin(m);
      }
      if (/^two/.test(src.name)) new RevealPlugin(m);
      made.set(src.name, m);
    }
    mesh.material = m;
  }
  for (const m of old) m.dispose(false, false);
}
