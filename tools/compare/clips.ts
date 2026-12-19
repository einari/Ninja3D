// The animations of 1996 beside the 3D ones, picture by picture: CORE 3D's check (docs/2d-to-3d.md there)
// for a demo. For every entry of tools/compare/clips.json, the pictures listed are looked up in the running
// demo of 1996: when each is first shown, and where on the screen. Then a row of the 1996 monitor at those
// moments, cropped to the box all of the sprite's pictures cover, and under it a row of the 3D picture at
// the same moments with the same crop. Body, pose, timing and place can be read off column by column.
//   node tools/compare/clips.ts out.png [name...]       (needs `yarn dev` running)
// S=3 sets the scale of the crops (screen pixels of 1996 to output pixels); PAD=16 the margin round the box.
import { readdirSync, readFileSync, writeFileSync } from 'node:fs';
import puppeteer from 'puppeteer-core';
import { createRunner } from '../../apps/web/src/demo/demo.ts';
import { decodePng, encodePng } from '../raw/png.ts';

const root = new URL('../../', import.meta.url);
const args = process.argv.slice(2);
const out = args.shift() ?? '/tmp/clips.png';
type Match = { scene: string; first: number; count: number; frames: number[]; note?: string };
const all = JSON.parse(readFileSync(new URL('tools/compare/clips.json', root), 'utf8')) as Record<string, Match>;
const names = args.length ? args : Object.keys(all);
const timeline = JSON.parse(readFileSync(new URL('raw/timeline.json', root), 'utf8')) as {
  scenes: { scene: string; start: number; end: number }[];
};
const URL_BASE = process.env.URL ?? 'http://localhost:5190/';
const CHROME = process.env.CHROME ?? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const S = Number(process.env.S ?? 3);
const PAD = Number(process.env.PAD ?? 16);
const graphics = new Uint8Array(readFileSync(new URL('assets/original/NINJA2.000', root)));
const musicStart = ((): number => {
  const r = createRunner(graphics);
  while (r.m.musicStartMs === null) r.advanceTo(r.m.time + 500);
  return r.m.musicStartMs;
})();

/** Non-black box of a picture of 1996 (raw/pictures), in its own pixels. */
function pictureBox(pic: number): [number, number, number, number] | null {
  const file = readFileSync(new URL(`raw/pictures/`, root).pathname + pictureFile(pic));
  const { width, height, rgba } = decodePng(file);
  let x0 = width, y0 = height, x1 = -1, y1 = -1;
  for (let y = 0; y < height; y++) for (let x = 0; x < width; x++) {
    const k = (y * width + x) * 4;
    if (rgba[k]! + rgba[k + 1]! + rgba[k + 2]! > 0) {
      x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x); y1 = Math.max(y1, y);
    }
  }
  return x1 < 0 ? null : [x0, y0, x1 + 1, y1 + 1];
}
const files = new Map<number, string>();
function pictureFile(pic: number): string {
  if (!files.size) {
    for (const f of readdirSync(new URL('raw/pictures/', root))) {
      const m = /^(\d+)_/.exec(f);
      if (m) files.set(Number(m[1]), f);
    }
  }
  return files.get(pic)!;
}

type Moment = { k: number; t: number; x: number; y: number; w: number; h: number };

/** When each listed picture is shown (the middle of its time on screen), and where. */
function moments(m: Match): Moment[] {
  const sc = timeline.scenes.find((s) => s.scene === m.scene)!;
  const r = createRunner(graphics);
  const seen = new Map<number, { a: number; b: number; x: number; y: number }>();
  const step = 1000 / 57.1;
  for (let ms = musicStart + sc.start * 1000; ms <= musicStart + sc.end * 1000; ms += step) {
    r.advanceTo(ms);
    const draws = (r.m.shown as unknown as { draws?: { pic: number; x: number; y: number }[] }).draws ?? [];
    const d = draws.find((q) => q.pic >= m.first && q.pic < m.first + m.count);
    if (!d) continue;
    const k = d.pic - m.first;
    const t = (ms - musicStart) / 1000;
    const e = seen.get(k);
    if (!e) seen.set(k, { a: t, b: t, x: d.x, y: d.y });
    else if (t - e.b < 0.1) e.b = t;      // the first time it is on screen, not a later return
  }
  return m.frames.filter((k) => seen.has(k)).map((k) => {
    const e = seen.get(k)!;
    return { k, t: +((e.a + e.b) / 2 + step / 2000).toFixed(3), x: e.x, y: e.y, w: r.m.width, h: r.m.height };
  });
}

