// The "PC": the globals of the shipped NINJA2.EXE, plus its timer interrupt.
// No DOM in here, so the whole demo also runs under node.
//
// Ported from the 2D port (demoports/Ninja_2_by_Melon_and_Scoop/src/machine.js), which took its timing from the
// executable, not from the earlier source revision. MIDAS calls an interrupt routine once per vertical retrace.
// That routine advances the current animation, three ramps and a scene clock. Scene loops only draw what those
// counters say.
//
// New in the 3D remake: the machine also keeps a *display list*. Every drawing routine notes which picture it
// drew, where, and how; `show()` freezes that list as the frame the monitor shows. The 3D renderer reads the
// list instead of the pixels. See docs/the-demo-underneath.md.

/**
 * Ticks per second: the refresh rate of the tweaked 320x256 mode.
 * Measured on the reference capture of the original (youtube W_krY1akm3s) against its own soundtrack.
 * The VGA registers say 25.175 MHz / (800 dots x 546 lines) = 57.64 Hz; the capture runs 1% under that.
 */
export const TICK_HZ = 57.1;
export const TICK_MS = 1000 / TICK_HZ;

export const XSIZE = 320;
export const YSIZE = 256;
export const SCREEN_BYTES = XSIZE * YSIZE;

const LAYER_BYTES = 400000;

/** C `float`: every store rounds to 32 bits, exactly like the original. */
export const f32 = Math.fround;
/** C `(int)` cast of a float. */
export const int = Math.trunc;

export interface Ramp { on: number; inc: number; val: number; lim: number }

/** What a buffer holds: the picture last unpacked into it, and the colour bank it went to. */
export interface Held { pic: number; bank: number }

/** One drawing operation, as the 3D side sees it. */
export interface Draw {
  /** `copy`: opaque, `layer`: colour 0 transparent, `fog`: added, `sprite`, `zoom`, `blur`: averaged with the last frame. */
  op: 'copy' | 'layer' | 'fog' | 'sprite' | 'zoom' | 'blur';
  /** Picture index into file_offsets, -1 if the buffer held no known picture. */
  pic: number;
  /** Colour bank the picture was unpacked to (0, 64, 128, 192). */
  bank: number;
  /** Where the 320x256 window starts inside the picture (layers), or where the picture lands on screen (sprites). */
  x: number;
  y: number;
  /** Width of the source picture in pixels. */
  w: number;
  /** BitmapZoom only: the scaled size and the screen position. */
  zoom?: { sx: number; sy: number; w: number; h: number; ox: number; oy: number };
}

/** The palette as the scenes set it, per bank of 64: which picture's colours, with which fade. */
export interface BankState { pic: number; fade: number }

export interface Frame {
  /** Demo time in ms when this frame was shown. */
  time: number;
  /** Ticks since the music started (gTick), at the moment of the show. */
  tick: number;
  draws: Draw[];
  banks: BankState[];
  /** Name of the scene routine that showed it. */
  scene: string;
  /** Ticks since the scene showed its first frame. */
  since: number;
}

export interface Machine {
  width: number;
  height: number;
  /** Work buffer the scenes draw into. */
  screen: Uint8Array;
  /** What the monitor shows: the last buffer ShowScreen() copied to the VGA. */
  front: Uint8Array;
  /** VGA DAC, 256 x RGB, 6 bits per component. */
  palette: Uint8Array;
  pGraphics: Uint8Array;
  pLayer1: Uint8Array;
  pLayer2: Uint8Array;
  pLayer3: Uint8Array;
  pVspace: Uint8Array;

  // Interrupt state. Names follow what the routine does; the executable has no symbols.
  gTick: number;
  lastTick: number;
  /** Current animation: frame index, done flag, and its setup. */
  aFrame: number;
  aDone: number;
  aCount: number;
  aSub: number;
  aTicksPer: number;
  aTotal: number;
  aWrap: number;
  /** Three ramps that climb by `inc` per tick until they reach `lim`. */
  ramps: Ramp[];
  /** Scene clock: climbs by clockInc per tick, forever. */
  clock: number;
  clockInc: number;

