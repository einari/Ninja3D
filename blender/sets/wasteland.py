"""The wasteland - where the ninja stands at the start, looking at the city. All of it modelled.

From the paintings gSEQ1_LAYER1 (the storm sky: a dark ceiling of cloud whose lower edge is a row of
swirls, moonlit on their faces), gSEQ1_LAYER2 (a flat dark plain to the horizon, low far skylines on the
left, the city on the right: a crowd of towers and spires with a few yellow and green windows, roads
running from it towards us) and gSEQ1_LAYER3 (the near ground: low black rocks with a dark red edge, a
skull on a pole, a broken purple post).

Real scale: the ninja stands at the origin, the camera 3 m behind him; the city is 2 km away, the clouds
1.5 to 3 km. The shot pans the camera 57 degrees right while it trucks past him, which gives the three
layers of 1996 their three speeds (see apps/web/src/shots/opening.ts). At the end the camera looks along
+y at the city, slightly right of it.
"""
import math
import random

from core3d import masonry as B
from sets import toonkit as T

TITLE = 'The wasteland'
PAINTINGS = ['gSEQ1_LAYER1', 'gSEQ1_LAYER2', 'gSEQ1_LAYER3']

CITY = (330.0, 1900.0)


def build(E):
    T.flat(E, 'rock', '#4a1e2a')
    T.flat(E, 'rock_dark', '#24101a')
    T.flat(E, 'bone', '#6a4446')
    E.smooth('bone')
    T.flat(E, 'void', '#05030a')
    T.flat(E, 'post', '#5a2a6a')
    T.flat(E, 'pole', '#2a1a1c')
    T.painted(E, 'near', '#120a16', dark='#06030a', light='#1e1222', tile=6, scale=4, seed=3)
    T.painted(E, 'plain', '#2a4682', dark='#1a2e62', light='#3e5a98', tile=900, scale=6, seed=5, amount=1.2, posterize=3)
    T.flat(E, 'road', '#14234c')
    T.painted(E, 'tower', '#1c2a5e', dark='#121c46', light='#2a3c7a', tile=120, scale=3, seed=8, amount=0.5)
    T.flat(E, 'tower_far', '#24346a')
    T.flat(E, 'win_y', '#e0d060', unlit=True)
    T.flat(E, 'win_g', '#70d070', unlit=True)
    rnd = random.Random(3)

    # (the sky and the storm clouds are not modelled here: they are weather, ray marched in the web app,
    # apps/web/src/render/stormsky.ts, the breaks of the painting at SHAFTS)

    # --- the plain, flat to the horizon, and the roads from the city
    E.quad([(-6000, -800, -0.8), (6000, -800, -0.8), (6000, 6000, -0.8), (-6000, 6000, -0.8)], 'plain', uv='box')
    cx, cy = CITY
    for k in range(7):
        a = math.radians(-115 + k * 9 + rnd.uniform(-3, 3))
        L = rnd.uniform(1100, 1700)
        w = rnd.uniform(6, 16)
        ex, ey = cx + math.cos(a) * L, cy + math.sin(a) * L
        nx, ny = -math.sin(a) * w, math.cos(a) * w
        E.quad([(cx - nx, cy - ny, -0.7), (cx + nx, cy + ny, -0.7), (ex + nx * 2, ey + ny * 2, -0.7), (ex - nx * 2, ey - ny * 2, -0.7)], 'road')

    city(E, rnd)
    # low far skylines on the horizon to the left (the painting has them all along)
    for k in range(60):
        a = math.radians(rnd.uniform(100, 150))
        d = rnd.uniform(4200, 5200)
        x, y = math.cos(a) * d, math.sin(a) * d
        E.box((x, y, 4), (rnd.uniform(20, 70), rnd.uniform(20, 60), rnd.uniform(8, 40)), 'tower_far', rot=(0, 0, math.degrees(a)))

    # --- the near ground he stands on: a dark ridge, low rocks with red edges
    E.quad([(-60, -20, -0.25), (60, -20, -0.25), (60, 3.5, -0.45), (-60, 3.5, -0.45)], 'near', uv='box')
    for k in range(120):
        x = rnd.uniform(-30, 14)
        y = rnd.uniform(-4, 3)
        if (abs(x) < 1.3 and -1.0 < y < 1.2) or y < -3.2:
            continue
        s = rnd.uniform(0.25, 1.1) * (1.0 if y < 3 else 1.8)
        B.boulder(E, (x, y, -0.3 - 0.03 * y), (s * 1.6, s, s * 0.45), 'rock' if rnd.random() < 0.6 else 'rock_dark', rnd)
    # his rock: a flat top at z 0
    E.cyl((0, 0.1, -0.6), (0.05, 0.15, 0.0), 0.95, 'rock', r2=0.8, segs=9)
    B.boulder(E, (1.0, -0.5, -0.35), (1.1, 0.9, 0.35), 'rock_dark', rnd)
    B.boulder(E, (-1.2, 0.6, -0.4), (1.3, 1.0, 0.45), 'rock', rnd)

    # --- the skull on a pole, the broken purple post
    # the skull: as near as he is, big (a mutant's), on a short pole
    sx, sy = -6.1, 0.0
    E.cyl((sx, sy, -0.4), (sx + 0.04, sy, 0.72), 0.05, 'pole', segs=8)
    skull(E, (sx + 0.04, sy, 0.9), 1.3)
    E.cyl((1.1, 1.8, -0.4), (1.12, 1.8, 0.55), 0.07, 'post', segs=10)
    E.cyl((1.12, 1.8, 0.55), (1.1, 1.8, 0.62), 0.11, 'post', segs=10)
    E.cyl((-9.5, 3.0, -0.5), (-9.6, 3.0, 1.0), 0.1, 'pole', segs=8)

    # --- the marks
    E.marker('at_ninja', (0, 0.1, 0.02))
    E.marker('city', (CITY[0], CITY[1], 80))
    E.marker('cam_intro', (0.4, -3.0, 1.45), 38)
    E.marker('look_intro', (CITY[0], CITY[1], 60))


