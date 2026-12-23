"""Building parts for the sets: walls cut from a distance function (arches, windows, broken
edges), corner stones, mouldings, portals, tiled eaves, boulders, heaps, tyres, rags, cables.

Everything goes through ``Env`` (one mesh per material).  x runs along the street,
y away from the camera, z up; a wall's face looks towards -y.
"""
from __future__ import annotations

import math
import random

import bmesh
import numpy as np
from mathutils import Matrix, Vector, noise

from .rig import V

TAU = 2 * math.pi


def _emit(E, polys, mat, uv='box', tile=None, smooth=False, uvs=None):
    """Add polygons (lists of points); points are shared where they coincide"""
    solid = False
    bm = E._bm(mat, solid)
    if smooth:
        E.smooth(mat, solid)
    seen, vs = {}, []
    for p in polys:
        f = []
        for q in p:
            k = (round(q[0], 4), round(q[1], 4), round(q[2], 4))
            if k not in seen:
                seen[k] = bm.verts.new(q)
                vs.append(seen[k])
            if seen[k] not in f:
                f.append(seen[k])
        if len(f) > 2:
            try:
                bm.faces.new(f)
            except ValueError:
                pass
    return E._finish_piece(bm, vs, mat, uv, Matrix.Identity(4), tile)


# ------------------------------------------------------------------ distance functions (x, z), > 0 inside

def rect(x0, x1, z0, z1):
    return lambda x, z: np.minimum(np.minimum(x - x0, x1 - x), np.minimum(z - z0, z1 - z))


def arch(cx, w, z0, top):
    """An opening of width w with a round top ending at ``top``"""
    r = w / 2
    s = top - r
    return lambda x, z: np.where(z < s, np.minimum(r - np.abs(x - cx), z - z0), r - np.hypot(x - cx, z - s))


def _n(x, z, f, seed):
    it = np.nditer([x, z, None])
    for a, b, o in it:
        o[...] = noise.noise(Vector((float(a) * f, float(b) * f, seed * 7.31)))
    return it.operands[2]


def blob(cx, cz, rx, rz, seed=1, rough=0.35):
    """A ragged hole broken through a wall (cz: its middle; it may reach the ground)"""
    def f(x, z):
        d = 1 - np.sqrt(((x - cx) / rx) ** 2 + ((z - cz) / rz) ** 2)
        step = np.round(z / 0.28) * 0.28                                                  # breaks along the courses
        return (d + rough * 0.5 * _n(x * 1.0, step, 1.1, seed) + rough * 0.35 * _n(x, step, 3.1, seed + 5)) * min(rx, rz)
    return f


def broken_top(h, seed=1, amp=1.2, left=None, right=None, drop=0.0):
    """Ragged upper edge at height h; ``left`` / ``right``: x where the wall ends, ragged too"""
    def f(x, z):
        sx = np.round(x / 0.34) * 0.34
        sz = np.round(z / 0.28) * 0.28
        d = h + amp * (_n(sx, np.zeros_like(x), 0.55, seed) + 0.6 * _n(sx, np.zeros_like(x), 1.9, seed + 3)) - z
        if left is not None:
            d = np.minimum(d, x - left - 0.32 * (1 + _n(np.zeros_like(x), sz, 1.3, seed + 8)) - drop * np.clip(z / h, 0, 1) ** 2)
        if right is not None:
            d = np.minimum(d, right - 0.32 * (1 + _n(np.zeros_like(x), sz, 1.3, seed + 9)) - x - drop * np.clip(z / h, 0, 1) ** 2)
        return d
    return f


def cut(a, *holes):
    return lambda x, z: np.minimum.reduce([a(x, z)] + [-h(x, z) for h in holes])


def both(*fs):
    return lambda x, z: np.minimum.reduce([f(x, z) for f in fs])


# ------------------------------------------------------------------ walls

