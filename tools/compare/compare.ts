// The 1996 picture beside the 3D one, at the same moments: the check that the remake keeps the original's
// story, framing and timing. The left half is rendered headless from the demo of 1996 itself (no capture,
// no browser); the right half is a screenshot of the 3D app frozen at that moment.
//   node tools/compare/compare.ts [out.png] [seconds... | scene[:n]...]     (needs `yarn dev` running)
// BLUR=1: the still drawn in motion (`#moving`), so the motion blur shows; HASH='cam=…' adds URL options;
// W=640 makes bigger pictures. EVAL='js' runs in the page first (try a camera: ninja3d.stage.shoot(...) ). A scene name (from raw/timeline.json) stands for n moments spread evenly through it (default 6): frame by
// frame checks of one scene, e.g. `compare.ts /tmp/chase.png chase:8`.
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname } from 'node:path';
import puppeteer from 'puppeteer-core';
import { createRunner } from '../../apps/web/src/demo/demo.ts';
import { decodePng, encodePng } from '../raw/png.ts';

const root = new URL('../../', import.meta.url);
const args = process.argv.slice(2);
const out = args[0]?.endsWith('.png') ? args.shift()! : new URL('docs/images/compare.png', root).pathname  // the docs keep it as compare.jpg;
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
const MOMENTS = args.length ? args.flatMap(expand) : [-12, 3, 31, 45, 55, 58.5, 61, 66, 72, 78, 82.5, 86, 95, 101, 105, 111, 112.6, 113.7, 119.5, 122.5, 126, 133, 150];
const URL_BASE = process.env.URL ?? 'http://localhost:5190/';
const CHROME = process.env.CHROME ?? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const W = Number(process.env.W ?? 400);
const H = (W * 3) / 4;

const graphics = new Uint8Array(readFileSync(new URL('assets/original/NINJA2.000', root)));

/** The monitor of 1996 at `s` seconds after the first note, as RGBA at W x H. */
const musicStart = ((): number => {
  const r = createRunner(graphics);
  while (r.m.musicStartMs === null) r.advanceTo(r.m.time + 500);
  return r.m.musicStartMs;
})();

function original(s: number): { rgba: Uint8Array; scene: string } {
  const r = createRunner(graphics);
  r.advanceTo(musicStart + s * 1000);
  const m = r.m;
  const rgba = new Uint8Array(W * H * 4);
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      const sx = Math.floor((x * m.width) / W);
      const sy = Math.floor((y * m.height) / H);
      const c = m.front[sy * m.width + sx];
      for (let k = 0; k < 3; k++) rgba[(y * W + x) * 4 + k] = (m.palette[c * 3 + k] << 2) | (m.palette[c * 3 + k] >> 4);
      rgba[(y * W + x) * 4 + 3] = 255;
    }
  }
  return { rgba, scene: m.shown.scene };
}

function scaled(png: Buffer): Uint8Array {
  const { width, height, rgba } = decodePng(png);
  const outPx = new Uint8Array(W * H * 4);
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      const s = (Math.floor((y * height) / H) * width + Math.floor((x * width) / W)) * 4;
      outPx.set(rgba.subarray(s, s + 4), (y * W + x) * 4);
    }
  }
  return outPx;
}

const browser = await puppeteer.launch({
  executablePath: CHROME,
  headless: true,
  args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--mute-audio'],
  defaultViewport: { width: 800, height: 600 },
});
const rows: Uint8Array[] = [];
try {
  for (const s of MOMENTS) {
    const page = await browser.newPage();
    page.on('console', (m) => { if (m.type() === 'error') console.log('page:', m.text().slice(0, 1500)); });
    page.on('pageerror', (e) => console.log('page:', String(e).slice(0, 1500)));
    await page.goto(`${URL_BASE}#t=${s}&freeze${process.env.BLUR ? '&moving' : ''}${process.env.HASH ? `&${process.env.HASH}` : ''}`, { waitUntil: 'load' });
    await page.waitForFunction('window.ninja3d && ninja3d.ready', { timeout: 60000, polling: 100 });
    await new Promise((r) => setTimeout(r, 2500));
    // EVAL='js': run in the page before the picture is taken, to try a camera or a placement without editing the shot
    if (process.env.EVAL) { await page.evaluate(process.env.EVAL); await new Promise((r) => setTimeout(r, 600)); }
    const shot = Buffer.from(await page.screenshot({ type: 'png' }));
    await page.close();
    const o = original(s);
    const row = new Uint8Array(W * 2 * H * 4);
    const right = scaled(shot);
    // OVERLAY=1: the right half is the 3D frame with the 1996 frame laid over it at half strength, to check alignment
    if (process.env.OVERLAY) for (let k = 0; k < right.length; k += 4) for (let c = 0; c < 3; c++) right[k + c] = (right[k + c]! + o.rgba[k + c]!) >> 1;
    for (let y = 0; y < H; y++) {
      row.set(o.rgba.subarray(y * W * 4, (y + 1) * W * 4), y * W * 8);
      row.set(right.subarray(y * W * 4, (y + 1) * W * 4), y * W * 8 + W * 4);
    }
    rows.push(row);
    console.log(`${s.toFixed(1).padStart(6)} s  ${o.scene}`);
  }
} finally {
  await browser.close();
}
// two pairs per row
const per = 2;
const sheetW = W * 2 * per + 8 * (per - 1);
const sheetH = Math.ceil(rows.length / per) * (H + 8) - 8;
const sheet = new Uint8Array(sheetW * sheetH * 4);
for (let k = 3; k < sheet.length; k += 4) sheet[k] = 255;
rows.forEach((row, i) => {
  const ox = (i % per) * (W * 2 + 8);
  const oy = Math.floor(i / per) * (H + 8);
  for (let y = 0; y < H; y++) sheet.set(row.subarray(y * W * 8, (y + 1) * W * 8), ((oy + y) * sheetW + ox) * 4);
});
// GAMMA=0.6: both halves lifted alike, to see into the dark
if (process.env.GAMMA) for (let k = 0; k < sheet.length; k++) if (k % 4 < 3) sheet[k] = Math.round(255 * (sheet[k]! / 255) ** Number(process.env.GAMMA));
mkdirSync(dirname(out), { recursive: true });
writeFileSync(out, encodePng(sheetW, sheetH, sheet));
console.log(out);
