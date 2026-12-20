// The cast, one at a time: turn them, play their clips, and see the pictures of 1996 each clip copies; and the
// places, each from the cameras of its paintings or flown round freely.
import { ArcRotateCamera, Color4, DirectionalLight, Engine, HemisphericLight, MeshBuilder, PBRMaterial, Scene, ShadowGenerator, Vector3 } from '@babylonjs/core';
import { Actor, Cast } from '../render/actors.ts';
import { Sets } from '../render/sets.ts';
import { mouthsFirst, Toon } from '../render/toon.ts';
import { asset } from '../shared/asset.ts';

const canvas = document.getElementById('view') as HTMLCanvasElement;
const who = document.getElementById('who') as HTMLSelectElement;
const clips = document.getElementById('clips')!;
const about = document.getElementById('about')!;
const source = document.getElementById('source') as HTMLImageElement;

const engine = new Engine(canvas, true, { stencil: true }, true);
const scene = new Scene(engine);
mouthsFirst(scene);
scene.useRightHandedSystem = true;
scene.clearColor = new Color4(0.02, 0.025, 0.05, 1);
const camera = new ArcRotateCamera('cam', Math.PI / 2 + 0.5, 1.35, 5, new Vector3(0, 1.1, 0), scene);
camera.attachControl(canvas, true);
camera.lowerRadiusLimit = 1;
camera.wheelPrecision = 60;
camera.minZ = 0.05;
const key = new DirectionalLight('key', new Vector3(-0.5, -1, -0.6), scene);
key.position = new Vector3(5, 10, 6);
key.intensity = 2.0;
Toon.ref = 2.0 * 1 + 0.6;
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
const sets = new Sets(scene);
const where = document.getElementById('where') as HTMLSelectElement;
const cams = document.getElementById('cams')!;
const PLACES = ['wasteland', 'street', 'alley', 'tower', 'sky'];
const loaded = new Set<string>();
camera.maxZ = 4000;

/** Show a place (or the empty stage): its named cameras become a list; the character stands at its first `at_` mark. */
async function place(id: string): Promise<void> {
  if (id && !loaded.has(id)) {
    await sets.load(id);
    loaded.add(id);
  }
  const set = sets.use(id || null);
  ground.setEnabled(!set);
  key.intensity = set ? 1.4 : 2.0;
  cams.replaceChildren();
  const marks = set?.info.marks ?? {};
  const at = Object.keys(marks).find((k) => k.startsWith('at_'));
  const spot = at ? sets.mark(id, at) : Vector3.Zero();
  if (actor) actor.root.position.copyFrom(spot);
  const go = (pos: Vector3, look: Vector3): void => {
    // an orbit camera: turn round the point the painting's camera looks at, 6 m in front of it
    const d = look.subtract(pos).normalize();
    camera.target.copyFrom(pos.add(d.scale(6)));
    camera.setPosition(pos);
  };
  for (const name of Object.keys(marks).filter((k) => k.startsWith('cam_'))) {
    const li = document.createElement('li');
    li.textContent = name.slice(4);
    li.onclick = () => {
      go(sets.mark(id, name), sets.mark(id, `look_${name.slice(4)}`, [spot.x, spot.y + 1, spot.z]));
      for (const el of cams.children) el.classList.toggle('on', el === li);
    };
    cams.append(li);
  }
  if (set) {
    const first = cams.firstElementChild as HTMLLIElement | null;
    if (first) first.click();
    else go(spot.add(new Vector3(0, 1.4, 7)), spot.add(new Vector3(0, 1.1, 0)));
  } else if (actor) {
    camera.target.set(0, actor.ch.info.height * 0.55, 0);
    camera.radius = actor.ch.info.height * 2.4;
  }
}
where.add(new Option('(none)', ''));
for (const id of PLACES) where.add(new Option(id, id));
where.onchange = () => void place(where.value);
let actor: Actor | undefined;
let clip = '';
let t = 0;

async function show(id: string): Promise<void> {
  const ch = await cast.load(id);
  actor?.root.dispose();
  actor = new Actor(ch).show();
  for (const m of actor.meshes) shadows.addShadowCaster(m);
  if (where.value) actor.root.position.copyFrom(sets.mark(where.value, Object.keys(sets.get(where.value)?.info.marks ?? {}).find((k) => k.startsWith('at_')) ?? ''));
  else {
    camera.target.set(0, ch.info.height * 0.55, 0);
    camera.radius = ch.info.height * 2.4;
  }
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
  const group = src.split('/')[1]!;
  source.src = asset(`sheets/${group}.png`);
  filmOf(group);
}

