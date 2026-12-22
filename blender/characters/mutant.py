"""The mutant, made anew from the pictures of 1996 (docs/frames/mutant).

Everything here was measured on the frames, not taken over from an earlier model:

- **head**: the profile of aANGRY (0398-0409) gives the outline from the side, aSEQ15 and aSEQ17 (0542, 0562) the
  widths from the front.  Local axes: x his left, f the way he faces, u up; origin in the middle of the skull.
- **body**: aSEQ13, gSEQ20 and aSEQ21 (0522, 0588, 0604): 2.2 m to the top of the hump, 60 % of it leg, 1.8 m across
  the shoulders, the small head hung in front of the chest inside a stand-up collar.
- **cuff**: on his LEFT wrist, a broad blue band with an oval dial (0522, 0284, 0616).

Pieces are signed distance fields (core3d.sculpt), meshed, brought down to the game's budget and painted by position
into one texture.  ``build_mesh`` makes the mesh, ``anims`` the clips.
"""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from core3d.rig import Skeleton, V
from core3d.sculpt import (Box, Cone, Ell, Field, Fn, Path, activate, apply_mod, lowpoly, np_image, set_weights, smax, smin,
                           smoothstep, tris, verts_np, dilate, islands_keep)

NAME = 'Mutant'
TITLE = 'The mutant'
DESCRIPTION = 'A giant under a blue helmet with a yellow face. Laughs a lot, until he stops.'
FPS = 60
SIZE = 2048

# ---------------------------------------------------------------------------
# Skeleton
# ---------------------------------------------------------------------------
HEAD0 = np.array([0.0, -0.30, 1.985])              # the middle of the skull
SHOULDER = V(0.60, 0.05, 1.87)
ARM_DOWN, ELBOW = math.radians(60), math.radians(16)
UP_ARM, FORE = 0.41, 0.40
HK = 1.42                                           # the hands are huge: everything of them in units of this
D_UP = V(math.cos(ARM_DOWN), 0, -math.sin(ARM_DOWN))
D_FO = (D_UP * math.cos(ELBOW) + V(0, -1, 0) * math.sin(ELBOW)).normalized()
ELB = SHOULDER + D_UP * UP_ARM
WRIST = ELB + D_FO * FORE
# the hand: d along it, t the thumb's side, n out of the palm (towards the body)
H_T = (V(0, -1, 0) - D_FO * V(0, -1, 0).dot(D_FO)).normalized()
H_N = D_FO.cross(H_T).normalized()
if H_N.x > 0:
    H_N = -H_N

FINGERS = {                                        # base along d, across t, fan (degrees), lengths, radii
    'index': (0.185, 0.093, 7, (0.078, 0.056, 0.046), (0.0315, 0.029, 0.027, 0.022)),
    'middle': (0.195, 0.031, 2, (0.084, 0.060, 0.048), (0.0325, 0.030, 0.028, 0.023)),
    'ring': (0.190, -0.032, -3, (0.080, 0.056, 0.046), (0.0315, 0.029, 0.027, 0.022)),
    'pinky': (0.172, -0.092, -9, (0.066, 0.048, 0.040), (0.0290, 0.027, 0.025, 0.021)),
}


def hd(x, f, u):
    """Head axes to armature space."""
    return (HEAD0[0] + x, HEAD0[1] - f, HEAD0[2] + u)


def hand_pt(d, t=0.0, n=0.0):
    return WRIST + (D_FO * d + H_T * t + H_N * n) * HK


def finger_points(name):
    b, t, fan, ls, _ = FINGERS[name]
    a = math.radians(fan)
    dr = (D_FO * math.cos(a) + H_T * math.sin(a)).normalized()
    pts = [hand_pt(b, t)]
    for i, l in enumerate(ls):
        c = math.radians((3, 12, 20)[i])               # a little curled at rest
        pts.append(pts[-1] + (dr * math.cos(c) + H_N * math.sin(c)) * l * HK)
    return pts


def thumb_points():
    p = hand_pt(0.055, 0.085, 0.015)
    out = [p]
    for l, w in ((0.075, (0.62, 0.72, 0.25)), (0.058, (0.78, 0.55, 0.30)), (0.046, (0.86, 0.40, 0.32))):
        d = (D_FO * w[0] + H_T * w[1] + H_N * w[2]).normalized()
        out.append(out[-1] + d * l * HK)
    return out


THUMB_R = tuple(r * HK for r in (0.040, 0.036, 0.033, 0.027))
for _k, _v in FINGERS.items():
    FINGERS[_k] = (*_v[:4], tuple(r * HK for r in _v[4]))


def skeleton():
    s = Skeleton()
    s.add('root', (0, 0, 0), (0, 0, 0.12))
    s.bones['root'].deform = False
    s.add('hips', (0, 0.02, 1.13), (0, 0.03, 1.31), 'root')
    s.add('spine', (0, 0.03, 1.31), (0, 0.045, 1.52), 'hips')
    s.add('chest', (0, 0.045, 1.52), (0, -0.05, 1.83), 'spine')
    joint = V(hd(0, -0.10, -0.078))
    s.add('neck', (0, -0.05, 1.83), joint, 'chest')
    s.add('head', joint, joint + V(0, 0, 0.22), 'neck')
    s.add('jaw', hd(0, -0.045, -0.062), hd(0, 0.10, -0.17), 'head')
    s.add('brow', hd(0, 0.06, 0.03), hd(0, 0.13, 0.03), 'head')
    s.add('eye.L', hd(0.044, 0.066, -0.006), hd(0.062, 0.120, -0.006), 'head')
    # the vest's front panels swing on the side seams: closed over the ribs, or thrown open (aSEQ15, aSEQ17)
    s.add('vest.L', (0.44, -0.02, 1.68), (0.20, -0.33, 1.68), 'chest')
    s.add('clavicle.L', (0.10, 0.02, 1.86), SHOULDER, 'chest')
    s.add('upperarm.L', SHOULDER, ELB, 'clavicle.L')
    s.add('forearm.L', ELB, WRIST, 'upperarm.L')
    s.add('hand.L', WRIST, hand_pt(0.17), 'forearm.L')
    flex = {}
    for f in FINGERS:
        p = finger_points(f)
        par = 'hand.L'
        for i in range(3):
            n = f'{f}{i + 1}.L'
            s.add(n, p[i], p[i + 1], par)
            par = n
            flex[n] = D_FO.cross(H_N).normalized()
    p = thumb_points()
    par = 'hand.L'
    for i in range(3):
        n = f'thumb{i + 1}.L'
        s.add(n, p[i], p[i + 1], par)
        par = n
        d = (p[i + 1] - p[i]).normalized()
        flex[n] = d.cross((H_N * 0.75 - H_T * 0.65).normalized()).normalized()
    for n in list(flex):
        a = flex[n]
        flex[n[:-1] + 'R'] = V(a.x, -a.y, -a.z)      # an axis of rotation mirrors as a pseudovector
    s.flex_axis = flex
    hip = V(0.125, 0.01, 1.08)
    ankle = V(0.205, 0.03, 0.135)
    knee = hip.lerp(ankle, 0.5) + V(0, -0.03, 0)
    s.add('thigh.L', hip, knee, 'hips')
    s.add('shin.L', knee, ankle, 'thigh.L')
    s.add('foot.L', ankle, (0.225, -0.19, 0.06), 'shin.L')
    s.add('toe.L', (0.225, -0.19, 0.06), (0.235, -0.42, 0.06), 'foot.L')
    s.params = dict(hip_h=1.08, ankle_h=0.135, upper_arm=UP_ARM, forearm=FORE, belly=0.18)
    return s


# ---------------------------------------------------------------------------
# Shapes
# ---------------------------------------------------------------------------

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


# aANGRY read off picture 0404 (0.95 mm to the pixel): how far the face reaches forward and the jaw back at each height
FACE_F = table([-0.200, -0.190, -0.171, -0.140, -0.100, -0.065, -0.040, -0.019, 0.010, 0.040],
               [0.092, 0.101, 0.108, 0.101, 0.096, 0.099, 0.104, 0.107, 0.116, 0.118])
FACE_B = table([-0.200, -0.190, -0.170, -0.1425, -0.125, -0.080, -0.040, 0.000, 0.040],
               [0.070, 0.058, 0.012, -0.040, -0.058, -0.066, -0.078, -0.105, -0.115])
FACE_W = table([-0.200, -0.190, -0.170, -0.150, -0.125, -0.100, -0.080, -0.040, 0.000, 0.040],
               [0.024, 0.027, 0.032, 0.043, 0.057, 0.067, 0.075, 0.084, 0.091, 0.092])


def face_loft(x, y, z):
    x, f, u = x - HEAD0[0], HEAD0[1] - y, z - HEAD0[2]
    a, b, w = FACE_F(u), FACE_B(u), FACE_W(u)
    c, d = (a + b) / 2, (a - b) / 2
    q = (f - c) / d
    w = w * (1 - 0.20 * smoothstep(0.05, 1.0, q))          # the muzzle is narrower than the jaw behind it
    r = (np.abs(x / w)**2.5 + np.abs(q)**2.5)**(1 / 2.5)
    R = np.sqrt(x * x + (f - c)**2)
    e = np.where(r > 1e-3, R * (1 - 1 / np.maximum(r, 1e-3)), -0.03) * 0.92
    return smax(e, np.maximum(u - 0.035, -0.192 - u), 0.012)


def mouth_u(x):
    """The line between the lips: down a little at the corners."""
    return -0.103 - 2.2 * x * x


LIP = (0.001, 0.0035, 0.0050, 0.0055, 0.0055, 0.0055, 0.0050, 0.0035, 0.001)


