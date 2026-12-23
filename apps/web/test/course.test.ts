import assert from 'node:assert/strict';
import { test } from 'node:test';
import { COMER, Course, JUMP, KIND, type Item } from '../src/game/course.ts';

const seeded = (s: number) => () => { s = (s * 16807 + 11) % 2147483647; return s / 2147483647; };
/** The runner's own speed along the street (runner.ts) */
const speed = (x: number, hard: number): number => (9.5 + 6.5 * Math.min(1, x / 1700)) * hard;

test('there is always a way through the chase', () => {
  for (let seed = 1; seed <= 60; seed++) for (const hard of [0.88, 1, 1.12]) {
    const c = new Course(seeded(seed * 7919)), items: Item[] = [], way: Course['way'] = [];
    while (c.x < 4000) { items.push(...c.next(speed(c.x, hard), Math.min(1, c.x / 1900))); way.push(c.way.at(-1)!); }
    for (const [i, w] of way.entries()) {
      const from = way[i - 1], v = speed(w.x, hard), x0 = from?.x ?? 0;
      assert.ok(!from || Math.abs(from.lane - w.lane) <= 1, 'one lane at a time');
      // time enough between two rows: to come down from a jump and to step aside
      assert.ok(w.x - x0 > v * (JUMP.time + 0.25), `rows too close at ${w.x}`);
      for (const it of items) {
        const k = KIND[it.kind]!;
        if (k.way === 'disc' || k.way === 'gift' || it.lane !== w.lane) continue;
        const a = it.x - k.half, b = it.x + k.half;
        if (k.way === 'comer') { assert.ok(Math.abs(it.x - w.x) > 0.1, 'a car comes along the way through'); continue; }
        // from a little after the last row till this one the lane is his; what stands in it can be jumped over or slid under
        if (b > x0 + 1.5 && a < w.x + 0.5) assert.ok((k.way === 'low' || k.way === 'high') && Math.abs(it.x - w.x) < 0.01 && w.how === k.way, `${it.kind} at ${it.x} in the way to ${w.x} (seed ${seed})`);
      }
    }
    // a car that comes does not drive through what stands in its lane
    for (const q of items.filter((i) => i.kind === 'comer')) {
      const v = speed(q.x, hard), far = q.x + (COMER.speed * COMER.from) / v;
      for (const it of items) if (it !== q && it.lane === q.lane && !/disc|gift/.test(KIND[it.kind]!.way)) assert.ok(it.x + KIND[it.kind]!.half < q.x - 1 || it.x - KIND[it.kind]!.half > far, `${it.kind} where a car comes (${it.x}, ${q.x}..${far})`);
    }
  }
});

test('the first stretch is clear, and there are discs and gifts', () => {
  const c = new Course(seeded(5)), items: Item[] = [];
  while (c.x < 2000) items.push(...c.next(speed(c.x, 1), Math.min(1, c.x / 1900)));
  const ways = (w: string): Item[] => items.filter((i) => KIND[i.kind]!.way === w);
  assert.ok(Math.min(...items.filter((i) => !/disc|gift/.test(KIND[i.kind]!.way)).map((i) => i.x)) >= 60);
  assert.ok(ways('disc').length > 250);
  assert.ok(ways('gift').length >= 6 && new Set(ways('gift').map((i) => i.kind)).size >= 3);
  for (const w of ['low', 'high', 'block', 'ramp', 'comer']) assert.ok(ways(w).length > 3, w);
});
