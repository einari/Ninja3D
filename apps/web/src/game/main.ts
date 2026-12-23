import { Color3, Mesh, MeshBuilder, StandardMaterial, Vector3 } from '@babylonjs/core';
import { Toon } from '../render/toon.ts';
import { Stage } from '../render/stage.ts';
import { keyRows, padDrawing } from './controls.ts';
import { Figure, Roster } from './figure.ts';
import { Game, LEVELS, type Hardness } from './game.ts';
import { Hud, TITLES } from './hud.ts';
import { Input } from './input.ts';
import type { Fighter } from './player.ts';
import { AFTER, NAME, Runner, STREETS, type Who } from './runner.ts';
import { MAGENTA_NIGHT, NightSky } from './sky.ts';
import { sound } from './sound.ts';

const $ = <T extends Element>(s: string): T => document.querySelector<T>(s)!;
const canvas = $<HTMLCanvasElement>('#view');
const menu = $<HTMLElement>('#menu');
const query = new URLSearchParams(location.search);

interface Settings { who: Who; level: string; hard: Hardness; music: number; sfx: number; mouse: number; invert: boolean; fov: number; low: boolean; done: string[]; best: Record<string, number>; fps: boolean; shake: boolean; rumble: boolean }
const DEFAULT: Settings = { who: 'ninja', level: 'alleys', hard: 'normal', music: 50, sfx: 80, mouse: 100, invert: false, fov: 64, low: false, done: [], best: {}, fps: false, shake: true, rumble: true };
const KEY = 'ninja2core.game';
let settings: Settings = { ...DEFAULT };
try { settings = { ...DEFAULT, ...(JSON.parse(localStorage.getItem(KEY) ?? '{}') as Partial<Settings>) }; } catch { /* (private window: nothing is kept) */ }
const keep = (): void => { try { localStorage.setItem(KEY, JSON.stringify(settings)); } catch { /* as above */ } };
if (/^(ninja|sean|mutant|kid)$/.test(query.get('who') ?? '')) settings.who = query.get('who') as Who;
const PLACES: readonly string[] = [...LEVELS, ...STREETS];
const street = (id: string): boolean => (STREETS as readonly string[]).includes(id);
if (PLACES.includes(query.get('level') ?? '')) settings.level = query.get('level')!;
if (!PLACES.includes(settings.level)) settings.level = LEVELS[0];

Toon.many = true;
const stage = new Stage(canvas, settings.low);
const roster = new Roster(stage.scene);
const input = new Input(canvas);
const hud = new Hud();
const game = new Game(stage, roster, input, hud);
const runner = new Runner(game);
type Mode = 'menu' | 'load' | 'play' | 'pause' | 'over';
let mode: Mode = 'load';

const applySettings = (): void => {
  sound.volume(settings.sfx / 100, settings.music / 100);
  input.sensitivity = settings.mouse / 100;
  input.invert = settings.invert;
  input.rumbles = settings.rumble;
  game.tremble = settings.shake ? 1 : 0;
  game.fov = (settings.fov * Math.PI) / 180;
  hud.showFps = settings.fps;
  // (a screen of twice the points a line is drawn with one and a half of them)
  stage.engine.setHardwareScalingLevel(settings.low ? 1.5 : 1 / Math.min(1.5, devicePixelRatio || 1));
};
applySettings();

// ---------------------------------------------------------------- the menu: all four in a circle on a roof before the night

const CAST: { id: Who; name: string; text: string; clip: string; glad: string; size: number }[] = [
  { id: 'ninja', name: 'The ninja', text: 'Long sword, wards off blows, jumps twice, shoots up into the air', clip: 'raise', glad: 'raise', size: 1.85 },
  { id: 'mutant', name: 'The mutant', text: 'Slow and strong: great fists, leaps at them, makes the ground jump', clip: 'stand', glad: 'laugh', size: 2.1 },
  { id: 'sean', name: 'Sean', text: 'Fast, throws his blade, calls a storm', clip: 'idle', glad: 'intro_pose', size: 1.75 },
  { id: 'kid', name: 'The kid', text: 'Does not fight. Runs, faster than anybody after him', clip: 'stand', glad: 'cheer', size: 1.45 },
];

