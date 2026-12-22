// The scrubber: the whole demo, the monitor of 1996 and the 3D picture side by side (or one over the other),
// on one timeline from the first frame to the last line of the credits. Drag anywhere on the track to be at that
// moment in both; play at any speed, step tick by tick, jump scene by scene.
//
// The demo of 1996 is a generator and cannot be rewound, so a moment is reached by running it from the start.
// To make that quick in both directions the page keeps runners parked every CHECKPOINT_MS of demo time, filled
// in the background (a few milliseconds a frame); a seek takes the nearest parked runner at or before the moment
// and runs it on from there (at most CHECKPOINT_MS of demo, some tens of milliseconds).
//   /scrub/#t=78.2        start at 78.2 s after the first note (the URL follows the playhead when paused)
import timeline from '../../../../raw/timeline.json';
import { createRunner } from '../demo/demo.ts';
import { TICK_MS } from '../demo/machine.ts';
import type { Director } from '../director.ts';
import { Stage } from '../render/stage.ts';
import { Screen2D } from '../screen2d.ts';
import { asset } from '../shared/asset.ts';
import { fetchBytes, loadWorld } from '../world.ts';

type Runner = ReturnType<typeof createRunner>;
interface SceneSpan { scene: string; start: number; end: number; uses: { group: string }[] }

const CHECKPOINT_MS = 6000;
/** Background work for the parked runners, per frame */
const FILL_BUDGET_MS = 6;
/** The scenes that show the mutant (marked on the track) */
const MUTANT = /^(aANGRY|aSEQ3_CHASE|aSEQ4_CHASE|aSEQ5_MKID|aSEQ6_LEGS|aSEQ8|aSEQ13|aSEQ15|aSEQ17|aSEQ21_|gSEQ20_STAND|gSEQ21_HEAD|gSEQ22_LAYER1)/;

const $ = <T extends HTMLElement>(id: string): T => document.getElementById(id) as T;
const canvas = $<HTMLCanvasElement>('view');
const screen = new Screen2D($<HTMLCanvasElement>('screen'));
const clockEl = $('clock');
const sceneEl = $('scene');
const playBtn = $<HTMLButtonElement>('play');
const speedSel = $<HTMLSelectElement>('speed');
const soundBox = $<HTMLInputElement>('sound');
const layoutSel = $<HTMLSelectElement>('layout');
const mixIn = $<HTMLInputElement>('mix');
const track = $('track');
const headEl = $('head');
const hoverEl = $('hover');
const audio = new Audio();

const stage = new Stage(canvas);
let graphics: Uint8Array;
let director: Director;
let musicStart = 0;
/** Demo time (ms) of the first and the last moment on the track */
let t0 = 0;
let t1 = 0;
const spans = (timeline as { scenes: SceneSpan[] }).scenes.filter((s) => s.end > s.start);

/** Runners parked at i * CHECKPOINT_MS, and the one being filled */
class Runners {
  private readonly parked: (Runner | undefined)[] = [];
  private filling?: { r: Runner; i: number };
  cur!: Runner;
  /** Demo time the current runner has been run to */
  curT = 0;

  constructor(end: number) {
    this.cur = createRunner(graphics);
    this.cur.advanceTo(0);
    const n = Math.floor(end / CHECKPOINT_MS) + 1;
    for (let i = 0; i < n; i++) this.parked.push(undefined);
  }

  /** The machine at demo time `t` (ms) */
  at(t: number): Runner {
    if (t >= this.curT && t - this.curT <= CHECKPOINT_MS) {
      this.cur.advanceTo(t);
      this.curT = t;
      return this.cur;
    }
    // the nearest parked runner at or before t; or a new one from the start
    let i = Math.min(this.parked.length - 1, Math.floor(t / CHECKPOINT_MS));
    while (i >= 0 && !this.parked[i]) i--;
    // (the one running on from where the current one is, when that is nearer)
    if (t >= this.curT && (i < 0 || this.curT >= i * CHECKPOINT_MS)) {
      this.cur.advanceTo(t);
      this.curT = t;
      return this.cur;
    }
    const r = i >= 0 ? this.parked[i]! : createRunner(graphics);
    if (i >= 0) this.parked[i] = undefined;
    r.advanceTo(t);
    this.cur = r;
    this.curT = t;
    return r;
  }

  /** Fill the missing parked runners, nearest below the playhead first, for `budget` ms */
  fill(budget: number, near: number): void {
    const until = performance.now() + budget;
    while (performance.now() < until) {
      if (!this.filling) {
        const want = this.missing(near);
        if (want < 0) return;
        this.filling = { r: createRunner(graphics), i: want };
      }
      const f = this.filling;
      const goal = f.i * CHECKPOINT_MS;
      // in steps of a quarter second of demo, so that a frame's budget is kept
      const to = Math.min(goal, f.r.m.time + 250);
      f.r.advanceTo(to);
      if (to >= goal || f.r.m.time >= goal) {
        f.r.advanceTo(goal);
        this.parked[f.i] = f.r;
        this.filling = undefined;
      }
    }
  }

