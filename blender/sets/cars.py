"""Cars for the sets: the police bubble of 1996 (`bubble`), a saloon, a patrol car and a van, as cars are built and not as boxes.

A body is a skin over stations along its length (each a rounded cross-section: how wide, how low, how high),
so it has a bonnet that falls to the nose, a boot, shoulders and a belly. On it the glasshouse (windscreen
raked back, a rear window), a roof, pillars, bumpers, lamps, wheel arches and wheels with hubs.

    cars.car(E, (x, y, z), yaw, kind='saloon', paint='car', glass='car_glass', ...)

A car is made in its own measure (x forward, y left, z up, the ground at 0) and stood in the set by one
matrix, so it can lie on a slope or on its side (``roll``, ``pitch``, degrees). ``wreck``: a wreck - it sits
down on its rims, a wheel is gone, the bonnet stands open.

The materials are the set's: each set paints its cars in its own colours (the names are parameters).
"""
import math

import bmesh
from mathutils import Euler, Matrix, Vector

# kind: length, and the stations of the body (x, half width, bottom, top), the glasshouse (x, half width, top;
# its bottom is the body's top there), the roof's span, where the wheels are, their radius, track
KINDS = {
    'saloon': dict(
        body=[(-2.22, 0.70, 0.40, 0.74), (-2.05, 0.84, 0.28, 0.93), (-1.45, 0.88, 0.22, 0.99), (-0.3, 0.89, 0.2, 1.0),
              (0.75, 0.88, 0.2, 0.98), (1.55, 0.86, 0.23, 0.9), (2.02, 0.82, 0.28, 0.78), (2.2, 0.72, 0.36, 0.66)],
        glass=[(-1.62, 0.76, 0.02), (-1.08, 0.71, 0.4), (0.12, 0.71, 0.43), (0.9, 0.77, 0.02)],
        roof=(-1.1, 0.16, 0.725, 1.4), pillars=(-0.42,), wheels=(-1.36, 1.36), R=0.33, track=0.8),
    'patrol': dict(
        body=[(-2.3, 0.72, 0.42, 0.78), (-2.12, 0.87, 0.3, 0.98), (-1.5, 0.92, 0.24, 1.03), (-0.3, 0.93, 0.22, 1.04),
              (0.8, 0.92, 0.22, 1.02), (1.65, 0.9, 0.25, 0.95), (2.12, 0.86, 0.3, 0.84), (2.3, 0.76, 0.38, 0.72)],
        glass=[(-1.55, 0.79, 0.02), (-1.05, 0.74, 0.4), (0.2, 0.74, 0.43), (0.98, 0.8, 0.02)],
        roof=(-1.07, 0.24, 0.755, 1.44), pillars=(-0.4,), wheels=(-1.42, 1.42), R=0.35, track=0.83, bar=True),
    'van': dict(
        body=[(-2.35, 0.82, 0.4, 1.0), (-2.2, 0.92, 0.3, 1.12), (-1.0, 0.94, 0.26, 1.14), (0.9, 0.94, 0.26, 1.12),
              (1.75, 0.92, 0.28, 1.02), (2.2, 0.88, 0.32, 0.9), (2.35, 0.8, 0.4, 0.78)],
        glass=[(-2.28, 0.86, 0.5), (-2.1, 0.84, 0.82), (1.0, 0.84, 0.84), (1.7, 0.86, 0.02)],
        roof=(-2.2, 1.05, 0.855, 1.94), pillars=(-1.0, 0.1), wheels=(-1.5, 1.45), R=0.36, track=0.85),
}


def _section(x, w, zb, zt, n=14, power=3.2):
    """A rounded cross-section at x: a superellipse between the bottom and the top, flatter below."""
    pts = []
    zc, hz = (zb + zt) / 2, (zt - zb) / 2
    for i in range(n):
        a = math.tau * i / n
        c, s = math.cos(a), math.sin(a)
        p = power if s > 0 else power * 1.6            # a rounder shoulder than sill
        y = w * math.copysign(abs(c) ** (2 / p), c)
        z = zc + hz * math.copysign(abs(s) ** (2 / p), s)
        pts.append((x, y, z))
    return pts


