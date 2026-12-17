"""Surfaces with relief for the sets: colour, normal and roughness from one height field.

Every function returns a dict for ``Env.mat(..., **surface)``: ``image``, ``normal``
and ``orm``.  All of them tile.  Rows run bottom to top (v up).  Heights are in
metres for a texture that covers ``tile`` metres, so the relief is true to scale.
"""
from __future__ import annotations

import functools
import math

import numpy as np

from .paint import rgb
from .sculpt import np_image, smoothstep

N = 1024


def _uv(n=None):
    n = n or N
    a = (np.arange(n) + 0.5) / n
    return np.meshgrid(a, a)


def noise(f, seed, n=None, u=None, v=None, fy=None):
    """Tiling value noise with ``f`` cells across, -1..1"""
    if u is None:
        u, v = _uv(n)
    fy = fy or f
    g = np.random.default_rng(seed).random((fy, f)).astype(np.float32) * 2 - 1
    x, y = (u % 1.0) * f, (v % 1.0) * fy
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    s, t = x - i, y - j
    s, t = s * s * s * (s * (s * 6 - 15) + 10), t * t * t * (t * (t * 6 - 15) + 10)
    at = lambda a, b: g[b % fy, a % f]
    return (at(i, j) * (1 - s) + at(i + 1, j) * s) * (1 - t) + (at(i, j + 1) * (1 - s) + at(i + 1, j + 1) * s) * t


def fbm(f, seed, o=5, gain=0.5, u=None, v=None, fy=None):
    s, a, tot = 0.0, 1.0, 0.0
    for k in range(o):
        s = s + a * noise(f * 2 ** k, seed + k * 17, u=u, v=v, fy=(fy or f) * 2 ** k)
        tot += a
        a *= gain
    return s / tot


def ridged(f, seed, o=5, u=None, v=None):
    s, a, tot = 0.0, 1.0, 0.0
    for k in range(o):
        s = s + a * (1 - np.abs(noise(f * 2 ** k, seed + k * 17, u=u, v=v)))
        tot += a
        a *= 0.5
    return s / tot


def voronoi(nx, ny, seed, jitter=0.8, u=None, v=None):
    """Tiling cells: distance to the border, cell id, offset from the centre"""
    if u is None:
        u, v = _uv()
    P = np.random.default_rng(seed).random((ny, nx, 2)) * jitter + (1 - jitter) / 2
    x, y = (u % 1.0) * nx, (v % 1.0) * ny
    ci, cj = np.floor(x).astype(int), np.floor(y).astype(int)
    best = np.full(x.shape, 9.0)
    bx, by, cid = np.zeros(x.shape), np.zeros(x.shape), np.zeros(x.shape, int)
    cand = []
    for dj in (-2, -1, 0, 1, 2):
        for di in (-2, -1, 0, 1, 2):
            i, j = ci + di, cj + dj
            p = P[j % ny, i % nx]
            dx, dy = i + p[..., 0] - x, j + p[..., 1] - y
            d = dx * dx + dy * dy
            cand.append((dx, dy, d))
            c = d < best
            best = np.where(c, d, best)
            bx, by = np.where(c, dx, bx), np.where(c, dy, by)
            cid = np.where(c, (j % ny) * nx + i % nx, cid)
    edge = np.full(x.shape, 9.0)
    for dx, dy, d in cand:
        ex, ey = dx - bx, dy - by
        ln = np.sqrt(ex * ex + ey * ey)
        with np.errstate(divide='ignore', invalid='ignore'):
            e = ((dx + bx) * ex + (dy + by) * ey) / (2 * ln)
        edge = np.where(ln > 1e-6, np.minimum(edge, e), edge)
    return edge, cid, bx, by


def pick(cid, seed, n=4096):
    return np.random.default_rng(seed).random(n)[cid % n]


def mix(a, b, t):
    a = rgb(a) if isinstance(a, str) else a
    b = rgb(b) if isinstance(b, str) else b
    return a + (b - a) * np.clip(t, 0, 1)[..., None]


