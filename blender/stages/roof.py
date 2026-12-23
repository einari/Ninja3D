"""Level 1, part 2: the rooftops (data/levels/roof, 6240 x 1200 px, played right to left).

The outlines of the towers, pillars and ledges are cut from the painted level
itself (its alpha), so every broken edge stands where it was painted; the
walkable tops come from the slopes.  On the roofs: slate shacks on crooked
posts, tarpaulins hung over the fronts, aerials, boilers with green slits and
the machinery glowing green from below.  Behind: towers in the pink haze.
"""
import math
import random

import numpy as np
from mathutils import noise

from core3d import masonry as B
from core3d import surface as U
from core3d.city import fire_barrel
from core3d.rig import V
from stages.common import layer_mask, support_mask
from stages.kit import PINK_NIGHT, cityscape, materials

LOOK = dict(sky='#a03a66', clouds=PINK_NIGHT, fog='#8c2e5c', fogDensity=0.0085, ambient='#a8688c', ground='#4a2030', ambientIntensity=0.62,
            moon='#ffc0a0', moonIntensity=1.6, moonDir=[0.5, -0.9, -0.8], rim='#ff5ab0', rimIntensity=2.4, exposure=1.2,
            bloom=0.5, bloomThreshold=0.7)
PREVIEW = [(5800, 276), (4400, 300), (3300, 230), (1700, 410)]

FRONT, BACK = -1.7, 2.4


def outline(mask, seed, rough=0.10):
    """The painted alpha as a distance-like function of (x, z) in metres"""
    c = 4
    H, W = mask.shape[0] // c, mask.shape[1] // c
    a = mask[:H * c, :W * c].reshape(H, c, W, c).mean((1, 3)).astype(np.float32)
    for ax in (0, 1):
        a = (np.roll(a, 1, ax) + a * 2 + np.roll(a, -1, ax)) / 4

    def f(X, Z):
        u, v = np.clip(X * 40 / c - 0.5, 0, W - 1.001), np.clip(-Z * 40 / c - 0.5, 0, H - 1.001)
        i, j = np.floor(u).astype(int), np.floor(v).astype(int)
        s, t = u - i, v - j
        d = (a[j, i] * (1 - s) + a[j, i + 1] * s) * (1 - t) + (a[j + 1, i] * (1 - s) + a[j + 1, i + 1] * s) * t
        return (d - 0.5) * 0.35 + rough * 0.3 * B._n(X, Z, 1.7, seed)
    return f


def big_parts(mask, least):
    """Drop the specks: connected parts smaller than ``least`` pixels"""
    c = 8
    H, W = mask.shape[0] // c, mask.shape[1] // c
    g = mask[:H * c, :W * c].reshape(H, c, W, c).mean((1, 3)) > 0.3
    keep, seen = np.zeros_like(g), np.zeros_like(g)
    for j, i in zip(*np.nonzero(g)):
        if seen[j, i]:
            continue
        part, todo = [], [(j, i)]
        seen[j, i] = True
        while todo:
            a, b = todo.pop()
            part.append((a, b))
            for p, q in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                if 0 <= p < H and 0 <= q < W and g[p, q] and not seen[p, q]:
                    seen[p, q] = True
                    todo.append((p, q))
        if len(part) * c * c >= least:
            for a, b in part:
                keep[a, b] = True
    out = np.zeros_like(mask)
    out[:H * c, :W * c] = np.kron(keep, np.ones((c, c), bool))
    return mask & out


def hanging(mask, ground):
    """Parts whose lower end was cut off above a walkable line"""
    out = np.zeros_like(mask)
    for (a, b, y, k) in ground:
        for x in range(a, b):
            g = int(y + k * (x - a)) - 74
            if g <= 2 or not mask[g - 2:g + 1, x].any():
                continue
            top = g
            while top > 0 and mask[top - 2:top + 1, x].any():
                top -= 1
            out[top:g + 2, x] = mask[top:g + 2, x]
    return out


