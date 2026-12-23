"""The year 2035: the quarter round the Wildhorse, from the paintings of 1996 (gSEQ3, 4, 5, 6, 8, 9).

The street runs from west to east with the bar on its north side; alleys lead off it on both sides. Behind the bar the alley with
the door, the lamp, the fence and the drain, a lane behind the houses and two yards; to the south the ground where the overpass
stands, the wrecks, and the mutant.

    y  46 |-----------------------------------------------|
          |  NB1   |  yard of tyres |  NB2  | scrap  | NB3 |
       28 |---------------- the lane ----------------------|
       22 |  N1  |a|  N2 (bar) |a|  N3  |a|  N4  |a|  N5   |
        6 |============== the street ======================|
       -6 |  S1  |a|  S2       |a|  S3  |a|  S4  |  road   |
      -20 |        the ground under the overpass           |
      -48 |-----------------------------------------------|
         -48                    0                         48
"""
import random

from core3d import masonry as B
from sets import alley, cars, street

from levels import paints
from levels.common import *  # noqa: F401,F403

TITLE = 'Year 2035'
MUSIC = 'street'
FLOOR = -8
LOOK = dict(sky='#141c4c', fogColor='#1a2560', fog=0.011, key=[-0.45, -0.75, 0.5], keyColor='#c8d4ff', keyPower=2.8, ambient='#7c88d0', ground='#3a3a70', ambientPower=2.1, rimPower=0, bloom=0.3, exposure=1.25, contrast=1.08,
            vignette=0.4, grain=0, fill=0.35, castDark=0.5, near=0.03, far=700, inkFar=45, over=0.75, hue=0.4,
            clouds=dict(layers=['#0c1240', '#141c56', '#1c2a6c', '#283c84', '#223070'], edge='#7088d8', moon='#e8ecff', moonDir=[0.5, 0.5, -0.7], stars=0.6, strength=1.0))


