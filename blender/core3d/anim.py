"""Animation authoring: poses, keyed timelines and baking into Blender actions.

An animation is a function of normalized time t (0..1) that returns a pose
(see ``rig.Solver``).  ``keys()`` builds such a function from key poses with
easing; procedural extras (breathing, sway) are added on top with ``add()``.
Animations are baked at 30 fps with linear interpolation, one Blender action
(and one glTF animation) per clip.
"""
from __future__ import annotations

import copy
import math
from dataclasses import dataclass, field

from .rig import Solver, mirror_name

FPS = 30


@dataclass
class Anim:
    name: str            # clip name in the glTF, e.g. "idle"
    source: str          # sprite animation id in CoreWeb, e.g. "sean/01_01"
    duration: float      # seconds
    fn: object           # t (0..1) -> pose
    loop: bool = False
    title: str = ''      # human readable name
    events: list = field(default_factory=list)  # [(t_seconds, label)]
    wind: object = (0.0, 0.0, 0.0)  # acceleration on hair and cloth: a vector or fn(t)
    blend: float | None = None  # cross-fade into this clip in the game (seconds)
    floor: bool = True   # nothing of the body goes through the ground (off: falls below it)
    props: dict = field(default_factory=dict)  # free data for the game, e.g. {'sword': 'hand'}


# ---------------------------------------------------------------------------
# Pose algebra
# ---------------------------------------------------------------------------

def merge(*poses):
    """Deep merge: later poses override earlier ones; ik/ika/scale merge per key."""
    out = {}
    for p in poses:
        if not p:
            continue
        for k, v in p.items():
            if k in ('ik', 'ika', 'scale', 'locs', 'flex') and k in out:
                d = dict(out[k])
                for kk, vv in v.items():
                    if isinstance(vv, dict) and isinstance(d.get(kk), dict):
                        d[kk] = {**d[kk], **vv}
                    else:
                        d[kk] = vv
                out[k] = d
            else:
                out[k] = copy.deepcopy(v)
    return out


def add(*poses):
    """Sum rotations / offsets (for layering procedural motion on top of a pose)."""
    out = copy.deepcopy(poses[0])
    for p in poses[1:]:
        for k, v in p.items():
            if k in ('ik', 'ika'):
                d = out.setdefault(k, {})
                for side, spec in v.items():
                    if side not in d:
                        d[side] = copy.deepcopy(spec)
                        continue
                    for kk, vv in spec.items():
                        if kk in ('off', 'pos', 'rot') and kk in d[side]:
                            d[side][kk] = tuple(a + b for a, b in zip(d[side][kk], vv))
                        else:
                            d[side][kk] = vv
            elif k == 'scale':
                out.setdefault('scale', {}).update(v)
            elif k == 'flex':
                d = out.setdefault('flex', {})
                for b, x in v.items():
                    d[b] = d.get(b, 0.0) + x
            elif k == 'locs':
                d = out.setdefault('locs', {})
                for b, vv in v.items():
                    d[b] = tuple(a + c for a, c in zip(d.get(b, ZERO), vv))
            else:
                if k in out:
                    out[k] = tuple(a + b for a, b in zip(out[k], v))
                else:
                    out[k] = tuple(v)
    return out


def mirror(pose):
    """Swap left/right of a pose."""
    out = {}
    for k, v in pose.items():
        if k == 'loc':
            out[k] = (-v[0], v[1], v[2])
        elif k in ('ik', 'ika'):
            d = {}
            for side, spec in v.items():
                ms = {}
                for kk, vv in spec.items():
                    if kk in ('off', 'pos', 'pole', 'rel', 'fing', 'palm'):
                        ms[kk] = (-vv[0], vv[1], vv[2])
                    elif kk == 'rot':
                        ms[kk] = (vv[0], -vv[1], -vv[2])
                    else:
                        ms[kk] = vv
                d['R' if side == 'L' else 'L'] = ms
            out[k] = d
        elif k in ('scale', 'flex'):
            out[k] = {mirror_name(b): s for b, s in v.items()}
        elif k == 'locs':
            out[k] = {mirror_name(b): (-x[0], x[1], x[2]) for b, x in v.items()}
        else:
            out[mirror_name(k)] = (v[0], -v[1], -v[2])
    return out


