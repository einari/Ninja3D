"""The wasteland - where the ninja stands at the start, looking at the city.

From the paintings gSEQ1_LAYER1 (the storm sky), gSEQ1_LAYER2 (the dark sea or plain, the city on it to
the right) and gSEQ1_LAYER3 (the near ground: low black rocks with a dark red edge, a skull on a pole, a
broken post). The ninja (aSEQ1_NINJA) is seen from behind, the wind pulling his tails to the right.

Here the near ground is built: a ridge of rock he stands on, rocks and the skull pole along it, then
the plain falling away. Sky and the far city stay the paintings of 1996, hung behind (the shots do that).
The camera of the painting looks along +y, past the ninja's back, at the city; it trucks along x.
"""
import math
import random

import numpy as np

from core3d import masonry as B
from core3d import surface as U
from core3d.rig import V
from sets import kit as K

TITLE = 'The wasteland'
PAINTINGS = ['gSEQ1_LAYER1', 'gSEQ1_LAYER2', 'gSEQ1_LAYER3']


def build(E):
    K.materials(E)
    E.mat('rock', tile=1.6, **U.rock('s_rock_night', base='#3a2a3a', dark='#0c0610', light='#6a3a44', seed=23))
    E.mat('rock_red', tile=1.6, **U.rock('s_rock_red', base='#4a1a22', dark='#12060a', light='#8a3036', seed=27))
    E.mat('ground', color='#161a32', roughness=1.0)
    E.mat('bone', color='#b8a890', roughness=0.6)
    E.mat('wood_dark', tile=1.2, **U.wood('s_post', tile=1.2, base='#2a1c18', dark='#0a0606', seed=51, n=3))
    rnd = random.Random(3)

    # --- the plain, falling away towards the sea and the city
    n = 40
    for i in range(n):
        for j in range(n):
            x0, y0 = -120 + 240 * i / n, -10 + 200 * j / n
            x1, y1 = x0 + 240 / n, y0 + 200 / n
            # behind the ridge the ground drops away out of sight: there the painted sea of 1996 takes over
            h = lambda x, y: -0.6 - 0.6 * max(0.0, y - 5) + 0.3 * math.sin(x * 0.11 + y * 0.07) * math.sin(y * 0.13)
            E.quad([(x0, y0, h(x0, y0)), (x1, y0, h(x1, y0)), (x1, y1, h(x1, y1)), (x0, y1, h(x0, y1))], 'ground', uv='box')

    # --- the ridge he stands on: a long hump of boulders across the picture
    for k in range(70):
        x = -60 + k * 1.75 + rnd.uniform(-0.6, 0.6)
        y = 2.5 + 1.2 * math.sin(x * 0.17) + rnd.uniform(-0.8, 0.8)
        s = rnd.uniform(0.9, 2.4)
        B.boulder(E, (x, y, -0.4), (s * 1.4, s, s * 0.55), 'rock' if rnd.random() < 0.75 else 'rock_red', rnd)
    # his rock: a flat top at z 0
    E.cyl((0, 0.2, -0.7), (0.05, 0.25, 0.0), 1.25, 'rock', r2=1.05, segs=9)
    B.boulder(E, (1.4, -0.6, -0.45), (1.2, 1.1, 0.4), 'rock_red', rnd)
    B.boulder(E, (-1.6, 0.8, -0.5), (1.5, 1.2, 0.5), 'rock', rnd)
    # stones in front, towards the camera
    for k in range(40):
        x, y = rnd.uniform(-30, 30), rnd.uniform(-8, 1)
        s = rnd.uniform(0.15, 0.6)
        B.boulder(E, (x, y, -0.55), (s * 1.3, s, s * 0.5), 'rock', rnd)

    # --- the skull on a pole (gSEQ1_LAYER3) and the broken post
    sx, sy = -3.0, 1.6        # where the near layer of 1996 has it: 425 pixels left of him
    E.cyl((sx, sy, -0.5), (sx + 0.08, sy, 2.4), 0.06, 'wood_dark', segs=8)
    skull(E, (sx + 0.08, sy, 2.62))
    E.cyl((-14, 4.2, -0.5), (-14.1, 4.2, 1.4), 0.12, 'wood_dark', segs=8)
    E.box((-14.05, 4.2, 1.45), (0.36, 0.1, 0.12), 'wood_dark', rot=(0, 18, 0))
    E.cyl((19, 5.0, -0.5), (19.2, 5.0, 0.9), 0.16, 'rock_red', segs=6)

    # --- the marks
    E.marker('at_ninja', (0, 0.2, 0.02))
    E.marker('cam_intro', (-1.0, -5.0, 1.55), 50)
    E.marker('look_intro', (1.0, 30.0, 2.2))
    E.marker('cam_logo', (0, -3.0, 2.0), 50)
    E.marker('look_logo', (0, 30, 4.0))


def skull(E, c):
    x, y, z = c
    E.sphere((x, y, z), 0.16, 'bone', segs=(14, 10))
    E.box((x, y - 0.1, z - 0.12), (0.18, 0.12, 0.1), 'bone')
    for sx in (-1, 1):
        E.sphere((x + sx * 0.055, y - 0.13, z + 0.01), 0.045, 'void', segs=(8, 6))
    E.box((x, y - 0.16, z - 0.07), (0.03, 0.03, 0.04), 'void')
