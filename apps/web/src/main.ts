// Boot: load the graphics file of 1996, the music and the 3D assets, then run the demo of 1996 unseen and
// draw each moment of it in 3D.
import { createRunner } from './demo/demo.ts';
import { TICK_MS } from './demo/machine.ts';
import { Director } from './director.ts';
import { Actor, Cast } from './render/actors.ts';
import { Effects } from './render/effects.ts';
import { loadLogos } from './render/logos.ts';
import { Sets } from './render/sets.ts';
import { Stage } from './render/stage.ts';
import { Screen2D } from './screen2d.ts';
import { asset } from './shared/asset.ts';
import { SHOTS, SET_IDS } from './shots/index.ts';

const SEEK_STEP_MS = 5000;
const params = new URLSearchParams(location.hash.slice(1).replace(/&/g, '&'));
/** `#t=42`: start 42 s after the first note. `#freeze`: stop there (for pictures). `#hud`: show the clock. */
const START_S = params.has('t') ? Number(params.get('t')) : null;
const FREEZE = params.has('freeze');
const LOW = params.has('low');
/**
 * `#freeze&moving`: frozen, but drawn alternately one frame (1/60 s) before the moment and at it, so the
 * motion blur has motion to smear: how a still shows the blur of a running shot (compare.ts BLUR=1).
 */
const MOVING = FREEZE && params.has('moving');

const overlay = document.getElementById('start')!;
const status = document.getElementById('status')!;
const hud = document.getElementById('hud')!;
const canvas = document.getElementById('view') as HTMLCanvasElement;
const screen = new Screen2D(document.getElementById('screen') as HTMLCanvasElement);
const audio = new Audio();

