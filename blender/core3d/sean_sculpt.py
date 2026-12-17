"""Sean's sculpt from CORE 3D (DiMaga Core3D). Ninja 3D keeps it for one thing: the high-tops the kid wears (`shoes_field`).

Pieces (index = piece id in the baked maps): head, shirt, vest, pants, hands, shoes.
All measures in metres, character at the origin facing -Y, his left is +X.
"""
from __future__ import annotations

import math

import numpy as np

from core3d.sculpt import Box, Cone, Ell, Field, Fn, Path, smax, smin, smoothstep

MARKS = {}     # curves the painter needs (laces)
PIECES = ['head', 'shirt', 'vest', 'pants', 'hands', 'shoes']

# vest seams, bottom to top: hem, waist roll, yoke line
HEM, SEAM1, YOKE = 1.112, 1.212, 1.345
EYE = np.array([0.0315, -0.0715, 0.006])   # eyeball centre relative to the head centre
EYE_R = 0.0128
MOUTH_Z = -0.061


def frame(s, bone):
    R = np.array(s.rest_matrix(bone))
    return R[:, 0], R[:, 1], R[:, 2]


def on(s, bone, t, ox=0.0, oz=0.0):
    """Point at fraction t of a bone, offset along the bone's x (palm side / inner) and z (front) axes."""
    x, _, z = frame(s, bone)
    return np.array(s.at(bone, t)) + x * ox + z * oz


def axis_coords(a, b, X, Y, Z, front):
    """Cylinder coordinates around segment a-b: t (0..1), angle (0 = front), radius."""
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
    """Soft cloth ridges: round crests and tight valleys."""
    return (0.5 + 0.5 * np.cos(phase)) ** sharp


# ---------------------------------------------------------------------------
# Torso
# ---------------------------------------------------------------------------

def core_field(voxel):
    """The bare torso (chest, back, waist) that the shirt and the vest are built on."""
    F = Field((-0.30, -0.22, 0.90), (0.30, 0.22, 1.66), voxel, reach=0.07)
    F.add(Ell((0, 0.012, 1.345), (0.172, 0.118, 0.155)))
    F.add(Ell((0, 0.004, 1.17), (0.138, 0.1, 0.15)), 0.05)
    F.add(Ell((0, 0.012, 1.02), (0.146, 0.108, 0.11)), 0.05)
    # shoulder girdle and trapezius
    F.add(Cone((0.05, 0.016, 1.452), (0.2, 0.01, 1.452), 0.066, 0.056), 0.05, sym=True)
    F.add(Cone((0.02, 0.026, 1.55), (0.175, 0.022, 1.478), 0.044, 0.038), 0.045, sym=True)
    # pectorals, lats, shoulder blades
    F.add(Ell((0.079, -0.074, 1.392), (0.088, 0.05, 0.064), (8, 0, -14)), 0.022, sym=True)
    F.add(Ell((0.132, 0.04, 1.315), (0.056, 0.072, 0.14), (0, 14, 0)), 0.04, sym=True)
    F.add(Ell((0.085, 0.086, 1.4), (0.075, 0.042, 0.09), (0, 12, 0)), 0.03, sym=True)
    # abdominals and obliques
    for z, w in ((1.268, 0.038), (1.208, 0.036), (1.146, 0.034)):
        F.add(Ell((0.034, -0.088, z), (w * 0.86, 0.02, 0.029)), 0.016, sym=True)
    F.add(Ell((0.108, -0.045, 1.17), (0.036, 0.05, 0.085), (0, -8, 0)), 0.03, sym=True)
    # sternum and spine furrows
    F.cut(Cone((0, -0.139, 1.43), (0, -0.126, 1.12), 0.014, 0.012), 0.025)
    F.cut(Cone((0, 0.146, 1.45), (0, 0.122, 1.1), 0.018, 0.014), 0.03)
    return F


