"""What hangs on them and what they hold: Sigurd's mug and his small chains."""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from core3d.people import edge, one
from core3d.sculpt import Fn, Field, Path


def links(name, pts, r=0.0085, wire=0.0024, seg=(10, 5), keys=()):
    """A chain along a line of points: small rings, every other one turned a quarter; ``keys`` hang at its end."""
    P = [Vector(p) for p in pts]
    d = [0.0]
    for a, b in zip(P, P[1:]):
        d.append(d[-1] + (b - a).length)
    n = max(2, round(d[-1] / (2 * (r - wire) * 1.12)))
    bm = bmesh.new()

    def ring(at, way, turn, r, wire, long=1.35):
        way = way.normalized()
        s = way.cross(Vector((0, 0, 1)) if abs(way.z) < 0.9 else Vector((0, 1, 0))).normalized()
        s = Matrix.Rotation(turn, 3, way) @ s
        n_ = way.cross(s)
        V = []
        for i in range(seg[0]):
            a = 2 * math.pi * i / seg[0]
            o = way * math.cos(a) * long + s * math.sin(a)
            c = at + o * r
            o = o.normalized()
            V.append([bm.verts.new(c + (o * math.cos(b) + n_ * math.sin(b)) * wire) for b in (2 * math.pi * j / seg[1] for j in range(seg[1]))])
        for i in range(seg[0]):
            for j in range(seg[1]):
                A, B = V[i], V[(i + 1) % seg[0]]
                bm.faces.new((A[j], A[(j + 1) % seg[1]], B[(j + 1) % seg[1]], B[j]))
    for i in range(n + 1):
        q = d[-1] * i / n
        k = min(len(P) - 2, max(0, int(np.searchsorted(d, q)) - 1))
        u = (q - d[k]) / max(1e-9, d[k + 1] - d[k])
        ring(P[k].lerp(P[k + 1], u), P[k + 1] - P[k], math.pi / 2 * (i % 2) + 0.4, r, wire)
    if keys:
        e = P[-1]
        ring(e + Vector((0, 0, -0.014)), Vector((0, 0, 1)), 0.3, 0.016, 0.0024, 1.0)
        for a in keys:                                       # a key: a round head and a bit
            M = Matrix.Translation(e + Vector((0, 0, -0.030))) @ Matrix.Rotation(a, 4, 'Y') @ Matrix.Rotation(a * 1.5, 4, 'Z')
            for c, h in (((0, 0, -0.013), (0.011, 0.0022, 0.011)), ((0, 0, -0.040), (0.0040, 0.0020, 0.020)), ((0.006, 0, -0.053), (0.005, 0.0020, 0.0035))):
                bmesh.ops.create_cube(bm, size=2.0, matrix=M @ Matrix.Translation(c) @ Matrix.Diagonal((*h, 1)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def sag(a, b, drop, n=12, out=(0, 0, 0)):
    a, b, o = Vector(a), Vector(b), Vector(out)
    return [a.lerp(b, i / n) + (Vector((0, 0, -drop)) + o) * (4 * (i / n) * (1 - i / n)) for i in range(n + 1)]


def chains(p):
    """From the front loop of his belt to the pocket behind, two of them; keys at his other hip; one round his neck."""
    L = p.leg
    g = p.girth
    x = 0.100 + 0.040 * g
    front, back = (x * 0.78, -0.085 - 0.020 * g, 0.862 + L), (x * 0.86, 0.105 + 0.012 * g, 0.845 + L)

    def swing(P):
        """The lower they hang, the more they go with the leg"""
        z = P[:, 2] - L
        k = np.clip((0.86 - z) / 0.16, 0, 1) * 0.55
        s = 'L' if P[:, 0].mean() > 0 else 'R'
        return {'hips': 1 - k, f'thigh.{s}': k}
    grey = p.flat('steel')
    neck = p.neck / 100
    ringpts = [(math.sin(a) * (neck + 0.030), 0.004 - math.cos(a) * (neck + 0.040), 1.236 + L - 0.075 * (0.5 + 0.5 * math.cos(a))) for a in np.linspace(-2.2, 2.2, 23)]
    return [
        ('chain1', lambda: links('chain1', sag(front, back, 0.115, out=(0.050, 0, 0)), 0.0105, 0.0030), 0, 0.6, grey, swing, 'body', False),
        ('chain2', lambda: links('chain2', sag(front, back, 0.175, out=(0.058, 0, 0)), 0.0085, 0.0025), 0, 0.6, grey, swing, 'body', False),
        ('keys', lambda: links('keys', [(-x * 0.86, -0.082 - 0.020 * g, 0.858 + L), (-x * 0.90, -0.098 - 0.020 * g, 0.765 + L)], 0.0085, 0.0025, keys=(-0.45, 0.05, 0.5)), 0, 0.7, grey, swing, 'body', False),
        ('neckchain', lambda: links('neckchain', ringpts, 0.0070, 0.0023), 0, 0.6, grey, one('chest'), 'body', False),
    ]


MUG = 0.185, 0.150           # where its middle lies in his right hand: along it, out of the palm (in the hand's own measure)


def mug(p):
    """White, a red heart on it, half full of coffee. His fingers go round it; a part of its own (``Sigurd_mug``): it is gone while it flies."""
    H = p.HAND
    c, up, out = H.pt(MUG[0], 0.045, MUG[1]), H.t, (H.n * 0.75 - H.d * 0.66).normalized()       # (the handle: away from palm and fingers)
    mx = lambda v: np.array((-v.x, v.y, v.z))
    c, up, out = mx(c), mx(up), mx(out)
    side = np.cross(up, out)
    R, Hh = 0.054, 0.066

    def at(x, y, z):
        q = [x - c[0], y - c[1], z - c[2]]
        return [q[0] * a[0] + q[1] * a[1] + q[2] * a[2] for a in (up, out, side)]

    def sd(x, y, z):
        u, o, s = at(x, y, z)
        r = np.hypot(o, s)
        cup = np.maximum(r - R, np.abs(u) - Hh)
        hole = np.maximum(r - R + 0.006, 0.030 - u)
        h = np.hypot(np.hypot(o - R - 0.004, u * 0.85) - 0.034, s) - 0.0090
        return np.minimum(np.maximum(cup, -hole), np.maximum(h, R - 0.004 - r))
    F = Field(c - 0.13, c + 0.13, 0.0036, reach=0.03)
    F.add(Fn(sd, F.lo, F.lo + F.n * F.v))

    def paint(P, cr):
        u, o, s = at(*P.T)
        r = np.hypot(o, s)
        a = p.C(len(P), 'white')
        a.lay('steel_d', edge(np.abs(np.abs(u) - Hh) - 0.0022, 0.0006))
        a.lay('black', edge(r - R + 0.004, 0.0006) * (u > 0.0) * (u < Hh - 0.002))
        a.lay('hair_dark', edge(r - R + 0.007, 0.0006) * (u > 0.0) * (u < 0.038))
        w = 2 * math.pi / 3                                  # hearts, wherever one looks from but at the handle
        x, y = np.abs(((np.arctan2(s, o) % w) - w / 2) * R), u - 0.012
        on = (r > R - 0.005) & (r < R + 0.004) & (np.abs(u) < Hh - 0.004)
        a.lay('heart', on * edge(np.hypot(x - 0.0130, y - 0.010) - 0.0165, 0.0007))
        a.lay('heart', on * edge(np.maximum(x * 0.76 - (y + 0.028) * 0.64, y - 0.006), 0.0007))
        return a.a
    return [('mug', F, 900, 1.2, paint, one('hand.R'), 'body', False, 'mug')]


def cucumber(p):
    """A big green cucumber with a gentle bend, held upright in the right hand; a part of its own (``Badla_cucumber``): it is gone while it flies."""
    H = p.HAND
    c, up, out = H.pt(MUG[0], 0.045, MUG[1]), H.t, (H.n * 0.75 - H.d * 0.66).normalized()
    mx = lambda v: np.array((-v.x, v.y, v.z))
    c, up, out = mx(c), mx(up), mx(out)
    side = np.cross(up, out)
    R, LO, HI = 0.056, -0.10, 0.48
    MID = (LO + HI) / 2

    def at(x, y, z):
        q = [x - c[0], y - c[1], z - c[2]]
        return [q[0] * a[0] + q[1] * a[1] + q[2] * a[2] for a in (up, out, side)]

    def sd(x, y, z):
        u, o, s = at(x, y, z)
        o = o - 0.55 * (u - MID) ** 2                                              # (a slight bend)
        k = np.clip(u, LO + R, HI - R)
        r = np.hypot(np.hypot(o, s), u - k)
        ang = np.arctan2(s, o)
        taper = 1.0 - 0.30 * np.abs((u - MID) / ((HI - LO) / 2)) ** 2                # (blunt, slightly narrower ends)
        bump = 0.0016 * np.maximum(0.0, np.sin(u * 150 + ang * 9.0) * np.sin(ang * 11.0 - u * 60) - 0.4)     # (small sparse warts)
        body = r - R * taper + bump
        stalk = np.hypot(np.hypot(o, s) - 0.0, np.maximum(0.0, np.maximum(LO - 0.035 - u, u - (LO + 0.01)))) - 0.011      # (the stub of the stalk)
        return np.minimum(body, stalk)
    F = Field(c - 0.22, c + 0.62, 0.0030, reach=0.03)
    F.add(Fn(sd, F.lo, F.lo + F.n * F.v))

    def paint(P, cr):
        u, o, s = at(*P.T)
        a = p.C(len(P), 'cuke')
        ang = np.arctan2(s, o)
        ends = np.clip(np.abs(u - MID) / ((HI - LO) / 2), 0, 1)
        a.lay('cuke_l', edge(0.82 - np.cos(ang * 6.0), 0.12) * (0.25 + 0.35 * ends))                         # pale stripes straight along it, more at the ends
        a.lay('cuke_y', edge((HI - 0.07) - u, 0.04) * 0.55)                                                  # the blossom end: yellow-green
        a.lay('cuke_y', edge(u - (LO + 0.07), 0.04) * 0.35)
        a.lay('hair_dark', edge(u - (LO + 0.012), 0.006))                                                     # the stalk: brown
        return a.a
    return [('cucumber', F, 2200, 1.2, paint, one('hand.R'), 'body', False, 'cucumber')]


def torus(name, c, axis, R, wire, seg=(18, 6)):
    """A ring of radius R round ``axis`` through ``c`` (a piercing)"""
    axis = Vector(axis).normalized()
    s = axis.cross(Vector((0, 0, 1)) if abs(axis.z) < 0.9 else Vector((0, 1, 0))).normalized()
    t = axis.cross(s)
    bm = bmesh.new()
    V = []
    for i in range(seg[0]):
        a = 2 * math.pi * i / seg[0]
        o = s * math.cos(a) + t * math.sin(a)
        V.append([bm.verts.new(Vector(c) + o * (R + wire * math.cos(b)) + axis * wire * math.sin(b)) for b in (2 * math.pi * j / seg[1] for j in range(seg[1]))])
    for i in range(seg[0]):
        for j in range(seg[1]):
            A, B = V[i], V[(i + 1) % seg[0]]
            bm.faces.new((A[j], A[(j + 1) % seg[1]], B[(j + 1) % seg[1]], B[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def rings(p):
    """Silver piercings: a hoop through his right eyebrow (on the left of the picture) and one in each earlobe"""
    F, hd = p.head(), p.hd
    bf, bu = p.browp
    ex, eu = p.eye
    x = 6.0
    y = p.front(F, x, eu + p.browu - 0.8) + 1.3              # (the brow's lower edge, cm forward)
    c = hd(-x, y, eu + p.browu - 0.9)
    E, N, R = p.ear_frame()
    k = p.ear
    lobe = Vector(E) - Vector((0, 0, 0.043 * k + 0.004))
    grey = p.flat('steel')
    mir = lambda v: Vector((-v.x, v.y, v.z))
    out = [('brow_ring', lambda: torus('brow_ring', c, (0.35, -1.0, 0.0), 0.0150, 0.0048), 0, 0.6, grey, one('head'), 'body', False)]
    for sd, sg in (('L', 1), ('R', -1)):
        at = lobe if sg > 0 else mir(lobe)
        ax = Vector((0.3, 1.0, 0.0)) if sg > 0 else Vector((-0.3, 1.0, 0.0))
        out.append((f'ear_ring_{sd}', lambda at=at, ax=ax, sd=sd: torus(f'ear_ring_{sd}', at, ax, 0.011, 0.0025), 0, 0.6, grey, one('head'), 'body', False))
    return out


def thing(p):
    return mug(p) if p.thing == 'mug' else cucumber(p) if p.thing == 'cucumber' else []
