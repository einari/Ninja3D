// Run a piece of JavaScript in the frozen page at a moment and print what it returns (JSON):
//   node tools/compare/probe.ts <seconds> <file.js | 'js expression'>
// For fitting: unproject a pixel of the 320x256 screen to the ground, project joints, read the camera.
// The code sees `ninja3d` and these helpers: ground(px, py) -> [x, z] on the plane y = 0, screen(x, y, z) -> [px, py].
import { readFileSync, existsSync } from 'node:fs';
import puppeteer from 'puppeteer-core';

const [t = '80.5', code = ''] = process.argv.slice(2);
const src = existsSync(code) ? readFileSync(code, 'utf8') : code;
const browser = await puppeteer.launch({
  executablePath: process.env.CHROME ?? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless: true,
  args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--mute-audio'], defaultViewport: { width: 640, height: 480 },
});
try {
  const page = await browser.newPage();
  await page.goto(`${process.env.URL ?? 'http://localhost:5190/'}#t=${t}&freeze`, { waitUntil: 'load' });
  await page.waitForFunction('window.ninja3d && ninja3d.ready', { timeout: 90000, polling: 100 });
  await new Promise((r) => setTimeout(r, 2500));
  const out = await page.evaluate(`(() => {
    const st = ninja3d.stage, sc = st.scene, cam = sc.activeCamera, V = cam.position.constructor;
    const I = ninja3d.actors.ninja.root.getWorldMatrix().constructor.Identity();
    const vp = { x: 0, y: 0, width: 320, height: 256 };
    const screen = (x, y, z) => { const q = V.Project(new V(x, y, z), I, sc.getTransformMatrix(), vp); return [Math.round(q.x * 10) / 10, Math.round(q.y * 10) / 10]; };
    const ground = (px, py) => { const w = cam.getEngine().getRenderWidth(), h = cam.getEngine().getRenderHeight();
      const ray = sc.createPickingRay(px / 320 * w, py / 256 * h, I, cam); const k = -ray.origin.y / ray.direction.y; return [Math.round((ray.origin.x + ray.direction.x * k) * 100) / 100, Math.round((ray.origin.z + ray.direction.z * k) * 100) / 100]; };
    const r = (() => { ${src} })();
    return JSON.stringify(r);
  })()`);
  console.log(out);
} finally {
  await browser.close();
}