  private missing(near: number): number {
    const k = Math.min(this.parked.length - 1, Math.floor(near / CHECKPOINT_MS));
    for (let d = 0; d < this.parked.length; d++) {
      for (const i of [k - d, k + d + 1]) if (i >= 0 && i < this.parked.length && !this.parked[i] && i !== this.filling?.i) return i;
    }
    return -1;
  }

  get ready(): number {
    return this.parked.filter(Boolean).length / this.parked.length;
  }
}

let runners: Runners;
/** The playhead, demo ms */
let now = 0;
let playing = false;
let speed = 1;
/** Frames still to draw while paused (a seek settles in a few) */
let dirty = 3;
/** Pictures drawn since the last move with things still missing: a place never seen before compiles its materials first */
let unready = 0;
/** The next 3D picture is a jump: blends and fades finish at once */
let jumped = true;
let lastFrame = performance.now();

const rel = (t: number): number => (t - musicStart) / 1000;
const fmt = (t: number): string => {
  const s = rel(t);
  const a = Math.abs(s);
  return `${s < 0 ? '-' : ' '}${Math.floor(a / 60)}:${(a % 60).toFixed(2).padStart(5, '0')}`;
};

function seek(t: number): void {
  now = Math.max(t0, Math.min(t1, t));
  jumped = true;
  dirty = 3;
  if (playing) syncAudio(true);
}

function setPlaying(on: boolean): void {
  playing = on;
  playBtn.innerHTML = on ? '&#10074;&#10074;' : '&#9654;';
  if (on) syncAudio(true);
  else {
    audio.pause();
    dirty = 3;
    writeHash();
  }
}

/** Music along when playing at speed 1 (any other speed is silent, the timeline is the clock) */
function syncAudio(force = false): void {
  const want = playing && soundBox.checked && speed === 1 && now >= musicStart && Number.isFinite(audio.duration) && rel(now) < audio.duration;
  if (!want) {
    if (!audio.paused) audio.pause();
    return;
  }
  const off = rel(now);
  if (force || audio.paused || Math.abs(audio.currentTime - off) > 0.12) audio.currentTime = off;
  if (audio.paused) audio.play().catch(() => (soundBox.checked = false));
}

function writeHash(): void {
  history.replaceState(null, '', `#t=${rel(now).toFixed(2)}`);
}

function sceneAt(t: number): SceneSpan | undefined {
  const s = rel(t);
  return spans.find((x) => s >= x.start && s < x.end) ?? (s >= spans[spans.length - 1].end ? spans[spans.length - 1] : undefined);
}

function frame(): void {
  const wall = performance.now();
  const dt = Math.min(0.1, (wall - lastFrame) / 1000);
  lastFrame = wall;
  if (playing) {
    // with the music the music is the clock; else the wall clock at the chosen speed
    if (!audio.paused && soundBox.checked) now = musicStart + audio.currentTime * 1000;
    else now += dt * 1000 * speed;
    if (now >= t1) {
      now = t1;
      setPlaying(false);
    }
    syncAudio();
  }
  const fillFor = playing ? FILL_BUDGET_MS / 2 : FILL_BUDGET_MS;
  if (!playing && dirty <= 0) {
    runners.fill(FILL_BUDGET_MS * 2, now);
    return;
  }
  const r = runners.at(now);
  const m = r.m;
  const frac = Math.max(0, Math.min(1, (now - m.time) / TICK_MS));
  try {
    director.update(m, frac, jumped ? 1 : dt * speed);
  } catch (e) {
    console.error(e);
  }
  jumped = false;
  screen.present(m);
  // (paused, it stops drawing when the picture stands: not while walls are still being made ready, ten seconds at most)
  if (dirty > 1) dirty--;
  else if (unready < 600 && !stage.scene.isReady()) unready++;
  else {
    // (and once more after the last came in)
    dirty = unready > 0 ? 3 : 0;
    unready = 0;
  }
  clockEl.textContent = `${fmt(now)}  tick ${m.gTick}`;
  const sc = sceneAt(now);
  sceneEl.textContent = `${m.shown.scene}${sc && sc.scene !== m.shown.scene ? ` (${sc.scene})` : ''}`;
  headEl.style.left = `${((now - t0) / (t1 - t0)) * 100}%`;
  track.title = `parked runners: ${Math.round(runners.ready * 100)}%`;
  runners.fill(fillFor, now);
}

