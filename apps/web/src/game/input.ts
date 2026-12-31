export type Action =
  | 'jump' | 'attack' | 'second' | 'dash' | 'special' | 'use' | 'sword' | 'fly' | 'pause' | 'map'
  | 'camLeft' | 'camRight' | 'nearer' | 'farther' | 'behind';

/** Every action has a key for the left hand beside W A S D, and one for the right hand (J K L), for playing without the mouse */
const KEYS: Record<string, Action> = {
  Space: 'jump', KeyF: 'attack', KeyJ: 'attack', KeyR: 'second', KeyK: 'second', KeyQ: 'dash', KeyI: 'dash', KeyC: 'special', KeyL: 'special',
  KeyE: 'use', KeyO: 'use', KeyX: 'sword', KeyU: 'sword', KeyG: 'fly', KeyH: 'fly', KeyM: 'map', KeyP: 'pause', Escape: 'pause',
  ArrowLeft: 'camLeft', ArrowRight: 'camRight', ArrowUp: 'nearer', ArrowDown: 'farther', KeyV: 'behind',
};
/** The chase: to the side, over it, under it */
const TAPS: Record<string, string> = {
  KeyA: 'left', ArrowLeft: 'left', KeyD: 'right', ArrowRight: 'right', KeyW: 'up', ArrowUp: 'up', Space: 'up', KeyS: 'down', ArrowDown: 'down', KeyC: 'down', ControlLeft: 'down',
};
const PAD_TAPS: Record<number, string> = { 0: 'up', 1: 'down', 2: 'down', 12: 'up', 13: 'down', 14: 'left', 15: 'right' };
/** Buttons of an Xbox controller, as browsers number them (standard mapping): A B X Y, LB RB LT RT, View Menu, the sticks, the cross */
export const PAD: Record<number, Action> = {
  0: 'jump', 1: 'use', 2: 'attack', 3: 'sword', 4: 'fly', 5: 'dash', 6: 'second', 7: 'special', 8: 'map', 9: 'pause', 11: 'behind',
  12: 'nearer', 13: 'farther', 14: 'camLeft', 15: 'camRight',
};
const NAMES: Partial<Record<Action, [string, string]>> = { use: ['E', 'B'], sword: ['X', 'Y'], attack: ['F', 'X'], jump: ['Space', 'A'] };

/** Keyboard, mouse and game controller: what is held down, what was pressed since the last frame, how far the view was turned. */
export class Input {
  readonly held = new Set<Action>();
  private readonly fresh = new Set<Action>();
  private readonly loose = new Set<Action>();
  private readonly keys = new Set<string>();
  /** For the chase: up, down, left, right, each push once, in the order they came */
  readonly taps: string[] = [];
  private readonly tapped = new Set<string>();
  private readonly padHeld = new Set<Action>();
  /** Turned since the last frame, in radians */
  dx = 0;
  dy = 0;
  sensitivity = 1;
  invert = false;
  rumbles = true;
  /** The game is on: keys are its own */
  active = false;
  /** What was used last: the hints name its buttons */
  by: 'keys' | 'pad' = 'keys';
  private padX = 0;
  private padY = 0;
  private padRun = false;
  private menuHeld = '';
  private menuT = 0;
  onLockLost?: () => void;
  onPad?: (on: boolean) => void;

  constructor(readonly canvas: HTMLCanvasElement) {
    addEventListener('keydown', (e) => this.key(e, true));
    addEventListener('keyup', (e) => this.key(e, false));
    addEventListener('blur', () => this.clear());
    addEventListener('gamepadconnected', () => { this.by = 'pad'; this.onPad?.(true); });
    addEventListener('gamepaddisconnected', () => { if (!this.pad) { this.by = 'keys'; this.onPad?.(false); } });
    addEventListener('mousemove', (e) => {
      if (!this.active || document.pointerLockElement !== canvas) return;
      // (Chrome now and then hands out one wild jump of the mouse)
      if (Math.abs(e.movementX) > 400 || Math.abs(e.movementY) > 400) return;
      this.dx += e.movementX * 0.0022 * this.sensitivity;
      this.dy += e.movementY * 0.0022 * this.sensitivity * (this.invert ? -1 : 1);
    });
    // (the buttons of the mouse do nothing but take the pointer, so that the mouse can turn the camera)
    addEventListener('mousedown', (e) => {
      if (!this.active) return;
      if (document.pointerLockElement !== canvas) this.lock();
      e.preventDefault();
    });
    addEventListener('contextmenu', (e) => { if (this.active) e.preventDefault(); });
    document.addEventListener('pointerlockchange', () => {
      if (document.pointerLockElement !== canvas && this.active) this.onLockLost?.();
    });
  }

