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


# Counted on gSEQ7_BACK, where no fog lies before them. In the alley the fog of the shot makes them paler (gSEQ9_LAYER1).
PALETTE = dict(face=('#131f43', '#00173b', '#17254b'), hulk=('#0f002f', '#0c0028', '#130636'), edge='#1f2747', win='#0f002f', car='#1f2b52', pale='#2f3b68', shade='#002347', street=('#1f2747', '#002347', '#232d50'),
               far=('#131f43', '#1f2747', '#2b3763'))


def materials(E, pal=PALETTE):
    def p(name, c, **kw):
        T.painted(E, name, paint(c[0]), dark=paint(c[1]), light=paint(c[2]), posterize=3, unlit=True, **kw)
    p('ruin_mid_face', pal['face'], tile=14, scale=4, seed=31, amount=0.7, streaks=0.4)
    p('ruin_near_hulk', pal['hulk'], tile=20, scale=3, seed=33, amount=0.5, streaks=0.3)
    p('ruin_mid_street', pal['street'], tile=18, scale=5, seed=35, amount=0.7)
    for name, c in (('ruin_mid_edge', pal['edge']), ('win_out', pal['win']), ('ruin_mid_car', pal['car']), ('ruin_mid_pale', pal['pale']), ('ruin_mid_shade', pal['shade']), ('ruin_far_a', pal['far'][0]), ('ruin_far_b', pal['far'][1]), ('ruin_far_c', pal['far'][2])):
        T.flat(E, name, paint(c), unlit=True)


def city(E, cx, y0, look, k=0.2145, base=0.0, seed=4):
    """The row of ruins facing the camera: ``look`` +1 when it looks along +y, -1 along -y; ``k`` metres to a pixel."""
    from mathutils import Matrix
    rnd = random.Random(seed)
    X = lambda px: cx + look * (px - 160) * k
    kz = k * 1.1                                                  # (gSEQ7_BACK draws them a fifth taller than gSEQ9_LAYER1: between the two)
    Z = lambda row: base + (142 - row) * kz + 1.0
    Y = lambda d: y0 + look * d                                   # d metres farther off

    count = [0]

    def slab(p0, p1, r0, r1, d0, d1, mat):
        a, b = sorted((X(p0), X(p1)))
        c, d = sorted((Y(d0), Y(d1)))
        lo, hi = sorted((Z(r0), Z(r1)))
        if b - a > 1.0:                                           # (no two walls in one plane, or they flicker through one another)
            q = count[0] * 0.618034 % 1                           # (spread evenly, never twice the same)
            count[0] += 1
            a, b, hi, lo = a + 0.45 * q, b - 0.45 * q, hi - 0.45 * q, lo - 0.3 * q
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
    slab(112, 116.5, -71, 62, -1.4, 0, 'ruin_mid_edge')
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
    # more of the same to either side, plainer
    for p, t, d, m in ((-60, 30, 3.4, 'ruin_near_hulk'), (-20, 64, 1.8, 'ruin_mid_face'), (330, 28, 2.0, 'ruin_near_hulk'), (385, 56, 3.4, 'ruin_mid_face')):   # (each at its own depth: two fronts in one plane flicker)
        slab(p, p + 55, t, foot, d, 14 + d, m)
        windows(p + 4, p + 50, t + 10, foot - 6, 7, 4, d, out=0.3)
    # (gSEQ7_BACK shows them up to their tops)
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
    # (gSEQ9_LAYER1, at the foot of the hulk: an estate car whole, a saloon's tail behind it, and behind them a big one thrown nose to the
    # ground, its tail in the air, its bumper hanging loose beside it. gSEQ7_BACK, at the foot of the tenement: more of them, and scrap)
    for px, d, up, tilt, turn, kind, harm, wheels, size in (
            (179, -6.6, 0.0, 0, 1, 'estate', ('nodoor',), (1, 1), 2.15),
            (156, -1.6, 0.1, -3, -1, 'saloon', ('crushed', 'boot'), (0, 1), 1.95),
            (211, -1.4, 2.75, 33, 1, 'round', ('bonnet',), (1, 0), 2.35),
            (238, -7.4, 2.7, 176, 1, 'hatch', ('burnt',), (1, 1), 1.75),
            (196, 4.2, 0.0, 2, -1, 'van', ('burnt', 'nose'), (0, 0), 2.1),
            (64, -6.2, 0.0, 0, -1, 'estate', ('nose',), (1, 1), 1.75),
            (42, -6.4, 0.1, 4, 1, 'round', ('nodoor',), (0, 1), 1.75),
            (88, -5.6, 0.0, -2, 1, 'pickup', ('crushed',), (1, 0), 1.7),
            (291, -6.4, 0.0, -3, 1, 'saloon', ('bonnet', 'crushed'), (0, 1), 1.7),
            (314, -5.6, 2.1, -28, 1, 'hatch', ('nodoor',), (1, 1), 1.6)):
        wreck(E, X(px), Y(d), base + up, look * tilt, turn * look, kind, wheels, size, harm, look)
    for px, d, half, rise in ((170, -8.6, 17, 3.2), (222, -8.8, 15, 4.0), (92, -8.7, 20, 3.4), (46, -8.6, 13, 2.4), (300, -8.7, 18, 3.0)):          # rubble in mounds at their feet
        q = [(X(px) + (-half + half * 2 * i / 12) * k, base + rise * k * (math.sin(math.pi * i / 12) ** 0.8) * rnd.uniform(0.75, 1.1) - 0.05) for i in range(13)]
        E.prism(q[::-1], -0.4, 0.4, 'ruin_mid_shade' if half > 14 else 'ruin_mid_edge', M=Matrix.Translation((0, Y(d), 0)) @ Matrix.Rotation(math.pi / 2, 4, 'X'), solid=False)
    for px, row, a, n in ((186, 137.5, 32, 11), (118, 150, 8, 9), (133, 151, -14, 8), (246, 150.5, 12, 9), (74, 146, -24, 10)):     # bumpers and sills off them
        E.box((X(px), Y(-4.0), Z(row)), (n * k, 0.3, 1.5 * k), 'ruin_mid_car', rot=(0, look * a, 0), solid=False)


