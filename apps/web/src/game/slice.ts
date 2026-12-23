import { Vector3, type Material } from '@babylonjs/core';

/** One material's share of a body: triangles in the body's own space */
export interface Part { pos: number[]; nor: number[]; uv: number[]; idx: number[]; mat: Material }
/** Stands for the paint of the inside, where a cut has laid it open */
export const CAP = { cap: true } as unknown as Material;

/**
 * Cut a body along the plane `n · p = d`: what lies on the side `n` points to, and the rest, each closed with a lid of the inside's paint
 * (`lid`; the outline of the cut is taken to be round about convex, which holds for boxes, drums and bags).
 */
export function slice(parts: Part[], n: Vector3, d: number, lid = true): [Part[], Part[]] {
  const out: [Part[], Part[]] = [[], []];
  const rim: Vector3[] = [];
  for (const p of parts) {
    const two = [0, 1].map((): Part => ({ pos: [], nor: [], uv: [], idx: [], mat: p.mat }));
    const maps = [new Map<number, number>(), new Map<number, number>()];
    const dist = (i: number): number => n.x * p.pos[i * 3]! + n.y * p.pos[i * 3 + 1]! + n.z * p.pos[i * 3 + 2]! - d;
    const old = (s: number, i: number): number => {
      let k = maps[s]!.get(i);
      if (k === undefined) {
        const q = two[s]!;
        k = q.pos.length / 3;
        for (let c = 0; c < 3; c++) { q.pos.push(p.pos[i * 3 + c]!); q.nor.push(p.nor[i * 3 + c]!); }
        q.uv.push(p.uv[i * 2]!, p.uv[i * 2 + 1]!);
        maps[s]!.set(i, k);
      }
      return k;
    };
    const mid = (s: number, i: number, j: number, t: number): number => {
      const q = two[s]!, k = q.pos.length / 3;
      const m = (a: number[], w: number, c: number): number => a[i * w + c]! + (a[j * w + c]! - a[i * w + c]!) * t;
      for (let c = 0; c < 3; c++) q.pos.push(m(p.pos, 3, c));
      for (let c = 0; c < 3; c++) q.nor.push(m(p.nor, 3, c));
      q.uv.push(m(p.uv, 2, 0), m(p.uv, 2, 1));
      return k;
    };
    for (let t = 0; t < p.idx.length; t += 3) {
      const v = [p.idx[t]!, p.idx[t + 1]!, p.idx[t + 2]!], h = v.map(dist);
      const up = h.map((x) => x >= 0);
      if (up[0] === up[1] && up[1] === up[2]) { const s = up[0] ? 0 : 1; two[s]!.idx.push(...v.map((i) => old(s, i))); continue; }
      const one = up[0] === up[1] ? 2 : up[0] === up[2] ? 1 : 0;           // the corner that is alone on its side
      const a = v[one]!, b = v[(one + 1) % 3]!, c = v[(one + 2) % 3]!, ha = h[one]!, hb = h[(one + 1) % 3]!, hc = h[(one + 2) % 3]!;
      const s = up[one] ? 0 : 1, o = 1 - s, tb = ha / (ha - hb), tc = ha / (ha - hc);
      const x = mid(s, a, b, tb), y = mid(s, a, c, tc);
      two[s]!.idx.push(old(s, a), x, y);
      const x2 = mid(o, a, b, tb), y2 = mid(o, a, c, tc), bb = old(o, b), cc = old(o, c);
      two[o]!.idx.push(x2, bb, cc, x2, cc, y2);
      const q = two[s]!.pos;
      rim.push(new Vector3(q[x * 3], q[x * 3 + 1], q[x * 3 + 2]), new Vector3(q[y * 3], q[y * 3 + 1], q[y * 3 + 2]));
    }
    two.forEach((q, s) => { if (q.idx.length) out[s]!.push(q); });
  }
  if (lid && rim.length > 2 && out[0].length && out[1].length) {
    const u = Vector3.Cross(Math.abs(n.y) < 0.9 ? Vector3.UpReadOnly : Vector3.RightReadOnly, n).normalize(), w = Vector3.Cross(n, u);
    const h = hull(rim.map((p): [number, number] => [Vector3.Dot(p, u), Vector3.Dot(p, w)]));
    if (h.length > 2) for (const s of [0, 1]) {
      const q: Part = { pos: [], nor: [], uv: [], idx: [], mat: CAP }, k = s ? 1 : -1;
      for (const [a, b] of h) {
        const p = u.scale(a).addInPlace(w.scale(b)).addInPlace(n.scale(d));
        q.pos.push(p.x, p.y, p.z);
        q.nor.push(n.x * k, n.y * k, n.z * k);
        q.uv.push(a, b);
      }
      for (let i = 1; i < h.length - 1; i++) q.idx.push(0, ...(s ? [i, i + 1] : [i + 1, i]));
      out[s]!.push(q);
    }
  }
  return out;
}

/** The outline round a set of points (Andrew's chain) */
function hull(p: [number, number][]): [number, number][] {
  p.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const half = (l: [number, number][]): [number, number][] => {
    const h: [number, number][] = [];
    for (const q of l) {
      while (h.length > 1) {
        const [a, b] = [h[h.length - 2]!, h[h.length - 1]!];
        if ((b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0]) > 1e-7) break;
        h.pop();
      }
      h.push(q);
    }
    h.pop();
    return h;
  };
  return [...half(p), ...half([...p].reverse())];
}

/** Break a body into about `n` pieces: the biggest is cut again and again, any way at all */
export function shatter(parts: Part[], n: number): Part[][] {
  const size = (l: Part[]): { c: Vector3; r: number } => {
    const lo = new Vector3(9, 9, 9), hi = new Vector3(-9, -9, -9);
    for (const p of l) for (let i = 0; i < p.pos.length; i += 3) { lo.minimizeInPlaceFromFloats(p.pos[i]!, p.pos[i + 1]!, p.pos[i + 2]!); hi.maximizeInPlaceFromFloats(p.pos[i]!, p.pos[i + 1]!, p.pos[i + 2]!); }
    return { c: lo.add(hi).scale(0.5), r: hi.subtract(lo).length() };
  };
  let all = [parts];
  for (let k = 0; k < n * 2 && all.length < n; k++) {
    all.sort((a, b) => size(b).r - size(a).r);
    const big = all[0]!, { c, r } = size(big);
    const v = new Vector3(Math.random() - 0.5, (Math.random() - 0.5) * 0.8, Math.random() - 0.5).normalize();
    const two = slice(big, v, Vector3.Dot(v, c) + (Math.random() - 0.5) * r * 0.16);
    if (two[0].length && two[1].length) all = [...two, ...all.slice(1)];
  }
  return all;
}
