"""Primitive based character modeling.

A character body is sculpted from simple volumes (ellipsoids and round cones)
that are unioned by a voxel remesh, smoothed and decimated into one game-ready
mesh.  Every primitive carries a material and bone weights, so after the remesh
each face takes the material of the primitive it lies on and each vertex is
skinned to the bones of the primitives around it, blending where primitives
overlap (elbows, knees, shoulders).

Hard-surface details (hair spikes, hats, eyes, belts, props) are "parts": they
are not remeshed and are skinned rigidly (or with a weight callback).
"""
from __future__ import annotations

import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from .rig import Skeleton, V, euler_m, mirror_name, mirror_vec


# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------

def hex_rgba(h: str):
    h = h.lstrip('#')
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    # sRGB -> linear
    f = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (f(r), f(g), f(b), 1.0)


def make_material(name, color, roughness=0.75, metallic=0.0, emission=None, strength=1.0, image=None, double_sided=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = not double_sided
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    rgba = hex_rgba(color) if isinstance(color, str) else color
    bsdf.inputs['Base Color'].default_value = rgba
    bsdf.inputs['Roughness'].default_value = roughness
    bsdf.inputs['Metallic'].default_value = metallic
    if emission:
        bsdf.inputs['Emission Color'].default_value = hex_rgba(emission) if isinstance(emission, str) else emission
        bsdf.inputs['Emission Strength'].default_value = strength
    if image is not None:
        tex = nt.nodes.new('ShaderNodeTexImage')
        tex.image = image
        tex.interpolation = 'Closest'
        if isinstance(color, str) and color.lower() not in ('#ffffff', '#fff'):
            mixn = nt.nodes.new('ShaderNodeMix')
            mixn.data_type = 'RGBA'
            mixn.blend_type = 'MULTIPLY'
            mixn.inputs['Factor'].default_value = 1.0
            nt.links.new(tex.outputs['Color'], mixn.inputs['A'])
            mixn.inputs['B'].default_value = rgba
            nt.links.new(mixn.outputs['Result'], bsdf.inputs['Base Color'])
        else:
            nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    m.diffuse_color = rgba  # workbench previews
    if isinstance(color, str):
        m['hex'] = color
    return m


def make_image(name, w, h, fn):
    """Procedural texture: fn(x, y) -> hex colour."""
    img = bpy.data.images.new(name, w, h, alpha=False)
    px = []
    cache = {}
    for y in range(h):
        for x in range(w):
            c = fn(x, y)
            if c not in cache:
                h_ = c.lstrip('#')
                cache[c] = [int(h_[i:i + 2], 16) / 255.0 for i in (0, 2, 4)] + [1.0]
            px.extend(cache[c])
    img.pixels = px
    img.pack()
    return img


# ---------------------------------------------------------------------------
# Primitives
# ---------------------------------------------------------------------------

def _weights(w):
    if isinstance(w, str):
        return {w: 1.0}
    return dict(w)


def _mirror_weights(w):
    return {mirror_name(k): v for k, v in w.items()}


def _mirror_rot(rot):
    if rot is None:
        return None
    if isinstance(rot, Matrix):
        S = Matrix.Diagonal((-1, 1, 1))
        return S @ rot.to_3x3() @ S
    return (rot[0], -rot[1], -rot[2])


def _mirror_mat(mat):
    if callable(mat):
        return lambda p, f=mat: f(Vector((-p[0], p[1], p[2])))
    return mat


class Prim:
    mat = 'skin'
    weights: dict

    def material_at(self, p):
        return self.mat(p) if callable(self.mat) else self.mat


class Ellipsoid(Prim):
    def __init__(self, c, r, mat, weights, rot=None, segs=(24, 14)):
        self.c = V(c)
        self.r = V(r)
        self.R = euler_m(rot)
        self.mat = mat
        self.weights = _weights(weights)
        self.segs = segs
        self.rot = rot

    def mirrored(self):
        return Ellipsoid(mirror_vec(self.c), self.r, _mirror_mat(self.mat), _mirror_weights(self.weights), _mirror_rot(self.rot), self.segs)

    def sd(self, P):
        c = np.array(self.c)
        R = np.array(self.R)
        q = (P - c) @ R
        r = np.array(self.r)
        k0 = np.linalg.norm(q / r, axis=1)
        k1 = np.linalg.norm(q / (r * r), axis=1)
        k1 = np.maximum(k1, 1e-9)
        return k0 * (k0 - 1.0) / k1

    def add_mesh(self, bm):
        M = Matrix.Translation(self.c) @ self.R.to_4x4() @ Matrix.Diagonal(Vector((*self.r, 1.0)))
        res = bmesh.ops.create_uvsphere(bm, u_segments=self.segs[0], v_segments=self.segs[1], radius=1.0, matrix=M, calc_uvs=False)
        return res['verts']


class RoundCone(Prim):
    """Capsule with different radii at both ends."""

    def __init__(self, a, b, ra, rb, mat, weights, segs=20, flat=1.0):
        self.a, self.b = V(a), V(b)
        self.ra, self.rb = ra, rb
        self.mat = mat
        self.weights = _weights(weights)
        self.segs = segs
        self.flat = flat  # y-squash of the cross section (not used by sd)

    def mirrored(self):
        return RoundCone(mirror_vec(self.a), mirror_vec(self.b), self.ra, self.rb, _mirror_mat(self.mat), _mirror_weights(self.weights), self.segs, self.flat)

    def sd(self, P):
        a = np.array(self.a)
        ab = np.array(self.b - self.a)
        L2 = max(float(ab @ ab), 1e-12)
        pa = P - a
        t = np.clip((pa @ ab) / L2, 0.0, 1.0)
        d = np.linalg.norm(pa - t[:, None] * ab, axis=1)
        return d - (self.ra + (self.rb - self.ra) * t)

    def add_mesh(self, bm):
        verts = []
        for c, r in ((self.a, self.ra), (self.b, self.rb)):
            M = Matrix.Translation(c) @ Matrix.Diagonal(Vector((r, r, r, 1.0)))
            verts += bmesh.ops.create_uvsphere(bm, u_segments=self.segs, v_segments=max(8, self.segs // 2), radius=1.0, matrix=M)['verts']
        ab = self.b - self.a
        L = ab.length
        if L > 1e-5:
            q = Vector((0, 0, 1)).rotation_difference(ab.normalized())
            M = Matrix.Translation((self.a + self.b) / 2) @ q.to_matrix().to_4x4()
            verts += bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=self.segs, radius1=self.ra, radius2=self.rb, depth=L, matrix=M)['verts']
        return verts


# ---------------------------------------------------------------------------
# Part geometry (not remeshed)
# ---------------------------------------------------------------------------

def bm_tube(bm, points, radii, segs=10, cap=True, uv_layer=None, ellipse=None):
    """Sweep a circle along a polyline. ``ellipse`` = (sx, sy) scales the cross section."""
    pts = [V(p) for p in points]
    if not isinstance(radii, (list, tuple)):
        radii = [radii] * len(pts)
    n = len(pts)
    tangents = []
    for i in range(n):
        a = pts[max(i - 1, 0)]
        b = pts[min(i + 1, n - 1)]
        tangents.append((b - a).normalized())
    # parallel transport frame
    t0 = tangents[0]
    ref = Vector((0, -1, 0)) if abs(t0.dot(Vector((0, -1, 0)))) < 0.9 else Vector((1, 0, 0))
    nrm = (ref - t0 * ref.dot(t0)).normalized()
    rings = []
    sx, sy = ellipse or (1.0, 1.0)
    for i in range(n):
        t = tangents[i]
        if i > 0:
            q = tangents[i - 1].rotation_difference(t)
            nrm = q @ nrm
            nrm = (nrm - t * nrm.dot(t)).normalized()
        bi = t.cross(nrm)
        ring = []
        for k in range(segs):
            ang = 2 * math.pi * k / segs
            off = nrm * math.cos(ang) * radii[i] * sx + bi * math.sin(ang) * radii[i] * sy
            ring.append(bm.verts.new(pts[i] + off))
        rings.append(ring)
    faces = []
    for i in range(n - 1):
        for k in range(segs):
            k2 = (k + 1) % segs
            f = bm.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]))
            faces.append((f, i, k))
    if uv_layer is not None:
        for f, i, k in faces:
            uvs = [(k / segs, i / (n - 1)), ((k + 1) / segs, i / (n - 1)), ((k + 1) / segs, (i + 1) / (n - 1)), (k / segs, (i + 1) / (n - 1))]
            for loop, uv in zip(f.loops, uvs):
                loop[uv_layer].uv = uv
    if cap:
        if radii[0] > 1e-5:
            bm.faces.new(list(reversed(rings[0])))
        if radii[-1] > 1e-5:
            bm.faces.new(rings[-1])
    return [v for r in rings for v in r]


