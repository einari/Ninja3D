// Whole pictures of NINJA2.000 as colour indices, for tools and textures. The demo's own DepackILBM reads
// only chunky PBM; the credits are planar ILBM, so this reads both.
import { chunkSearch, ILBM_GetXSize, ILBM_GetYSize } from './ilbm.ts';

/** ByteRun1 (or raw) over the BODY, `bytes` bytes. */
function unpack(g: Uint8Array, p: number, bytes: number): Uint8Array {
  const dst = new Uint8Array(bytes);
  const compressed = g[p + 0x1e];
  let s = chunkSearch(g, p, 'BODY');
  let d = 0;
  if (!compressed) {
    dst.set(g.subarray(s, s + bytes));
    return dst;
  }
  while (d < bytes && s < g.length) {
    const control = g[s++];
    if (control >= 128) {
      const count = 257 - control;
      dst.fill(g[s++], d, Math.min(bytes, d + count));
      d += count;
    } else {
      for (let i = 0; i <= control && d < bytes; i++) dst[d++] = g[s++];
    }
  }
  return dst;
}

export interface Picture {
  width: number;
  height: number;
  /** One colour index per pixel, rows top to bottom */
  pixels: Uint8Array;
  /** Offset of the CMAP data in the file: colour i is g[cmap + 3i ..] in 8 bits */
  cmap: number;
  type: 'PBM' | 'ILBM';
}

/** Decode the picture that starts at file offset `p`. */
export function decodePicture(g: Uint8Array, p: number): Picture {
  const width = ILBM_GetXSize(g, p);
  const height = ILBM_GetYSize(g, p);
  const type = String.fromCharCode(...g.subarray(p + 8, p + 12)).trim() as 'PBM' | 'ILBM';
  const cmap = chunkSearch(g, p, 'CMAP');
  const pixels = new Uint8Array(width * height);
  if (type === 'PBM') {
    const stride = width + (width & 1);
    const raw = unpack(g, p, stride * height);
    for (let y = 0; y < height; y++) pixels.set(raw.subarray(y * stride, y * stride + width), y * width);
  } else {
    const planes = g[p + 0x1c];
    const rowBytes = ((width + 15) >> 4) << 1;
    const raw = unpack(g, p, rowBytes * planes * height);
    for (let y = 0; y < height; y++) {
      for (let plane = 0; plane < planes; plane++) {
        const row = (y * planes + plane) * rowBytes;
        for (let x = 0; x < width; x++) {
          if (raw[row + (x >> 3)] & (0x80 >> (x & 7))) pixels[y * width + x] |= 1 << plane;
        }
      }
    }
  }
  return { width, height, pixels, cmap, type };
}
