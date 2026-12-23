"""Stinky's shrine (data/levels/shrine, 640 x 240 px), after the painted room (01_12).

The glowing green doorway on the left, the altar of rough planks crowded with
candles, the bunch of skulls and the plucked bird hanging over it, shuttered
windows, the old blue sofa, the sign on the floor; to the right the house has
fallen in and the floor climbs over the rubble into the magenta night.
"""
import math
import random

from core3d import masonry as B
from core3d import surface as U
from core3d.rig import V
from stages.common import slab
from stages.kit import cityscape, materials

CRIMSON = dict(layers=['#5c0c34', '#6c1038', '#7c143c', '#841a40', '#701438'], edge='#c8385c', strength=1.0)
LOOK = dict(sky='#6c1038', clouds=CRIMSON, fog='#5a1030', fogDensity=0.016, ambient='#8a4a6a', ground='#34141c', ambientIntensity=0.42,
            moon='#ff80b0', moonIntensity=0.9, moonDir=[-0.6, -0.7, -0.7], rim='#ffb060', rimIntensity=1.8, exposure=1.3,
            bloom=0.6, bloomThreshold=0.6)
PREVIEW = [(60, 190), (230, 203), (420, 200), (580, 160)]
PROBE = (6.0, -1.0, -3.2)

BACK = 3.2


