"""Procedural, tileable textures for the environments (numpy, see paint.Canvas).

Colours are taken from the 2D levels of the game (East City at night: warm
plaster, terracotta roofs, purple-pink cobbles; the palace: toxic greens).
"""
from __future__ import annotations

import numpy as np

from .paint import Canvas, rgb

_cache = {}


def _img(name, cv):
    img = cv.to_image(name)
    _cache[name] = img
    return img


def cells(cv, n, seed=1, jitter=0.8, aspect=1.0):
    """Tileable jittered-grid cellular noise: returns (F1, F2, cell_id) per pixel."""
    rng = np.random.default_rng(seed)
    ny = max(1, int(round(n * aspect)))
    pts = rng.random((ny, n, 2)) * jitter + (1 - jitter) / 2
    U = cv.U * n
    V = cv.V * ny
    ci = np.floor(U).astype(int)
    cj = np.floor(V).astype(int)
    f1 = np.full(U.shape, 9.0)
    f2 = np.full(U.shape, 9.0)
    cid = np.zeros(U.shape, dtype=int)
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            i = ci + di
            j = cj + dj
            pi = pts[j % ny, i % n]
            px = i + pi[..., 0]
            py = j + pi[..., 1]
            d = np.hypot(U - px, V - py)
            idv = (j % ny) * n + (i % n)
            closer = d < f1
            f2 = np.where(closer, f1, np.minimum(f2, d))
            cid = np.where(closer, idv, cid)
            f1 = np.where(closer, d, f1)
    return f1, f2, cid


def per_cell(cid, seed, n):
    rng = np.random.default_rng(seed)
    vals = rng.random(n)
    return vals[cid % n]


def grime(cv, color='#000000', amount=0.35, freq=4, seed=3, bottom=0.0):
    n = cv.value_noise(freq, seed, 4)
    w = np.clip((n - 0.45) * 2.5, 0, 1) * amount
    if bottom:
        w = np.clip(w + np.clip(0.35 - cv.V, 0, 1) * bottom, 0, 1)
    cv.blend(w, color)


def cobbles(name='cobbles', size=512, base='#7a4a5a', dark='#2a1424', seed=11, n=10):
    cv = Canvas(size, size, base, ss=1)
    f1, f2, cid = cells(cv, n, seed, 0.7)
    edge = f2 - f1
    v = per_cell(cid, seed + 1, n * n)
    col = rgb(base)[None, None, :] * (0.75 + 0.45 * v[..., None])
    cv.c = col.astype(np.float32)
    # rounded stones: darken towards the edges, highlight on top
    cv.blend(np.clip(1 - edge / 0.25, 0, 1) * 0.55, dark)
    cv.blend(np.clip((0.25 - f1) / 0.25, 0, 1) * 0.15, '#ffd0e0')
    cv.blend((edge < 0.06).astype(np.float32), '#1a0c16')
    grime(cv, '#1a0c16', 0.3, 3, seed + 2)
    cv.noise(0.08, 1, seed)
    return _img(name, cv)


def bricks(name='bricks', size=512, base='#8a4a30', mortar='#3a2420', rows=16, cols=4, seed=5, burnt=0.25):
    cv = Canvas(size, size, mortar, ss=1)
    U, Vv = cv.U, cv.V
    r = np.floor(Vv * rows).astype(int)
    off = (r % 2) * 0.5
    c = np.floor(U * cols + off).astype(int)
    fu = (U * cols + off) % 1.0
    fv = (Vv * rows) % 1.0
    inside = (fu > 0.04) & (fu < 0.96) & (fv > 0.08) & (fv < 0.92)
    rng = np.random.default_rng(seed)
    tone = rng.random((rows, cols + 1))[r % rows, c % (cols + 1)]
    col = rgb(base) * (0.7 + 0.5 * tone[..., None])
    dark = rng.random((rows, cols + 1))[r % rows, c % (cols + 1)] < burnt
    col = np.where(dark[..., None], col * 0.55, col)
    cv.c = np.where(inside[..., None], col, cv.c).astype(np.float32)
    grime(cv, '#1a0e0a', 0.35, 4, seed + 1)
    cv.noise(0.1, 1, seed)
    return _img(name, cv)


