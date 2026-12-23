"""Tools for the levels of the game (blender/build_level.py).

A level is walked about in from every side, so its pieces are built once in their own frame, as the pieces of the sets are - a front
lies along x and looks towards -y - and then put anywhere at any angle with ``turned``.

What the player bumps into and stands on: everything, except what is built inside ``with soft(E)`` or of a SOFT material (cables,
cloth, leaves, trimmings). Where a shape is too fine for that there is ``collide``: a material that is never drawn.
"""
import math
import random
from contextlib import contextmanager

import bmesh
import bpy
from mathutils import Matrix, Vector

from core3d import masonry as B
from core3d.env import Env
from core3d.rig import V

# --- the kit's stones and tyres are made to be looked at from close by, a few in a picture; here there are hundreds: with fewer faces
_block, _tyre, _boulder = B.block, B.tyre, B.boulder


def _plain_block(E, c, size, mat, rnd, rough=0.08, rot=None, bevel=0.14, tile=None):
    p = [V((i - 0.5 + rnd.uniform(-1, 1) * rough) * size[0], (j - 0.5 + rnd.uniform(-1, 1) * rough) * size[1], (k - 0.5 + rnd.uniform(-1, 1) * rough) * size[2]) for k in (0, 1) for j in (0, 1) for i in (0, 1)]
    if rot is not None:
        R = Matrix.Rotation(math.radians(rot[2]), 3, 'Z') @ Matrix.Rotation(math.radians(rot[1]), 3, 'Y') @ Matrix.Rotation(math.radians(rot[0]), 3, 'X')
        p = [R @ q for q in p]
    p = [q + V(*c) for q in p]
    B._emit(E, [[p[i] for i in f] for f in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5))], mat, tile=tile)


def _plain_tyre(E, c, rnd, mat='rubber', axis=(0, 0, 1), R=0.34, r=0.115):
    segs = 14
    prof = [(R - r * 0.72, -0.6), (R - r * 0.4, -1.0), (R + r * 0.45, -1.0), (R + r, -0.6), (R + r, 0.6), (R + r * 0.45, 1.0), (R - r * 0.4, 1.0), (R - r * 0.72, 0.6)]
    q = Vector((0, 0, 1)).rotation_difference(V(*axis).normalized()).to_matrix()
    a0 = rnd.uniform(0, 1)
    rings = [[V(*c) + q @ V(math.cos(a) * rr, math.sin(a) * rr, z * r * 0.98) for rr, z in prof] for a in (a0 + math.tau * i / segs for i in range(segs))]
    B._emit(E, [[rings[i][k], rings[(i + 1) % segs][k], rings[(i + 1) % segs][k + 1], rings[i][k + 1]] for i in range(segs) for k in range(7)], mat, smooth=True)


def _plain_boulder(E, c, size, mat, rnd, n=15, sink=0.2, tile=None):
    s = size if isinstance(size, (tuple, list)) else (size, size, size)
    _boulder(E, c, size, mat, rnd, 11 if max(s) < 0.42 else 15, sink, tile)


B.block, B.tyre, B.boulder = _plain_block, _plain_tyre, _plain_boulder

SOFT = {'cable', 'cloth', 'tarp', 'leaf', 'leaf_dark', 'paper', 'puddle', 'line', 'window_lit', 'window_cold', 'window_glow', 'lamp_glow', 'ember', 'charred', 'candle_flame', 'far_light', 'far_lit', 'far_0', 'far_1', 'far_2', 'crack',
        'ink', 'cable_y', 'spike', 'spike_edge', 'unlit_lamp', 'red_light', 'den_glow', 'iron', 'brass', 'torn', 'deep', 'rim', 'skull', 'wax', 'paper', 'unlit_haze', 'ooze', 'lantern', 'glass'}


class LevelEnv(Env):
    """Env whose pieces know whether one can walk into them"""

    def __init__(self, name):
        super().__init__(name)
        self.soft = False
        self.count = 0

    def _bm(self, mat, solid):
        if mat not in self.mats:
            raise KeyError(f'no material {mat}')
        return super()._bm(mat, mat == 'collide' or not (self.soft or mat in SOFT))

    def mark(self, name, pos, to=(0, -1)):
        """A place with a direction ``to`` (on the ground) to look in"""
        self.marker(name, pos, math.degrees(math.atan2(to[1], to[0])))

    def lamp(self, pos, color, power=1.6, reach=9.0, flicker=0.0):
        self.light(pos, color, power, reach, flicker=flicker)


