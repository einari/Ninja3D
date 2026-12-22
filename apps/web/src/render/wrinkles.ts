import { MaterialPluginBase, RegisterClass, Vector3, type AbstractMesh, type StandardMaterial, type TransformNode, type UniformBuffer } from '@babylonjs/core';
import { ownMaterials } from './toon.ts';

/**
 * The mutant's wrinkles, made by his expression. His head is modelled and painted smooth; a fold is there only
 * while the muscles under the skin push it together, so shape, light and line come and go as one.
 *
 * As on a person, a wrinkle lies across the pull of the muscle that makes it:
 *  - `knit`, the brows drawn down and in (corrugator and procerus): a pinch at the root of the nose, and folds from
 *    there steeply out and up over each eye to the temples. The middle of the forehead stays smooth. (Raised brows
 *    would fold it level right across, but 1996 leaves it bare when his eyes fly open, and so do we.)
 *  - `snarl`, a side of the upper lip drawn up: across the side of the nose, and the furrow from the nostril past the
 *    corner of the mouth. Each side by itself.
 *  - `fright` and `pain` (he finds he is cut, aSEQ21_CUT 2 to 10): the brows fly up and the eyes with them, round black
 *    hollows with a pin-prick of red; then the inner ends of the brows are drawn up over the nose, and the hollows slant
 *    down outwards. The folds go with the brow: a bow over it, or slantwise down to the temple.
 * Skin slides before it folds: each crease has its own `onset`, the deep ones by the nose first, the small ones by the
 * temples only when he strains.
 *
 * The strengths are read off the bones `furrow.L/R` (blender/characters/mutant.py, `face`), so they blend with the clips.
 */
interface Crease {
  /** Degrees round the head from the middle of the face, metres over the middle of the skull; how high there (0..1) */
  at: [number, number, number][];
  /** How far the roll runs out from the crease, metres */
  run: number;
  onset: number;
  snarl?: boolean;
  /** Thrown up by fright, or drawn up in the middle by pain, instead of knit */
  by?: 'fright' | 'pain';
}

const CREASES: Crease[] = [
  // the pinch between the brows: across, and down either side
  { at: [[0, 0.0165, 0.55], [6, 0.0175, 0.35]], run: 0.009, onset: 0.5 },
  { at: [[6.5, 0.034, 0.0], [6, 0.024, 0.7], [5.5, 0.012, 0.4]], run: 0.008, onset: 0.5 },
  // the great roll over each eye, round the end of the brow
  { at: [[7, 0.0125, 0.6], [16, 0.021, 1.0], [27, 0.035, 0.95], [38, 0.047, 0.9], [54, 0.050, 0.9], [70, 0.037, 0.5], [78, 0.026, 0.0]], run: 0.015, onset: 0.6 },
  // from the root of the nose steeply up along the edge of the yellow
  { at: [[7, 0.025, 0.4], [14, 0.036, 0.9], [23, 0.053, 0.8], [31, 0.070, 0.55], [35, 0.083, 0.0]], run: 0.012, onset: 0.58 },
  // small ones at the edge of the yellow and on the temple
  { at: [[25, 0.068, 0.0], [33, 0.079, 0.45], [39, 0.087, 0.0]], run: 0.009, onset: 0.68 },
  { at: [[27, 0.081, 0.0], [34, 0.090, 0.35], [40, 0.097, 0.0]], run: 0.009, onset: 0.74 },
  { at: [[37, 0.066, 0.0], [48, 0.069, 0.8], [62, 0.061, 0.6], [74, 0.047, 0.0]], run: 0.012, onset: 0.62 },
  { at: [[40, 0.085, 0.0], [51, 0.086, 0.6], [64, 0.077, 0.0]], run: 0.011, onset: 0.70 },
  // the snarl
  { at: [[4, -0.028, 0.3], [10, -0.0335, 0.45], [17, -0.0355, 0.0]], run: 0.007, onset: 0.25, snarl: true },
  { at: [[8, -0.046, 0.0], [15, -0.058, 0.6], [21, -0.076, 0.6], [24, -0.092, 0.0]], run: 0.013, onset: 0.2, snarl: true },
  // fright: the brow stands up in a bow, and a smaller one over it
  { at: [[15, 0.046, 0.0], [22, 0.054, 0.8], [32, 0.055, 0.9], [43, 0.043, 0.6], [50, 0.028, 0.0]], run: 0.011, onset: 0.45, by: 'fright' },
  { at: [[23, 0.066, 0.0], [31, 0.069, 0.6], [41, 0.062, 0.0]], run: 0.009, onset: 0.6, by: 'fright' },
  // pain: from over the nose slantwise down to the temple
  { at: [[9, 0.046, 0.0], [17, 0.046, 0.9], [28, 0.034, 0.8], [42, 0.014, 0.6], [50, -0.004, 0.0]], run: 0.010, onset: 0.35, by: 'pain' },
  { at: [[20, 0.062, 0.0], [30, 0.052, 0.6], [41, 0.034, 0.0]], run: 0.009, onset: 0.5, by: 'pain' },
];
/** How high the highest fold stands, metres */
const HEIGHT = 0.0085;
/** One degree round the head, metres */
const ARC = 0.115 * Math.PI / 180;
/** The middle of his skull in the model at rest (HEAD0 in mutant.py; Blender's x, y, z is x, z, -y here) */
const HEAD = [0, 1.985, 0.3] as const;