def build(E, L):
    materials(E)
    E.mat('wall', tile=4.5, **U.stucco('s_shrine_wall', tile=4.5, base='#84402a', light='#a85e36', stain='#642e20', seed=101, bare=0.35, under=('#5c3424', '#4a2820', '#6e4028')))
    E.mat('floor', tile=2.2, **U.wood('s_shrine_floor', tile=2.2, base='#7c4a68', dark='#2c1428', seed=102, n=9, vertical=False))
    E.mat('old_wood', tile=1.4, **U.wood('s_old_wood', tile=1.4, base='#70421f', dark='#231009', seed=103, n=4, vertical=False))
    E.mat('sofa', tile=0.8, **U.fabric('s_sofa', tile=0.8, base='#4c5498', dark='#16163a', seed=104))
    E.mat('wax', color='#f2dcae', roughness=0.45)
    E.mat('candle_flame', color='#ffd060', emission='#ffb030', strength=8.0, unlit=True)
    E.mat('skull', color='#d8ccb0', roughness=0.6)
    E.mat('bird', color='#b08a70', roughness=0.7)
    E.mat('toxic', color='#40ff70', emission='#1cb83c', strength=0.55, unlit=True)
    E.mat('ooze', tile=2.0, **U.slime('s_ooze', tile=2.0, base='#1c9a48', light='#90ffa0', dark='#084020', seed=105))
    E.mat('sigil', color='#ff2848', emission='#e01030', strength=1.5, unlit=True)
    E.mat('jar', color='#6a8a4a', roughness=0.15)
    E.mat('jar_red', color='#8a2030', roughness=0.15)
    E.mat('doll', tile=0.3, **U.fabric('s_doll', tile=0.3, base='#7a6a9a', seed=106))
    E.mat('night_window', color='#8c1c48', emission='#8c1c48', strength=0.5, unlit=True)
    E.mat('city_roof', color='#3c0c28', roughness=0.9)
    rnd = random.Random(3)
    X, Z = L.X, L.Z
    gx = lambda x: Z(L.ground_y(min(639, max(0, x * 40))))
    fz = Z(205)
    on = lambda x, y, up=0.007: V(x, y, gx(x) + up)                                       # on the floor
    top = 0.25

    for ch in L.chains():
        for s in ch:                                                                    # boards inside, rubble where the house has fallen in
            slab(E, L, [s], 'floor' if s['x'] + s['dx'] / 2 < 410 else 'debris', front=-3.4, back=BACK, bottom=262)
    E.box_mm((X(-160), -3.4, Z(262)), (0.01, BACK, gx(0)), 'floor', solid=False)

    # --- the back wall, broken off to the right, with two shuttered windows
    wins = [(X(212), Z(150), 0.7, 1.7), (X(296), Z(140), 0.72, 1.75)]
    shape = B.cut(B.broken_top(top + 1.2, 7, 0.5, right=X(418), drop=1.0), B.rect(X(14), X(72), fz - 1, Z(84)), *[B.rect(p - w / 2, p + w / 2, q, q + h) for p, q, w, h in wins])
    B.wall(E, shape, X(-160), X(430), Z(262), top, BACK, 0.45, 'wall', edge='masonry', seed=7, stones=('masonry', lambda p, q: p > X(330)))
    for w in wins:
        B.window(E, *w, BACK, rnd, frame=None, glow='night_window', depth=0.4, sill=False)
        x0, x1 = w[0] - w[2] / 2, w[0] + w[2] / 2
        for (a, b) in (((x0 - 0.06, w[1] - 0.1), (x0 - 0.06, w[1] + w[3] + 0.1)), ((x1 + 0.06, w[1] - 0.1), (x1 + 0.06, w[1] + w[3] + 0.1)), ((x0 - 0.16, w[1]), (x1 + 0.16, w[1])), ((x0 - 0.16, w[1] + w[3]), (x1 + 0.16, w[1] + w[3]))):
            B.beam(E, (a[0], BACK - 0.05, a[1]), (b[0], BACK - 0.05, b[1]), 0.13, 'old_wood')
        for k in range(8):                                                              # slats, some gone
            if rnd.random() < 0.8:
                E.box((w[0], BACK - 0.02, w[1] + w[3] * (k + 0.5) / 8), (w[2] * 0.98, 0.04, 0.13), 'old_wood', rot=(35, rnd.uniform(-5, 5), 0), solid=False, tile=1.0)
    # mouldings of the old room
    B.mould(E, [(X(404), Z(58)), (X(76), Z(58))], B.BAND, BACK, 'dressed')
    for k in range(14):
        B.beam(E, (X(80) + k * 0.6, BACK - 0.06, fz + 0.11), (X(80) + k * 0.6 + 0.58, BACK - 0.06, fz + 0.1 + rnd.uniform(-0.01, 0.02)), 0.2, 'old_wood')

    # --- the green doorway: a frame of beams, ooze hanging in it, light pouring over the floor
    x0, x1 = X(14), X(72)
    E.box_mm((x0 - 0.2, BACK + 0.7, fz - 0.2), (x1 + 0.2, BACK + 0.8, Z(70)), 'toxic', solid=False)
    for (a, b, s) in (((x0 - 0.05, fz - 0.1), (x0 - 0.12, Z(76)), 0.24), ((x1 + 0.05, fz - 0.1), (x1 + 0.12, Z(76)), 0.24), ((x0 - 0.35, Z(80)), (x1 + 0.35, Z(78)), 0.28)):
        B.beam(E, (a[0], BACK - 0.06, a[1]), (b[0], BACK - 0.06, b[1]), s, 'old_wood')
    for k in range(12):
        x = x0 + (x1 - x0) * (k + 0.5) / 12
        ln = rnd.uniform(0.25, 0.9) * (1.5 if k in (0, 11) else 1)
        B.tube(E, [V(x, BACK + 0.2, Z(82)), V(x + rnd.uniform(-0.03, 0.03), BACK + 0.18, Z(82) - ln * 0.6), V(x, BACK + 0.2, Z(82) - ln)], 0.075, 'ooze', segs=7, r2=0.018)
        E.sphere((x, BACK + 0.2, Z(82) - ln), 0.035, 'ooze', segs=(8, 6))
    B._emit(E, [[on(x0 + 0.05, BACK + 0.4), on(x1 - 0.05, BACK + 0.4), on(X(96), BACK - 1.0), on(X(88), 1.1), on(X(40), 0.95), on(X(20), BACK - 0.9)][::-1]], 'ooze')
    B._emit(E, [[on(x0 + 0.05, BACK + 0.4), on(x1 - 0.05, BACK + 0.4), on(X(96), BACK - 1.0), on(X(88), 1.1), on(X(40), 0.95), on(X(20), BACK - 0.9)]], 'ooze')
    E.light((X(44), BACK - 0.7, Z(140)), '#40ff60', 2.2, 7.5, flicker=0.06)
    E.box_mm((X(-165), -3.4, Z(262)), (X(-150), BACK, top), 'wall', solid=False)

    # --- the ceiling: beams and what is left of the boards
    for k, px in enumerate(range(-140, 430, 62)):
        B.beam(E, (X(px), -3.2, top - 0.08), (X(px) + rnd.uniform(-0.15, 0.15), BACK + 0.2, top - 0.08), 0.32, 'beam')
    for k in range(46):
        x = X(-150) + k * 0.31
        if x > X(250) and rnd.random() < (x - X(250)) / 5.5:
            continue
        y0 = -3.4 if rnd.random() < 0.75 else rnd.uniform(-2.5, 0)
        E.box((x, (y0 + BACK) / 2, top + 0.14), (0.29, BACK - y0, 0.05), 'old_wood', rot=(0, rnd.uniform(-4, 4), 0), solid=False, tile=1.4)
    for _ in range(26):                                                                 # splinters hanging down
        px = rnd.uniform(-100, 400)
        y = rnd.uniform(-1.5, BACK - 0.4)
        B.tube(E, [V(X(px), y, top + 0.1), V(X(px) + rnd.uniform(-0.1, 0.1), y, top - rnd.uniform(0.3, 0.75))], 0.07, 'beam', segs=4, r2=0.008)
    for (a, b) in ((250, 360), (330, 420), (90, 150)):
        B.cable(E, (X(a), 1.2, top - 0.2), (X(b), 2.0, top - 0.25), 0.5, 0.015)

    # --- the altar and its candles
    tx, ty = X(183), 2.15
    for (dx, dz, w, d) in ((0, 0.92, 2.5, 1.15), ):
        for k in range(5):
            E.box((tx + dx + rnd.uniform(-0.05, 0.05), ty - d / 2 + d * (k + 0.5) / 5, fz + dz), (w, d / 5 * 0.95, 0.08), 'old_wood', rot=(rnd.uniform(-2, 2), 0, rnd.uniform(-1.5, 1.5)), solid=False)
    for k in range(6):
        E.box((tx + rnd.uniform(-0.04, 0.04), ty - 0.55, fz + 0.1 + 0.145 * k), (2.3 + rnd.uniform(-0.1, 0.1), 0.06, 0.135), 'old_wood', rot=(0, rnd.uniform(-2.5, 2.5), 0), solid=False)
    for dx in (-1.1, 0, 1.1):
        B.beam(E, (tx + dx, ty - 0.6, fz), (tx + dx + rnd.uniform(-0.04, 0.04), ty - 0.6, fz + 0.9), 0.13, 'old_wood')
    steps = ((1.12, 0.5, 0.96, 17), (0.95, 0.12, 1.16, 13), (0.72, -0.12, 1.44, 10), (0.42, -0.3, 1.74, 6))
    for (w, dy, z, n) in steps:
        if z > 1:
            E.box((tx, ty + 0.12 - dy * 0.6, fz + z - 0.04), (w * 2, 0.3, 0.07), 'old_wood', solid=False)
            for s in (-1, 1):
                E.box((tx + s * w * 0.9, ty + 0.12 - dy * 0.6, fz + z - 0.16), (0.07, 0.26, 0.2), 'old_wood', solid=False)
        for k in range(n):
            candle(E, tx - w + 2 * w * (k + 0.5) / n + rnd.uniform(-0.03, 0.03), ty + 0.12 - dy * 0.6 + rnd.uniform(-0.08, 0.08), fz + z, rnd.uniform(0.10, 0.27), rnd.uniform(0.022, 0.036), rnd)
    E.light((tx, ty - 1.0, fz + 1.9), '#ffa840', 2.9, 8.5, flicker=0.22)
    doll(E, V(tx - 1.5, ty - 0.35, fz), rnd)
    # the stool
    sx, sy = X(250), 2.0
    E.cyl((sx, sy, fz + 0.82), (sx, sy, fz + 0.9), 0.42, 'old_wood', segs=14, solid=False, uv='box')
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        B.beam(E, (sx + math.cos(a) * 0.42, sy + math.sin(a) * 0.34, fz), (sx + math.cos(a) * 0.26, sy + math.sin(a) * 0.24, fz + 0.84), 0.085, 'old_wood')
    B.beam(E, (sx - 0.33, sy - 0.24, fz + 0.35), (sx + 0.33, sy - 0.24, fz + 0.33), 0.06, 'old_wood')
    for k in range(9):
        a = k * 2.4
        r = 0.34 * math.sqrt(k / 9)
        candle(E, sx + math.cos(a) * r, sy + math.sin(a) * r * 0.8, fz + 0.9, rnd.uniform(0.12, 0.4), rnd.uniform(0.024, 0.04), rnd)
    E.light((sx + 0.1, sy - 0.8, fz + 1.7), '#ffa840', 1.6, 6.0, flicker=0.3)

    # --- the bunch of skulls, the bird, herbs
    c = V(X(246), BACK - 0.45, Z(74))
    B.cable(E, (c.x, c.y, top), (c.x, c.y, c.z + 0.6), 0.0, 0.02)
    for k in range(15):
        a = k * 2.39996
        zz = 0.62 - 1.35 * (k + 0.5) / 15
        r = 0.34 * math.sqrt(max(0.05, 1 - (zz / 0.8) ** 2))
        ang = -math.pi / 2 + math.remainder(a, math.tau) * 0.42
        skull(E, c + V(math.cos(ang) * r, math.sin(ang) * r * 0.7, zz), 0.135 * rnd.uniform(0.9, 1.1), math.degrees(ang) + 90 + rnd.uniform(-20, 20), rnd)
    b = V(X(350), BACK - 0.35, Z(78))
    B.cable(E, (b.x, b.y, top), (b.x, b.y, b.z + 0.5), 0.0, 0.014)
    E.sphere(b, (0.14, 0.12, 0.26), 'bird', segs=(12, 8), rot=(0, 12, 0))
    E.sphere(b + V(0.02, -0.02, 0.22), (0.1, 0.09, 0.13), 'bird', segs=(10, 6))
    for s in (-1, 1):
        B.tube(E, [b + V(s * 0.05, 0, 0.3), b + V(s * 0.09, 0, 0.5)], 0.02, 'bird', segs=5)
        B.tube(E, [b + V(s * 0.12, 0, 0.1), b + V(s * 0.3, -0.03, 0.05), b + V(s * 0.36, -0.03, -0.2)], 0.035, 'bird', segs=6, r2=0.012)
    B.tube(E, [b - V(0, 0, 0.22), b + V(0.06, -0.06, -0.42), b + V(0.0, -0.1, -0.5)], 0.035, 'bird', segs=6, r2=0.025)
    E.sphere(b + V(0.0, -0.11, -0.54), 0.05, 'bird', segs=(8, 6))
    for (px, n) in ((120, 5), (140, 4), (380, 4)):                                      # herbs tied under the beams
        for k in range(n):
            B.tube(E, [V(X(px) + k * 0.05, 1.6, top - 0.25), V(X(px) + (k - n / 2) * 0.1, 1.6 + rnd.uniform(-0.1, 0.1), top - rnd.uniform(0.6, 0.95))], 0.012, 'ooze', segs=4, r2=0.03)

    # --- shelf with jars by the door
    for k in range(2):
        z = Z(150) + k * 0.62
        E.box((X(112), BACK - 0.16, z), (1.5, 0.32, 0.05), 'old_wood', rot=(0, rnd.uniform(-3, 3), 0), solid=False)
        for j in range(6):
            x = X(112) - 0.6 + j * 0.24
            h = rnd.uniform(0.14, 0.3)
            m = rnd.choice(('jar', 'jar_red', 'jar', 'wax'))
            E.cyl((x, BACK - 0.17, z + 0.03), (x, BACK - 0.17, z + 0.03 + h), 0.065, m, segs=10, solid=False, uv='box')
            E.cyl((x, BACK - 0.17, z + 0.03 + h), (x, BACK - 0.17, z + 0.07 + h), 0.045, 'old_wood', segs=8, solid=False, uv='box')
    sofa(E, V(X(352), 2.3, max(gx(X(330)), gx(X(370)))), rnd)

    # --- the sign on the floor, glowing faintly between candles
    cx, cy, R = X(205), -0.15, 2.5
    ring = lambda r, w: B._emit(E, [[on(cx + math.cos(a) * (r - w), cy + math.sin(a) * (r - w) * 0.8), on(cx + math.cos(a) * (r + w), cy + math.sin(a) * (r + w) * 0.8),
                                     on(cx + math.cos(b) * (r + w), cy + math.sin(b) * (r + w) * 0.8), on(cx + math.cos(b) * (r - w), cy + math.sin(b) * (r - w) * 0.8)] for a, b in ((math.tau * k / 64, math.tau * (k + 1) / 64) for k in range(64)) if rnd.random() < 0.93], 'sigil')
    ring(R, 0.022)
    ring(R * 1.13, 0.014)
    P = [on(cx + math.cos(math.pi / 2 + math.tau * k / 5) * R, cy + math.sin(math.pi / 2 + math.tau * k / 5) * R * 0.8) for k in range(5)]
    for k in range(5):
        a, b = P[k], P[(k + 2) % 5]
        d = (b - a).normalized()
        n = V(-d.y, d.x, 0) * 0.022
        for j in range(9):                                                              # painted by hand, worn
            if rnd.random() < 0.9:
                p, q = a.lerp(b, j / 9), a.lerp(b, (j + 0.97) / 9)
                B._emit(E, [[on(v.x, v.y) for v in (p - n, q - n, q + n, p + n)]], 'sigil')
    for k in range(10):
        a = math.tau * (k + 0.25) / 10
        x, y = cx + math.cos(a) * 2.95, cy + math.sin(a) * 2.35
        if abs(y) > 0.55:
            candle(E, x, y, gx(x), rnd.uniform(0.1, 0.2), 0.036, rnd)
    E.light((cx, cy - 0.5, fz + 0.7), '#ff5034', 1.1, 6.0, flicker=0.3)
    # a bowl, a cauldron lid, bones
    E.cyl((X(268), -2.1, fz), (X(268), -2.1, fz + 0.2), 0.2, 'steel', r2=0.3, segs=16, solid=False, uv='box')
    E.cyl((X(268), -2.1, fz + 0.2), (X(268), -2.1, fz + 0.205), 0.27, 'jar_red', segs=16, solid=False, uv='box')
    for (px, y) in ((275, 1.3), (110, -1.9), (330, -1.7)):
        skull(E, V(X(px), y, gx(X(px)) + 0.09), 0.13, rnd.uniform(-60, 60), rnd)

    # --- where the house has fallen in: stubs of wall, beams, rocks, the cliff
    for (a, b, h, sd) in ((396, 446, -2.0, 21), (452, 500, -1.5, 22), (506, 548, -3.1, 23)):
        B.wall(E, B.broken_top(h, sd, 0.5, left=X(a), right=X(b), drop=0.3), X(a) - 0.1, X(b) + 0.1, Z(230), h + 0.8, BACK - 0.1 + 0.2 * (sd % 2), 0.6, 'masonry_dark', seed=sd, stones=('rock_dark', lambda p, q: True))
    for (x, y, z0, x2, y2, z2, s) in ((400, 2.6, 205, 470, 3.0, 20, 0.24), (420, 2.2, 206, 405, 2.8, 66, 0.2), (440, 2.9, 204, 530, 2.6, 88, 0.2), (495, 2.5, 190, 468, 3.2, 70, 0.22), (560, 2.2, 168, 600, 3.6, 108, 0.2), (428, 1.9, 207, 448, 2.4, 128, 0.16)):
        B.beam(E, (X(x), y, Z(z0)), (X(x2), y2, Z(z2)), s, 'old_wood', roll=rnd.uniform(-0.3, 0.3))
    lane = lambda x, y: 0.0 if abs(y) < 0.7 else min(1.0, (abs(y) - 0.7) / 0.6)
    for (px, y, rx, ry, h, n) in ((470, 2.6, 2.2, 1.3, 1.1, 34), (560, 2.8, 2.2, 1.4, 1.2, 34), (520, -2.5, 2.6, 1.3, 0.6, 36), (620, -2.6, 2.0, 1.4, 0.6, 26), (640, 2.8, 2.0, 1.4, 0.8, 20)):
        B.heap(E, (X(px), y, 0), rx, ry, h, 'debris', rnd, stones='rock', n=n, ground=gx, clear=lane)
    for px in (410, 455, 500, 545, 590, 630):
        B.boulders(E, (X(px), 2.3, 0), (0.8, 0.8), 5, (0.35, 1.0), 'rock', rnd, ground=gx, keep=lambda p, q: q > 1.25)
        B.boulders(E, (X(px), -2.4, 0), (0.8, 0.7), 4, (0.2, 0.6), 'rock', rnd, ground=gx, keep=lambda p, q: q < -1.2)
    B.planks(E, (X(575), -1.9, 0), 5, rnd, mat='old_wood', ground=lambda x: gx(x) + 0.1)
    B.planks(E, (X(590), 1.9, 0), 5, rnd, mat='old_wood', ground=lambda x: gx(x) + 0.15)
    # outside: the ground goes on, the dark city under the red sky
    E.box_mm((X(639), -3.4, Z(262)), (X(1500), 14, Z(141)), 'debris', solid=False)
    E.box_mm((X(380), BACK + 0.5, Z(262)), (X(1500), 60, Z(215)), 'debris', solid=False, tile=5.0)
    for k in range(5):
        B.heap(E, (X(430 + k * 110), rnd.uniform(6, 9), Z(215)), 3.5, 2.5, rnd.uniform(1.0, 2.2), 'debris', rnd, stones='rock_dark', n=14)
    cityscape(E, X(250), X(3200), Z(225), seed=8, rows=((26, 36, 2, 5), (44, 58, 5, 10), (70, 96, 10, 22)), gap=0.3)
    E.marker('start', L.P(40, 190))


