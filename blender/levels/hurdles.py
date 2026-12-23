"""What stands in the way in the chase, and what there is to pick up (apps/web/src/game/runner.ts; the same order there in ``KINDS``).

Each stands on the ground in the middle of a square of its own, 30 m apart, as in levels/things.py. One runs along +x: they are as
wide as a lane across it (y), 1.9 m. Over the low ones one jumps (0.8 m), under the high ones one slides (1.2 m are free); on the
long ones one can run, and the ramp leads up.
"""
import random

from core3d import masonry as B
from sets import cars
from sets import toonkit as T

from levels import paints, things
from levels.common import *  # noqa: F401,F403

TITLE = 'Hurdles'
MUSIC = ''
FLOOR = -100
LOOK = {}
W = 1.9
TOP = 2.1       # how high the long ones are


def stripes(E, x, z0, z1, d=0.05):
    """A board across the lane, red and white"""
    n = 7
    for k in range(n):
        y0, y1 = -W / 2 + W * k / n, -W / 2 + W * (k + 1) / n
        E.box_mm((x - d / 2, y0, z0), (x + d / 2, y1, z1), 'cone_red' if k % 2 == 0 else 'cone_white')


def barrier(E, rnd):
    for y in (-0.8, 0.8):
        for s in (-1, 1):
            B.beam(E, (s * 0.28, y, 0), (0, y, 0.74), 0.06, 'beam')
    stripes(E, -0.06, 0.50, 0.78)
    stripes(E, -0.10, 0.18, 0.36)


def boxes(E, rnd):
    for y, a in ((-0.52, 3), (0.5, -5)):
        with turned(E, (0, y, 0.37), a):
            things.crate(E, rnd)


def tyres(E, rnd):
    for k in range(2):
        for y in (-0.62, 0.0, 0.62):
            B.tyre(E, (rnd.uniform(-0.05, 0.05), y + rnd.uniform(-0.03, 0.03), 0.17 + 0.30 * k), rnd, 'rubber', R=0.24, r=0.15)
    B.tyre(E, (0, 0.2, 0.68), rnd, 'rubber', R=0.24, r=0.11)


def drums(E, rnd):
    for x, z in ((0, 0.31),):
        for y in (-0.47, 0.47):
            with turned(E, M=Matrix.Translation(V(x, y, z)) @ Matrix.Rotation(math.radians(90), 4, 'X') @ Matrix.Rotation(rnd.uniform(0, 6), 4, 'Z')):
                things.drum(E, rnd)
    for x in (-0.36, 0.36):
        E.box((x, 0, 0.06), (0.12, 1.8, 0.12), 'beam')


def scaffold(E, rnd):
    for y in (-0.92, 0.92):
        for x in (-0.3, 0.3):
            E.cyl((x, y, 0), (x, y, 2.5), 0.045, 'steel', segs=8)
        E.box((0, y, 0.03), (0.9, 0.2, 0.06), 'beam')
    for z in (1.28, 1.66, 2.04):
        E.box((-0.36, 0, z + 0.13), (0.05, W + 0.1, 0.27), 'board', rot=(rnd.uniform(-1.5, 1.5), 0, 0))
    stripes(E, -0.40, 1.22, 1.40, 0.04)
    E.box((0, 0, 2.42), (0.8, W + 0.1, 0.06), 'board')


def washing(E, rnd):
    for y in (-0.98, 0.98):
        E.cyl((0, y, 0), (0, y, 2.5), 0.05, 'steel', segs=8)
        E.cyl((0, y, 0), (0, y, 0.10), 0.22, 'dressed', segs=12)
    E.cyl((0, -0.98, 2.44), (0, 0.98, 2.44), 0.03, 'steel', segs=6)
    with turned(E, (0, 0, 0), 90):
        for a, b, m in ((-0.92, -0.28, 'cloth'), (-0.24, 0.40, 'tarp'), (0.44, 0.93, 'cloth')):
            B.cloth_strip(E, a, b, 2.44, 1.18, 0, m, rnd, torn=0.04)


