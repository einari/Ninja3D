"""Shared dressing of the outdoor sets: materials, the city in the distance, platforms, wrecks."""
import math
import random

from core3d import masonry as B
from core3d import surface as U
from core3d.rig import V

PINK_NIGHT = dict(layers=['#8a2c5c', '#a03462', '#b43c68', '#c0446c', '#b84068'], edge='#f88c94', strength=1.0)


def materials(E):
    """East City's stone, render, wood and scrap"""
    E.mat('cobbles', tile=4.0, **U.cobbles())
    E.mat('flags', tile=3.0, **U.flags())
    E.mat('debris', tile=2.4, **U.debris())
    E.mat('masonry', tile=3.0, **U.masonry())
    E.mat('masonry_dark', tile=3.2, **U.masonry('s_masonry_dark', tile=3.2, stone=('#5c4438', '#483430', '#705440', '#3c2c2c', '#54443c'), seed=12, nx=8, ny=13, burnt=0.5))
    E.mat('bricks', tile=3.0, **U.bricks('s_bricks_dark', tile=3.0, base='#5a342c', seed=14, nx=11, ny=36))
    E.mat('stucco', tile=5.5, **U.stucco())
    E.mat('stucco_warm', tile=5.0, **U.stucco('s_stucco_warm', tile=5.0, base='#c47c40', light='#eaa860', stain='#6a3622', seed=18, bare=0.45))
    E.mat('stucco_lit', tile=5.0, **U.stucco('s_stucco_lit', tile=5.0, base='#b4603c', light='#e8946a', stain='#4a2420', seed=20, bare=0.2, under=('#6c4030', '#543028')))
    E.mat('dressed', tile=1.5, **U.dressed())
    E.mat('rock', tile=1.6, **U.rock())
    E.mat('rock_dark', tile=1.6, **U.rock('s_rock_dark', base='#6c4840', dark='#2c1a20', light='#a87060', seed=24))
    E.mat('beam', tile=1.6, **U.wood('s_beam', base='#4a2e22', dark='#150a0a', seed=30, n=4))
    E.mat('board', tile=1.2, **U.wood('s_board', tile=1.2, base='#6a482c', seed=32, n=5, vertical=False))
    E.mat('door', tile=1.2, **U.wood('s_door', tile=1.2, base='#4a3020', seed=33, n=5, paint='#1c7050', wear=0.5))
    E.mat('shutter', tile=0.8, **U.wood('s_shutter', tile=0.8, base='#4a3020', seed=34, n=6, paint='#1a6a4c', wear=0.4))
    E.mat('terracotta', tile=1.0, **U.dressed('s_terracotta', tile=1.0, base='#c0583a', dark='#6a2a24', seed=35))
    E.mat('rubber', tile=0.6, **U.rubber(base='#2c6a5e'))
    E.mat('barrel', tile=1.4, **U.metal('s_barrel', base='#1e5a4a', rust='#6a3416', seed=36, amount=0.35))
    E.mat('steel', tile=1.4, **U.metal('s_steel', base='#3a4248', rust='#5a3018', seed=38, amount=0.5))
    E.mat('cloth', tile=0.7, double_sided=True, **U.fabric('s_cloth', base='#7a2c74', dark='#28102c', seed=39))
    E.mat('barrel_rim', color='#2a3a34', metallic=0.6, roughness=0.5)
    E.mat('void', color='#060206', roughness=1.0)
    E.mat('cable', color='#0a0408', roughness=0.8)
    E.mat('brass', color='#c09038', metallic=0.8, roughness=0.35)
    E.mat('iron', color='#15121a', metallic=0.6, roughness=0.6)
    E.mat('lamp_glow', color='#ffe0a0', emission='#ffd890', strength=5.0, unlit=True)