def plaster(name='plaster', size=512, base='#b8784a', stain='#4a2618', brick_base='#8a4a30', seed=7, holes=0.35):
    """Old stucco with stains, cracks and patches where the bricks show through."""
    cv = Canvas(size, size, base, ss=1)
    n = cv.value_noise(3, seed, 5)
    cv.blend(np.clip((n - 0.5) * 3, 0, 1) * 0.35, '#e0a070')
    cv.blend(np.clip((0.5 - n) * 3, 0, 1) * 0.35, '#7a4428')
    # exposed brick patches
    if holes:
        b = Canvas(size, size, '#000000', ss=1)
        bimg = bricks('_tmp_b', size, brick_base, seed=seed + 4)
        bp = np.array(bimg.pixels[:]).reshape(size, size, 4)[::-1, :, :3].astype(np.float32)
        h = cv.value_noise(4, seed + 9, 3)
        m = np.clip((h - (1 - holes * 0.6)) * 12, 0, 1)
        cv.c = cv.c * (1 - m[..., None]) + bp * m[..., None]
        cv.blend(np.clip(1 - np.abs(h - (1 - holes * 0.6)) * 40, 0, 1) * 0.5, '#3a2010')
        import bpy
        bpy.data.images.remove(bimg)
    # cracks
    rng = np.random.default_rng(seed)
    for _ in range(6):
        x, y = rng.random(2)
        pts = [(x, y)]
        for _ in range(6):
            x += (rng.random() - 0.5) * 0.12
            y -= rng.random() * 0.08
            pts.append((x, y))
        cv.line(pts, 0.004, '#3a2014', alpha=0.7)
    grime(cv, stain, 0.45, 2, seed + 3, bottom=0.8)
    cv.noise(0.06, 1, seed)
    return _img(name, cv)


def roof_tiles(name='roof', size=512, base='#a8442a', seed=9, rows=10, cols=8):
    cv = Canvas(size, size, base, ss=1)
    U, Vv = cv.U, cv.V
    r = np.floor(Vv * rows).astype(int)
    off = (r % 2) * 0.5
    fu = (U * cols + off) % 1.0
    fv = (Vv * rows) % 1.0
    shade = 0.55 + 0.45 * np.sin(np.pi * fu)
    shade *= 0.7 + 0.3 * fv
    rng = np.random.default_rng(seed)
    c = np.floor(U * cols + off).astype(int)
    tone = rng.random((rows, cols + 1))[r % rows, c % (cols + 1)]
    cv.c = (rgb(base) * (shade * (0.75 + 0.4 * tone))[..., None]).astype(np.float32)
    cv.blend((fv < 0.07).astype(np.float32) * 0.8, '#2a0e08')
    grime(cv, '#2a1a10', 0.4, 3, seed + 1)
    cv.noise(0.08, 1, seed)
    return _img(name, cv)


def planks(name='planks', size=512, base='#6a4426', n=6, seed=13, vertical=True, gap='#1a0c06', nails=True):
    cv = Canvas(size, size, base, ss=1)
    U, Vv = (cv.U, cv.V) if vertical else (cv.V, cv.U)
    k = np.floor(U * n).astype(int)
    fu = (U * n) % 1.0
    rng = np.random.default_rng(seed)
    tone = rng.random(n + 1)[k % (n + 1)]
    grain = np.sin((Vv * 40 + np.sin(U * 30 + k) * 2) + cv.value_noise(8, seed, 2) * 6) * 0.5 + 0.5
    col = rgb(base) * ((0.7 + 0.4 * tone) * (0.85 + 0.2 * grain))[..., None]
    cv.c = col.astype(np.float32)
    cv.blend(((fu < 0.05) | (fu > 0.97)).astype(np.float32), gap)
    if nails:
        for i in range(n):
            for y in (0.1, 0.9):
                cu = (i + 0.5) / n
                if vertical:
                    cv.ellipse((cu, y), (0.008, 0.008), '#2a2a2a')
                else:
                    cv.ellipse((y, cu), (0.008, 0.008), '#2a2a2a')
    grime(cv, '#1a0c06', 0.3, 3, seed + 1)
    return _img(name, cv)


def painted_door(name='door', size=256, base='#2a7a5a', seed=17):
    cv = Canvas(size, size, base, ss=1)
    U, Vv = cv.U, cv.V
    n = 5
    k = np.floor(U * n).astype(int)
    fu = (U * n) % 1.0
    rng = np.random.default_rng(seed)
    tone = rng.random(n + 1)[k]
    cv.c = (rgb(base) * (0.8 + 0.3 * tone)[..., None]).astype(np.float32)
    cv.blend(((fu < 0.04) | (fu > 0.96)).astype(np.float32), '#0a2a1a')
    cv.rect(0, 0.45, 1, 0.5, '#1a4a34')
    # peeling paint shows wood
    h = cv.value_noise(5, seed, 3)
    cv.blend(np.clip((h - 0.7) * 10, 0, 1), '#6a4426')
    cv.ellipse((0.85, 0.5), (0.03, 0.03), '#c0a040')
    grime(cv, '#0a140e', 0.35, 3, seed + 2, bottom=0.6)
    return _img(name, cv)