class Hall {
  private readonly ground: Mesh;
  private readonly sky;
  private readonly cast: { fig: Figure; angle: number; glad: number; c: (typeof CAST)[number] }[];
  /** Where on the circle the camera is, how high, how far */
  private angle = 0;
  private tall = 1.8;
  private at: Who | null = null;
  private way = 0;

  constructor(figs: Record<Who, Figure>) {
    this.ground = MeshBuilder.CreateCylinder('hall', { diameter: 11, height: 0.4, tessellation: 8 }, stage.scene);
    this.ground.position.y = -0.2;
    const m = new StandardMaterial('hall', stage.scene);
    m.diffuseColor = Color3.FromHexString('#3c3560');
    m.specularColor = Color3.Black();
    this.ground.material = m;
    this.ground.receiveShadows = true;
    this.sky = new NightSky(stage.scene, stage.camera, MAGENTA_NIGHT);
    // (one after the other to the right, so that right on the stick goes to the right-hand neighbour)
    this.cast = CAST.map((c, i) => {
      const angle = (i * Math.PI) / 2, fig = figs[c.id];
      fig.place(new Vector3(Math.sin(angle) * 1.75, 0, Math.cos(angle) * 1.75), angle);
      stage.castShadows(fig.meshes);
      stage.lightPeople(fig.meshes);
      stage.ink?.add(fig.meshes);
      fig.armed(c.id === 'ninja').play(c.clip, { loop: true });
      return { fig, angle, glad: 0, c };
    });
    this.angle = this.cast.find((x) => x.c.id === settings.who)?.angle ?? 0;
    stage.ink?.add([this.ground]);
  }

  light(): void {
    for (const l of [stage.lamp2, stage.spot]) l.setEnabled(false);
    stage.look({ sky: '#3a1048', fog: 0.004, key: [-0.45, -0.75, -0.6], keyColor: '#ffd9f0', keyPower: 2.1, ambient: '#8a6ab8', ground: '#40204a', ambientPower: 0.8, rimPower: 0, fill: 0.35, castDark: 0.5, exposure: 1.1, bloom: 0.35, near: 0.05, far: 900 });
  }

  show(on: boolean): void {
    this.ground.setEnabled(on);
    this.sky.mesh.setEnabled(on);
    for (const x of this.cast) x.fig.show(on);
    if (on) this.light();
  }

  update(dt: number): void {
    const now = this.cast.find((x) => x.c.id === settings.who) ?? this.cast[0]!;
    if (this.at !== now.c.id) {
      // (whoever is chosen shows it)
      if (this.at) now.glad = now.c.glad === now.c.clip ? 0 : 2.1;
      this.at = now.c.id;
    }
    const d = Math.atan2(Math.sin(now.angle - this.angle), Math.cos(now.angle - this.angle));
    this.way += (d * 4.5 - this.way) * Math.min(1, dt * 7);
    this.angle += this.way * dt;
    this.tall += (now.c.size - this.tall) * Math.min(1, dt * 4);
    for (const x of this.cast) {
      x.glad -= dt;
      x.fig.play(x.glad > 0 ? x.c.glad : x.c.clip, { loop: true, blend: 0.2 });
      x.fig.update(dt);
    }
    // (the moon stands behind whoever looks at them: the light goes round with the camera)
    const s = Math.sin(this.angle), c = Math.cos(this.angle), h = this.tall, far = 2.6 + h * 1.75 + Math.min(1.4, Math.abs(d) * 0.9);
    stage.key.direction.set(-s * 0.75 + c * 0.42, -0.75, -c * 0.75 - s * 0.42).normalize();
    // (he stands above the lists of the menu)
    stage.shoot(new Vector3(s * (1.75 + far), h * 0.62 + 0.3, c * (1.75 + far)), new Vector3(s * 0.8, h * 0.36, c * 0.8), 0.66);
  }
}
let hall: Hall;

