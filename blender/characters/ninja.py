"""The ninja, made anew from the pictures of 1996 (raw/pictures aSEQ1, 7, 9, 11, 12, 14, 16, 22_NINJA, gSEQ7, 18, 20).

Measured on aSEQ9_NINJA (255 rows from sole to crown) and gSEQ7_NINJA:

- shoulders half as wide as he is tall, a waist of two fifths of that, legs longer than half of him, thin as stilts, bare
  feet in the suit;
- a small long skull low between the shoulders, a black mask, two slanted red eyes;
- a loose loop of red cloth round the neck, high at the nape and low on the chest: when he ducks, it rings his face;
- a red sash knotted behind his left hip; scarf and sash end in two tails each, always flying;
- hands as big as his head, wound in bandages to the middle of the forearm;
- a sword as long as himself, the hilt over his right shoulder, the sheath's end at his left knee.
"""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from core3d.dynamics import Chain
from core3d.people import FIST, Hand, Paint, assemble, clean, edge, grip, ink, one, stroke
from core3d.rig import Skeleton, V
from core3d.sculpt import Box, Cone, Ell, Field, Fn, Path, lowpoly, smax, smoothstep

NAME = 'Ninja'
TITLE = 'The ninja'
DESCRIPTION = 'Watches over the city of 2035, and has a sword as long as himself.'
FPS = 60
SIZE = 3072

# ---------------------------------------------------------------------------
# Skeleton
# ---------------------------------------------------------------------------
HEAD0 = np.array([0.0, -0.075, 1.955])
SHO = V(0.325, 0.020, 1.695)
UP_ARM, FORE = 0.335, 0.325
DOWN = math.radians(50)
D_ARM = V(math.cos(DOWN), 0.0, -math.sin(DOWN)).normalized()
ELB = SHO + D_ARM * UP_ARM
D_FO = (D_ARM + V(0, -0.20, 0)).normalized()
WRI = ELB + D_FO * FORE
HAND = Hand(WRI, D_FO, k=0.88, fat=1.10)
HIP, KNEE, ANK = V(0.095, 0.012, 1.100), V(0.108, -0.012, 0.575), V(0.118, 0.028, 0.095)
NAPE = V(0.0, 0.128, 1.985)
KNOT = V(0.118, 0.108, 1.268)
WRAP = 0.215                                                     # how far up the forearm the bandage goes


def hd(x, f, u):
    return (HEAD0[0] + x, HEAD0[1] - f, HEAD0[2] + u)


def tail_points(p, d, n, l, sag=0.0):
    pts = [V(p)]
    d = V(d).normalized()
    for i in range(n):
        d = (d + V(0, 0, -sag)).normalized()
        pts.append(pts[-1] + d * l)
    return pts


TAILS = {
    'scarfa': tail_points(NAPE + V(0.025, 0.020, 0.005), (0.16, 1, 0.12), 4, 0.215, 0.05),
    'scarfb': tail_points(NAPE + V(-0.020, 0.020, -0.018), (-0.10, 1, -0.10), 4, 0.165, 0.08),
    'sasha': tail_points(KNOT + V(0.015, 0.022, 0.0), (0.24, 1, -0.10), 4, 0.180, 0.09),
    'sashb': tail_points(KNOT + V(0.000, 0.022, -0.020), (0.10, 1, -0.35), 4, 0.135, 0.12),
}
CHAINS = [
    Chain([f'scarfa{i}' for i in range(1, 5)], stiffness=[70, 55, 45, 40], damping=6.5, gravity=2.5, max_angle=0.85, collide=False),
    Chain([f'scarfb{i}' for i in range(1, 5)], stiffness=[75, 60, 50, 45], damping=6.5, gravity=5.0, max_angle=0.80, collide=False, delay=0.13),
    Chain([f'sasha{i}' for i in range(1, 5)], stiffness=[75, 60, 50, 45], damping=6.5, gravity=5.0, max_angle=0.80, collide=False, delay=0.07),
    Chain([f'sashb{i}' for i in range(1, 5)], stiffness=[80, 65, 55, 50], damping=6.5, gravity=7.0, max_angle=0.75, collide=False, delay=0.20),
]


def skeleton():
    s = Skeleton()
    s.add('root', (0, 0, 0), (0, 0, 0.12))
    s.bones['root'].deform = False
    s.add('hips', (0, 0.015, 1.130), (0, 0.012, 1.260), 'root')
    s.add('spine', (0, 0.012, 1.260), (0, 0.018, 1.430), 'hips')
    s.add('chest', (0, 0.018, 1.430), (0, 0.005, 1.800), 'spine')
    s.add('neck', (0, 0.005, 1.800), (0, -0.035, 1.890), 'chest')
    s.add('head', (0, -0.035, 1.890), (0, -0.060, 2.095), 'neck')
    s.add('clavicle.L', (0.045, 0.010, 1.745), SHO, 'chest')
    s.add('upperarm.L', SHO, ELB, 'clavicle.L')
    s.add('forearm.L', ELB, WRI, 'upperarm.L')
    s.add('hand.L', WRI, HAND.pt(0.17), 'forearm.L')
    HAND.bones(s)
    s.add('thigh.L', HIP, KNEE, 'hips')
    s.add('shin.L', KNEE, ANK, 'thigh.L')
    s.add('foot.L', ANK, (0.128, -0.120, 0.035), 'shin.L')
    s.add('toe.L', (0.128, -0.120, 0.035), (0.134, -0.225, 0.028), 'foot.L')
    for n, pts in TAILS.items():
        par = 'chest' if n.startswith('scarf') else 'hips'
        for i in range(4):
            s.add(f'{n}{i + 1}', pts[i], pts[i + 1], par)
            par = f'{n}{i + 1}'
    mx = lambda v: V(-v.x, v.y, v.z)
    g, u, v = mx(HAND.pt(0.165, 0.0, 0.082)), mx(HAND.t), mx(HAND.d)
    s.add('prop.R', g, g + u * 0.12, 'hand.R')
    s.prop_frame = (u, (v - u * v.dot(u)).normalized())
    s.params = dict(hip_h=HIP.z, ankle_h=ANK.z, upper_arm=UP_ARM, forearm=FORE, belly=0.06)
    return s


# ---------------------------------------------------------------------------
# Shapes
# ---------------------------------------------------------------------------

def frame(y, hint=(0, -1, 0)):
    """Axes with the first along ``y`` and the second towards ``hint``."""
    y = V(y).normalized()
    h = V(hint)
    h = (h - y * h.dot(y)).normalized()
    return Matrix((y, h, y.cross(h))).transposed()


ARM_M, FORE_M = frame(D_ARM), frame(D_FO)


