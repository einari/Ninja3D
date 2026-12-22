"""Pose shorthand and procedural motion shared by all characters.

``P(...)`` builds a pose with short, side-symmetric names.  Right side values use
the *same* semantics as the left side (they are mirrored internally), so
``armL=(0, 40, 0), armR=(0, 40, 0)`` lowers both arms.

Rotation semantics (degrees):
  torso (hips/spine/chest/neck/head):  x+ bend forward, y+ tilt to own left, z+ turn to own left
  arm  (upperarm, A-pose rest):         x- swing forward, x+ back, y+ lower to the body, y- raise sideways
  forearm:                              x- bend elbow (hand comes forward/up)
  thigh:                                x- lift knee forward, x+ swing back
  shin:                                 x+ bend knee
  foot:                                 x+ point toes down, x- toes up
Leg IK ``ikL=(dx, dy, dz, pitch[, yaw])``: ankle offset from rest, dx+ outward, dy- forward.
Arm IK ``hL=(x, y, z[, twist])``: wrist position in armature space, x+ outward.
"""
from __future__ import annotations

import math

from .anim import ZERO, add, blend, ease, keys, merge, mirror

ALIASES = {
    'hips': 'hips', 'spine': 'spine', 'chest': 'chest', 'neck': 'neck', 'head': 'head', 'root': 'root',
}
SIDE = {
    'clav': 'clavicle', 'arm': 'upperarm', 'fore': 'forearm', 'hand': 'hand', 'fing': 'fingers',
    'thigh': 'thigh', 'shin': 'shin', 'foot': 'foot', 'toe': 'toe',
}


def _mx(v):
    return (v[0], -v[1], -v[2])


def P(**kw):
    """Pose shorthand (see module doc). Unknown keys are passed through as bone names."""
    pose = {}
    ik, ika, scale = {}, {}, {}
    for k, v in kw.items():
        if v is None:
            continue
        if k == 'loc':
            pose['loc'] = tuple(v)
        elif k in ALIASES:
            pose[ALIASES[k]] = tuple(v)
        elif k in ('ikL', 'ikR'):
            side = k[-1]
            dx, dy, dz = v[0], v[1], v[2]
            pitch = v[3] if len(v) > 3 else 0.0
            yaw = v[4] if len(v) > 4 else 0.0
            roll = v[5] if len(v) > 5 else 0.0
            if side == 'R':
                dx, yaw, roll = -dx, -yaw, -roll
            spec = {'off': (dx, dy, dz), 'rot': (pitch, roll, yaw)}
            ik[side] = spec
        elif k in ('kneeL', 'kneeR'):
            side = k[-1]
            x = v[0] if side == 'L' else -v[0]
            ik.setdefault(side, {})['pole'] = (x, v[1], v[2])
        elif k in ('hL', 'hR'):
            # wrist target relative to the shoulder (chest frame): x+ outward, y- forward, z+ up
            side = k[-1]
            x = v[0] if side == 'L' else -v[0]
            spec = ika.setdefault(side, {})
            spec['rel'] = (x, v[1], v[2])
            if len(v) > 3:
                spec['twist'] = v[3]
        elif k in ('hwL', 'hwR'):
            # absolute wrist position in armature space
            side = k[-1]
            x = v[0] if side == 'L' else -v[0]
            ika.setdefault(side, {})['pos'] = (x, v[1], v[2])
        elif k in ('elbowL', 'elbowR'):
            side = k[-1]
            x = v[0] if side == 'L' else -v[0]
            ika.setdefault(side, {})['pole'] = (x, v[1], v[2])
        elif k in ('hrotL', 'hrotR'):
            side = k[-1]
            ika.setdefault(side, {})['rot'] = tuple(v) if side == 'L' else _mx(v)
        elif k in ('fingL', 'fingR', 'palmL', 'palmR'):
            # where the fingers point and where the palm looks, armature space, x outward (length = weight)
            side = k[-1]
            ika.setdefault(side, {})[k[:-1]] = (v[0] if side == 'L' else -v[0], v[1], v[2])
        elif k == 'prop':
            pose['prop.R'] = tuple(v)
        elif k == 'tyre':
            pose['prop'] = tuple(v)
        elif k == 'tyreLoc':
            pose['locs'] = {'prop': tuple(v)}
        elif k == 'propL':
            pose['prop.L'] = tuple(v)
        elif k == 'scale':
            scale.update(v)
        elif k == 'flex':
            pose['flex'] = dict(v)
        elif k in ('aimL', 'aimR'):
            # direction of the thumb side of the hand, armature space (length = weight)
            ika.setdefault(k[-1], {})['aim'] = tuple(v)
        elif k[-1] in 'LR' and k[:-1] in SIDE:
            bone = f'{SIDE[k[:-1]]}.{k[-1]}'
            pose[bone] = tuple(v) if k[-1] == 'L' else _mx(v)
        else:
            pose[k] = tuple(v)
    # hand rotation without arm IK goes to the hand bone
    for side in list(ika):
        if set(ika[side]) == {'rot'}:
            pose[f'hand.{side}'] = ika.pop(side)['rot']
        elif 'pos' not in ika[side] and 'rel' not in ika[side] and 'fing' not in ika[side]:
            spec = ika.pop(side)
            if 'rot' in spec:
                pose[f'hand.{side}'] = spec['rot']
    for side in list(ik):
        if 'off' not in ik[side] and 'pos' not in ik[side]:
            ik.pop(side)
    if ik:
        pose['ik'] = ik
    if ika:
        pose['ika'] = ika
    if scale:
        pose['scale'] = scale
    return pose


