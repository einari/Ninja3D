"""The palace junkyard (data/levels/palace, 800 x 256 px), after the painted swamp (01_29 - 01_31).

Flat ground (y 224) under knee-deep teal mist: the gate of ice-blue blocks
with its yellow lantern on the left, the tree house with warm windows and the
rope bridge, the great iron pot like a cannon, heaps of junk and bones
overgrown with moss, crooked coloured signposts, the toxic drum, and the dark
tree on the right.  Stinky sets the junk on fire here and takes off in his
Sewer-Hoover.  Behind: the drowned forest with lights between its trunks.
"""
import math
import random

from core3d import masonry as B
from core3d import surface as U
from core3d.rig import V
from stages.kit import materials
from stages.shrine import skull

SWAMP = dict(layers=['#1c6a68', '#1f7a72', '#248a7c', '#2a9a84', '#2c9c80'], edge='#5cd0a8', strength=0.9)
LOOK = dict(sky='#1c7468', clouds=SWAMP, mist=dict(color='#7ce8b4', density=0.7, height=1.5, ground=-5.6), fog='#1f7c6c', fogDensity=0.026, ambient='#5cb098', ground='#12382e', ambientIntensity=0.6,
            moon='#a8ffe0', moonIntensity=1.4, moonDir=[0.4, -0.9, -0.6], rim='#80ffd0', rimIntensity=2.0, exposure=1.2,
            bloom=0.55, bloomThreshold=0.65)
PREVIEW = [(100, 224), (330, 224), (560, 224), (720, 224)]