def body_field():
    F = Field((-0.78, -0.31, -0.01), (0.78, 0.29, 1.93), 0.0058, reach=0.05)
    S = dict(sym=True)
    # the trunk: a wedge standing on its point
    F.add(Ell((0, 0.030, 1.600), (0.250, 0.160, 0.185)))
    F.add(Cone((0, 0.020, 1.430), (0, 0.018, 1.200), 0.150, 0.128), 0.07)
    F.add(Path([(0.215, 0.040, 1.640), (0.170, 0.040, 1.480), (0.095, 0.026, 1.290)], (0.112, 0.105, 0.078)), 0.05, **S)       # lats
    F.add(Box((0.136, -0.078, 1.640), (0.128, 0.062, 0.086), 0.060, Matrix.Rotation(math.radians(12), 3, 'Y')), 0.034, **S)       # pecs
    F.add(Ell((0.115, 0.135, 1.660), (0.120, 0.075, 0.130)), 0.030, **S)                                                 # shoulder blades
    F.add(Path([(0.030, 0.045, 1.865), (0.110, 0.045, 1.815), (0.215, 0.030, 1.770), (0.300, 0.020, 1.755)], (0.058, 0.082, 0.082, 0.070)), 0.040, **S)
    F.add(Cone((0, 0.020, 1.78), (0, -0.030, 1.90), 0.080, 0.066), 0.045)
    for z, w in ((1.455, 0.052), (1.388, 0.048)):
        F.add(Ell((0.042, -0.108, z), (w, 0.022, 0.033)), 0.020, **S)
    F.add(Ell((0.120, -0.040, 1.390), (0.040, 0.064, 0.105)), 0.040, **S)                                             # flanks
    F.cut(Path([(0, 0.215, 1.72), (0, 0.185, 1.55), (0, 0.142, 1.38), (0, 0.140, 1.25)], (0.018, 0.024, 0.018, 0.012)), 0.040)
    # hips and seat
    F.add(Ell((0, 0.018, 1.150), (0.148, 0.115, 0.110)), 0.040)
    F.add(Ell((0.068, 0.072, 1.095), (0.086, 0.082, 0.098)), 0.025, **S)
    F.add(Ell((0, -0.060, 1.060), (0.046, 0.050, 0.062)), 0.030)
    # arms: a ball of a shoulder, the biceps and the triceps, the swell under the elbow
    F.add(Ell(tuple(SHO + D_ARM * 0.030 + V(0.012, 0, 0.016)), (0.172, 0.135, 0.138), ARM_M), 0.022, **S)
    F.add(Path([tuple(SHO + D_ARM * 0.10), tuple(ELB)], (0.090, 0.066)), 0.020, **S)
    F.add(Ell(tuple(SHO + D_ARM * 0.205 + V(0, -0.034, 0.010)), (0.105, 0.066, 0.076), ARM_M), 0.014, **S)
    F.add(Ell(tuple(SHO + D_ARM * 0.190 + V(-0.006, 0.040, -0.014)), (0.120, 0.064, 0.078), ARM_M), 0.014, **S)
    F.add(Ell(tuple(ELB + D_FO * 0.075), (0.115, 0.076, 0.082), FORE_M), 0.022, **S)
    F.add(Path([tuple(ELB), tuple(ELB + D_FO * 0.15), tuple(WRI)], (0.064, 0.066, 0.046)), 0.015, **S)
    # legs: long and thin, the calf the only thing on the shin
    F.add(Path([tuple(HIP + V(-0.008, 0, 0.02)), (0.100, -0.006, 0.90), (0.106, -0.010, 0.70), tuple(KNEE), (0.112, 0.012, 0.42), (0.117, 0.026, 0.22), tuple(ANK)],
               (0.108, 0.094, 0.071, 0.057, 0.050, 0.041, 0.040)), 0.030, **S)
    F.add(Ell((0.110, -0.046, 0.86), (0.074, 0.060, 0.205)), 0.022, **S)                                               # front of the thigh
    F.add(Ell((0.098, 0.048, 0.88), (0.068, 0.056, 0.180)), 0.022, **S)
    F.add(Ell((0.109, -0.050, 0.578), (0.038, 0.028, 0.044)), 0.014, **S)                                             # knee
    F.add(Ell((0.132, 0.046, 0.425), (0.048, 0.052, 0.108)), 0.018, **S)                                                 # calf, two heads
    F.add(Ell((0.092, 0.048, 0.405), (0.044, 0.050, 0.100)), 0.018, **S)
    # feet: bare in the suit, a big toe that stands off
    F.add(Ell((0.118, 0.052, 0.045), (0.040, 0.052, 0.046)), 0.030, **S)
    F.add(Path([(0.118, 0.018, 0.080), (0.122, -0.060, 0.058), (0.128, -0.130, 0.036)], (0.040, 0.041, 0.033)), 0.026, **S)
    F.add(Ell((0.130, -0.135, 0.028), (0.056, 0.060, 0.030)), 0.018, **S)
    F.add(Path([(0.098, -0.150, 0.028), (0.093, -0.225, 0.026)], (0.026, 0.025)), 0.010, **S)
    for x, y, r in ((0.128, -0.216, 0.0185), (0.151, -0.203, 0.017), (0.171, -0.186, 0.0155), (0.186, -0.166, 0.014)):
        F.add(Path([(x - 0.004, -0.140, 0.026), (x, y, 0.0200)], (0.019, r)), 0.007, **S)
    F.cut(Fn(lambda x, y, z: z - 0.004 + 0 * x, F.lo, (0.78, 0.29, 0.004)), 0.006)
    return F


def head_field():
    F = Field((-0.13, -0.24, 1.78), (0.13, 0.10, 2.12), 0.0030, reach=0.03)
    F.add(Ell(hd(0, -0.018, 0.036), (0.090, 0.113, 0.104)))
    F.add(Ell(hd(0, 0.020, -0.045), (0.069, 0.082, 0.086)), 0.045)
    F.add(Ell(hd(0, 0.066, -0.106), (0.034, 0.032, 0.028)), 0.030)                                                       # chin
    F.add(Ell(hd(0.050, 0.066, -0.032), (0.024, 0.026, 0.017)), 0.016, sym=True)                                           # cheekbones
    F.add(Path([hd(0, 0.104, 0.013), hd(0.034, 0.097, 0.024), hd(0.066, 0.068, 0.044)], (0.011, 0.012, 0.007)), 0.014, sym=True)   # a scowl
    F.add(Cone(hd(0, 0.100, 0.004), hd(0, 0.116, -0.036), 0.007, 0.0125), 0.012)
    F.cut(Ell(hd(0.034, 0.115, -0.006), (0.024, 0.019, 0.013), EYE_R), 0.008, sym=True)
    F.cut(Path([hd(-0.020, 0.106, -0.074), hd(0, 0.112, -0.071), hd(0.020, 0.106, -0.074)], 0.0038), 0.006)
    F.add(Cone((0, -0.010, 1.79), (0, -0.045, 1.90), 0.066, 0.060), 0.020)
    return F


EYE_R = Matrix.Rotation(math.radians(-17), 3, 'Y')                # the outer corners up


def eye_field():
    F = Field(hd(0.004, 0.13, -0.035), hd(0.070, 0.05, 0.030), 0.0014, reach=0.01)
    F.add(Ell(hd(0.034, 0.088, -0.005), (0.0190, 0.0130, 0.0066), EYE_R))
    return F


def loop(a, k=1.0, up=0.0):
    """The scarf round the neck: a is 0 on the chest and pi at the nape."""
    return np.array([0.152 * k * math.sin(a), -0.060 - 0.168 * k * math.cos(a), 1.846 - 0.116 * math.cos(a) + 0.018 * math.cos(2 * a) + up])


def scarf_field():
    F = Field((-0.27, -0.33, 1.56), (0.27, 0.24, 2.09), 0.0050, reach=0.04)
    ring = lambda k, up, r, wob: Path([tuple(loop(a, k * (1 + 0.04 * math.sin(3 * a + wob)), up)) for a in np.linspace(0, 2 * math.pi, 33)],
                                      tuple(r * (1 + 0.16 * math.sin(2 * a + wob) + 0.12 * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 33)))
    F.add(ring(1.00, 0.0, 0.046, 0.4))
    F.add(ring(0.84, 0.036, 0.034, 2.0), 0.006)
    F.add(ring(1.10, -0.040, 0.034, 3.6), 0.008)
    F.add(Ell((0, -0.225, 1.712), (0.085, 0.036, 0.046)), 0.030)                                                       # it sags on the chest

    def folds(x, y, z):
        a = np.arctan2(x, -(y + 0.06))
        r = np.hypot(x, y + 0.06)
        return 0.0050 * np.sin(5 * a + 70 * (z + 0.65 * r) + 1.6 * np.sin(2 * a)) + 0.0 * z
    F.warp(folds, F.lo, F.lo + F.n * F.v)
    F.add(Ell(tuple(NAPE + V(0, 0.010, 0)), (0.040, 0.034, 0.034)), 0.010)
    F.cut(Cone(tuple(NAPE + V(0.055, 0.012, 0.03)), tuple(NAPE + V(-0.055, 0.018, -0.03)), 0.0045), 0.010)
    return F


def sash_field():
    F = Field((-0.22, -0.20, 1.17), (0.22, 0.21, 1.37), 0.0046, reach=0.03)
    for zc, h, tilt, o in ((1.292, 0.027, 0.10, 0.000), (1.247, 0.030, -0.08, 0.004)):
        def band(x, y, z, zc=zc, h=h, tilt=tilt, o=o):
            r = Ell((0, 0.016, 0), (0.164 + o, 0.144 + o, 1)).sd(x, y, 0 * z)
            return smax(r, np.abs(z - zc - tilt * x - 0.005 * np.sin(4 * np.arctan2(y, x))) - h, 0.012)
        F.add(Fn(band, F.lo, F.lo + F.n * F.v), 0.004)
    F.add(Ell(tuple(KNOT + V(0.010, 0.014, 0)), (0.038, 0.036, 0.040)), 0.012)
    F.cut(Path([tuple(KNOT + V(0.045, 0.035, 0.030)), tuple(KNOT + V(0.02, 0.055, -0.035))], 0.004), 0.008)
    return F


