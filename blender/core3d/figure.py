"""Sculpted people of any build, the way Sean is made.

A ``Figure`` is a set of pieces (skin, clothes, shoes, props).  Each piece is
sculpted as a signed distance field, turned into a game mesh, baked, painted
per texel and skinned.  The body parts here are Sean's anatomy in terms of the
skeleton and a few measures, so they fit a fat brawler as well as a goblin:

``T``      maps "canonical" torso coordinates (Sean's upright torso, metres) to
           the character's own: longer, wider, deeper, hunched
``head``   is sculpted in canonical head space (centre 0, Sean's size) and then
           stretched, so eyes, mouth, beard and paint keep working
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field as dfield

import bpy
import numpy as np
from mathutils import Matrix, Vector

from . import sculpt as K
from .paint import rgb
from .rig import V
from .sculpt import Box, Cone, Ell, Field, Fn, Path, smax, smin, smoothstep

FINGERS = ('thumb', 'index', 'middle', 'ring', 'pinky')
FINGER_R = {'thumb': 0.0118, 'index': 0.0101, 'middle': 0.0105, 'ring': 0.01, 'pinky': 0.0088}
BODY_BONES = ['hips', 'spine', 'chest', 'neck', 'head'] + [f'{b}.{d}' for d in 'LR' for b in (
    'clavicle', 'upperarm', 'forearm', 'hand', 'thigh', 'shin', 'foot', 'toe')]
TORSO = ['hips', 'spine', 'chest', 'clavicle.L', 'clavicle.R', 'upperarm.L', 'upperarm.R', 'neck']
LEGS = ['hips', 'spine', 'thigh.L', 'thigh.R', 'shin.L', 'shin.R', 'foot.L', 'foot.R']
EYE = np.array([0.0315, -0.0715, 0.006])
EYE_R = 0.0128
MOUTH_Z = -0.061


# ---------------------------------------------------------------------------
# Skeleton extras
# ---------------------------------------------------------------------------

def frame(s, bone):
    R = np.array(s.rest_matrix(bone))
    return R[:, 0], R[:, 1], R[:, 2]


def add_fingers(s, k=1.0):
    """Five jointed fingers on both hands (``k`` = size compared with Sean's)"""
    s.flex_axis = getattr(s, 'flex_axis', {})
    s.flex_axis_palm = getattr(s, 'flex_axis_palm', {})
    s.hand_k = k
    x, y, z = (Vector(a) for a in frame(s, 'hand.L'))
    w = s.head('hand.L')
    p = lambda a, b, c: w + (y * a + x * b + z * c) * k
    spec = {'index': (0.094, 0.0305, (0.042, 0.027, 0.023), 5), 'middle': (0.097, 0.0095, (0.046, 0.03, 0.025), 1),
            'ring': (0.094, -0.0115, (0.042, 0.028, 0.024), -3), 'pinky': (0.087, -0.0315, (0.033, 0.021, 0.02), -8)}

    def digit(name, root, direc, palm, lens, parent, curl):
        axis = direc.cross(palm).normalized()
        a, d, par = root, direc.normalized(), parent
        for i, ln in enumerate(lens, 1):
            d = Matrix.Rotation(math.radians(curl[i - 1]), 3, axis) @ d
            b = a + d * ln * k
            s.add(f'{name}{i}.L', a, b, par)
            s.flex_axis[f'{name}{i}.L'] = axis.copy()
            s.flex_axis[f'{name}{i}.R'] = Vector((axis.x, -axis.y, -axis.z))
            par, a = f'{name}{i}.L', b
        s.flex_axis_palm[f'{name}.L'] = palm
    for f, (along, lat, lens, fan) in spec.items():
        d = (y * math.cos(math.radians(fan)) + z * math.sin(math.radians(fan))).normalized()
        digit(f, p(along, -0.002, lat), d, x, lens, 'fingers.L', (7, 9, 7))
    tp = (x * 0.62 - z * 0.75 + y * 0.1).normalized()
    td = (y * 0.72 + z * 0.62 + x * 0.3).normalized()
    tp = (tp - td * tp.dot(td)).normalized()
    digit('thumb', p(0.032, 0.013, 0.03), td, tp, (0.037, 0.031, 0.026), 'hand.L', (0, 8, 10))


def grip_point(s, side='R'):
    """Where a fist closes round a handle, and the handle's direction (thumb side)"""
    x, y, z = (Vector(a) for a in frame(s, 'hand.L'))
    g = s.head('hand.L') + (y * 0.083 + x * 0.0345) * s.hand_k
    if side == 'R':
        return Vector((-g.x, g.y, g.z)), Vector((-z.x, z.y, z.z)), Vector((x.x, -x.y, -x.z))
    return g, z, -x


def add_jaw(s, hc, k=1.0):
    s.add('jaw', Vector(hc) + V(0, -0.004, -0.03) * k, Vector(hc) + V(0, -0.085, -0.1) * k, 'head')


# ---------------------------------------------------------------------------
# Finger poses
# ---------------------------------------------------------------------------

def fingers(side, curl, thumb=(10, 20, 20), spread=0.0):
    """Finger curl in degrees for the three joints of the four fingers"""
    f = {}
    for i, n in enumerate(FINGERS[1:]):
        for j in range(3):
            f[f'{n}{j + 1}.{side}'] = curl[j] * (1 + spread * (i - 1.5))
    for j in range(3):
        f[f'thumb{j + 1}.{side}'] = thumb[j]
    return {'flex': f}


def both(*a, **k):
    return {'flex': {**fingers('L', *a, **k)['flex'], **fingers('R', *a, **k)['flex']}}


FIST = both((72, 88, 55), (28, 38, 42))
GRIP = both((58, 72, 42), (26, 30, 34))
RELAX = both((22, 28, 18), (8, 12, 12), 0.16)
CLAW = both((14, 40, 32), (-8, 14, 22), 0.2)
OPEN = both((4, 8, 6), (-12, 0, 0), 0.6)


# ---------------------------------------------------------------------------
# Torso space
# ---------------------------------------------------------------------------

class Torso:
    """Canonical torso space -> the character's"""
    BASE, LEN = 0.96, 0.56

    def __init__(self, s, w=1.0, d=1.0):
        p = s.params
        self.w, self.d = w, d
        self.k = p['torso'] / self.LEN
        self.base = p['hip_h'] + 0.03
        self.h = math.radians(p['hunch'])
        self.R = Matrix.Rotation(self.h, 3, 'X')
        self.sn, self.cs = math.sin(self.h), math.cos(self.h)

    def p(self, x, y, z):
        u = (z - self.BASE) * self.k
        y = y * self.d
        if u < 0:                           # the pelvis stays upright
            return np.array((x * self.w, y, self.base + u))
        return np.array((x * self.w, y * self.cs - u * self.sn, self.base + u * self.cs + y * self.sn))

    def inv(self, x, y, z):
        """World arrays -> canonical x, y, z"""
        zz, yy = z - self.base, y
        u = -yy * self.sn + zz * self.cs
        v = yy * self.cs + zz * self.sn
        up = u > 0
        cu = np.where(up, u, zz) / self.k + self.BASE
        cv = np.where(up, v, yy) / self.d
        return x / self.w, cv, cu

    def ell(self, c, r, rot=None):
        from .sculpt import _rot
        R = self.R.copy() if c[2] > self.BASE else Matrix.Identity(3)
        if rot is not None:
            from .rig import euler_m
            R = R @ euler_m(rot)
        return Ell(tuple(self.p(*c)), (r[0] * self.w, r[1] * self.d, r[2] * self.k), R)

    def cone(self, a, b, r0, r1):
        m = (self.w + self.d) / 2
        return Cone(tuple(self.p(*a)), tuple(self.p(*b)), r0 * m, r1 * m)

    def path(self, pts, r):
        return Path([tuple(self.p(*q)) for q in pts], r)


def torso_field(T, voxel=0.004, muscle=1.0, belly=None, chest=1.0, lo=None, hi=None, waist=1.0, lats=1.0):
    """The bare torso.  ``belly``: (forward, width, height, canonical z) of a paunch; ``waist``: how wide the
    waist is (the pelvis follows half way); ``lats``: how far the back spreads under the arms"""
    hipw = (1 + waist) / 2
    F = Field(lo or (-0.42, -0.5, T.base - 0.16), hi or (0.42, 0.34, T.base + T.LEN * T.k + 0.2), voxel, reach=0.08)
    e, c = T.ell, T.cone
    F.add(e((0, 0.012, 1.345), (0.172 * chest, 0.118, 0.155)))
    F.add(e((0, 0.004, 1.17), (0.138 * waist, 0.1 * (1 + waist) / 2, 0.15)), 0.05)
    F.add(e((0, 0.012, 1.02), (0.146 * hipw, 0.108, 0.11)), 0.05)
    F.add(c((0.05, 0.016, 1.452), (0.2, 0.01, 1.452), 0.066, 0.056), 0.05, sym=True)
    F.add(c((0.02, 0.026, 1.55), (0.175, 0.022, 1.478), 0.044, 0.038), 0.045, sym=True)
    m = muscle
    soft = 0.022 + 0.03 * (1 - min(1, m))
    F.add(e((0.079, -0.074, 1.392), (0.088 * chest, 0.05, 0.064), (8, 0, -14)), soft, sym=True)
    F.add(e((0.132 + 0.05 * (lats - 1), 0.04, 1.315 + 0.02 * (lats - 1)), (0.056 * lats, 0.072, 0.14), (0, 14 + 20 * (lats - 1), 0)), 0.04, sym=True)
    F.add(e((0.085, 0.086, 1.4), (0.075, 0.042, 0.09), (0, 12, 0)), 0.03, sym=True)
    if belly:
        f, w, h, z = belly
        F.add(e((0, -0.05 - f * 0.45, z), (w, 0.09 + f * 0.55, h)), 0.06)
        F.add(e((0, -0.03 - f * 0.4, z - h * 0.42), (w * 0.95, 0.09 + f * 0.48, h * 0.62)), 0.05)      # it sags
        F.add(e((w * 0.72, -0.01, z - 0.03), (0.07, 0.1, h * 0.75)), 0.05, sym=True)                   # love handles
        F.cut(T.path([(0, -0.13 - f, z - 0.012), (0, -0.04 - f, z - 0.012)], 0.0085), 0.012)          # navel
    else:
        for zz, w in ((1.268, 0.038), (1.208, 0.036), (1.146, 0.034)):
            F.add(e((0.034, -0.088 - 0.004 * (m - 1), zz), (w * 0.86, 0.02, 0.029)), 0.016 / max(0.6, m), sym=True)
        F.add(e((0.108 * waist, -0.045, 1.17), (0.036, 0.05, 0.085), (0, -8, 0)), 0.03, sym=True)
        F.cut(c((0, -0.139, 1.43), (0, -0.126, 1.12), 0.014, 0.012), 0.025)
    F.cut(c((0, 0.146, 1.45), (0, 0.122, 1.1), 0.018, 0.014), 0.03)
    return F


def arms(F, s, g=1.0, f=1.0, cut=0.0):
    """Upper arm (girth ``g``) and forearm (``f``), muscles and elbow, both sides"""
    ua, fa = 'upperarm.L', 'forearm.L'
    lu, lf = s.length(ua) / 0.295, s.length(fa) / 0.265
    Ru, Rf = s.rest_matrix(ua), s.rest_matrix(fa)
    on = lambda b, t, ox=0.0, oz=0.0, k=g: tuple(np.array(s.at(b, t)) + (np.array(s.rest_matrix(b).col[0]) * ox + np.array(s.rest_matrix(b).col[2]) * oz) * k)
    F.add(Cone(on(ua, -0.04), on(ua, 0.22), 0.07 * g, 0.064 * g), 0.045, sym=True)
    F.add(Ell(on(ua, 0.16, -0.022, 0.0), (0.062 * g, 0.112 * lu, 0.068 * g), Ru), 0.016, sym=True)
    F.add(Ell(on(ua, 0.14, -0.004, 0.041), (0.046 * g, 0.09 * lu, 0.043 * g), Ru), 0.011, sym=True)
    F.add(Ell(on(ua, 0.14, -0.004, -0.041), (0.046 * g, 0.09 * lu, 0.043 * g), Ru), 0.012, sym=True)
    F.add(Cone(on(ua, 0.2), on(ua, 1.0), 0.052 * g, 0.044 * g), 0.02, sym=True)
    F.add(Ell(on(ua, 0.62, 0.004, 0.032), (0.047 * g, 0.083 * lu, 0.042 * g), Ru), 0.011, sym=True)
    F.add(Ell(on(ua, 0.52, 0.004, -0.034), (0.05 * g, 0.105 * lu, 0.042 * g), Ru), 0.012, sym=True)
    el = np.array(s.head(fa))
    F.add(Ell(tuple(el + (0, 0.012 * g, 0)), (0.042 * g, 0.04 * g, 0.046 * g)), 0.02, sym=True)
    onf = lambda t, ox=0.0, oz=0.0: on(fa, t, ox, oz, f)
    F.add(Cone(onf(0.0), onf(0.8), 0.044 * f, 0.034 * f), 0.02, sym=True)
    F.add(Cone(onf(0.78), onf(0.95), 0.034 * f, 0.0255 * f), 0.015, sym=True)         # tucked into the hand's wrist
    F.add(Ell(onf(0.27, -0.018, 0.015), (0.044 * f, 0.092 * lf, 0.047 * f), Rf), 0.013, sym=True)
    F.add(Ell(onf(0.3, 0.02, -0.012), (0.042 * f, 0.088 * lf, 0.045 * f), Rf), 0.013, sym=True)
    return F


def legs(F, s, g=1.0, c=1.0, muscle=0.6, upto=1.0):
    """Thighs (girth ``g``) and calves (``c``); ``upto``: how far down the shin"""
    th, sn = 'thigh.L', 'shin.L'
    lt, ls = s.length(th) / 0.4225, s.length(sn) / 0.4225
    on = lambda b, t, oz=0.0, ox=0.0: tuple(np.array(s.at(b, t)) + np.array(s.rest_matrix(b).col[2]) * oz + np.array(s.rest_matrix(b).col[0]) * ox)
    k = 0.03 - 0.014 * muscle
    F.add(Cone(on(th, 0.02, 0.002), on(th, 1.0), 0.092 * g, 0.062 * g), 0.03, sym=True)
    F.add(Ell(on(th, 0.42, 0.028 * g), (0.074 * g, 0.074 * g, 0.17 * lt)), k, sym=True)
    F.add(Ell(on(th, 0.7, 0.024 * g, 0.026 * g), (0.034 * g, 0.036 * g, 0.075 * lt)), k * 0.7, sym=True)       # vastus, both sides of the knee
    F.add(Ell(on(th, 0.66, 0.024 * g, -0.028 * g), (0.034 * g, 0.036 * g, 0.085 * lt)), k * 0.7, sym=True)
    F.add(Ell(on(th, 0.42, -0.03 * g), (0.07 * g, 0.066 * g, 0.17 * lt)), k, sym=True)
    F.add(Ell(on(sn, 0.0, 0.022 * c), (0.044 * c, 0.036 * c, 0.046)), 0.018, sym=True)                          # kneecap
    F.add(Cone(on(sn, 0.0), on(sn, 0.55 * upto), 0.056 * c, 0.05 * c), 0.025, sym=True)
    F.add(Cone(on(sn, 0.5 * upto), on(sn, upto), 0.05 * c, 0.037 * c), 0.02, sym=True)
    F.add(Ell(on(sn, 0.3, -0.026 * c, 0.014 * c), (0.04 * c, 0.042 * c, 0.1 * ls)), k * 0.8, sym=True)
    F.add(Ell(on(sn, 0.27, -0.026 * c, -0.016 * c), (0.038 * c, 0.042 * c, 0.095 * ls)), k * 0.8, sym=True)
    return F


def apart(F, s, zmax, gap=0.0035, k=0.012):
    """Keep the legs from growing together below ``zmax``"""
    return F.cut(Fn(lambda x, y, z: np.maximum(np.abs(x) - gap, z - zmax), (-gap, -0.4, -0.1), (gap, 0.4, zmax)), k)


def bare_body(s, T, core, g, f, voxel=0.0032, box=0.40, depth=(-0.5, 0.33)):
    """Torso and arms in one skin.  ``box``: half the width the trunk is taken from (a giant's is wider);
    ``depth``: from how far in front to how far behind (a hunched giant's chest is half a metre in front of
    his hips: taken from too shallow a box it is sliced off flat, a plate with no muscle on it)"""
    top = float(T.p(0, 0, 1.6)[2])
    low = min(T.base, float(s.head('hand.L').z)) - 0.1
    wide = float(s.head('hand.L').x) + 0.12
    F = Field((-wide, depth[0] - 0.05, low), (wide, depth[1] + 0.07, top), voxel, reach=0.05)
    sl, x, y, z = F._box((-box, depth[0], T.base - 0.1), (box, depth[1], top), 0)
    F.d[sl] = core.on(x, y, z)
    return arms(F, s, g, f)


def prop_hand(s, name='prop.R', length=0.12):
    """A bone for something held in the right fist, pointing out on the thumb side"""
    g, u, v = grip_point(s, 'R')
    s.add(name, g, g + u * length, 'hand.R', mirror=False)
    s.prop_frame = (u, (v - u * v.dot(u)).normalized())
    return Vector(g), Vector(u), s.prop_frame[1]


def prop_space(s):
    """(out, inv) between a held prop's own space (x along it, y its curve side) and the world"""
    g = np.array(s.head('prop.R'))
    u, v = (np.array(a) for a in s.prop_frame)
    R = np.stack([u, v, np.cross(u, v)], 1)
    return (lambda P: np.asarray(P, float) @ R.T + g), (lambda P: (np.asarray(P, float) - g) @ R)


def lay_on(pts, fields, below, gap, way=(0.12, 1.0, 0.12)):
    """Lay a lock of hair on the back and the shoulders instead of through them: points under ``below`` move
    along ``way`` (outwards, backwards, up) until they are ``gap`` away from the distance ``fields``"""
    out = []
    for p in pts:
        p = np.array(p, float)
        if p[2] < below:
            for _ in range(40):
                d = min(float(f.sample(p[None])[0]) for f in fields)
                if d > gap:
                    break
                p += np.array((way[0] * np.sign(p[0]), way[1], way[2])) * min(0.01, max(0.002, gap - d))
        out.append(V(*p))
    return out


def chain_weights(bones, root, start=0.1):
    """Weights along a lock (t 0..1) hanging on a row of bones"""
    n = len(bones)

    def w(t):
        u = (t - start) / (1 - start) * n
        if u <= 0:
            return {root: 1.0}
        out = {}
        for i, b in enumerate(bones):
            c = max(0.0, 1 - abs(u - i - 0.5)) if 0 < i < n - 1 else (min(1.0, u * 2) if u < 0.5 else max(0.0, 1 - (u - 0.5))) if i == 0 else min(1.0, max(0.0, u - i + 0.5))
            if c > 0.01:
                out[b] = c
        tot = sum(out.values())
        r = max(0.0, 1 - min(1.0, u * 2))
        out = {b: c / tot * (1 - r) for b, c in out.items()}
        if r > 0.01:
            out[root] = r
        return out
    return w


# ---------------------------------------------------------------------------
# Cloth
# ---------------------------------------------------------------------------

def axis_coords(a, b, X, Y, Z, front=(0, -1, 0)):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    L = np.linalg.norm(d)
    d = d / L
    f = np.asarray(front, float)
    f = f - d * (f @ d)
    f /= np.linalg.norm(f)
    g = np.cross(d, f)
    X, Y, Z = X - a[0], Y - a[1], Z - a[2]
    t = (X * d[0] + Y * d[1] + Z * d[2]) / L
    u = X * f[0] + Y * f[1] + Z * f[2]
    v = X * g[0] + Y * g[1] + Z * g[2]
    return t, np.arctan2(v, u), np.sqrt(u * u + v * v)


def ridge(phase, sharp=2.0):
    return (0.5 + 0.5 * np.cos(phase)) ** sharp


def trouser_folds(s, k=1.0, stack=1.0, cuff=(0.56, 0.82)):
    """Crotch, knee and drape folds, and cloth stacked over the shoe"""
    hip, kn, an = (np.array(s.head(b)) for b in ('thigh.L', 'shin.L', 'foot.L'))

    def f(x, y, z):
        t, a, _ = axis_coords(hip, kn, x, y, z)
        m = np.exp(-((t - 0.06) / 0.17) ** 2) * (0.5 + 0.5 * np.cos(a + 0.5))
        d = 0.0055 * m * ridge(t * 30 + 2.6 * np.sin(a + 0.6), 1.7)
        tk, ak, _ = axis_coords(kn, an, x, y, z)
        mk = np.exp(-(tk / 0.2) ** 2)
        d = d + 0.0062 * mk * (0.45 + 0.55 * (0.5 - 0.5 * np.cos(ak))) * ridge(tk * 33 + 2.1 * np.sin(ak) + np.sin(2 * ak), 1.6)
        ml = np.exp(-((t - 0.55) / 0.3) ** 2)
        d = d + 0.0032 * ml * ridge(a * 5 + 2.2 * np.sin(t * 5), 2.2)
        ms = np.exp(-((tk - 0.45) / 0.25) ** 2)
        d = d + 0.004 * ms * ridge(ak * 5 + 1.8 * np.sin(tk * 7 + 1), 2.2)
        mb = smoothstep(cuff[0], cuff[1], tk)
        return (d + 0.011 * stack * mb * ridge(tk * 37 + 1.3 * np.sin(ak + 0.8) + 0.8 * np.sin(2 * ak), 1.1)) * k
    return f


def torn(lo, amp, freq, seed=0):
    """A ragged hem: height of the edge as a function of the angle"""
    r = np.random.default_rng(seed)
    ph = r.uniform(0, 6.28, 6)

    def f(a):
        e = np.sin(a * freq + ph[0]) + 0.7 * np.sin(a * freq * 2.3 + ph[1]) + 0.5 * np.abs(np.sin(a * freq * 3.7 + ph[2])) * 2 - 0.5
        return lo + amp * e / 2
    return f


# ---------------------------------------------------------------------------
# Head (canonical space: centre at 0, Sean's size, facing -Y)
# ---------------------------------------------------------------------------

@dataclass
class Face:
    """Differences from Sean's head"""
    jaw: float = 1.0          # width of the jaw
    chin: float = 1.0
    brow: float = 1.0         # heaviness of the brow ridge
    cheek: float = 1.0        # hollow cheeks (0 = fat ones)
    jowl: float = 0.0         # fat under the chin and on the cheeks
    nose: float = 1.0         # size
    nose_w: float = 1.0
    nose_bend: float = 0.0    # hook
    lips: float = 1.0
    open: float = 0.0         # mouth open (metres)
    mouth_w: float = 1.0      # width of the mouth (a cartoon scream is wide)
    lid: float = 0.0          # more open eyes (metres)
    scowl: float = 1.0
    neck: float = 1.0         # girth
    brows: bool = True
    rigid: bool = False       # the whole head, under the chin too, turns with the head bone alone (a head that is cut off whole)


def head_sculpt(f: Face, extra=None, voxel=0.0013, lo=(-0.11, -0.15, -0.2), hi=(0.11, 0.14, 0.15)):
    F = Field(lo, hi, voxel, reach=0.03)
    F.add(Ell((0, 0.02, 0.036), (0.0765, 0.097, 0.088)))
    F.add(Ell((0, -0.028, -0.022), (0.0635, 0.066, 0.084)), 0.03)
    j = f.jaw
    F.add(Cone((0.053 * j, 0.008, -0.05), (0.02 * j, -0.066, -0.0955), 0.0155, 0.0135), 0.024, sym=True)
    F.add(Ell((0, -0.073, -0.098), (0.0235 * f.chin * j, 0.0155 * f.chin, 0.0155 * f.chin)), 0.014)
    F.add(Ell((0.0095, -0.0825, -0.099), (0.009, 0.007, 0.0095)), 0.008, sym=True)
    F.add(Ell((0.047, -0.056, -0.018), (0.02, 0.022, 0.013), (0, 18, 25)), 0.022, sym=True)
    if f.jowl:
        F.add(Ell((0.042, -0.04, -0.062), (0.034, 0.042, 0.038)), 0.03, sym=True)
        F.add(Ell((0, -0.045, -0.115), (0.052, 0.042 + 0.01 * f.jowl, 0.026 + 0.01 * f.jowl)), 0.03)
        F.add(Ell((0, -0.02, -0.14), (0.062, 0.05, 0.03)), 0.025)
    if f.cheek:
        F.cut(Ell((0.068, -0.068, -0.052), (0.013, 0.02, 0.02)), 0.032 / max(0.5, f.cheek), sym=True)
    b = f.brow
    F.add(Cone((0.013, -0.0865, 0.0185), (0.053, -0.066, 0.0285), 0.0088 * b, 0.0085 * b), 0.012, sym=True)
    F.add(Ell((0, -0.0865, 0.022), (0.012, 0.0075 * b, 0.009)), 0.01)
    F.add(Ell((0, -0.06, 0.06), (0.05, 0.032, 0.035)), 0.03)
    F.cut(Ell((0.032, -0.1, 0.003), (0.0195, 0.0155, 0.0125), (0, 0, 14)), 0.012, sym=True)
    n, w, bend = f.nose, f.nose_w, f.nose_bend
    tip = -0.0855 - 0.024 * n
    F.add(Path([(0, -0.0855, 0.016), (0, -0.0985 - 0.004 * (n - 1) - bend, -0.004), (0, tip, -0.0215 - 0.004 * (n - 1))],
               [0.0068 * w, 0.0068 * w, 0.0078 * n]), 0.0075)
    F.add(Ell((0, tip, -0.0245 - 0.005 * (n - 1)), (0.0085 * n * w, 0.0085 * n, 0.0075 * n)), 0.005)
    F.add(Ell((0.0092 * w * n, tip + 0.011, -0.027 - 0.003 * (n - 1)), (0.0054 * n * w, 0.0092 * n, 0.0056 * n)), 0.006, sym=True)
    F.cut(Ell((0.0058 * w * n, tip + 0.005, -0.0335 - 0.005 * (n - 1)), (0.0032 * w, 0.0052, 0.004)), 0.002, sym=True)
    # mouth
    mz, L, op, mw = MOUTH_Z, f.lips, f.open, f.mouth_w
    F.add(Ell((0, -0.0735, -0.06 - op * 0.4), (0.029 * mw, 0.0205, 0.023 + op * 0.5)), 0.014)
    up, dn = mz + op * 0.35, mz - op * 0.65
    F.add(Path([(0.021 * mw, -0.0835, mz - 0.0005), (0.008 * mw, -0.0925 - 0.002 * (L - 1), up + 0.0055), (0, -0.0925 - 0.002 * (L - 1), up + 0.004)],
               [0.0016, 0.0037 * L, 0.0034 * L]), 0.0035, sym=True)
    F.add(Path([(0.018 * mw, -0.084, dn - 0.005), (0.007 * mw, -0.0905 - 0.002 * (L - 1), dn - 0.0075), (0, -0.0908 - 0.002 * (L - 1), dn - 0.0075)],
               [0.0018, 0.0042 * L, 0.0044 * L]), 0.0035, sym=True)
    F.cut(Ell((0, -0.0945, dn - 0.0175 - 0.002 * (L - 1)), (0.013 * mw, 0.008, 0.0035)), 0.005)
    F.cut(Path([(0.026 * mw, -0.0845, mz - 0.0075), (0.016 * mw, -0.0905, mz - 0.0012), (0, -0.1, mz)], [0.0012, 0.0014 + op * 0.2, 0.0016 + op * 0.45]), 0.0012, sym=True)
    F.cut(Box((0, -0.08, (up + dn) / 2 - 0.0004), (0.0185 * mw, 0.018, 0.0014 + op * 0.5), 0.001), 0.001)
    F.cut(Ell((0, -0.047, mz + 0.001 - op * 0.2), (0.023 * mw, 0.032, 0.011 + op * 0.5)), 0.003)
    F.cut(Path([(0.0165 * max(1, w * n), -0.0965, -0.0275), (0.0295, -0.086, -0.046), (0.033, -0.077, -0.062)], [0.0004, 0.0005, 0.0002]), 0.006, sym=True)
    # ears
    F.add(Ell((0.0775, 0.012, -0.004), (0.0075, 0.0185, 0.03), (-12, 0, 18)), 0.006, sym=True)
    F.cut(Ell((0.086, 0.008, 0.0), (0.0065, 0.0105, 0.018), (-12, 0, 18)), 0.004, sym=True)
    # neck
    nk = f.neck
    F.add(Cone((0, 0.018, -0.05), (0, 0.022, -0.2), 0.054 * nk, 0.0595 * nk), 0.02)
    F.add(Path([(0.056, 0.02, -0.055), (0.038 * nk, -0.018 * nk, -0.13), (0.018 * nk, -0.032 * nk, -0.19)], [0.0125, 0.013, 0.012]), 0.013, sym=True)
    F.add(Ell((0, -0.034 * nk, -0.128), (0.0085, 0.0085, 0.013)), 0.012)
    # eyelids
    for sg in (1, -1):
        e = EYE * (sg, 1, 1)
        F.add(Ell(tuple(e), EYE_R + 0.0027), 0.0045)
        sl, x, y, z = F._box(e - 0.03, e + 0.03, 0)
        lx, ly, lz = (x - e[0]) * sg, y - e[1], z - e[2]
        zu, zl = lids(lx, f)
        o = np.maximum(np.maximum(lz - zu, zl - lz), np.maximum(ly + 0.002, np.abs(lx) - 0.0148))
        F.d[sl] = smax(F.d[sl], -o.astype(np.float32), 0.0012)
        F.cut(Ell(tuple(e), EYE_R + 0.0003), 0.0)
    if f.brows:
        q = f.scowl
        F.add(Path([(0.0105, -0.0975, 0.0205 - 0.007 * q), (0.026, -0.0935, 0.0215), (0.042, -0.083, 0.028), (0.056, -0.066, 0.0265)],
                   [0.0036, 0.0046, 0.0038, 0.0012]), 0.002, sym=True)
    if extra:
        extra(F)
    return F


def lids(lx, f: Face):
    u = np.clip(lx / 0.0148, -1, 1)
    q = f.scowl
    zu = (0.0052 + f.lid) * (1 - u * u) ** 0.6 + 0.0024 * u * q - 0.0006 * q
    zl = -(0.0044 + f.lid * 0.5) * (1 - u * u) ** 0.8 + 0.0016 * u * q + 0.0004
    return zu, zl


class HeadSpace:
    """Canonical head -> world: scaled, with its own width and depth, hung on the head bone"""

    def __init__(self, hc, k=1.0, width=1.0, depth=1.0, taper=0.0, tilt=0.0):
        self.hc, self.k, self.w, self.d, self.taper = np.array(hc, float), k, width, depth, taper
        self.R = np.array(Matrix.Rotation(math.radians(tilt), 3, 'X'))

    def _w(self, z):
        return self.w * (1 - self.taper * np.clip(z, -0.15, 0.12) / 0.12)       # + = narrower skull, wider jaw

    def out(self, P):
        P = np.asarray(P, float)
        Q = np.stack([P[:, 0] * self._w(P[:, 2]), P[:, 1] * self.d, P[:, 2]], 1) * self.k
        return Q @ self.R.T + self.hc

    def inv(self, P):
        Q = (np.asarray(P, float) - self.hc) @ self.R / self.k
        return np.stack([Q[:, 0] / self._w(Q[:, 2]), Q[:, 1] / self.d, Q[:, 2]], 1)

    def pt(self, x, y, z):
        return Vector(self.out(np.array([[x, y, z]]))[0])


def head_weights(q, f: Face):
    """Weights from canonical head coordinates: jaw, head, neck, chest"""
    nk = smoothstep(-0.1, -0.15, q[:, 2] + 0.25 * np.clip(q[:, 1], -0.1, 0.1))
    ch = smoothstep(-0.17, -0.2, q[:, 2]) * 0.6
    mz = MOUTH_Z - 0.0003
    ln = np.interp(q[:, 1], [-0.1, -0.06, 0.005], [mz, mz, -0.028])
    near = smoothstep(0.009, 0.034, np.abs(q[:, 0]) / f.mouth_w) * 0.022 + 0.0007 + f.open * 0.2
    if f.rigid:
        # (a mouth that roars: the lips part cleanly right out to the corners; blended there, the upper lip was drawn
        # down and the lower up as the jaw fell, and they hung across the corners of the mouth as a ragged curtain)
        near = smoothstep(0.029, 0.045, np.abs(q[:, 0]) / f.mouth_w) * 0.022 + 0.0007 + f.open * 0.2
    near = np.maximum(near, smoothstep(-0.055, -0.02, q[:, 1]) * 0.02)
    jw = smoothstep(near, -near, q[:, 2] - ln) * smoothstep(0.02, -0.01, q[:, 1]) * smoothstep(-0.16, -0.112, q[:, 2] - 0.35 * np.clip(q[:, 1] + 0.05, -0.1, 0.1))
    nk = nk * (1 - jw) * (0.0 if f.rigid else 1.0)
    return {'jaw': jw, 'neck': nk * (1 - ch), 'chest': nk * ch, 'head': np.clip(1 - jw - nk, 0, 1)}


# ---------------------------------------------------------------------------
# Hands, feet, shoes
# ---------------------------------------------------------------------------

def hand_field(s, voxel=0.0016, fat=1.0):
    """A bare left hand (mirrored to the right)"""
    k = s.hand_k
    x, y, z = frame(s, 'hand.L')
    w = np.array(s.head('hand.L'))
    tips = [np.array(s.tail(b)) for b in s.bones if b.endswith('3.L') and b[:-3] in FINGERS]
    allp = np.array(tips + [w, w - y * 0.07 * k])
    F = Field(allp.min(0) - 0.05 * k, allp.max(0) + 0.05 * k, voxel * k, reach=0.03)
    p = lambda a, b, c: tuple(w + (y * a + x * b + z * c) * k)
    R = s.rest_matrix('hand.L')
    m = lambda *r: tuple(q * k for q in r)
    F.add(Box(p(0.05, 0, 0.0), m(0.0165 * fat, 0.042, 0.039), 0.0155 * k, R))
    F.add(Ell(p(0.087, -0.003, 0.001), m(0.0175 * fat, 0.02, 0.0435), R), 0.01 * k)
    F.add(Ell(p(0.03, 0.012, -0.022), m(0.016 * fat, 0.036, 0.017), R), 0.01 * k)
    F.add(Cone(p(0.012, 0.01, 0.019), p(0.052, 0.013, 0.036), 0.0175 * k * fat, 0.0165 * k * fat), 0.012 * k)
    F.add(Cone(p(-0.05, 0, 0), p(0.02, 0, 0), 0.0335 * k, 0.029 * k), 0.015 * k)
    for f, r in FINGER_R.items():
        r = r * k * fat
        b = [f'{f}{i}.L' for i in (1, 2, 3)]
        j = [np.array(s.head(b[0])), np.array(s.head(b[1])), np.array(s.head(b[2])), np.array(s.tail(b[2]))]
        F.add(Cone(j[0], j[1], r * 1.08, r), (0.004 if f != 'thumb' else 0.01) * k)
        F.add(Cone(j[1], j[2], r * 1.02, r * 0.94), 0.0025 * k)
        F.add(Cone(j[2], j[3] - (j[3] - j[2]) * 0.25, r * 0.95, r * 0.82), 0.0025 * k)
        back = -x if f != 'thumb' else -np.array(s.flex_axis_palm['thumb.L'])
        F.add(Ell(tuple(j[1] + back * r * 0.35), r * 0.86), 0.003 * k)
        F.add(Ell(tuple(j[0] + back * r * 0.5), r * 0.95), 0.005 * k)
        for q in (j[1], j[2]):                                                   # creases on the knuckles
            F.warp(lambda X, Y, Z, q=q + back * r, d=(j[2] - j[1]) / np.linalg.norm(j[2] - j[1]), r=r: -0.0006 * k * np.exp(
                -(((X - q[0]) ** 2 + (Y - q[1]) ** 2 + (Z - q[2]) ** 2) / (r * 0.8) ** 2)) * np.cos(((X - q[0]) * d[0] + (Y - q[1]) * d[1] + (Z - q[2]) * d[2]) * 1500 / k),
                q - 0.02 * k, q + 0.02 * k)
    # tendons on the back of the hand
    for f in ('index', 'middle', 'ring', 'pinky'):
        a = np.array(s.head(f + '1.L')) - x * 0.0135 * k * fat
        F.add(Cone(tuple(a), tuple(w + (y * 0.02 - x * 0.015) * k), 0.0035 * k, 0.002 * k), 0.006 * k)
    return F


def hand_weights(s, P):
    x, y, z = frame(s, 'hand.L')
    o = np.array(s.head('hand.L'))
    k = s.hand_k
    w = {}
    for sd, sg in (('L', 1), ('R', -1)):
        on = P[:, 0] * sg > 0
        Q = P * (sg, 1, 1) - o
        t = Q @ y
        fore = smoothstep(0.0, -0.03 * k, t)
        D = {}
        for f in FINGERS:
            for i in (1, 2, 3):
                b = s.bones[f'{f}{i}.L']
                a, e = np.array(b.head) - o, np.array(b.tail) - o
                d = e - a
                u = np.clip(((Q - a) @ d) / (d @ d), 0, 1)
                D[f, i] = np.linalg.norm(Q - a - u[:, None] * d, axis=1)
        best = np.min([D[q] for q in D], axis=0)
        tot = {}
        for f in FINGERS:
            mine = np.min([D[f, i] for i in (1, 2, 3)], axis=0)
            a1 = np.array(s.head(f'{f}1.L')) - o
            d1 = np.array(s.tail(f'{f}1.L')) - o - a1
            prog = ((Q - a1) @ d1) / (d1 @ d1)
            own = (mine <= best + 1e-9) * smoothstep(-0.22, 0.28, prog) * (mine < 0.024 * k)
            j2, j3 = np.array(s.head(f'{f}2.L')) - o, np.array(s.head(f'{f}3.L')) - o
            d2 = np.array(s.tail(f'{f}2.L')) - o - j2
            d3 = np.array(s.tail(f'{f}3.L')) - o - j3
            g2 = smoothstep(-0.004 * k, 0.004 * k, (Q - j2) @ (d1 / np.linalg.norm(d1) + d2 / np.linalg.norm(d2)) / 2)
            g3 = smoothstep(-0.0035 * k, 0.0035 * k, (Q - j3) @ (d2 / np.linalg.norm(d2) + d3 / np.linalg.norm(d3)) / 2)
            tot[f] = own
            w[f'{f}1.{sd}'] = on * own * (1 - g2)
            w[f'{f}2.{sd}'] = on * own * g2 * (1 - g3)
            w[f'{f}3.{sd}'] = on * own * g2 * g3
        used = np.clip(sum(tot.values()), 0, 1)
        w[f'forearm.{sd}'] = on * (1 - used) * fore
        w[f'hand.{sd}'] = on * (1 - used) * (1 - fore)
    return w


def foot_weights(s, P, shin_from=0.1):
    """Shoes and feet: toe, foot, shin"""
    ball = -s.head('toe.L').y
    w = {}
    for sd, sg in (('L', 1), ('R', -1)):
        on = (P[:, 0] * sg > 0).astype(float)
        toe = smoothstep(-ball + 0.03, -ball - 0.015, P[:, 1]) * (P[:, 2] < 0.14)
        sh = smoothstep(shin_from, shin_from + 0.065, P[:, 2]) * 0.9
        w[f'toe.{sd}'] = on * toe
        w[f'shin.{sd}'] = on * (1 - toe) * sh
        w[f'foot.{sd}'] = on * (1 - toe) * (1 - sh)
    return w


def bare_foot(s, k=1.0, voxel=0.0022, toes=5):
    """A big bare left foot standing on z = 0"""
    a = s.head('foot.L')
    cx = float(a.x)
    ln = -float(s.tail('toe.L').y)                   # ankle to the toe tip
    F = Field((cx - 0.12 * k, -ln - 0.09, -0.006), (cx + 0.12 * k, 0.12, a.z + 0.16), voxel, reach=0.04)
    c = lambda x, y, z: (cx + x * k, y, z * k)
    F.add(Cone((cx, 0.004, a.z + 0.12), (cx, 0.008, a.z * 0.95), 0.042 * k, 0.041 * k))
    F.add(Ell((cx, 0.032, 0.034 * k), (0.038 * k, 0.044 * k, 0.036 * k)), 0.02)                                 # heel
    F.add(Cone((cx, 0.01, 0.05 * k), (cx + 0.004, -ln * 0.62, 0.034 * k), 0.041 * k, 0.034 * k), 0.025)
    F.add(Ell((cx + 0.002 * k, -ln * 0.66, 0.028 * k), (0.056 * k, 0.05 * k, 0.029 * k)), 0.02)                  # ball
    F.add(Ell((cx + 0.036 * k, 0.006, a.z), (0.014 * k, 0.016 * k, 0.018 * k)), 0.012)                           # ankle bones
    F.add(Ell((cx - 0.036 * k, -0.004, a.z + 0.008), (0.014 * k, 0.016 * k, 0.018 * k)), 0.012)
    xs = np.linspace(-0.04, 0.046, toes)
    for i, x in enumerate(xs):
        r = (0.021, 0.0155, 0.0148, 0.0138, 0.0125)[i] * k
        r0 = np.array((cx + x * k * 0.92, -ln * (0.80 - 0.035 * i), 0.026 * k))
        r1 = np.array((cx + x * k * 1.08, -ln * (1.06 - 0.055 * i) , 0.017 * k))
        F.add(Cone(tuple(r0), tuple(r1), r, r * 0.92), 0.006 * k)
        F.add(Ell(tuple((r0 + r1) / 2 + (0, 0, r * 0.35)), r * 0.95), 0.004 * k)
    F.cut(Fn(lambda X, Y, Z: Z - 0.0 + 0 * X, (cx - 0.2, -0.5, -0.1), (cx + 0.2, 0.3, 0.0)), 0.004)
    return F


def scaled_shoe(S_, s, length, width=1.0, height=1.0, **kw):
    """Sean's shoe (sean_sculpt) in canonical space -> (field, out, inv)"""
    class Canon:
        def head(self, b):
            return Vector((0.118, 0, 0.085))
    F = S_.shoes_field(Canon(), **kw)
    cx = float(s.head('foot.L').x)
    k = length / 0.25
    m = np.array((k * width, k, k * height))

    def out(P):
        return (np.asarray(P, float) - (0.118, 0, 0)) * m + (cx, 0, 0)

    def inv(P):
        return (np.asarray(P, float) - (cx, 0, 0)) / m + (0.118, 0, 0)
    return F, out, inv


# ---------------------------------------------------------------------------
# Paint
# ---------------------------------------------------------------------------

def noise3(P, f, seed=0):
    """Cheap smooth noise in -1..1."""
    r = np.random.default_rng(seed)
    out = 0
    for i in range(5):
        k = r.normal(size=3)
        k *= f * (0.7 + 0.35 * i) / np.linalg.norm(k)
        out = out + np.sin(P @ k + r.uniform(0, 6.28) + 1.7 * np.sin(P @ np.roll(k, 1) * 0.6 + i))
    return out / 5


class Paint:
    def __init__(self, n, color, rough=0.75):
        self.c = np.tile(rgb(color) if isinstance(color, str) else color, (n, 1)).astype(np.float32)
        self.r = np.full(n, rough, np.float32)
        self.m = np.zeros(n, np.float32)

    def lay(self, mask, color, rough=None, metal=None):
        k = np.clip(np.asarray(mask, np.float32), 0, 1)
        color = rgb(color) if isinstance(color, str) else np.asarray(color, np.float32)
        self.c = self.c * (1 - k[:, None]) + color * k[:, None]
        if rough is not None:
            self.r = self.r * (1 - k) + rough * k
        if metal is not None:
            self.m = self.m * (1 - k) + metal * k
        return self

    def put(self, mask, other):
        k = np.asarray(mask, bool)
        self.c[k], self.r[k], self.m[k] = other.c[k], other.r[k], other.m[k]
        return self


def line(d, w, soft=0.0006):
    return smoothstep(w + soft, w - soft, np.abs(d))


def dashes(u, period=0.0085, duty=0.62):
    return ((u / period) % 1.0 < duty).astype(np.float32)


def shade(p, ao, cav, dark, k=1.0, kc=0.8):
    dark = rgb(dark) if isinstance(dark, str) else dark
    a = smoothstep(0.18, 0.95, ao)
    p.lay((1 - a) * 0.8 * k, dark)
    p.lay(np.clip((0.82 - cav) * 2.2, 0, 1) * kc, dark * 0.75)
    return p


def cloth(P, n, ao, cav, base, dark, hi, rough=0.82, worn=0.12, seed=3):
    """Painted cloth: light from above, saturated shadows in the folds"""
    p = Paint(len(P), base, rough)
    p.lay(0.45 * smoothstep(0.1, 0.95, n[:, 2]), hi)
    p.lay(0.5 * smoothstep(-0.05, -0.85, n[:, 2]), dark)
    p.lay(worn * smoothstep(0, 1, noise3(P, 45, seed)), dark)
    p.lay(worn * 0.8 * smoothstep(0.25, 1, noise3(P, 70, seed + 1)), hi)
    return shade(p, ao, cav, dark, 1.0, 0.9)


def skin(P, n, ao, cav, base, dark, hi, red, rough=0.55, seed=5):
    p = Paint(len(P), base, rough)
    p.lay(0.38 * smoothstep(0.15, 0.95, n[:, 2]), hi)
    p.lay(0.35 * smoothstep(0.0, -0.9, n[:, 2]), dark)
    p.lay(0.16 * smoothstep(0.1, 1, noise3(P, 38, seed)), red)
    p.lay(0.1 * smoothstep(0.2, 1, noise3(P, 120, seed + 2)), dark)
    return shade(p, ao, cav, dark, 0.95, 0.75)


def bare_neck(q, ao, cav):
    """Where a bare neck runs into bare shoulders the two sculpts occlude each other: open
    the shading there (``q``: canonical head coordinates) so that no collar shows"""
    k = smoothstep(-0.095, -0.135, q[:, 2]) * smoothstep(0.21, 0.13, np.hypot(q[:, 0], q[:, 1]))
    return ao + np.maximum(0.86 - ao, 0) * k, cav + (1 - cav) * k


def face_paint(q, n, ao, cav, f: Face, c, beard=None, stubble=0.0, brow_w=1.0):
    """Face in canonical coordinates.  ``c``: skin, dark, hi, red, lip, brow, hair, (liner).
    ``beard(q, ax)``: coverage 0..1 of painted facial hair under the sculpted one"""
    ax = np.abs(q[:, 0])
    front = smoothstep(-0.02, -0.07, q[:, 1])
    if c.get('bare'):
        ao, cav = bare_neck(q, ao, cav)
    p = Paint(len(q), c['skin'], 0.52)
    p.lay(0.25 * smoothstep(0.2, 0.95, n[:, 2]), c['hi'])
    p.lay(0.3 * np.exp(-(((ax - 0.043) / 0.02) ** 2 + ((q[:, 2] + 0.022) / 0.02) ** 2)) * front, c['red'])
    p.lay(0.35 * np.exp(-((ax / 0.015) ** 2 + ((q[:, 2] + 0.024) / 0.015) ** 2)) * front, c['red'])
    if stubble:
        bz = smoothstep(-0.034, -0.06, q[:, 2]) * smoothstep(0.035, 0.0, q[:, 1]) * smoothstep(-0.14, -0.112, q[:, 2])
        p.lay(bz * (stubble + 0.1 * noise3(q, 2600, 3)), rgb(c['hair']) * 0.6 + rgb(c['skin']) * 0.4)
    p.lay(0.08 * smoothstep(0.3, 1.0, noise3(q, 90, 5)), c['red'])
    shade(p, ao, cav, c['dark'], 0.75, 0.65)
    mz, op = MOUTH_Z, f.open
    up, dn = mz + op * 0.35, mz - op * 0.65
    qm = q * (1 / f.mouth_w, 1, 1)                     # the mouth drawn wider by mouth_w
    P3 = lambda pts, r: Path(pts, r).sd(*qm.T)
    d = np.minimum(P3([(-0.02, -0.084, mz), (-0.008, -0.094, up + 0.004), (0, -0.095, up + 0.003), (0.008, -0.094, up + 0.004), (0.02, -0.084, mz)],
                      [0.001, 0.0035 * f.lips, 0.003 * f.lips, 0.0035 * f.lips, 0.001]),
                   P3([(-0.017, -0.085, dn - 0.004), (0, -0.094, dn - 0.0065), (0.017, -0.085, dn - 0.004)], [0.001, 0.0042 * f.lips, 0.001]))
    p.lay(0.6 * smoothstep(0.0022, 0.0, d) * front, c['lip'], 0.4)
    if beard is not None:
        p.lay(np.clip(beard(q, ax), 0, 1) * (0.85 + 0.15 * noise3(q * (1, 1, 0.25), 1500, 8)), c['hair'], 0.7)
        p.lay(0.6 * smoothstep(0.0012, -0.0005, d) * front, c['lip'], 0.4)
    inside = (q[:, 1] > -0.0815) & (q[:, 1] < -0.015) & (np.abs(q[:, 2] - mz) < 0.02 + op) & (ax < 0.024 * f.mouth_w) & (ao < 0.4)
    p.lay(inside.astype(float), '#3a0c12', 0.35)
    if op < 0.004:
        mw = 0.0255 * f.mouth_w
        p.lay(0.9 * line(q[:, 2] - mz + 0.0065 * smoothstep(0.008, mw, ax), 0.0011, 0.0007) * (ax < mw) * (q[:, 1] < -0.07), '#3a0c12')
    e = EYE
    lx, lz = ax - e[0], q[:, 2] - e[2]
    r = np.sqrt((lx / 1.35) ** 2 + (lz - 0.001) ** 2)
    p.lay(0.5 * smoothstep(0.019, 0.007, r) * front, rgb(c['dark']) * 0.8)
    zu, zl = lids(lx, f)
    lid = (np.abs(lx) < 0.0165) & (q[:, 1] < -0.06)
    p.lay(lid * smoothstep(0.0024, 0.0012, np.abs(lz - zu - 0.0004)), c.get('liner', '#1c0c10'))
    p.lay(lid * 0.75 * smoothstep(0.0014, 0.0005, np.abs(lz - zl + 0.0002)), c.get('liner', '#1c0c10'))
    if f.brows:
        sc = f.scowl
        M = np.stack([ax, q[:, 1], q[:, 2]])
        bd = Path([(0.0085, -0.0985, 0.0198 - 0.007 * sc), (0.026, -0.0945, 0.0222), (0.042, -0.084, 0.0295), (0.0585, -0.066, 0.0268)],
                  [0.0036 * brow_w, 0.0049 * brow_w, 0.0042 * brow_w, 0.0006]).sd(*M)
        p.lay(smoothstep(0.0012, -0.0004, bd + 0.0009 * noise3(q, 1500, 9)), c['brow'], 0.6)
    p.lay(0.45 * line(ax - 0.0052 - 0.03 * np.clip(q[:, 2] - 0.02, 0, 1), 0.0007, 0.0007) * smoothstep(0.014, 0.018, q[:, 2]) * smoothstep(0.037, 0.028, q[:, 2]) * front, c['dark'])
    p.lay((0.0 if c.get('bare') else 0.5) * smoothstep(-0.1, -0.135, q[:, 2] - 0.2 * np.clip(q[:, 1], -0.1, 0)), c['dark'])
    return p


def hand_paint(s, P, n, ao, cav, c, nail='#e8c0a0'):
    x, y, z = frame(s, 'hand.L')
    o = np.array(s.head('hand.L'))
    k = s.hand_k
    sg = np.where(P[:, 0] < 0, -1.0, 1.0)
    Q = P * np.stack([sg, np.ones_like(sg), np.ones_like(sg)], 1) - o
    p = skin(P, n, ao, cav, c['skin'], c['dark'], c['hi'], c['red'])
    for f, r in FINGER_R.items():
        r = r * k
        b1 = np.array(s.tail(f'{f}1.L')) - o
        b3, a3 = np.array(s.tail(f'{f}3.L')) - o, np.array(s.head(f'{f}3.L')) - o
        d3 = (b3 - a3) / np.linalg.norm(b3 - a3)
        back = -x if f != 'thumb' else -np.array(s.flex_axis_palm['thumb.L'])
        tip = b3 - d3 * np.linalg.norm(b3 - a3) * 0.22
        e = Q - tip - back * r * 0.82
        nm = smoothstep(r * 0.80, r * 0.70, np.linalg.norm(e, axis=1)) * ((Q - tip) @ back > r * 0.45)
        p.lay(nm, nail, 0.35)
        for j in (b1, a3, np.array(s.head(f'{f}1.L')) - o):
            p.lay(0.35 * np.exp(-((np.linalg.norm(Q - j - back * r, axis=1)) / (0.006 * k)) ** 2), c['red'])
    return p


# ---------------------------------------------------------------------------
# Pieces and assembly
# ---------------------------------------------------------------------------

@dataclass
class Piece:
    name: str
    field: Field
    paint: object                       # fn(P world, n, ao, cav, Q local) -> Paint
    weights: object                     # fn(P, Q, skin) -> {bone: w}, a list of allowed bones, or one bone's name
    tris: int = 2000
    mirror: bool = False                # sculpted on the left only
    out: object = None                  # local -> world
    inv: object = None
    hide: object = None                 # fn(P, Q) -> bool mask of vertices never seen
    cut: object = None                  # fn(P, Q) -> (region mask, signed distance): faces in the region the line crosses go (the lips part)
    uv: float = 1.0                     # share of the texture
    reach: float = 0.008
    quads: bool = False
    sym: bool = False
    blur: int = 0
    data: dict = dfield(default_factory=dict)


def rigid(name, bm, mat, weights):
    """A bmesh as an object with one material; ``weights``: bone or fn(P) -> {bone: w}"""
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    K.shade(ob)
    P = K.verts_np(ob)
    K.set_weights(ob, {weights: np.ones(len(P))} if isinstance(weights, str) else weights(P))
    return ob


def eyes_and_mouth(name, space: HeadSpace, f: Face, mat, teeth=True, tongue=False, mouth_mat=None, roomy=False, eye_bones=None, side_iris=False, mouth_bones=None):
    """Eyeballs, teeth and the inside of the mouth (texture: ``eye_texture``). ``teeth``: True both rows,
    'upper' only the upper one (drawn faces show the upper teeth at most); ``tongue``: a tongue on the jaw,
    lying in the floor of the mouth, so an open mouth is modelled all the way in, not painted. ``mouth_mat``:
    the material of the mouth if not the eyes' (glowing eyes, a mouth that does not glow)."""
    import bmesh
    obs = []
    eye_mat, mat = mat, mouth_mat or mat

    def done(bm, tag, bone, m=None):
        for v in bm.verts:
            v.co = Vector(space.out(np.array([v.co]))[0])
        obs.append(rigid(f'{name}_{tag}', bm, m or mat, bone))
    for sg in (1, -1):
        bm = bmesh.new()
        c = Vector((EYE[0] * sg, EYE[1], EYE[2]))
        bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=EYE_R, matrix=Matrix.Translation(c) @ Matrix.Rotation(math.radians(90), 4, 'X'))
        uv = bm.loops.layers.uv.new('UVMap')
        for fc in bm.faces:
            for l in fc.loops:
                d = (l.vert.co - c) / EYE_R
                l[uv].uv = (0.25 + d.x * 0.24, 0.75 + d.z * 0.24)
                if side_iris and d.x * sg > 0.45:
                    # (drawn from the side - aANGRY - the eye is a red oval on its flank: a second iris on the outer side)
                    l[uv].uv = (0.25 + (d.y + 0.55) * 0.24, 0.75 + d.z * 0.24)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y > c.y + 0.006], context='VERTS')
        done(bm, f'eye{"L" if sg > 0 else "R"}', (eye_bones or ('head', 'head'))[0 if sg > 0 else 1], eye_mat)
    if teeth:
        for upper in ((True,) if teeth == 'upper' else (True, False)):
            bm = bmesh.new()
            uv = bm.loops.layers.uv.new('UVMap')
            op = f.open
            z0 = MOUTH_Z + (0.0075 + op * 0.35 if upper else -0.0085 - op * 0.65)
            z1 = MOUTH_Z + (0.0005 + op * 0.22 if upper else -0.0022 - op * 0.5)
            rows = []
            for i in range(11):
                a = math.radians(-70 + 140 * i / 10)
                x, y = math.sin(a) * 0.0185 * f.mouth_w, -0.052 - math.cos(a) * 0.0212
                rows.append([bm.verts.new(V(x * q, -0.052 + (y + 0.052) * q, zz)) for q, zz in ((0.97, z0), (1, (z0 + z1) / 2), (0.97, z1), (0.8, z1))])
            for i in range(10):
                for j in range(3):
                    fc = bm.faces.new((rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1]))
                    for l, (a, b) in zip(fc.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                        l[uv].uv = (0.52 + 0.46 * a / 10, 0.95 - 0.12 * b)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            done(bm, 'teeth' + ('U' if upper else 'L'), (mouth_bones[0] if upper else mouth_bones[1]) if mouth_bones else ('head' if upper else 'jaw'))
    # the inside of the mouth: one cavity, its roof on the head and its floor on the jaw, stretching between
    # them as the jaw drops (two bowls, one on each bone, open a gap into the head)
    # its front half is a tube as wide as the hole in the face, so no gap shows between lips and cavity
    c, rad = V(0, -0.05, MOUTH_Z - 0.002 - f.open * 0.2), V(0.03 * f.mouth_w, 0.034, 0.022 + f.open * 0.5)
    # ``roomy``: for a mouth cut square and wide into a face (a skull's): the cavity is a box with round
    # corners, wider, higher and deeper than the hole, or one looks past it through the corners of a roar
    if roomy:
        rad = V(0.021 * f.mouth_w, 0.05, 0.03 + f.open * 0.5)       # (narrower than the hole: wider, it came out through the cheeks)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=16, radius=1.0)
    for v in bm.verts:
        x, y, z = v.co
        if y < 0:
            r = (x ** 4 + z ** 4) ** 0.25 if roomy else math.hypot(x, z)
            x, z = (x / r, z / r) if r > 1e-4 else (x, z)
        v.co = c + V(x * rad[0], y * rad[1], z * rad[2])
    # (a wide mouth's corners lie further back on the face than its middle: the tube stops short of them)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y < c.y - (0.012 if roomy else 0.031)], context='VERTS')
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
    uv = bm.loops.layers.uv.new('UVMap')
    for fc in bm.faces:
        for l in fc.loops:
            l[uv].uv = (0.5 + 0.4 * (l.vert.co.x - c.x) / rad.x, 0.04 + 0.4 * max(0.0, min(1.0, (c.y + rad.y - l.vert.co.y) / (2 * rad.y))))
    lo, hi = space.out(np.array([[0, 0, c.z - 0.01], [0, 0, c.z + 0.004]]))[:, 2]

    def cavity_weights(P):
        w = np.clip((P[:, 2] - lo) / max(1e-6, hi - lo), 0, 1)
        return {'head': w, 'jaw': 1 - w}
    for v in bm.verts:
        v.co = Vector(space.out(np.array([v.co]))[0])
    me = bpy.data.meshes.new(f'{name}_mouth')
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new(f'{name}_mouth', me)
    bpy.context.scene.collection.objects.link(ob)
    K.shade(ob)
    K.set_weights(ob, cavity_weights(K.verts_np(ob)))
    obs.append(ob)
    if tongue:
        bm = bmesh.new()
        tc = V(0, -0.05, MOUTH_Z - 0.0045 - f.open * 0.45)
        bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=8, radius=1.0)
        uv = bm.loops.layers.uv.new('UVMap')
        for v in bm.verts:
            x, y, z = v.co
            # flat, rounded at the tip, a groove down the middle
            v.co = tc + V(x * 0.019 * f.mouth_w, y * 0.024, z * 0.0065 - 0.0025 * (1 - min(1.0, abs(x) * 3)) * (z > 0))
        for fc in bm.faces:
            for l in fc.loops:
                l[uv].uv = (0.935 + 0.05 * (l.vert.co.x - tc.x + 0.019) / 0.038, 0.06 + 0.38 * (l.vert.co.y - tc.y + 0.024) / 0.048)
        done(bm, 'tongue', mouth_bones[2] if mouth_bones else 'jaw')
    return obs