def bm_torus(bm, center, major, minor, axis=(0, 0, 1), segs=20, rsegs=8, scale=(1, 1, 1)):
    q = Vector((0, 0, 1)).rotation_difference(V(axis).normalized())
    M = Matrix.Translation(V(center)) @ q.to_matrix().to_4x4() @ Matrix.Diagonal(Vector((*scale, 1)))
    rings = []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        ring = []
        for j in range(rsegs):
            b = 2 * math.pi * j / rsegs
            r = major + minor * math.cos(b)
            p = Vector((r * ca, r * sa, minor * math.sin(b)))
            ring.append(bm.verts.new(M @ p))
        rings.append(ring)
    for i in range(segs):
        for j in range(rsegs):
            i2, j2 = (i + 1) % segs, (j + 1) % rsegs
            bm.faces.new((rings[i][j], rings[i2][j], rings[i2][j2], rings[i][j2]))
    return [v for r in rings for v in r]


def bm_box(bm, center, size, rot=None):
    M = Matrix.Translation(V(center)) @ euler_m(rot).to_4x4() @ Matrix.Diagonal(Vector((*size, 1)))
    return bmesh.ops.create_cube(bm, size=1.0, matrix=M)['verts']


def bm_cyl(bm, a, b, ra, rb=None, segs=16, cap=True):
    a, b = V(a), V(b)
    rb = ra if rb is None else rb
    ab = b - a
    q = Vector((0, 0, 1)).rotation_difference(ab.normalized())
    M = Matrix.Translation((a + b) / 2) @ q.to_matrix().to_4x4()
    return bmesh.ops.create_cone(bm, cap_ends=cap, cap_tris=False, segments=segs, radius1=ra, radius2=rb, depth=ab.length, matrix=M)['verts']