@contextmanager
def soft(E):
    old, E.soft = E.soft, True
    try:
        yield
    finally:
        E.soft = old


@contextmanager
def turned(E, at=(0, 0, 0), yaw=0.0, frm=(0, 0, 0), M=None):
    """What is built inside is moved: the point ``frm`` comes to ``at``, turned by ``yaw`` degrees about the upright"""
    if M is None:
        M = Matrix.Translation(V(*at)) @ Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Translation(-V(*frm))
    bms, lights, markers, extra, off = E.bms, E.lights, E.markers, E.extra, E.offset
    E.bms, E.lights, E.markers, E.extra, E.offset = {}, [], {}, [], Vector((0, 0, 0))
    # (light names must not meet those outside)
    light = E.light

    def named(pos, color='#ffb060', intensity=1.0, range_=8.0, flicker=0.0, name=None, fire=0.0):
        E.count += 1
        Env.light(E, pos, color, intensity, range_, flicker, f'light_t{E.count}', fire)
    E.light = named
    try:
        yield
    finally:
        E.light = light
        for k, bm in E.bms.items():
            bm.transform(M)
            if k in bms:
                me = bpy.data.meshes.new('tmp')
                bm.to_mesh(me)
                bms[k].from_mesh(me)
                bpy.data.meshes.remove(me)
                bm.free()
            else:
                bms[k] = bm
        yaw = math.degrees(M.to_euler().z)
        markers.update({k: (M @ p, y + yaw) for k, (p, y) in E.markers.items()})
        for o in E.extra:
            o.data.transform(M @ o.matrix_world)
            o.matrix_world = Matrix.Identity(4)
        E.bms, E.lights, E.markers, E.extra, E.offset = bms, lights + E.lights, markers, extra + E.extra, off


def collide(E, lo, hi):
    """An invisible box one cannot walk through"""
    E.box_mm(lo, hi, 'collide')


def ramp(E, a, b, w):
    """An invisible slope from a to b (the middle of its lower and upper edge), w wide: under every stair"""
    a, b = V(*a), V(*b)
    d = V(b.x - a.x, b.y - a.y, 0).normalized()
    s = V(-d.y, d.x, 0) * w / 2
    E.quad([a - s, a + s, b + s, b - s], 'collide', solid=True, double=True)


def stairs(E, a, b, w, mat='steel', rail=None, step=0.24, solid_=False):
    """A flight of steps from a up to b, w wide; ``solid_``: of stone, closed underneath"""
    a, b = V(*a), V(*b)
    n = max(2, round((b.z - a.z) / step))
    d = V(b.x - a.x, b.y - a.y, 0)
    L = d.length
    d.normalize()
    s = V(-d.y, d.x, 0)
    yaw = math.degrees(math.atan2(d.y, d.x))
    with soft(E):
        for k in range(n):
            z = a.z + (b.z - a.z) * (k + 1) / n
            c = a + d * (L * (k + 0.5) / n)
            if solid_:
                E.box((c.x, c.y, (z + a.z) / 2 - 0.1), (L / n * 1.02, w, z - a.z + 0.2), mat, rot=(0, 0, yaw))
            else:
                E.box((c.x, c.y, z - 0.03), (L / n * 1.15, w, 0.06), mat, rot=(0, 0, yaw))
        if not solid_:
            for k in (-1, 1):
                B.beam(E, a + s * k * w / 2, b + s * k * w / 2 - V(0, 0, 0.05), 0.09, mat)
        if rail:
            for k in (-1, 1):
                p, q = a + s * k * w / 2, b + s * k * w / 2
                B.beam(E, p + V(0, 0, 1.0), q + V(0, 0, 1.0), 0.06, rail)
                for j in range(0, n + 1, 3):
                    t = p.lerp(q, j / n)
                    B.beam(E, t, t + V(0, 0, 1.0), 0.05, rail)
    # (reaches a little past both ends, so that nothing catches)
    ramp(E, a - d * 0.25, b + d * 0.12, w)
    if rail:                                                             # (one gets on at its foot, not over the rail)
        for k in (-1, 1):
            q = s * k * w / 2
            E.quad([a + q + d * 0.3, b + q, b + q + V(0, 0, 1), a + q + d * 0.3 + V(0, 0, 1)], 'collide', double=True)
    if solid_:
        for k in (-1, 1):
            q = s * k * w / 2
            E.quad([a + q, b + q, V(b.x, b.y, a.z) + q, V(b.x, b.y, a.z) + q], 'collide', double=True)