def _loft(E, mat, stations, M, n=14, power=3.2, smooth=True):
    """A skin over cross-sections, closed at both ends."""
    bm = E._bm(mat, False)
    rings = [[bm.verts.new(p) for p in _section(*st, n=n, power=power)] for st in stations]
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            f = bm.faces.new((a[i], a[j], b[j], b[i]))
            f.smooth = smooth
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    verts = [v for r in rings for v in r]
    # (the skin was wound for x growing: seen from outside it must turn the other way)
    E._finish_piece(bm, verts, mat, 'box', M, flip=True)
    if smooth:
        E.smooth(mat, False)


def _box(E, mat, lo, hi, M):
    bm = E._bm(mat, False)
    vs = bmesh.ops.create_cube(bm, size=1.0)['verts']
    lo, hi = Vector(lo), Vector(hi)
    S = Matrix.Translation((lo + hi) / 2) @ Matrix.Diagonal(Vector((*(hi - lo), 1)))
    E._finish_piece(bm, vs, mat, 'box', M @ S)


def _wheel(E, mats, at, R, wide, M, side):
    """A tyre with a rounded shoulder, a hub cap in it and the dark of the arch behind."""
    x, y, z = at
    bm = E._bm(mats['tyre'], False)
    n = 18
    prof = [(R * 0.62, -wide / 2), (R * 0.93, -wide / 2), (R, -wide * 0.3), (R, wide * 0.3), (R * 0.93, wide / 2), (R * 0.62, wide / 2)]
    rings = []
    for r, dy in prof:
        rings.append([bm.verts.new((x + r * math.cos(math.tau * i / n), y + dy, z + r * math.sin(math.tau * i / n))) for i in range(n)])
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], b[i], b[j], a[j])).smooth = True
    E._finish_piece(bm, [v for r in rings for v in r], mats['tyre'], 'box', M)
    E.smooth(mats['tyre'], False)
    # the hub: a shallow dish on the outside
    bm = E._bm(mats['hub'], False)
    oy = y + side * wide / 2
    c = bm.verts.new((x, oy + side * 0.03, z))
    rim = [bm.verts.new((x + R * 0.62 * math.cos(math.tau * i / n), oy - side * 0.01, z + R * 0.62 * math.sin(math.tau * i / n))) for i in range(n)]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((c, rim[j], rim[i]) if side > 0 else (c, rim[i], rim[j]))
    E._finish_piece(bm, [c] + rim, mats['hub'], 'box', M)


