"""Environment building kit.

Geometry is accumulated per (material, solid) into bmeshes; ``finish()`` turns
each into one object, so a level has a handful of draw calls.  Solid objects
get ``_col`` in their name and the viewer enables collisions on them.

UVs: ``uv='box'`` projects world space onto the face's dominant plane (tiled
by the material's ``tile`` size in meters), ``uv='fit'`` stretches the texture
once over the piece (signs, doors, backdrops), ``uv='cyl'`` wraps around Z.

Markers (spawn point, lights, camera stops) are exported as empties; their
parameters go into the environment's JSON.
"""
from __future__ import annotations

import math

import bmesh
import bpy
from mathutils import Matrix, Vector

from .rig import V, euler_m
from .shapes import make_material


class Env:
    def __init__(self, name):
        self.name = name
        self.mats = {}       # name -> (bpy material, tile)
        self.bms = {}        # (mat, solid) -> bmesh
        self.lights = []
        self.markers = {}
        self.meta = {}
        self.extra = []      # objects created directly (e.g. imported models)
        self.offset = Vector((0, 0, 0))   # added to everything built (see at())

    def at(self, offset):
        """Build relative to an offset: ``with E.at((x, y, z)): ...``"""
        env = self

        class _At:
            def __enter__(self_):
                self_.prev = env.offset.copy()
                env.offset = env.offset + V(offset)

            def __exit__(self_, *a):
                env.offset = self_.prev
        return _At()

    # --- materials -----------------------------------------------------------
    def mat(self, name, color='#ffffff', image=None, tile=2.0, roughness=0.85, metallic=0.0, emission=None,
            strength=1.0, unlit=False, alpha=False, double_sided=False, normal=None, orm=None, glow=None):
        """``normal``, ``orm``, ``glow``: more maps (see surface.py)"""
        if normal is not None or glow is not None:
            from .figure import material
            m = material(name, image=image, rough=roughness, metal=metallic, double=double_sided, normal=normal, orm=orm)
            if glow is not None:
                nt = m.node_tree
                b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
                n = nt.nodes.new('ShaderNodeTexImage')
                n.image = glow
                nt.links.new(n.outputs['Color'], b.inputs['Emission Color'])
                b.inputs['Emission Strength'].default_value = strength
            self.mats[name] = (m, tile)
            return name
        m = make_material(('unlit_' if unlit else '') + name, color, roughness=roughness, metallic=metallic,
                          emission=emission, strength=strength, image=image, double_sided=double_sided)
        if image is not None:
            tex = next(n for n in m.node_tree.nodes if n.type == 'TEX_IMAGE')
            tex.interpolation = 'Linear'
            if alpha:
                bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
                m.node_tree.links.new(tex.outputs['Alpha'], bsdf.inputs['Alpha'])
                m.blend_method = 'CLIP' if hasattr(m, 'blend_method') else None
                m.surface_render_method = 'DITHERED'
        self.mats[name] = (m, tile)
        return name

    # --- geometry --------------------------------------------------------------
    def _bm(self, mat, solid):
        k = (mat, solid)
        if k not in self.bms:
            bm = bmesh.new()
            bm.loops.layers.uv.new('UVMap')
            self.bms[k] = bm
        return self.bms[k]

    def _finish_piece(self, bm, verts, mat, uv, M, tile=None, flip=False):
        for v in verts:
            v.co = M @ v.co + self.offset
        faces = list({f for v in verts for f in v.link_faces})
        if flip:
            bmesh.ops.reverse_faces(bm, faces=faces)
        uvl = bm.loops.layers.uv[0]
        t = tile or self.mats[mat][1]
        if callable(uv):
            for f in faces:
                for l in f.loops:
                    u, w = uv(l.vert.co)
                    l[uvl].uv = (u / t, w / t)
        elif uv == 'box':
            for f in faces:
                f.normal_update()
                n = f.normal
                ax = max(range(3), key=lambda i: abs(n[i]))
                for l in f.loops:
                    c = l.vert.co
                    if ax == 2:
                        u, w = c.x, c.y * (1 if n.z > 0 else -1)
                    elif ax == 0:
                        u, w = c.y * (1 if n.x > 0 else -1), c.z
                    else:
                        u, w = -c.x * (1 if n.y > 0 else -1), c.z
                    l[uvl].uv = (u / t, w / t)
        elif uv == 'fit':
            # project on the piece's dominant plane, normalized to its bounds
            lo = Vector((min(v.co.x for v in verts), min(v.co.y for v in verts), min(v.co.z for v in verts)))
            hi = Vector((max(v.co.x for v in verts), max(v.co.y for v in verts), max(v.co.z for v in verts)))
            sz = hi - lo
            for f in faces:
                f.normal_update()
                n = f.normal
                ax = max(range(3), key=lambda i: abs(n[i]))
                for l in f.loops:
                    c = l.vert.co - lo
                    if ax == 2:
                        u, w = c.x / max(sz.x, 1e-6), c.y / max(sz.y, 1e-6)
                    elif ax == 0:
                        u, w = c.y / max(sz.y, 1e-6), c.z / max(sz.z, 1e-6)
                        if n.x < 0:
                            u = 1 - u
                    else:
                        u, w = c.x / max(sz.x, 1e-6), c.z / max(sz.z, 1e-6)
                        if n.y > 0:
                            u = 1 - u
                    l[uvl].uv = (u, w)
        elif uv == 'cyl':
            cx = sum(v.co.x for v in verts) / len(verts)
            cy = sum(v.co.y for v in verts) / len(verts)
            lo = min(v.co.z for v in verts)
            hi = max(v.co.z for v in verts)
            for f in faces:
                us = []
                for l in f.loops:
                    a = math.atan2(l.vert.co.y - cy, l.vert.co.x - cx) / (2 * math.pi) + 0.5
                    us.append(a)
                # fix the seam
                if max(us) - min(us) > 0.5:
                    us = [u + 1 if u < 0.5 else u for u in us]
                for l, u in zip(f.loops, us):
                    l[uvl].uv = (u * t, (l.vert.co.z - lo) / max(hi - lo, 1e-6))
        return verts

    def box(self, c, size, mat, rot=None, solid=True, uv='box', tile=None, sides=None):
        """Box centred at ``c``.  ``sides`` limits faces: e.g. {'top', 'front'}."""
        bm = self._bm(mat, solid)
        vs = bmesh.ops.create_cube(bm, size=1.0)['verts']
        S = Matrix.Diagonal(Vector((*size, 1)))
        if sides is not None:
            keep = set(sides)
            dirs = {'top': (2, 1), 'bottom': (2, -1), 'left': (0, -1), 'right': (0, 1), 'front': (1, -1), 'back': (1, 1)}
            kill = []
            for f in {f for v in vs for f in v.link_faces}:
                n = f.normal
                for name, (ax, sgn) in dirs.items():
                    if name not in keep and n[ax] * sgn > 0.5:
                        kill.append(f)
            bmesh.ops.delete(bm, geom=kill, context='FACES_ONLY')
        M = Matrix.Translation(V(c)) @ euler_m(rot).to_4x4() @ S
        return self._finish_piece(bm, vs, mat, uv, M, tile)

    def box_mm(self, lo, hi, mat, **kw):
        lo, hi = V(lo), V(hi)
        return self.box((lo + hi) / 2, hi - lo, mat, **kw)

    def cyl(self, a, b, r, mat, r2=None, segs=16, solid=True, uv='cyl', tile=1.0, cap=True):
        bm = self._bm(mat, solid)
        a, b = V(a), V(b)
        ab = b - a
        q = Vector((0, 0, 1)).rotation_difference(ab.normalized())
        vs = bmesh.ops.create_cone(bm, cap_ends=cap, cap_tris=False, segments=segs, radius1=r,
                                   radius2=r if r2 is None else r2, depth=ab.length)['verts']
        M = Matrix.Translation((a + b) / 2) @ q.to_matrix().to_4x4()
        return self._finish_piece(bm, vs, mat, uv, M, tile)

    def sphere(self, c, r, mat, segs=(16, 10), solid=False, uv='box', rot=None, tile=None):
        bm = self._bm(mat, solid)
        if not isinstance(r, (tuple, list, Vector)):
            r = (r, r, r)
        vs = bmesh.ops.create_uvsphere(bm, u_segments=segs[0], v_segments=segs[1], radius=1.0)['verts']
        M = Matrix.Translation(V(c)) @ euler_m(rot).to_4x4() @ Matrix.Diagonal(Vector((*r, 1)))
        return self._finish_piece(bm, vs, mat, uv, M, tile)

    def torus(self, c, R, r, mat, axis=(0, 0, 1), segs=20, rsegs=8, solid=False):
        from .shapes import bm_torus
        bm = self._bm(mat, solid)
        vs = bm_torus(bm, (0, 0, 0), R, r, axis=(0, 0, 1), segs=segs, rsegs=rsegs)
        q = Vector((0, 0, 1)).rotation_difference(V(axis).normalized())
        M = Matrix.Translation(V(c)) @ q.to_matrix().to_4x4()
        return self._finish_piece(bm, vs, mat, 'box', M, 0.5)

    def quad(self, pts, mat, solid=False, uv='fit', tile=None, double=False):
        bm = self._bm(mat, solid)
        vs = [bm.verts.new(V(p)) for p in pts]
        bm.faces.new(vs)
        if double:
            vs2 = [bm.verts.new(V(p)) for p in reversed(pts)]
            bm.faces.new(vs2)
            vs = vs + vs2
        return self._finish_piece(bm, vs, mat, uv, Matrix.Identity(4), tile)

    def quad_uv(self, pts, uvs, mat, solid=False, double=False):
        bm = self._bm(mat, solid)
        uvl = bm.loops.layers.uv[0]
        vs = [bm.verts.new(V(p) + self.offset) for p in pts]
        f = bm.faces.new(vs)
        for l, uv in zip(f.loops, uvs):
            l[uvl].uv = uv
        if double:
            vs2 = [bm.verts.new(V(p) + self.offset) for p in reversed(pts)]
            f2 = bm.faces.new(vs2)
            for l, uv in zip(f2.loops, list(reversed(uvs))):
                l[uvl].uv = uv
            vs += vs2
        return vs

    def prism(self, outline, z0, z1, mat, solid=True, uv='box', tile=None, M=None):
        """Extrude a 2D outline (x, y) between heights z0..z1."""
        bm = self._bm(mat, solid)
        bot = [bm.verts.new((x, y, z0)) for x, y in outline]
        top = [bm.verts.new((x, y, z1)) for x, y in outline]
        bm.faces.new(top)
        bm.faces.new(list(reversed(bot)))
        n = len(outline)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((bot[i], bot[j], top[j], top[i]))
        return self._finish_piece(bm, bot + top, mat, uv, M or Matrix.Identity(4), tile)

    def wall_with_openings(self, x0, x1, y, z0, z1, mat, holes=(), thickness=0.3, axis='x', solid=True, tile=None):
        """A wall along X (or Y) with rectangular openings [(a0, a1, h0, h1)] cut as separate boxes."""
        # split into vertical strips between holes, and lintel/sill pieces
        cuts = sorted(holes)
        pos = x0
        pieces = []
        for (a0, a1, h0, h1) in cuts:
            if a0 > pos:
                pieces.append((pos, a0, z0, z1))
            if h0 > z0:
                pieces.append((a0, a1, z0, h0))
            if h1 < z1:
                pieces.append((a0, a1, h1, z1))
            pos = a1
        if pos < x1:
            pieces.append((pos, x1, z0, z1))
        for (a, b, h0, h1) in pieces:
            if axis == 'x':
                self.box_mm((a, y - thickness / 2, h0), (b, y + thickness / 2, h1), mat, solid=solid, tile=tile)
            else:
                self.box_mm((y - thickness / 2, a, h0), (y + thickness / 2, b, h1), mat, solid=solid, tile=tile)

    def rubble(self, c, radius, mat, n=8, seed=1, size=(0.15, 0.45), solid=False):
        import random
        rnd = random.Random(seed)
        c = V(c)
        for _ in range(n):
            a = rnd.random() * 2 * math.pi
            d = rnd.random() ** 0.6 * radius
            s = size[0] + rnd.random() * (size[1] - size[0])
            p = c + V(math.cos(a) * d, math.sin(a) * d, s * 0.3)
            self.box(p, (s * (0.8 + rnd.random() * 0.6), s * (0.7 + rnd.random() * 0.6), s * (0.4 + rnd.random() * 0.5)), mat,
                     rot=(rnd.random() * 40 - 20, rnd.random() * 40 - 20, rnd.random() * 360), solid=solid)

    def tyre(self, c, mat, axis=(0, 0, 1), R=0.32, r=0.12, solid=False):
        return self.torus(c, R, r, mat, axis=axis, segs=18, rsegs=8, solid=solid)

    def tyre_pile(self, c, mat, n=5, seed=1):
        import random
        rnd = random.Random(seed)
        c = V(c)
        for i in range(n):
            if i < 3:
                p = c + V((i - 1) * 0.62, rnd.uniform(-0.1, 0.1), 0.12)
                self.tyre(p, mat, axis=(rnd.uniform(-0.1, 0.1), rnd.uniform(-0.1, 0.1), 1))
            elif i < 5:
                p = c + V((i - 3.5) * 0.62, rnd.uniform(-0.1, 0.1), 0.36)
                self.tyre(p, mat, axis=(rnd.uniform(-0.15, 0.15), 0.1, 1))
            else:
                p = c + V(rnd.uniform(-0.6, 0.6), rnd.uniform(-0.8, 0.8), 0.33)
                self.tyre(p, mat, axis=(1, rnd.uniform(-0.3, 0.3), 0.2))

    # --- markers -----------------------------------------------------------
    def marker(self, name, pos, yaw=0.0):
        self.markers[name] = (V(pos) + self.offset, yaw)

    def light(self, pos, color='#ffb060', intensity=1.0, range_=8.0, flicker=0.0, name=None, fire=0.0):
        """``fire``: width of the fire burning at ``pos`` (the game draws the flames)"""
        name = name or f'light_{len(self.lights)}'
        self.lights.append(dict(name=name, color=color, intensity=intensity, range=range_, flicker=flicker, fire=fire))
        self.markers[name] = (V(pos) + self.offset, 0.0)

    # --- output ------------------------------------------------------------
    def finish(self):
        objs = []
        for (mat, solid), bm in self.bms.items():
            name = f'{mat}{"_col" if solid else ""}'
            me = bpy.data.meshes.new(name)
            bm.normal_update()
            bm.to_mesh(me)
            bm.free()
            me.materials.append(self.mats[mat][0])
            sm = (mat, solid) in self.meta.get('smooth', set())
            for p in me.polygons:
                p.use_smooth = sm
            ob = bpy.data.objects.new(name, me)
            bpy.context.scene.collection.objects.link(ob)
            objs.append(ob)
        for name, (pos, yaw) in self.markers.items():
            e = bpy.data.objects.new(name, None)
            e.empty_display_type = 'ARROWS'
            e.location = pos
            e.rotation_euler = (0, 0, math.radians(yaw))
            bpy.context.scene.collection.objects.link(e)
            objs.append(e)
        self.bms = {}
        return objs + self.extra

    def smooth(self, mat, solid=False):
        """Mark a material's mesh for smooth shading (applied in finish)."""
        self.meta.setdefault('smooth', set()).add((mat, solid))
