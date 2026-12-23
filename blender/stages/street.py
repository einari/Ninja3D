"""Level 1: the East City street (data/levels/street, 3872 x 304 px).

Built after the painted level (01_04), piece by piece where it stands there:
the two houses with the great portals, the dark stone houses with rags in
their windows, the broken piers under tiled eaves, the walls burst open with
fires burning behind them, the van and the rocks on tyres that serve as
platforms.  Between them the pink haze over what is left of the city (01_06).
The cobbles follow the level's slopes exactly.
"""
import random

from core3d import masonry as B
from core3d import surface as U
from core3d.city import fire_barrel, lamp_post
from core3d.rig import V
from stages.common import slab
from stages.kit import PINK_NIGHT, beetle, cityscape, materials, rock_platform, van

LOOK = dict(sky='#b8446c', clouds=PINK_NIGHT, fog='#b03e68', fogDensity=0.0105, ambient='#a86a8c', ground='#3a1a2c', ambientIntensity=0.62,
            moon='#ffb8a8', moonIntensity=1.35, moonDir=[0.55, -0.9, -0.75], rim='#ff5ab0', rimIntensity=2.4, exposure=1.2,
            bloom=0.5, bloomThreshold=0.7)
PREVIEW = [(300, 261), (1500, 278), (2400, 269), (3250, 281)]

PAVE = 2.6       # the houses' pavement starts here (metres behind the lane)
BACK = 4.2       # their walls


