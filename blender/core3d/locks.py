"""Hair locks: lens-shaped ribbons along curves, with UVs and bone weights.

From CORE 3D (DiMaga Core3D, blender/characters/sean.py), where Sean's hair was first made of them.
"""
import bpy
import numpy as np
from mathutils import Vector

from core3d import sculpt as K

class Locks:
    """Collects lens-shaped hair locks with UVs (u across, v root to tip)."""

    def __init__(self):
        self.v, self.f, self.uv, self.w = [], [], [], []

    def lock(self, pts, width, thick, normal, weights, tip=0.0, segs=None, profile=None, v0=0.0, v1=1.0, seed=0):
        """pts: centre line; ``normal(i)`` outward direction; weights(t) -> {bone: w}."""
        n = len(pts)
        base = len(self.v)
        ring = [(-1, 0), (-0.55, 0.75), (0, 1), (0.55, 0.75), (1, 0), (0, -0.6)]
        m = len(ring)
        off = (seed * 0.37) % 1.0
        for i, p in enumerate(pts):
            p = Vector(p)
            t = i / (n - 1)
            tan = (Vector(pts[min(i + 1, n - 1)]) - Vector(pts[max(i - 1, 0)])).normalized()
            nr = Vector(normal(i)) if callable(normal) else Vector(normal)
            nr = (nr - tan * nr.dot(tan)).normalized()
            sd = tan.cross(nr)
            k = profile(t) if profile else max(tip, (1 - t ** 2.2)) * min(1.0, 0.55 + t * 3)
            for a, b in ring:
                self.v.append(p + sd * a * width * k + nr * b * thick * (k ** 0.7))
                self.w.append(weights(t))
        for i in range(n - 1):
            for j in range(m):
                j2 = (j + 1) % m
                a, b, c, d = base + i * m + j, base + i * m + j2, base + (i + 1) * m + j2, base + (i + 1) * m + j
                self.f.append((a, b, c, d))
                u0, u1 = j / m, (j + 1) / m
                t0, t1 = v0 + (v1 - v0) * i / (n - 1), v0 + (v1 - v0) * (i + 1) / (n - 1)
                s_ = 0.25
                self.uv.append([(off + u0 * s_, t0), (off + u1 * s_, t0), (off + u1 * s_, t1), (off + u0 * s_, t1)])
        self.f.append(tuple(base + j for j in reversed(range(m))))
        self.uv.append([(off, v0)] * m)
        self.f.append(tuple(base + (n - 1) * m + j for j in range(m)))
        self.uv.append([(off, v1)] * m)

    def object(self, name, mat):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(v) for v in self.v], [], self.f)
        uvl = me.uv_layers.new(name='UVMap')
        i = 0
        for poly, uv in zip(me.polygons, self.uv):
            for li, q in zip(poly.loop_indices, uv):
                uvl.data[li].uv = q
        me.materials.append(mat)
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        K.activate(ob)
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.mesh.normals_make_consistent(inside=False)
        bpy.ops.object.mode_set(mode='OBJECT')
        K.shade(ob)
        bones = sorted({b for w in self.w for b in w})
        K.set_weights(ob, {b: np.array([w.get(b, 0.0) for w in self.w]) for b in bones})
        return ob


def bez(a, b, c, d, n):
    a, b, c, d = map(Vector, (a, b, c, d))
    out = []
    for i in range(n):
        t = i / (n - 1)
        out.append(a * (1 - t) ** 3 + b * 3 * t * (1 - t) ** 2 + c * 3 * t * t * (1 - t) + d * t ** 3)
    return out


def chain_w(bones, root='head', start=0.1):
    """Weights along a lock driven by a two bone chain."""
    def w(t):
        if t < start:
            return {root: 1.0}
        u = (t - start) / (1 - start)
        a = min(1.0, u / 0.25)
        b = float(K.smoothstep(0.4, 0.75, u))
        return {root: 1 - a, bones[0]: a * (1 - b), bones[1]: a * b}
    return w