  /** Demo time in ms, maintained by the runner. */
  time: number;
  /** Demo time at which the music starts. Null until reached. */
  musicStartMs: number | null;
  /** Demo time at which the credits begin. Null until reached. */
  creditsStartMs: number | null;

  // --- the display list (new in 3D)
  /** Draws since the last show. */
  drawing: Draw[];
  /** The palette, per bank of 64 colours. */
  banks: BankState[];
  /** The frame the monitor shows now. */
  shown: Frame;
  /** Scene routine now running; set by the scene itself. */
  scene: string;
  /** gTick when the running scene showed its first frame. */
  sceneTick: number;
  /** Called with every frame that is shown. */
  onShow: ((frame: Frame) => void) | null;
  /** Credits: the planar 640x480 mode, with the picture pages shown and the text fade. */
  /** The credits' page and text level, and the time (ms) they began */
  credits: { page: number; text: number; start: number } | null;
}

export function createMachine(pGraphics: Uint8Array): Machine {
  const banks = [0, 1, 2, 3].map(() => ({ pic: -1, fade: -64 }));
  return {
    width: XSIZE,
    height: YSIZE,
    screen: new Uint8Array(SCREEN_BYTES),
    front: new Uint8Array(SCREEN_BYTES),
    palette: new Uint8Array(256 * 3),
    pGraphics,
    pLayer1: new Uint8Array(LAYER_BYTES),
    pLayer2: new Uint8Array(LAYER_BYTES),
    pLayer3: new Uint8Array(LAYER_BYTES),
    pVspace: new Uint8Array(LAYER_BYTES),

    gTick: 0,
    lastTick: 0,
    aFrame: 0,
    aDone: 0,
    aCount: 0,
    aSub: 0,
    aTicksPer: 0,
    aTotal: 0,
    aWrap: 0,
    ramps: [0, 1, 2].map(() => ({ on: 0, inc: 0, val: 0, lim: 0 })),
    clock: 0,
    clockInc: 0,

    time: 0,
    musicStartMs: null,
    creditsStartMs: null,

    drawing: [],
    banks,
    shown: { time: 0, tick: 0, draws: [], banks: banks.map((b) => ({ ...b })), scene: 'boot', since: 0 },
    scene: 'boot',
    sceneTick: 0,
    onShow: null,
    credits: null,
  };
}

/** The interrupt routine at file offset 0xE000. */
function timerInterrupt(m: Machine): void {
  m.gTick++;
  if (!m.aDone) {
    m.aSub++;
    if (m.aSub >= m.aTicksPer) {
      m.aSub = 0;
      m.aFrame++;
      m.aCount++;
      if (m.aCount >= m.aTotal) {
        m.aDone = 1;
        m.aFrame = m.aTotal - 1;
      } else if (m.aFrame >= m.aWrap) {
        m.aFrame = 0;
      }
    }
  }
  for (const ramp of m.ramps) {
    if (ramp.on) {
      ramp.val = f32(ramp.val + ramp.inc);
      if (!(ramp.val < ramp.lim)) {
        ramp.on = 0;
      }
    }
  }
  m.clock = f32(m.clock + m.clockInc);
}

/** Start an animation: `wrap` frames in the loop, `ticksPer` ticks each, done after `total` frame changes. */
export function startAnim(m: Machine, wrap: number, ticksPer: number, total: number): void {
  m.aWrap = wrap;
  m.aTicksPer = ticksPer;
  m.aTotal = total;
  m.aFrame = 0;
  m.aCount = 0;
  m.aSub = 0;
  m.aDone = 0;
}

export function stopAnim(m: Machine): void {
  m.aFrame = 0;
  m.aCount = 0;
  m.aDone = 1;
}