  lock(): void {
    // (refused by the browser for a second after Esc: the click after that takes it)
    if (this.by === 'pad') return;
    void Promise.resolve(this.canvas.requestPointerLock?.()).catch(() => undefined);
  }

  /** What to press for an action, on what is being used */
  name(a: Action): string {
    return NAMES[a]?.[this.by === 'pad' ? 1 : 0] ?? '';
  }

  tap(w: string): void {
    if (this.active && this.taps.length < 4) this.taps.push(w);
  }

  press(a: Action): void {
    if (!this.held.has(a)) this.fresh.add(a);
    this.held.add(a);
  }

  release(a: Action): void {
    if (this.held.has(a)) this.loose.add(a);
    this.held.delete(a);
  }

  /** Pressed since the last frame */
  pressed(a: Action): boolean {
    return this.fresh.has(a);
  }

  released(a: Action): boolean {
    return this.loose.has(a);
  }

  clear(): void {
    this.keys.clear();
    this.held.clear();
    this.fresh.clear();
    this.loose.clear();
    this.padX = this.padY = 0;
    this.taps.length = 0;
  }

  private key(e: KeyboardEvent, down: boolean): void {
    if (down) this.by = 'keys';
    if (!this.active || e.metaKey || (e.target instanceof HTMLElement && /INPUT|SELECT/.test(e.target.tagName))) return;
    const a = KEYS[e.code];
    if (down) {
      this.keys.add(e.code);
      if (a && !e.repeat) this.press(a);
      const w = TAPS[e.code];
      if (w && !e.repeat) this.tap(w);
    } else {
      this.keys.delete(e.code);
      if (a) this.release(a);
    }
    if (a || /^(Key[WASD]|Tab)/.test(e.code)) e.preventDefault();
  }

  /** Forward and to the right, -1..1; half pushed is half of it */
  get walk(): [number, number] {
    const k = (...n: string[]): number => (n.some((x) => this.keys.has(x)) ? 1 : 0);
    const f = k('KeyW') - k('KeyS') - this.padY;
    const s = k('KeyD') - k('KeyA') + this.padX;
    const l = Math.max(1, Math.hypot(f, s));
    return [f / l, s / l];
  }

  /** Shift, or the stick pushed right out */
  get run(): boolean {
    return this.keys.has('ShiftLeft') || this.keys.has('ShiftRight') || this.padRun;
  }

  /** A key by its code, for tests */
  hold(code: string, on: boolean): void {
    if (on) this.keys.add(code);
    else this.keys.delete(code);
  }

  get pad(): Gamepad | undefined {
    const all = [...(navigator.getGamepads?.() ?? [])].filter((g): g is Gamepad => !!g && g.connected);
    return all.find((g) => g.mapping === 'standard') ?? all.find((g) => g.buttons.length >= 12 && g.axes.length >= 4);
  }

  /** Shake the controller: the heavy motor, the light one (0..1), for so many milliseconds */
  rumble(heavy: number, light: number, ms: number): void {
    if (this.by !== 'pad' || !this.rumbles) return;
    const v = (this.pad as unknown as { vibrationActuator?: { playEffect?(t: string, o: object): Promise<unknown> } } | undefined)?.vibrationActuator;
    void v?.playEffect?.('dual-rumble', { duration: ms, strongMagnitude: heavy, weakMagnitude: light })?.catch(() => undefined);
  }

  /** A stick without the slack round its middle, as one piece: no axis sticks to its cross */
  private stick(x = 0, y = 0): [number, number] {
    const l = Math.hypot(x, y), dead = 0.17;
    if (l < dead) return [0, 0];
    const k = Math.min(1, (l - dead) / (0.95 - dead)) / l;
    return [x * k, y * k];
  }

