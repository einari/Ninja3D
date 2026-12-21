// Where a figure is on the screen, by numbers: the box of a 1996 sprite (its opaque pixels, where the demo draws
// it) beside the joints of our figure projected to the same 320x256 screen, moment by moment through a scene.
//   node tools/compare/boxes.ts <scene> <ninja|kid|mutant> [group] [FPS=10]
// `group` (aSEQ12_NINJA ...) picks the sprite when a scene draws several; default: the first a* group drawn.
// Prints, per moment: the picture, the sprite's box x0,y0-x1,y1, our joints' box (head, hands, feet), and how
// far ours is off: middle (dx), top (head against the box's top + 8) and bottom (lowest foot against the box's).
// A sprite that holds two figures (the chase) boxes both: use it for scenes with one figure, or read by colour.
// Needs `yarn dev` running.
import { readFileSync, readdirSync } from 'node:fs';
import puppeteer from 'puppeteer-core';
import { decodePng } from '../raw/png.ts';

const root = new URL('../../', import.meta.url);
const [scene, who, groupArg] = process.argv.slice(2);
const FPS = Number(process.env.FPS ?? 10);
const timeline = JSON.parse(readFileSync(new URL('raw/timeline.json', root), 'utf8')) as { scenes: { scene: string; start: number; end: number }[] };
const sc = timeline.scenes.find((s) => s.scene === scene);
if (!sc || !who) throw new Error('usage: boxes.ts <scene> <ninja|kid|mutant> [group]');
const files = readdirSync(new URL('raw/pictures/', root)).filter((f) => /^\d{3}_/.test(f));
const nameOf = new Map(files.map((f) => [Number(f.slice(0, 3)), f]));
const boxes = new Map<number, [number, number, number, number] | null>();
const sizes = new Map<number, [number, number]>();
function boxOf(pic: number): [number, number, number, number] | null {
  if (boxes.has(pic)) return boxes.get(pic)!;
  const img = decodePng(readFileSync(new URL(`raw/pictures/${nameOf.get(pic)}`, root)));
  let x0 = 1e9, y0 = 1e9, x1 = -1, y1 = -1;
  for (let y = 0; y < img.height; y++) for (let x = 0; x < img.width; x++) if (img.rgba[(y * img.width + x) * 4 + 3]! > 0) {
    if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y;
  }
  const b = x1 < 0 ? null : [x0, y0, x1, y1] as [number, number, number, number];
  sizes.set(pic, [img.width, img.height]);
  boxes.set(pic, b);
  return b;
}
const browser = await puppeteer.launch({ executablePath: process.env.CHROME ?? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless: true,
  args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--mute-audio'], defaultViewport: { width: 640, height: 480 } });
const page = await browser.newPage();
await page.goto(`${process.env.URL ?? 'http://localhost:5190/'}#t=${sc.start + 0.1}&freeze`, { waitUntil: 'load' });
await page.waitForFunction('window.ninja3d && ninja3d.ready', { timeout: 90000, polling: 100 });
console.log('   t     pic  sprite box            ours (joints)         dx   top  bottom   head     feet');
for (let t = sc.start + 0.05; t < sc.end; t += 1 / FPS) {
  await page.evaluate(`ninja3d.seek(${t})`);
  await new Promise((r) => setTimeout(r, 350));
  const got = JSON.parse(await page.evaluate(`(() => { const s = ninja3d.stage.scene; const m = s.getTransformMatrix(); const a = ninja3d.actors[${JSON.stringify(who)}];
    const draws = ninja3d.m.shown.draws.map((d) => ({ op: d.op, pic: d.pic, x: d.x, y: d.y }));
    if (!a || !a.root.isEnabled()) return JSON.stringify({ draws });
    const V3 = s.activeCamera.position.constructor; const I = a.root.getWorldMatrix().constructor.Identity();
    const out = {};
    for (const b of ['head', 'hips', 'hand.L', 'hand.R', 'foot.L', 'foot.R']) { const n = a.bone(b); if (!n) continue; n.computeWorldMatrix(true);
      const q = V3.Project(n.getAbsolutePosition(), I, m, { x: 0, y: 0, width: 320, height: 256 }); out[b] = [Math.round(q.x), Math.round(q.y)]; }
    return JSON.stringify({ draws, joints: out }); })()`) as string) as { draws: { op: string; pic: number; x: number; y: number }[]; joints?: Record<string, [number, number]> };
  const d = got.draws.find((x) => { const n = nameOf.get(x.pic) ?? ''; return groupArg ? n.includes(groupArg) : /^\d{3}_a/.test(n); });
  let line = `${t.toFixed(2).padStart(7)} `;
  let sb: [number, number, number, number] | null = null;
  if (d) {
    const b = boxOf(d.pic);
    // a sprite lands at x,y; a layer shows the window of the picture that starts at x,y - but a picture no bigger
    // than the screen has no such window (the landing gives 20 for all its layers: only the tall ones scroll)
    const size = sizes.get(d.pic)!;
    const dx = d.op === 'sprite' ? d.x : -Math.max(0, Math.min(d.x, size[0] - 320));
    const dy = d.op === 'sprite' ? d.y : -Math.max(0, Math.min(d.y, size[1] - 256));
    if (b) sb = [b[0] + dx, b[1] + dy, b[2] + dx, b[3] + dy];
    line += `${String(d.pic).padStart(4)}  ${sb ? sb.join(',').padEnd(20) : 'empty'.padEnd(20)}`;
  } else line += '   -  ' + ''.padEnd(20);
  const j = got.joints;
  if (j) {
    const pts = Object.values(j);
    const ob = [Math.min(...pts.map((p) => p[0])), Math.min(...pts.map((p) => p[1])), Math.max(...pts.map((p) => p[0])), Math.max(...pts.map((p) => p[1]))];
    line += `  ${ob.join(',').padEnd(20)}`;
    if (sb) {
      const feet = Math.max(j['foot.L']?.[1] ?? -1e9, j['foot.R']?.[1] ?? -1e9);
      line += `${String(Math.round((ob[0] + ob[2]) / 2 - (sb[0] + sb[2]) / 2)).padStart(5)}${String(j.head![1] - (sb[1] + 8)).padStart(6)}${String(feet - sb[3]).padStart(6)}`;
    } else line += ''.padEnd(17);
    line += `   ${j.head!.join(',')}  ${j['foot.L']?.join(',')} ${j['foot.R']?.join(',')}`;
  } else line += '  (not shown)';
  console.log(line);
}
await browser.close();