# Azimuths (degrees, from +x towards +y) of the four moonlit breaks in the painted sky, where light falls
# through the clouds in shafts; found from where gSEQ1_LAYER1 has them while the camera pans.
SHAFTS = (143, 104, 75, 51)


def city(E, rnd):
    """A crowd of towers on a rise: tall in the middle, spires, lit windows here and there."""
    cx, cy = CITY
    E.cyl((cx, cy, -0.8), (cx, cy, 6), 260, 'tower', r2=200, segs=14)
    for k in range(95):
        a = rnd.uniform(0, 2 * math.pi)
        r = 220 * math.sqrt(rnd.random())
        x, y = cx + math.cos(a) * r * 1.4, cy + math.sin(a) * r * 0.7
        tall = (1 - r / 240) ** 1.5
        h = rnd.uniform(25, 60) + tall * rnd.uniform(60, 230)
        w, dpt = rnd.uniform(16, 42), rnd.uniform(16, 42)
        E.box((x, y, h / 2), (w, dpt, h), 'tower')
        if rnd.random() < 0.35:
            E.box((x, y, h + h * 0.08), (w * 0.6, dpt * 0.6, h * 0.16), 'tower')
        if rnd.random() < 0.25:
            E.cyl((x, y, h), (x, y, h + rnd.uniform(30, 90)), rnd.uniform(1.5, 4), 'tower', r2=0.5, segs=6)
        # windows on the face towards the camera (-y)
        T.windows(E, 'win_y' if rnd.random() < 0.7 else 'win_g', x - w / 2, x + w / 2, 8, h - 4, y - dpt / 2, rnd,
                  cols=max(2, int(w / 7)), rows=max(2, int(h / 9)), lit=0.07, w=3.0, h=4.0)
    # two needles over everything, as in the painting
    for (dx, h) in ((-60, 420), (90, 360)):
        E.cyl((cx + dx, cy + 20, 0), (cx + dx, cy + 20, h), 9, 'tower', r2=3, segs=8)


def skull(E, c, k=1.0):
    from core3d import env  # noqa: F401
    x, y, z = c
    with E.at((x, y, z)):
        _skull(E, k)


def _skull(E, k):
    x, y, z = 0, 0, 0
    E.sphere((x, y + 0.01 * k, z + 0.02 * k), 0.13 * k, 'bone', segs=(16, 12))
    E.sphere((x, y - 0.06 * k, z - 0.06 * k), 0.09 * k, 'bone', segs=(12, 8))      # face
    E.box((x, y - 0.06 * k, z - 0.15 * k), (0.12 * k, 0.09 * k, 0.05 * k), 'bone')  # jaw
    for sx in (-1, 1):
        E.sphere((x + sx * 0.045 * k, y - 0.125 * k, z - 0.03 * k), 0.035 * k, 'void', segs=(8, 6))
    E.box((x, y - 0.15 * k, z - 0.09 * k), (0.025 * k, 0.02 * k, 0.03 * k), 'void')
