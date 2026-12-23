import { Color3, Mesh, MeshBuilder, VertexData, type Scene, type ShaderMaterial } from '@babylonjs/core';
import type { Lamp } from './place.ts';
import { fxMaterial } from './sky.ts';
import type { Solid } from './solid.ts';

export const BEAM = `
uniform vec3 color; uniform float gain; uniform vec3 eye;
void main() {
  float k = vUV.y;                                   // 0 at the lamp, 1 at the ground
  vec3 v = normalize(eye - vPos);
  float rim = abs(dot(normalize(vNormal), v));
  float dust = 0.72 + 0.56 * fbm(vec2(vPos.x * 0.9 + vPos.z * 0.7 + time * 0.10, vPos.y * 0.7 - time * 0.16));
  float a = pow(1.0 - k, 1.5) * smoothstep(0.0, 0.05, k) * pow(rim, 1.6) * dust * smoothstep(0.6, 5.0, distance(eye, vPos));
  gl_FragColor = vec4(color * a * gain, 1.0);
}`;
export const HALO = `
uniform vec3 color; uniform float gain;
void main() {
  float r = length(vUV - 0.5) * 2.0;
  float a = pow(max(1.0 - r, 0.0), 2.6) * 0.75 + pow(max(1.0 - r * 3.2, 0.0), 1.5) * 0.9;
  gl_FragColor = vec4(color * a * gain, 1.0);
}`;

interface Beam { lamp: Lamp; beam?: Mesh; halo: Mesh; mats: ShaderMaterial[]; k: number }

/** What one sees of a lamp's light in the air: the cone under a street lamp, the halo round every one */
export class Beams {
  private readonly list: Beam[] = [];

  constructor(readonly scene: Scene) {}

  make(lamps: Lamp[], solid: Solid): void {
    for (const lamp of lamps) {
      const [x, y, z] = lamp.pos, c = Color3.FromHexString(lamp.color);
      const mats: ShaderMaterial[] = [];
      const mat = (name: string, code: string): ShaderMaterial => {
        const m = fxMaterial(this.scene, name, code, ['color', 'gain', 'eye'], { blend: 'add', twoSided: true });
        m.setColor3('color', c);
        m.setFloat('gain', 0);
        mats.push(m);
        return m;
      };
      let beam: Mesh | undefined;
      if (lamp.cone) {
        const h = Math.min(6, y - solid.floor(x, z, y - 0.3));
        beam = cone(this.scene, h > 0 ? h : 4, 0.17, 0.17 + (h > 0 ? h : 4) * 0.62);
        beam.position.set(x, y + 0.03, z);
        beam.material = mat('lampBeam', BEAM);
      }
      const halo = MeshBuilder.CreatePlane('halo', { size: lamp.cone ? 2.2 : lamp.fire ? 0.01 : 1.5 }, this.scene);
      halo.billboardMode = Mesh.BILLBOARDMODE_ALL;
      halo.position.set(x, y, z);
      halo.material = mat('lampHalo', HALO);
      for (const m of [beam, halo]) if (m) m.isPickable = false;
      if (lamp.fire) halo.setEnabled(false);
      this.list.push({ lamp, beam, halo, mats, k: 0 });
    }
  }

  level(i: number, k: number, far: number): void {
    const b = this.list[i];
    if (!b) return;
    const on = far < 85;
    b.beam?.setEnabled(on);
    if (!b.lamp.fire) b.halo.setEnabled(on);
    b.k = k;
  }

  /** The lamp has gone `dx` along the street */
  move(i: number, dx: number): void {
    const b = this.list[i];
    if (b?.beam) b.beam.position.x += dx;
    if (b) b.halo.position.x += dx;
  }

  update(t: number): void {
    const eye = this.scene.activeCamera!.position;
    for (const b of this.list) {
      if (!b.halo.isEnabled() && !b.beam?.isEnabled()) continue;
      b.mats.forEach((m, i) => { m.setFloat('time', t); m.setFloat('gain', b.k * (b.beam && i === 0 ? 0.23 : 0.4)); if (b.beam && i === 0) m.setVector3('eye', eye); });
    }
  }

  dispose(): void {
    for (const b of this.list) { b.beam?.dispose(); b.halo.dispose(); for (const m of b.mats) m.dispose(); }
    this.list.length = 0;
  }
}

export function cone(scene: Scene, h: number, r0: number, r1: number): Mesh {
  const m = new Mesh('beam', scene), d = new VertexData();
  const pos: number[] = [], nor: number[] = [], uv: number[] = [], idx: number[] = [], N = 28, R = 6;
  for (let j = 0; j <= R; j++) for (let i = 0; i <= N; i++) {
    const a = (i / N) * 2 * Math.PI, k = j / R, r = r0 + (r1 - r0) * k, s = (r1 - r0) / h, l = Math.hypot(1, s);
    pos.push(Math.cos(a) * r, -h * k, Math.sin(a) * r);
    nor.push(Math.cos(a) / l, s / l, Math.sin(a) / l);
    uv.push(i / N, k);
    if (i < N && j < R) { const q = j * (N + 1) + i; idx.push(q, q + 1, q + N + 1, q + 1, q + N + 2, q + N + 1); }
  }
  Object.assign(d, { positions: pos, normals: nor, uvs: uv, indices: idx });
  d.applyToMesh(m);
  return m;
}
