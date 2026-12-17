// The monitor of 1996: a 2D canvas the size of the framebuffer, through the 6-bit DAC.
// The 3D demo does not need it; it is drawn only when the 1996 picture is shown beside the 3D one (key C).
import type { Machine } from './demo/machine.ts';

export class Screen2D {
  private readonly context: CanvasRenderingContext2D;
  private image: ImageData | null = null;
  private pixels: Uint32Array | null = null;
  /** The DAC as 256 ready-to-store pixels. ImageData is RGBA bytes, so little-endian words are ABGR. */
  private readonly colours = new Uint32Array(256);

  constructor(readonly canvas: HTMLCanvasElement) {
    this.context = canvas.getContext('2d')!;
  }

  /** The demo changes resolution once (credits), which swaps the machine's front buffer. */
  private resize(width: number, height: number): void {
    this.canvas.width = width;
    this.canvas.height = height;
    this.image = this.context.createImageData(width, height);
    this.pixels = new Uint32Array(this.image.data.buffer);
  }

  present(machine: Machine): void {
    if (!this.image || this.image.width !== machine.width || this.image.height !== machine.height) {
      this.resize(machine.width, machine.height);
    }
    const dac = machine.palette;
    const colours = this.colours;
    for (let i = 0; i < 256; i++) {
      const r = dac[i * 3];
      const g = dac[i * 3 + 1];
      const b = dac[i * 3 + 2];
      colours[i] = 0xff000000 | (((b << 2) | (b >> 4)) << 16) | (((g << 2) | (g >> 4)) << 8) | ((r << 2) | (r >> 4));
    }
    const front = machine.front;
    const pixels = this.pixels!;
    for (let i = 0; i < front.length; i++) {
      pixels[i] = colours[front[i]];
    }
    this.context.putImageData(this.image!, 0, 0);
  }
}
