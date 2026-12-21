// Scrub through the 1996 picture and the 3D one together: renders both at every STEP seconds of a scene (or
// a from..to range) into .scratch/scrub/<name>/ and writes an index.html with a slider, play/pause, speed,
// and the two layouts (side by side, one above the other, or the 3D laid over the original at half strength).
//   node tools/compare/scrub.ts <scene | from to> [name]        (needs `yarn dev` running)
//   STEP=0.1 W=480 OPEN=0 node tools/compare/scrub.ts surprise
//   EVAL='js' runs in the page before each picture (try a camera).
// Keys in the page: space plays, left/right step a frame, 1/2/3 the layouts.
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { execSync } from 'node:child_process';
import puppeteer from 'puppeteer-core';
import { createRunner } from '../../apps/web/src/demo/demo.ts';
import { decodePng, encodePng } from '../raw/png.ts';

const root = new URL('../../', import.meta.url);
const args = process.argv.slice(2);
const timeline = JSON.parse(readFileSync(new URL('raw/timeline.json', root), 'utf8')) as { scenes: { scene: string; start: number; end: number }[] };
let from: number, to: number, name: string;
if (!Number.isNaN(Number(args[0]))) {
  from = Number(args[0]);
  to = Number(args[1]);
  name = args[2] ?? `${from}-${to}`;
} else {
  const sc = timeline.scenes.find((x) => x.scene === args[0]);
  if (!sc) throw new Error(`no scene ${args[0]}; try one of ${timeline.scenes.map((x) => x.scene).join(' ')}`);
  from = sc.start;
  to = sc.end;
  name = args[1] ?? sc.scene;
}
const STEP = Number(process.env.STEP ?? 0.1);
const W = Number(process.env.W ?? 480);
const H = Math.round((W * 3) / 4);
const URL_BASE = process.env.URL ?? 'http://localhost:5190/';
const CHROME = process.env.CHROME ?? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const dir = new URL(`.scratch/scrub/${name}/`, root).pathname;
mkdirSync(dir, { recursive: true });

const graphics = new Uint8Array(readFileSync(new URL('assets/original/NINJA2.000', root)));
const musicStart = ((): number => {
  const r = createRunner(graphics);
  while (r.m.musicStartMs === null) r.advanceTo(r.m.time + 500);
  return r.m.musicStartMs;
})();
// (one runner, run forward: the demo can't go back, and a new one per picture would replay from the start)
let runner = createRunner(graphics);
function original(s: number): Uint8Array {
  if (runner.m.time > musicStart + s * 1000) runner = createRunner(graphics);
  runner.advanceTo(musicStart + s * 1000);
  const m = runner.m;
  const rgba = new Uint8Array(W * H * 4);
  for (let y = 0; y < H; y++)
    for (let x = 0; x < W; x++) {
      const c = m.front[Math.floor((y * m.height) / H) * m.width + Math.floor((x * m.width) / W)];
      for (let k = 0; k < 3; k++) rgba[(y * W + x) * 4 + k] = (m.palette[c * 3 + k] << 2) | (m.palette[c * 3 + k] >> 4);
      rgba[(y * W + x) * 4 + 3] = 255;
    }
  return rgba;
}
function scaled(png: Buffer): Uint8Array {
  const { width, height, rgba } = decodePng(png);
  const o = new Uint8Array(W * H * 4);
  for (let y = 0; y < H; y++)
    for (let x = 0; x < W; x++) {
      const s = (Math.floor((y * height) / H) * width + Math.floor((x * width) / W)) * 4;
      o.set(rgba.subarray(s, s + 4), (y * W + x) * 4);
    }
  return o;
}

const times: number[] = [];
for (let t = from; t < to - 1e-6; t += STEP) times.push(+t.toFixed(3));
const browser = await puppeteer.launch({
  executablePath: CHROME,
  headless: true,
  args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--mute-audio'],
  defaultViewport: { width: 800, height: 600 },
});
try {
  for (const [i, s] of times.entries()) {
    const page = await browser.newPage();
    await page.goto(`${URL_BASE}#t=${s}&freeze`, { waitUntil: 'load' });
    await page.waitForFunction('window.ninja3d && ninja3d.ready', { timeout: 60000, polling: 100 });
    await new Promise((r) => setTimeout(r, 1800));
    if (process.env.EVAL) { await page.evaluate(process.env.EVAL); await new Promise((r) => setTimeout(r, 500)); }
    const shot = Buffer.from(await page.screenshot({ type: 'png' }));
    await page.close();
    const n = String(i).padStart(3, '0');
    writeFileSync(`${dir}o${n}.png`, encodePng(W, H, original(s)));
    writeFileSync(`${dir}n${n}.png`, encodePng(W, H, scaled(shot)));
    process.stdout.write(`\r${i + 1}/${times.length} ${s.toFixed(2)}s `);
  }
} finally {
  await browser.close();
}
const html = `<!doctype html><meta charset=utf-8><title>${name}</title>
<style>body{background:#111;color:#ddd;font:14px sans-serif;margin:8px}#v{position:relative;display:inline-block}
#v.side{display:flex}#v.over{position:relative;width:${W}px;height:${H}px}#v.over img{position:absolute;left:0;top:0}#v.over #n{opacity:.5}
#v:not(.side):not(.over) img{display:block}img{width:${W}px;height:${H}px;image-rendering:pixelated}input[type=range]{width:${W * 2}px}button,select{font:inherit}</style>
<div id=v class=side><img id=o><img id=n></div>
<div><input id=s type=range min=0 max=${times.length - 1} value=0>
<button id=p>play</button> <select id=m><option value=side>side by side<option value=above>above<option value=over>overlay</select>
<select id=sp><option value=1>1x<option value=.5>0.5x<option value=.25>0.25x<option value=2>2x</select> <span id=t></span></div>
<script>
const T=${JSON.stringify(times)},s=document.getElementById('s'),o=document.getElementById('o'),n=document.getElementById('n'),v=document.getElementById('v'),t=document.getElementById('t'),p=document.getElementById('p');
const pad=i=>String(i).padStart(3,'0');for(let i=0;i<T.length;i++){new Image().src='o'+pad(i)+'.png';new Image().src='n'+pad(i)+'.png'}
function show(){const i=+s.value;o.src='o'+pad(i)+'.png';n.src='n'+pad(i)+'.png';t.textContent=T[i].toFixed(2)+' s  (frame '+i+'/'+(T.length-1)+')'}
s.oninput=show;show();let timer=null;
function play(){if(timer){clearInterval(timer);timer=null;p.textContent='play';return}p.textContent='pause';
 timer=setInterval(()=>{s.value=(+s.value+1)%T.length;show()},${Math.round(STEP * 1000)}/document.getElementById('sp').value)}
p.onclick=play;document.getElementById('sp').onchange=()=>{if(timer){play();play()}};
const lay=k=>{v.className=k==='side'?'side':k==='above'?'':'over';document.getElementById('m').value=k;if(k==='above')v.style.display='block'; else v.style.display=''};
document.getElementById('m').onchange=e=>lay(e.target.value);
onkeydown=e=>{if(e.key===' '){e.preventDefault();play()}else if(e.key==='ArrowRight'){s.value=Math.min(T.length-1,+s.value+1);show()}else if(e.key==='ArrowLeft'){s.value=Math.max(0,+s.value-1);show()}else if(e.key==='1')lay('side');else if(e.key==='2')lay('above');else if(e.key==='3')lay('over')};
</script>`;
writeFileSync(`${dir}index.html`, html);
console.log(`\n${dir}index.html`);
if (process.env.OPEN !== '0') execSync(`open "${dir}index.html"`);
