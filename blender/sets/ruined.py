"""The dead city behind the alley and behind the tower: gSEQ9_LAYER1/2, gSEQ7_BACK and gSEQ22_BACK show the same
buildings. From left to right: a tenement in the moon's blue with its windows out, a pier of it still standing tall; a
great violet hulk with one floor hanging out of it; a house front propped with crossed beams. Wrecked cars lie heaped
at their feet along the kerb. Behind them, in the tower's picture, spires and gantries, paler and paler.

Places are given in pixels of gSEQ9_LAYER1 (320 wide, its middle at 160, its horizon at row 142).
"""
import math
import random

from core3d.people import ink
from sets import toonkit as T


def paint(h):
    """What to write for a colour wanted on the screen."""
    return '#%02x%02x%02x' % tuple(int(round(v * 255)) for v in ink(h))


# Counted: gSEQ9_LAYER1 (from the alley, in the fog) and gSEQ7_BACK (from the tower, clearer and darker)
ALLEY = dict(face=('#13274f', '#132347', '#1a3058'), hulk=('#171337', '#141030', '#1a173e'), edge='#273757', win='#171337', car='#27375f', street=('#1b2f5f', '#172858', '#223a6a'),
             far=('#1b2a58', '#22325f', '#293a68'))
TOWER = dict(face=('#131f43', '#00173b', '#17254b'), hulk=('#0f002f', '#0c0028', '#130636'), edge='#1f2747', win='#0f002f', car='#2b3763', street=('#1f2747', '#002347', '#232d50'),
             far=('#131f43', '#1f2747', '#2b3763'))


def materials(E, pal=ALLEY):
    def p(name, c, **kw):
        T.painted(E, name, paint(c[0]), dark=paint(c[1]), light=paint(c[2]), posterize=3, unlit=True, **kw)
    p('ruin_mid_face', pal['face'], tile=14, scale=4, seed=31, amount=0.7, streaks=0.4)
    p('ruin_near_hulk', pal['hulk'], tile=20, scale=3, seed=33, amount=0.5, streaks=0.3)
    p('ruin_mid_street', pal['street'], tile=18, scale=5, seed=35, amount=0.7)
    for name, c in (('ruin_mid_edge', pal['edge']), ('win_out', pal['win']), ('ruin_mid_car', pal['car']), ('ruin_far_a', pal['far'][0]), ('ruin_far_b', pal['far'][1]), ('ruin_far_c', pal['far'][2])):
        T.flat(E, name, paint(c), unlit=True)


