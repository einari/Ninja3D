// Runs the demo of 1996 headless to the credits and checks the bridge to 3D: every scene it shows has a
// shot, every clip and mark the shots ask for was built by Blender, and the display list is complete.
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { test } from 'node:test';
import { createRunner } from '../src/demo/demo.ts';
import type { Frame } from '../src/demo/machine.ts';

const root = new URL('../../../', import.meta.url);
const read = (p: string): string => readFileSync(new URL(p, root), 'utf8');
const graphics = new Uint8Array(readFileSync(new URL('assets/original/NINJA2.000', root)));

function run(): { frames: Frame[]; creditsAt: number; musicAt: number } {
  const r = createRunner(graphics);
  const frames: Frame[] = [];
  r.m.onShow = (f) => frames.push(f);
  while (r.m.creditsStartMs === null) r.advanceTo(r.m.time + 1000);
  r.advanceTo(r.m.time + 5000);
  return { frames, creditsAt: r.m.creditsStartMs!, musicAt: r.m.musicStartMs! };
}

const { frames, creditsAt, musicAt } = run();
const shotSources = readdirSync(new URL('apps/web/src/shots/', root)).map((f) => read(`apps/web/src/shots/${f}`)).join('\n');

test('the story ends where the capture of 1996 says', () => {
  const s = (creditsAt - musicAt) / 1000;
  assert.ok(Math.abs(s - 143.6) < 0.5, `credits at ${s.toFixed(2)} s`);
});

test('every scene the demo shows has a shot', () => {
  const scenes = new Set(frames.map((f) => f.scene));
  for (const scene of scenes) {
    assert.ok(shotSources.includes(`'${scene}'`), `no shot for scene ${scene}`);
  }
});

test('every frame of the story draws a known picture', () => {
  for (const f of frames) {
    if (f.scene === 'boot' || f.scene === 'Credits' || !f.draws.length) continue;
    assert.ok(f.draws.some((d) => d.pic >= 0), `${f.scene} at tick ${f.tick} draws nothing known`);
  }
});

test('the clips the shots pose exist', () => {
  for (const id of ['ninja', 'kid', 'mutant']) {
    const info = JSON.parse(read(`assets/characters/${id}.json`)) as { animations: { name: string }[] };
    const names = new Set(info.animations.map((a) => a.name));
    const re = new RegExp(`c\\.${id}[^;]*?\\.(?:pose|run)\\('([a-z-]+)'`, 'g');
    for (const m of shotSources.matchAll(re)) assert.ok(names.has(m[1]!), `${id} has no clip ${m[1]}`);
  }
});

test('the marks the shots ask for exist', () => {
  for (const m of shotSources.matchAll(/mark\('([a-z]+)', [`'](?:cam_|look_)?\$?\{?([a-z_]+)/g)) {
    const set = JSON.parse(read(`assets/sets/${m[1]}.json`)) as { marks: Record<string, unknown>; lamps: { name: string }[] };
    if (m[2] === 'name') continue;
    const known = m[2]! in set.marks || `cam_${m[2]}` in set.marks || set.lamps.some((l) => l.name === m[2]);
    assert.ok(known, `${m[1]} has no mark ${m[2]}`);
  }
});