def metal(name='metal', size=256, base='#3a5a4a', rust='#7a3a18', seed=19, ribs=3, amount=0.5):
    cv = Canvas(size, size, base, ss=1)
    n = cv.value_noise(5, seed, 4)
    cv.blend(np.clip((n - (1 - amount * 0.7)) * 4, 0, 1), rust)
    for i in range(ribs):
        y = (i + 0.5) / ribs
        cv.rect(0, y - 0.02, 1, y + 0.02, '#1a2a22', alpha=0.7)
        cv.rect(0, y + 0.02, 1, y + 0.03, '#8aa090', alpha=0.4)
    cv.noise(0.08, 1, seed)
    return _img(name, cv)


def rubber(name='rubber', size=256, base='#1c3a40', seed=23):
    cv = Canvas(size, size, base, ss=1)
    U, Vv = cv.U, cv.V
    tread = ((U * 16) % 1.0 < 0.5) ^ ((Vv * 4) % 1.0 < 0.5)
    cv.blend(tread.astype(np.float32) * 0.4, '#0a1418')
    grime(cv, '#3a4a40', 0.3, 4, seed)
    return _img(name, cv)


def rock(name='rock', size=256, base='#6a4a40', seed=29):
    cv = Canvas(size, size, base, ss=1)
    f1, f2, cid = cells(cv, 6, seed, 0.9)
    v = per_cell(cid, seed, 36)
    cv.c = (rgb(base) * (0.65 + 0.5 * v)[..., None]).astype(np.float32)
    cv.blend(np.clip(1 - (f2 - f1) / 0.12, 0, 1) * 0.6, '#1a0e0c')
    grime(cv, '#1a0e0c', 0.3, 5, seed + 1)
    cv.noise(0.12, 1, seed)
    return _img(name, cv)


def slime(name='slime', size=512, base='#3aa86a', seed=31):
    cv = Canvas(size, size, base, ss=1)
    n = cv.value_noise(4, seed, 5)
    cv.blend(np.clip((n - 0.5) * 3, 0, 1) * 0.6, '#a0f0a0')
    cv.blend(np.clip((0.45 - n) * 3, 0, 1) * 0.6, '#0a4a2a')
    f1, f2, cid = cells(cv, 12, seed + 1, 0.9)
    bub = per_cell(cid, seed + 2, 144) > 0.75
    cv.blend((bub & (f1 < 0.18)).astype(np.float32) * 0.5, '#d0ffd0')
    cv.blend((bub & (f1 > 0.16) & (f1 < 0.2)).astype(np.float32) * 0.6, '#0a3a1a')
    return _img(name, cv)


def concrete(name='concrete', size=512, base='#5a5a64', seed=37, stain='#20202a'):
    cv = Canvas(size, size, base, ss=1)
    n = cv.value_noise(6, seed, 5)
    cv.blend(np.clip((n - 0.5) * 2, 0, 1) * 0.3, '#9090a0')
    grime(cv, stain, 0.5, 3, seed + 1, bottom=0.6)
    cv.noise(0.12, 1, seed)
    return _img(name, cv)


def hazard(name='hazard', size=256, a='#f0c020', b='#1a1a1a', stripes=6):
    cv = Canvas(size, size, a, ss=2)
    m = (((cv.U + cv.V) * stripes) % 1.0 < 0.5).astype(np.float32)
    cv.blend(m, b)
    grime(cv, '#000000', 0.4, 4, 3)
    return _img(name, cv)


def wallpaper(name='wallpaper', size=256, base='#5a2030', seed=41):
    cv = Canvas(size, size, base, ss=1)
    for i in range(4):
        for j in range(4):
            cv.ellipse(((i + 0.5) / 4, (j + 0.5) / 4), (0.06, 0.09), '#7a3a44')
            cv.ellipse(((i + 0.5) / 4, (j + 0.5) / 4), (0.025, 0.04), '#3a1018')
    grime(cv, '#1a0808', 0.5, 3, seed, bottom=0.7)
    return _img(name, cv)


def fabric(name='fabric', size=256, base='#5a3a6a', seed=43):
    cv = Canvas(size, size, base, ss=1)
    w = ((np.sin(cv.U * 200) > 0) ^ (np.sin(cv.V * 200) > 0)).astype(np.float32)
    cv.blend(w * 0.15, '#000000')
    grime(cv, '#1a0a1a', 0.4, 3, seed)
    return _img(name, cv)


