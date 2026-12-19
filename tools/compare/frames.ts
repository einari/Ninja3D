// The monitor of 1996 alone, at given moments, as one contact sheet (no browser needed):
//   node tools/compare/frames.ts out.png [seconds... | scene[:n]...]
// Also prints what the demo draws at each moment (the display list), for fitting cameras to sprites.
import { readFileSync, writeFileSync } from 'node:fs';
import { createRunner } from '../../apps/web/src/demo/demo.ts';
import { encodePng } from '../raw/png.ts';

const root = new URL('../../', import.meta.url);
const args = process.argv.slice(2);
const out = args.shift()!;
const timeline = JSON.parse(readFileSync(new URL('raw/timeline.json', root), 'utf8')) as {
  scenes: { scene: string; start: number; end: number }[];
};
const expand = (a: string): number[] => {
  const [name, n] = a.split(':');
  const sc = timeline.scenes.find((x) => x.scene === name);
  if (!sc) return [Number(a)];
  const k = Number(n ?? 6);
  return Array.from({ length: k }, (_, i) => +(sc.start + ((i + 0.5) / k) * (sc.end - sc.start)).toFixed(2));
};
const moments = args.flatMap(expand);
const graphics = new Uint8Array(readFileSync(new URL('assets/original/NINJA2.000', root)));
const musicStart = ((): number => {
  const r = createRunner(graphics);
  while (r.m.musicStartMs === null) r.advanceTo(r.m.time + 500);
  return r.m.musicStartMs;
})();
const per = Number(process.env.PER ?? 4);
const W = 320, H = 200, G = 4;
const sheetW = per * (W + G) - G, sheetH = Math.ceil(moments.length / per) * (H + G) - G;
const sheet = new Uint8Array(sheetW * sheetH * 4);
for (let k = 3; k < sheet.length; k += 4) sheet[k] = 255;
moments.forEach((s, i) => {
  const r = createRunner(graphics);
  r.advanceTo(musicStart + s * 1000);
  const m = r.m;
  const ox = (i % per) * (W + G), oy = Math.floor(i / per) * (H + G);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const c = m.front[Math.floor((y * m.height) / H) * m.width + Math.floor((x * m.width) / W)];
    const o = ((oy + y) * sheetW + ox + x) * 4;
    for (let k = 0; k < 3; k++) sheet[o + k] = (m.palette[c * 3 + k] << 2) | (m.palette[c * 3 + k] >> 4);
  }
  const shown = m.shown as unknown as { scene: string; draws?: unknown[] };
  console.log(`${s.toFixed(2)} ${shown.scene} ${JSON.stringify(shown.draws ?? shown).slice(0, 400)}`);
});
writeFileSync(out, encodePng(sheetW, sheetH, sheet));