def fire_stairs(E, w, h, floors, x=0.0, mat='metal', go=2.9):
    """A fire escape one can climb, on a front that looks to -y at y = 0, from the ground at x to the roof at h: platforms with
    flights between them, there and back."""
    n = floors
    fh = h / n
    run = max(4.0, fh * 1.3 + 0.8)
    pw, d = 2.0, 1.5
    left, right = x, x + run + pw
    for f in range(1, n + 1):
        z = fh * f
        up_right = f % 2 == 1                                            # the flight to this floor climbs to the right
        a, b = (left + pw * 0.5, right - pw * 0.0) if up_right else (right - pw * 0.5, left + pw * 0.0)
        y = -0.15 - d / 2 - (0.0 if up_right else d + 0.1)
        # (the flights lie beside each other, so that there is room overhead)
        stairs(E, (a, y, fh * (f - 1)), (a + (run - pw * 0.5) * (1 if up_right else -1), y, z), d - 0.15, mat, rail=mat)
        px = (left + pw * 0.5 + run - pw * 0.5, right + 0.5) if up_right else (left - 0.5, right - pw * 0.5 - run + pw * 0.5)
        E.box_mm((px[0], -0.2 - 2 * d - 0.1, z - 0.08), (px[1], 0.0, z), mat)
        with soft(E):
            o = px[1] if up_right else px[0]
            for q in (0.5, 1.0):
                E.box_mm((o - 0.02, -0.3 - 2 * d, z + q - 0.02), (o + 0.02, 0, z + q + 0.02), mat)
                E.box_mm((px[0], -0.32 - 2 * d, z + q - 0.02), (px[1], -0.28 - 2 * d, z + q + 0.02), mat)
            for q in (0.0, 0.5, 1.0):
                E.box((o, -0.3 - 2 * d * q, z + 0.5), (0.04, 0.04, 1.0), mat)
            for q in px:
                B.beam(E, (q, -2 * d, z - 0.05), (q, 0, z - 1.6), 0.07, mat)
        collide(E, (o - 0.04 if up_right else o - 0.06, -0.3 - 2 * d, z), (o + 0.06 if up_right else o + 0.04, 0, z + 1.0))
        collide(E, (px[0], -0.36 - 2 * d, z), (px[1], -0.28 - 2 * d, z + 1.0))
    return left - 0.5, right + 0.5


def bridge(E, a, b, w=1.1, mat='board', rail=None, sag=0.0, rnd=None):
    """Planks laid from a to b"""
    a, b = V(*a), V(*b)
    d = b - a
    L = d.length
    yaw = math.degrees(math.atan2(d.y, d.x))
    pitch = -math.degrees(math.atan2(d.z, math.hypot(d.x, d.y)))
    n = max(3, round(L / 0.34))
    s = V(-d.y, d.x, 0).normalized() * w / 2
    P = lambda t: a.lerp(b, t) - V(0, 0, sag * 4 * t * (1 - t))
    rnd = rnd or random.Random(int(L * 100))
    with soft(E):
        for k in range(n):
            E.box(P((k + 0.5) / n) - V(0, 0, 0.03), (L / n * 0.9, w * rnd.uniform(0.94, 1.08), 0.05), mat, rot=(rnd.uniform(-1.5, 1.5), pitch, yaw + rnd.uniform(-3, 3)))
        for k in (-1, 1):
            for i in range(8):
                B.beam(E, P(i / 8) + s * k * 0.8 - V(0, 0, 0.1), P((i + 1) / 8) + s * k * 0.8 - V(0, 0, 0.1), 0.1, 'beam')
            if rail:
                B.tube(E, [P(i / 10) + s * k + V(0, 0, 0.95) for i in range(11)], 0.03, rail, segs=5)
                for i in range(0, 11, 2):
                    B.tube(E, [P(i / 10) + s * k, P(i / 10) + s * k + V(0, 0, 0.97)], 0.025, rail, segs=4)
    m = 8 if sag else 1
    for i in range(m):
        ramp(E, P(i / m), P((i + 1) / m), w)
        if rail:                                                         # (its ropes hold: one does not stumble off it)
            for k in (-1, 1):
                p, q = P(i / m) + s * k, P((i + 1) / m) + s * k
                E.quad([p, q, q + V(0, 0, 1), p + V(0, 0, 1)], 'collide', double=True)


