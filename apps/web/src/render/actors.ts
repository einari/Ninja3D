import {
  Mesh,
  Plane,
  AnimationGroup,
  AssetContainer,
  LoadAssetContainerAsync,
  Quaternion,
  Scene,
  TransformNode,
  Vector3,
  type AbstractMesh,
  type InstantiatedEntries,
} from '@babylonjs/core';
import '@babylonjs/loaders/glTF';
import { asset } from '../shared/asset.ts';
import { ink, toonMeshes } from './toon.ts';

export interface ClipInfo {
  name: string;
  title: string;
  /** The picture group of 1996 the clip is modelled on, e.g. `ninja/aSEQ9_NINJA` */
  source: string;
  duration: number;
  loop: boolean;
  events?: { time: number; name: string }[];
  blend?: number;
  props?: { sword?: 'back' | 'hand' | 'draw' };
}

export interface CharacterJson {
  id: string;
  name: string;
  title: string;
  description: string;
  file: string;
  height: number;
  triangles: number;
  animations: ClipInfo[];
}

export interface Character {
  id: string;
  info: CharacterJson;
  container: AssetContainer;
  clips: Map<string, ClipInfo>;
}

/** Loads each character once; actors are instances of it. */
export class Cast {
  private readonly loading = new Map<string, Promise<Character>>();

  constructor(readonly scene: Scene) {}

  load(id: string): Promise<Character> {
    let p = this.loading.get(id);
    if (!p) {
      p = (async () => {
        const info = (await (await fetch(asset(`characters/${id}.json`))).json()) as CharacterJson;
        const container = await LoadAssetContainerAsync(asset(info.file), this.scene);
        for (const g of container.animationGroups) g.stop();
        toonMeshes(container.meshes, this.scene, (n) => ({ unlit: n.startsWith('unlit_'), shine: /sword|blade|helmet|gauntlet/i.test(n) ? 0.6 : 0 }));
        // the inside of the mouth is seen from inside and at a slant past the lips: both its sides count
        for (const m of container.meshes) if (m.material && /_eyes$/.test(m.material.name)) m.material.backFaceCulling = false;
        return { id, info, container, clips: new Map(info.animations.map((a) => [a.name, a])) };
      })();
      this.loading.set(id, p);
    }
    return p;
  }
}

/**
 * One character on the stage. It never *plays* a clip: every frame the shot says which clip and how far
 * into it (`pose(name, share)`), and the actor is posed at exactly that moment. The share comes from the
 * pictures of 1996 (see shots/progress.ts), so a 3D motion lasts exactly as long as the drawn one.
 */
export class Actor {
  readonly root: TransformNode;
  readonly entries: InstantiatedEntries;
  readonly meshes: AbstractMesh[];
  private readonly groups = new Map<string, AnimationGroup>();
  private cur?: { g: AnimationGroup; clip: ClipInfo; t: number };
  private prev?: { g: AnimationGroup; t: number };
  private fade = 1;
  private readonly bones = new Map<string, TransformNode>();
  private readonly swordBack: AbstractMesh[];
  private readonly swordHand: AbstractMesh[];

  constructor(readonly ch: Character, name = ch.id) {
    const scene = ch.container.scene;
    this.root = new TransformNode(name, scene);
    this.root.rotationQuaternion = Quaternion.Identity();
    this.entries = ch.container.instantiateModelsToScene((n) => `${name}:${n}`, false, { doNotInstantiate: true });
    for (const n of this.entries.rootNodes) n.parent = this.root;
    this.meshes = this.root.getChildMeshes(false);
    for (const m of this.meshes) {
      m.alwaysSelectAsActiveMesh = true;
      m.receiveShadows = true;
    }
    ink(this.meshes, 0.011 * (ch.info.height / 2));
    for (const g of this.entries.animationGroups) {
      g.stop();
      this.groups.set(g.name.replace(/^.*:/, '').replace(/^Clone of /, ''), g);
    }
    for (const n of this.root.getChildTransformNodes(false)) this.bones.set(n.name.replace(/^.*:/, ''), n);
    const has = (m: AbstractMesh, re: RegExp): boolean => re.test(m.name) || re.test(m.parent?.name ?? '');
    this.swordBack = this.meshes.filter((m) => has(m, /_sword\b/));
    this.swordHand = this.meshes.filter((m) => has(m, /_(sheath|blade)\b/));
    this.root.setEnabled(false);
  }