def build(E, L):
    materials(E)
    E.mat('mud', tile=4.0, **U.mud(base='#36503c', dark='#121f18', light='#6c9470'))
    E.mat('slime', tile=5.0, **U.slime(base='#2aa070', light='#a8ffd0', dark='#0c4434'))
    E.mat('bark', tile=2.4, **U.bark(base='#4a5c4a', dark='#101a16', moss='#3c8c64'))
    E.mat('planks', tile=1.4, **U.wood('s_swamp_wood', tile=1.4, base='#5c5a38', dark='#16180e', seed=111, n=5, vertical=False))
    E.mat('hut', tile=1.4, **U.wood('s_hut', tile=1.4, base='#6a6038', dark='#1c1a10', seed=112, n=7))
    E.mat('shingle', tile=1.0, **U.wood('s_shingle', tile=1.0, base='#5a4434', dark='#1c120e', seed=113, n=3))
    E.mat('gate', tile=2.4, **U.masonry('s_gate', tile=2.4, stone=('#3a90a8', '#4aa8bc', '#2c7890', '#58b8c4'), mortar='#0c3040', seed=114, nx=4, ny=6, burnt=0.2, relief=0.06))
    E.mat('gate_rock', tile=1.6, **U.rock('s_gate_rock', base='#2c5a58', dark='#0e2424', light='#5c9c90', seed=115))
    E.mat('ice', color='#2cb4dc', emission='#1c9cc8', strength=0.5, unlit=True)
    E.mat('junk', tile=1.6, **U.metal('s_junk', tile=1.6, base='#2c5444', rust='#5c4420', seed=116, amount=0.6, dents=2.0))
    E.mat('pot', tile=2.0, **U.metal('s_pot', tile=2.0, base='#3c6a54', rust='#6a5a2c', seed=117, amount=0.35, dents=1.5))
    E.mat('drum', tile=1.2, **U.metal('s_drum', tile=1.2, base='#8c9c2c', rust='#5c4018', seed=118, amount=0.35))
    E.mat('moss', tile=1.6, **U.rock('s_moss', base='#2c5c44', dark='#0c201a', light='#5ca070', seed=119))
    E.mat('leaf', color='#2c7048', roughness=0.6, double_sided=True)
    E.mat('leaf_dark', color='#123c2c', roughness=0.7, double_sided=True)
    E.mat('lantern', color='#ffe080', emission='#ffd060', strength=6.0, unlit=True)
    E.mat('window_glow', color='#ffd878', emission='#ffc050', strength=2.4, unlit=True)
    E.mat('far_light', color='#e8ff90', emission='#d0ff70', strength=3.0, unlit=True)
    for n, c in (('sign_red', '#a8483c'), ('sign_violet', '#7a4a9c'), ('sign_orange', '#c0702c')):
        E.mat(n, tile=0.8, **U.wood('s_' + n, tile=0.8, base='#5a4430', seed=len(n) + 100, n=2, vertical=False, paint=c, wear=0.2))
    E.mat('ink', color='#140c10', roughness=0.9)
    E.mat('skull', color='#b8c8a8', roughness=0.65)
    rnd = random.Random(9)
    X, Z = L.X, L.Z
    zg = Z(224)
    g = lambda x: zg
    lane = lambda x, y: 0.0 if abs(y) < 0.8 else min(1.0, (abs(y) - 0.8) / 0.8)

    # --- ground: trodden mud, the swamp in front and behind
    E.box_mm((X(-900), -3.4, zg - 2), (X(1700), 9.0, zg), 'mud', solid=False)
    E.box_mm((X(-900), -16, zg - 2.5), (X(1700), -3.3, zg - 0.32), 'slime', solid=False)
    E.box_mm((X(-900), 8.8, zg - 2.5), (X(1700), 90, zg - 0.25), 'slime', solid=False, tile=8.0)
    x = X(-500)
    while x < X(1300):                                                                  # the bank towards the slime
        w = rnd.uniform(0.7, 1.6)
        B.boulder(E, (x, -3.5 + rnd.uniform(-0.25, 0.15), zg - 0.28), (w * 1.2, rnd.uniform(0.7, 1.2), rnd.uniform(0.35, 0.62)), 'moss', rnd, sink=0.2)
        x += w * 0.75

    # --- the gate: blocks of ice blue, the way in glowing, the lantern on a rock arm
    gx1 = X(72)
    f = B.cut(B.broken_top(zg + 5.4, 3, 0.5, right=gx1 + 0.1, drop=0.2), B.arch(X(18), 2.3, zg - 1, zg + 3.5))
    B.wall(E, f, X(-420), gx1 + 0.4, zg - 0.3, zg + 6.4, 1.5, 1.6, 'gate', seed=3, stones=('gate_rock', lambda p, q: p > X(50)))
    E.quad([(X(-40), 3.2, zg - 0.1), (X(76), 3.2, zg - 0.1), (X(76), 3.2, zg + 3.9), (X(-40), 3.2, zg + 3.9)], 'ice')
    for k in range(5):
        x = X(18) + (k - 2) * 0.48
        B.tube(E, [V(x, 1.95, zg - 0.05), V(x + rnd.uniform(-0.04, 0.04), 1.95, zg + 1.8), V(x, 1.95, zg + 3.5)], 0.055, 'iron', segs=7)
    for zz in (0.9, 2.3):
        E.box((X(18), 1.95, zg + zz), (2.3, 0.07, 0.11), 'iron', solid=False)
    B.stone_arch(E, X(18), zg, 2.3, 3.5, 1.5, rnd, mat='gate_rock', depth=0.7)
    for (px, zz, s) in ((70, 3.5, 0.9), (78, 3.75, 0.8), (64, 4.3, 1.0), (54, 4.9, 1.0)):
        B.boulder(E, (X(px), 1.1, zg + zz - s * 0.5), (s * 1.3, s, s * 0.9), 'gate_rock', rnd, sink=0.0)
    lantern(E, V(X(75), 0.5, zg + 2.95), 1.1)
    E.light((X(74), 0.5, zg + 3.0), '#ffe080', 2.2, 8.5, flicker=0.12)
    E.light((X(20), 0.9, zg + 1.6), '#50d8ff', 2.0, 7.5)
    B.boulders(E, (X(72), 1.6, zg), (0.6, 0.5), 7, (0.3, 0.9), 'gate_rock', rnd, keep=lambda p, q: q > 1.1)

    # --- the tree house
    tx, ty = X(262), 4.4
    tree(E, tx, ty, zg, 15, 1.15, rnd, roots=7)
    hz = zg + 4.1
    for k in range(15):                                                                 # platform of planks round the trunk
        a = -2.5 + 5.0 * (k + 0.5) / 15
        E.box((tx + a, ty - 0.6 + rnd.uniform(-0.08, 0.08), hz), (0.32, 3.9 + rnd.uniform(-0.3, 0.3), 0.07), 'hut', rot=(0, rnd.uniform(-2, 2), 0), solid=False)
    for s in (-1, 1):
        for d in (-1.9, 0.6):
            B.beam(E, (tx + s * 2.2, ty + d, hz - 0.05), (tx + s * 0.8, ty + d * 0.5, hz - 2.0), 0.16, 'planks')
            B.beam(E, (tx + s * 2.3, ty + d, hz), (tx + s * 2.3, ty + d, hz + 0.85), 0.07, 'planks')
        B.cable(E, (tx + s * 2.3, ty - 1.9, hz + 0.8), (tx + s * 2.3, ty + 0.6, hz + 0.8), 0.08, 0.015)
    # the round hut: boards in a ring, lit from inside
    rr = 1.55
    cy = ty - 0.7
    for k in range(22):
        a = math.pi + math.pi * (k + 0.5) / 22
        h = 1.75
        px, py = tx + math.cos(a) * rr, cy + math.sin(a) * rr * 0.85
        win = k in (4, 5, 10, 11, 16, 17)
        dz = 0.75
        yaw = math.degrees(a) + 90
        if win:
            E.box((px, py, hz + dz / 2), (0.235, 0.06, dz), 'hut', rot=(0, 0, yaw), solid=False)
            E.box((px, py, hz + h - 0.14), (0.235, 0.06, 0.28), 'hut', rot=(0, 0, yaw), solid=False)
            E.box((tx + math.cos(a) * (rr - 0.07), cy + math.sin(a) * (rr - 0.07) * 0.85, hz + 1.1), (0.24, 0.02, 0.75), 'window_glow', rot=(0, 0, yaw), solid=False)
            E.box((px, py, hz + 1.1), (0.235, 0.05, 0.04), 'hut', rot=(0, 0, yaw), solid=False)
            if k % 2:
                E.box((tx + math.cos(a - 0.07) * rr, cy + math.sin(a - 0.07) * rr * 0.85, hz + 1.1), (0.04, 0.05, 0.75), 'hut', rot=(0, 0, yaw), solid=False)
        else:
            E.box((px, py, hz + h / 2), (0.235, 0.07, h + rnd.uniform(-0.05, 0.1)), 'hut', rot=(0, rnd.uniform(-2, 2), yaw), solid=False)
    for j in range(5):                                                                  # shingled roof, two skirts
        n = 24 - j * 3
        r = 2.25 - 0.44 * j
        for k in range(n):
            a = math.tau * (k + 0.5 * (j % 2)) / n
            if rnd.random() < 0.06:
                continue
            E.box((tx + math.cos(a) * r, cy + math.sin(a) * r * 0.85, hz + 1.72 + 0.36 * j), (math.tau * r / n * 1.12, 0.72, 0.045), 'shingle', rot=(38 + rnd.uniform(-5, 5), 0, math.degrees(a) + 90), solid=False)
    E.light((tx, cy - 2.1, hz + 1.0), '#ffc860', 2.4, 10.0, flicker=0.1)
    lantern(E, V(tx + 2.2, ty - 1.95, hz + 0.45), 0.6)
    # a ladder down, a bucket on a rope
    for s in (-0.22, 0.22):
        B.tube(E, [V(tx - 1.7 + s, ty - 2.5, zg), V(tx - 1.6 + s, ty - 2.3, hz + 0.6)], 0.035, 'planks', segs=5)
    for k in range(13):
        t = (k + 0.6) / 13.5
        E.box((tx - 1.7 + 0.1 * t, ty - 2.5 + 0.2 * t, zg + t * (hz - zg + 0.5)), (0.5, 0.05, 0.05), 'planks', rot=(0, rnd.uniform(-5, 5), 0), solid=False)
    # the rope bridge up into the trees
    a, b = V(tx + 2.4, ty - 0.8, hz), V(X(560), 8.0, zg + 5.4)
    d = b - a
    n = 30
    P = lambda t: a.lerp(b, t) - V(0, 0, 1.5 * 4 * t * (1 - t) * 0.5)
    ang = math.degrees(math.atan2(d.y, d.x))
    for k in range(n):
        if rnd.random() < 0.9:
            E.box(P((k + 0.5) / n), (0.2, 0.95, 0.045), 'planks', rot=(rnd.uniform(-4, 4), rnd.uniform(-6, 6), ang + rnd.uniform(-3, 3)), solid=False)
    side = V(-d.y, d.x, 0).normalized() * 0.48
    for s in (-1, 1):
        B.tube(E, [P(t / 14) + side * s for t in range(15)], 0.025, 'planks', segs=5)
        B.tube(E, [P(t / 14) + side * s + V(0, 0, 0.85) for t in range(15)], 0.022, 'planks', segs=5)
        for k in range(0, n, 2):
            q = P((k + 0.5) / n) + side * s
            B.tube(E, [q, q + V(0, 0, 0.85)], 0.01, 'planks', segs=3)
    tree(E, X(575), 9.2, zg, 16, 1.2, rnd)

    # --- the great iron pot lying on the junk, mouth to the left
    pot(E, V(X(196), 3.1, zg + 2.35), 1.15, rnd)
    # --- heaps of junk and bones behind the lane
    for (px, y, rx, ry, h) in ((150, 3.0, 2.0, 1.3, 1.5), (212, 3.2, 2.4, 1.5, 2.0), (345, 3.1, 2.2, 1.3, 1.6), (430, 3.3, 2.6, 1.5, 2.1), (520, 3.1, 2.2, 1.3, 1.7), (610, 3.2, 2.4, 1.4, 2.1), (700, 3.2, 2.2, 1.3, 1.5), (780, 3.4, 2.2, 1.5, 1.6),
                               (480, 6.5, 5.0, 2.0, 2.2), (680, 7.0, 4.5, 2.0, 2.0), (330, 7.5, 3.0, 1.6, 1.2), (900, 5.5, 5.0, 2.0, 2.0)):
        top = B.heap(E, (X(px), y, zg), rx, ry, h, 'moss', rnd, stones='moss', n=12, clear=lane, size=(0.2, 0.6))
        for _ in range(7):
            junk(E, X(px) + rnd.uniform(-0.7, 0.7) * rx, y + rnd.uniform(-0.75, 0.2) * ry, top, rnd)
        for _ in range(5):
            x, yy = X(px) + rnd.uniform(-0.8, 0.8) * rx, y + rnd.uniform(-0.8, 0.5) * ry
            fern(E, V(x, yy, top(x, yy)), rnd.uniform(0.5, 1.0), rnd)
    for (px, zz) in ((246, 1.1), (352, 1.0), (498, 1.2), (588, 1.3), (640, 0.9), (705, 0.8)):
        lantern(E, V(X(px), 1.75, zg + zz), 0.5, post=zz)
    E.light((X(498), 1.1, zg + 1.4), '#ffe080', 1.6, 7.0, flicker=0.15)
    E.light((X(640), 1.1, zg + 1.2), '#ffe080', 1.5, 7.0, flicker=0.15)
    for (px, y, n, s) in ((360, 1.75, 5, 1.2), (455, 1.85, 6, 1.35), (560, 1.8, 5, 1.2), (685, 1.8, 5, 1.1), (410, -2.9, 4, 0.6), (545, -3.0, 4, 0.55), (250, -3.0, 4, 0.6)):
        ribs(E, V(X(px), y, zg), s, n, rnd)
    for (px, y, r) in ((395, 1.6, 0.17), (470, 1.5, 0.15), (330, -2.5, 0.16), (640, -2.6, 0.17), (738, 1.6, 0.16)):
        skull(E, V(X(px), y, zg + r * 0.75), r, rnd.uniform(-50, 50), rnd)

    # --- the signposts, the toxic drum and its friends
    sign(E, X(352), 1.55, zg, (('sign_red', -0.12, 1.95, -8), ('sign_violet', 0.32, 1.55, 6), ('sign_violet', 0.2, 1.2, -5)), rnd)
    sign(E, X(315), 1.8, zg, (('sign_orange', 0.0, 1.35, -14),), rnd)
    for (px, y, tip, k) in ((112, 1.75, 14, 1), (590, 1.85, 0, 0), (612, 2.25, -6, 0), (668, 1.7, 90, 0), (160, 1.9, 0, 0)):
        barrel(E, V(X(px), y, zg), tip, rnd, sign_=k)
    for (px, y) in ((405, 1.9), (560, -2.6), (730, 2.0)):
        B.tyres(E, (X(px), y, zg), rnd, n=3)
    for (px, y) in ((300, -2.4), (500, -2.7), (690, -2.4), (440, 1.5)):
        B.planks(E, (X(px), y, zg), 3, rnd, mat='planks')
    B.boulders(E, (X(420), -2.7, zg), (10.0, 0.4), 34, (0.1, 0.4), 'moss', rnd, keep=lambda p, q: q < -1.9)
    B.boulders(E, (X(420), 1.7, zg), (10.0, 0.3), 26, (0.1, 0.4), 'moss', rnd, keep=lambda p, q: q > 1.3)

    # --- trees: the dark one on the right, the drowned forest behind
    tree(E, X(806), 2.9, zg, 16, 1.35, rnd, roots=8)
    tree(E, X(120), 7.0, zg, 16, 0.9, rnd)
    for k in range(46):
        x, y = X(rnd.uniform(-700, 1500)), 12 + 40 * rnd.random() ** 1.2
        r = rnd.uniform(0.5, 1.3)
        tree(E, x, y, zg - 0.4, rnd.uniform(16, 26), r, rnd, roots=4, segs=9, rings=7)
        if rnd.random() < 0.6:                                                          # huts and lights up in the trees
            z = zg + rnd.uniform(3, 11)
            E.cyl((x, y - r, z), (x, y - r, z + 0.12), r + rnd.uniform(0.8, 1.6), 'shingle', segs=10, solid=False, uv='box')
            for j in range(rnd.randint(2, 5)):
                E.sphere((x + rnd.uniform(-1, 1) * (r + 0.8), y - r - 1.0, z + rnd.uniform(0.2, 1.1)), 0.06 + 0.002 * y, 'far_light', segs=(6, 4))
    for k in range(9):
        x = X(-300 + k * 170)
        B.cable(E, (x, 14 + k % 3 * 5, zg + rnd.uniform(6, 11)), (x + rnd.uniform(7, 12), 14 + (k + 1) % 3 * 5, zg + rnd.uniform(6, 11)), rnd.uniform(1, 2), 0.03)
    for k in range(16):                                                                 # vines from above, in front of the forest
        x = X(rnd.uniform(0, 820))
        B.tube(E, [V(x, 5.5, zg + 10), V(x + rnd.uniform(-0.3, 0.3), 5.5, zg + 7.5), V(x + rnd.uniform(-0.2, 0.2), 5.5, zg + rnd.uniform(4.2, 6.5))], 0.03, 'leaf_dark', segs=4, r2=0.015)
    E.light((X(400), -1.2, zg + 3), '#70ffb0', 1.0, 14.0, flicker=0.05)
    E.marker('start', L.P(60, 210))