/** Start ramp `index` from 0: +1/period per tick, stops at `lim`. */
export function startRamp(m: Machine, index: number, period: number, lim: number): void {
  const ramp = m.ramps[index];
  ramp.inc = f32(1 / f32(period));
  ramp.val = 0;
  ramp.on = 1;
  ramp.lim = lim;
}

/** Restart the scene clock: +1/period per tick. */
export function startClock(m: Machine, period: number): void {
  m.clock = 0;
  m.clockInc = f32(1 / f32(period));
}

/** Ticks since the previous call. */
export function ticksElapsed(m: Machine): number {
  const elapsed = m.gTick - m.lastTick;
  m.lastTick = m.gTick;
  return elapsed;
}

/** One step of the demo: the generator yields how many ms of demo time it consumed. */
export type Steps = Generator<number, void, void>;

/** VerticalBlank(): wait for the next retrace. The timer interrupt fires there. */
export function* retrace(m: Machine): Steps {
  yield TICK_MS;
  timerInterrupt(m);
}

/** Freeze the display list: what is drawn now is what the 3D side shows. */
export function present(m: Machine): void {
  if (m.scene !== m.shown.scene) {
    m.sceneTick = m.gTick;
  }
  m.shown = { time: m.time, tick: m.gTick, draws: m.drawing, banks: m.banks.map((b) => ({ ...b })), scene: m.scene, since: m.gTick - m.sceneTick };
  m.drawing = [];
  m.onShow?.(m.shown);
}

/** ShowScreen(1): show the work buffer, then wait for the retrace. */
export function* show(m: Machine): Steps {
  m.front.set(m.screen);
  present(m);
  yield* retrace(m);
}

export function* retraces(m: Machine, count: number): Steps {
  for (let i = 0; i < count; i++) {
    yield* retrace(m);
  }
}

/** Busy-wait `ticks` ticks the way the executable does: a one-tick-per-frame animation of that length. */
export function* waitTicks(m: Machine, ticks: number): Steps {
  startAnim(m, ticks, 1, ticks);
  while (!m.aDone) {
    yield* retrace(m);
  }
}

export function ResetPalette(m: Machine): void {
  m.palette.fill(0);
  for (const bank of m.banks) {
    bank.fade = -64;
  }
}

export function SetCol(m: Machine, index: number, r: number, g: number, b: number): void {
  m.palette[index * 3] = r;
  m.palette[index * 3 + 1] = g;
  m.palette[index * 3 + 2] = b;
}

/** Wipe the work buffer and show it. */
export function* ClearScreen(m: Machine): Steps {
  m.screen.fill(0);
  m.drawing = [];
  yield* show(m);
}

/** How almost every scene begins: VerticalBlank, ResetPalette, ClearScreen. */
export function* cutToBlack(m: Machine): Steps {
  yield* retrace(m);
  ResetPalette(m);
  yield* ClearScreen(m);
}

/** What each buffer holds, keyed by the buffer itself. Written by DepackILBM. */
export const held = new WeakMap<Uint8Array, Held>();

/** Screens saved into a buffer as raw pixels (the city's last frame, behind the chase), with the draws that made them. */
export const kept = new WeakMap<Uint8Array, Draw[]>();

/** The work buffer was copied into `buffer`: remember what was drawn on it, and start a new list. */
export function keep(m: Machine, buffer: Uint8Array): void {
  kept.set(buffer, m.drawing);
  held.delete(buffer);
  m.drawing = [];
}

/** A raw buffer was copied to the screen: replay the draws it was made of. */
export function recall(m: Machine, buffer: Uint8Array): void {
  m.drawing.push(...(kept.get(buffer) ?? []));
}

/** Note a draw from `buffer` in the display list. */
export function note(m: Machine, op: Draw['op'], buffer: Uint8Array, x: number, y: number, w: number,
  zoom?: Draw['zoom']): void {
  const what = held.get(buffer);
  m.drawing.push({ op, pic: what?.pic ?? -1, bank: what?.bank ?? 0, x, y, w, zoom });
}