def build(E, L):
    materials(E)
    E.mat('tower', tile=3.0, **U.tower())
    E.mat('tower_lit', tile=3.0, strength=1.5, **U.tower('s_tower_lit', lit=True))
    E.mat('side', tile=3.0, **U.masonry('s_side', stone=('#a8683c', '#8c5030', '#c08048', '#7a4830'), mortar='#4c2818', seed=90, nx=5, ny=10, burnt=0.25, relief=0.02))
    E.mat('warm_rock', tile=1.8, **U.rock('s_warm_rock', tile=1.8, base='#a8643c', dark='#4c2418', light='#e8a468', seed=91))
    E.mat('felt', tile=4.0, **U.felt())
    E.mat('slate', tile=1.0, **U.wood('s_slate', tile=1.0, base='#2a4c50', dark='#0a1a20', seed=92, n=3))
    E.mat('tarp', tile=1.6, double_sided=True, **U.fabric('s_tarp', tile=1.6, base='#5e6c4c', dark='#1e2a20', seed=93))
    E.mat('boiler', tile=1.4, **U.metal('s_boiler', base='#1c3c38', rust='#4a2c18', seed=94, amount=0.35))
    E.mat('den_glow', color='#70ffc8', emission='#50f0b4', strength=3.0, unlit=True)
    E.mat('red_light', color='#ff2020', emission='#ff2020', strength=6.0, unlit=True)
    E.mat('city_roof', color='#4c1c3c', roughness=0.9)
    rnd = random.Random(7)
    X, Z = L.X, L.Z
    mask = layer_mask(L, 'roof')
    chains = L.chains()

    # --- which roofs lie on a tower (long lines with solid painted mass below)
    towers = []
    for ch in chains:
        x0, x1 = ch[0]['x'], ch[-1]['x'] + ch[-1]['dx']
        ys = [c['y'] for c in ch] + [ch[-1]['y'] + ch[-1]['dy']]
        if x1 - x0 < 140:
            continue
        sub = mask[max(ys) + 30:max(ys) + 330, max(0, x0):x1]
        if sub.size and sub.mean() > 0.8:
            towers.append((x0, x1, min(ys), max(ys)))
    ground = [(s['x'], s['x'] + s['dx'], s['y'], s['dy'] / s['dx']) for s in L.ground if s['dx'] > 0]

    def clear(m, above, below):
        """Cut the mask out around the walkable lines: the ledges are built there"""
        for (a, b, y, k) in ground:
            for x in range(max(0, a - 2), min(L.width, b + 2)):
                g = int(y + k * (min(b, max(a, x)) - a))
                m[max(0, g - above):g + below, x] = False

    body = np.zeros_like(mask)
    for (x0, x1, y0, y1) in towers:
        a, b = max(0, x0 - 40), min(L.width, x1 + 40)
        body[y0:, a:b] |= mask[y0:, a:b]
    support, decor = support_mask(L, mask & ~body)
    for (x0, x1, y0, y1) in towers:                                                    # what stands on the roofs is built below
        decor[max(0, y0 - 260):y1 + 6, max(0, x0 - 20):x1 + 20] = False
    whole = body.copy()
    clear(body, 72, 5)
    decor |= whole & ~body                                                              # a wall beside a ledge goes on behind it
    clear(decor, 2, 5)
    clear(support, 14, 5)
    hang = hanging(support, ground)                                                     # pillars that stand on a ledge stand behind the lane
    support &= ~hang
    decor = big_parts(decor | hang, 9000)
    support = big_parts(support, 3000)
    flat = lambda p, q: any(a - 8 <= p * 40 <= b + 8 and abs(-q * 40 - (y + k * (p * 40 - a))) < 22 for (a, b, y, k) in ground)

    chunk = 640
    for (m, y, d, mat, edge, seed, stones) in ((body, FRONT + 0.1, 8.5, 'tower', 'side', 1, 'warm_rock'), (support, -0.9, 2.2, 'warm_rock', 'warm_rock', 2, None), (decor, BACK - 0.5, 1.3, 'rock_dark', 'rock_dark', 3, None)):
        f = outline(m, seed, 0.10 if mat != 'tower' else 0.06)
        for x in range(0, L.width, chunk):
            x1 = min(L.width, x + chunk)
            # the walls run on through the cuts between the chunks: no edge there
            if not m[:, x:x1].any():
                continue
            g = f
            B.wall(E, lambda p, q: g(p, q), X(x), X(x1), Z(L.height), Z(60), y, d, mat, edge=edge, cell=0.2, seed=seed + x, tile=None,
                   stones=(stones, lambda p, q: abs(p - X(x)) > 0.3 and abs(p - X(x1)) > 0.3 and not flat(p, q)) if stones else None, rim_x=0.3 if mat == 'tower' else 0.6)
    # rooms with light behind the boards
    f = outline(body, 1, 0)
    for i in range(int(X(L.width) / 3)):
        for j in range(1, 10):
            if rnd.random() < 0.09:
                q = [(i * 3 + dx, -j * 3 + dz) for dx in (0.3, 2.7) for dz in (0.2, 2.8)]
                if all(f(np.array([p]), np.array([z]))[0] > 0.1 for p, z in q):
                    E.box_mm((i * 3 + 0.6, FRONT + 0.08, -j * 3 + 0.35), (i * 3 + 2.4, FRONT + 0.1, -j * 3 + 2.55), 'tower_lit', solid=False, tile=3.0)

    # --- the walkable tops: felt on broken rock, exactly on the slopes
    for ch in chains:
        x0, x1 = ch[0]['x'], ch[-1]['x'] + ch[-1]['dx']
        if x1 <= x0:
            continue
        ys = [c['y'] for c in ch] + [ch[-1]['y'] + ch[-1]['dy']]
        tw = any(t[0] == x0 and t[1] == x1 for t in towers)
        ledge(E, L, ch, rnd, FRONT - 0.15, BACK + (6.2 if tw else 0.2), tw)
        # loose stones at both ends
        for x, y in ((x0, ys[0]), (x1, ys[-1])):
            B.boulders(E, (X(x), 1.5, Z(y)), (0.5, 0.6), 4, (0.2, 0.5), 'warm_rock', rnd, keep=lambda p, q: X(x0) < p < X(x1) and q > 1.0)
            B.boulders(E, (X(x), -1.5, Z(y)), (0.5, 0.25), 3, (0.12, 0.3), 'warm_rock', rnd, keep=lambda p, q: X(x0) < p < X(x1) and q < -1.1)

    # --- what stands on the roofs, after the painting
    gz = lambda px, near: min((Z(y + k * (px - a)) for (a, b, y, k) in ground if a <= px <= b and abs(y + k * (px - a) - near) < 60), default=Z(near))
    for (a, b, y, face) in ((150, 470, 300, 1), (1392, 1525, 442, 1), (1690, 1960, 412, -1), (2850, 3110, 300, 1), (4540, 4640, 668, 1), (5200, 5400, 285, 1)):
        z = gz((a + b) / 2, y)
        slate_shack(E, X(a), X(b), BACK - 0.2, z, rnd, face)
    for (a, b, y, ln) in ((330, 452, 300, 3.7), (1730, 1850, 412, 3.6), (2905, 3020, 300, 3.6), (2925, 3040, 715, 3.6), (4655, 4760, 670, 3.5), (5235, 5350, 285, 3.5), (1362, 1390, 442, 1.2)):
        z = gz((a + b) / 2, y)
        B.cloth_strip(E, X(a), X(b), z + 0.03, ln, FRONT - 0.46, 'tarp', rnd, torn=0.3, belly=0.10)
        B._emit(E, [[V(X(a), FRONT - 0.48, z + 0.035), V(X(b), FRONT - 0.48, z + 0.035), V(X(b) - 0.1, FRONT + 0.45, z + 0.04), V(X(a) + 0.1, FRONT + 0.5, z + 0.04)]], 'tarp')
    for (px, y) in ((260, 300), (1400, 442), (1860, 412), (2300, 402), (2230, 402), (2700, 715), (3640, 700), (4030, 315), (5330, 285), (5800, 285), (5880, 285), (3905, 270)):
        aerial(E, X(px), BACK + 1.6 + rnd.uniform(-0.4, 0.8), gz(px, y), rnd)
    for (px, y) in ((2430, 408), (3590, 215), (3665, 700), (4830, 315), (5705, 285), (900, 305)):
        boiler(E, X(px), BACK - 0.3, gz(px, y), rnd)
    for (a, b, y) in ((2180, 2400, 408), (5690, 5920, 285)):
        machinery(E, X(a), X(b), BACK - 0.4, gz((a + b) / 2, y), rnd)
    for (a, b, y) in ((740, 900, 541), (3930, 4080, 535)):
        den(E, X(a), X(b), gz((a + b) / 2, y), rnd)
    for (px, y) in ((620, 300), (1600, 412), (3150, 290), (4960, 328), (5500, 285), (3480, 215), (4450, 280)):
        if any(a <= px <= b for (a, b, _, _) in ground):
            fire_barrel(E, V(X(px), 1.55, gz(px, y)))
    for (px, y) in ((800, 541), (3760, 220), (4300, 310), (5650, 285), (2960, 300), (1350, 442)):
        B.planks(E, (X(px), 1.7, gz(px, y)), 4, rnd)
    # cables from roof to roof
    for (a, ya, b, yb, s) in ((480, 170, 700, 130, 1.2), (900, 180, 1180, 250, 1.6), (1520, 300, 1700, 300, 0.8), (1960, 280, 2180, 240, 1.0), (2640, 220, 2860, 180, 1.0), (3140, 160, 3400, 130, 1.4), (4670, 180, 4880, 190, 1.0), (5040, 200, 5200, 160, 0.8), (5470, 150, 5680, 130, 0.9)):
        for k in range(2):
            B.cable(E, (X(a), BACK + 1 + k, Z(ya)), (X(b), BACK + 1.4 - k * 0.5, Z(yb + 20 * k)), s * (1 + 0.5 * k), 0.022)

    # --- far below the street, and the towers of the city
    E.box_mm((X(-2500), -60, Z(1500)), (X(L.width + 2500), 120, Z(1400)), 'debris', solid=False, tile=8.0)
    cityscape(E, X(-2400), X(L.width + 2400), Z(1400), seed=5, rows=((24, 34, 14, 26), (46, 64, 24, 36), (78, 110, 32, 52)), gap=0.28)
    E.marker('start', L.P(5930, 260))