def eye_texture(name, iris='#5a3420', iris_hi='#a8683a', white='#ece4dc', teeth='#e6dcc4', glow=False, pupil=0.17, size=0.33, mouth=('#120205', '#6e1820'),
                tongue=('#5a0a14', '#a02838')):
    u, v = np.meshgrid((np.arange(256) + 0.5) / 256, (np.arange(256) + 0.5) / 256)
    c = np.ones((256, 256, 3)) * rgb(white)[None, None]
    x, y = (u - 0.25) / 0.24, (v - 0.75) / 0.24
    r = np.sqrt(x * x + (y - 0.02) ** 2)
    eye = (u < 0.5) & (v > 0.5)

    def lay(m, col, k=1.0):
        m = np.clip(m * eye * k, 0, 1)[..., None]
        c[:] = c * (1 - m) + rgb(col)[None, None] * m
    lay(smoothstep(0.5, 1.0, np.abs(x)), '#b87868', 0.6)
    lay(smoothstep(size + 0.07, size + 0.04, r), '#120a10')
    lay(smoothstep(size, size - 0.03, r), iris)
    lay(smoothstep(size - 0.03, 0.1, np.sqrt(x * x + (y + 0.13) ** 2)) * (r < size - 0.02), iris_hi, 0.8)
    lay(smoothstep(pupil, pupil - 0.03, r), '#060408')
    if not glow:
        lay(smoothstep(0.0, 0.42, y), '#1a0c14', 0.55)
    lay(smoothstep(0.085, 0.06, np.sqrt((x + 0.12) ** 2 + (y - 0.16) ** 2)), '#ffffff')
    th = (u >= 0.5) & (v > 0.5)
    gaps = np.abs(((u - 0.52) / 0.46 * 11) % 1.0 - 0.5) > 0.45
    c[th] = rgb(teeth)
    c[th & gaps] = rgb(teeth) * 0.55
    m = v < 0.5
    t = smoothstep(0.1, 0.5, v)[..., None]
    c[m] = (rgb(mouth[0])[None, None] * (1 - t) + rgb(mouth[1])[None, None] * t)[m]
    tg = (u > 0.92) & (v < 0.5)                               # the tongue: lit at the tip (front, low v), dark at the back
    tt = smoothstep(0.1, 0.4, v)[..., None]
    c[tg] = (rgb(tongue[1])[None, None] * (1 - tt) + rgb(tongue[0])[None, None] * tt)[tg]
    return K.np_image(name, c)


