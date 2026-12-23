// The story's clock (src/music.ts) against sounds that misbehave the way browsers' do: the story must never hang
// or leap, whatever the music does.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { StoryClock } from '../src/music.ts';

const FRAME = 1000 / 60;

/** A tune of 100 s that `heard` can bend: given the true second, the second it says it is at (undefined: silent) */
function sound(wall: () => number, heard: (t: number) => number | undefined = (t) => t) {
  let from: { at: number; wall: number } | undefined;
  const starts: number[] = [];
  return {
    starts,
    duration: 100,
    get playing() { return from !== undefined; },
    get time() { return from && heard(from.at + (wall() - from.wall) / 1000); },
    play(at: number) { from = { at, wall: wall() }; starts.push(at); },
    stop() { from = undefined; },
  };
}

function run(seconds: number, heard?: (t: number) => number | undefined, standStill?: number) {
  let wall = 5000;
  const tune = sound(() => wall, heard);
  const clock = new StoryClock(tune);
  clock.musicStart = 1000;
  clock.set(0);
  let last = clock.tick(wall);
  let worst = 0;
  let least = Infinity;
  for (let i = 0; i < seconds * 60; i++) {
    wall += standStill !== undefined && i === standStill * 60 ? 9000 : FRAME;
    const t = clock.tick(wall);
    worst = Math.max(worst, t - last);
    least = Math.min(least, t - last);
    last = t;
  }
  return { time: last, worst, least, starts: tune.starts };
}

const smooth = (r: ReturnType<typeof run>) => assert.ok(r.worst < 25 && r.least > 10, `steps ${r.least} .. ${r.worst} ms`);

test('the music starts with the first note and is left alone', () => {
  const r = run(120);
  smooth(r);
  assert.equal(r.starts.length, 1);
  assert.ok(Math.abs(r.time - 120000) < 50);
});

test('a tune that ends early, or claims to be at its end, does not move the story', () => {
  for (const heard of [(t: number) => (t > 80 ? undefined : t), (t: number) => (t > 80 ? 100 : t), (t: number) => Math.min(t, 80)]) {
    const r = run(120, heard);
    smooth(r);
    assert.ok(Math.abs(r.time - 120000) < 300, `${r.time}`);
  }
});

test('after the page stood still the story goes on from where it was, the music with it', () => {
  const r = run(50, undefined, 30);
  assert.ok(r.worst < 25);
  assert.equal(r.starts.length, 2);
  assert.ok(Math.abs(r.starts[1]! - 29) < 0.1, `${r.starts[1]}`);
});