def finish(name, col, h, tile, rough=0.85, metal=0.0, ao=0.6, strength=1.0):
    """``h`` in metres; crevices are darkened by ``ao``"""
    px = tile / h.shape[1]
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * px) * strength
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * px) * strength
    ln = np.sqrt(dx * dx + dy * dy + 1)
    nrm = np.stack([-dx / ln, -dy / ln, 1 / ln], -1) * 0.5 + 0.5
    if ao:
        # how far the point lies below its surroundings
        b = h.copy()
        for r in (2, 5, 11, 23):
            b = (b + np.roll(b, r, 0) + np.roll(b, -r, 0) + np.roll(b, r, 1) + np.roll(b, -r, 1)) / 5
        k = np.clip((b - h) / (tile * 0.006), -0.5, 1.2)
        col = col * (1 - ao * np.maximum(k, 0) * 0.75 + ao * 0.22 * np.maximum(-k, 0))[..., None]
    one = np.ones(h.shape)
    orm = np.stack([one, np.clip(rough * one, 0.08, 1), np.clip(metal * one, 0, 1)], -1)
    return dict(image=np_image(name, col.astype(np.float32)), normal=np_image(name + '_n', nrm.astype(np.float32), srgb=False),
                orm=np_image(name + '_r', orm[::4, ::4].astype(np.float32), srgb=False))


# ------------------------------------------------------------------ the ground

def cobbles(name='s_cobbles', tile=4.0, stone=('#8a5262', '#74465c', '#986068', '#644056', '#805450'), gap='#341c28', seed=3, n=15, wet=0.3):
    """Worn, rounded field stones set in earth"""
    u, v = _uv()
    w = fbm(6, seed, 3) * 0.012
    e, cid, bx, by = voronoi(n, int(n * 1.35), seed, 0.72, u + w, v + np.roll(w, 99, 0))
    r = smoothstep(0.03, 0.42, e)
    tone = pick(cid, seed + 1)
    tx, ty = pick(cid, seed + 2) - 0.5, pick(cid, seed + 3) - 0.5
    up = pick(cid, seed + 4)
    fine, mid = fbm(64, seed + 5, 4), fbm(10, seed + 6, 4)
    sunk = smoothstep(0.1, 0.55, fbm(3, seed + 8, 3))                             # trodden full of dirt here and there
    h = r ** 0.55 * (0.026 + 0.016 * up) + (tx * bx + ty * by) * 0.022 * r + fine * 0.0022 + mid * 0.002 * r
    earth = 0.012 + 0.006 * fbm(24, seed + 7, 4) + 0.022 * sunk
    d = smoothstep(-0.004, 0.004, h - earth)
    k = pick(cid, seed + 9) * len(stone)
    P = np.array([rgb(c) for c in stone])
    col = P[np.floor(k).astype(int) % len(stone)] * (0.72 + 0.5 * tone)[..., None]
    col = col * (0.9 + 0.22 * mid + 0.2 * fine)[..., None]
    col = mix(col, '#e0a8a8', 0.28 * smoothstep(0.75, 1.0, r) * (0.5 + 0.5 * mid))
    dirt = mix(gap, '#5c3440', 0.5 + 0.7 * fbm(30, seed + 11, 4) + 0.35 * sunk)
    col = mix(dirt, col, d)
    H = np.maximum(h, earth)
    puddle = smoothstep(0.25, 0.5, fbm(2, seed + 12, 3) + 0.0) * wet
    return finish(name, col, H, tile, rough=0.9 - 0.22 * d * smoothstep(0.6, 1, r) - 0.45 * puddle, ao=0.9)


def flags(name='s_flags', tile=3.0, stone='#a87468', dark='#5a3440', seed=5, nx=4, ny=3):
    """Big worn paving slabs with chipped corners"""
    h, cid, e = _courses(nx, ny, seed, tile, joint=0.012, rnd=0.03, wobble=0.006)
    tone = pick(cid, seed + 1)
    m, f = fbm(5, seed + 2, 5), fbm(48, seed + 3, 4)
    H = h * 0.022 + (pick(cid, seed + 5) - 0.5) * 0.008 * h + 0.002 * f + 0.003 * m
    cr = _cracks(seed + 6, 4, 0.006) * smoothstep(0.4, 0.5, pick(cid, seed + 7))
    H = H - 0.006 * cr
    col = mix(stone, dark, 0.45 - 0.4 * tone - 0.7 * m)
    col = mix(col, '#e0b0a0', 0.25 * smoothstep(0.1, 0.6, m + f * 0.5))
    col = mix('#24121a', col, smoothstep(0.05, 0.5, h)) * (1 - 0.6 * cr)[..., None]
    return finish(name, col * (1 + 0.16 * f)[..., None], H, tile, rough=0.82, ao=0.7)