def cityscape(E, x0, x1, z, seed=1, rows=((15, 24, 4, 10), (30, 44, 9, 18), (56, 80, 16, 34)), gap=0.25, base=None, towers=False):
    """The ruined city beyond: rows of houses, towers, domes and broken walls; the haze does the rest.
    rows: (from, to, lowest, highest) in metres"""
    rnd = random.Random(seed)
    cols = [('#6a2c50', '#341430'), ('#8c3c62', '#4a1e44'), ('#9a4468', '#5a2650')]
    for k, (d0, d1, h0, h1) in enumerate(rows):
        m = f'city{k}'
        if m not in E.mats:
            t = (7.0, 10.0, 14.0)[min(k, 2)]
            E.mat(m, tile=t, strength=0.9, **U.city(f's_city{k}', tile=t, wall=cols[min(k, 2)][0], dark=cols[min(k, 2)][1], seed=70 + k, nx=(6, 8, 12)[min(k, 2)], ny=(4, 6, 10)[min(k, 2)], share=(0.02, 0.035, 0.05)[min(k, 2)]))
        x = x0 + rnd.uniform(0, 6)
        while x < x1:
            w = rnd.uniform(5, 12) * (1 + 0.5 * k)
            if rnd.random() < gap:
                x += w * 0.6
                continue
            y, h, dp = rnd.uniform(d0, d1), rnd.uniform(h0, h1), rnd.uniform(5, 9)
            E.box_mm((x, y, z - 3), (x + w, y + dp, z + h), m, solid=False)
            kind = rnd.random()
            if kind < 0.35 and not towers:                                              # a tiled roof
                p = [(x - 0.4, y - 0.4, z + h), (x + w + 0.4, y - 0.4, z + h), (x + w + 0.4, y + dp / 2, z + h + dp * 0.35), (x - 0.4, y + dp / 2, z + h + dp * 0.35)]
                E.quad(p, 'city_roof', uv='box', double=True)
                E.quad([(x, y, z + h), (x, y + dp / 2, z + h + dp * 0.33), (x, y + dp, z + h)], m, uv='box', double=True)
                E.quad([(x + w, y, z + h), (x + w, y + dp / 2, z + h + dp * 0.33), (x + w, y + dp, z + h)], m, uv='box', double=True)
            elif kind < 0.62:                                                           # bombed: what is left of the top floors
                n = rnd.randint(3, 6)
                for i in range(n):
                    E.box_mm((x + w * i / n, y, z + h), (x + w * (i + 1) / n, y + 0.8, z + h + rnd.uniform(0, 0.35) * h0), m, solid=False)
            elif kind < 0.76 and k:                                                     # dome or stepped tower
                E.cyl((x + w / 2, y + dp / 2, z + h), (x + w / 2, y + dp / 2, z + h + w * 0.18), w * 0.36, m, segs=16, solid=False, uv='box')
                E.sphere((x + w / 2, y + dp / 2, z + h + w * 0.18), (w * 0.34, w * 0.34, w * 0.3), 'city_roof', segs=(18, 9))
                E.cyl((x + w / 2, y + dp / 2, z + h + w * 0.4), (x + w / 2, y + dp / 2, z + h + w * 0.8), 0.12, 'city_roof', r2=0.02, segs=5, solid=False, uv='box')
            else:
                s = rnd.uniform(0.3, 0.6)
                E.box_mm((x + w * 0.5 * (1 - s), y + 0.5, z + h), (x + w * 0.5 * (1 + s), y + dp - 0.5, z + h * rnd.uniform(1.1, 1.35)), m, solid=False)
            if rnd.random() < 0.5:
                cx = x + w * rnd.uniform(0.15, 0.85)
                E.cyl((cx, y + 1, z + h), (cx, y + 1, z + h + rnd.uniform(1.5, 4) * (1 + 0.4 * k)), 0.05 * (1 + k), 'city_roof', segs=5, solid=False, uv='box')
            x += w + rnd.uniform(0, 2)


