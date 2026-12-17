"""Reusable body pieces: heads, faces, hands, feet, hair."""
from __future__ import annotations

import math

from mathutils import Matrix, Vector

from .rig import V
from .shapes import Builder, bm_cone, bm_cyl, bm_sphere, bm_torus, bm_tube


def hand(B: Builder, mat='skin', size=1.0, thumb=True, fist=0.0, knuckles=None):
    """Mitten hand on hand.L/fingers.L (mirrored). ``fist`` curls the fingers block."""
    x, y, z = B.axes('hand.L')
    k = size
    B.bell('hand.L', 0.45, (0.024 * k, 0.052 * k, 0.046 * k), mat)
    B.bell('fingers.L', 0.42 - 0.1 * fist, (0.021 * k, 0.05 * k * (1 - 0.3 * fist), 0.043 * k), mat,
           tilt=(25 * fist, 0, 0))
    if knuckles:
        B.bell('hand.L', 0.85, (0.026 * k, 0.025 * k, 0.047 * k), knuckles)
    if thumb:
        a = B.at('hand.L', 0.2) + z * 0.032 * k - x * 0.008 * k
        b = a + (y * 0.6 + z * 0.55 - x * 0.25).normalized() * 0.06 * k
        B.cone(a, b, 0.017 * k, 0.012 * k, mat, {'hand.L': 1.0}, sym=True, segs=12)


def shoe(B: Builder, mat='shoe', sole='sole', size=1.0, height=1.0, width=1.0, toe_mat=None):
    s = B.s
    ank = s.head('foot.L')
    toe = s.tail('toe.L')
    ball = s.head('toe.L')
    k = size
    # ankle / collar
    B.ell(ank + V(0, 0.0, 0.0), (0.052 * k * width, 0.06 * k, 0.06 * k * height), mat, {'foot.L': 0.7, 'shin.L': 0.3}, sym=True)
    mid = ank.lerp(ball, 0.5)
    B.ell(V(mid.x, mid.y, 0.05 * height), (0.056 * k * width, 0.10 * k, 0.05 * k * height), mat, 'foot.L', sym=True)
    B.ell(V(ball.x, (ball.y + toe.y) / 2 + 0.01, 0.042 * height), (0.054 * k * width, 0.075 * k, 0.04 * k * height), toe_mat or mat, 'toe.L', sym=True)
    if sole:
        B.ell(V(mid.x, (ank.y + toe.y) / 2 - 0.005, 0.018), (0.062 * k * width, 0.155 * k, 0.02), sole,
              {'foot.L': 0.6, 'toe.L': 0.4}, sym=True)


def bare_foot(B: Builder, mat='skin', size=1.0, toes=True, nail=None):
    s = B.s
    ank = s.head('foot.L')
    ball = s.head('toe.L')
    toe = s.tail('toe.L')
    k = size
    B.ell(ank, (0.05 * k, 0.055 * k, 0.06 * k), mat, {'foot.L': 0.6, 'shin.L': 0.4}, sym=True)
    mid = ank.lerp(ball, 0.45)
    B.ell(V(mid.x, mid.y, 0.04), (0.058 * k, 0.11 * k, 0.04 * k), mat, 'foot.L', sym=True)
    if toes:
        for i, dx in enumerate((-0.03, -0.01, 0.01, 0.028)):
            r = (0.016 if i == 0 else 0.013) * k
            p = V(ball.x + dx * k, toe.y + 0.02 + abs(dx) * 0.6, 0.02)
            B.ell(p, (r, r * 1.4, r), mat, 'toe.L', sym=True, segs=(10, 8))
    else:
        B.ell(V(ball.x, (ball.y + toe.y) / 2, 0.03), (0.056 * k, 0.06 * k, 0.03 * k), mat, 'toe.L', sym=True)


