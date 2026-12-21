// The demo of 1996 alone, frame by frame, in the folders of docs/frames/:
//   docs/frames/original/            every moment, 5 a second, 640x512 (the screen of 320x256 doubled)
//   docs/frames/<ninja|mutant|kid>/  the same pictures, only the moments where that character is on the screen
//   docs/frames/original/frames.json what is on the screen at each moment, who and where
// Who is where comes from the separated pictures (`.scratch/venv/bin/python tools/raw/separate.py` writes
// assets/original/characters/index.json): every sprite the demo draws is looked up there.
//   node tools/compare/original.ts                  the whole demo, from -2 s
//   FPS=10 node tools/compare/original.ts           more moments
// Names: NNNN_<seconds>s_<scene>.jpg, NNNN counts from -2 s (the first sheet of the book).
import { execFileSync } from 'node:child_process';
import { copyFileSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { createRunner } from '../../apps/web/src/demo/demo.ts';
import type { Frame } from '../../apps/web/src/demo/machine.ts';
import { encodePng } from '../raw/png.ts';

const root = new URL('../../', import.meta.url);
const FPS = Number(process.env.FPS ?? 5);
const FIRST = -2;
const CHARACTERS = ['ninja', 'mutant', 'kid'] as const;
type Who = (typeof CHARACTERS)[number];
const timeline = JSON.parse(readFileSync(new URL('raw/timeline.json', root), 'utf8')) as { scenes: { end: number }[] };
const LAST = Math.ceil(Math.max(...timeline.scenes.map((s) => s.end)));
const separated = JSON.parse(readFileSync(new URL('assets/original/characters/index.json', root), 'utf8')) as Record<
  string,
  { characters: Partial<Record<Who, { box: [number, number, number, number]; pixels: number }>> }
>;

const base = new URL('docs/frames/', root);
const originalDir = new URL('original/', base);
for (const d of ['original', ...CHARACTERS]) {
  rmSync(new URL(`${d}/`, base), { recursive: true, force: true });
  mkdirSync(new URL(`${d}/`, base), { recursive: true });
}
const tmp = new URL('.scratch/original/', root);
rmSync(tmp, { recursive: true, force: true });
mkdirSync(tmp, { recursive: true });

const graphics = new Uint8Array(readFileSync(new URL('assets/original/NINJA2.000', root)));
const runner = createRunner(graphics);
const m = runner.m;
let last: Frame | null = null;
m.onShow = (f: Frame) => { last = f; };
while (m.musicStartMs === null) runner.advanceTo(m.time + 500);
const musicStart = m.musicStartMs!;

interface Entry {
  n: number; time: number; scene: string; file: string;
  characters: Partial<Record<Who, { box: [number, number, number, number]; pictures: number[] }>>;
}
const entries: Entry[] = [];
const W = m.width, H = m.height;
const count = (LAST - FIRST) * FPS;
for (let n = 0; n < count; n++) {
  const t = +(FIRST + n / FPS).toFixed(3);
  runner.advanceTo(Math.max(0, musicStart + t * 1000));
  const scene = m.shown.scene;
  // 2x, nearest: the screen as it was
  const rgba = new Uint8Array(W * 2 * H * 2 * 4);
  for (let y = 0; y < H * 2; y++) for (let x = 0; x < W * 2; x++) {
    const c = m.front[(y >> 1) * W + (x >> 1)]!;
    const o = (y * W * 2 + x) * 4;
    for (let k = 0; k < 3; k++) rgba[o + k] = (m.palette[c * 3 + k]! << 2) | (m.palette[c * 3 + k]! >> 4);
    rgba[o + 3] = 255;
  }
  const name = `${String(n).padStart(4, '0')}_${t.toFixed(1)}s_${scene}`;
  writeFileSync(new URL(`${name}.png`, tmp), encodePng(W * 2, H * 2, rgba));
  const characters: Entry['characters'] = {};
  for (const d of (last as Frame | null)?.draws ?? []) {
    if (d.pic < 0) continue;
    const s = separated[String(d.pic)];
    if (!s) continue;
    for (const who of CHARACTERS) {
      const c = s.characters[who];
      if (!c) continue;
      // a sprite lands at (x, y); its box is in the picture's own pixels
      const b: [number, number, number, number] = [c.box[0] + d.x, c.box[1] + d.y, c.box[2] + d.x, c.box[3] + d.y];
      const e = (characters[who] ??= { box: b, pictures: [] });
      e.box = [Math.min(e.box[0], b[0]), Math.min(e.box[1], b[1]), Math.max(e.box[2], b[2]), Math.max(e.box[3], b[3])];
      if (!e.pictures.includes(d.pic)) e.pictures.push(d.pic);
    }
  }
  entries.push({ n, time: t, scene, file: `${name}.jpg`, characters });
}
// png -> jpeg
for (const f of readdirSync(tmp)) {
  if (f.endsWith('.png')) execFileSync('sips', ['-s', 'format', 'jpeg', '-s', 'formatOptions', '85', new URL(f, tmp).pathname, '--out', new URL(f.replace('.png', '.jpg'), originalDir).pathname], { stdio: 'ignore' });
}
rmSync(tmp, { recursive: true, force: true });
const per: Record<string, number> = { original: entries.length };
for (const e of entries) {
  for (const who of CHARACTERS) {
    if (!e.characters[who]) continue;
    copyFileSync(new URL(e.file, originalDir), new URL(`${who}/${e.file}`, base));
    per[who] = (per[who] ?? 0) + 1;
  }
}
writeFileSync(new URL('frames.json', originalDir), JSON.stringify({ fps: FPS, first: FIRST, size: [W * 2, H * 2], frames: entries }, null, 1));
console.log(per);
