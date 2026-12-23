"""The kid, made anew from the pictures of 1996 (raw/pictures aSEQ3_CHASE, aSEQ4_CHASE, aSEQ5_MKID, gSEQ22_LAYER1).

Measured on aSEQ5_MKID (where he is biggest, 95 rows) and aSEQ3_CHASE pictures 25-38 (his profile):

- two fifths of his height is head and hair; the face as wide as his shoulders, the hair a third wider;
- a yellow mop parted over his right eye, the fringe swept to his left, down to the tops of big round ears; when he
  runs it flies back in points (the ``flame``, a bone of its own);
- round white eyes close together, big black pupils, thin brows, a button of a nose, a mouth that opens to an O;
- a raspberry sweater, blue jeans, big fists, brown shoes as long as a third of him.

Local axes of the head: x his left, f the way he faces, u up; origin between the ears.
"""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from core3d.people import FIST, Hand, Paint, assemble, edge, fan, grip, ink, one, stroke
from core3d.rig import Skeleton, V
from core3d.sculpt import Box, Cone, Ell, Field, Fn, Path, smax, smoothstep

NAME = 'Kid'
TITLE = 'The kid'
DESCRIPTION = 'Out too late in 2035. Runs fast, but not fast enough.'
FPS = 60
SIZE = 2048

# ---------------------------------------------------------------------------
# Skeleton
# ---------------------------------------------------------------------------
HEAD0 = np.array([0.0, -0.030, 1.100])
SHO = V(0.128, 0.015, 0.795)
UP_ARM, FORE = 0.165, 0.160
DOWN = math.radians(42)
D_ARM = V(math.cos(DOWN), -0.05, -math.sin(DOWN)).normalized()
ELB = SHO + D_ARM * UP_ARM
D_FO = (D_ARM + V(0, -0.16, 0)).normalized()
WRI = ELB + D_FO * FORE
HAND = Hand(WRI, D_FO, k=0.60, fat=1.22)
EYE, EYE_R = (0.066, 0.116, 0.004), 0.069


def hd(x, f, u):
    return (HEAD0[0] + x, HEAD0[1] - f, HEAD0[2] + u)


def skeleton():
    s = Skeleton()
    s.add('root', (0, 0, 0), (0, 0, 0.12))
    s.bones['root'].deform = False
    s.add('hips', (0, 0.01, 0.50), (0, 0.012, 0.59), 'root')
    s.add('spine', (0, 0.012, 0.59), (0, 0.015, 0.69), 'hips')
    s.add('chest', (0, 0.015, 0.69), (0, 0.015, 0.83), 'spine')
    s.add('neck', (0, 0.015, 0.83), (0, 0.0, 0.905), 'chest')
    s.add('head', (0, 0.0, 0.905), (0, 0.0, 1.10), 'neck')
    s.add('jaw', hd(0, 0.0, -0.090), hd(0, 0.15, -0.180), 'head')
    s.add('flame', hd(0, -0.08, 0.06), hd(0, -0.30, 0.10), 'head')
    s.add('brow.L', hd(0.066, 0.12, 0.085), hd(0.066, 0.20, 0.085), 'head')
    s.add('eye.L', hd(*EYE), hd(EYE[0], EYE[1] + 0.09, EYE[2]), 'head')
    s.add('lid.L', hd(*EYE), hd(EYE[0], EYE[1], EYE[2] + 0.09), 'head')
    s.add('clavicle.L', (0.03, 0.01, 0.80), SHO, 'chest')
    s.add('upperarm.L', SHO, ELB, 'clavicle.L')
    s.add('forearm.L', ELB, WRI, 'upperarm.L')
    s.add('hand.L', WRI, HAND.pt(0.17), 'forearm.L')
    HAND.bones(s)
    hip, ankle = V(0.070, 0.010, 0.480), V(0.100, 0.015, 0.100)
    knee = hip.lerp(ankle, 0.5) + V(0, -0.02, 0)
    s.add('thigh.L', hip, knee, 'hips')
    s.add('shin.L', knee, ankle, 'thigh.L')
    s.add('foot.L', ankle, (0.108, -0.115, 0.045), 'shin.L')
    s.add('toe.L', (0.108, -0.115, 0.045), (0.112, -0.24, 0.045), 'foot.L')
    s.params = dict(hip_h=0.480, ankle_h=0.100, upper_arm=UP_ARM, forearm=FORE, belly=0.03, palm=tuple(HAND.n))
    return s


# ---------------------------------------------------------------------------
# Shapes
# ---------------------------------------------------------------------------
MOUTH_U = -0.122


def mouth_u(x):
    return MOUTH_U - 4.0 * x * x


def ear_frame():
    n = Vector((0.80, -0.60, 0.0)).normalized()
    up = Vector((0.10, 0.12, 1.0))
    up = (up - n * up.dot(n)).normalized()
    return Matrix((n, up.cross(n), up)).transposed(), n


EAR_R, EAR_N = ear_frame()
EAR = V(hd(0.196, -0.012, -0.070))


