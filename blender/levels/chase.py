"""The street of the chase: straight on for ever, three lanes wide (apps/web/src/game/runner.ts).

It goes round without a seam: ``PERIOD`` metres long; the game puts copies of its first pieces behind its end, as far as one can see,
and whoever has run a whole period is put back by one. It is made of six pieces of 40 m, each built in its own frame.
What stands in the way is not here but in levels/hurdles.py; runner.ts deals it out as one runs.
"""
import random

from core3d import masonry as B
from sets import cars, street

from levels import paints, things
from levels.alleys import LOOK as NIGHT_LOOK
from levels.alleys import fence_line
from levels.common import *  # noqa: F401,F403

TITLE = 'The chase'
MUSIC = 'street'
FLOOR = -8
LOOK = dict(NIGHT_LOOK, fog=0.012)
SEG, COUNT = 40.0, 6
CELL = SEG           # (build_level.py cuts it up into these pieces)
PERIOD = SEG * COUNT
KERB, WALL = 4.1, 7.0


def night():
    grim = dict(wall='stucco', trim='dressed', stone='masonry', back='stucco_dark', win=(1.05, 1.6), floor=3.3, sill=3.9, lit=0.16, boards=0.45, plinth='masonry_dark', bands=lambda h: [3.3], pitch=2.9)
    return dict(
        houses=[grim, {**grim, 'wall': 'stucco_warm', 'bands': lambda h: [3.4, h - 2.6], 'win': (1.2, 1.5)}, {**grim, 'wall': 'bricks', 'win': (1.0, 1.7), 'bands': lambda h: [h - 1.6]},
                {**grim, 'wall': 'masonry', 'win': (0.9, 1.7), 'plinth': None}, {**grim, 'wall': 'stucco_dark', 'lit': 0.24, 'glow': 'window_cold'}],
        doors=['arch', 'green', 'garage', 'alley'], heights=(9, 15), roofs=('ruin', 'flat', 'ruin'), road='road', walk='flags', back='masonry_dark',
        lamps=('#dce4ff', '#ffd890'), inner=('#ff50c0', '#7ab0ff', '#ffc860'), lanterns=False, cars=(('saloon', 'car'), ('van', 'van'), ('saloon', 'beetle'), ('patrol', 'car2')))


def dusk():
    warm = dict(wall='stucco', trim='dressed', stone='masonry', back='stucco_dark', win=(1.0, 1.7), floor=3.4, sill=3.8, lit=0.2, boards=0.2, shutters=0.35, rags=0.3, plinth='masonry', quoins='dressed', bands=lambda h: [3.3], pitch=3.0)
    return dict(
        houses=[warm, {**warm, 'wall': 'stucco_warm'}, {**warm, 'wall': 'stucco_lit', 'quoins': None}, {**warm, 'wall': 'masonry', 'plinth': None, 'quoins': None}, {**warm, 'wall': 'bricks'}],
        doors=['portal', 'green', 'arch', 'green'], heights=(7.5, 11.5), roofs=('flat', 'gable', 'flat', 'ruin'), road='cobbles', walk='flags', back='masonry_dark',
        lamps=('#ffc060', '#ffc060'), inner=('#ff9040', '#ff70b0', '#ffd070'), lanterns=True, cars=(('van', 'van'), ('saloon', 'beetle')))


def side(E, S, s, j, rnd, bar):
    """The houses on one side of a piece: ``s`` = 1 the north side, -1 the south; between two of them an alley with a light in it"""
    face = 'S' if s > 0 else 'N'
    x, first = 0.0, True
    gap = rnd.uniform(12, 24) if not bar else 24.0
    while x < SEG - 0.1:
        if x >= gap > 0:
            w = 3.6                                                         # the alley
            y0, y1 = sorted((s * WALL, s * (WALL + 11)))
            slab(E, x, y0, x + w, y1, 0.15, S['road'])
            with soft(E):
                E.box_mm((x, min(s * 17, s * 17.4), 0), (x + w, max(s * 17, s * 17.4), 7), S['back'])
            if rnd.random() < 0.6:
                fence_line(E, (x, s * 11.5, 0.15), (x + w, s * 11.5, 0.15), rnd, 2.05)
            E.lamp((x + w / 2, s * 9.4, 3.0), rnd.choice(S['inner']), 2.0, 9)
            x += w
            gap = 0
            continue
        w = min(rnd.uniform(9, 14), SEG - x, (gap - x) if gap else 99)
        rest = (gap if gap else SEG) - x - w
        if rest < 6:
            w += rest
        th = S['houses'][rnd.randrange(len(S['houses']))]
        h = rnd.uniform(*S['heights'])
        if bar and first:                                                   # the Wildhorse, its front as in the demo (sets/street.py)
            w = 16.0
            with turned(E, (x + 26, WALL - 6, 0)):
                block(E, -26, 6, -10, 16, 12.4, {**S['houses'][1], 'sill': 6.9, 'plinth': None, 'bands': lambda h: [6.4, h - 1.8]}, rnd, sides='SE', doors=dict(S=[('bar', 8.0)]), roof='flat')
                with soft(E), turned(E, (-18, 6, 0.14), frm=(5.08, 0, 0)):
                    street.bar_door(E, 0.0, 5.08 - 8.0, 5.08 + 8.0)
                with soft(E), turned(E, (-22.3, 5.62, 4.35)):
                    E.box_mm((-0.4, 0.05, -0.55), (8.9, 0.38, 2.05), 'sign_box')
                    E.box_mm((-0.25, 0.02, -0.4), (8.75, 0.1, 1.9), 'sign_board')
                    street.neon(E, (0.1, -0.06), 0.1, 1.55)
                E.lamp((-18, 4.0, 4.6), '#ff50c0', 2.8, 13)
        else:
            n = max(1, int(w / 6.5))
            doors = [(rnd.choice(S['doors']), w * (k + 0.5) / n) for k in range(n)]
            y0, y1 = sorted((s * WALL, s * (WALL + 9)))
            roof = rnd.choice(S['roofs'])
            block(E, x, y0, x + w, y1, h, th, rnd, sides=face + 'EW', doors={face: doors}, roof=roof, **({'top': 1.2} if roof == 'ruin' else {}))
        first = False
        x += w