def city(E, cx, y0, look, k=0.2145, base=0.0, seed=4, wide=True, tall=False):
    """The row of ruins facing the camera: ``look`` +1 when it looks along +y, -1 along -y; ``k`` metres to a pixel."""
    rnd = random.Random(seed)
    X = lambda px: cx + look * (px - 160) * k
    kz = k * (1.2 if tall else 1.0)                               # (gSEQ7_BACK draws them a fifth taller)
    Z = lambda row: base + (142 - row) * kz + 1.0
    Y = lambda d: y0 + look * d                                   # d metres farther off

    def slab(p0, p1, r0, r1, d0, d1, mat):
        a, b = sorted((X(p0), X(p1)))
        c, d = sorted((Y(d0), Y(d1)))
        lo, hi = sorted((Z(r0), Z(r1)))
        E.box_mm((a, c, lo), (b, d, hi), mat, solid=False)

    def windows(p0, p1, r0, r1, cols, rows, d, w=0.45, h=0.55, out=0.12):
        for i in range(cols):
            for j in range(rows):
                if rnd.random() < out:
                    continue
                px, rw = p0 + (i + 0.5) * (p1 - p0) / cols, r0 + (j + 0.5) * (r1 - r0) / rows
                hw, hh = (p1 - p0) / cols * w / 2, (r1 - r0) / rows * h / 2
                slab(px - hw, px + hw, rw - hh, rw + hh, d - 0.10, d + 0.2, 'win_out')
    foot = 152
    # the tenement: its broken top, the pier that stands
    slab(20, 113, 60, foot, 0, 10, 'ruin_mid_face')
    for p, w, t in ((24, 9, 40), (36, 12, 46), (50, 8, 34), (66, 13, 48), (80, 6, 52), (90, 10, 44), (104, 9, 50)):
        slab(p, p + w, t, 60, 0, 10, 'ruin_mid_face')
    slab(113, 126, -70, foot, -1.2, 10, 'ruin_mid_face')
    slab(113, 116, -70, 62, -1.4, 0, 'ruin_mid_edge')
    slab(20, 126, 74, 77, -0.9, 0, 'ruin_mid_edge')
    windows(24, 110, 112, 148, 12, 3, 0)
    windows(84, 110, 80, 108, 3, 2, 0, w=0.5)
    windows(24, 78, 80, 104, 5, 1, 0, out=0.4)
    for p, r, a in ((112, 62, 30), (108, 70, -20), (118, 66, 55), (104, 66, 8)):                                                # what is left of its floors sticks out
        E.box((X(p), Y(-1.6), Z(r)), (14 * k, 0.3, 1.2 * k), 'ruin_near_hulk', rot=(0, a, 0), solid=False)
    # the hulk, stepped, one lit floor hanging out of it over a hole
    slab(126, 240, 40, foot, 9, 24, 'ruin_near_hulk')
    slab(150, 236, -90, 40, 13, 24, 'ruin_near_hulk')
    slab(126, 138, 22, 40, 11, 20, 'ruin_near_hulk')
    slab(154, 206, 70, 75, 3, 10, 'ruin_mid_edge')
    slab(154, 206, 75, 78, 4, 10, 'ruin_near_hulk')
    for i in range(12):                                            # the hole under it: ragged, its far wall in the light
        r = 80 + i * 2.4
        slab(158, 202 - 32 * (i / 11)**1.6, r, r + 2.5, 8.6, 9.2, 'ruin_mid_face')
    windows(162, 192, 82, 96, 5, 1, 8.5, w=0.55, h=0.8, out=0)
    slab(168, 214, 18, 34, 12.0, 13.2, 'ruin_mid_face')
    windows(172, 212, 20, 32, 6, 1, 11.9, w=0.6, h=0.7, out=0)
    slab(164, 220, 34, 37, 10.5, 13, 'ruin_mid_edge')
    for p in (176, 190, 203):
        slab(p, p + 1.6, -10, 18, 12.2, 12.8, 'ruin_mid_face')
    # the front on the right, propped
    slab(238, 330, 52, foot, -1, 9, 'ruin_mid_face')
    slab(246, 262, -80, 52, 1, 9, 'ruin_mid_face')
    slab(284, 330, 20, 52, 1, 9, 'ruin_mid_face')
    slab(236, 330, 66, 69, -2, -1, 'ruin_mid_edge')
    slab(236, 330, 112, 115, -2.4, -1, 'ruin_mid_edge')
    windows(240, 330, 74, 108, 11, 2, -1)
    slab(238, 262, 120, foot, -1.3, -1, 'win_out')
    for a in (38, -38):
        E.box((X(250), Y(-1.6), Z(136)), (34 * k, 0.4, 2.2 * k), 'ruin_mid_edge', rot=(0, a, 0), solid=False)
    if wide:                                                       # more of the same to either side, plainer
        for p, t, m in ((-60, 30, 'ruin_near_hulk'), (-20, 64, 'ruin_mid_face'), (330, 28, 'ruin_near_hulk'), (385, 56, 'ruin_mid_face')):
            slab(p, p + 55, t, foot, 2, 14, m)
            windows(p + 4, p + 50, t + 10, foot - 6, 7, 4, 2, out=0.3)
    if tall:                                                       # (gSEQ7_BACK shows them up to their tops)
        slab(14, 76, -112, 60, 4, 14, 'ruin_near_hulk')
        slab(76, 113, -104, 40, 3, 12, 'ruin_near_hulk')
        for p, q, r in ((-34, 14, -96), (-90, -34, -120), (-150, -90, -88), (330, 380, -104), (380, 440, -80)):       # more of them on either side
            slab(p, q, r, 152, 5, 15, 'ruin_near_hulk')
            slab(p + 8, p + 16, r - 14, r, 6, 10, 'ruin_near_hulk')
            windows(p + 4, q - 4, r + 14, r + 70, 5, 4, 5, out=0.3)
        slab(98, 126, -118, -70, -1, 9, 'ruin_near_hulk')
        windows(80, 112, -90, 30, 4, 8, 3, out=0.2)
        for p, w, r in ((20, 9, -128), (34, 5, -140), (52, 12, -121), (88, 6, -124), (104, 9, -131), (176, 8, -104), (206, 14, -99)):
            slab(p, p + w, r, -88, 6, 12, 'ruin_near_hulk')
        slab(28, 40, -20, 126, -2.5, 0, 'ruin_near_hulk')              # a dead chimney running down the front
        slab(20, 60, 104, 122, -2.0, 0, 'ruin_near_hulk')
        slab(236, 330, -84, 52, 2, 12, 'ruin_near_hulk')
        slab(236, 330, -22, 20, 1, 9, 'ruin_mid_face')
        windows(240, 326, -78, -30, 9, 3, 2, out=0.3)
        windows(240, 326, -16, 16, 9, 2, 1)
        slab(232, 334, -89, -86, 0, 12, 'ruin_mid_edge')
        for p in range(234, 334, 9):                                  # the railing on that roof, a tank
            slab(p, p + 0.8, -100, -88, 1, 1.4, 'ruin_near_hulk')
        slab(234, 334, -101, -100, 1, 1.4, 'ruin_near_hulk')
        slab(282, 300, -122, -88, 5, 9, 'ruin_near_hulk')
    # the kerb and the cars
    slab(-80, 420, foot - 1.5, foot, -9, -8.4, 'ruin_mid_edge')
    for px, d, up, tilt, turn in ((148, -5, 0, 0, 1), (166, -6, 0, 3, -1), (182, -5, 0, -2, 1), (196, -3.5, 2.6, 34, 1), (207, -3, 4.2, 30, 1), (217, -4, 1.0, 40, -1), (60, -6, 0, 0, 1), (28, -5, 0, 4, -1), (290, -5, 0, -3, 1)):
        wreck(E, X(px), Y(d), base + up, look * tilt, turn * look)