def head_field():
    F = Field(hd(-0.145, 0.0, -0.22) - np.array([0, 0.165, 0]), hd(0.145, 0.0, 0.15) + np.array([0, 0.165, 0]), 0.0021, reach=0.03)
    F.add(Ell(hd(0, -0.004, 0.014), (0.0925, 0.130, 0.116)))
    F.add(Fn(face_loft, hd(-0.1, 0.15, -0.21), hd(0.1, -0.13, 0.04)), 0.018)
    # brow: two heavy ridges low at the root of the nose, rising outwards over the eyes to a knob at the temple
    F.add(Path([hd(0.004, 0.121, -0.001), hd(0.024, 0.122, 0.005), hd(0.050, 0.108, 0.018), hd(0.075, 0.078, 0.030), hd(0.089, 0.040, 0.026)],
               (0.012, 0.0145, 0.0155, 0.0145, 0.010)), 0.010, sym=True)
    F.add(Ell(hd(0, 0.123, 0.006), (0.011, 0.011, 0.011)), 0.006)
    # cheekbones, long, running back towards the ears (the light wedge in aANGRY)
    F.add(Path([hd(0.030, 0.100, -0.036), hd(0.058, 0.082, -0.041), hd(0.080, 0.040, -0.040), hd(0.087, -0.005, -0.034)], (0.011, 0.0135, 0.0125, 0.008)), 0.014, sym=True)
    F.cut(Ell(hd(0.088, 0.030, -0.092), (0.018, 0.052, 0.034), None), 0.022, sym=True)
    # chin: a square block
    F.add(Box(hd(0, 0.086, -0.177), (0.0265, 0.023, 0.017), 0.010), 0.010)
    # sockets
    L = Vector((0.066, 0.072, 0.024)).normalized()        # along the eye, in armature axes (x, y back, z)
    N = Vector((0.55, -0.80, 0.0)).normalized()
    U = L.cross(N).normalized()
    N = U.cross(L).normalized()
    R = Matrix((L, N, U)).transposed()
    F.cut(Ell(hd(0.048, 0.092, -0.0095), (0.046, 0.042, 0.0160), R), 0.004, sym=True)
    # nose: a stub with two teardrop holes, the tip turned up (what is left of one: see the ghouls)
    F.add(Path([hd(0, 0.106, -0.020), hd(0, 0.119, -0.038), hd(0, 0.110, -0.054)], (0.007, 0.0095, 0.0105)), 0.012)
    F.cut(Path([hd(0.0040, 0.130, -0.034), hd(0.0085, 0.124, -0.051)], (0.0026, 0.0052)), 0.0025, sym=True)
    # brow creases, V up from the root of the nose; wrinkles at the temples
    F.cut(Path([hd(0.009, 0.133, 0.022), hd(0.026, 0.1275, 0.040), hd(0.044, 0.110, 0.060)], (0.0032, 0.0030, 0.0018)), 0.004, sym=True)
    for k, du in enumerate((0.050, 0.064)):
        F.add(Path([hd(0.066 - 0.004 * k, 0.087 - 0.010 * k, du), hd(0.084, 0.052 - 0.006 * k, du + 0.002), hd(0.092, 0.015, du - 0.006)], (0.0045, 0.0060, 0.0035)), 0.005, sym=True)
    # mouth: a hollow, and the slit of the lips that opens on it
    F.cut(Ell(hd(0, 0.040, -0.106), (0.040, 0.060, 0.026)), 0.004)

    def slit(x, y, z):
        x, f, u = x - HEAD0[0], HEAD0[1] - y, z - HEAD0[2]
        return np.maximum(np.maximum(np.abs(u - mouth_u(x)) - 0.0022, np.abs(x) - 0.037), 0.04 - f)
    F.add(Path([hd(x, FACE_F(-0.103) - 6.0 * x * x - 0.002, mouth_u(x) + 0.0075) for x in np.linspace(-0.034, 0.034, 9)], LIP), 0.007)
    F.add(Path([hd(x, FACE_F(-0.103) - 6.0 * x * x - 0.003, mouth_u(x) - 0.0080) for x in np.linspace(-0.033, 0.033, 9)], LIP), 0.007)
    F.cut(Fn(slit, hd(-0.045, 0.15, -0.115), hd(0.045, 0.03, -0.095)), 0.0)
    # ear discs: a thick ring with a sunk plate
    for sx in (1, -1):
        e = HEAD0 + np.array([0, 0.080, -0.008])

        def disc(x, y, z, sx=sx, r0=0.0, r1=0.050, x0=0.07, x1=0.121):
            q = np.sqrt((y - e[1])**2 + ((z - e[2]) / 1.06)**2)
            return smax(np.maximum(q - r1, r0 - q), np.maximum(x0 - sx * x, sx * x - x1), 0.007)
        lo, hi = (0.06, e[1] - 0.06, e[2] - 0.06), (0.128, e[1] + 0.06, e[2] + 0.06)
        if sx < 0:
            lo, hi = (-hi[0], lo[1], lo[2]), (-lo[0], hi[1], hi[2])
        F.add(Fn(disc, lo, hi), 0.002)
        F.cut(Fn(lambda x, y, z, sx=sx: disc(x, y, z, sx, 0.0, 0.0345, 0.104, 0.14), lo, hi), 0.002)
    return F


def front_y(F, x, z):
    """Where the field's surface is, looking at him from the front, at (x, z)."""
    ys = np.linspace(F.lo[1] + F.v, F.lo[1] + F.v * (F.n[1] - 2), 400)
    d = F.sample(np.stack([np.full(400, x), ys, np.full(400, z)], 1))
    i = np.argmax(d < 0)
    return float(ys[i])


def torso_field():
    F = Field((-0.47, -0.42, 1.0), (0.47, 0.46, 2.2), 0.0075, reach=0.06)
    F.add(Ell((0, 0.075, 1.68), (0.37, 0.265, 0.30)))
    F.add(Ell((0, 0.17, 1.82), (0.36, 0.17, 0.21)), 0.08)
    F.add(Ell((0, 0.030, 1.36), (0.195, 0.165, 0.25)), 0.09)
    F.add(Ell((0, 0.030, 1.17), (0.178, 0.140, 0.13)), 0.05)
    # neck and the muscles that run down from it to the shoulders
    F.add(Cone((0, -0.03, 1.80), hd(0, -0.055, -0.085), 0.125, 0.080), 0.05)
    F.add(Cone(hd(0.030, -0.085, -0.095), (0.33, 0.08, 1.90), 0.040, 0.10), 0.05, sym=True)
    F.add(Cone(hd(0.044, -0.055, -0.105), (0.035, -0.185, 1.80), 0.025, 0.020), 0.012, sym=True)
    # collar bones, chest
    F.add(Path([(0.035, -0.190, 1.795), (0.13, -0.190, 1.830), (0.26, -0.120, 1.865)], (0.020, 0.024, 0.026)), 0.018, sym=True)
    F.add(Ell((0.140, -0.165, 1.695), (0.152, 0.098, 0.108), (0, 0, 10)), 0.012, sym=True)
    F.cut(Path([(0, -0.285, 1.79), (0, -0.300, 1.70), (0, -0.270, 1.60)], 0.018), 0.022)
    base = Field((-0.47, -0.42, 1.0), (0.47, 0.46, 2.2), 0.0075)
    base.d = F.d.copy()

    def lump(x, z, r, k=0.006, inset=0.55):
        F.add(Ell((x, front_y(base, x, z) + r[1] * inset, z), r), k, sym=True)
    # the arch under the ribs, then the belly in pairs (0604: six, and two long ones at the bottom)
    lump(0.070, 1.540, (0.068, 0.034, 0.040))
    lump(0.058, 1.460, (0.057, 0.038, 0.038))
    lump(0.056, 1.380, (0.055, 0.038, 0.037))
    lump(0.050, 1.282, (0.049, 0.034, 0.056))
    for z, x in ((1.520, 0.190), (1.462, 0.172), (1.405, 0.158)):    # the saw of the ribs
        lump(x, z, (0.050, 0.036, 0.026), inset=0.6)
    lump(0.135, 1.300, (0.046, 0.034, 0.060), inset=0.7)
    F.cut(Fn(lambda x, y, z: z - 1.06, (-0.4, -0.4, 0.95), (0.4, 0.4, 1.06)), 0.0)
    return F


def arm_pt(t, o=0.0, f=0.0):
    """t metres down the upper arm, o outwards, f forwards."""
    out = V(-D_UP.z, 0, D_UP.x)
    return SHOULDER + D_UP * t + out * o + V(0, -1, 0) * f


def fore_pt(t, o=0.0, f=0.0):
    fw = (V(0, -1, 0) - D_FO * V(0, -1, 0).dot(D_FO)).normalized()
    return ELB + D_FO * t + fw.cross(D_FO).normalized() * (o if fw.cross(D_FO).x > 0 else -o) + fw * f


def frame(d, f):
    d, f = d.normalized(), (f - d * f.dot(d)).normalized()
    return Matrix((d, f, d.cross(f))).transposed()


def arm_field():
    F = Field((0.28, -0.36, 1.06), (1.20, 0.42, 2.19), 0.0075, reach=0.06)
    U, L = frame(D_UP, V(0, -1, 0)), frame(D_FO, V(0, -1, 0))
    F.add(Ell(arm_pt(0.03, 0.030), (0.245, 0.222, 0.195), U))                        # the shoulder: a boulder
    F.add(Ell(arm_pt(-0.02, 0.035, 0.05), (0.16, 0.17, 0.165), U), 0.05)
    F.add(Ell(arm_pt(0.290, -0.020, 0.080), (0.165, 0.140, 0.150), U), 0.008)          # biceps
    F.add(Ell(arm_pt(0.285, 0.035, -0.085), (0.190, 0.145, 0.155), U), 0.008)          # triceps
    F.add(Ell(arm_pt(0.310, 0.110, 0.010), (0.120, 0.085, 0.080), U), 0.008)          # between them, outside
    F.add(Ell(fore_pt(0.090, 0.045, 0.055), (0.155, 0.112, 0.112), L), 0.008)
    F.add(Ell(fore_pt(0.085, -0.035, -0.045), (0.150, 0.108, 0.108), L), 0.010)
    F.add(Cone(ELB, WRIST, 0.120, 0.085), 0.02)
    # the folds under the boulder's lower edge (0522, 0523)
    for f, a in ((0.13, 0.0), (0.05, 0.02), (-0.06, 0.01)):
        F.cut(Path([arm_pt(0.250, 0.13 - abs(f) * 0.5, f), arm_pt(0.175 + a, 0.20 - abs(f) * 0.35, f * 1.15)], (0.007, 0.003)), 0.010)
    return F


