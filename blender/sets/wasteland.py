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
DROP = 110.0       # how far below him the plain lies


def build(E):
    T.flat(E, 'rock', '#46332f', unlit=True)      # (red-brown on their tops whatever the light: gSEQ1_LAYER3)
    T.flat(E, 'rock_dark', '#24101a')
    # (the skull is the rocks' own dark purple-grey, #23131b with #1f070b in its hollows: not bone white, not red)
    T.flat(E, 'bone', '#4e3c46', unlit=True)
    T.flat(E, 'bone_dark', '#40262e', unlit=True)
    E.smooth('bone')
    T.flat(E, 'void', '#05030a')
    T.flat(E, 'post', '#5a2a6a')
    T.flat(E, 'pole', '#2a1a1c')
    T.painted(E, 'near', '#120a16', dark='#06030a', light='#1e1222', tile=6, scale=4, seed=3)
    # gSEQ1_LAYER2: the plain is one dark navy (#001b43) with a few big paler and darker patches (#0b274b,
    # #00133a), the roads darker lines on it, the city the same navy a tone up. Unlit: the colours of the
    # painting itself (lit, the plain came out near black with the texture's cells drawn into stripes by the
    # grazing view). Painted well above those colours: the picture's contrast and tone curve take a dark blue
    # down a long way, and not channel by channel: #19488e comes out #00287f, #00 1d 47 near black.
    # (counted again: #001b43 most of it, #001f47 and #0b274b the paler patches, #00173f the darker; through
    # tools/look/paint.py --exposure 1.1 --contrast 1.15 those are #005d89, #3f6d90, #005786 - the green had been
    # painted far too low and the plain came out black-navy)
    T.painted(E, 'plain', '#005d89', dark='#005383', light='#3f6d90', tile=1500, scale=4, seed=5, amount=1.1, posterize=4, unlit=True)
    T.flat(E, 'road', '#004a7a', unlit=True)
    # (the city is darker than the plain it stands on: #000b2b, with #000f3b and #001b47 on its lit faces)
    T.painted(E, 'tower', '#003f71', dark='#003a6a', light='#00548a', tile=160, scale=3, seed=8, amount=0.8, posterize=2, unlit=True)
    T.flat(E, 'tower_far', '#004877', unlit=True)
    T.flat(E, 'win_y', '#e0d060', unlit=True)
    T.flat(E, 'win_g', '#70d070', unlit=True)
    rnd = random.Random(3)

    # (the sky and the storm clouds are not modelled here: they are weather, ray marched in the web app,
    # apps/web/src/render/stormsky.ts, the breaks of the painting at SHAFTS)

    # --- the plain and the roads from the city. He stands on a ridge high above it: the painting shows the plain
    # from above (its patches spread out down the picture, the roads fanning towards us, the city's own ground
    # seen), which a plain at his feet cannot give: from 1.4 m everything further than a stone's throw lies in
    # the line of the horizon.
    with E.at((0, 0, -DROP)):
        E.quad([(-40000, -3000, 0), (40000, -3000, 0), (40000, 40000, 0), (-40000, 40000, 0)], 'plain', uv='box')
        cx, cy = CITY
        for k in range(7):
            a = math.radians(-118 + k * 7 + rnd.uniform(-2, 2))
            L = rnd.uniform(1500, 1880)
            w = rnd.uniform(14, 34)          # broad: they are bands across the plain in the painting, not lines
            ex, ey = cx + math.cos(a) * L, cy + math.sin(a) * L
            nx, ny = -math.sin(a) * w, math.cos(a) * w
            E.quad([(cx - nx, cy - ny, 2), (cx + nx, cy + ny, 2), (ex + nx * 2, ey + ny * 2, 2), (ex - nx * 2, ey - ny * 2, 2)], 'road')
        city(E, rnd)
        # low far skylines on the horizon to the left (the painting has them all along)
        for k in range(60):
            a = math.radians(rnd.uniform(100, 150))
            d = rnd.uniform(4200, 5200)
            x, y = math.cos(a) * d, math.sin(a) * d
            E.box((x, y, 10), (rnd.uniform(30, 90), rnd.uniform(30, 80), rnd.uniform(15, 60)), 'tower_far', rot=(0, 0, math.degrees(a)))

    # --- the near ground he stands on: a dark ridge, low rocks with red edges
    # (its far edge 6.4 m from the lens: 1996 has the rocks only along the bottom eighth of the picture)
    E.quad([(-60, -20, -0.25), (60, -20, -0.25), (60, 1.4, -0.45), (-60, 1.4, -0.45)], 'near', uv='box')
    for k in range(120):
        x = rnd.uniform(-30, 14)
        y = rnd.uniform(-4, 1.1)
        if (abs(x) < 1.3 and -1.0 < y < 1.2) or y < -3.2:
            continue
        # (gSEQ1_LAYER3: heaps up to 60 rows high along the bottom of the picture, with flat stretches between;
        # from 5 m a row is a centimetre: the big ones stand 0.6 m over the ridge)
        s = rnd.uniform(0.3, 1.0) * (1.9 if rnd.random() < 0.22 else 1.0)
        B.boulder(E, (x, y, -0.3 - 0.03 * y), (s * 1.6, s, s * 0.62), 'rock' if rnd.random() < 0.6 else 'rock_dark', rnd)
    # his rock: a flat top at z 0
    E.cyl((0, 0.1, -0.6), (0.05, 0.15, 0.0), 0.95, 'rock', r2=0.8, segs=9)
    B.boulder(E, (1.0, -0.5, -0.35), (1.1, 0.9, 0.35), 'rock_dark', rnd)
    B.boulder(E, (-1.2, 0.6, -0.4), (1.3, 1.0, 0.45), 'rock', rnd)

    # --- the skull on a pole, the broken purple post
    # the skull: as near as he is, big (a mutant's), on a short pole
    sx, sy = -6.1, 0.0
    # (a thin crooked stick; the skull in profile, looking to the left of the picture, its jaw hanging)
    E.cyl((sx, sy, -0.4), (sx + 0.05, sy, 0.3), 0.028, 'pole', segs=8)
    E.cyl((sx + 0.05, sy, 0.3), (sx + 0.01, sy, 0.74), 0.024, 'pole', segs=8)
    skull(E, (sx - 0.01, sy, 0.9), 1.2)
    # the broken purple post: a stump no higher than his shin, waisted (20 pixels of the 256)
    E.cyl((1.1, 0.9, -0.4), (1.1, 0.9, -0.12), 0.07, 'post', r2=0.04, segs=10)
    E.cyl((1.1, 0.9, -0.12), (1.1, 0.9, 0.0), 0.04, 'post', r2=0.075, segs=10)

    # --- the marks
    E.marker('at_ninja', (0, 0.1, 0.02))
    E.marker('city', (CITY[0], CITY[1], 80 - DROP))
    E.marker('cam_intro', (0.4, -3.0, 1.45), 38)
    E.marker('look_intro', (CITY[0], CITY[1], 60))