def wreck(E, x, y, z, tilt, turn):
    """A car as far as the eye makes it out: body, cabin, black windows, wheels."""
    a = math.radians(tilt)
    P = lambda u, v: (x + u * math.cos(a) + v * math.sin(a), z + v * math.cos(a) - u * math.sin(a))
    front = -1 if y < 0 else 1
    for u, v, w, h, dp, m in ((0, 0.75, 4.2, 0.65, 1.7, 'ruin_mid_car'), (0.25 * turn, 1.32, 2.2, 0.60, 1.5, 'ruin_mid_car'), (0.25 * turn, 1.32, 1.9, 0.40, 1.62, 'win_out'),
                              (1.3, 0.38, 0.66, 0.66, 1.8, 'win_out'), (-1.3, 0.38, 0.66, 0.66, 1.8, 'win_out')):
        X, Z = P(u, v)
        E.box((X, y, Z), (w, dp, h), m, rot=(0, tilt, 0), solid=False)


def spires(E, cx, y0, look, seed=8, n=46, span=150, rise=1.0):
    """What stands behind, row upon row, paler and paler: broken towers thin as thorns, gantries, a crane, slack wires."""
    rnd = random.Random(seed)
    tops = []
    for i in range(n):
        d = rnd.uniform(0, 110)
        m = 'ruin_far_a' if d < 35 else 'ruin_far_b' if d < 75 else 'ruin_far_c'
        x = cx + (i / (n - 1) - 0.5) * span * (1 + d / 150) + rnd.uniform(-3, 3)
        y = y0 + look * d
        h = rnd.uniform(36, 62) * (1 + d / 190) * rise
        w = rnd.uniform(3.0, 7.5)
        E.box((x, y, h * 0.36), (w * 1.7, w, h * 0.72), m, solid=False, rot=(0, rnd.uniform(-1, 1), 0))
        if i % 5 == 0:                                                # a thorn here and there, else stepped, broken blocks
            E.cyl((x, y, h * 0.70), (x + rnd.uniform(-1, 1), y, h), w * 0.62, m, r2=w * 0.12, segs=5, solid=False)
        else:
            E.box((x - w * rnd.uniform(-0.3, 0.3), y, h * 0.78), (w * 1.05, w * 0.8, h * 0.24), m, solid=False)
            E.box((x + w * rnd.uniform(-0.3, 0.3), y, h * 0.86), (w * 0.45, w * 0.5, h * 0.22), m, solid=False, rot=(0, rnd.uniform(-3, 3), 0))
            for q in (-0.7, 0.75):                                    # girders standing on it, a beam across
                E.box((x + w * q, y, h * 0.80), (0.45, 0.45, h * 0.26), m, solid=False, rot=(0, rnd.uniform(-4, 4), 0))
            E.box((x, y, h * rnd.uniform(0.84, 0.91)), (w * 1.6, 0.4, 0.45), m, solid=False, rot=(0, rnd.uniform(-5, 5), 0))
        for _ in range(rnd.randint(1, 3)):                        # stumps and masts beside it
            q = rnd.uniform(-1.2, 1.2) * w
            t = h * rnd.uniform(0.62, 0.95)
            E.box((x + q, y, t / 2), (rnd.uniform(0.5, 1.8), 1.5, t), m, solid=False, rot=(0, rnd.uniform(-2, 2), 0))
        if rnd.random() < 0.5:
            z = h * rnd.uniform(0.6, 0.85)
            E.box((x + rnd.uniform(-4, 4), y - look, z), (rnd.uniform(8, 18), 0.8, 0.7), m, solid=False, rot=(0, rnd.uniform(-7, 7), 0))
        tops.append((x, y, h * 0.9, m))
    for (x0, a, z0, m), (x1, b, z1, _) in zip(tops, tops[1:]):
        if abs(a - b) < 60 and rnd.random() < 0.6:
            pts = [(x0 + (x1 - x0) * q, a + (b - a) * q, z0 + (z1 - z0) * q - 5 * 4 * q * (1 - q)) for q in (0, .2, .4, .6, .8, 1)]
            for p, q in zip(pts, pts[1:]):
                E.cyl(p, q, 0.10, m, segs=4, solid=False)
