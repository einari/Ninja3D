import {
  AssetContainer,
  Animation,
  AnimationGroup,
  Color3,
  LoadAssetContainerAsync,
  Matrix,
  Plane,
  Quaternion,
  StandardMaterial,
  TransformNode,
  Vector3,
  type AbstractMesh,
  type InstantiatedEntries,
  type Material,
  type Scene,
} from '@babylonjs/core';
import '@babylonjs/loaders/glTF';
import { asset } from '../shared/asset.ts';
import type { CharacterJson, ClipInfo } from '../render/actors.ts';
import { TEAM } from './team.ts';
import { ownMaterials, redInside, toonMeshes } from '../render/toon.ts';

/** Who comes from where: the people of Ninja 2 from this project's own files, those of Core from assets/core3d */
const HERE = new Set<string>(['ninja', 'mutant', 'kid', ...TEAM, 'jan']);

export interface Kind {
  id: string;
  info: CharacterJson;
  container: AssetContainer;
  clips: Map<string, ClipInfo>;
}

/** Loads each of the people once; figures are instances of them. */
export class Roster {
  private readonly loading = new Map<string, Promise<Kind>>();

  constructor(readonly scene: Scene) {}

  load(id: string): Promise<Kind> {
    let p = this.loading.get(id);
    if (!p) this.loading.set(id, (p = this.fetch(id)));
    return p;
  }

  private async fetch(id: string): Promise<Kind> {
    const base = HERE.has(id) ? '' : 'core3d/';
    const info = (await (await fetch(asset(`${base}characters/${id}.json`))).json()) as CharacterJson;
    const container = await LoadAssetContainerAsync(asset(base + info.file), this.scene);
    for (const g of container.animationGroups) g.stop();
    // one drawing style for both casts: flat colour in two tones, dark outlines (render/toon.ts, render/ink.ts)
    toonMeshes(container.meshes, this.scene, (n) => ({
      cel: true, unlit: n.startsWith('unlit_') || /_(aura|glow|flame|glass)$/.test(n), shine: /steel|chain|blade/i.test(n) ? 0.6 : 0,
    }));
    for (const m of container.meshes) {
      const mat = m.material;
      if (!mat) continue;
      if (/_(eyes|mouth|teeth)$/.test(mat.name)) {
        mat.backFaceCulling = false;
        // (their whites are lit by themselves in the files: under the cel shading that burnt out)
        mat.metadata = { ...(mat.metadata ?? {}), noGlow: true };
      }
      if (/_(tails|rags|tie|hair)$/.test(mat.name)) mat.backFaceCulling = false;
      if (mat.name === 'sean_blade' && mat instanceof StandardMaterial) mat.emissiveColor = new Color3(0.25, 0.3, 0.4);
    }
    const kind: Kind = { id, info, container, clips: new Map(info.animations.map((a) => [a.name, a])) };
    if (LENT.has(id)) lendWalk(await this.load('manolo'), kind);
    return kind;
  }
}

/** In Core these three never leave their place; here they have to: they walk on Manolo's legs. */
const LENT = new Set(['scotty', 'fatsy', 'willy']);

/** Manolo's walk for `to`: the skeletons are built alike (hips to toes, spine), the rest is held as in the first picture of `idle`. */
function lendWalk(from: Kind, to: Kind): void {
  const find = (k: Kind, clip: string): AnimationGroup | undefined => k.container.animationGroups.find((g) => g.name === clip);
  const walk = find(from, 'walk'), idle = find(to, 'idle'), info = from.clips.get('walk');
  if (!walk || !idle || !info) return;
  const node = (n: string): TransformNode | undefined => to.container.transformNodes.find((t) => t.name === n);
  const hips = (k: Kind): number => k.container.transformNodes.find((t) => t.name === 'hips')?.position.y || 1;
  const size = hips(to) / hips(from);
  const g = new AnimationGroup('walk', to.container.scene);
  const LEGS = /^(hips|spine|chest|(thigh|shin|foot|toe)\.[LR])$/;
  for (const { animation, target } of walk.targetedAnimations) {
    const t = LEGS.test((target as TransformNode).name) ? node((target as TransformNode).name) : undefined;
    if (!t || animation.targetProperty === 'scaling') continue;
    const a = animation.clone();
    if (animation.targetProperty === 'position') {
      if (t.name !== 'hips') continue;
      a.setKeys(animation.getKeys().map((k) => ({ frame: k.frame, value: (k.value as Vector3).scale(size) })));
    }
    g.addTargetedAnimation(a, t);
  }
  for (const { animation, target } of idle.targetedAnimations) {
    if (LEGS.test((target as TransformNode).name)) continue;
    const a: Animation = animation.clone(), v = animation.getKeys()[0]!.value as unknown;
    a.framePerSecond = walk.targetedAnimations[0]!.animation.framePerSecond;
    a.setKeys([{ frame: walk.from, value: v }, { frame: walk.to, value: v }]);
    g.addTargetedAnimation(a, target);
  }
  g.normalize(walk.from, walk.to);
  to.container.animationGroups.push(g);
  // (in the scene's own list it would be stopped and disposed of twice)
  to.container.scene.removeAnimationGroup(g);
  to.clips.set('walk', { ...info, duration: info.duration * Math.sqrt(size) });
}