def debris(name='s_debris', tile=2.4, stone=('#a06a5c', '#7c4a48', '#b88470', '#5c3a40'), seed=7):
    """Ground covered in broken stone and dust"""
    H, col = np.zeros((N, N)), mix('#4a2a30', '#6c4440', 0.5 + fbm(8, seed, 5))
    H += 0.004 * fbm(20, seed + 1, 4)
    P = np.array([rgb(c) for c in stone])
    for k, (n, hh) in enumerate(((34, 0.012), (17, 0.026), (9, 0.05))):
        e, cid, bx, by = voronoi(n, n, seed + 10 * k, 0.95)
        on = pick(cid, seed + 3 + k) < (0.75, 0.6, 0.4)[k]
        tx, ty = pick(cid, seed + 4 + k) - 0.5, pick(cid, seed + 5 + k) - 0.5
        s = (smoothstep(0.02, 0.16, e) ** 0.7 * hh + (tx * bx + ty * by) * hh * 1.5) * on
        c = P[(pick(cid, seed + 6 + k) * len(stone)).astype(int)] * (0.7 + 0.5 * pick(cid, seed + 7 + k))[..., None]
        top = s > H
        col = np.where(top[..., None], c, col)
        H = np.maximum(H, s)
    col = col * (1 + 0.25 * fbm(60, seed + 9, 3))[..., None]
    return finish(name, col, H, tile, rough=0.95, ao=1.0)


# ------------------------------------------------------------------ walls

def _cracks(seed, f=3, width=0.006):
    """Thin branching cracks, a few"""
    u, v = _uv()
    w = fbm(8, seed + 1, 4) * 0.05
    n = np.abs(fbm(f, seed, 3, u=u + w, v=v + np.roll(w, 60, 1)))
    keep = smoothstep(0.1, 0.35, fbm(f, seed + 5, 2))
    return smoothstep(width * 2.2, 0.0, n) * keep


def _courses(nx, ny, seed, tile, joint=0.01, rnd=0.02, wobble=0.004, uneven=0.45):
    """Coursed blocks: rounded height 0..1, block id, distance to the joint (m)"""
    rg = np.random.default_rng(seed)
    u, v = _uv()
    u = u + fbm(10, seed + 1, 4) * wobble
    v = v + fbm(10, seed + 2, 4) * wobble
    hs = 1 + uneven * (rg.random(ny) * 2 - 1)
    ys = np.concatenate([[0], np.cumsum(hs)]) / hs.sum()
    vm = v % 1.0
    j = np.clip(np.searchsorted(ys, vm, side='right') - 1, 0, ny - 1)
    dv = np.minimum(vm - ys[j], ys[j + 1] - vm) * tile
    du, cid = np.zeros(u.shape), np.zeros(u.shape, int)
    for r in range(ny):
        m = j == r
        ws = 1 + uneven * 1.3 * (rg.random(nx) * 2 - 1) * 0.75
        xs = np.concatenate([[0], np.cumsum(ws)]) / ws.sum()
        um = (u[m] + rg.random()) % 1.0
        i = np.clip(np.searchsorted(xs, um, side='right') - 1, 0, nx - 1)
        du[m] = np.minimum(um - xs[i], xs[i + 1] - um) * tile
        cid[m] = r * nx + i
    # rounded corners
    a, b = np.maximum(rnd + joint - du, 0), np.maximum(rnd + joint - dv, 0)
    e = rnd + joint - np.sqrt(a * a + b * b)
    e = np.where((a > 0) & (b > 0), e, np.minimum(du, dv)) - joint
    return smoothstep(-0.2 * rnd, rnd, e) ** 0.8, cid, e


def masonry(name='s_masonry', tile=3.0, stone=('#8a5a38', '#6c4630', '#a67448', '#58382c', '#7c5a44'), mortar='#2c1a16', seed=11, nx=7, ny=11, burnt=0.3, relief=0.028):
    """Old rubble masonry in courses, each stone its own colour and tilt"""
    h, cid, e = _courses(nx, ny, seed, tile, joint=0.009, rnd=0.028, wobble=0.008)
    P = np.array([rgb(c) for c in stone])
    m, f = fbm(9, seed + 2, 5), fbm(50, seed + 3, 4)
    tone = pick(cid, seed + 4)
    H = h * relief * (0.6 + 0.7 * pick(cid, seed + 5)) + h * (0.008 * m + 0.003 * f) + (1 - h) * 0.003 * f
    chips = smoothstep(0.35, 0.6, fbm(14, seed + 8, 3))
    H = H - 0.010 * chips * h
    col = P[(pick(cid, seed + 6) * len(stone)).astype(int) % len(stone)] * (0.65 + 0.6 * tone)[..., None]
    col = col * (1 + 0.28 * m + 0.22 * f)[..., None]
    col = mix(col, '#e8b07c', 0.22 * smoothstep(0.6, 1.0, h) * smoothstep(0.0, 0.5, m))
    col = mix(mix(mortar, '#5c3c30', 0.4 + 0.8 * f), col, smoothstep(0.1, 0.5, h))
    col = mix(col, '#140a0a', burnt * smoothstep(-0.1, 0.5, fbm(3, seed + 9, 4)))
    return finish(name, col, H, tile, rough=0.9, ao=1.0)