def pentagram(name='floor_pent', size=512, base='#3a2030', line='#c02040', seed=47):
    import math
    cv = Canvas(size, size, base, ss=2)
    pl = planks('_pl', 256, '#4a2a30', 8, seed, vertical=False, nails=False)
    import bpy
    p = np.array(pl.pixels[:]).reshape(256, 256, 4)[::-1, :, :3]
    p = np.kron(p, np.ones((size * 2 // 256, size * 2 // 256, 1)))
    cv.c = p.astype(np.float32)
    bpy.data.images.remove(pl)
    pts = [(0.5 + 0.38 * math.sin(math.radians(a)), 0.5 + 0.38 * math.cos(math.radians(a))) for a in range(0, 720 + 1, 144)]
    cv.line(pts, 0.012, line, alpha=0.85)
    ring = [(0.5 + 0.42 * math.sin(math.radians(a)), 0.5 + 0.42 * math.cos(math.radians(a))) for a in range(0, 361, 10)]
    cv.line(ring, 0.012, line, alpha=0.85)
    grime(cv, '#000000', 0.3, 3, seed)
    return _img(name, cv)


def load(path, name=None, closest=False):
    """An image from disk (e.g. the original 2D art), packed into the .blend/.glb."""
    import bpy
    img = bpy.data.images.load(path)
    if name:
        img.name = name
    img.pack()
    return img


def tower_bay(name='tower', size=256, wall='#c07a44', seed=51, lit=0.0):
    """One floor x one bay of an East City tower block: plaster, ledge, boarded window."""
    cv = Canvas(size, size, wall, ss=1)
    n = cv.value_noise(3, seed, 4)
    cv.blend(np.clip((n - 0.5) * 3, 0, 1) * 0.3, '#e0a070')
    cv.blend(np.clip((0.5 - n) * 3, 0, 1) * 0.35, '#6a3a20')
    # floor ledge at the bottom
    cv.rect(0, 0.0, 1, 0.07, '#8a4a28')
    cv.rect(0, 0.07, 1, 0.09, '#e8a878')
    # pilasters
    cv.rect(0, 0, 0.06, 1, '#a8643a')
    cv.rect(0.94, 0, 1, 1, '#a8643a')
    # window
    x0, x1, y0, y1 = 0.3, 0.7, 0.25, 0.8
    cv.rect(x0 - 0.04, y0 - 0.05, x1 + 0.04, y0, '#e8b080')
    cv.rect(x0, y0, x1, y1, '#140a08' if not lit else '#ffb050')
    rng = np.random.default_rng(seed)
    for k in range(3):
        y = y0 + (y1 - y0) * (0.2 + 0.3 * k) + rng.uniform(-0.03, 0.03)
        a = rng.uniform(-0.08, 0.08)
        cv.poly([(x0 - 0.06, y - 0.04 + a), (x1 + 0.06, y - 0.04 - a), (x1 + 0.06, y + 0.04 - a), (x0 - 0.06, y + 0.04 + a)], '#5a3418')
        cv.line([(x0 - 0.06, y - 0.04 + a), (x1 + 0.06, y - 0.04 - a)], 0.008, '#2a1408')
    # drips under the ledge
    for i in range(8):
        x = rng.random()
        cv.line([(x, 0.07), (x + rng.uniform(-0.01, 0.01), 0.07 - rng.uniform(0.0, 0.0) + 0.0)], 0.01, '#5a2a14', alpha=0.4)
        cv.line([(x, 1.0), (x, 1.0 - rng.uniform(0.05, 0.25))], 0.012, '#6a3a20', alpha=0.4)
    grime(cv, '#3a1a0c', 0.35, 4, seed + 1)
    cv.noise(0.06, 1, seed)
    return _img(name, cv)


def corrugated(name='sheet', size=256, base='#2a4a4a', rust='#6a3a20', seed=53, vertical=True):
    cv = Canvas(size, size, base, ss=1)
    k = cv.U if vertical else cv.V
    ridge = (np.sin(k * 2 * np.pi * 14) * 0.5 + 0.5)
    cv.c *= (0.65 + 0.45 * ridge)[..., None]
    n = cv.value_noise(4, seed, 4)
    cv.blend(np.clip((n - 0.55) * 4, 0, 1) * 0.8, rust)
    # patched sheets
    rng = np.random.default_rng(seed)
    for _ in range(3):
        x, y = rng.random(2) * 0.8
        cv.rect(x, y, x + 0.2, y + 0.25, '#3a5a54', alpha=0.6)
    grime(cv, '#0a1414', 0.4, 3, seed + 1)
    return _img(name, cv)


def tarp(name='tarp', size=256, base='#4a6a4a', seed=57):
    cv = Canvas(size, size, base, ss=1)
    n = cv.value_noise(3, seed, 4)
    cv.blend(np.clip((n - 0.5) * 3, 0, 1) * 0.5, '#8aa080')
    cv.blend(np.clip((0.45 - n) * 3, 0, 1) * 0.5, '#1a2a1a')
    for i in range(6):
        cv.line([((i + 0.5) / 6, 1), ((i + 0.5) / 6 + 0.03, 0)], 0.015, '#2a3a2a', alpha=0.5)
    return _img(name, cv)
