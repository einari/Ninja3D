import { Color3, Constants, FresnelParameters, LoadAssetContainerAsync, Matrix, Scene, ShaderMaterial, StandardMaterial, TransformNode, Vector3, type AbstractMesh, type AssetContainer } from '@babylonjs/core';
import '@babylonjs/loaders/glTF';
import { asset } from '../shared/asset.ts';
import { toonMeshes, nightOf } from './toon.ts';

const CONE_VS = `
precision highp float;
attribute vec3 position;
attribute vec3 normal;
uniform mat4 world;
uniform mat4 viewProjection;
varying vec3 vP;
varying vec3 vN;
void main() {
  vec4 p = world * vec4(position, 1.0);
  vP = p.xyz;
  vN = normalize(mat3(world) * normal);
  gl_Position = viewProjection * p;
}`;

// span: top (y), bottom (y), strength
const CONE_FS = `
precision highp float;
uniform vec3 eye;
uniform vec3 tint;
uniform vec3 span;
uniform float wall;
varying vec3 vP;
varying vec3 vN;
void main() {
  if (vP.z < wall) discard;      // the half of it that is inside the wall: it shone in the mouth of the storm drain
  float through = abs(dot(normalize(vN), normalize(eye - vP)));      // 0 at the outline, 1 looking straight through
  float edge = smoothstep(0.0, 0.85, through);
  float h = clamp((vP.y - span.y) / max(0.001, span.x - span.y), 0.0, 1.0);      // 0 at the ground, 1 at the lamp
  float fall = smoothstep(0.0, 0.3, h) * mix(0.35, 1.0, h * h);
  gl_FragColor = vec4(tint * edge * edge * fall * span.z, 1.0);
}`;

/**
 * What the lamps of a place light (`lit_…`): painted as it looks in full light. In the dark it shows only this share of
 * its red, green and blue - the night blues and plums counted on gSEQ3_LAYER1 - and no moon, sky or rim light falls on
 * it (Stage.lampOnly): the domes on the wall, the pool on the ground, their soft edges and the shadows in them are all
 * made by the lamps themselves.
 */
const LAMPLIT: [RegExp, [number, number, number]][] = [
  [/lit_road/, [0.0, 0.055, 0.225]], [/lit_top/, [0.0, 0.040, 0.115]], [/lit_pave/, [0.17, 0.10, 0.25]], [/lit_cobble_side/, [0.22, 0.12, 0.26]], [/lit_cobble/, [0.20, 0.11, 0.24]], [/lit_paper/, [0.26, 0.19, 0.31]], [/lit_rubble/, [0.02, 0.05, 0.13]], [/lit_post|lit_pipe/, [0.20, 0.15, 0.26]], [/lit_plinth/, [0.16, 0.09, 0.26]],
  [/lit_wall/, [0.0, 0.17, 0.32]], [/lit_leaf/, [0.09, 0.13, 0.26]], [/lit_/, [0.05, 0.11, 0.26]],
];
/** What is left of the alley when he stands far out before the ruins (`use('alley', 'tower')`) */
const BACKDROP = /^(unlit_)?(only_tower_|ruin_|win_out|sky)/;
const lampShare = (n: string): [number, number, number] | undefined =>
  /(^|_)lit_/.test(n) ? LAMPLIT.find(([re]) => re.test(n))?.[1] : undefined;      // (not `unlit_…`)

/** What Blender writes next to a set's GLB: named points (in game metres) and its lamps. */
export interface SetJson {
  id: string;
  title: string;
  /** Named points: where people stand, where cameras look from */
  marks: Record<string, [number, number, number]>;
  lamps: { name: string; pos: [number, number, number]; color: string; power: number; range?: number }[];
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

  /**
   * `shade`: given the meshes of a set that are solid and near (they throw shadows) and those that are painted
   * (the rim light from behind the people is not for them).
   */
  constructor(readonly scene: Scene, private readonly shade?: (casters: AbstractMesh[], painted: AbstractMesh[]) => void) {}