const button = (text: string, small: string, on: () => void, cls = ''): HTMLButtonElement => {
  const b = document.createElement('button');
  b.className = cls;
  b.textContent = text;
  if (small) { const s = document.createElement('small'); s.textContent = small; b.append(s); }
  b.onclick = () => { sound.resume(); sound.play('SelectBeep', { volume: 0.4 }); on(); };
  return b;
};
const box = (cls: string, ...kids: (Node | string)[]): HTMLElement => { const d = document.createElement('div'); d.className = cls; d.append(...kids); return d; };

/** The chase is what is chosen: the kid does nothing else */
const running = (): boolean => settings.who === 'kid' || street(settings.level);

function keys(): HTMLElement {
  const d = box('keys');
  for (const [a, b] of keyRows(settings.who, running())) { const x = document.createElement('b'), y = document.createElement('span'); x.textContent = a; y.textContent = b; d.append(x, y); }
  return d;
}

function pad(): HTMLElement {
  const d = box('padbox');
  d.innerHTML = padDrawing(settings.who, running());
  return d;
}

/** What does what: the controller, or the keyboard; the one in use first */
let tab: 'pad' | 'keys' | null = null;
function showControls(focus = false): void {
  const now = tab ?? input.by;
  menu.className = 'panel solid';
  const h = document.createElement('h2');
  h.textContent = 'Controls';
  const t = (id: 'pad' | 'keys', name: string): HTMLButtonElement => {
    const b = button(name, '', () => { tab = id; showControls(true); }, now === id ? 'on' : '');
    b.setAttribute('aria-pressed', String(now === id));
    return b;
  };
  const tabs = box('row', t('pad', 'Xbox controller'), t('keys', 'Keyboard'));
  const p = document.createElement('p');
  p.textContent = now === 'pad' ? (input.pad ? 'Controller connected.' : 'Connect it by cable or Bluetooth, then press any button on it.') : '';
  menu.replaceChildren(h, tabs, now === 'pad' ? pad() : keys(), p, button('Back', '', () => { tab = null; back(); }, 'go'));
  if (focus) tabs.querySelectorAll('button')[now === 'pad' ? 0 : 1]!.focus();
}
const back = (): void => (mode === 'pause' ? pause() : mode === 'over' ? showOver() : showMenu());

function options(): HTMLElement {
  const d = box('set');
  const range = (name: string, key: 'music' | 'sfx' | 'mouse' | 'fov', min: number, max: number): void => {
    const l = document.createElement('label'), i = document.createElement('input');
    Object.assign(i, { type: 'range', min: String(min), max: String(max), value: String(settings[key]), id: `o-${key}` });
    l.textContent = name; l.htmlFor = i.id;
    i.oninput = () => { settings[key] = +i.value; applySettings(); keep(); };
    d.append(l, i);
  };
  const check = (name: string, key: 'invert' | 'low' | 'fps' | 'shake' | 'rumble'): void => {
    const l = document.createElement('label'), i = document.createElement('input');
    i.type = 'checkbox'; i.checked = settings[key]; i.id = `o-${key}`; i.style.width = 'auto'; i.style.justifySelf = 'start';
    l.textContent = name; l.htmlFor = i.id;
    i.onchange = () => { settings[key] = i.checked; applySettings(); keep(); };
    d.append(l, i);
  };
  range('Music', 'music', 0, 100);
  range('Sounds', 'sfx', 0, 100);
  range('Speed of the mouse and stick', 'mouse', 20, 250);
  range('Field of view', 'fov', 50, 85);
  check('Up is down when turning the camera', 'invert');
  check('Camera trembles at hard blows', 'shake');
  check('Controller rumbles', 'rumble');
  check('Plain picture for slow machines (from the next start)', 'low');
  check('Show pictures a second', 'fps');
  return d;
}