  /** Read the controller; before the frame */
  poll(dt: number): void {
    const p = this.pad;
    this.padX = this.padY = 0;
    this.padRun = false;
    if (!p) return;
    [this.padX, this.padY] = this.stick(p.axes[0], p.axes[1]);
    this.padRun = Math.hypot(this.padX, this.padY) > 0.8;
    const [lx, ly] = this.stick(p.axes[2], p.axes[3]);
    this.dx += lx * (0.35 + 0.65 * Math.abs(lx)) * 2.9 * dt * this.sensitivity;
    this.dy += ly * (0.35 + 0.65 * Math.abs(ly)) * 1.9 * dt * this.sensitivity * (this.invert ? -1 : 1);
    if (this.padX || this.padY || lx || ly) this.by = 'pad';
    // (the stick: once for each time it is pushed out; it has to come back half the way before it counts again)
    const taps = new Set(Object.entries(PAD_TAPS).filter(([i]) => p.buttons[+i]?.pressed).map(([i, w]) => `${i}${w}`));
    for (const [w, d] of [['left', -this.padX], ['right', this.padX], ['up', -this.padY], ['down', this.padY]] as const) if (d > (this.tapped.has(`s${w}`) ? 0.3 : 0.6)) taps.add(`s${w}`);
    for (const t of taps) if (!this.tapped.has(t)) this.tap(t.replace(/^(\d+|s)/, ''));
    this.tapped.clear();
    for (const t of taps) this.tapped.add(t);
    const now = new Set<Action>();
    for (const [i, a] of Object.entries(PAD)) if (p.buttons[+i]?.pressed || (p.buttons[+i]?.value ?? 0) > 0.35) now.add(a);
    for (const a of now) if (!this.padHeld.has(a)) { this.by = 'pad'; this.padHeld.add(a); this.press(a); }
    for (const a of [...this.padHeld]) if (!now.has(a)) { this.padHeld.delete(a); this.release(a); }
  }

  /** The controller in the menus: a direction, 'ok', 'back' or 'start', LB and RB, or a trigger for the next floor (RT up, LT down), once for each push (a direction held goes on) */
  menu(dt: number): '' | 'up' | 'down' | 'left' | 'right' | 'ok' | 'back' | 'start' | 'before' | 'after' | 'floorUp' | 'floorDown' {
    const p = this.pad;
    const b = (i: number): boolean => !!p?.buttons[i]?.pressed;
    const [x, y] = this.stick(p?.axes[0], p?.axes[1]);
    const now = b(0) ? 'ok' : b(1) ? 'back' : b(9) ? 'start' : b(6) ? 'floorDown' : b(7) ? 'floorUp' : b(4) ? 'before' : b(5) ? 'after' : b(12) || y < -0.6 ? 'up' : b(13) || y > 0.6 ? 'down' : b(14) || x < -0.6 ? 'left' : b(15) || x > 0.6 ? 'right' : '';
    if (now) this.by = 'pad';
    this.menuT -= dt;
    if (now === this.menuHeld) {
      if (!now || this.menuT > 0 || /ok|back|start|before|after|floor/.test(now)) return '';
      this.menuT = 0.13;
      return now;
    }
    this.menuHeld = now;
    this.menuT = 0.38;
    return now;
  }

  /** What is held now has been dealt with: it does not count as pressed when the game goes on */
  settle(): void {
    this.padHeld.clear();
    const p = this.pad;
    for (const [i, a] of Object.entries(PAD)) if (p?.buttons[+i]?.pressed) this.padHeld.add(a);
    for (const i of Object.keys(PAD_TAPS)) if (p?.buttons[+i]?.pressed) this.tapped.add(`${i}${PAD_TAPS[+i]}`);
    this.menuHeld = p?.buttons[0]?.pressed ? 'ok' : p?.buttons[1]?.pressed ? 'back' : p?.buttons[9]?.pressed ? 'start' : '';
  }

  /** After the frame */
  next(): void {
    this.fresh.clear();
    this.loose.clear();
    this.dx = this.dy = 0;
  }
}