def head_field():
    F = Field((-0.27, -0.29, 0.78), (0.27, 0.24, 1.32), 0.0036, reach=0.05)
    F.add(Ell(hd(0, -0.010, 0.030), (0.182, 0.195, 0.188)))
    F.add(Ell(hd(0, 0.015, -0.070), (0.166, 0.168, 0.148)), 0.05)
    F.add(Ell(hd(0, 0.092, -0.168), (0.070, 0.066, 0.050)), 0.045)                      # chin
    F.add(Ell(hd(0.088, 0.108, -0.092), (0.066, 0.058, 0.056)), 0.030, sym=True)            # cheeks
    F.add(Cone((0, 0.022, 0.78), (0, 0.000, 0.93), 0.056, 0.058), 0.025)                    # neck
    F.add(Ell(hd(0, 0.196, -0.052), (0.031, 0.036, 0.027)), 0.014)                       # a button of a nose
    F.add(Cone(hd(0, 0.172, 0.030), hd(0, 0.186, -0.040), 0.012, 0.020), 0.020)
    F.cut(Ell(hd(0.013, 0.212, -0.074), (0.007, 0.010, 0.006)), 0.004, sym=True)
    F.cut(Ell(hd(EYE[0], 0.190, EYE[2]), (0.056, 0.040, 0.052)), 0.008, sym=True)
    # ears: round, standing out, hollow
    F.add(Ell(tuple(EAR), (0.018, 0.047, 0.060), EAR_R), 0.012, sym=True)
    F.cut(Ell(tuple(EAR + EAR_N * 0.020 + V(0, 0.002, 0.004)), (0.018, 0.031, 0.043), EAR_R), 0.006, sym=True)
    F.add(Ell(tuple(EAR + EAR_N * 0.006 + V(0.0, -0.006, -0.010)), (0.012, 0.014, 0.020), EAR_R), 0.006, sym=True)
    # mouth: a hollow, the slit that opens on it, soft lips
    F.cut(Ell(hd(0, 0.075, -0.126), (0.062, 0.078, 0.040)), 0.006)

    def slit(x, y, z):
        x, f, u = x - HEAD0[0], HEAD0[1] - y, z - HEAD0[2]
        return np.maximum(np.maximum(np.abs(u - mouth_u(x)) - 0.0038, np.abs(x) - 0.046), 0.08 - f)
    for s, r in ((1, 0.0095), (-1, 0.0105)):
        pts = [(x, front_y(F, x, HEAD0[2] + mouth_u(x) + s * 0.013) + 0.004, HEAD0[2] + mouth_u(x) + s * 0.0125) for x in np.linspace(-0.040, 0.040, 7)]
        F.add(Path(pts, tuple(r * (1 - 0.6 * abs(i - 3) / 3) for i in range(7))), 0.010)
    F.cut(Fn(slit, hd(-0.055, 0.24, -0.145), hd(0.055, 0.06, -0.110)), 0.0)
    return F


def front_y(F, x, z):
    ys = np.linspace(F.lo[1] + F.v, F.lo[1] + F.v * (F.n[1] - 2), 500)
    d = F.sample(np.stack([np.full(500, x), ys, np.full(500, z)], 1))
    return float(ys[np.argmax(d < 0)])


def hair_line(x, f):
    """How low the hair hangs at each place round the head: parted over his right eye."""
    th = np.degrees(np.arctan2(np.abs(x), f))
    front = np.interp(x, [-0.24, -0.19, -0.14, -0.095, -0.055, -0.01, 0.05, 0.11, 0.17, 0.24],
                      [-0.010, 0.020, 0.066, 0.118, 0.148, 0.134, 0.114, 0.090, 0.036, -0.010])
    side = np.interp(th, [60, 80, 95, 115, 140, 180], [0.010, -0.035, -0.028, -0.095, -0.140, -0.150])
    w = smoothstep(52, 74, th)
    return front * (1 - w) + side * w


def mop(x, y, z):
    x, f, u = np.broadcast_arrays(x - HEAD0[0], HEAD0[1] - y, z - HEAD0[2])
    az = np.arctan2(x + 0.03, f + 0.02)
    e = np.minimum(Ell((0, 0, 0.082), (0.264, 0.252, 0.190)).sd(x, f, u), 9)
    e2 = Ell((0, -0.030, 0.000), (0.252, 0.219, 0.168)).sd(x, f, u)
    h = np.clip(0.5 + 0.5 * (e2 - e) / 0.08, 0, 1)
    e = e2 * (1 - h) + e * h - 0.08 * h * (1 - h)
    # combed into locks: from the parting down and round
    comb = np.sin(9 * az + 2.2 * np.sin(5 * az) + 9 * (u - 0.05)) + 0.5 * np.sin(17 * az - 14 * u)
    e = e - 0.0048 * comb * (1 - smoothstep(0.15, 0.25, u))
    ragged = 0.014 * np.abs(np.sin(6.5 * az + 0.6)) - 0.006
    return smax(e, (hair_line(x, f) + ragged - u) * 0.80, 0.014)


def hair_field():
    F = Field((-0.30, -0.33, 0.90), (0.30, 0.28, 1.46), 0.0058, reach=0.05)
    F.add(Fn(mop, F.lo, F.lo + F.n * F.v))
    # the fringe, swept to his left, and the short side of the parting
    F.add(Path([hd(-0.050, 0.190, 0.186), hd(0.040, 0.214, 0.162), hd(0.115, 0.188, 0.122), hd(0.186, 0.115, 0.055)], (0.024, 0.042, 0.038, 0.010)), 0.022)
    F.add(Path([hd(-0.030, 0.202, 0.178), hd(0.070, 0.205, 0.155), hd(0.165, 0.140, 0.085)], (0.018, 0.030, 0.010)), 0.018)
    F.add(Path([hd(-0.060, 0.190, 0.180), hd(-0.120, 0.180, 0.125), hd(-0.182, 0.115, 0.045)], (0.018, 0.028, 0.008)), 0.020)
    F.cut(Ell(hd(0, 0.0, -0.030), (0.160, 0.165, 0.180)), 0.0)                       # hollow: it showed in his mouth
    # hairs that will not lie down, on the crown
    for x, f, dx, df, l, w in ((-0.050, 0.03, -0.055, 0.03, 0.060, 0.030), (-0.018, -0.02, 0.012, -0.05, 0.085, 0.022), (0.030, 0.00, 0.050, 0.00, 0.075, 0.026), (0.075, -0.05, 0.075, -0.05, 0.045, 0.030)):
        F.add(Path([hd(x, f, 0.215), hd(x + dx * 0.25, f + df * 0.25, 0.245 + l * 0.35), hd(x + dx, f + df, 0.245 + l)], (w, w * 0.55, 0.002)), 0.018)
    return F