async function fetchBytes(url: string): Promise<ArrayBuffer> {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url}: HTTP ${response.status}`);
  return response.arrayBuffer();
}

/** Demo time (ms) at which the music starts: the silent logos come first. Found by running the demo there. */
function musicStartOf(graphics: Uint8Array): number {
  const r = createRunner(graphics);
  while (r.m.musicStartMs === null) r.advanceTo(r.m.time + 1000);
  return r.m.musicStartMs;
}

/**
 * Demo time in ms. The opening logos are silent and run on the wall clock. Once the demo reaches
 * PlayModule() the music is the clock. When the music ends it restarts as a soundtrack only.
 */
const clock = {
  wallDemoMs: 0,
  wallAt: 0,
  followsMusic: false,
  musicStartMs: 0,
  frozen: FREEZE,
  now(): number {
    if (this.frozen) return this.wallDemoMs;
    if (this.followsMusic) return this.musicStartMs + audio.currentTime * 1000;
    return this.wallDemoMs + (performance.now() - this.wallAt);
  },
  restartAt(demoMs: number): void {
    this.wallDemoMs = demoMs;
    this.wallAt = performance.now();
    this.followsMusic = false;
  },
};

const stage = new Stage(canvas, LOW);
const cast = new Cast(stage.scene);
const sets = new Sets(stage.scene, (casters, painted) => {
  stage.castShadows(casters);
  stage.rim.excludedMeshes.push(...painted);
});
let graphics: Uint8Array;
let runner: ReturnType<typeof createRunner>;
let director: Director;
let isMusicStarted = false;
let musicStartDemoMs = 0;
let last = performance.now();

function startMusic(timeMs: number, musicStartMs: number): void {
  isMusicStarted = true;
  if (clock.frozen) return;
  const offset = (timeMs - musicStartMs) / 1000;
  const length = Number.isFinite(audio.duration) ? audio.duration : Infinity;
  const isFirstPass = offset < length;
  // (past the end of the tune there is none: it is played once)
  if (!isFirstPass) return;
  audio.currentTime = offset;
  audio.play().then(() => {
    if (isFirstPass) {
      clock.musicStartMs = musicStartMs;
      clock.followsMusic = true;
    }
  }, (e: Error) => {
    hud.hidden = false;
    hud.textContent = `music: ${e.message}`;
  });
}

/**
 * The music is played once. (The module's last pattern jumps back to order 27, and MIDAS went round the last
 * eight patterns for as long as the credits stood; here the credits are told once and end on the tune's last
 * note - shots/credits.ts - so the tune ends there too.) The clock runs on by itself after it.
 */
audio.addEventListener('ended', () => {
  // On from where the tune really stopped, not from the length the file claims: a browser that reads the length
  // of the Ogg longer than what it plays ended the tune some seconds early, and the clock then leapt over those
  // seconds - the last page of the credits among them.
  clock.restartAt(clock.followsMusic ? clock.musicStartMs + audio.currentTime * 1000 : clock.now());
});
// (and should the tune stall or fail on the way, the clock goes on by itself from where it was)
for (const ev of ['error', 'stalled', 'abort'] as const) {
  audio.addEventListener(ev, () => {
    if (clock.followsMusic && (audio.error || audio.networkState === HTMLMediaElement.NETWORK_NO_SOURCE)) clock.restartAt(clock.now());
  });
}

/** Scenes are deterministic, so seeking is replaying the demo from zero without showing it. */
function seek(timeMs: number): void {
  const target = Math.max(0, timeMs);
  audio.pause();
  isMusicStarted = false;
  runner = createRunner(graphics);
  runner.advanceTo(target);
  clock.restartAt(target);
  if (MOVING) {
    beforeAt = target - 1000 / 60;
    before = createRunner(graphics);
    before.advanceTo(beforeAt);
  }
}
let before: ReturnType<typeof createRunner> | undefined;
let beforeAt = 0;
let odd = false;

function frame(): void {
  const now = performance.now();
  const dt = Math.min(0.1, (now - last) / 1000);
  last = now;
  odd = !odd;
  const r = MOVING && odd && before ? before : runner;
  const time = r === runner ? clock.now() : beforeAt;
  if (r === runner) runner.advanceTo(time);
  const m = r.m;
  if (!isMusicStarted && m.musicStartMs !== null && time >= m.musicStartMs) startMusic(time, m.musicStartMs);
  const frac = Math.max(0, Math.min(1, (time - m.time) / TICK_MS));
  try {
    director.update(m, frac, dt);
  } catch (e) {
    console.error(e);
  }
  if (document.body.classList.contains('compare')) screen.present(m);
  if (!hud.hidden && !hud.textContent?.startsWith('music:')) {
    hud.textContent = `${((time - musicStartDemoMs) / 1000).toFixed(2)} s  ${m.shown.scene}`;
  }
}

async function boot(): Promise<void> {
  const music = fetchBytes(asset('original/music.ogg')).then((b) => {
    audio.src = URL.createObjectURL(new Blob([b], { type: 'audio/ogg' }));
  });
  graphics = new Uint8Array(await fetchBytes(asset('original/NINJA2.000')));
  musicStartDemoMs = musicStartOf(graphics);
  const [ninja, kid, mutant] = await Promise.all(['ninja', 'kid', 'mutant'].map((id) => cast.load(id)));
  await Promise.all(SET_IDS.map((id) => sets.load(id).catch((e: Error) => console.warn(`set ${id}: ${e.message}`))));
  await music;
  const actors = { ninja: new Actor(ninja), kid: new Actor(kid), mutant: new Actor(mutant), mutantTop: new Actor(mutant, 'mutant-top') };
  for (const a of Object.values(actors)) {
    stage.castShadows(a.meshes);
    stage.lightPeople(a.meshes);
    stage.ink?.add(a.meshes);
  }
  for (const s of SET_IDS) {
    const set = sets.get(s);
    if (set) {
      // sky, clouds, far ruins and fog throw no shadows (they are kilometres off: the shadow map would draw
      // hundreds of thousands of triangles for nothing)
      stage.castShadows(set.meshes.filter((m) => !/noshadow/.test(m.name) && !/^(cloud|sky|shaft|ruin|fog|flags|stars|moon|streak|unlit_)/.test(m.material?.name ?? '')));
      stage.lampOnly(set.meshes.filter((m) => /pink_wall|wall_lit|door_leaf/.test(m.material?.name ?? '')));
      // the solid parts are inked like the people; clouds, fog, skies, light and far ruins stay soft
      stage.ink?.add(set.meshes.filter((m) => !/^(unlit_|cloud|fog|sky|shaft|ruin|streak|stars|moon|flags)/.test(m.material?.name ?? '')));
    }
  }
  const fx = new Effects(stage.scene, graphics);
  // the blade of the slash is smeared by the motion blur, which takes its velocities from the ink's buffer
  stage.ink?.add([fx.blade]);
  const logos = await loadLogos(stage.scene);
  // the flying logo has its motion blur from the geometry buffer too (render/ink.ts); its lettering is inked already
  if (params.has('cam')) stage.override = params.get('cam')!.split(',').map(Number);
  director = new Director(SHOTS(graphics), { stage, sets, fx, logos, ...actors });
  addEventListener('resize', () => stage.engine.resize());
}

function start(): void {
  overlay.remove();
  hud.hidden = !params.has('hud');
  seek(START_S === null ? 0 : musicStartDemoMs + START_S * 1000);
  last = performance.now();
  stage.engine.runRenderLoop(frame);
  (window as unknown as { ninja3d: object }).ninja3d = { ready: true, seek: (s: number) => seek(musicStartDemoMs + s * 1000), clock, stage, get actors() { return director.base; }, get m() { return runner.m; } };
}

addEventListener('keydown', (event) => {
  if (event.key === 'f' || event.key === 'F') {
    if (document.fullscreenElement) void document.exitFullscreen();
    else void document.documentElement.requestFullscreen();
  }
  if (event.key === 'c' || event.key === 'C') {
    document.body.classList.toggle('compare');
    stage.engine.resize();
  }
  if (!runner) return;
  if (event.key === 'ArrowRight') seek(clock.now() + SEEK_STEP_MS);
  if (event.key === 'ArrowLeft') seek(clock.now() - SEEK_STEP_MS);
  if (event.key === ' ') {
    const now = clock.now();
    clock.frozen = !clock.frozen;
    if (clock.frozen) {
      clock.wallDemoMs = now;
      audio.pause();
    } else seek(now);
  }
});

try {
  await boot();
  if (params.has('compare')) document.body.classList.add('compare');
  if (params.has('autostart') || FREEZE) {
    start();
  } else {
    status.textContent = 'click to start';
    overlay.addEventListener('click', start, { once: true });
    overlay.addEventListener('keydown', (event) => {
      if (event.key === 'Enter' || event.key === ' ') start();
    }, { once: true });
  }
} catch (error) {
  status.textContent = `failed to load — ${(error as Error).message}`;
  console.error(error);
}