# ------------------------------------------------------------------ houses

def windows_on(rnd, w, h, th, z0, keep):
    """Where the windows of a front go: (cx, z, w, h)"""
    ww, wh = th['win']
    fh = th['floor']
    n = max(1, int((w - 1.6) / th.get('pitch', 2.7)))
    out = []
    z = z0
    while z + wh < h - 0.7:
        for i in range(n):
            x = 0.8 + (w - 1.6) * (i + 0.5) / n
            if rnd.random() < th.get('blind', 0.12):
                continue
            q = (x, z, ww * rnd.uniform(0.92, 1.05), wh)
            if keep(q):
                out.append(q)
        z += fh
    return out


def front(E, w, h, rnd, th, doors=(), free=(), top=None, seed=1, detail=1.0):
    """The front of a house from x = 0 to w, its face at y = 0, looking to -y. ``doors``: [(kind, x)]. ``free``: spans [(x0, x1, z0, z1)] without windows.
    ``top``: how ragged its upper edge is (None: whole)."""
    holes, spans = [], list(free)
    for kind, x in doors:
        dw, dh = {'portal': (1.95, 3.3), 'arch': (1.1, 2.45), 'green': (0.95, 2.55), 'alley': (1.24, 2.46), 'garage': (3.4, 2.9), 'bar': (0, 0)}[kind]
        if kind in ('portal', 'arch', 'green'):
            holes.append(B.arch(x, dw, -1, dh))
        elif kind in ('alley', 'garage'):
            holes.append(B.rect(x - dw / 2, x + dw / 2, -1, dh))
        m = {'portal': 1.4, 'bar': 2.0}.get(kind, 0.7)
        spans.append((x - dw / 2 - m, x + dw / 2 + m, 0, {'portal': 5.4, 'bar': 6.6}.get(kind, dh + 1.0)))
    ok = lambda q: all(q[0] + q[2] / 2 + 0.2 < a or q[0] - q[2] / 2 - 0.2 > b or q[1] > d or q[1] + q[3] < c for a, b, c, d in spans)
    wins = windows_on(rnd, w, h, th, th.get('sill', 1.3), ok) if th.get('win') else []
    shape = B.rect(0, w, -0.5, h) if top is None else B.broken_top(h - top * 0.5, seed, top)
    f = B.cut(shape, *holes, *[B.rect(x - a / 2, x + a / 2, z, z + b) for x, z, a, b in wins])
    with soft(E):                                                        # (the house itself is a box to the feet, see `house`)
        B.wall(E, f, 0, w, -0.3, h + (top or 0) * 0.7, 0.0, 0.35, th['wall'], edge=th['trim'], seed=seed, cell=th.get('cell', 0.28), merge=True,
               stones=(th['stone'], lambda x, z: z > h * 0.6) if top else None)
        for (x, z, a, b) in wins:
            k = rnd.random()
            lit = k < th.get('lit', 0.1)
            B.window(E, x, z, a, b, 0.0, rnd, frame=th['trim'] if rnd.random() < th.get('framed', 0.7) * detail else None, glow=th.get('glow', 'window_lit') if lit else None, depth=0.33,
                     boards=0 if lit else rnd.choice((0, 0, 2, 3)) if rnd.random() < th.get('boards', 0.4) else 0,
                     shutters=[(-1, rnd.uniform(100, 165)), (1, rnd.uniform(100, 165))] if rnd.random() < th.get('shutters', 0) else None,
                     rag='cloth' if not lit and rnd.random() < th.get('rags', 0.15) else None)
        if th.get('plinth'):
            edges = sorted([0.0] + [q for kind, x in doors for q in (x - {'portal': 1.9, 'garage': 1.75, 'bar': 1.03}.get(kind, 0.72), x + {'portal': 1.9, 'garage': 1.75, 'bar': 1.03}.get(kind, 0.72))] + [w])
            for a, b in zip(edges[::2], edges[1::2]):
                if b - a > 0.05:
                    E.box_mm((a, -0.1, -0.3), (b, 0.05, 0.8), th['plinth'])
                    E.box_mm((a, -0.13, 0.8), (b, 0.05, 0.88), th['trim'])
        for z in th.get('bands', lambda h: [])(h):
            B.mould(E, [(w + 0.02, z), (-0.02, z)], B.BAND, 0.0, th['trim'])
        if top is None and th.get('cornice', True):
            B.mould(E, [(w + 0.05, h - 0.28), (-0.05, h - 0.28)], B.CORNICE, 0.0, th['trim'])
        if th.get('quoins'):
            B.quoins(E, 0, 1, 0, h - 0.3, 0.0, th['quoins'], rnd, broken=0.1)
            B.quoins(E, w, -1, 0, h - 0.3, 0.0, th['quoins'], rnd, broken=0.1)
        for kind, x in doors:
            if kind == 'portal':
                B.portal(E, x, 0, 1.95, 3.3, 0.0, rnd, frame=th['trim'])
            elif kind == 'arch':
                E.quad([(x - 0.7, 0.34, -0.1), (x + 0.7, 0.34, -0.1), (x + 0.7, 0.34, 2.6), (x - 0.7, 0.34, 2.6)], 'void')
                B.stone_arch(E, x, 0, 1.1, 2.45, 0.0, rnd, mat=th['stone'], depth=0.4)
                B.cloth_strip(E, x - 0.42, x + 0.45, 1.95, 1.3, 0.22, 'cloth', rnd, torn=0.7)
            elif kind == 'green':
                E.box_mm((x - 0.55, 0.26, 0), (x + 0.55, 0.32, 2.6), 'shutter')
                E.box((x, 0.24, 1.0), (0.05, 0.05, 2.0), 'void')
                B.mould(E, B.arc(x, 2.07, 0.475, 0, 180, 12), B.FRAME, 0.0, th['trim'])
                for s in (-1, 1):
                    E.box((x + s * 0.55, -0.02, 1.03), (0.15, 0.16, 2.06), th['trim'])
            elif kind == 'garage':
                for k in range(10):
                    E.box_mm((x - 1.7, 0.22 - 0.02 * (k % 2), k * 0.29), (x + 1.7, 0.33, k * 0.29 + 0.285), 'steel')
                E.box_mm((x - 1.85, -0.1, 0), (x - 1.7, 0.1, 3.0), th['trim'])
                E.box_mm((x + 1.7, -0.1, 0), (x + 1.85, 0.1, 3.0), th['trim'])
                E.box_mm((x - 1.85, -0.12, 2.9), (x + 1.85, 0.1, 3.15), th['trim'])
    if any(k == 'alley' for k, _ in doors):
        from sets import alley
        for kind, x in doors:
            if kind == 'alley':
                with soft(E), turned(E, (x, 0, 0), frm=(0, alley.BACK, 0)):
                    alley.door(E)
                    alley.door_lamp(E)
                E.lamp((x, -0.9, 2.75), '#ffd060', 2.0, 9.0)
    return wins