def girder(E, rnd):
    """A slab that came down, and hangs on two stumps of wall"""
    for y in (-0.88, 0.88):
        for z in range(4):
            B.block(E, (rnd.uniform(-0.04, 0.04), y, 0.15 + z * 0.3), (0.55, 0.28, 0.29), 'masonry', rnd)
    B.block(E, (0, 0, 1.48), (0.75, W + 0.1, 0.5), 'stucco', rnd, rough=0.03, bevel=0.04)
    for k in range(5):
        y = -0.7 + 0.35 * k
        B.tube(E, [V(-0.36, y, 1.55), V(-0.6, y + rnd.uniform(-0.1, 0.1), 1.6), V(-0.8, y + rnd.uniform(-0.15, 0.15), 1.5 + rnd.uniform(-0.1, 0.2))], 0.018, 'iron', segs=4)
    for k in range(4):
        B.boulder(E, (rnd.uniform(-0.2, 0.2), rnd.uniform(-0.7, 0.7), 1.80), rnd.uniform(0.12, 0.24), 'masonry', rnd)


def van(E, rnd):
    cars.car(E, (0, 0, 0), 180, 'van', 'van', wreck=True)


def saloon(E, rnd):
    cars.car(E, (0, 0, 0), 180, 'saloon', 'car', wreck=True)


def long_one(E, rnd):
    """A container, 9 m"""
    L = 9.0
    E.box_mm((-L / 2, -W / 2 + 0.04, 0.16), (L / 2, W / 2 - 0.04, TOP - 0.02), 'box_blue')
    for x in [-L / 2 + 0.25 + 0.5 * k for k in range(18)]:                  # its ribs
        for s in (-1, 1):
            E.box((x, s * (W / 2 - 0.02), TOP / 2 + 0.05), (0.22, 0.06, TOP - 0.45), 'box_blue2')
    for z in (0.20, TOP - 0.08):
        for s in (-1, 1):
            E.box((0, s * (W / 2 - 0.02), z), (L + 0.04, 0.12, 0.16), 'box_edge')
        for x in (-L / 2, L / 2):
            E.box((x, 0, z), (0.12, W, 0.16), 'box_edge')
    for x in (-L / 2, L / 2):
        for s in (-1, 1):
            E.box((x, s * (W / 2 - 0.06), TOP / 2), (0.12, 0.13, TOP - 0.1), 'box_edge')
    for s in (-1, 1):                                                       # the doors, with their bars
        E.box((-L / 2 - 0.03, s * 0.42, TOP / 2), (0.05, 0.80, TOP - 0.42), 'box_blue2')
        for y in (0.22, 0.62):
            E.cyl((-L / 2 - 0.08, s * y, 0.3), (-L / 2 - 0.08, s * y, TOP - 0.28), 0.025, 'steel', segs=6)
    for x in (-3.4, 3.4):
        E.box((x, 0, 0.08), (0.5, W - 0.1, 0.16), 'beam')


def ramp_up(E, rnd):
    """Planks up on to a long one: 3.4 m, its high end at +x"""
    L = 3.4
    for k in range(6):
        y = -W / 2 + W * (k + 0.5) / 6
        d = rnd.uniform(-0.10, 0.10)
        q = [V(-L / 2 + d, y - W / 12 + 0.012, 0.02), V(L / 2, y - W / 12 + 0.012, TOP), V(L / 2, y + W / 12 - 0.012, TOP), V(-L / 2 + d, y + W / 12 - 0.012, 0.02)]
        B._emit(E, [q, [p - V(0, 0, 0.07) for p in reversed(q)], [q[0], q[3], q[3] - V(0, 0, 0.07), q[0] - V(0, 0, 0.07)], [q[1], q[0], q[0] - V(0, 0, 0.07), q[1] - V(0, 0, 0.07)], [q[3], q[2], q[2] - V(0, 0, 0.07), q[3] - V(0, 0, 0.07)]], 'board')
    for t in (0.35, 0.65, 0.92):
        x, z = -L / 2 + L * t, TOP * t
        for y in (-0.8, 0.8):
            E.box_mm((x - 0.06, y - 0.06, 0), (x + 0.06, y + 0.06, z - 0.08), 'beam')
        E.box_mm((x - 0.05, -0.86, z - 0.16), (x + 0.05, 0.86, z - 0.07), 'beam')
    for s in (-1, 1):                                                       # yellow edges: this way up
        a, b = V(-L / 2, s * (W / 2 - 0.02), 0.06), V(L / 2, s * (W / 2 - 0.02), TOP + 0.04)
        B.beam(E, a, b, 0.07, 'mark')


def comer(E, rnd):
    """The round car of the demo, on its way towards one"""
    cars.bubble(E, (0, 0, 0), 180, paint='car2')
    for s in (-1, 1):
        E.sphere((-1.62, s * 0.48, 0.62), (0.10, 0.15, 0.15), 'unlit_head', segs=(10, 8))