def bricks(name='s_bricks', tile=2.4, base='#8c4a34', mortar='#3c2824', seed=13, nx=9, ny=30):
    u, v = _uv()
    rg = np.random.default_rng(seed)
    uu, vv = u + fbm(12, seed, 4) * 0.0018, v + fbm(12, seed + 1, 4) * 0.0018
    r = np.floor((vv % 1) * ny).astype(int)
    x = (uu * nx + 0.5 * (r % 2)) % nx
    i = np.floor(x).astype(int)
    du = np.minimum(x - i, 1 - x + i) * tile / nx
    fv = (vv * ny) % 1.0
    e = np.minimum(du, np.minimum(fv, 1 - fv) * tile / ny)
    cid = r * nx + i
    h = smoothstep(0.003, 0.011, e)
    m, f = fbm(8, seed + 2, 5), fbm(64, seed + 3, 4)
    gone = pick(cid, seed + 4) < 0.05
    h = np.where(gone, h * 0.15, h)
    H = h * (0.012 + 0.008 * pick(cid, seed + 5)) + 0.0022 * f * h
    col = rgb(base) * (0.6 + 0.65 * pick(cid, seed + 6))[..., None]
    col = np.where((pick(cid, seed + 7) < 0.2)[..., None], col * 0.5, col)
    col = col * (1 + 0.2 * f + 0.25 * m)[..., None]
    col = mix(mix(mortar, '#6a4c40', 0.4 + f), col, h)
    return finish(name, col, H, tile, rough=0.9, ao=0.9)


def stucco(name='s_stucco', tile=5.0, base='#b4683e', light='#d88c54', stain='#5c2c22', seed=17, bare=0.3, under=None):
    """Old render: washed-out colour, long stains, fine cracks, and islands where the wall shows"""
    u, v = _uv()
    big, m, f = fbm(3, seed, 5), fbm(9, seed + 1, 5), fbm(70, seed + 2, 4)
    runs = fbm(40, seed + 3, 4, fy=2)
    col = mix(base, light, 0.35 + 1.1 * big)
    col = mix(col, stain, 0.5 * smoothstep(0.0, 0.55, runs + 0.4 * big) + 0.35 * smoothstep(0.1, 0.5, -m))
    trowel = fbm(16, seed + 4, 4, fy=8)
    H = 0.02 + 0.0035 * trowel + 0.0012 * f + 0.002 * m
    cr = _cracks(seed + 7, 3, 0.005)
    H = H - 0.005 * cr
    col = col * (1 + 0.10 * f + 0.1 * trowel)[..., None] * (1 - 0.55 * cr)[..., None]
    if bare:
        mh, cid, _ = _courses(12, 18, seed + 20, tile, joint=0.009, rnd=0.026, wobble=0.006)
        g = fbm(4, seed + 8, 5) + 0.10 * fbm(30, seed + 9, 3)
        t = np.quantile(g, 1 - bare * 0.45)
        k = smoothstep(t - 0.004, t + 0.012, g)
        P = np.array([rgb(c) for c in (under or ('#8a5638', '#6c4030', '#a06a44', '#543028'))])
        wc = P[(pick(cid, seed + 21) * len(P)).astype(int) % len(P)] * (0.7 + 0.5 * pick(cid, seed + 22))[..., None] * (1 + 0.25 * f + 0.2 * m)[..., None]
        wc = mix('#2c1814', wc, smoothstep(0.1, 0.5, mh))
        H = H * (1 - k) + k * (mh * 0.014 - 0.012 + 0.002 * f)
        lip = np.exp(-((g - t + 0.012) / 0.016) ** 2)                               # light broken edge of the render
        col = mix(mix(col, '#f0b888', 0.5 * lip), wc, k)
    return finish(name, col, H, tile, rough=0.92, ao=0.8)


def dressed(name='s_dressed', tile=1.5, base='#c48a60', dark='#6a3c30', seed=19):
    """Cut stone for frames, cornices and corner stones: pitted, chipped, weathered"""
    m, f = fbm(6, seed, 5), fbm(60, seed + 1, 4)
    pits = smoothstep(0.25, 0.5, fbm(34, seed + 2, 3))
    H = 0.004 * m + 0.0015 * f - 0.005 * pits
    cr = _cracks(seed + 4, 3, 0.005)
    col = mix(base, dark, 0.4 - 0.9 * m + 0.4 * pits)
    col = mix(col, '#f0c49a', 0.4 * smoothstep(0.1, 0.6, m)) * (1 + 0.14 * f)[..., None] * (1 - 0.5 * cr)[..., None]
    return finish(name, col, H - 0.004 * cr, tile, rough=0.88, ao=0.6)