def tree(E, x, y, zg, h, r, rnd, roots=5, segs=14, rings=10):
    """A swamp tree: a leaning, knotted trunk on spreading roots"""
    E.smooth('bark')
    lean = (rnd.uniform(-0.6, 0.6), rnd.uniform(-0.3, 0.5))
    ph = rnd.uniform(0, 9)
    R = []
    for j in range(rings + 1):
        t = j / rings
        z = zg - 0.3 + h * t
        fl = 1 + 0.9 * math.exp(-t * h / 0.9)
        c = (x + lean[0] * t * t + 0.2 * math.sin(t * 5 + ph), y + lean[1] * t)
        R.append([V(c[0] + math.cos(a) * q, c[1] + math.sin(a) * q, z) for a, q in ((math.tau * k / segs, r * fl * (1 - 0.35 * t) * (1 + 0.12 * math.sin(k * 2.6 + ph) + 0.07 * math.sin(j * 1.9 + k))) for k in range(segs))])
    n = max(1, round(math.tau * r / 2.4))
    polys, uvs = [], {}
    B._emit(E, [[A[k], A[(k + 1) % segs], C[(k + 1) % segs], C[k]] for A, C in zip(R, R[1:]) for k in range(segs)], 'bark', smooth=True,
            uv=lambda c: (math.atan2(c.x - x - lean[0] * ((c.z - zg) / h) ** 2, y + lean[1] * (c.z - zg) / h - c.y) * r * 1.1, c.z))   # the seam at the back
    for k in range(roots):
        a = math.tau * (k + rnd.uniform(-0.2, 0.2)) / roots
        d = V(math.cos(a), math.sin(a), 0)
        ln = r * rnd.uniform(1.7, 2.7)
        s = V(-d.y, d.x, 0) * rnd.uniform(-0.4, 0.4)
        pts = [V(x, y, zg + 0.95 * r) + d * r * 0.75, V(x, y, zg + 0.45 * r) + d * (r + ln * 0.25), V(x, y, zg + 0.14) + d * (r + ln * 0.6) + s, V(x, y, zg - 0.14) + d * (r + ln) + s * 2]
        if any(abs(p.y) < 1.1 and p.z > zg - 0.1 for p in pts) and abs(y) < 5:
            continue
        B.tube(E, pts, r * 0.42, 'bark', segs=8, r2=r * 0.10)