interface Track { g: AnimationGroup; clip: ClipInfo; t: number; rate: number; loop: boolean }

/** Pieces of the ninja that only some pictures of the demo wear */
const NEVER = /_(cross|drape|knot|flap|loom)\b/;

/** One of the people in the game: stands somewhere, plays clips one into the other, may be cut in two. */
export class Figure {
  readonly root: TransformNode;
  readonly meshes: AbstractMesh[];
  private readonly entries: InstantiatedEntries;
  private readonly groups = new Map<string, AnimationGroup>();
  private readonly bones = new Map<string, TransformNode>();
  private cur?: Track;
  private prev?: Track;
  private fade = 1;
  private blend = 0.15;
  yaw = 0;
  private own = false;
  private planes = 0;
  private readonly inHand: AbstractMesh[];
  private readonly onBack: AbstractMesh[];
  private readonly sheath: AbstractMesh[];

  constructor(readonly kind: Kind, readonly name = kind.id) {
    const scene = kind.container.scene;
    this.root = new TransformNode(name, scene);
    this.root.rotationQuaternion = Quaternion.Identity();
    this.entries = kind.container.instantiateModelsToScene((n) => `${name}:${n}`, false, { doNotInstantiate: true });
    for (const n of this.entries.rootNodes) n.parent = this.root;
    this.meshes = this.root.getChildMeshes(false).filter((m) => m.getTotalVertices() > 0);
    const has = (m: AbstractMesh, re: RegExp): boolean => re.test(m.name) || re.test(m.parent?.name ?? '');
    for (const m of this.meshes) {
      m.alwaysSelectAsActiveMesh = false;
      m.receiveShadows = true;
      m.isPickable = false;
      if (has(m, NEVER) || /_aura$/.test(m.material?.name ?? '')) m.setEnabled(false);
    }
    this.onBack = this.meshes.filter((m) => has(m, /_sword\b/));
    this.inHand = this.meshes.filter((m) => has(m, /Ninja_blade\b/));
    this.sheath = this.meshes.filter((m) => has(m, /_sheath\b/));
    for (const g of this.entries.animationGroups) {
      g.stop();
      this.groups.set(g.name.replace(/^.*:/, '').replace(/^Clone of /, ''), g);
    }
    for (const n of this.root.getChildTransformNodes(false)) this.bones.set(n.name.replace(/^.*:/, ''), n);
    this.armed(false);
  }

  /** Has a sword to carry on his back */
  get sword(): boolean {
    return this.onBack.length > 0;
  }

  /** The ninja's sword: drawn, or on his back */
  armed(on: boolean): this {
    for (const m of this.onBack) m.setEnabled(!on);
    for (const m of [...this.inHand]) m.setEnabled(on);
    for (const m of this.sheath) m.setEnabled(false);
    return this;
  }

  get height(): number {
    return this.kind.info.height * this.root.scaling.x;
  }

  get position(): Vector3 {
    return this.root.position;
  }

  place(p: Vector3, yaw = this.yaw, scale = this.root.scaling.x): this {
    this.root.position.copyFrom(p);
    this.turn(yaw);
    this.root.scaling.setAll(scale);
    return this;
  }

  turn(yaw: number): void {
    this.yaw = yaw;
    Quaternion.RotationYawPitchRollToRef(yaw, 0, 0, this.root.rotationQuaternion!);
  }

  bone(name: string): TransformNode | undefined {
    return this.bones.get(name);
  }

  /** The clip being played, and how far into it (seconds) */
  get clip(): string {
    return this.cur?.clip.name ?? '';
  }

  get time(): number {
    return this.cur?.t ?? 0;
  }

