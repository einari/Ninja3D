"""East City architecture: old plaster town houses, arched doorways, boarded
windows, terracotta roofs, ruins, fire barrels."""
from __future__ import annotations

import math
import random

from mathutils import Vector

from .env import Env
from .rig import V


def arch_outline(w, h, spring, segs=10):
    """Outline (x, z) of an arched opening: width w, total height h, arch starts at ``spring``."""
    pts = [(-w / 2, 0), (w / 2, 0), (w / 2, spring)]
    r = w / 2
    for i in range(1, segs):
        a = math.pi * i / segs
        pts.append((r * math.cos(a), spring + (h - spring) * math.sin(a)))
    pts.append((-w / 2, spring))
    return pts


def facade(E: Env, x0, x1, y, height, wall='plaster', trim='stone', roof='roof', door=None, windows=(),
           floors=2, ruined=False, seed=1, depth=6.0, frame='wood', board='planks', glass='window_dark', side_walls=True):
    """A town house whose street face runs along X at ``y`` (street on the -Y side).

    door: (x, width, height, kind) kind in {'arch', 'square'}; windows: list of (x, z, w, h, boarded)."""
    rnd = random.Random(seed)
    t = 0.35
    holes = []
    if door:
        dx, dw, dh, kind = door
        holes.append((dx - dw / 2, dx + dw / 2, 0, dh))
    for (wx, wz, ww, wh, _) in windows:
        holes.append((wx - ww / 2, wx + ww / 2, wz, wz + wh))
    top = height
    if ruined:
        # jagged broken top: split the wall into columns of random height
        n = max(3, int((x1 - x0) / 1.1))
        xs = [x0 + (x1 - x0) * i / n for i in range(n + 1)]
        E.wall_with_openings(x0, x1, y + t / 2, 0, height * 0.55, wall, holes=[h for h in holes if h[3] <= height * 0.55],
                             thickness=t)
        for i in range(n):
            hh = height * (0.55 + 0.45 * rnd.random() ** 0.7)
            seg_holes = [h for h in holes if h[0] >= xs[i] - 1e-3 and h[1] <= xs[i + 1] + 1e-3 and h[3] > height * 0.55]
            E.wall_with_openings(xs[i], xs[i + 1], y + t / 2, height * 0.55, hh, wall, holes=seg_holes, thickness=t)
        E.rubble((x0 + (x1 - x0) * rnd.random(), y - 0.6, 0), 1.4, 'rubble', n=10, seed=seed)
    else:
        E.wall_with_openings(x0, x1, y + t / 2, 0, height, wall, holes=holes, thickness=t)
        # cornice and roof
        E.box_mm((x0 - 0.15, y - 0.12, top), (x1 + 0.15, y + t + 0.1, top + 0.25), trim)
        _gable_roof(E, x0 - 0.3, x1 + 0.3, y - 0.45, y + depth, top + 0.25, roof)
    # floor ledges
    for f in range(1, floors):
        z = height * f / floors
        if not ruined or z < height * 0.55:
            E.box_mm((x0, y - 0.1, z - 0.08), (x1, y + 0.05, z + 0.08), trim, solid=False)
    # building depth (side walls and back) so it reads as a block
    if side_walls:
        h = height * (0.6 if ruined else 1.0)
        E.box_mm((x0, y + t, 0), (x0 + t, y + depth, h), wall)
        E.box_mm((x1 - t, y + t, 0), (x1, y + depth, h), wall)
        E.box_mm((x0, y + depth - t, 0), (x1, y + depth, h), wall)
    # door
    if door:
        dx, dw, dh, kind = door
        if kind == 'arch':
            spring = dh - dw / 2
            o = arch_outline(dw + 0.5, dh + 0.3, spring)
            # stone surround: an arch-shaped frame slightly proud of the wall
            outer = [(dx + px, pz) for px, pz in o]
            for i in range(len(outer) - 1):
                a, b = outer[i], outer[i + 1]
                if a[1] == 0 and b[1] == 0:
                    continue
                mx, mz = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
                ln = math.hypot(b[0] - a[0], b[1] - a[1])
                ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
                E.box((mx, y - 0.08, mz), (ln + 0.04, 0.2, 0.3), trim, rot=(0, -ang, 0), solid=False)
            # doors (two green leaves) recessed
            E.box((dx, y + 0.18, spring / 2), (dw, 0.08, spring), 'door', uv='fit', solid=True)
            inner = arch_outline(dw, dh, spring)
            # fill the arch top with a flat panel
            top_pts = [(dx + px, y + 0.18, pz) for px, pz in inner if pz >= spring - 1e-3]
            E.quad([(dx + dw / 2, y + 0.14, spring)] + list(reversed(top_pts)) + [(dx - dw / 2, y + 0.14, spring)], 'door_dark')
            # keystone
            E.box((dx, y - 0.12, dh + 0.25), (0.35, 0.25, 0.45), trim, solid=False)
        else:
            E.box((dx, y + 0.18, dh / 2), (dw, 0.08, dh), 'door', uv='fit')
            E.box((dx, y - 0.08, dh + 0.12), (dw + 0.4, 0.22, 0.25), trim, solid=False)
    # windows
    for (wx, wz, ww, wh, boarded) in windows:
        if ruined and wz + wh > height * 0.6:
            continue
        E.box((wx, y + 0.25, wz + wh / 2), (ww, 0.05, wh), glass, solid=False, uv='fit')
        E.box((wx, y - 0.06, wz - 0.06), (ww + 0.3, 0.25, 0.12), trim, solid=False)   # sill
        E.box((wx, y - 0.04, wz + wh + 0.08), (ww + 0.2, 0.18, 0.16), trim, solid=False)  # lintel
        if boarded:
            for k in range(3):
                z = wz + wh * (0.2 + 0.3 * k) + rnd.uniform(-0.05, 0.05)
                E.box((wx + rnd.uniform(-0.05, 0.05), y - 0.04, z), (ww + 0.25, 0.04, 0.16), board, solid=False,
                      rot=(0, rnd.uniform(-14, 14), 0), uv='box', tile=1.0)