def rock(name='s_rock', tile=1.6, base='#9a6448', dark='#4a2a28', light='#d89c70', seed=23):
    """Broken stone: facets and fractures"""
    u, v = _uv()
    w = fbm(5, seed, 4) * 0.05
    H = np.zeros((N, N))
    tone = np.zeros((N, N))
    for k, (n, a) in enumerate(((4, 0.05), (9, 0.02))):
        e, cid, bx, by = voronoi(n, n, seed + k, 0.95, u + w, v + np.roll(w, 70, 0))
        H += ((pick(cid, seed + 2 + k) - 0.5) * bx + (pick(cid, seed + 5 + k) - 0.5) * by) * a * 1.6 + smoothstep(0.0, 0.05, e) * a * 0.16
        tone += (pick(cid, seed + 7 + k) - 0.5) * (0.7, 0.35)[k]
    r, f = ridged(6, seed + 9, 5) - 0.7, fbm(50, seed + 10, 4)
    H += 0.014 * r + 0.0025 * f
    col = mix(base, dark, 0.35 - 0.9 * tone - 1.2 * r)
    col = mix(col, light, 0.45 * smoothstep(0.1, 0.5, tone + r)) * (1 + 0.22 * f)[..., None]
    return finish(name, col, H, tile, rough=0.9, ao=0.8)


# ------------------------------------------------------------------ wood, metal, the rest

def wood(name='s_wood', tile=1.6, base='#6a4226', dark='#24120c', seed=29, n=7, vertical=True, gap=0.006, paint=None, wear=0.5):
    u, v = _uv()
    if not vertical:
        u, v = v, u
    k = np.floor(u * n).astype(int) % n
    fu = (u * n) % 1.0
    rg = np.random.default_rng(seed)
    off = rg.random(n)[k]
    tone = rg.random(n)[k]
    e = np.minimum(fu, 1 - fu) * tile / n
    vv = v + off
    bend = fbm(4, seed + 1, 3, u=u, v=vv) * 0.05 + 0.012 * noise(3, seed + 8, u=u, v=vv)
    g = fbm(n * 12, seed + 2, 4, u=u + bend, v=vv, fy=3)                              # long grain
    ring = np.sin((fu + bend * 9 + off * 7) * 34) * 0.5 + 0.5
    f = fbm(90, seed + 3, 3, u=u, v=vv, fy=12)
    plank = smoothstep(0.0, gap * 2.2, e - gap * 0.3)
    warp = (rg.random(n)[k] - 0.5) * 0.006
    H = plank * (0.012 + warp + 0.0032 * g + 0.0012 * ring + 0.001 * f)
    col = mix(base, dark, 0.45 - 0.5 * tone - 0.8 * g + 0.18 * ring) * (1 + 0.2 * f)[..., None]
    rough = 0.86
    if paint:
        p = smoothstep(wear - 0.6, wear - 0.5, -(fbm(7, seed + 4, 5) + 0.35 * g))
        col = mix(col, mix(paint, '#0a1410', 0.2 - 0.5 * g + 0.2 * (0.5 - tone)), p)
        H = H + 0.0012 * p * plank
        rough = 0.86 - 0.3 * p
    for y in (0.08, 0.58):                                                             # nails with their rust
        d = np.hypot((fu - 0.5) * tile / n, ((vv - y + 0.5) % 1.0 - 0.5) * tile)
        col = mix(col, '#1a1012', smoothstep(0.009, 0.006, d))
        col = mix(col, '#3a1a10', 0.4 * smoothstep(0.03, 0.0, d))
    col = mix('#0a0506', col, plank)
    return finish(name, col, H, tile, rough=rough, ao=0.7)