def fern(E, c, s, rnd):
    for k in range(rnd.randint(5, 8)):
        a = rnd.uniform(0, math.tau)
        d = V(math.cos(a), math.sin(a) * 0.7, 0)
        w = V(-d.y, d.x, 0) * 0.07 * s
        p = [c + d * s * t * 0.8 + V(0, 0, s * (1.1 * t - 1.15 * t * t)) for t in (0, 0.35, 0.7, 1.0)]
        B._emit(E, [[p[j] - w * q0, p[j] + w * q0, p[j + 1] + w * q1, p[j + 1] - w * q1] for j, (q0, q1) in enumerate(((0.5, 1.2), (1.2, 0.9), (0.9, 0.05)))], rnd.choice(('leaf', 'leaf_dark', 'leaf_dark')), smooth=True)


def junk(E, x, y, top, rnd):
    z = top(x, y)
    k = rnd.random()
    if k < 0.3:                                                                         # pipe ends
        a = rnd.uniform(-0.5, 0.5)
        d = V(math.cos(a), -0.4, rnd.uniform(0.0, 0.6)) * rnd.uniform(0.5, 1.1)
        r = rnd.uniform(0.12, 0.28)
        E.cyl(V(x, y, z) - d * 0.5, V(x, y, z) + d, r, 'junk', segs=14, solid=False, uv='box')
        E.cyl(V(x, y, z) + d * 1.0, V(x, y, z) + d * 1.04, r * 1.18, 'junk', segs=14, solid=False, uv='box')
        E.cyl(V(x, y, z) + d * 1.04, V(x, y, z) + d * 1.045, r * 0.86, 'void', segs=14, solid=False, uv='box')
    elif k < 0.55:                                                                      # sheets, boxes
        E.box((x, y, z + 0.15), (rnd.uniform(0.5, 1.1), rnd.uniform(0.05, 0.5), rnd.uniform(0.4, 0.8)), 'junk', rot=(rnd.uniform(-40, 20), rnd.uniform(-30, 30), rnd.uniform(-60, 60)), solid=False)
    elif k < 0.75:                                                                      # wheels
        ax = V(rnd.uniform(-0.6, 0.6), -1, rnd.uniform(-0.1, 0.6)).normalized()
        c = V(x, y - 0.1, z + 0.2)
        r = rnd.uniform(0.25, 0.45)
        E.torus(c, r, 0.05, 'junk', axis=ax, segs=18, rsegs=6)
        E.cyl(c - ax * 0.06, c + ax * 0.06, 0.07, 'steel', segs=8, solid=False, uv='box')
        u = ax.cross(V(0, 0, 1)).normalized()
        v = ax.cross(u)
        for j in range(5):
            a = math.tau * j / 5
            B.tube(E, [c, c + (u * math.cos(a) + v * math.sin(a)) * r], 0.02, 'steel', segs=4)
    else:
        B.beam(E, (x, y, z - 0.1), (x + rnd.uniform(-0.6, 0.6), y - 0.2, z + rnd.uniform(0.6, 1.3)), 0.1, 'planks')


