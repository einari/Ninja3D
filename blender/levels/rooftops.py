"""The rooftops (Core's third stage, stages/roof.py): flat roofs of the towers high over the city, joined by bridges, planks and
leaps. He who falls comes back to where he last stood.
"""
import random

from core3d import masonry as B
from stages import roof as SR

from levels import paints
from levels.common import *  # noqa: F401,F403
from levels.alleys import gate_arch

TITLE = 'The rooftops'
MUSIC = 'rooftops'
FLOOR = -9
LOOK = dict(sky='#5a1c50', fogColor='#642456', fog=0.0095, key=[-0.5, -0.75, 0.55], keyColor='#ffc8d0', keyPower=2.6, ambient='#b888c0', ground='#5a3060', ambientPower=1.8, rimPower=0, bloom=0.35, exposure=1.15, contrast=1.08,
            vignette=0.4, grain=0, fill=0.35, castDark=0.5, near=0.03, far=700, inkFar=45, over=0.75, hue=0.4,
            clouds=dict(layers=['#3a1244', '#4c1a50', '#60225a', '#782c64', '#6a2860'], edge='#e87aa8', moon='#ffe8f0', moonDir=[0.5, 0.42, -0.75], stars=0.4, strength=1.0))

# name: (x0, y0, x1, y1, height of the roof)
R = dict(a=(-46, -8, -30, 8, 0.0), b=(-25, -12, -9, 5, 1.6), c=(-27, 10, -11, 27, 3.2), d=(-47, 13, -32, 30, 1.2), e=(-4, -7, 15, 11, 4.2), f=(-6, 16, 11, 33, 6.4), g=(16, 17, 32, 33, 8.4), h=(20, -7, 35, 11, 5.6),
         i=(40, -10, 52, 9, 4.0), j=(-22, -34, -5, -17, 2.6), k=(0, -33, 17, -13, 3.6), l=(23, -36, 42, -14, 6.6), m=(-46, -32, -28, -14, 1.0), n=(-24, 32, -10, 46, 4.6), o=(37, 15, 51, 31, 6.2))
# from one to the other: (roof, point) to (roof, point): kind
WAYS = [('a', (-30, 0), 'b', (-25, 0), 'bridge'), ('b', (-17, 5), 'c', (-17, 10), 'bridge'), ('c', (-27, 20), 'd', (-32, 20), 'bridge'), ('a', (-39, 8), 'd', (-39, 13), 'plank'), ('b', (-9, -4), 'e', (-4, -4), 'bridge'),
        ('c', (-11, 22), 'f', (-6, 22), 'bridge'), ('e', (4, 11), 'f', (4, 16), 'plank'), ('f', (11, 26), 'g', (16, 26), 'bridge'), ('g', (26, 17), 'h', (26, 11), 'bridge'), ('e', (15, 4), 'h', (20, 4), 'bridge'),
        ('h', (35, 0), 'i', (40, 0), 'bridge'), ('i', (46, 9), 'o', (46, 15), 'bridge'), ('g', (32, 24), 'o', (37, 24), 'plank'), ('b', (-14, -12), 'j', (-14, -17), 'bridge'), ('j', (-5, -26), 'k', (0, -26), 'bridge'),
        ('k', (10, -13), 'e', (10, -7), 'plank'), ('k', (17, -22), 'l', (23, -22), 'bridge'), ('a', (-38, -8), 'm', (-38, -14), 'bridge'), ('m', (-28, -24), 'j', (-22, -24), 'plank'), ('c', (-17, 27), 'n', (-17, 32), 'bridge'),
        ('l', (32, -14), 'h', (32, -7), 'plank')]