function showMenu(): void {
  mode = 'menu';
  input.active = false;
  hud.show(false);
  hall.show(true);
  menu.hidden = false;
  menu.className = 'panel';
  if (running() && !street(settings.level)) { settings.level = STREETS[0]; keep(); }
  const h = document.createElement('h1');
  h.innerHTML = 'NINJA 2 <em>× CORE</em>';
  const now = CAST.find((c) => c.id === settings.who)!;
  const four = CAST.map((c) => {
    const b = button(c.name.replace(/^The /, '').replace(/^./, (x) => x.toUpperCase()), '', () => choose(c.id), c.id === now.id ? 'on' : '');
    b.dataset.who = c.id;
    b.setAttribute('aria-pressed', String(c.id === now.id));
    return b;
  });
  const name = document.createElement('strong'), says = document.createElement('p');
  name.textContent = now.name;
  says.textContent = now.text;
  const pads = input.by === 'pad' ? ['LB', 'RB'] : ['', ''];
  const tag = (t: string): HTMLElement => { const x = document.createElement('span'); x.textContent = t; return x; };
  const level = (id: string): HTMLButtonElement => {
    const t = TITLES[id]!, run = street(id), best = settings.best[`${id}:${settings.who}`];
    const b = button((settings.done.includes(id) ? '✓ ' : '') + t.title, run ? `${NAME[AFTER[settings.who]]} is after you.${best ? ` Best: ${best}` : ''}` : t.about, () => { settings.level = id; keep(); showMenu(); }, settings.level === id ? 'on' : '');
    b.setAttribute('aria-pressed', String(settings.level === id));
    if (!run && settings.who === 'kid') { b.disabled = true; b.querySelector('small')!.textContent = 'The kid does not fight.'; }
    return b;
  };
  const hard = box('row');
  for (const [id, name] of [['easy', 'Easy'], ['normal', 'Normal'], ['hard', 'Hard']] as const) {
    const b = button(name, '', () => { settings.hard = id; keep(); showMenu(); }, settings.hard === id ? 'on' : '');
    b.setAttribute('aria-pressed', String(settings.hard === id));
    hard.append(b);
  }
  const go = button(running() ? 'RUN' : 'PLAY', '', () => void begin(settings.level), 'go');
  const demo = document.createElement('a');
  demo.className = 'b'; demo.href = '../'; demo.textContent = 'To the demo';
  const bottom = box('', box('row levels', ...PLACES.map(level)), box('row', go, hard, button('Controls', '', () => showControls()), button('Settings', '', showOptions), demo));
  bottom.style.cssText = 'display:grid;gap:14px';
  menu.replaceChildren(h, box('pick', name, says, box('four', tag(pads[0]!), ...four, tag(pads[1]!))), bottom);
}

/** Somebody else steps forward: the camera goes round to him */
function choose(id: Who): void {
  if (id === settings.who) return;
  settings.who = id;
  if (id === 'kid' && !street(settings.level)) settings.level = STREETS[0];
  keep();
  showMenu();
}
const beside = (d: number): void => { choose(CAST[(CAST.findIndex((c) => c.id === settings.who) + d + CAST.length) % CAST.length]!.id); sound.play('SelectBeep', { volume: 0.3 }); };

function showOptions(): void {
  menu.className = 'panel solid';
  const h = document.createElement('h2');
  h.textContent = 'Settings';
  menu.replaceChildren(h, options(), button('Back', '', back, 'go'));
}