# The cars, from the side: the outline from the tail over the roof to the nose (metres), the windows, where the wheels sit
KINDS = {
    'saloon': dict(top=[(-2.20, 0.44), (-2.24, 0.78), (-2.05, 0.98), (-1.35, 1.04), (-0.80, 1.44), (-0.10, 1.53), (0.55, 1.42), (1.10, 1.05), (1.90, 0.94), (2.20, 0.74), (2.20, 0.44)],
                   panes=([(-1.12, 1.07), (-0.72, 1.36), (-0.20, 1.42), (-0.20, 1.05)], [(-0.08, 1.05), (-0.08, 1.43), (0.45, 1.35), (0.88, 1.06)]), wheels=(-1.38, 1.38), door=(-0.12, 0.80)),
    'estate': dict(top=[(-2.20, 0.44), (-2.26, 0.86), (-2.12, 1.10), (-1.80, 1.46), (-1.30, 1.55), (0.10, 1.54), (0.62, 1.40), (1.15, 1.04), (1.92, 0.94), (2.22, 0.74), (2.20, 0.44)],
                   panes=([(-1.96, 1.10), (-1.72, 1.40), (-1.12, 1.45), (-1.12, 1.08)], [(-1.00, 1.08), (-1.00, 1.45), (-0.24, 1.45), (-0.24, 1.06)], [(-0.12, 1.06), (-0.12, 1.45), (0.46, 1.36), (0.92, 1.06)]), wheels=(-1.40, 1.40), door=(-0.18, 0.80)),
    'round': dict(top=[(-2.10, 0.46), (-2.22, 0.74), (-2.02, 1.00), (-1.50, 1.18), (-1.00, 1.46), (-0.30, 1.60), (0.38, 1.48), (0.86, 1.14), (1.50, 1.10), (2.00, 0.94), (2.20, 0.70), (2.12, 0.46)],
                  panes=([(-1.28, 1.16), (-0.92, 1.36), (-0.36, 1.48), (-0.36, 1.12)], [(-0.24, 1.12), (-0.24, 1.49), (0.28, 1.40), (0.64, 1.14)]), wheels=(-1.34, 1.36), door=(-0.28, 0.66)),
    'hatch': dict(top=[(-1.62, 0.44), (-1.72, 0.80), (-1.60, 1.10), (-1.20, 1.48), (-0.50, 1.60), (0.22, 1.50), (0.80, 1.08), (1.42, 0.96), (1.68, 0.74), (1.64, 0.44)],
                  panes=([(-1.42, 1.12), (-1.10, 1.40), (-0.52, 1.48), (-0.52, 1.10)], [(-0.40, 1.10), (-0.40, 1.48), (0.12, 1.41), (0.56, 1.10)]), wheels=(-1.06, 1.06), door=(-0.44, 0.50)),
    'van': dict(top=[(-2.20, 0.44), (-2.26, 1.20), (-2.18, 1.92), (-1.80, 2.06), (0.60, 2.04), (1.20, 1.86), (1.66, 1.26), (2.10, 1.08), (2.22, 0.80), (2.20, 0.44)],
                panes=([(0.42, 1.24), (0.42, 1.80), (1.06, 1.74), (1.44, 1.24)], [(-1.80, 1.36), (-1.80, 1.78), (-1.10, 1.78), (-1.10, 1.36)]), wheels=(-1.36, 1.36), door=(0.34, 1.10)),
    'pickup': dict(top=[(-2.30, 0.50), (-2.32, 1.02), (-2.20, 1.06), (-0.62, 1.06), (-0.52, 1.50), (-0.10, 1.62), (0.42, 1.54), (0.86, 1.12), (1.80, 1.02), (2.20, 0.82), (2.20, 0.46)],
                   panes=([(-0.36, 1.12), (-0.36, 1.48), (0.32, 1.44), (0.64, 1.12)],), wheels=(-1.42, 1.42), door=(-0.40, 0.58)),
}