def ledge(E, L, ch, rnd, front, back, tw):
    """The top of a ruin: flat where one walks, ragged rock at its front and ends"""
    pts = [(L.X(c['x']), L.Z(c['y'])) for c in ch] + [(L.X(ch[-1]['x'] + ch[-1]['dx']), L.Z(ch[-1]['y'] + ch[-1]['dy']))]
    pts = [p for i, p in enumerate(pts) if i == 0 or p[0] > pts[i - 1][0]]
    xs = [pts[0][0]]
    for (a, _), (b, _) in zip(pts, pts[1:]):
        n = max(1, int(round((b - a) / 0.28)))
        xs += [a + (b - a) * i / n for i in range(1, n + 1)]
    h = lambda x: float(np.interp(x, [p[0] for p in pts], [p[1] for p in pts]))
    sd = rnd.uniform(0, 50)
    jag = lambda x, k: noise.noise((round(x / 0.4) * 0.9, k * 3.1, sd)) * 0.8 + noise.noise((x * 2.7, k * 5.3, sd)) * 0.4
    thick = 0.34 if tw else 0.5

    def rows(x):
        z = h(x)
        j = [jag(x, k) for k in range(5)]
        return [V(x, front + 0.02 + 0.10 * j[0], z), V(x, front - 0.10 + 0.10 * j[1], z - 0.08 - 0.04 * j[2]), V(x, front - 0.14 + 0.16 * j[2], z - thick * (0.55 + 0.2 * j[3])),
                V(x, front + 0.06 + 0.2 * j[3], z - thick * (1.0 + 0.35 * j[4])), V(x, front + 0.7, z - thick * (1.1 + 0.3 * j[0]))]
    R = [rows(x) for x in xs]
    B._emit(E, [[A[k + 1], C[k + 1], C[k], A[k]] for A, C in zip(R, R[1:]) for k in range(4)], 'warm_rock')
    # the top in three strips so the ragged front does not disturb the lane
    for (a, b) in zip(pts, pts[1:]):
        E.quad([(a[0], front + 0.35, a[1]), (b[0], front + 0.35, b[1]), (b[0], back, b[1]), (a[0], back, a[1])], 'felt', uv='box')
    B._emit(E, [[A[0], C[0], V(C[0].x, front + 0.35, C[0].z), V(A[0].x, front + 0.35, A[0].z)] for A, C in zip(R, R[1:])], 'felt')
    # ends and underside
    for s, x in ((-1, xs[0]), (1, xs[-1])):
        z = h(x)
        n = 9
        P = []
        for i in range(n + 1):
            y = front + 0.02 + (back - front) * i / n
            j = jag(y + x, 7)
            P.append([V(x, y, z), V(x + s * (0.06 + 0.05 * j), y, z - 0.12), V(x + s * (0.04 + 0.10 * jag(y, 8)), y, z - thick * 0.6), V(x - s * 0.1, y, z - thick * (1.05 + 0.3 * j))])
        q = [[A[k], C[k], C[k + 1], A[k + 1]] for A, C in zip(P, P[1:]) for k in range(3)]
        B._emit(E, q if s < 0 else [p[::-1] for p in q], 'warm_rock')
    if not tw:
        B._emit(E, [[V(a, front + 0.6, h(a) - thick * 1.05), V(a, back, h(a) - thick * 1.05), V(b, back, h(b) - thick * 1.05), V(b, front + 0.6, h(b) - thick * 1.05)] for a, b in zip(xs, xs[1:])], 'rock_dark')
        B._emit(E, [[V(b, back, h(b) - thick * 1.1), V(a, back, h(a) - thick * 1.1), V(a, back, h(a)), V(b, back, h(b))] for a, b in zip(xs, xs[1:])], 'rock_dark')
    else:                                                                              # a low broken parapet at the back
        x = xs[0] + 0.2
        while x < xs[-1] - 0.4:
            w = rnd.uniform(0.5, 1.1)
            if rnd.random() < 0.8:
                B.block(E, (x + w / 2, back - 0.2, h(x) + 0.25), (w, 0.4, rnd.uniform(0.4, 0.9)), 'side', rnd, rough=0.06)
            x += w