def metal(name='s_metal', tile=1.4, base='#2c5a4a', rust='#7c3c1a', seed=31, amount=0.5, ribs=0, shine=0.45, dents=1.0):
    """Painted steel: scratched, dented, rust breaking through"""
    u, v = _uv()
    big, m, f = fbm(3, seed, 5), fbm(12, seed + 1, 5), fbm(80, seed + 2, 4)
    r = big + 0.6 * m + 0.2 * f
    t = np.quantile(r, 1 - amount * 0.6)
    k = smoothstep(t - 0.02, t + 0.05, r)
    runs = smoothstep(0.15, 0.6, fbm(50, seed + 3, 3, fy=2) + 0.5 * big) * 0.5 * amount
    H = 0.006 * dents * fbm(5, seed + 4, 3) + 0.0012 * k * f + 0.0006 * f
    scr = smoothstep(0.03, 0.0, np.abs(fbm(5, seed + 5, 2, u=u * 1 + v * 2, v=v * 1 + u * 1))) * smoothstep(0.1, 0.4, fbm(9, seed + 6, 2))
    col = mix(base, '#0a1210', 0.25 - 0.6 * big) * (1 + 0.08 * f)[..., None]
    col = mix(col, '#b8c8c0', 0.5 * scr * (1 - k))
    rc = mix(rust, '#2a120a', 0.4 + 1.0 * m) * (1 + 0.35 * f)[..., None]
    col = mix(mix(col, rust, runs), rc, k)
    if ribs:
        s = np.sin(u * 2 * math.pi * ribs)
        H = H + 0.012 * s
        col = col * (0.85 + 0.22 * s)[..., None]
    return finish(name, col, H, tile, rough=shine + 0.45 * k + 0.1 * m, metal=0.75 * (1 - k) + 0.15 * k, ao=0.5)


def felt(name='s_felt', tile=4.0, base='#3c2e34', seed=37, tar='#140e14'):
    """Roofing felt in overlapping sheets, patched with tar, with gravel and dust"""
    u, v = _uv()
    n = 4
    k = np.floor(v * n + fbm(6, seed, 3) * 0.02)
    fv = (v * n + fbm(6, seed, 3) * 0.02) % 1.0
    m, f = fbm(5, seed + 1, 5), fbm(90, seed + 2, 3)
    bub = smoothstep(0.2, 0.6, fbm(9, seed + 3, 3))
    H = 0.006 * (1 - fv) + 0.0018 * f + 0.007 * bub + 0.003 * m
    col = mix(base, '#6a4c4c', 0.2 + 0.9 * m) * (1 + 0.4 * f)[..., None]
    col = mix(col, tar, 0.85 * smoothstep(0.06, 0.0, np.abs(fv - 0.03)))
    t = smoothstep(0.28, 0.34, fbm(3, seed + 4, 4))
    col = mix(col, tar, 0.8 * t)
    e, cid, bx, by = voronoi(60, 60, seed + 6, 1.0)
    grit = (pick(cid, seed + 7) < 0.14 + 0.25 * smoothstep(0, 0.5, m)) * smoothstep(0.1, 0.3, e)
    H = H + 0.007 * grit
    col = mix(col, '#9a7468', 0.8 * grit * pick(cid, seed + 8))
    return finish(name, col, H, tile, rough=0.9 - 0.5 * t - 0.15 * bub, ao=0.6)


def bark(name='s_bark', tile=2.4, base='#4c5440', dark='#0e1410', moss='#4a8a50', seed=41):
    u, v = _uv()
    w = fbm(6, seed, 4) * 0.035
    g = np.abs(fbm(18, seed + 1, 4, u=u + w, v=v, fy=3))
    r = smoothstep(0.0, 0.32, g)
    f, m = fbm(60, seed + 2, 4, fy=20), fbm(4, seed + 3, 5)
    H = 0.045 * r + 0.006 * f
    col = mix(dark, base, r * (0.8 + 0.5 * f)) * (1 + 0.3 * m)[..., None]
    col = mix(col, moss, 0.65 * smoothstep(0.1, 0.5, m + 0.3 * f) * r)
    return finish(name, col, H, tile, rough=0.92, ao=0.9)


def mud(name='s_mud', tile=4.0, base='#2c3a28', dark='#0c140e', light='#5c7a54', seed=43):
    u, v = _uv()
    m, f = fbm(5, seed, 6), fbm(50, seed + 1, 4)
    e, cid, bx, by = voronoi(22, 22, seed + 2, 1.0)
    st = (pick(cid, seed + 3) < 0.28) * smoothstep(0.04, 0.3, e) ** 0.7
    e2, cid2, _, _ = voronoi(8, 8, seed + 8, 1.0)
    st2 = (pick(cid2, seed + 9) < 0.22) * smoothstep(0.05, 0.3, e2) ** 0.7
    H = 0.05 * m + 0.004 * f + 0.02 * st + 0.05 * st2
    wet = smoothstep(0.05, -0.35, m)
    col = mix(base, dark, 0.45 - 1.0 * m) * (1 + 0.25 * f)[..., None]
    col = mix(col, light, 0.6 * st * pick(cid, seed + 4) + 0.5 * st2 * pick(cid2, seed + 5))
    return finish(name, col, H, tile, rough=0.92 - 0.75 * wet * (1 - st) * (1 - st2), ao=0.8)


