"""High resolution sculpting with signed distance fields.

A :class:`Field` is a dense distance grid that volumes are blended into with
smooth unions and carved out of with smooth subtractions - muscles, cloth
folds, padded panels and eyelids all melt together like clay.  OpenVDB (bundled
with Blender) turns the grid into a mesh.  Each piece of a character is meshed
twice: a dense sculpt, and a light game mesh that the sculpt's detail is baked
onto (normals, occlusion and the surface position, which the texture painters
in ``characters/*_paint.py`` use to paint directly on the body).
"""
from __future__ import annotations

import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

FAR = 1.0


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def smin(a, b, k):
    if k <= 0:
        return np.minimum(a, b)
    h = np.clip(0.5 + 0.5 * (a - b) / k, 0.0, 1.0)
    return a + (b - a) * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


# ---------------------------------------------------------------------------
# Volumes: sd(x, y, z) on broadcastable arrays + bounds
# ---------------------------------------------------------------------------

class Vol:
    lo = hi = None

    def mirrored(self):
        src = self

        class _M(Vol):
            lo = np.array([-src.hi[0], src.lo[1], src.lo[2]])
            hi = np.array([-src.lo[0], src.hi[1], src.hi[2]])

            def sd(self, x, y, z):
                return src.sd(-x, y, z)
        return _M()


def _rot(rot):
    if rot is None:
        return None
    if isinstance(rot, Matrix):
        return np.array(rot.to_3x3())
    from .rig import euler_m
    return np.array(euler_m(rot))


class Ell(Vol):
    """Ellipsoid; ``rot`` is a 3x3 matrix (columns = local axes) or Euler degrees."""

    def __init__(self, c, r, rot=None):
        self.c = np.array(c, float)
        self.r = np.array(r if hasattr(r, '__len__') else (r, r, r), float)
        self.R = _rot(rot)
        e = np.abs(self.R) @ self.r if self.R is not None else self.r
        self.lo, self.hi = self.c - e, self.c + e

    def sd(self, x, y, z):
        x, y, z = x - self.c[0], y - self.c[1], z - self.c[2]
        if self.R is not None:
            R = self.R
            x, y, z = (R[0, 0] * x + R[1, 0] * y + R[2, 0] * z, R[0, 1] * x + R[1, 1] * y + R[2, 1] * z,
                       R[0, 2] * x + R[1, 2] * y + R[2, 2] * z)
        a, b, c = self.r
        k0 = np.sqrt((x / a) ** 2 + (y / b) ** 2 + (z / c) ** 2)
        k1 = np.sqrt((x / a ** 2) ** 2 + (y / b ** 2) ** 2 + (z / c ** 2) ** 2)
        return np.where(k1 < 1e-6, -min(a, b, c), k0 * (k0 - 1.0) / np.maximum(k1, 1e-6))


class Cone(Vol):
    """Round cone from a to b."""

    def __init__(self, a, b, ra, rb=None):
        self.a, self.b = np.array(a, float), np.array(b, float)
        self.ra, self.rb = ra, ra if rb is None else rb
        self.lo = np.minimum(self.a - self.ra, self.b - self.rb)
        self.hi = np.maximum(self.a + self.ra, self.b + self.rb)

    def sd(self, x, y, z):
        a, d = self.a, self.b - self.a
        L2 = max(float(d @ d), 1e-12)
        x, y, z = x - a[0], y - a[1], z - a[2]
        t = np.clip((x * d[0] + y * d[1] + z * d[2]) / L2, 0, 1)
        return np.sqrt((x - t * d[0]) ** 2 + (y - t * d[1]) ** 2 + (z - t * d[2]) ** 2) - (self.ra + (self.rb - self.ra) * t)


class Path(Vol):
    """Tube along a polyline with a radius per point."""

    def __init__(self, pts, radii):
        pts = [np.array(p, float) for p in pts]
        radii = list(radii) if hasattr(radii, '__len__') else [radii] * len(pts)
        self.segs = [Cone(pts[i], pts[i + 1], radii[i], radii[i + 1]) for i in range(len(pts) - 1)]
        self.lo = np.min([s.lo for s in self.segs], axis=0)
        self.hi = np.max([s.hi for s in self.segs], axis=0)

    def sd(self, x, y, z):
        d = None
        for s in self.segs:
            e = s.sd(x, y, z)
            d = e if d is None else np.minimum(d, e)
        return d