def flame_field():
    """Flying locks: broad and flat where they leave the head, bent up or down to a point, no two alike."""
    F = Field((-0.30, -0.10, 0.88), (0.30, 0.56, 1.50), 0.0062, reach=0.04)
    # where from (x, u), where to (dx, back, du), how broad, how it bends
    for x, u, dx, l, du, w, b in ((0.03, 0.195, 0.05, 0.25, 0.085, 0.085, -0.030), (-0.10, 0.165, -0.06, 0.20, 0.070, 0.070, -0.030), (0.12, 0.140, 0.06, 0.21, 0.020, 0.075, 0.020),
                                  (-0.03, 0.095, -0.02, 0.29, 0.020, 0.085, 0.030), (-0.15, 0.060, -0.05, 0.19, -0.010, 0.065, 0.024), (0.08, 0.030, 0.04, 0.26, -0.045, 0.080, 0.030),
                                  (-0.06, -0.020, -0.03, 0.22, -0.060, 0.070, 0.026), (0.15, -0.030, 0.03, 0.15, -0.050, 0.055, 0.016)):
        pts = [hd(x + dx * q * q, -0.09 - 1.22 * l * q, u + du * q * q + b * 4 * q * (1 - q)) for q in (0, 0.3, 0.6, 0.85, 1.0)]
        F.add(Path(pts, (w, w * 0.86, w * 0.52, w * 0.20, 0.002)), 0.020)
    return F


def sleeve_t(P):
    """Metres down the arm from the shoulder, along its bend."""
    a = (P - np.array(SHO)) @ np.array(D_ARM)
    b = (P - np.array(ELB)) @ np.array(D_FO)
    return np.where(a < UP_ARM, a, UP_ARM + np.maximum(b, 0))


def sweater_field():
    F = Field((-0.44, -0.20, 0.50), (0.44, 0.21, 0.90), 0.0055, reach=0.05)
    F.add(Ell((0, 0.012, 0.715), (0.150, 0.120, 0.165)))
    F.add(Ell((0, 0.008, 0.615), (0.168, 0.136, 0.110)), 0.05)
    F.add(Cone((0.04, 0.014, 0.800), tuple(SHO), 0.060, 0.062), 0.05, sym=True)
    F.add(Path([tuple(SHO), tuple(ELB), tuple(WRI + D_FO * 0.006)], (0.062, 0.057, 0.061)), 0.035, sym=True)
    F.add(Ell(tuple(WRI - D_FO * 0.040), (0.040, 0.063, 0.063), HAND.H), 0.02, sym=True)          # bunched over the cuff

    def folds(x, y, z):
        P = np.stack([v.ravel() for v in np.broadcast_arrays(np.abs(x), y, z)], 1)
        t = sleeve_t(P)
        q = P - np.array(SHO)
        a = np.arctan2(q[:, 1], q[:, 2] + 0.9 * q[:, 0])
        g = np.exp(-((t - UP_ARM) / 0.045)**2) + 0.8 * np.exp(-((t - 0.285) / 0.03)**2) + 0.45 * np.exp(-((t - 0.03) / 0.03)**2)
        s = np.sin(t * 190 + 1.6 * np.sin(a)) * g * (P[:, 0] > 0.10)
        s = s + 0.8 * np.sin(P[:, 2] * 120 + 6 * P[:, 0] + 2 * np.sin(9 * P[:, 0])) * np.exp(-((P[:, 2] - 0.60) / 0.035)**2) * (P[:, 0] < 0.17)
        return (0.0036 * s).reshape(np.broadcast(x, y, z).shape)
    F.warp(folds, F.lo, F.lo + F.n * F.v)
    # the hem and the cuffs end cleanly, a little hollow; a rolled collar
    F.cut(Fn(lambda x, y, z: np.maximum(z - 0.548 - 0.006 * np.cos(5 * np.arctan2(y, x)), np.abs(x) - 0.20), (-0.21, F.lo[1], F.lo[2]), (0.21, F.lo[1] + F.n[1] * F.v, 0.60)), 0.012)
    F.cut(Ell((0, 0.008, 0.520), (0.150, 0.118, 0.070)), 0.010)
    F.cut(Cone(tuple(WRI + D_FO * 0.03), tuple(WRI + D_FO * 0.10), 0.075, 0.09), 0.010, sym=True)

    def roll(x, y, z):
        r = np.hypot(x, (y - 0.010) * 1.02)
        zc = 0.858 + 0.18 * (y - 0.01)
        return np.hypot(r - 0.071, z - zc) - 0.0165
    F.cut(Cone((0, 0.012, 0.84), (0, 0.006, 0.92), 0.060, 0.070), 0.008)
    F.add(Fn(roll, (-0.11, -0.10, 0.81), (0.11, 0.12, 0.90)), 0.007)
    return F


def hand_field():
    lo, hi = HAND.bounds(back=0.16, pad=0.10)
    F = Field(lo, hi, 0.0036, reach=0.03)
    F.add(Cone(tuple(WRI - D_FO * 0.045), tuple(WRI + D_FO * 0.03), 0.034, 0.036))
    HAND.add_to(F)
    return F


def pants_field():
    F = Field((-0.23, -0.17, 0.07), (0.23, 0.18, 0.64), 0.0052, reach=0.04)
    F.add(Ell((0, 0.010, 0.545), (0.143, 0.113, 0.095)))
    F.add(Ell((0.055, 0.045, 0.505), (0.075, 0.076, 0.075)), 0.02, sym=True)
    F.add(Path([(0.072, 0.008, 0.490), (0.088, -0.008, 0.300), (0.098, 0.010, 0.170), (0.101, 0.010, 0.105)], (0.081, 0.070, 0.068, 0.082)), 0.018, sym=True)

    def folds(x, y, z):
        X = np.abs(x)
        a = np.arctan2(y, X - 0.09)
        g = lambda c, w: np.exp(-((z - c) / w)**2)
        return 0.0040 * np.sin(z * 150 + 1.8 * np.sin(a) + np.cos(2 * a)) * (g(0.295, 0.05) + 0.8 * g(0.15, 0.035) + 0.6 * g(0.45, 0.04))
    F.warp(folds, F.lo, F.lo + F.n * F.v)
    F.cut(Fn(lambda x, y, z: z - 0.098 + 0 * x, F.lo, (F.lo[0] + F.n[0] * F.v, F.lo[1] + F.n[1] * F.v, 0.098)), 0.006)
    F.cut(Cone((0.101, 0.010, 0.06), (0.100, 0.010, 0.140), 0.070, 0.040), 0.004, sym=True)
    return F