def pot(E, c, r, rnd):
    """The iron pot, thick lipped, lying like a cannon"""
    E.smooth('pot')
    ax = V(-0.72, -0.28, 0.62).normalized()
    u = ax.cross(V(0, 0, 1)).normalized()
    v = u.cross(ax)
    prof = [(-1.25, 0.05), (-1.18, 0.4), (-0.95, 0.72), (-0.5, 0.95), (0.0, 1.0), (0.45, 0.92), (0.85, 0.78), (1.05, 0.76), (1.1, 0.92), (1.2, 0.97), (1.3, 0.92), (1.32, 0.80), (1.2, 0.68), (0.7, 0.66), (0.3, 0.7)]
    n = 26
    R = [[c + ax * (t * r) + (u * math.cos(math.tau * k / n) + v * math.sin(math.tau * k / n)) * (q * r) for k in range(n)] for t, q in prof]
    B._emit(E, [[A[(k + 1) % n], A[k], C[k], C[(k + 1) % n]][::-1] for A, C in zip(R, R[1:]) for k in range(n)], 'pot', smooth=True)
    B._emit(E, [R[-1], R[-1][::-1]], 'void')
    for t in (-0.5, 0.45):
        E.torus(c + ax * t * r, r * 0.96, 0.05, 'junk', axis=ax, segs=26, rsegs=6)
    for s in (-1, 1):
        E.torus(c + ax * 0.2 * r + u * s * r * 1.02, 0.2, 0.04, 'steel', axis=v, segs=14, rsegs=6)