class Box(Vol):
    def __init__(self, c, half, r=0.0, rot=None):
        self.c, self.h, self.r = np.array(c, float), np.array(half, float), r
        self.R = _rot(rot)
        e = np.abs(self.R) @ self.h if self.R is not None else self.h
        self.lo, self.hi = self.c - e, self.c + e

    def sd(self, x, y, z):
        x, y, z = x - self.c[0], y - self.c[1], z - self.c[2]
        if self.R is not None:
            R = self.R
            x, y, z = (R[0, 0] * x + R[1, 0] * y + R[2, 0] * z, R[0, 1] * x + R[1, 1] * y + R[2, 1] * z,
                       R[0, 2] * x + R[1, 2] * y + R[2, 2] * z)
        r = self.r
        qx, qy, qz = np.abs(x) - self.h[0] + r, np.abs(y) - self.h[1] + r, np.abs(z) - self.h[2] + r
        return (np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2 + np.maximum(qz, 0) ** 2)
                + np.minimum(np.maximum(qx, np.maximum(qy, qz)), 0) - r)


class Fn(Vol):
    """Any distance function with explicit bounds."""

    def __init__(self, fn, lo, hi):
        self.fn, self.lo, self.hi = fn, np.array(lo, float), np.array(hi, float)

    def sd(self, x, y, z):
        return self.fn(x, y, z)


# ---------------------------------------------------------------------------
# Field
# ---------------------------------------------------------------------------

class Field:
    def __init__(self, lo, hi, voxel, reach=0.04):
        self.lo = np.array(lo, float)
        self.v = voxel
        self.n = np.ceil((np.array(hi, float) - self.lo) / voxel).astype(int) + 1
        self.d = np.full(tuple(self.n), FAR, dtype=np.float32)
        self.reach = reach  # distance around a volume in which the field is accurate

    def _box(self, lo, hi, m):
        i0 = np.clip(np.floor((np.array(lo) - m - self.lo) / self.v).astype(int), 0, self.n)
        i1 = np.clip(np.ceil((np.array(hi) + m - self.lo) / self.v).astype(int) + 1, 0, self.n)
        sl = tuple(slice(a, b) for a, b in zip(i0, i1))
        ax = [(self.lo[k] + np.arange(i0[k], i1[k]) * self.v).astype(np.float32) for k in range(3)]
        return sl, ax[0][:, None, None], ax[1][None, :, None], ax[2][None, None, :]

    def coords(self):
        return self._box(self.lo, self.lo + self.n * self.v, 0)[1:]

    def _each(self, vol, sym):
        return [vol, vol.mirrored()] if sym else [vol]

    def add(self, vol, k=0.0, sym=False):
        for v in self._each(vol, sym):
            sl, x, y, z = self._box(v.lo, v.hi, max(self.reach, k))
            if min(s.stop - s.start for s in sl) <= 0:
                continue
            self.d[sl] = smin(self.d[sl], v.sd(x, y, z).astype(np.float32), k)
        return self

    def cut(self, vol, k=0.0, sym=False):
        for v in self._each(vol, sym):
            sl, x, y, z = self._box(v.lo, v.hi, max(self.reach, k))
            if min(s.stop - s.start for s in sl) <= 0:
                continue
            self.d[sl] = smax(self.d[sl], -v.sd(x, y, z).astype(np.float32), k)
        return self

    def warp(self, fn, lo, hi, sym=False):
        """Displace the surface outwards by fn(x, y, z) metres."""
        sl, x, y, z = self._box(lo, hi, 0)
        self.d[sl] -= fn(x, y, z).astype(np.float32)
        if sym:
            sl, x, y, z = self._box((-hi[0], lo[1], lo[2]), (-lo[0], hi[1], hi[2]), 0)
            self.d[sl] -= fn(-x, y, z).astype(np.float32)
        return self

    def sample(self, P):
        """Trilinear lookup at points (n, 3)."""
        g = (np.asarray(P, float) - self.lo) / self.v
        i = np.clip(np.floor(g).astype(int), 0, self.n - 2)
        f = np.clip(g - i, 0, 1)
        out = 0
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                    out = out + w * self.d[i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz]
        return out

    def on(self, x, y, z):
        """The field evaluated on another grid's (broadcastable) coordinates."""
        X, Y, Z = np.broadcast_arrays(x, y, z)
        P = np.stack([X.ravel(), Y.ravel(), Z.ravel()], axis=1)
        return self.sample(P).reshape(X.shape).astype(np.float32)

    def blur(self, n=1):
        for _ in range(n):
            for ax in range(3):
                a = np.swapaxes(self.d, 0, ax)
                b = a.copy()
                b[1:-1] = a[1:-1] * 0.5 + (a[:-2] + a[2:]) * 0.25
                self.d = np.ascontiguousarray(np.swapaxes(b, 0, ax))
        return self

    def mesh(self, name, iso=0.0, keep_largest=False):
        import openvdb as vdb
        g = vdb.FloatGrid(FAR)
        d = np.clip(self.d, -0.5, FAR).astype(np.float32)
        g.copyFromArray(d, tolerance=0.0)
        pts, quads = g.convertToQuads(iso)
        pts = np.asarray(pts, float) * self.v + self.lo
        quads = np.asarray(quads, int)
        me = bpy.data.meshes.new(name)
        me.from_pydata(pts.tolist(), [], quads.tolist())
        me.update()
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        # outward winding
        vol = 0.0
        a, b, c = pts[quads[:, 0]], pts[quads[:, 1]], pts[quads[:, 2]]
        vol = np.einsum('ij,ij->i', a, np.cross(b, c)).sum()
        if vol < 0:
            me.flip_normals()
        if keep_largest:
            islands_keep(ob)
        shade(ob)
        return ob