def shoe_field():
    F = Field((0.0, -0.32, -0.008), (0.22, 0.15, 0.19), 0.0046, reach=0.03)
    F.add(Ell((0.113, -0.170, 0.058), (0.082, 0.122, 0.078)))
    F.add(Ell((0.104, 0.018, 0.058), (0.066, 0.094, 0.066)), 0.03)
    F.add(Cone((0.103, -0.010, 0.07), (0.101, 0.012, 0.135), 0.064, 0.056), 0.03)
    F.cut(Path([(0.03, -0.085, 0.145), (0.075, -0.100, 0.153), (0.14, -0.100, 0.154), (0.19, -0.080, 0.14)], 0.010), 0.014)

    def sole(x, y, z):
        a = Ell((0.112, -0.165, 0), (0.089, 0.133, 1)).sd(x, y, 0 * z)
        b = Ell((0.104, 0.022, 0), (0.073, 0.101, 1)).sd(x, y, 0 * z)
        h = np.clip(0.5 + 0.5 * (b - a) / 0.05, 0, 1)
        return smax(b * (1 - h) + a * h - 0.05 * h * (1 - h), np.abs(z - 0.017) - 0.017, 0.006)
    F.cut(Fn(lambda x, y, z: z - 0.028 + 0 * x, (0.0, -0.32, -0.02), (0.22, 0.15, 0.028)), 0.0)
    F.add(Fn(sole, (0.0, -0.32, 0.0), (0.22, 0.15, 0.036)), 0.003)
    return F


def tongue_field():
    F = Field(hd(-0.06, 0.15, -0.185), hd(0.06, -0.02, -0.11), 0.0032, reach=0.02)
    F.add(Ell(hd(0, 0.070, -0.153), (0.040, 0.058, 0.016)))
    F.cut(Path([hd(0, 0.13, -0.134), hd(0, 0.03, -0.134)], 0.005), 0.007)
    return F


def teeth_field():
    F = Field(hd(-0.055, 0.17, -0.135), hd(0.055, 0.05, -0.095), 0.0026, reach=0.02)
    F.add(Path([hd(x, 0.146 - 9 * x * x, -0.110) for x in np.linspace(-0.036, 0.036, 7)], 0.0075))
    return F


def brow_field():
    F = Field(hd(0.0, 0.25, 0.04), hd(0.16, 0.10, 0.13), 0.0024, reach=0.02)
    f = _head()
    pts = [(x, front_y(f, x, HEAD0[2] + u) - 0.002, HEAD0[2] + u) for x, u in ((0.026, 0.092), (0.052, 0.094), (0.084, 0.083), (0.110, 0.066))]
    F.add(Path(pts, (0.0060, 0.0085, 0.0070, 0.0025)))
    return F


_HEAD = []


def _head():
    if not _HEAD:
        _HEAD.append(head_field())
    return _HEAD[0]


def ball(name, r, keep=None, seg=(24, 16)):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg[0], v_segments=seg[1], radius=r)
    if keep:
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not keep(v.co)], context='VERTS')
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def eyeball():
    ob = ball('eye', EYE_R)
    ob.data.transform(Matrix.Translation(hd(*EYE)) @ Matrix.Rotation(math.radians(90), 4, 'X'))
    return ob


def eyelid():
    """The upper half of a ball a little bigger than the eye, turned back up into the head: +X closes it."""
    ob = ball('lid', EYE_R + 0.0035, lambda c: c.z > -0.012)
    ob.data.transform(Matrix.Translation(hd(*EYE)) @ Matrix.Rotation(math.radians(-50), 4, 'X'))
    return ob


# ---------------------------------------------------------------------------
# Colours of 1996 (aSEQ5_MKID, aSEQ3_CHASE)
# ---------------------------------------------------------------------------

class Coat(Paint):
    C = {k: ink(v) for k, v in dict(
        skin='#cc7834', skin_lit='#e89850', skin_dark='#a0541c', line='#70340c', hair='#ffb600', hair_dark='#c47800', hair_line='#8a5600',
        sweat='#8a1838', sweat_dark='#5c0428', sweat_line='#34001a', jeans='#30506e', jeans_dark='#1c3654', jeans_line='#001e3c',
        shoe='#5e2806', shoe_dark='#3c1400', shoe_line='#1c0400', sole='#2c0e00', white='#e4ecd0', black='#040c10', brow='#3a1408',
        mouth='#100408', tongue='#8c1c08', tooth='#d8dcc0', lip='#8c3c20').items()}


def paint_head(P, cr):
    x, f, u = P[:, 0], HEAD0[1] - P[:, 1], P[:, 2] - HEAD0[2]
    ax, k = np.abs(x), cr(P)
    c = Coat(len(P), 'skin')
    c.lay('skin_lit', edge(np.sqrt(((ax - 0.105) / 0.042)**2 + ((u + 0.078) / 0.026)**2) * 0.03 - 0.03, 0.002) * (f > 0.05) * 0.8)
    c.lay('skin_lit', edge(np.sqrt((x / 0.019)**2 + ((u + 0.046) / 0.013)**2) * 0.015 - 0.015, 0.001) * (f > 0.19))
    c.lay('skin_dark', edge(u + 0.205 + 0.10 * f, 0.002))                                  # under the chin
    c.lay('skin_dark', edge(np.sqrt((x / 0.026)**2 + ((u + 0.079) / 0.010)**2) * 0.014 - 0.014, 0.001) * (f > 0.15))
    c.lay('line', edge(stroke(np.stack([ax, P[:, 1], P[:, 2]], 1), [hd(0.013, 0.215, -0.074), hd(0.016, 0.208, -0.075)], 0.006), 0.0008))
    # the hollow of the ear
    q = (np.stack([ax, P[:, 1], P[:, 2]], 1) - np.array(EAR)) @ np.array(EAR_R)
    r = np.sqrt((q[:, 1] / 0.047)**2 + (q[:, 2] / 0.060)**2)
    ear = (ax > 0.165) & (q[:, 0] > -0.004)
    c.lay('skin_dark', ear * edge((r - 0.70) * 0.05, 0.0012))
    c.lay('line', ear * edge(np.abs(r - 0.70) * 0.05 - 0.0016, 0.0008))
    # round the eyes, the lips, the mouth
    e = np.sqrt(((ax - EYE[0]) / 0.056)**2 + ((u - EYE[2]) / 0.052)**2)
    c.lay('skin_dark', (f > 0.09) * edge(np.abs(e - 1.03) * 0.054 - 0.0042, 0.0012))
    c.lay('line', (f > 0.09) * edge((e - 1.0) * 0.054, 0.0012))
    d = u - mouth_u(x)
    lips = np.maximum(np.abs(d) - 0.0165 * np.sqrt(np.clip(1 - (ax / 0.050)**2, 0, 1)), ax - 0.050)
    c.lay('lip', (f > 0.08) * edge(lips, 0.001) * 0.75)
    c.lay('mouth', (f > 0.05) * edge(np.maximum(np.abs(d) - 0.0050, ax - 0.047), 0.0008))
    c.lay('mouth', edge(Ell(hd(0, 0.075, -0.126), (0.0670, 0.0830, 0.0460)).sd(*P.T), 0.001))
    return c.a