const f = (n: number): string => n.toFixed(6);
const SEGS = CREASES.flatMap((c, i) => c.at.slice(1).map((b, j) => ({ a: c.at[j]!, b, c, i })));
const LIB = `
  const vec4 wrP[${SEGS.length}] = vec4[](${SEGS.map((s) => `vec4(${f(s.a[0] * ARC)}, ${f(s.a[1])}, ${f(s.b[0] * ARC)}, ${f(s.b[1])})`).join(', ')});
  const vec4 wrH[${SEGS.length}] = vec4[](${SEGS.map((s) => `vec4(${f(s.a[2])}, ${f(s.b[2])}, ${f(s.c.run)}, ${f(s.c.onset)})`).join(', ')});
  const ivec2 wrI[${SEGS.length}] = ivec2[](${SEGS.map((s) => `ivec2(${s.i}, ${s.c.snarl ? 1 : s.c.by === 'fright' ? 2 : s.c.by === 'pain' ? 3 : 0})`).join(', ')});
  // height of the folds at a point of the head (across, forward, up), and how near it is to a crease (a line where it is 1)
  vec2 wrFold(vec3 p, vec4 k, vec4 k2) {
    float side = smoothstep(-0.004, 0.004, p.x);
    float S = atan(abs(p.x), max(p.y + 0.004, 1e-4)) * 0.115;
    // his left side sits a little higher than the right
    float U = p.z - 0.0025 * sign(p.x) * smoothstep(0.016, 0.06, S);
    vec2 pull = vec2(mix(k.y, k.x, side), mix(k.w, k.z, side));
    float h = 0.0, line = 0.0, best = 9.0, d = 9.0, amp = 0.0;
    for (int i = 0; i < ${SEGS.length}; i++) {
      vec2 a = wrP[i].xy, e = wrP[i].zw - a, q = vec2(S, U) - a;
      float t = clamp(dot(q, e) / dot(e, e), 0.0, 1.0);
      vec2 o = q - e * t;
      float r = length(o);
      if (r < best) {
        best = r;
        d = e.x * o.y - e.y * o.x >= 0.0 ? r : -r;
        amp = mix(wrH[i].x, wrH[i].y, t);
      }
      if (i == ${SEGS.length - 1} || wrI[min(i + 1, ${SEGS.length - 1})].x != wrI[i].x) {
        float m = wrI[i].y == 0 ? pull.x : wrI[i].y == 1 ? pull.y : wrI[i].y == 2 ? k2.x : k2.y;
        float on = amp * smoothstep(wrH[i].w, wrH[i].w + 0.38, m);
        h = max(h, on * smoothstep(-0.0010, 0.0030, d) * pow(1.0 - smoothstep(0.0030, wrH[i].z, d), 1.2));
        line = max(line, (1.0 - smoothstep(0.0007 * on, 0.0007 * on + 0.0005, abs(d))) * smoothstep(0.10, 0.45, on));
        best = 9.0;
      }
    }
    return vec2(h * ${f(HEIGHT)}, line) * smoothstep(-0.02, 0.01, p.y) * step(abs(p.x), 0.1035);
  }
  // the hollow of an eye, across and up from the middle of the skull: as he is painted (mutant.py, eye_2d) ...
  float wrPainted(vec2 q) {
    const float X[8] = float[](0.007, 0.018, 0.033, 0.050, 0.066, 0.080, 0.091, 0.098);
    const float A[8] = float[](-0.0245, -0.0165, -0.0085, -0.0005, 0.0065, 0.0120, 0.0155, 0.0160);
    const float B[8] = float[](-0.0250, -0.0275, -0.0275, -0.0240, -0.0165, -0.0065, 0.0060, 0.0155);
    float a = A[0], b = B[0];
    for (int i = 0; i < 7; i++) if (q.x >= X[i]) { float t = min(1.0, (q.x - X[i]) / (X[i + 1] - X[i])); a = mix(A[i], A[i + 1], t); b = mix(B[i], B[i + 1], t); }
    return max(max(q.y - a, b - q.y) * 0.88, max(0.007 - q.x, q.x - 0.098));
  }
  // ... round, in fright; and slanting down outwards, in pain
  float wrRound(vec2 q) { vec2 o = (q - vec2(0.054, 0.002)) / vec2(0.038, 0.033); return (length(o) - 1.0) * 0.033; }
  float wrEdge(vec2 q, vec2 a, vec2 b) { vec2 e = normalize(b - a); return dot(q - a, vec2(-e.y, e.x)); }
  float wrSlant(vec2 q) {
    const vec2 a = vec2(0.017, 0.029), b = vec2(0.087, -0.010), c = vec2(0.060, -0.027), d = vec2(0.016, -0.018);
    return max(max(wrEdge(q, a, b), wrEdge(q, b, c)), max(wrEdge(q, c, d), wrEdge(q, d, a))) - 0.002;
  }`;