def bm_sphere(bm, c, r, segs=(12, 8), rot=None):
    if not isinstance(r, (tuple, list, Vector)):
        r = (r, r, r)
    M = Matrix.Translation(V(c)) @ euler_m(rot).to_4x4() @ Matrix.Diagonal(Vector((*r, 1)))
    return bmesh.ops.create_uvsphere(bm, u_segments=segs[0], v_segments=segs[1], radius=1.0, matrix=M)['verts']


def bm_cone(bm, a, b, r, segs=6):
    return bm_cyl(bm, a, b, r, 0.0, segs)


def bm_extrude_outline(bm, outline2d, thickness, M):
    """Prism from a 2D outline (x, y) extruded along z, transformed by M."""
    top = [bm.verts.new(M @ Vector((x, y, thickness / 2))) for x, y in outline2d]
    bot = [bm.verts.new(M @ Vector((x, y, -thickness / 2))) for x, y in outline2d]
    bm.faces.new(top)
    bm.faces.new(list(reversed(bot)))
    n = len(outline2d)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    return top + bot


class Part:
    """Rigid (or callback-weighted) geometry. ``build(bm, uv)`` returns created verts."""

    def __init__(self, build, mat, weights, smooth=False):
        self.build = build
        self.mat = mat
        self.weights = weights if callable(weights) else _weights(weights)
        self.smooth = smooth


# ---------------------------------------------------------------------------
# Builder
# ---------------------------------------------------------------------------