def wreck(E, x, y, z, tilt, turn, kind='saloon', wheels=(1, 1), size=1.0, harm=(), look=-1):
    """A dead car seen from the side (gSEQ9_LAYER1): a round outline with the arches cut out of it, the sill in the shade, the roof and the
    bonnet pale where the sky falls on them, dark windows. ``harm``, any of: 'crushed' (the roof stove in), 'nose' (the front crumpled),
    'nodoor', 'bonnet' (standing open), 'boot' (its lid up), 'burnt' (black, not a pane left)."""
    from mathutils import Matrix
    M = (Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(tilt), 4, 'Y') @ Matrix.Scale(size, 4)
         @ Matrix.Diagonal((turn, 1, 1, 1)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
    K = KINDS[kind]

    def bent(p):
        u, v = p
        if 'crushed' in harm and v > 1.04:                              # (deepest over the middle, a crease in it)
            v = 1.04 + (v - 1.04) * (0.62 - 0.34 * math.exp(-((u - 0.1) / 0.45) ** 2))
        if 'nose' in harm and u > 0.95:
            v += 0.09 * math.sin(u * 11)
            u = 0.95 + (u - 0.95) * 0.68
        return u, v

    def slab(pts, half, m, deep=0.10):                                   # (a plate on the side that faces us: right through the car, its own side would show)
        pts = [bent(p) for p in pts]
        E.prism(pts if turn > 0 else pts[::-1], *sorted((look * half, look * (half - deep))), m, M=M, solid=False)

    def curve(q, n=4):
        out = []
        for a in range(len(q) - 1):
            p0, p1, p2, p3 = q[max(a - 1, 0)], q[a], q[a + 1], q[min(a + 2, len(q) - 1)]
            for b in range(n):
                t = b / n
                out.append(tuple(0.5 * (2 * p1[c] + (p2[c] - p0[c]) * t + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * t * t + (3 * p1[c] - p0[c] - 3 * p2[c] + p3[c]) * t**3) for c in (0, 1)))
        return out + [q[-1]]
    top = curve(K['top'])
    paint_, light = ('ruin_mid_shade', 'ruin_mid_edge') if 'burnt' in harm else ('ruin_mid_car', 'ruin_mid_pale')
    under = []
    for c in reversed(K['wheels']):
        under += [(c + 0.46 * math.cos(math.pi * i / 8), 0.36 + 0.46 * math.sin(math.pi * i / 8)) for i in range(9)]
    slab(top + under, 0.80, paint_, 1.4)
    lit = [p for p in top if p[1] > 0.90]                               # the light along its top
    for a, b in zip(lit, lit[1:]):
        slab([a, b, (b[0], b[1] - 0.07), (a[0], a[1] - 0.07)], 0.90, light)
    a, b = K['wheels']
    slab([(a + 0.50, 0.62), (b - 0.50, 0.62), (b - 0.50, 0.37), (a + 0.50, 0.37)], 0.88, 'ruin_mid_shade')           # its sill in the shade
    for q in K['panes']:
        slab(q, 1.00, 'win_out')
    u0, u1 = K['door']
    if 'nodoor' in harm:
        slab([(u0, 0.50), (u0, 1.08), (u1, 1.08), (u1, 0.50)], 1.04, 'win_out')
        slab([(u0 + 0.12, 0.52), (u0 + 0.16, 0.98), (u0 + 0.30, 0.98), (u0 + 0.36, 0.70), (u0 + 0.70, 0.66), (u0 + 0.70, 0.52)], 1.14, 'ruin_mid_shade')     # the seat in it
    else:
        for u in (u0, u1):
            slab([(u, 0.50), (u, 1.03), (u + 0.035, 1.03), (u + 0.035, 0.50)], 0.96, 'win_out')
    if 'bonnet' in harm:
        slab([(0.98, 1.06), (1.62, 1.86), (1.72, 1.82), (1.12, 1.02)], 0.74, light)
    if 'boot' in harm:
        slab([(-1.42, 1.02), (-1.86, 1.62), (-1.76, 1.67), (-1.28, 1.05)], 0.74, light)
    ring = lambda u, r: [(u + r * math.cos(-math.tau * i / 16), 0.35 + r * math.sin(-math.tau * i / 16)) for i in range(16)]
    for u, on in zip(K['wheels'], wheels):
        slab(ring(u, 0.40), 0.70, 'win_out')
        if on and 'burnt' not in harm:
            slab(ring(u, 0.17), 1.02, light)
            slab(ring(u, 0.07), 1.12, 'win_out')
        elif on:
            slab(ring(u, 0.24), 1.02, 'ruin_mid_shade')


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
