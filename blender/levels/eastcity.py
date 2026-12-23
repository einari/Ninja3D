"""East City (Core's second street, stages/street.py, and its shrine, stages/shrine.py), as a town one can walk about in.

A square with a fountain, four streets out of it; to the north broad steps up to a terrace, on it the old hall with the altar of
candles; lanes, yards and an arcade in ruins between the houses.
"""
import random

from core3d import masonry as B
from sets import cars
from stages import kit as SK
from stages import shrine

from levels import paints
from levels.common import *  # noqa: F401,F403
from levels.alleys import fence_line, gate_arch

TITLE = 'East City'
MUSIC = 'street'
FLOOR = -8
LOOK = dict(sky='#a03a66', fogColor='#9c3a62', fog=0.0095, key=[0.5, -0.8, -0.55], keyColor='#ffd0b0', keyPower=2.6, ambient='#c890b0', ground='#6a3448', ambientPower=1.7, rimPower=0, bloom=0.3, exposure=1.12, contrast=1.08,
            vignette=0.4, grain=0, fill=0.35, castDark=0.5, near=0.03, far=700, inkFar=45, over=0.75, hue=0.4,
            clouds=dict(layers=['#8a2c5c', '#a03462', '#b43c68', '#c0446c', '#b84068'], edge='#f88c94', strength=1.0))
T = 3.0         # the terrace