G_TOP, G_R0, G_R1 = 0.150, 0.186, 0.152                          # where the gauntlet begins on the forearm


def fan_field():
    """The gauntlet and hand (his left)."""
    P = [hand_pt(d, t, n) for d in (-0.21, 0.40) for t in (-0.16, 0.235) for n in (-0.155, 0.17)]
    lo, hi = np.min([tuple(p) for p in P], 0), np.max([tuple(p) for p in P], 0)
    F = Field(lo, hi, 0.0060, reach=0.05)
    H = Matrix((D_FO, H_T, H_N)).transposed()
    top = ELB + D_FO * G_TOP

    def bucket(x, y, z):
        q = [x - top.x, y - top.y, z - top.z]
        a = q[0] * D_FO.x + q[1] * D_FO.y + q[2] * D_FO.z
        t = q[0] * H_T.x + q[1] * H_T.y + q[2] * H_T.z
        n = q[0] * H_N.x + q[1] * H_N.y + q[2] * H_N.z
        w = np.clip(a / (FORE - G_TOP), 0, 1.2)
        r = G_R0 - (G_R0 - G_R1) * w + 0.010 * np.exp(-(a / 0.022)**2)
        e = np.sqrt((t / 1.04)**2 + (n / 0.93)**2) - r
        e = smax(e, np.maximum(-a, a - 0.30), 0.016)
        inner = np.maximum(np.sqrt(t * t + n * n) - (r - 0.022), a - 0.06)
        return smax(e, -inner, 0.006)
    F.add(Fn(bucket, lo, hi))
    F.add(Box(hand_pt(0.105, 0.0, 0.0), (0.145, 0.172, 0.084), 0.070, H), 0.045)
    F.add(Ell(hand_pt(0.065, 0.072, 0.030), (0.114, 0.072, 0.060), H), 0.028)          # the ball of the thumb
    F.add(Ell(hand_pt(0.085, -0.070, 0.026), (0.120, 0.064, 0.057), H), 0.028)
    for n, (b, t, fan, ls, rs) in FINGERS.items():
        p = finger_points(n)
        back = hand_pt(b - 0.07, t * 0.86, -0.012)
        F.add(Cone(tuple(back), tuple(p[0]), rs[0] * 0.9, rs[0]), 0.016)
        F.add(Ell(tuple(p[0] - H_N * 0.014), (0.048, 0.044, 0.043), H), 0.012)          # knuckles
        F.add(Path([tuple(q) for q in p], rs), 0.005)
    p = thumb_points()
    F.add(Path([tuple(q) for q in p], THUMB_R), 0.017)
    return F


CUFF_AT = 0.150


def cuff_field():
    """The bracelet: a broad band round the left wrist and an oval dial standing on its thumb side."""
    P = [hand_pt(d, t, n) for d in (-0.20, 0.06) for t in (-0.16, 0.20) for n in (-0.19, 0.16)]
    lo, hi = np.min([tuple(p) for p in P], 0), np.max([tuple(p) for p in P], 0)
    F = Field(lo, hi, 0.0048, reach=0.04)
    top = ELB + D_FO * G_TOP

    def band(x, y, z):
        q = [x - top.x, y - top.y, z - top.z]
        a = q[0] * D_FO.x + q[1] * D_FO.y + q[2] * D_FO.z
        t = q[0] * H_T.x + q[1] * H_T.y + q[2] * H_T.z
        n = q[0] * H_N.x + q[1] * H_N.y + q[2] * H_N.z
        r = G_R0 - (G_R0 - G_R1) * np.clip(a / (FORE - G_TOP), 0, 1.2)
        c = CUFF_AT
        rim = 0.008 * (np.exp(-((a - c + 0.078) / 0.012)**2) + np.exp(-((a - c - 0.078) / 0.012)**2))
        e = np.sqrt((t / 1.04)**2 + (n / 0.93)**2) - (r + 0.018 + rim)
        return smax(smax(e, np.abs(a - c) - 0.090, 0.008), -(e + 0.036), 0.005)
    F.add(Fn(band, lo, hi))
    N = (H_T * 0.86 - H_N * 0.51).normalized()               # which way the dial looks
    c = top + D_FO * CUFF_AT + N * 0.172
    A, B = D_FO, N.cross(D_FO).normalized()

    def dial(x, y, z, k=1.0, h0=-0.05, h1=0.040):
        q = [x - c.x, y - c.y, z - c.z]
        a = q[0] * A.x + q[1] * A.y + q[2] * A.z
        b = q[0] * B.x + q[1] * B.y + q[2] * B.z
        n = q[0] * N.x + q[1] * N.y + q[2] * N.z
        ra, rb = 0.112 - (1 - k), 0.082 - (1 - k)
        r = np.sqrt((a / ra)**2 + (b / rb)**2)
        R = np.sqrt(a * a + b * b)
        e = np.where(r > 1e-3, R * (1 - 1 / np.maximum(r, 1e-3)), -0.05)
        return smax(e, np.maximum(h0 - n, n - h1), 0.006)
    F.add(Fn(dial, lo, hi), 0.004)
    F.cut(Fn(lambda x, y, z: dial(x, y, z, 1 - 0.022, 0.014, 0.09), lo, hi), 0.003)
    return F, (c, A, B, N)


VEST_BOT = 1.325


def hull(x, y, z):
    """The barrel the vest hangs on."""
    e = Ell((0, 0.095, 1.885), (0.485, 0.335, 0.312)).sd(x, y, z)
    e = smin(e, Ell((0, 0.045, 1.655), (0.470, 0.385, 0.42)).sd(x, y, z), 0.10)
    q = np.sqrt((x / 0.435)**2 + ((y - 0.045) / 0.345)**2)
    skirt = np.maximum((q - 1) * 0.345 * 0.95, np.maximum(z - 1.60, 1.20 - z))
    return smin(e, skirt, 0.09)


def open_w(z):
    """Half the width of the open front at each height."""
    return np.interp(z, [1.30, 1.45, 1.65, 1.80, 1.95], [0.215, 0.185, 0.165, 0.160, 0.170])


COL = (0.0, -0.165)                                 # the axis the collar stands round


def collar(x, y, z):
    px, py = x - COL[0], y - COL[1] + 0.25 * (z - 1.95)
    r = np.sqrt(px * px + py * py)
    th = np.degrees(np.arctan2(np.abs(px), py))      # 0 behind him, 180 in front
    R = np.interp(z, [1.80, 1.92, 2.04, 2.16, 2.22], [0.165, 0.178, 0.205, 0.238, 0.262])
    top = np.interp(th, [0, 40, 75, 105, 130, 150], [2.195, 2.190, 2.150, 2.080, 1.985, 1.90])
    e = np.abs(r - R) - 0.017
    edge = np.maximum(z - top, (th - 138) * 0.0040)
    return smax(e, np.maximum(edge, 1.78 - z), 0.012)


def vest_field():
    F = Field((-0.56, -0.44, 1.26), (0.56, 0.50, 2.27), 0.0075, reach=0.06)
    lo, hi = F.lo, F.lo + F.n * F.v

    def shell(x, y, z):
        x, y, z = np.broadcast_arrays(x, y, z)
        seam = 0.010 * np.exp(-((z - 1.655) / 0.012)**2) + 0.006 * np.exp(-((z - VEST_BOT - 0.112) / 0.010)**2)
        e = hull(x, y, z) + seam
        # hung open: the front edges are cut straight down, and the head has room
        e = smax(e, -(e + 0.034), 0.006)
        e = smax(e, VEST_BOT + 0.05 * np.clip(-y / 0.3, -1, 1) * 0.4 - z, 0.014)
        front = np.maximum(np.abs(x) - open_w(z), y - 0.02)
        e = smax(e, -front, 0.014)
        return e
    F.add(Fn(shell, lo, hi))
    F.cut(Ell((0, -0.26, 1.96), (0.185, 0.235, 0.24)), 0.02)                      # room for the head and neck
    # armholes, round the boulders
    U = frame(D_UP, V(0, -1, 0))
    F.cut(Ell(arm_pt(0.05, 0.045), (0.265, 0.222, 0.205), U), 0.014, sym=True)
    F.cut(Ell(arm_pt(0.20, 0.0, 0.0), (0.26, 0.20, 0.19), U), 0.02, sym=True)
    F.add(Fn(collar, (-0.33, -0.44, 1.78), (0.33, 0.18, 2.22)), 0.010)
    # the collar's front corners fold over and hang as a point beside the jaw (0522, 0542)
    A, B, D = np.array([0.196, -0.215, 2.085]), np.array([0.236, -0.290, 1.990]), np.array([0.226, -0.345, 1.862])
    n = np.array([B[0], (B[1] - COL[1]) * 0.8, 0.10])
    n = n / np.linalg.norm(n)

    def flap(x, y, z):
        q = [x - B[0], y - B[1], z - B[2]]
        h = q[0] * n[0] + q[1] * n[1] + q[2] * n[2]
        a = Path([A, B, D], (0.046, 0.042, 0.004)).sd(x, y, z)
        return smax(a, np.abs(h + 0.35 * (q[2] / 0.12)**2 * 0.03) - 0.016, 0.012)
    F.add(Fn(flap, (0.10, -0.44, 1.82), (0.33, -0.16, 2.16)), 0.016, sym=True)
    return F