def slate_shack(E, x0, x1, y, z, rnd, face=1):
    """A hut under a sagging roof of slates, open at one end where the posts stand"""
    if face < 0:
        c = x0 + x1
    w = x1 - x0
    h = min(2.5, 1.2 + w * 0.2)
    d = 2.6
    mid = lambda t: t if face > 0 else 1 - t
    P = lambda t, yy, zz: V(x0 + w * mid(t), y + yy, z + zz)
    # roof: rows of slates from the ridge down to the front
    rows, n = 6, max(6, int(w / 0.3))
    for j in range(rows):
        for i in range(n):
            t = (i + 0.5 + 0.5 * (j % 2)) / n
            if t > 1 or rnd.random() < (0.05 if t < 0.65 else 0.35):
                continue
            s = (j + 0.5) / rows
            sag = 0.35 * math.sin(math.pi * min(1, t * 1.1)) * 0.3
            slope = min(1.0, t / 0.12)                                                  # hipped end
            zz = h * (1 - s * 0.72) * (0.35 + 0.65 * slope) - sag + rnd.uniform(-0.02, 0.03)
            if t > 0.6:
                zz = h * 0.85 - 0.45 * s + rnd.uniform(-0.08, 0.08)
            yy = d * (1 - s) - 0.35
            E.box(P(t, yy, zz), (w / n * rnd.uniform(0.95, 1.15), d / rows * 1.6, 0.035), 'slate', rot=(math.degrees(math.atan2(h * 0.72, d)) * (1 if t <= 0.6 else 0.35) + rnd.uniform(-4, 4), rnd.uniform(-5, 5), rnd.uniform(-5, 5)), solid=False, tile=1.0)
    # dark inside, walls of boards under the closed part
    n = int(w * 0.6 / 0.2)
    for i in range(n):
        t = 0.04 + 0.56 * (i + 0.5) / n
        hh = h * (0.28 + 0.1 * rnd.random())
        E.box(P(t, -0.1, hh / 2 + 0.02), (0.19, 0.05, hh), 'slate', rot=(0, rnd.uniform(-4, 4), 0), solid=False, tile=1.0)
    E.box(P(0.5, d - 0.1, h * 0.4), (w * 0.92, 0.1, h * 0.8), 'beam', solid=False)
    E.box(P(0.34, d * 0.5, h * 0.2), (w * 0.5, d * 0.7, h * 0.4), 'void', solid=False)
    for t in (0.66, 0.82, 0.97):
        a, b = P(t, -0.2, 0), P(t + rnd.uniform(-0.04, 0.04), -0.15, h * 0.62)
        m = (a + b) / 2 + V(rnd.uniform(-0.12, 0.12), 0, 0)
        B.tube(E, [a, m, b], 0.055, 'beam', segs=5)
    B.heap(E, tuple(P(0.78, d * 0.5, 0)), w * 0.2, 0.9, 0.7, 'debris', rnd, stones='rock_dark', n=10)
    # a smoking chimney pot and its aerial wires
    c = P(0.42, d * 0.8, h * 0.95)
    B.block(E, c + V(0, 0, 0.25), (0.4, 0.4, 0.7), 'masonry_dark', rnd)
    E.box(c + V(0, 0, 0.72), (0.5, 0.5, 0.05), 'slate', rot=(0, 8, 0), solid=False)