function loading(k: number, what: string): void {
  menu.hidden = false;
  menu.className = 'panel solid';
  const h = document.createElement('h2');
  h.textContent = TITLES[settings.level]?.title ?? '';
  const b = box('bar load', document.createElement('i'));
  b.querySelector('i')!.style.transform = `scaleX(${k})`;
  const p = document.createElement('p');
  p.textContent = what === 'ready' ? '' : `Setting up ${what}`;
  menu.replaceChildren(h, b, p, input.by === 'pad' ? pad() : keys());
}

async function begin(level: string): Promise<void> {
  settings.level = level;
  keep();
  mode = 'load';
  sound.resume();
  if (!street(level)) input.lock();
  hall.show(false);
  hud.show(false);
  loading(0, 'the place');
  await new Promise((r) => setTimeout(r, 30));
  try {
    if (street(level)) await runner.load(level, settings.who, settings.hard, loading);
    else { runner.clear(); await game.load(level, settings.who as Fighter, settings.hard, loading); }
  } catch (e) {
    console.error(e);
    loading(0, 'the place failed: is assets/levels there? Reload the page to try again');
    return;
  }
  hud.running(runner.on);
  void sound.music((runner.on ? runner.place : game.place).info.music);
  resume();
  game.say(runner.on ? `RUN! ${NAME[runner.by]!.toUpperCase()} IS COMING` : TITLES[level]!.title.toUpperCase(), true);
}

function resume(): void {
  mode = 'play';
  menu.hidden = true;
  hud.show(true);
  input.clear();
  input.settle();
  input.active = true;
  canvas.focus();
  if (!navigator.webdriver && !runner.on) input.lock();
  sound.duck(false);
}

function pause(): void {
  mode = 'pause';
  input.active = false;
  input.clear();
  input.settle();
  sound.duck(true);
  if (document.pointerLockElement) document.exitPointerLock();
  menu.hidden = false;
  menu.className = 'panel solid';
  const h = document.createElement('h2');
  h.textContent = 'Paused';
  menu.replaceChildren(h, box('row col', button('Go on', '', resume, 'go'), button('Controls', '', () => showControls()), button('Start this level again', '', () => void begin(settings.level)), button('Settings', '', showOptions), button('Leave the level', '', leave)));
}

/** Caught: what it came to, and once more */
function showOver(): void {
  mode = 'over';
  input.active = false;
  input.clear();
  input.settle();
  const id = `${runner.place.info.id}:${runner.who}`, was = settings.best[id] ?? 0, best = Math.max(was, runner.score);
  settings.best[id] = best;
  keep();
  sound.duck(true);
  menu.hidden = false;
  menu.className = 'panel solid';
  const h = document.createElement('h2');
  h.textContent = runner.score > was && was ? 'Farther than ever' : `${NAME[runner.by]} got you`;
  const t = document.createElement('table');
  t.className = 'sum';
  for (const [a, b] of [['Points', runner.score], ['Metres', Math.floor(runner.x)], ['Discs', runner.discs], ['Shaken off', runner.stage - 1], ['Best', best]] as const) { const r = t.insertRow(); r.insertCell().textContent = a; r.insertCell().textContent = String(b); }
  menu.replaceChildren(h, t, box('row col', button('Run again', '', () => { runner.reset(); hud.blink(); resume(); game.say('RUN!', true); }, 'go'), button('Controls', '', () => showControls()), button('Somebody else, another street', '', leave)));
}
runner.onOver = () => { if (mode === 'play') showOver(); };

function leave(): void {
  game.clear();
  runner.clear();
  hud.running(false);
  void sound.music('title');
  sound.duck(false);
  showMenu();
}

// ---------------------------------------------------------------- the menus by controller or arrow keys