def _gable_roof(E: Env, x0, x1, y0, y1, z, mat, pitch=30.0):
    ym = (y0 + y1) / 2
    h = math.tan(math.radians(pitch)) * (y1 - y0) / 2
    E.quad([(x0, y0, z), (x1, y0, z), (x1, ym, z + h), (x0, ym, z + h)], mat, solid=True, uv='box', double=True)
    E.quad([(x1, y1, z), (x0, y1, z), (x0, ym, z + h), (x1, ym, z + h)], mat, solid=True, uv='box', double=True)
    # gable ends
    E.quad([(x0 + 0.3, y0 + 0.4, z), (x0 + 0.3, ym, z + h - 0.05), (x0 + 0.3, y1 - 0.4, z)], 'plaster', uv='box', double=True)
    E.quad([(x1 - 0.3, y0 + 0.4, z), (x1 - 0.3, ym, z + h - 0.05), (x1 - 0.3, y1 - 0.4, z)], 'plaster', uv='box', double=True)
    E.cyl((x0, ym, z + h), (x1, ym, z + h), 0.12, mat, segs=8, solid=False, uv='box', tile=1.0)


def fire_barrel(E: Env, c, seed=1, light=True):
    """An oil drum with a wood fire in it.  The flames are drawn by the game (render/fire.ts):
    here is the drum, dented and rusted through at the bottom, the burning wood and the glow."""
    rnd = random.Random(seed + int(abs(V(c).x) * 10))
    c = V(c)
    if 'ember' not in E.mats:
        E.mat('ember', color='#ff5a18', emission='#ff4a10', strength=5.0, unlit=True)
        E.mat('charred', color='#1c1210', roughness=1.0)
    E.meta.setdefault('smooth', set()).add(('barrel', False))
    R, H = 0.3, 0.9
    segs = 24
    rows = [(0.0, R * 0.99), (0.03, R * 1.04), (0.06, R), (0.28, R), (0.30, R * 1.05), (0.33, R * 1.05), (0.35, R), (0.57, R),
            (0.59, R * 1.05), (0.62, R * 1.05), (0.64, R), (0.86, R), (0.88, R * 1.05), (H, R * 1.04)]
    dent = [(rnd.uniform(0, math.tau), rnd.uniform(0.15, 0.75), rnd.uniform(0.02, 0.05)) for _ in range(4)]

    def P(a, z, r):
        for da, dz, d in dent:
            k = math.exp(-((math.remainder(a - da, math.tau) / 0.45) ** 2) - ((z - dz) / 0.13) ** 2)
            r -= d * k
        return c + V(math.cos(a) * r, math.sin(a) * r, z)
    for (z0, r0), (z1, r1) in zip(rows, rows[1:]):
        for i in range(segs):
            a0, a1 = math.tau * i / segs, math.tau * (i + 1) / segs
            E.quad([P(a0, z0, r0), P(a1, z0, r0), P(a1, z1, r1), P(a0, z1, r1)], 'barrel', uv='box', tile=1.0, solid=False)
    # rolled rim, inside wall, bed of embers
    E.torus(c + V(0, 0, H), R * 1.03, 0.016, 'barrel_rim')
    for i in range(segs):
        a0, a1 = math.tau * i / segs, math.tau * (i + 1) / segs
        q = [c + V(math.cos(a) * R * 0.95, math.sin(a) * R * 0.95, z) for a, z in ((a1, H - 0.2), (a0, H - 0.2), (a0, H), (a1, H))]
        E.quad(q, 'charred', uv='box', solid=False)
    E.cyl(c + V(0, 0, H - 0.22), c + V(0, 0, H - 0.14), R * 0.94, 'ember', segs=16, solid=False, uv='box')
    for k in range(7):
        a = rnd.uniform(0, math.tau)
        b = a + math.pi + rnd.uniform(-0.8, 0.8)
        p0 = c + V(math.cos(a) * 0.2, math.sin(a) * 0.2, H - 0.16)
        p1 = c + V(math.cos(b) * rnd.uniform(0.1, 0.3), math.sin(b) * rnd.uniform(0.1, 0.3), H + rnd.uniform(-0.02, 0.22))
        E.cyl(p0, p1, rnd.uniform(0.022, 0.04), 'charred', r2=0.02, segs=6, solid=False, uv='box')
    # air holes, glowing
    for i in range(9):
        a = math.tau * i / 9 + 0.2
        z = 0.14 + 0.03 * (i % 2)
        p = P(a, z, R * 1.005)
        n = V(math.cos(a), math.sin(a), 0)
        s = V(-math.sin(a), math.cos(a), 0)
        w, h = rnd.uniform(0.018, 0.034), rnd.uniform(0.02, 0.045)
        E.quad([p + n * 0.004 - s * w - V(0, 0, h), p + n * 0.004 + s * w - V(0, 0, h), p + n * 0.004 + s * w * 0.8 + V(0, 0, h),
                p + n * 0.004 - s * w * 0.8 + V(0, 0, h)], 'ember', uv='box', solid=False)
    # soot and ash on the ground
    for _ in range(8):
        a = rnd.uniform(0, math.tau)
        d = rnd.uniform(0.34, 0.6)
        E.box(c + V(math.cos(a) * d, math.sin(a) * d, 0.012), (rnd.uniform(0.04, 0.14), 0.04, 0.025), 'charred',
              rot=(0, 0, rnd.uniform(0, 180)), solid=False)
    if light:
        E.light(c + V(0, 0, H - 0.06), '#ff7a2c', 2.1, 11.0, flicker=0.35, fire=0.56)