def wall(E, f, x0, x1, z0, z1, y, depth, mat, edge=None, cell=0.14, tile=None, seed=1, stones=None, back=False, rim_x=0.6, merge=False):
    """The shape f > 0 as a wall with its face at ``y``, ``depth`` thick.  ``stones``: (material,
    test(x, z)) sets loose stones into the broken parts of the edge where the test holds.
    ``merge``: the squares of the flat face made into large pieces (the levels, which have hundreds of walls)"""
    nx, nz = int(math.ceil((x1 - x0) / cell)) + 2, int(math.ceil((z1 - z0) / cell)) + 2
    xs, zs = x0 + (np.arange(nx + 1) - 1) * cell, z0 + (np.arange(nz + 1) - 1) * cell
    X, Z = np.meshgrid(xs, zs)
    D = f(X, Z)
    D = np.minimum(D, np.minimum(np.minimum(X - x0, x1 - X), np.minimum(Z - z0, z1 - Z)))
    D = np.where(np.abs(D) < 1e-4, 1e-4, D)
    bm = bmesh.new()
    vs = {}

    def vert(x, z):
        k = (round(x, 4), round(z, 4))
        if k not in vs:
            vs[k] = bm.verts.new((x, y, z))
        return vs[k]
    rim = []
    for j in range(nz):
        for i in range(nx):
            c = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            d = [D[b, a] for a, b in c]
            if max(d) < 0:
                continue
            poly, marks = [], []
            for k in range(4):
                (a, b), (p, q) = c[k], c[(k + 1) % 4]
                if d[k] > 0:
                    poly.append(vert(xs[a], zs[b]))
                    marks.append(0)
                if (d[k] > 0) != (d[(k + 1) % 4] > 0):
                    t = d[k] / (d[k] - d[(k + 1) % 4])
                    poly.append(vert(xs[a] + (xs[p] - xs[a]) * t, zs[b] + (zs[q] - zs[b]) * t))
                    marks.append(1 if d[k] > 0 else 2)
            u, um = [], []
            for p, m in zip(poly, marks):
                if p not in u:
                    u.append(p)
                    um.append(m)
            if len(u) < 3:
                continue
            try:
                bm.faces.new(u)
            except ValueError:
                continue
            for k in range(len(poly)):
                if marks[k] == 1 and marks[(k + 1) % len(poly)] == 2 and poly[k] != poly[(k + 1) % len(poly)]:
                    rim.append((poly[k].co.copy(), poly[(k + 1) % len(poly)].co.copy()))
    if merge:
        bm.normal_update()                    # (without its normals nothing is ever dissolved)
    bmesh.ops.dissolve_limit(bm, angle_limit=0.02, use_dissolve_boundaries=False, verts=bm.verts, edges=bm.edges)
    front = [[v.co.copy() for v in fc.verts] for fc in bm.faces]
    bm.free()
    _emit(E, front, mat, tile=tile)
    if back:
        _emit(E, [[q + V(0, depth, 0) for q in reversed(p)] for p in front], mat, tile=tile)
    _emit(E, [[b, a, a + V(0, depth, 0), b + V(0, depth, 0)] for a, b in rim], edge or mat, tile=tile,
          uv=lambda c: (c.y, c.z + rim_x * c.x))                                             # runs along the edge whatever its slope
    if stones:
        rnd = random.Random(seed)
        m, test = stones
        acc = 0.0
        for a, b in rim:
            acc += (b - a).length
            p = (a + b) / 2
            if acc > 0.30 and test(p.x, p.z) and z0 + 0.1 < p.z < z1 - 0.05:
                acc = rnd.uniform(-0.18, 0.08)
                dd = min(depth, 0.8)
                block(E, p + V(rnd.uniform(-0.05, 0.05), dd * rnd.uniform(0.25, 0.5) - 0.04, rnd.uniform(-0.05, 0.04)),
                      (rnd.uniform(0.26, 0.5), dd * rnd.uniform(0.7, 1.05) + 0.12, rnd.uniform(0.16, 0.27)), m, rnd, rough=0.16)


def block(E, c, size, mat, rnd, rough=0.08, rot=None, bevel=0.14, tile=None):
    """A hewn stone: a box with knocked-off corners"""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co += Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * rough
    s = min(size)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=s * bevel, segments=1, affect='EDGES', profile=0.5)
    R = Matrix.Identity(3) if rot is None else (Matrix.Rotation(math.radians(rot[2]), 3, 'Z') @ Matrix.Rotation(math.radians(rot[1]), 3, 'Y') @ Matrix.Rotation(math.radians(rot[0]), 3, 'X'))
    off = V(c)
    _emit(E, [[R @ v.co + off for v in f.verts] for f in bm.faces], mat, tile=tile)
    bm.free()