# Azimuths (degrees, from +x towards +y) of the four moonlit breaks in the painted sky, where light falls
# through the clouds in shafts; found from where gSEQ1_LAYER1 has them while the camera pans.
SHAFTS = (143, 104, 75, 51)


def city(E, rnd):
    """A crowd of towers on a rise: tall in the middle, spires, lit windows here and there."""
    cx, cy = CITY
    E.cyl((cx, cy, 0), (cx, cy, 8), 520, 'tower', r2=440, segs=18)
    for k in range(95):
        a = rnd.uniform(0, 2 * math.pi)
        r = 220 * math.sqrt(rnd.random())
        x, y = cx + math.cos(a) * r * 2.3, cy + math.sin(a) * r * 0.7      # (a broad low crowd, 300 pixels of the 700 across)
        tall = (1 - r / 240) ** 1.5
        h = rnd.uniform(70, 150) + tall * rnd.uniform(70, 190)       # (it stands 130 rows over the horizon at its tallest)
        w, dpt = rnd.uniform(16, 42), rnd.uniform(16, 42)
        E.box((x, y, h / 2), (w, dpt, h), 'tower')
        if rnd.random() < 0.35:
            E.box((x, y, h + h * 0.08), (w * 0.6, dpt * 0.6, h * 0.16), 'tower')
        if rnd.random() < 0.25:
            E.cyl((x, y, h), (x, y, h + rnd.uniform(30, 90)), rnd.uniform(1.5, 4), 'tower', r2=0.5, segs=6)
        # windows on the face towards the camera (-y)
        T.windows(E, 'win_y' if rnd.random() < 0.7 else 'win_g', x - w / 2, x + w / 2, 8, h - 4, y - dpt / 2, rnd,
                  cols=max(2, int(w / 7)), rows=max(2, int(h / 9)), lit=0.03, w=3.0, h=4.0)
    # two needles over everything, as in the painting
    for (dx, h) in ((-190, 400), (-60, 380), (120, 430)):
        E.cyl((cx + dx, cy + 20, 0), (cx + dx, cy + 20, h), 7, 'tower', r2=5, segs=8)


def skull(E, c, k=1.0):
    from core3d import env  # noqa: F401
    x, y, z = c
    with E.at((x, y, z)):
        _skull(E, k)


def _skull(E, k):
    """In profile: the face towards -x (the left of the picture as the camera looks along +y)."""
    E.sphere((0.03 * k, 0, 0.02 * k), 0.13 * k, 'bone', segs=(16, 12))                  # the braincase
    E.sphere((-0.06 * k, 0, -0.05 * k), 0.09 * k, 'bone', segs=(12, 8))                 # the face
    E.box((-0.075 * k, 0, -0.185 * k), (0.11 * k, 0.1 * k, 0.04 * k), 'bone', rot=(0, 14, 0))     # the jaw, hanging open
    E.box((-0.03 * k, 0, -0.13 * k), (0.05 * k, 0.085 * k, 0.07 * k), 'bone_dark')      # the dark under the cheek
    for sy in (-1, 1):
        E.sphere((-0.118 * k, sy * 0.05 * k, -0.02 * k), 0.04 * k, 'void', segs=(8, 6))
    E.box((-0.15 * k, 0, -0.085 * k), (0.02 * k, 0.03 * k, 0.035 * k), 'void')