class Builder:
    def __init__(self, s: Skeleton, materials: dict):
        self.s = s
        self.materials = materials  # name -> bpy material
        self.prims: list[Prim] = []
        self.parts: list[Part] = []
        self.projections = {}  # material -> (origin, u_axis, v_axis, su, sv)

    def add_material(self, name, **kw):
        self.materials[name] = make_material(name, **kw)
        return self.materials[name]

    def project(self, mat, origin, u_axis, v_axis, su, sv):
        """Planar UV projection for faces with this material (u = 0.5 at origin)."""
        self.projections[mat] = (Vector(origin), Vector(u_axis).normalized(), Vector(v_axis).normalized(), su, sv)

    def _apply_projections(self, me):
        if not self.projections:
            return
        if not me.uv_layers:
            me.uv_layers.new(name='UVMap')
        uvl = me.uv_layers[0].data
        names = [m.name for m in me.materials]
        for poly in me.polygons:
            mname = names[poly.material_index] if poly.material_index < len(names) else None
            pr = self.projections.get(mname)
            if not pr:
                continue
            o, ua, va, su, sv = pr
            for li in poly.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co
                d = co - o
                uvl[li].uv = (0.5 + d.dot(ua) / su, 0.5 + d.dot(va) / sv)

    # --- body volumes -------------------------------------------------------
    def ell(self, c, r, mat, w, rot=None, sym=False, segs=(24, 14)):
        p = Ellipsoid(c, r, mat, w, rot, segs)
        self.prims.append(p)
        if sym:
            self.prims.append(p.mirrored())
        return p

    def cone(self, a, b, ra, rb, mat, w, sym=False, segs=20):
        p = RoundCone(a, b, ra, rb, mat, w, segs)
        self.prims.append(p)
        if sym:
            self.prims.append(p.mirrored())
        return p

    def seg(self, bone, t0, t1, r0, r1, mat, w=None, off=(0, 0, 0), sym=None, segs=20):
        """Round cone along a bone, between fractions t0..t1 of its length."""
        a = self.s.at(bone, t0) + V(off)
        b = self.s.at(bone, t1) + V(off)
        sym = bone.endswith('.L') if sym is None else sym
        return self.cone(a, b, r0, r1, mat, w or bone, sym, segs)

    def bell(self, bone, t, r, mat, w=None, off=(0, 0, 0), sym=None, segs=(20, 12), tilt=None):
        """Ellipsoid aligned to a bone (radii: x across, y along the bone, z = bone's Z)."""
        R = self.s.rest_matrix(bone)
        if tilt is not None:
            R = R @ euler_m(tilt)
        sym = bone.endswith('.L') if sym is None else sym
        return self.ell(self.s.at(bone, t) + V(off), r, mat, w or bone, R, sym, segs)

    def axes(self, bone):
        R = self.s.rest_matrix(bone)
        return R.col[0].copy(), R.col[1].copy(), R.col[2].copy()

    def at(self, bone, t, off=(0, 0, 0)):
        return self.s.at(bone, t) + V(off)

    # --- rigid parts ----------------------------------------------------------
    def part(self, build, mat, w, sym=False, smooth=False):
        self.parts.append(Part(build, mat, w, smooth))
        if sym:
            def mbuild(bm, uv, f=build):
                vs = f(bm, uv)
                for v in vs:
                    v.co.x = -v.co.x
                # flip winding
                fs = {f_ for v in vs for f_ in v.link_faces}
                bmesh.ops.reverse_faces(bm, faces=list(fs))
                return vs
            if callable(w):
                mw = lambda co, f=w: _mirror_weights(f(Vector((-co.x, co.y, co.z))))
            else:
                mw = _mirror_weights(_weights(w))
            mm = _mirror_mat(mat)
            self.parts.append(Part(mbuild, mm, mw, smooth))

    # --- build ----------------------------------------------------------------
    def finish(self, name, armature, voxel=0.011, smooth_iters=4, target_tris=9000, weight_k=0.022):
        body = self._body(name + '_body', voxel, smooth_iters, target_tris, weight_k)
        objs = [body]
        if self.parts:
            objs.append(self._parts(name + '_parts'))
        bpy.ops.object.select_all(action='DESELECT')
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = body
        if len(objs) > 1:
            bpy.ops.object.join()
        ob = bpy.context.view_layer.objects.active
        ob.name = name
        ob.data.name = name
        ob.parent = armature
        mod = ob.modifiers.new('Armature', 'ARMATURE')
        mod.object = armature
        return ob

    def _mat_index(self, me, name):
        mats = [m.name for m in me.materials]
        if name not in mats:
            me.materials.append(self.materials[name])
            mats.append(name)
        return mats.index(name)

    def _body(self, name, voxel, smooth_iters, target_tris, weight_k):
        bm = bmesh.new()
        for p in self.prims:
            p.add_mesh(bm)
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        bpy.ops.object.select_all(action='DESELECT')
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob

        m = ob.modifiers.new('remesh', 'REMESH')
        m.mode = 'VOXEL'
        m.voxel_size = voxel
        m.adaptivity = 0.0
        bpy.ops.object.modifier_apply(modifier=m.name)
        if smooth_iters:
            m = ob.modifiers.new('smooth', 'SMOOTH')
            m.factor = 0.5
            m.iterations = smooth_iters
            bpy.ops.object.modifier_apply(modifier=m.name)
        tris = sum(len(p.vertices) - 2 for p in me.polygons)
        if tris > target_tris:
            m = ob.modifiers.new('decimate', 'DECIMATE')
            m.ratio = target_tris / tris
            m.use_collapse_triangulate = True
            bpy.ops.object.modifier_apply(modifier=m.name)
        for poly in me.polygons:
            poly.use_smooth = True

        # sample the primitives' signed distances
        nv = len(me.vertices)
        P = np.empty(nv * 3)
        me.vertices.foreach_get('co', P)
        P = P.reshape(-1, 3)
        SD = np.stack([p.sd(P) for p in self.prims], axis=1)  # (nv, nprims)

        # materials: by nearest primitive at the face centre
        npoly = len(me.polygons)
        C = np.empty(npoly * 3)
        me.polygons.foreach_get('center', C)
        C = C.reshape(-1, 3)
        SDc = np.stack([p.sd(C) for p in self.prims], axis=1)
        owner = np.argmin(SDc, axis=1)
        idx = np.empty(npoly, dtype=np.int32)
        for i in range(npoly):
            pr = self.prims[owner[i]]
            idx[i] = self._mat_index(me, pr.material_at(Vector(C[i])))
        me.polygons.foreach_set('material_index', idx)
        self._apply_projections(me)

        # weights: soft blend of the nearest primitives' bones
        mn = SD.min(axis=1, keepdims=True)
        W = np.exp(-(SD - mn) / weight_k)
        W[(SD - mn) > 5 * weight_k] = 0.0
        bones = sorted({b for p in self.prims for b in p.weights})
        bidx = {b: i for i, b in enumerate(bones)}
        PB = np.zeros((len(self.prims), len(bones)))
        for i, p in enumerate(self.prims):
            for b, w in p.weights.items():
                PB[i, bidx[b]] = w
        BW = W @ PB
        BW /= np.maximum(BW.sum(axis=1, keepdims=True), 1e-9)
        # keep the 4 strongest
        order = np.argsort(-BW, axis=1)
        keep = np.zeros_like(BW, dtype=bool)
        rows = np.arange(nv)[:, None]
        keep[rows, order[:, :4]] = True
        BW = np.where(keep & (BW > 0.03), BW, 0.0)
        BW /= np.maximum(BW.sum(axis=1, keepdims=True), 1e-9)
        groups = {b: ob.vertex_groups.new(name=b) for b in bones}
        for bi, b in enumerate(bones):
            col = BW[:, bi]
            nz = np.nonzero(col)[0]
            g = groups[b]
            for vi in nz:
                g.add([int(vi)], float(col[vi]), 'REPLACE')
        return ob

    def _parts(self, name):
        me = bpy.data.meshes.new(name)
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        bm = bmesh.new()
        uv = bm.loops.layers.uv.new('UVMap')
        info = []
        for part in self.parts:
            before = set(bm.verts)
            vs = part.build(bm, uv)
            new = [v for v in bm.verts if v not in before] if vs is None else vs
            faces = {f for v in new for f in v.link_faces}
            info.append((part, new, faces))
        # materials
        for part, new, faces in info:
            for f in faces:
                mname = part.mat(f.calc_center_median()) if callable(part.mat) else part.mat
                f.material_index = self._mat_index(me, mname)
                f.smooth = part.smooth
        bm.verts.index_update()
        vids = [[v.index for v in new] for _, new, _ in info]
        cos = [[v.co.copy() for v in new] for _, new, _ in info]
        bm.to_mesh(me)
        bm.free()
        self._apply_projections(me)
        groups = {}
        for (part, _, _), ids, cs in zip(info, vids, cos):
            for vi, co in zip(ids, cs):
                w = part.weights(co) if callable(part.weights) else part.weights
                for b, val in w.items():
                    if b not in groups:
                        groups[b] = ob.vertex_groups.new(name=b)
                    groups[b].add([vi], val, 'REPLACE')
        return ob
