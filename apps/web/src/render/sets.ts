import { Color3, LoadAssetContainerAsync, PBRMaterial, Scene, TransformNode, Vector3, type AbstractMesh, type AssetContainer } from '@babylonjs/core';
import '@babylonjs/loaders/glTF';
import { asset } from '../shared/asset.ts';

/** What Blender writes next to a set's GLB: named points (in game metres) and its lamps. */
export interface SetJson {
  id: string;
  title: string;
  /** Named points: where people stand, where cameras look from */
  marks: Record<string, [number, number, number]>;
  lamps: { name: string; pos: [number, number, number]; color: string; power: number }[];
}

export interface LoadedSet {
  id: string;
  info: SetJson;
  root: TransformNode;
  meshes: AbstractMesh[];
}

/**
 * The places, built in Blender (blender/sets). All are loaded at the start and only one is switched on at a
 * time. Meshes keep the conventions of their names: `unlit_` materials glow by themselves, `noshadow`
 * casts none.
 */
export class Sets {
  private readonly all = new Map<string, LoadedSet>();
  current?: LoadedSet;

  constructor(readonly scene: Scene) {}

  async load(id: string): Promise<LoadedSet> {
    const info = (await (await fetch(asset(`sets/${id}.json`))).json()) as SetJson;
    const container: AssetContainer = await LoadAssetContainerAsync(asset(`sets/${id}.glb`), this.scene);
    const root = new TransformNode(`set:${id}`, this.scene);
    container.addAllToScene();
    for (const n of container.rootNodes) n.parent = root;
    for (const m of container.materials) {
      if (!(m instanceof PBRMaterial)) continue;
      m.maxSimultaneousLights = 8;
      // no environment map: the only specular is the lights', and on bumpy normal maps at night it reads as wet
      // plastic. Old render, tar and concrete get a dull one.
      m.specularIntensity = 0.3;
      if (m.name.startsWith('unlit_')) {
        m.emissiveColor = m.albedoColor.clone();
        m.emissiveTexture = m.albedoTexture;
        m.emissiveIntensity = 0.7;
        m.albedoColor = Color3.Black();
      }
    }
    const meshes = root.getChildMeshes(false);
    for (const mesh of meshes) {
      mesh.receiveShadows = true;
      mesh.freezeWorldMatrix();
    }
    root.setEnabled(false);
    const set = { id, info, root, meshes };
    this.all.set(id, set);
    return set;
  }

  /** Switch to a set (or to none). */
  use(id: string | null): LoadedSet | undefined {
    const next = id ? this.all.get(id) : undefined;
    if (next === this.current) return next;
    this.current?.root.setEnabled(false);
    next?.root.setEnabled(true);
    this.current = next;
    return next;
  }

  get(id: string): LoadedSet | undefined {
    return this.all.get(id);
  }

  /** A named point of a set (a mark or a lamp), as a vector. */
  mark(id: string, name: string, fallback: [number, number, number] = [0, 0, 0]): Vector3 {
    const info = this.all.get(id)?.info;
    const p = info?.marks[name] ?? info?.lamps.find((l) => l.name === name)?.pos ?? fallback;
    return new Vector3(p[0], p[1], p[2]);
  }
}