def build(E, L):
    materials(E)
    E.mat('van', tile=2.2, **U.metal('s_van', tile=2.2, base='#4652b4', rust='#5c3036', seed=80, amount=0.35, shine=0.4))
    E.mat('beetle', tile=1.6, **U.metal('s_beetle', tile=1.6, base='#8a6a64', rust='#5c2c1c', seed=81, amount=0.6))
    E.mat('glass', color='#0c0a14', roughness=0.12, metallic=0.2)
    E.mat('crack', color='#b8c0d8', roughness=0.4)
    E.mat('armchair', tile=0.7, **U.fabric('s_armchair', base='#b83c50', dark='#3c0c1c', seed=82))
    E.mat('city_roof', color='#5c2444', roughness=0.9)
    rnd = random.Random(4)
    X = L.X
    gy = lambda px: L.ground_y(min(L.width - 1, max(0, px)))
    gx = lambda x: L.Z(gy(x * 40))                                                     # ground height at x metres
    lane = lambda x, y: 0.0 if abs(y) < 0.75 else min(1.0, (abs(y) - 0.75) / 0.7)
    E.mat('under', color='#2a100c', roughness=1.0)

    # --- the ground
    chains = L.chains()
    for ch in chains:
        if ch[0]['y'] > 240:
            slab(E, L, ch, 'cobbles', front=-6.5, back=14.0)
    E.box_mm((X(-900), -6.5, L.Z(261) - 1.5), (0, 14, L.Z(261)), 'cobbles', solid=False)
    E.box_mm((X(L.width), -6.5, L.Z(284) - 1.5), (X(L.width + 900), 14, L.Z(284)), 'cobbles', solid=False)
    E.box_mm((X(-1500), 13.8, L.Z(290) - 2), (X(L.width + 1500), 90, L.Z(290)), 'debris', solid=False, tile=5.0)
    street = sorted([c for c in chains if c[0]['y'] > 240], key=lambda c: c[0]['x'])
    for a, b in zip(street, street[1:]):
        ax, ay = a[-1]['x'] + a[-1]['dx'], a[-1]['y'] + a[-1]['dy']
        bx, by = b[0]['x'], b[0]['y']
        if bx > ax - 1:
            E.box_mm((X(ax - 2), -6.5, L.Z(max(ay, by)) - 1.5), (X(bx + 2), 14, L.Z(max(ay, by))), 'cobbles', solid=False)

    def pavement(x0, x1, d0=PAVE, d1=BACK + 0.4):
        """Flagstones behind a kerb; returns their height"""
        z = max(gx(X(p)) for p in range(int(x0), int(x1) + 1, 8)) + 0.11
        E.box_mm((X(x0), d0 + 0.22, z - 0.8), (X(x1), d1, z), 'flags', solid=False)
        x = X(x0)
        while x < X(x1) - 0.1:
            w = min(rnd.uniform(0.7, 1.2), X(x1) - x)
            B.block(E, (x + w / 2, d0 + 0.12, z - 0.14), (w * 0.985, 0.3, 0.32), 'dressed', rnd, rough=0.02, bevel=0.1)
            x += w
        return z

    def mass(x0, x1, z0, z1, y, mat, d=6.0):
        """The rest of the house behind its front"""
        E.box_mm((X(x0) + 0.1, y, z0 - 1), (X(x1) - 0.1, y + d, z1), mat, solid=False)

    # --- the houses with the portals
    def portal_house(x0, x1, cx, seed):
        z = pavement(x0 - 60, x1 + 70)
        a, b, c = X(x0), X(x1), X(cx)
        zt = 4.2
        y = BACK
        wins = [(X(x0 + 55), z + 1.25, 0.62, 1.5), (X(x1 - 52), z + 1.25, 0.62, 1.5)]
        up = [(X(x0 + 58), z + 6.1, 0.8, 1.6), (c, z + 6.2, 0.8, 1.6), (X(x1 - 55), z + 6.1, 0.8, 1.6)]
        f = B.cut(B.rect(a, b, z - 0.5, zt), B.arch(c, 1.95, z - 1, z + 3.3), *[B.rect(p - w / 2, p + w / 2, q, q + h) for p, q, w, h in wins + up])
        B.wall(E, f, a, b, z - 0.4, zt, y, 0.5, 'stucco', edge='dressed', seed=seed)
        mass(x0, x1, z, zt, y + 0.62, 'masonry')
        B.portal(E, c, z, 1.95, 3.3, y, rnd)
        B.window(E, *wins[0], y, rnd, boards=2)
        B.window(E, *wins[1], y, rnd, boards=3)
        for w in up:
            B.window(E, *w, y, rnd, shutters=[(-1, rnd.uniform(90, 160)), (1, rnd.uniform(10, 150))], rag='cloth' if rnd.random() < 0.6 else None)
        B.quoins(E, a, 1, z, zt, y, 'dressed', rnd, broken=0.1)
        B.quoins(E, b, -1, z, zt, y, 'dressed', rnd, broken=0.1)
        B.mould(E, [(b + 0.1, z + 4.95), (a - 0.1, z + 4.95)], B.CORNICE, y, 'dressed')
        # fallen stones along the wall
        for (px, n) in ((x0 + 10, 7), (x1 - 4, 9), (x1 + 40, 5)):
            B.boulders(E, (X(px), y - 0.5, z - 0.02), (0.9, 0.35), n, (0.16, 0.5), 'rock', rnd)

    portal_house(145, 430, 300, 11)
    fire_barrel(E, V(X(395), PAVE + 0.75, gx(X(395)) + 0.11))
    portal_house(3060, 3346, 3200, 24)
    fire_barrel(E, V(X(3292), PAVE + 0.75, max(gx(X(p)) for p in range(3000, 3416, 8)) + 0.11))

    # --- broken piers under tiled eaves
    def pier(x0, x1, seed, roof=True, lean=1, mat='masonry', y=BACK - 0.2, top=-1.35, d=1.1):
        z = min(gx(X(x0)), gx(X(x1)))
        a, b = X(x0), X(x1)
        f = B.broken_top(top, seed, 0.25, left=a if lean < 0 else None, right=b if lean > 0 else None, drop=0.5)
        B.wall(E, f, a, b, z - 0.2, top + 0.4, y, d, mat, seed=seed, stones=(mat, lambda p, q: True), back=False)
        if roof:
            B.tiles(E, a - 0.35, b + 0.45, y - 0.7, top - 0.1, 2.3, 1.15, rnd)
            for k in range(3):
                q = a + (b - a) * (k + 0.5) / 3
                B.beam(E, (q, y - 0.62, top - 0.22), (q, y + 1.6, top + 0.86), 0.12)
            B.beam(E, (a - 0.3, y - 0.45, top - 0.2), (b + 0.4, y - 0.45, top - 0.2), 0.14)
        s = 1 if lean > 0 else -1
        e = b if lean > 0 else a
        B.boulders(E, (e + s * 0.1, y - 0.5, 0), (1.0, 0.7), 9, (0.3, 1.0), 'rock', rnd, ground=gx, keep=lambda p, q: q > 1.3)
        B.tyres(E, (e + s * 0.6, y - 1.0, gx(e)), rnd, n=2)
        B.loose_cable(E, (e - s * 0.4, y - 0.3, top - 0.2), rnd.uniform(1.2, 2.4), rnd)

    pier(-320, 42, 31)
    pier(530, 608, 32, lean=-1)
    pier(1690, 1752, 33, roof=False, top=-2.2)
    pier(2896, 2974, 34)

    # --- the golden stone houses with green shutters
    def stone_house(x0, x1, seed, mat='masonry', y=BACK):
        z = min(gx(X(x0)), gx(X(x1))) + 0.02
        a, b = X(x0), X(x1)
        m = (a + b) / 2
        zt = 4.2
        wins = [(m + 0.35, z + 4.3, 0.75, 1.7), (m - 0.75, z + 3.0, 0.34, 0.42), (m - 0.7, z + 1.35, 0.4, 0.95), (m + 0.7, z + 2.6, 0.3, 0.34), (m - 0.5, z + 6.3, 0.4, 0.5)]
        f = B.cut(B.rect(a, b, z - 0.5, zt), *[B.rect(p - w / 2, p + w / 2, q, q + h) for p, q, w, h in wins])
        B.wall(E, f, a, b, z - 0.4, zt, y, 0.5, mat, seed=seed)
        mass(x0, x1, z, zt, y + 0.62, mat)
        B.window(E, *wins[0], y, rnd, frame=None, shutters=[(1, 8), (-1, 150)])
        B.window(E, *wins[1], y, rnd, frame=None)
        B.window(E, *wins[2], y, rnd, frame=None, rag='cloth')
        B.window(E, *wins[3], y, rnd, frame=None)
        B.window(E, *wins[4], y, rnd, frame=None)
        B.quoins(E, b, -1, z, zt, y, mat, rnd, broken=0.0)
        B.quoins(E, a, 1, z, zt, y, mat, rnd, broken=0.25)
        B.mould(E, [(b + 0.1, z + 2.35), (a - 0.1, z + 2.35)], B.BAND, y, 'dressed')

    stone_house(608, 722, 41)
    stone_house(2784, 2898, 42)

    # --- the dark houses: an arched door, shuttered windows, purple rags
    def dark_house(x0, x1, cx, seed, y=BACK - 0.15):
        z = min(gx(X(x0)), gx(X(x1))) + 0.02
        a, b, c = X(x0), X(x1), X(cx)
        zt = 4.2
        wins = [(a + 0.75 if c - a > 2 else b - 2.2, z + 2.75, 0.8, 1.35), (b - 0.8, z + 2.5, 0.8, 1.6), (c, z + 4.0, 0.75, 1.2)]
        f = B.cut(B.rect(a, b, z - 0.5, zt), B.arch(c, 1.1, z - 1, z + 2.45), *[B.rect(p - w / 2, p + w / 2, q, q + h) for p, q, w, h in wins])
        B.wall(E, f, a, b, z - 0.4, zt, y, 0.55, 'masonry_dark', seed=seed)
        mass(x0, x1, z, zt, y + 0.67, 'masonry_dark')
        E.quad([(c - 0.7, y + 0.6, z - 0.1), (c + 0.7, y + 0.6, z - 0.1), (c + 0.7, y + 0.6, z + 2.6), (c - 0.7, y + 0.6, z + 2.6)], 'void')
        B.stone_arch(E, c, z, 1.1, 2.45, y, rnd, mat='masonry')
        for s in (-1, 1):
            E.box((c + s * 0.5, y + 0.2, z + 0.95), (0.1, 0.12, 1.95), 'board', solid=False)
        E.box((c, y + 0.2, z + 1.92), (1.1, 0.12, 0.1), 'board', solid=False)
        B.cloth_strip(E, c - 0.42, c + 0.45, z + 1.88, 1.25, y + 0.26, 'cloth', rnd, torn=0.75)
        B.window(E, *wins[0], y, rnd, frame=None, rag='cloth')
        B.window(E, *wins[1], y, rnd, frame=None, boards=5)
        B.window(E, *wins[2], y, rnd, frame=None, boards=2)
        for w in wins:
            B.block(E, (w[0], y - 0.04, w[1] - 0.1), (w[2] + 0.4, 0.36, 0.16), 'dressed', rnd, rough=0.04)
            B.block(E, (w[0], y - 0.02, w[1] + w[3] + 0.12), (w[2] + 0.5, 0.3, 0.24), 'masonry', rnd, rough=0.04)
        # a ledge of light stone, crumbling
        for k in range(int((b - a) / 0.62)):
            q = a + 0.31 + 0.62 * k
            if abs(q - c) > 0.95 and rnd.random() < 0.86:
                B.block(E, (q, y - 0.05, z + 2.2 + rnd.uniform(-0.02, 0.02)), (0.6, 0.42, 0.27), 'masonry', rnd, rough=0.05)
        B.quoins(E, b, -1, z, zt, y, 'masonry_dark', rnd, broken=0.1)
        B.quoins(E, a, 1, z, zt, y, 'masonry_dark', rnd, broken=0.1)

    dark_house(722, 852, 748, 51)
    B.tyres(E, (X(806), 3.0, gx(X(806))), rnd, n=7)
    dark_house(1088, 1314, 1202, 52)
    B.tyres(E, (X(1126), 3.0, gx(X(1126))), rnd, n=7)
    B.tyres(E, (X(1270), 2.9, gx(X(1270))), rnd, n=7)
    dark_house(2650, 2784, 2752, 53)
    B.tyres(E, (X(2700), 3.0, gx(X(2700))), rnd, n=7)
    for px in (700, 850, 956, 1090, 1310, 2660, 2790, 2560):
        B.boulders(E, (X(px), 3.1, 0), (0.8, 0.5), 4, (0.3, 0.85), 'rock', rnd, ground=gx)

    # --- the shelter: a tiled roof on posts, the purple sheet under it
    def shelter(x0, x1):
        z = gx(X(x0))
        a, b = X(x0), X(x1)
        B.tiles(E, a - 0.3, b + 0.3, 3.2, -1.35, 2.6, 1.2, rnd)
        for q, mat in ((a + 0.25, 'masonry_dark'), (b - 0.2, 'masonry_dark')):
            B.wall(E, B.broken_top(-1.5, int(q), 0.1, left=q - 0.45, right=q + 0.45), q - 0.6, q + 0.6, z - 0.2, -1.4, 3.7, 0.9, mat, seed=int(q), stones=(mat, lambda p, w: True))
        for q in (a, (a + b) / 2, b):
            B.beam(E, (q, 3.25, -1.5), (q, 5.7, -0.35), 0.14)
        B.beam(E, (a - 0.35, 3.5, -1.57), (b + 0.35, 3.5, -1.57), 0.18)
        return z
    shelter(962, 1090)
    B.drape(E, (X(992), 3.45, -1.7), (X(1094), 3.6, -3.4), 0.5, 1.0, 'cloth', rnd)
    B.beam(E, (X(2500), 5.0, 0.0), (X(2650), 4.6, -0.1), 0.5)
    B.drape(E, (X(2566), 4.4, -0.2), (X(2662), 4.0, -2.4), 0.6, 1.1, 'cloth', rnd)

    # --- walls burst open, a fire in the room behind
    def burst(x0, x1, hx, hw, hh, fire, seed, mat='bricks', y=BACK, zt=4.2, room=3.4, top=None, edge=None):
        z = max(gx(X(hx - 40)), gx(X(hx)), gx(X(hx + 40))) + 0.1
        a, b, c = X(x0), X(x1), X(hx)
        hole = B.blob(c, z + hh * 0.36, hw, hh * 0.72, seed, rough=0.3)
        shape = B.broken_top(top, seed, 1.0, right=b, drop=1.0) if top else B.rect(a, b, z - 3, zt)
        B.wall(E, B.cut(shape, hole), a, b, z - 0.6, zt, y, 0.6, mat, edge='masonry', seed=seed, stones=('masonry', lambda p, q: abs(p - c) < hw * 1.6 or bool(top)))
        # a lighter rim of render round the hole
        r0, r1 = c - hw * 1.5, c + hw * 1.5
        ring = B.cut(B.blob(c, z + hh * 0.36, hw * 1.22, hh * 0.84, seed + 1, rough=0.5), hole)
        B.wall(E, B.both(ring, shape), max(a, r0), min(b, r1), z - 0.1, min(zt, z + hh * 1.5), y - 0.05, 0.06, 'stucco_lit', edge='dressed', seed=seed, cell=0.12)
        # the room
        yb = y + room
        E.box_mm((a + 0.2, y + 0.5, z - 1.0), (b - 0.2, yb, z), 'flags', solid=False)
        E.box_mm((a + 0.1, yb, z - 0.5), (b - 0.1, yb + 0.4, zt), 'stucco_lit', solid=False)
        E.box_mm((a, y + 0.6, z - 0.5), (a + 0.3, yb, zt if not top else top), 'stucco_lit', solid=False)
        E.box_mm((b - 0.3, y + 0.6, z - 0.5), (b, yb, zt if not top else top), 'stucco_lit', solid=False)
        if not top:
            E.box_mm((a, y + 0.6, z + 4.4), (b, yb, z + 4.7), 'beam', solid=False)
            for k in range(5):
                q = c + (k - 2) * 0.85
                B.beam(E, (q, y + 0.5, z + 4.3), (q + rnd.uniform(-0.1, 0.1), yb, z + 4.3), 0.2)
            B.beam(E, (c - hw * 0.7, y + 1.0, z), (c - hw * 0.1, yb - 0.3, z + 4.2), 0.16)
        fire_barrel(E, V(X(fire), y + 1.35, z))
        B.boulders(E, (c - hw * 0.95, y - 0.1, z - 0.05), (0.7, 0.6), 9, (0.25, 0.8), 'rock', rnd)
        B.boulders(E, (c + hw * 0.95, y - 0.1, z - 0.05), (0.7, 0.6), 9, (0.25, 0.9), 'rock', rnd)
        B.heap(E, (c - hw * 0.3, yb - 0.5, z), 1.4, 0.8, 0.45, 'debris', rnd, stones='rock_dark', n=10)
        return z

    z = burst(1314, 1690, 1488, 2.1, 4.1, 1478, 61)
    _armchair(E, V(X(1526), BACK + 1.7, z))
    burst(2015, 2300, 2152, 1.9, 4.0, 2151, 62)
    burst(3530, 3790, 3668, 1.8, 3.9, 3660, 63)
    # the dark gable beside the van
    B.wall(E, B.broken_top(1.2, 65, 1.6, right=X(2492), drop=2.2), X(2296), X(2492), gx(X(2300)) - 0.3, 3.6, BACK + 0.9, 0.6, 'bricks', seed=65, stones=('masonry_dark', lambda p, q: True))
    E.box_mm((X(2300), BACK + 1.5, -7.5), (X(2460), BACK + 6, -1.6), 'bricks', solid=False)
    beetle(E, (X(2338), 2.9, gx(X(2338))), rnd, yaw=12)
    B.tyres(E, (X(2290), 3.0, gx(X(2290))), rnd, n=5)
    E.box_mm((X(3790), BACK, -8), (X(4300), BACK + 6, 4.2), 'bricks', solid=False)

    # --- the orange houses with the narrow green doors
    def narrow_house(x0, x1, seed, y=BACK):
        z = pavement(x0 - 10, x1 + 4)
        a, b = X(x0), X(x1)
        zt = 4.2
        d = a + 0.82
        wins = [(b - 0.55, z + 1.1, 0.55, 1.6), (b - 0.6, z + 4.3, 0.7, 1.6), (d, z + 4.3, 0.7, 1.6)]
        f = B.cut(B.rect(a, b, z - 0.5, zt), B.arch(d, 0.95, z - 1, z + 2.55), *[B.rect(p - w / 2, p + w / 2, q, q + h) for p, q, w, h in wins])
        B.wall(E, f, a, b, z - 0.4, zt, y, 0.45, 'stucco_warm', edge='dressed', seed=seed)
        mass(x0, x1, z, zt, y + 0.57, 'masonry')
        E.box_mm((d - 0.6, y + 0.3, z), (d + 0.6, y + 0.36, z + 2.05), 'shutter', solid=False)
        E.box_mm((d - 0.6, y + 0.4, z), (d + 0.6, y + 0.45, z + 2.7), 'void', solid=False)
        E.box((d, y + 0.28, z + 1.0), (0.05, 0.05, 2.0), 'void', solid=False)
        B.mould(E, B.arc(d, z + 2.07, 0.475, 0, 180, 12), B.FRAME, y, 'dressed')
        for s in (-1, 1):
            E.box((d + s * 0.55, y - 0.02, z + 1.03), (0.15, 0.16, 2.06), 'dressed', solid=False)
        B.window(E, *wins[0], y, rnd, boards=0, shutters=[(1, 165)])
        B.window(E, *wins[1], y, rnd, shutters=[(1, 170), (-1, 20)])
        B.window(E, *wins[2], y, rnd, shutters=[(-1, 160), (1, 170)])
        B.mould(E, [(b + 0.1, z + 3.35), (a - 0.1, z + 3.35)], B.CORNICE, y, 'dressed')
        B.quoins(E, a, 1, z, zt, y, 'dressed', rnd, broken=0.05)

    narrow_house(1938, 2016, 71)
    narrow_house(3446, 3530, 72)

    # --- platforms
    rock_platform(E, X(640), X(731), lambda x: L.Z(207), L.Z(278), rnd)
    rock_platform(E, X(2777), X(2865), lambda x: L.Z(201 + 5 * (x * 40 - 2777) / 88), L.Z(270), rnd)
    van(E, X(2409), X(2512), L.Z(184), L.Z(271), rnd)

    # the step in the street at the first rock: a spill of stones on both sides of the lane
    for y in (-5.6, -4.4, -3.2, -2.1, 2.2, 3.2, 4.4):
        B.boulders(E, (X(664), y, L.Z(276)), (0.35, 0.5), 5, (0.3, 0.8), 'rock', rnd)
    # --- heaps of rubble beside the lane, planks, stones
    for (px, y, rx, ry, h, n) in ((235, -3.4, 2.4, 1.5, 0.7, 46), (1625, 2.6, 2.0, 1.1, 0.75, 44), (1600, -3.6, 1.8, 1.1, 0.45, 26), (3210, 2.3, 2.6, 0.95, 0.5, 40), (3150, -3.2, 3.0, 1.6, 0.7, 54),
                                  (3590, -3.2, 2.2, 1.5, 0.6, 40), (3830, 3.0, 2.6, 1.6, 1.8, 60), (3850, -3.6, 2.2, 1.6, 0.9, 40), (2560, 2.8, 1.6, 0.9, 0.6, 26), (900, 6.0, 3.0, 2.0, 0.9, 30),
                                  (1830, 7.0, 4.0, 2.6, 1.1, 40), (3400, 6.5, 2.6, 2.0, 1.0, 30), (490, 6.2, 2.4, 2.0, 0.8, 26), (3010, 6.5, 2.4, 2.0, 1.0, 26)):
        B.heap(E, (X(px), y, 0), rx, ry, h, 'debris', rnd, stones='rock', n=n, ground=gx, clear=lane)
    for (px, y, n) in ((170, -3.0, 3), (385, -3.8, 4), (1660, -3.4, 4), (1250, -4.0, 3), (2080, -3.8, 3), (3170, -3.5, 4), (3330, 2.0, 3), (3560, 1.9, 4), (950, 2.3, 3), (3700, -3.4, 4)):
        B.planks(E, (X(px), y, 0), n, rnd, ground=lambda x: gx(x) + 0.05)
    for px in range(20, L.width, 150):
        y = rnd.choice((-1, 1)) * rnd.uniform(1.5, 2.3)
        B.boulders(E, (X(px + rnd.uniform(-50, 50)), y, 0), (0.9, 0.3), 5, (0.08, 0.3), 'rock', rnd, ground=gx, keep=lambda p, q: abs(q) > 1.1)
    for px in (330, 1130, 1960, 2640, 3420):                                            # dark rocks close to the camera
        B.boulders(E, (X(px), -5.2, 0), (1.3, 0.5), 5, (0.3, 0.8), 'rock_dark', rnd, ground=gx)
    # the square basin of the painted street
    for (a, b, c, d) in ((1796, 1900, 3.0, 3.25), (1796, 1900, 5.2, 5.45), (1796, 1806, 3.0, 5.45), (1890, 1900, 3.0, 5.45)):
        E.box_mm((X(a), c, gx(X(1850)) - 0.3), (X(b), d, gx(X(1850)) + 0.16), 'dressed', solid=False)

    # --- cables over the street, leaning poles
    for (a, b, sag, r, y0, y1) in ((-40, 160, 0.8, 0.02, 4.6, 5.0), (430, 560, 0.5, 0.02, 4.4, 4.2), (410, 640, 1.4, 0.05, 6.0, 4.3), (850, 1000, 0.8, 0.02, 4.5, 4.0), (1740, 1940, 1.7, 0.06, 4.4, 4.6),
                                   (1690, 1950, 0.7, 0.02, 5.2, 5.0), (1700, 1990, 2.6, 0.025, 6.0, 5.5), (2470, 2680, 1.1, 0.03, 5.0, 4.5), (2900, 3070, 1.2, 0.05, 4.6, 4.4), (2890, 3080, 0.4, 0.02, 5.2, 5.2),
                                   (3340, 3460, 0.5, 0.02, 4.6, 4.4), (3330, 3470, 1.1, 0.02, 5.4, 5.0)):
        B.cable(E, (X(a), y0, rnd.uniform(0.2, 1.4)), (X(b), y1, rnd.uniform(0.0, 1.4)), sag, r)
    for (px, lean, y) in ((470, 2.6, 7.0), (930, 1.7, 6.5), (1770, -2.2, 8.0), (2545, -0.7, 7.0), (3040, 1.2, 7.5)):
        z = gx(X(px))
        B.beam(E, (X(px), y, z - 0.3), (X(px) + lean, y, 3.4), 0.19, 'beam')
        B.beam(E, (X(px) + lean * 0.86 - 0.7, y - 0.1, 2.4), (X(px) + lean * 0.86 + 0.7, y - 0.1, 2.5), 0.1, 'beam')
    lamp_post(E, V(X(905), 3.0, gx(X(905))), h=3.9)
    lamp_post(E, V(X(1870), 2.7, gx(X(1870))), h=3.9, broken=True)
    lamp_post(E, V(X(3420), 3.0, gx(X(3420))), h=3.9)

    cityscape(E, X(-1600), X(L.width + 1600), L.Z(286), seed=3, rows=((19, 30, 2.5, 6.0), (36, 50, 6, 13), (62, 88, 13, 30)), gap=0.3)
    E.marker('start', L.P(40, 250))


def _armchair(E, c):
    """The old red armchair by the fire"""
    for (p, s) in (((0, 0, 0.24), (0.95, 0.8, 0.34)), ((0, 0.34, 0.62), (0.95, 0.22, 0.75)), ((-0.46, 0, 0.42), (0.2, 0.8, 0.42)), ((0.46, 0, 0.42), (0.2, 0.8, 0.42))):
        B.block(E, c + V(*p), s, 'armchair', random.Random(1), rough=0.03, bevel=0.3)
    for k in (-1, 1):
        B.block(E, c + V(k * 0.19, 0.2, 0.7), (0.36, 0.2, 0.6), 'armchair', random.Random(2), rough=0.03, bevel=0.35)
