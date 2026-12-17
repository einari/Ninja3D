/**
 * Headless Chrome harness for the demo.
 *
 *   node tools/shot/shot.ts <url> <out-prefix> [script]
 *
 * script: steps separated by ',' (or ';' or '||' when steps contain commas or semicolons)
 *   wait:<ms>          wait
 *   ready:             wait until the game's scene is loaded and running
 *   down:<Key>         key down (e.g. ArrowRight, Space, KeyX)
 *   up:<Key>           key up
 *   press:<Key>        press+release
 *   shot:<name>        screenshot to <out-prefix>-<name>.png
 *   eval:<js>          evaluate js in the page and print the result
 */
import puppeteer from 'puppeteer-core';

const [url = 'http://localhost:5180/', prefix = '/tmp/ninja3d-shot', script = 'wait:3000,shot:a'] = process.argv.slice(2);
const CHROME = process.env.CHROME ?? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';

const browser = await puppeteer.launch({
  executablePath: CHROME,
  headless: true,
  // GPU=1: the machine's real graphics (timings), otherwise software rendering (reproducible)
  args: [...(process.env.GPU ? ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] : ['--use-angle=swiftshader', '--enable-unsafe-swiftshader']), '--autoplay-policy=no-user-gesture-required', '--mute-audio'],
  defaultViewport: { width: 960, height: 720 },
});
const page = await browser.newPage();
const logs: string[] = [];
page.on('console', (m) => logs.push(`[${m.type()}] ${m.text()}`));
page.on('pageerror', (e) => logs.push(`[pageerror] ${(e as Error).message}`));
page.on('requestfailed', (r) => logs.push(`[requestfailed] ${r.url()}`));
page.on('response', (r) => { if (r.status() >= 400) logs.push(`[http ${r.status()}] ${r.url()}`); });
await page.goto(url, { waitUntil: 'load' });
try {
  for (const step of script.split(script.includes('||') ? '||' : script.includes(';') ? ';' : ',')) {
    const i = step.includes(':') ? step.indexOf(':') : step.length;
    const cmd = step.slice(0, i);
    const arg = step.slice(i + 1);
    switch (cmd) {
      case 'wait': await new Promise((r) => setTimeout(r, Number(arg))); break;
      case 'ready': await page.waitForFunction('window.ninja3d && ninja3d.ready', { timeout: 60000, polling: 50 }); break;
      case 'down': await page.keyboard.down(arg as never); break;
      case 'up': await page.keyboard.up(arg as never); break;
      case 'press': await page.keyboard.press(arg as never); break;
      case 'shot': await page.screenshot({ path: `${prefix}-${arg}.png` as `${string}.png` }); break;
      case 'eval': console.log('eval:', JSON.stringify(await page.evaluate(arg))); break;
    }
  }
} finally {
  console.log(logs.filter((l) => !l.includes('GPU stall')).slice(0, 60).join('\n'));
  await browser.close();
}