def boulder(E, c, size, mat, rnd, n=15, sink=0.2, tile=None):
    """A broken piece of rock, resting on c"""
    size = (size, size, size) if not isinstance(size, (tuple, list)) else size
    bm = bmesh.new()
    for k in range(n):
        z = 1 - 2 * (k + 0.5) / n
        a = k * 2.399963 + rnd.uniform(-0.4, 0.4)
        r = math.sqrt(max(0, 1 - z * z))
        w = rnd.uniform(0.78, 1.08)
        bm.verts.new((math.cos(a) * r * w, math.sin(a) * r * w, z * w))
    res = bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(14), verts=bm.verts, edges=bm.edges)
    if max(size) > 0.42:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.07, segments=1, affect='EDGES', profile=0.5)
    R = Matrix.Rotation(rnd.uniform(0, TAU), 3, 'Z') @ Matrix.Rotation(rnd.uniform(-0.35, 0.35), 3, 'X')
    S = Matrix.Diagonal(Vector(size) * 0.5)
    pts = {v: R @ (S @ v.co) for v in bm.verts}
    lo = min(p.z for p in pts.values())
    off = V(c) - V(0, 0, lo + size[2] * sink)
    _emit(E, [[pts[v] + off for v in f.verts] for f in bm.faces], mat, tile=tile)
    bm.free()


def boulders(E, c, spread, n, size, mat, rnd, ground=None, keep=None):
    """Rocks strewn about c.  ``ground(x)``: height; ``keep(x, y)``: where they may lie"""
    c = V(c)
    for _ in range(n):
        a, d = rnd.uniform(0, TAU), rnd.random() ** 0.7
        x, y = c.x + math.cos(a) * d * spread[0], c.y + math.sin(a) * d * spread[1]
        if keep and not keep(x, y):
            continue
        s = size[0] + (size[1] - size[0]) * rnd.random() ** 1.8
        boulder(E, (x, y, ground(x) if ground else c.z), (s * rnd.uniform(0.9, 1.4), s * rnd.uniform(0.8, 1.2), s * rnd.uniform(0.55, 0.9)), mat, rnd, n=rnd.choice((10, 12, 15)))


def heap(E, c, rx, ry, h, mat, rnd, stones=None, n=30, seg=(22, 7), ground=None, size=(0.1, 0.34), clear=None):
    """A heap of rubble: a mound with stones lying on it.  ``clear(x, y)``: 0 where the ground must stay free"""
    c = V(c)
    sd = rnd.uniform(0, 99)
    g = ground or (lambda x: c.z)

    def top(x, y):
        r = math.hypot((x - c.x) / rx, (y - c.y) / ry)
        k = max(0.0, 1 - r) ** 1.25 * (1 + 0.45 * noise.noise(Vector((x * 1.3, y * 1.3, sd))) + 0.25 * noise.noise(Vector((x * 3.7, y * 3.7, sd))))
        if clear:
            k *= clear(x, y)
        return g(x) + h * k - 0.03
    P = [[None] * seg[0] for _ in range(seg[1] + 1)]
    for j in range(seg[1] + 1):
        for i in range(seg[0]):
            a = TAU * i / seg[0]
            r = (j / seg[1]) * (1 + 0.14 * noise.noise(Vector((math.cos(a) * 2, math.sin(a) * 2, sd))))
            x, y = c.x + math.cos(a) * rx * r, c.y + math.sin(a) * ry * r
            P[j][i] = Vector((x, y, top(x, y)))
    polys = [[P[0][0], P[1][i], P[1][(i + 1) % seg[0]]] for i in range(seg[0])]
    for j in range(1, seg[1]):
        polys += [[P[j][i], P[j + 1][i], P[j + 1][(i + 1) % seg[0]], P[j][(i + 1) % seg[0]]] for i in range(seg[0])]
    _emit(E, polys, mat, smooth=True)
    for _ in range(n if stones else 0):
        a, d = rnd.uniform(0, TAU), rnd.random() ** 0.55 * 1.02
        x, y = c.x + math.cos(a) * d * rx, c.y + math.sin(a) * d * ry
        if clear and clear(x, y) < 0.5:
            continue
        s = size[0] + (size[1] - size[0]) * rnd.random() ** 2
        boulder(E, (x, y, top(x, y) + 0.02), (s * rnd.uniform(0.9, 1.5), s * rnd.uniform(0.8, 1.2), s * rnd.uniform(0.45, 0.85)), stones, rnd, n=rnd.choice((8, 10, 12)), sink=0.3)
    return top