def disc(E, rnd):
    """A floppy disk, 3.5 inch: 0.44 m of it"""
    s, d = 0.22, 0.022
    E.prism([(-s, -s), (s - 0.05, -s), (s, -s + 0.05), (s, s), (-s, s)], -d, d, 'unlit_disc')
    for q in (-1, 1):
        E.box((-0.09, 0.0, q * d), (0.23, 0.33, 0.012), 'unlit_paper')
        for k in range(3):
            E.box((-0.03 - 0.055 * k, 0.0, q * (d + 0.007)), (0.012, 0.25, 0.004), 'unlit_disc')
        E.box((0.145, -0.02, q * d), (0.15, 0.22, 0.014), 'unlit_metal')
        E.box((0.145, 0.035, q * (d + 0.008)), (0.10, 0.05, 0.004), 'unlit_dark')


def magnet(E, rnd):
    n, R, r = 14, 0.24, 0.085
    p = [V(math.sin(math.pi * (k / n - 0.5)) * R, 0, -math.cos(math.pi * (k / n - 0.5)) * R - 0.04) for k in range(n + 1)]
    B.tube(E, p, r, 'unlit_red', segs=8)
    for s in (-1, 1):
        E.cyl((s * R, 0, -0.05), (s * R, 0, 0.13), r, 'unlit_red', segs=10)
        E.cyl((s * R, 0, 0.13), (s * R, 0, 0.26), r * 1.02, 'unlit_paper', segs=10)


def shoes(E, rnd):
    for y in (-0.13, 0.13):
        with turned(E, (0, y, -0.1)):
            E.sphere((0.10, 0, 0.12), (0.20, 0.095, 0.10), 'unlit_green', segs=(12, 8))
            E.sphere((-0.10, 0, 0.17), (0.12, 0.09, 0.15), 'unlit_green', segs=(12, 8))
            E.box((0.02, 0, 0.03), (0.44, 0.17, 0.06), 'unlit_paper')
            for k in range(4):                                              # springs under them
                E.torus((-0.08, 0, -0.03 - 0.045 * k), 0.06, 0.014, 'unlit_metal')
                E.torus((0.12, 0, -0.03 - 0.045 * k), 0.06, 0.014, 'unlit_metal')


def lid(E, rnd):
    """The lid of a dustbin: it takes one knock"""
    M = Matrix.Rotation(math.radians(90), 4, 'Y')
    with turned(E, M=M):
        things.turned_body(E, [(0.0, 0.11), (0.10, 0.105), (0.24, 0.06), (0.32, 0.0), (0.34, -0.03), (0.32, -0.035), (0.0, 0.02)], 'unlit_metal', 20)
        E.torus((0, 0, 0.0), 0.335, 0.024, 'unlit_blue', segs=24)
        E.torus((0, 0, 0.12), 0.07, 0.02, 'unlit_blue', segs=12)


def star(E, rnd):
    """Points twice over"""
    p = [((0.32 if k % 2 == 0 else 0.14) * math.cos(math.radians(90 + 36 * k)), (0.32 if k % 2 == 0 else 0.14) * math.sin(math.radians(90 + 36 * k))) for k in range(10)]
    with turned(E, M=Matrix.Rotation(math.radians(90), 4, 'X')):
        for a, b in zip(p, p[1:] + p[:1]):                                  # a roof on each point
            B._emit(E, [[V(*a, 0), V(*b, 0), V(0, 0, 0.10)], [V(*b, 0), V(*a, 0), V(0, 0, -0.10)]], 'unlit_star')


KINDS = [barrier, boxes, tyres, drums, scaffold, washing, girder, van, saloon, long_one, ramp_up, comer, disc, magnet, shoes, lid, star]


def build(E):
    paints.kit(E, paints.NIGHT, 1.22)
    for n, c in (('label', '#d8d2c0'), ('cone_red', '#e0402a'), ('cone_white', '#f0ece0'), ('mark', '#ffc83c'), ('box_blue', '#3a5a8c'), ('box_blue2', '#466aa0'), ('box_edge', '#2a4068'),
                 ('unlit_disc', '#ffc21c'), ('unlit_paper', '#fff6dc'), ('unlit_metal', '#c8d2e6'), ('unlit_dark', '#2a2434'), ('unlit_red', '#ff3a34'), ('unlit_green', '#4cdc58'),
                 ('unlit_blue', '#48a8ff'), ('unlit_star', '#ff70e0'), ('unlit_head', '#fff2c0')):
        T.flat(E, n, c)
    rnd = random.Random(8)
    for i, k in enumerate(KINDS):
        with turned(E, (30 * i + 15, 15, 0), 0):
            k(E, rnd)
