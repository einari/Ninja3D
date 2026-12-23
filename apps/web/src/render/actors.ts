import { Matrix,
  DynamicTexture,
  Material,
  MeshBuilder,
  Plane,
  StandardMaterial,
  type Mesh,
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
import { nightOf, ownMaterials, repaint, toonMeshes, type Repaint } from './toon.ts';
import { wrinklesOf } from './wrinkles.ts';

export interface ClipInfo {
  name: string;
  title: string;
  /** The picture group of 1996 the clip is modelled on, e.g. `ninja/aSEQ9_NINJA` */
  source: string;
  duration: number;
  loop: boolean;
  events?: { time: number; name: string }[];
  blend?: number;
  props?: { sword?: 'back' | 'hand' | 'draw'; cross?: boolean; sheath?: boolean; drape?: boolean; knot?: boolean; flap?: boolean; loom?: boolean };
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
        toonMeshes(container.meshes, this.scene, (n) => ({ unlit: n.startsWith('unlit_'), cel: true, shine: /steel/i.test(n) ? 0.6 : 0 }));
        // the inside of the mouth is seen from inside and at a slant past the lips: both its sides count
        for (const m of container.meshes) {
          if (!m.material || !/_(eyes|mouth)(@|$)/.test(m.material.name)) continue;
          m.material.backFaceCulling = false;
          // the eyes shine by themselves but throw no halo: in 1996 they are two small red slits, and the glow
          // layer made a pale ball of the whole face round them
          m.material.metadata = { ...(m.material.metadata ?? {}), noGlow: true };
        }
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
  /** The pair of arms sculpted for when they are crossed; his own are shrunk away then (blender/characters/ninja.py) */
  private readonly sleeve: AbstractMesh[];
  /** The loose end of the scarf over his chest, drawn only while he flies (aSEQ11) */
  private readonly drape: AbstractMesh[];
  private readonly knot: AbstractMesh[];
  private readonly flap: AbstractMesh[];
  /** The mutant's vest, and the one stretched over his back in the close-ups (aSEQ15, aSEQ17), worn in its place */
  private readonly vest: AbstractMesh[];
  private readonly loom: AbstractMesh[];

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
    for (const g of this.entries.animationGroups) {
      g.stop();
      this.groups.set(g.name.replace(/^.*:/, '').replace(/^Clone of /, ''), g);
    }
    for (const n of this.root.getChildTransformNodes(false)) this.bones.set(n.name.replace(/^.*:/, ''), n);
    const has = (m: AbstractMesh, re: RegExp): boolean => re.test(m.name) || re.test(m.parent?.name ?? '');
    this.swordBack = this.meshes.filter((m) => has(m, /_sword\b/));
    this.swordHand = this.meshes.filter((m) => has(m, /_(sheath|blade)\b/));
    this.sleeve = this.meshes.filter((m) => has(m, /_cross\b/));
    this.drape = this.meshes.filter((m) => has(m, /_drape\b/));
    this.knot = this.meshes.filter((m) => has(m, /_knot\b/));
    this.flap = this.meshes.filter((m) => has(m, /_flap\b/));
    this.vest = this.meshes.filter((m) => has(m, /_vest\b/));
    this.loom = this.meshes.filter((m) => has(m, /_loom\b/));
    for (const m of [...this.flap, ...this.loom]) m.setEnabled(false);
    this.root.setEnabled(false);
    // Everyone who stands on the ground has his shadow under him (see `shadow`), unless a shot placed it itself;
    // not in the air, not lying down, not where there is no ground
    scene.onBeforeRenderObservable.add(() => {
      const on = this.root.isEnabled();
      if (on && !this.blobOn && Actor.shadows && !Actor.NO_SHADOW.has(this.cur?.clip.name ?? '')) this.shadow(this.root.position.y);
      this.blob?.setEnabled(on && this.blobOn);
    });
    const wrinkles = wrinklesOf(name, this.meshes, this.bones);
    if (wrinkles) this.ownMaterials = true;
    // bone sizes asked for by a shot are put on after the clips have posed the skeleton (they key the scale too)
    scene.onAfterAnimationsObservable.add(() => {
      for (const [name, k] of this.sizes) this.bones.get(name)?.scaling.setAll(k);
      wrinkles?.update();
    });
  }

  /**
   * Take the head off, or leave only the head: the mutant after the cut. `'body'`: the head bone shrinks to
   * nothing, so the head closes into the top of the neck (a stump covers it) while the collar and the shoulders
   * stay whole, which a clip plane through the neck could not do: he is hunched, his shoulders are higher than
   * his neck. `'head'`: the chest shrinks to nothing and the head grows back by as much, so only the head is
   * left, at the chest's joint. `null`: whole again (and `show()` does that too).
   */
  part(which: 'body' | 'head' | null): this {
    this.sizes.clear();
    if (which === 'body') this.sizes.set('head', 0.001);
    if (which === 'head') {
      this.sizes.set('hips', 0.00002);
      this.sizes.set('head', 50000);
    }
    return this;
  }
  /**
   * Only one limb of him, cut off at the joint of `bone` ('upperarm.R', 'thigh.L'), lying where `lay` says: `at` its cut
   * end, `dir` which way the limb goes from there to its `end` joint, `bend` which way its middle joint sticks out.
   * (As with the head: everything above shrinks to nothing at the hips' joint, the limb grows back by as much.)
   */
  limb(bone: string, mid: string, end: string, lay: { at: Vector3; dir: Vector3; bend: Vector3; scale?: number }): this {
    this.sizes.clear();
    this.sizes.set('hips', 0.00002);
    this.sizes.set(bone, 50000);
    const pos = (n: string): Vector3 => {
      const line: { computeWorldMatrix(force?: boolean): unknown; parent: unknown }[] = [];
      for (let b = this.bones.get(n) as unknown as (typeof line)[0] | null; b; b = b.parent as (typeof line)[0] | null) line.unshift(b);
      for (const b of line) b.computeWorldMatrix(true);
      return this.bones.get(n)!.getAbsolutePosition().clone();
    };
    const back = this.root.computeWorldMatrix(true).clone().invert();
    const [a, b, c, h] = [bone, mid, end, 'hips'].map((n) => Vector3.TransformCoordinates(pos(n), back));
    const axes = (d: Vector3, u: Vector3): Matrix => {
      const f = d.normalizeToNew();
      const y = u.subtract(f.scale(Vector3.Dot(u, f))).normalize();
      const x = Vector3.Cross(y, f);
      return Matrix.FromValues(x.x, x.y, x.z, 0, y.x, y.y, y.z, 0, f.x, f.y, f.z, 0, 0, 0, 0, 1);
    };
    const turn = axes(c!.subtract(a!), b!.subtract(a!)).transpose().multiply(axes(lay.dir, lay.bend));
    const k = lay.scale ?? 1;
    this.root.scaling.setAll(k);
    this.root.rotationQuaternion = Quaternion.FromRotationMatrix(turn);
    this.root.position.copyFrom(lay.at.subtract(Vector3.TransformNormal(h!, turn).scale(k)));
    return this;
  }
  private readonly sizes = new Map<string, number>();

  /** One bone at `k` times its size for this frame (the kid's flame of hair off: `size('flame', 0.001)`); `show()` clears it. */
  size(bone: string, k: number): this {
    this.sizes.set(bone, k);
    return this;
  }

  /** The sizes put on now, and every joint worked out with them: for a camera that is set by where a joint is. */
  settle(): this {
    for (const [name, k] of this.sizes) this.bones.get(name)?.scaling.setAll(k);
    this.root.computeWorldMatrix(true);
    for (const n of this.root.getChildTransformNodes(false)) n.computeWorldMatrix(true);
    return this;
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

  private blob?: Mesh;
  private blobOn = false;
  /** Shadows under the people (a shot without a ground switches them off for its frame; the stage's look puts them back) */
  static shadows = true;
  static readonly NO_SHADOW = new Set(['lie', 'dead', 'tuck', 'fall', 'tumble', 'charge', 'rush', 'leap', 'cut', 'slash', 'draw']);

  /**
   * The shadow under his feet, as the sprites of 1996 have it: a dark soft-edged oval on the ground at
   * `groundY`, under where he is, smaller and paler the higher he is above it (a leap). Asked for every frame
   * by the shots that draw one; `show()` takes it away again.
   */
  shadow(groundY: number, size = 1, spot?: { x: number; z: number }, dark = 0.62): this {
    const scene = this.root.getScene();
    if (!this.blob) {
      const tex = new DynamicTexture(`${this.root.name}:blob`, 128, scene, true);
      const g = tex.getContext();
      const grad = g.createRadialGradient(64, 64, 20, 64, 64, 62);
      grad.addColorStop(0, 'rgba(0,0,0,1)');
      grad.addColorStop(0.55, 'rgba(0,0,0,0.9)');
      grad.addColorStop(1, 'rgba(0,0,0,0)');
      g.fillStyle = grad;
      g.fillRect(0, 0, 128, 128);
      tex.update();
      tex.hasAlpha = true;
      const m = new StandardMaterial(`${this.root.name}:blob`, scene);
      m.disableLighting = true;
      m.emissiveColor.set(0, 0, 0.02);
      m.diffuseColor.set(0, 0, 0);
      m.opacityTexture = tex;
      m.fogEnabled = false;
      m.zOffset = -4;
      m.metadata = { noGlow: true };
      this.blob = MeshBuilder.CreateGround(`${this.root.name}:blob`, { width: 1, height: 1 }, scene);
      this.blob.material = m;
      this.blob.isPickable = false;
    }
    const up = Math.max(0, this.root.position.y - groundY);
    const k = size * this.root.scaling.x * this.ch.info.height * (1 - 0.35 * Math.min(1, up / 1.5));
    this.blob.position.set(spot?.x ?? this.root.position.x, groundY + 0.03, spot?.z ?? this.root.position.z);
    this.blob.scaling.set(k * 0.85, 1, k * 0.38);
    this.blob.rotation.y = 0;
    this.blob.visibility = dark * (1 - 0.4 * Math.min(1, up / 1.5));
    this.blobOn = true;
    return this;
  }

  show(on = true): this {
    this.blobOn = false;
    this.root.setEnabled(on);
    if (this.faded) this.dissolve(1);
    if (this.sizes.size) this.sizes.clear();
    if (this.dimmed) this.night(0);
    if (this.painted) this.paint(null);
    return this;
  }

  private painted: Repaint[] | null = null;
  private paintedAt = 0;

  /**
   * His paints in the colours the picture of 1996 has for this shot, as they stand on the screen (shots/colours.ts);
   * `look` is the picture's exposure and contrast (`stage.current`). `show()` takes them off again.
   */
  paint(list: Repaint[] | null, look: { exposure: number; contrast: number } = { exposure: 1, contrast: 1.25 }): this {
    const at = look.exposure * 1000 + look.contrast;
    if (list === this.painted && at === this.paintedAt) return this;
    this.painted = list;
    this.paintedAt = at;
    repaint(this.meshes, list, look.exposure, look.contrast);
    return this;
  }

  private dimmed = false;

  /** Sunk into the night by `k` (0..1): dimmed and greyed, as 1996 paints what lies in the dark. `show()` undoes it. */
  night(k: number): this {
    this.dimmed = k > 0;
    nightOf(this.meshes, k);
    return this;
  }

  /** Dissolve: 1 solid, 0 gone (the ninja into the fog). `show()` makes him solid again. */
  dissolve(v: number): this {
    this.faded = v < 1;
    for (const m of this.meshes) m.visibility = v;
    return this;
  }
  private faded = false;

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
    const main = plane ? (keep > 0 ? new Plane(-plane.normal.x, -plane.normal.y, -plane.normal.z, -plane.d) : plane) : null;
    // more planes, each keeping what is on its normal's side
    const all = main ? [main, ...more.map((p) => new Plane(-p.normal.x, -p.normal.y, -p.normal.z, -p.d))] : [];
    if (!all.length && !this.ownMaterials) return this;
    // on the actor's own materials, so that every pass (the picture, the ink's geometry buffer, shadows) clips
    if (!this.ownMaterials) {
      this.ownMaterials = true;
      ownMaterials(this.meshes, `@${this.root.name}`);
    }
    for (const mat of new Set(this.meshes.map((m) => m.material).filter((m) => m !== null))) {
      [mat.clipPlane, mat.clipPlane2, mat.clipPlane3, mat.clipPlane4, mat.clipPlane5] = [0, 1, 2, 3, 4].map((i) => all[i] ?? null);
      // which planes there are is compiled into the shaders
      if (this.planes !== all.length) mat.markAsDirty(Material.MiscDirtyFlag);
    }
    this.planes = all.length;
    return this;
  }
  private ownMaterials = false;
  private planes = 0;

  cut(): this {
    this.prev?.g.stop();
    this.prev = undefined;
    this.fade = 1;
    return this;
  }

  /** The pieces a clip puts on or takes off: the sword and its sheath, the sleeves of the crossed arms, loose ends of cloth */
  private sword(clip: ClipInfo, share: number): void {
    for (const m of this.flap) m.setEnabled(clip.props?.flap === true);
    for (const m of this.loom) m.setEnabled(clip.props?.loom === true);
    for (const m of this.vest) m.setEnabled(clip.props?.loom !== true);
    if (!this.swordBack.length) return;
    for (const m of this.sleeve) m.setEnabled(clip.props?.cross === true);
    for (const m of this.drape) m.setEnabled(clip.props?.drape === true);
    for (const m of this.knot) m.setEnabled(clip.props?.knot === true);
    const mode = clip.props?.sword ?? 'back';
    const at = (clip.events?.find((e) => e.name === 'draw')?.time ?? 0) / clip.duration;
    const inHand = mode === 'hand' || (mode === 'draw' && share >= at);
    for (const m of this.swordBack) m.setEnabled(!inHand);
    for (const m of this.swordHand) m.setEnabled(inHand && (clip.props?.sheath !== false || !/_sheath\b/.test(`${m.name} ${m.parent?.name ?? ''}`)));
  }

  /** A bone of the skeleton, to hang things on (the kid in the mutant's fist). */
  bone(name: string): TransformNode | undefined {
    return this.bones.get(name);
  }
}