def head(B: Builder, c, r=(0.092, 0.108, 0.122), mat='skin', jaw=(0.072, 0.075, 0.055), jaw_off=(0, -0.03, -0.075),
         nose=(0.012, 0.018, 0.022), nose_off=None, ears=True, chin=None, brow=True):
    c = V(c)
    B.ell(c, r, mat, 'head')
    if jaw:
        B.ell(c + V(jaw_off), jaw, mat, 'head')
    if chin:
        B.ell(c + V(0, -0.075, -0.11), chin, mat, 'head')
    if brow:
        B.ell(c + V(0, -r[1] * 0.78, r[2] * 0.12), (r[0] * 0.8, 0.03, 0.025), mat, 'head')
    if nose:
        no = V(nose_off) if nose_off else V(0, -r[1] - 0.002, -r[2] * 0.32)
        B.ell(c + no, nose, mat, 'head', rot=(-15, 0, 0))
    if ears:
        B.ell(c + V(r[0] * 0.98, 0.005, -0.01), (0.014, 0.026, 0.034), mat, 'head', sym=True)


def eyes(B: Builder, c, spacing=0.036, y=None, z=0.0, size=(0.013, 0.006, 0.008), mat='eye', white=None,
         white_size=None, brow_mat=None, brow_angle=12.0, rhead=0.108):
    """Two eyes (and optional brows) as rigid parts on the head."""
    c = V(c)
    y = -rhead * 0.93 if y is None else y

    def build(bm, uv):
        vs = []
        p = c + V(spacing, y, z)
        if white:
            ws = white_size or (size[0] * 1.5, size[1] * 0.8, size[2] * 1.6)
            vs += bm_sphere(bm, p + V(0, 0.001, 0), ws, (10, 6))
        vs += bm_sphere(bm, p + V(0, -0.002 if white else 0, 0), size, (10, 6))
        return vs

    if white:
        def build_white(bm, uv):
            ws = white_size or (size[0] * 1.5, size[1] * 0.8, size[2] * 1.6)
            return bm_sphere(bm, c + V(spacing, y + 0.001, z), ws, (10, 6))

        def build_pupil(bm, uv):
            return bm_sphere(bm, c + V(spacing, y - 0.004, z), size, (10, 6))

        B.part(build_white, white, 'head', sym=True)
        B.part(build_pupil, mat, 'head', sym=True)
    else:
        B.part(build, mat, 'head', sym=True)
    if brow_mat:
        def bbuild(bm, uv):
            p = c + V(spacing, y - 0.002, z + 0.022)
            a = math.radians(brow_angle)
            d = V(math.cos(a), 0, -math.sin(a)) * 0.022
            return bm_tube(bm, [p - d, p + d], [0.006, 0.004], segs=6)
        B.part(bbuild, brow_mat, 'head', sym=True)


def spikes(B: Builder, root, dirs, length, radius, mat, bone='head', segs=6, curve=None):
    """Hair spikes: cones from root points along directions."""
    def build(bm, uv):
        vs = []
        for (p, d, ln, r) in zip(root, dirs, length, radius):
            p = V(p)
            d = V(d).normalized()
            if curve:
                pts = [p + d * ln * i / 3 + V(curve) * (ln * (i / 3) ** 2) for i in range(4)]
                vs += bm_tube(bm, pts, [r, r * 0.66, r * 0.33, 0.0005], segs=segs)
            else:
                vs += bm_cone(bm, p, p + d * ln, r, segs)
        return vs

    B.part(build, mat, bone, smooth=False)


def ring_points(center, radius, n, start=0.0, end=360.0, axis='z'):
    out = []
    for i in range(n):
        a = math.radians(start + (end - start) * i / max(n - 1, 1))
        if axis == 'z':
            out.append(V(center) + V(math.cos(a) * radius, math.sin(a) * radius, 0))
    return out


def torso_weights(s):
    """Weight callback for things worn on the torso (straps, belts, vests)."""
    zc = s.head('chest').z
    zs = s.head('spine').z
    zh = s.head('hips').z

    def w(co):
        z = co.z
        if z >= zc:
            return {'chest': 1.0}
        if z >= zs:
            t = (z - zs) / max(zc - zs, 1e-3)
            return {'chest': t, 'spine': 1 - t}
        if z >= zh - 0.05:
            t = (z - (zh - 0.05)) / max(zs - zh + 0.05, 1e-3)
            return {'spine': t, 'hips': 1 - t}
        return {'hips': 1.0}
    return w