def arcade(E, a, b, h, rnd, wall='masonry', trim='dressed', w=1.9, pitch=3.0, top=0.6, depth=0.55):
    """A ruined wall with arches one walks through, from a to b (two points on the ground)"""
    a, b = V(*a), V(*b)
    L = (b - a).length
    n = max(1, int(L / pitch))
    ah = min(h - 0.7, 2.9)
    with turned(E, a, math.degrees(math.atan2(b.y - a.y, b.x - a.x))):
        xs = [L * (i + 0.5) / n for i in range(n)]
        with soft(E):
            B.wall(E, B.cut(B.broken_top(h, int(L * 7), top), *[B.arch(x, w, -1, ah) for x in xs]), 0, L, -0.3, h + top, -depth / 2, depth, wall, edge=trim, cell=0.2, merge=True, back=True, seed=int(L * 3))
            for x in xs:
                B.stone_arch(E, x, 0, w, ah, -depth / 2, rnd, mat=trim, depth=0.35)
        e = [0.0] + [q for x in xs for q in (x - w / 2, x + w / 2)] + [L]
        for p, q in zip(e[::2], e[1::2]):
            collide(E, (p, -depth / 2, -0.2), (q, depth / 2, h - 0.2))
        for x in xs:
            collide(E, (x - w / 2, -depth / 2, ah - 0.25), (x + w / 2, depth / 2, h - 0.2))