def build(E):
    paints.kit(E, paints.NIGHT, 1.22)
    paints.far(E, ('#1c2658', '#2a3874', '#3c4c90'), '#ffd890')
    rnd = random.Random(2035)

    grim = dict(wall='stucco', trim='dressed', stone='masonry', back='stucco_dark', win=(1.05, 1.6), floor=3.3, sill=3.9, lit=0.12, boards=0.5, plinth='masonry_dark', bands=lambda h: [3.3], pitch=2.9)
    plum = {**grim, 'wall': 'stucco_warm', 'bands': lambda h: [3.4, h - 2.6], 'win': (1.2, 1.5)}
    brick = {**grim, 'wall': 'bricks', 'win': (1.0, 1.7), 'boards': 0.6, 'bands': lambda h: [h - 1.6]}
    stone = {**grim, 'wall': 'masonry', 'win': (0.9, 1.7), 'plinth': None, 'lit': 0.06}
    dark = {**grim, 'wall': 'stucco_dark', 'lit': 0.2, 'glow': 'window_cold'}

    # --- the ground
    slab(E, -50, -6, 50, 6, 0, 'road')
    slab(E, -50, 22, 50, 28, 0, 'cobbles')
    slab(E, -50, 28, 50, 50, 0.0, 'debris')
    slab(E, -50, 4.2, 50, 22, 0.14, 'flags')
    slab(E, -50, -20, 50, -4.2, 0.14, 'flags')
    slab(E, -50, -50, 50, -20, 0, 'road')
    for x0, x1 in ((-30, -26), (-10, -5.4), (10, 14), (30, 34)):
        slab(E, x0, 6, x1, 22, 0.15, 'cobbles')
    for x0, x1 in ((-28, -24), (-8, -3), (14, 18)):
        slab(E, x0, -20, x1, -6, 0.15, 'cobbles')
    slab(E, 34, -20, 46, -4.2, 0.15, 'road')
    with soft(E):
        for s in (-1, 1):                                                   # the kerbs, their stones a little awry
            x = -48.0
            while x < 48:
                w = rnd.uniform(0.9, 1.5)
                E.box((x + w / 2, s * 4.2, 0.07), (w - 0.02, 0.24, 0.20), 'kerb', rot=(0, 0, rnd.uniform(-0.8, 0.8)))
                x += w
        for k in range(16):                                                 # what is left of the line down the middle
            if rnd.random() < 0.75:
                E.box((-45 + k * 6, rnd.uniform(-0.05, 0.05), 0.008), (rnd.uniform(1.2, 2.6), 0.16, 0.012), 'line')
        for k in range(26):
            x, y = rnd.uniform(-44, 44), rnd.choice((rnd.uniform(-3.8, 3.8), rnd.uniform(22.6, 27), rnd.uniform(-44, -22)))
            puddle(E, (x, y, 0), rnd.uniform(0.5, 1.7), rnd.uniform(0.4, 1.0), rnd)
    litter(E, -46, -4, 46, 4, 60, rnd)
    litter(E, -46, 22.5, 46, 27.5, 60, rnd)
    litter(E, -44, -46, 44, -21, 90, rnd)

    # --- north of the street
    block(E, -48, 6, -30, 22, 13, plum, rnd, sides='SEN', doors=dict(S=[('arch', 5), ('garage', 12)], N=[('green', 6)]), top=1.2, roof='ruin')
    # the bar: its front is the one of the demo (sets/street.py)
    x0, x1 = -26.0, -10.0
    block(E, x0, 6, x1, 22, 12.4, {**plum, 'sill': 6.9, 'plinth': None, 'bands': lambda h: [6.4, h - 1.8]}, rnd, sides='SENW', doors=dict(S=[('bar', 8.0)], N=[('garage', 4), ('arch', 11)]), roof='flat',
          free={'E^': [(0, 0)], 'W^': [(4.5, 13.5)], 'W': [(4, 14, 0, 14)]})
    with soft(E), turned(E, (-18, 6, 0.14), frm=(5.08, 0, 0)):
        street.bar_door(E, 0.0, 5.08 - 8.0, 5.08 + 8.0)
    with soft(E), turned(E, (-22.3, 5.62, 4.35)):
        E.box_mm((-0.4, 0.05, -0.55), (8.9, 0.38, 2.05), 'sign_box')
        E.box_mm((-0.25, 0.02, -0.4), (8.75, 0.1, 1.9), 'sign_board')
        street.neon(E, (0.1, -0.06), 0.1, 1.55)
    E.lamp((-18, 4.0, 4.6), '#ff50c0', 2.6, 12)
    E.lamp((-22.5, 4.0, 4.2), '#ff50c0', 1.8, 9)
    # the alley of the demo is between the bar's east side and N3; its end wall has the door
    block(E, -5.4, 6, 10, 22, 15, grim, rnd, sides='SEW', doors=dict(S=[('green', 4), ('arch', 11)], W=[('arch', 4)]), top=1.4, roof='ruin')
    block(E, 14, 6, 30, 22, 10.6, brick, rnd, sides='SENW', doors=dict(S=[('garage', 4), ('arch', 11.5)], N=[('alley', 8)]), roof='flat', free={'N^': [(8, 16)], 'E': [(2, 14, 0, 11)]})
    block(E, 34, 6, 48, 22, 16, dark, rnd, sides='SWN', doors=dict(S=[('arch', 4), ('green', 10)]), top=1.2, roof='ruin')
    # --- south of it
    block(E, -48, -20, -28, -6, 14, brick, rnd, sides='SEN', doors=dict(N=[('garage', 5), ('green', 12)], S=[('arch', 9)]), top=1.2, roof='ruin')
    block(E, -24, -20, -8, -6, 11.4, grim, rnd, sides='SENW', doors=dict(N=[('arch', 4), ('alley', 11)], S=[('garage', 5)]), roof='flat', free={'E^': [(1, 13)], 'E': [(1, 13, 0, 12)]})
    block(E, -3, -20, 14, -6, 13.2, plum, rnd, sides='SENW', doors=dict(N=[('green', 5), ('garage', 12)], S=[('arch', 6), ('green', 13)]), top=1.0, roof='ruin')
    block(E, 18, -20, 34, -6, 10.8, stone, rnd, sides='SENW', doors=dict(N=[('arch', 5), ('arch', 11)], E=[('green', 7)]), roof='flat')
    # --- behind the lane
    block(E, -48, 28, -24, 46, 12, dark, rnd, sides='SE', doors=dict(S=[('garage', 17), ('arch', 8)]), top=1.0, roof='ruin')
    block(E, -4, 28, 15, 46, 14, brick, rnd, sides='SEW', doors=dict(S=[('arch', 6), ('garage', 13)]), top=1.0, roof='ruin')
    block(E, 32, 28, 48, 46, 13, grim, rnd, sides='SW', doors=dict(S=[('green', 6)]), top=1.2, roof='ruin')

    # --- the ends of the world: houses across the street, walls behind the yards
    for x, a in ((-50.0, 90), (50.0, 270)):
        for y, L, hh, th in ((36, 24, 15, stone), (14, 16, 17, grim), (-14, 16, 14, plum), (-36, 28, 12, dark)):
            pass
    for x0, y0, x1, y1, h, s, th in ((-58, -6, -48, 6, 15, 'E', stone), (48, -6, 58, 6, 17, 'W', dark), (-56, 20, -48, 30, 13, 'E', brick), (48, 20, 56, 30, 13, 'W', plum),
                                     (-58, -50, -48, -20, 13, 'E', grim), (48, -50, 58, -20, 15, 'W', stone), (-24, 46, -4, 54, 11, 'S', plum), (15, 46, 32, 54, 12, 'S', stone),
                                     (-48, -58, -20, -48, 12, 'N', brick), (-20, -58, 10, -48, 16, 'N', grim), (10, -58, 34, -48, 13, 'N', dark), (34, -58, 48, -48, 15, 'N', plum)):
        block(E, x0, y0, x1, y1, h, th, rnd, sides=s, doors={'E': dict(E=[('arch', (y1 - y0) * 0.5)]), 'W': dict(W=[('arch', (y1 - y0) * 0.5)]), 'S': dict(S=[('garage', 6)]), 'N': dict(N=[('garage', 7), ('arch', 15)] if x1 - x0 > 20 else [('arch', 5)])}[s], top=1.2, roof='ruin')
    for q in ((-49, -20, -47.5, -6), (47.5, -20, 49, -6), (-49, 6, -47.5, 46), (47.5, 6, 49, 46)):
        collide(E, (q[0], q[1], -1), (q[2], q[3], 30))

    # --- the alley of the demo (sets/alley.py): closed at the lane by the wall with the door? no: open, but with its fence
    with turned(E, (-5.42, 13.0, 0.15), -90, frm=(0, alley.BACK, 0)):       # the vents, high on N3's side of the alley
        with soft(E):
            alley.vent(E, -4.4, 5.0, 0.55, 4)
            alley.vent(E, 1.6, 5.0, 0.55, 9)
    with soft(E), turned(E, (-10.0, 14.0, 0.15), 90, frm=(0, alley.BACK, 0)):         # and the drain, on the bar's side
        alley.drain(E)
        q = alley.DRAIN
        for a, b in ((-4.0, q['cx'] - q['w'] / 2 - 0.1), (q['cx'] + q['w'] / 2 + 0.1, 3.0)):
            E.box_mm((a, alley.BACK - 0.28, 0), (b, alley.BACK + 0.02, 1.05), 'stucco')
    fence_line(E, (-10, 19.2, 0.15), (-5.4, 18.4, 0.15), rnd, 2.05, gap=None)
    tyre_wall(E, (-9.4, 20.1, 0.1), (-7.4, 20.0, 0.1), 2.9, rnd)
    post_lamp(E, (-6.0, 15.4, 0.15), 3.8, -90, '#ffd060', 1.9, 10)
    with turned(E, (-9.2, 16.8, 0.15), 200, frm=(2.3, 6.8, 0)):
        with soft(E):
            alley.junk(E, (2.3, 6.8, 0))
    crates(E, (-9.0, 17.6, 0.15), rnd, ((0, 0, 1.0), (1.05, 0.2, 0.9)))

    # --- the other alleys: fences to climb, crates, bins
    fence_line(E, (-30, 14, 0.15), (-26, 14, 0.15), rnd, 2.0, gap=0.35)
    crates(E, (-27.0, 12.4, 0.15), rnd, ((0, 0, 1.05), (0, 1.05, 0.7)))
    fence_line(E, (10, 11, 0.15), (14, 11, 0.15), rnd, 2.05)
    crates(E, (12.9, 9.9, 0.15), rnd, ((0, 0, 0.9), ))
    crates(E, (11.0, 12.3, 0.15), rnd, ((0, 0, 1.0), ))
    fence_line(E, (-8, -12, 0.15), (-3, -12, 0.15), rnd, 2.05, gap=0.7)
    fence_line(E, (14, -15, 0.15), (18, -15, 0.15), rnd, 2.0)
    crates(E, (15.0, -13.8, 0.15), rnd, ((0, 0, 1.0), (1.05, 0.0, 0.8)))
    rubble(E, (-26, -14, 0.1), 2.0, 2.6, 1.3, rnd)

    # --- ways up to the roofs
    with turned(E, (30.0, 8.0, 0.15), 90):
        fire_stairs(E, 0, 10.6 - 0.15, 3)
    with turned(E, (-8.0, -18.0, 0.15), 90):
        fire_stairs(E, 0, 11.4 - 0.15, 3)
    with turned(E, (-26.0, 20.2, 0.15), 270):
        fire_stairs(E, 0, 12.4 - 0.15, 4)
    # from roof to roof over the street: planks from the bar's roof to S2's, from N4's to S4's
    bridge(E, (-16, 6.3, 12.9), (-16, -6.3, 11.95), 1.2, rail='cable', sag=0.25)
    bridge(E, (24, 6.3, 11.1), (24, -6.3, 11.3), 1.2, rail='cable', sag=0.25)
    for c, z in (((-20, 15), 12.4), ((20, 14), 10.6), ((-18, -14), 11.4), ((27, -14), 10.8)):   # what stands on them
        E.box_mm((c[0] - 1.4, c[1] - 1.0, z), (c[0] + 1.4, c[1] + 1.0, z + 2.1), 'stucco_dark')
        E.box_mm((c[0] - 1.5, c[1] - 1.1, z + 2.1), (c[0] + 1.5, c[1] + 1.1, z + 2.25), 'dressed')
        E.cyl((c[0] + 3, c[1], z), (c[0] + 3, c[1], z + 1.1), 0.5, 'steel', segs=14)
        with soft(E):
            E.box_mm((c[0] - 0.5, c[1] - 1.04, z), (c[0] + 0.5, c[1] - 0.99, z + 1.95), 'shutter')
            E.cyl((c[0] - 1, c[1] + 3, z), (c[0] - 1, c[1] + 3, z + 4.5), 0.04, 'steel', segs=6)
            for k in range(4):
                E.cyl((c[0] - 1.7, c[1] + 3, z + 2.8 + 0.45 * k), (c[0] - 0.3, c[1] + 3, z + 2.8 + 0.45 * k), 0.02, 'steel', segs=4)
        E.lamp((c[0], c[1] - 2, z + 2.4), '#9ab8ff', 1.1, 8)

    # --- the street: lamps, cars, fires
    for x, s, on in ((-38, 1, 1), (-28, -1, 1), (-5, 1, 0), (2, -1, 1), (12, 1, 1), (22, -1, 0), (32, 1, 1), (42, -1, 1)):
        post_lamp(E, (x, s * 4.8, 0.14), 4.6, 0 if s > 0 else 180, '#dce4ff' if x % 4 else '#ffd890', 1.7, 12, flicker=0.0 if on else 0.75)
    cars.bubble(E, (-31, 2.4, 0), 12, paint='car2')
    cars.car(E, (6, -2.6, 0), 176, 'saloon', 'car', wreck=True)
    cars.car(E, (27, 2.7, 0), 8, 'van', 'van', wreck=True)
    cars.car(E, (38, -1.4, 0), 60, 'patrol', 'car2', wreck=True, roll=0)
    for c in ((-31, 2.4, 1.8, 1.0), (6, -2.6, 2.1, 0.9), (27, 2.7, 2.2, 1.0)):
        collide(E, (c[0] - c[2], c[1] - c[3], 0), (c[0] + c[2], c[1] + c[3], 0.95))
    fire(E, (-12.0, 3.1, 0))
    fire(E, (16.6, -3.2, 0))
    crates(E, (-7.2, 4.9, 0.14), rnd, ((0, 0, 0.9), (0.95, 0.1, 0.8), (0.4, 0.05, 0.7)))
    crates(E, (20, -4.9, 0.14), rnd, ((0, 0, 0.95), (1.0, 0.0, 0.95)))
    for a, b, s in (((-26, 6, 9), (-24, -6, 8), 1.2), ((-3, 6, 10), (-6, -6, 8.5), 1.0), ((9, 6, 11), (13, -6, 9), 1.6), ((35, 6, 9), (33, -6, 8), 1.0), ((15, 22, 8), (12, 28, 9), 0.8), ((-25, 22, 9), (-25, 28, 8), 0.9)):
        B.cable(E, a, b, s, 0.03)
    # washing over the lane
    for y, x0, x1, z in ((13, -30, -26, 6.5), (9, 10, 14, 5.6), (-10, -28, -24, 6)):
        B.cable(E, (x0, y, z), (x1, y, z), 0.25, 0.02)
        with soft(E):
            for k in range(4):
                B.cloth_strip(E, x0 + 0.35 + k * 0.9, x0 + 1.0 + k * 0.9, z - 0.15, 0.9, y, 'cloth' if k % 2 else 'tarp', rnd, torn=0.15)

    # --- the lane and its yards
    for x, y, a in ((-37, 27.5, 0), (-15, 22.5, 180), (6, 27.5, 0), (27, 22.5, 180), (40, 27.5, 0)):
        post_lamp(E, (x, y, 0), 4.2, a, '#ffc870', 1.6, 11)
    fire(E, (-19, 26.6, 0))
    crates(E, (-33, 26.8, 0), rnd, ((0, 0, 1.0), (1.05, 0, 1.0), (0.5, 0, 0.9)))
    cars.car(E, (13, 24.0, 0), 5, 'saloon', 'beetle', wreck=True)
    collide(E, (10.9, 23.1, 0), (15.1, 24.9, 0.95))
    # the yard of tyres: a maze of stacks, the boy at its end
    fence_line(E, (-24, 28.3, 0), (-13, 28.3, 0), rnd, 2.1, gap=None)
    fence_line(E, (-10.5, 28.3, 0), (-4, 28.3, 0), rnd, 2.1, gap=None)
    for a, b, h in (((-20, 32), (-9, 32), 2.6), ((-24, 36), (-14, 36), 2.9), ((-11, 36), (-4, 36), 2.5), ((-17, 40), (-8, 40), 2.8), ((-17, 40), (-17, 43.4), 2.8)):
        tyre_wall(E, (*a, 0), (*b, 0), h, rnd)
    rubble(E, (-7, 43, 0), 2.4, 2.0, 1.5, rnd)
    E.mark('kid', (-13.0, 43.6, 0), (0, -1))
    post_lamp(E, (-14.6, 45.4, 0), 3.6, 0, '#ffd060', 1.5, 9)
    # the scrap yard: cars on cars
    for x, y, a, k, p, z in ((19, 40, 20, 'saloon', 'car', 0), (19.3, 39.8, 32, 'van', 'van', 1.3), (25, 42, 95, 'patrol', 'car2', 0), (29, 36, 80, 'saloon', 'beetle', 0), (28.8, 36.3, 92, 'saloon', 'car2', 1.25), (20, 32, 170, 'van', 'beetle', 0)):
        cars.car(E, (x, y, z), a, k, p, wreck=True, roll=rnd.uniform(-4, 4) if z else 0)
    for q in ((17, 38.6, 21.4, 41.4, 2.4), (24, 39.8, 26, 44.2, 1.0), (28, 34, 30, 38.2, 2.3), (17.8, 31, 22.2, 33, 1.7)):
        collide(E, (q[0], q[1], 0), (q[2], q[3], q[4]))
    tyre_wall(E, (16, 45, 0), (31, 45, 0), 2.4, rnd)
    fire(E, (24, 34, 0))
    E.mark('heart_2', (22.5, 44, 0))

    overpass(E, rnd)

    # --- the ground to the south: heaps, wrecks, fires round where the mutant waits
    for x, y, rx, ry, h in ((-42, -44, 5, 4, 2.4), (-30, -25, 3.4, 2.4, 1.6), (40, -44, 6, 4, 2.6), (30, -26, 3, 2.4, 1.5), (-12, -45, 4, 2.6, 1.7), (14, -45, 4, 2.4, 1.8)):
        rubble(E, (x, y, 0), rx, ry, h, rnd, n=34)
    for x, y, a, k, p in ((-36, -36, 40, 'saloon', 'car'), (-20, -42, 170, 'van', 'beetle'), (22, -43, 15, 'patrol', 'car2'), (36, -34, 120, 'saloon', 'van'), (38, -24, 80, 'van', 'car')):
        cars.car(E, (x, y, 0), a, k, p, wreck=True)
        with turned(E, (x, y, 0), a):
            collide(E, (-2.1, -0.9, 0), (2.1, 0.9, 1.7 if k == 'van' else 1.0))
    for x, y in ((-9, -41), (9, -41), (-9, -25), (9, -25)):
        fire(E, (x, y, 0))
    for x, y, a in ((-30, -47, 180), (28, -47, 180), (-40, -22, 0), (44, -36, 90)):
        post_lamp(E, (x, y, 0), 5.0, a, '#c8d4ff', 1.6, 13)
    tyre_wall(E, (-24, -22.6, 0), (-18, -22.6, 0), 1.7, rnd)
    tyre_wall(E, (18, -22.6, 0), (24, -22.6, 0), 1.7, rnd)

    skyline(E, 78, rnd)

    # --- the people
    E.mark('start', (-42, 0, 0), (1, 0))
    foes(E, (
        ('manolo', -26, -1, 0), ('manolo', -21, 2.4, 0), ('manolo', 2, 1, 0), ('scotty', 11, 0, 0), ('stinky', 20, 1, 0), ('manolo', 33, -1, 0), ('willy', 42, 2, 0),
        ('manolo', -8, 11, 0.15), ('stinky', -28, 18, 0.15), ('fatsy', -16, 25, 0), ('manolo', -22, 25, 0), ('scotty', 2, 25, 0), ('willy', 22, 25, 0), ('manolo', 30, 25, 0), ('stinky', 40, 25, 0),
        ('manolo', -14, 34, 0), ('scotty', -20, 38, 0), ('fatsy', 23, 37, 0), ('manolo', 20, 36, 0),
        ('fatsy', -16, 12, 12.4), ('willy', 21, 10, 10.6), ('manolo', -14, -12, 11.4), ('manolo', 30, -10, 10.8),
        ('manolo', -26, -10, 0.15), ('manolo', -34, -28, 0), ('stinky', -22, -30, 0), ('manolo', 26, -30, 0), ('willy', 34, -40, 0), ('scotty', -6, -22, 0), ('manolo', 40, -12, 0.15)))
    E.mark('boss_mutant', (0, -38, 0), (0, 1))
    E.mark('heart_1', (-28, 8, 0.15))
    E.mark('heart_3', (-22, 8, 12.4))
    E.mark('heart_4', (16, -8, 0.15))
    E.mark('heart_5', (-44, -40, 0))
    E.mark('heart_6', (30, -34, 6.6))
    gate_arch(E, (47.0, 0, 0), 90, '#ff6ab0')
    E.mark('gate_eastcity', (46.6, 0, 0), (-1, 0))
    gate_arch(E, (0, -47.4, 0), 0, '#70ffc0')
    E.mark('gate_swamp', (0, -47.0, 0), (0, 1))


