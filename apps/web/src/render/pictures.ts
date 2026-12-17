import { RawTexture, Scene, Texture } from '@babylonjs/core';
import { chunkSearch, DepackILBM, ILBM_GetXSize, ILBM_GetYSize } from '../demo/ilbm.ts';
import { file_offsets } from '../demo/files.ts';

/**
 * A picture of NINJA2.000 as a texture, decoded at run time from the untouched file with its own
 * palette; colour 0 is transparent. Skies, far cities and fog come from the paintings of 1996 this way.
 */
export function pictureTexture(scene: Scene, g: Uint8Array, index: number, opts: { brighten?: number; wrap?: boolean } = {}): Texture {
  const p = file_offsets[index];
  const w = ILBM_GetXSize(g, p);
  const h = ILBM_GetYSize(g, p);
  const pixels = new Uint8Array(w * h + h);
  DepackILBM(g, p, pixels, 0);
  const cmap = chunkSearch(g, p, 'CMAP');
  const k = opts.brighten ?? 1;
  const rgba = new Uint8Array(w * h * 4);
  for (let i = 0; i < w * h; i++) {
    const c = pixels[i];
    if (!c) continue;
    rgba[i * 4] = Math.min(255, g[cmap + c * 3] * k);
    rgba[i * 4 + 1] = Math.min(255, g[cmap + c * 3 + 1] * k);
    rgba[i * 4 + 2] = Math.min(255, g[cmap + c * 3 + 2] * k);
    rgba[i * 4 + 3] = 255;
  }
  const t = RawTexture.CreateRGBATexture(rgba, w, h, scene, true, true, Texture.TRILINEAR_SAMPLINGMODE);
  t.wrapU = opts.wrap ? Texture.WRAP_ADDRESSMODE : Texture.CLAMP_ADDRESSMODE;
  t.wrapV = Texture.CLAMP_ADDRESSMODE;
  t.hasAlpha = true;
  t.name = `picture ${index}`;
  return t;
}

/** Width and height of a picture in pixels. */
export function pictureSize(g: Uint8Array, index: number): [number, number] {
  const p = file_offsets[index];
  return [ILBM_GetXSize(g, p), ILBM_GetYSize(g, p)];
}
