// Runs the demo of 1996 headless, the way the web app runs it unseen, and writes down what it shows:
// for every scene its start and end against the music, and every picture it draws, how and where.
// That is the time table the 3D shots are built against.
//   node tools/raw/timeline.ts            writes raw/timeline.json and prints a table
import { readFileSync, writeFileSync } from 'node:fs';
import { createRunner } from '../../apps/web/src/demo/demo.ts';
import type { Frame } from '../../apps/web/src/demo/machine.ts';

const root = new URL('../../', import.meta.url);
const pictures: { index: number; name: string }[] = JSON.parse(readFileSync(new URL('raw/pictures/index.json', root), 'utf8'));
const runner = createRunner(new Uint8Array(readFileSync(new URL('assets/original/NINJA2.000', root))));
const m = runner.m;

interface Use { op: string; group: string; pics: number[]; x: [number, number]; y: [number, number] }
interface Scene { scene: string; start: number; end: number; frames: number; ticks: [number, number]; uses: Use[] }
const scenes: Scene[] = [];
let musicStart = 0;

m.onShow = (frame: Frame) => {
  let scene = scenes.at(-1);
  if (!scene || scene.scene !== frame.scene) {
    scene = { scene: frame.scene, start: frame.time, end: frame.time, frames: 0, ticks: [frame.tick, frame.tick], uses: [] };
    scenes.push(scene);
  }
  scene.end = frame.time;
  scene.frames++;
  scene.ticks[1] = frame.tick;
  for (const d of frame.draws) {
    const group = d.pic < 0 ? '(raw)' : pictures[d.pic].name.split('+')[0];
    let use = scene.uses.find((u) => u.op === d.op && u.group === group);
    if (!use) {
      use = { op: d.op, group, pics: [], x: [d.x, d.x], y: [d.y, d.y] };
      scene.uses.push(use);
    }
    if (!use.pics.includes(d.pic)) use.pics.push(d.pic);
    use.x = [Math.min(use.x[0], d.x), Math.max(use.x[1], d.x)];
    use.y = [Math.min(use.y[0], d.y), Math.max(use.y[1], d.y)];
  }
};

while (m.creditsStartMs === null) {
  runner.advanceTo(m.time + 1000);
}
musicStart = m.musicStartMs ?? 0;
const s = (ms: number): number => Math.round((ms - musicStart) / 10) / 100;
const out = scenes.map((sc, i) => ({
  ...sc,
  start: s(sc.start),
  // A scene lasts until the next one shows its first frame.
  end: s(scenes[i + 1]?.start ?? m.creditsStartMs!),
  uses: sc.uses.map((u) => ({ ...u, pics: u.pics.sort((a, b) => a - b) })),
}));
out.push({ scene: 'credits', start: s(m.creditsStartMs!), end: s(m.creditsStartMs!) + 48, frames: 0, ticks: [0, 0], uses: [] });
writeFileSync(new URL('raw/timeline.json', root), JSON.stringify({ musicLatencyMs: 720, tickHz: 57.1, scenes: out }, null, 1));
for (const sc of out) {
  const uses = sc.uses.map((u) => `${u.op}:${u.group}[${u.pics.length}]`).join(' ');
  console.log(`${sc.start.toFixed(2).padStart(7)} ${sc.end.toFixed(2).padStart(7)}  ${sc.scene.padEnd(13)} ${uses}`);
}