def car(E, at, yaw=0.0, kind='saloon', paint='car', glass='car_glass', tyre='tyre', dark='car_dark', hub='car_hub',
        lamp='car_lamp', tail='car_tail', bar=('car_bar_red', 'car_bar_blue'), roll=0.0, pitch=0.0, wreck=False, scale=1.0):
    """One car standing at ``at`` (the ground under its middle), its nose towards ``yaw`` (degrees, 0 = +x)."""
    K = KINDS[kind]
    mats = dict(tyre=tyre, hub=hub)
    R = K['R']
    sit = -0.09 if wreck else 0.0                       # a wreck is down on its springs
    M = (Matrix.Translation(Vector(at)) @ Euler((math.radians(roll), math.radians(pitch), math.radians(yaw))).to_matrix().to_4x4()
         @ Matrix.Diagonal(Vector((scale, scale, scale, 1))) @ Matrix.Translation((0, 0, sit)))
    body = K['body']
    _loft(E, paint, body, M)

    # the top of the body at x (between its stations)
    def top(x):
        for (x0, _, _, t0), (x1, _, _, t1) in zip(body, body[1:]):
            if x0 <= x <= x1:
                return t0 + (t1 - t0) * (x - x0) / (x1 - x0)
        return body[-1][3]

    # the glasshouse: its foot sunk a little into the body, raked at both ends
    _loft(E, glass, [(x, w, top(x) - 0.06, top(x) + h) for x, w, h in K['glass']], M, power=4.0)
    x0, x1, rw, rz = K['roof']
    _loft(E, paint, [(x0 - 0.05, rw * 0.96, rz - 0.035, rz + 0.02), (x0 + 0.2, rw, rz - 0.03, rz + 0.045),
                     (x1 - 0.2, rw, rz - 0.03, rz + 0.045), (x1 + 0.05, rw * 0.96, rz - 0.035, rz + 0.02)], M, power=5.0)
    for px in K['pillars']:
        for s in (-1, 1):
            _box(E, paint, (px - 0.05, s * rw - 0.03, top(px) - 0.02), (px + 0.05, s * rw + 0.03, rz), M)
    # bumpers, lamps
    nose, tailx = body[-1], body[0]
    _loft(E, dark, [(nose[0] - 0.1, nose[1] + 0.1, nose[2] - 0.02, nose[2] + 0.14), (nose[0] + 0.07, nose[1] + 0.02, nose[2], nose[2] + 0.12)], M, n=10)
    _loft(E, dark, [(tailx[0] - 0.07, tailx[1] + 0.02, tailx[2], tailx[2] + 0.12), (tailx[0] + 0.1, tailx[1] + 0.12, tailx[2] - 0.02, tailx[2] + 0.14)], M, n=10)
    for s in (-1, 1):
        y = s * (nose[1] - 0.2)
        _loft(E, lamp, [(nose[0] - 0.02, 0.14, nose[3] - 0.17, nose[3] - 0.04), (nose[0] + 0.035, 0.11, nose[3] - 0.15, nose[3] - 0.06)],
              M @ Matrix.Translation((0, y, 0)), n=10)
        _box(E, tail, (tailx[0] - 0.03, s * (tailx[1] - 0.14) - 0.13, tailx[3] - 0.17), (tailx[0] + 0.03, s * (tailx[1] - 0.14) + 0.13, tailx[3] - 0.06), M)
    # the grille between the lamps
    _box(E, dark, (nose[0] - 0.01, -(nose[1] - 0.4), nose[3] - 0.16), (nose[0] + 0.03, nose[1] - 0.4, nose[3] - 0.06), M)
    # wheels: the dark of the arch, the tyre, the hub
    for i, wx in enumerate(K['wheels']):
        for s in (-1, 1):
            if wreck and i == 1 and s == 1:
                continue                                   # one wheel gone
            wz = R - sit if not wreck else R * 0.86 - sit
            bw = max(w for x, w, _, _ in body if abs(x - wx) < 1.2)
            _wheel(E, mats, (wx, s * (K['track'] + 0.02), wz), R, 0.21, M, s)
            # the arch: a dark half disc on the flank behind the wheel
            bm = E._bm(dark, False)
            n = 12
            c = bm.verts.new((wx, s * (bw + 0.004), R + 0.02))
            rim = [bm.verts.new((wx + (R + 0.1) * math.cos(math.pi * k / n), s * (bw + 0.004), R + 0.02 + (R + 0.1) * math.sin(math.pi * k / n) * 0.9)) for k in range(n + 1)]
            for k in range(n):
                bm.faces.new((c, rim[k], rim[k + 1]) if s < 0 else (c, rim[k + 1], rim[k]))
            E._finish_piece(bm, [c] + rim, dark, 'box', M)
    if K.get('bar'):
        _box(E, dark, (x0 + 0.42, -0.5, rz + 0.04), (x0 + 0.62, 0.5, rz + 0.08), M)
        _loft(E, bar[0], [(x0 + 0.4, 0.2, rz + 0.07, rz + 0.2), (x0 + 0.64, 0.2, rz + 0.07, rz + 0.2)], M @ Matrix.Translation((0, 0.27, 0)), n=10)
        _loft(E, bar[1], [(x0 + 0.4, 0.2, rz + 0.07, rz + 0.2), (x0 + 0.64, 0.2, rz + 0.07, rz + 0.2)], M @ Matrix.Translation((0, -0.27, 0)), n=10)
    if wreck:
        # the bonnet stands open: a panel hinged at the scuttle
        hx = K['glass'][-1][0] + 0.05
        H = M @ Matrix.Translation((hx, 0, top(hx) + 0.02)) @ Euler((0, math.radians(-38), 0)).to_matrix().to_4x4()
        _loft(E, paint, [(0.0, nose[1] * 0.98, -0.02, 0.02), (nose[0] - hx - 0.25, nose[1] * 0.9, -0.02, 0.02)], H, n=10, power=6.0)


def _sweep(E, mat, path, M, n=10):
    """A tube through points (x, y, z, radius across y, radius in the plane of the path), closed at both ends."""
    bm = E._bm(mat, False)
    P = [Vector(p[:3]) for p in path]
    rings = []
    for i, p in enumerate(path):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        side = Vector((0, 1, 0))
        side = (side - d * d.dot(side)).normalized()
        up = d.cross(side)
        rings.append([bm.verts.new(P[i] + side * (p[3] * math.cos(math.tau * k / n)) + up * (p[4] * math.sin(math.tau * k / n))) for k in range(n)])
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k])).smooth = True
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    E._finish_piece(bm, [v for r in rings for v in r], mat, 'box', M)
    E.smooth(mat, False)