  /** Where and which way: `yaw` 0 looks along +z (towards a camera at +z). */
  place(x: number, y: number, z: number, yaw = 0, scale = 1): this {
    this.root.position.set(x, y, z);
    Quaternion.RotationYawPitchRollToRef(yaw, 0, 0, this.root.rotationQuaternion!);
    this.root.scaling.setAll(scale);
    return this;
  }

  get position(): Vector3 {
    return this.root.position;
  }

  show(on = true): this {
    this.root.setEnabled(on);
    return this;
  }

  clip(name: string): ClipInfo | undefined {
    return this.ch.clips.get(name);
  }

  /** Pose the actor `share` (0..1) into clip `name`. Loops wrap, the others stop at their ends. */
  pose(name: string, share: number, dt = 1 / 60): this {
    const clip = this.ch.clips.get(name);
    const g = this.groups.get(name);
    if (!clip || !g) return this;
    if (this.cur?.g !== g) {
      this.prev?.g.stop();
      this.prev = this.cur ? { g: this.cur.g, t: this.cur.t } : undefined;
      g.start(true, 1);
      g.pause();
      this.cur = { g, clip, t: 0 };
      this.fade = this.prev ? 0 : 1;
    }
    const fps = g.targetedAnimations[0]?.animation.framePerSecond ?? 60;
    const end = g.to / fps;
    const s = clip.loop ? ((share % 1) + 1) % 1 : Math.max(0, Math.min(1, share));
    this.cur.t = s * end;
    g.goToFrame(this.cur.t * fps);
    if (this.prev) {
      this.fade = Math.min(1, this.fade + dt / Math.max(0.001, clip.blend ?? 0.15));
      if (this.fade >= 1) {
        this.prev.g.stop();
        this.prev = undefined;
        g.weight = 1;
      } else {
        g.weight = this.fade;
        this.prev.g.weight = 1 - this.fade;
        this.prev.g.goToFrame(this.prev.t * fps);
      }
    } else g.weight = 1;
    this.sword(clip, s);
    return this;
  }

  /** Pose by seconds into the clip, for clips that run at their own pace. */
  run(name: string, seconds: number, dt = 1 / 60): this {
    const clip = this.ch.clips.get(name);
    return clip ? this.pose(name, seconds / clip.duration, dt) : this;
  }

  /** Jump straight into a clip, without a blend from the last one. */
  /**
   * Show only the part of the body on one side of a plane (world space): `keep` +1 the side the normal
   * points to, -1 the other; null for all of it. For the mutant cut in two (shots/alley.ts).
   */
  slice(plane: Plane | null, keep = 1, more: Plane[] = []): this {
    this.clipPlane = plane ? (keep > 0 ? new Plane(-plane.normal.x, -plane.normal.y, -plane.normal.z, -plane.d) : plane) : null;
    // more planes, each keeping what is on its normal's side
    this.morePlanes = more.map((p) => new Plane(-p.normal.x, -p.normal.y, -p.normal.z, -p.d));
    if (!this.clipHooked) {
      this.clipHooked = true;
      const scene = this.root.getScene();
      for (const m of this.meshes) {
        if (!(m instanceof Mesh)) continue;
        m.onBeforeRenderObservable.add(() => {
          scene.clipPlane = this.clipPlane;
          [scene.clipPlane2, scene.clipPlane3, scene.clipPlane4, scene.clipPlane5] = [0, 1, 2, 3].map((i) => (this.clipPlane ? this.morePlanes[i] ?? null : null));
        });
        m.onAfterRenderObservable.add(() => {
          scene.clipPlane = scene.clipPlane2 = scene.clipPlane3 = scene.clipPlane4 = scene.clipPlane5 = null;
        });
      }
    }
    return this;
  }
  private clipPlane: Plane | null = null;
  private morePlanes: Plane[] = [];
  private clipHooked = false;

  cut(): this {
    this.prev?.g.stop();
    this.prev = undefined;
    this.fade = 1;
    return this;
  }

  private sword(clip: ClipInfo, share: number): void {
    if (!this.swordBack.length) return;
    const mode = clip.props?.sword ?? 'back';
    const at = (clip.events?.find((e) => e.name === 'draw')?.time ?? 0) / clip.duration;
    const inHand = mode === 'hand' || (mode === 'draw' && share >= at);
    for (const m of this.swordBack) m.setEnabled(!inHand);
    for (const m of this.swordHand) m.setEnabled(inHand);
  }

  /** A bone of the skeleton, to hang things on (the kid in the mutant's fist). */
  bone(name: string): TransformNode | undefined {
    return this.bones.get(name);
  }
}