# ------------------------------------------------------------------ mouldings and stonework

def mould(E, path, profile, y, mat, closed=False, tile=None, smooth=False):
    """Run a profile [(outward, towards the viewer)] along a path of (x, z) points on the wall at y.
    Outward is to the right of the path: run it from right to left over the top (counterclockwise)."""
    n = len(path)
    rows = []
    for i in range(n):
        a = Vector(path[(i - 1) % n] if closed or i else path[0])
        b = Vector(path[(i + 1) % n] if closed or i < n - 1 else path[-1])
        p = Vector(path[i])
        d0, d1 = (p - a), (b - p)
        d0 = d0.normalized() if d0.length > 1e-6 else d1.normalized()
        d1 = d1.normalized() if d1.length > 1e-6 else d0
        t = (d0 + d1).normalized()
        nn = Vector((t.y, -t.x))
        k = 1 / max(0.5, nn.dot(Vector((d0.y, -d0.x))))
        rows.append([Vector((p.x + nn.x * o * k, y - h, p.y + nn.y * o * k)) for o, h in profile])
    polys = []
    for i in range(n if closed else n - 1):
        A, B = rows[i], rows[(i + 1) % n]
        for j in range(len(profile) - 1):
            polys.append([A[j], A[j + 1], B[j + 1], B[j]])
    if not closed:
        polys += [list(reversed(rows[0])), rows[-1]]
    _emit(E, polys, mat, tile=tile, smooth=smooth)


CORNICE = [(0, 0), (0, 0.05), (0.05, 0.07), (0.07, 0.15), (0.13, 0.17), (0.17, 0.26), (0.24, 0.27), (0.24, 0.0)]
BAND = [(0, 0), (0, 0.05), (0.03, 0.09), (0.10, 0.09), (0.13, 0.05), (0.13, 0)]
FRAME = [(0, 0), (0, 0.08), (0.03, 0.10), (0.08, 0.06), (0.11, 0.09), (0.15, 0.06), (0.15, 0)]


def arc(cx, cz, r, a0, a1, n=18):
    """Points from angle a0 to a1 (degrees, 0 = right, 90 = up)"""
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cz + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def quoins(E, x, side, z0, z1, y, mat, rnd, h=0.38, broken=0.15, depth=0.5):
    """Corner stones, long and short in turn.  ``side``: +1 the wall lies to the right of x"""
    z, k = z0, 0
    while z < z1 - h * 0.5:
        hh = h * rnd.uniform(0.85, 1.12)
        w = (0.62 if k % 2 else 0.4) * rnd.uniform(0.9, 1.1)
        if rnd.random() > broken:
            block(E, (x + side * (w / 2 - 0.09), y + depth / 2 - 0.09, z + hh / 2), (w, depth, hh * 0.95), mat, rnd, rough=0.035, bevel=0.12)
        z += hh
        k += 1