def build(E):
    paints.kit(E, paints.ROOFS)
    paints.far(E, ('#481a48', '#5a2252', '#6c2a5c'), '#ffb070')
    rnd = random.Random(303)
    tower = dict(wall='tower', trim='dressed', stone='masonry', back='stucco_dark', win=(1.0, 1.8), floor=3.4, sill=1.2, lit=0.3, boards=0.25, framed=0.35, bands=lambda h: [h - 3.4], pitch=2.8, cell=0.4, blind=0.2)
    kinds = [tower, {**tower, 'wall': 'stucco'}, {**tower, 'wall': 'bricks'}, {**tower, 'wall': 'stucco_dark', 'lit': 0.45}]

    # gaps in the parapets where a way leads over
    gaps = {q: {'S^': [], 'N^': [], 'E^': [], 'W^': []} for q in R}
    for p, a, q, b, _ in WAYS:
        for n, c in ((p, a), (q, b)):
            x0, y0, x1, y1, _z = R[n]
            side, t = ('W^', y1 - c[1]) if abs(c[0] - x0) < 0.01 else ('E^', c[1] - y0) if abs(c[0] - x1) < 0.01 else ('S^', c[0] - x0) if abs(c[1] - y0) < 0.01 else ('N^', x1 - c[0])
            gaps[n][side].append((t - 1.1, t + 1.1))
    deep = 15.0
    for i, (n, (x0, y0, x1, y1, z)) in enumerate(R.items()):
        with turned(E, (0, 0, z - deep)):
            block(E, x0, y0, x1, y1, deep, kinds[i % 4], rnd, sides='SENW', roof='flat', free=gaps[n], parapet=0.55, deep=1.0)
        with soft(E):
            E.box_mm((x0 + 0.3, y0 + 0.3, z - 30), (x1 - 0.3, y1 - 0.3, z - deep), 'void')
        for _ in range(3):                                                   # patches and puddles on the felt
            puddle(E, (rnd.uniform(x0 + 2, x1 - 2), rnd.uniform(y0 + 2, y1 - 2), z), rnd.uniform(0.6, 1.5), rnd.uniform(0.4, 1.0), rnd)
        litter(E, x0 + 1, y0 + 1, x1 - 1, y1 - 1, 7, rnd, z)
    for p, a, q, b, kind in WAYS:
        za, zb = R[p][4], R[q][4]
        d = V(b[0] - a[0], b[1] - a[1], 0).normalized() * 0.55
        # (its ends lie on the roofs, a little way in)
        A, C = V(a[0], a[1], za + 0.03) - d, V(b[0], b[1], zb + 0.03) + d
        bridge(E, A, C, 1.5 if kind == 'bridge' else 0.95, mat='board', rail='cable' if kind == 'bridge' else None, sag=0.12 if kind == 'bridge' else 0, rnd=rnd)

    # the street far below: its lamps in the haze
    E.box_mm((-120, -120, -34), (120, 120, -33), 'far_0')
    with soft(E):
        for _ in range(160):
            x, y = rnd.uniform(-90, 90), rnd.uniform(-90, 90)
            E.sphere((x, y, -31), rnd.uniform(0.2, 0.4), 'far_lit', segs=(6, 4))

    def hut(x, y, z, w=3.0, d=2.6, face=0, glow='shutter'):
        """The house over the stairs"""
        with turned(E, (x, y, z), face):
            E.box_mm((-w / 2, -d / 2, 0), (w / 2, d / 2, 2.4), 'stucco_dark')
            E.box_mm((-w / 2 - 0.15, -d / 2 - 0.15, 2.4), (w / 2 + 0.15, d / 2 + 0.15, 2.58), 'dressed')
            with soft(E):
                E.box_mm((-0.55, -d / 2 - 0.05, 0), (0.55, -d / 2 + 0.02, 2.05), glow)
                E.box_mm((-0.65, -d / 2 - 0.08, 2.05), (0.65, -d / 2 + 0.02, 2.17), 'dressed')
                E.cyl((0, -d / 2 - 0.1, 2.3), (0, -d / 2 - 0.35, 2.22), 0.13, 'lamp_glow', segs=10)
            E.lamp((0, -d / 2 - 0.8, 2.1), '#ffb070', 1.7, 9)

    def tank(x, y, z, r=1.5):
        """A water tank on legs"""
        for sx in (-1, 1):
            for sy in (-1, 1):
                E.box((x + sx * r * 0.62, y + sy * r * 0.62, z + 0.9), (0.16, 0.16, 1.8), 'beam')
        E.cyl((x, y, z + 1.8), (x, y, z + 4.2), r, 'board', segs=20)
        with soft(E):
            E.cyl((x, y, z + 4.2), (x, y, z + 5.0), r * 1.08, 'slate', r2=0.05, segs=20)
            for q in (2.2, 3.0, 3.8):
                E.torus((x, y, z + q), r * 1.01, 0.035, 'iron', segs=24, rsegs=5)
            for a in ((-1, -1, 1, 1), (-1, 1, 1, -1)):
                B.beam(E, (x + a[0] * r * 0.62, y + a[1] * r * 0.62, z + 0.1), (x + a[2] * r * 0.62, y + a[3] * r * 0.62, z + 1.7), 0.07, 'beam')

    def vents(x, y, z, n=3):
        """Air ducts, high enough to hide behind, low enough to climb"""
        for k in range(n):
            E.box_mm((x + k * 1.5, y, z), (x + k * 1.5 + 1.2, y + 1.2, z + 1.15), 'steel')
            with soft(E):
                E.box_mm((x + k * 1.5 - 0.04, y - 0.04, z + 1.1), (x + k * 1.5 + 1.24, y + 1.24, z + 1.2), 'steel_lit')
                for q in range(5):
                    E.box_mm((x + k * 1.5 + 0.12, y - 0.03, z + 0.2 + q * 0.17), (x + k * 1.5 + 1.08, y, z + 0.27 + q * 0.17), 'void')

    def chimney(x, y, z, h=2.6):
        E.box_mm((x - 0.6, y - 0.45, z), (x + 0.6, y + 0.45, z + h), 'bricks')
        E.box_mm((x - 0.7, y - 0.55, z + h), (x + 0.7, y + 0.55, z + h + 0.15), 'dressed')
        for s in (-0.3, 0.3):
            E.cyl((x + s, y, z + h + 0.1), (x + s, y, z + h + 0.65), 0.15, 'terracotta', r2=0.12, segs=10)

    def skylight(x, y, z, w=3.4, d=2.2):
        """A glass roof lit from below"""
        E.box_mm((x - w / 2, y - d / 2, z), (x + w / 2, y + d / 2, z + 0.4), 'stucco_dark')
        q = [(x - w / 2, y - d / 2, z + 0.4), (x + w / 2, y - d / 2, z + 0.4), (x + w / 2, y, z + 1.2), (x - w / 2, y, z + 1.2)]
        r = [(x + w / 2, y + d / 2, z + 0.4), (x - w / 2, y + d / 2, z + 0.4), (x - w / 2, y, z + 1.2), (x + w / 2, y, z + 1.2)]
        E.quad(q, 'window_lit')
        E.quad(r, 'window_lit')
        for p in (q, r):
            E.quad(p, 'collide', double=True)
        with soft(E):
            for k in range(6):
                xx = x - w / 2 + w * k / 5
                B.beam(E, (xx, y - d / 2, z + 0.42), (xx, y, z + 1.22), 0.06, 'iron')
                B.beam(E, (xx, y + d / 2, z + 0.42), (xx, y, z + 1.22), 0.06, 'iron')
            for s in (-1, 1):
                E.quad([(x + s * w / 2, y - d / 2, z + 0.4), (x + s * w / 2, y + d / 2, z + 0.4), (x + s * w / 2, y, z + 1.2), (x + s * w / 2, y, z + 1.2)], 'dressed', double=True)
        E.lamp((x, y, z + 2.2), '#ffd080', 1.5, 9)

    def shack(x, y, z, yaw=0, w=6.0):
        with turned(E, (x, y, z), yaw):
            with soft(E):
                SR.slate_shack(E, -w / 2, w / 2, -1.2, 0, rnd)
            collide(E, (-w / 2, -1.0, 0), (w * 0.12, 1.3, 1.5))
            E.lamp((w * 0.3, -0.9, 1.2), '#ff9a50', 1.4, 7, 0.15)

    def gear(kind, *a):
        with soft(E):
            getattr(SR, kind)(E, *a, rnd)

    # what stands on them
    hut(-43, 5, 0, face=180)
    vents(-36, -4, 0)
    fire(E, (-33.5, 5.5, 0))
    tank(-21, -8, 1.6)
    chimney(-12, 2.6, 1.6)
    crates(E, (-13, -9.5, 1.6), rnd, ((0, 0, 1.0), (1.05, 0, 0.8)))
    skylight(-20, 18.5, 3.2)
    shack(-22, 24.5, 3.2, 0)
    chimney(-13, 13, 3.2)
    tank(-43, 26, 1.2, 1.7)
    vents(-39, 17, 1.2, 2)
    fire(E, (-35, 27, 1.2))
    # the great roof in the middle: the den, the machines
    with turned(E, (-1, 5.5, 4.2)):
        with soft(E):
            SR.den(E, 0, 5.5, 0, rnd)
        collide(E, (1.0, 2.2, 0), (3.4, 3.8, 1.1))
        E.lamp((4.4, 0.8, 1.6), '#50ffc8', 1.8, 9, 0.1)
    vents(5, -4.5, 4.2, 4)
    hut(12, 7.5, 4.2, face=180)
    gear('machinery', 0.0, 4.5, -5.6, 4.2)
    collide(E, (0.0, -6.0, 4.2), (4.4, -5.0, 5.0))
    skylight(-1, 29, 6.4, 4.0, 2.6)
    tank(7.5, 30, 6.4)
    chimney(8.5, 18.5, 6.4, 3.0)
    for k in range(3):
        gear('boiler', -4.5 + k * 1.0, 18.5, 6.4)
    collide(E, (-4.9, 18.1, 6.4), (-2.1, 18.9, 7.5))
    shack(24, 30, 8.4, 0, 7)
    vents(18.5, 19, 8.4, 2)
    fire(E, (29.5, 20.5, 8.4))
    skylight(27, -2.5, 5.6)
    chimney(22, 8.5, 5.6)
    hut(33, 8, 5.6, face=90)
    tank(49.5, -7.5, 4.0)
    vents(41.5, 4.5, 4.0, 2)
    hut(48, 28, 6.2, face=0)
    fire(E, (40, 28.5, 6.2))
    shack(-13, -30.5, 2.6, 0, 7)
    vents(-20, -21, 2.6, 2)
    tank(3.2, -29.5, 3.6)
    skylight(11, -26, 3.6, 4.0, 2.6)
    chimney(15, -16, 3.6)
    fire(E, (3, -16, 3.6))
    tank(-43, -28.5, 1.0)
    crates(E, (-32, -29, 1.0), rnd, ((0, 0, 1.0), (1.05, 0, 1.0), (0.5, 0, 0.9)))
    skylight(-36, -21, 1.0)
    hut(-20.5, 43.5, 4.6, face=0)
    fire(E, (-12, 43, 4.6))
    for x, y, z in ((-31.5, -6.5, 0), (-10, -10.6, 1.6), (-26, 11, 3.2), (-46, 14.5, 1.2), (14, -6, 4.2), (-5, 32, 6.4), (31, 32, 8.4), (34, -6, 5.6), (51, 8, 4.0), (-6, -33, 2.6), (16, -32, 3.6), (-29, -15, 1.0), (50, 16, 6.2), (-11, 45, 4.6)):
        gear('aerial', x, y, z)

    # floodlights in the corners of the roofs, looking in
    for n, spots in dict(a='se', b='nw', c='ne', d='nw', e='nwse', f='nwse', g='nese', h='nwse', i='sene', j='sw', k='nwse', l='nenw', m='nesw', n='nw', o='ne').items():
        x0, y0, x1, y1, z = R[n]
        for q in (spots[k:k + 2] for k in range(0, len(spots), 2)):
            x, y = (x1 - 0.75 if 'e' in q else x0 + 0.75), (y1 - 0.75 if 'n' in q else y0 + 0.75)
            post_lamp(E, (x, y, z), 3.7, {'ne': -45, 'nw': 45, 'sw': 135, 'se': 225}[q], '#ffd8a0' if n in 'acegjln' else '#c8d8ff', 1.7, 11)

    # the arena in the south-east: the roof with the great sign, a ring of light round it
    z = 6.6
    for x in (24.5, 40.5):
        for y in (-34.5, -15.5):
            E.cyl((x, y, z), (x, y, z + 3.2), 0.09, 'steel', segs=8)
            with soft(E):
                E.sphere((x, y, z + 3.35), 0.22, 'red_light', segs=(12, 8))
    for y in (-33, -17):
        E.lamp((26, y, z + 2.8), '#ff5070', 1.6, 11)
        E.lamp((39, y, z + 2.8), '#7090ff', 1.6, 11)
    with turned(E, (33, -35.6, z), 0):
        for x in (-6, -2, 2, 6):
            E.box((x, 0, 2.4), (0.18, 0.18, 4.8), 'beam')
            with soft(E):
                B.beam(E, (x, 0, 3.6), (x, -1.0, 0), 0.12, 'beam')
        with soft(E), turned(E, (0, 0, 0), 180):
            E.box_mm((-7.2, -0.35, 1.6), (7.2, -0.1, 5.4), 'sign_board')
            E.box_mm((-7.4, -0.3, 1.4), (7.4, -0.05, 1.62), 'sign_box')
            E.box_mm((-7.4, -0.3, 5.38), (7.4, -0.05, 5.6), 'sign_box')
            from sets import street
            street.neon(E, (-5.6, -0.42), 2.4, 2.1)
        E.lamp((0, 2.5, 3.2), '#ff50c0', 2.4, 13)
    chimney(28, -30, z, 1.4)
    chimney(38, -30, z, 1.4)
    vents(30, -17.4, z, 1)
    vents(36, -17.4, z, 1)

    skyline(E, 82, rnd, z=-34, heights=((30, 52), (42, 70), (60, 110)), lit=0.02)

    E.mark('start', (-41, -4, 0), (1, 0.3))
    foes(E, (
        ('manolo', -32, 2, 0), ('fatsy', -14, -6, 1.6), ('manolo', -20, 0, 1.6), ('stinky', -16, 14, 3.2), ('manolo', -24, 20, 3.2), ('willy', -36, 23, 1.2), ('manolo', -44, 18, 1.2),
        ('scotty', 6, 2, 4.2), ('manolo', 11, 0, 4.2), ('stinky', 1, 1, 4.2), ('willy', 3, 23, 6.4), ('manolo', 0, 20, 6.4), ('fatsy', 23, 24, 8.4), ('manolo', 28, 28, 8.4), ('scotty', 25, 5, 5.6), ('stinky', 31, 2, 5.6), ('willy', 45, -4, 4.0), ('manolo', 43, 0, 4.0),
        ('manolo', 43, 20, 6.2), ('scotty', 47, 22, 6.2), ('fatsy', -10, -22, 2.6), ('manolo', -16, -26, 2.6), ('manolo', 6, -20, 3.6), ('stinky', 13, -21, 3.6), ('manolo', 6, -26, 3.6), ('willy', -32, -18, 1.0), ('manolo', -40, -26, 1.0), ('scotty', -17, 38, 4.6)))
    E.mark('kid', (-13.5, 44.2, 4.6), (-0.4, -1))
    E.mark('boss_rival', (33, -28, 6.6), (0, 1))
    for k, p in enumerate(((-45, -5, 0), (-44.6, 28.6, 1.2), (30.5, 31.8, 8.4), (50, 3, 4.0), (1, -14.5, 3.6), (41, -15.5, 6.6), (-1, 9.8, 4.2))):
        E.mark(f'heart_{k + 1}', p)
    gate_arch(E, (-45.0, 1.0, 0), 270, '#ff9060')
    E.mark('gate_eastcity', (-45.25, 1.0, 0), (1, 0))
    gate_arch(E, (50.6, 21, 6.2), 90, '#60ffb0')
    E.mark('gate_swamp', (50.85, 21, 6.2), (-1, 0))