def house(E, at, size, yaw=0.0, th=None, rnd=None, sides='SNEW', doors=None, free=None, roof='flat', top=None, parapet=0.45, seed=None, wall_h=0.0, deep=0.5):
    """A house standing on ``at`` (the middle of its footprint), ``size`` = (along x, along y, height): a front on each of ``sides``.
    ``roof``: 'flat' (felt and a parapet: one can stand on it), 'gable' (tiles) or 'ruin' (broken off, rubble on it)."""
    w, d, h = size
    rnd = rnd or random.Random(int(abs(at[0] * 7 + at[1] * 13)))
    seed = seed if seed is not None else rnd.randint(1, 999)
    doors, free = doors or {}, free or {}
    with turned(E, at, yaw):
        collide(E, (-w / 2, -d / 2, -deep), (w / 2, d / 2, h))
        if wall_h:
            collide(E, (-w / 2, -d / 2, h), (w / 2, d / 2, h + wall_h))
        with soft(E):
            i = 0.34
            E.box_mm((-w / 2 + i, -d / 2 + i, -deep), (w / 2 - i, d / 2 - i, h - 0.05), th['back'])
            for s in 'SNEW':
                if s in sides:
                    continue
                q = dict(S=((-w / 2, -d / 2), (w / 2, -d / 2 + 0.35)), N=((-w / 2, d / 2 - 0.35), (w / 2, d / 2)), W=((-w / 2, -d / 2), (-w / 2 + 0.35, d / 2)), E=((w / 2 - 0.35, -d / 2), (w / 2, d / 2)))[s]
                E.box_mm((*q[0], -deep), (*q[1], h), th['back'])
        for s in sides:
            a, L, o = dict(S=(0, w, (-w / 2, -d / 2)), E=(90, d, (w / 2, -d / 2)), N=(180, w, (w / 2, d / 2)), W=(270, d, (-w / 2, d / 2)))[s]
            with turned(E, (*o, 0), a):
                front(E, L, h, rnd, th, doors.get(s, ()), free.get(s, ()), top, seed + ord(s))
        if roof in ('flat', 'ruin'):
            E.box_mm((-w / 2 + 0.05, -d / 2 + 0.05, h - 0.12), (w / 2 - 0.05, d / 2 - 0.05, h), 'felt')
            if parapet and roof == 'flat':
                for s, L, (ox, oy), a in (('S', w, (-w / 2, -d / 2), 0), ('E', d, (w / 2, -d / 2), 90), ('N', w, (w / 2, d / 2), 180), ('W', d, (-w / 2, d / 2), 270)):
                    gaps = [g for g in (free.get(s + '^') or ())]
                    with turned(E, (ox, oy, h), a):
                        x = 0.0
                        while x < L - 0.05:
                            ww = min(rnd.uniform(0.8, 1.6), L - x)
                            if not any(x + ww > g0 and x < g1 for g0, g1 in gaps):
                                E.box_mm((x, 0.02, -0.02), (x + ww - 0.015, 0.34, parapet + rnd.uniform(-0.05, 0.04)), th['trim'])
                            x += ww
        else:
            r = d * 0.34
            ov = 0.5
            with soft(E):
                for a in (0, 180):
                    with turned(E, (0, 0, 0), a):
                        B.tiles(E, -w / 2 - ov, w / 2 + ov, -d / 2 - ov, h - 0.1, d / 2 + ov, r, rnd, pitch=0.32, rows=max(4, int(d)))
                for s in (-1, 1):
                    q = [(s * (w / 2 - 0.1), -d / 2, h), (s * (w / 2 - 0.1), d / 2, h), (s * (w / 2 - 0.1), 0, h + r)]
                    E.quad([q[0], q[1], q[2], q[2]], th['wall'], uv='box', double=True)
                B.beam(E, (-w / 2 - ov, 0, h + r), (w / 2 + ov, 0, h + r), 0.24, 'terracotta')
            for s in (-1, 1):
                E.quad([(-w / 2 - ov, s * (d / 2 + ov), h - 0.1), (w / 2 + ov, s * (d / 2 + ov), h - 0.1), (w / 2 + ov, 0, h + r), (-w / 2 - ov, 0, h + r)], 'collide', double=True)


# ------------------------------------------------------------------ ground