def pants_field():
    F = Field((-0.36, -0.24, 0.10), (0.36, 0.26, 1.27), 0.0070, reach=0.05)
    F.add(Ell((0, 0.030, 1.150), (0.212, 0.172, 0.15)))
    F.add(Ell((0.085, 0.085, 1.10), (0.105, 0.095, 0.115)), 0.03, sym=True)
    F.add(Path([(0.118, 0.010, 1.09), (0.150, -0.010, 0.84), (0.170, -0.020, 0.62)], (0.098, 0.076, 0.062)), 0.030, sym=True)
    F.add(Ell((0.168, -0.045, 0.61), (0.054, 0.046, 0.060)), 0.02, sym=True)               # knee
    F.add(Path([(0.170, -0.018, 0.62), (0.190, 0.022, 0.42), (0.202, 0.030, 0.27), (0.206, 0.018, 0.155)], (0.062, 0.057, 0.064, 0.132)), 0.02, sym=True)
    F.add(Path([(0, -0.140, 1.18), (0, -0.115, 1.05), (0, -0.02, 0.985)], (0.018, 0.024, 0.02)), 0.02)           # fly

    def folds(x, y, z):
        a = np.arctan2(y + 0.0, x - 0.18)
        g = lambda c, w: np.exp(-((z - c) / w)**2)
        s = np.sin(z * 95 + 2.4 * np.sin(a) + 1.1 * np.cos(2 * a))
        return 0.0055 * s * (g(0.60, 0.09) + 0.9 * g(0.24, 0.07) + 0.7 * g(0.98, 0.07))
    F.warp(folds, (0.0, -0.24, 0.1), (0.36, 0.26, 1.15), sym=False)
    F.warp(lambda x, y, z: folds(-x, y, z), (-0.36, -0.24, 0.1), (-0.0001, 0.26, 1.15))
    F.warp(lambda x, y, z: 0.007 * np.exp(-((z - 1.225) / 0.022)**2), (-0.3, -0.2, 1.15), (0.3, 0.25, 1.27))
    F.cut(Fn(lambda x, y, z: 1.250 + 0.06 * y - z, (-0.36, -0.24, 1.23), (0.36, 0.26, 1.28)), 0.006)
    # the hems: hollow bells over the boots
    F.cut(Fn(lambda x, y, z: z - 0.128, (-0.36, -0.24, 0.09), (0.36, 0.26, 0.128)), 0.004)
    F.cut(Cone((0.206, 0.024, 0.09), (0.204, 0.026, 0.20), 0.108, 0.050), 0.004, sym=True)
    return F


SHOE = 1.24                                        # how much bigger than first measured, about the ankle


def shoe_field():
    F = Field((-0.02, -0.52, -0.008), (0.45, 0.24, 0.30), 0.0060, reach=0.035)
    k = SHOE

    def at(x, y, z):
        return (0.212 + (x - 0.212) * k, 0.03 + (y - 0.03) * k, z * k)

    def ell(c, r):
        return Ell(at(*c), tuple(v * k for v in r))
    F.add(ell((0.232, -0.235, 0.066), (0.114, 0.155, 0.104)))                        # the great round toe
    F.add(ell((0.212, 0.026, 0.058), (0.080, 0.118, 0.076)), 0.03)
    F.add(Cone(at(0.206, 0.030, 0.05), at(0.205, 0.028, 0.105), 0.074 * k, 0.050 * k), 0.02)
    F.cut(Path([at(0.10, -0.075, 0.13), at(0.16, -0.095, 0.170), at(0.23, -0.100, 0.176), at(0.32, -0.075, 0.13)], 0.014), 0.016)

    def sole(x, y, z):
        a = Ell((*at(0.232, -0.225, 0)[:2], 0), (0.124 * k, 0.172 * k, 1)).sd(x, y, 0 * z)
        b = Ell((*at(0.212, 0.040, 0)[:2], 0), (0.090 * k, 0.128 * k, 1)).sd(x, y, 0 * z)
        return smax(smin(a, b, 0.06), np.abs(z - 0.022) - 0.022, 0.007)
    F.cut(Fn(lambda x, y, z: z - 0.040, (-0.02, -0.52, -0.02), (0.45, 0.24, 0.040)), 0.0)
    F.add(Fn(sole, (0.0, -0.51, 0.0), (0.44, 0.24, 0.044)), 0.003)
    return F


def sock_field():
    F = Field((0.10, -0.13, 0.07), (0.32, 0.15, 0.27), 0.0055, reach=0.03)
    F.add(Cone((0.206, 0.032, 0.10), (0.204, 0.030, 0.25), 0.088, 0.050))
    F.add(Ell((0.212, -0.050, 0.140), (0.052, 0.062, 0.044)), 0.02)                # the tongue
    return F


def mouth_fields():
    """Teeth (upper, lower) and tongue."""
    out = []
    for up in (True, False):
        F = Field(hd(-0.05, 0.11, -0.16), hd(0.05, -0.02, -0.06), 0.0016, reach=0.012)
        n = 6
        for i in range(-n, n + 1):
            x = i * 0.0063
            f = 0.0810 - 13.0 * x * x if up else 0.0765 - 14.0 * x * x
            u = mouth_u(x) + (0.0025 if up else -0.0055)
            h = 0.0092 - 0.0005 * abs(i) + (0.0010 if i % 2 else 0)
            F.add(Box(hd(x, f, u + (0.002 if up else -0.002)), (0.00295, 0.0045, h), 0.0022, (0, 0, -math.degrees(math.atan(26 * x)))), 0.0006)
        out.append(F)
    F = Field(hd(-0.035, 0.10, -0.145), hd(0.035, -0.03, -0.08), 0.0022, reach=0.02)
    F.add(Ell(hd(0, 0.030, -0.1195), (0.0235, 0.042, 0.0105)))
    F.cut(Path([hd(0, 0.075, -0.107), hd(0, 0.0, -0.107)], 0.0032), 0.005)
    out.append(F)
    return out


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


C = {k: ink(v) for k, v in dict(
    skin='#8a9040', skin_mid='#686414', skin_dark='#453c00', skin_line='#2a2000',
    yellow='#e2e200', orange='#b87400', orange_line='#5a3000',
    blue='#005a92', blue_mid='#00437a', blue_dark='#002c56', navy='#000c40', rim='#0a74b0',
    vest='#1a1840', vest_line='#06040f', band='#260a30', inside='#0c0818',
    glove='#4a525c', glove_mid='#353446', glove_line='#1c1628',
    pants='#04182e', pants_line='#000812', shoe='#74400e', shoe_dark='#4a2606', sole='#301804', sock='#6e8094',
    black='#000000', red='#c80c04', tooth='#8a9468', tooth_dark='#4c5438', tongue='#8c0800', tongue_lit='#c01404').items()}


class Coat:
    """Colours laid over one another by masks of 0..1."""

    def __init__(self, n, c):
        self.a = np.tile(C[c], (n, 1))

    def lay(self, c, m):
        m = np.clip(np.asarray(m, float), 0, 1)[:, None]
        self.a = self.a * (1 - m) + C[c] * m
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


YEL_W = table([-0.200, -0.158, -0.150, -0.125, -0.100, -0.075, -0.058, -0.046, -0.034, -0.026, -0.014, 0.000, 0.010, 0.022, 0.034, 0.060, 0.140],
              [0.0190, 0.0210, 0.0240, 0.0300, 0.0350, 0.0370, 0.0420, 0.0560, 0.0600, 0.0560, 0.0400, 0.0420, 0.0500, 0.0550, 0.0550, 0.0550, 0.0500])


def paint_head(P, cr):
    x, f, u = P[:, 0], HEAD0[1] - P[:, 1], P[:, 2] - HEAD0[2]
    ax = np.abs(x)
    k = cr(P)
    c = Coat(len(P), 'blue')
    # the back of the helmet a tone darker, along the S that aANGRY draws from the crown to behind the eye
    back = f - np.interp(u, [-0.2, -0.13, -0.06, -0.03, 0.02, 0.05, 0.09, 0.14], [0.040, 0.045, 0.062, 0.0, 0.034, 0.036, 0.018, -0.03])
    c.lay('blue_mid', edge(back, 0.0012) * (ax > 0.03))
    c.lay('blue_dark', edge(0.0022 - k, 0.0005) * 0.9)
    # the yellow
    yw = YEL_W(u)
    y = np.maximum(ax - yw, np.maximum(-0.050 - f + 6 * ax**2 * 3, -0.1585 - u))
    y = np.where(f < 0.0, np.maximum(y, -u), y)
    yel = edge(y)
    c.lay('yellow', yel)
    # orange shade: under the brow, beside the nose, round the mouth
    face = yel * (f > 0.05)
    side = np.interp(u, [-0.16, -0.12, -0.085, -0.055, -0.045], [0.013, 0.021, 0.022, 0.034, 0.060])
    c.lay('orange', face * edge(np.maximum(side - ax, np.maximum(u + 0.046, -0.150 - u))))
    c.lay('orange', face * edge(np.maximum(np.abs(u + 0.1165 - 9 * ax**2) - 0.0032, ax - 0.022)))                                  # under the lip
    c.lay('orange', face * edge(np.sqrt((x / 0.0135)**2 + ((u + 0.047) / 0.0120)**2) * 0.0125 - 0.0125))               # round the nostrils
    c.lay('orange', face * edge(np.maximum(np.maximum(ax * 0.36 - 0.0125 - u, u - (ax * 0.36 - 0.0035)), ax - 0.05)))  # under the brow
    c.lay('orange', face * edge(0.0018 - k, 0.0004) * (u > -0.09))
    Pm = np.stack([ax, P[:, 1], P[:, 2]], 1)
    lines = [([hd(0.008, 0.131, 0.021), hd(0.026, 0.1255, 0.040), hd(0.045, 0.109, 0.061)], (0.0016, 0.0013, 0.0004)),
             ([hd(0.018, 0.129, 0.022), hd(0.040, 0.117, 0.037), hd(0.056, 0.100, 0.048)], (0.0013, 0.0011, 0.0004)),
             ([hd(0.0, 0.134, 0.013), hd(0.012, 0.133, 0.012)], (0.0009, 0.0007))]
    for pts, r in lines:
        c.lay('orange_line', edge(stroke(Pm, pts, r) - 0.0002, 0.0005))
    c.lay('orange_line', edge(np.abs(y) - 0.0007, 0.0004) * 0.75 * (f > -0.05))
    # eyes: black hollows, drawn out to a point at the outside
    eye = Ell(hd(0.048, 0.092, -0.0095), (0.0475, 0.045, 0.0172), EYE_R).sd(Pm[:, 0], Pm[:, 1], Pm[:, 2])
    c.lay('black', edge(eye, 0.0005))
    c.lay('black', edge(stroke(Pm, [hd(0.060, 0.085, -0.004), hd(0.082, 0.045, 0.004), hd(0.090, 0.022, 0.012)], (0.012, 0.0065, 0.0005)), 0.0006))
    # nostrils, mouth
    c.lay('black', edge(stroke(Pm, [hd(0.0040, 0.130, -0.034), hd(0.0085, 0.124, -0.051)], (0.0032, 0.0060)), 0.0005))
    lip = np.maximum(np.abs(u - mouth_u(x)) - (0.0048 - 40 * np.maximum(ax - 0.028, 0)**2), ax - 0.0390)
    c.lay('black', edge(lip, 0.0005) * (f > 0.02))
    hollow = Ell(hd(0, 0.040, -0.106), (0.043, 0.0525, 0.029)).sd(P[:, 0], P[:, 1], P[:, 2])
    c.lay('black', edge(hollow, 0.0006))
    # chin cap
    c.lay('blue', edge(u + 0.1615) * (f > 0.05) * edge(ax - 0.026))
    c.lay('blue_dark', edge(np.abs(u + 0.1605) - 0.0011, 0.0004) * (f > 0.05) * (ax < 0.03))
    # ear discs
    q = np.sqrt((P[:, 1] - HEAD0[1] - 0.080)**2 + ((u + 0.008) / 1.06)**2)
    on = ax > 0.0965
    c.lay('blue', on * edge(q - 0.0515))
    c.lay('blue_dark', on * edge(q - 0.0350) * (ax < 0.119))
    c.lay('navy', on * edge(np.sqrt((P[:, 1] - HEAD0[1] - 0.088)**2 + ((u + 0.008) / 1.06)**2) - 0.0265) * (ax < 0.112))
    c.lay('navy', edge(np.abs(q - 0.0525) - 0.0010, 0.0004) * (ax > 0.080) * (ax < 0.102))
    return c.a


