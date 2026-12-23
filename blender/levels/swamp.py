"""The palace swamp (Core's fourth stage, stages/palace.py): islands of mud in a green lake under drowned trees, boardwalks between
them, a house in a tree, bones and junk; in the north the wall and the gate of the palace, and before it Rastaman.
"""
import random

from core3d import masonry as B
from stages import palace as SP

from levels import paints
from levels.common import *  # noqa: F401,F403
from levels.alleys import gate_arch

TITLE = 'The palace swamp'
MUSIC = 'sewer'
FLOOR = -8
LOOK = dict(sky='#1c7468', fogColor='#227a6a', fog=0.017, key=[0.4, -0.85, 0.5], keyColor='#c8ffe8', keyPower=2.4, ambient='#80d0b4', ground='#2c5c4c', ambientPower=1.7, rimPower=0, bloom=0.35, exposure=1.12, contrast=1.08,
            vignette=0.45, grain=0, fill=0.35, castDark=0.5, near=0.03, far=600, inkFar=40, over=0.75, hue=0.4,
            clouds=dict(layers=['#125048', '#186456', '#1f7a66', '#2a9478', '#237f68'], edge='#90ffd0', strength=1.0))

W = -0.55       # the lake
# islands: (x, y, radius along x, along y, height)
LAND = [(-34, -30, 13, 11, 0.5), (-10, -34, 9, 8, 0.7), (14, -32, 11, 9, 0.6), (37, -28, 9, 12, 0.8), (-36, -3, 10, 11, 0.8), (-12, -9, 10, 9, 1.0), (13, -7, 12, 10, 0.7), (38, 1, 9, 10, 0.6),
        (-35, 24, 11, 11, 0.9), (-10, 15, 9, 7, 0.6), (14, 14, 9, 7, 0.8), (37, 25, 10, 10, 0.7), (0, 34, 24, 13, 1.0)]


def height(x, y):
    """The mud: each island a low flat hill whose edge runs out under the lake"""
    e = 1.0 + 0.10 * math.sin(x * 0.45 + 1) * math.cos(y * 0.38) + 0.06 * math.sin(x * 1.1 + y * 0.9)
    h = -1.5
    for cx, cy, rx, ry, top in LAND:
        d = math.hypot((x - cx) / rx, (y - cy) / ry) / e
        k = min(1.0, max(0.0, (1.12 - d) / 0.42))
        h = max(h, -1.5 + (top + 1.5) * k * k * (3 - 2 * k))
    return h + 0.07 * math.sin(x * 1.3) * math.cos(y * 1.1) + 0.05 * math.sin(x * 0.6 + y * 1.7)