def candle(E, x, y, z, h, r, rnd):
    E.smooth('wax')
    segs = 8
    prof = [(r * 1.7, 0.0), (r * 1.35, 0.012), (r * 1.06, 0.03), (r, h * 0.6), (r * 1.04, h - 0.012), (r * 0.9, h), (r * 0.55, h - 0.008)]
    rows = [[V(x + math.cos(math.tau * k / segs) * q, y + math.sin(math.tau * k / segs) * q, z + zz + (0.012 * math.sin(k * 2.1 + x * 9) if 3 < j < 6 else 0)) for k in range(segs)] for j, (q, zz) in enumerate(prof)]
    B._emit(E, [[A[k], A[(k + 1) % segs], C[(k + 1) % segs], C[k]] for A, C in zip(rows, rows[1:]) for k in range(segs)] + [rows[-1]], 'wax', smooth=True)
    for k in range(2):                                                                  # drips
        a = rnd.uniform(0, math.tau)
        ln = min(h * 0.7, rnd.uniform(0.03, 0.1))
        E.sphere((x + math.cos(a) * r, y + math.sin(a) * r, z + h - ln * 0.5), (r * 0.3, r * 0.3, ln * 0.55), 'wax', segs=(5, 4))
    f = rnd.uniform(0.85, 1.2)
    q = [(0.0, 0.0), (0.013, 0.014), (0.015, 0.03), (0.009, 0.055), (0.0, 0.085)]
    rows = [[V(x + math.cos(math.tau * k / 6) * a * f, y + math.sin(math.tau * k / 6) * a * f, z + h + 0.006 + b * f) for k in range(6)] for a, b in q]
    B._emit(E, [[A[k], A[(k + 1) % 6], C[(k + 1) % 6], C[k]] for A, C in zip(rows, rows[1:]) for k in range(6)], 'candle_flame')