def rock_platform(E, x0, x1, top, base, rnd, front=-1.15, back=1.2):
    """A great slab of rock lying on tyres and boulders; ``top(x)`` is its walkable height"""
    n = 7
    out = []                                                                            # the outline, ragged beyond the walkable lane
    for i in range(n + 1):
        out.append((x0 + (x1 - x0) * i / n, front - rnd.uniform(0, 0.22)))
    out += [(x1 + rnd.uniform(0.0, 0.14), front * 0.3), (x1 + rnd.uniform(0.0, 0.14), back * 0.5)]
    for i in range(n + 1):
        out.append((x1 - (x1 - x0) * i / n, back + rnd.uniform(0, 0.25)))
    out += [(x0 - rnd.uniform(0.0, 0.14), back * 0.4), (x0 - rnd.uniform(0.0, 0.14), front * 0.4)]
    tz = lambda x: top(min(x1, max(x0, x)))
    up = [V(x, y, tz(x)) for x, y in out]
    cx, cy = (x0 + x1) / 2, (front + back) / 2
    lip = [V(cx + (p.x - cx) * 1.05, cy + (p.y - cy) * 1.05, p.z - rnd.uniform(0.1, 0.2)) for p in up]
    low = [V(cx + (p.x - cx) * rnd.uniform(0.8, 0.92), cy + (p.y - cy) * rnd.uniform(0.8, 0.95), p.z - rnd.uniform(0.5, 0.72)) for p in up]
    m = len(up)
    # the top in strips, exact on the line of the ground
    B._emit(E, [[V(x0, front, tz(x0)), V(x1, front, tz(x1)), V(x1, back, tz(x1)), V(x0, back, tz(x0))]], 'rock')
    c = V(cx, cy, tz(cx) - 0.004)
    B._emit(E, [[c, up[i] - V(0, 0, 0.004), up[(i + 1) % m] - V(0, 0, 0.004)] for i in range(m)], 'rock')
    for A, C in ((up, lip), (lip, low)):
        B._emit(E, [[C[i], C[(i + 1) % m], A[(i + 1) % m], A[i]] for i in range(m)], 'rock')
    B._emit(E, [low[::-1]], 'rock_dark')
    zl = tz(cx) - 0.55
    # what it rests on
    for k in range(4):
        x = x0 + (x1 - x0) * (k + 0.5) / 4
        B.boulder(E, (x, rnd.uniform(-0.3, 0.5), base), (0.8, 1.1, (zl - base) * 1.25), 'rock_dark', rnd, sink=0.06)
    r = 0.115
    h = base + r
    layer = 0
    while h + r < zl + 0.1:
        for k in range(3 - layer % 2):
            B.tyre(E, (x0 + (x1 - x0) * (k + 0.5 + 0.25 * (layer % 2)) / 3 + rnd.uniform(-0.06, 0.06), front + 0.15 + rnd.uniform(-0.08, 0.08), h), rnd, axis=(rnd.uniform(-0.1, 0.1), rnd.uniform(-0.1, 0.1), 1), R=0.36, r=r)
        h += 2 * r + 0.005
        layer += 1
    for side in (-1, 1):
        x = x0 - 0.35 if side < 0 else x1 + 0.35
        B.tyre(E, (x, front + 0.35, base + 0.38), rnd, axis=(side * 1.0, rnd.uniform(-0.5, 0.2), 0.45), R=0.36, r=r)
        B.tyre(E, (x + side * 0.1, rnd.uniform(1.4, 1.8), base + 0.12), rnd)