def sym(pose_l):
    """A pose given for the left side, plus its mirror for the right side."""
    return merge(pose_l, mirror(pose_l))


def _lerp(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


ZERO = (0.0, 0.0, 0.0)


def blend(p0, p1, t):
    out = {}
    keys = set(p0) | set(p1)
    for k in keys:
        a, b = p0.get(k), p1.get(k)
        if k in ('ik', 'ika'):
            a, b = a or {}, b or {}
            d = {}
            for side in set(a) | set(b):
                sa, sb = a.get(side), b.get(side)
                if sa is None or sb is None:
                    pick = sa if t < 0.5 else sb
                    if pick is not None:
                        d[side] = copy.deepcopy(pick)
                    continue
                ms = {}
                if ('rel' in sa) != ('rel' in sb):
                    d[side] = copy.deepcopy(sa if t < 0.5 else sb)
                    continue
                for kk in set(sa) | set(sb):
                    va, vb = sa.get(kk), sb.get(kk)
                    if isinstance(va, (tuple, list)) or isinstance(vb, (tuple, list)):
                        dflt = ZERO
                        ms[kk] = _lerp(va or dflt, vb or dflt, t)
                    elif isinstance(va, (int, float)) or isinstance(vb, (int, float)):
                        ms[kk] = (va or 0.0) + ((vb or 0.0) - (va or 0.0)) * t
                    else:
                        ms[kk] = va if t < 0.5 else vb
                d[side] = ms
            out[k] = d
        elif k == 'scale':
            a, b = a or {}, b or {}
            out[k] = {bn: a.get(bn, 1.0) + (b.get(bn, 1.0) - a.get(bn, 1.0)) * t for bn in set(a) | set(b)}
        elif k == 'flex':
            a, b = a or {}, b or {}
            out[k] = {bn: a.get(bn, 0.0) + (b.get(bn, 0.0) - a.get(bn, 0.0)) * t for bn in set(a) | set(b)}
        elif k == 'blade' and (a is None or b is None):
            out[k] = tuple(a or b)
        elif k == 'locs':
            a, b = a or {}, b or {}
            out[k] = {bn: _lerp(a.get(bn, ZERO), b.get(bn, ZERO), t) for bn in set(a) | set(b)}
        else:
            out[k] = _lerp(a or ZERO, b or ZERO, t)
    return out


def ease(t, kind='io'):
    if kind == 'lin':
        return t
    if kind == 'in':
        return t * t
    if kind == 'out':
        return 1 - (1 - t) * (1 - t)
    if kind == 'step':
        return 0.0
    return t * t * (3 - 2 * t)


def keys(*ks, ease_kind='io'):
    """keys((t, pose), (t, pose, 'out'), ...) -> fn(t).  The optional third item sets
    the easing of the segment that *ends* at this key."""
    ks = sorted(ks, key=lambda k: k[0])

    def fn(t):
        if t <= ks[0][0]:
            return ks[0][1]
        for i in range(1, len(ks)):
            if t <= ks[i][0]:
                t0, p0 = ks[i - 1][0], ks[i - 1][1]
                t1, p1 = ks[i][0], ks[i][1]
                kind = ks[i][2] if len(ks[i]) > 2 else ease_kind
                u = 0.0 if t1 <= t0 else (t - t0) / (t1 - t0)
                return blend(p0, p1, ease(u, kind))
        return ks[-1][1]

    return fn


def combine(parts):
    """Weighted sum of poses [(weight, pose)], weights adding up to 1 (they may be negative)."""
    out = {}
    lead = max(parts, key=lambda wp: wp[0])[1]

    def tup(vals, keep=False):
        if keep:   # a missing value means "no opinion", not zero
            vals = [(w, v) for w, v in vals if v is not None]
            tot = sum(w for w, _ in vals)
            vals = [(w / tot, v) for w, v in vals] if abs(tot) > 1e-6 else [(1.0, vals[0][1])]
        n = max(len(v) for _, v in vals if v is not None)
        r = [0.0] * n
        for w, v in vals:
            for i, x in enumerate(v or ()):
                r[i] += w * x
        return tuple(r)
    for k in {k for _, p in parts for k in p}:
        vals = [(w, p.get(k)) for w, p in parts]
        if k in ('ik', 'ika'):
            d = {}
            for side in {sd for _, v in vals if v for sd in v}:
                sp = [(w, (v or {}).get(side)) for w, v in vals]
                ref = (lead.get(k) or {}).get(side) or next(v for _, v in sp if v)
                kind = 'rel' if 'rel' in ref else 'pos' if 'pos' in ref else 'off'
                sp = [(w, v) for w, v in sp if v and kind in v]
                tot = sum(w for w, _ in sp)
                sp = [(w / tot, v) for w, v in sp] if tot > 0.05 else [(1.0, ref)]
                d[side] = {}
                for kk in {a for _, v in sp for a in v}:
                    if any(isinstance(v.get(kk), (tuple, list)) for _, v in sp):
                        d[side][kk] = tup([(w, v.get(kk)) for w, v in sp], keep=kk in ('pole', kind))
                    else:
                        d[side][kk] = sum(w * (v.get(kk) or 0.0) for w, v in sp)
            out[k] = d
        elif k in ('scale', 'flex'):
            df = 1.0 if k == 'scale' else 0.0
            out[k] = {b: sum(w * (v or {}).get(b, df) for w, v in vals) for b in {b for _, v in vals if v for b in v}}
            if k == 'scale':
                out[k] = {b: max(0.0, x) for b, x in out[k].items()}
        elif k == 'locs':
            out[k] = {b: tup([(w, (v or {}).get(b)) for w, v in vals]) for b in {b for _, v in vals if v for b in v}}
        else:
            out[k] = tup(vals, keep=k in ('blade', 'free'))
    return out


def flow(*ks, loop=False, tension=0.5):
    """Key poses joined by a spline, so motion runs through the keys instead of stopping at
    each one and follows through past fast ones.  (t, pose) or (t, pose, tag) with tag
    ``'stop'`` (come to rest here) or ``'cut'`` (jump to this pose)."""
    ks = sorted(ks, key=lambda k: k[0])
    if loop:
        ks = [k for k in ks if k[0] < 1.0]
        ks = [(ks[-1][0] - 1.0, *ks[-1][1:])] + ks + [(ks[0][0] + 1.0, *ks[0][1:]), (ks[1][0] + 1.0, *ks[1][1:])]
    T = [k[0] for k in ks]
    Q = [k[1] for k in ks]
    G = [k[2] if len(k) > 2 else None for k in ks]
    n = len(ks)

    def tangent(i, j):
        """Weights of the tangent at key i (per unit time) as {key: weight}."""
        if G[i] in ('stop', 'cut') or i in (0, n - 1) or G[min(i + 1, n - 1)] == 'cut':
            return {}
        # a pose that is held (the same pose is the key before or after) is at rest at both ends of the hold:
        # with speed left in it, it swung past the pose and came back, and a held stance looked like waving
        if Q[i] is Q[i + 1] or Q[i] is Q[i - 1] or Q[i] == Q[i + 1] or Q[i] == Q[i - 1]:
            return {}
        c = 2 * (1 - tension) / (T[i + 1] - T[i - 1])
        return {i + 1: c, i - 1: -c}

    def fn(t):
        if t <= T[0]:
            return Q[0]
        if t >= T[-1]:
            return Q[-1]
        i = next(j for j in range(n - 1) if T[j] <= t < T[j + 1])
        if G[i + 1] == 'cut':
            return Q[i]
        h = T[i + 1] - T[i]
        u = (t - T[i]) / h
        w = {i: 2 * u ** 3 - 3 * u * u + 1, i + 1: -2 * u ** 3 + 3 * u * u}
        for j, m in ((i, (u ** 3 - 2 * u * u + u) * h), (i + 1, (u ** 3 - u * u) * h)):
            for kk, x in tangent(j, i).items():
                w[kk] = w.get(kk, 0.0) + x * m
        return combine([(x, Q[j]) for j, x in w.items()])
    return fn


def spline(*ks, loop=False, tension=0.4):
    """``keys()`` timelines as a spline: 'step' jumps, the other easings come from the motion itself"""
    return flow(*[(k[0], k[1], 'cut') if len(k) > 2 and k[2] == 'step' else (k[0], k[1], k[2]) if len(k) > 2 and k[2] in ('stop', 'cut') else (k[0], k[1])
                  for k in ks], loop=loop, tension=tension)


def layer(base_fn, *extra_fns):
    """Add procedural layers (functions of t returning additive poses) on a base timeline."""
    def fn(t):
        p = base_fn(t) if callable(base_fn) else base_fn
        for f in extra_fns:
            p = add(p, f(t))
        return p
    return fn


def hold(pose):
    return lambda t: pose


def wave(t, cycles=1.0, phase=0.0):
    return math.sin(2 * math.pi * (t * cycles + phase))


# ---------------------------------------------------------------------------
# Baking
# ---------------------------------------------------------------------------

def bake(armature, solver: Solver, anim: Anim, fps=FPS, chains=(), body=None, contact=None):
    """Key every frame of a clip.  ``chains`` (see dynamics.py) are simulated on top of the motion,
    ``body`` (see ground.py) keeps the soles and everything else on top of the ground, ``contact``
    (see contact.py) the chains out of the body."""
    import bpy
    from mathutils import Vector

    nframes = max(1, round(anim.duration * fps))
    act = bpy.data.actions.new(anim.name)
    act.use_fake_user = True
    armature.animation_data_create()
    armature.animation_data.action = act
    prev = {}
    pbs = armature.pose.bones
    frames = []
    for f in range(nframes + 1):
        pose = anim.fn(f / nframes)
        if body and anim.floor:
            pose = body.plant(solver, pose)
        quats, hips_loc, scales, head, world = solver.solve(pose)
        frames.append((pose, quats, hips_loc, scales, head, world, dict(getattr(solver, 'bone_locs', {}))))
    if chains:
        from .dynamics import simulate
        simulate(solver, frames, chains, 1.0 / fps, anim, body=contact)
    scaled = {b for fr in frames for b in fr[3]}          # bones scaled anywhere in the clip are keyed all through it
    for f, (pose, quats, hips_loc, scales, _, _, bl) in enumerate(frames):
        for b, q in quats.items():
            if b in prev and prev[b].dot(q) < 0:
                q = -q
            prev[b] = q
            pb = pbs[b]
            pb.rotation_quaternion = q
            pb.keyframe_insert('rotation_quaternion', frame=f, group=b)
        pbs['hips'].location = hips_loc
        pbs['hips'].keyframe_insert('location', frame=f, group='hips')
        rl = Vector(pose.get('rootloc', (0, 0, 0)))
        pbs['root'].location = solver.R['root'].inverted() @ rl
        pbs['root'].keyframe_insert('location', frame=f, group='root')
        for b in solver.order:
            if b.startswith('prop') or b in bl:
                pbs[b].location = bl.get(b, Vector((0, 0, 0)))
                pbs[b].keyframe_insert('location', frame=f, group=b)
            if b in scaled or b.startswith(('prop', 'aura')):
                sc = scales.get(b, 1.0)
                pbs[b].scale = (sc, sc, sc)
                pbs[b].keyframe_insert('scale', frame=f, group=b)
    act.frame_range = (0, nframes)
    act.use_frame_range = True
    return act


def reset_pose(armature):
    for pb in armature.pose.bones:
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)
        pb.scale = (1, 1, 1)
    if armature.animation_data:
        armature.animation_data.action = None