def window(E, cx, z, w, h, y, rnd, frame='dressed', boards=0, shutters=None, rag=None, glow=None, depth=0.5, sill=True, dark='void', leaf='shutter'):
    """Dress an opening cut in a wall: reveal, frame, sill; nailed up, shuttered or with rags"""
    x0, x1 = cx - w / 2, cx + w / 2
    E.quad([(x0 - 0.3, y + depth, z - 0.3), (x1 + 0.3, y + depth, z - 0.3), (x1 + 0.3, y + depth, z + h + 0.3), (x0 - 0.3, y + depth, z + h + 0.3)], glow or dark)
    if frame:
        mould(E, [(x1, z), (x0, z), (x0, z + h), (x1, z + h)][::-1], FRAME, y, frame, closed=True)
        if sill:
            block(E, (cx, y - 0.08, z - 0.16), (w + 0.5, 0.34, 0.14), frame, rnd, rough=0.03)
    if boards:
        for k in range(boards):
            zz = z + h * (k + 0.5) / boards + rnd.uniform(-0.06, 0.06)
            E.box((cx + rnd.uniform(-0.06, 0.06), y - 0.13 - 0.01 * k, zz), (w + rnd.uniform(0.3, 0.6), 0.04, rnd.uniform(0.14, 0.2)), 'board', solid=False,
                  rot=(rnd.uniform(-4, 4), rnd.uniform(-13, 13), 0), tile=0.9)
    if shutters:
        for s in shutters:                                                              # (side, opening angle)
            side, ang = s
            hx = x0 if side < 0 else x1
            a = math.radians(ang)
            lw = w / 2
            cxx = hx - side * math.cos(a) * lw / 2
            E.box((cxx, y - 0.06 - math.sin(a) * lw / 2, z + h / 2), (lw * 0.98, 0.045, h * 0.98), leaf, rot=(0, 0, side * ang), solid=False, tile=0.8)
            for dz in (-0.3, 0.3):
                E.box((cxx, y - 0.09 - math.sin(a) * lw / 2, z + h / 2 + dz * h), (lw * 0.95, 0.05, 0.09), leaf, rot=(0, 0, side * ang), solid=False, tile=0.8)
    if rag:
        cloth_strip(E, x0 + 0.02, x1 - 0.02, z + h - 0.03, h * rnd.uniform(0.5, 0.85), y + 0.12, rag, rnd)


def cloth_strip(E, x0, x1, z, length, y, mat, rnd, torn=0.5, n=None, belly=0.06):
    """Torn cloth hanging from a rail"""
    n = n or max(5, int((x1 - x0) / 0.09))
    rows = 6
    L = [length * (1 - torn * rnd.random() ** 1.2) for _ in range(n + 1)]
    ph = rnd.uniform(0, 9)
    P = [[V(x0 + (x1 - x0) * i / n + 0.02 * math.sin(j + i), y + belly * math.sin(i * 1.7 + ph) * (0.3 + j / rows) - 0.02 * j, z - L[i] * j / rows) for i in range(n + 1)] for j in range(rows + 1)]
    _emit(E, [[P[j + 1][i], P[j + 1][i + 1], P[j][i + 1], P[j][i]] for j in range(rows) for i in range(n)], mat, smooth=True)


def drape(E, a, b, sag, width, mat, rnd, n=16, rows=6):
    """A sheet slung between two points, gathered in folds"""
    a, b = V(a), V(b)
    ph = rnd.uniform(0, 9)
    P = []
    for j in range(rows + 1):
        r = []
        for i in range(n + 1):
            t = i / n
            s = sag * (1 + 0.55 * j / rows) * 4 * t * (1 - t)
            w = width * (0.12 + 0.88 * math.sin(math.pi * t) ** 0.8) * j / rows
            r.append(a.lerp(b, t) + V(0, -0.12 * math.sin(j * 2.1 + t * 5 + ph) * math.sin(math.pi * t), -s - w - 0.05 * math.sin(t * 17 + j) * (j / rows)))
        P.append(r)
    _emit(E, [[P[j + 1][i], P[j + 1][i + 1], P[j][i + 1], P[j][i]] for j in range(rows) for i in range(n)], mat, smooth=True)