def arm_volumes(F, s, k=0.02):
    sh, el = np.array(s.head('upperarm.L')), np.array(s.head('forearm.L'))
    Ru = np.array(s.rest_matrix('upperarm.L'))
    Rf = np.array(s.rest_matrix('forearm.L'))
    ua, fa = 'upperarm.L', 'forearm.L'
    from mathutils import Matrix
    Ru, Rf = Matrix(Ru.tolist()), Matrix(Rf.tolist())
    # deltoid: a big cap in three heads
    F.add(Cone(on(s, ua, -0.04), on(s, ua, 0.22), 0.07, 0.064), 0.045, sym=True)
    F.add(Ell(on(s, ua, 0.16, -0.022, 0.0), (0.062, 0.112, 0.068), Ru), 0.016, sym=True)
    F.add(Ell(on(s, ua, 0.14, -0.004, 0.041), (0.046, 0.09, 0.043), Ru), 0.011, sym=True)
    F.add(Ell(on(s, ua, 0.14, -0.004, -0.041), (0.046, 0.09, 0.043), Ru), 0.012, sym=True)
    # upper arm, biceps, triceps
    F.add(Cone(on(s, ua, 0.2), on(s, ua, 1.0), 0.052, 0.044), k, sym=True)
    F.add(Ell(on(s, ua, 0.62, 0.004, 0.032), (0.047, 0.083, 0.042), Ru), 0.011, sym=True)
    F.add(Ell(on(s, ua, 0.52, 0.004, -0.034), (0.05, 0.105, 0.042), Ru), 0.012, sym=True)
    # elbow
    F.add(Ell(tuple(el + np.array([0, 0.012, 0])), (0.042, 0.04, 0.046)), 0.02, sym=True)
    # forearm: brachioradialis and flexors, tapering to the wrist
    F.add(Cone(on(s, fa, 0.0), on(s, fa, 0.95), 0.044, 0.034), k, sym=True)
    F.add(Ell(on(s, fa, 0.27, -0.018, 0.015), (0.044, 0.092, 0.047), Rf), 0.013, sym=True)
    F.add(Ell(on(s, fa, 0.3, 0.02, -0.012), (0.042, 0.088, 0.045), Rf), 0.013, sym=True)


def sleeve_folds(s):
    sh, el, wr = (np.array(s.head(b)) for b in ('upperarm.L', 'forearm.L', 'hand.L'))

    def f(x, y, z):
        t, a, _ = axis_coords(sh, el, x, y, z, (0, -1, 0))
        # folds radiating from the inside of the elbow and the armpit
        m = np.exp(-((t - 0.97) / 0.17) ** 2) * (0.35 + 0.65 * (0.5 + 0.5 * np.cos(a)))
        d = 0.0052 * m * ridge(t * 46 + 2.2 * np.sin(a) + 1.1 * np.sin(2 * a + 0.6), 1.6)
        m2 = np.exp(-((t - 0.16) / 0.16) ** 2) * (0.5 - 0.5 * np.cos(a - 1.2))
        d = d + 0.0035 * m2 * ridge(a * 5 + t * 14, 1.8)
        # long tension folds on the upper arm
        m3 = np.exp(-((t - 0.6) / 0.25) ** 2)
        d = d + 0.0014 * m3 * ridge(a * 4 - t * 9, 2.0)
        tf, af, _ = axis_coords(el, wr, x, y, z, (0, -1, 0))
        mf = smoothstep(0.35, 0.9, tf) * smoothstep(1.15, 0.95, tf)
        d = d + 0.0045 * mf * ridge(tf * 34 + 1.6 * np.sin(af + 0.4) + 0.9 * np.sin(3 * af), 1.5)
        mg = np.exp(-((tf - 0.1) / 0.14) ** 2) * (0.4 + 0.6 * (0.5 + 0.5 * np.cos(af)))
        return d + 0.0035 * mg * ridge(tf * 30 + 2.0 * np.sin(af), 1.6)
    return f


def shirt_field(s, core, voxel=0.0026):
    lo, hi = np.array([-0.60, -0.2, 0.98]), np.array([0.60, 0.2, 1.62])
    F = Field(lo, hi, voxel, reach=0.05)
    sl, x, y, z = F._box((-0.29, -0.2, 0.98), (0.29, 0.2, 1.62), 0)
    F.d[sl] = core.on(x, y, z)
    # tight high collar
    F.add(Cone((0, 0.014, 1.5), (0, 0.006, 1.572), 0.07, 0.0615), 0.022)
    arm_volumes(F, s)
    F.warp(sleeve_folds(s), (0.2, -0.2, 0.98), (0.6, 0.2, 1.6), sym=True)
    # stretch folds between the pectorals and around the waist
    def waist(x, y, z):
        a = np.arctan2(x, -y)
        m = np.exp(-((z - 1.09) / 0.05) ** 2)
        return 0.0035 * m * ridge(z * 260 + 2.5 * np.sin(a * 2) + 1.2 * np.sin(a * 5), 1.5)
    F.warp(waist, (-0.2, -0.2, 0.98), (0.2, 0.2, 1.25))
    # collar seam
    F.warp(lambda x, y, z: -0.0022 * np.exp(-((z - 1.532 - 0.18 * y) / 0.0035) ** 2) * (np.abs(x) < 0.09),
           (-0.1, -0.12, 1.49), (0.1, 0.12, 1.58))
    # open ends: wrists (under the cuffs), waist (under the belt), neck
    F.cut(Fn(lambda x, y, z: z - 1.02 + 0 * x, (-0.3, -0.2, 0.9), (0.3, 0.2, 1.02)), 0.0)
    return F


