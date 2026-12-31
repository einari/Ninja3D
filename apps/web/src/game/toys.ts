import { Color3, Mesh, MeshBuilder, StandardMaterial, TransformNode, Vector3, type Scene } from '@babylonjs/core';
import type { Toy } from './team.ts';

/** How each of them flies and breaks: gravity, turns a second about x, y and z, what bursts from it, its sound */
export const TOYS: Record<Toy, { g: number; spin: [number, number, number]; burst: string[]; sound: [string, number]; wet?: boolean }> = {
  mug: { g: 8, spin: [9, 3, 0], burst: ['china', 'coffee'], sound: ['china', 1], wet: true },
  floppy: { g: 4, spin: [0, 20, 0], burst: ['bits'], sound: ['tock', 1.4] },
  pencil: { g: 4, spin: [0, 0, 0], burst: ['chips'], sound: ['tock', 2] },
  cd: { g: 2, spin: [0, 24, 0], burst: ['spark'], sound: ['china', 1.7] },
  phone: { g: 8, spin: [12, 2, 0], burst: ['bits', 'spark'], sound: ['tock', 0.8] },
  case: { g: 8, spin: [7, 3, 0], burst: ['paper'], sound: ['card', 0.8] },
  // (a boomerang: no weight, it spins flat and comes back; game.ts)
  cucumber: { g: 0, spin: [0, 22, 0], burst: ['bits'], sound: ['tock', 1.2] },
};
export const isToy = (what: string): what is Toy => what in TOYS;

