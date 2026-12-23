import { asset } from '../shared/asset.ts';

/** The sounds of Core (assets/core3d/manifest.json), a few made here on the spot, and the music, all through Web Audio. */
class Sound {
  private ctx?: AudioContext;
  private sfx!: GainNode;
  private mus!: GainNode;
  private files: Record<string, string> = {};
  private tunes: Record<string, string> = {};
  private readonly buffers = new Map<string, Promise<AudioBuffer | undefined>>();
  private readonly ready = new Map<string, AudioBuffer>();
  private playing?: { name: string; src: AudioBufferSourceNode; gain: GainNode };
  private wanted = '';
  /** Where the ears are, and the direction to the right of them */
  ear = { x: 0, y: 0, z: 0, rx: 1, rz: 0 };
  private volumes = { sfx: 0.8, music: 0.5 };

  async init(): Promise<void> {
    const m = (await (await fetch(asset('core3d/manifest.json'))).json()) as { sounds: Record<string, string>; music: Record<string, string> };
    this.files = Object.fromEntries(Object.entries(m.sounds).map(([k, f]) => [k, `core3d/${f}`]));
    this.tunes = { ...Object.fromEntries(Object.entries(m.music).map(([k, f]) => [k, `core3d/${f}`])), ninja: 'original/music.ogg' };
  }

  private audio(): AudioContext {
    if (!this.ctx) {
      const c = (this.ctx = new AudioContext());
      const comp = c.createDynamicsCompressor();
      comp.threshold.value = -16;
      comp.ratio.value = 5;
      comp.connect(c.destination);
      this.sfx = c.createGain();
      this.mus = c.createGain();
      this.sfx.connect(comp);
      this.mus.connect(comp);
      this.volume(this.volumes.sfx, this.volumes.music);
      this.synths(c);
    }
    return this.ctx;
  }

  /** Browsers let sound out only after a click */
  resume(): void {
    void this.audio().resume();
    if (this.wanted) void this.music(this.wanted);
  }

  volume(sfx: number, music: number): void {
    this.volumes = { sfx, music };
    if (!this.ctx) return;
    this.sfx.gain.value = sfx;
    this.mus.gain.value = music;
  }

  private load(file: string): Promise<AudioBuffer | undefined> {
    let p = this.buffers.get(file);
    if (!p) {
      p = fetch(asset(file)).then((r) => r.arrayBuffer()).then((b) => this.audio().decodeAudioData(b)).then((b) => { this.ready.set(file, b); return b; }).catch(() => undefined);
      this.buffers.set(file, p);
    }
    return p;
  }

  async preload(names: string[]): Promise<void> {
    await Promise.all(names.map((n) => this.files[n] && this.load(this.files[n]!)));
  }

