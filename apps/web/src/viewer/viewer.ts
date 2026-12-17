// The cast, one at a time: turn them, play their clips, and see the pictures of 1996 each clip copies.
import { ArcRotateCamera, Color4, DirectionalLight, Engine, HemisphericLight, MeshBuilder, PBRMaterial, Scene, ShadowGenerator, Vector3 } from '@babylonjs/core';
import { Actor, Cast } from '../render/actors.ts';
import { asset } from '../shared/asset.ts';

const canvas = document.getElementById('view') as HTMLCanvasElement;
const who = document.getElementById('who') as HTMLSelectElement;
const clips = document.getElementById('clips')!;
const about = document.getElementById('about')!;
const source = document.getElementById('source') as HTMLImageElement;

const engine = new Engine(canvas, true, { stencil: true }, true);
const scene = new Scene(engine);
scene.useRightHandedSystem = true;
scene.clearColor = new Color4(0.02, 0.025, 0.05, 1);
const camera = new ArcRotateCamera('cam', Math.PI / 2 + 0.5, 1.35, 5, new Vector3(0, 1.1, 0), scene);
camera.attachControl(canvas, true);
camera.lowerRadiusLimit = 1;
camera.wheelPrecision = 60;
camera.minZ = 0.05;
const key = new DirectionalLight('key', new Vector3(-0.5, -1, -0.6), scene);
key.position = new Vector3(5, 10, 6);
key.intensity = 2.5;
const fill = new HemisphericLight('fill', new Vector3(0, 1, 0), scene);
fill.intensity = 0.6;
const shadows = new ShadowGenerator(2048, key);
shadows.usePercentageCloserFiltering = true;
const ground = MeshBuilder.CreateDisc('ground', { radius: 4, tessellation: 64 }, scene);
ground.rotation.x = Math.PI / 2;
const gm = new PBRMaterial('ground', scene);
gm.albedoColor.set(0.08, 0.09, 0.14);
gm.roughness = 1;
gm.metallic = 0;
ground.material = gm;
ground.receiveShadows = true;

const cast = new Cast(scene);
let actor: Actor | undefined;
let clip = '';
let t = 0;

async function show(id: string): Promise<void> {
  const ch = await cast.load(id);
  actor?.root.dispose();
  actor = new Actor(ch).show();
  for (const m of actor.meshes) shadows.addShadowCaster(m);
  camera.target.set(0, ch.info.height * 0.55, 0);
  camera.radius = ch.info.height * 2.4;
  about.textContent = `${ch.info.title}. ${ch.info.description} ${ch.info.triangles.toLocaleString()} triangles, ${ch.info.height.toFixed(2)} m.`;
  clips.replaceChildren(...ch.info.animations.map((a) => {
    const li = document.createElement('li');
    li.innerHTML = `${a.name} <small>${a.title} · ${a.duration}s · ${a.source.split('/')[1]}</small>`;
    li.onclick = () => play(a.name, a.source, li);
    return li;
  }));
  const first = clips.firstElementChild as HTMLLIElement;
  play(ch.info.animations[0]!.name, ch.info.animations[0]!.source, first);
  history.replaceState(null, '', `#${id}`);
}

function play(name: string, src: string, li: HTMLElement): void {
  clip = name;
  t = 0;
  for (const el of clips.children) el.classList.toggle('on', el === li);
  source.src = asset(`sheets/${src.split('/')[1]}.png`);
}

for (const id of ['ninja', 'kid', 'mutant']) who.add(new Option(id, id));
who.onchange = () => void show(who.value);
const start = location.hash.slice(1) || 'ninja';
who.value = start;
await show(start);
engine.runRenderLoop(() => {
  const dt = engine.getDeltaTime() / 1000;
  t += dt;
  actor?.run(clip, t, dt);
  scene.render();
});
addEventListener('resize', () => engine.resize());