def _eye_frame():
    L = Vector((0.066, 0.072, 0.024)).normalized()
    N = Vector((0.55, -0.80, 0.0)).normalized()
    U = L.cross(N).normalized()
    return Matrix((L, U.cross(L).normalized(), U)).transposed()


EYE_R = _eye_frame()


def paint_skin(P, cr, lo=0.0012, hi=0.0042):
    c = Coat(len(P), 'skin')
    k = cr(P)
    c.lay('skin_mid', edge(lo - k, 0.0002))
    c.lay('skin_dark', edge((lo + hi) / 2 - k, 0.0002))
    c.lay('skin_line', edge(hi - k, 0.0003))
    return c, k


def paint_torso(P, cr):
    c, _ = paint_skin(P, cr)
    ax = np.abs(P[:, 0])
    Q = np.stack([ax, P[:, 1], P[:, 2]], 1)
    front = P[:, 1] < -0.05
    # the breastbone and the strokes across the pecs (0542)
    c.lay('skin_line', front * edge(np.abs(ax - 0.010 - 0.05 * np.maximum(1.66 - P[:, 2], 0)) - 0.0012, 0.0006) * (P[:, 2] > 1.63) * (P[:, 2] < 1.79))
    for pts in ([(0.23, -0.27, 1.700), (0.135, -0.32, 1.692)],):
        d = np.sqrt((ax - np.interp(ax, [pts[1][0], pts[0][0]], [pts[1][0], pts[0][0]]))**2 + (P[:, 2] - np.interp(ax, [pts[1][0], pts[0][0]], [pts[1][2], pts[0][2]]))**2)
        c.lay('skin_line', front * edge(d - 0.0016, 0.0006))
    # the throat lies in the shadow of the jaw
    t = np.hypot(P[:, 0], P[:, 1] + 0.17)
    c.lay('skin_mid', front * (P[:, 2] > 1.80) * edge(t - 0.10 - 0.4 * (P[:, 2] - 1.80), 0.002) * 0.9)
    return c.a


def paint_arm(P, cr):
    c, _ = paint_skin(P, cr, 0.0014, 0.0050)
    # the short dark stroke every picture has on his shoulder
    pts = [tuple(arm_pt(0.010, 0.235, 0.115)), tuple(arm_pt(0.035, 0.205, 0.165)), tuple(arm_pt(0.075, 0.165, 0.200))]
    c.lay('skin_dark', edge(stroke(P, pts, (0.010, 0.022, 0.010)) , 0.001) * edge(np.abs(((P - np.array(pts[1])) @ np.array(frame(D_UP, V(0, -1, 0)))[:, 0]) - 0.0) - 0.007, 0.001))
    return c.a


def paint_glove(P, cr):
    k = cr(P)
    c = Coat(len(P), 'glove')
    c.lay('glove_mid', edge(0.0008 - k, 0.0002))
    c.lay('glove_line', edge(0.0022 - k, 0.0002))
    a = (P - np.array(ELB + D_FO * G_TOP)) @ np.array(D_FO)
    c.lay('glove_line', edge(np.abs(a - 0.034) - 0.0022, 0.0008))
    r = np.linalg.norm((P - np.array(ELB)) - np.outer((P - np.array(ELB)) @ np.array(D_FO), np.array(D_FO)), axis=1)
    c.lay('glove_line', (a < 0.06) * edge(r - 0.166, 0.001))
    return c.a


def paint_cuff(P, cr, dial):
    c0, A, B, N = (np.array(v) for v in dial)
    q = P - c0
    a, b, n = q @ A, q @ B, q @ N
    c = Coat(len(P), 'blue')
    al = (P - np.array(ELB + D_FO * G_TOP)) @ np.array(D_FO) - CUFF_AT
    c.lay('rim', edge(0.067 - np.abs(al)))
    c.lay('navy', edge(np.abs(np.abs(al) - 0.066) - 0.0013, 0.0005))
    r = np.sqrt((a / 0.112)**2 + (b / 0.082)**2)
    up = n > -0.012
    c.lay('blue', up * edge((r - 1.02) * 0.07))
    c.lay('rim', up * edge((r - 1.0) * 0.07) * (n > 0.024))
    c.lay('navy', up * edge(np.abs(r - 1.03) * 0.07 - 0.0014, 0.0005) * (n < 0.012))
    c.lay('blue_dark', up * edge((r - 0.80) * 0.07) * (n < 0.035))
    c.lay('navy', up * edge((np.sqrt((a / 0.070)**2 + (b / 0.047)**2) - 1) * 0.045) * (n < 0.035))
    return c.a


def paint_vest(P, cr):
    k = cr(P)
    x, y, z = P.T
    c = Coat(len(P), 'vest')
    s = -0.02 * np.clip(-y / 0.3, -1, 1)                       # the bands rise a little to the front hem
    body = z < 1.86
    c.lay('band', body * edge(np.abs(z - 1.695) - 0.040, 0.001))
    c.lay('band', body * edge(z - (VEST_BOT + 0.075 - s), 0.001))
    for h in (1.654, 1.736):
        c.lay('vest_line', body * edge(np.abs(z - h) - 0.0025, 0.0008))
    c.lay('vest_line', body * edge(np.abs(z - (VEST_BOT + 0.112)) - 0.0020, 0.0008))
    # inside: dark; the inside of the collar purple-black
    inner = hull(x, y, z)
    c.lay('inside', edge(inner + 0.018, 0.001) * (z < 2.02) * (np.hypot(x - COL[0], y - COL[1]) > 0.0))
    px, py = x - COL[0], y - COL[1] + 0.25 * (z - 1.95)
    r = np.sqrt(px * px + py * py)
    R = np.interp(z, [1.80, 1.92, 2.04, 2.16, 2.22], [0.165, 0.178, 0.205, 0.238, 0.262])
    th = np.degrees(np.arctan2(np.abs(px), py))
    c.lay('band', edge(r - R + 0.004, 0.001) * (z > 1.80) * edge(-(th - 82) * 0.004, 0.001))
    c.lay('vest_line', edge(0.0032 - k, 0.0004) * 0.8)
    return c.a


def paint_pants(P, cr):
    k = cr(P)
    c = Coat(len(P), 'pants')
    c.lay('pants_line', edge(0.0012 - k, 0.0003))
    c.lay('pants_line', edge(np.abs(P[:, 2] - 1.196 - 0.06 * P[:, 1]) - 0.0015, 0.0006))
    ax = np.abs(P[:, 0])
    c.lay('black', edge(np.hypot(ax - 0.206, P[:, 1] - 0.018) - 0.102, 0.001) * (P[:, 2] < 0.17))
    return c.a


def paint_shoe(P, cr):
    x, y, z = P.T
    c = Coat(len(P), 'shoe')
    c.lay('shoe_dark', edge(0.0010 - cr(P), 0.0003) * (z > 0.045))
    c.lay('sole', edge(z - 0.0435))
    c.lay('sole', edge(np.abs(y + 0.116 - 1.3 * (x - 0.230)**2) - 0.0028, 0.0006) * (z > 0.03))
    return c.a


def paint_eye(P, cr):
    v = P - np.array(hd(0.044, 0.066, -0.006))
    d = np.array(hd(0.062, 0.120, -0.006)) - np.array(hd(0.044, 0.066, -0.006))
    d /= np.linalg.norm(d)
    a = np.degrees(np.arccos(np.clip(v @ d / np.linalg.norm(v, axis=1), -1, 1)))
    return Coat(len(P), 'black').lay('red', edge(a - 19, 0.8)).a