const stops = (): HTMLElement[] => [...menu.querySelectorAll<HTMLElement>('button:not(:disabled), a.b, input')];
function steer(way: string): void {
  const all = stops(), at = document.activeElement as HTMLElement | null, i = at ? all.indexOf(at) : -1;
  if (way === 'before' || way === 'after') { if (mode === 'menu' && menu.querySelector('.four')) { const f = at?.dataset.who, k = i; beside(way === 'after' ? 1 : -1); (f ? menu.querySelector<HTMLElement>('.four .on') : k >= 0 ? menu.querySelector<HTMLElement>('.go') : null)?.focus(); } return; }
  // (along the four of them each step is a choice, and after the last comes the first)
  if (at?.dataset.who && (way === 'left' || way === 'right')) { beside(way === 'right' ? 1 : -1); menu.querySelector<HTMLElement>('.four .on')?.focus(); return; }
  if (way === 'back') {
    if (mode === 'over') { if (all.some((x) => x.textContent === 'Back')) { tab = null; showOver(); } else leave(); return; } if (menu.querySelector('h1')) return; tab = null; sound.play('CancelBeep', { volume: 0.4 }); if (mode === 'pause' && !all.some((x) => x.textContent === 'Back')) resume(); else back(); return; }
  if (way === 'start') { if (mode === 'pause') resume(); else menu.querySelector<HTMLElement>('.go')?.click(); return; }
  if (i < 0) { (menu.querySelector<HTMLElement>('.go') ?? all[0])?.focus(); if (way === 'ok') (document.activeElement as HTMLElement).click(); return; }
  if (way === 'ok') {
    at!.click();
    // (the menu has been built anew: the same place in it again)
    if (!document.activeElement || document.activeElement === document.body) (menu.querySelector('h1') ? stops()[i] : menu.querySelector<HTMLElement>('.go'))?.focus();
    return;
  }
  if (at instanceof HTMLInputElement && at.type === 'range' && (way === 'left' || way === 'right')) {
    at.value = String(+at.value + (way === 'right' ? 5 : -5));
    at.dispatchEvent(new Event('input'));
    return;
  }
  // the nearest that way
  const a = at!.getBoundingClientRect(), ax = a.left + a.width / 2, ay = a.top + a.height / 2;
  let best: HTMLElement | null = null, near = 1e9;
  for (const e of all) {
    if (e === at) continue;
    const b = e.getBoundingClientRect(), dx = b.left + b.width / 2 - ax, dy = b.top + b.height / 2 - ay;
    const [on, off] = way === 'left' ? [-dx, dy] : way === 'right' ? [dx, dy] : way === 'up' ? [-dy, dx] : [dy, dx];
    const gap = Math.max(0, Math.abs(off) - (way === 'left' || way === 'right' ? 10 : (a.width + b.width) / 2));
    if (on < 6 || ((way === 'left' || way === 'right') && gap > (a.height + b.height) / 2)) continue;
    const d = on + gap * 2 + Math.abs(off) * 0.2;
    if (d < near) { near = d; best = e; }
  }
  // (from above or below one comes to whoever is chosen)
  if (best?.dataset.who && !at!.dataset.who) best = menu.querySelector<HTMLElement>('.four .on');
  if (best) { best.focus(); best.scrollIntoView({ block: 'nearest' }); sound.play('SelectBeep', { volume: 0.15 }); }
}
addEventListener('keydown', (e) => {
  if (mode !== 'menu' && mode !== 'pause' && mode !== 'over') return;
  const w = { ArrowLeft: 'left', ArrowRight: 'right', ArrowUp: 'up', ArrowDown: 'down' }[e.code];
  if (!w || (e.target instanceof HTMLInputElement && e.target.type === 'range' && /left|right/.test(w))) return;
  e.preventDefault();
  steer(w);
});
input.onPad = (on) => {
  if (mode === 'play') { game.say(on ? 'CONTROLLER CONNECTED' : 'CONTROLLER GONE'); if (!on) pause(); }
  else if (menu.querySelector('.padbox') && mode !== 'load') showControls();
};