def lantern(E, c, s, post=0):
    if post:
        B.tube(E, [c - V(0.04, -0.05, post), c - V(-0.02, -0.03, post * 0.5), c + V(0.05, 0.02, 0.18 * s)], 0.028, 'planks', segs=5)
    E.sphere(c, (0.17 * s, 0.17 * s, 0.22 * s), 'lantern', segs=(12, 8))
    for q in (-0.2, 0.2):
        E.cyl(c + V(0, 0, q * s), c + V(0, 0, (q + 0.05) * s), 0.15 * s, 'iron', segs=10, solid=False, uv='box')
    for k in range(5):
        a = math.tau * k / 5
        B.tube(E, [c + V(math.cos(a) * 0.14 * s, math.sin(a) * 0.14 * s, -0.2 * s), c + V(math.cos(a) * 0.195 * s, math.sin(a) * 0.195 * s, 0), c + V(math.cos(a) * 0.14 * s, math.sin(a) * 0.14 * s, 0.2 * s)], 0.011 * s, 'iron', segs=3)


def ribs(E, c, s, n, rnd):
    """What is left of something big: arched ribs"""
    E.smooth('skull')
    for k in range(n):
        x = (k - (n - 1) / 2) * 0.26 * s
        h = s * (0.75 + 0.35 * math.sin(math.pi * (k + 0.5) / n))
        lean = rnd.uniform(-0.12, 0.12)
        if rnd.random() < 0.12:
            continue
        B.tube(E, [c + V(x, 0.35 * s, -0.1), c + V(x + lean * 0.4, 0.36 * s, h * 0.6), c + V(x + lean, 0.18 * s, h * 0.95), c + V(x + lean, -0.05 * s, h * rnd.uniform(0.82, 0.95))], 0.045 * s, 'skull', segs=6, r2=0.014 * s)