def hand_field():
    lo, hi = HAND.bounds(back=0.31, pad=0.10)
    F = Field(lo, hi, 0.0046, reach=0.04)
    F.add(Path([tuple(WRI - D_FO * WRAP), tuple(WRI - D_FO * 0.10), tuple(WRI + D_FO * 0.03)], (0.080, 0.071, 0.059)))
    F.cut(Cone(tuple(WRI - D_FO * (WRAP + 0.09)), tuple(WRI - D_FO * (WRAP + 0.082)), 0.090, 0.090), 0.008)                        # the bandage's end
    HAND.add_to(F)
    return F


def ribbon(name, w0, w1, twist, slant):
    """A strip of cloth along a chain: narrow at the knot, broad, cut off at a slant; it turns as it goes."""
    P = [np.array(p) for p in TAILS[name]]

    def make():
        n, m, th = 28, 4, 0.0045
        bm = bmesh.new()
        L = np.cumsum([0] + [np.linalg.norm(P[i + 1] - P[i]) for i in range(len(P) - 1)])
        rows = []
        for i in range(n + 1):
            q = i / n
            row = []
            for side in (1, -1):
                line = []
                for j in range(m + 1):
                    v = j / m * 2 - 1
                    qq = q * (1 + slant * v * 0.16 * q) if q > 0 else 0.0
                    l = min(qq, 1.12) * L[-1]
                    k = min(np.searchsorted(L, l, 'right') - 1, len(P) - 2)
                    d = (P[k + 1] - P[k]) / (L[k + 1] - L[k])
                    c = P[k] + d * (l - L[k])
                    d2 = d if k == 0 else d
                    a = math.radians(twist[0] + (twist[1] - twist[0]) * q)
                    sx = np.cross(d2, (0, 0, 1.0))
                    sx /= np.linalg.norm(sx)
                    up = np.cross(sx, d2)
                    wv, nv = sx * math.cos(a) + up * math.sin(a), up * math.cos(a) - sx * math.sin(a)
                    w = (w0 + (w1 - w0) * smoothstep(0, 0.45, q)) * (1 - 0.35 * smoothstep(0.9, 1.0, q) * (v * slant > 0))
                    bow = 0.10 * w * (v * v - 0.3) + 0.020 * math.sin(q * 9 + slant) * q
                    t = th * (1 - 0.75 * abs(v)**4) * (1 - 0.6 * smoothstep(0.93, 1, q))
                    line.append(bm.verts.new(c + wv * v * w / 2 + nv * (bow + side * t)))
                row.append(line)
            rows.append(row)
        for i in range(n):
            for s in (0, 1):
                for j in range(m):
                    q = [rows[i][s][j], rows[i][s][j + 1], rows[i + 1][s][j + 1], rows[i + 1][s][j]]
                    bm.faces.new(q if s else q[::-1])
            for j in (0, m):
                q = [rows[i][0][j], rows[i][1][j], rows[i + 1][1][j], rows[i + 1][0][j]]
                bm.faces.new(q if j else q[::-1])
        for i in (0, n):
            for j in range(m):
                q = [rows[i][0][j], rows[i][0][j + 1], rows[i][1][j + 1], rows[i][1][j]]
                bm.faces.new(q)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return to_object(bm, name)
    return make


def to_object(bm, name):
    me = bpy.data.meshes.new(name)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


# ---------------------------------------------------------------------------
# The sword, along +x from the guard; y the side of the edge
# ---------------------------------------------------------------------------
HILT, STEEL, SHEATH = 0.46, 1.42, 1.50


class Place:
    """Where a sword is: on the back, or in the right hand."""

    def __init__(self, o, u, v):
        u = V(u).normalized()
        v = V(v)
        v = (v - u * v.dot(u)).normalized()
        self.o, self.R = np.array(o), np.array([u, v, u.cross(v)])

    def out(self, p):
        return self.o + np.asarray(p, float) @ self.R

    def inn(self, P):
        return (P - self.o) @ self.R.T


A_BACK, B_BACK = V(-0.415, 0.262, 2.470), V(0.520, 0.262, 0.640)


def places():
    s = skeleton()
    u, v = s.prop_frame
    d = (B_BACK - A_BACK).normalized()
    return Place(A_BACK + d * HILT, d, (0.9, 0, 0.45)), Place(s.head('prop.R') + u * 0.150, u, v)


