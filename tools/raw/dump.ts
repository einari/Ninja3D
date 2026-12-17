// Unpacks every picture of NINJA2.000 into raw/pictures as PNG, with its own palette, colour 0 transparent,
// names them after the symbols of the demo, and draws one contact sheet per sequence.
// These are the drawings the 3D models are measured against.
//   node tools/raw/dump.ts
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { file_offsets } from '../../apps/web/src/demo/files.ts';
import * as symbols from '../../apps/web/src/demo/files.ts';
import { decodePicture } from '../../apps/web/src/demo/decode.ts';
import { encodePng } from './png.ts';

const root = new URL('../../', import.meta.url);
const out = new URL('raw/pictures/', root);
mkdirSync(out, { recursive: true });
const g = new Uint8Array(readFileSync(new URL('assets/original/NINJA2.000', root)));

/** The symbol a picture belongs to: the nearest a.../g... constant at or below its index. */
const named = Object.entries(symbols)
  .filter(([key, value]) => typeof value === 'number' && /^[ag]/.test(key) && (value > 0 || key === 'gSEQ1_LAYER1'))
  .map(([key, value]) => [key, value as number] as const)
  .sort((a, b) => a[1] - b[1]);

function nameOf(index: number): string {
  let best = '';
  let at = 0;
  for (const [key, value] of named) {
    if (value <= index && value >= at) {
      best = key;
      at = value;
    }
  }
  return index === at ? best : `${best}+${index - at}`;
}

const index: { index: number; name: string; file: string; type: string; width: number; height: number; colours: number }[] = [];
for (let i = 0; i < file_offsets.length; i++) {
  const p = file_offsets[i];
  const { type, width, height, cmap, pixels } = decodePicture(g, p);
  const rgba = new Uint8Array(width * height * 4);
  const used = new Set<number>();
  for (let k = 0; k < pixels.length; k++) {
    const c = pixels[k];
    if (c === 0) continue;
    used.add(c);
    rgba[k * 4] = g[cmap + c * 3];
    rgba[k * 4 + 1] = g[cmap + c * 3 + 1];
    rgba[k * 4 + 2] = g[cmap + c * 3 + 2];
    rgba[k * 4 + 3] = 255;
  }
  const name = nameOf(i);
  const file = `${String(i).padStart(3, '0')}_${name.replace('+', '-')}.png`;
  writeFileSync(new URL(file, out), encodePng(width, height, rgba));
  index.push({ index: i, name, file, type, width, height, colours: used.size });
}
writeFileSync(new URL('index.json', out), JSON.stringify(index, null, 1));

// Contact sheets: every picture of one symbol group, scaled to half size, on a grey ground.
const sheets = new URL('assets/sheets/', root);
mkdirSync(sheets, { recursive: true });
const groups = new Map<string, typeof index>();
for (const entry of index) {
  const key = entry.name.split('+')[0];
  groups.set(key, [...(groups.get(key) ?? []), entry]);
}
for (const [key, entries] of groups) {
  const cell = 244;
  const cols = Math.min(5, entries.length);
  const rows = Math.ceil(entries.length / cols);
  const W = cols * cell;
  const H = rows * cell;
  const sheet = new Uint8Array(W * H * 4).fill(60);
  for (let e = 0; e < entries.length; e++) {
    const { file, width, height } = entries[e];
    const png = readFileSync(new URL(file, out));
    const { rgba } = await import('./png.ts').then((m) => m.decodePng(png));
    const scale = Math.max(width / (cell - 4), height / (cell - 4));
    const ox = (e % cols) * cell + 2;
    const oy = Math.floor(e / cols) * cell + 2;
    for (let y = 0; y < cell - 4; y++) {
      for (let x = 0; x < cell - 4; x++) {
        const sx = Math.floor(x * scale);
        const sy = Math.floor(y * scale);
        if (sx >= width || sy >= height) continue;
        const s = (sy * width + sx) * 4;
        if (!rgba[s + 3]) continue;
        sheet.set(rgba.subarray(s, s + 3), ((oy + y) * W + ox + x) * 4);
      }
    }
  }
  for (let k = 3; k < sheet.length; k += 4) sheet[k] = 255;
  writeFileSync(new URL(`${key}.png`, sheets), encodePng(W, H, sheet));
}
console.log(`${index.length} pictures, ${groups.size} sheets`);