def slime(name='s_slime', tile=5.0, base='#1c8c50', light='#7cf09a', dark='#06301c', seed=47):
    u, v = _uv()
    w = fbm(4, seed, 4) * 0.12
    g = fbm(5, seed + 1, 5, u=u + w, v=v + np.roll(w, 80, 1), fy=9)
    foam = smoothstep(0.05, 0.0, np.abs(g - 0.05)) + 0.6 * smoothstep(0.05, 0.0, np.abs(g + 0.2))
    col = mix(base, dark, 0.4 - 1.5 * g)
    col = mix(col, light, 0.55 * foam * (0.6 + 0.5 * fbm(30, seed + 2, 3)))
    e, cid, bx, by = voronoi(26, 26, seed + 3, 1.0)
    r = np.hypot(bx, by)
    b = (pick(cid, seed + 4) < 0.12) * smoothstep(0.0, 0.2, fbm(4, seed + 5, 3))
    H = 0.02 * g + 0.02 * b * smoothstep(0.3, 0.0, r)
    col = mix(col, light, 0.7 * b * np.exp(-((r - 0.28) / 0.04) ** 2))
    return finish(name, col, H, tile, rough=0.18 + 0.3 * np.clip(foam, 0, 1), ao=0.0)


def damask(name='s_damask', tile=1.8, base='#6a2028', figure='#8c3a30', seed=53):
    """Old patterned wallpaper, faded and torn off the boards in places"""
    u, v = _uv()
    n = 3
    r = np.floor(v * n)
    x = ((u * n + 0.5 * (r % 2)) % 1.0 - 0.5) * 2
    y = ((v * n) % 1.0 - 0.5) * 2
    a, d = np.arctan2(np.abs(x), y), np.hypot(x, y * 0.82)
    petal = 0.42 + 0.22 * np.cos(a * 5) + 0.10 * np.cos(a * 10)
    fig = smoothstep(0.03, -0.03, d - petal) - smoothstep(0.03, -0.03, d - petal * 0.62) + smoothstep(0.03, -0.03, d - 0.14)
    fig = np.maximum(fig, smoothstep(0.05, 0.02, np.abs(np.abs(x) + np.abs(y) * 1.0 - 0.94)) * 0.8)
    m, f = fbm(3, seed, 5), fbm(70, seed + 1, 3)
    col = mix(base, figure, np.clip(fig, 0, 1) * (0.65 + 0.5 * m))
    col = mix(col, '#1c080c', 0.45 - 0.9 * m) * (1 + 0.12 * f)[..., None]
    g = fbm(4, seed + 4, 5)
    t = np.quantile(g, 0.88)
    k = smoothstep(t - 0.01, t + 0.01, g)
    bd = smoothstep(0.0, 0.03, np.abs(((v * 7) % 1.0) - 0.0) * 1.0) * smoothstep(0.0, 0.03, 1 - (v * 7) % 1.0)
    board = mix('#150a08', mix('#4c2c1c', '#26120c', 0.5 - fbm(8, seed + 6, 4, fy=40)), bd)
    edge = np.exp(-((g - t + 0.02) / 0.015) ** 2)
    col = mix(mix(col, '#c89878', 0.6 * edge), board, k)
    H = 0.004 * (1 - k) + 0.0006 * np.clip(fig, 0, 1) + 0.0006 * f + 0.002 * edge + k * bd * 0.002
    return finish(name, col, H, tile, rough=0.85, ao=0.5)


def fabric(name='s_fabric', tile=0.7, base='#4a5290', seed=59, dark='#14142c'):
    u, v = _uv()
    m, f = fbm(4, seed, 5), fbm(90, seed + 1, 3)
    w = np.sin(u * 2 * math.pi * 130) * np.sin(v * 2 * math.pi * 130)
    col = mix(base, dark, 0.35 - 0.8 * m) * (1 + 0.16 * f + 0.12 * w)[..., None]
    return finish(name, col, 0.0007 * w + 0.004 * m + 0.0006 * f, tile, rough=0.95, ao=0.3)


def rubber(name='s_rubber', tile=0.6, base='#1a3c3c', seed=61):
    f, m = fbm(60, seed, 4), fbm(6, seed + 1, 4)
    col = mix(base, '#0a1416', 0.4 - 0.7 * m) * (1 + 0.15 * f)[..., None]
    col = mix(col, '#5a6a58', 0.35 * smoothstep(0.1, 0.5, m + 0.4 * f))
    return finish(name, col, 0.0012 * f, tile, rough=0.72, ao=0.2)