def flat(name):
    return lambda P, cr: Coat(len(P), name).a


def paint_teeth(P, cr):
    ax = np.abs(P[:, 0])
    c = Coat(len(P), 'tooth')
    g = np.abs((P[:, 0] / 0.0063 + 0.5) % 1.0 - 0.0)
    g = np.minimum(g, 1 - g) * 0.0063
    c.lay('tooth_dark', edge(g - 0.0005, 0.0003))
    c.lay('tooth_dark', edge(0.024 - ax, 0.001) * 0.7)
    return c.a


def paint_tongue(P, cr):
    x, f, u = P[:, 0], HEAD0[1] - P[:, 1], P[:, 2] - HEAD0[2]
    return Coat(len(P), 'tongue').lay('tongue_lit', edge(np.sqrt((x / 0.017)**2 + ((f - 0.056) / 0.012)**2) * 0.012 - 0.012, 0.001)).a


# ---------------------------------------------------------------------------
# Weights
# ---------------------------------------------------------------------------

def spine_weights(P):
    z = P[:, 2]
    hips = 1 - smoothstep(1.22, 1.36, z)
    chest = smoothstep(1.42, 1.60, z)
    return {'hips': hips, 'spine': (1 - hips) * (1 - chest), 'chest': chest * (1 - 0)}


def w_torso(P):
    w = spine_weights(P)
    a, b = np.array([0, -0.05, 1.83]), np.array(hd(0, -0.10, -0.078))
    ax = b - a
    t = (P - a) @ ax / (ax @ ax)
    r = np.hypot(P[:, 0], P[:, 1] + 0.15)
    near = (1 - smoothstep(0.12, 0.24, r))
    nk = smoothstep(-0.55, 0.45, t) * near
    hd_ = smoothstep(0.45, 1.15, t) * near
    for k in w:
        w[k] = w[k] * (1 - nk)
    w['neck'] = nk * (1 - hd_)
    w['head'] = nk * hd_
    return w


def w_head(P):
    x, f, u = P[:, 0], HEAD0[1] - P[:, 1], P[:, 2] - HEAD0[2]
    ax = np.abs(x)
    hf, hu = -0.045, -0.062
    d = np.array([0.096 - hf, -0.103 - hu])
    d /= np.linalg.norm(d)
    s = (f - hf) * -d[1] + (u - hu) * d[0] + 2.2 * np.minimum(ax, 0.05)**2          # above (+) or below the line of the lips
    along = (f - hf) * d[0] + (u - hu) * d[1]
    out = np.maximum(np.maximum(ax - 0.040, 0) * 1.5, np.maximum(0.060 - along, 0) * 0.9)
    out = np.where(Ell(hd(0, 0.040, -0.106), (0.044, 0.064, 0.030)).sd(*P.T) < 0.0, 0.0, out)        # the lining of the mouth
    b = 0.0012 + out
    jaw = 1 - smoothstep(-b, b * 0.6, s)
    jaw *= smoothstep(-0.075, -0.030, along) if True else 1
    jaw *= 1 - smoothstep(0.092, 0.100, ax)                                       # not the ear discs
    # the brow: everything over the eyes, fading up the forehead; nothing under them
    eye = np.stack([ax, f, u], 1) - np.array([0.048, 0.092, -0.0075])
    top = smoothstep(-0.003, 0.006, u - (-0.0075 + 0.12 * (ax - 0.048)))
    br = top * (1 - smoothstep(0.030, 0.075, u)) * smoothstep(0.005, 0.045, f) * (1 - smoothstep(0.094, 0.100, ax))
    br *= 0.35 + 0.65 * smoothstep(0.004, 0.028, ax)
    br *= 1 - jaw
    return {'head': np.clip(1 - jaw - br, 0, 1), 'jaw': jaw, 'brow': br}


def w_arm(P):
    t = (P - np.array(SHOULDER)) @ np.array(D_UP)
    f = smoothstep(UP_ARM - 0.075, UP_ARM + 0.065, t)
    cl = (1 - smoothstep(-0.22, 0.02, t)) * 0.55
    return {'clavicle.L': cl * (1 - f), 'upperarm.L': (1 - cl) * (1 - f), 'forearm.L': f}


def w_glove(P):
    a = (P - np.array(WRIST)) @ np.array(D_FO)
    hand = smoothstep(-0.045, 0.045, a)
    w = {'forearm.L': 1 - hand, 'hand.L': hand.copy()}
    best = np.full(len(P), 9.0)
    who = np.full(len(P), -1)
    chains = {**{n: (finger_points(n), FINGERS[n][4]) for n in FINGERS}, 'thumb': (thumb_points(), THUMB_R)}
    names = list(chains)
    for i, n in enumerate(names):
        p, r = chains[n]
        d = Path([tuple(q) for q in p], r).sd(*P.T)
        m = d < best
        best[m], who[m] = d[m], i
    for i, n in enumerate(names):
        p, _ = chains[n]
        m = who == i
        # how far along the finger, in joints
        s = np.zeros(m.sum())
        X = P[m]
        for j in range(3):
            q, e = np.array(p[j]), np.array(p[j + 1]) - np.array(p[j])
            tt = (X - q) @ e / (e @ e)
            s = np.where(tt > 0, j + np.clip(tt, 0, 1), s) if j else np.clip(tt, -2, 1)
        b = 0.20
        g1 = smoothstep(-b * 1.2, b * 1.2, s)
        g2 = smoothstep(1 - b, 1 + b, s)
        g3 = smoothstep(2 - b, 2 + b, s)
        base = w['hand.L'][m]
        for nm, v in (('1', g1 * (1 - g2)), ('2', g2 * (1 - g3)), ('3', g3)):
            arr = w.setdefault(f'{n}{nm}.L', np.zeros(len(P)))
            arr[m] = base * v
        w['hand.L'][m] = base * (1 - g1)
    return w


def w_vest(P):
    x, y, z = P.T
    w = spine_weights(P)
    low = 1 - smoothstep(1.32, 1.62, z)
    # hangs from the shoulders: the hem goes with the spine a little, never with the hips
    w = {'chest': 1 - 0.45 * low, 'spine': 0.45 * low}
    for sd in 'LR':
        sx = 1 if sd == 'L' else -1
        X = sx * x
        # round the barrel from the side seam to the front edge
        a = np.degrees(np.arctan2(-(y - 0.0), np.maximum(X, 1e-4)))
        fl = smoothstep(5, 48, a) * (X > 0) * (1 - smoothstep(1.76, 1.92, z)) * (y < 0.03)
        cl = smoothstep(0.30, 0.47, X) * smoothstep(1.62, 1.85, z) * 0.35
        for k in ('chest', 'spine'):
            w[k] = w[k] * (1 - fl) * (1 - cl)
        w[f'vest.{sd}'] = fl * (1 - cl)
        w[f'clavicle.{sd}'] = cl
    return w


def w_pants(P):
    x, y, z = P.T
    out = {'hips': np.zeros(len(P))}
    for sd in 'LR':
        sx = 1 if sd == 'L' else -1
        m = smoothstep(-0.030, 0.030, sx * x)
        th = 1 - smoothstep(0.98, 1.15, z + 0.35 * np.maximum(0.10 - sx * x, 0))
        kn = 1 - smoothstep(0.55, 0.67, z)
        out['hips'] = out['hips'] + m * (1 - th)
        out[f'thigh.{sd}'] = m * th * (1 - kn)
        out[f'shin.{sd}'] = m * th * kn
    return out


def w_shoe(P):
    toe = 1 - smoothstep(-0.24, -0.14, P[:, 1])
    return {'foot.L': 1 - toe, 'toe.L': toe}


def w_sock(P):
    s = smoothstep(0.13, 0.20, P[:, 2])
    return {'foot.L': 1 - s, 'shin.L': s}


def one(b):
    return lambda P: {b: np.ones(len(P))}


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------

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