def piece(E, S, j, bar):
    rnd = random.Random(1996 + 31 * j)
    slab(E, 0, -KERB, SEG, KERB, 0, S['road'])
    for s in (-1, 1):
        a, b = sorted((s * KERB, s * (WALL + 0.5)))
        slab(E, 0, a, SEG, b, 0.14, S['walk'])
        side(E, S, s, j, rnd, bar and s > 0)
    with soft(E):
        for s in (-1, 1):
            x = 0.0
            while x < SEG - 0.05:                                           # the kerbs
                w = min(rnd.uniform(0.9, 1.5), SEG - x)
                E.box((x + w / 2, s * KERB, 0.07), (w - 0.02, 0.24, 0.20), 'kerb', rot=(0, 0, rnd.uniform(-0.8, 0.8)))
                x += w
            for k in range(8):                                              # what is left of the lines between the lanes
                if rnd.random() < 0.85:
                    E.box((2.5 + k * 5, s * 1.05, 0.008), (rnd.uniform(1.6, 2.6), 0.12, 0.012), 'line')
        for k in range(5):
            puddle(E, (rnd.uniform(1, SEG - 1), rnd.uniform(-3.6, 3.6), 0), rnd.uniform(0.5, 1.5), rnd.uniform(0.4, 0.9), rnd)
    litter(E, 0, -6.4, SEG, 6.4, 34, rnd, z=0.0)

    # --- lamps on both sides in turn, and what stands about on the pavement
    for k, x in enumerate((6.0, 26.0)):
        s = 1 if k else -1
        post_lamp(E, (x, s * 4.75, 0.14), 4.8, 0 if s > 0 else 180, S['lamps'][(j + k) % 2], 1.9, 13, flicker=0.7 if (j * 2 + k) % 7 == 3 else 0.0)
    for s in (-1, 1):
        for x in (rnd.uniform(2, 14), rnd.uniform(17, 24), rnd.uniform(29, 38)):
            what = rnd.random()
            if what < 0.22:
                fire(E, (x, s * 5.9, 0.14))
            elif what < 0.45:
                tyre_wall(E, (x - 1, s * 6.2, 0.14), (x + 1.2, s * 6.2, 0.14), rnd.uniform(0.8, 1.7), rnd)
            elif what < 0.75:
                with soft(E):
                    for dx, dz, k in ((0, 0.36, 1), (0.8, 0.36, 1), (0.42, 1.08, rnd.random() < 0.6)):
                        if k:
                            with turned(E, (x + dx, s * 6.1, 0.15 + dz), rnd.uniform(-7, 7)):
                                things.crate(E, rnd)
            else:
                with soft(E):
                    kind, paint = rnd.choice(S['cars'])
                    cars.car(E, (x, s * 5.85, 0.14), rnd.choice((0, 180)) + rnd.uniform(-4, 4), kind, paint, wreck=True)

    # --- overhead
    for k in range(2):
        x = 8 + 20 * k + rnd.uniform(0, 8)
        a, b, sag = (x, 7, rnd.uniform(6, 8)), (x + rnd.uniform(-3, 3), -7, rnd.uniform(6, 8)), rnd.uniform(0.8, 1.6)
        B.cable(E, a, b, sag, 0.028)
        with soft(E):
            for m in range(1, 8):
                t = m / 8
                p = V(*a).lerp(V(*b), t) - V(0, 0, sag * 4 * t * (1 - t) + 0.2)
                if S['lanterns'] and m % 2:
                    E.sphere(p, (0.14, 0.14, 0.19), 'lantern', segs=(8, 6))
            if not S['lanterns']:
                with turned(E, (x, 0, 0), 90):
                    for m in range(3):
                        B.cloth_strip(E, -4 + m * 2.3, -3.1 + m * 2.3, 6.0, 1.1, 0, 'cloth' if m % 2 else 'tarp', rnd, torn=0.15)
    if j % 3 == 1:                                                          # a passage from house to house over the street
        with turned(E, (0, 0, 5.4)):
            block(E, 16.5, -WALL - 0.5, 20.5, WALL + 0.5, 3.6, {**S['houses'][3], 'plinth': None, 'sill': 0.9, 'bands': lambda h: [0.2, h - 0.5]}, rnd, sides='EW', roof='flat', deep=0.02)
        with soft(E):
            for s in (-1, 1):
                E.box_mm((16.7, min(s * 5.9, s * 7.2), 4.6), (20.3, max(s * 5.9, s * 7.2), 5.42), 'dressed')


def street_of(E, S, bar):
    for i in range(COUNT):
        with turned(E, (i * SEG, 0, 0)):
            piece(E, S, i, bar and i == 1)
    skyline(E, 115, random.Random(4), heights=((14, 30), (26, 52), (40, 90)))
    E.mark('start', (0, 0, 0), (1, 0))


def build(E):
    paints.kit(E, paints.NIGHT, 1.22)
    paints.far(E, ('#1c2658', '#2a3874', '#3c4c90'), '#ffd890')
    street_of(E, night(), True)