def tower(name='s_tower', tile=3.0, wall='#b4683a', light='#e09a5c', dark='#5c2c1c', seed=67, lit=False):
    """One floor and one bay of an East City tower: pilasters, a dentilled ledge, a boarded window.
    With ``lit`` the light of a room shows between the boards."""
    u, v = _uv()
    big, m, f = fbm(3, seed, 5), fbm(10, seed + 1, 5), fbm(64, seed + 2, 4)
    H = 0.004 * m + 0.0015 * f
    col = mix(wall, light, 0.2 + 0.8 * big)
    runs = fbm(44, seed + 3, 4, fy=2)
    col = mix(col, dark, 0.6 * smoothstep(0.0, 0.5, runs + 0.5 * (v - 0.6)) + 0.3 * smoothstep(0.0, 0.5, -m))
    wob = 0.006 * noise(8, seed + 4)
    x, y = u + wob, v + np.roll(wob, 50, 0)
    inside = lambda x0, x1, y0, y1, s=0.006: smoothstep(0, s, x - x0) * smoothstep(0, s, x1 - x) * smoothstep(0, s, y - y0) * smoothstep(0, s, y1 - y)
    pil = np.maximum(smoothstep(0.085, 0.079, x), smoothstep(0.915, 0.921, x))
    H += 0.07 * pil
    col = mix(col, light, 0.25 * pil)
    # scalloped moulding under the ledge and the ledge itself
    sc = smoothstep(0.0, 0.01, y - (0.885 + 0.022 * np.abs(np.sin(x * math.pi * 7))))
    H += 0.05 * sc + 0.07 * smoothstep(0.945, 0.955, y)
    col = mix(col, light, 0.45 * sc)
    col = mix(col, '#1c0c0c', 0.9 * smoothstep(0.02, 0.0, np.abs(y - 0.945)) * 0.8)
    # frame and window
    fr = inside(0.33, 0.67, 0.17, 0.80)
    H += 0.035 * fr
    col = mix(col, light, 0.5 * fr)
    op = inside(0.38, 0.62, 0.22, 0.75, 0.004)
    H = H * (1 - op) - 0.10 * op
    col = mix(col, '#ffae4c' if lit else '#0c0608', op)
    glow = op.copy()
    rg = np.random.default_rng(seed)
    for k in range(5):
        yc, a = 0.28 + 0.1 * k + rg.uniform(-0.012, 0.012), rg.uniform(-0.2, 0.2)
        dy = y - yc - (x - 0.5) * a
        b = smoothstep(0.034, 0.030, np.abs(dy)) * smoothstep(0.165, 0.160, np.abs(x - 0.5 - rg.uniform(-0.015, 0.015)))
        if k == 3 and rg.random() < 0.6:
            continue
        g = fbm(6, seed + 30 + k, 4, fy=70)
        H = H * (1 - b) + b * (0.045 + 0.004 * g)
        col = mix(col, mix('#4c2c20', '#1e0f0e', 0.5 - 1.2 * g), b)
        glow = glow * (1 - b)
    col = col * (1 + 0.16 * f)[..., None]
    s = finish(name, col, H, tile, rough=0.9, ao=0.8)
    if lit:
        s['glow'] = np_image(name + '_g', (rgb('#ff9a3c')[None, None] * glow[..., None])[::2, ::2].astype(np.float32))
    return s


def city(name='s_city', tile=9.0, wall='#8a3a5c', dark='#3c1638', window='#2a0c2a', lit='#ffb46c', seed=71, nx=6, ny=8, share=0.10):
    """A far-off wall of windows: returns colour and the light in a few of them"""
    u, v = _uv(512)
    rg = np.random.default_rng(seed)
    i, j = np.floor(u * nx).astype(int), np.floor(v * ny).astype(int)
    x, y = (u * nx) % 1, (v * ny) % 1
    W, H_ = rg.uniform(0.10, 0.22, (ny, nx))[j, i], rg.uniform(0.2, 0.36, (ny, nx))[j, i]
    win = smoothstep(0.0, 0.03, W - np.abs(x - 0.5)) * smoothstep(0.0, 0.03, H_ - np.abs(y - 0.45)) * (rg.random((ny, nx))[j, i] > 0.12)
    on = rg.random((ny, nx))[j, i] < share
    broke = rg.random((ny, nx))[j, i] > 0.86
    col = mix(wall, dark, 0.35 - 0.8 * fbm(3, seed, 4, u=u, v=v) + 0.5 * (y < 0.07))
    col = mix(col, window, win * (1 - 0.6 * broke))
    glow = (win * on)[..., None] * rgb(lit)
    return dict(image=np_image(name, col.astype(np.float32)), glow=np_image(name + '_g', glow.astype(np.float32)))
