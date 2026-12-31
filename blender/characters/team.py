"""The people who made it: DiMaga's team, after the drawings on their page of 1996 (Site/theteam.html), as cartoon figures.

One body and one head for all of them, and a table of numbers for each (``cast.py``). The heads are built on the profiles of the
drawings: a grid of centimetres was laid over each, the ear at 0, his face to the right, 44 cm from the crown to the chin, and
the points read off it: brow, root, tip and base of the nose, lips, chin, throat; the outline of the hair and how low it hangs.

Local axes of the head as in kid.py: x his left, f the way he faces, u up; origin between the ears. Tables are in centimetres.
All have the same bones and so the same clips; ``leg`` makes one longer or shorter in the legs.
"""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from core3d.people import Hand, Paint, assemble, edge, ink, one
from core3d.rig import Skeleton, V
from core3d.sculpt import Box, Cone, Ell, Field, Fn, Path, smax, smoothstep

from . import team_things

UP_ARM, FORE = 0.225, 0.215
DOWN = math.radians(42)

BASE = dict(
    leg=0.0, girth=1.0, belly=0.0, shoulders=0.0, size=2048,
    skin='#d89660', skin_dark='#a4602e', line='#4a220e', hair='#3a2414', hair_dark='#1c0e08', hair_line='#080404', brow='#2a180c', iris='#3a5a78',
    # the head: half widths of skull, jaw and chin, ears; then the profile
    skull=14.2, jaw=11.5, chinw=1.0, cheek=1.0, jowl=0.0, earu=0.0, ear=1.0, neck=6.4,
    browp=(21, 8), root=(20.5, 5), tip=(25, -2), base=(22, -4), lip=(22, -6), mouth=-7.5, low=(21.5, -9), chin=(21, -14), under=(10, -17),
    nose=1.0, back=-12.5, top=21.5,
    eye=(5.6, 3.2), eye_r=4.0, lid=0.10, browt=1.0, browa=0.0, browu=3.8, mw=4.4, smile=-2.0, grin=0.0, lips=1.0, lipc='#9c4a34',
    stubble=0.0, goatee=False, sideburn=None, shave=None, shavec=None,
    top_c='#3a6a9a', top_d='#204468', top_l='#0c1c30', sleeve='long', collar='crew', print=None, collar_c=None, under_c='#e0e0d8', under_k=0.86, knit=False,
    jeans='#30486a', jeans_d='#1c3050', jeans_l='#081428', shoe='#d8d8d0', shoe_d='#9a9a98', shoe_l='#24242c', sole='#e8e8e0', belt='#1a1210',
    thing='floppy', jacket=False, chains=False, tie=None, beard=(), rings=(),
    stance=dict(),
)