/** The 1996 monitor at `s` seconds, RGBA at its own size. */
function original(s: number): { rgba: Uint8Array; w: number; h: number } {
  const r = createRunner(graphics);
  r.advanceTo(musicStart + s * 1000);
  const m = r.m;
  const rgba = new Uint8Array(m.width * m.height * 4);
  for (let i = 0; i < m.width * m.height; i++) {
    const c = m.front[i]!;
    for (let k = 0; k < 3; k++) rgba[i * 4 + k] = (m.palette[c * 3 + k]! << 2) | (m.palette[c * 3 + k]! >> 4);
    rgba[i * 4 + 3] = 255;
  }
  return { rgba, w: m.width, h: m.height };
}

/** Crop (in monitor pixels, box b) of an RGBA picture of size w x h covering the monitor, scaled to S. */
function crop(rgba: Uint8Array, w: number, h: number, mw: number, mh: number, b: number[]): Uint8Array {
  const cw = (b[2]! - b[0]!) * S, ch = (b[3]! - b[1]!) * S;
  const o = new Uint8Array(cw * ch * 4);
  for (let y = 0; y < ch; y++) for (let x = 0; x < cw; x++) {
    const mx = b[0]! + x / S, my = b[1]! + y / S;
    const sx = Math.min(w - 1, Math.max(0, Math.floor((mx / mw) * w)));
    const sy = Math.min(h - 1, Math.max(0, Math.floor((my / mh) * h)));
    o.set(rgba.subarray((sy * w + sx) * 4, (sy * w + sx) * 4 + 4), (y * cw + x) * 4);
  }
  return o;
}

const browser = await puppeteer.launch({
  executablePath: CHROME,
  headless: true,
  args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--mute-audio'],
  defaultViewport: { width: 960, height: 720 },
});
const blocks: { w: number; h: number; px: Uint8Array }[] = [];
try {
  for (const name of names) {
    const m = all[name]!;
    const ms = moments(m);
    // the box all the pictures cover, on the monitor
    let b = [1e9, 1e9, -1e9, -1e9];
    for (const q of ms) {
      const pb = pictureBox(m.first + q.k);
      if (!pb) continue;
      b = [Math.min(b[0]!, pb[0] + q.x), Math.min(b[1]!, pb[1] + q.y), Math.max(b[2]!, pb[2] + q.x), Math.max(b[3]!, pb[3] + q.y)];
    }
    const mw = ms[0]?.w ?? 320, mh = ms[0]?.h ?? 256;
    b = [Math.max(0, b[0]! - PAD), Math.max(0, b[1]! - PAD), Math.min(mw, b[2]! + PAD), Math.min(mh, b[3]! + PAD)].map(Math.round);
    const cw = (b[2]! - b[0]!) * S, ch = (b[3]! - b[1]!) * S;
    const G = 4;
    const bw = ms.length * (cw + G) - G, bh = ch * 2 + G;
    const px = new Uint8Array(bw * bh * 4);
    for (let k = 0; k < px.length; k += 4) { px[k] = px[k + 1] = px[k + 2] = 40; px[k + 3] = 255; }
    for (const [i, q] of ms.entries()) {
      const o = original(q.t);
      const top = crop(o.rgba, o.w, o.h, mw, mh, b);
      const page = await browser.newPage();
      await page.goto(`${URL_BASE}#t=${q.t}&freeze`, { waitUntil: 'load' });
      await page.waitForFunction('window.ninja3d && ninja3d.ready', { timeout: 60000, polling: 100 });
      await new Promise((r) => setTimeout(r, 2500));
      const shot = decodePng(Buffer.from(await page.screenshot({ type: 'png' })));
      await page.close();
      const bottom = crop(shot.rgba, shot.width, shot.height, mw, mh, b);
      for (let y = 0; y < ch; y++) {
        px.set(top.subarray(y * cw * 4, (y + 1) * cw * 4), (y * bw + i * (cw + G)) * 4);
        px.set(bottom.subarray(y * cw * 4, (y + 1) * cw * 4), ((y + ch + G) * bw + i * (cw + G)) * 4);
      }
      console.log(`${name} picture ${q.k} at ${q.t.toFixed(2)} s`);
    }
    blocks.push({ w: bw, h: bh, px });
  }
} finally {
  await browser.close();
}
const G = 12;
const sw = Math.max(...blocks.map((b) => b.w));
const sh = blocks.reduce((a, b) => a + b.h + G, -G);
const sheet = new Uint8Array(sw * sh * 4);
for (let k = 3; k < sheet.length; k += 4) sheet[k] = 255;
let oy = 0;
for (const b of blocks) {
  for (let y = 0; y < b.h; y++) sheet.set(b.px.subarray(y * b.w * 4, (y + 1) * b.w * 4), ((oy + y) * sw) * 4);
  oy += b.h + G;
}
writeFileSync(out, encodePng(sw, sh, sheet));
console.log(out);