def sign(E, x, y, z, boards, rnd):
    B.beam(E, (x, y, z - 0.1), (x + 0.08, y, z + 2.25), 0.09, 'planks')
    for (m, dx, zz, a) in boards:
        w, h = rnd.uniform(0.95, 1.15), 0.27
        yaw = rnd.uniform(-18, 18)
        c = V(x + dx, y - 0.08, z + zz)
        E.box(c, (w, 0.045, h), m, rot=(0, a, yaw), solid=False)
        t = math.radians(a)
        for k in range(5):                                                              # scrawled letters
            p = c + V(math.cos(t) * (k - 2) * 0.16, -0.03 - math.sin(math.radians(yaw)) * (k - 2) * -0.16, -math.sin(t) * (k - 2) * 0.16)
            for _ in range(2):
                E.box(p + V(rnd.uniform(-0.02, 0.02), 0, rnd.uniform(-0.03, 0.03)), (rnd.choice((0.025, 0.09)), 0.012, rnd.choice((0.025, 0.14))), 'ink', rot=(0, a + rnd.uniform(-15, 15), yaw), solid=False)


def barrel(E, c, tip, rnd, sign_=False):
    """Oil drums; one leaks, one carries the trefoil"""
    from mathutils import Matrix
    E.smooth('drum')
    R = Matrix.Rotation(math.radians(tip), 3, 'Y') @ Matrix.Rotation(rnd.uniform(0, 3), 3, 'Z')
    base = V(0, 0, 0.3 if tip == 90 else 0.0)
    r, h = 0.3, 0.9
    prof = [(0.0, 0.0), (r * 1.03, 0.0), (r * 1.03, 0.04), (r, 0.06), (r, 0.28), (r * 1.05, 0.31), (r, 0.34), (r, 0.57), (r * 1.05, 0.6), (r, 0.63), (r, 0.84), (r * 1.03, 0.87), (r * 1.03, h), (r * 0.94, h), (r * 0.94, h - 0.04), (0.0, h - 0.04)]
    n = 20
    rows = [[c + base + R @ V(math.cos(math.tau * k / n) * q, math.sin(math.tau * k / n) * q, z) for k in range(n)] for q, z in prof]
    B._emit(E, [[A[k], A[(k + 1) % n], C[(k + 1) % n], C[k]] for A, C in zip(rows, rows[1:]) for k in range(n)], 'drum', smooth=True)
    if sign_:
        o = c + base + Matrix.Rotation(math.radians(tip), 3, 'Y') @ V(0, -r - 0.012, 0.45)
        for k in range(3):
            a = math.radians(90 + 120 * k)
            B._emit(E, [[o + V(math.cos(b) * q, 0, math.sin(b) * q) for b, q in ((a - 0.5, 0.05), (a - 0.5, 0.17), (a, 0.185), (a + 0.5, 0.17), (a + 0.5, 0.05))]], 'ink')
        E.cyl(o + V(0, 0.004, 0), o - V(0, 0.002, 0), 0.032, 'ink', segs=10, solid=False, uv='box')
    if tip == 90:
        B._emit(E, [[c + V(1.0 + math.cos(a) * q, math.sin(a) * q * 0.7, 0.012) for a, q in ((math.tau * k / 14, 0.55 + 0.12 * math.sin(k * 2.3)) for k in range(14))]], 'slime')