def fence_line(E, a, b, rnd, h=2.05, gap=None):
    """The fence of the demo (sets/alley.py): broad red-brown planks, splintered at the top, on two rails"""
    a, b = V(*a), V(*b)
    L = (b - a).length
    yaw = math.degrees(math.atan2(b.y - a.y, b.x - a.x))
    with turned(E, a, yaw):
        with soft(E):
            x = 0.0
            while x < L - 0.05:
                w = min(rnd.uniform(0.3, 0.45), L - x)
                if gap is not None and gap * L - 0.7 < x + w / 2 < gap * L + 0.7:
                    x += w
                    continue
                hh = h + rnd.uniform(-0.15, 0.1)
                E.box((x + w / 2, rnd.uniform(-0.02, 0.02), hh / 2), (w - 0.02, 0.05, hh), 'not_turn_fence_plank', rot=(rnd.uniform(-1.5, 1.5), rnd.uniform(-1.3, 1.3), 0))
                for q in (0.25, 0.7):
                    E.box((x + w * q, 0, hh), (w * 0.3, 0.05, rnd.uniform(0.06, 0.22)), 'not_turn_fence_plank', rot=(0, rnd.uniform(-16, 16), 0))
                x += w
            spans = [(0, L)] if gap is None else [(0, gap * L - 0.7), (gap * L + 0.7, L)]
            for p, q in spans:
                if q - p > 0.2:
                    for z in (0.5, 1.6):
                        E.box_mm((p, -0.09, z - 0.06), (q, -0.03, z + 0.06), 'not_turn_fence_board')
                    n = max(1, round((q - p) / 2.4))
                    for k in range(n + 1):
                        E.box_mm((p + (q - p) * k / n - 0.06, -0.19, 0), (p + (q - p) * k / n + 0.06, -0.08, h - 0.1), 'not_turn_fence_board')
        for p, q in spans:
            if q - p > 0.2:
                collide(E, (p, -0.12, 0), (q, 0.06, h))