def field(E, x0, y0, x1, y1, step, z, mat, tile=None, pick=None):
    """The ground as a net of squares, z(x, y) high; ``pick(x, y)`` names another material (or None: a hole)"""
    nx, ny = max(1, round((x1 - x0) / step)), max(1, round((y1 - y0) / step))
    P = [[V(x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, z(x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny)) for i in range(nx + 1)] for j in range(ny + 1)]
    polys = {}
    for j in range(ny):
        for i in range(nx):
            m = mat
            if pick:
                m = pick(x0 + (x1 - x0) * (i + 0.5) / nx, y0 + (y1 - y0) * (j + 0.5) / ny)
                if not m:
                    continue
            polys.setdefault(m, []).append([P[j][i], P[j][i + 1], P[j + 1][i + 1], P[j + 1][i]])
    for m, q in polys.items():
        B._emit(E, q, m, tile=tile, smooth=True, uv=lambda c: (c.x, c.y))
        if not E.soft:
            E.smooth(m)


def puddle(E, c, rx, ry, rnd, mat='puddle'):
    x, y, z = c
    n = 20
    ph = rnd.uniform(0, 9)
    p = [(x + math.cos(math.tau * k / n) * rx * (1 + 0.2 * math.sin(2 * math.tau * k / n + ph) + 0.1 * math.sin(5 * math.tau * k / n + 2 * ph)), y + math.sin(math.tau * k / n) * ry * (1 + 0.2 * math.sin(2 * math.tau * k / n + ph) + 0.1 * math.sin(5 * math.tau * k / n + 2 * ph)), z + 0.012) for k in range(n)]
    B._emit(E, [[V(*q) for q in p]], mat)


def litter(E, x0, y0, x1, y1, n, rnd, z=0.0, mats=('paper', 'cardboard', 'board')):
    with soft(E):
        for _ in range(n):
            s = rnd.uniform(0.08, 0.3)
            E.box((rnd.uniform(x0, x1), rnd.uniform(y0, y1), z + 0.012), (s, s * rnd.uniform(0.5, 0.9), 0.015), rnd.choice(mats), rot=(rnd.uniform(-5, 5), rnd.uniform(-5, 5), rnd.uniform(0, 180)))


def thing(E, kind, c, yaw=0.0, size=1.0):
    """Something loose that can be pushed, carried, thrown and broken (apps/web/src/game/things.ts; models: levels/things.py): only
    its place is written down. ``size``: times the model's"""
    E.count += 1
    E.marker(f'thing_{kind}_{round(size * 100)}_{E.count}', c, yaw)


def crates(E, c, rnd, plan=((0, 0, 1.0), (1.1, 0.1, 1.0), (0.5, 0.1, 0.8)), yaw=0.0):
    """Crates to climb on or to smash: plan = (dx, dy, size), one that stands over another lies on it"""
    done = []
    with turned(E, c, yaw):
        for dx, dy, s in plan:
            s *= 0.86
            z = max([q[3] + q[2] for q in done if abs(q[0] - dx) < (q[2] + s) / 2 - 0.05 and abs(q[1] - dy) < (q[2] + s) / 2 - 0.05], default=0.0)
            thing(E, 'crate', (dx, dy, z + 0.01), rnd.uniform(-6, 6), s / 0.72)
            done.append((dx, dy, s, z))


def tyre_wall(E, a, b, h, rnd, R=0.42):
    """Stacks of tyres in a row"""
    a, b = V(*a), V(*b)
    n = max(1, round((b - a).length / (2.35 * R)))
    r = R * 0.35
    with soft(E):
        for i in range(n):
            p = a.lerp(b, (i + 0.5) / n)
            m = max(1, int(h * rnd.uniform(0.7, 1.05) / (2 * r)))
            for k in range(m):
                B.tyre(E, p + V(rnd.uniform(-0.04, 0.04), rnd.uniform(-0.04, 0.04), r + k * 2 * r), rnd, axis=(rnd.uniform(-0.06, 0.06), rnd.uniform(-0.06, 0.06), 1), R=R, r=r)
            E.cyl(p, p + V(0, 0, 0.01), 0.1, 'rubber')
    d = (b - a).normalized()
    s = V(-d.y, d.x, 0) * R * 1.2
    E.prism([(p.x, p.y) for p in (a - s, b - s, b + s, a + s)], a.z, a.z + h * 0.85, 'collide')