def M(*poses):
    return merge(*poses)


def A(*poses):
    return add(*poses)


def smooth01(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def tri(x):
    """0..1..0 over x in 0..1"""
    return 1 - abs(2 * (x % 1.0) - 1)


# ---------------------------------------------------------------------------
# Locomotion
# ---------------------------------------------------------------------------

def gait(base, stride=0.5, lift=0.12, stance=0.38, contact=0.0, bounce=0.03, drop=0.04, lean=8.0,
         twist=6.0, arm_swing=30.0, fore=-70.0, arm_base=None, width=0.0, toe_off=25.0, heel=-15.0,
         sway=0.0, head_counter=True, extra=None, reach=None, arm_lift=0.25, arm_out=0.08):
    """Procedural walk/run cycle as fn(t).  ``contact`` is the cycle phase where the
    left foot lands; the right foot lands half a cycle later."""

    def foot(p):
        """p: phase since this foot's contact, 0..1 -> (dy, dz, pitch)"""
        if p < stance:
            q = p / stance
            dy = -stride / 2 + stride * q
            pitch = heel * (1 - smooth01(q * 4)) + toe_off * smooth01((q - 0.75) * 4)
            dz = 0.0 + 0.04 * smooth01((q - 0.7) * 3.3)
            return dy, dz, pitch
        q = (p - stance) / (1 - stance)
        dy = stride / 2 - stride * smooth01(q)
        dz = lift * math.sin(math.pi * q) + 0.04 * (1 - smooth01(q * 3))
        pitch = toe_off * (1 - smooth01(q * 2.5)) + heel * smooth01((q - 0.6) * 2.5)
        return dy, dz, pitch

    def fn(t):
        pl = (t - contact) % 1.0
        pr = (t - contact - 0.5) % 1.0
        ly, lz, lp = foot(pl)
        ry, rz, rp = foot(pr)
        # hips lowest just after contacts
        b = math.cos(4 * math.pi * (t - contact - 0.08))
        s_ = math.sin(2 * math.pi * (t - contact))
        tw = twist * s_
        swing = arm_swing * s_
        pose = P(
            loc=(sway * s_, 0, -drop + bounce * b),
            hips=(lean * 0.5, 0, tw),
            spine=(lean * 0.3, 0, -tw * 0.8),
            chest=(lean * 0.2, 0, -tw * 0.9),
            head=(-lean * 0.6 if head_counter else 0, 0, tw * 0.5),
            ikL=(width, ly, lz, lp), ikR=(width, ry, rz, rp),
        )
        if reach:
            # IK arms swinging opposite to the legs, elbows bent by ``fore`` (0 straight .. 1 = 90 deg)
            for side, sg in (('L', s_), ('R', -s_)):
                y = -sg * arm_swing * reach
                z = -(0.92 - 0.42 * fore) * reach + max(0.0, sg) * arm_lift * reach
                x = arm_out * reach
                hy = y - fore * 0.25 * reach
                pose = merge(pose, P(**{f'h{side}': (x, hy, z)}))
        else:
            pose = merge(pose, P(armL=(swing, 0, 0), armR=(-swing, 0, 0),
                                 foreL=(fore + min(0, swing) * 0.4, 0, 0), foreR=(fore + min(0, -swing) * 0.4, 0, 0)))
        p = add(base, pose) if base else pose
        if extra:
            p = add(p, extra(t))
        return p

    return fn


def breathe(amount=1.0, cycles=1.0, phase=0.0):
    """Additive breathing layer."""
    def fn(t):
        w = math.sin(2 * math.pi * (t * cycles + phase))
        return P(loc=(0, 0, -0.006 * amount * (w + 1) / 2), chest=(-1.2 * amount * w, 0, 0),
                 spine=(0.6 * amount * w, 0, 0), head=(0.8 * amount * w, 0, 0),
                 armL=(0, 1.0 * amount * w, 0), armR=(0, 1.0 * amount * w, 0))
    return fn


def shake(amount=1.0, freq=6.0, bones=('chest', 'head')):
    def fn(t):
        out = {}
        for i, b in enumerate(bones):
            out[b] = (amount * math.sin(2 * math.pi * (t * freq + i * 0.3)), amount * 0.6 * math.sin(2 * math.pi * (t * freq * 1.3 + i)), 0)
        return out
    return fn


def cycle(*ks):
    """Like keys() but appends the first key at t=1 so the clip loops."""
    ks = list(ks)
    if ks[-1][0] < 1.0:
        ks.append((1.0, ks[0][1]))
    return keys(*ks)


# ---------------------------------------------------------------------------
# Poses that depend on the character's proportions
# ---------------------------------------------------------------------------

def leg_len(s):
    p = s.params
    return p['hip_h'] - p['ankle_h']


def lie_back(s, hands=((0.5, 0.18, 0.75), (0.75, 0.18, -0.45)), head=(10, 0, 8), knees=0.0, spread=0.1):
    """Lying on the back (feet towards -Y). ``knees`` lifts the knees (0..1).
    ``hands`` are (L, R) targets in reach fractions, chest frame (y+ is towards the ground)."""
    p = s.params
    L = leg_len(s)
    hz = p['hip_h'] + 0.03
    back = 0.11 + p.get('belly', 0.0)
    reach_ = L * (0.86 - 0.25 * knees)
    pose = P(loc=(0, 0.02, -(hz - back)), hips=(-90, 0, 0), spine=(-2, 0, 0), chest=(-2, 0, 0), head=head,
             ikL=(spread, -reach_, 0.02 + 0.25 * knees, -60 + 40 * knees), ikR=(spread * 0.6, -reach_ * 0.95, 0.06 + 0.2 * knees, -50 + 40 * knees))
    return merge(pose, arms(s, L=hands[0], R=hands[1]))


def lie_front(s, hands=((0.45, -0.2, 0.8), (0.6, -0.2, 0.6)), head=(-30, 0, 10), spread=0.1):
    """Lying face down (head towards -Y).  Hand y- is towards the ground."""
    p = s.params
    L = leg_len(s)
    hz = p['hip_h'] + 0.03
    back = 0.12 + p.get('belly', 0.0)
    pose = P(loc=(0, 0.0, -(hz - back)), hips=(90, 0, 0), spine=(0, 0, 0), chest=(-4, 0, 0), head=head,
             ikL=(spread, L * 0.92, 0.05, 80), ikR=(spread * 0.5, L * 0.9, 0.08, 80))
    return merge(pose, arms(s, L=hands[0], R=hands[1]))


def sway(bones, amp=(8, 0, 6), cycles=1.0, lag=0.12):
    """Additive secondary motion for hair/braid chains: each bone lags the previous one."""
    def fn(t):
        out = {}
        for i, b in enumerate(bones):
            ph = 2 * math.pi * (t * cycles - i * lag)
            out[b] = (amp[0] * math.sin(ph), amp[1] * math.sin(ph), amp[2] * math.cos(ph))
        return out
    return fn


def reach(s):
    p = s.params
    return p['upper_arm'] + p['forearm']


def arms(s, **kw):
    """Hand targets as fractions of the arm's reach: arms(s, L=(x, y, z), R=(...))."""
    r = reach(s)
    out = {}
    for side, v in kw.items():
        if v is None:
            continue
        side = side[-1]
        vals = (v[0] * r, v[1] * r, v[2] * r) + tuple(v[3:])
        out[f'h{side}'] = vals
    return P(**out)


# common hand targets (fractions of reach): x+ out, y- forward, z+ up
DOWN = (0.07, 0.03, -0.96)
RELAX = (0.08, -0.08, -0.9)
FIST_LOW = (-0.05, -0.45, -0.55)
FIST_CHEST = (-0.18, -0.55, -0.2)
GUARD_HI = (-0.12, -0.6, 0.05)
FORWARD = (0.0, -0.96, -0.1)
UP = (0.1, -0.05, 0.95)
SIDE = (0.95, -0.05, -0.15)
BACK = (0.15, 0.55, -0.7)
HIP = (0.2, 0.08, -0.62)


def _catmull(pts, q):
    """Closed-free Catmull-Rom through pts [(q, a, b), ...] (q ascending 0..1) at q."""
    for i in range(len(pts) - 1):
        if q <= pts[i + 1][0] or i == len(pts) - 2:
            break
    q0, q1 = pts[i][0], pts[i + 1][0]
    u = 0.0 if q1 == q0 else max(0.0, min(1.0, (q - q0) / (q1 - q0)))
    p0, p1, p2, p3 = pts[max(0, i - 1)], pts[i], pts[i + 1], pts[min(len(pts) - 1, i + 2)]
    out = []
    for k in (1, 2):
        a, b, c, d = p0[k], p1[k], p2[k], p3[k]
        out.append(0.5 * ((2 * b) + (-a + c) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (-a + 3 * b - 3 * c + d) * u ** 3))
    return out


def run(base, stride=0.9, lift=0.3, stance=0.3, leg=0.8, bounce=0.06, drop=0.06, lean=18.0, twist=12.0, reach=None,
        pump=1.0, arm_out=0.08, width=0.02, toe_off=55.0, heel=-12.0, head_counter=True, extra=None):
    """A running cycle as fn(t), from the four keys animators use: contact (the front foot lands ahead
    of the hips, the back leg pushes off), down (the body at its lowest, the knee bent), passing (the
    support leg under the hips, the free foot tucked up behind and coming through high) and flight
    (both feet off the ground, the swing knee driving forward). Each foot is on the ground for
    ``stance`` of the cycle, so there are two flights per cycle when stance < 0.5. The arms pump against
    the legs, elbows bent near 90 degrees, the front fist coming up to the chest."""

    def foot(p):
        if p < stance:
            q = p / stance
            dy = -stride * 0.32 + stride * 0.82 * q
            pitch = heel * (1 - smooth01(q * 3)) + toe_off * smooth01((q - 0.6) * 2.5)
            return dy, 0.0, pitch
        q = (p - stance) / (1 - stance)
        # through the air: heel kick up behind, through high under the hips, reach forward, down
        dy, dz = _catmull([(0.0, stride * 0.5, 0.0), (0.22, stride * 0.48, lift * 1.15), (0.5, stride * 0.05, lift * 1.0),
                           (0.78, -stride * 0.42, lift * 0.55), (1.0, -stride * 0.32, 0.0)], q)
        pitch = toe_off * (1 - smooth01(q * 2.0)) + heel * smooth01((q - 0.65) * 3)
        return dy, max(0.0, dz), pitch

    def fn(t):
        pl = t % 1.0
        pr = (t - 0.5) % 1.0
        ly, lz, lp = foot(pl)
        ry, rz, rp = foot(pr)
        # lowest at the middle of each stance, highest in each flight
        b = -math.cos(2 * math.pi * ((t - stance * 0.5) * 2))
        s_ = math.sin(2 * math.pi * (t + 0.25 - stance * 0.5))
        tw = twist * s_
        pose = P(loc=(0, 0, -drop + bounce * b), hips=(lean * 0.45, 0, tw), spine=(lean * 0.3, 0, -tw * 0.7),
                 chest=(lean * 0.25, 0, -tw * 0.9), head=(-lean * 0.8 if head_counter else 0, 0, tw * 0.4),
                 ikL=(width, ly, lz, lp), ikR=(width, ry, rz, rp))
        if reach:
            for side, sg in (('L', -s_), ('R', s_)):
                fwd = max(0.0, sg)
                y = -sg * 0.5 * reach * pump - 0.12 * reach
                z = -(0.62 - 0.4 * fwd * pump) * reach
                pose = merge(pose, P(**{f'h{side}': (arm_out * reach, y, z)}))
        p = add(base, pose) if base else pose
        if extra:
            p = add(p, extra(t))
        return p

    return fn