def lamp_post(E: Env, c, h=3.6, light=True, broken=False):
    c = V(c)
    E.cyl(c, c + V(0, 0, h), 0.06, 'iron', segs=8, uv='box')
    E.cyl(c, c + V(0, 0, 0.4), 0.12, 'iron', r2=0.07, segs=8, uv='box')
    E.box(c + V(0, -0.3, h), (0.08, 0.6, 0.06), 'iron', solid=False)
    if not broken:
        E.sphere(c + V(0, -0.55, h - 0.15), (0.14, 0.14, 0.18), 'lamp_glow', segs=(10, 8))
        if light:
            E.light(c + V(0, -0.55, h - 0.4), '#ffd890', 1.0, 10.0, flicker=0.05)


def crate(E: Env, c, s=0.7, rot=0.0, mat='crate'):
    E.box(V(c) + V(0, 0, s / 2), (s, s, s), mat, rot=(0, 0, rot), uv='fit')


def plank_pile(E: Env, c, n=5, seed=3):
    rnd = random.Random(seed)
    c = V(c)
    for i in range(n):
        E.box(c + V(rnd.uniform(-0.4, 0.4), rnd.uniform(-0.3, 0.3), 0.05 + i * 0.06), (2.2, 0.22, 0.05), 'planks',
              rot=(rnd.uniform(-5, 5), rnd.uniform(-8, 8), rnd.uniform(-40, 40)), solid=False, tile=1.0)


def cloth(E: Env, a, b, sag=0.6, width=0.9, mat='cloth', segs=8):
    """A hanging curtain between two points (sags in the middle)."""
    a, b = V(a), V(b)
    top, bot = [], []
    for i in range(segs + 1):
        t = i / segs
        p = a.lerp(b, t) - V(0, 0, sag * 4 * t * (1 - t))
        top.append(p)
        bot.append(p - V(0, 0, width * (0.6 + 0.4 * math.sin(math.pi * t))) + V(0, -0.1 * math.sin(math.pi * t * 2), 0))
    for i in range(segs):
        E.quad([top[i], top[i + 1], bot[i + 1], bot[i]], mat, uv='box', double=True)


def van(E: Env, c, yaw=0.0):
    """The wrecked blue van from the street."""
    from mathutils import Matrix
    c = V(c)
    R = Matrix.Rotation(math.radians(yaw), 4, 'Z')

    def P(x, y, z):
        return c + (R @ Vector((x, y, z)))
    E.box(P(0, 0, 1.05), (4.2, 1.9, 1.6), 'van', rot=(4, 2, yaw), uv='box')
    E.box(P(-2.35, 0, 0.8), (0.9, 1.8, 1.0), 'van', rot=(10, 0, yaw))
    E.box(P(-2.45, 0, 1.4), (0.5, 1.6, 0.6), 'window_dark', rot=(30, 0, yaw), solid=False)
    for x in (-1.8, 1.4):
        for y in (-0.95, 0.95):
            E.tyre(P(x, y, 0.38), 'rubber', axis=(R @ Vector((0, 1, 0))), R=0.3, r=0.14, solid=False)
    E.box(P(0.3, -0.96, 1.3), (2.6, 0.05, 0.6), 'window_dark', rot=(4, 2, yaw), solid=False)