def eyeball():
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=14, radius=0.0265)
    me = bpy.data.meshes.new('eye')
    bm.to_mesh(me)
    bm.free()
    me.transform(Matrix.Translation(hd(0.044, 0.066, -0.006)))
    ob = bpy.data.objects.new('eye', me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def drop_hidden(ob, mask):
    from core3d.sculpt import delete_verts
    delete_verts(ob, mask)


# piece: field, triangles, texel density, paint, weights, material, mirrored to his right
def specs():
    cf, dial = cuff_field()
    up, low, tongue = mouth_fields()
    return [
        ('head', head_field(), 9000, 2.7, paint_head, w_head, 'body', False),
        ('torso', torso_field(), 6500, 1.0, paint_torso, w_torso, 'body', False),
        ('arm', arm_field(), 3400, 0.8, paint_arm, w_arm, 'body', True),
        ('glove', fan_field(), 4600, 0.9, paint_glove, w_glove, 'body', True),
        ('cuff', cf, 1900, 1.2, lambda P, cr: paint_cuff(P, cr, dial), one('forearm.L'), 'body', False),
        ('vest', vest_field(), 6500, 0.8, paint_vest, w_vest, 'body', False),
        ('pants', pants_field(), 4200, 0.6, paint_pants, w_pants, 'body', False),
        ('shoe', shoe_field(), 1500, 0.8, paint_shoe, w_shoe, 'body', True),
        ('sock', sock_field(), 400, 0.5, flat('sock'), w_sock, 'body', True),
        ('teeth_up', up, 1000, 2.0, paint_teeth, one('head'), 'mouth', False),
        ('teeth_low', low, 1000, 2.0, paint_teeth, one('jaw'), 'mouth', False),
        ('tongue', tongue, 400, 1.6, paint_tongue, one('jaw'), 'mouth', False),
        ('eye', None, 0, 2.6, paint_eye, one('eye.L'), 'eyes', True),
    ]


def build_mesh(s, ar, size=SIZE, log=print):
    pieces = []
    for name, F, n, k, paint, weigh, mat, mir in specs():
        if F is None:
            ob, cr = eyeball(), None
        else:
            hi = F.mesh(name + '_hi')
            islands_keep(hi, 0.05)
            ob = lowpoly(hi, name, n, symmetric=name in ('head', 'torso', 'vest', 'pants'))
            bpy.data.objects.remove(hi)
            cr = Creases(F)
        P = verts_np(ob)
        if name == 'torso':
            # what the vest hides
            ax, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
            hid = (hull(*P.T) < -0.075) & (z > 1.42) & (y > 0.12)
            drop_hidden(ob, hid)
        set_weights(ob, weigh(verts_np(ob)))
        ob.data.polygons.foreach_set('use_smooth', [True] * len(ob.data.polygons))
        unwrap(ob)
        lapped = split_overlaps(ob)
        scale_uv(ob, k)
        pieces.append((ob, paint, cr, mat, mir))
        log(f'{name}: {tris(ob)} tris, {lapped} lapped')
    pack([p[0] for p in pieces])
    pos = np.zeros((size, size, 3))
    own = np.full((size, size), -1, np.int16)
    for i, p in enumerate(pieces):
        raster(p[0], size, pos, own, i)
    img = np.zeros((size, size, 3), np.float32)
    for i, (ob, paint, cr, _, _) in enumerate(pieces):
        m = own == i
        img[m] = paint(pos[m], cr)
    dilate([img], own >= 0, 10)
    im = np_image('mutant_paint', img)
    mats = {k: material(f'mutant_{k}', im, glow=k == 'eyes') for k in ('body', 'mouth', 'eyes')}
    obs = []
    for ob, _, _, mat, mir in pieces:
        ob.data.materials.clear()
        ob.data.materials.append(mats[mat])
        ob.data.polygons.foreach_set('material_index', [0] * len(ob.data.polygons))
        obs.append(ob)
        if mir:
            obs.append(mirrored(ob, ob.name + '_R'))
    activate(*obs[1:], obs[0])
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = ob.data.name = NAME
    ob.parent = ar
    md = ob.modifiers.new('Armature', 'ARMATURE')
    md.object = ar
    return [ob], []


# ---------------------------------------------------------------------------
# Clips, one for each group of pictures
# ---------------------------------------------------------------------------
from core3d.anim import Anim, add, layer, spline, wave          # noqa: E402
from core3d.moves import M, P, lie_back, run, smooth01          # noqa: E402

FIST = ((62, 88, 62), (28, 38, 46))                 # fingers' three joints, thumb's
CLAW = ((14, 52, 46), (4, 18, 26))
HOOK = ((40, 66, 50), (14, 26, 34))
OPEN = ((-12, 6, 8), (-14, 2, 6))
SPLAY = ((-6, 22, 24), (-16, 8, 14))
LIMP = ((16, 26, 20), (2, 10, 12))


def grip(L=LIMP, R=None):
    R = R or L
    fl = {}
    for sd, (f, th) in (('L', L), ('R', R)):
        for k, n in enumerate(FINGERS):
            for i in range(3):
                fl[f'{n}{i + 1}.{sd}'] = f[i] * (1 + 0.05 * (k - 1.5))
        for i in range(3):
            fl[f'thumb{i + 1}.{sd}'] = th[i]
    return P(flex=fl)


def face(brow=-0.004, jaw=-2.0, look=(0, 0), tilt=0.0):
    """``brow`` metres up or down, ``jaw`` degrees open, ``look`` degrees (up, to his left)."""
    e = (-look[0], 0, look[1])
    return {'locs': {'brow': (0, 0, brow)}, 'jaw': (jaw, 0, tilt), 'eye.L': e, 'eye.R': e}


def vest(o=0.0):
    """The front panels thrown open by ``o`` degrees."""
    return {'vest.L': (0, 0, o), 'vest.R': (0, 0, -o)}


def feet(w=0.10, splay=28, yL=0.0, yR=0.0):
    return P(ikL=(w, yL, 0, 0, splay), ikR=(w, yR, 0, 0, splay), kneeL=(0.75, -1, 0), kneeR=(0.75, -1, 0))


def anims(s):
    ANGRY = face()
    # how he stands when nothing happens: bent under his own shoulders, the head out in front, arms hanging clear
    HUNCH = M(P(loc=(0, 0.02, -0.035), hips=(6, 0, 0), spine=(12, 0, 0), chest=(14, 0, 0), neck=(4, 0, 0), head=(-30, 0, 0),
                clavL=(0, 3, 0), clavR=(0, 3, 0)),
              feet(), P(hL=(0.20, -0.20, -0.72), hR=(0.20, -0.20, -0.72), elbowL=(0.9, 0.55, 0), elbowR=(0.9, 0.55, 0)), grip(LIMP), ANGRY, vest(0))

    def heave(a=1.0, cycles=1.0, ph=0.0):
        def fn(t):
            w = math.sin(2 * math.pi * (t * cycles + ph))
            return P(spine=(-0.8 * a * w, 0, 0), chest=(-1.5 * a * w, 0, 0), head=(2.0 * a * w, 0, 0), loc=(0, 0, 0.005 * a * w),
                     clavL=(0, -1.6 * a * w, 0), clavR=(0, -1.6 * a * w, 0))
        return fn
    out = []

    def clip(name, src, dur, fn, title, **kw):
        out.append(Anim(name, f'mutant/{src}', dur, fn, title=title, **kw))

    # --- aSEQ13: he squares up; then swings the left shoulder at us, the claws out (0522, 0523) ---
    sq = M(HUNCH, feet(0.26, 32), P(loc=(0, 0.02, -0.10), hips=(6, 0, 0), spine=(12, 0, 0), chest=(16, 0, 0), head=(-30, 0, 0),
                                   hL=(-0.14, -0.50, -0.50), hR=(0.24, -0.40, -0.52), elbowL=(1, 0.35, 0.05), elbowR=(1, 0.4, 0)), grip(FIST))
    sw = M(HUNCH, feet(0.34, 34), P(loc=(-0.04, 0.02, -0.16), hips=(6, -4, -5), spine=(12, -5, -8), chest=(20, -2, -12), neck=(4, 2, 6), head=(-32, 6, 18),
                                   clavL=(0, -8, 0), clavR=(0, 4, 0),
                                   hL=(0.14, -0.54, -0.46), hR=(0.36, -0.42, -0.44), elbowL=(0.35, 0.3, -1), elbowR=(1, 0.5, -0.4),
                                   hrotL=(-60, -90, 0), hrotR=(-56, 90, 0)), grip(CLAW, CLAW), face(-0.005, 5))
    sw2 = add(sw, P(loc=(0, 0, -0.012), chest=(2, 0, -2), head=(-2, 0, 2)))
    clip('stance', 'aSEQ13', 1.6, layer(spline((0, sq), (0.13, sq), (0.27, sw), (0.62, sw2), (1.0, sw)), heave(0.5, 1.5)), 'Squares up', blend=0.05)

    # --- aSEQ4_CHASE: bent double, both arms stretched out after the boy, long loping strides (0299-0304) ---
    chase = M(HUNCH, P(loc=(0, 0.10, -0.10), hips=(16, 0, 0), spine=(16, 0, 0), chest=(16, 0, 0), neck=(-4, 0, 0), head=(-34, 0, 0),
                       hL=(0.06, -0.58, 0.46), hR=(0.06, -0.62, 0.28), elbowL=(1, 0.2, -0.3), elbowR=(1, 0.2, -0.3), hrotL=(-18, 0, 0), hrotR=(-18, 0, 0)),
              grip(SPLAY), face(-0.003, 14))
    chase.pop('ik')

    def shift(pose, L, R):
        """Move the hands' targets (``add`` replaces those measured from the shoulder)."""
        pose = M(pose)
        for sd, d in (('L', L), ('R', R)):
            pose['ika'][sd]['rel'] = tuple(a + b for a, b in zip(pose['ika'][sd]['rel'], d))
        return pose

    def lope(base, amp=0.12, **kw):
        cyc = run(None, **{**dict(stride=1.25, lift=0.30, stance=0.32, bounce=0.07, drop=0.10, lean=14, twist=9, width=0.03, toe_off=50, head_counter=True), **kw})

        def fn(t):
            w = math.sin(2 * math.pi * (t + 0.10))
            return shift(add(M(base), cyc(t), vest(8 + 6 * math.sin(4 * math.pi * t))), (0, amp * w, 0.10 * w), (0, -amp * w, -0.10 * w))
        return fn
    steps = [(0, 'step'), (0.31, 'step')]
    clip('run', 'aSEQ4_CHASE', 0.617, lope(chase), 'Chases', loop=True, events=steps)
    # --- aSEQ3_CHASE, pictures 39-41: he throws himself after him, low (0286, 0287) ---
    low = M(chase, P(loc=(0, 0.14, -0.36), hips=(24, 0, 0), spine=(18, 0, 0), chest=(16, 0, 0), head=(-42, 0, 0),
                     hL=(0.10, -0.42, 0.66), hR=(0.10, -0.52, 0.54)))
    clip('lunge', 'aSEQ3_CHASE', 0.617, lope(low, 0.06, stride=1.15, lift=0.22, drop=0.04, bounce=0.05, lean=8), 'Lunges for the kid', loop=True, events=steps)
    # --- aSEQ3_CHASE, pictures 32-37: up over the mound facing us, the arms hanging in front (0284, 0285) ---
    bnd = M(HUNCH, P(loc=(0, 0.02, -0.06), hips=(6, 0, 0), spine=(8, 0, 0), chest=(12, 0, 0), head=(-24, 0, 0),
                     hL=(0.02, -0.26, -0.74), hR=(0.02, -0.26, -0.74), elbowL=(1, 0.5, 0), elbowR=(1, 0.5, 0)), grip(LIMP))
    bnd.pop('ik')
    clip('bound', 'aSEQ3_CHASE', 0.617, lope(bnd, 0.07, stride=0.75, lift=0.34, drop=0.06, bounce=0.05, lean=4, twist=5), 'Bounds over the mound', loop=True, events=steps)

    # --- aSEQ5_MKID: over his right shoulder, the arm going down after the boy (0306) ---
    rc = M(HUNCH, feet(0.16, 24), P(hips=(8, 0, 4), spine=(12, 0, 6), chest=(16, 0, 8), head=(-26, 0, 0),
                                    hR=(0.06, -0.52, -0.52), hL=(0.26, -0.24, -0.66), elbowR=(1, 0.4, 0.1), hrotR=(-14, 0, 0)), grip(LIMP, SPLAY))
    clip('reach', 'aSEQ5_MKID', 0.6, layer(lambda t: rc, lambda t: P(chest=(1.2 * wave(t), 0, 0))), 'Reaches for the kid', loop=True)

    # --- aSEQ6_LEGS, aSEQ8: bent over the boy, the hands down at him (0326-0334) ---
    lm = M(HUNCH, feet(0.10, 22, -0.18, 0.24), P(loc=(0, 0.16, -0.10), hips=(26, 0, 0), spine=(22, 0, 0), chest=(20, 0, 0), neck=(0, 0, 0), head=(-38, 0, 0),
                                                hL=(-0.02, -0.62, -0.42), hR=(-0.02, -0.66, -0.36), hrotL=(-10, 0, 0), hrotR=(-10, 0, 0)), grip(CLAW))
    clip('loom', 'aSEQ6_LEGS', 2.3, layer(lambda t: lm, heave(1.2, 1.5)), 'Looms over the kid')

    # --- aANGRY: the head turned to his right; the eyes fly open, then close to slits (0398-0409) ---
    sp = M(HUNCH, P(hips=(2, 0, 0), spine=(4, 0, -4), chest=(4, 0, -4), neck=(-8, 0, -10), head=(-2, 0, -32)), {'locs': {'head': (0, 0, 0.03)}}, grip(HOOK), face(-0.009, -2, (0, -8)), vest(30))
    a0 = M(sp)
    a1 = add(M(sp, face(0.001, 3, (0, 0))), P(head=(1, 0, 0)))
    a2 = add(M(sp, face(0.012, 9, (0, 4))), P(head=(-3, 0, 0), loc=(0, 0, 0.008)))
    a3 = add(M(sp, face(-0.009, -2, (0, -10))), P(head=(1, 0, 0)))
    a4 = add(M(sp, face(-0.0145, -2, (0, 0))), P(neck=(2, 0, 0), head=(2, 0, 0), loc=(0, -0.012, -0.006)))
    clip('surprise', 'aANGRY', 2.4, spline((0, a0), (0.05, a0), (0.10, a1), (0.17, a2), (0.38, a2), (0.45, a3), (0.55, a4), (1.0, a4)), 'Hears something', blend=0.02)

    # --- aSEQ8: his back to us, the fists hanging (0410) ---
    tn = M(HUNCH, feet(0.10, 30, -0.10, 0.10), P(loc=(0, 0.02, -0.05), hips=(12, 0, 0), spine=(16, 0, 0), chest=(16, 0, 0), head=(-20, 0, 0),
                                                hL=(0.16, -0.28, -0.70), hR=(0.16, -0.28, -0.70)), grip(FIST))
    clip('turn', 'aSEQ8', 1.0, layer(lambda t: tn, heave(1.0)), 'Stands over the kid, back to us', loop=True)

    # --- gSEQ20_STAND: bow-legged, the shoes turned right out, the arms hanging out from his sides (0588) ---
    bt = M(HUNCH, P(loc=(0, 0.02, -0.10), hips=(4, 0, 0), spine=(8, 0, 0), chest=(14, 0, 0), head=(-20, 0, 0), ikL=(0.05, 0.02, 0, 0, 62), ikR=(0.05, 0.02, 0, 0, 62),
                    kneeL=(1.5, -0.8, 0), kneeR=(1.5, -0.8, 0), hL=(0.10, -0.34, -0.62), hR=(0.26, -0.20, -0.68)), grip(CLAW))
    clip('beaten', 'gSEQ20_STAND', 2.0, layer(lambda t: bt, heave(0.8)), 'Stands, cut', loop=True)

    # --- aSEQ15: head on, teeth bared, the vest thrown wide of the chest (0542) ---
    rs = M(HUNCH, feet(0.2, 30), P(hips=(2, 0, 0), spine=(2, 0, 0), chest=(4, 0, 0), neck=(2, 0, 0), head=(-2, 0, 0),
                                   clavL=(0, -12, 0), clavR=(0, -12, 0), hL=(0.40, 0.02, -0.66), hR=(0.40, 0.02, -0.66)), grip(FIST), face(-0.005, 8), vest(24))
    rs2 = add(M(rs, face(-0.006, 9)), P(chest=(-4, 0, 0), spine=(-2, 0, 0), head=(5, 0, 0), clavL=(0, -5, 0), clavR=(0, -5, 0)), vest(5))
    clip('rise', 'aSEQ15', 1.2, spline((0, rs), (0.45, rs2), (1.0, rs)), 'Looms, growling', blend=0.1)

    # --- aSEQ17: he roars (0562) ---
    ro = M(rs, P(neck=(6, 0, 0), head=(-6, 0, 0)), face(-0.008, 42), vest(24))
    r0 = M(rs, face(-0.005, 8))

    def shudder(t):
        k = smooth01(t / 0.2)
        return P(head=(1.1 * k * math.sin(2 * math.pi * 7 * t), 0, 0.9 * k * math.sin(2 * math.pi * 5 * t)), jaw=(1.6 * k * math.sin(2 * math.pi * 9 * t), 0, 0))
    clip('roar', 'aSEQ17', 1.0, layer(spline((0, r0), (0.16, ro), (0.55, add(ro, P(neck=(3, 0, 0)))), (1.0, ro)), shudder), 'Roars', events=[(0.1, 'roar')])

    # --- aSEQ21_LAUGH: chest out, the head thrown back, turned a little to his right (0604, 0607) ---
    la = M(HUNCH, feet(0.22, 32), P(loc=(0, 0.03, -0.05), hips=(-2, 0, -2), spine=(-4, 0, -3), chest=(-2, 0, -4), neck=(-8, 0, 0), head=(-20, 0, 4),
                                    hL=(0.32, -0.32, -0.66), hR=(0.38, -0.42, -0.46), elbowL=(1, 0.3, -0.1), elbowR=(1, 0.4, -0.1), hrotR=(-16, 0, 0)),
           grip(FIST, CLAW), face(0.001, 20), vest(4))

    def haha(t):
        w = math.sin(2 * math.pi * 2 * t)
        return add(P(chest=(-2.5 * w, 0, 0), spine=(-1.5 * w, 0, 0), head=(-4 * w, 0, 0), loc=(0, 0, 0.012 * w), jaw=(6 * w, 0, 0),
                     clavL=(0, -5 * w, 0), clavR=(0, -5 * w, 0)))
    clip('laugh', 'aSEQ21_LAUGH', 1.0, layer(lambda t: la, haha), 'Laughs', loop=True)

    # --- aSEQ21_CUT: the laugh stops, he looks, sinks forward; at 1.42 s it bursts, the hands fly open (0615-0629) ---
    c0 = M(la, P(neck=(0, 0, -4), head=(-12, 0, 4)), face(-0.002, 6))
    c1 = M(la, P(hips=(3, 0, -2), spine=(5, 0, -3), chest=(8, 0, -3), neck=(4, 0, -2), head=(-14, 0, 4), hL=(0.36, -0.36, -0.60), hR=(0.34, -0.46, -0.42)), grip(HOOK), face(-0.001, 2))
    c2 = M(c1, P(loc=(0, 0.02, -0.09), hips=(6, 0, -2), spine=(10, 0, -3), chest=(13, 0, -3), neck=(8, 0, 0), head=(-18, 0, 4)), face(0.001, 3))
    c3 = M(c2, P(loc=(0, 0.05, -0.08), hips=(6, 0, -2), spine=(8, 0, -3), chest=(10, 0, -3), neck=(6, 0, 0), head=(-16, 0, 4),
                 hL=(0.26, -0.52, -0.52), hR=(0.30, -0.54, -0.42), elbowL=(0.35, 0.3, -1), elbowR=(1, 0.3, -0.4), hrotL=(-60, -80, 0), hrotR=(-56, 80, 0)), grip(SPLAY), face(0.003, 25))
    c4 = add(c3, P(loc=(0, 0, -0.03), chest=(3, 0, 0), head=(-3, 0, 0)))
    trem = lambda t: P(head=(1.0 * math.sin(2 * math.pi * 14 * t), 0, 0), chest=(0.5 * math.sin(2 * math.pi * 11 * t), 0, 0)) if t > 0.56 else {}
    clip('cut', 'aSEQ21_CUT', 2.6, layer(spline((0, la), (0.05, c0), (0.14, c0), (0.26, c1), (0.52, c2), (0.565, c3), (1.0, c4)), trem), 'Cut through',
         events=[(0.1, 'cut')], blend=0.03)

    # --- gSEQ22_BACK: what is left of him, on his back ---
    dd = M(lie_back(s, hands=((0.75, 0.20, -0.30), (0.80, 0.20, 0.10)), head=(8, 0, 10), spread=0.16), P(hips=(-80, 0, 0), chest=(-6, 0, 0), ikL=(0.18, -0.80, -0.30, -58, 24), ikR=(0.12, -0.84, -0.30, -52, 30)), grip(LIMP), face(0.0, 12))
    clip('dead', 'gSEQ22_BACK', 2.0, lambda t: dd, 'Lies dead', loop=True)
    order = ['stance', 'run', 'lunge', 'bound', 'reach', 'loom', 'surprise', 'turn', 'beaten', 'rise', 'roar', 'laugh', 'cut', 'dead']
    return sorted(out, key=lambda a: order.index(a.name))