/** The thing itself, somewhat bigger than life so that one sees it fly */
export function makeToy(scene: Scene, what: Toy, root: TransformNode): void {
  const paint = (hex: string, glow = 0.22): StandardMaterial => {
    const m = new StandardMaterial(`toy_${what}`, scene);
    m.diffuseColor = Color3.FromHexString(hex);
    m.specularColor = Color3.Black();
    m.emissiveColor = m.diffuseColor.scale(glow);
    m.metadata = { noGlow: true };
    return m;
  };
  const add = (m: Mesh, hex: string, at: [number, number, number] = [0, 0, 0], glow?: number): Mesh => {
    m.material = paint(hex, glow);
    m.parent = root;
    m.isPickable = false;
    m.position.set(...at);
    return m;
  };
  const box = (width: number, height: number, depth: number): Mesh => MeshBuilder.CreateBox('t', { width, height, depth }, scene);
  const tube = (height: number, top: number, bottom = top, tessellation = 20): Mesh => MeshBuilder.CreateCylinder('t', { height, diameterTop: top, diameterBottom: bottom, tessellation }, scene);
  if (what === 'mug') {
    const r = 0.085, h = 0.105;
    const wall = [[0, -h], [r * 0.92, -h], [r, -h * 0.9], [r, h], [r * 0.86, h], [r * 0.86, h * 0.6]].map(([x, y]) => new Vector3(x, y, 0));
    add(MeshBuilder.CreateLathe('t', { shape: wall, tessellation: 24, sideOrientation: Mesh.DOUBLESIDE }, scene), '#f4f1ea');
    add(tube(0.004, r * 1.74), '#2a1408', [0, h * 0.62, 0]);
    const ear = add(MeshBuilder.CreateTorus('t', { diameter: 0.12, thickness: 0.03, tessellation: 18 }, scene), '#f4f1ea', [r + 0.025, 0, 0]);
    ear.rotation.x = Math.PI / 2;
    for (const z of [1, -1]) {
      for (const x of [1, -1]) {
        const b = add(tube(0.012, 0.055), '#d3131d', [x * 0.018, 0.022, z * (r - 0.004)]);
        b.rotation.x = Math.PI / 2;
      }
      add(box(0.056, 0.056, 0.012), '#d3131d', [0, 0, z * (r - 0.004)]).rotation.z = Math.PI / 4;
    }
  } else if (what === 'cucumber') {
    // (big, so that one sees at once what it is: two pieces at a slight angle for the bend, pale stripes, warts, a yellow blossom end, a stalk)
    for (const s of [1, -1]) {
      const body = add(MeshBuilder.CreateCapsule('t', { radius: 0.095, height: 0.46, orientation: Vector3.Right(), tessellation: 18, subdivisions: 2 }, scene), '#2f7d1c', [s * 0.2, 0, 0]);
      body.rotation.z = -s * 0.2;
      for (const a of [0.4, 2.1, 3.7, 5.3]) {
        const stripe = add(MeshBuilder.CreateCapsule('t', { radius: 0.02, height: 0.42, orientation: Vector3.Right(), tessellation: 8 }, scene), '#7dc03c', [0, 0, 0]);
        stripe.parent = body;
        stripe.position.set(0, Math.sin(a) * 0.088, Math.cos(a) * 0.088);
      }
      for (let i = 0; i < 9; i++) {
        const w = add(MeshBuilder.CreateSphere('t', { diameter: 0.032, segments: 5 }, scene), '#164a0e');
        w.parent = body;
        const a = i * 2.4, x = -0.19 + (i % 5) * 0.095;
        w.position.set(x, Math.sin(a) * 0.088, Math.cos(a) * 0.088);
      }
    }
    add(MeshBuilder.CreateSphere('t', { diameter: 0.15, segments: 8 }, scene), '#c8d65a', [0.455, -0.04, 0]);
    add(tube(0.09, 0.04), '#6a4a22', [-0.45, -0.045, 0]).rotation.z = Math.PI / 2 + 0.4;
  } else if (what === 'floppy') {
    add(box(0.26, 0.02, 0.27), '#2a3f9c');
    add(box(0.13, 0.026, 0.08), '#c4ccd8', [0.01, 0, -0.095]);
    add(box(0.2, 0.024, 0.13), '#f2f0e6', [0, 0, 0.062]);
    add(box(0.2, 0.026, 0.02), '#d3131d', [0, 0, 0.115]);
  } else if (what === 'pencil') {
    // (along +z, the way it flies)
    const p = (m: Mesh, hex: string, z: number): void => { add(m, hex, [0, 0, z]).rotation.x = Math.PI / 2; };
    p(tube(0.4, 0.055, 0.055, 6), '#ffc21c', 0);
    p(tube(0.1, 0.012, 0.055, 6), '#f0d3a4', 0.25);
    p(tube(0.035, 0, 0.018, 6), '#1c1a24', 0.315);
    p(tube(0.04, 0.058), '#b8c0cc', -0.22);
    p(tube(0.05, 0.054), '#ff7d92', -0.262);
  } else if (what === 'cd') {
    add(tube(0.012, 0.32, 0.32, 32), '#dfe6f4', [0, 0, 0], 0.12);
    add(tube(0.016, 0.24, 0.24, 32), '#a0e0ff', [0, 0, 0], 0.12);
    add(tube(0.02, 0.17, 0.17, 32), '#ff9ae0', [0, 0, 0], 0.12);
    add(tube(0.024, 0.09), '#dfe6f4', [0, 0, 0], 0.12);
    add(tube(0.028, 0.03), '#15131f');
  } else if (what === 'phone') {
    add(box(0.12, 0.3, 0.07), '#33323e');
    add(box(0.085, 0.07, 0.076), '#9ce26a', [0, 0.075, 0], 0.7);
    for (let i = 0; i < 9; i++) add(box(0.022, 0.016, 0.076), '#c8ccd8', [((i % 3) - 1) * 0.03, -0.01 - Math.floor(i / 3) * 0.032, 0]);
    add(tube(0.13, 0.022), '#1c1a24', [0.04, 0.2, 0]);
  } else {
    add(box(0.5, 0.36, 0.12), '#6b3a1e');
    add(box(0.51, 0.02, 0.126), '#3c1e10', [0, 0.05, 0]);
    for (const x of [-0.14, 0.14]) add(box(0.05, 0.05, 0.13), '#e0b84a', [x, 0.05, 0]);
    const grip = add(MeshBuilder.CreateTorus('t', { diameter: 0.14, thickness: 0.03, tessellation: 16 }, scene), '#3c1e10', [0, 0.18, 0]);
    grip.rotation.x = Math.PI / 2;
  }
}
