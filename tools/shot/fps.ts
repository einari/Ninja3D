// Frame times on the machine's GPU at a moment of the demo, playing: node tools/shot/fps.ts <seconds> [width height]
// Prints the median and 95th percentile frame time (ms) over 240 frames, active triangles and meshes.
import puppeteer from 'puppeteer-core';
const [sec = '10', W = '1280', H = '720'] = process.argv.slice(2);
const url = `${process.env.URL ?? 'http://localhost:5190/'}#t=${sec}&autostart`;
const b = await puppeteer.launch({ executablePath: process.env.CHROME ?? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless: true,
  args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required', '--mute-audio'] });
const p = await b.newPage();
await p.setViewport({ width: Number(W), height: Number(H) });
await p.goto(url, { waitUntil: 'load' });
await p.waitForFunction('window.ninja3d && window.ninja3d.ready', { timeout: 60000 });
await new Promise((r) => setTimeout(r, 2000));
const r = await p.evaluate(async () => {
  const w = window as unknown as { ninja3d: { stage: { scene: { getActiveIndices(): number; getActiveMeshes(): { length: number } } } } };
  const t: number[] = [];
  let last = performance.now();
  await new Promise<void>((res) => { let n = 0; const f = () => { const now = performance.now(); t.push(now - last); last = now; if (++n < 240) requestAnimationFrame(f); else res(); }; requestAnimationFrame(f); });
  t.sort((a, b) => a - b);
  const s = w.ninja3d.stage.scene;
  return { median: +t[t.length >> 1]!.toFixed(1), p95: +t[Math.floor(t.length * 0.95)]!.toFixed(1), tris: s.getActiveIndices() / 3, meshes: s.getActiveMeshes().length };
});
console.log(JSON.stringify(r));
await b.close();