def paint_hair(P, cr):
    k = cr(P)
    c = Coat(len(P), 'hair')
    c.lay('hair_dark', edge(0.0016 - k, 0.0004))
    c.lay('hair_line', edge(0.0040 - k, 0.0005) * 0.8)
    x, f, u = P[:, 0], HEAD0[1] - P[:, 1], P[:, 2] - HEAD0[2]
    c.lay('hair_dark', edge(u - hair_line(x, f) - 0.012, 0.002) * (np.hypot(x, f) < 0.25))
    for pts in ([hd(0.060, 0.22, 0.165), hd(0.105, 0.205, 0.140), hd(0.150, 0.165, 0.108)], [hd(-0.110, 0.19, 0.125), hd(-0.150, 0.155, 0.090)], [hd(0.02, 0.21, 0.19), hd(0.075, 0.19, 0.19)]):
        c.lay('hair_line', edge(stroke(P, pts, 0.030) + 0.0262, 0.0006) * (np.abs(f) > 0))
    return c.a


def paint_flame(P, cr):
    c = Coat(len(P), 'hair')
    return c.lay('hair_dark', edge(0.0035 - cr(P), 0.0005)).a


def paint_sweater(P, cr):
    k = cr(P)
    c = Coat(len(P), 'sweat')
    c.lay('sweat_dark', edge(0.0008 - k, 0.0003))
    c.lay('sweat_line', edge(0.0024 - k, 0.0003))
    Q = np.stack([np.abs(P[:, 0]), P[:, 1], P[:, 2]], 1)
    t = sleeve_t(Q)
    arm = Q[:, 0] > 0.15
    c.lay('sweat_line', arm * edge(np.abs(t - 0.293) - 0.0022, 0.0008))
    c.lay('sweat_line', (Q[:, 0] < 0.2) * edge(np.abs(P[:, 2] - 0.581) - 0.0018, 0.0008))
    r = np.hypot(P[:, 0], P[:, 1] - 0.010)
    c.lay('sweat_line', edge(np.abs(np.hypot(r - 0.071, P[:, 2] - 0.858 - 0.18 * (P[:, 1] - 0.01)) - 0.0195) - 0.0016, 0.0006) * (P[:, 2] < 0.87) * (r > 0.07))
    c.lay('sweat_line', edge(P[:, 2] - 0.552, 0.001) * (Q[:, 0] < 0.2))
    return c.a


def paint_hand(P, cr):
    k = cr(P)
    c = Coat(len(P), 'skin')
    c.lay('skin_dark', edge(0.0007 - k, 0.0002))
    return c.lay('line', edge(0.0019 - k, 0.0002)).a


def paint_pants(P, cr):
    k = cr(P)
    x, y, z = P.T
    ax = np.abs(x)
    c = Coat(len(P), 'jeans')
    c.lay('jeans_dark', edge(0.0007 - k, 0.0003))
    c.lay('jeans_line', edge(0.0022 - k, 0.0003))
    c.lay('jeans_line', edge(np.abs(z - 0.136 - 0.02 * np.sin(5 * y)) - 0.0018, 0.0007))                       # the turn-up
    c.lay('jeans_line', (z > 0.42) * (y < 0) * edge(np.abs(ax - 0.004) - 0.0014, 0.0006))                          # fly
    c.lay('jeans_line', (y < 0.02) * edge(np.abs(np.hypot(ax - 0.150, z - 0.575) - 0.075) - 0.0016, 0.0006) * (z > 0.49))    # pockets
    c.lay('jeans_line', edge(np.abs(y - 0.010) - 0.0012, 0.0006) * (ax > 0.11) * (z < 0.5) * 0.8)                   # the seam down the side
    c.lay('black', edge(np.hypot(ax - 0.101, y - 0.010) - 0.064, 0.001) * (z < 0.118))
    return c.a


def paint_shoe(P, cr):
    x, y, z = P.T
    c = Coat(len(P), 'shoe')
    c.lay('shoe_dark', edge(0.0012 - cr(P), 0.0004) * (z > 0.036))
    c.lay('shoe_line', (z > 0.036) * edge(np.abs(y + 0.140 - 5.5 * (x - 0.112)**2) - 0.0022, 0.0007))              # the toecap
    for i in range(3):
        yy = -0.105 + 0.026 * i
        c.lay('shoe_line', (z > 0.09) * edge(np.maximum(np.abs(y - yy - 0.12 * np.abs(x - 0.108)) - 0.0026, np.abs(x - 0.108) - 0.032), 0.0006))
    c.lay('sole', edge(z - 0.0315))
    c.lay('shoe_line', edge(np.abs(z - 0.0325) - 0.0014, 0.0005))
    return c.a


def paint_eye(P, cr):
    d = P - np.array(hd(*EYE))
    a = np.degrees(np.arccos(np.clip(-d[:, 1] / np.linalg.norm(d, axis=1), -1, 1)))
    c = Coat(len(P), 'white').lay('black', edge(a - 25, 0.8))
    h = np.hypot(np.degrees(np.arctan2(d[:, 0], -d[:, 1])) + 8, np.degrees(np.arctan2(d[:, 2], -d[:, 1])) - 9)
    return c.lay('white', edge(h - 5.0, 0.6) * (d[:, 1] < 0)).a


def flat(name):
    return lambda P, cr: Coat(len(P), name).a