def shade(ob):
    ob.data.polygons.foreach_set('use_smooth', [True] * len(ob.data.polygons))
    ob.data.update()


def islands_keep(ob, min_frac=0.2):
    """Drop loose crumbs smaller than ``min_frac`` of the biggest island."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    seen, isl = set(), []
    for v in bm.verts:
        if v in seen:
            continue
        st, grp = [v], []
        seen.add(v)
        while st:
            u = st.pop()
            grp.append(u)
            for e in u.link_edges:
                w = e.other_vert(u)
                if w not in seen:
                    seen.add(w)
                    st.append(w)
        isl.append(grp)
    big = max(len(g) for g in isl)
    bmesh.ops.delete(bm, geom=[v for g in isl if len(g) < big * min_frac for v in g], context='VERTS')
    bm.to_mesh(ob.data)
    bm.free()


# ---------------------------------------------------------------------------
# Game meshes
# ---------------------------------------------------------------------------

def activate(*obs):
    bpy.context.view_layer.update()        # (an object just removed is still listed, as None, until then)
    for o in bpy.context.view_layer.objects:
        if o is not None:
            o.select_set(False)
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[-1]


def copy_object(ob, name):
    c = ob.copy()
    c.data = ob.data.copy()
    c.name = c.data.name = name
    bpy.context.scene.collection.objects.link(c)
    return c


def apply_mod(ob, kind, **kw):
    activate(ob)
    m = ob.modifiers.new(kind, kind)
    for k, v in kw.items():
        setattr(m, k, v)
    bpy.ops.object.modifier_apply(modifier=m.name)


def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def lowpoly(hi, name, target, quads=False, symmetric=True):
    """A game mesh of about ``target`` triangles hugging the sculpt."""
    lo = copy_object(hi, name)
    if quads:
        n = tris(lo)
        if n > 60000:
            apply_mod(lo, 'DECIMATE', ratio=60000 / n)
        activate(lo)
        bpy.ops.object.quadriflow_remesh(mode='FACES', target_faces=target // 2, use_mesh_symmetry=False, seed=3)
        apply_mod(lo, 'SHRINKWRAP', target=hi, wrap_method='NEAREST_SURFACEPOINT')
    else:
        apply_mod(lo, 'DECIMATE', ratio=min(1.0, target / tris(lo)), use_symmetry=symmetric, symmetry_axis='X',
                  use_collapse_triangulate=True)
    shade(lo)
    return lo


def verts_np(ob):
    P = np.empty(len(ob.data.vertices) * 3)
    ob.data.vertices.foreach_get('co', P)
    return P.reshape(-1, 3)


def delete_across(ob, region, side, eps=0.002):
    """Delete the faces in ``region`` (any vertex) that a line crosses: ``side`` the signed distance of each
    vertex from it; a face goes if it has vertices on both sides or within ``eps`` of it."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    fs = []
    for f in bm.faces:
        ix = [v.index for v in f.verts]
        if not any(region[i] for i in ix):
            continue
        d = [side[i] for i in ix]
        if min(d) < eps and max(d) > -eps:
            fs.append(f)
    bmesh.ops.delete(bm, geom=fs, context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(ob.data)
    bm.free()


def delete_verts(ob, mask, any_=False):
    """Delete faces whose vertices are all in ``mask`` (``any_``: any of them), then loose vertices."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    test = any if any_ else all
    fs = [f for f in bm.faces if test(mask[v.index] for v in f.verts)]
    bmesh.ops.delete(bm, geom=fs, context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(ob.data)
    bm.free()


# ---------------------------------------------------------------------------
# Skinning: bone heat on one closed proxy body, transferred to every piece
# ---------------------------------------------------------------------------

class Skin:
    """Weights solved by bone heat on a closed body proxy and looked up for any point."""

    def __init__(self, proxy, armature, bones, smooth=3):
        activate(proxy, armature)
        saved = {b.name: b.use_deform for b in armature.data.bones}
        for b in armature.data.bones:
            b.use_deform = b.name in bones
        bpy.ops.object.parent_set(type='ARMATURE_AUTO')
        for b in armature.data.bones:
            b.use_deform = saved[b.name]
        me = proxy.data
        self.bones = list(bones)
        idx = {g.index: self.bones.index(g.name) for g in proxy.vertex_groups if g.name in bones}
        W = np.zeros((len(me.vertices), len(self.bones)))
        for v in me.vertices:
            for g in v.groups:
                if g.group in idx:
                    W[v.index, idx[g.group]] = g.weight
        miss = W.sum(1) < 1e-4
        E = np.array([e.vertices[:] for e in me.edges])
        deg = np.bincount(E.ravel(), minlength=len(W))[:, None]
        for i in range(smooth + (40 if miss.any() else 0)):
            S = np.zeros_like(W)
            np.add.at(S, E[:, 0], W[E[:, 1]])
            np.add.at(S, E[:, 1], W[E[:, 0]])
            S /= np.maximum(deg, 1)
            if i < smooth:
                W = W * 0.5 + S * 0.5
            else:
                W[miss] = S[miss]
        W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
        self.W = W
        self.missing = int(miss.sum())
        self.P = verts_np(proxy)
        me.calc_loop_triangles()
        self.T = np.array([t.vertices[:] for t in me.loop_triangles])
        self.tree = BVHTree.FromPolygons([tuple(p) for p in self.P], [tuple(int(i) for i in t) for t in self.T])
        bpy.data.objects.remove(proxy)

    def at(self, pts, allow=None):
        """(n, bones) weights for points; ``allow`` limits the bones."""
        out = np.zeros((len(pts), len(self.bones)))
        for i, p in enumerate(pts):
            co, _, f, _ = self.tree.find_nearest(Vector(p))
            t = self.T[f]
            a, b, c = self.P[t]
            v0, v1, v2 = b - a, c - a, np.array(co) - a
            d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1
            den = d00 * d11 - d01 * d01
            if abs(den) < 1e-14:
                w = (1 / 3, 1 / 3, 1 / 3)
            else:
                v = (d11 * d20 - d01 * d21) / den
                q = (d00 * d21 - d01 * d20) / den
                w = (1 - v - q, v, q)
            out[i] = w[0] * self.W[t[0]] + w[1] * self.W[t[1]] + w[2] * self.W[t[2]]
        if allow is not None:
            keep = np.array([b in allow for b in self.bones])
            out[:, ~keep] = 0
        out /= np.maximum(out.sum(1, keepdims=True), 1e-9)
        return {b: out[:, i] for i, b in enumerate(self.bones) if out[:, i].max() > 1e-3}


def set_weights(ob, weights: dict, limit=4):
    """weights: bone -> array per vertex. Normalized, at most ``limit`` influences."""
    names = list(weights)
    W = np.stack([np.asarray(weights[b], float) * np.ones(len(ob.data.vertices)) for b in names], axis=1)
    if W.shape[1] > limit:
        cut = np.sort(W, axis=1)[:, -limit][:, None]
        W = np.where(W >= cut, W, 0)
    W[W < 0.015] = 0
    W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
    ob.vertex_groups.clear()
    for i, b in enumerate(names):
        nz = np.nonzero(W[:, i])[0]
        if not len(nz):
            continue
        g = ob.vertex_groups.new(name=b)
        for vi in nz:
            g.add([int(vi)], float(W[vi, i]), 'REPLACE')


# ---------------------------------------------------------------------------
# Baking sculpt -> game mesh
# ---------------------------------------------------------------------------

def float_image(name, size, value=(0, 0, 0, 0)):
    img = bpy.data.images.new(name, size, size, alpha=True, float_buffer=True)
    img.colorspace_settings.name = 'Non-Color'
    img.generated_color = value
    return img


def image_np(img):
    a = np.empty(img.size[0] * img.size[1] * 4, dtype=np.float32)
    img.pixels.foreach_get(a)
    return a.reshape(img.size[1], img.size[0], 4)


def np_image(name, arr, srgb=True):
    """Pack an (h, w, 3) array of display values as an 8 bit image."""
    h, w = arr.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=False)
    if not srgb:
        img.colorspace_settings.name = 'Non-Color'
    px = np.ones((h, w, 4), dtype=np.float32)
    px[..., :3] = np.clip(arr, 0, 1)
    img.pixels.foreach_set(px.ravel())
    img.pack()
    return img


def _target_material(img):
    m = bpy.data.materials.new('bake_target')
    m.use_nodes = True
    n = m.node_tree.nodes.new('ShaderNodeTexImage')
    n.image = img
    m.node_tree.nodes.active = n
    n.select = True
    return m


def _position_material():
    m = bpy.data.materials.new('bake_position')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    g = nt.nodes.new('ShaderNodeNewGeometry')
    e = nt.nodes.new('ShaderNodeEmission')
    o = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(g.outputs['Position'], e.inputs['Color'])
    nt.links.new(e.outputs[0], o.inputs[0])
    return m


def bake_maps(pairs, size, ao_samples=24, extrude=0.012, occluders=()):
    # extrude: ray start above the game mesh, one value or one per pair (small where surfaces are close: lips, fingers)
    """pairs: [(low, high)], all sharing one UV layout.  Returns numpy maps:
    ``pos`` (xyz + coverage), ``normal`` (tangent space, 0..1), ``ao``, ``cavity`` and ``piece`` (index)."""
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.use_denoising = False
    if sc.world is None:
        sc.world = bpy.data.worlds.new('World')
    bk = sc.render.bake
    bk.use_selected_to_active = True
    bk.margin = 0
    bk.use_clear = False
    imgs = {k: float_image(f'bake_{k}', size) for k in ('pos', 'normal', 'ao', 'cavity')}
    posm = _position_material()
    plain = bpy.data.materials.new('bake_plain')
    show = {o for _, o in pairs} | set(occluders)
    for o in sc.collection.all_objects:
        o.hide_render = o not in show and o not in {l for l, _ in pairs}
    out = {}
    piece = np.full((size, size), -1, dtype=np.int16)
    prev = np.zeros((size, size), bool)
    lows = [l for l, _ in pairs]
    for l in lows:              # the game mesh must not shade the sculpt where it lies on top of it
        l.visible_shadow = l.visible_diffuse = False
    ext = list(extrude) if hasattr(extrude, '__len__') else [extrude] * len(pairs)
    for i, (lo, hi) in enumerate(pairs):
        for l in lows:
            l.hide_render = l is not lo
        for key, kind in (('pos', 'EMIT'), ('normal', 'NORMAL'), ('ao', 'AO'), ('cavity', 'AO')):
            tm = _target_material(imgs[key])
            lo.data.materials.clear()
            lo.data.materials.append(tm)
            lo.data.polygons.foreach_set('material_index', [0] * len(lo.data.polygons))
            hi.data.materials.clear()
            hi.data.materials.append(posm if key == 'pos' else plain)
            sc.cycles.samples = {'pos': 1, 'normal': 4, 'ao': ao_samples, 'cavity': ao_samples}[key]
            sc.world.light_settings.distance = 0.3 if key == 'ao' else 0.016
            activate(hi, lo)
            bpy.ops.object.bake(type=kind, use_selected_to_active=True, use_clear=False, margin=0,
                                cage_extrusion=ext[i], max_ray_distance=ext[i] * 2.2, normal_space='TANGENT')
            bpy.data.materials.remove(tm)
        a = image_np(imgs['normal'])[..., 2] > 0.01
        piece[a & ~prev] = i
        prev |= a
    out = {k: image_np(im).copy() for k, im in imgs.items()}
    out['piece'] = piece
    for im in imgs.values():
        bpy.data.images.remove(im)
    for pair in pairs:
        for o in pair:
            o.hide_render = False
            o.visible_shadow = o.visible_diffuse = True
    return out


def dilate(maps, mask, n=12):
    """Grow islands into the gutter so mip maps don't bleed. ``maps`` is a list of (h, w, c) arrays."""
    mask = mask.copy()
    for _ in range(n):
        acc = [np.zeros_like(m) for m in maps]
        cnt = np.zeros(mask.shape, np.float32)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            sm = np.roll(mask, (dy, dx), (0, 1))
            cnt += sm
            for a, m in zip(acc, maps):
                a += np.roll(m, (dy, dx), (0, 1)) * sm[..., None]
        new = (~mask) & (cnt > 0)
        for a, m in zip(acc, maps):
            m[new] = a[new] / cnt[new][:, None]
        mask |= new
    return mask