# ---------------------------------------------------------------------------
# Vest
# ---------------------------------------------------------------------------

def vest_open(z):
    """Half width of the vest's front opening at height z."""
    return 0.03 + 0.012 * smoothstep(HEM, YOKE, z) + 0.055 * smoothstep(1.40, 1.52, z)


def vest_puff(x, y, z):
    def b(a, c):
        u = np.clip((z - a) / (c - a), 0, 1)
        return np.sqrt(np.clip(4 * u * (1 - u), 0, 1))
    roll = np.where(z < SEAM1, b(HEM - 0.004, SEAM1), np.where(z < YOKE, b(SEAM1, YOKE), np.sqrt(np.clip((z - YOKE) / 0.05, 0, 1))))
    # the padding is creased: soft vertical wrinkles that fade in the middle of the rolls
    a = np.arctan2(x, -y)
    seam = np.exp(-3.2 * roll)
    wr = 0.0042 * seam * (np.sin(a * 17 + 1.6 * np.sin(z * 31)) + 0.6 * np.sin(a * 29 + 2.0 * np.sin(z * 23 + 1)))
    wr = wr + 0.0016 * np.sin(x * 33 + 1.3 * np.sin(z * 37)) * np.sin(z * 41 + 1.5 * np.sin(a * 3))
    return 0.0135 + 0.0165 * roll + wr * (z < 1.49)


def vest_field(s, core, voxel=0.0024):
    F = Field((-0.27, -0.2, 1.07), (0.27, 0.2, 1.58), voxel)
    sl, x, y, z = F._box(F.lo, F.lo + F.n * F.v, 0)
    c = core.on(x, y, z)
    d = smax(c - vest_puff(x, y, z), -(c - 0.004), 0.004)
    k = 0.012
    d = smax(d, (HEM + 0.006 * np.clip(y / 0.1, -1, 1)) - z, k)               # hem
    op = vest_open(z) - np.abs(x)
    d = smax(d, np.where(y < 0.0, op, -1.0), k)                               # front opening
    neck = 0.088 + 0.25 * np.clip(z - 1.5, 0, 1) - np.sqrt((x * 0.92) ** 2 + (y - 0.004) ** 2)
    d = smax(d, np.where(z > 1.44, neck, -1.0), k)                            # neck hole
    for sg in (1, -1):
        arm = Cone((0.232, 0.004, 1.405), (0.42, 0.0, 1.30), 0.083, 0.11).sd(sg * x, y, z)
        d = smax(d, -arm, k)
    F.d = d.astype(np.float32)
    # piping along the rims: a thin cord where the openings cut the shell
    zz = np.linspace(HEM + 0.008, 1.475, 34)
    surf = []
    for q in zz:
        w = float(vest_open(np.array(q))) + 0.004
        ys = np.linspace(-0.19, -0.02, 160)
        cc = core.sample(np.stack([np.full_like(ys, w), ys, np.full_like(ys, q)], 1))
        surf.append((w, ys[np.argmin(np.abs(cc - 0.014))], q))
    F.add(Path(surf, 0.0062), 0.003, sym=True)
    return F


# ---------------------------------------------------------------------------
# Trousers and belt
# ---------------------------------------------------------------------------

def pant_folds(s):
    hip, kn, an = (np.array(s.head(b)) for b in ('thigh.L', 'shin.L', 'foot.L'))

    def f(x, y, z):
        t, a, _ = axis_coords(hip, kn, x, y, z, (0, -1, 0))
        # crotch folds
        m = np.exp(-((t - 0.06) / 0.17) ** 2) * (0.5 + 0.5 * np.cos(a + 0.5))
        d = 0.0055 * m * ridge(t * 30 + 2.6 * np.sin(a + 0.6), 1.7)
        # knee: compression behind, stretch in front
        tk, ak, _ = axis_coords(kn, an, x, y, z, (0, -1, 0))
        mk = np.exp(-(tk / 0.2) ** 2)
        d = d + 0.0062 * mk * (0.45 + 0.55 * (0.5 - 0.5 * np.cos(ak))) * ridge(tk * 33 + 2.1 * np.sin(ak) + np.sin(2 * ak), 1.6)
        # long drape folds down the thigh and shin
        ml = np.exp(-((t - 0.55) / 0.3) ** 2)
        d = d + 0.0032 * ml * ridge(a * 5 + 2.2 * np.sin(t * 5), 2.2)
        ms = np.exp(-((tk - 0.45) / 0.25) ** 2)
        d = d + 0.004 * ms * ridge(ak * 5 + 1.8 * np.sin(tk * 7 + 1), 2.2)
        # stacked cloth over the shoe
        mb = smoothstep(0.56, 0.82, tk)
        d = d + 0.011 * mb * ridge(tk * 37 + 1.3 * np.sin(ak + 0.8) + 0.8 * np.sin(2 * ak), 1.1)
        return d
    return f