def portal(E, cx, z, w, h, y, rnd, frame='dressed', door='door', ajar=0.0):
    """The great arched doorway of East City: panelled green doors, a moulded arch on pilasters,
    and a low arched pediment with a crest"""
    r = w / 2
    s = h - r
    yd = y + 0.28
    # leaves: one shape with a joint, panels in relief, the lunette above barred
    wall(E, arch(cx, w + 0.1, z, z + h + 0.05), cx - r - 0.1, cx + r + 0.1, z, z + h + 0.1, yd, 0.06, door, tile=1.2, cell=0.12)
    for side in (-1, 1):
        m = cx + side * r / 2
        pw = r * 0.68
        for (a, b) in ((0.16, 0.30 * s), (0.36 * s, 0.66 * s), (0.72 * s, 0.97 * s)):
            mould(E, [(m + pw / 2, z + a), (m - pw / 2, z + a), (m - pw / 2, z + b), (m + pw / 2, z + b)][::-1], [(0.0, 0.0), (0.0, 0.05), (0.05, 0.05), (0.085, 0.012)], yd, door, closed=True, tile=1.2)
            E.box((m, yd - 0.012, z + (a + b) / 2), (pw * 0.62, 0.05, (b - a) * 0.6), door, solid=False, tile=1.2)
        E.sphere((cx + side * 0.1, yd - 0.07, z + s * 0.5), 0.045, 'brass', segs=(8, 6))
    E.box((cx, yd - 0.03, z + s / 2), (0.07, 0.07, s), door, solid=False, tile=1.2)
    E.box((cx, yd - 0.04, z + s), (w, 0.09, 0.13), door, solid=False, tile=1.2)
    for k in range(1, 6):
        a = math.pi * k / 6
        E.cyl((cx + 0.1 * math.cos(a), yd - 0.03, z + s + 0.07 + 0.1 * math.sin(a)), (cx + (r - 0.02) * math.cos(a), yd - 0.03, z + s + (r - 0.02) * math.sin(a)), 0.022, door, segs=5, solid=False, uv='box')
    # reveal and the arch
    mould(E, arc(cx, z + s, r, 0, 180, 22), [(0, -0.3), (0, 0.06), (0.04, 0.10), (0.12, 0.07), (0.16, 0.13), (0.26, 0.13), (0.30, 0.08), (0.30, 0)], y, frame)
    for side in (-1, 1):
        x = cx + side * r
        E.box_mm((min(x, x + side * 0.30), y - 0.08, z), (max(x, x + side * 0.30), y + 0.3, z + s), frame, solid=False)
        px = cx + side * (r + 0.52)                                                       # pilaster
        E.box((px, y - 0.06, z + s * 0.5 + 0.2), (0.34, 0.24, s + 0.1), frame, solid=False)
        E.box((px, y - 0.10, z + 0.16), (0.46, 0.34, 0.32), frame, solid=False)
        for (dz, ww) in ((s + 0.26, 0.40), (s + 0.34, 0.48), (s + 0.43, 0.56)):
            E.box((px, y - 0.10, z + dz), (ww, 0.30 + (ww - 0.4), 0.085), frame, solid=False)
        E.box((px, y - 0.06, z + s + 0.46 + r * 0.42), (0.34, 0.24, r * 0.84), frame, solid=False)
        mould(E, sorted([(x - side * 0.02, z + s - 0.06), (x + side * 0.34, z + s - 0.06)], reverse=True), BAND, y - 0.06, frame)
    # pediment
    top = z + h + 0.42
    half = r + 0.92
    mould(E, [(cx + half, top), (cx - half, top)], [(0, 0), (0, 0.14), (0.06, 0.18), (0.10, 0.27), (0.18, 0.27), (0.18, 0)], y, frame)
    R = (half ** 2 + 0.62 ** 2) / (2 * 0.62)
    an = math.degrees(math.asin(half / R))
    mould(E, arc(cx, top + 0.62 - R, R, 90 - an, 90 + an, 16), [(0, 0), (0, 0.12), (0.05, 0.16), (0.09, 0.28), (0.18, 0.30), (0.18, 0)], y, frame)
    block(E, (cx, y - 0.1, top + 0.28), (0.5, 0.2, 0.42), frame, rnd, rough=0.03)
    E.torus((cx, y - 0.2, top + 0.29), 0.12, 0.03, frame, axis=(0, 1, 0), segs=14, rsegs=6)
    block(E, (cx, y - 0.14, z + h + 0.2), (0.3, 0.36, 0.5), frame, rnd, rough=0.04)                  # keystone
    for k, (ww, d, hh) in enumerate(((w + 1.3, 0.62, 0.14), (w + 0.7, 0.36, 0.28))):
        block(E, (cx, y - d / 2 + 0.05, z + hh / 2 - 0.02), (ww, d, hh), frame, rnd, rough=0.012, bevel=0.1)