def aerial(E, x, y, z, rnd):
    h = rnd.uniform(1.9, 3.4)
    lean = rnd.uniform(-0.5, 0.5)
    top = V(x + lean, y, z + h)
    B.tube(E, [V(x, y, z - 0.05), V(x + lean * 0.3 + rnd.uniform(-0.06, 0.06), y, z + h * 0.5), top], 0.035, 'iron', segs=5, r2=0.022)
    a = rnd.uniform(-0.5, 0.5)
    d = V(math.cos(a), 0.2, math.sin(a))
    w = rnd.uniform(0.7, 1.1)
    B.tube(E, [top - d * w * 0.5, top + d * w * 0.5], 0.018, 'iron', segs=4)
    for k in range(6):
        p = top + d * w * (k / 5 - 0.5)
        q = V(-d.z, 0, d.x) * (0.22 - 0.02 * k)
        B.tube(E, [p - q, p + q], 0.011, 'iron', segs=3)
    for s in (-1, 1):
        B.cable(E, top - V(0, 0, 0.3), V(x + s * rnd.uniform(0.9, 1.8), y + 0.3, z + 0.02), 0.12, 0.008)
    if rnd.random() < 0.35:
        E.sphere(top + V(0, 0, 0.07), 0.05, 'red_light', segs=(8, 6))