def pants_field(s, core, voxel=0.0028):
    F = Field((-0.27, -0.21, 0.11), (0.27, 0.21, 1.10), voxel, reach=0.05)
    sl, x, y, z = F._box((-0.27, -0.2, 0.92), (0.27, 0.2, 1.10), 0)
    F.d[sl] = core.on(x, y, z) - 0.006
    th, sn = 'thigh.L', 'shin.L'
    F.add(Ell((0, 0.02, 0.955), (0.152, 0.115, 0.1)), 0.03)
    F.add(Ell((0.072, 0.066, 0.915), (0.08, 0.074, 0.086)), 0.03, sym=True)        # glutes
    F.add(Cone(on(s, th, 0.02, 0, 0.002), on(s, th, 1.0), 0.1, 0.071), 0.03, sym=True)
    F.add(Ell(tuple(on(s, th, 0.42, 0, 0.026)), (0.08, 0.078, 0.17)), 0.03, sym=True)   # quads
    F.add(Ell(tuple(on(s, th, 0.4, 0, -0.03)), (0.076, 0.07, 0.17)), 0.03, sym=True)    # hamstrings
    F.add(Ell(tuple(on(s, sn, 0.02, 0, 0.012)), (0.064, 0.064, 0.062)), 0.025, sym=True)
    F.add(Cone(on(s, sn, 0.0), on(s, sn, 0.82), 0.07, 0.069), 0.03, sym=True)
    F.add(Ell(tuple(on(s, sn, 0.32, 0, -0.028)), (0.068, 0.06, 0.125)), 0.025, sym=True)  # calf
    F.add(Ell(tuple(on(s, sn, 0.74, 0, 0.0)), (0.08, 0.083, 0.062)), 0.025, sym=True)     # blouse over the boot
    # keep the legs apart
    F.cut(Fn(lambda x, y, z: np.maximum(np.abs(x) - 0.0035, z - 0.855), (-0.004, -0.2, 0.1), (0.004, 0.2, 0.855)), 0.012)
    F.warp(pant_folds(s), (0.0, -0.2, 0.11), (0.27, 0.2, 1.0), sym=True)
    # fly, side seams, knee panel seams
    F.warp(lambda x, y, z: -0.0022 * np.exp(-((x - 0.006) / 0.0022) ** 2) * (y < 0) * smoothstep(0.88, 0.9, z), (-0.02, -0.2, 0.86), (0.03, 0, 1.06))
    # tight cuff at the ankle
    F.cut(Fn(lambda x, y, z: z - 0.152 + 0 * x, (-0.3, -0.2, 0.05), (0.3, 0.2, 0.152)), 0.014)
    # belt
    sl, x, y, z = F._box((-0.25, -0.2, 1.0), (0.25, 0.2, 1.1), 0)
    c = core.on(x, y, z)
    zb = 1.046 + 0.06 * y                                                           # sits lower at the front
    band = smax(c - 0.019, np.abs(z - zb) - 0.0205, 0.005)
    F.d[sl] = smin(smax(F.d[sl], z - zb, 0.004), band, 0.002)
    F.add(Box((0, -0.1235, 1.0385), (0.029, 0.0085, 0.0245), 0.006), 0.0015)
    F.cut(Box((0, -0.1345, 1.0385), (0.0205, 0.006, 0.016), 0.004), 0.001)
    F.add(Box((0, -0.129, 1.0385), (0.0042, 0.0055, 0.018), 0.003), 0.0)
    for ang in (40, 78, 128, 165):                                                  # belt loops
        a = math.radians(ang)
        rr = np.linspace(0.05, 0.2, 200)
        q = np.stack([np.sin(a) * rr, -np.cos(a) * rr, np.full_like(rr, 1.046)], 1)
        r = rr[np.argmin(np.abs(core.sample(q) - 0.02))]
        F.add(Box((math.sin(a) * r, -math.cos(a) * r, 1.046 - 0.06 * math.cos(a) * r), (0.0075, 0.004, 0.026), 0.003,
                  (0, 0, ang)), 0.001, sym=True)
    return F


# ---------------------------------------------------------------------------
# Head
# ---------------------------------------------------------------------------