class Person:
    FPS = 60

    def __init__(self, name, **kw):
        self.NAME = name
        self.__dict__.update(BASE)
        for k in kw:
            assert k in BASE or k in ('title', 'about', 'hairs'), k
        self.hairs = ()
        self.__dict__.update(kw)
        self.leg -= 0.075                       # (short in the legs, as cartoons are; the chin close over the collar)
        L = self.leg
        self.H0 = np.array([0.0, 0.0, 1.268 + L - max(self.under[1], -19) / 100])
        self.SHO = V(0.158 + 0.012 * self.girth + self.shoulders, 0.015, 1.205 + L)
        self.DA = V(math.cos(DOWN), -0.05, -math.sin(DOWN)).normalized()
        self.ELB = self.SHO + self.DA * UP_ARM
        self.DF = (self.DA + V(0, -0.16, 0)).normalized()
        self.WRI = self.ELB + self.DF * FORE
        self.HAND = Hand(self.WRI, self.DF, k=0.71, fat=1.18)
        self._head = None
        self.coat()
        self.eye_c = None

    # ------------------------------------------------------------------ small things

    def coat(self):
        c = {k: getattr(self, k) for k in ('skin', 'skin_dark', 'line', 'hair', 'hair_dark', 'hair_line', 'brow', 'iris', 'lipc', 'top_c', 'top_d', 'top_l', 'under_c',
                                           'jeans', 'jeans_d', 'jeans_l', 'shoe', 'shoe_d', 'shoe_l', 'sole', 'belt')}
        mixh = lambda a, b, k: '#' + ''.join(f'{int(int(a[i:i + 2], 16) * (1 - k) + int(b[i:i + 2], 16) * k):02x}' for i in (1, 3, 5))
        c.update(skin_lit=mixh(self.skin, '#fff0d0', 0.30), white='#eceee6', black='#05060a', mouth='#180608', tongue='#9c2c20', tooth='#f0ecdc', steel='#b8c0cc', steel_d='#606878', heart='#c81824',
                 shave=self.shavec or mixh(self.skin, self.hair_dark, 0.62), stub=mixh(self.skin, self.hair_dark, 0.50), collar=self.collar_c or self.top_c, tie=self.tie or '#b01020',
                 under_d=mixh(self.under_c, '#000000', 0.30), cuke='#2f7d1c', cuke_d='#164a0e', cuke_l='#7dc03c', cuke_y='#c8d65a')
        self.C = type('Coat', (Paint,), {'C': {k: ink(v) for k, v in c.items()}})

    def hd(self, x, f, u):
        """Centimetres of the drawing to a place on him."""
        return (self.H0[0] + x / 100, self.H0[1] - f / 100, self.H0[2] + u / 100)

    def local(self, P):
        """The same back again."""
        return P[:, 0] * 100, (self.H0[1] - P[:, 1]) * 100, (P[:, 2] - self.H0[2]) * 100

    def ell(self, c, r, rot=None):
        return Ell(self.hd(*c), (r[0] / 100, r[1] / 100, r[2] / 100), rot)

    # ------------------------------------------------------------------ bones

    def skeleton(self):
        s, L, hd = Skeleton(), self.leg, self.hd
        s.add('root', (0, 0, 0), (0, 0, 0.18))
        s.bones['root'].deform = False
        s.add('hips', (0, 0.01, 0.80 + L), (0, 0.012, 0.915 + L), 'root')
        s.add('spine', (0, 0.012, 0.915 + L), (0, 0.015, 1.05 + L), 'hips')
        s.add('chest', (0, 0.015, 1.05 + L), (0, 0.018, 1.225 + L), 'spine')
        z = float(self.H0[2]) - 0.125
        s.add('neck', (0, 0.018, 1.215 + L), (0, 0.0, z), 'chest')
        s.add('head', (0, 0.0, z), (0, 0.0, z + 0.22), 'neck')
        s.add('jaw', hd(0, 3, self.mouth + 4.5), hd(0, 17, self.chin[1]), 'head')
        ex, eu = self.eye
        ef = self.eye_f()
        s.add('brow.L', hd(ex, ef, eu + self.browu), hd(ex, ef + 8, eu + self.browu), 'head')
        s.add('eye.L', hd(ex, ef, eu), hd(ex, ef + 9, eu), 'head')
        s.add('lid.L', hd(ex, ef, eu), hd(ex, ef, eu + 9), 'head')
        s.add('clavicle.L', (0.03, 0.01, 1.20 + L), self.SHO, 'chest')
        s.add('upperarm.L', self.SHO, self.ELB, 'clavicle.L')
        s.add('forearm.L', self.ELB, self.WRI, 'upperarm.L')
        s.add('hand.L', self.WRI, self.HAND.pt(0.17), 'forearm.L')
        self.HAND.bones(s)
        hip, ankle = V(0.085, 0.010, 0.79 + L), V(0.112, 0.015, 0.105)
        knee = hip.lerp(ankle, 0.5) + V(0, -0.02, 0)
        s.add('thigh.L', hip, knee, 'hips')
        s.add('shin.L', knee, ankle, 'thigh.L')
        s.add('foot.L', ankle, (0.120, -0.115, 0.045), 'shin.L')
        s.add('toe.L', (0.120, -0.115, 0.045), (0.124, -0.24, 0.045), 'foot.L')
        s.params = dict(hip_h=0.79 + L, ankle_h=0.105, upper_arm=UP_ARM, forearm=FORE, belly=0.04 + 0.05 * self.belly, palm=tuple(self.HAND.n))
        return s

    # ------------------------------------------------------------------ the head

    def curve(self, x):
        """The line between his lips (cm): x to the side"""
        return self.mouth + self.smile * (x / self.mw)**2

    def head(self):
        if self._head is not None:
            return self._head
        hd, ell = self.hd, self.ell
        lo, hi = np.minimum(hd(-19, 31, -31), hd(19, -19, 26)), np.maximum(hd(-19, 31, -31), hd(19, -19, 26))
        F = Field(lo, hi, 0.0040, reach=0.05)
        bf, bu = self.browp
        front = bf - 0.6
        F.add(ell((0, (front + self.back) / 2, 7.2), (self.skull, (front - self.back) / 2, self.top - 7.2)))
        # the face: its front a little behind the lips
        lf = min(self.lip[0], self.base[0]) - 0.9
        cu, ru = (self.root[1] + self.chin[1]) / 2, (self.root[1] - self.chin[1]) / 2 + 4.5
        F.add(ell((0, lf - 14.0, cu), (self.jaw + 0.8, 14.0, ru)), 0.05)
        c = self.chin
        F.add(ell((0, c[0] - 3.9, c[1] + 1.4), (4.6 * self.chinw, 3.9, 3.3)), 0.030)
        F.add(Cone(hd(3.2 * self.chinw, c[0] - 5.0, c[1] + 2.0), hd(self.jaw - 3.2, 3.0, max(c[1] + 5.0, -9.5)), 0.028, 0.040), 0.045, sym=True)
        if self.jowl:
            j = self.jowl
            F.add(ell((0, self.under[0] - 2.0, self.under[1] + 4.2), (self.jaw * (0.72 + 0.22 * j), 9.0 + 1.5 * j, 3.4 + 1.6 * j)), 0.040)
            F.add(ell((self.jaw - 3.0, self.chin[0] - 11, self.chin[1] + 4.0), (4.2 + j, 6.0, 4.6 + j)), 0.035, sym=True)
        F.add(ell((6.7, lf - 6.0, self.base[1] + 1.0), (4.0 * self.cheek, 4.0, 3.6 * self.cheek)), 0.040, sym=True)
        nk = self.neck
        F.add(Cone((0, 0.022, 1.16 + self.leg), hd(0, 0.5, -9), nk / 100 + 0.004, nk / 100), 0.030)
        # brows and the bridge between the eyes
        F.add(Path([hd(0, bf - 1.6, bu), hd(4.5, bf - 2.2, bu + 0.3), hd(9.0, bf - 6.4, bu - 0.6)], (0.017, 0.017, 0.012)), 0.022, sym=True)
        # nose
        r, t, b, n = self.root, self.tip, self.base, self.nose
        F.add(Path([hd(0, r[0] - 1.7, r[1]), hd(0, (r[0] + t[0]) / 2 - 1.55, (r[1] + t[1]) / 2 + 0.3), hd(0, t[0] - 2.0 * n, t[1] + 0.5)], (0.015, 0.0165 * n, 0.020 * n)), 0.014)
        F.add(ell((1.95 * n, b[0] - 0.3, b[1] + 1.5), (1.25 * n, 1.9, 1.35 * n)), 0.008, sym=True)
        F.add(Path([hd(0, t[0] - 2.0 * n, t[1] + 0.3), hd(0, b[0] + 0.2, b[1] + 0.9)], (0.0165 * n, 0.012)), 0.010)
        F.cut(ell((1.45 * n, (b[0] + t[0]) / 2 - 0.3, min(b[1], t[1]) - 0.45), (0.50 * n, 1.0, 0.55)), 0.003, sym=True)
        # ears: hollow, with a lobe
        E, N, R = self.ear_frame()
        k = self.ear
        F.add(Ell(tuple(E), (0.015, 0.030 * k, 0.043 * k), R), 0.010, sym=True)
        F.cut(Ell(tuple(E + N * 0.016 + V(0, -0.001, 0.005)), (0.014, 0.019 * k, 0.030 * k), R), 0.005, sym=True)
        F.add(Ell(tuple(E + N * 0.004 + V(0, -0.007, -0.004)), (0.010, 0.009, 0.014), R), 0.005, sym=True)
        # lips, round the slit that opens; behind it a hollow
        self._bare = F
        mw, g = self.mw, self.grin
        F.cut(ell((0, lf - 9.5, self.mouth), (mw * 1.25, 7.8, 3.6)), 0.006)
        for up, (pf, _), rr in ((1, self.lip, 0.0085), (-1, self.low, 0.0105)):
            pts, rs = [], []
            for x in np.linspace(-mw * 0.92, mw * 0.92, 9):
                w = 1 - (abs(x) / mw)**2
                u = self.curve(x) + (0.85 * self.lips * w + 0.25 if up > 0 else -0.95 * self.lips * w - 0.25 - g * w)
                f = self.front(F, x, u) - 0.5 + (max(0.0, pf - self.front(F, 0, self.mouth + up * 1.1)) * w * w)
                pts.append(hd(x, f, u))
                rs.append(rr * self.lips**0.6 * (0.35 + 0.65 * w))
            F.add(Path(pts, rs), 0.009)
        F.cut(Fn(lambda x, y, z: np.maximum(np.maximum(np.abs((z - self.H0[2]) * 100 - self.curve(x * 100)) - 0.27, np.abs(x * 100) - mw), lf - 7 + (y - self.H0[1]) * 100) / 100,
                 np.minimum(hd(-mw - 1, lf + 6, self.mouth - 4), hd(mw + 1, lf - 7, self.mouth + 4)), np.maximum(hd(-mw - 1, lf + 6, self.mouth - 4), hd(mw + 1, lf - 7, self.mouth + 4))), 0.0)
        # where the eyes look out
        ex, eu = self.eye
        self.eye_at = min(self.front(F, ex, eu), bf - 0.4) + 0.9 - self.eye_r
        F.cut(ell((ex, self.eye_at + 1.2, eu), (self.eye_r * 0.90, self.eye_r * 0.96, self.eye_r * 0.78)), 0.005, sym=True)
        self._head = F
        return F

    def front(self, F, x, u):
        """How far forward his face is there (cm)"""
        ys = np.linspace(F.lo[1] + F.v, self.H0[1], 500)
        d = F.sample(np.stack([np.full(500, x / 100), ys, np.full(500, self.H0[2] + u / 100)], 1))
        return float((self.H0[1] - ys[np.argmax(d < 0)]) * 100)

    def eye_f(self):
        """The middle of the eyeball: its front lies where the face would be"""
        self.head()
        return self.eye_at

    def ear_frame(self):
        n = Vector((0.86, -0.42, 0.0)).normalized()
        up = Vector((0.08, 0.16, 1.0))
        up = (up - n * up.dot(n)).normalized()
        return V(self.hd(self.skull + 0.2, -0.6, self.earu)), n, Matrix((n, up.cross(n), up)).transposed()

    def brow_field(self):
        F0, hd = self.head(), self.hd
        ex, eu = self.eye
        c = eu + self.browu
        a, k = self.browa, self.browt
        F = Field(np.minimum(hd(0, 30, c - 4), hd(14, 8, c + 5)), np.maximum(hd(0, 30, c - 4), hd(14, 8, c + 5)), 0.0024, reach=0.02)
        pts = [(x, u) for x, u in ((ex - 3.7, c - 0.3 - a), (ex - 1.2, c + 0.5 - a * 0.3), (ex + 1.8, c + 0.5 + a * 0.3), (ex + 4.4, c - 0.9 + a * 0.6))]
        F.add(Path([hd(x, self.front(F0, x, u) + 0.1, u) for x, u in pts], (0.0066 * k, 0.0088 * k, 0.0078 * k, 0.0030)))
        return F

    # ------------------------------------------------------------------ hair

    def low_line(self, tab, x, f):
        """How low the hair hangs round the head: a table of (degrees from the front, u)."""
        th = np.degrees(np.arctan2(np.abs(x), f - 2.0))
        a, u = zip(*tab)
        return np.interp(th, a, u)

    def hair_field(self, h):
        """``h``: vols [(centre, radii)], low [(degrees, u)], cut (hollow) or not; locks: paths standing out of it."""
        hd = self.hd
        lo, hi = np.minimum(hd(-24, 34, -20), hd(24, -28, 36)), np.maximum(hd(-24, 34, -20), hd(24, -28, 36))
        if h.get('long'):
            lo = lo - np.array([0, 0, 0.22])
        F = Field(lo, hi, 0.0060, reach=0.05)
        vols, how, rag = h['vols'], h.get('comb', 'down'), h.get('ragged', 0.6)

        def cap(X, Y, Z):
            x, f, u = np.broadcast_arrays(X * 100, (self.H0[1] - Y) * 100, (Z - self.H0[2]) * 100)
            e = None
            for c, r in vols:
                d = Ell(c, r).sd(x, f, u)
                if e is None:
                    e = d
                else:
                    q = np.clip(0.5 + 0.5 * (d - e) / 4.0, 0, 1)
                    e = d * (1 - q) + e * q - 4.0 * q * (1 - q)
            az = np.arctan2(x, f - 2.0)
            if how == 'down':                      # combed from the crown down
                c = np.sin(13 * az + 1.8 * np.sin(5 * az)) + 0.5 * np.sin(23 * az + 0.15 * u)
                c = c * smoothstep(3.0, 9.0, np.hypot(x, f - 3))
            elif how == 'back':                    # from the forehead to the nape
                c = np.sin(1.5 * u + 0.10 * f + 1.2 * np.sin(0.3 * f)) * 0.8 + np.sin(1.3 * x + 0.5 * np.sin(0.25 * f)) * smoothstep(12, 18, u)
            elif how == 'side':                    # swept over from his left
                c = np.sin(1.25 * (u + 0.42 * f) + 0.35 * x + np.sin(0.22 * f)) + 0.4 * np.sin(2.3 * (u + 0.42 * f))
            else:                                  # cropped
                c = 0.35 * np.sin(2.4 * f + 2 * np.sin(u)) * np.sin(2.6 * x + 1.9 * u)
            e = e - {'back': 0.27, 'side': 0.30}.get(how, 0.42) * h.get('deep', 1.0) * c
            saw = rag * (np.abs(((az * h.get('teeth', 4.2)) % 1.0) - 0.5) * 2 - 0.5) * 2
            return smax(e, (self.low_line(h['low'], x, f) + saw - u) * 0.8, 1.2) / 100
        F.add(Fn(cap, F.lo, F.lo + F.n * F.v))
        n = 0
        for key in ('locks', 'one'):
            for pts, rs in h.get(key, ()):
                for sx in (1, -1) if key == 'locks' and h.get('both') else (1,):
                    n += 1                                # (no lock is quite like its fellow on the other side)
                    F.add(self.lock(pts, rs, sx, n if key == 'locks' else 0), h.get('soft', 0.012))
        F.cut(self.ell((0, (self.browp[0] - 0.6 + self.back) / 2, 4.0), (self.skull - 1.6, (self.browp[0] - self.back) / 2 - 2.4, 15.0)), 0.0)
        return F

    def beard_field(self):
        """Hair that hangs from the face: locks (x, f, u in cm) from the chin, the cheeks and the lip, mirrored when they are off the middle"""
        hd = self.hd
        lo, hi = np.minimum(hd(-14, 30, -34), hd(14, 0, -2)), np.maximum(hd(-14, 30, -34), hd(14, 0, -2))
        F = Field(lo, hi, 0.0042, reach=0.04)
        n = 0
        for pts, rs in self.beard:
            n += 1
            for sx in ((1, -1) if abs(pts[0][0]) > 0.5 else (1,)):
                F.add(self.lock(pts, rs, sx, n), 0.016)
        return F

    def paint_beard(self, P, cr):
        x, f, u = self.local(P)
        c = self.C(len(P), 'hair')
        c.lay('hair_dark', edge(np.sin(u * 2.4 + 2.5 * np.sin(x * 0.7)) - 0.5, 0.9) * 0.3)
        c.lay('hair_line', edge(0.0035 - cr(P), 0.0005) * 0.8)
        return c.a

    def lock(self, pts, rs, sx, n):
        """A smooth strand through the points"""
        p, q = np.array(pts, float), np.array(rs, float)
        if n:
            k = np.linspace(0, 1, len(p))[:, None]
            p = p + k * np.sin(np.array([1.7, 2.9, 4.3]) * n + np.array([0, 1, 2])) * (1.1, 0.9, 1.2)
            q = q * (1 + 0.14 * math.sin(3.1 * n))
        a = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
        out, rad = [], []
        for i in range(len(p) - 1):
            for t in np.linspace(0, 1, 6)[: 6 if i == len(p) - 2 else 5]:
                b = a[i:i + 4]
                out.append(0.5 * (2 * b[1] + (b[2] - b[0]) * t + (2 * b[0] - 5 * b[1] + 4 * b[2] - b[3]) * t * t + (3 * b[1] - b[0] - 3 * b[2] + b[3]) * t**3))
                rad.append((q[i] + (q[i + 1] - q[i]) * t) / 100)
        return Path([self.hd(sx * v[0], v[1], v[2]) for v in out], rad)

    # ------------------------------------------------------------------ clothes

    def arm_t(self, Q):
        a, b = (Q - np.array(self.SHO)) @ np.array(self.DA), (Q - np.array(self.ELB)) @ np.array(self.DF)
        return np.where(a < UP_ARM, a, UP_ARM + np.maximum(b, 0))

    def torso(self, F, grow=0.0):
        L, g, b = self.leg, self.girth, self.belly
        F.add(Ell((0, 0.014, 1.085 + L), (0.150 + 0.022 * g + self.shoulders * 0.7 + grow, 0.085 + 0.030 * g + grow, 0.165)))
        F.add(Ell((0, 0.004 - 0.022 * b, 0.945 + L), (0.108 + 0.040 * g + 0.045 * b + grow, 0.074 + 0.032 * g + 0.058 * b + grow, 0.125)), 0.06)
        F.add(Cone((0.04, 0.014, 1.205 + L), tuple(self.SHO), 0.052, 0.050 + 0.006 * g + grow * 0.6), 0.05, sym=True)

    def sleeves(self, F, end, grow=0.0):
        """Down to ``end`` metres along the arm"""
        g = self.girth
        S, E, W = self.SHO, self.ELB, self.WRI
        if end > UP_ARM:
            F.add(Path([tuple(S), tuple(E), tuple(W + self.DF * 0.004)], (0.052 + 0.007 * g + grow, 0.043 + 0.006 * g + grow, 0.045 + grow)), 0.035, sym=True)
        else:
            F.add(Path([tuple(S), tuple(S + self.DA * end)], (0.054 + 0.007 * g, 0.057 + 0.005 * g)), 0.035, sym=True)
            F.cut(Cone(tuple(S + self.DA * (end + 0.02)), tuple(S + self.DA * (end + 0.09)), 0.065, 0.075), 0.006, sym=True)

    def folds(self, F, k=1.0):
        L = self.leg

        def fn(x, y, z):
            Q = np.stack([v.ravel() for v in np.broadcast_arrays(np.abs(x), y, z)], 1)
            t, q = self.arm_t(Q), Q - np.array(self.SHO)
            a = np.arctan2(q[:, 1], q[:, 2] + 0.9 * q[:, 0])
            g = np.exp(-((t - UP_ARM) / 0.055)**2) + 0.8 * np.exp(-((t - 0.40) / 0.035)**2) + 0.4 * np.exp(-((t - 0.05) / 0.04)**2)
            s = np.sin(t * 150 + 1.6 * np.sin(a)) * g * (Q[:, 0] > 0.13)
            s = s + 0.8 * np.sin(Q[:, 2] * 95 + 6 * Q[:, 0] + 2 * np.sin(8 * Q[:, 0])) * np.exp(-((Q[:, 2] - 0.92 - L) / 0.045)**2) * (Q[:, 0] < 0.19)
            return (0.0036 * k * s).reshape(np.broadcast(x, y, z).shape)
        F.warp(fn, F.lo, F.lo + F.n * F.v)

    def box(self, lo=0.78, hi=1.34):
        w = float(self.WRI.x) + 0.09
        d = 0.20 + 0.07 * self.belly + 0.03 * self.girth
        return Field((-w, -d, lo + self.leg), (w, 0.21, hi + self.leg), 0.0058, reach=0.05)

    HEM = 0.852

    def hem(self, F, z):
        """Ends below at ``z``, a little hollow"""
        g, b = self.girth, self.belly
        F.cut(Fn(lambda x, y, zz: np.maximum(zz - z - self.leg - 0.006 * np.cos(5 * np.arctan2(y, x)), np.abs(x) - 0.24), (-0.25, F.lo[1], F.lo[2]), (0.25, F.lo[1] + F.n[1] * F.v, z + self.leg + 0.05)), 0.010)
        F.cut(Ell((0, 0.004 - 0.022 * b, z - 0.03 + self.leg), (0.100 + 0.036 * g + 0.040 * b, 0.066 + 0.028 * g + 0.052 * b, 0.065)), 0.010)

    def shirt_field(self):
        F, L = self.box(), self.leg
        self.torso(F)
        if not self.jacket:
            self.sleeves(F, {'long': 0.44, 'short': 0.15, 'none': 0.03}[self.sleeve])
            if self.sleeve == 'long':
                F.cut(Cone(tuple(self.WRI + self.DF * 0.026), tuple(self.WRI + self.DF * 0.10), 0.062, 0.08), 0.008, sym=True)
        self.folds(F)
        self.hem(F, self.HEM)
        nk = self.neck / 100
        F.cut(Cone((0, 0.012, 1.215 + L), (0, 0.006, 1.32 + L), nk - 0.002, nk + 0.012), 0.008)
        self.collar_on(F, nk)
        return F

    def collar_on(self, F, nk):
        L = self.leg

        def ring(rad, z0, tube, tall=1.0, tilt=0.24):
            def fn(x, y, z):
                r = np.hypot(x, y - 0.012)
                return np.hypot(r - rad, (z - z0 - L - tilt * (y - 0.01)) / tall) - tube
            return Fn(fn, (-rad - 0.05, -rad - 0.05, z0 + L - 0.06 * tall), (rad + 0.05, rad + 0.07, z0 + L + 0.06 * tall))
        if self.collar in ('crew', 'hood'):
            F.add(ring(nk + 0.010, 1.243, 0.0115), 0.007)
        if self.collar == 'turtle':
            F.add(ring(nk + 0.006, 1.272, 0.0135, 2.6, 0.12), 0.007)
            F.add(ring(nk + 0.013, 1.254, 0.0135, 1.2, 0.12), 0.005)
        if self.collar == 'hood':
            for f, u, r in ((0.075, 1.235, 0.034), (0.105, 1.195, 0.036)):
                F.add(Path([(-0.085, f * 0.6, u + L), (0, f + 0.012, u - 0.012 + L), (0.085, f * 0.6, u + L)], (r * 0.7, r, r * 0.7)), 0.02)
            for sx in (1, -1):
                F.add(Path([(sx * 0.030, -0.088, 1.215 + L), (sx * 0.034, -0.120, 1.155 + L), (sx * 0.032, -0.126, 1.095 + L)], (0.0045, 0.0045, 0.0065)), 0.003)
        if self.collar in ('shirt', 'polo'):
            F.add(ring(nk + 0.008, 1.262, 0.0090, 2.4, 0.30), 0.006)
            for sx in (1, -1):               # the two wings
                a, b, c = np.array((sx * 0.010, -nk - 0.012, 1.238 + L)), np.array((sx * 0.066, -nk - 0.032, 1.180 + L)), np.array((sx * (nk + 0.022), -0.012, 1.262 + L))
                n = np.cross(b - a, c - a)
                n = n / np.linalg.norm(n)

                def flap(x, y, z, a=a, b=b, c=c, n=n):
                    q = [x - a[0], y - a[1], z - a[2]]
                    d = np.abs(q[0] * n[0] + q[1] * n[1] + q[2] * n[2]) - 0.0062
                    for p0, p1 in ((a, b), (b, c), (c, a)):
                        e = p1 - p0
                        m = np.cross(e, n)
                        m = m / np.linalg.norm(m)
                        if (np.array((a + b + c) / 3) - p0) @ m > 0:
                            m = -m
                        d = smax(d, (x - p0[0]) * m[0] + (y - p0[1]) * m[1] + (z - p0[2]) * m[2], 0.006)
                    return d
                P0 = np.stack([a, b, c])
                F.add(Fn(flap, P0.min(0) - 0.012, P0.max(0) + 0.012), 0.004)

    def open(self, z):
        """Half the width of the opening of his jacket at height ``z``"""
        z = z - self.leg
        return np.interp(z, [0.80, 0.95, 1.06, 1.20, 1.28], [0.050, 0.030, 0.040, 0.066, 0.070] if self.tie is None else [0.030, 0.006, 0.022, 0.062, 0.070])

    def jacket_field(self):
        F, L = self.box(0.74), self.leg
        self.torso(F, 0.014)
        self.sleeves(F, 0.44, 0.008)
        F.cut(Cone(tuple(self.WRI + self.DF * 0.022), tuple(self.WRI + self.DF * 0.10), 0.066, 0.085), 0.008, sym=True)
        self.folds(F, 1.4 if self.tie is None else 0.7)
        self.hem(F, 0.828 if self.tie is None else 0.795)
        nk = self.neck / 100
        F.cut(Cone((0, 0.010, 1.20 + L), (0, 0.004, 1.34 + L), nk + 0.010, nk + 0.026), 0.008)
        F.cut(Fn(lambda x, y, z: smax(np.abs(x) - self.open(z), y - 0.0, 0.01), (-0.10, F.lo[1], 0.74 + L), (0.10, 0.0, 1.32 + L)), 0.006)
        # hollow, so that the shirt is seen in the opening
        g, b = self.girth, self.belly
        F.cut(Ell((0, 0.014, 1.085 + L), (0.140 + 0.020 * g + self.shoulders * 0.6, 0.078 + 0.030 * g, 0.160)), 0.004)
        F.cut(Ell((0, 0.004 - 0.022 * b, 0.935 + L), (0.106 + 0.038 * g + 0.045 * b, 0.072 + 0.031 * g + 0.058 * b, 0.135)), 0.004)
        # collar and lapels: laid back along the opening
        Y = lambda x, z: self.chest_y(x, z, 0.020)
        for sx in (1, -1):
            zs = (0.985, 1.05, 1.115, 1.165)
            F.add(Path([(sx * (float(self.open(z + L)) + 0.012 + w), Y(float(self.open(z + L)) + 0.012 + w, z), z + L) for z, w in zip(zs, (0.000, 0.010, 0.022, 0.026))], (0.010, 0.018, 0.024, 0.013)), 0.006)
            F.add(Path([(sx * 0.105, -0.070, 1.185 + L), (sx * (nk + 0.026), -0.030, 1.245 + L), (sx * (nk + 0.012), 0.040, 1.275 + L), (0, nk + 0.030, 1.278 + L)], (0.016, 0.022, 0.022, 0.022)), 0.008)
        return F

    def chest_y(self, x, z, off=0.0):
        """The front of the trunk there"""
        g, b, z = self.girth, self.belly, z + 0.0
        a = (0.150 + 0.022 * g + self.shoulders * 0.7, 0.085 + 0.030 * g, 0.165)
        c = (0.108 + 0.040 * g + 0.045 * b, 0.074 + 0.032 * g + 0.058 * b, 0.125)
        y1 = 0.014 - a[1] * math.sqrt(max(0.0, 1 - (x / a[0])**2 - ((z - 1.085) / a[2])**2))
        y2 = 0.004 - 0.022 * b - c[1] * math.sqrt(max(0.0, 1 - (x / c[0])**2 - ((z - 0.945) / c[2])**2))
        return min(y1, y2) - off

    def hand_field(self):
        short = not self.jacket and self.sleeve != 'long'
        lo, hi = self.HAND.bounds(back=0.16, pad=0.10)
        if short:
            S = np.array(self.SHO)
            lo, hi = np.minimum(lo, S - 0.07), np.maximum(hi, S + 0.06)
        F = Field(lo, hi, 0.0042 if short else 0.0038, reach=0.03)
        W, D = self.WRI, self.DF
        if short:
            g = self.girth
            F.add(Path([tuple(self.SHO + self.DA * 0.01), tuple(self.SHO + self.DA * 0.12), tuple(self.ELB)], (0.036 + 0.007 * g, 0.041 + 0.008 * g, 0.034 + 0.005 * g)))
            F.add(Path([tuple(self.ELB), tuple(self.ELB + D * 0.07), tuple(W + D * 0.02)], (0.034 + 0.005 * g, 0.038 + 0.006 * g, 0.029 + 0.003 * g)), 0.02)
        F.add(Cone(tuple(W - D * 0.055), tuple(W + D * 0.03), 0.034, 0.035), 0.01)
        self.HAND.add_to(F)
        return F

    def pants_field(self):
        L, g, b = self.leg, self.girth, self.belly
        w, r = 0.090 + 0.036 * g + 0.030 * b, 0.066 + 0.013 * g
        F = Field((-w - 0.11, -0.21 - 0.03 * b, 0.075), (w + 0.11, 0.21, 0.95 + L), 0.0060, reach=0.04)
        F.add(Ell((0, 0.006 - 0.014 * b, 0.845 + L), (w, 0.072 + 0.028 * g + 0.030 * b, 0.105)))
        F.add(Ell((0.062, 0.045, 0.790 + L), (0.080, 0.078 + 0.006 * g, 0.085)), 0.02, sym=True)
        F.add(Path([(0.084, 0.010, 0.790 + L), (0.098, -0.008, 0.46 + L * 0.5), (0.110, 0.010, 0.20), (0.113, 0.010, 0.110)], (r + 0.012, r - 0.004, r - 0.010, r)), 0.018, sym=True)

        def folds(x, y, z):
            a = np.arctan2(y, np.abs(x) - 0.10)
            q = lambda c, s: np.exp(-((z - c) / s)**2)
            return 0.0044 * np.sin(z * 118 + 1.8 * np.sin(a) + np.cos(2 * a)) * (q(0.45 + L * 0.5, 0.07) + 0.9 * q(0.17, 0.05) + 0.6 * q(0.74 + L, 0.05))
        F.warp(folds, F.lo, F.lo + F.n * F.v)
        F.cut(Fn(lambda x, y, z: z - 0.098 + 0 * x, F.lo, (F.lo[0] + F.n[0] * F.v, F.lo[1] + F.n[1] * F.v, 0.098)), 0.006)
        F.cut(Cone((0.113, 0.010, 0.06), (0.113, 0.010, 0.145), r - 0.006, 0.040), 0.004, sym=True)
        return F

    def shoe_field(self):
        F = Field((0.0, -0.33, -0.008), (0.24, 0.16, 0.20), 0.0048, reach=0.03)
        F.add(Ell((0.125, -0.160, 0.060), (0.074, 0.130, 0.064)))
        F.add(Ell((0.116, 0.018, 0.062), (0.062, 0.096, 0.066)), 0.03)
        F.add(Cone((0.115, -0.010, 0.07), (0.113, 0.012, 0.145), 0.060, 0.052), 0.03)

        def sole(x, y, z):
            a, b = Ell((0.124, -0.158, 0), (0.081, 0.140, 1)).sd(x, y, 0 * z), Ell((0.116, 0.022, 0), (0.069, 0.103, 1)).sd(x, y, 0 * z)
            h = np.clip(0.5 + 0.5 * (b - a) / 0.05, 0, 1)
            return smax(b * (1 - h) + a * h - 0.05 * h * (1 - h), np.abs(z - 0.017) - 0.017, 0.006)
        F.cut(Fn(lambda x, y, z: z - 0.028 + 0 * x, (0.0, -0.33, -0.02), (0.24, 0.16, 0.028)), 0.0)
        F.add(Fn(sole, (0.0, -0.33, 0.0), (0.24, 0.16, 0.036)), 0.003)
        return F

    # ------------------------------------------------------------------ eyes, mouth

    def ball(self, name, r, keep=None):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=22, v_segments=14, radius=r)
        if keep:
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if not keep(v.co)], context='VERTS')
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob

    def eyeball(self):
        ob = self.ball('eye', self.eye_r / 100)
        ob.data.transform(Matrix.Translation(self.hd(self.eye[0], self.eye_f(), self.eye[1])) @ Matrix.Rotation(math.radians(90), 4, 'X'))
        return ob

    def eyelid(self):
        ob = self.ball('lid', self.eye_r / 100 + 0.0028, lambda c: c.z > -0.007)
        ob.data.transform(Matrix.Translation(self.hd(self.eye[0], self.eye_f(), self.eye[1])) @ Matrix.Rotation(math.radians(-50 + 80 * self.lid), 4, 'X'))
        return ob

    def tongue_field(self):
        hd, f = self.hd, min(self.lip[0], self.base[0]) - 10
        a, b = hd(-5, f + 8, self.mouth - 5), hd(5, f - 8, self.mouth + 2)
        F = Field(np.minimum(a, b), np.maximum(a, b), 0.0032, reach=0.02)
        return F.add(self.ell((0, f, self.mouth - 2.4), (3.4, 5.4, 1.3)))

    def teeth_field(self):
        hd, f = self.hd, min(self.lip[0], self.base[0]) - 3.4
        a, b = hd(-6, f + 3, self.mouth - 1), hd(6, f - 8, self.mouth + 4)
        F = Field(np.minimum(a, b), np.maximum(a, b), 0.0028, reach=0.02)
        return F.add(Path([hd(x, f - 0.12 * x * x, self.mouth + 0.9) for x in np.linspace(-3.4, 3.4, 7)], 0.0075))

    # ------------------------------------------------------------------ colours

    def paint_head(self, P, cr):
        x, f, u = self.local(P)
        ax, k = np.abs(x), cr(P)
        c = self.C(len(P), 'skin')
        spot = lambda cx, cu, rx, ru: edge(np.sqrt(((ax - cx) / rx)**2 + ((u - cu) / ru)**2) - 1, 0.06)
        t, b, ch = self.tip, self.base, self.chin
        c.lay('skin_lit', spot(7.0, b[1] + 1.6, 3.0, 1.6) * (f > 8) * 0.8)
        c.lay('skin_lit', edge(np.sqrt((x / 1.1)**2 + ((u - t[1] - 1.4) / 1.0)**2) - 1, 0.08) * (f > t[0] - 3))
        c.lay('skin_lit', edge(np.sqrt((x / 5.0)**2 + ((u - self.browp[1] - 5.5) / 1.8)**2) - 1, 0.06) * (f > 10) * 0.55)
        c.lay('skin_dark', edge(u - (ch[1] - 1.4) + 0.30 * np.maximum(ch[0] - 4 - f, 0) * (1 if self.jowl == 0 else 0.15), 0.12))
        if self.jowl:
            c.lay('line', edge(np.abs(np.hypot(x / 1.5, (u - ch[1] - 3.4)) - 5.0) - 0.16, 0.06) * (u < ch[1]) * (f > 6) * (ax < 6.5) * 0.8)
        # what is shaven, what grows
        if self.shave:
            c.lay('shave', edge((self.low_line(self.shave, x, f) - u) * 0.7, 0.10) * (np.hypot(ax - self.skull, (f + 0.6) * 0.8) > 2.4))
        if self.sideburn:
            fa, fb, ub = self.sideburn
            c.lay('shave', edge(np.maximum(np.abs(f - (fa + fb) / 2) - (fb - fa) / 2, ub - u), 0.10) * (ax > 7) * (u < 12))
        if self.stubble or self.goatee:
            beard = smoothstep(b[1] + 0.2, b[1] - 1.4, u + 0.02 * ax**2 - np.maximum(4.5 - f, 0) * 0.7) * (f > 0.5)
            if self.goatee:
                beard = edge(np.maximum(ax - 4.4, u - (self.mouth - 4.2)), 0.25) * (f > 5) * (u > ch[1] - 3.5)
            speck = 0.72 + 0.28 * np.sin(x * 9.1 + 3 * np.sin(u * 7.7)) * np.sin(u * 10.3 + 2 * np.sin(f * 8.9))
            c.lay('shave' if self.goatee else 'stub', beard * speck * (1.0 if self.goatee else self.stubble))
        c.lay('skin_dark', edge(np.sqrt((x / (2.6 * self.nose))**2 + ((u - b[1] + 0.1) / 0.8)**2) - 1, 0.08) * (f > b[0] - 5))
        c.lay('line', spot(1.45 * self.nose, min(b[1], t[1]) - 0.1, 0.62 * self.nose, 0.42) * (f > b[0] - 3))
        c.lay('line', edge(np.abs(np.hypot((ax - 1.9 * self.nose) / 1.0, (u - b[1] - 1.5) / 1.1) - 1.62 * self.nose) - 0.11, 0.05) * (f > b[0] - 5) * (ax > 2.1 * self.nose) * (u < b[1] + 2.6))
        # the hollow of the ear
        E, N, R = self.ear_frame()
        q = (np.stack([np.abs(P[:, 0]), P[:, 1], P[:, 2]], 1) - np.array(E)) @ np.array(R)
        r = np.sqrt((q[:, 1] / (0.030 * self.ear))**2 + (q[:, 2] / (0.043 * self.ear))**2)
        ear = (ax > self.skull - 1.4) & (q[:, 0] > -0.004)
        c.lay('skin', ear * edge(r - 1.02, 0.03))
        c.lay('skin_dark', ear * edge(r - 0.66, 0.04))
        c.lay('line', ear * edge(np.abs(r - 0.68) - 0.05, 0.02))
        # round the eyes
        ex, eu = self.eye
        R0 = self.eye_r
        e = np.sqrt(((ax - ex) / (R0 * 0.86))**2 + ((u - eu) / (R0 * 0.74))**2)
        c.lay('skin_dark', (f > 5) * edge(np.abs(e - 1.24) - 0.05, 0.03) * (u < eu) * 0.7)
        c.lay('line', (f > 5) * edge(e - 1.06, 0.03))
        # lips; when he grins, a row of teeth between them
        mw, g = self.mw, self.grin
        w = np.clip(1 - (ax / mw)**2, 0, 1)
        d = u - self.curve(x)
        F = f > min(self.lip[0], self.base[0]) - 7.5
        up, dn = 0.95 * self.lips * w + 0.55, g * w + 1.55 * self.lips * np.sqrt(w) + 0.15
        c.lay('lipc', F * edge(np.maximum(np.maximum(d - up, -d - dn), ax - mw), 0.08) * 0.85)
        if g:
            c.lay('tooth', F * edge(np.maximum(np.maximum(d - 0.1, -d - g * w), ax - mw * 0.96), 0.06))
            c.lay('line', F * edge(np.maximum(np.abs(d + g * w) - 0.13, ax - mw), 0.05))
        c.lay('mouth', F * edge(np.maximum(np.abs(d) - 0.24, ax - mw - 0.35), 0.06))
        c.lay('line', F * edge(np.hypot(ax - mw - 0.1, u - self.curve(mw)) - 0.34, 0.06))
        c.lay('mouth', edge(self.ell((0, min(self.lip[0], self.base[0]) - 10.4, self.mouth), (mw * 1.25 + 0.4, 8.0, 4.0)).sd(*P.T), 0.001))
        if self.grin or self.smile > 0.4:                      # the fold from the nose to the corner of the mouth
            n = np.stack([ax, u], 1)
            a, bb = np.array([2.7 * self.nose, b[1] + 1.4]), np.array([mw + 1.9, self.curve(mw) - 0.4])
            tt = np.clip(((n - a) @ (bb - a)) / ((bb - a) @ (bb - a)), 0, 1)
            dd = np.linalg.norm(n - a - tt[:, None] * (bb - a) - np.stack([np.sin(np.pi * tt) * 0.8, 0 * tt], 1), axis=1)
            c.lay('line', F * edge(dd - 0.13, 0.05) * 0.8)
        return c.a

    def paint_hair(self, h):
        dark, mid, line = h.get('colour', ('hair', 'hair_dark', 'hair_line'))

        def paint(P, cr):
            k = cr(P)
            x, f, u = self.local(P)
            c = self.C(len(P), dark)
            c.lay(mid, edge(0.0014 - k, 0.0004))
            c.lay(line, edge(0.0038 - k, 0.0005) * 0.85)
            c.lay(mid, edge(u - self.low_line(h['low'], x, f) - 1.0, 0.25) * 0.8 * (h.get('comb') != 'crop'))
            if h.get('long'):                      # single strands over the locks
                az = np.arctan2(x, f - 2.0) + 0.10 * np.sin(0.24 * u + 2 * np.sin(3 * np.arctan2(x, f)))
                c.lay(mid, edge(0.90 - np.abs(np.sin(17 * az)), 0.03) * 0.75)
            return c.a
        return paint

    def paint_top(self, P, cr):
        L, k = self.leg, cr(P)
        X = np.abs(P[:, 0])
        plain = self.jacket
        c = self.C(len(P), 'under_c' if plain else 'top_c')
        if plain and self.tie is None and self.under_k:
            c.lay('black', np.ones(len(P)) * self.under_k)
        if plain and self.knit:                         # a knitted sweater under the jacket: ribs, a rolled neck and hem
            zz = P[:, 2] - L
            c.lay('under_d', edge(np.abs(np.sin(P[:, 0] * 640)) - 0.16, 0.06) * 0.55)
            c.lay('under_d', edge(np.abs(np.sin(zz * 520)) - 0.10, 0.05) * 0.5 * (zz < self.HEM + 0.07) * (zz > self.HEM - 0.02))
            c.lay('under_d', edge(np.abs(np.hypot(P[:, 0], P[:, 1] - 0.012) - self.neck / 100 - 0.010) - 0.0125, 0.001) * (zz > 1.225 + 0.24 * (P[:, 1] - 0.01)) * 0.8)
        if not plain:
            Q = np.stack([X, P[:, 1], P[:, 2]], 1)
            t = self.arm_t(Q)
            if self.print:
                self.print(self, c, P, X, P[:, 2] - L, t)
            c.lay('top_d', edge(0.0008 - k, 0.0003))
            c.lay('top_l', edge(0.0026 - k, 0.0003))
            if self.sleeve == 'long':
                c.lay('top_l', (X > 0.22) * edge(np.abs(t - 0.405) - 0.0022, 0.0008))
            else:
                e = {'short': 0.15, 'none': 0.03}[self.sleeve]
                c.lay('top_l', (X > 0.18) * edge(np.abs(t - e + 0.012) - 0.0016, 0.0007))
        c.lay('top_l' if not plain else ('under_d' if self.knit else 'black'), edge(P[:, 2] - L - self.HEM - 0.004, 0.001) * (X < 0.22))
        z = P[:, 2] - L
        r = np.hypot(P[:, 0], P[:, 1] - 0.012)
        nk = self.neck / 100
        if self.collar in ('shirt', 'polo') and not plain:
            c.lay('collar', edge(np.maximum(nk + 0.001 - r, 1.236 + 0.30 * (P[:, 1] - 0.01) - z), 0.001) * (r < nk + 0.05))
            c.lay('top_l', edge(np.abs(P[:, 0] - 0.004) - 0.0013, 0.0006) * (P[:, 1] < 0) * (z < 1.225) * (z > (1.09 if self.collar == 'polo' else 0)))
            for i in range(2 if self.collar == 'polo' else 6):
                c.lay('white', edge(np.hypot(P[:, 0], z - 1.185 + 0.060 * i) - 0.0062, 0.0008) * (P[:, 1] < 0))
                c.lay('top_l', edge(np.abs(np.hypot(P[:, 0], z - 1.185 + 0.060 * i) - 0.0068) - 0.0012, 0.0006) * (P[:, 1] < 0))
        elif self.collar in ('crew', 'hood', 'turtle') and not plain:
            c.lay('collar', edge(np.abs(r - nk - 0.010) - 0.0125, 0.001) * (z > 1.225 + 0.24 * (P[:, 1] - 0.01)))
        if self.tie:
            c.lay('top_l', edge(np.maximum(np.abs(P[:, 0]) - 0.0235 - 0.05 * np.clip(1.20 - z, 0, 0.2), np.abs(z - 1.07) - 0.170), 0.0012) * (P[:, 1] < 0))
            c.lay('tie', edge(np.maximum(np.abs(P[:, 0]) - 0.020 - 0.05 * np.clip(1.20 - z, 0, 0.2), np.abs(z - 1.07) - 0.168), 0.0010) * (P[:, 1] < 0))
            c.lay('top_l', edge(np.abs(z - 1.196 + 0.4 * np.abs(P[:, 0])) - 0.0018, 0.0007) * (P[:, 1] < 0) * (X < 0.024))
        return c.a

    def paint_jacket(self, P, cr):
        L, k = self.leg, cr(P)
        X, z = np.abs(P[:, 0]), P[:, 2] - L
        t = self.arm_t(np.stack([X, P[:, 1], P[:, 2]], 1))
        c = self.C(len(P), 'top_c')
        c.lay('top_d', edge(0.0008 - k, 0.0003))
        c.lay('top_l', edge(0.0026 - k, 0.0003))
        o = self.open(P[:, 2])
        if self.tie is None:                           # leather: light runs over its folds, steel zips
            c.lay('steel_d', edge(0.0016 + k, 0.0004) * 0.55)
            c.lay('steel', edge(np.abs(X - o - 0.0045) - 0.0034, 0.0006) * (P[:, 1] < -0.04) * (z < 1.10) * (np.sin(P[:, 2] * 900) > -0.2))
            for sx in (1, -1):
                d = np.abs((P[:, 0] * sx - 0.105) * 0.55 + (z - 0.955) * 0.83) - 0.0030
                c.lay('steel', edge(np.maximum(d, np.abs((P[:, 0] * sx - 0.105) * 0.83 - (z - 0.955) * 0.55) - 0.034), 0.0006) * (P[:, 1] < 0))
            c.lay('steel', (X > 0.22) * edge(np.abs(t - 0.372) - 0.0024, 0.0008) * (P[:, 1] > 0.01))
        else:
            for i in range(2):
                c.lay('top_l', edge(np.hypot(P[:, 0] - 0.018, z - 0.96 + 0.075 * i) - 0.0075, 0.0008) * (P[:, 1] < 0))
            c.lay('white', edge(np.maximum(np.abs(P[:, 0] - 0.098) - 0.020, np.abs(z - 1.105 - 0.4 * (np.abs(P[:, 0] - 0.098) < 0.009) * 0.02) - 0.008), 0.0008) * (P[:, 1] < 0))
        c.lay('top_l', (X > 0.22) * edge(np.abs(t - 0.418) - 0.0020, 0.0008))
        return c.a

    def paint_hand(self, P, cr):
        k = cr(P)
        c = self.C(len(P), 'skin')
        c.lay('skin_dark', edge(0.0007 - k, 0.0002))
        c.lay('line', edge(0.0019 - k, 0.0002))
        if self.NAME == 'Sigurd':                    # a leather strap with studs
            t = (P - np.array(self.WRI)) @ np.array(self.DF)
            c.lay('black', edge(np.abs(t + 0.004) - 0.013, 0.0007))
        return c.a

    def paint_pants(self, P, cr):
        k, L = cr(P), self.leg
        x, y, z = P.T
        ax, zz = np.abs(x), z - L
        c = self.C(len(P), 'jeans')
        c.lay('jeans_d', edge(0.0007 - k, 0.0003))
        c.lay('jeans_l', edge(0.0024 - k, 0.0003))
        c.lay('jeans_l', edge(np.abs(z - 0.135 - 0.02 * np.sin(5 * y)) - 0.0018, 0.0007))
        c.lay('jeans_l', (zz > 0.75) * (y < 0) * edge(np.abs(ax - 0.004) - 0.0014, 0.0006))
        c.lay('jeans_l', (y < 0.02) * edge(np.abs(np.hypot(ax - 0.160, zz - 0.885) - 0.085) - 0.0016, 0.0006) * (zz > 0.78))
        c.lay('jeans_l', edge(np.abs(y - 0.010) - 0.0013, 0.0006) * (ax > 0.13) * (zz < 0.80) * 0.8)
        c.lay('belt', edge(np.abs(zz - 0.868) - 0.018, 0.001))
        c.lay('steel', edge(np.maximum(np.abs(ax - 0.0) - 0.024, np.abs(zz - 0.868) - 0.019), 0.001) * (y < 0))
        c.lay('belt', edge(np.maximum(np.abs(ax - 0.0) - 0.014, np.abs(zz - 0.868) - 0.010), 0.001) * (y < 0))
        return c.lay('black', edge(np.hypot(ax - 0.113, y - 0.010) - 0.062, 0.001) * (z < 0.118)).a

    def paint_shoe(self, P, cr):
        x, y, z = P.T
        c = self.C(len(P), 'shoe')
        c.lay('shoe_d', edge(0.0012 - cr(P), 0.0004) * (z > 0.036))
        c.lay('shoe_l', (z > 0.036) * edge(np.abs(y + 0.170 - 5.5 * (x - 0.124)**2) - 0.0022, 0.0007))
        for i in range(4):
            yy = -0.135 + 0.026 * i
            c.lay('shoe_l', (z > 0.080) * edge(np.maximum(np.abs(y - yy - 0.12 * np.abs(x - 0.120)) - 0.0030, np.abs(x - 0.120) - 0.030), 0.0006))
        c.lay('sole', edge(z - 0.0315))
        return c.lay('shoe_l', edge(np.abs(z - 0.0325) - 0.0016, 0.0005)).a

    def paint_eye(self, P, cr):
        d = P - np.array(self.hd(self.eye[0], self.eye_f(), self.eye[1]))
        a = np.degrees(np.arccos(np.clip(-d[:, 1] / np.linalg.norm(d, axis=1), -1, 1)))
        c = self.C(len(P), 'white').lay('black', edge(a - 31, 0.9)).lay('iris', edge(a - 27, 0.9)).lay('black', edge(a - 15, 0.9))
        h = np.hypot(np.degrees(np.arctan2(d[:, 0], -d[:, 1])) + 9, np.degrees(np.arctan2(d[:, 2], -d[:, 1])) - 10)
        return c.lay('white', edge(h - 5.5, 0.6) * (d[:, 1] < 0)).a

    def flat(self, name):
        return lambda P, cr: self.C(len(P), name).a

    # ------------------------------------------------------------------ weights

    def w_head(self, P):
        x, f, u = self.local(P)
        ax, mw = np.abs(x), self.mw
        hf, hu = 3.0, self.mouth + 4.5
        lf = min(self.lip[0], self.base[0])
        d = np.array([lf - hf, self.mouth - hu])
        d /= np.linalg.norm(d)
        s = (f - hf) * -d[1] + (u - hu) * d[0] - self.smile * np.minimum(ax / mw, 1.2)**2          # over (+) or under the line of the lips
        along = (f - hf) * d[0] + (u - hu) * d[1]
        out = np.maximum(np.maximum(ax - mw * 1.06, 0) * 1.3, np.maximum(lf - hf - 6.0 - along, 0) * 0.9)
        out = np.where(self.ell((0, lf - 10.4, self.mouth), (mw * 1.25 + 0.4, 8.2, 4.2)).sd(*P.T) < 0, 0.0, out)
        b = 0.20 + out
        jaw = (1 - smoothstep(-b, b * 0.6, s)) * smoothstep(-2, 6, along)
        jaw *= 1 - 0.42 * np.clip(ax / mw, 0, 1)**3 * smoothstep(-5.0, -0.4, s) * (along > 5)
        jaw *= 1 - smoothstep(self.jaw - 1.5, self.jaw + 2.5, ax)
        z, L = P[:, 2], self.leg
        chin = 1.475 + L + self.chin[1] / 100
        neck = 1 - smoothstep(chin - 0.045, chin + 0.03, z + 0.45 * np.maximum(np.hypot(P[:, 0], P[:, 1]) - self.neck / 100, 0))
        low = 1 - smoothstep(1.215 + L, 1.255 + L, z)
        neck, jaw = neck * (1 - low), jaw * (1 - neck) * (1 - low)
        return {'head': np.clip(1 - jaw - neck - low, 0, 1), 'jaw': jaw, 'neck': neck, 'chest': low}

    def w_hair(self, P):
        """What hangs below the neck goes with the shoulders a little"""
        z = P[:, 2] - self.leg
        low = (1 - smoothstep(1.20, 1.34, z)) * 0.55
        return {'head': 1 - low, 'chest': low}

    def w_top(self, P):
        z = P[:, 2] - self.leg
        hips = (1 - smoothstep(0.85, 0.97, z)) * 0.8
        chest = smoothstep(1.00, 1.12, z)
        out = {'hips': hips, 'spine': (1 - hips) * (1 - chest), 'chest': (1 - hips) * chest}
        S, D = np.array(self.SHO), np.array(self.DA)
        for sd in 'LR':
            Q = np.stack([(1 if sd == 'L' else -1) * P[:, 0], P[:, 1], P[:, 2]], 1)
            t = (Q - S) @ D
            r = Path([tuple(self.SHO), tuple(self.ELB), tuple(self.WRI + self.DF * 0.03)], 0.0).sd(*Q.T)
            on = smoothstep(-0.050, 0.045, t) * (Q[:, 0] > 0) * (1 - smoothstep(0.075, 0.105, r))
            cl = smoothstep(0.04, 0.14, Q[:, 0]) * smoothstep(1.11, 1.20, z) * (1 - on) * 0.6
            f = smoothstep(UP_ARM - 0.045, UP_ARM + 0.045, self.arm_t(Q))
            for k in ('hips', 'spine', 'chest'):
                out[k] = out[k] * (1 - on) * (1 - cl)
            out[f'clavicle.{sd}'], out[f'upperarm.{sd}'], out[f'forearm.{sd}'] = cl, on * (1 - f), on * f
        return out

    def w_hand(self, P):
        w = self.HAND.weights(P)
        up = 1 - smoothstep(UP_ARM - 0.045, UP_ARM + 0.045, self.arm_t(P))
        f = w['forearm.L']
        w['upperarm.L'], w['forearm.L'] = f * up, f * (1 - up)
        return w

    def w_pants(self, P):
        x, y, z = P.T
        z = z - self.leg
        out = {'hips': np.zeros(len(P))}
        for sd in 'LR':
            X = x if sd == 'L' else -x
            m = smoothstep(-0.018, 0.018, X)
            th = 1 - smoothstep(0.73, 0.855, z + 0.35 * np.maximum(0.07 - X, 0))
            kn = 1 - smoothstep(0.40, 0.49, z + self.leg * 0.5)
            out['hips'] = out['hips'] + m * (1 - th)
            out[f'thigh.{sd}'], out[f'shin.{sd}'] = m * th * (1 - kn), m * th * kn
        return out

    def w_shoe(self, P):
        toe = 1 - smoothstep(-0.155, -0.085, P[:, 1])
        return {'foot.L': 1 - toe, 'toe.L': toe}

    # ------------------------------------------------------------------ all of it

    def specs(self):
        b = 'body'
        out = [('head', self.head(), 6400, 1.5, self.paint_head, self.w_head, b, False)]
        for i, h in enumerate(self.hairs):
            out.append((f'hair{i}', self.hair_field(h), h.get('tris', 4600), 0.95, self.paint_hair(h), self.w_hair if h.get('long') else one('head'), b, False))
        if self.rings:
            out += team_things.rings(self)
        if self.beard:
            out.append(('beard', self.beard_field(), 2400, 0.9, self.paint_beard, one('jaw'), b, False))
        out += [
            ('top', self.shirt_field(), 1500 if self.jacket else 4600, 1.0, self.paint_top, self.w_top, b, False),
            ('hand', self.hand_field(), 2900, 1.0, self.paint_hand, self.w_hand, b, True),
            ('pants', self.pants_field(), 3200, 0.8, self.paint_pants, self.w_pants, b, False),
            ('shoe', self.shoe_field(), 1200, 0.9, self.paint_shoe, self.w_shoe, b, True),
            ('brow', self.brow_field(), 200, 0.8, self.flat('brow'), one('brow.L'), b, True),
            ('lid', self.eyelid, 0, 0.6, self.flat('skin'), one('lid.L'), 'mouth', True),
            ('eye', self.eyeball, 0, 1.5, self.paint_eye, one('eye.L'), 'mouth', True),
            ('tongue', self.tongue_field(), 200, 0.6, self.flat('tongue'), one('jaw'), 'mouth', False),
            ('teeth', self.teeth_field(), 260, 0.7, self.flat('tooth'), one('head'), 'mouth', False),
        ]
        if self.jacket:
            out.insert(3, ('jacket', self.jacket_field(), 5200, 1.0, self.paint_jacket, self.w_top, b, False))
        if self.chains:
            out += team_things.chains(self)
        out += team_things.thing(self)
        return out

    def build_mesh(self, s, ar, size=None, log=print):
        self._head = None
        return assemble(self.NAME, ar, self.specs(), size or self.size, symmetric=('head', 'pants'), log=log)

    def anims(self, s):
        from . import team_moves
        return team_moves.anims(self, s)