def build(E):
    paints.kit(E, paints.SWAMP)
    paints.far(E, ('#14524a', '#1a6358', '#227868'), '#e0ff90')
    rnd = random.Random(909)
    H = height

    # --- the ground, the lake over it
    field(E, -52, -50, 52, 50, 1.0, lambda x, y: H(x, y), 'mud', tile=4.0)
    with soft(E):
        E.box_mm((-120, -120, W - 0.1), (120, 120, W), 'slime', tile=6.0)
        for _ in range(140):                                                 # weed on it
            x, y = rnd.uniform(-50, 50), rnd.uniform(-48, 48)
            if H(x, y) < W - 0.1:
                r = rnd.uniform(0.15, 0.5)
                n = 9
                B._emit(E, [[V(x + math.cos(math.tau * k / n) * r, y + math.sin(math.tau * k / n) * r, W + 0.012) for k in range(n)]], rnd.choice(('leaf', 'leaf_dark')))

    def ground(x, y):
        return V(x, y, H(x, y))

    def walk(a, b, z=None, w=1.7, rail=False):
        """A boardwalk on posts, from land to land"""
        za, zb = H(*a) + 0.12, H(*b) + 0.12
        z = z if z is not None else max(0.35, min(za, zb))
        A, C = V(*a, 0), V(*b, 0)
        d = (C - A).normalized()
        L = (C - A).length
        r = 1.6
        p, q = A + d * r, C - d * r
        bridge(E, (A.x, A.y, za - 0.1), (p.x, p.y, z), w, mat='planks', rnd=rnd)
        bridge(E, (p.x, p.y, z), (q.x, q.y, z), w, mat='planks', rnd=rnd, rail='planks' if rail else None)
        bridge(E, (q.x, q.y, z), (C.x, C.y, zb - 0.1), w, mat='planks', rnd=rnd)
        s = V(-d.y, d.x, 0) * w * 0.5
        n = max(1, round((L - 2 * r) / 2.6))
        with soft(E):
            for k in range(n + 1):
                c = p.lerp(q, k / n)
                for t in (-1, 1):
                    B.beam(E, (c.x + s.x * t, c.y + s.y * t, -1.6), (c.x + s.x * t + rnd.uniform(-0.05, 0.05), c.y + s.y * t, z + rnd.uniform(0.0, 0.35)), 0.14, 'planks')
                if k % 2 == 1 and rnd.random() < 0.8:
                    t = rnd.choice((-1, 1))
                    SP.lantern(E, V(c.x + s.x * t * 1.05, c.y + s.y * t * 1.05, z + 0.95), 0.6, post=0.95)
                    lit.append((c.x + s.x * t, c.y + s.y * t, z + 1.2))

    def crown(x, y, z, r):
        """What foliage a drowned tree still carries, up under the clouds"""
        with soft(E):
            for k in range(rnd.randint(4, 6)):
                a, d = rnd.uniform(0, math.tau), rnd.uniform(0.3, 1.0) * r * 2.4
                s = rnd.uniform(2.2, 3.8) * (0.7 + 0.3 * r)
                B.boulder(E, (x + math.cos(a) * d, y + math.sin(a) * d, z - rnd.uniform(0.0, 3.4)), (s * 1.5, s * 1.5, s * 0.62), 'moss' if k % 3 else 'bark', rnd, sink=0.0)

    lit = []
    for a, b in (((-24, -31), (-16, -33)), ((-3, -33), (5, -32)), ((23, -30), (30, -29)), ((-35, -21), (-36, -12)), ((-9, -27), (-11, -16)), ((15, -25), (14, -15)), ((37, -18), (38, -7)), ((-28, -4), (-20, -8)), ((-4, -9), (3, -7)), ((23, -5), (31, 0)),
                 ((-36, 6), (-35, 15)), ((-12, -2), (-11, 9)), ((13, 1), (14, 8)), ((38, 9), (37, 17)), ((-26, 21), (-17, 17)), ((-3, 15), (6, 14)), ((21, 16), (29, 22)), ((-9, 20.5), (-7, 24.5)), ((14, 19.5), (12, 24.5)), ((-26, 28), (-20, 31)), ((28, 28), (21, 31))):
        walk(a, b, rail=False)
    for k, p in enumerate(lit):
        if k % 2 == 0:
            E.lamp(p, '#ffe080', 1.5, 9, 0.12)

    # --- trees
    trees = [(-41, -34, 1.1), (-27, -26, 0.8), (-6, -38, 1.0), (-14, -30, 0.7), (20, -37, 1.1), (9, -28, 0.7), (42, -34, 1.2), (33, -22, 0.8), (-43, 2, 1.2), (-31, -9, 0.8), (-16, -13, 0.8), (-6, -4, 1.0), (19, -12, 1.1), (8, -2, 0.8), (43, 5, 1.1),
             (34, -4, 0.7), (-41, 29, 1.2), (-29, 19, 0.8), (-15, 18, 0.9), (18, 11, 0.9), (43, 30, 1.2), (31, 20, 0.8), (-20, 38, 1.1), (21, 38, 1.2), (24, -8, 0.6), (-40, -24, 0.7)]
    for x, y, r in trees:
        with soft(E):
            h = rnd.uniform(14, 19)
            SP.tree(E, x, y, H(x, y) - 0.1, h, r, rnd, roots=6, segs=11, rings=8)
        crown(x, y, h, r)
        E.cyl((x, y, -1), (x, y, 9), r * 1.15, 'collide', segs=9)
    for _ in range(46):                                                      # standing in the lake, and all round
        for _try in range(30):
            x, y = rnd.uniform(-58, 58), rnd.uniform(-56, 56)
            if H(x, y) < -1.0 or abs(x) > 50 or abs(y) > 49:
                break
        r = rnd.uniform(0.5, 1.1)
        with soft(E):
            h = rnd.uniform(14, 22)
            SP.tree(E, x, y, -1.4, h, r, rnd, roots=4, segs=8, rings=6)
        crown(x, y, h - 2, r)
        E.cyl((x, y, -2), (x, y, 9), r * 1.1, 'collide', segs=7)
        if rnd.random() < 0.5:                                               # huts and lights up in them
            z = rnd.uniform(4, 9)
            with soft(E):
                E.cyl((x, y, z), (x, y, z + 0.12), r + rnd.uniform(0.8, 1.4), 'shingle', segs=10)
                for j in range(rnd.randint(2, 4)):
                    a = rnd.uniform(0, math.tau)
                    E.sphere((x + math.cos(a) * (r + 0.7), y + math.sin(a) * (r + 0.7), z + rnd.uniform(0.3, 1.0)), 0.09, 'far_light', segs=(6, 4))
    with soft(E):
        for _ in range(60):                                                  # vines
            x, y = rnd.uniform(-46, 46), rnd.uniform(-46, 46)
            z = rnd.uniform(3.4, 6)
            B.tube(E, [V(x, y, 14), V(x + rnd.uniform(-0.4, 0.4), y, 10), V(x + rnd.uniform(-0.3, 0.3), y + rnd.uniform(-0.3, 0.3), z)], 0.04, 'leaf_dark', segs=4, r2=0.02)
        for _ in range(190):                                                 # ferns
            x, y = rnd.uniform(-48, 48), rnd.uniform(-46, 46)
            if H(x, y) > W + 0.15:
                SP.fern(E, ground(x, y), rnd.uniform(0.5, 1.2), rnd)
        for _ in range(26):
            x, y = rnd.uniform(-48, 48), rnd.uniform(-46, 46)
            if H(x, y) > 0.1:
                if rnd.random() < 0.4:
                    SP.ribs(E, ground(x, y), rnd.uniform(0.8, 1.5), rnd.randint(4, 6), rnd)
                else:
                    SP.skull(E, ground(x, y) + V(0, 0, 0.12), rnd.uniform(0.15, 0.22), rnd.uniform(0, 360), rnd)
    # stones on the shores, big ones to climb
    for _ in range(90):
        x, y = rnd.uniform(-48, 48), rnd.uniform(-46, 46)
        if -0.75 < H(x, y) < 0.05:
            s = rnd.uniform(0.3, 0.9)
            B.boulder(E, ground(x, y), (s * 1.3, s, s * 0.8), 'moss', rnd, sink=0.25)

    # --- heaps of junk to fight round
    for x, y, rx, ry, h in ((-38, -36, 3.2, 2.2, 1.9), (17, -29, 2.4, 1.8, 1.5), (40, -23, 2.4, 2.0, 1.8), (-32, 2, 2.4, 2.0, 1.5), (16, -3, 2.8, 1.8, 1.6), (-31, 28, 2.6, 2.0, 1.7), (40, 20, 2.4, 2.0, 1.6), (-9, -13, 2.0, 1.6, 1.2)):
        z = H(x, y) - 0.1
        top = B.heap(E, (x, y, z), rx, ry, h, 'moss', rnd, stones='moss', n=14, size=(0.2, 0.55), seg=(16, 5))
        with soft(E):
            for _ in range(7):
                SP.junk(E, x + rnd.uniform(-0.7, 0.7) * rx, y + rnd.uniform(-0.7, 0.7) * ry, top, rnd)
    with soft(E):
        SP.pot(E, ground(-33, -24) + V(0, 0, 0.75), 1.0, rnd)
        SP.pot(E, ground(36, -34) + V(0, 0, 0.75), 1.0, rnd)
    for x, y in ((-33, -24), (36, -34)):
        z = H(x, y)
        collide(E, (x - 1.0, y - 0.9, z - 0.3), (x + 1.0, y + 0.9, z + 1.5))
    for x, y, tip, k in ((-29, -34, 0, 1), (-28.2, -33.4, 0, 0), (10, -36, 0, 1), (11, -35.4, 90, 0), (33, 4, 0, 0), (33.8, 4.6, 0, 1), (-39, 20, 0, 0), (12, 12, 0, 1), (-14, 13, 0, 0), (40, -2, 90, 0)):
        thing(E, 'drum', ground(x, y) + V(0, 0, 0.02), rnd.uniform(0, 360))
    for x, y, a, b in ((-30, -29.5, 20, (('sign_red2', -0.12, 1.95, -8), ('sign_violet', 0.32, 1.55, 6))), (-13, -5, -30, (('sign_orange', 0, 1.35, -14), ('sign_violet', 0.2, 1.75, 8))), (12, 9, 40, (('sign_red2', 0, 1.9, -6),)), (-3, 24.5, 0, (('sign_red2', -0.1, 1.95, 8), ('sign_red2', 0.2, 1.5, -5)))):
        with soft(E), turned(E, ground(x, y), a):
            SP.sign(E, 0, 0, 0, b, rnd)
    for x, y, a in ((-33.5, -27, 40), (-17, -29, 200), (2, -28, 160), (26.5, -29, 90), (-33, -12, 200), (35, -8, 180), (-9, 10.5, 0), (14.5, 9.5, 180), (-34, 14.5, 180), (36, 16.5, 200), (-19.5, 31, -90), (19.5, 31, 90), (-7, 24.6, 180), (9, 25.4, 180)):
        post_lamp(E, ground(x, y), 3.7, a, '#ffe6a0', 1.7, 11)
    for x, y in ((-22, -34), (7, -10), (-36, 27), (34, 27), (18, -34), (-8, 12)):
        fire(E, ground(x, y))

    tree_house(E, rnd)
    palace(E, rnd)

    # --- the end of the world: rocks, and behind them nothing but trees
    for k in range(120):
        a = math.tau * k / 120
        x, y = max(-49.5, min(49.5, 70 * math.cos(a))), max(-48, min(49.5, 70 * math.sin(a)))
        if y > 45 and abs(x) < 24:
            continue
        s = rnd.uniform(2.4, 4.2)
        B.boulder(E, (x + rnd.uniform(-0.6, 0.6), y + rnd.uniform(-0.6, 0.6), -1.6), (s * 1.2, s, s * rnd.uniform(1.0, 1.5)), rnd.choice(('rock_dark', 'moss')), rnd, sink=0.1)
    for q in ((-51, -50, -48.6, 50), (48.6, -50, 51, 50), (-50, -50, 50, -47.2), (-50, 47.4, 50, 50)):
        collide(E, (q[0], q[1], -3), (q[2], q[3], 30))
    skyline(E, 66, rnd, z=-3, heights=((14, 24), (20, 34), (30, 50)), lit=0.012, gap=0.05)
    with soft(E):
        for k in range(90):                                                  # trunks in the haze
            a, r = rnd.uniform(0, math.tau), rnd.uniform(56, 66)
            E.cyl((r * math.cos(a), r * math.sin(a), -3), (r * math.cos(a) + rnd.uniform(-2, 2), r * math.sin(a), 30), rnd.uniform(0.8, 1.8), 'far_0', r2=0.5, segs=7)

    E.mark('start', (-37, -30, H(-37, -30)), (1, 0.2))
    spots = [('manolo', -27, -30), ('manolo', -30, -22), ('fatsy', -11, -35), ('stinky', -8, -31), ('manolo', 12, -33), ('scotty', 16, -34), ('willy', 38, -30), ('manolo', 34, -26), ('manolo', -37, -6), ('fatsy', -39, 1), ('stinky', -33, -5), ('willy', -13, -10), ('manolo', -10, -6), ('scotty', 12, -9),
             ('manolo', 16, -10), ('stinky', 10, -4), ('fatsy', 39, 1), ('manolo', 36, 4), ('manolo', -36, 23), ('scotty', -33, 22), ('willy', -10, 14), ('manolo', 13, 14), ('stinky', 16, 15), ('manolo', 37, 26), ('fatsy', 39, 23), ('mutant', -16, 32), ('mutant', 17, 32)]
    foes(E, [(k, x, y, H(x, y)) for k, x, y in spots] + [('manolo', -13, -11, 5.2)])
    E.mark('boss_rastaman', (0, 36, H(0, 36)), (0, -1))
    E.mark('kid', (39.5, 29.0, H(39.5, 29)), (-1, -0.5))
    for k, (x, y) in enumerate(((-40, -28), (-5, -36), (40, -26), (-40, -1), (14, 17), (-38, 27), (0, 27), (36, 3))):
        E.mark(f'heart_{k + 1}', (x, y, H(x, y)))
    E.mark('heart_9', (-10, -7.4, 5.2))
    z = H(-46, -30)
    gate_arch(E, (-45.0, -30, H(-44.5, -30)), 270, '#6090ff')
    E.mark('gate_alleys', (-45.2, -30, H(-44.5, -30)), (1, 0))
    gate_arch(E, (45.0, 1, H(44.5, 1)), 90, '#ff80d0')
    E.mark('gate_rooftops', (45.2, 1, H(44.5, 1)), (-1, 0))