def head_field(s, hc, voxel=0.0012):
    hc = np.array(hc)
    F = Field(hc + (-0.1, -0.135, -0.2), hc + (0.1, 0.135, 0.14), voxel, reach=0.03)
    c = lambda x, y, z: tuple(hc + (x, y, z))
    # skull, face, jaw
    F.add(Ell(c(0, 0.02, 0.036), (0.0765, 0.097, 0.088)))
    F.add(Ell(c(0, -0.028, -0.022), (0.0635, 0.066, 0.084)), 0.03)
    F.add(Cone(c(0.053, 0.008, -0.05), c(0.02, -0.066, -0.0955), 0.0155, 0.0135), 0.024, sym=True)
    F.add(Ell(c(0, -0.073, -0.098), (0.0235, 0.0155, 0.0155)), 0.014)                 # chin
    F.add(Ell(c(0.0095, -0.0825, -0.099), (0.009, 0.007, 0.0095)), 0.008, sym=True)   # cleft
    F.add(Ell(c(0.047, -0.056, -0.018), (0.02, 0.022, 0.013), (0, 18, 25)), 0.022, sym=True)  # cheekbones
    F.cut(Ell(c(0.068, -0.068, -0.052), (0.013, 0.02, 0.02)), 0.032, sym=True)       # hollow cheeks
    # brow ridge, scowling: low in the middle
    F.add(Cone(c(0.013, -0.0865, 0.0185), c(0.053, -0.066, 0.0285), 0.0088, 0.0085), 0.012, sym=True)
    F.add(Ell(c(0, -0.0865, 0.022), (0.012, 0.0075, 0.009)), 0.01)
    F.add(Ell(c(0, -0.06, 0.06), (0.05, 0.032, 0.035)), 0.03)                         # forehead
    # eye sockets
    F.cut(Ell(c(0.032, -0.1, 0.003), (0.0195, 0.0155, 0.0125), (0, 0, 14)), 0.012, sym=True)
    # nose
    F.add(Path([c(0, -0.0855, 0.016), c(0, -0.0985, -0.004), c(0, -0.109, -0.0215)], [0.0068, 0.0068, 0.0078]), 0.0075)
    F.add(Ell(c(0, -0.1095, -0.0245), (0.0085, 0.0085, 0.0075)), 0.005)
    F.add(Ell(c(0.0092, -0.0985, -0.027), (0.0054, 0.0092, 0.0056)), 0.006, sym=True)
    F.cut(Ell(c(0.0058, -0.1045, -0.0335), (0.0032, 0.0052, 0.004)), 0.002, sym=True)
    # mouth: muzzle, lips, downturned corners
    F.add(Ell(c(0, -0.0735, -0.06), (0.029, 0.0205, 0.023)), 0.014)
    F.add(Path([c(0.021, -0.0835, MOUTH_Z - 0.0005), c(0.008, -0.0925, MOUTH_Z + 0.0055), c(0, -0.0925, MOUTH_Z + 0.004)], [0.0016, 0.0037, 0.0034]), 0.0035, sym=True)
    F.add(Path([c(0.018, -0.084, MOUTH_Z - 0.005), c(0.007, -0.0905, MOUTH_Z - 0.0075), c(0, -0.0908, MOUTH_Z - 0.0075)], [0.0018, 0.0042, 0.0044]), 0.0035, sym=True)
    F.cut(Ell(c(0, -0.0945, MOUTH_Z - 0.0175), (0.013, 0.008, 0.0035)), 0.005)
    F.cut(Path([c(0.026, -0.0845, MOUTH_Z - 0.0075), c(0.016, -0.0905, MOUTH_Z - 0.0012), c(0, -0.1, MOUTH_Z)], [0.0012, 0.0014, 0.0016]), 0.0012, sym=True)
    F.cut(Box(c(0, -0.08, MOUTH_Z - 0.0004), (0.0185, 0.018, 0.0014), 0.001), 0.001)
    F.cut(Ell(c(0, -0.047, MOUTH_Z + 0.001), (0.023, 0.032, 0.011)), 0.003)             # mouth cavity
    # nasolabial and frown lines
    F.cut(Path([c(0.0165, -0.0965, -0.0275), c(0.0275, -0.086, -0.046), c(0.031, -0.077, -0.062)], [0.0004, 0.0005, 0.0002]), 0.006, sym=True)
    # ears
    F.add(Ell(c(0.0775, 0.012, -0.004), (0.0075, 0.0185, 0.03), (-12, 0, 18)), 0.006, sym=True)
    F.cut(Ell(c(0.086, 0.008, 0.0), (0.0065, 0.0105, 0.018), (-12, 0, 18)), 0.004, sym=True)
    # neck: column, sternomastoids, adam's apple
    F.add(Cone(c(0, 0.018, -0.05), c(0, 0.022, -0.2), 0.054, 0.0595), 0.02)
    F.add(Path([c(0.056, 0.02, -0.055), c(0.038, -0.018, -0.13), c(0.018, -0.032, -0.19)], [0.0125, 0.013, 0.012]), 0.013, sym=True)
    F.add(Ell(c(0, -0.034, -0.128), (0.0085, 0.0085, 0.013)), 0.012)
    # eyelids: a shell around the eyeball with a narrow, angry opening
    for sg in (1, -1):
        e = hc + EYE * (sg, 1, 1)
        F.add(Ell(tuple(e), EYE_R + 0.0027), 0.0045)
        sl, x, y, z = F._box(e - 0.03, e + 0.03, 0)
        lx, ly, lz = (x - e[0]) * sg, y - e[1], z - e[2]        # lx: outwards
        u = np.clip(lx / 0.0148, -1, 1)
        zu = 0.0052 * (1 - u * u) ** 0.6 + 0.0024 * u - 0.0006  # glaring upper lid, lower at the nose
        zl = -0.0044 * (1 - u * u) ** 0.8 + 0.0016 * u + 0.0004
        op = np.maximum(np.maximum(lz - zu, zl - lz), np.maximum(ly + 0.002, np.abs(lx) - 0.0148))
        F.d[sl] = smax(F.d[sl], -op.astype(np.float32), 0.0012)
        F.cut(Ell(tuple(e), EYE_R + 0.0003), 0.0)
    # thick brows as raised hair
    F.add(Path([c(0.0105, -0.0975, 0.0135), c(0.026, -0.0935, 0.0215), c(0.042, -0.083, 0.028), c(0.056, -0.066, 0.0265)],
               [0.0036, 0.0042, 0.0034, 0.0012]), 0.002, sym=True)
    return F