def strand_texture(name, dark, base, hi, shine=0.6, tip=None, freq=(8, 24, 64)):
    """Hair: strands along v, a band of light near the root, coloured tips"""
    w, h = 256, 512
    u, v = np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h)
    r = np.random.default_rng(5)
    st = np.zeros(w)
    for f, a in zip(freq, (0.25, 0.35, 0.4)):
        g = r.random(f)
        st += a * np.interp(np.arange(w) / w * f, np.arange(f + 1), np.append(g, g[0]))
    st = np.tile(st, (h, 1))
    t = smoothstep(0.2, 0.85, st)[..., None]
    c = rgb(dark)[None, None] * (1 - t) + rgb(base)[None, None] * t
    b = (np.exp(-((v - 0.36 - 0.05 * (st - 0.5)) / 0.12) ** 2) * smoothstep(0.3, 0.75, st) * shine)[..., None]
    c = c * (1 - b) + rgb(hi)[None, None] * b
    c = c * (0.55 + 0.45 * smoothstep(0.0, 0.16, v))[..., None]
    if tip:
        k = (0.5 * smoothstep(0.6, 1.0, v))[..., None]
        c = c * (1 - k) + rgb(tip)[None, None] * k
    return K.np_image(name, c)


def material(name, color=None, image=None, rough=0.6, metal=0.0, double=False, glow=0.0, normal=None, orm=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = not double
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal

    def tex(img, y):
        n = nt.nodes.new('ShaderNodeTexImage')
        n.image = img
        n.location = (-700, y)
        return n
    if color:
        c = rgb(color)
        lin = [x / 12.92 if x < 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
        b.inputs['Base Color'].default_value = (*lin, 1)
        if glow:
            b.inputs['Emission Color'].default_value = (*lin, 1)
    if image:
        t = tex(image, 300)
        nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
        if glow:
            nt.links.new(t.outputs['Color'], b.inputs['Emission Color'])
    if glow:
        b.inputs['Emission Strength'].default_value = glow
    if orm:
        sp = nt.nodes.new('ShaderNodeSeparateColor')
        sp.location = (-450, 0)
        nt.links.new(tex(orm, 0).outputs['Color'], sp.inputs[0])
        nt.links.new(sp.outputs['Green'], b.inputs['Roughness'])
        nt.links.new(sp.outputs['Blue'], b.inputs['Metallic'])
    if normal:
        nm = nt.nodes.new('ShaderNodeNormalMap')
        nm.location = (-400, -300)
        nt.links.new(tex(normal, -300).outputs['Color'], nm.inputs['Color'])
        nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    return m


def mirrored(ob):
    me = ob.data
    c = K.copy_object(ob, f'{ob.name}_R')
    P = K.verts_np(c)
    P[:, 0] *= -1
    c.data.vertices.foreach_set('co', P.ravel())
    c.data.flip_normals()
    K.activate(c, ob)
    bpy.ops.object.join()
    return ob


def build(name, armature, pieces, proxy, parts, tex=1536, skin_bones=BODY_BONES, log=print):
    """Pieces -> one skinned mesh.  ``proxy``: closed field of the whole body for the weights;
    ``parts``: finished objects (hair, eyes...) to join.  Returns (objects, sculpt)."""
    key = name.lower()
    his, lows = {}, {}
    for pc in pieces:
        if pc.blur:
            pc.field.blur(pc.blur)
        hi = pc.field.mesh(f'{name}_hi_{pc.name}')
        K.islands_keep(hi, 0.02)
        if pc.out:
            hi.data.vertices.foreach_set('co', pc.out(K.verts_np(hi)).ravel())
            hi.data.update()
        lo = K.lowpoly(hi, f'{name}_{pc.name}', pc.tris // (2 if pc.mirror else 1), quads=pc.quads, symmetric=pc.sym)
        if pc.hide is not None:
            P = K.verts_np(lo)
            h = pc.hide(P, pc.inv(P) if pc.inv else P)
            if h.any():
                K.delete_verts(lo, h)
        if pc.cut is not None:
            P = K.verts_np(lo)
            region, side = pc.cut(P, pc.inv(P) if pc.inv else P)
            if region.any():
                K.delete_across(lo, region, side)
        if pc.mirror:
            mirrored(hi)
            mirrored(lo)
        his[pc.name], lows[pc.name] = hi, lo
        log(f'  {pc.name}: sculpt {len(hi.data.polygons)}, game {K.tris(lo)} tris')
    uv_layout({pc.name: (lows[pc.name], pc.uv) for pc in pieces})
    maps = K.bake_maps([(lows[p.name], his[p.name]) for p in pieces], tex, ao_samples=40, extrude=[p.reach for p in pieces])
    col = np.zeros((tex, tex, 3), np.float32)
    orm = np.zeros((tex, tex, 3), np.float32)
    orm[..., 0], orm[..., 1] = 1, 0.8
    nrm = maps['normal'][..., :3].copy()
    missed = np.zeros((tex, tex), bool)
    for i, pc in enumerate(pieces):
        k = maps['piece'] == i
        P = maps['pos'][..., :3][k].astype(float)
        if not len(P):
            continue
        sg = np.where(P[:, 0] < 0, -1.0, 1.0) if pc.mirror else np.ones(len(P))
        M = P * np.stack([sg, np.ones_like(sg), np.ones_like(sg)], 1)
        Q = pc.inv(M) if pc.inv else M
        h = pc.field.v * 2
        n = np.stack([pc.field.sample(Q + e) - pc.field.sample(Q - e) for e in np.eye(3) * h], 1)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        n[:, 0] *= sg
        # rays that missed the sculpt, or hit its far side: filled in from their neighbours
        off = np.abs(pc.field.sample(Q)) > pc.field.v * 2.5
        b = np.zeros((tex, tex), bool)
        b[k] = off | (np.abs(P).sum(1) < 1e-6)
        missed |= b
        p = pc.paint(P, n, maps['ao'][..., 0][k], maps['cavity'][..., 0][k], Q)
        col[k] = np.clip(p.c, 0, 1)
        orm[k] = np.stack([np.ones(len(P)), np.clip(p.r, 0.05, 1), np.clip(p.m, 0, 1)], 1)
    mask = (maps['piece'] >= 0) & ~missed
    log(f'  {int(missed.sum())} of {int((maps["piece"] >= 0).sum())} texels missed')
    nrm[~mask] = (0.5, 0.5, 1)
    K.dilate([col, orm, nrm], mask, 10)
    body = material(f'{key}_body', image=K.np_image(f'{key}_color', col), normal=K.np_image(f'{key}_normal', nrm, srgb=False),
                    orm=K.np_image(f'{key}_orm', orm, srgb=False))
    sk = K.Skin(proxy.mesh('proxy', keep_largest=True), armature, skin_bones)
    log(f'  skin: {sk.missing} unsolved vertices')
    obs = []
    for pc in pieces:
        lo = lows[pc.name]
        lo.data.materials.clear()
        lo.data.materials.append(body)
        P = K.verts_np(lo)
        w = pc.weights
        if isinstance(w, str):
            w = {w: np.ones(len(P))}
        elif isinstance(w, (list, tuple)):
            w = sk.at(P, w)
        else:
            sg = np.where(P[:, :1] < 0, (-1, 1, 1), (1, 1, 1)) if pc.mirror else np.ones((1, 3))
            w = w(P, pc.inv(P * sg) if pc.inv else P, sk)
        K.set_weights(lo, w)
        obs.append(lo)
    obs += parts
    for o in obs:
        if not o.data.uv_layers:
            o.data.uv_layers.new(name='UVMap')
        o.data.uv_layers[0].name = 'UVMap'
    K.activate(*obs[1:], obs[0])
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = ob.data.name = name
    ob.parent = armature
    ob.matrix_parent_inverse.identity()
    for m in list(ob.modifiers):
        ob.modifiers.remove(m)
    ob.modifiers.new('Armature', 'ARMATURE').object = armature
    clay = bpy.data.materials.get('sculpt_clay') or material('sculpt_clay', color='#b0a69e', rough=0.55)
    for hi in his.values():
        hi.data.materials.clear()
        hi.data.materials.append(clay)
    return [ob], list(his.values())


def uv_layout(lows):
    obs = [o for o, _ in lows.values()]
    for n, (ob, _) in lows.items():
        K.activate(ob)
        while ob.data.uv_layers:
            ob.data.uv_layers.remove(ob.data.uv_layers[0])
        ob.data.uv_layers.new(name='UVMap')
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(48 if n in ('head', 'hands', 'feet') else 62), island_margin=0.0, area_weight=0.4)
        bpy.ops.object.mode_set(mode='OBJECT')
    for step in ('scale', 'pack'):
        K.activate(*obs)
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.select_all(action='SELECT')
        if step == 'scale':
            bpy.ops.uv.average_islands_scale()
        else:
            bpy.ops.uv.pack_islands(margin=0.0016, rotate=True, scale=True)
        bpy.ops.object.mode_set(mode='OBJECT')
        if step == 'scale':
            for ob, k in lows.values():
                uvl = ob.data.uv_layers[0].data
                a = np.empty(len(uvl) * 2, np.float32)
                uvl.foreach_get('uv', a)
                uvl.foreach_set('uv', a * k)


def proxy_field(s, T, space: HeadSpace, arm=1.0, fore=1.0, leg=1.0, calf=1.0, belly=None, hunch_extra=None, voxel=0.009, box=0.40):
    """One closed body for bone heat"""
    top = float(space.hc[2]) + 0.2
    wide = max(0.95, float(s.head('hand.L').x) + 0.2)
    F = Field((-wide, -0.6, -0.03), (wide, 0.45, top), voxel, reach=0.09)
    t = torso_field(T, 0.009, 0.5, belly)
    sl, x, y, z = F._box((-box, -0.48, T.base - 0.14), (box, 0.32, T.base + T.LEN * T.k + 0.16), 0)
    F.d[sl] = t.on(x, y, z)
    arms(F, s, arm, fore)
    hc, k = space.hc, space.k
    F.add(Ell(tuple(hc), (0.08 * k, 0.1 * k, 0.115 * k)), 0.02)
    F.add(Cone(tuple(s.at('neck', -0.6)), tuple(hc + (0, 0.01, -0.05 * k)), 0.065 * k, 0.058 * k), 0.02)
    legs(F, s, leg, calf, 0.2)
    F.add(Ell(tuple(T.p(0, 0.02, 0.955)), (0.15 * T.w, 0.112 * T.d, 0.1)), 0.03)
    F.add(Cone(tuple(s.at('foot.L', 0)), tuple(s.at('toe.L', 0.8)), 0.045, 0.035), 0.02, sym=True)
    F.add(Ell(tuple(np.array(s.at('foot.L', 0)) + (0, 0.02, -0.04)), (0.04, 0.045, 0.04)), 0.02, sym=True)
    F.add(Cone(tuple(s.at('hand.L', 0)), tuple(s.at('fingers.L', 0.8)), 0.04 * getattr(s, 'hand_k', 1), 0.03), 0.02, sym=True)
    if hunch_extra:
        hunch_extra(F)
    zc = s.params['hip_h'] - 0.09
    F.cut(Fn(lambda x, y, z: np.maximum(np.abs(x) - 0.012, z - zc), (-0.012, -0.4, 0.0), (0.012, 0.4, zc)), 0.004)
    return F