def overpass(E, rnd):
    """The road on pillars (gSEQ3_LAYER1/2): from the west wall to its broken end in the east, 6.4 m up; a ramp of its own rubble
    leads onto it, a flight of steps at the other end."""
    z, y0, y1 = 6.4, -36.5, -30.5
    x0, x1 = -48.0, 34.0
    E.box_mm((x0, y0, z - 0.55), (x1, y1, z), 'road')
    for y in (y0, y1):
        s = 1 if y == y1 else -1
        E.box_mm((x0, y - 0.3, z - 0.9), (x1, y + 0.3, z + 0.12), 'stucco')
        x = x0
        while x < x1:                                                       # the parapet, with gaps
            w = rnd.uniform(1.6, 3.2)
            hole = rnd.random() < 0.16 or (s > 0 and -31 < x + w / 2 < -26)
            if not hole:
                E.box_mm((x, y - 0.16, z + 0.1), (min(x1, x + w - 0.03), y + 0.16, z + 0.95 + rnd.uniform(-0.05, 0.03)), 'stucco')
                with soft(E):
                    E.box_mm((x, y - 0.21, z + 0.93), (min(x1, x + w - 0.03), y + 0.21, z + 1.03), 'dressed')
            x += w
    with soft(E):
        for k in range(16):                                                 # the broken end: slabs and iron
            y = rnd.uniform(y0, y1)
            E.box((x1 + rnd.uniform(-0.2, 0.5), y, z - 0.28 + rnd.uniform(-0.1, 0.1)), (rnd.uniform(0.5, 1.4), rnd.uniform(0.4, 1.2), 0.45), 'stucco_dark', rot=(rnd.uniform(-8, 8), rnd.uniform(0, 25), rnd.uniform(-20, 20)))
            B.tube(E, [V(x1, y, z - 0.3), V(x1 + 0.9, y + rnd.uniform(-0.2, 0.2), z - 0.3), V(x1 + rnd.uniform(1.2, 1.9), y + rnd.uniform(-0.4, 0.4), z - rnd.uniform(0.3, 0.9))], 0.02, 'iron', segs=4)
    for x in (-40, -26, -12, 12, 26):
        for y in (y0 + 0.9, y1 - 0.9):
            E.cyl((x, y, -0.2), (x, y, z - 0.9), 0.62, 'masonry', segs=18)
            with soft(E):
                E.cyl((x, y, 0), (x, y, 0.5), 0.8, 'dressed', r2=0.7, segs=18)
                E.cyl((x, y, z - 1.5), (x, y, z - 0.9), 0.62, 'dressed', r2=0.9, segs=18)
        E.box_mm((x - 0.6, y0 - 0.1, z - 1.0), (x + 0.6, y1 + 0.1, z - 0.5), 'dressed')
    for x in (-33, -19, -5, 19, 32):                                        # round lamps on its deck, cables under it
        E.cyl((x, y1 - 0.5, z), (x, y1 - 0.5, z + 2.6), 0.06, 'steel', segs=8)
        E.sphere((x, y1 - 0.5, z + 2.8), 0.26, 'lamp_glow', segs=(14, 9))
        E.lamp((x, y1 - 0.9, z + 2.7), '#fff0c8', 1.6, 11)
        with soft(E):
            B.loose_cable(E, (x + 2, y1 + 0.2, z - 0.6), rnd.uniform(1.4, 3.2), rnd, 0.04)
            B.loose_cable(E, (x + 5, y0 - 0.2, z - 0.6), rnd.uniform(1.4, 3.4), rnd, 0.04)
    E.lamp((0, -33.5, 4.8), '#90a8ff', 1.7, 14)
    E.lamp((-33, -33.5, 4.8), '#90a8ff', 1.4, 12)
    E.lamp((19, -33.5, 4.8), '#90a8ff', 1.4, 12)
    cars.car(E, (-10, -34.8, z), 176, 'saloon', 'car2', wreck=True)
    collide(E, (-12.1, -35.7, z), (-7.9, -33.9, z + 0.95))
    # up: a flight of steps at the west, along its side; the other way a slab that has come down
    stairs(E, (-14.5, y1 + 1.7, 0), (-26.6, y1 + 1.7, z), 1.8, 'concrete', solid_=True)
    E.box_mm((-30.5, y1 + 0.2, z - 0.3), (-26.4, y1 + 2.7, z), 'concrete')
    collide(E, (-30.5, y1 + 2.6, z), (-26.4, y1 + 2.8, z + 1.0))
    collide(E, (-30.6, y1 + 0.2, z), (-30.4, y1 + 2.8, z + 1.0))
    with soft(E):
        for x in (-30.4, -28.4, -26.5):
            E.cyl((x, y1 + 2.7, z), (x, y1 + 2.7, z + 1.0), 0.04, 'steel', segs=6)
        E.cyl((-30.4, y1 + 2.7, z + 1.0), (-26.5, y1 + 2.7, z + 1.0), 0.04, 'steel', segs=6)
        E.cyl((-29.6, y1 + 2.0, 0), (-29.6, y1 + 2.0, z - 0.3), 0.2, 'steel', segs=10)


def gate_arch(E, c, yaw, color):
    """The way on to another level: an arch with light in it"""
    with turned(E, c, yaw):
        with soft(E):
            B.stone_arch(E, 0, 0, 2.3, 3.2, 0.0, random.Random(5), mat='dressed', depth=0.6)
        for s in (-1, 1):
            E.box_mm((s * 1.5 - 0.3, -0.3, 0), (s * 1.5 + 0.3, 0.6, 2.2), 'dressed')
        E.lamp((0, -1.0, 2.0), color, 1.8, 8)