# ---------------------------------------------------------------------------
# Hands: fingerless gloves, bare fingers, double wristband
# ---------------------------------------------------------------------------

def hands_field(s, voxel=0.0013):
    x, y, z = frame(s, 'hand.L')
    w = np.array(s.head('hand.L'))
    tips = [np.array(s.tail(b)) for b in s.bones if b.endswith('3.L')]
    allp = np.array(tips + [w, w - y * 0.06])
    F = Field(allp.min(0) - 0.05, allp.max(0) + 0.05, voxel, reach=0.03)
    p = lambda a, b, c: tuple(w + y * a + x * b + z * c)   # along, palmwards, towards the thumb
    from mathutils import Matrix
    R = s.rest_matrix('hand.L')
    # palm, knuckle row, heel of the hand
    F.add(Box(p(0.05, 0, 0.0), (0.0165, 0.042, 0.039), 0.0155, R))
    F.add(Ell(p(0.087, -0.003, 0.001), (0.0175, 0.02, 0.0435), R), 0.01)
    F.add(Ell(p(0.03, 0.012, -0.022), (0.016, 0.036, 0.017), R), 0.01)
    F.add(Cone(p(0.012, 0.01, 0.019), p(0.052, 0.013, 0.036), 0.0175, 0.0165), 0.012)   # thumb muscle
    F.add(Cone(p(-0.03, 0, 0), p(0.02, 0, 0), 0.031, 0.029), 0.015)
    # fingers
    for f, r in FINGER_R.items():
        b = [f'{f}{i}.L' for i in (1, 2, 3)]
        j = [np.array(s.head(b[0])), np.array(s.head(b[1])), np.array(s.head(b[2])), np.array(s.tail(b[2]))]
        F.add(Cone(j[0], j[1], r * 1.08, r), 0.004 if f != 'thumb' else 0.01)
        F.add(Cone(j[1], j[2], r * 1.02, r * 0.94), 0.0025)
        F.add(Cone(j[2], j[3] - (j[3] - j[2]) * 0.25, r * 0.95, r * 0.82), 0.0025)
        back = -x if f != 'thumb' else -np.array(s.flex_axis_palm['thumb.L'])
        F.add(Ell(tuple(j[1] + back * r * 0.35), r * 0.86), 0.003)                       # knuckle
        tip = j[3] - (j[3] - j[2]) * 0.22
        n = (j[3] - j[2]) / np.linalg.norm(j[3] - j[2])
        nail = Ell(tuple(tip + back * r * 0.74), (r * 0.6, r * 0.6, r * 0.6))
        F.cut(Fn(lambda X, Y, Z, q=tip + back * r * 0.86, b_=back: -((X - q[0]) * b_[0] + (Y - q[1]) * b_[1] + (Z - q[2]) * b_[2]) + 0.0 * X + 100 * np.maximum(
            np.sqrt((X - q[0]) ** 2 + (Y - q[1]) ** 2 + (Z - q[2]) ** 2) - r * 0.8, 0), tip - r, tip + r), 0.0008)
    # glove: a thicker skin over the palm and back, hems at the finger roots
    sl, X, Y, Z = F._box(F.lo, F.lo + F.n * F.v, 0)
    t = (X - w[0]) * y[0] + (Y - w[1]) * y[1] + (Z - w[2]) * y[2]
    lat = (X - w[0]) * z[0] + (Y - w[1]) * z[1] + (Z - w[2]) * z[2]
    glove = smoothstep(GLOVE_T + 0.002, GLOVE_T - 0.002, t - 0.10 * np.clip(0.02 - np.abs(lat - 0.002), 0, 1))
    F.d -= (0.0024 * glove).astype(np.float32)
    # back-of-hand panel seam and knuckle studs
    for i, f in enumerate(('index', 'middle', 'ring', 'pinky')):
        q = np.array(s.head(f + '1.L')) - x * 0.0165 - y * 0.004
        F.add(Ell(tuple(q), (0.0052, 0.0075, 0.0075), R), 0.0008)
    # wristbands
    def ring(t0, half, rad):
        a, b = w + y * (t0 - half), w + y * (t0 + half)

        def f(X, Y, Z):
            tt, _, r = axis_coords(a, b, X, Y, Z, z)
            return smax(np.abs(r - rad * 0.5) - rad * 0.5, np.abs(tt - 0.5) * 2 * half - half, 0.006)
        return Fn(f, np.minimum(a, b) - rad, np.maximum(a, b) + rad)
    F.add(ring(-0.037, 0.0135, 0.0445), 0.002)
    F.add(ring(-0.0095, 0.0145, 0.0425), 0.002)
    return F