def skyline(E, r0, rnd, tones=3, z=-2.0, heights=((14, 26), (22, 44), (34, 80)), gap=0.12, rings=((0, 14), (24, 46), (70, 120)), lit=0.03, around=(0, 360), ragged=True):
    """The ruined city all round, in flat tones paler with distance: r0 metres from the middle and beyond"""
    with soft(E):
        for k in range(tones):
            a = around[0]
            while a < around[1]:
                R = r0 + rnd.uniform(*rings[k])
                w = rnd.uniform(7, 15) * (1 + 0.5 * k)
                da = math.degrees(w / R)
                if rnd.random() < gap:
                    a += da * 0.6
                    continue
                h = rnd.uniform(*heights[k])
                m = f'far_{k}'
                with turned(E, (math.cos(math.radians(a + da / 2)) * R, math.sin(math.radians(a + da / 2)) * R, z), a + da / 2 + 90):
                    d = 6.0
                    E.box_mm((-w / 2, 0, 0), (w / 2, d, h), m)
                    kind = rnd.random()
                    if ragged and kind < 0.5:
                        x = -w / 2
                        while x < w / 2:
                            q = rnd.uniform(0.6, 2.2)
                            E.box_mm((x, 0, h - 0.1), (min(w / 2, x + q), 1.0, h + rnd.uniform(0, 0.16) * h), m)
                            x += q
                    elif kind < 0.72:
                        E.box_mm((-w * 0.25, 1, h), (w * 0.2, d - 1, h * rnd.uniform(1.1, 1.35)), m)
                        E.cyl((0, 3, h), (0, 3, h * 1.5), 0.18 * (1 + k), m, r2=0.05, segs=5)
                    elif kind < 0.86:
                        E.sphere((0, d / 2, h), (w * 0.4, d * 0.5, w * 0.34), m, segs=(14, 7))
                    for _ in range(int(w * h * lit)):
                        x, zz = rnd.uniform(-w / 2 + 0.6, w / 2 - 0.6), rnd.uniform(3, h - 1)
                        s = 0.45 * (1 + 0.5 * k)
                        E.quad([(x - s / 2, d + 0.05, zz), (x - s / 2, d + 0.05, zz + s * 1.4), (x + s / 2, d + 0.05, zz + s * 1.4), (x + s / 2, d + 0.05, zz)], 'far_lit')
                a += da + rnd.uniform(0, 1.2)


def post_lamp(E, c, h=4.2, yaw=0.0, color='#ffd890', power=1.7, reach=11.0, on=True, mat='iron', flicker=0.0):
    """A street lamp with an arm; its light hangs under it"""
    with turned(E, c, yaw):
        E.cyl((0, 0, 0), (0, 0, h), 0.075, 'steel', r2=0.055, segs=10)
        with soft(E):
            E.cyl((0, 0, 0), (0, 0, 0.55), 0.16, 'steel', r2=0.1, segs=12)
            E.torus((0, 0, 0.6), 0.11, 0.03, 'steel')
            E.cyl((0, 0, h - 0.1), (0, -0.95, h + 0.12), 0.045, 'steel', segs=8)
            E.cyl((0, -1.0, h + 0.18), (0, -1.0, h - 0.05), 0.07, 'steel', r2=0.30, segs=14)
            if on:
                E.sphere((0, -1.0, h - 0.07), (0.17, 0.17, 0.11), 'lamp_glow', segs=(12, 8))
        if on:
            E.lamp((0, -1.0, h - 0.12), color, power, reach, flicker)
            E.lights[-1]['cone'] = 1


def fire(E, c):
    """An oil drum with a fire in it"""
    from core3d.city import fire_barrel
    with soft(E):
        fire_barrel(E, V(*c))
    collide(E, (c[0] - 0.28, c[1] - 0.28, c[2]), (c[0] + 0.28, c[1] + 0.28, c[2] + 0.95))


def block(E, x0, y0, x1, y1, h, th, rnd, **k):
    """`house` by its corners"""
    house(E, ((x0 + x1) / 2, (y0 + y1) / 2, 0), (x1 - x0, y1 - y0, h), th=th, rnd=rnd, **k)


def slab(E, x0, y0, x1, y1, z, mat, deep=1.0):
    E.box_mm((x0, y0, z - deep), (x1, y1, z), mat)


def rubble(E, c, rx, ry, h, rnd, mat='debris', stones='masonry', n=22):
    """A heap to climb over"""
    B.heap(E, c, rx, ry, h, mat, rnd, stones=stones, n=n, seg=(16, 5))


def foes(E, spots):
    """[(kind, x, y, z)]: everybody looks towards where he is likely to see one from"""
    n = {}
    for k, x, y, z, *to in spots:
        n[k] = n.get(k, 0) + 1
        E.mark(f'foe_{k}_{n[k]}', (x, y, z + 0.05), to[0] if to else (-x, -y))
