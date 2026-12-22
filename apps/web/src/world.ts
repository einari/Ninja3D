// Everything the 3D picture needs, loaded and put together: the graphics file of 1996, the cast, the places, the
// effects and the logos, and the director that reads the demo. Shared by the demo (main.ts) and the scrubber
// (scrub/scrub.ts).
import { bodyMask } from './render/cuts.ts';
import { createRunner } from './demo/demo.ts';
import { Director } from './director.ts';
import { Actor, Cast } from './render/actors.ts';
import { Effects } from './render/effects.ts';
import { loadLogos } from './render/logos.ts';
import { Sets } from './render/sets.ts';
import type { Stage } from './render/stage.ts';
import { asset } from './shared/asset.ts';
import { SHOTS, SET_IDS } from './shots/index.ts';

export async function fetchBytes(url: string): Promise<ArrayBuffer> {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url}: HTTP ${response.status}`);
  return response.arrayBuffer();
}

/** Demo time (ms) at which the music starts: the silent logos come first. Found by running the demo there. */
export function musicStartOf(graphics: Uint8Array): number {
  const r = createRunner(graphics);
  while (r.m.musicStartMs === null) r.advanceTo(r.m.time + 1000);
  return r.m.musicStartMs;
}

export interface World {
  graphics: Uint8Array;
  /** Demo time (ms) of the first note */
  musicStartDemoMs: number;
  director: Director;
}

/** Load the graphics file of 1996 and the 3D assets onto `stage`, and make the director. */
export async function loadWorld(stage: Stage): Promise<World> {
  const cast = new Cast(stage.scene);
  const sets = new Sets(stage.scene, (casters, painted) => {
    stage.castShadows(casters);
    stage.rim.excludedMeshes.push(...painted);
  });
  const graphics = new Uint8Array(await fetchBytes(asset('original/NINJA2.000')));
  const musicStartDemoMs = musicStartOf(graphics);
  const [ninja, kid, mutant] = await Promise.all(['ninja', 'kid', 'mutant'].map((id) => cast.load(id)));
  await Promise.all(SET_IDS.map((id) => sets.load(id).catch((e: Error) => console.warn(`set ${id}: ${e.message}`))));
  const actors = { ninja: new Actor(ninja), kid: new Actor(kid), mutant: new Actor(mutant), mutantTop: new Actor(mutant, 'mutant-top'), mutantRest: new Actor(mutant, 'mutant-rest') };
  for (const a of Object.values(actors)) {
    stage.castShadows(a.meshes);
    stage.lightPeople(a.meshes);
    stage.ink?.add(a.meshes);
  }
  // the cuts through the mutant are painted on him and nowhere else (render/cuts.ts)
  for (const m of new Set(actors.mutant.meshes.map((x) => x.material))) if (m) bodyMask(m);
  for (const s of SET_IDS) {
    const set = sets.get(s);
    if (set) {
      // sky, clouds, far ruins and fog throw no shadows (they are kilometres off: the shadow map would draw
      // hundreds of thousands of triangles for nothing)
      stage.castShadows(set.meshes.filter((m) => !/noshadow/.test(m.name) && !/^(cloud|sky|shaft|ruin|fog|flags|stars|moon|streak|unlit_)/.test(m.material?.name ?? '')));
      stage.lampOnly(set.meshes.filter((m) => /(^|_)lit_/.test(m.material?.name ?? '')));
      // the solid parts are inked like the people; clouds, fog, skies, light and far ruins stay soft
      stage.ink?.add(set.meshes.filter((m) => /^unlit_(concrete|tenement|metal|ruin|car|car_shade|hill_post)$/.test(m.material?.name ?? '')      // (the street's near masses are painted flat, but solid: left out, whoever ran behind them had his outline drawn on them)
        || !/^(unlit_|cloud|fog|sky|shaft|ruin|streak|stars|moon|flags)/.test(m.material?.name ?? '')));
    }
  }
  const fx = new Effects(stage.scene, graphics);
  // the blade of the slash is smeared by the motion blur, which takes its velocities from the ink's buffer
  stage.ink?.add([fx.blade, ...fx.stumpMeshes()]);
  const logos = await loadLogos(stage.scene);
  // the flying logo has its motion blur from the geometry buffer too (render/ink.ts); its lettering is inked already
  const director = new Director(SHOTS(graphics), { stage, sets, fx, logos, ...actors });
  return { graphics, musicStartDemoMs, director };
}