input.onLockLost = () => { if (mode === 'play' && input.by !== 'pad') pause(); };
game.onDead = () => {
  hud.say('YOU ARE BEATEN', true);
  setTimeout(() => { if (mode !== 'play' || !game.over) return; hud.blink(); game.again(); }, 2600);
};
game.onDone = () => {
  const id = game.place.info.id;
  if (!settings.done.includes(id)) settings.done.push(id);
  settings.best[id] = Math.max(settings.best[id] ?? 0, game.score);
  keep();
  setTimeout(() => hud.say('THE LEVEL IS WON', true), 3400);
};
game.onGate = (to) => void begin(to);

let last = performance.now();
let held = false;
stage.engine.runRenderLoop(() => {
  const now = performance.now();
  const dt = Math.min(0.1, (now - last) / 1000);
  last = now;
  if (held) return;
  if (mode === 'menu') hall.update(dt);
  if (mode === 'menu' || mode === 'pause' || mode === 'over') { const w = input.menu(dt); if (w) { steer(w); if (input.by === 'pad' && !menu.hidden && (!document.activeElement || !menu.contains(document.activeElement))) menu.querySelector<HTMLElement>('.go')?.focus(); } }
  if (mode === 'play') {
    input.poll(dt);
    if (input.pressed('pause')) pause();
    if (input.pressed('map')) hud.big = !hud.big;
    if (runner.on) { runner.step(dt); hud.chase(runner, dt); } else game.step(dt);
    input.next();
  }
  if (mode !== 'load') stage.present();
});
// a click beside the chosen one: whoever stands there
menu.addEventListener('click', (e) => { if (mode === 'menu' && (e.target === menu || (e.target as HTMLElement).classList.contains('pick'))) beside(e.clientX > innerWidth / 2 ? 1 : -1); });
addEventListener('resize', () => stage.engine.resize());
addEventListener('keydown', (e) => { if (mode === 'pause' && e.code === 'Escape' && !e.repeat) e.preventDefault(); });

await sound.init();
const figs = await Promise.all(CAST.map(async (c) => [c.id, new Figure(await roster.load(c.id), `hall:${c.id}`)] as const));
hall = new Hall(Object.fromEntries(figs) as Record<Who, Figure>);
void sound.preload(['SelectBeep', 'CancelBeep', 'Wood_Impact', 'Metal_Impact1', 'Metal_Impact2', 'Wheel_Bounce', 'Porch_Break', 'General_Crash', 'SwooshOut', 'Intro_Jump', 'Pal_SeanHuh', 'Sean_DieLand', 'Sean_Crouch', 'Pal_DoorClose', 'Pal_Foot1', 'Pal_Foot2', 'Pal_Foot3', 'Pal_Foot4', 'Manolo_Land', 'Scotty_DeathLand', 'Willy_DeathLand', 'Fatzy_Land', 'Weapon_Flair', 'Weapon_Hit', 'Weapon_Impact', 'Pickup_Health', 'Pal_Explode', 'Sean_Jump', 'Intro_Slash', ...'abcd'.split('').map((c) => `Sean_Jog_${c}`), 'Sean_Throw1', 'Sean_Throw2', 'Sean_Throw3', 'Manolo_Damage', 'Manolo_Death', 'Manolo_Uppercut', 'Scotty_SwingHit', 'Fatzy_Fly', 'Willy_Throw']);

/** For tests: one step of the game with nothing drawn */
const run = (seconds: number, each?: () => void): void => { for (let t = 0; t < seconds; t += 1 / 60) { each?.(); if (runner.on) { runner.step(1 / 60); hud.chase(runner, 1 / 60); } else game.step(1 / 60); input.next(); stage.scene.animate(); } };
Object.assign(window, { game, runner, stage, roster, input, settings, hud, run, hold: (on: boolean) => (held = on) });
if (query.has('play')) await begin(settings.who === 'kid' && !street(settings.level) ? STREETS[0] : settings.level);
else showMenu();
Object.assign(window, { ready: true });