def skull(E, c, r, yaw, rnd):
    from mathutils import Matrix
    R = Matrix.Rotation(math.radians(yaw), 3, 'Z')
    P = lambda x, y, z: c + R @ (V(x, y, z) * r)
    E.smooth('skull')
    E.sphere(P(0, 0.12, 0.2), (r * 0.78, r * 0.92, r * 0.78), 'skull', segs=(12, 8), rot=(0, 0, yaw))
    E.sphere(P(0, -0.38, -0.32), (r * 0.5, r * 0.45, r * 0.42), 'skull', segs=(10, 6), rot=(0, 0, yaw))
    for s in (-1, 1):
        E.sphere(P(s * 0.30, -0.66, 0.08), (r * 0.2, r * 0.16, r * 0.2), 'void', segs=(8, 6), rot=(0, 0, yaw))
        E.sphere(P(s * 0.5, -0.42, -0.12), (r * 0.2, r * 0.26, r * 0.12), 'skull', segs=(6, 4), rot=(0, 0, yaw))
    E.sphere(P(0, -0.78, -0.16), (r * 0.08, r * 0.08, r * 0.13), 'void', segs=(6, 4), rot=(0, 0, yaw))
    for k in range(5):
        E.box(P((k - 2) * 0.13, -0.79, -0.52), (r * 0.10, r * 0.08, r * 0.17), 'skull', rot=(0, 0, yaw), solid=False)


