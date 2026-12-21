"""The ninja watching over the city, arms crossed (gSEQ7_NINJA in front of gSEQ7_BACK). All of it modelled.

The painting behind him, looked at closely: he stands on a low wall at the edge of a square; behind him a
car park with a few cars, then rows of tenements, their windows in grids, some lit; behind them ruined
blocks, gantries and chimneys, paler and paler in the haze, under a violet night sky. The camera of 1996
scrolls up him from his feet to his head while the city scrolls slower: here it cranes up in front of him.
"""
import math
import random

from sets import cars
from sets import toonkit as T

TITLE = 'The city at his back'
PAINTINGS = ['gSEQ7_BACK', 'gSEQ7_NINJA']
HIGH = 1.2           # the low wall he stands on


def build(E):
    T.flat(E, 'wall_top', '#3a3458')
    T.painted(E, 'wall', '#2c2848', dark='#1c1832', light='#3c3660', tile=3, scale=4, seed=3, amount=0.6)
    # (round 6, counted on gSEQ7_BACK at his feet: the ground is blue, #1c2444 with #002044 and #101c40 in it - and
    # it is what he stands on, wide open back to the cars. It was near black, and he stood on a wall above it.)
    T.painted(E, 'square', '#4e638b', dark='#2c6089', light='#636e8f', tile=10, scale=5, seed=4, amount=0.6, posterize=3, unlit=True)
    T.painted(E, 'tenement', '#302a5e', dark='#241e4c', light='#3c3870', tile=8, scale=3, seed=6, amount=0.5, streaks=0.4)
    T.flat(E, 'tenement_mid', '#3c3c70')
    T.flat(E, 'tenement_far', '#4a4c84')
    T.flat(E, 'haze', '#6e6ca4')
    T.flat(E, 'win_dark', '#1a1834')
    T.flat(E, 'win_lit', '#d8c890', unlit=True)
    T.flat(E, 'car', '#4a4a72')
    T.flat(E, 'car_glass', '#1c1c38')
    T.flat(E, 'tyre', '#121226')
    T.flat(E, 'car_dark', '#0c0c1c')
    T.flat(E, 'car_hub', '#6a6e88')
    T.flat(E, 'car_lamp', '#c8c8a0')
    T.flat(E, 'car_tail', '#7a1418')
    T.flat(E, 'car_bar_red', '#a01820')
    T.flat(E, 'car_bar_blue', '#2030a0')
    T.flat(E, 'car_b', '#5a3a4a')
    T.flat(E, 'car_c', '#3a5a5a')
    rnd = random.Random(9)
    T.sky_dome(E, 'sky', [(0.0, '#5a5890'), (0.12, '#46447a'), (0.35, '#2a2856'), (1.0, '#141232')], radius=2500)

    # the wall he stands on, the square behind it
    E.quad([(-200, -40, HIGH + 0.12), (200, -40, HIGH + 0.12), (200, 400, HIGH + 0.12), (-200, 400, HIGH + 0.12)], 'square', uv='box')
    # the car park: rows of cars, as in the painting
    for k in range(14):
        x = -40 + k * 6.0 + rnd.uniform(-0.6, 0.6)
        y = 40 + (k % 3) * 5 + rnd.uniform(-0.5, 0.5)       # (small and far: along the top of the picture at his feet)
        # (saloons and vans in three paints, one patrol car among them)
        kind = 'patrol' if k == 5 else ('van' if k % 4 == 2 else 'saloon')
        cars.car(E, (x, y, HIGH + 0.12), 90 + rnd.uniform(-10, 10) + (180 if k % 3 == 1 else 0), kind=kind, paint=('car', 'car_b', 'car_c')[k % 3], tyre='tyre')
    # rows of tenements: windows in grids, a few lit
    for row, (y0, mat, n, hmin, hmax) in enumerate(((60, 'tenement', 9, 12, 22), (100, 'tenement_mid', 11, 16, 30), (150, 'tenement_far', 14, 20, 45))):
        x = -60.0
        for k in range(n):
            w = rnd.uniform(8, 14)
            h = rnd.uniform(hmin, hmax)
            d = rnd.uniform(8, 12)
            y = y0 + rnd.uniform(-3, 3)
            E.box((x + w / 2, y + d / 2, h / 2), (w, d, h), mat)
            # a broken top on some
            if rnd.random() < 0.35:
                E.box((x + w * rnd.uniform(0.3, 0.7), y + d / 2, h + 1.5), (w * 0.4, d * 0.6, 3), mat, rot=(rnd.uniform(-6, 6), rnd.uniform(-8, 8), 0))
            if row < 2:
                cols, rows = max(2, int(w / 2.0)), max(2, int(h / 3.0))
                for i in range(cols):
                    for j in range(rows):
                        u = x + (i + 0.5) * w / cols
                        v = 2 + j * (h - 3) / rows
                        lit = rnd.random() < 0.06
                        E.box((u, y - 0.02, v + 0.6), (w / cols * 0.5, 0.06, 1.1), 'win_lit' if lit else 'win_dark')
            if rnd.random() < 0.3:
                E.cyl((x + w * 0.8, y + d / 2, h), (x + w * 0.8, y + d / 2, h + rnd.uniform(4, 12)), 0.4, mat, segs=8)
            x += w + rnd.uniform(0.5, 4)
    # the haze: far gantries and towers, pale
    for k in range(30):
        a = rnd.uniform(-60, 60)
        y = rnd.uniform(140, 260)
        h = rnd.uniform(25, 70)
        E.box((a * y / 100, y, h / 2), (rnd.uniform(6, 16), 8, h), 'haze')
    for k in range(6):
        E.box((rnd.uniform(-80, 80), rnd.uniform(140, 200), rnd.uniform(20, 45)), (rnd.uniform(30, 60), 2, 2), 'haze')

    E.marker('at_ninja', (0.0, 0.1, HIGH + 0.12))
    E.marker('cam_tower', (0.25, -2.6, HIGH + 1.0), 40)
    E.marker('look_tower', (0.0, 0.1, HIGH + 1.0))