def stone_arch(E, cx, z, w, h, y, rnd, mat='dressed', depth=0.5):
    """A plain doorway: wedge stones round the arch, jambs of rough blocks"""
    r, s = w / 2, h - w / 2
    n = 9
    for k in range(n):
        a = math.pi * (k + 0.5) / n
        block(E, (cx + (r + 0.17) * math.cos(a), y + depth / 2 - 0.1, z + s + (r + 0.17) * math.sin(a)), (0.36 + 0.05 * (k % 2), depth, (math.pi * (r + 0.17) / n) * 0.95), mat, rnd, rough=0.05,
              rot=(0, -math.degrees(a), 0), bevel=0.1)
    for side in (-1, 1):
        zz, k = z, 0
        while zz < z + s - 0.1:
            hh = rnd.uniform(0.26, 0.4)
            ww = 0.42 if k % 2 else 0.3
            block(E, (cx + side * (r + ww / 2 - 0.02), y + depth / 2 - 0.08, zz + hh / 2), (ww, depth, hh * 0.95), mat, rnd, rough=0.05)
            zz += hh
            k += 1


# ------------------------------------------------------------------ roofs, beams, cables

def tiles(E, x0, x1, y, z, depth, rise, rnd, mat='terracotta', pitch=0.2, rows=5, missing=0.07):
    """Roman tiles on a slope that starts at (y, z) and rises to the back"""
    n = max(2, int((x1 - x0) / pitch))
    L = math.hypot(depth, rise) / rows
    u = Vector((0, depth, rise)).normalized()
    nn = Vector((0, -u.z, u.y))
    polys = []
    for j in range(rows):
        for i in range(n):
            if rnd.random() < missing * (1.8 if j == 0 else 0.8):
                continue
            c = Vector((x0 + (i + 0.5) * pitch + rnd.uniform(-0.012, 0.012), y, z)) + u * (j * L - (rnd.uniform(0, 0.06) if j == 0 else 0)) + nn * (0.035 + rnd.uniform(0, 0.012))
            yaw = rnd.uniform(-0.05, 0.05)
            d = (u + Vector((yaw, 0, 0))).normalized() * L * 1.22
            a0, a1 = [], []
            for k in range(6):
                t = math.pi * k / 5
                o = Vector((math.cos(t) * pitch * 0.56, 0, 0)) + nn * math.sin(t) * pitch * 0.46
                a0.append(c + o)
                a1.append(c + o * 0.84 + d + nn * -0.025)
            polys += [[a0[k], a0[k + 1], a1[k + 1], a1[k]][::-1] for k in range(5)]
            polys.append([p for p in a0] if j == 0 else [p for p in a0])
    _emit(E, polys, mat, tile=1.0)
    a, b = V(x0, y + 0.02, z), V(x1, y + 0.02, z)
    _emit(E, [[a, b, b + u * L * rows, a + u * L * rows]], 'under' if 'under' in E.mats else mat)


def beam(E, a, b, s=0.2, mat='beam', roll=0.0):
    a, b = V(a), V(b)
    d = b - a
    q = d.to_track_quat('X', 'Z').to_matrix() @ Matrix.Rotation(roll, 3, 'X')
    m = (a + b) / 2
    h = d.length / 2
    c = [m + q @ Vector((x * h, yy * s / 2, zz * s / 2)) for x in (-1, 1) for yy in (-1, 1) for zz in (-1, 1)]
    F = ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))
    _emit(E, [[c[i] for i in f] for f in F], mat, tile=1.0)