def bubble(E, at, yaw=0.0, paint='car', glass='car_glass', tyre='tyre', dark='car_dark', hub='car_hub', lamp='car_bar_red', roll=0.0, pitch=0.0, scale=1.0):
    """The police car of 1996's future (gSEQ8_BACK): short and tall, a rounded bubble of a cab that is nearly all black
    glass, one pale curved pillar between the windscreen and the side window, a low blunt nose, great round wings standing
    off the body over the wheels, everything under the sills black, and two red balls of lamps on the corners of the roof."""
    M = (Matrix.Translation(Vector(at)) @ Euler((math.radians(roll), math.radians(pitch), math.radians(yaw))).to_matrix().to_4x4() @ Matrix.Diagonal(Vector((scale, scale, scale, 1))))
    # the skirt, and the body on it
    _loft(E, dark, [(-1.72, 0.66, 0.13, 0.46), (-1.5, 0.84, 0.10, 0.46), (1.3, 0.82, 0.10, 0.42), (1.68, 0.62, 0.14, 0.40)], M, n=16)
    _loft(E, paint, [(-1.78, 0.52, 0.52, 0.86), (-1.66, 0.72, 0.40, 1.06), (-1.2, 0.84, 0.36, 1.20), (-0.4, 0.87, 0.36, 1.18), (0.4, 0.86, 0.36, 1.02), (1.0, 0.82, 0.36, 0.84),
                     (1.45, 0.74, 0.37, 0.72), (1.70, 0.56, 0.40, 0.60)], M, n=20, power=2.7)
    # the cab: the shell behind and over, the glass in front and at the sides
    _loft(E, paint, [(-1.52, 0.44, 0.9, 1.16), (-1.36, 0.58, 0.9, 1.52), (-1.0, 0.67, 0.9, 1.80), (-0.55, 0.70, 0.9, 1.93), (-0.12, 0.67, 0.9, 1.92), (0.10, 0.60, 0.9, 1.84)], M, n=20, power=2.6)
    _loft(E, glass, [(-1.02, 0.60, 1.10, 1.46), (-0.86, 0.71, 1.02, 1.64), (-0.45, 0.735, 0.98, 1.74), (-0.05, 0.725, 0.94, 1.76), (0.14, 0.69, 0.90, 1.79), (0.50, 0.65, 0.82, 1.50), (0.85, 0.59, 0.74, 1.14),
                     (1.10, 0.50, 0.70, 0.87)], M, n=20, power=2.7)
    for s in (-1, 1):
        # the pillar, bowed, from the lamp on the roof down to the wing
        _sweep(E, paint, [(-0.06, s * 0.52, 1.86, 0.050, 0.055), (0.10, s * 0.64, 1.70, 0.045, 0.055), (0.24, s * 0.71, 1.48, 0.040, 0.055), (0.36, s * 0.75, 1.24, 0.040, 0.06), (0.44, s * 0.77, 0.98, 0.045, 0.07)], M)
        # the wings: fat arches standing off the flanks
        for wx, R in ((1.02, 0.50), (-1.06, 0.52)):
            _sweep(E, paint, [(wx + R * math.cos(a), s * 0.86, 0.42 + R * math.sin(a), 0.15, 0.085) for a in [math.radians(q) for q in range(-8, 189, 14)]], M, n=12)
            _wheel(E, dict(tyre=tyre, hub=hub), (wx, s * 0.86, 0.38), 0.38, 0.24, M, s)
        # (between them, under the door, the sill)
        _sweep(E, paint, [(0.52, s * 0.90, 0.42, 0.08, 0.07), (-0.54, s * 0.90, 0.42, 0.08, 0.07)], M)
        # the lamps, each on its foot
        _sweep(E, dark, [(-0.10, s * 0.44, 1.86, 0.05, 0.05), (-0.08, s * 0.46, 1.98, 0.05, 0.05)], M)
        _loft(E, lamp, [(-0.08 + 0.125 * math.cos(a), max(0.012, 0.125 * math.sin(a)), 2.06 - max(0.012, 0.115 * math.sin(a)), 2.06 + max(0.012, 0.115 * math.sin(a)))
                        for a in [math.pi * (1 - k / 6) for k in range(7)]], M @ Matrix.Translation((0, s * 0.46, 0)), n=12, power=2.0)
        _box(E, hub, (1.60, s * 0.36 - 0.10, 0.50), (1.68, s * 0.36 + 0.10, 0.58), M)