function buildTrack(): void {
  const box = $('scenes');
  for (const s of spans) {
    const a = musicStart + s.start * 1000;
    const b = musicStart + s.end * 1000;
    const el = document.createElement('div');
    el.style.left = `${((a - t0) / (t1 - t0)) * 100}%`;
    el.style.width = `${((b - a) / (t1 - t0)) * 100}%`;
    el.textContent = s.scene;
    el.title = `${s.scene}  ${s.start.toFixed(2)} … ${s.end.toFixed(2)} s\n${[...new Set(s.uses.map((u) => u.group))].join(' ')}`;
    if (s.uses.some((u) => MUTANT.test(u.group))) el.classList.add('mutant');
    box.append(el);
  }
  const timeOf = (ev: PointerEvent): number => {
    const r = track.getBoundingClientRect();
    return t0 + Math.max(0, Math.min(1, (ev.clientX - r.left) / r.width)) * (t1 - t0);
  };
  let dragging = false;
  let wasPlaying = false;
  track.addEventListener('pointerdown', (ev) => {
    dragging = true;
    wasPlaying = playing;
    if (playing) setPlaying(false);
    track.setPointerCapture(ev.pointerId);
    seek(timeOf(ev));
  });
  track.addEventListener('pointermove', (ev) => {
    const t = timeOf(ev);
    const r = track.getBoundingClientRect();
    hoverEl.style.left = `${ev.clientX - r.left}px`;
    hoverEl.textContent = `${fmt(t).trim()}  ${sceneAt(t)?.scene ?? ''}`;
    if (dragging) seek(t);
  });
  const up = (): void => {
    if (!dragging) return;
    dragging = false;
    if (wasPlaying) setPlaying(true);
    else writeHash();
  };
  track.addEventListener('pointerup', up);
  track.addEventListener('pointercancel', up);
}

function sceneJump(dir: 1 | -1): void {
  const s = rel(now);
  const starts = spans.map((x) => x.start);
  const next = dir > 0 ? starts.find((x) => x > s + 0.01) : [...starts].reverse().find((x) => x < s - 0.05);
  if (next !== undefined) seek(musicStart + next * 1000);
}

function setLayout(v: string): void {
  document.body.className = v;
  layoutSel.value = v;
  requestAnimationFrame(() => {
    stage.engine.resize();
    dirty = 3;
  });
}

addEventListener('keydown', (ev) => {
  if (!runners || (ev.target instanceof HTMLSelectElement)) return;
  const k = ev.key;
  const step = ev.shiftKey ? 5000 : 1000;
  if (k === ' ') setPlaying(!playing);
  else if (k === 'ArrowRight') seek(now + step);
  else if (k === 'ArrowLeft') seek(now - step);
  else if (k === '.') seek(runners.at(now).m.time + TICK_MS + 0.01);
  else if (k === ',') seek(now - TICK_MS);
  else if (k === ']') sceneJump(1);
  else if (k === '[') sceneJump(-1);
  else if (k === 'Home') seek(t0);
  else if (k === 'End') seek(t1);
  else if (k >= '1' && k <= '4') setLayout(['side', 'stack', 'over', 'wipe'][Number(k) - 1]);
  else if (k === 's' || k === 'S') {
    soundBox.checked = !soundBox.checked;
    syncAudio(true);
  } else return;
  if (!playing && k !== ' ') writeHash();
  ev.preventDefault();
});

playBtn.addEventListener('click', () => setPlaying(!playing));
speedSel.addEventListener('change', () => {
  speed = Number(speedSel.value);
  syncAudio(true);
  speedSel.blur();
});
soundBox.addEventListener('change', () => syncAudio(true));
layoutSel.addEventListener('change', () => {
  setLayout(layoutSel.value);
  layoutSel.blur();
});
mixIn.addEventListener('input', () => document.body.style.setProperty('--mix', mixIn.value));
addEventListener('resize', () => {
  stage.engine.resize();
  dirty = 3;
});

try {
  const music = fetchBytes(asset('original/music.ogg')).then((b) => {
    audio.src = URL.createObjectURL(new Blob([b], { type: 'audio/ogg' }));
  });
  const world = await loadWorld(stage);
  graphics = world.graphics;
  director = world.director;
  musicStart = world.musicStartDemoMs;
  t0 = 0;
  t1 = musicStart + spans[spans.length - 1].end * 1000;
  runners = new Runners(t1);
  buildTrack();
  await music.catch(() => undefined);
  const p = new URLSearchParams(location.hash.slice(1));
  seek(p.has('t') ? musicStart + Number(p.get('t')) * 1000 : musicStart);
  stage.engine.resize();
  stage.engine.runRenderLoop(frame);
  (window as unknown as { scrub: object }).scrub = {
    seek: (s: number) => seek(musicStart + s * 1000),
    get time() { return rel(now); },
    get ready() { return runners.ready; },
    stage,
    get actors() { return director.base; },
  };
} catch (e) {
  clockEl.textContent = `failed to load — ${(e as Error).message}`;
  console.error(e);
}
