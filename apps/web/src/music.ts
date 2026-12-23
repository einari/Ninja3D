// The tune, and the clock the demo is told by.
//
// The tune is decoded whole when the page loads and played as one sound (Web Audio). It used to be streamed by an
// <audio> element whose position was the demo's clock, and the element cannot be trusted with that: Safari takes
// the length of this Ogg (Opus, 191.8 s) for 175.8 s and ends there - in the credits, on the fading page
// "Einar Ingebrigtsen" - with the story hanging, then leaping past "Kim M. Jensen" to the last page.
//
// So the story has its own clock, and the music follows it: whatever the sound does (stalls, ends early, is taken
// away by another device), and however long the page stood still, the story goes on from where it was.

/** The tune as one decoded sound that can be started anywhere. */
export class Tune {
  private readonly ctx = new AudioContext();
  private buffer?: AudioBuffer;
  private source?: AudioBufferSourceNode;
  private startedAt = 0;
  private offset = 0;

  async load(bytes: ArrayBuffer): Promise<void> {
    this.buffer = await this.ctx.decodeAudioData(bytes);
  }

  /** Seconds */
  get duration(): number {
    return this.buffer?.duration ?? 0;
  }

  get playing(): boolean {
    return this.source !== undefined;
  }

  /** The second of the tune now heard; undefined when none is (stopped, ended, or not allowed to sound yet) */
  get time(): number | undefined {
    if (!this.source || this.ctx.state !== 'running') return undefined;
    // (what is heard is what was handed out a moment ago)
    return this.offset + this.ctx.currentTime - this.startedAt - (this.ctx.outputLatency || 0);
  }

  /** Play from `at` seconds. Past the end there is nothing: the tune is played once. */
  play(at: number): void {
    this.stop();
    // (a browser lets it sound once the page has been clicked; until then the story runs silent)
    if (this.ctx.state !== 'running') void this.ctx.resume().catch(() => undefined);
    if (!this.buffer || at < 0 || at >= this.buffer.duration) return;
    const source = this.ctx.createBufferSource();
    source.buffer = this.buffer;
    source.connect(this.ctx.destination);
    source.onended = () => {
      if (this.source === source) this.source = undefined;
    };
    source.start(0, at);
    this.source = source;
    this.startedAt = this.ctx.currentTime;
    this.offset = at;
  }

  stop(): void {
    const s = this.source;
    this.source = undefined;
    s?.stop();
    s?.disconnect();
  }
}

/** A frame longer than this is the page having stood still (hidden, or busy): that time is not told (ms) */
const STOOD_STILL = 400;
/** Music further from the story than this is put back in step (s); what is less is made up unnoticeably */
const OUT_OF_STEP = 0.12;
/** ... at most this often (ms): a sound that will not keep time must not stutter */
const RETRY = 1500;

/** The story's clock, in demo ms. Call `tick` once a frame while it runs. */
export class StoryClock {
  time = 0;
  private last?: number;
  private tried = -Infinity;

  /** Demo time (ms) of the first note, once known */
  musicStart: number | null = null;
  private readonly tune: Pick<Tune, 'duration' | 'playing' | 'time' | 'play' | 'stop'>;

  constructor(tune: StoryClock['tune']) {
    this.tune = tune;
  }

  /** Go to a moment. The music falls in with the next `tick`. */
  set(time: number): void {
    this.time = time;
    this.pause();
  }

  /** Stop: the next `tick` goes on from here. */
  pause(): void {
    this.tune.stop();
    this.last = undefined;
    this.tried = -Infinity;
  }

  /** One frame on; returns the demo time. `sound` false, or a speed other than 1, runs it silent. */
  tick(wall = performance.now(), speed = 1, sound = true): number {
    let step = this.last === undefined ? 0 : wall - this.last;
    this.last = wall;
    if (step > STOOD_STILL) {
      step = 0;
      this.tried = -Infinity;
    }
    this.time += step * speed;
    const at = this.musicStart === null ? -1 : (this.time - this.musicStart) / 1000;
    if (!sound || speed !== 1 || at < 0 || at >= this.tune.duration) {
      // (the last notes ring out by themselves)
      if (this.tune.playing && at < this.tune.duration) this.tune.stop();
      return this.time;
    }
    const heard = this.tune.time;
    const off = heard === undefined ? Infinity : heard - at;
    if (Math.abs(off) <= OUT_OF_STEP) this.time += off * 1000 * 0.02;
    else if (wall - this.tried > RETRY) {
      this.tried = wall;
      this.tune.play(at);
    }
    return this.time;
  }
}