def doll(E, c, rnd):
    """The patchwork rabbit sitting against the altar"""
    E.smooth('doll')
    E.sphere(c + V(0, 0, 0.24), (0.2, 0.17, 0.25), 'doll', segs=(12, 8))
    E.sphere(c + V(0.03, -0.04, 0.6), (0.16, 0.15, 0.16), 'doll', segs=(12, 8))
    for s in (-1, 1):
        B.tube(E, [c + V(s * 0.07, 0, 0.72), c + V(s * 0.12, 0.02, 0.92), c + V(s * 0.2, -0.02, 1.04 - 0.1 * s)], 0.045, 'doll', segs=7, r2=0.03)
        B.tube(E, [c + V(s * 0.16, -0.02, 0.36), c + V(s * 0.28, -0.14, 0.2), c + V(s * 0.24, -0.26, 0.08)], 0.05, 'doll', segs=7)
        B.tube(E, [c + V(s * 0.1, -0.1, 0.1), c + V(s * 0.14, -0.32, 0.08), c + V(s * 0.16, -0.46, 0.1)], 0.065, 'doll', segs=7)
        E.sphere(c + V(0.03 + s * 0.06, -0.18, 0.63), 0.026, 'void', segs=(6, 4))


def sofa(E, c, rnd):
    """The old blue sofa, swollen cushions, one side sunk"""
    E.smooth('sofa')

    def pad(p, s, n=3.2, rot=0.0):
        rows = []
        for j in range(9):
            t = -math.pi / 2 + math.pi * j / 8
            r = []
            for k in range(16):
                a = math.tau * k / 16
                f = lambda v: math.copysign(abs(v) ** (2 / n), v)
                q = V(f(math.cos(t)) * f(math.cos(a)) * s[0], f(math.cos(t)) * f(math.sin(a)) * s[1], f(math.sin(t)) * s[2])
                q.x, q.z = q.x * math.cos(rot) + q.z * math.sin(rot), q.z * math.cos(rot) - q.x * math.sin(rot)
                r.append(c + V(*p) + q)
            rows.append(r)
        B._emit(E, [[A[k], A[(k + 1) % 16], C[(k + 1) % 16], C[k]] for A, C in zip(rows, rows[1:]) for k in range(16)], 'sofa', smooth=True)
    pad((0, 0.05, 0.22), (1.3, 0.48, 0.2), 6)
    for s in (-1, 1):
        pad((s * 0.58, -0.08, 0.48), (0.6, 0.48, 0.16), 3.4, s * 0.02)
        pad((s * 0.62, 0.34, 0.86), (0.64, 0.2, 0.42 if s < 0 else 0.36), 2.7)
        pad((s * 1.3, 0.0, 0.42), (0.2, 0.52, 0.34), 3.4)
        pad((s * 1.32, -0.02, 0.72), (0.24, 0.5, 0.17), 2.3)
        for d in (-0.3, 0.35):
            E.cyl(c + V(s * 1.2, d, 0), c + V(s * 1.2, d, 0.08), 0.05, 'old_wood', segs=8, solid=False, uv='box')
        for k in range(3):
            E.sphere(c + V(s * 0.62 + (k - 1) * 0.34, 0.145, 0.95), 0.022, 'void', segs=(6, 4))