# ---------------------------------------------------------------------------
# Weights
# ---------------------------------------------------------------------------

def w_head(P):
    x, f, u = P[:, 0], HEAD0[1] - P[:, 1], P[:, 2] - HEAD0[2]
    ax = np.abs(x)
    hf, hu = 0.0, -0.090
    d = np.array([0.175 - hf, MOUTH_U - hu])
    d /= np.linalg.norm(d)
    s = (f - hf) * -d[1] + (u - hu) * d[0] + 4.0 * np.minimum(ax, 0.06)**2          # over (+) or under the line of the lips
    along = (f - hf) * d[0] + (u - hu) * d[1]
    out = np.maximum(np.maximum(ax - 0.049, 0) * 1.3, np.maximum(0.125 - along, 0) * 0.9)
    out = np.where(Ell(hd(0, 0.075, -0.126), (0.068, 0.082, 0.045)).sd(*P.T) < 0, 0.0, out)
    b = 0.0020 + out
    jaw = 1 - smoothstep(-b, b * 0.6, s)
    jaw *= smoothstep(-0.02, 0.06, along)
    # the lower lip hangs in a bow: its corners stay with the upper
    jaw *= 1 - 0.42 * np.clip(ax / 0.049, 0, 1)**3 * smoothstep(-0.050, -0.004, s) * (along > 0.05)
    jaw *= 1 - smoothstep(0.120, 0.165, ax)
    neck = 1 - smoothstep(0.850, 0.925, P[:, 2] + 0.35 * np.maximum(-(P[:, 1] + 0.02), 0) * -1 + 0.6 * np.maximum(np.hypot(x, P[:, 1]) - 0.07, 0))
    low = 1 - smoothstep(0.80, 0.85, P[:, 2])
    neck, jaw = neck * (1 - low), jaw * (1 - neck)
    return {'head': np.clip(1 - jaw - neck - low, 0, 1), 'jaw': jaw, 'neck': neck, 'chest': low * (1 - jaw)}


def w_sweater(P):
    z = P[:, 2]
    hips = (1 - smoothstep(0.55, 0.64, z)) * 0.75
    chest = smoothstep(0.65, 0.74, z)
    out = {'hips': hips, 'spine': (1 - hips) * (1 - chest), 'chest': (1 - hips) * chest}
    for sd in 'LR':
        sx = 1 if sd == 'L' else -1
        Q = np.stack([sx * P[:, 0], P[:, 1], z], 1)
        t = (Q - np.array(SHO)) @ np.array(D_ARM)
        r = Path([tuple(SHO), tuple(ELB), tuple(WRI + D_FO * 0.03)], 0.0).sd(*Q.T)
        on = smoothstep(-0.045, 0.040, t) * (Q[:, 0] > 0) * (1 - smoothstep(0.076, 0.100, r))
        cl = smoothstep(0.03, 0.11, Q[:, 0]) * smoothstep(0.72, 0.80, z) * (1 - on) * 0.6
        f = smoothstep(UP_ARM - 0.035, UP_ARM + 0.035, t)
        for k in ('hips', 'spine', 'chest'):
            out[k] = out[k] * (1 - on) * (1 - cl)
        out[f'clavicle.{sd}'], out[f'upperarm.{sd}'], out[f'forearm.{sd}'] = cl, on * (1 - f), on * f
    return out


def w_pants(P):
    x, y, z = P.T
    out = {'hips': np.zeros(len(P))}
    for sd in 'LR':
        X = x if sd == 'L' else -x
        m = smoothstep(-0.018, 0.018, X)
        th = 1 - smoothstep(0.43, 0.545, z + 0.35 * np.maximum(0.06 - X, 0))
        kn = 1 - smoothstep(0.255, 0.325, z)
        out['hips'] = out['hips'] + m * (1 - th)
        out[f'thigh.{sd}'], out[f'shin.{sd}'] = m * th * (1 - kn), m * th * kn
    return out


def w_shoe(P):
    toe = 1 - smoothstep(-0.150, -0.080, P[:, 1])
    return {'foot.L': 1 - toe, 'toe.L': toe}


def specs():
    return [
        ('head', _head(), 7000, 1.5, paint_head, w_head, 'body', False),
        ('hair', hair_field(), 5200, 1.0, paint_hair, one('head'), 'body', False),
        ('flame', flame_field(), 1500, 0.6, paint_flame, one('flame'), 'body', False),
        ('sweater', sweater_field(), 5200, 1.0, paint_sweater, w_sweater, 'body', False),
        ('hand', hand_field(), 3000, 1.1, paint_hand, HAND.weights, 'body', True),
        ('pants', pants_field(), 3600, 0.9, paint_pants, w_pants, 'body', False),
        ('shoe', shoe_field(), 1300, 1.0, paint_shoe, w_shoe, 'body', True),
        ('brow', brow_field(), 160, 1.0, flat('brow'), one('brow.L'), 'body', True),
        ('lid', eyelid, 0, 0.7, flat('skin'), one('lid.L'), 'mouth', True),
        ('eye', eyeball, 0, 1.6, paint_eye, one('eye.L'), 'mouth', True),
        ('tongue', tongue_field(), 300, 0.8, flat('tongue'), one('jaw'), 'mouth', False),
        ('teeth', teeth_field(), 300, 0.8, flat('tooth'), one('head'), 'mouth', False),
    ]


def build_mesh(s, ar, size=SIZE, log=print):
    _HEAD.clear()
    return assemble(NAME, ar, specs(), size, symmetric=('head', 'sweater', 'pants'), log=log)


# ---------------------------------------------------------------------------
# Clips, one for each group of pictures
# ---------------------------------------------------------------------------
from core3d.anim import Anim, add, blend, layer, wave                  # noqa: E402
from core3d.moves import M, P, lie_back, run                    # noqa: E402

SOFT = ((30, 46, 34), (8, 16, 20))
WIDE = ((4, 16, 16), (-10, 6, 10))


