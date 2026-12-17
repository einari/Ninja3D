import { Color3, LoadAssetContainerAsync, Scene, StandardMaterial, TransformNode, type AbstractMesh } from '@babylonjs/core';
import '@babylonjs/loaders/glTF';
import { asset } from '../shared/asset.ts';
import { ink, toonMeshes } from './toon.ts';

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

  constructor(readonly id: LogoId, root: TransformNode) {
    this.root = root;
    this.meshes = root.getChildMeshes(false);
    this.materials = [...new Set(this.meshes.map((m) => m.material).filter((m): m is StandardMaterial => m instanceof StandardMaterial))];
    for (const n of root.getChildTransformNodes(false)) this.nodes.set(n.name, n);
    root.setEnabled(false);
  }

  show(on = true): this {
    this.root.setEnabled(on);
    return this;
  }

  /** Show only the one of a set of alternative parts (meshes named `<prefix><n>`), or none (-1). */
  only(prefix: string, n: number): this {
    const re = new RegExp(`(^|[:_])${prefix}(\\d+)`);
    for (const m of this.meshes) {
      const k = re.exec(m.name);
      if (k) m.setEnabled(Number(k[2]) === n);
    }
    return this;
  }

  node(name: string): TransformNode | undefined {
    return this.nodes.get(name);
  }

  /** Make the lettering light itself a little (`k` 0..): the pictures of 1996 glow on black. */
  glow(k: number): this {
    for (const m of this.materials) if (!m.disableLighting) m.emissiveColor = m.diffuseColor.scale(k);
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
    toonMeshes(c.meshes, scene, (n) => ({ unlit: n.startsWith('unlit_'), shine: 0.5 }));
    // the lettering gets a thin ink line, as the drawn letters of 1996 have; the credits' text none
    ink(c.meshes.filter((m) => !/^unlit_/.test(m.material?.name ?? '')), id === 'ninja' ? 0.01 : 0.004, '#000000');
    out[id] = new Logo(id, root);
  }));
  return out;
}

export const WHITE = Color3.White();