def strap(B: Builder, points, r, mat, weights=None, sym=False, segs=6):
    def build(bm, uv):
        return bm_tube(bm, points, r, segs=segs)
    B.part(build, mat, weights or torso_weights(B.s), sym=sym, smooth=True)


def ellipse_loop(c, rx, ry, n=24, z=None):
    c = V(c)
    return [V(c.x + math.cos(2 * math.pi * i / n) * rx, c.y + math.sin(2 * math.pi * i / n) * ry, c.z if z is None else z)
            for i in range(n + 1)]


def band(B: Builder, c, rx, ry, r, mat, weights, n=24):
    """A closed ring (belt, bangle) as a tube loop."""
    def build(bm, uv):
        return bm_tube(bm, ellipse_loop(c, rx, ry, n), r, segs=6, cap=False)
    B.part(build, mat, weights, smooth=True)


def chain_weights(points, bones, base_bone):
    """Weight callback for geometry following a bone chain (braids, tails)."""
    pts = [V(p) for p in points]

    def w(co):
        best, bu = 1e9, 0.0
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            ab = b - a
            t = max(0.0, min(1.0, (co - a).dot(ab) / max(ab.dot(ab), 1e-9)))
            d = (a + ab * t - co).length
            if d < best:
                best, bu = d, i + t
        i = min(int(bu), len(bones) - 1)
        f = bu - i
        out = {bones[i]: 1.0 - 0.5 * max(0.0, f - 0.5)}
        if f > 0.5 and i + 1 < len(bones):
            out[bones[i + 1]] = 0.5 * (f - 0.5)
        if bu < 0.25:
            out = {base_bone: 0.5 - bu * 2, bones[0]: 0.5 + bu * 2}
        return out
    return w


def chain_tube(B: Builder, points, radii, mat, bones, base_bone, segs=8, ellipse=None):
    def build(bm, uv):
        return bm_tube(bm, points, radii, segs=segs, ellipse=ellipse)
    B.part(build, mat, chain_weights(points, bones, base_bone), smooth=True)


def face(B: Builder, c, skin='skin', name='face', width=0.2, height=0.25, front=0.15, **paint):
    """Painted face: returns a material function for head volumes (front -> face texture).

    The texture covers ``width`` x ``height`` meters of the front of the head; v = 0.5 is
    1.5 cm below the head centre ``c`` (just under the eye line)."""
    from .paint import face_texture
    c = V(c)
    base = B.materials[skin]
    col = tuple(base.diffuse_color)
    import colorsys
    to_hex = lambda v: '#%02x%02x%02x' % tuple(int(max(0, min(1, x ** (1 / 2.2))) * 255) for x in v[:3])
    hx = base.get('hex') or to_hex(col)
    paint.setdefault('skin', hx)
    from .paint import rgb
    paint.setdefault('shade', '#%02x%02x%02x' % tuple(int(x * 255 * 0.62) for x in rgb(hx)))
    img = face_texture(name + '_tex', **paint)
    B.add_material(name, color='#ffffff', image=img, roughness=0.7)
    B.project(name, c + V(0, 0, -0.015), (1, 0, 0), (0, 0, 1), width, height)

    def mat(p, _c=c):
        d = V(p) - _c
        if d.y < -front * 0.4 and abs(d.x) < width * 0.48 and d.z < height * 0.46:
            return name
        return skin
    return mat


def clump(B: Builder, strands, mat, weights='head', segs=7, flat=0.55):
    """Anime hair clumps: each strand is (points, root_radius); tapers to a point."""
    def build(bm, uv):
        vs = []
        for pts, r in strands:
            n = len(pts)
            radii = [r * (1 - i / (n - 1)) ** 0.8 + 0.0008 for i in range(n)]
            vs += bm_tube(bm, [V(p) for p in pts], radii, segs=segs, ellipse=(1.0, flat))
        return vs
    B.part(build, mat, weights, smooth=True)


def curve(a, b, bend=(0, 0, 0), n=5):
    """Points along a quadratic curve from a to b, bulging by ``bend`` at the middle."""
    a, b, m = V(a), V(b), V(bend)
    out = []
    for i in range(n):
        t = i / (n - 1)
        out.append(a.lerp(b, t) + m * (4 * t * (1 - t)))
    return out