// The pictures of 1996 the clip is modelled on, played as 1996 played them (ten a second), beside the clip:
// a film strip per group (tools/raw/strips.py).
const film = document.getElementById('film') as HTMLCanvasElement;
const filmCap = document.getElementById('filmcap') as HTMLElement;
const filmCtx = film.getContext('2d')!;
const strip = new Image();
let strips: Record<string, { frames: number; cols: number; w: number; h: number }> | undefined;
let reel: { frames: number; cols: number; w: number; h: number } | undefined;
let reelName = '';
void fetch(asset('strips/index.json')).then((r) => r.json()).then((j) => {
  strips = j as typeof strips;
  if (reelName) filmOf(reelName);
});
function filmOf(group: string): void {
  reelName = group;
  reel = strips?.[group];
  film.hidden = !reel;
  if (!reel) return;
  film.width = reel.w;
  film.height = reel.h;
  strip.src = asset(`strips/${group}.png`);
}
function filmFrame(seconds: number): void {
  if (!reel || !strip.complete || !strip.naturalWidth) return;
  const k = Math.floor(seconds * 10) % reel.frames;
  filmCtx.clearRect(0, 0, reel.w, reel.h);
  filmCtx.drawImage(strip, (k % reel.cols) * reel.w, Math.floor(k / reel.cols) * reel.h, reel.w, reel.h, 0, 0, reel.w, reel.h);
  filmCap.textContent = `1996 · ${reelName} · picture ${k + 1} of ${reel.frames}`;
}

for (const id of ['ninja', 'kid', 'mutant']) who.add(new Option(id, id));
who.onchange = () => void show(who.value);
// #id[/clip[/share[/view]]]: a frozen pose from a camera preset (front, side, back, head, face3q, headside, headrear), for checks
const [hStart, hClip, hShare, hView] = location.hash.slice(1).split('/');
// (an empty hash splits into one empty string, which is not a character: the page the start screen links to
// came up empty)
const start = hStart && ['ninja', 'kid', 'mutant'].includes(hStart) ? hStart : 'ninja';
who.value = start;
await show(start);
// ?place=alley opens with a place
const startPlace = new URLSearchParams(location.search).get('place');
if (startPlace && PLACES.includes(startPlace)) {
  where.value = startPlace;
  await place(startPlace);
}
if (hClip) clip = hClip;
const frozen = hShare !== undefined ? Number(hShare) : undefined;
const views: Record<string, [number, number, number, number]> = {
  // alpha, beta, radius (heights), target height (share of height)
  front: [Math.PI / 2, 1.45, 2.2, 0.55], side: [0, 1.45, 2.2, 0.55], back: [-Math.PI / 2, 1.45, 2.2, 0.55],
  head: [Math.PI / 2, 1.75, 0.5, 0.9], up: [Math.PI / 2, 1.95, 0.7, 0.9], face3q: [Math.PI / 2 + 0.6, 1.45, 0.5, 0.9], bust: [Math.PI / 2 + 0.3, 1.5, 0.9, 0.8],
  // the head from the side and from behind the ear (where a mouth that is too roomy shows through the cheek)
  mouth: [Math.PI / 2 + 1.0, 1.5, 0.2, 0.9], mouthb: [Math.PI / 2 + 1.5, 1.6, 0.2, 0.9], headside: [Math.PI, 1.5, 0.4, 0.9], headrear: [Math.PI + 0.7, 1.5, 0.4, 0.9], headside2: [0, 1.5, 0.4, 0.9],
};
let fixed = false;
engine.runRenderLoop(() => {
  const dt = engine.getDeltaTime() / 1000;
  t += dt;
  filmFrame(t);
  if (frozen !== undefined && actor) {
    actor.pose(clip, frozen, 1);
    if (hView && views[hView] && !fixed) {
      const [a, b, r, h] = views[hView];
      const H = actor.ch.info.height;
      // aim at the head bone when looking at the head
      const head = actor.bone('head');
      const target = h > 0.75 && head ? head.getAbsolutePosition().clone() : new Vector3(0, H * h, 0);
      if (h > 0.75 && head) target.y += 0.06 * H;
      camera.target.copyFrom(target);
      camera.alpha = a;
      camera.beta = b;
      camera.radius = r * H;
      fixed = t > 0.5;
    }
  } else actor?.run(clip, t, dt);
  scene.render();
});
(window as unknown as { viewer: object }).viewer = { scene, get ready() { return fixed || (frozen === undefined && t > 1); } };
addEventListener('resize', () => engine.resize());