  set time(t: number) {
    if (this.cur) this.cur.t = t;
  }

  get done(): boolean {
    return !this.cur || (!this.cur.loop && this.cur.t >= this.cur.clip.duration);
  }

  has(name: string): boolean {
    return this.groups.has(name);
  }

  /** Play a clip, blending over from the one before; the same one goes on unless `again`. */
  play(name: string, o: { rate?: number; again?: boolean; blend?: number; loop?: boolean; from?: number } = {}): this {
    const g = this.groups.get(name);
    const clip = this.kind.clips.get(name);
    if (!g || !clip) return this;
    if (this.cur?.g === g) {
      this.cur.rate = o.rate ?? 1;
      if (o.again) this.cur.t = o.from ?? 0;
      return this;
    }
    if (this.prev) {
      this.prev.g.stop();
      if (this.prev.g === g) this.prev = undefined;
    }
    this.prev = this.cur;
    this.blend = o.blend ?? clip.blend ?? 0.12;
    g.start(true, 1);
    g.pause();
    this.cur = { g, clip, t: o.from ?? 0, rate: o.rate ?? 1, loop: o.loop ?? clip.loop };
    this.fade = this.prev && this.blend > 0 ? 0 : 1;
    if (this.fade === 1) {
      this.prev?.g.stop();
      this.prev = undefined;
    }
    return this;
  }

  /** Move the clips on by `dt` seconds and pose the skeleton. */
  update(dt: number): void {
    const c = this.cur;
    if (!c) return;
    c.t += dt * c.rate;
    if (this.prev) {
      this.fade = Math.min(1, this.fade + dt / this.blend);
      if (this.fade >= 1) {
        this.prev.g.stop();
        this.prev = undefined;
      } else {
        this.prev.t += dt * this.prev.rate;
        this.prev.g.weight = 1 - this.fade;
        this.seek(this.prev);
      }
    }
    c.g.weight = this.prev ? this.fade : 1;
    this.seek(c);
  }

  private seek(k: Track): void {
    const fps = k.g.targetedAnimations[0]?.animation.framePerSecond ?? 60;
    const end = k.g.to / fps;
    const t = k.loop ? ((k.t % end) + end) % end : Math.min(Math.max(0, k.t), end);
    k.g.goToFrame(t * fps);
  }

  /** Put this figure in exactly the pose of another of its kind */
  copyPose(from: Figure): void {
    this.root.position.copyFrom(from.root.position);
    this.root.scaling.copyFrom(from.root.scaling);
    this.turn(from.yaw);
    for (const [n, b] of from.bones) {
      const to = this.bones.get(n);
      if (!to) continue;
      to.position.copyFrom(b.position);
      to.scaling.copyFrom(b.scaling);
      if (b.rotationQuaternion) (to.rotationQuaternion ??= new Quaternion()).copyFrom(b.rotationQuaternion);
    }
    this.armed(from.inHand.some((m) => m.isEnabled(false)) && from.inHand.length > 0);
  }

  /** Show only what lies on the side of the plane its normal points away from; the inside is red. */
  slice(plane: Plane): this {
    if (!this.own) {
      this.own = true;
      ownMaterials(this.meshes, `@${this.name}`);
      redInside(this.meshes);
    }
    for (const mat of new Set(this.meshes.map((m) => m.material as Material))) {
      mat.clipPlane = plane;
      if (!this.planes) mat.markAsDirty(16);
    }
    this.planes = 1;
    return this;
  }

  /** The whole figure white for a moment: it has been hit */
  flash(k: number): void {
    for (const m of this.meshes) {
      m.renderOverlay = k > 0.01;
      m.overlayColor = Color3.White();
      m.overlayAlpha = k;
    }
  }

  show(on: boolean): void {
    this.root.setEnabled(on);
  }

  /** Every joint worked out now (a pose was set by hand) */
  settle(): void {
    this.root.computeWorldMatrix(true);
    for (const n of this.root.getChildTransformNodes(false)) n.computeWorldMatrix(true);
  }

  dispose(): void {
    for (const g of this.entries.animationGroups) g.dispose();
    for (const s of this.entries.skeletons) s.dispose();
    if (this.own) for (const mat of new Set(this.meshes.map((m) => m.material))) mat?.dispose(false, false);
    this.root.dispose(false, false);
  }
}

/** A plane carried along by something that moves: `rest` in the thing's own space at the start */
export function carried(rest: Plane, m: Matrix): Plane {
  return rest.transform(m);
}