export class WrinklePlugin extends MaterialPluginBase {
  /** knit left, knit right, snarl left, snarl right: 0..1 */
  readonly k: [number, number, number, number] = [0, 0, 0, 0];
  /** fright, pain: 0..1 */
  readonly k2: [number, number] = [0, 0];

  constructor(material: StandardMaterial, private readonly eyes = false) {
    super(material, 'Wrinkle', 290, undefined, true, true);
  }

  override getClassName(): string {
    return 'WrinklePlugin';
  }

  override isCompatible(shaderLanguage: number): boolean {
    return shaderLanguage === 0;
  }

  override getUniforms() {
    return { ubo: [{ name: 'wrK', size: 4, type: 'vec4' }, { name: 'wrK2', size: 4, type: 'vec4' }], vertex: 'uniform vec4 wrK; uniform vec4 wrK2;', fragment: 'uniform vec4 wrK; uniform vec4 wrK2;' };
  }

  override bindForSubMesh(ubo: UniformBuffer): void {
    ubo.updateFloat4('wrK', ...this.k);
    ubo.updateFloat4('wrK2', this.k2[0], this.k2[1], 0, 0);
  }

  override getCustomCode(shaderType: string): Record<string, string> | null {
    if (this.eyes) {
      // the eyeball: black, with a red spot 19 degrees across to either side, that shrinks to a pin-prick
      if (shaderType === 'vertex') {
        return { CUSTOM_VERTEX_DEFINITIONS: 'varying vec3 vWrQ;', CUSTOM_VERTEX_UPDATE_POSITION: `vWrQ = vec3(abs(position.x - ${f(HEAD[0])}), position.z - ${f(HEAD[2])}, position.y - ${f(HEAD[1])});` };
      }
      return {
        CUSTOM_FRAGMENT_DEFINITIONS: `varying vec3 vWrQ; ${LIB}`,
        CUSTOM_FRAGMENT_BEFORE_FRAGCOLOR: `
          float wrF = max(wrK2.x, wrK2.y);
          if (wrF > 0.01) {
            float a = dot(normalize(vWrQ - vec3(0.044, 0.066, -0.006)), normalize(vec3(0.018, 0.054, 0.0)));
            color.rgb = mix(vec3(0.0), color.rgb, smoothstep(-0.004, 0.004, a - cos(radians(mix(19.0, 21.0, wrF)))));
            // (it fills the hollow he is painted with: where that is closed now, it is the helmet's blue as well)
            float is = mix(mix(wrPainted(vWrQ.xz), wrRound(vWrQ.xz), wrK2.x), wrSlant(vWrQ.xz), wrK2.y);
            // (only out at the temple: by the nose and under the eye the hollow stays open and black. Blue there, the floor of the
            // socket stood out of the eye like a splinter)
            color.rgb = mix(color.rgb, vWrQ.x > 0.062 && vWrQ.z > -0.012 ? vec3(0.0, 0.16, 0.30) : vec3(0.0), smoothstep(0.0, 0.001, is));
          }`,
      };
    }
    // (only the head: nothing else of him is there at rest)
    const here = 'wrK.x + wrK.y + wrK.z + wrK.w + wrK2.x + wrK2.y > 0.0 && abs(wrQ.x) < 0.12 && wrQ.y > -0.03 && wrQ.z > -0.10 && wrQ.z < 0.13';
    if (shaderType === 'vertex') {
      return {
        CUSTOM_VERTEX_DEFINITIONS: `varying vec3 vWrQ; ${LIB}`,
        CUSTOM_VERTEX_UPDATE_POSITION: `
          vec3 wrQ = vec3(position.x - ${f(HEAD[0])}, position.z - ${f(HEAD[2])}, position.y - ${f(HEAD[1])});
          vWrQ = wrQ;
          #ifdef NORMAL
          if (${here}) positionUpdated += normal * wrFold(wrQ, wrK, wrK2).x;
          #endif`,
      };
    }
    return {
      CUSTOM_FRAGMENT_DEFINITIONS: `varying vec3 vWrQ; ${LIB}`,
      CUSTOM_FRAGMENT_BEFORE_LIGHTS: `
        {
          vec3 wrQ = vWrQ;
          vec3 qx = dFdx(wrQ), qy = dFdy(wrQ), px = dFdx(vPositionW), py = dFdy(vPositionW);
          if (${here}) {
            vec2 w = wrFold(wrQ, wrK, wrK2);
            float hx = wrFold(wrQ + qx, wrK, wrK2).x - w.x, hy = wrFold(wrQ + qy, wrK, wrK2).x - w.x;
            vec3 r1 = cross(py, normalW), r2 = cross(normalW, px);
            float det = dot(px, r1);
            normalW = normalize(abs(det) * normalW - sign(det) * (hx * r1 + hy * r2));
            // the crease itself: brown on the yellow, navy on the blue
            baseColor.rgb *= mix(vec3(1.0), vec3(0.42, 0.24, 0.18), w.y);
            if (wrK2.x + wrK2.y > 0.01 && wrQ.y > -0.01) {
              vec2 q = vec2(abs(wrQ.x), wrQ.z);
              float was = wrPainted(q), is = mix(mix(was, wrRound(q), wrK2.x), wrSlant(q), wrK2.y);
              // (what was black and is not any more, at the temple: the helmet's blue. The floor of the socket stays black)
              float shut = smoothstep(0.060, 0.064, q.x) * smoothstep(-0.014, -0.010, q.y);
              baseColor.rgb = mix(baseColor.rgb, mix(vec3(0.0), vec3(0.0, 0.45, 0.61), shut), 1.0 - smoothstep(0.0012, 0.0022, was));
              baseColor.rgb = mix(baseColor.rgb, vec3(0.0), 1.0 - smoothstep(-0.0004, 0.0004, is));
            }
          }
        }`,
    };
  }
}
RegisterClass('BABYLON.WrinklePlugin', WrinklePlugin);