def loft(name, pl, rings, n=14, lobe=0.0):
    """Ellipses (x, ry, rz[, y]) joined into a closed shape."""
    def make():
        bm = bmesh.new()
        rows = []
        for r in rings:
            x, ry, rz, y = (*r, 0.0)[:4]
            rows.append([bm.verts.new(pl.out((x, y + ry * math.cos(a) * (1 + lobe * math.cos(4 * a)), rz * math.sin(a) * (1 + lobe * math.cos(4 * a)))))
                         for a in np.linspace(0, 2 * math.pi, n, endpoint=False)])
        for a, b in zip(rows, rows[1:]):
            for i in range(n):
                bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
        bm.faces.new(rows[0][::-1])
        bm.faces.new(rows[-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return to_object(bm, name)
    return make


def sword_specs():
    back, held = places()
    out = []
    for tag, pl, part, bone in (('b', back, 'sword', 'chest'), ('h', held, 'blade', 'prop.R')):
        out.append((f'grip_{tag}', loft('grip', pl, [(x, 0.0245, 0.0195) for x in np.linspace(-HILT + 0.03, -0.005, 9)]), 0, 1.3, paint_grip(pl), one(bone), 'body', False, part))
        out.append((f'pommel_{tag}', loft('pommel', pl, [(-HILT, 0.020, 0.016), (-HILT + 0.006, 0.030, 0.025), (-HILT + 0.036, 0.031, 0.026), (-HILT + 0.042, 0.024, 0.020)]), 0, 0.8,
                    flat('gold'), one(bone), 'body', False, part))
        out.append((f'guard_{tag}', loft('guard', pl, [(-0.010, 0.086, 0.056), (-0.007, 0.092, 0.060), (0.007, 0.092, 0.060), (0.010, 0.086, 0.056)], n=32, lobe=0.10), 0, 0.8,
                    flat('gold'), one(bone), 'body', False, part))
    case = [(0.008, 0.036, 0.027), (0.050, 0.037, 0.028), (0.054, 0.033, 0.024), (0.70, 0.033, 0.024), (SHEATH - 0.07, 0.031, 0.023), (SHEATH - 0.066, 0.035, 0.027),
            (SHEATH - 0.01, 0.034, 0.026), (SHEATH, 0.022, 0.016)]
    for tag, part in (('b', 'sword'), ('e', 'sheath')):
        out.append((f'sheath_{tag}', loft('sheath', back, case), 0, 0.5, paint_sheath(back), one('chest'), 'body', False, part))
    sw = lambda x: -0.055 * (x / STEEL)**2
    rows = [(x, 0.029, 0.0058, sw(x)) for x in np.linspace(0.006, STEEL - 0.12, 12)]
    rows += [(STEEL - 0.12 + 0.12 * q, 0.029 * (1 - q**1.8) + 0.001, 0.0058 * (1 - q) + 0.0006, sw(STEEL) - 0.024 * q**2) for q in (0.3, 0.6, 0.85, 1.0)]
    out.append(('steel', loft('steel', held, rows, n=8), 0, 0.8, paint_steel(held), one('prop.R'), 'body', False, 'blade'))
    return out


# ---------------------------------------------------------------------------
# Colours of 1996 (aSEQ9, aSEQ12: the suit; gSEQ20, aSEQ11: the hands and the hilt)
# ---------------------------------------------------------------------------

class Coat(Paint):
    C = {k: ink(v) for k, v in dict(
        suit='#000b40', suit_lit='#00164c', suit_dark='#000430', line='#00000c', mask='#000008', eye='#ff2408',
        red='#7c0404', red_lit='#960a06', red_dark='#4e0000', red_line='#260000',
        wrap='#985842', wrap_lit='#a4644c', wrap_dark='#86483a', wrap_line='#5c2818',
        gold='#c06a14', grip='#0a0a1c', diamond='#9c1c0c', case='#02041a', case_lit='#0a1444', steel='#8ea4cc', steel_lit='#eef4ff', steel_dark='#4a5c8c').items()}


def fold(P):
    return np.stack([np.abs(P[:, 0]), P[:, 1], P[:, 2]], 1)


def paint_body(P, cr):
    k, Q = cr(P), fold(P)
    x, y, z = Q.T
    c = Coat(len(P), 'suit')
    c.lay('suit_dark', smoothstep(1.16, 1.12, z) * (x < 0.3) * 0.65)                                # 1996 leaves the legs dark
    # the planes that catch the light, cut out as he is drawn: shoulders, chest, thighs, calves
    for ctr, r in ((tuple(SHO + V(0.050, -0.05, 0.075)), (0.115, 0.115, 0.080)), ((0.150, -0.155, 1.690), (0.088, 0.080, 0.038)), ((0.120, 0.185, 1.735), (0.085, 0.09, 0.060)),
                   ((0.112, -0.095, 0.90), (0.030, 0.050, 0.155)), ((0.120, -0.070, 0.575), (0.024, 0.040, 0.028)), ((0.145, 0.085, 0.43), (0.022, 0.040, 0.080)),
                   (tuple(SHO + D_ARM * 0.205 + V(0.035, -0.075, 0.035)), (0.060, 0.050, 0.030))):
        c.lay('suit_lit', edge(Ell(ctr, r).sd(x, y, z), 0.0016))
    c.lay('suit_dark', edge(0.0016 - k, 0.0005))
    c.lay('line', edge(0.0046 - k, 0.0005))
    # the lines he is drawn with
    for pts, w, on in (([(0.000, -0.17, 1.72), (0.000, -0.17, 1.36)], 0.0030, y < 0), ([(0.020, -0.17, 1.572), (0.110, -0.17, 1.552), (0.195, -0.14, 1.572), (0.245, -0.10, 1.625)], 0.0034, y < 0),
                       ([(0.0, 0.2, 1.80), (0.0, 0.18, 1.55), (0.0, 0.14, 1.33)], 0.0030, y > 0), ([(0.045, 0.2, 1.555), (0.110, 0.2, 1.535), (0.170, 0.18, 1.58)], 0.0028, y > 0)):
        A = np.array(pts)
        t = np.clip(np.interp(z if abs(A[0, 2] - A[-1, 2]) > abs(A[0, 0] - A[-1, 0]) else x, *(np.sort(A[:, 2 if abs(A[0, 2] - A[-1, 2]) > abs(A[0, 0] - A[-1, 0]) else 0]), np.linspace(0, 1, len(A)))), 0, 1)
        flat2 = np.stack([x, z], 1)
        d = np.min([seg2(flat2, A[i, [0, 2]], A[i + 1, [0, 2]]) for i in range(len(A) - 1)], 0)
        c.lay('line', on * (x < 0.27) * edge(d - w * (0.55 + 0.45 * np.sin(math.pi * np.clip(t, 0.05, 0.95))), 0.0008))
    return c.a


def seg2(P, a, b):
    e = b - a
    t = np.clip((P - a) @ e / (e @ e), 0, 1)
    return np.linalg.norm(P - a - t[:, None] * e, axis=1)


def paint_head(P, cr):
    x, f, u = P[:, 0], HEAD0[1] - P[:, 1], P[:, 2] - HEAD0[2]
    ax = np.abs(x)
    c = Coat(len(P), 'suit')
    c.lay('suit_lit', edge(Ell((0.0, 0.040, 0.100), (0.060, 0.070, 0.034)).sd(ax, f, u), 0.001))
    c.lay('suit_lit', edge(Ell((0.050, 0.090, -0.036), (0.016, 0.03, 0.010)).sd(ax, f, u), 0.0008))
    c.lay('suit_lit', edge(Ell((0.0, 0.110, -0.098), (0.018, 0.03, 0.012)).sd(ax, f, u), 0.0008))
    # black round the eyes, running up and out to a point
    e = np.stack([ax, u], 1)
    d = np.min([seg2(e, np.array(a), np.array(b)) - r for a, b, r in (((0.012, -0.010), (0.040, 0.000), 0.0180), ((0.040, 0.000), (0.080, 0.024), 0.0100))], 0)
    c.lay('mask', (f > 0.02) * edge(d, 0.0009))
    c.lay('line', (f > 0.05) * edge(seg2(e, np.array((0.004, 0.012)), np.array((0.030, 0.026))) - 0.0022, 0.0006))                  # the scowl
    c.lay('line', (f > 0.05) * edge(seg2(e, np.array((0.007, -0.043)), np.array((0.012, -0.041))) - 0.0022, 0.0006))
    c.lay('line', (f > 0.05) * edge(seg2(e, np.array((0.0, -0.071)), np.array((0.020, -0.075))) - 0.0018, 0.0006))
    return c.a


def paint_cloth(P, cr):
    k = cr(P) if cr else np.zeros(len(P))
    c = Coat(len(P), 'red')
    c.lay('red_dark', edge(0.0006 - k, 0.0004))
    c.lay('red_line', edge(0.0030 - k, 0.0004))
    return c.a


def paint_scarf(P, cr):
    c = Coat(len(P), 'red')
    k = cr(P)
    c.lay('red_lit', edge(k + 0.0030, 0.0005))
    c.lay('red_dark', edge(0.0008 - k, 0.0004))
    a = np.arctan2(P[:, 0], -(P[:, 1] + 0.06))
    mid = np.array([loop(t) for t in np.linspace(-math.pi, math.pi, 181)])
    r0 = np.interp(a, np.linspace(-math.pi, math.pi, 181), np.hypot(mid[:, 0], mid[:, 1] + 0.06))
    c.lay('red_dark', edge(np.hypot(P[:, 0], P[:, 1] + 0.06) - r0 + 0.020, 0.001) * (P[:, 1] < 0.10))                      # the inside of the loop
    c.lay('red_line', edge(0.0034 - k, 0.0004))
    return c.a


def paint_hand(P, cr):
    """Bandages: turn upon turn round the arm and the palm, and round every finger."""
    k = cr(P)
    c = Coat(len(P), 'wrap')
    q = P - np.array(HAND.w)
    a, t, n = q @ np.array(HAND.d), q @ np.array(HAND.t), q @ np.array(HAND.n)
    ph = np.arctan2(n, t)
    w = 0.056
    arm = (a + w * ph / (2 * math.pi) + 0.004 * np.sin(2 * ph + 1)) / w
    palm = (a * 0.86 + t * 0.42 + w * 0.2 * np.sin(ph)) / w
    turn = np.where(a < 0.0, arm, palm)
    best, along = np.full(len(P), 9.0), np.zeros(len(P))
    for name in HAND.names:
        p, r = HAND.chain(name)
        d = Path([tuple(v) for v in p], r).sd(*P.T)
        s, L = np.zeros(len(P)), 0.0
        for i in range(3):
            v0, e = np.array(p[i]), np.array(p[i + 1]) - np.array(p[i])
            l = np.linalg.norm(e)
            tt = (P - v0) @ e / l
            s = np.where(tt > 0, L + np.minimum(tt, l * 1.4), s) if i else tt
            L += l
        m = d < best
        best[m], along[m] = d[m], s[m]
    fing = along > 0.006
    turn = np.where(fing, along / 0.042 + 0.10 * np.sin(40 * t), turn)
    fr = turn - np.floor(turn)
    c.lay('wrap_lit', edge(np.abs(fr - 0.60) - 0.24, 0.012))
    c.lay('wrap_dark', edge(np.minimum(fr, 1 - fr) - 0.10, 0.012))
    c.lay('wrap_line', edge(np.minimum(fr, 1 - fr) - 0.024, 0.008))
    c.lay('wrap_dark', edge(0.0012 - k, 0.0003))
    c.lay('wrap_line', edge(0.0030 - k, 0.0003))
    return c.a


def paint_grip(pl):
    def fn(P, cr):
        x, y, z = pl.inn(P).T
        a = np.arctan2(z / 0.0195, y / 0.0245)
        c = Coat(len(P), 'grip')
        u, v = (x + HILT) / 0.056, np.abs(np.abs(a) - math.pi / 2) / (math.pi / 2)            # diamonds of red between the windings
        return c.lay('diamond', edge(np.abs(u - np.floor(u) - 0.5) + 0.40 * v - 0.30, 0.02)).a
    return fn


def paint_sheath(pl):
    def fn(P, cr):
        x, y, z = pl.inn(P).T
        c = Coat(len(P), 'case')
        c.lay('case_lit', edge(np.abs(y + 0.012) - 0.0045, 0.001) * (z > 0) * (x > 0.07) * (x < SHEATH - 0.09))
        return c.lay('case_lit', ((x < 0.052) | (x > SHEATH - 0.068)) * 0.8).a
    return fn


def paint_steel(pl):
    def fn(P, cr):
        x, y, z = pl.inn(P).T
        y = y + 0.055 * (np.clip(x, 0, STEEL) / STEEL)**2
        c = Coat(len(P), 'steel')
        c.lay('steel_lit', edge(-(y - 0.006) + 0.003 * np.sin(x * 60) * 0.6, 0.0008))
        return c.lay('steel_dark', edge(y + 0.018, 0.0008)).a
    return fn


def flat(name):
    return lambda P, cr: Coat(len(P), name).a


# ---------------------------------------------------------------------------
# Weights
# ---------------------------------------------------------------------------

def w_body(P):
    z = P[:, 2]
    n = len(P)
    trunk = {'hips': 1 - smoothstep(1.21, 1.31, z), 'neck': smoothstep(1.79, 1.87, z + 0.4 * np.minimum(0.09 - np.hypot(P[:, 0], P[:, 1]), 0))}
    ch = smoothstep(1.37, 1.49, z)
    trunk['spine'] = (1 - trunk['hips']) * (1 - ch)
    trunk['chest'] = (1 - trunk['hips']) * ch * (1 - trunk['neck'])
    out = {k: v.copy() for k, v in trunk.items()}
    rest = np.ones(n)
    for sd in 'LR':
        sx = 1 if sd == 'L' else -1
        Q = np.stack([sx * P[:, 0], P[:, 1], z], 1)
        q = Q - np.array(SHO)
        t = q @ np.array(D_ARM)
        r = np.linalg.norm(q - np.outer(t, np.array(D_ARM)), axis=1)
        R = np.interp(t, [-0.05, 0.05, 0.12, 0.20, 0.34, 0.45, 0.7], [0.19, 0.170, 0.135, 0.120, 0.12, 0.16, 0.3])
        on = smoothstep(-0.075, 0.075, t + 0.25 * np.maximum(q[:, 2], 0)) * (1 - smoothstep(R, R + 0.035, r)) * (Q[:, 0] > 0.05)
        cl = smoothstep(0.07, 0.24, Q[:, 0]) * smoothstep(1.60, 1.74, z) * 0.62 * (1 - on)
        f = smoothstep(UP_ARM - 0.055, UP_ARM + 0.045, t)
        out[f'upperarm.{sd}'], out[f'forearm.{sd}'], out[f'clavicle.{sd}'] = on * (1 - f), on * f, cl
        rest *= (1 - on) * (1 - cl)
        m = smoothstep(-0.016, 0.016, Q[:, 0])
        th = 1 - smoothstep(1.02, 1.165, z + 0.45 * np.maximum(0.09 - Q[:, 0], 0) - 0.25 * np.maximum(P[:, 1], 0))
        kn = 1 - smoothstep(0.515, 0.635, z)
        an = 1 - smoothstep(0.075, 0.140, z + 0.25 * np.minimum(P[:, 1] - 0.03, 0) * -1 * (z < 0.2) * 0)
        an = np.maximum(an, (z < 0.13) * smoothstep(-0.02, -0.05, P[:, 1]))
        toe = smoothstep(-0.105, -0.155, P[:, 1]) * (z < 0.09)
        leg = m * th * (z < 1.3)
        out[f'thigh.{sd}'], out[f'shin.{sd}'] = leg * (1 - kn), leg * kn * (1 - an)
        out[f'foot.{sd}'], out[f'toe.{sd}'] = leg * kn * an * (1 - toe), leg * kn * an * toe
        rest *= 1 - leg
    for k in trunk:
        out[k] = out[k] * rest
    return out


w_body.relax = 14


def w_head(P):
    n = 1 - smoothstep(1.83, 1.90, P[:, 2] + 0.5 * np.maximum(-(P[:, 1] + 0.08), 0) * -1 + 0.8 * np.maximum(-P[:, 1] - 0.10, 0))
    return {'head': 1 - n, 'neck': n}


HEAD_K, HEAD_AT = 1.12, np.array([0.0, -0.050, 1.850])


def smaller(P):
    return (P - HEAD_AT) / HEAD_K + HEAD_AT


def bigger(field, name, n):
    """The head as it was modelled, drawn an eighth bigger (aSEQ7_HEAD)."""
    def make():
        hi = field().mesh(name + '_hi')
        ob = lowpoly(hi, name, n, symmetric=name == 'head')
        bpy.data.objects.remove(hi)
        clean(ob)
        ob.data.transform(Matrix.Translation(HEAD_AT) @ Matrix.Scale(HEAD_K, 4) @ Matrix.Translation(-HEAD_AT))
        return ob
    return make


def w_scarf(P):
    n = 0.35 * smoothstep(0.17, 0.10, np.hypot(P[:, 0], P[:, 1] + 0.06))
    return {'chest': 1 - n, 'neck': n}


def w_tail(name):
    pts = [np.array(p) for p in TAILS[name]]

    def fn(P):
        s = np.full(len(P), 0.0)
        for i in range(4):
            e = pts[i + 1] - pts[i]
            t = (P - pts[i]) @ e / (e @ e)
            s = np.where(t > 0, i + np.minimum(t, 1), s)
        out = {}
        w = [smoothstep(i - 0.32, i + 0.32, s) for i in range(1, 4)]
        edges = [np.ones(len(P)), *w, np.zeros(len(P))]
        for i in range(4):
            out[f'{name}{i + 1}'] = np.clip(edges[i] - edges[i + 1], 0, 1)
        return out
    return fn


def specs():
    return [
        ('body', body_field(), 15000, 0.9, paint_body, w_body, 'body', False),
        ('head', bigger(head_field, 'head', 3600), 0, 1.9, lambda P, cr: paint_head(smaller(P), cr), lambda P: w_head(smaller(P)), 'body', False),
        ('eye', bigger(eye_field, 'eye', 120), 0, 0.8, flat('eye'), one('head'), 'eyes', True),
        ('scarf', scarf_field(), 4200, 1.0, paint_scarf, w_scarf, 'body', False),
        ('sash', sash_field(), 1800, 0.9, paint_cloth, one('hips'), 'body', False),
        ('hand', hand_field(), 4600, 1.25, paint_hand, HAND.weights, 'body', True),
        ('scarfa', ribbon('scarfa', 0.055, 0.125, (10, 75), 1), 0, 0.5, paint_cloth, w_tail('scarfa'), 'body', False),
        ('scarfb', ribbon('scarfb', 0.050, 0.110, (-20, -80), -1), 0, 0.5, paint_cloth, w_tail('scarfb'), 'body', False),
        ('sasha', ribbon('sasha', 0.060, 0.130, (70, 20), 1), 0, 0.5, paint_cloth, w_tail('sasha'), 'body', False),
        ('sashb', ribbon('sashb', 0.055, 0.115, (80, 130), -1), 0, 0.5, paint_cloth, w_tail('sashb'), 'body', False),
        *sword_specs(),
    ]


def build_mesh(s, ar, size=SIZE, log=print):
    return assemble(NAME, ar, specs(), size, symmetric=('body', 'head'), log=log)


# ---------------------------------------------------------------------------
# Clips, one for each group of pictures
# ---------------------------------------------------------------------------
from core3d.anim import Anim, add, flow, layer, wave              # noqa: E402
from core3d.moves import M, P, gait                              # noqa: E402

SPREAD = ((-8, 12, 14), (-20, 4, 8))
HOOK = ((8, 34, 30), (-8, 12, 16))
REST = ((24, 40, 30), (6, 18, 18))


def windy(x, y=6.0, up=0.0, dur=1.0, gust=0.45):
    """Wind that swells and drops in whole rounds, however long the clip is."""
    n = max(1, round(dur / 0.75))

    def fn(t):
        a = 2 * math.pi * n * t
        g = 1 + gust * math.sin(a) + 0.18 * math.sin(2 * a + 1)
        return (x * g, y * g, up + 9 * math.sin(a + 1.2) + 5 * math.sin(2 * a))
    return fn


def anims(s):
    out = []
    BASE = M(P(ikL=(0.035, 0, 0, 0, 14), ikR=(0.035, 0, 0, 0, 14), kneeL=(0.25, -1, 0), kneeR=(0.25, -1, 0),
               elbowL=(0.8, 0.7, -0.1), elbowR=(0.8, 0.7, -0.1), hL=(0.20, -0.08, -0.56), hR=(0.20, -0.08, -0.56)), grip(FIST))
    BACK, HELD = {'sword': 'back'}, {'sword': 'hand'}

    def clip(name, src, dur, fn, title, wind=(0, 0, 0), props=BACK, **kw):
        out.append(Anim(name, f'ninja/{src}', dur, fn, title=title, wind=windy(*wind, dur=dur) if any(wind) else (0, 0, 0), props=props, **kw))

    def breath(a=1.0, n=1):
        """From the chest: it fills and the shoulders ride up on it."""
        def fn(t):
            w = 0.5 - 0.5 * math.cos(2 * math.pi * n * t)
            return P(chest=(-3.0 * a * w, 0, 0), spine=(1.0 * a * w, 0, 0), clavL=(0, -5 * a * w, 0), clavR=(0, -5 * a * w, 0), head=(1.6 * a * w, 0, 0), loc=(0, 0, 0.006 * a * w))
        return fn

    # --- aSEQ1_NINJA: seen from behind, bowed over the city, the arms hanging wide, breathing heavily ---
    st = M(BASE, P(loc=(0, 0.01, -0.015), hips=(7, 0, 0), spine=(10, 0, 0), chest=(15, 0, 0), neck=(10, 0, 8), head=(8, 0, 26),
                   hL=(0.235, -0.12, -0.545), hR=(0.235, -0.12, -0.545), clavL=(0, 5, 0), clavR=(0, 5, 0)))
    clip('stand', 'aSEQ1_NINJA', 1.4, layer(lambda t: st, breath(1.7)), 'Stands above the city, breathing hard', (-30, 8, 4), loop=True)

    # --- aSEQ7: arms folded, the head turned away over his right shoulder, one foot out to the side ---
    cr = M(BASE, P(loc=(0.015, 0, -0.006), hips=(-2, 0, 0), spine=(-3, 0, 0), chest=(-3, 0, 0), neck=(3, 0, -10), head=(7, 0, -22), clavL=(0, -6, -6), clavR=(0, -6, -6),
                   ikL=(0.045, -0.06, 0, 0, 4), ikR=(0.070, 0.05, 0, 0, 62), kneeL=(0.1, -1, 0), kneeR=(0.7, -1, 0),
                   hL=(-0.335, -0.305, -0.165), hR=(-0.265, -0.345, -0.235), elbowL=(1.0, -0.15, -0.5), elbowR=(1.0, -0.15, -0.5)), grip(REST, ((10, 26, 20), (0, 14, 16))))
    clip('cross', 'aSEQ7_BODY', 2.4, layer(lambda t: cr, breath(0.55)), 'Arms crossed', (30, 8, 10), loop=True)

    # --- aSEQ22_NINJA: he walks off, fists swinging a little, the shoulders rolling ---
    wb = M(BASE, P(neck=(5, 0, 0), chest=(3, 0, 0)))
    wb.pop('ik'), wb.pop('ika')
    wcyc = gait(None, stride=0.50, lift=0.09, stance=0.58, bounce=0.012, drop=0.030, lean=5, twist=7, arm_swing=0.34, fore=0.12, reach=0.62, arm_lift=0.05, arm_out=0.36, toe_off=32, heel=-18, sway=0.018)

    def walk(t):
        p = add(wb, wcyc(t))
        for sd, sx in (('L', 1), ('R', -1)):
            p['ika'][sd]['pole'] = (0.8 * sx, 0.7, -0.1)
            p['ik'][sd]['pole'] = (0.10 * sx, -1, 0)
        return p
    clip('walk', 'aSEQ22_NINJA', 1.3, walk, 'Walks', (-24, 10, 0), loop=True)

    # --- aSEQ22_NINJA 1-4: on his way he has stopped and looks back over his left shoulder ---
    lb = M(BASE, P(loc=(0, 0, -0.01), hips=(2, 0, 6), spine=(3, 0, 8), chest=(3, 0, 12), neck=(2, 0, 22), head=(4, 0, 34), ikL=(0.0, -0.04, 0, 0, 16), ikR=(0.01, 0.06, 0, 0, 10)))
    clip('lookback', 'aSEQ22_NINJA', 4.0, layer(lambda t: lb, breath(0.7, 2), lambda t: P(head=(0, 0, 3 * wave(t)))), 'Looks back', (22, 8, 0), loop=True)

    # --- aSEQ6_LEGS: the left foot comes in heel first and stands, the right one passes, and he stops astride ---
    def stp(y, L, R, turn=0.0, z=0.0):
        return M(BASE, P(loc=(0, y, z), hips=(3, 0, turn), ikL=L, ikR=R, kneeL=(0.1, -1, 0), kneeR=(0.1, -1, 0)))
    stride = flow((0.00, stp(0.62, (0.0, 0.10, 0.20, -26), (0.0, 0.95, 0.03, 30), 0, -0.03), 'stop'),
                  (0.12, stp(0.38, (0.0, -0.08, 0.055, -24), (0.0, 0.95, 0.06, 44), -4, -0.05)),
                  (0.19, stp(0.22, (0.0, -0.08, 0.0, 0), (0.0, 0.88, 0.12, 56), -4, -0.03)),
                  (0.30, stp(0.04, (0.0, -0.08, 0.0, 0), (0.0, 0.42, 0.24, 62), 0, 0.0)),
                  (0.40, stp(-0.07, (0.0, -0.08, 0.0, 0), (0.0, -0.10, 0.16, 26), 4, 0.0)),
                  (0.50, stp(-0.27, (0.0, -0.08, 0.0, 4), (0.0, -0.54, 0.09, -20), 4, -0.02)),
                  (0.58, stp(-0.39, (0.0, -0.08, 0.0, 0, 12), (0.02, -0.66, 0.0, 0, 0), 2, -0.035)),
                  (0.70, stp(-0.37, (0.0, -0.08, 0.0, 0, 38), (0.02, -0.66, 0.0, 0, 0), 14, -0.035), 'stop'),
                  (1.00, stp(-0.37, (0.0, -0.08, 0.0, 0, 38), (0.02, -0.66, 0.0, 0, 0), 14, -0.035), 'stop'))
    clip('stride', 'aSEQ6_LEGS', 1.9, stride, 'Steps in, turns to face him, stands astride', (0, 20, 0))

    # --- aSEQ9_NINJA 1-4: square to us at the end of the alley, fists ready at his sides ---
    rd = M(BASE, P(loc=(0, 0, -0.008), spine=(2, 0, 0), chest=(3, 0, 0), neck=(6, 0, 0), head=(4, 0, 0), ikL=(0.030, -0.06, 0, 0, 6), ikR=(0.030, 0.05, 0, 0, 66), kneeR=(0.8, -1, 0),
                   hL=(0.165, -0.20, -0.50), hR=(0.165, -0.16, -0.525), elbowL=(1, 0.5, 0), elbowR=(1, 0.5, 0)))
    clip('crouch', 'aSEQ9_NINJA', 0.7, layer(lambda t: rd, breath(0.7)), 'Ready to jump', (28, 6, 14), loop=True)

    # --- aSEQ9_NINJA 5-18: down on his haunches, the elbows up behind him, and straight up out of the picture ---
    def squat(z, lean, hx, hy, hz, el, head=0):
        return M(rd, P(loc=(0, 0.05 + 0.10 * lean / 60, z), hips=(lean * 0.55, 0, 0), spine=(lean * 0.25, 0, 0), chest=(lean * 0.2, 0, 0), neck=(4, 0, 0), head=(-lean * 0.55 + head, 0, 0),
                       ikL=(0.06, -0.05, 0, 0, 10), ikR=(0.10, 0.02, 0, 0, 60), kneeL=(0.55, -1, 0), kneeR=(1.2, -0.7, 0), hL=(hx, hy, hz), hR=(hx, hy, hz), elbowL=el, elbowR=el))
    up = M(BASE, P(hips=(-3, 0, 0), chest=(-4, 0, 0), head=(-8, 0, 0), ikL=(-0.02, 0.05, 0.02, 48), ikR=(-0.03, 0.07, 0.16, 60), kneeL=(0.2, -1, 0), kneeR=(0.3, -1, 0),
                   hL=(0.22, -0.06, -0.53), hR=(0.22, -0.06, -0.53)))
    leap = flow((0.00, rd, 'stop'), (0.11, squat(-0.12, 18, 0.24, -0.16, -0.46, (1, 0.6, 0.1))), (0.22, squat(-0.30, 34, 0.22, -0.02, -0.40, (1, 0.7, 0.5))),
                (0.33, squat(-0.40, 46, 0.19, 0.10, -0.24, (0.8, 0.9, 1.4))), (0.40, squat(-0.42, 48, 0.17, 0.14, -0.18, (0.7, 0.9, 1.7))),
                (0.458, squat(-0.20, 20, 0.27, -0.12, -0.46, (1, 0.6, 0.0), -4)), (0.51, M(up, P(rootloc=(0, 0, 0.55)))), (0.58, M(up, P(rootloc=(0, 0, 2.2)))), (1.0, M(up, P(rootloc=(0, 0, 11.0)))))
    clip('leap', 'aSEQ9_NINJA', 0.983, leap, 'Leaps', (26, 6, 18), events=[(0.45, 'jump')], blend=0.05)

    # --- aSEQ11_NINJA 1-4: shooting up at us, elbows high, the right hand hanging, the left one pushed out, a knee up ---
    tk = M(BASE, P(root=(-6, 4, 10), hips=(6, 0, 0), spine=(4, 4, 0), chest=(8, 6, 4), neck=(10, 0, 4), head=(2, 4, 10), clavL=(0, -12, 0), clavR=(0, -10, 0),
                   ikL=(0.06, -0.30, 0.50, 40), ikR=(-0.02, 0.10, 0.02, 58), kneeL=(0.35, -1, 0), kneeR=(0.1, -1, 0),
                   hL=(0.36, -0.27, 0.02), hR=(0.24, -0.20, -0.28), elbowL=(0.7, 0.4, 1.0), elbowR=(1.0, 0.3, 0.8)), grip(SPREAD, HOOK))

    def bob(a, n=1):
        return lambda t: P(chest=(a * wave(t, n), 0.4 * a * wave(t, n, 0.3), 0), head=(-a * wave(t, n), 0, 0), ikL=(0, 0.012 * a * wave(t, n, 0.2), 0), ikR=(0, 0.010 * a * wave(t, n, 0.5), 0))
    clip('tuck', 'aSEQ11_NINJA', 0.9, layer(lambda t: tk, bob(1.6)), 'Shoots up', (-4, 6, -30), loop=True, floor=False)

    # --- aSEQ11_NINJA 5-24: he opens his arms and hangs in the air on them, the legs trailing away behind him ---
    def wide(tilt, bow, z=0.0, lift=0.0):
        return M(BASE, P(root=(-8, 13, 8), hips=(6, 0, 0), spine=(4, tilt, 0), chest=(6 + 0.6 * bow, tilt, 0), neck=(8, 0, 4), head=(4 + bow, 5, 12), clavL=(0, -8, 0), clavR=(0, -8, 0),
                         ikL=(-0.02, 0.22, 0.05 + lift, 62), ikR=(0.02, 0.34, 0.10 + lift, 66), kneeL=(0.1, -1, 0), kneeR=(0.1, -1, 0),
                         hL=(0.615, -0.10, -0.06 + z), hR=(0.615, -0.10, 0.10 - z), elbowL=(0, 0.8, -0.6), elbowR=(0, 0.8, -0.6), hrotL=(-34, 0, 0), hrotR=(-34, 0, 0)), grip(SPREAD))
    half = M(tk, P(hL=(0.50, -0.16, 0.12), hR=(0.46, -0.16, -0.22), ikL=(0.02, 0.02, 0.24, 52), ikR=(0.0, 0.20, 0.05, 60)), grip(SPREAD))
    fall = flow((0.0, tk, 'stop'), (0.09, half), (0.20, wide(6, 0, 0.06)), (0.42, wide(4, 4, 0.02, 0.02)), (0.66, wide(2, 10, -0.01, 0.03)), (0.86, wide(1, 14, -0.02, 0.04)),
                (1.0, wide(-4, 8, 0.08, 0.10), 'stop'))
    clip('fall', 'aSEQ11_NINJA', 2.5, fall, 'Opens his arms', (-14, 6, 4), blend=0.08, floor=False)

    # --- aSEQ11_NINJA 25-30: he tips, wheeling his right arm right round and pedalling ---
    def wheel(t):
        a = 2 * math.pi * t
        yL, zL, yR, zR = 0.24 * math.cos(a), 0.24 + 0.18 * math.sin(a), 0.24 * math.cos(a + math.pi), 0.24 + 0.18 * math.sin(a + math.pi)
        return M(wide(3 * math.sin(a), 6), P(hR=(0.36, -0.12 - 0.42 * math.cos(a), 0.06 + 0.42 * math.sin(a)), hL=(0.55, -0.08 + 0.08 * math.sin(a), 0.22 + 0.10 * math.cos(a)), elbowR=(0.8, 0.6, -0.5),
                                             ikL=(0.02, yL, zL, 40 + 20 * math.cos(a)), ikR=(0.02, yR, zR, 40 - 20 * math.cos(a)), chest=(10, 0, 10 * math.cos(a))))
    clip('tumble', 'aSEQ11_NINJA', 0.533, wheel, 'Wheels his arms', (-14, 6, 14), loop=True, blend=0.08, floor=False)

    # --- aSEQ12_NINJA: in head first, flat on his face with one leg in the air, up on his haunches, and: come here ---
    def dive(l=0.0):
        return M(BASE, P(root=(0, 180, 0), rootloc=(0, 0, 2.10 - 0.10 * l), hips=(2, 0, 0), neck=(-6, 0, 0), head=(-10, 0, 0), ikL=(-0.03, -0.02 * l, 0.02 + 0.10 * l, 50), ikR=(-0.03, -0.20 * l, 0.06 + 0.42 * l, 50),
                         kneeR=(0.5, -1, 0), hL=(0.20 + 0.12 * l, -0.10 - 0.12 * l, -0.50 + 0.25 * l), hR=(0.20 + 0.12 * l, -0.10 - 0.12 * l, -0.50 + 0.25 * l)), grip(FIST if l < 0.5 else SPREAD))
    flat_ = M(BASE, P(root=(90, 0, 0), rootloc=(0, 1.84, 0.15), hips=(0, 0, 0), spine=(-3, 0, 0), chest=(-7, 0, 0), neck=(-24, 0, 0), head=(-46, 0, 0),
                      ikL=(0.02, 0.40, 0.42, 62), ikR=(0.10, 0.14, 0.07, 66), kneeL=(0.1, -1, 0), kneeR=(0.8, -0.6, 0),
                      hL=(0.46, 0.05, 0.06), hR=(0.46, 0.05, 0.06), elbowL=(1, -0.8, -0.4), elbowR=(1, -0.8, -0.4), hrotL=(-30, 0, 0), hrotR=(-30, 0, 0)), grip(SPREAD))
    haunch = M(rd, P(root=(0, 0, 0), loc=(0, 0.10, -0.60), hips=(38, 0, 0), spine=(18, 0, 0), chest=(14, 0, 0), neck=(-8, 0, 0), head=(-34, 0, 0), ikL=(0.16, 0.02, 0, 0, 40), ikR=(0.10, -0.10, 0, 0, 34),
                     kneeL=(1.1, -0.6, 0), kneeR=(0.9, -0.8, 0), hL=(0.44, -0.10, -0.34), hR=(0.44, -0.12, -0.36), elbowL=(1, 0.2, 0.7), elbowR=(1, 0.2, 0.7)), grip(SPREAD))
    rise = M(rd, P(loc=(0, 0.04, -0.09), hips=(14, 0, 0), spine=(10, 0, 0), chest=(8, 0, 0), neck=(2, 0, 0), head=(-10, 0, 0), ikL=(0.07, 0.05, 0, 0, 34), ikR=(0.08, -0.10, 0, 0, 30),
                   hL=(0.26, -0.34, -0.36), hR=(0.24, -0.36, -0.36), elbowL=(1, 0.3, 0.2), elbowR=(1, 0.3, 0.2)), grip(HOOK))

    def come(c):
        """The right hand at arm's length, open to us; the left one over his head, its fingers calling (c 0..1)."""
        return M(rd, P(loc=(0.05, 0.04, -0.10), hips=(-2, 6, 6), spine=(-2, 0, 4), chest=(4, -2, 6), neck=(12, 2, 0), head=(6, 4, -6), ikL=(0.10, 0.06, 0, 0, 40), ikR=(0.24, -0.16, 0, 0, 20),
                       clavL=(0, -20, 0), hR=(0.46, -0.40, -0.10), hL=(-0.10, -0.20, 0.42 - 0.02 * c), elbowR=(1, 0.2, -0.5), elbowL=(1, 0.1, 0.9), hrotR=(-62, 0, 0), hrotL=(10 + 26 * c, 0, 0)),
                 grip(((14 + 46 * c, 28 + 34 * c, 24 + 20 * c), (-4, 12, 16)), SPREAD))
    pic = 1 / 34
    land = flow((0.0, dive(0)), (8.2 * pic, dive(0)), (9.1 * pic, dive(1.0)), (9.9 * pic, dive(1.3)), (10.0 * pic, flat_, 'cut'), (25.0 * pic, flat_, 'stop'),
                (25.9 * pic, M(flat_, P(loc=(0, 0, 0.02), head=(-52, 0, 0))), 'stop'), (26.0 * pic, haunch, 'cut'), (26.8 * pic, haunch), (27.7 * pic, rise), (28.8 * pic, come(0)),
                (29.8 * pic, come(1)), (30.8 * pic, come(0)), (31.8 * pic, come(1)), (32.8 * pic, come(0)), (1.0, come(1), 'stop'))
    clip('land', 'aSEQ12_NINJA', 4.9, land, 'Lands', (26, 6, 6), events=[(0.276, 'impact')], blend=0.05)

    # --- aSEQ14: ready ---
    gd = M(rd, P(loc=(0, 0, -0.07), hips=(8, 0, -14), spine=(8, 0, 6), chest=(8, 0, 4), neck=(10, 0, 0), head=(-6, 0, 6), ikL=(0.04, -0.22, 0, 0, 6), ikR=(0.08, 0.22, 0, 8, 46),
                 hL=(0.05, -0.42, -0.16), hR=(0.10, -0.28, -0.26), elbowL=(1, 0.2, -0.4), elbowR=(1, 0.3, -0.3)))
    clip('guard', 'aSEQ14', 0.7, layer(lambda t: gd, breath(0.8)), 'Ready to fight', (26, 6, 8), loop=True)

    # --- aSEQ14, aSEQ16: straight at us, bent far forward, the head down in the loop of the scarf, a fist up at the lens ---
    def charge(t):
        a = 2 * math.pi * t
        c, d = math.cos(a), math.sin(a)
        arm = lambda q: (0.13 - 0.14 * max(q, 0) + 0.06 * max(-q, 0), -0.24 - 0.23 * q, -0.30 + 0.20 * max(q, 0) - 0.12 * max(-q, 0))
        return M(BASE, P(loc=(0.012 * c, 0, -0.10 + 0.022 * math.cos(2 * a + 0.6)), hips=(14, 0, 7 * c), spine=(9, 3 * d, -7 * c), chest=(12, 4 * d, -13 * c), neck=(14, 0, 6 * c), head=(-10, -2 * d, 8 * c),
                         locs={}, clavL=(0, -20, 0), clavR=(0, -20, 0), hL=arm(c), hR=arm(-c), elbowL=(1.0, 0.55, 0.0), elbowR=(1.0, 0.55, 0.0),
                         ikL=(0, 0.38 * c, 0.22 * max(0, -d), 24 + 30 * max(c, 0)), ikR=(0, -0.38 * c, 0.22 * max(0, d), 24 + 30 * max(-c, 0))), {'locs': {'head': (0, -0.030, -0.045)}})
    clip('charge', 'aSEQ14', 0.633, charge, 'Runs at him', (26, 22, 26), loop=True)

    # --- gSEQ18_ATTACK: the sword out level over his right shoulder, the left hand flung open at us ---
    d0 = M(tk, P(ikL=(0.05, -0.24, 0.46, 40), ikR=(0.02, 0.26, 0.20, 60), hR=(0.16, 0.10, 0.30), hL=(0.22, -0.36, -0.20), elbowR=(1, -0.3, 0.6), blade=(0.10, 0.75, -0.66, 0, 0.6, 0.7),
                 head=(-10, 0, 0), chest=(8, 0, 10)), grip(HOOK, FIST))
    d1 = M(tk, P(ikL=(0.05, -0.30, 0.50, 40), ikR=(0.02, 0.36, 0.28, 60), root=(-4, -6, 0), hips=(6, 0, 4), spine=(3, 0, -4), chest=(5, -6, -10), neck=(12, 0, -4), head=(2, -8, -8), clavR=(0, -26, 0), clavL=(0, -10, -10),
                 hR=(0.10, -0.12, 0.50), hL=(0.42, -0.38, 0.40), elbowR=(1, 0.1, 0.1), elbowL=(1, 0.2, -0.5), hrotL=(-58, 0, 0), blade=(0.86, 0.48, 0.16, 0.1, -0.9, 0.3)), grip(SPREAD, FIST))
    d2 = M(d1, P(hL=(0.40, -0.44, 0.40), hR=(0.09, -0.15, 0.50), chest=(8, -6, -13)))
    clip('draw', 'gSEQ18_ATTACK', 1.1, flow((0.0, d0, 'stop'), (0.28, d1), (1.0, d2, 'stop')), 'Leaps with the sword', (-24, 14, 20), props=HELD, blend=0.05, floor=False)

    # --- aSEQ19: the cut ---
    s0 = M(gd, P(chest=(0, 0, -34), hR=(0.10, 0.02, 0.44), hL=(0.10, -0.46, 0.0), elbowR=(1, 0.3, 0.2), blade=(0.2, 0.7, 0.68, 0, -0.7, 0.7)), grip(HOOK, FIST))
    s1 = M(gd, P(chest=(14, 0, 10), hips=(12, 0, 0), hR=(0.02, -0.60, 0.02), hL=(0.30, -0.10, -0.36), blade=(0.25, -0.95, 0.10, 0.1, 0, -1)), grip(HOOK, FIST))
    s2 = M(gd, P(chest=(20, 0, 42), hips=(16, 0, 10), hR=(-0.34, -0.36, -0.34), hL=(0.36, 0.10, -0.30), blade=(0.80, 0.20, -0.55, 0.3, 0.5, -0.8)), grip(HOOK, FIST))
    clip('slash', 'aSEQ19', 0.9, flow((0.0, s0, 'stop'), (0.28, s0, 'stop'), (0.40, s1), (0.50, s2), (0.75, s2, 'stop'), (1.0, s2, 'stop')), 'Slashes', (-20, 14, 4), props=HELD,
         events=[(0.36, 'slash')], blend=0.04)

    # --- gSEQ20_STAND: from behind: the hilt up in his right fist, the blade down across to the right, the left hand open ---
    rs = M(BASE, P(loc=(0.02, 0, -0.03), hips=(2, 0, -10), spine=(3, 4, -4), chest=(3, 7, -8), neck=(6, 0, 0), head=(6, 0, -14), ikL=(0.12, 0.06, 0, 0, 24), ikR=(0.10, -0.10, 0, 0, 28),
                   clavR=(0, -16, 0), hR=(0.22, -0.02, 0.28), elbowR=(1.0, 0.25, 0.0), hL=(0.52, -0.06, -0.22), elbowL=(0.5, 0.8, -0.2), hrotL=(-30, 0, 0), blade=(-0.72, 0.05, -0.70, -0.6, 0, 0.6)), grip(HOOK, FIST))
    clip('raise', 'gSEQ20_STAND', 2.0, layer(lambda t: rs, breath(0.9)), 'Raises the sword', (30, 8, 14), props=HELD, loop=True)

    order = ['stand', 'cross', 'walk', 'stride', 'lookback', 'crouch', 'leap', 'tuck', 'fall', 'tumble', 'land', 'guard', 'charge', 'draw', 'slash', 'raise']
    return sorted(out, key=lambda a: order.index(a.name))