def van(E, x0, x1, zt, zg, rnd):
    """The wrecked blue van, nose to the street; its roof is walked on (flat at zt)"""
    cx, w = (x0 + x1) / 2, x1 - x0
    y0, y1 = -0.95, 4.2
    h = zt - zg
    hw = w / 2
    zc, zb = zg + h * 0.52, zg + 0.34
    dent = lambda a=0.05: rnd.uniform(-a, a)
    # the box: rounded along its edges, sides dented
    ys = [y0, y0 + 0.5, 0.6, 1.8, 3.0, y1]
    rows = []
    for k, y in enumerate(ys):
        s = 1.0 if k else 0.985
        rows.append([V(cx + sx * hw * s + (dent() if 0 < j < 5 and abs(sx) > 0.95 else 0), y, z) for j, (sx, z) in enumerate(
            ((-1, zb), (-1.0, zg + h * 0.3), (-1, zc), (-1.0, zt - 0.16), (-0.985, zt - 0.03), (-0.95, zt), (0.95, zt), (0.985, zt - 0.03), (1.0, zt - 0.16), (1, zc), (1.0, zg + h * 0.3), (1, zb)))])
    B._emit(E, [[A[j], A[j + 1], C[j + 1], C[j]] for A, C in zip(rows, rows[1:]) for j in range(11)], 'van', smooth=False)
    B._emit(E, [rows[0][::-1], rows[-1]], 'van')
    for y in (0.2, 1.4, 2.6, 3.7):                                                      # ribs round the box
        for sx in (-1, 1):
            E.box((cx + sx * (hw + 0.012), y, (zc + zt) / 2 - 0.1), (0.05, 0.09, h * 0.4), 'van', solid=False)
    # cab: bonnet, wings, windscreen set back
    zh = zg + h * 0.46
    yb = y0 - 0.62
    n0 = [V(cx + s * hw * 0.93, yb, z) for s, z in ((-1, zb), (-1, zh - 0.12), (-0.9, zh), (0.9, zh), (1, zh - 0.12), (1, zb))]
    n1 = [V(cx + s * hw * 0.99, y0 + 0.02, z + (0.16 if z > zb else 0)) for s, z in ((-1, zb), (-1, zh - 0.12), (-0.93, zh), (0.93, zh), (1, zh - 0.12), (1, zb))]
    B._emit(E, [[n0[j], n0[j + 1], n1[j + 1], n1[j]] for j in range(5)] + [n0[::-1]], 'van')
    ws = [(-0.84, zh + 0.24), (0.84, zh + 0.24), (0.76, zt - 0.24), (-0.76, zt - 0.24)]
    E.quad([(cx + a * hw, y0 - 0.02, z) for a, z in ws], 'glass')
    B.mould(E, [(cx + a * hw, z) for a, z in ws], [(0, 0), (0, 0.05), (-0.07, 0.05), (-0.07, 0)], y0, 'van', closed=True)
    E.box((cx, y0 - 0.04, (zh + zt) / 2), (0.06, 0.06, zt - zh - 0.46), 'van', solid=False)
    for (px, pz, r) in ((-0.42, 0.62, 0.34), (0.5, 0.45, 0.26)):                         # stars in the glass
        c = V(cx + px * hw, y0 - 0.028, zh + 0.24 + (zt - zh - 0.5) * pz)
        for k in range(9):
            a = TAU * k / 9 + rnd.uniform(-0.2, 0.2)
            q = r * rnd.uniform(0.5, 1.1)
            B._emit(E, [[c, c + V(math.cos(a - 0.03) * q, 0, math.sin(a - 0.03) * q), c + V(math.cos(a + 0.03) * q, 0, math.sin(a + 0.03) * q)]], 'crack')
    # grille, lamps, bumper hanging at one end
    E.box((cx, yb - 0.005, zg + h * 0.35), (w * 0.5, 0.03, h * 0.17), 'void', solid=False)
    for k in range(6):
        E.box((cx, yb - 0.03, zg + h * (0.275 + 0.03 * k)), (w * 0.5, 0.03, 0.022), 'steel', solid=False)
    for s in (-1, 1):
        c = V(cx + s * w * 0.37, yb, zg + h * 0.36)
        E.cyl(c, c - V(0, 0.07, 0), 0.16, 'steel', segs=16, solid=False, uv='box')
        E.cyl(c - V(0, 0.07, 0), c - V(0, 0.085, 0), 0.125, 'lamp_glow' if s < 0 else 'void', segs=16, solid=False, uv='box')
        for y in (y0 - 0.05, 3.2):
            B.tyre(E, (cx + s * (hw - 0.12), y, zg + 0.3), rnd, axis=(1, 0, rnd.uniform(-0.12, 0.12)), R=0.3, r=0.14)
            E.cyl((cx + s * (hw - 0.12) - 0.08, y, zg + 0.3), (cx + s * (hw - 0.12) + 0.08, y, zg + 0.3), 0.19, 'steel', segs=12, solid=False, uv='box')
            E.torus((cx + s * (hw + 0.0), y, zg + 0.36), 0.47, 0.035, 'van', axis=(1, 0, 0), segs=20, rsegs=5)
    E.box((cx, yb - 0.1, zg + 0.33), (w * 1.02, 0.1, 0.17), 'steel', rot=(0, 3.5, 0), solid=False)
    E.light((cx - w * 0.37, yb - 0.6, zg + h * 0.36), '#c8d8ff', 0.7, 6.0, flicker=0.6)