  /** Swishes, thuds and steps: noise shaped in a buffer */
  private synths(c: AudioContext): void {
    const make = (name: string, len: number, f: (t: number, n: () => number) => number): void => {
      const b = c.createBuffer(1, Math.floor(len * c.sampleRate), c.sampleRate);
      const d = b.getChannelData(0);
      let low = 0, band = 0;
      for (let i = 0; i < d.length; i++) {
        const t = i / c.sampleRate;
        d[i] = f(t, () => { low += 0.2 * (Math.random() * 2 - 1 - low); band += 0.35 * (low - band); return low; });
      }
      this.files[name] = name;
      this.ready.set(name, b);
    };
    make('swish', 0.24, (t, n) => n() * 2.6 * Math.sin(Math.PI * Math.min(1, t / 0.24)) ** 3 * (0.6 + 0.4 * Math.sin(t * 90)));
    make('step', 0.09, (t, n) => (n() * 1.4 + Math.sin(t * 420) * 0.3) * Math.exp(-t * 60));
    make('thud', 0.35, (t, n) => (Math.sin(2 * Math.PI * (90 * t - 90 * t * t)) * 0.9 + n() * 0.8) * Math.exp(-t * 13));
    make('clang', 0.7, (t, n) => ([2210, 3170, 4480, 5930].reduce((s, f, i) => s + Math.sin(2 * Math.PI * f * t) / (i + 1.5), 0) * 0.35 + n() * Math.exp(-t * 90)) * Math.exp(-t * 7));
    make('cut', 0.3, (t, n) => (n() * 2.4 * Math.exp(-t * 22) + Math.sin(2 * Math.PI * (300 * t - 400 * t * t)) * 0.4 * Math.exp(-t * 14)));
    make('splat', 0.4, (t, n) => n() * 2.2 * Math.exp(-t * 12) * (0.5 + 0.5 * Math.sin(t * 200 * Math.exp(-t * 6))));
    make('punch', 0.2, (t, n) => (Math.sin(2 * Math.PI * (150 * t - 260 * t * t)) * 1.1 * Math.exp(-t * 26) + n() * 2.6 * Math.exp(-t * 48)));
    make('card', 0.22, (t, n) => n() * 2.4 * Math.exp(-t * 26) + Math.sin(2 * Math.PI * 130 * t) * 0.35 * Math.exp(-t * 30));
    make('rip', 0.42, (t, n) => n() * 2.6 * Math.exp(-t * 7) * (0.35 + 0.65 * (Math.sin(t * 310) * Math.sin(t * 97) > 0 ? 1 : 0)));
    make('tock', 0.14, (t, n) => (Math.sin(2 * Math.PI * 410 * t) + 0.6 * Math.sin(2 * Math.PI * 655 * t)) * 0.5 * Math.exp(-t * 42) + n() * Math.exp(-t * 90));
    make('crack', 0.3, (t, n) => n() * 3 * (Math.exp(-t * 60) + 0.7 * Math.exp(-Math.abs(t - 0.05) * 90) + 0.4 * Math.exp(-Math.abs(t - 0.11) * 80)));
    make('grab', 0.18, (t, n) => n() * 1.5 * Math.sin(Math.PI * t / 0.18) ** 2);
    make('draw', 0.75, (t, n) => n() * 1.6 * Math.exp(-(((t - 0.12) / 0.07) ** 2)) + (t > 0.14 ? [2630, 3940, 5270].reduce((s, f, i) => s + Math.sin(2 * Math.PI * (f + 160 * t) * t) / (i + 2), 0) * 0.32 * Math.exp(-(t - 0.14) * 6.5) : 0));
    make('sheathe', 0.42, (t, n) => n() * 1.7 * Math.exp(-(((t - 0.13) / 0.08) ** 2)) + (Math.sin(2 * Math.PI * 520 * t) * 0.5 + n() * 1.4) * (t > 0.25 ? Math.exp(-(t - 0.25) * 48) : 0));
    make('crackle', 2.2, (t, n) => { const r = n() * 0.28; const p = Math.sin(t * 9301.7) * 43758.5; return r + (p - Math.floor(p) > 0.9985 ? (Math.random() - 0.5) * 2.4 : 0); });
    make('hum', 2.0, (t) => (Math.sin(2 * Math.PI * 100 * t) * 0.5 + Math.sin(2 * Math.PI * 200 * t) * 0.3 + Math.sin(2 * Math.PI * 400 * t) * 0.08) * 0.35);
    make('china', 0.45, (t, n) => ([3120, 4310, 5890, 7340].reduce((s, f, i) => s + Math.sin(2 * Math.PI * f * t) * Math.exp(-t * (14 + 7 * i)), 0) * 0.22 + n() * 2.4 * Math.exp(-t * 60)) + [0.06, 0.11, 0.17].reduce((s, a, i) => s + (t > a ? Math.sin(2 * Math.PI * (4700 + 900 * i) * t) * 0.16 * Math.exp(-(t - a) * 40) : 0), 0));
    make('ring', 1.1, (t) => Math.sin(2 * Math.PI * 1320 * t) * 0.3 * Math.exp(-t * 4) + Math.sin(2 * Math.PI * 1980 * t) * 0.2 * Math.exp(-t * 5));
  }

