import { LoadAssetContainerAsync, PBRMaterial, Scene, TransformNode, type AbstractMesh } from '@babylonjs/core';
import '@babylonjs/loaders/glTF';
import { asset } from '../shared/asset.ts';

export const LOGO_IDS = ['ninja', 'melonscoop', 'year2035', 'credits'] as const;
export type LogoId = (typeof LOGO_IDS)[number];

/** A logo of 1996, extruded in Blender (blender/build_logo.py): 4 m wide, facing +z, centred on its root. */
export class Logo {
  readonly root: TransformNode;
  readonly meshes: AbstractMesh[];
  readonly material?: PBRMaterial;

  constructor(readonly id: LogoId, root: TransformNode) {
    this.root = root;
    this.meshes = root.getChildMeshes(false);
    this.material = this.meshes.map((m) => m.material).find((m): m is PBRMaterial => m instanceof PBRMaterial);
    root.setEnabled(false);
  }

  show(on = true): this {
    this.root.setEnabled(on);
    return this;
  }

  /** Make the logo light itself a little (`k` 0..): the pictures of 1996 glow on black. */
  glow(k: number): this {
    const m = this.material;
    if (m) {
      m.emissiveTexture = m.albedoTexture;
      m.emissiveColor.set(k, k, k);
    }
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
    for (const m of c.materials) if (m instanceof PBRMaterial) m.maxSimultaneousLights = 8;
    out[id] = new Logo(id, root);
  }));
  return out;
}