def tube(E, pts, r, mat='cable', segs=6, r2=None):
    """A tube through points"""
    pts = [V(p) for p in pts]
    n = len(pts)
    rings = []
    up = Vector((0, 0.3, 1))
    for i, p in enumerate(pts):
        t = (pts[min(n - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
        a = t.cross(up)
        a = a.normalized() if a.length > 1e-3 else t.cross(Vector((1, 0, 0))).normalized()
        b = t.cross(a)
        rr = r if r2 is None else r + (r2 - r) * i / (n - 1)
        rings.append([p + (a * math.cos(TAU * k / segs) + b * math.sin(TAU * k / segs)) * rr for k in range(segs)])
    polys = [[rings[i][k], rings[i][(k + 1) % segs], rings[i + 1][(k + 1) % segs], rings[i + 1][k]] for i in range(n - 1) for k in range(segs)]
    _emit(E, polys + [rings[0][::-1], rings[-1]], mat, smooth=segs > 5)


def cable(E, a, b, sag=0.6, r=0.02, mat='cable', n=12):
    a, b = V(a), V(b)
    tube(E, [a.lerp(b, i / n) - V(0, 0, sag * 4 * (i / n) * (1 - i / n)) for i in range(n + 1)], r, mat, segs=5)


def loose_cable(E, a, length, rnd, r=0.025, mat='cable', curl=0.5):
    """A torn cable hanging down, curling at the end"""
    a = V(a)
    ph, s = rnd.uniform(0, TAU), rnd.choice((-1, 1))
    tube(E, [a + V(s * curl * (t ** 2.2) * math.sin(ph + t * 4), 0.1 * math.sin(t * 5), -length * (t - 0.25 * t ** 6)) for t in (i / 14 for i in range(15))], r, mat, segs=5)


def tyre(E, c, rnd, mat='rubber', axis=(0, 0, 1), R=0.34, r=0.115):
    """A tyre with side walls and a worn tread"""
    segs = 22
    prof = [(R - r * 0.72, -0.6), (R - r * 0.55, -0.97), (R + r * 0.3, -1.0), (R + r * 0.95, -0.66), (R + r * 0.95, 0.66), (R + r * 0.3, 1.0), (R - r * 0.55, 0.97), (R - r * 0.72, 0.6), (R - r * 0.25, 0.0)]
    q = Vector((0, 0, 1)).rotation_difference(V(axis).normalized()).to_matrix()
    c = V(c)
    rings = []
    for i in range(segs):
        a = TAU * i / segs
        g = 0.05 * r * 3 * (1 if i % 2 else -0.4)
        ring = []
        for k, (rr, z) in enumerate(prof):
            if 3 <= k <= 4:
                rr = rr + g * (1 if k < 4 else -1) * 0.8
            ring.append(c + q @ Vector((math.cos(a) * rr, math.sin(a) * rr, z * r * 0.98)))
        rings.append(ring)
    n = len(prof)
    _emit(E, [[rings[i][k], rings[(i + 1) % segs][k], rings[(i + 1) % segs][(k + 1) % n], rings[i][(k + 1) % n]] for i in range(segs) for k in range(n)], mat, smooth=False)


def tyres(E, c, rnd, n=5, mat='rubber'):
    """A small pile of tyres against something"""
    c = V(c)
    spots = [(-0.46, 0, 0.12, 0), (0.46, 0.06, 0.12, 0), (0.02, 0.08, 0.36, 0), (-0.95, 0.12, 0.42, 1), (0.98, 0.2, 0.42, 1), (0.3, -0.5, 0.12, 0), (0.05, 0.05, 0.6, 0)]
    for (x, y, z, up) in spots[:n]:
        ax = (rnd.uniform(-0.4, 0.4), 1, rnd.uniform(0.25, 0.45)) if up else (rnd.uniform(-0.12, 0.12), rnd.uniform(-0.12, 0.12), 1)
        tyre(E, c + V(x + rnd.uniform(-0.06, 0.06), y + rnd.uniform(-0.05, 0.05), z), rnd, mat, axis=ax)


def planks(E, c, n, rnd, mat='board', length=(1.2, 2.2), ground=None):
    c = V(c)
    for i in range(n):
        L = rnd.uniform(*length)
        a = rnd.uniform(-0.6, 0.6)
        x, y = c.x + rnd.uniform(-0.5, 0.5), c.y + rnd.uniform(-0.25, 0.25)
        dx, dy = math.cos(a) * L / 2, math.sin(a) * L / 2
        g = (lambda q: ground(q)) if ground else (lambda q: c.z)
        E_a, E_b = V(x - dx, y - dy, g(x - dx) + 0.03 + 0.045 * i + rnd.uniform(0, 0.05)), V(x + dx, y + dy, g(x + dx) + 0.03 + 0.045 * i)
        d = E_b - E_a
        E.box((E_a + E_b) / 2, (L, rnd.uniform(0.12, 0.2), 0.035), mat, rot=(rnd.uniform(-5, 5), -math.degrees(math.asin(max(-1, min(1, d.z / d.length)))), math.degrees(a)), solid=False, tile=1.2)
