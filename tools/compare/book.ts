// The frame-by-frame book: the whole demo at five frames a second, 1996 beside the remake, as sheets of two
// seconds each (docs/frames/NNNN.jpg) and a markdown that lists them (docs/frames/README.md). The way to
// watch everything and compare everything: look through the sheets of a scene, note what is off in
// docs/todo.md, fix, make the scene's sheets again.
//   node tools/compare/book.ts                 the whole demo
//   node tools/compare/book.ts 83 93           only these seconds (the sheets that cover them)
//   node tools/compare/book.ts air landing     only these scenes (names from raw/timeline.json)
// Needs `yarn dev` running. One page is kept open and sought from moment to moment (the scenes are
// deterministic), so a sheet takes a few seconds. FPS=5, W=200 (width of one picture), SETTLE=450 (ms).
import { execFileSync } from 'node:child_process';
import { mkdirSync, readFileSync, readdirSync, unlinkSync, writeFileSync } from 'node:fs';
import puppeteer from 'puppeteer-core';
import { createRunner } from '../../apps/web/src/demo/demo.ts';
import { decodePng, encodePng } from '../raw/png.ts';

const root = new URL('../../', import.meta.url);
const dir = new URL('docs/frames/', root);
mkdirSync(dir, { recursive: true });
const timeline = JSON.parse(readFileSync(new URL('raw/timeline.json', root), 'utf8')) as {
  scenes: { scene: string; start: number; end: number }[];
};
const FPS = Number(process.env.FPS ?? 5);
const W = Number(process.env.W ?? 200);
const H = (W * 3) / 4;
const SETTLE = Number(process.env.SETTLE ?? 450);
const SPAN = 2;                                  // seconds a sheet
const FIRST = -2;
const LAST = Math.ceil(Math.max(...timeline.scenes.map((s) => s.end)));
const URL_BASE = process.env.URL ?? 'http://localhost:5190/';
const CHROME = process.env.CHROME ?? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';

const args = process.argv.slice(2);
let ranges: [number, number][] = [[FIRST, LAST]];
if (args.length && !Number.isNaN(Number(args[0]))) ranges = [[Number(args[0]), Number(args[1] ?? args[0])]];
else if (args.length) ranges = args.map((a) => { const s = timeline.scenes.find((x) => x.scene === a); if (!s) throw new Error(`no scene ${a}`); return [s.start, s.end] as [number, number]; });
const sheets: number[] = [];
for (let t = FIRST; t < LAST; t += SPAN) if (ranges.some(([a, b]) => t + SPAN > a && t <= b)) sheets.push(t);

const graphics = new Uint8Array(readFileSync(new URL('assets/original/NINJA2.000', root)));
// 1996, played once from the start and stopped at every moment in turn
const runner = createRunner(graphics);
while (runner.m.musicStartMs === null) runner.advanceTo(runner.m.time + 500);
const musicStart = runner.m.musicStartMs;
let old = createRunner(graphics);
let oldAt = -Infinity;
function original(s: number, into: Uint8Array, ox: number, oy: number, stride: number): string {
  if (s < oldAt) old = createRunner(graphics);
  oldAt = s;
  old.advanceTo(Math.max(0, musicStart + s * 1000));
  const m = old.m;
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const c = m.front[Math.floor((y * m.height) / H) * m.width + Math.floor((x * m.width) / W)]!;
    const o = ((oy + y) * stride + ox + x) * 4;
    for (let k = 0; k < 3; k++) into[o + k] = (m.palette[c * 3 + k]! << 2) | (m.palette[c * 3 + k]! >> 4);
  }
  return m.shown.scene;
}

const browser = await puppeteer.launch({
  executablePath: CHROME, headless: true,
  args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--mute-audio'],
  defaultViewport: { width: W * 2, height: H * 2 },
});
const page = await browser.newPage();
await page.goto(`${URL_BASE}#t=${sheets[0]}&freeze`, { waitUntil: 'load' });
await page.waitForFunction('window.ninja3d && ninja3d.ready', { timeout: 60000, polling: 100 });
await new Promise((r) => setTimeout(r, 2500));
const per = FPS;                                  // one second a row
const sw = per * (W * 2 + 6) - 6;
const sh = SPAN * (H + 6) - 6;
const names: Record<number, string> = {};
try {
  for (const t0 of sheets) {
    const sheet = new Uint8Array(sw * sh * 4);
    for (let k = 3; k < sheet.length; k += 4) sheet[k] = 255;
    const seen = new Set<string>();
    for (let i = 0; i < SPAN * FPS; i++) {
      const s = +(t0 + i / FPS).toFixed(3);
      const ox = (i % per) * (W * 2 + 6);
      const oy = Math.floor(i / per) * (H + 6);
      seen.add(original(s, sheet, ox, oy, sw));
      await page.evaluate(`ninja3d.seek(${s})`);
      await new Promise((r) => setTimeout(r, SETTLE));
      const { width, height, rgba } = decodePng(Buffer.from(await page.screenshot({ type: 'png' })));
      for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
        const src = (Math.floor((y * height) / H) * width + Math.floor((x * width) / W)) * 4;
        sheet.set(rgba.subarray(src, src + 3), ((oy + y) * sw + ox + W + x) * 4);
      }
    }
    const id = String(t0 - FIRST).padStart(4, '0');
    const png = new URL(`${id}.png`, dir).pathname;
    writeFileSync(png, encodePng(sw, sh, sheet));
    execFileSync('sips', ['-s', 'format', 'jpeg', '-s', 'formatOptions', '72', png, '--out', png.replace('.png', '.jpg')], { stdio: 'ignore' });
    unlinkSync(png);
    names[t0] = [...seen].join(', ');
    console.log(`${id}  ${t0} s  ${names[t0]}`);
  }
} finally {
  await browser.close();
}
// the markdown: every sheet there is, with the scenes of the timeline that fall in it
const have = readdirSync(dir).filter((f) => /^\d{4}\.jpg$/.test(f)).sort();
const lines = ['# Frame by frame', '',
  `The whole demo at ${FPS} frames a second: in every pair the left picture is 1996, the right one the remake, at the`,
  `same moment. A row is one second, a sheet two. Made by \`node tools/compare/book.ts\` (see the file's head);`,
  'what a look through finds goes into [the to-do list](../todo.md).', ''];
let lastScene = '';
for (const f of have) {
  const t0 = Number(f.slice(0, 4)) + FIRST;
  const sc = timeline.scenes.filter((s) => s.end > t0 && s.start < t0 + SPAN).map((s) => s.scene).join(', ') || '-';
  if (sc !== lastScene) lines.push('', `## ${sc}`, '');
  lastScene = sc;
  lines.push(`**${t0} s to ${t0 + SPAN} s**`, '', `![${t0} s](${f})`, '');
}
writeFileSync(new URL('README.md', dir), lines.join('\n'));
console.log(`${have.length} sheets, docs/frames/README.md`);