  async load(id: string): Promise<LoadedSet> {
    const info = (await (await fetch(asset(`sets/${id}.json`))).json()) as SetJson;
    const container: AssetContainer = await LoadAssetContainerAsync(asset(`sets/${id}.glb`), this.scene);
    const root = new TransformNode(`set:${id}`, this.scene);
    container.addAllToScene();
    for (const n of container.rootNodes) n.parent = root;
    // `unlit_` materials: the far and the airy (sky, haze, plumes, far ruins, lamps, neon, windows, light in the
    // air, thin cables) glow by themselves; the near and solid (walls, road, doors) are painted and shaded
    // (the wasteland is all far away - the plain, the road, the city five kilometres off: all of it stays as painted)
    const airy = id === 'wasteland' ? /^unlit_/ : /^unlit_(unlit_|sky|cloud|fog|haze|plume|pool|shaft|lamp|neon|ruin_far|ruin_mid|ruin_near|win|aura|streaks|tower|cable)/;
    toonMeshes(container.meshes, this.scene, (n) => {
      const own = lampShare(n);
      if (own) return { painted: { own, lit: 1 } };
      return { unlit: n.startsWith('unlit_') && airy.test(n), painted: n.startsWith('unlit_') && !airy.test(n),
        glow: /^cloud_sea|^cloud_lit/.test(n) ? 0.4 : /^cloud/.test(n) ? 1.0 : /^fog/.test(n) ? 0.75 : /^ruin_far/.test(n) ? 0.5 : 0 };
    });
    // glass: you look through it, a breath of blue on it and more towards its edge, where the pane is seen aslant
    for (const m of new Set(root.getChildMeshes(false).map((x) => x.material))) {
      if (!(m instanceof StandardMaterial) || !/glass_(bridge|edge)/.test(m.name)) continue;
      m.disableLighting = true;
      m.backFaceCulling = false;
      m.transparencyMode = 2;
      m.metadata = { ...m.metadata, noGlow: true };
      m.emissiveColor = m.diffuseColor.clone();
      m.alpha = /edge/.test(m.name) ? 0.75 : 0.10;
      if (/bridge/.test(m.name)) {
        m.opacityFresnelParameters = new FresnelParameters({ bias: 0.0, power: 1.6, leftColor: Color3.White().scale(0.75), rightColor: Color3.Black() });
      }
    }
    // light falling through the clouds: added to what is behind it, fading towards the ground
    for (const m of root.getChildMeshes(false)) {
      const mat = m.material;
      if (mat && /shaft/.test(mat.name)) {
        mat.alpha = /lamp/.test(mat.name) ? 0.12 : 0.22;
        mat.alphaMode = Constants.ALPHA_ADD;
        m.isPickable = false;
        // (a material from a glTF file is marked opaque, and then its alpha is not used at all: the cone was a
        // solid yellow hat)
        if (/lamp/.test(mat.name)) (mat as StandardMaterial).transparencyMode = 2;
        // A lamp's cone has no skin: it is light in the air, brightest where we look through the most of it,
        // fading to nothing at its outline and thinning out towards the ground. Its own small shader.
        if (/lamp/.test(mat.name) && mat instanceof StandardMaterial) {
          m.computeWorldMatrix(true);
          const bb = m.getBoundingInfo().boundingBox;
          const cone = new ShaderMaterial(`cone:${m.name}`, this.scene, { vertexSource: CONE_VS, fragmentSource: CONE_FS }, {
            attributes: ['position', 'normal'], uniforms: ['world', 'viewProjection', 'eye', 'tint', 'span', 'wall'], needAlphaBlending: true });
          cone.setFloat('wall', id === 'alley' ? -7.72 : -1e6);
          cone.setColor3('tint', mat.emissiveColor);
          cone.setVector3('span', new Vector3(bb.maximumWorld.y, bb.minimumWorld.y, /far/.test(mat.name) ? 0.03 : id === 'street' ? 0.08 : 0.24));
          cone.alphaMode = Constants.ALPHA_ADD;
          cone.backFaceCulling = false;
          cone.disableDepthWrite = true;
          cone.metadata = { noGlow: true };
          cone.onBindObservable.add(() => cone.setVector3('eye', this.scene.activeCamera?.globalPosition ?? Vector3.Zero()));
          m.material = cone;
        }
      }
    }
    // fog banks and the farthest ruins are painted pale already: the scene's fog would darken them twice
    // (the dead city behind the alley is painted as it is without fog, for the shot on the tower; the alley's fog lies before it)
    const own = id === 'alley' ? /^(unlit_)?(fog|sky|aura)/ : id === 'street' ? /^(unlit_)?(fog|ruin_far|ruin_mid|sky|plume|haze_)/ : /^(fog|ruin_far|sky)/;
    for (const m of root.getChildMeshes(false)) if (m.material && own.test(m.material.name)) m.material.fogEnabled = false;
    const meshes = root.getChildMeshes(false);
    const casters: AbstractMesh[] = [];
    const painted: AbstractMesh[] = [];
    for (const mesh of meshes) {
      mesh.receiveShadows = true;
      mesh.computeWorldMatrix(true);
      mesh.freezeWorldMatrix();
      const mat = mesh.material as StandardMaterial | null;
      if (mat?.metadata?.painted) painted.push(mesh);
      // What throws a shadow: the solid things near where the shots play (walls, posts, cars, the overpass).
      // Not the lights and the air, nothing see-through, and nothing far or huge: the shadow map is fitted
      // round all that casts, and a skyline three kilometres off would leave a metre of street one texel.
      const b = mesh.getBoundingInfo().boundingSphere;
      const solid = mat && !mat.disableLighting && mat.alpha >= 1 && !/shaft|cone|glass|void|noshadow/.test(`${mat.name} ${mesh.name}`);
      if (solid && b.radiusWorld < 45 && b.centerWorld.length() < 70) casters.push(mesh);
    }
    this.shade?.(casters, painted);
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
    if (this.dimmed) this.night(0);
    this.fogRuins(true);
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
        const yes = /(?:^|\W|_)only_([a-z]+)/.exec(name)?.[1];
        // (a piece may be kept out of several shots: `not_chase_not_stand_…`)
        const nos = [...name.matchAll(/(?:^|\W|_)not_([a-z]+)/g)].map((x) => x[1]!);
        if (only.includes('tower')) { if (m.material) m.setEnabled(BACKDROP.test(m.material.name)); continue; }      // (the ruins and the ground alone, none of the alley)
        if (m.material) m.setEnabled(true);
        if (yes) m.setEnabled(only.includes(yes));
        if (nos.length) m.setEnabled(!nos.some((no) => only.includes(no)));
      }
    }
    return next;
  }

  private only: string | null = null;

  /** The place sunk into the night by `k` (0..1), whoever stands in it lit as before; the next `use()` undoes it. `warm`: into browns and purples, not blue. */
  night(k: number, warm = false): void {
    this.dimmed = k > 0;
    if (this.current) nightOf(this.current.meshes, warm ? k + 2 : k);
  }
  private dimmed = false;

  /** Whether the shot's fog lies on the ruins behind the alley too (it does, unless a shot says no; the next `use()` puts it back). */
  fogRuins(on: boolean): void {
    if (this.ruinsFogged === on) return;
    this.ruinsFogged = on;
    for (const m of this.current?.meshes ?? []) if (m.material && /^(unlit_)?(ruin_|win_out)/.test(m.material.name)) m.material.fogEnabled = on;
  }
  private ruinsFogged = true;

  get(id: string): LoadedSet | undefined {
    return this.all.get(id);
  }

  private readonly leaning = new Map<AbstractMesh, Matrix>();

  /**
   * Lean the far land of a set (meshes whose material's name matches `which`) down by `angle`, away from us, with the
   * line `hold` metres off held where it is: the far city sinks in the picture as a camera tilting up would sink it,
   * without anything tilting - 1996 scrolls its far layer by itself - and yet it stays fast to the hill it lies under.
   * A shear: what stands upright stays upright.
   */
  leanFar(id: string, which: RegExp, hold: number, angle: number): void {
    const k = Math.tan(angle);
    for (const m of this.all.get(id)?.meshes ?? []) {
      if (!which.test(m.material?.name ?? '')) continue;
      let o = this.leaning.get(m);
      if (!o) this.leaning.set(m, (o = m.getWorldMatrix().clone()));
      m.freezeWorldMatrix(o.multiply(Matrix.FromValues(1, 0, 0, 0, 0, 1, 0, 0, 0, k, 1, 0, 0, k * hold, 0, 1)));
      m.alwaysSelectAsActiveMesh = true;
    }
  }

  /** A named point of a set (a mark or a lamp), as a vector. */
  mark(id: string, name: string, fallback: [number, number, number] = [0, 0, 0]): Vector3 {
    const info = this.all.get(id)?.info;
    const p = info?.marks[name] ?? info?.lamps.find((l) => l.name === name)?.pos ?? fallback;
    return new Vector3(p[0], p[1], p[2]);
  }
}