def build(E):
    paints.kit(E, paints.DUSK)
    paints.far(E, ('#6c2048', '#842c54', '#9c3a5e'), '#ffc070')
    rnd = random.Random(77)
    warm = dict(wall='stucco', trim='dressed', stone='masonry', back='stucco_dark', win=(1.0, 1.7), floor=3.4, sill=3.8, lit=0.16, boards=0.25, shutters=0.35, rags=0.25, plinth='masonry', quoins='dressed', bands=lambda h: [3.3], pitch=3.0)
    gold = {**warm, 'wall': 'stucco_warm'}
    red = {**warm, 'wall': 'stucco_lit', 'quoins': None}
    old = {**warm, 'wall': 'masonry', 'plinth': None, 'shutters': 0.1, 'boards': 0.5, 'quoins': None}
    dark = {**warm, 'wall': 'masonry_dark', 'plinth': None, 'quoins': None, 'lit': 0.3, 'shutters': 0.1}
    brick = {**warm, 'wall': 'bricks', 'lit': 0.2}

    # --- the ground
    slab(E, -50, -50, 50, 24, 0, 'cobbles')
    slab(E, -13, -13, 13, 13, 0.02, 'flags')
    slab(E, -50, 24, -24, 50, 0, 'debris')
    slab(E, 24, 24, 50, 50, 0, 'debris')
    slab(E, -24, -50, -6, -34, 0.02, 'debris')
    slab(E, 6, -50, 24, -36, 0.02, 'debris')
    # the terrace and its walls
    slab(E, -24, 24, 24, 50, T, 'flags', deep=T + 1)
    for a, b in ((-24, -5), (5, 24)):
        E.box_mm((a, 23.75, -0.2), (b, 24.0, T), 'masonry')
        E.box_mm((a, 23.6, T - 0.2), (b, 24.1, T + 0.04), 'dressed')
        x = a + 0.2
        while x < b - 0.3:                                                  # a parapet of little pillars, broken here and there
            if rnd.random() < 0.85:
                E.box_mm((x, 23.75, T), (x + 0.24, 23.99, T + 0.62), 'dressed')
            x += 0.62
        for p in range(int(a), int(b) - 3, 4):
            if rnd.random() < 0.75:
                E.box_mm((p, 23.68, T + 0.6), (p + 3.96, 24.06, T + 0.78), 'dressed')
    for x in (-24, 24):
        E.box_mm((x - 0.15, 24, -0.2), (x + 0.15, 27.2, T + 0.7), 'masonry')
        E.box_mm((x - 0.15, 31, -0.2), (x + 0.15, 50, T + 0.7), 'masonry')
    stairs(E, (0, 17.6, 0), (0, 24.0, T), 10.0, 'dressed', step=0.2, solid_=True)
    stairs(E, (-30.5, 29.1, 0), (-24, 29.1, T), 3.4, 'masonry', step=0.22, solid_=True)
    stairs(E, (30.5, 29.1, 0), (24, 29.1, T), 3.4, 'masonry', step=0.22, solid_=True)
    for s in (-1, 1):                                                       # two great bowls of fire beside the steps
        E.box_mm((s * 5.7 - 0.7, 17.6, 0), (s * 5.7 + 0.7, 19.0, 1.7), 'dressed')
        fire(E, (s * 5.7, 18.3, 1.7))

    # --- the houses. North-west, north-east
    block(E, -46, 4, -30, 16, 9.5, warm, rnd, sides='SENW', doors=dict(S=[('portal', 5), ('green', 12)], N=[('green', 5)]), roof='gable')
    block(E, -26, 4, -13, 16, 8.2, gold, rnd, sides='SENW', doors=dict(S=[('green', 4)], E=[('portal', 6)], N=[('arch', 6)]), roof='flat', free={'W^': [(3, 8)], 'W': [(0, 12, 0, 10)], 'N^': [(3, 7)]})
    block(E, 13, 4, 28, 18, 10, red, rnd, sides='SENW', doors=dict(S=[('green', 10)], W=[('portal', 7)], N=[('green', 5)]), roof='gable')
    block(E, 32, 4, 46, 18, 8.4, old, rnd, sides='SNW', doors=dict(S=[('arch', 4), ('arch', 10)], N=[('arch', 8)]), top=1.4, roof='ruin')
    block(E, -46, 24, -35, 46, 11, dark, rnd, sides='SE', doors=dict(E=[('arch', 6), ('green', 15)], S=[('green', 7)]), top=1.0, roof='ruin')
    block(E, 35, 26, 46, 46, 9.4, brick, rnd, sides='SW', doors=dict(W=[('arch', 5), ('green', 14)], S=[('green', 4)]), roof='gable')
    # south-west, south-east
    block(E, -46, -18, -32, -4, 10.4, brick, rnd, sides='SENW', doors=dict(N=[('green', 4), ('portal', 10)], S=[('arch', 7)]), roof='gable')
    block(E, -28, -16, -13, -4, 7.4, warm, rnd, sides='SENW', doors=dict(N=[('portal', 7)], E=[('green', 6)], S=[('green', 5)]), roof='flat', free={'S^': [(1, 9)], 'S': [(7, 15, 0, 9)]})
    block(E, -46, -46, -26, -22, 9, old, rnd, sides='NE', doors=dict(N=[('arch', 6), ('green', 14)], E=[('arch', 10)]), top=1.4, roof='ruin')
    block(E, -22, -34, -5, -22, 9.6, red, rnd, sides='SENW', doors=dict(N=[('green', 5), ('green', 12)], E=[('portal', 6)], S=[('arch', 8)]), roof='gable')
    block(E, 13, -18, 30, -4, 9, gold, rnd, sides='SENW', doors=dict(N=[('portal', 5), ('green', 12)], W=[('green', 7)], S=[('garage', 9)]), roof='gable')
    block(E, 34, -18, 46, -4, 11, dark, rnd, sides='SNW', doors=dict(N=[('green', 6)], S=[('arch', 6)]), top=1.2, roof='ruin')
    block(E, 5, -36, 20, -22, 7.8, brick, rnd, sides='SENW', doors=dict(N=[('green', 6)], W=[('arch', 6)], S=[('green', 5)]), roof='flat', free={'E^': [(3, 14)], 'E': [(1, 14, 0, 9)]})
    block(E, 24, -46, 46, -22, 10, warm, rnd, sides='NW', doors=dict(N=[('portal', 8), ('green', 17)], W=[('arch', 8)]), roof='gable')
    # ways up to the flat roofs
    with turned(E, (-26, 14.6, 0), 270):
        fire_stairs(E, 0, 8.2, 2, mat='beam')
    with turned(E, (-13.5, -16, 0), 0, frm=(7.0, 0, 0)):
        fire_stairs(E, 0, 7.4, 2, mat='beam')
    with turned(E, (20, -35, 0), 90):
        fire_stairs(E, 0, 7.8, 2, mat='beam')

    # --- the ends: houses across the streets
    for x0, y0, x1, y1, h, s, th, d in ((-56, -8, -46.4, 8, 12, 'E', red, [('arch', 8)]), (46.4, -8, 56, 8, 11, 'W', warm, [('portal', 8)]), (-8, -56, 8, -46.4, 12, 'N', old, [('arch', 8)]),
                                        (-56, 14, -46.4, 26, 10, 'E', gold, [('green', 6)]), (46.4, 16, 56, 28, 12, 'W', dark, [('green', 6)]), (-56, -24, -46.4, -16, 9, 'E', dark, [('green', 4)]), (46.4, -24, 56, -16, 10, 'W', old, [('green', 4)]),
                                        (-26, -56, -6, -46.4, 9, 'N', gold, [('green', 6), ('arch', 14)]), (6, -56, 26, -46.4, 11, 'N', red, [('garage', 9)]), (-36, 46, -23.6, 56, 10, 'S', brick, [('green', 6)]), (23.6, 46, 36, 56, 9, 'S', gold, [('arch', 6)])):
        k = {'E': 'E', 'W': 'W', 'N': 'N', 'S': 'S'}[s]
        block(E, x0, y0, x1, y1, h, th, rnd, sides=s, doors={k: d}, top=1.0, roof='ruin')
    for q in ((-47.5, -50, -46.2, 50), (46.2, -50, 47.5, 50), (-50, -47.5, 50, -46.2), (-50, 46.2, 50, 47.5)):
        collide(E, (q[0], q[1], -1), (q[2], q[3], 30))

    # --- the square
    with turned(E, (0, 0, 0.02)):
        for r, z0, z1 in ((3.0, 0, 0.55), (2.6, 0.05, 0.42)):
            E.cyl((0, 0, z0), (0, 0, z1), r, 'dressed' if r == 3.0 else 'slime', segs=28)
        with soft(E):
            E.torus((0, 0, 0.6), 2.9, 0.16, 'dressed', segs=36, rsegs=8)
            E.cyl((0, 0, 0.56), (0, 0, 0.6), 2.75, 'slime', segs=28)
        E.cyl((0, 0, 0.4), (0, 0, 2.0), 0.5, 'dressed', r2=0.36, segs=14)
        E.cyl((0, 0, 2.0), (0, 0, 2.3), 0.4, 'dressed', r2=1.3, segs=20)
        with soft(E):                                                       # the stone skull on it
            shrine.skull(E, V(0, 0, 3.0), 0.75, 0, rnd)
        E.lamp((0, -2.2, 2.6), '#80ffb0', 1.4, 8)
    for x, y, a in ((-11, -11, -45), (11, -11, 45), (-11, 11.5, 215), (11, 11.5, 135)):
        post_lamp(E, (x, y, 0), 4.2, a + 180, '#ffc060', 1.7, 12)
    for x, y, a, m in ((-8.5, 7.5, 20, 'cloth'), (8.0, -8.0, 200, 'tarp'), (-9, -5.5, 80, 'cloth')):
        stall(E, (x, y, 0.02), a, m, rnd)

    # --- the streets
    for x, s in ((-40, 1), (-22, -1), (22, 1), (38, -1)):
        post_lamp(E, (x, s * 3.5, 0), 4.2, 0 if s > 0 else 180, '#ffc060', 1.6, 11)
    for y, s in ((-20, 1), (-40, -1)):
        post_lamp(E, (s * 3.6, y, 0), 4.2, -90 if s > 0 else 90, '#ffc060', 1.6, 11)
    with turned(E, (-38.5, -1.6, 0), 6):
        cars.car(E, (0, 0, 0), 0, 'van', 'van', wreck=True)
        collide(E, (-2.3, -0.95, 0), (2.3, 0.95, 1.8))
    with turned(E, (26, 1.4, 0), 170):
        cars.car(E, (0, 0, 0), 0, 'saloon', 'beetle', wreck=True)
        collide(E, (-2.1, -0.9, 0), (2.1, 0.9, 1.0))
    for a, b, s in (((-30, 6, 6.5), (-32, -6, 7), 1.0), ((-13, 9, 7), (13, 8, 8), 2.2), ((13, -10, 7), (-13, -9, 6.6), 2.4), ((28, 6, 7), (30, -6, 6.5), 1.0), ((-5, -26, 6.5), (5, -27, 6), 0.7), ((-5, -33, 7), (5, -32, 6.4), 0.8)):
        B.cable(E, a, b, s, 0.025)
        n = int((V(*b) - V(*a)).length / 1.7)
        with soft(E):                                                       # lanterns and rags on the lines
            for k in range(1, n):
                t = k / n
                p = V(*a).lerp(V(*b), t) - V(0, 0, s * 4 * t * (1 - t) + 0.2)
                if k % 2:
                    E.sphere(p, (0.14, 0.14, 0.19), 'lantern', segs=(8, 6))
    for x, y in ((-29, 9), (30, 10), (-24, -19), (9, -20)):
        fire(E, (x, y, 0))
    crates(E, (-29.0, 13.0, 0), rnd, ((0, 0, 1.0), (0.1, 1.05, 0.9)))
    crates(E, (31, 6, 0), rnd, ((0, 0, 1.0), (0.05, 1.05, 1.0), (0, 0.5, 0.8)))
    crates(E, (-6.5, 21.5, 0), rnd, ((0, 0, 1.0), (-1.1, 0.1, 1.0), (-0.5, 0, 0.9)))
    crates(E, (12, 22, 0), rnd, ((0, 0, 1.0), (1.1, 0.1, 0.8)))
    rubble(E, (40, 21, 0), 3.0, 2.0, 1.5, rnd)
    rubble(E, (-41, 20, 0), 2.6, 1.7, 1.1, rnd)
    rubble(E, (32, -14, 0), 1.6, 3.0, 1.2, rnd)
    fence_line(E, (-32, -12, 0), (-28, -12, 0), rnd, 2.05)
    crates(E, (-29.2, -10.8, 0), rnd, ((0, 0, 0.9),))
    fence_line(E, (28, 12, 0), (32, 12, 0), rnd, 2.05, gap=0.7)
    litter(E, -44, -3.5, 44, 3.5, 70, rnd)
    litter(E, -44, -21, 44, -18.5, 40, rnd)

    # --- the yards. North-west: scrap and the armchair by its fire; north-east: the arcade; south: the boy behind it all
    rubble(E, (-31, 41, 0), 3.4, 3.6, 2.2, rnd, n=34)
    fire(E, (-29, 34, 0))
    with turned(E, (-31.5, 34.5, 0), 100):
        with soft(E):
            shrine.sofa(E, V(0, 0, 0), rnd)
        collide(E, (-1.4, -0.5, 0), (1.4, 0.5, 0.6))
    tyre_wall(E, (-27, 45, 0), (-24.6, 45, 0), 1.9, rnd)
    arcade(E, (24.4, 35, 0), (35, 35, 0), 5.0, rnd)
    arcade(E, (29.5, 35.2, 0), (29.5, 46, 0), 4.4, rnd)
    rubble(E, (27, 43, 0), 2.0, 2.4, 1.2, rnd)
    fire(E, (32.5, 40, 0))
    arcade(E, (-22, -38.5, 0), (-5.4, -38.5, 0), 4.8, rnd)
    arcade(E, (-14, -46, 0), (-14, -38.7, 0), 4.2, rnd)
    fence_line(E, (-5.2, -46, 0), (-5.2, -38.4, 0), rnd, 2.2)
    rubble(E, (-9, -44, 0), 2.2, 1.6, 1.2, rnd)
    E.mark('kid', (-18.6, -44.6, 0), (0.3, 1))
    fire(E, (-20.5, -41, 0))
    tyre_wall(E, (8, -45, 0), (15, -45, 0), 1.8, rnd)
    crates(E, (21.4, -44, 0), rnd, ((0, 0, 1.1), (0.1, 1.1, 1.0), (0, 0.5, 0.9)))
    fire(E, (12, -41, 0))

    hall(E, rnd)
    skyline(E, 74, rnd, heights=((10, 20), (18, 38), (30, 70)))

    E.mark('start', (-43, 1.2, 0), (1, 0))
    foes(E, (
        ('manolo', -30, 1, 0), ('manolo', -25, -1.6, 0), ('fatsy', -19, 1, 0), ('manolo', -6, 5, 0), ('scotty', 6, 4, 0), ('stinky', 9, -3, 0), ('willy', -4, -10, 0), ('manolo', 20, 0, 0), ('stinky', 34, 1, 0), ('willy', 42, 0, 0),
        ('manolo', -36, 20, 0), ('fatsy', -20, 20, 0), ('manolo', 20, 21, 0), ('scotty', 36, 22, 0), ('manolo', -30, 37, 0), ('stinky', -27, 40, 0), ('fatsy', 27, 38, 0), ('manolo', 33, 43, 0),
        ('scotty', 0, -26, 0), ('manolo', 1, -36, 0), ('manolo', -30, -20, 0), ('willy', -14, -19, 0), ('stinky', 24, -20, 0), ('manolo', 38, -20, 0), ('fatsy', 14, -39, 0), ('manolo', -18, -41, 0), ('scotty', -11, -41, 0),
        ('willy', -18, 10, 8.2), ('manolo', -20, -9, 7.4), ('fatsy', 10, -29, 7.8), ('manolo', -14, 30, T), ('manolo', 15, 30, T), ('stinky', 18, 40, T)))
    E.mark('boss_scotty', (0, 37.5, T + 0.1), (0, -1))
    for k, p in enumerate(((-28, 20, 0), (-24, 14, 8.2), (32, 45, 0), (-20, -14, 7.4), (18, -24, 7.8), (-20, 44, T), (9, 32, T + 0.1), (44, -20, 0))):
        E.mark(f'heart_{k + 1}', p)
    gate_arch(E, (-45.9, 0, 0), 270, '#6090ff')
    E.mark('gate_alleys', (-45.3, 0, 0), (1, 0))
    gate_arch(E, (45.9, 0, 0), 90, '#c070ff')
    E.mark('gate_rooftops', (45.3, 0, 0), (-1, 0))


