// Boot: load the graphics file of 1996, the music and the 3D assets, then run the demo of 1996 unseen and
// draw each moment of it in 3D.
import { createRunner } from './demo/demo.ts';
import { TICK_MS } from './demo/machine.ts';
import type { Director } from './director.ts';
import { Stage } from './render/stage.ts';
import { Screen2D } from './screen2d.ts';
import { asset } from './shared/asset.ts';
import { StoryClock, Tune } from './music.ts';
import { fetchBytes, loadWorld } from './world.ts';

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

const tune = new Tune();
const story = new StoryClock(tune);
/** Demo time in ms: the story's own clock (music.ts), or a fixed moment when frozen. */
const clock = {
  frozen: FREEZE,
  now: (): number => story.time,
};

const stage = new Stage(canvas, LOW);
let graphics: Uint8Array;
let runner: ReturnType<typeof createRunner>;
let director: Director;
let musicStartDemoMs = 0;
let last = performance.now();

/** Scenes are deterministic, so seeking is replaying the demo from zero without showing it. */
function seek(timeMs: number): void {
  const target = Math.max(0, timeMs);
  runner = createRunner(graphics);
  runner.advanceTo(target);
  story.set(target);
  if (MOVING) {
    beforeAt = target - 1000 / 60;
    before = createRunner(graphics);
    before.advanceTo(beforeAt);
  }
}
let before: ReturnType<typeof createRunner> | undefined;
let beforeAt = 0;
let odd = false;
let musicError = '';

function frame(): void {
  const now = performance.now();
  if (!clock.frozen) story.tick(now);
  const dt = Math.min(0.1, (now - last) / 1000);
  last = now;
  odd = !odd;
  const r = MOVING && odd && before ? before : runner;
  const time = r === runner ? clock.now() : beforeAt;
  if (r === runner) runner.advanceTo(time);
  const m = r.m;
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
  const music = fetchBytes(asset('original/music.ogg')).then((b) => tune.load(b)).catch((e: Error) => {
    // (without its music the demo still runs)
    musicError = `music: ${e.message}`;
  });
  const world = await loadWorld(stage);
  graphics = world.graphics;
  musicStartDemoMs = world.musicStartDemoMs;
  story.musicStart = musicStartDemoMs;
  director = world.director;
  await music;
  if (params.has('cam')) stage.override = params.get('cam')!.split(',').map(Number);
  addEventListener('resize', () => stage.engine.resize());
}

function start(): void {
  overlay.remove();
  hud.hidden = !params.has('hud') && !musicError;
  if (musicError) hud.textContent = musicError;
  seek(START_S === null ? 0 : musicStartDemoMs + START_S * 1000);
  last = performance.now();
  stage.engine.runRenderLoop(frame);
  (window as unknown as { ninja3d: object }).ninja3d = { ready: true, story, tune, seek: (s: number) => seek(musicStartDemoMs + s * 1000), clock, stage, get actors() { return director.base; }, get m() { return runner.m; } };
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
    clock.frozen = !clock.frozen;
    story.pause();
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
