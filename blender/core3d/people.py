"""People as painted sculptures: signed distance fields meshed, brought down to the game's budget, laid out in one
texture and painted by position. What the mutant, the kid and the ninja share: the colours of 1996 turned into paint,
masks and strokes, creases, UV layout, the texture's raster, and a hand with jointed fingers.
"""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from .sculpt import (Box, Cone, Ell, Field, Path, activate, delete_verts, dilate, islands_keep, lowpoly, np_image, set_weights,
                     smoothstep, tris, verts_np)


def table(xs, ys, n=400):
    """A smooth curve through (x, y), as a lookup for np.interp."""
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    m = np.gradient(ys, xs)
    X = np.linspace(xs[0], xs[-1], n)
    i = np.clip(np.searchsorted(xs, X) - 1, 0, len(xs) - 2)
    h = xs[i + 1] - xs[i]
    t = (X - xs[i]) / h
    Y = ((2 * t**3 - 3 * t**2 + 1) * ys[i] + (t**3 - 2 * t**2 + t) * h * m[i] + (-2 * t**3 + 3 * t**2) * ys[i + 1]
         + (t**3 - t**2) * h * m[i + 1])
    return lambda v: np.interp(v, X, Y)


# ---------------------------------------------------------------------------
# Colours: what 1996 has on the screen, and what has to be painted for it (tools/look/paint.py)
# ---------------------------------------------------------------------------

def _screen(g, E=1.1, C=1.25):
    lin = (g**2.2)**2.2 * E
    out = (1 - 2**(-1.590579 * lin))**(1 / 2.2)
    return out + (C - 1) * (out * out * (3 - 2 * out) - out)


_G = np.linspace(0, 1, 2048)
_S = _screen(_G)


def ink(h):
    rgb = np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    return np.interp(rgb, _S, _G)


class Paint:
    """Colours laid over one another by masks of 0..1. Each character makes his own of it with ``C``, his colours."""
    C = {}

    def __init__(self, n, c):
        self.a = np.tile(self.C[c], (n, 1))

    def lay(self, c, m):
        m = np.clip(np.asarray(m, float), 0, 1)[:, None]
        self.a = self.a * (1 - m) + self.C[c] * m
        return self


def edge(d, w=0.0007):
    """1 inside (d < 0), 0 outside, a clean edge."""
    return np.clip(0.5 - d / (2 * w), 0, 1)


def seg(P, a, b, r0, r1=None):
    return Cone(a, b, r0, r1).sd(P[:, 0], P[:, 1], P[:, 2])


def stroke(P, pts, r):
    return Path(pts, r).sd(P[:, 0], P[:, 1], P[:, 2])


class Creases:
    """How deep in a fold a point of the surface lies: the field against itself, blurred."""

    def __init__(self, F, n=5):
        G = Field(F.lo, F.lo + (F.n - 1) * F.v, F.v)
        G.d = np.clip(F.d, -0.1, 0.1).copy()
        G.n = np.array(G.d.shape)
        a = G.d.copy()
        G.blur(n)
        G.d = a - G.d
        self.G = G

    def __call__(self, P):
        return self.G.sample(P)


def one(b):
    return lambda P: {b: np.ones(len(P))}


# ---------------------------------------------------------------------------
# Layout and texture
# ---------------------------------------------------------------------------

def clean(ob):
    """The symmetric decimation leaves faces doubled along the middle, one of them inside out."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    seen, twice = set(), []
    for f in bm.faces:
        k = frozenset(v.index for v in f.verts)
        (twice.append(f) if k in seen else seen.add(k))
    bmesh.ops.delete(bm, geom=twice, context='FACES_ONLY')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()


def relax(ob, w, n):
    """Weights evened out over the surface, ``n`` times: skin that folds instead of tearing (an armpit)."""
    E = np.empty(len(ob.data.edges) * 2, int)
    ob.data.edges.foreach_get('vertices', E)
    E = E.reshape(-1, 2)
    W = np.stack(list(w.values()), 1)
    deg = np.bincount(E.ravel(), minlength=len(W))[:, None]
    for _ in range(n):
        S = np.zeros_like(W)
        np.add.at(S, E[:, 0], W[E[:, 1]])
        np.add.at(S, E[:, 1], W[E[:, 0]])
        W = 0.5 * W + 0.5 * S / np.maximum(deg, 1)
    return dict(zip(w, W.T))


def mirrored(ob, name):
    """His right side's copy: mirrored, the same texture."""
    c = ob.copy()
    c.data = ob.data.copy()
    c.name = c.data.name = name
    bpy.context.scene.collection.objects.link(c)
    c.data.transform(Matrix.Scale(-1, 4, (1, 0, 0)))
    c.data.flip_normals()
    for g in c.vertex_groups:
        if g.name.endswith('.L'):
            g.name = g.name[:-1] + 'R'
    return c