  /** `at`: a place in the world: quieter with distance, from its side */
  play(name: string, o: { volume?: number; rate?: number; at?: { x: number; y: number; z: number }; vary?: number } = {}): void {
    const f = this.files[name];
    if (!f || !this.ctx || this.ctx.state !== 'running') return;
    const b = this.ready.get(f);
    if (!b) return void this.load(f);
    let vol = o.volume ?? 1, pan = 0;
    if (o.at) {
      const dx = o.at.x - this.ear.x, dy = o.at.y - this.ear.y, dz = o.at.z - this.ear.z;
      const d = Math.hypot(dx, dy, dz);
      if (d > 45) return;
      vol *= 1 / (1 + (d / 6) ** 1.6);
      pan = (0.75 * (dx * this.ear.rx + dz * this.ear.rz)) / Math.max(1.5, d);
    }
    const s = this.ctx.createBufferSource();
    s.buffer = b;
    s.playbackRate.value = (o.rate ?? 1) * (1 + (Math.random() - 0.5) * (o.vary ?? 0.08));
    const g = this.ctx.createGain();
    g.gain.value = vol;
    const p = this.ctx.createStereoPanner();
    p.pan.value = Math.max(-1, Math.min(1, pan));
    s.connect(g).connect(p).connect(this.sfx);
    s.start();
  }

  private readonly beds = new Map<string, { gain: GainNode; pan: StereoPannerNode }>();
  /** A sound that goes on all the time at certain places: heard from the nearest of them */
  bed(name: string, places: { x: number; y: number; z: number }[], volume: number, reach: number): void {
    if (!this.ctx || this.ctx.state !== 'running') return;
    let b = this.beds.get(name);
    if (!b) {
      const buf = this.ready.get(name);
      if (!buf) return;
      const src = this.ctx.createBufferSource(), gain = this.ctx.createGain(), pan = this.ctx.createStereoPanner();
      src.buffer = buf;
      src.loop = true;
      gain.gain.value = 0;
      src.connect(gain).connect(pan).connect(this.sfx);
      src.start();
      this.beds.set(name, (b = { gain, pan }));
    }
    let near = reach, side = 0;
    for (const p of places) {
      const dx = p.x - this.ear.x, dz = p.z - this.ear.z, d = Math.hypot(dx, (p.y - this.ear.y) * 1.5, dz);
      if (d < near) { near = d; side = (0.7 * (dx * this.ear.rx + dz * this.ear.rz)) / Math.max(1.5, d); }
    }
    b.gain.gain.setTargetAtTime(volume * Math.max(0, 1 - near / reach) ** 2, this.ctx.currentTime, 0.12);
    b.pan.pan.setTargetAtTime(Math.max(-1, Math.min(1, side)), this.ctx.currentTime, 0.12);
  }

  /** The tune of a place, fading over from the one before */
  async music(name: string): Promise<void> {
    this.wanted = name;
    if (this.playing?.name === name) return;
    const c = this.audio();
    const b = name && this.tunes[name] ? await this.load(this.tunes[name]!) : undefined;
    if (this.wanted !== name || this.playing?.name === name) return;
    const old = this.playing;
    this.playing = undefined;
    if (old) {
      old.gain.gain.setTargetAtTime(0, c.currentTime, 0.5);
      old.src.stop(c.currentTime + 2.5);
    }
    if (!b) return;
    const src = c.createBufferSource();
    src.buffer = b;
    src.loop = true;
    const gain = c.createGain();
    gain.gain.value = 0;
    gain.gain.setTargetAtTime(1, c.currentTime, 0.6);
    src.connect(gain).connect(this.mus);
    src.start();
    this.playing = { name, src, gain };
  }

  /** Quieter while the game stands still */
  duck(on: boolean): void {
    if (this.ctx) this.mus.gain.setTargetAtTime(this.volumes.music * (on ? 0.35 : 1), this.ctx.currentTime, 0.2);
  }
}

export const sound = new Sound();