def tree_house(E, rnd):
    """The house in the great tree of the middle island: a deck round the trunk one can climb to, a rope bridge to the next tree"""
    H = height
    x, y, z = -13.0, -9.0, 5.2
    with soft(E):
        SP.tree(E, x, y, H(x, y) - 0.1, 17, 1.5, rnd, roots=8, segs=14, rings=10)
        for k in range(7):
            a = math.tau * k / 7
            B.boulder(E, (x + math.cos(a) * 3, y + math.sin(a) * 3, 13 + rnd.uniform(0, 2.5)), (5, 5, 2.2), 'moss', rnd, sink=0.0)
    E.cyl((x, y, -1), (x, y, 13), 1.55, 'collide', segs=10)
    r = 4.4
    with soft(E):
        n = 40
        for k in range(n):
            a = math.tau * k / n
            for q in (2.1, 3.3, 4.2):
                w = math.tau * q / n * 0.95
                E.box((x + math.cos(a) * q, y + math.sin(a) * q, z - 0.04), (1.12, w, 0.07), 'hut', rot=(0, rnd.uniform(-1, 1), math.degrees(a)))
        for k in range(8):
            a = math.tau * k / 8 + 0.2
            c, s = math.cos(a), math.sin(a)
            B.beam(E, (x + c * 1.2, y + s * 1.2, z - 2.4), (x + c * 3.9, y + s * 3.9, z - 0.1), 0.18, 'planks')
    E.cyl((x, y, z - 0.12), (x, y, z), r + 0.35, 'collide', segs=20)
    # the rail, open where the stair comes up and where the bridge goes
    open_ = (-90, 0)
    m = 20
    for k in range(m):
        a0, a1 = 360 * k / m - 9, 360 * (k + 1) / m - 9
        mid = (a0 + a1) / 2
        if any(abs(math.remainder(mid - o, 360)) < 17 for o in open_):
            continue
        p, q = [(x + math.cos(math.radians(t)) * (r + 0.2), y + math.sin(math.radians(t)) * (r + 0.2)) for t in (a0, a1)]
        with soft(E):
            B.beam(E, (*p, z), (*p, z + 1.0), 0.09, 'planks')
            for h in (0.5, 0.95):
                B.beam(E, (*p, z + h), (*q, z + h), 0.06, 'planks')
        E.quad([(*p, z), (*q, z), (*q, z + 1.0), (*p, z + 1.0)], 'collide', double=True)
    # the round hut of boards on the far side, lit, and its shingles
    with soft(E):
        rr, cx, cy = 1.7, x - 1.6, y + 1.4
        for k in range(26):
            a = math.tau * k / 26
            if 5 < k % 26 < 0:
                continue
            px, py = cx + math.cos(a) * rr, cy + math.sin(a) * rr
            w = math.tau * rr / 26 * 1.05
            yaw = math.degrees(a) + 90
            if k % 5 in (1, 2):
                E.box((px, py, z + 0.35), (w, 0.07, 0.7), 'hut', rot=(0, 0, yaw))
                E.box((px, py, z + 1.75), (w, 0.07, 0.4), 'hut', rot=(0, 0, yaw))
                E.box((cx + math.cos(a) * (rr - 0.08), cy + math.sin(a) * (rr - 0.08), z + 1.1), (w, 0.02, 0.9), 'window_glow', rot=(0, 0, yaw))
            else:
                E.box((px, py, z + 0.97), (w, 0.07, 1.94), 'hut', rot=(0, rnd.uniform(-2, 2), yaw))
        for j in range(5):
            q, n = 2.4 - 0.46 * j, 26 - j * 4
            for k in range(n):
                a = math.tau * (k + 0.5 * (j % 2)) / n
                E.box((cx + math.cos(a) * q, cy + math.sin(a) * q, z + 1.95 + 0.36 * j), (math.tau * q / n * 1.12, 0.75, 0.045), 'shingle', rot=(38 + rnd.uniform(-4, 4), 0, math.degrees(a) + 90))
    E.cyl((x - 1.6, y + 1.4, z), (x - 1.6, y + 1.4, z + 2.4), 1.75, 'collide', segs=12)
    E.lamp((x - 0.5, y + 3.6, z + 1.4), '#ffc860', 2.0, 9, 0.1)
    E.lamp((x + 2, y - 3, z - 0.8), '#ffc860', 1.6, 9, 0.1)
    # the stair up from the south, in two flights
    zz = H(x + 7.0, y - 7.6)
    stairs(E, (x + 7.0, y - 7.6, zz), (x + 1.4, y - 7.6, 3.0), 1.6, 'planks', rail='planks')
    E.box_mm((x - 0.9, y - 8.5, 2.9), (x + 1.6, y - 6.7, 3.0), 'planks')
    for q in ((-0.7, -8.3), (1.3, -8.3), (-0.7, -6.9), (1.3, -6.9)):
        E.box((x + q[0], y + q[1], 1.3), (0.16, 0.16, 3.4), 'planks')
    stairs(E, (x + 0.05, y - 7.0, 3.0), (x + 0.05, y - 4.2, z), 1.5, 'planks')
    # the rope bridge to the tree on the next island, a stair down there
    X, Y = 6.8, -9.0
    bridge(E, (x + 4.4, y, z), (X, Y, z), 1.2, mat='planks', rail='cable', sag=0.7, rnd=rnd)
    E.box_mm((X - 0.2, Y - 1.4, z - 0.12), (X + 2.6, Y + 1.4, z), 'hut')
    for q in ((0, -1.2), (0, 1.2), (2.4, -1.2), (2.4, 1.2)):
        E.box((X + q[0], Y + q[1], z / 2 - 0.4), (0.2, 0.2, z + 0.8), 'planks')
    stairs(E, (X + 1.7, Y + 8.6, H(X + 1.7, Y + 8.6)), (X + 1.7, Y + 1.3, z), 1.4, 'planks', rail='planks')


