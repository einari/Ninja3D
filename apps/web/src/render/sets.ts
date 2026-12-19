import { Constants, LoadAssetContainerAsync, Scene, TransformNode, Vector3, type AbstractMesh, type AssetContainer } from '@babylonjs/core';
import '@babylonjs/loaders/glTF';
import { asset } from '../shared/asset.ts';
import { toonMeshes } from './toon.ts';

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
    toonMeshes(container.meshes, this.scene, (n) => ({ unlit: n.startsWith('unlit_'), glow: /^cloud_sea|^cloud_lit/.test(n) ? 0.4 : /^cloud/.test(n) ? 1.0 : /^fog/.test(n) ? 0.75 : /^ruin_far/.test(n) ? 0.5 : 0 }));
    // light falling through the clouds: added to what is behind it, fading towards the ground
    for (const m of root.getChildMeshes(false)) {
      const mat = m.material;
      if (mat && /shaft/.test(mat.name)) {
        mat.alpha = /lamp/.test(mat.name) ? 0.12 : 0.22;
        mat.alphaMode = Constants.ALPHA_ADD;
        m.isPickable = false;
      }
    }
    // fog banks and the farthest ruins are painted pale already: the scene's fog would darken them twice
    for (const m of root.getChildMeshes(false)) if (m.material && /^(fog|ruin_far|sky)/.test(m.material.name)) m.material.fogEnabled = false;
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

  /**
   * Switch to a set (or to none). Pieces named `only_<shot>_…` in Blender stand only in the shots that ask
   * for them, `not_<shot>_…` in all others: the paintings of 1996 are not one consistent place, and a painting may put a roof in front of
   * its camera where another painting has the open alley.
   */
  use(id: string | null, ...only: string[]): LoadedSet | undefined {
    const next = id ? this.all.get(id) : undefined;
    const key = only.join(',');
    if (next !== this.current) {
      this.current?.root.setEnabled(false);
      next?.root.setEnabled(true);
      this.current = next;
      this.only = null;
    }
    if (next && this.only !== key) {
      this.only = key;
      for (const m of next.meshes) {
        const name = `${m.name} ${m.parent?.name ?? ''}`;
        const yes = /(?:^|\W)only_([a-z]+)/.exec(name)?.[1];
        const no = /(?:^|\W)not_([a-z]+)/.exec(name)?.[1];
        if (yes) m.setEnabled(only.includes(yes));
        if (no) m.setEnabled(!only.includes(no));
      }
    }
    return next;
  }

  private only: string | null = null;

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