def boiler(E, x, y, z, rnd):
    """The round tank with the two green slits"""
    r = 0.36
    E.cyl((x, y, z), (x, y, z + 1.0), r, 'boiler', segs=20, solid=False, uv='box')
    E.sphere((x, y, z + 1.0), (r, r, r * 0.9), 'boiler', segs=(20, 10))
    for zz in (0.12, 0.55, 0.98):
        E.torus((x, y, z + zz), r, 0.028, 'steel')
    for zz in (0.78, 0.92):
        for k in range(7):
            a = math.radians(-90 + (k - 3) * 11)
            E.box((x + math.cos(a) * (r + 0.005), y + math.sin(a) * (r + 0.005), z + zz), (0.075, 0.02, 0.045), 'den_glow', rot=(0, 0, math.degrees(a) + 90), solid=False)
    for s in (-1, 1):
        B.tube(E, [V(x + s * r * 0.8, y, z + 0.7), V(x + s * 0.62, y, z + 0.72), V(x + s * 0.66, y, z + 0.3), V(x + s * 0.64, y, z)], 0.045, 'steel', segs=7)
    E.light((x, y - 0.8, z + 0.9), '#50ffc0', 0.7, 5.0, flicker=0.08)


def machinery(E, x0, x1, y, z, rnd):
    """Pumps, pipes and a hatch glowing from below"""
    w = x1 - x0
    for k in range(5):
        p = x0 + w * 0.08 + k * 0.42
        E.box((p, y + 0.5, z + 0.02), (0.22, 1.5, 0.03), 'den_glow', rot=(0, 0, 14), solid=False)
    E.light((x0 + w * 0.2, y + 0.2, z + 0.6), '#50ffc0', 1.5, 8.0, flicker=0.1)
    cx = x1 - 1.0                                                                       # the stair house
    E.box_mm((cx - 0.85, y + 0.6, z), (cx + 0.85, y + 2.6, z + 2.3), 'boiler', solid=False)
    B.mould(E, [(cx + 0.9, z + 2.2), (cx - 0.9, z + 2.2)], B.CORNICE, y + 0.6, 'side')
    E.box_mm((cx - 0.95, y + 0.5, z + 2.4), (cx + 0.95, y + 2.7, z + 2.5), 'side', solid=False)
    E.box_mm((cx - 0.35, y + 0.55, z), (cx + 0.35, y + 0.62, z + 1.75), 'void', solid=False)
    for k in range(3):
        E.box((cx, y + 0.5, z + 0.5 + 0.45 * k), (0.95, 0.04, 0.15), 'board', rot=(0, rnd.uniform(-14, 14), 0), solid=False)
    boiler(E, cx, y + 1.5, z + 2.5, rnd)
    for k in range(9):
        p = x0 + w * rnd.uniform(0.25, 0.75)
        s = rnd.uniform(0.3, 0.8)
        E.box((p, y + rnd.uniform(0.6, 2.2), z + s * 0.4), (s, s * 0.8, s * 0.8), 'boiler', rot=(0, 0, rnd.choice((0, 90)) + rnd.uniform(-4, 4)), solid=False)
    for k in range(6):
        a = V(x0 + w * rnd.uniform(0.2, 0.6), y + rnd.uniform(0.4, 1.6), z + rnd.uniform(0.0, 0.3))
        b = V(a.x + rnd.uniform(0.8, 1.6), a.y + 0.4, z + rnd.uniform(0.4, 1.3))
        B.tube(E, [a, a + V(0, 0, 0.5), (a + b) / 2 + V(0, 0, 0.5), b + V(0.2, 0, 0.2), b], rnd.uniform(0.06, 0.15), rnd.choice(('steel', 'boiler')), segs=9)
    E.cyl((x0 + w * 0.5, y + 1.2, z), (x0 + w * 0.5, y + 1.2, z + 1.3), 0.3, 'boiler', segs=16, solid=False, uv='box')
    E.cyl((x0 + w * 0.5, y + 1.2, z + 1.45), (x0 + w * 0.5, y + 1.2, z + 1.5), 0.6, 'steel', segs=20, solid=False, uv='box')