/** Wrinkles for one actor, read off his `furrow` bones; null if he has none. Call `update` when he is posed. */
export function wrinklesOf(name: string, meshes: AbstractMesh[], bones: Map<string, TransformNode>): { update(): void } | null {
  const pair = ['furrow.L', 'furrow.R'].map((n) => bones.get(n));
  const [L, R] = pair;
  if (!L || !R) return null;
  // (materials of his own: two mutants are on the stage in the last scenes, with faces of their own)
  ownMaterials(meshes, `@${name}`);
  const plugins: WrinklePlugin[] = [];
  for (const m of new Set(meshes.map((x) => x.material))) {
    if (m?.pluginManager?.getPlugin('Toon') && !/_mouth(@|$)/.test(m.name)) plugins.push(new WrinklePlugin(m as StandardMaterial, /_eyes(@|$)/.test(m.name)));
  }
  const rest = [L, R].map((b) => b.position.clone());
  const d = new Vector3();
  const pull = (b: TransformNode, i: number): [number, number, number] => {
    b.position.subtractToRef(rest[i]!, d);
    // (a hundredth of a metre is all of it: sideways the knit, upwards the snarl; in depth the left has the fright, the right the pain)
    return [Math.min(1, Math.abs(d.x) * 100), Math.min(1, Math.max(0, d.y) * 100), Math.min(1, Math.abs(d.z) * 100)];
  };
  return {
    update() {
      const [a, b] = [pull(L, 0), pull(R, 1)];
      for (const p of plugins) {
        [p.k[0], p.k[1], p.k[2], p.k[3]] = [a[0], b[0], a[1], b[1]];
        [p.k2[0], p.k2[1]] = [a[2], b[2]];
      }
    },
  };
}