FINGER_R = {'thumb': 0.0118, 'index': 0.0101, 'middle': 0.0105, 'ring': 0.01, 'pinky': 0.0088}
GLOVE_T = 0.1035


# ---------------------------------------------------------------------------
# Shoes: chunky high-tops with red laces and pale blue soles
# ---------------------------------------------------------------------------

def shoe_outline(X, Y, cx, grow=0.0):
    """2D distance to the sole outline."""
    d = None
    for (x0, y0, r0), (x1, y1, r1) in zip(SOLE[:-1], SOLE[1:]):
        dx, dy = x1 - x0, y1 - y0
        px, py = X - cx - x0, Y - y0
        t = np.clip((px * dx + py * dy) / (dx * dx + dy * dy), 0, 1)
        e = np.sqrt((px - t * dx) ** 2 + (py - t * dy) ** 2) - (r0 + (r1 - r0) * t) - grow
        d = e if d is None else smin(d, e, 0.012)
    return d


SOLE = [(0.0, 0.034, 0.0405), (-0.002, -0.03, 0.0385), (0.006, -0.112, 0.051), (-0.004, -0.17, 0.0425)]


def shoes_field(s, voxel=0.0018):
    cx = float(s.head('foot.L').x)
    F = Field((cx - 0.085, -0.235, -0.006), (cx + 0.085, 0.1, 0.225), voxel, reach=0.03)
    sl, X, Y, Z = F._box(F.lo, F.lo + F.n * F.v, 0)
    c = lambda x, y, z: (cx + x, y, z)
    # upper
    F.add(Cone(c(0, 0.022, 0.06), c(0, 0.008, 0.158), 0.049, 0.0515))
    F.add(Cone(c(0, 0.02, 0.05), c(0.002, -0.06, 0.047), 0.045, 0.043), 0.03)
    F.add(Cone(c(0.003, -0.06, 0.046), c(0.002, -0.15, 0.034), 0.046, 0.037), 0.02)
    F.add(Ell(c(0.0, -0.15, 0.034), (0.046, 0.055, 0.034)), 0.015)
    F.add(Cone(c(0, -0.03, 0.12), c(0.002, -0.1, 0.062), 0.03, 0.03), 0.025)
    d = F.d
    ol = shoe_outline(X, Y, cx, -0.0025)
    d = smax(d, np.broadcast_to(ol, d.shape).astype(np.float32), 0.012)
    # toe cap step, heel counter step, side panel line
    step = 0.0024 * smoothstep(-0.128, -0.131, Y + 0.25 * np.clip(Z - 0.03, 0, 1)) + 0.0022 * smoothstep(0.03, 0.033, Y) * smoothstep(0.1, 0.097, Z)
    d = d - step.astype(np.float32)
    F.d = d.astype(np.float32)
    # ankle opening
    F.cut(Cone(c(0, 0.006, 0.15), c(0, 0.002, 0.25), 0.0405, 0.045), 0.006)
    F.add(Fn(lambda X, Y, Z: np.sqrt((np.sqrt((X - cx) ** 2 + (Y - 0.0075) ** 2) - 0.0475) ** 2 + ((Z - 0.158 - 0.1 * (Y))) ** 2) - 0.0105,
             (cx - 0.06, -0.055, 0.14), (cx + 0.06, 0.07, 0.18)), 0.005)
    # tongue
    F.add(Path([c(0.002, -0.108, 0.083), c(0, -0.07, 0.112), c(0, -0.052, 0.15), c(0, -0.056, 0.187)], [0.018, 0.019, 0.019, 0.0175]), 0.006)
    # laces
    rows = [(-0.102, 0.0855), (-0.0865, 0.0985), (-0.0735, 0.113), (-0.0665, 0.1295), (-0.0645, 0.1465)]
    sd = lambda q: F.sample(np.array([q]))[0]

    def surface(x, y0, z0, dirv):
        q = np.array(c(x, y0, z0)) + np.array(dirv) * 0.05
        for _ in range(60):
            e = sd(q)
            if e < 0.0018:
                break
            q = q - np.array(dirv) * max(e * 0.6, 0.0004)
        return q
    nrm = [(0, -0.45, 0.89), (0, -0.62, 0.78), (0, -0.8, 0.6), (0, -0.95, 0.3), (0, -0.99, 0.1)]
    lace = []
    MARKS['lace'] = marks = []
    for (y0, z0), n in zip(rows, nrm):
        pts = [surface(xx, y0, z0, n) for xx in np.linspace(-0.023, 0.023, 7)]
        lace.append(pts)
    for pts in lace:
        marks.append(Path(pts, 0.0037))
    for a, b in zip(lace[:-1], lace[1:]):
        marks.append(Path([a[0], (a[3] + b[3]) / 2 + (0, -0.002, 0.002), b[-1]], 0.0028))
        marks.append(Path([a[-1], (a[3] + b[3]) / 2 + (0, -0.002, 0.002), b[0]], 0.0028))
    for v in marks:
        F.add(v, 0.0008)
    # sole: thick rubber slab with a groove, rising at the toe
    rise = 0.008 * smoothstep(-0.13, -0.21, Y)
    ds = smax(shoe_outline(X, Y, cx, 0.0045), np.abs(Z - 0.0175 - rise) - 0.0175, 0.007)
    ds = ds + 0.0022 * np.exp(-((Z - 0.02 - rise) / 0.0022) ** 2)
    tread = 0.004 * (np.cos(Y * 330) > 0.2) * smoothstep(0.006, 0.003, Z)
    F.d = smin(F.d, (ds + tread).astype(np.float32), 0.0015).astype(np.float32)
    return F


