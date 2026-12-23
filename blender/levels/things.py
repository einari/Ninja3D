"""The loose things of the game: what can be pushed, picked up, thrown, cut and broken. Each kind is built round its own middle and stands
in a square of the ground of its own (30 m apart), so that build_level.py keeps them apart: ``KINDS`` in apps/web/src/game/things.ts has
the same order.
"""
import random

from core3d import masonry as B

from levels import paints
from levels.common import *  # noqa: F401,F403
from sets import toonkit as T

TITLE = 'Things'
MUSIC = ''
FLOOR = -100
LOOK = {}


def turned_body(E, prof, mat, n=18, at=(0, 0, 0)):
    """A body of revolution about the upright: prof = (radius, height), from below up"""
    c = V(*at)
    rows = [[c + V(math.cos(math.tau * k / n) * r, math.sin(math.tau * k / n) * r, z) for k in range(n)] for r, z in prof]
    B._emit(E, [[a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]] for a, b in zip(rows, rows[1:]) for k in range(n)], mat, smooth=True)


def crate(E, rnd):
    s = 0.72
    E.box((0, 0, 0), (s - 0.03, s - 0.03, s - 0.03), 'crate')
    for ax in range(3):                                                     # a frame along every edge
        for a in (-1, 1):
            for b in (-1, 1):
                size = [0.085, 0.085, 0.085]
                size[ax] = s
                c = [0, 0, 0]
                c[(ax + 1) % 3], c[(ax + 2) % 3] = a * (s / 2 - 0.042), b * (s / 2 - 0.042)
                E.box(c, size, 'beam')
    for a in (0, 90, 180, 270):
        with turned(E, (0, 0, 0), a):
            B.beam(E, (-s / 2 + 0.07, -s / 2 + 0.012, -s / 2 + 0.07), (s / 2 - 0.07, -s / 2 + 0.012, s / 2 - 0.07), 0.07, 'beam')


def carton(E, rnd):
    x, y, z = 0.56, 0.44, 0.42
    E.box((0, 0, 0), (x, y, z), 'cardboard')
    E.box((0, 0, 0), (x + 0.008, 0.07, z + 0.008), 'tape')
    E.box((x * 0.27, 0, -0.06), (0.13, y + 0.008, 0.10), 'label')


def drum(E, rnd):
    r, h = 0.3, 0.9
    turned_body(E, [(q, z - h / 2) for q, z in ((0.0, 0.0), (r * 1.03, 0.0), (r * 1.03, 0.04), (r, 0.06), (r, 0.28), (r * 1.05, 0.31), (r, 0.34), (r, 0.57), (r * 1.05, 0.6), (r, 0.63), (r, 0.84), (r * 1.03, 0.87), (r * 1.03, h), (r * 0.94, h), (r * 0.94, h - 0.04), (0.0, h - 0.04))], 'drum', 20)
    turned_body(E, [(r * 1.004, -0.10), (r * 1.004, 0.10)], 'label', 20)


def can(E, rnd):
    """A dustbin with its lid"""
    turned_body(E, [(0.0, -0.36), (0.22, -0.36), (0.235, -0.1), (0.225, -0.08), (0.24, 0.12), (0.235, 0.14), (0.255, 0.28), (0.28, 0.285), (0.285, 0.32), (0.2, 0.36), (0.06, 0.375), (0.06, 0.40), (0.0, 0.40)], 'bin', 18)
    for a in range(9):
        w = math.tau * a / 9
        E.box((math.cos(w) * 0.236, math.sin(w) * 0.236, -0.04), (0.018, 0.03, 0.56), 'bin_rib', rot=(0, 0, math.degrees(w)))


def cone(E, rnd):
    E.box((0, 0, -0.33), (0.42, 0.42, 0.05), 'cone_red')
    turned_body(E, [(0.165, -0.31), (0.125, -0.12)], 'cone_red', 16)
    turned_body(E, [(0.125, -0.12), (0.092, 0.04)], 'cone_white', 16)
    turned_body(E, [(0.092, 0.04), (0.04, 0.30), (0.0, 0.31)], 'cone_red', 16)


def tyre(E, rnd):
    E.smooth('rubber') if hasattr(E, 'smooth') else None
    B.tyre(E, (0, 0, 0), rnd, 'rubber', R=0.33, r=0.12)


def bag(E, rnd):
    turned_body(E, [(0.0, -0.24), (0.2, -0.235), (0.30, -0.14), (0.31, 0.0), (0.24, 0.13), (0.10, 0.22), (0.045, 0.25), (0.09, 0.33), (0.0, 0.30)], 'bag', 11)


def ball(E, rnd):
    turned_body(E, [(0.15 * math.sin(math.pi * k / 10), -0.15 * math.cos(math.pi * k / 10)) for k in range(11)], 'ball', 16)
    for a in (0, 90):
        turned_body_ring(E, a)


def turned_body_ring(E, a):
    E.torus((0, 0, 0), 0.1495, 0.0035, 'iron', axis=(math.cos(math.radians(a)), math.sin(math.radians(a)), 0))


KINDS = [crate, carton, drum, can, cone, tyre, bag, ball]


def build(E):
    paints.kit(E, paints.NIGHT)
    for n, c in (('tape', '#c8ac74'), ('label', '#d8d2c0'), ('cone_red', '#e05a20'), ('cone_white', '#e8e4dc'), ('bag', '#2c2a3c'), ('ball', '#c86428'), ('bin_rib', '#7c88a4')):
        T.flat(E, n, c)
    T.painted(E, 'bin', '#66728e', tile=1.2, dark='#505a74', light='#7a86a2', scale=4, seed=7, amount=0.6, streaks=0.0, posterize=3)
    rnd = random.Random(8)
    for i, k in enumerate(KINDS):
        with turned(E, (30 * i + 15, 15, 0), 0):
            k(E, rnd)