def palace(E, rnd):
    """The wall and the gate of the palace in the north, ice blue light behind its bars; the yard before it, where Rastaman stands"""
    H = height
    y, z = 44.0, height(0, 42) - 0.2
    x0, x1 = -24.0, 24.0
    f = B.cut(B.broken_top(z + 7.0, 3, 0.8), B.arch(0, 3.6, z - 1, z + 4.6))
    with soft(E):
        B.wall(E, f, x0, x1, z - 2.5, z + 8.2, y, 1.6, 'gate', seed=3, stones=('gate_rock', lambda p, q: q > z + 5.6), cell=0.25, merge=True)
        E.quad([(-2.2, y + 1.2, z - 0.1), (2.2, y + 1.2, z - 0.1), (2.2, y + 1.2, z + 5), (-2.2, y + 1.2, z + 5)], 'ice')
        for k in range(8):
            x = (k - 3.5) * 0.46
            B.tube(E, [V(x, y + 0.5, z - 0.1), V(x + rnd.uniform(-0.04, 0.04), y + 0.5, z + 2.4), V(x, y + 0.5, z + 4.6)], 0.06, 'iron', segs=7)
        for q in (1.0, 2.4, 3.6):
            E.box((0, y + 0.5, z + q), (3.7, 0.08, 0.13), 'iron')
        B.stone_arch(E, 0, z, 3.6, 4.6, y, rnd, mat='gate_rock', depth=0.8)
    collide(E, (x0, y, -3), (x1, y + 2, 20))
    for s in (-1, 1):                                                        # towers beside it, lamps on arms of rock
        E.cyl((s * 6.2, y, -1.5), (s * 6.2, y, z + 8.6), 1.7, 'gate', r2=1.5, segs=16)
        with soft(E):
            E.cyl((s * 6.2, y, z + 8.6), (s * 6.2, y, z + 11.4), 2.1, 'shingle', r2=0.05, segs=16)
            E.cyl((s * 6.2, y, z + 8.3), (s * 6.2, y, z + 8.7), 1.9, 'gate_rock', segs=16)
            for q in (3.2, 6.0):
                E.box((s * 6.2, y - 1.66, z + q), (0.5, 0.1, 0.9), 'window_glow')
            SP.lantern(E, V(s * 3.4, y - 0.7, z + 3.5), 1.5)
            SP.skull(E, V(s * 2.75, y - 0.45, z + 5.0), 0.42, 0, rnd)
        E.lamp((s * 3.4, y - 1.4, z + 3.4), '#ffe080', 1.9, 11, 0.12)
        B.boulders(E, (s * 4, y - 0.6, z), (1.2, 0.6), 7, (0.4, 1.1), 'gate_rock', rnd)
    E.lamp((0, y - 1.6, z + 2.0), '#50d8ff', 2.4, 11)
    for x, yy in ((-13, 30), (13, 30), (-13, 40), (13, 40)):                 # pillars round the yard, broken
        h = rnd.uniform(2.2, 4.6)
        g = H(x, yy)
        E.cyl((x, yy, g - 0.5), (x, yy, g + h), 0.7, 'gate', segs=14)
        with soft(E):
            E.cyl((x, yy, g - 0.3), (x, yy, g + 0.35), 0.95, 'gate_rock', segs=14)
            B.boulders(E, (x, yy, g + h - 0.1), (0.4, 0.4), 4, (0.3, 0.6), 'gate_rock', rnd)
        B.boulders(E, (x + 1.4, yy, g), (0.8, 0.8), 4, (0.3, 0.7), 'gate_rock', rnd)
    for x in (-9, 9):
        fire(E, V(x, 27, H(x, 27)))
        fire(E, V(x, 41.5, H(x, 41.5)))