def face(jaw=6.0, brow=0.0, look=(0, 0), lid=0.0, worry=0.0):
    """``jaw`` degrees open, ``brow`` metres up, ``worry`` the inner ends of the brows up (degrees), ``look`` (up, to
    his left), ``lid`` 0 open .. 1 shut."""
    e = (-look[0], 0, look[1])
    return {'locs': {'brow.L': (0, 0, brow), 'brow.R': (0, 0, brow)}, 'jaw': (jaw, 0, 0), 'eye.L': e, 'eye.R': e,
            'brow.L': (0, worry, 0), 'brow.R': (0, -worry, 0), 'lid.L': (88 * lid, 0, 0), 'lid.R': (88 * lid, 0, 0)}


def hair(fly):
    return P(scale={'flame': 1.0 if fly else 0.01})


def anims(s):
    out = []
    BASE = M(P(ikL=(0.0, 0, 0, 0, 12), ikR=(0.0, 0, 0, 0, 12), kneeL=(0.35, -1, 0), kneeR=(0.35, -1, 0),
               elbowL=(0.7, 0.8, -0.1), elbowR=(0.7, 0.8, -0.1), hL=(0.10, -0.06, -0.27), hR=(0.10, -0.06, -0.27)), grip(SOFT), face(), hair(True))

    def clip(name, src, dur, fn, title, **kw):
        out.append(Anim(name, f'kid/{src}', dur, fn, title=title, **kw))

    def trail(t, a=1.0):
        """The hair bobs behind him as he runs, twice a stride."""
        return P(flame=(a * 9 * math.sin(4 * math.pi * t + 0.8), 0, a * 6 * math.sin(2 * math.pi * t)))

    # --- aSEQ3_CHASE 26-42: bent forward, the head up and out in front, fists pumping, the shoes flung out behind ---
    r = M(BASE, P(neck=(6, 0, 0), head=(-10, 0, 0)), grip(FIST), face(8, 0.004, (4, 0), 0, 14))
    r.pop('ik'), r.pop('ika')
    cyc = run(None, stride=0.86, lift=0.25, stance=0.27, bounce=0.045, drop=0.055, lean=30, twist=15, reach=0.33, arm_out=0.30, width=0.0, toe_off=62)
    pole = P(hL=(0, 0, 0), hR=(0, 0, 0), elbowL=(0.8, 0.9, 0.1), elbowR=(0.8, 0.9, 0.1))

    def sprint(t):
        p = add(r, cyc(t), trail(t))
        for sd in 'LR':
            p['ika'][sd]['pole'] = pole['ika'][sd]['pole']
        return p
    clip('run', 'aSEQ3_CHASE', 0.417, sprint, 'Runs', loop=True)

    # --- aSEQ3_CHASE 27-29: over the edge in a leap, one shoe out in front, sole showing, the other kicked up behind ---
    h = M(BASE, P(loc=(0, 0, 0.05), hips=(8, 0, -10), spine=(8, 0, 6), chest=(6, 0, 14), head=(-14, 0, -6),
                  ikL=(0.0, -0.33, 0.24, -38), ikR=(0.0, 0.30, 0.20, 66), hL=(0.16, 0.20, -0.14), hR=(0.10, -0.26, -0.04)), grip(FIST), face(12, 0.010, (4, 0), 0, 10))
    clip('hop', 'aSEQ3_CHASE', 0.6, layer(lambda t: h, lambda t: M(trail(t, 0.6), P(loc=(0, 0, 0.012 * wave(t)), chest=(2 * wave(t), 0, 0)))), 'Leaps', loop=True, blend=0.07)

    # --- aSEQ5_MKID: he leans back on the planks, worn out: the shoulders and both PALMS flat against them, arms spread, the
    # shoes braced in front. His head is turned to the mutant, over us at his right, and so are his eyes; mouth open, he
    # pants, one heave after the other: the chest fills, shoulders and head come up with it, and sink again ---
    # (the hair stands out a hand's breadth behind his shoulders: the neck brings the head forward, clear of the planks)
    c = M(BASE, P(loc=(0, 0.060, -0.050), hips=(-6, 0, 0), spine=(-1, 3, 0), chest=(4, 4, -3), neck=(17, 0, -4), head=(-24, -5, -8),
                  ikL=(0.05, -0.15, 0.015, -8, 20), ikR=(0.07, -0.12, 0.015, -8, 32), kneeL=(0.5, -1, 0), kneeR=(0.5, -1, 0),
                  clavL=(0, -8, 0), clavR=(0, -10, 0), hL=(0.300, 0.075, -0.03), hR=(0.285, 0.070, 0.07), elbowL=(0, 0.3, -1), elbowR=(0, 0.3, -1),
                  fingL=(1, 0.12, 0.10), palmL=(0, 1, 0), fingR=(0.8, 0.12, 0.65), palmR=(0, 1, 0)),
          grip(((-4, 6, 8), (-12, 2, 4))), fan(HAND, 12), face(18, 0.012, (16, -20), 0, 20), hair(False))

    def pant(t):
        """In through the open mouth, quicker than out."""
        w = 0.5 - 0.5 * math.cos(2 * math.pi * (t ** 0.8))
        return M(P(chest=(-6.5 * w, 0, 0), spine=(2.0 * w, 0, 0), neck=(1.5 * w, 0, 0), head=(-1.5 * w, 0, 1.5 * w), clavL=(0, -9 * w, 0), clavR=(0, -9 * w, 0), loc=(0, 0, 0.007 * w)), {'jaw': (9 * w, 0, 0)})
    clip('cornered', 'aSEQ5_MKID', 0.8, layer(lambda t: c, pant), 'Cornered at the fence', loop=True, events=[(0.2, 'scream')])

    # --- aSEQ6_LEGS: down on his heels, small, the arms over his head ---
    d = M(BASE, P(loc=(0, 0.06, -0.235), hips=(30, 0, 0), spine=(16, 0, 0), chest=(12, 0, 0), neck=(8, 0, 0), head=(8, 0, 0),
                  ikL=(0.04, 0.0, 0, 0, 16), ikR=(0.04, 0.03, 0, 0, 16), kneeL=(0.5, -1, 0.2), kneeR=(0.5, -1, 0.2),
                  hL=(0.115, -0.13, 0.24), hR=(0.115, -0.15, 0.22), elbowL=(1, -0.4, -0.2), elbowR=(1, -0.4, -0.2)), grip(SOFT), face(6, 0.004, (0, 0), 0.7, 10), hair(False))
    clip('cower', 'aSEQ6_LEGS', 0.8, layer(lambda t: d, lambda t: P(chest=(1.2 * math.sin(4 * math.pi * t), 0, 0), head=(1.4 * math.sin(6 * math.pi * t), 0, 0))), 'Cowers', loop=True)

    # --- gSEQ22_LAYER1: on his back, the soles towards us, arms out, palms up ---
    l = M(BASE, lie_back(s, hands=((0.92, 0.10, -0.10), (0.90, 0.10, 0.10)), head=(6, 0, 14), spread=0.07), grip(SOFT), face(7, 0.0, (0, 0), 1.0), hair(False))
    clip('lie', 'gSEQ22_BACK', 2.0, lambda t: l, 'Lies dead', loop=True)

    # --- aSEQ3_CHASE 25, 26: up on the edge, looking back over his shoulder ---
    a = M(BASE, P(loc=(0, 0, -0.03), hips=(8, 0, 0), spine=(6, 0, 4), chest=(6, 0, 8), head=(-8, 0, 30), hL=(0.22, -0.02, -0.20), hR=(0.20, -0.14, -0.18),
                  ikL=(0.02, 0.05, 0, 0, 14), ikR=(0.02, -0.08, 0, 0, 14)), grip(WIDE, FIST), face(9, 0.014, (0, 12), 0, 12))
    clip('afraid', 'aSEQ3_CHASE', 0.5, layer(lambda t: a, lambda t: M(trail(t, 0.4), P(chest=(1.6 * wave(t), 0, 0), loc=(0, 0, 0.004 * wave(t))))), 'Afraid', loop=True)

    # ------------------------------------------------------------ for the game only (docs/the-game.md): no picture of 1996 has these
    # he stands and waits, one hand on his hip, the weight on one leg, a foot tapping
    st = M(BASE, P(loc=(0.02, 0, -0.012), hips=(2, -3, 4), spine=(-1, 2, 0), chest=(-3, 2, 2), neck=(2, 0, 0), head=(-2, 3, 4),
                   ikL=(0.03, -0.02, 0, 0, 20), ikR=(0.06, 0.03, 0, 0, 34), hL=(0.10, -0.02, -0.21), elbowL=(1, 0.7, 0), hR=(0.10, -0.05, -0.27)), grip(FIST, SOFT), face(4, 0.006, (0, 0), 0, 4), hair(False))

    def fidget(t):
        w = wave(t)
        return M(P(chest=(1.4 * w, 0, 0), head=(-1.0 * w, 0, 5 * wave(t * 0.5)), loc=(0, 0, 0.004 * w), ikR=(0, 0, 0, -9 * max(0, wave(t, 4)))), trail(t, 0.25))
    clip('stand', 'game', 2.0, layer(lambda t: st, fidget), 'Waits', loop=True)

    # feet first under whatever is in the way: leaning far back, one leg stretched out ahead, one hand trailing on the ground
    sl = M(BASE, P(loc=(0, 0.10, -0.285), hips=(-46, 0, -10), spine=(10, 0, 4), chest=(16, 0, 6), neck=(16, 0, 0), head=(12, 0, 4),
                   ikL=(0.02, -0.30, 0.02, -34, 6), ikR=(0.05, -0.12, 0.03, -8, 12), kneeL=(0.2, -0.6, 1), kneeR=(0.4, -0.5, 1),
                   hL=(0.15, 0.12, -0.24), elbowL=(1, 0.6, 0.2), hR=(0.16, -0.16, 0.20), elbowR=(1, 0.2, -0.4)), grip(WIDE), face(12, 0.010, (6, 0), 0, 8), hair(True))
    clip('slide', 'game', 0.4, layer(lambda t: sl, lambda t: M(trail(t, 0.8), P(chest=(1.5 * wave(t), 0, 0), loc=(0, 0, 0.004 * wave(t, 2))))), 'Slides under', loop=True, blend=0.06)

    # his foot has caught on something: thrown forward, the arms wheel, the feet hurry after
    def trip(t):
        k = math.sin(math.pi * min(1, t * 1.15)) ** 1.3
        p = sprint((t * 2) % 1.0)
        a = 2 * math.pi * t * 1.6
        w = M(p, P(hL=(0.17, -0.20 * math.cos(a), 0.18 * math.sin(a) + 0.04), hR=(0.17, 0.20 * math.cos(a), -0.18 * math.sin(a) + 0.04)), grip(WIDE), face(20, 0.016, (8, 0), 0, 24))
        q = blend(p, w, min(1, k * 1.6))
        return add(q, P(loc=(0.03 * math.sin(a), 0, -0.05 * k), hips=(16 * k, 6 * math.sin(a) * k, 0), spine=(12 * k, 0, 0), head=(-20 * k, 0, 0)))
    clip('trip', 'game', 0.7, trip, 'Stumbles', blend=0.05)

    # both fists up, hopping from one foot to the other
    ch = M(BASE, P(hips=(-3, 0, 0), chest=(-6, 0, 0), head=(-6, 0, 0), clavL=(0, -16, 0), clavR=(0, -16, 0), hL=(0.13, -0.05, 0.24), hR=(0.13, -0.05, 0.24), elbowL=(1, -0.2, -0.3), elbowR=(1, -0.2, -0.3)), grip(FIST), face(16, 0.014, (0, 0), 0, 0), hair(False))

    def cheer(t):
        u = abs(math.sin(2 * math.pi * t))
        return add(ch, P(loc=(0, 0, 0.09 * u - 0.03), ikL=(0.02, 0, 0.10 * max(0, wave(t)), 20 * u), ikR=(0.02, 0, 0.10 * max(0, -wave(t)), 20 * u), chest=(0, 5 * wave(t), 0), head=(0, -5 * wave(t), 0)), trail(t, 0.7))
    clip('cheer', 'game', 0.7, cheer, 'Is glad', loop=True)
    order = ['run', 'hop', 'cornered', 'cower', 'lie', 'afraid', 'stand', 'slide', 'trip', 'cheer']
    return sorted(out, key=lambda a: order.index(a.name))