def den(E, x0, x1, z, rnd):
    """Somebody's camp between the pillars, lit green, under a slung tarpaulin"""
    c = (x0 + x1) / 2
    B.drape(E, (x0 - 0.2, 1.7, z + 4.2), (x1 + 0.4, 1.5, z + 3.0), 0.5, 1.5, 'tarp', rnd)
    B.heap(E, (c - 0.6, 3.0, z), 1.8, 1.0, 1.5, 'rock_dark', rnd, stones='rock_dark', n=14)
    for k in range(3):
        B.tube(E, [V(x0 + 0.4 + k * 1.3, 1.8, z), V(x0 + 0.9 + k * 1.2 + rnd.uniform(-0.3, 0.3), 2.0, z + 3.2)], 0.05, 'beam', segs=5)
    E.cyl((x1 - 0.5, 1.8, z + 1.2), (x1 - 0.5, 1.8, z + 1.65), 0.12, 'den_glow', segs=12, solid=False, uv='box')
    for q in (1.18, 1.35, 1.5, 1.67):
        E.torus((x1 - 0.5, 1.8, z + q), 0.125, 0.022, 'iron')
    B.cable(E, (x1 - 0.5, 1.8, z + 1.7), (x1 - 0.3, 1.6, z + 3.1), 0.0, 0.01)
    E.light((x1 - 0.6, 1.2, z + 1.4), '#50ffc8', 1.8, 8.0, flicker=0.12)