def unwrap(ob, angle=62):
    activate(ob)
    if not ob.data.uv_layers:
        ob.data.uv_layers.new(name='UVMap')
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=0.0, area_weight=0.6)
    bpy.ops.object.mode_set(mode='OBJECT')


def split_overlaps(ob, size=1024):
    """Faces the projection laid over others get an island of their own."""
    me = ob.data
    n = len(me.loops)
    uv = np.empty(n * 2)
    me.uv_layers[0].data.foreach_get('uv', uv)
    uv = uv.reshape(-1, 2)
    own = np.full((size, size), -1)
    k = 0
    P = verts_np(ob)
    me.calc_loop_triangles()
    for t in sorted(me.loop_triangles, key=lambda t: -t.area):
        ls = list(t.loops)
        a, b, c = uv[ls] * (size - 2) + 1
        d = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        x0, y0 = np.floor(np.min([a, b, c], 0)).astype(int)
        x1, y1 = np.ceil(np.max([a, b, c], 0)).astype(int) + 1
        x0, y0 = max(x0, 0), max(y0, 0)
        if abs(d) < 1e-6 or x1 <= x0 or y1 <= y0:
            continue
        X, Y = np.meshgrid(np.arange(x0, min(x1, size)), np.arange(y0, min(y1, size)))
        w1 = ((X - a[0]) * (c[1] - a[1]) - (Y - a[1]) * (c[0] - a[0])) / d
        w2 = ((b[0] - a[0]) * (Y - a[1]) - (b[1] - a[1]) * (X - a[0])) / d
        m = (w1 > 0.02) & (w2 > 0.02) & (w1 + w2 < 0.98)
        if not m.any():
            continue
        sub = own[y0:y1, x0:x1]
        if (sub[m] >= 0).mean() > 0.25:
            # laid out flat by itself, beside the others
            p = P[list(t.vertices)]
            e1 = p[1] - p[0]
            l1 = max(np.linalg.norm(e1), 1e-9)
            e1 = e1 / l1
            v = p[2] - p[0]
            q = np.array([[0, 0], [l1, 0], [v @ e1, np.linalg.norm(v - e1 * (v @ e1))]])
            s = math.sqrt(abs(d) / (size**2) / max(l1 * q[2, 1], 1e-12))
            uv[ls] = q * s + np.array([2.0 + 0.05 * (k % 200), 0.05 * (k // 200)])
            k += 1
        else:
            sub[m] = 1
    me.uv_layers[0].data.foreach_set('uv', uv.ravel())
    return k


def scale_uv(ob, k):
    """Make the texels of a piece ``k`` times the common density: islands in metres, times k."""
    me = ob.data
    n = len(me.loops)
    uv = np.empty(n * 2)
    me.uv_layers[0].data.foreach_get('uv', uv)
    uv = uv.reshape(-1, 2)
    me.calc_loop_triangles()
    P = verts_np(ob)
    T = np.array([t.vertices[:] for t in me.loop_triangles])
    L = np.array([t.loops[:] for t in me.loop_triangles])
    A3 = np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1).sum() / 2
    a, b, c = uv[L[:, 0]], uv[L[:, 1]], uv[L[:, 2]]
    A2 = np.abs((b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])).sum() / 2
    uv *= math.sqrt(A3 / max(A2, 1e-12)) * k
    me.uv_layers[0].data.foreach_set('uv', uv.ravel())


def pack(obs, margin=0.0022):
    activate(*obs)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(margin=margin, rotate=True, scale=True, margin_method='FRACTION')
    bpy.ops.object.mode_set(mode='OBJECT')


def raster(ob, size, pos, own, idx):
    """Write the place on the body of every texel of a piece."""
    me = ob.data
    me.calc_loop_triangles()
    P = verts_np(ob)
    uv = np.empty(len(me.loops) * 2)
    me.uv_layers[0].data.foreach_get('uv', uv)
    uv = uv.reshape(-1, 2) * size - 0.5
    for t in me.loop_triangles:
        a, b, c = (uv[i] for i in t.loops)
        x0, y0 = np.floor(np.minimum(np.minimum(a, b), c)).astype(int) - 1
        x1, y1 = np.ceil(np.maximum(np.maximum(a, b), c)).astype(int) + 2
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, size), min(y1, size)
        d = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(d) < 1e-9 or x1 <= x0 or y1 <= y0:
            continue
        X, Y = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1))
        w1 = ((X - a[0]) * (c[1] - a[1]) - (Y - a[1]) * (c[0] - a[0])) / d
        w2 = ((b[0] - a[0]) * (Y - a[1]) - (b[1] - a[1]) * (X - a[0])) / d
        w0 = 1 - w1 - w2
        e = 0.6 / math.sqrt(abs(d))
        m = (w0 > -e) & (w1 > -e) & (w2 > -e)
        inside = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
        m &= inside | (own[y0:y1, x0:x1] < 0)
        if not m.any():
            continue
        q = w0[m][:, None] * P[t.vertices[0]] + w1[m][:, None] * P[t.vertices[1]] + w2[m][:, None] * P[t.vertices[2]]
        pos[y0:y1, x0:x1][m] = q
        own[y0:y1, x0:x1][m] = idx


