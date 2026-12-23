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
from core3d.people import FIST, Hand, Paint, assemble, clean, edge, fan, grip, ink, one, stroke
from core3d.rig import Skeleton, V
from core3d.sculpt import delete_verts, verts_np, Box, Cone, Ell, Field, Fn, Path, lowpoly, smax, smoothstep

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
NAPE = V(0.0, 0.128, 1.990)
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
# (aSEQ11: the loose end of the scarf hangs out of the loop over his chest, on his left; only in the clips with the prop `drape`)
DRAPE = {
    'drapea': tail_points(V(0.040, -0.205, 1.760), (0.30, -0.22, -1), 3, 0.115),
    'drapeb': tail_points(V(0.075, -0.190, 1.750), (0.46, -0.10, -1), 3, 0.092),
    # (aSEQ16: the two points of the knot on the hood)
    'knota': [V(0.060, 0.156, 2.105), V(-0.010, 0.165, 2.140), V(-0.085, 0.180, 2.130), V(-0.165, 0.195, 2.142)],
    'knotb': [V(0.050, 0.150, 2.055), V(-0.010, 0.160, 2.072), V(-0.065, 0.170, 2.062), V(-0.120, 0.180, 2.074)],
}
CHAINS = [
    Chain([f'scarfa{i}' for i in range(1, 5)], stiffness=[70, 55, 45, 40], damping=6.5, gravity=2.5, max_angle=1.25, collide=False),
    Chain([f'scarfb{i}' for i in range(1, 5)], stiffness=[75, 60, 50, 45], damping=6.5, gravity=5.0, max_angle=1.20, collide=False, delay=0.13),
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
    s.add('katana', (0, 0.262, 1.540), (0, 0.262, 1.700), 'chest')          # the sword on his back: aSEQ11 has it lower and more upright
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
    s.params = dict(hip_h=HIP.z, ankle_h=ANK.z, upper_arm=UP_ARM, forearm=FORE, belly=0.06, palm=tuple(HAND.n))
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
    F.add(Path([(0.030, 0.050, 1.870), (0.110, 0.055, 1.838), (0.215, 0.040, 1.800), (0.300, 0.025, 1.775)], (0.060, 0.088, 0.092, 0.084)), 0.040, **S)
    F.add(Cone((0, 0.020, 1.78), (0, -0.030, 1.90), 0.080, 0.066), 0.045)
    for z, w in ((1.455, 0.052), (1.388, 0.048)):
        F.add(Ell((0.042, -0.108, z), (w, 0.022, 0.033)), 0.020, **S)
    F.add(Ell((0.120, -0.040, 1.390), (0.040, 0.064, 0.105)), 0.040, **S)                                             # flanks
    F.cut(Path([(0, 0.215, 1.72), (0, 0.185, 1.55), (0, 0.142, 1.38), (0, 0.140, 1.25)], (0.018, 0.024, 0.018, 0.012)), 0.040)
    # the back in its parts, each standing off the next (aSEQ1_NINJA): the trapezius, the blade's muscles, the broad ones under
    # them, the two cords down the spine
    F.add(Ell((0.070, 0.168, 1.752), (0.062, 0.054, 0.092), Matrix.Rotation(math.radians(-24), 3, 'Y')), 0.012, **S)
    F.add(Ell((0.182, 0.180, 1.672), (0.082, 0.054, 0.046), Matrix.Rotation(math.radians(18), 3, 'Y')), 0.009, **S)
    F.add(Ell((0.200, 0.156, 1.584), (0.072, 0.056, 0.036), Matrix.Rotation(math.radians(26), 3, 'Y')), 0.009, **S)
    F.add(Ell((0.132, 0.132, 1.478), (0.062, 0.054, 0.088), Matrix.Rotation(math.radians(20), 3, 'Y')), 0.012, **S)
    F.add(Path([(0.040, 0.150, 1.560), (0.036, 0.138, 1.400), (0.038, 0.122, 1.240)], (0.026, 0.032, 0.030)), 0.010, **S)
    # hips and seat
    F.add(Ell((0, 0.018, 1.150), (0.148, 0.115, 0.110)), 0.040)
    F.add(Ell((0.068, 0.072, 1.095), (0.086, 0.082, 0.098)), 0.025, **S)
    F.add(Ell((0, -0.060, 1.060), (0.046, 0.050, 0.062)), 0.030)
    # arms: a ball of a shoulder, the biceps and the triceps, the swell under the elbow
    F.add(Ell(tuple(SHO + D_ARM * 0.030 + V(0.020, 0, 0.030)), (0.182, 0.146, 0.150), ARM_M), 0.022, **S)
    F.add(Path([tuple(SHO + D_ARM * 0.10), tuple(ELB)], (0.090, 0.066)), 0.020, **S)
    F.add(Ell(tuple(SHO + D_ARM * 0.205 + V(0, -0.034, 0.010)), (0.105, 0.066, 0.076), ARM_M), 0.014, **S)
    F.add(Ell(tuple(SHO + D_ARM * 0.190 + V(-0.006, 0.040, -0.014)), (0.120, 0.064, 0.078), ARM_M), 0.014, **S)
    F.add(Ell(tuple(ELB + D_FO * 0.075), (0.115, 0.076, 0.082), FORE_M), 0.022, **S)
    F.add(Path([tuple(ELB), tuple(ELB + D_FO * 0.15), tuple(WRI)], (0.064, 0.066, 0.046)), 0.015, **S)
    # (from behind: the back of the shoulder, the two heads of the triceps, the long muscle of the forearm)
    F.add(Ell(tuple(SHO + D_ARM * 0.050 + V(0.010, 0.098, 0.006)), (0.094, 0.060, 0.074), ARM_M), 0.010, **S)
    F.add(Ell(tuple(SHO + D_ARM * 0.205 + V(0.038, 0.060, 0.018)), (0.092, 0.046, 0.034), ARM_M), 0.008, **S)
    F.add(Ell(tuple(SHO + D_ARM * 0.215 + V(-0.030, 0.064, -0.024)), (0.096, 0.044, 0.034), ARM_M), 0.008, **S)
    F.add(Ell(tuple(ELB + D_FO * 0.085 + V(0.018, 0.052, 0.006)), (0.092, 0.044, 0.036), FORE_M), 0.008, **S)
    # legs: long and thin, the calf the only thing on the shin
    F.add(Path([tuple(HIP + V(-0.008, 0, 0.02)), (0.100, -0.006, 0.90), (0.106, -0.010, 0.70), tuple(KNEE), (0.112, 0.012, 0.42), (0.117, 0.026, 0.22), tuple(ANK)],
               (0.108, 0.094, 0.071, 0.057, 0.050, 0.041, 0.040)), 0.030, **S)
    F.add(Ell((0.110, -0.046, 0.86), (0.074, 0.060, 0.205)), 0.022, **S)                                               # front of the thigh
    F.add(Ell((0.098, 0.048, 0.88), (0.068, 0.056, 0.180)), 0.022, **S)
    F.add(Ell((0.080, 0.104, 1.098), (0.070, 0.066, 0.076)), 0.010, **S)                                                # seat, and the two at the back of the thigh
    F.add(Ell((0.072, 0.082, 0.850), (0.028, 0.040, 0.165)), 0.008, **S)
    F.add(Ell((0.130, 0.072, 0.830), (0.028, 0.040, 0.170)), 0.008, **S)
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
    F.add(Ell(hd(0, -0.014, 0.036), (0.077, 0.099, 0.112)))
    F.add(Ell(hd(0, 0.020, -0.045), (0.056, 0.080, 0.094)), 0.045)
    F.add(Ell(hd(0, 0.062, -0.122), (0.030, 0.030, 0.024)), 0.030)                                                       # chin
    F.add(Ell(hd(0.044, 0.066, -0.034), (0.021, 0.026, 0.017)), 0.016, sym=True)                                           # cheekbones
    F.add(Path([hd(0, 0.104, 0.013), hd(0.034, 0.097, 0.024), hd(0.066, 0.068, 0.044)], (0.011, 0.012, 0.007)), 0.014, sym=True)   # a scowl
    F.add(Cone(hd(0, 0.100, 0.004), hd(0, 0.116, -0.036), 0.007, 0.0125), 0.012)
    F.cut(Ell(hd(0.038, 0.108, -0.003), (0.030, 0.017, 0.0150), EYE_R), 0.012, sym=True)              # (Round 21, aSEQ7_HEAD: deep sockets, broad and black)
    F.add(Cone((0, -0.010, 1.79), (0, -0.045, 1.90), 0.066, 0.060), 0.020)
    return F


EYE_R = Matrix.Rotation(math.radians(-17), 3, 'Y')                # the outer corners up


def eye_field():
    F = Field(hd(0.004, 0.13, -0.035), hd(0.070, 0.05, 0.030), 0.0014, reach=0.01)
    F.add(Ell(hd(0.032, 0.086, -0.0055), (0.0155, 0.0135, 0.0024), EYE_R))
    return F


def loop(a, k=1.0, up=0.0):
    """The scarf round the neck: a is 0 on the chest and pi at the nape."""
    return np.array([0.134 * k * math.sin(a), -0.060 - 0.172 * k * math.cos(a), 1.872 - 0.150 * math.cos(a) - 0.028 * math.cos(2 * a) + up])


def scarf_field():
    F = Field((-0.27, -0.33, 1.56), (0.27, 0.24, 2.09), 0.0050, reach=0.04)
    ring = lambda k, up, r: Path([tuple(loop(a, k, up * (0.6 + 0.4 * math.cos(a)))) for a in np.linspace(0, 2 * math.pi, 41)],
                                 tuple(r * (0.92 + 0.14 * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 41)))
    # (aSEQ7_HEAD, aSEQ14, aSEQ16: smooth cloth, no crumples - a thick rolled rim standing up round the face, the drape under it
    # in one sweep, a second turn low on the chest)
    F.add(ring(1.04, -0.022, 0.042))
    F.add(ring(0.99, 0.030, 0.024), 0.003)
    F.add(ring(1.00, -0.082, 0.034), 0.004)

    def folds(x, y, z):
        a = np.arctan2(x, -(y + 0.06))
        r = np.hypot(x, y + 0.06)
        return 0.0012 * np.sin(2 * a + 45 * (z + 0.65 * r)) + 0.0 * z
    F.warp(folds, F.lo, F.lo + F.n * F.v)
    # the lining: from the rim in to the neck, the dark red behind the face
    T = np.linspace(-math.pi, math.pi, 181)
    L = np.array([loop(t, 0.99) for t in T])

    def lining(x, y, z):
        a, r = np.arctan2(x, -(y + 0.06)), np.hypot(x, y + 0.06)
        aa = np.arctan2(L[:, 0], -(L[:, 1] + 0.06))
        o = np.argsort(aa)
        r0, z0 = np.interp(a, aa[o], np.hypot(L[:, 0], L[:, 1] + 0.06)[o]), np.interp(a, aa[o], L[o, 2])
        q = np.clip(r / r0, 0, 1)
        return np.maximum((np.abs(z - (z0 * q + 1.80 * (1 - q))) - 0.012) * 0.7, r - r0)
    F.add(Fn(lining, F.lo, F.lo + F.n * F.v), 0.010)
    F.add(Ell(tuple(NAPE + V(0, 0.010, 0)), (0.040, 0.034, 0.034)), 0.010)
    F.cut(Cone(tuple(NAPE + V(0.055, 0.012, 0.03)), tuple(NAPE + V(-0.055, 0.018, -0.03)), 0.0045), 0.010)
    return F


def knot_field():
    """aSEQ16: the scarf's knot on the crown of the hood, its two loose points blown to his right (only with the prop `knot`)."""
    F = Field((-0.34, 0.00, 1.90), (0.20, 0.32, 2.36), 0.0040, reach=0.03)
    F.add(Path([(0.030, 0.150, 1.985), (0.060, 0.150, 2.030), (0.072, 0.155, 2.085), (0.052, 0.158, 2.130)], (0.042, 0.026, 0.028, 0.026)))
    F.add(Path([(0.025, 0.145, 2.020), (0.092, 0.145, 2.030)], 0.015), 0.008)
    F.add(Path([(0.032, 0.145, 2.048), (0.098, 0.148, 2.058)], 0.013), 0.008)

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
    P = [np.array(p) for p in (TAILS.get(name) or DRAPE[name])]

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
HILT, STEEL, SHEATH = 0.45, 1.80, 2.00               # (gSEQ7_NINJA: from over his crown down to his calf, longer than he is tall)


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


A_BACK, B_BACK = V(-0.470, 0.262, 2.550), V(0.520, 0.262, 0.420)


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
    for tag, pl, part, bone in (('b', back, 'sword', 'katana'), ('h', held, 'blade', 'prop.R')):
        out.append((f'grip_{tag}', loft('grip', pl, [(x, 0.0245, 0.0195) for x in np.linspace(-HILT + 0.03, -0.005, 9)]), 0, 1.3, paint_grip(pl), one(bone), 'body', False, part))
        out.append((f'pommel_{tag}', loft('pommel', pl, [(-HILT, 0.020, 0.016), (-HILT + 0.006, 0.030, 0.025), (-HILT + 0.036, 0.031, 0.026), (-HILT + 0.042, 0.024, 0.020)]), 0, 0.8,
                    flat('gold'), one(bone), 'body', False, part))
        out.append((f'guard_{tag}', loft('guard', pl, [(-0.010, 0.086, 0.056), (-0.007, 0.092, 0.060), (0.007, 0.092, 0.060), (0.010, 0.086, 0.056)], n=32, lobe=0.10), 0, 0.8,
                    flat('gold'), one(bone), 'body', False, part))
    case = [(0.008, 0.036, 0.027), (0.050, 0.037, 0.028), (0.054, 0.033, 0.024), (0.70, 0.033, 0.024), (SHEATH - 0.07, 0.031, 0.023), (SHEATH - 0.066, 0.035, 0.027),
            (SHEATH - 0.01, 0.034, 0.026), (SHEATH, 0.022, 0.016)]
    for tag, part in (('b', 'sword'), ('e', 'sheath')):
        out.append((f'sheath_{tag}', loft('sheath', back, case), 0, 0.5, paint_sheath(back), one('katana'), 'body', False, part))
    sw = lambda x: -0.055 * (x / STEEL)**2
    rows = [(x, 0.029, 0.0058, sw(x)) for x in np.linspace(0.006, STEEL - 0.12, 12)]
    rows += [(STEEL - 0.12 + 0.12 * q, 0.029 * (1 - q**1.8) + 0.001, 0.0058 * (1 - q) + 0.0006, sw(STEEL) - 0.024 * q**2) for q in (0.3, 0.6, 0.85, 1.0)]
    out.append(('steel', loft('steel', held, rows, n=8), 0, 0.8, paint_steel(held), one('prop.R'), 'body', False, 'blade'))
    return out


# Crossed arms, sculpted as they are drawn (aSEQ7_HEAD, gSEQ7_NINJA; round 14). No bent pair of arms gives that picture: the near
# shoulder a ball as high as his eyes, the left forearm one long bar across the front. Folded as people fold them (round 17): the left
# forearm goes OVER the right one, and its bandaged wrist in behind the right upper arm, the hand in the armpit; the right forearm
# runs under the bar and comes up behind it, its three fat fingers lying on the left arm. They belong to the clip `cross` alone (part `cross`), where his own arms are
# shrunk away. Points are read off the painting: u to the right of his head in the picture, z the height, w towards the camera.
def X(u, w, z):
    return (u * 0.955 + w * 0.296, u * 0.296 - w * 0.955, z)


def tube(pts):
    return Path([X(*p[:3]) for p in pts], [p[3] for p in pts])


XF = Matrix(((0.955, 0.296, 0), (0.296, -0.955, 0), (0, 0, 1)))        # a ball's own axes: u, w, z


def arms_field():
    F = Field((-0.70, -0.60, 1.24), (0.70, 0.32, 2.14), 0.0052, reach=0.05)
    # (traced off aSEQ7_HEAD through the camera of the shot, round 16)
    # his left: the great shoulder, the upper arm hanging from it, the elbow
    F.add(Ell(X(0.303, 0.030, 1.886), (0.183, 0.185, 0.190), XF))
    F.add(tube([(0.10, -0.02, 1.80, 0.075), (0.24, 0.0, 1.84, 0.12)]), 0.05)
    F.add(tube([(0.337, 0.080, 1.740, 0.131), (0.311, 0.130, 1.600, 0.080)]), 0.02)
    # ... and the forearm: the swell, the long bar across the front of the other forearm; the sleeve ends in the bandage (XWRAP)
    F.add(tube([(0.297, 0.150, 1.581, 0.070), (0.176, 0.270, 1.558, 0.084), (0.078, 0.330, 1.486, 0.071), (-0.022, 0.365, 1.446, 0.066), (-0.110, 0.355, 1.466, 0.066), (-0.170, 0.325, 1.490, 0.060), (-0.205, 0.290, 1.508, 0.040)]), 0.012)
    F.cut(tube([(0.128, 0.420, 1.553, 0.006), (0.213, 0.320, 1.630, 0.008), (0.321, 0.240, 1.592, 0.006)]), 0.014)          # where the arm folds
    # his right: further off and smaller; the upper arm before the other wrist, from the elbow the forearm in under the bar
    F.add(Ell(X(-0.156, -0.060, 1.879), (0.124, 0.135, 0.111), XF), 0.0)
    F.add(tube([(-0.10, -0.03, 1.79, 0.065), (-0.20, -0.05, 1.84, 0.080)]), 0.05)
    F.add(tube([(-0.217, -0.030, 1.817, 0.077), (-0.326, 0.060, 1.710, 0.078), (-0.392, 0.130, 1.560, 0.080)]), 0.016)
    F.add(tube([(-0.392, 0.130, 1.555, 0.079), (-0.320, 0.165, 1.500, 0.070), (-0.200, 0.190, 1.490, 0.066), (-0.080, 0.215, 1.520, 0.058), (0.000, 0.240, 1.590, 0.045)]), 0.014)
    return F


# (the left wrist: out of the sleeve over the right forearm, up and back in between the right upper arm and the chest)
XWRAP = [(-0.150, 0.336, 1.482, 0.0680), (-0.215, 0.285, 1.514, 0.0700), (-0.262, 0.225, 1.545, 0.0680), (-0.300, 0.140, 1.580, 0.0560), (-0.310, 0.050, 1.620, 0.0500)]
XFING = [[(-0.117, 0.330, 1.582, 0.034), (-0.087, 0.380, 1.556, 0.045), (-0.036, 0.420, 1.505, 0.046)],
         [(-0.033, 0.330, 1.634, 0.033), (-0.000, 0.390, 1.603, 0.047), (0.073, 0.420, 1.558, 0.051)],
         [(0.030, 0.310, 1.695, 0.029), (0.060, 0.360, 1.669, 0.038), (0.147, 0.390, 1.626, 0.042)]]


def xhand_field():
    F = Field((-0.56, -0.60, 1.36), (0.36, 0.06, 1.92), 0.0042, reach=0.04)
    F.add(tube(XWRAP))
    F.add(tube([(-0.121, 0.270, 1.586, 0.042), (-0.028, 0.270, 1.647, 0.046), (0.036, 0.260, 1.709, 0.036)]), 0.02)          # the back of the hand
    for f in XFING:
        F.add(tube(f), 0.003)
    return F


def paint_arms(P, cr):
    k = cr(P)
    c = Coat(len(P), 'suit')
    # what catches the light, as drawn: the face of the shoulder, the swell of the forearm, a strip along the bar
    u, w, z = P[:, 0] * 0.955 + P[:, 1] * 0.296, P[:, 0] * 0.296 - P[:, 1] * 0.955, P[:, 2]
    for (cu, cz), (ru, rz), a, on in (((0.274, 1.907), (0.136, 0.159), -8, w > 0.0),
                                      ((0.156, 1.547), (0.102, 0.030), 36, w > 0.12),
                                      ((-0.004, 1.422), (0.067, 0.011), 24, w > 0.2),
                                      ((-0.166, 1.879), (0.084, 0.070), 0, w > -0.06),
                                      ((-0.314, 1.761), (0.074, 0.032), 32, w > 0.0),
                                      ((-0.166, 1.469), (0.071, 0.022), -6, w > 0.25),
                                      ((-0.166, 1.373), (0.026, 0.011), 35, w > 0.1),
                                      ((0.345, 1.538), (0.021, 0.045), 30, w > 0.05)):
        r = math.radians(a)
        p, q = (u - cu) * math.cos(r) + (z - cz) * math.sin(r), -(u - cu) * math.sin(r) + (z - cz) * math.cos(r)
        c.lay('suit_hi', on * edge(((np.abs(p / ru)**2.4 + np.abs(q / rz)**2.4)**(1 / 2.4) - 1) * min(ru, rz), 0.0012))
    c.lay('suit_dark', edge(0.0016 - k, 0.0005))
    c.lay('line', edge(0.0044 - k, 0.0005))
    # the lines he is drawn with: where the swell of the forearm ends, along the underside, the fold at the elbow
    uz = np.stack([u, z], 1)
    for pts, wd, on in (([(0.040, 1.480), (0.060, 1.443), (0.054, 1.396)], 0.003, w > 0.25),
                        ([(0.250, 1.648), (0.270, 1.580), (0.290, 1.565), (0.334, 1.592)], 0.0034, w > 0.05),
                        ([(-0.128, 1.462), (-0.108, 1.484), (-0.070, 1.492)], 0.0026, w > 0.3),
                        ([(-0.108, 1.452), (-0.098, 1.468), (-0.074, 1.476)], 0.0022, w > 0.3)):
        d = np.min([seg2(uz, np.array(p), np.array(q)) for p, q in zip(pts, pts[1:])], 0)
        c.lay('line', on * edge(d - wd * 0.7, 0.0008))
    return c.a


def paint_xhand(P, cr):
    """The bandages: round the wrist, and two turns round each finger (aSEQ7_HEAD)."""
    k = cr(P)
    c = Coat(len(P), 'wrap')
    best, s = np.full(len(P), 9.0), np.zeros(len(P))
    for i, f in enumerate([XWRAP, *XFING]):
        d = tube(f).sd(*P.T)
        a, b = np.array(X(*f[0][:3])), np.array(X(*f[-1][:3]))
        t = (P - a) @ (b - a) / np.linalg.norm(b - a)
        m = d < best
        best[m], s[m] = d[m], (t / (0.040 if i == 0 else 0.062) + 0.35 + (0.5 * (P[:, 2] - 1.58) / 0.08 if i == 0 else 0))[m]
        if i:
            c.lay('wrap_dark', edge(d - 0.004, 0.001) * edge(P[:, 2] - np.interp(P[:, 0], *zip(*sorted((X(*q[:3])[0], q[2] - 0.45 * q[3]) for q in f))), 0.002))       # the shaded underside
    fr = s - np.floor(s)
    c.lay('wrap_line', edge(np.minimum(fr, 1 - fr) - 0.016, 0.008))
    c.lay('wrap_dark', edge(0.0012 - k, 0.0003))
    c.lay('wrap_line', edge(0.0034 - k, 0.0003))
    return c.a


# The light on his legs in gSEQ7_NINJA: the front of the left thigh down over the knee, its shin and foot; the right knee and instep.
# A skin of its own over the suit, for this clip alone (elsewhere he is drawn without).
LEG_LIT = [(1, (0.092, -0.085, 0.880), (0.050, 0.070, 0.115)), (1, (0.106, -0.075, 0.760), (0.026, 0.060, 0.110)), (1, (0.116, -0.080, 0.590), (0.030, 0.050, 0.034)), (1, (0.128, -0.020, 0.170), (0.020, 0.060, 0.090)),
           (1, (0.132, -0.130, 0.055), (0.046, 0.090, 0.040)), (-1, (0.110, -0.070, 0.590), (0.026, 0.050, 0.036)), (-1, (0.126, -0.090, 0.075), (0.022, 0.110, 0.040)),
           (-1, (0.104, -0.015, 0.210), (0.014, 0.050, 0.060))]


def leg_lit(P):
    return np.min([Ell((sx * c[0], c[1], c[2]), rr).sd(*P.T) for sx, c, rr in LEG_LIT], 0)


def leg_skin():
    F = body_field()
    F.d -= 0.0030
    hi = F.mesh('legs_hi')
    delete_verts(hi, leg_lit(verts_np(hi)) > 0.022)
    ob = lowpoly(hi, 'legs', 5000, symmetric=False)
    bpy.data.objects.remove(hi)
    return ob


def paint_legs(P, cr):
    c = Coat(len(P), 'suit')
    c.lay('suit_dark', smoothstep(1.16, 1.12, P[:, 2]) * 0.65)
    return c.lay('suit_hi', edge(leg_lit(P), 0.0012)).a


def collar(a, up):
    """The scarf as aSEQ7_HEAD has it: standing up round his chin like the collar of a coat, open a little in front of it."""
    c = math.cos(a)
    return (0.150 * math.sin(a), -0.058 - (0.158 if c > 0 else 0.150) * c - 0.018 * up * max(c, 0), 1.722 + 0.070 * up - 0.018 * c)


def collar_field():
    F = Field((-0.24, -0.30, 1.70), (0.24, 0.18, 1.98), 0.0050, reach=0.04)
    A = np.linspace(0, 2 * math.pi, 41)
    for up, r in ((0.0, 0.036), (0.45, 0.030), (0.75, 0.026), (1.25, 0.024)):
        F.add(Path([collar(a, up) for a in A], tuple(r for _ in A)), 0.022 if up not in (0.0, 0.75) else 0.003)
    return F


def paint_collar(P, cr):
    c = Coat(len(P), 'red')
    k = cr(P)
    x, y = P[:, 0], P[:, 1] + 0.058
    c.lay('red_dark', edge(np.hypot(x / 0.150, y / 0.158) - 0.90, 0.01))                                             # the inside of it
    c.lay('red_line', edge(0.0030 - k, 0.0004))
    return c.a


def cross_specs():
    return [('legs', leg_skin, 0, 0.7, paint_legs, w_body, 'body', False, 'cross'),
            ('arms', arms_field(), 5200, 0.9, paint_arms, one('chest'), 'body', False, 'cross'),
            ('collar', collar_field(), 1800, 0.9, paint_collar, w_scarf, 'body', False, 'cross'),
            ('xhand', xhand_field(), 3400, 1.25, paint_xhand, one('chest'), 'body', False, 'cross')]


# ---------------------------------------------------------------------------
# Colours of 1996 (aSEQ9, aSEQ12: the suit; gSEQ20, aSEQ11: the hands and the hilt)
# ---------------------------------------------------------------------------

class Coat(Paint):
    C = {k: ink(v) for k, v in dict(
        mus='#10104c', mus_hi='#1c2460', gap='#000a26', palm_lit='#b87a60',
        suit='#000b40', suit_lit='#00164c', suit_dark='#000430', suit_hi='#4a2468', line='#00000c', mask='#000008', eye='#e8180a',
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
    for ctr, r in ((tuple(SHO + V(0.040, -0.05, 0.095)), (0.150, 0.130, 0.092)), ((0.165, -0.150, 1.660), (0.075, 0.080, 0.048)), ((0.120, 0.185, 1.735), (0.085, 0.09, 0.060)),
                   ((0.112, -0.095, 0.90), (0.030, 0.050, 0.155)), ((0.120, -0.070, 0.575), (0.024, 0.040, 0.028)), ((0.145, 0.085, 0.43), (0.022, 0.040, 0.080)),
                   (tuple(SHO + D_ARM * 0.205 + V(0.035, -0.075, 0.035)), (0.060, 0.050, 0.030))):
        c.lay('suit_lit', edge(Ell(ctr, r).sd(x, y, z), 0.0016))
    # his back (aSEQ1_NINJA): the muscles are in the form (`body_field`) and the light finds them; here only what lies deep between
    # them goes darker, softly, and what swells a little paler
    b = smoothstep(0.0, 0.05, y)
    c.lay('mus_hi', b * smoothstep(-0.0004, -0.0030, k) * 0.55)
    c.lay('gap', b * smoothstep(0.0002, 0.0032, k) * 0.9)
    c.lay('suit_dark', edge(0.0016 - k, 0.0005))
    c.lay('line', edge(0.0046 - k, 0.0005))
    # the lines he is drawn with
    for pts, w, on in (([(0.150, -0.17, 1.548), (0.200, -0.14, 1.566), (0.245, -0.10, 1.620)], 0.0030, y < 0),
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
    e = np.stack([ax, u], 1)
    # (aSEQ14, aSEQ16: the whole front of the skull is light, up to the crown, and the cheeks; only a rim and the jaw are dark)
    half = np.interp(u, [-0.075, -0.045, 0.0, 0.05, 0.10, 0.130, 0.150], [0.018, 0.034, 0.060, 0.056, 0.047, 0.034, 0.012])
    c.lay('suit_hi', (f > -0.01) * edge(-0.034 - 0.25 * ax - u, 0.0012) * edge(ax - half, 0.0012))
    c.lay('suit_dark', (f > 0) * smoothstep(-0.066, -0.076, u))
    # black round the eyes, joined over the nose, running up and out to a point
    # (Round 21: a hollow in the round, seen as well from the side as from the front: broad, and up and back to a point at the temple)
    q = np.stack([ax, P[:, 1], P[:, 2]], 1)
    d = np.min([Ell(hd(0.040, 0.088, 0.000), (0.030, 0.045, 0.0215), EYE_R).sd(*q.T), Ell(hd(0.060, 0.066, 0.009), (0.025, 0.042, 0.0190), EYE_R).sd(*q.T),
                Ell(hd(0.074, 0.040, 0.021), (0.022, 0.036, 0.0080), EYE_R).sd(*q.T), seg2(e, np.array((0.0, -0.011)), np.array((0.024, -0.006))) - 0.0065], 0)
    c.lay('mask', (f > -0.01) * edge(d, 0.0009))
    on = f > 0.05
    for a, b, r in (((0.0045, 0.012), (0.030, 0.021), 0.0016), ((0.0040, 0.014), (0.0055, 0.026), 0.0013), ((0.010, 0.018), (0.013, 0.028), 0.0011),          # the scowl, and the skin pinched over the nose
                    ((0.006, -0.047), (0.011, -0.045), 0.0013)):
        c.lay('line', on * edge(seg2(e, np.array(a), np.array(b)) - r, 0.0006))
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
    c.lay('wrap_dark', edge(np.minimum(fr, 1 - fr) - 0.045, 0.012))
    c.lay('wrap_line', edge(np.minimum(fr, 1 - fr) - 0.018, 0.008))
    # the inside of the hand (gSEQ18, aSEQ11, aSEQ12): no bandage's turns there but the hand itself, drawn: the ball of the thumb
    # and the heel under the little finger, round and light, the pads under the fingers, the hollow in the middle and its lines
    s = HAND.k
    on = (n > 0.004) * edge(-(a - 0.002), 0.002) * edge(a - 0.168 * s, 0.002) * (~fing | (a < 0.150 * s))
    e2 = np.stack([a, t], 1) / s
    c.lay('wrap', on)

    def oval(at, r, deg, grow=0.0):
        q2 = e2 - np.array(at)
        ca, sa = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        u2, v2 = q2[:, 0] * ca + q2[:, 1] * sa, -q2[:, 0] * sa + q2[:, 1] * ca
        l = np.hypot(u2 / r[0], v2 / r[1])
        return (l - 1) * min(r) - grow
    thumb, heel = oval((0.066, 0.066), (0.074, 0.041), 14), oval((0.072, -0.074), (0.074, 0.036), -5)
    c.lay('wrap_dark', on * edge(oval((0.098, 0.004), (0.050, 0.034), 40), 0.004))                          # the hollow
    for d in (thumb, heel):
        c.lay('wrap', on * edge(d, 0.001))
        c.lay('wrap_line', on * edge(np.abs(d) - 0.0024, 0.0008) * (e2[:, 0] > 0.012))
        c.lay('palm_lit', on * edge(d + 0.0125, 0.0012))
    for f_ in HAND.FINGERS:
        b_, t_ = HAND.FINGERS[f_][:2]
        c.lay('palm_lit', on * edge(oval((b_ - 0.034, t_ * 0.98), (0.017, 0.026), 0), 0.0012))
    for pts in (((0.132, 0.112), (0.118, 0.060), (0.106, 0.012), (0.088, -0.026)), ((0.120, -0.112), (0.130, -0.060), (0.136, -0.015), (0.150, 0.030)), ((0.012, 0.018), (0.050, 0.014), (0.086, 0.022))):
        A = [np.array(p) for p in pts]
        c.lay('wrap_line', on * edge(np.min([seg2(e2, p, q3) for p, q3 in zip(A, A[1:])], 0) - 0.0021, 0.0008))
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
    n = 0.35 + 0.45 * smoothstep(-0.12, 0.08, P[:, 1])                       # (at the nape it goes with the head, on the chest it lies)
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
        ('drapea', ribbon('drapea', 0.090, 0.150, (100, 78), 1), 0, 0.5, paint_cloth, w_scarf, 'body', False, 'drape'),
        ('drapeb', ribbon('drapeb', 0.080, 0.140, (80, 104), -1), 0, 0.5, paint_cloth, w_scarf, 'body', False, 'drape'),
        ('knot', knot_field(), 1100, 0.6, paint_cloth, one('neck'), 'body', False, 'knot'),
        ('knota', ribbon('knota', 0.050, 0.066, (92, 74), 1), 0, 0.5, paint_cloth, one('neck'), 'body', False, 'knot'),
        ('knotb', ribbon('knotb', 0.036, 0.046, (88, 104), -1), 0, 0.5, paint_cloth, one('neck'), 'body', False, 'knot'),
        *sword_specs(),
        *cross_specs(),
    ]


def build_mesh(s, ar, size=SIZE, log=print):
    def under(P):
        """The sleeve inside the bandage: when the wrist turns it came out through the wrapping, so it is not there."""
        q = np.stack([np.abs(P[:, 0]), P[:, 1], P[:, 2]], 1) - np.array(tuple(WRI))
        d = np.array(tuple(D_FO))
        t = -(q @ d)
        return (t < WRAP - 0.040) & (np.linalg.norm(q + t[:, None] * d, axis=1) < 0.12)
    return assemble(NAME, ar, specs(), size, symmetric=('body', 'head'), hide={'body': under}, log=log)


# ---------------------------------------------------------------------------
# Clips, one for each group of pictures
# ---------------------------------------------------------------------------
from core3d.anim import Anim, add, blend, flow, layer, wave              # noqa: E402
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
    def low(up=0.07, down=0.07, fwd=0.06, out=0.02):
        """As all the pictures have him: the shoulders up and out, the head sunk between them and before them."""
        return {'locs': {'clavicle.L': (out, -0.01, up), 'clavicle.R': (-out, -0.01, up), 'neck': (0, -0.4 * fwd, -0.5 * down), 'head': (0, -0.6 * fwd, -0.5 * down)}}

    def hands(fL, pL, fR, pR):
        return P(fingL=fL, palmL=pL, fingR=fR, palmR=pR)
    OUTW = ((-6, 4, 6), (-22, -6, -4)) # all five stretched right out
    AIR = {'sword': 'back', 'drape': True}
    BACK, HELD = {'sword': 'back'}, {'sword': 'hand'}

    def clip(name, src, dur, fn, title, wind=(0, 0, 0), props=BACK, **kw):
        out.append(Anim(name, f'ninja/{src}', dur, fn, title=title, wind=windy(*wind, dur=dur, gust=0.22 if name == 'stand' else 0.45) if any(wind) else (0, 0, 0), props=props, **kw))

    def breath(a=1.0, n=1):
        """From the chest: it fills and the shoulders ride up on it."""
        def fn(t):
            w = 0.5 - 0.5 * math.cos(2 * math.pi * n * t)
            return P(chest=(-3.0 * a * w, 0, 0), spine=(1.0 * a * w, 0, 0), clavL=(0, -5 * a * w, 0), clavR=(0, -5 * a * w, 0), head=(1.6 * a * w, 0, 0), loc=(0, 0, 0.006 * a * w))
        return fn

    # --- aSEQ1_NINJA: upright over the city, seen from behind and from his right: the back broad, the head turned away
    # to his left, the arms hanging long and a little out from him, one leg behind the other. He breathes hard: the
    # chest fills, the shoulders come up and out and take the arms with them (pictures 10 to 15), and sink again.
    st = M(BASE, P(loc=(0, 0, -0.004), hips=(-1, 0, 50), spine=(-3, 0, -24), chest=(-2, 0, -25), neck=(2, 0, 20), head=(2, 0, 38),
                   ikL=(-0.140, -0.10, 0, 0, 40), ikR=(-0.140, 0.07, 0, 0, -30),          # (one leg before the other: a single column, as drawn)
                   hL=(0.175, -0.045, -0.600), hR=(0.175, -0.045, -0.600), elbowL=(0.9, 0.5, -0.1), elbowR=(0.9, 0.5, -0.1), clavL=(0, 2, 0), clavR=(0, 2, 0)))

    def heave(t):
        # in fast, held a moment, out slowly
        w = smoothstep(0.0, 0.36, t) * (1 - smoothstep(0.46, 1.0, t))
        p = M(st, P(hL=(0.175 + 0.055 * w, -0.045 + 0.02 * w, -0.600 + 0.018 * w), hR=(0.175 + 0.055 * w, -0.045 + 0.02 * w, -0.600 + 0.018 * w)))
        return add(p, P(chest=(-8.5 * w, 0, 0), spine=(2.5 * w, 0, 0), clavL=(0, -13 * w, 0), clavR=(0, -13 * w, 0), neck=(3 * w, 0, 0), head=(4 * w, 0, 0), loc=(0, 0, 0.010 * w)))
    clip('stand', 'aSEQ1_NINJA', 1.4, heave, 'Stands above the city, breathing hard', (-58, 0, -6), loop=True)

    # --- aSEQ7: arms folded: the pair sculpted for it (`cross_specs`); his own arms are drawn in to nothing at the
    # shoulders. The head turned away over his right shoulder, one foot out to the side ---
    cr = M(BASE, {'locs': {'chest': (0, 0, -0.075), 'neck': (0, 0, -0.012), 'head': (0, 0, -0.008), 'katana': (-0.072, 0, 0.154)}}, P(loc=(0.015, 0, -0.006), hips=(-1, 0, 0), spine=(-1, 0, 0), chest=(1, 0, 0), neck=(2, 0, -8), head=(4, 0, -12),
                   ikL=(0.150, -0.06, 0, 0, 22), ikR=(0.050, 0.05, 0, 0, 62), kneeL=(0.25, -1, 0), kneeR=(0.7, -1, 0),
                   scale={'upperarm.L': 0.001, 'upperarm.R': 0.001}))
    clip('cross', 'aSEQ7_BODY', 2.4, layer(lambda t: cr, breath(0.55)), 'Arms crossed', (30, 8, 10), loop=True, props={'sword': 'back', 'cross': True})

    # --- aSEQ22_NINJA: he walks off, fists swinging a little, the shoulders rolling ---
    wb = M(BASE, P(neck=(5, 0, 0), chest=(3, 0, 0)), low(0.06, 0.06, 0.05))
    wb.pop('ik'), wb.pop('ika')
    wcyc = gait(None, stride=0.50, lift=0.09, stance=0.58, bounce=0.012, drop=0.030, lean=5, twist=7, arm_swing=0.34, fore=0.12, reach=0.62, arm_lift=0.05, arm_out=0.24, toe_off=32, heel=-18, sway=0.018)

    def walk(t):
        p = add(wb, wcyc(t))
        for sd, sx in (('L', 1), ('R', -1)):
            p['ika'][sd]['pole'] = (0.8 * sx, 0.7, -0.1)
            p['ik'][sd]['pole'] = (0.10 * sx, -1, 0)
        return p
    clip('walk', 'aSEQ22_NINJA', 1.3, walk, 'Walks', (-40, 14, 0), loop=True)

    # --- aSEQ22_NINJA 1-4: on his way he has stopped and looks back over his left shoulder ---
    lb = M(BASE, P(loc=(0, 0, -0.01), hips=(2, 0, 34), spine=(3, 0, 10), chest=(3, 0, 12), neck=(2, 0, 14), head=(4, 0, 18), hL=(0.150, -0.08, -0.575), hR=(0.150, -0.08, -0.575), ikL=(0.0, -0.04, 0, 0, 16), ikR=(0.01, 0.06, 0, 0, 10)), low(0.0, -0.09, -0.02))
    clip('lookback', 'aSEQ22_NINJA', 4.0, layer(lambda t: lb, breath(0.7, 2), lambda t: P(head=(0, 0, 3 * wave(t)))), 'Looks back', (-46, 14, 2), loop=True)          # (the same wind as `walk`: scarf and sash blow to the right of the picture, and go on so when he sets off)

    # --- aSEQ6_LEGS: the left foot comes in heel first and stands, the right one passes, and he stops astride ---
    def stp(y, L, R, turn=0.0, z=0.0):
        # (1996 has his legs as two pillars, side by side, each upright over its foot: the thighs are hung wider than any hips)
        wide = lambda f: max(-0.24, min(0.24, 0.85 * (f[1] - y)))
        return M(BASE, P(loc=(0, y, z), hips=(3, 0, turn), ikL=L, ikR=R, kneeL=(0.1, -1, 0), kneeR=(0.1, -1, 0)), {'locs': {'thigh.L': (0, wide(L), 0), 'thigh.R': (0, wide(R), 0)}})
    stride = flow((0.00, stp(0.62, (0.0, 0.10, 0.09, -14), (0.0, 0.95, 0.03, 30), 0, -0.03), 'stop'),
                  (0.12, stp(0.38, (0.0, -0.08, 0.012, -9), (0.0, 0.95, 0.06, 44), -4, -0.05)),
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
                   hL=(0.175, -0.10, -0.56), hR=(0.175, -0.08, -0.575), elbowL=(1, 0.5, 0), elbowR=(1, 0.5, 0)), grip(FIST, REST), low())
    clip('crouch', 'aSEQ9_NINJA', 0.7, layer(lambda t: rd, breath(0.7)), 'Ready to jump', (28, 6, 14), loop=True)

    # --- aSEQ9_NINJA 5-18: down on his haunches, the elbows up behind him, and straight up out of the picture ---
    def squat(z, lean, hx, hy, hz, el, head=0):
        return M(rd, P(loc=(0, 0.05 + 0.10 * lean / 60, z), hips=(lean * 0.55, 0, 0), spine=(lean * 0.25, 0, 0), chest=(lean * 0.2, 0, 0), neck=(4, 0, 0), head=(-lean * 0.55 + head, 0, 0),
                       ikL=(0.06, -0.05, 0, 0, 10), ikR=(0.10, 0.02, 0, 0, 60), kneeL=(0.55, -1, 0), kneeR=(1.2, -0.7, 0), hL=(hx, hy, hz), hR=(hx, hy, hz), elbowL=el, elbowR=el))
    up = M(BASE, P(hips=(-3, 0, 0), chest=(-4, 0, 0), head=(-8, 0, 0), ikL=(-0.02, 0.05, 0.02, 48), ikR=(-0.03, 0.07, 0.16, 60), kneeL=(0.2, -1, 0), kneeR=(0.3, -1, 0),
                   hL=(0.22, -0.06, -0.53), hR=(0.22, -0.06, -0.53)))
    # (by the pictures: 0-3 he stands, 4-8 sinks and winds up, 9 pushes, 10 is off the ground, 11 out of the picture)
    leap = flow((0.00, rd, 'stop'), (0.20, rd, 'stop'), (0.26, squat(-0.10, 10, 0.17, -0.16, -0.40, (1, 0.45, 0.1))), (0.31, squat(-0.30, 30, 0.17, 0.00, -0.30, (0.9, 0.6, 0.9))),
                (0.38, squat(-0.46, 48, 0.17, 0.08, -0.12, (0.6, 1.5, 1.2))), (0.45, squat(-0.50, 54, 0.15, 0.10, 0.06, (0.35, 1.7, 1.3)), 'stop'),
                (0.515, squat(-0.34, 24, 0.27, -0.12, -0.46, (1, 0.6, 0.0), -4)), (0.56, M(up, P(rootloc=(0, 0, 0.40)))), (0.62, M(up, P(rootloc=(0, 0, 2.4)))), (1.0, M(up, P(rootloc=(0, 0, 11.0)))))
    clip('leap', 'aSEQ9_NINJA', 0.983, leap, 'Leaps', (26, 6, 18), events=[(0.53, 'jump')], blend=0.05)

    # --- aSEQ11_NINJA 1-4: shooting up, seen from in front (Round 21: UPRIGHT, not bent over at us). He is turned to his left, and
    # his face further still; the scarf hangs from the neck over the chest. Right elbow high and out, the hand down behind his hip;
    # left elbow high, the hand flung out to the side, its palm to us; the left thigh drawn up level, the right leg long and straight ---
    def slung(turn):
        """The sword slid down behind him until only the hilt stands over his shoulders, and turned upright by `turn` degrees."""
        return M(P(katana=(0, turn, 0)), {'locs': {'katana': (0.115 - 0.004 * turn, 0, -0.215), 'neck': (0.030, -0.030, -0.100), 'head': (0.030, -0.040, -0.090)}})
    tk = M(BASE, P(root=(0, 6, 24), hips=(0, 0, 10), spine=(3, 0, 3), chest=(8, 0, 2), neck=(10, 0, 6), head=(-9, 0, 8), clavL=(0, -26, 0), clavR=(0, -26, 0),
                   ikL=(-0.16, 0.10, 0.58, 56), ikR=(-0.05, 0.04, -0.04, 70), kneeL=(1.3, -0.9, 0.4), kneeR=(0.1, -1, 0),
                   hL=(0.31, -0.16, -0.13), hR=(0.15, 0.12, -0.40), elbowL=(1.0, 0.3, 1.1), elbowR=(1.0, 0.3, 1.0)),
           hands((1, -0.20, -0.10), (0.1, -1, -0.25), (-0.50, -0.05, -0.9), (0.1, 1, 0)), grip(OUTW, SPREAD), fan(HAND, 15, 11), low(0.12, 0.16, 0.09), slung(0))

    def bob(a, n=1):
        return lambda t: P(chest=(a * wave(t, n), 0.4 * a * wave(t, n, 0.3), 0), head=(-a * wave(t, n), 0, 0), ikL=(0, 0.012 * a * wave(t, n, 0.2), 0), ikR=(0, 0.010 * a * wave(t, n, 0.5), 0))
    clip('tuck', 'aSEQ11_NINJA', 0.9, layer(lambda t: tk, bob(1.6)), 'Shoots up', (-22, 6, -50), props=AIR, loop=True, floor=False)

    # --- aSEQ11_NINJA 5-24: he opens his arms and hangs in the air on them, the legs trailing away behind him ---
    # (the arms stretched all the way out, one level line across the picture; the hands in line with them, the palms away
    # from us and the thumbs down; `up` 0..1: the head goes slowly back until he looks up at where he is going)
    def wide(tilt, up, z=0.0, lift=0.0):
        return M(BASE, P(root=(0, 13, 20), hips=(0, 0, 10), spine=(5 - 3 * up, -10 + tilt, 2), chest=(8 - 5 * up, -11 + tilt, 0), neck=(10 - 8 * up, 0, 6), head=(-12 - 14 * up, 0, 8),
                         clavL=(0, -14, 0), clavR=(0, -14, 0),
                         ikL=(-0.12, 0.14, 0.04 + lift, 66), ikR=(0.13, 0.24, 0.02 + lift, 68), kneeL=(0.1, -1, 0), kneeR=(0.1, -1, 0),
                         hL=(0.70, 0.04, 0.17 + z), hR=(0.72, 0.02, -0.03 - z), elbowL=(0, 0.8, -0.6), elbowR=(0, 0.8, -0.6)),
                 hands((1, 0, 0.12 + z), (0, 1, 0), (1, 0, -0.06 - z), (0, 1, 0)), grip(OUTW), fan(HAND, 15, 11), low(0.10, 0.13, 0.08), slung(14))
    open1 = M(tk, P(hL=(0.50, -0.12, 0.02), hR=(0.34, -0.14, -0.40), ikL=(0.14, -0.22, 0.52, 58)), hands((1, 0, 0.15), (0.1, -1, -0.1), (0.10, -0.1, -1), (0, 1, 0)))
    open2 = M(tk, P(root=(0, 11, 20), hL=(0.60, -0.08, 0.10), hR=(0.54, -0.16, -0.26), ikL=(0.06, -0.04, 0.30, 60), ikR=(0.0, 0.18, 0.03, 66)), hands((1, 0, 0.3), (0, 1, 0), (0.8, -0.1, -0.7), (0, 1, 0)))
    fall = flow((0.0, tk, 'stop'), (0.05, open1), (0.11, open2), (0.20, wide(6, 0, 0.05)), (0.42, wide(4, 0.15, 0.03, 0.01)), (0.60, wide(3, 0.4, 0.0, 0.02)), (0.80, wide(2, 0.85, -0.01, 0.03)), (0.95, wide(1, 1.0, 0.0, 0.05)),
                (1.0, wide(0, 1.0, 0.03, 0.07), 'stop'))
    clip('fall', 'aSEQ11_NINJA', 2.5, fall, 'Opens his arms', (-24, 4, -34), props=AIR, blend=0.08, floor=False)

    # --- aSEQ11_NINJA 25-29 (and 30, 25 again): he loses it, looking up all the while. His arms are ONE straight line, a propeller
    # through the shoulders, and the chest turns with it (round 22; until then each arm went round by itself and the left hardly at
    # all). Where the right hand's end of it points, picture by picture: degrees out of the picture towards us, degrees up; the left
    # hand is always at the other end. And the right hand's fingers, its open palm huge at the lens ---
    arms = [((33, -33), (-1.0, 0, 0.25)),          # 24 low at the left, the left hand high at the right
            ((60, -36), (-1.0, 0, 0.45)),          # 25 lower, coming at us
            ((80, 6), (-0.7, 0, 0.75)),            # 26 straight at the lens
            ((56, 25), (-0.55, 0, 0.9)),           # 27 high at the left, the left hand low behind
            ((24, 6), (-0.9, 0, 0.5))]             # 28 level right across the picture

    def cyc(L, t):
        """Through the poses of the arms and round again, without a stop."""
        n, u = len(L), (t % 1.0) * len(L)
        i, u = int(u), u % 1.0
        a, b, c, d = (L[(i + k) % n] for k in (-1, 0, 1, 2))
        return [tuple(0.5 * (2 * q + (r - p) * u + (2 * p - 5 * q + 4 * r - s) * u * u + (3 * q - p - 3 * r + s) * u ** 3) for p, q, r, s in zip(a[j], b[j], c[j], d[j])) for j in range(len(L[0]))]

    def wheel(t):
        a = 2 * math.pi * t
        (out, up), fR = cyc(arms, t)
        # (the chest takes most of the turn, the arms the rest; both hands from the same two angles, opposite)
        yaw, roll = 6 + 0.72 * out, 0.62 * up
        p, q = math.radians(out - yaw), math.radians(up - roll)
        x, y, z = 0.725 * math.cos(p) * math.cos(q), 0.725 * math.sin(p) * math.cos(q), 0.725 * math.sin(q)
        o, u = math.radians(out), math.radians(up)
        fL = (0.35 + math.cos(o) * math.cos(u), 0.5 * math.sin(o) * math.cos(u), 0.45 - math.sin(u))
        # (the legs run: one thigh forward with its shin hanging, the other back with the heel kicked up behind)
        ly, ry = -math.cos(a + 0.5), math.cos(a + 0.5)
        lz, rz = 0.24 - 0.20 * math.sin(a + 0.5), 0.34 + 0.30 * math.sin(a + 0.5)
        turn = yaw - 58                                                       # (root and hips have turned him 58 already)
        return M(wide(0, 1.0), P(hR=(x, -y, z), hL=(x, y, -z), elbowR=(0.5, 0.5, -0.7), elbowL=(0.5, 0.5, -0.7), spine=(5, 0.4 * roll - 6, 0.4 * turn), chest=(5, 0.6 * roll - 8, 0.6 * turn),
                                 neck=(2, 0, -0.35 * turn), head=(-26, 0, -0.35 * turn + 4),
                                 ikL=(-0.08 - 0.42 * ly, 0.10, lz, 46 + 20 * ly, 50), ikR=(0.16 + 0.42 * ry, 0.14, rz, 46 + 20 * ry, -50), kneeL=(1, -0.7, 0), kneeR=(-1, -0.7, 0), root=(2, 14, 6), hips=(5, 0, 52)),
                 hands(fL, (0, 1, 0.1), (-fR[0], fR[1], fR[2]), (0, -1, 0.1)), grip(OUTW), fan(HAND, 15, 19))
    clip('tumble', 'aSEQ11_NINJA', 0.533, wheel, 'Wheels his arms', (-22, 0, -24), props=AIR, loop=True, blend=0.08, floor=False)

    # --- aSEQ12_NINJA: in head first, flat on his face with one leg in the air, up on his haunches, and: come here ---
    def dive(l=0.0):
        return M(BASE, P(root=(0, 180, 0), rootloc=(0, 0, 2.10 - 0.10 * l), hips=(2, 0, 0), neck=(-6, 0, 0), head=(-10, 0, 0), ikL=(-0.03, -0.02 * l, 0.02 + 0.10 * l, 50), ikR=(-0.03, -0.20 * l, 0.06 + 0.42 * l, 50),
                         kneeR=(0.5, -1, 0), hL=(0.20 + 0.12 * l, -0.10 - 0.12 * l, -0.50 + 0.25 * l), hR=(0.20 + 0.12 * l, -0.10 - 0.12 * l, -0.50 + 0.25 * l)), grip(FIST if l < 1.2 else SPREAD))
    # (pictures 11-26: not a man lying down but a PILE: the shoulders flat on the ground, broad, the scarf a lump in the
    # middle with the eyes looking out over it, the two open hands standing up right behind the shoulders, one foot sticking
    # up from somewhere at the back. The page squashes it as it hits, see shots/alley.ts)
    flat_ = M(BASE, P(root=(90, 0, 0), rootloc=(0, 1.70, 0.08), hips=(-16, 0, 0), spine=(-2, 0, 0), chest=(4, 0, 0), neck=(-20, 0, 0), head=(-52, 0, 0), clavL=(0, -6, 0), clavR=(0, -6, 0),
                      ikL=(0.0, 0.50, 0.56, 62), ikR=(0.16, 0.10, 0.10, 66), kneeL=(0.1, -1, 0), kneeR=(0.9, -0.5, 0),
                      hL=(0.25, 0.14, -0.14), hR=(0.25, 0.14, -0.14), elbowL=(1, -0.3, 0.1), elbowR=(1, -0.3, 0.1)),
              hands((0.15, 0, 1), (0, -1, 0), (0.05, 0, 1), (0, -1, 0)), grip(((10, 22, 20), (-14, 0, 6))), fan(HAND, 12), {'locs': {'head': (0, -0.02, -0.05)}})
    haunch = M(rd, P(root=(0, 0, 0), loc=(0, 0.20, -0.66), hips=(66, 0, 0), spine=(22, 0, 0), chest=(10, 0, 0), neck=(-14, 0, 0), head=(-66, 0, 0), ikL=(0.16, 0.02, 0, 0, 40), ikR=(0.10, -0.10, 0, 0, 34),
                     kneeL=(1.1, -0.6, 0), kneeR=(0.9, -0.8, 0), hL=(0.36, -0.12, -0.12), hR=(0.36, -0.12, -0.14), elbowL=(1, 0.4, -1.2), elbowR=(1, 0.4, -1.2)), hands((1, 0, 0.4), (0, 1, 0), (1, 0, 0.2), (0, 1, 0)), grip(OUTW), fan(HAND, 13))
    rise = M(rd, P(loc=(0, 0.04, -0.09), hips=(14, 0, 0), spine=(10, 0, 0), chest=(8, 0, 0), neck=(2, 0, 0), head=(-10, 0, 0), ikL=(0.07, 0.05, 0, 0, 34), ikR=(0.08, -0.10, 0, 0, 30),
                   hL=(0.14, -0.44, -0.24), hR=(0.14, -0.44, -0.24), elbowL=(1, 0.3, 0.3), elbowR=(1, 0.3, 0.3)), grip(FIST, HOOK), low(0.05, 0.10, 0.06, 0.0))

    def come(c, up=0.0):
        """The right hand at arm's length, open to us; the left one over his head. (Pictures 28-30: both sink a little into
        place; from 31 on nothing of him moves but the cloth.)"""
        return M(rd, P(loc=(0.10, 0.04, -0.08), hips=(-2, 5, 8), spine=(-4, -5, 4), chest=(2, -9, 6), neck=(14, 0, 0), head=(4, 6, -8), ikL=(0.02, 0.06, 0, 0, 24), ikR=(0.24, -0.14, 0, 0, 34),
                       clavL=(0, -24, 0), clavR=(0, -12, 0), hR=(0.40, -0.48, -0.12 + up), hL=(-0.30, -0.16, 0.44 + up), elbowR=(1, 0.2, -0.6), elbowL=(0.8, 0.0, 1)),
                 hands((-1, -0.30, 0.10 - 0.35 * c), (-0.1, -1, -0.45), (0.45, -0.1, 1), (0, -1, 0.05)), grip(((4 + 14 * c, 14 + 12 * c, 14 + 8 * c), (-6, 8, 10)), OUTW), fan(HAND, 21, 21), low(0.08, 0.10, 0.07))
    pic = 1 / 34
    land = flow((0.0, dive(0)), (8.2 * pic, dive(0)), (9.1 * pic, dive(1.0)), (9.9 * pic, dive(1.3)), (10.0 * pic, flat_, 'cut'), (25.0 * pic, flat_, 'stop'),
                (25.9 * pic, M(flat_, P(loc=(0, 0, 0.02), head=(-52, 0, 0))), 'stop'), (26.0 * pic, haunch, 'cut'), (26.7 * pic, haunch), (27.3 * pic, rise), (27.8 * pic, rise), (28.4 * pic, come(0, 0.05)), (30.5 * pic, come(0), 'stop'), (1.0, come(0), 'stop'))
    clip('land', 'aSEQ12_NINJA', 4.9, land, 'Lands', (44, 6, -26), events=[(0.276, 'impact')], blend=0.05)

    # --- aSEQ14: ready ---
    gd = M(rd, P(loc=(0, 0, -0.07), hips=(8, 0, -14), spine=(8, 0, 6), chest=(8, 0, 4), neck=(10, 0, 0), head=(-6, 0, 6), ikL=(0.04, -0.22, 0, 0, 6), ikR=(0.08, 0.22, 0.035, 8, 46),
                 hL=(0.05, -0.42, -0.16), hR=(0.10, -0.28, -0.26), elbowL=(1, 0.2, -0.4), elbowR=(1, 0.3, -0.3)))
    clip('guard', 'aSEQ14', 0.7, layer(lambda t: gd, breath(0.8)), 'Ready to fight', (26, 6, 8), loop=True)

    # --- aSEQ14, aSEQ16: he runs straight at us, UPRIGHT, the great shoulders up round his ears and the head sunk between
    # them. Six pictures: one fist comes forward before his belly, never higher than his ribs, its elbow wide; the other elbow
    # is up behind him, that forearm hanging; between, both fists pass his hips. The shoulders roll with the arms. ---
    # (the arm that is not back hangs from the great shoulder with its elbow DOWN and out beside the ribs: only the one behind has it up)
    fwd = (-0.03, -0.45, -0.20), (1.0, 0.1, -1.1)
    mid = (0.10, -0.30, -0.47), (1.0, 0.35, -0.7)
    aft = (0.22, 0.10, -0.26), (0.7, 0.6, 1.6)

    def charge(t):
        a = 2 * math.pi * t
        c, d = math.cos(a), math.sin(a)

        def arm(q):
            u = abs(q) ** 0.85
            e = fwd if q > 0 else aft
            return [tuple(m + (x - m) * u for m, x in zip(mid[i], e[i])) for i in (0, 1)]
        (hL, eL), (hR, eR) = arm(c), arm(-c)
        return M(BASE, P(loc=(0.014 * d, 0, -0.07 + 0.030 * math.cos(2 * a + 0.8)), hips=(6, 3 * d, 8 * c), spine=(4, 0, -6 * c), chest=(5, 4 * c, -15 * c), neck=(12, 0, 6 * c), head=(-20, -4 * c, 7 * c),
                         clavL=(0, -31 + 7 * c, 8 * c), clavR=(0, -31 - 7 * c, -8 * c), hL=hL, hR=hR, elbowL=eL, elbowR=eR,
                         ikL=(0, 0.36 * c, 0.10 + 0.26 * max(0, -c), 24 + 30 * max(c, 0)), ikR=(0, -0.36 * c, 0.10 + 0.26 * max(0, c), 24 + 30 * max(-c, 0))), low(0.15, 0.17, 0.12, 0.05))
    clip('charge', 'aSEQ14', 0.633, charge, 'Runs at him', (26, 22, 26), loop=True)

    # --- aSEQ16: nearer still: the shoulders round and sloping, the upper arms hanging from them, a fist before his belly, the
    # other drawn back with the elbow out behind and that shoulder up; the scarf's knot stands on the hood ---
    nfwd, nmid, naft = ((-0.20, -0.52, -0.17), (0.6, 0.3, -1.0)), ((-0.02, -0.24, -0.44), (0.6, 0.7, -0.5)), ((0.22, 0.10, -0.32), (0.6, 1.0, 0.3))

    def rush(t):
        a = 2 * math.pi * t
        c, d = math.cos(a), math.sin(a)

        def arm(q):
            u, e = abs(q) ** 0.85, nfwd if q > 0 else naft
            return [tuple(m + (x - m) * u for m, x in zip(nmid[i], e[i])) for i in (0, 1)]
        (hL, eL), (hR, eR) = arm(c), arm(-c)
        return M(charge(t), P(clavL=(0, -14 + 13 * c, 6 * c), clavR=(0, -14 - 13 * c, -6 * c), chest=(5, 5 * c, -10 * c), hL=hL, hR=hR, elbowL=eL, elbowR=eR), low(0.05, 0.17, 0.12, 0.0))
    clip('rush', 'aSEQ16', 0.633, rush, 'Runs at him, close', (2, 30, -50), loop=True, props={'sword': 'back', 'knot': True})

    # --- gSEQ18_ATTACK: the sword out level over his right shoulder, the left hand flung open at us ---
    # (the body it was made on: bent over at us)
    tk0 = M(BASE, P(root=(4, 9, 6), hips=(5, 0, 14), spine=(14, 0, 4), chest=(20, 0, 4), neck=(14, 0, 0), head=(-44, 4, -4), clavL=(0, -26, 0), clavR=(0, -26, 0),
                   ikL=(0.16, -0.30, 0.62, 58), ikR=(-0.03, 0.10, -0.02, 66), kneeL=(0.95, -1, 0.3), kneeR=(0.1, -1, 0),
                   hL=(0.36, -0.10, -0.22), hR=(0.30, -0.14, -0.36), elbowL=(1.0, 0.3, 1.1), elbowR=(1.0, 0.3, 1.0)),
           hands((1, 0.05, -0.30), (0, 1, 0.1), (-0.30, -0.10, -1), (0.1, 1, 0)), grip(OUTW, SPREAD), fan(HAND, 15, 11), low(0.12, 0.16, 0.09))
    d0 = M(tk0, P(ikL=(0.05, -0.24, 0.46, 40), ikR=(0.02, 0.26, 0.20, 60), hR=(0.16, 0.10, 0.30), hL=(0.22, -0.36, -0.20), elbowR=(1, -0.3, 0.6), blade=(0.10, 0.75, -0.66, 0, 0.6, 0.7),
                 head=(-10, 0, 0), chest=(8, 0, 10)), grip(HOOK, FIST))
    d1 = M(tk0, P(ikL=(0.05, -0.30, 0.50, 40), ikR=(0.02, 0.36, 0.28, 60), root=(-4, -6, 0), hips=(6, 0, 4), spine=(3, 0, -4), chest=(5, -6, -10), neck=(8, 0, 4), head=(-14, -4, 16), clavR=(0, -30, 0), clavL=(0, -20, -10),
                 hR=(-0.10, -0.16, 0.52), hL=(0.40, -0.52, 0.60), elbowR=(1, 0.0, 0.2), elbowL=(1, 0.2, -0.5), blade=(0.98, 0.10, -0.04, 0, 0.2, 1)),
           hands((0.10, -0.05, 1), (-0.05, -1, 0.25), (0, 0, 0), (0, -1, 0)), grip(OUTW, FIST), fan(HAND, 15), low(0.03, 0.10, 0.06))      # his left hand flat out against us, palm to us, fingers up; the right fist up on its wrist, the blade level
    d2 = M(d1, P(hL=(0.39, -0.56, 0.61), hR=(-0.11, -0.18, 0.52), chest=(8, -6, -13)))
    clip('draw', 'gSEQ18_ATTACK', 1.1, flow((0.0, d0, 'stop'), (0.10, d1), (1.0, d2, 'stop')), 'Leaps with the sword', (-24, 14, 20), props=HELD, blend=0.05, floor=False)

    # --- aSEQ19: the cut ---
    s0 = M(gd, P(chest=(0, 0, -34), hR=(0.10, 0.02, 0.44), hL=(0.10, -0.46, 0.0), elbowR=(1, 0.3, 0.2), blade=(0.2, 0.7, 0.68, 0, -0.7, 0.7)), grip(HOOK, FIST))
    s1 = M(gd, P(chest=(14, 0, 10), hips=(12, 0, 0), hR=(0.02, -0.60, 0.02), hL=(0.30, -0.10, -0.36), blade=(0.25, -0.95, 0.10, 0.1, 0, -1)), grip(HOOK, FIST))
    s2 = M(gd, P(chest=(20, 0, 42), hips=(16, 0, 10), hR=(-0.34, -0.36, -0.34), hL=(0.36, 0.10, -0.30), blade=(0.80, 0.20, -0.55, 0.3, 0.5, -0.8)), grip(HOOK, FIST))
    clip('slash', 'aSEQ19', 0.9, flow((0.0, s0, 'stop'), (0.28, s0, 'stop'), (0.40, s1), (0.50, s2), (0.75, s2, 'stop'), (1.0, s2, 'stop')), 'Slashes', (-20, 14, 4), props=HELD,
         events=[(0.36, 'slash')], blend=0.04)

    # --- gSEQ20_STAND: from behind: the hilt up in his right fist, the blade down across to the right, the left hand open ---
    rs = M(BASE, P(loc=(0.02, 0, -0.03), hips=(2, 0, -26), spine=(3, 4, -6), chest=(3, 7, -8), neck=(6, 0, 4), head=(6, 0, 2), ikL=(0.12, 0.06, 0, 0, 24), ikR=(0.10, -0.10, 0, 0, 28),
                   clavR=(0, -16, 0), hR=(0.22, -0.02, 0.28), elbowR=(1.0, 0.25, 0.0), hL=(0.52, -0.06, -0.22), elbowL=(0.5, 0.8, -0.2), hrotL=(-30, 0, 0), blade=(-0.72, 0.05, -0.70, -0.6, 0, 0.6)), grip(HOOK, FIST))
    clip('raise', 'gSEQ20_STAND', 2.0, layer(lambda t: rs, breath(0.9)), 'Raises the sword', (30, 8, 14), props={**HELD, 'sheath': False}, loop=True)          # (gSEQ20_STAND draws no sheath on his back)

    # ------------------------------------------------------------ for the game only (docs/the-game.md): no picture of 1996 has these
    # feet first under whatever is in the way, one leg drawn up, a hand on the ground behind him
    sl = M(BASE, P(loc=(0, 0.16, -0.70), hips=(-44, 0, -16), spine=(16, 0, 6), chest=(20, 0, 8), neck=(18, 0, 0), head=(10, 0, 4),
                   ikL=(0.03, -0.66, 0.03, -34, 6), ikR=(0.08, -0.20, 0.03, -8, 14), kneeL=(0.2, -0.6, 1), kneeR=(0.5, -0.5, 1),
                   hL=(0.30, 0.22, -0.46), elbowL=(1, 0.6, 0.2), hR=(0.14, -0.50, 0.0), elbowR=(1, 0.3, -0.4)), low(0.05, 0.05, 0.05), grip(FIST))
    clip('slide', 'game', 0.4, layer(lambda t: sl, lambda t: P(chest=(1.2 * wave(t), 0, 0), loc=(0, 0, 0.004 * wave(t, 2)))), 'Slides under', (10, 40, 10), loop=True, blend=0.06)

    # caught on something: thrown forward, the arms wheel, the feet hurry after
    def trip(t):
        k = math.sin(math.pi * min(1, t * 1.15)) ** 1.3
        a = 2 * math.pi * t * 1.6
        p = charge((t * 1.6) % 1.0)
        w = M(p, P(hL=(0.34, -0.42 * math.cos(a), 0.34 * math.sin(a)), hR=(0.34, 0.42 * math.cos(a), -0.34 * math.sin(a)), elbowL=(1, 0.3, -0.3), elbowR=(1, 0.3, -0.3)), grip(OUTW))
        return add(blend(p, w, min(1, k * 1.6)), P(loc=(0.05 * math.sin(a), 0, -0.10 * k), hips=(14 * k, 6 * math.sin(a) * k, 0), spine=(10 * k, 0, 0), head=(-16 * k, 0, 0)))
    clip('trip', 'game', 0.7, trip, 'Stumbles', (26, 22, 26), blend=0.05)

    order = ['stand', 'cross', 'walk', 'stride', 'lookback', 'crouch', 'leap', 'tuck', 'fall', 'tumble', 'land', 'guard', 'charge', 'rush', 'draw', 'slash', 'raise', 'slide', 'trip']
    return sorted(out, key=lambda a: order.index(a.name))