def stall(E, c, yaw, cloth, rnd):
    """A stall of the market: a table under an awning"""
    with turned(E, c, yaw):
        E.box((0, 0, 0.88), (2.6, 1.0, 0.07), 'board')
        with soft(E):
            for x in (-1.2, 1.2):
                for y in (-0.42, 0.42):
                    E.box((x, y, 0.43), (0.08, 0.08, 0.86), 'beam')
                B.beam(E, (x, 0.5, 0), (x, 0.5, 2.6), 0.08, 'beam')
                B.beam(E, (x, -0.9, 0), (x, -0.9, 2.15), 0.08, 'beam')
            n = 8
            for k in range(n):
                x0, x1 = -1.4 + 2.8 * k / n, -1.4 + 2.8 * (k + 1) / n
                E.quad([(x0, -1.1, 2.1), (x1, -1.1, 2.1), (x1, 0.65, 2.65), (x0, 0.65, 2.65)], cloth if k % 2 else 'paper', double=True)
                E.quad([(x0, -1.1, 1.85), (x1, -1.1, 1.85), (x1, -1.1, 2.1), (x0, -1.1, 2.1)], cloth if k % 2 else 'paper', double=True)
            for k in range(9):
                p = (rnd.uniform(-1.1, 1.1), rnd.uniform(-0.35, 0.35), 0.92)
                m = rnd.choice(('jar', 'jar_red', 'cardboard', 'skull'))
                if m == 'cardboard':
                    E.box((p[0], p[1], 1.0), (0.3, 0.24, 0.18), m, rot=(0, 0, rnd.uniform(0, 90)))
                else:
                    E.cyl(p, (p[0], p[1], p[2] + rnd.uniform(0.15, 0.35)), rnd.uniform(0.06, 0.11), m, segs=10)
        collide(E, (-1.3, -0.5, 0), (1.3, 0.5, 0.86))