# ---------------------------------------------------------------------------
# Closed body proxy for the skin weights
# ---------------------------------------------------------------------------

def proxy_field(s, core, hc, voxel=0.008):
    F = Field((-0.75, -0.3, -0.03), (0.75, 0.2, 1.9), voxel, reach=0.08)
    sl, x, y, z = F._box((-0.29, -0.2, 0.92), (0.29, 0.2, 1.62), 0)
    F.d[sl] = core.on(x, y, z)
    arm_volumes(F, s)
    hc = np.array(hc)
    F.add(Ell(tuple(hc), (0.08, 0.1, 0.115)), 0.02)
    F.add(Cone((0, 0.015, 1.5), tuple(hc + (0, 0.01, -0.06)), 0.06, 0.055), 0.02)
    F.add(Ell((0, 0.02, 0.955), (0.15, 0.112, 0.1)), 0.03)
    F.add(Cone(on(s, 'thigh.L', 0.05), on(s, 'thigh.L', 1), 0.092, 0.065), 0.02, sym=True)
    F.add(Cone(on(s, 'shin.L', 0), on(s, 'shin.L', 1), 0.065, 0.05), 0.02, sym=True)
    F.add(Cone(on(s, 'foot.L', 0), on(s, 'toe.L', 0.8), 0.045, 0.035), 0.02, sym=True)
    F.add(Ell(tuple(on(s, 'foot.L', 0) + (0, 0.02, -0.04)), (0.04, 0.045, 0.04)), 0.02, sym=True)
    F.add(Cone(on(s, 'hand.L', 0), on(s, 'fingers.L', 0.8), 0.04, 0.03), 0.02, sym=True)
    F.cut(Fn(lambda x, y, z: np.maximum(np.abs(x) - 0.012, z - 0.84), (-0.012, -0.2, 0.0), (0.012, 0.2, 0.84)), 0.004)
    return F