def beetle(E, c, rnd, yaw=0.0):
    """A burnt-out little car"""
    from mathutils import Matrix
    c = V(c)
    R = Matrix.Rotation(math.radians(yaw), 3, 'Z')
    P = lambda x, y, z: c + R @ V(x, y, z)
    # sections from nose to tail: (y, half width, sill, shoulder, half roof width, top)
    S = [(-2.0, 0.42, 0.36, 0.5, 0.26, 0.56), (-1.8, 0.66, 0.3, 0.62, 0.42, 0.76), (-1.25, 0.82, 0.3, 0.78, 0.5, 0.94), (-0.75, 0.86, 0.28, 0.86, 0.52, 1.02), (-0.35, 0.88, 0.28, 0.92, 0.56, 1.36),
         (0.2, 0.88, 0.28, 0.94, 0.58, 1.46), (0.8, 0.86, 0.28, 0.94, 0.54, 1.38), (1.35, 0.8, 0.3, 0.86, 0.46, 1.08), (1.85, 0.6, 0.34, 0.64, 0.3, 0.76), (2.0, 0.4, 0.4, 0.5, 0.2, 0.56)]
    rows = [[P(-w, y, lo), P(-w * 1.02, y, (lo + sh) / 2), P(-w, y, sh), P(-r, y, tp), P(0, y, tp + 0.04), P(r, y, tp), P(w, y, sh), P(w * 1.02, y, (lo + sh) / 2), P(w, y, lo)] for (y, w, lo, sh, r, tp) in S]
    B._emit(E, [[A[j], A[j + 1], C[j + 1], C[j]] for A, C in zip(rows, rows[1:]) for j in range(8)], 'beetle', smooth=True)
    B._emit(E, [rows[0][::-1], rows[-1]], 'beetle')
    glass = lambda k, j: [rows[k][j], rows[k][j + 1], rows[k + 1][j + 1], rows[k + 1][j]]
    for k, j in ((3, 2), (3, 3), (3, 4), (3, 5), (4, 2), (5, 2), (4, 5), (5, 5), (6, 3), (6, 4)):
        q = glass(k, j)
        m = sum(q, V(0, 0, 0)) / 4
        o = (m - P(0, 0.2, 0.6)).normalized() * 0.012
        B._emit(E, [[m + (p - m) * 0.86 + o for p in q][::-1]], 'glass')
    for s in (-1, 1):
        for y in (-1.25, 1.25):
            B.tyre(E, P(s * 0.84, y, 0.28), rnd, axis=R @ V(1, 0, 0.06 * s), R=0.23, r=0.09)
            n = [P(s * (0.86 + 0.1 * math.sin(math.pi * t)), y + 0.48 * math.cos(math.pi * t), 0.3 + 0.36 * math.sin(math.pi * t)) for t in (i / 10 for i in range(11))]
            B.tube(E, n, 0.085, 'beetle', segs=7)
        E.cyl(P(s * 0.56, -1.86, 0.66), P(s * 0.56, -1.98, 0.64), 0.12, 'steel', segs=12, solid=False, uv='box')
        E.cyl(P(s * 0.56, -1.98, 0.64), P(s * 0.56, -1.99, 0.64), 0.1, 'void', segs=12, solid=False, uv='box')
    B.tube(E, [P(-0.8, -1.95, 0.36), P(-0.4, -2.12, 0.34), P(0.4, -2.12, 0.36), P(0.8, -1.95, 0.4)], 0.04, 'steel')


TAU = 2 * math.pi