def material(name, img, glow=False):
    m = bpy.data.materials.get(name)
    if m:
        bpy.data.materials.remove(m)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = img
    t.location = (-320, 200)
    nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.9
    b.inputs['Metallic'].default_value = 0.0
    if glow:
        nt.links.new(t.outputs['Color'], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = 1.0
    nt.nodes.active = t
    m.use_backface_culling = not glow
    return m


# piece: field (or a function that makes the object), triangles, texel density, paint, weights, material, mirrored to his right
# (and, for something the game shows and hides by itself, the name of the object it belongs to)
def assemble(who, ar, specs, size=2048, symmetric=(), hide=None, log=print):
    """Mesh, weight, lay out and paint the pieces and join them into one object on the armature."""
    hide = hide or {}
    pieces = []
    for name, F, n, k, paint, weigh, mat, mir, *part in specs:
        if callable(F):
            ob, cr = F(), None
        else:
            hi = F.mesh(name + '_hi')
            islands_keep(hi, 0.05)
            ob = lowpoly(hi, name, n, symmetric=name in symmetric)
            bpy.data.objects.remove(hi)
            clean(ob)
            cr = Creases(F)
        P = verts_np(ob)
        if name in hide:
            delete_verts(ob, hide[name](P))
        w = weigh(verts_np(ob))
        set_weights(ob, relax(ob, w, weigh.relax) if hasattr(weigh, 'relax') else w)
        ob.data.polygons.foreach_set('use_smooth', [True] * len(ob.data.polygons))
        unwrap(ob)
        lapped = split_overlaps(ob)
        scale_uv(ob, k)
        pieces.append((ob, paint, cr, mat, mir, part[0] if part else ''))
        log(f'{name}: {tris(ob)} tris, {lapped} lapped')
    pack([p[0] for p in pieces])
    pos = np.zeros((size, size, 3))
    own = np.full((size, size), -1, np.int16)
    for i, p in enumerate(pieces):
        raster(p[0], size, pos, own, i)
    img = np.zeros((size, size, 3), np.float32)
    for i, (ob, paint, cr, *_) in enumerate(pieces):
        m = own == i
        img[m] = paint(pos[m], cr)
    dilate([img], own >= 0, 10)
    im = np_image(f'{who.lower()}_paint', img)
    mats = {k: material(f'{who.lower()}_{k}', im, glow=k == 'eyes') for k in ('body', 'mouth', 'eyes')}
    parts = {}
    for ob, _, _, mat, mir, part in pieces:
        ob.data.materials.clear()
        ob.data.materials.append(mats[mat])
        ob.data.polygons.foreach_set('material_index', [0] * len(ob.data.polygons))
        parts.setdefault(part, []).append(ob)
        if mir:
            parts[part].append(mirrored(ob, ob.name + '_R'))
    out = []
    for part, obs in sorted(parts.items()):
        activate(*obs[1:], obs[0])
        if len(obs) > 1:
            bpy.ops.object.join()
        ob = bpy.context.view_layer.objects.active
        ob.name = ob.data.name = who + (f'_{part}' if part else '')
        ob.parent = ar
        md = ob.modifiers.new('Armature', 'ARMATURE')
        md.object = ar
        out.append(ob)
    return out, []


# ---------------------------------------------------------------------------
# A hand with jointed fingers
# ---------------------------------------------------------------------------

class Hand:
    """His left hand at ``wrist``, ``d`` along it; ``k`` its size, ``fat`` how thick the fingers are.
    t is the thumb's side, n out of the palm."""
    # base along d, across t, fan (degrees), lengths, radii
    FINGERS = {
        # (four fingers with the thumb, as every hand of 1996 is drawn: three broad ones)
        'index': (0.183, 0.082, 7, (0.080, 0.058, 0.047), (0.0410, 0.0380, 0.0355, 0.0290)),
        'middle': (0.195, 0.000, 0, (0.086, 0.062, 0.050), (0.0425, 0.0395, 0.0370, 0.0300)),
        'pinky': (0.176, -0.082, -8, (0.072, 0.052, 0.043), (0.0390, 0.0360, 0.0335, 0.0275)),
    }
    THUMB = (((0.075, (0.62, 0.72, 0.25)), (0.058, (0.78, 0.55, 0.30)), (0.046, (0.86, 0.40, 0.32))), (0.040, 0.036, 0.033, 0.027))

    def __init__(self, wrist, d, k=1.0, fat=1.0, width=1.0, forward=(0, -1, 0)):
        from .rig import V
        self.w, self.d, self.k, self.fat, self.width = V(wrist), V(d).normalized(), k, fat, width
        f = V(forward)
        self.t = (f - self.d * f.dot(self.d)).normalized()
        n = self.d.cross(self.t).normalized()
        self.n = -n if n.x > 0 else n
        self.H = Matrix((self.d, self.t, self.n)).transposed()

    def pt(self, d, t=0.0, n=0.0):
        return self.w + (self.d * d + self.t * (t * self.width) + self.n * n) * self.k

    def chain(self, name):
        """The joints of a finger (or the thumb) and its radii at them."""
        if name == 'thumb':
            ls, rs = self.THUMB
            pts = [self.pt(0.055, 0.085, 0.015)]
            for l, w in ls:
                pts.append(pts[-1] + (self.d * w[0] + self.t * w[1] + self.n * w[2]).normalized() * l * self.k)
        else:
            b, t, fan, ls, rs = self.FINGERS[name]
            a = math.radians(fan)
            dr = (self.d * math.cos(a) + self.t * math.sin(a)).normalized()
            pts = [self.pt(b, t)]
            for i, l in enumerate(ls):
                c = math.radians((3, 12, 20)[i])
                pts.append(pts[-1] + (dr * math.cos(c) + self.n * math.sin(c)) * l * self.k)
        return pts, tuple(r * self.k * self.fat for r in rs)

    @property
    def names(self):
        return (*self.FINGERS, 'thumb')

    def bones(self, s):
        """Adds ``index1.L`` .. ``thumb3.L`` and the axes they bend about."""
        from .rig import V
        flex = getattr(s, 'flex_axis', None) or {}
        for f in self.names:
            p, _ = self.chain(f)
            par = 'hand.L'
            for i in range(3):
                n = f'{f}{i + 1}.L'
                s.add(n, p[i], p[i + 1], par)
                par = n
                if f == 'thumb':
                    a = (p[i + 1] - p[i]).normalized().cross((self.n * 0.75 - self.t * 0.65).normalized()).normalized()
                else:
                    a = self.d.cross(self.n).normalized()
                flex[n], flex[n[:-1] + 'R'] = a, V(a.x, -a.y, -a.z)      # an axis of rotation mirrors as a pseudovector
        s.flex_axis = flex

    def bounds(self, back=0.12, pad=0.05):
        P = np.array([tuple(self.pt(d, t, n)) for d in (-back, 0.42) for t in (-0.17, 0.25) for n in (-0.13, 0.17)])
        return P.min(0) - pad * self.k, P.max(0) + pad * self.k

    def add_to(self, F):
        k, H, fat = self.k, self.H, self.fat
        F.add(Box(self.pt(0.105), (0.102 * k, 0.121 * k * self.width, 0.056 * k * fat), 0.048 * k, H), 0.030 * k)
        F.add(Ell(self.pt(0.065, 0.072, 0.030), (0.080 * k, 0.050 * k, 0.042 * k), H), 0.020 * k)
        F.add(Ell(self.pt(0.085, -0.070, 0.026), (0.085 * k, 0.045 * k, 0.040 * k), H), 0.020 * k)
        for n in self.FINGERS:
            p, rs = self.chain(n)
            b, t = self.FINGERS[n][:2]
            F.add(Cone(tuple(self.pt(b - 0.07, t * 0.86, -0.012)), tuple(p[0]), rs[0] * 0.9, rs[0]), 0.012 * k)
            F.add(Path([tuple(q) for q in p], rs), 0.004 * k)
        p, rs = self.chain('thumb')
        F.add(Path([tuple(q) for q in p], rs), 0.012 * k)
        return F

    def weights(self, P, soft=0.045):
        a = (P - np.array(self.w)) @ np.array(self.d) / self.k
        hand = smoothstep(-soft, soft, a)
        w = {'forearm.L': 1 - hand, 'hand.L': hand.copy()}
        best, who = np.full(len(P), 9.0), np.full(len(P), -1)
        ch = [self.chain(n) for n in self.names]
        for i, (p, r) in enumerate(ch):
            d = Path([tuple(q) for q in p], r).sd(*P.T)
            m = d < best
            best[m], who[m] = d[m], i
        for i, n in enumerate(self.names):
            p, m = ch[i][0], who == i
            s, X = np.zeros(m.sum()), P[m]
            for j in range(3):                                    # how far along the finger, in joints
                q, e = np.array(p[j]), np.array(p[j + 1]) - np.array(p[j])
                tt = (X - q) @ e / (e @ e)
                s = np.where(tt > 0, j + np.clip(tt, 0, 1), s) if j else np.clip(tt, -2, 1)
            b, base = 0.20, w['hand.L'][m]
            g1, g2, g3 = smoothstep(-b * 1.2, b * 1.2, s), smoothstep(1 - b, 1 + b, s), smoothstep(2 - b, 2 + b, s)
            for nm, v in (('1', g1 * (1 - g2)), ('2', g2 * (1 - g3)), ('3', g3)):
                w.setdefault(f'{n}{nm}.L', np.zeros(len(P)))[m] = base * v
            w['hand.L'][m] = base * (1 - g1)
        return w


FIST = ((62, 88, 62), (28, 38, 46))                 # the fingers' three joints, the thumb's
CLAW = ((14, 52, 46), (4, 18, 26))
SPLAY = ((-6, 22, 24), (-16, 8, 14))
OPEN = ((-12, 6, 8), (-14, 2, 6))
LIMP = ((16, 26, 20), (2, 10, 12))


def grip(L=LIMP, R=None):
    """Both hands' fingers, as a pose."""
    from .moves import P
    fl = {}
    for sd, (f, th) in (('L', L), ('R', R or L)):
        for k, n in enumerate(Hand.FINGERS):
            for i in range(3):
                fl[f'{n}{i + 1}.{sd}'] = f[i] * (1 + 0.05 * (k - 1))
        for i in range(3):
            fl[f'thumb{i + 1}.{sd}'] = th[i]
    return P(flex=fl)


def fan(H, L, R=None):
    """The fingers spread like a fan, ``L``/``R`` degrees from the middle to the outermost."""
    from .moves import P
    out = {}
    for sd, deg in (('L', L), ('R', L if R is None else R)):
        a = H.d.cross(H.t).normalized()
        if sd == 'R':
            a = Vector((a.x, -a.y, -a.z))
        for k, n in zip((1, 0, -1), Hand.FINGERS):
            e = Matrix.Rotation(math.radians(deg * k), 3, a).to_euler('XYZ')
            out[f'{n}1.{sd}'] = tuple(math.degrees(x) for x in e)
    return P(**{k: v for k, v in out.items()})