def hall(E, rnd):
    """The old hall on the terrace: one great room, its roof fallen in towards the front; at its end the altar with its candles"""
    x0, x1, y0, y1, h = -11.0, 11.0, 29.0, 45.0, 6.4
    with turned(E, (0, 0, T)):
        E.box_mm((x0, y0, -0.05), (x1, y1, 0.1), 'floor')
        # walls: fronts of masonry with openings, inside of old red plaster
        d = 0.5
        W = x1 - x0
        for name, at, yaw, L, gaps, wins in (('S', (x0, y0), 0, W, [(W / 2 - 1.6, W / 2 + 1.6, 4.0), (2.6, 4.2, 2.7), (W - 4.2, W - 2.6, 2.7)], []), ('E', (x1, y0), 90, y1 - y0, [(3.0, 4.8, 2.8)], [8, 12]),
                                             ('N', (x1, y1), 180, W, [], [4, 18]), ('W', (x0, y1), 270, y1 - y0, [(11.2, 13.0, 2.8)], [3, 7])):
            with turned(E, (*at, 0), yaw):
                f = B.cut(B.broken_top(h, len(name) + ord(name), 0.7), *[B.arch((a + b) / 2, b - a, -1, z) for a, b, z in gaps], *[B.rect(w - 0.5, w + 0.5, 1.6, 4.2) for w in wins])
                with soft(E):
                    B.wall(E, f, 0, L, -0.3, h + 0.6, 0, d / 2, 'masonry', edge='dressed', merge=True, cell=0.2, seed=ord(name))
                    with turned(E, (L, d, 0), 180):
                        g = B.cut(B.broken_top(h, len(name) + ord(name), 0.7), *[B.arch(L - (a + b) / 2, b - a, -1, z) for a, b, z in gaps], *[B.rect(L - w - 0.5, L - w + 0.5, 1.6, 4.2) for w in wins])
                        B.wall(E, g, 0, L, -0.3, h + 0.6, 0, d / 2, 'wall', edge='dressed', merge=True, cell=0.2, seed=ord(name))
                    for a, b, z in gaps:
                        B.stone_arch(E, (a + b) / 2, 0, b - a, z, 0, rnd, mat='dressed', depth=0.4)
                    for w in wins:
                        for q in range(4):
                            E.box((w - 0.36 + 0.24 * q, d / 2, 2.9), (0.05, 0.05, 2.7), 'iron')
                        E.quad([(w - 0.6, d / 2 + 0.02, 1.5), (w + 0.6, d / 2 + 0.02, 1.5), (w + 0.6, d / 2 + 0.02, 4.3), (w - 0.6, d / 2 + 0.02, 4.3)], 'night_window', double=True)
                e = [0.0] + [q for a, b, z in sorted(gaps) for q in (a, b)] + [L]
                for a, b in zip(e[::2], e[1::2]):
                    collide(E, (a, 0, -0.2), (b, d, h))
                for a, b, z in gaps:
                    collide(E, (a, 0, z - 0.3), (b, d, h))
        # pillars and beams; the roof whole at the back only
        for y in (33.5, 38, 42):
            for x in (-6, 6):
                E.cyl((x, y, 0), (x, y, 5.6), 0.36, 'dressed', r2=0.32, segs=14)
                E.box_mm((x - 0.5, y - 0.5, 0), (x + 0.5, y + 0.5, 0.35), 'dressed')
                E.box_mm((x - 0.5, y - 0.5, 5.3), (x + 0.5, y + 0.5, 5.6), 'dressed')
            with soft(E):
                B.beam(E, (x0, y, 5.8), (x1, y, 5.8), 0.36, 'beam')
        with soft(E):
            for k in range(58):
                x = x0 + 0.2 + k * 0.38
                a = 37 + rnd.uniform(-1.6, 1.6) if rnd.random() < 0.8 else 41
                E.box((x, (a + y1) / 2, 6.05), (0.35, y1 - a, 0.06), 'old_wood', rot=(0, rnd.uniform(-3, 3), 0))
            # the altar
            fz, tx, ty = 0.1, 0.0, 43.2
            for k in range(5):
                E.box((tx, ty - 0.5 + 0.24 * k, fz + 0.94), (4.4, 0.22, 0.08), 'old_wood', rot=(rnd.uniform(-1, 1), 0, 0))
            for k in range(6):
                E.box((tx, ty - 0.55, fz + 0.08 + 0.15 * k), (4.2 + rnd.uniform(-0.1, 0.1), 0.06, 0.14), 'old_wood', rot=(0, rnd.uniform(-1.2, 1.2), 0))
            for (w, y, z, n) in ((2.0, -0.35, 0.98, 14), (1.8, 0.05, 1.25, 11), (1.4, 0.35, 1.6, 8)):
                if z > 1:
                    E.box((tx, ty + y, fz + z - 0.04), (w * 2, 0.3, 0.07), 'old_wood')
                for k in range(n):
                    shrine.candle(E, tx - w + 2 * w * (k + 0.5) / n, ty + y + rnd.uniform(-0.06, 0.06), fz + z, rnd.uniform(0.1, 0.3), rnd.uniform(0.025, 0.04), rnd)
            shrine.skull(E, V(0, 43.6, fz + 2.2), 0.42, 0, rnd)
            shrine.doll(E, V(-2.9, 42.6, fz), rnd)
            for s in (-1, 1):                                               # banners
                for y in (36, 40.4):
                    with turned(E, (s * 10.4, y, 0), -90 * s):
                        B.cloth_strip(E, -0.6, 0.6, 5.0, 3.2, 0.0, 'cloth', rnd, torn=0.25)
            for k in range(16):                                             # candles on the floor, along the walls
                s = rnd.choice((-1, 1))
                shrine.candle(E, s * rnd.uniform(7.5, 10), rnd.uniform(33, 44), fz, rnd.uniform(0.12, 0.35), rnd.uniform(0.03, 0.05), rnd)
        collide(E, (-2.2, 42.6, 0), (2.2, 44.5, 1.1))
        E.lamp((0, 41.6, 2.4), '#ffa840', 2.8, 12, 0.2)
        for s in (-1, 1):
            E.lamp((s * 8.6, 38, 1.6), '#ff9040', 1.7, 9, 0.2)
        rubble(E, (6.5, 31.6, 0.05), 2.6, 1.5, 0.9, rnd)
    for x in (-20, 20):
        post_lamp(E, (x, 26, T), 4.0, 0, '#ffc060', 1.6, 11)
    crates(E, (-15, 40, T), rnd, ((0, 0, 1.0), (1.0, 0.2, 0.9), (0.4, 0.1, 0.8)))
    rubble(E, (18, 45, T), 3, 2, 1.6, rnd)
    for q in ((-24, 45.6, 24, 46.2),):
        E.box_mm((q[0], q[1], T), (q[2], q[3], T + 5.5), 'masonry')
