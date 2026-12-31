"""How they move: the same clips for all of the team, each with his own way of standing. No picture of 1996 has any of it (docs/the-game.md)."""
import math

from core3d.anim import Anim, add, blend, keys, layer, wave
from core3d.moves import M, P, gait, lie_back, run
from core3d.people import FIST, grip

SOFT = ((24, 34, 26), (6, 14, 16))
WIDE = ((2, 14, 14), (-10, 6, 10))
CUP = ((26, 30, 20), (16, 12, 14))                    # round the mug


def face(jaw=0.0, brow=0.0, look=(0, 0), lid=0.0, worry=0.0):
    """As the kid's: ``jaw`` degrees open, ``brow`` metres up, ``worry`` their inner ends up, ``lid`` 0 open .. 1 shut."""
    e = (-look[0], 0, look[1])
    return {'locs': {'brow.L': (0, 0, brow), 'brow.R': (0, 0, brow)}, 'jaw': (jaw, 0, 0), 'eye.L': e, 'eye.R': e,
            'brow.L': (0, worry, 0), 'brow.R': (0, -worry, 0), 'lid.L': (70 * lid, 0, 0), 'lid.R': (70 * lid, 0, 0)}


def anims(p, s):
    out = []
    R = 0.44                                                   # his arm's length: hands are given in parts of it
    h = lambda x, y, z: (x * R, y * R, z * R)
    held = p.thing in ('mug', 'cucumber')
    hands = lambda l, r=None: grip(l, CUP if held else (r or l))
    BASE = M(P(ikL=(0.015, 0, 0, 0, 12), ikR=(0.015, 0, 0, 0, 12), kneeL=(0.3, -1, 0), kneeR=(0.3, -1, 0), elbowL=(0.7, 0.8, -0.1), elbowR=(0.7, 0.8, -0.1),
               hL=h(0.24, -0.12, -0.88), hR=h(0.24, -0.12, -0.88)), hands(SOFT), face())
    # (a mug is carried upright, before him)
    CARRY = P(hR=h(0.05, -0.62, -0.42), elbowR=(0.7, 0.5, -0.6), fingR=(-0.35, -1, 0.0), palmR=(-1, 0.3, 0)) if held else {}

    def clip(name, dur, fn, title, **kw):
        out.append(Anim(name, 'game', dur, fn, title=title, **kw))

    # --- he waits, each in his own way ---
    way = p.stance.get('pose', 'hip')
    lean = P(loc=(0.018, 0, -0.010), hips=(1, -3, 3), spine=(-1, 2, 0), chest=(-2, 2, 1), head=(0, 2, 2), ikL=(0.03, -0.01, 0, 0, 20), ikR=(0.055, 0.02, 0, 0, 30))
    poses = {
        'hip': (P(hL=h(0.34, 0.02, -0.60), elbowL=(1, 0.5, 0), fingL=(-0.7, -0.5, -0.5), palmL=(-0.6, 0.6, 0.2)), hands(FIST, SOFT)),
        'both': (P(hL=h(0.34, 0.02, -0.60), elbowL=(1, 0.5, 0), hR=h(0.34, 0.02, -0.60), elbowR=(1, 0.5, 0), fingL=(-0.7, -0.5, -0.5), palmL=(-0.6, 0.6, 0.2), fingR=(-0.7, -0.5, -0.5), palmR=(-0.6, 0.6, 0.2)), hands(FIST)),
        'pocket': (P(hL=h(0.12, -0.10, -0.78), hR=h(0.12, -0.10, -0.78), elbowL=(1, 0.6, 0), elbowR=(1, 0.6, 0), clavL=(0, -5, 0), clavR=(0, -5, 0)), hands(FIST)),
        'think': (P(hR=h(-0.36, -0.44, 0.10), elbowR=(0.4, -0.3, -1), fingR=(-0.4, -0.3, 1), palmR=(-0.3, 1, 0.2), hL=h(-0.32, -0.42, -0.44), elbowL=(1, 0.1, -0.5), fingL=(-1, -0.1, 0.2), palmL=(0, 1, 0)), hands(SOFT, FIST)),
        'loose': ({}, hands(SOFT)),
        'fists': (P(hL=h(0.30, -0.30, -0.70), hR=h(0.30, -0.30, -0.70), clavL=(0, -5, 0), clavR=(0, -5, 0)), hands(FIST)),
        'mug': (M(P(hL=h(0.14, -0.06, -0.72), elbowL=(1, 0.6, 0)), CARRY), hands(SOFT)),
    }[way]
    f0 = {k: p.stance[k] for k in ('jaw', 'brow', 'lid', 'worry') if k in p.stance}
    st = M(BASE, lean, *poses, face(**f0))

    def fidget(t):
        w = wave(t)
        blink = max(0.0, 1 - abs(t - 0.62) / 0.022)
        q = M(P(chest=(1.2 * w, 0, 0), head=(-0.8 * w, 0, 4 * wave(t * 0.5) * (1 if t < 1 else 0)), loc=(0.004 * w, 0, 0.004 * w), clavL=(0, -1.5 * w, 0), clavR=(0, -1.5 * w, 0),
                ikR=(0, 0, 0, -8 * max(0, wave(t, 6)) * (0.35 < t < 0.75), 0)))
        q['lid.L'] = q['lid.R'] = (70 * (1 - f0.get('lid', 0)) * blink, 0, 0)
        return q
    clip('stand', 3.0, layer(lambda t: st, fidget), 'Waits', loop=True)

    # --- on his feet ---
    wk = gait(None, stride=0.62, lift=0.08, stance=0.58, bounce=0.016, drop=0.030, lean=5, twist=7, arm_swing=0.40, fore=0.12, reach=R, arm_out=0.24, sway=0.010, toe_off=26, heel=-16)
    b0 = M(BASE)
    b0.pop('ik'), b0.pop('ika')

    def pole(q, x=0.7, y=0.9):
        for sd, g in (('L', 1), ('R', -1)):
            q['ika'][sd]['pole'] = (g * x, y, 0.0)
        return q

    def walk(t):
        q = pole(add(b0, wk(t)))
        return M(q, CARRY, P(loc=(0, 0, -0.02 + 0.012 * wave(t, 2))) if held else {})
    clip('walk', 0.95, walk, 'Walks', loop=True)
    rc = run(None, stride=1.02, lift=0.27, stance=0.30, bounce=0.045, drop=0.05, lean=20, twist=13, reach=R, arm_out=0.24, toe_off=60)
    rb = M(b0, grip(FIST, CUP if held else FIST), face(5, 0.004, (0, 0), 0, 4))

    def sprint(t):
        q = pole(add(rb, rc(t)))
        q['neck'] = (3, 0, 0)
        return q
    clip('run', 0.50, sprint, 'Runs', loop=True)
    hp = M(BASE, P(loc=(0, 0, 0.04), hips=(8, 0, -6), spine=(6, 0, 4), chest=(4, 0, 8), head=(-10, 0, -4), ikL=(0.02, -0.34, 0.26, -30), ikR=(0.02, 0.28, 0.20, 60),
                   hL=h(0.62, 0.20, -0.10), hR=h(0.56, -0.52, 0.16), elbowL=(1, 0.5, -0.2), elbowR=(1, 0.5, -0.3)), hands(FIST), face(9, 0.007, (4, 0), 0, 6))
    clip('hop', 0.6, layer(lambda t: hp, lambda t: P(loc=(0, 0, 0.012 * wave(t)), chest=(2 * wave(t), 0, 0))), 'Leaps', loop=True, blend=0.07, floor=False)

    def fall(t):
        a = 2 * math.pi * t
        return M(BASE, P(hips=(6, 0, 0), chest=(-6, 4 * math.sin(a), 0), head=(8, 0, 0), ikL=(0.08, -0.16 + 0.05 * math.sin(a), 0.16, 18), ikR=(0.08, 0.12 - 0.05 * math.sin(a), 0.12, 34),
                         hL=h(0.80, -0.20 * math.cos(a), 0.34 + 0.22 * math.sin(a)), hR=h(0.80, 0.20 * math.cos(a), 0.34 - 0.22 * math.sin(a)), elbowL=(0.3, 1, -0.4), elbowR=(0.3, 1, -0.4)),
                 hands(WIDE), face(16, 0.012, (-8, 0), 0, 16))
    clip('fall', 0.5, fall, 'Falls', loop=True, blend=0.14, floor=False)
    sl = M(BASE, P(loc=(0, 0.13, -0.40), hips=(-48, 0, -8), spine=(10, 0, 4), chest=(16, 0, 5), neck=(14, 0, 0), head=(12, 0, 3), ikL=(0.02, -0.52, 0.03, -34, 6), ikR=(0.05, -0.20, 0.03, -8, 12),
                   kneeL=(0.2, -0.6, 1), kneeR=(0.4, -0.5, 1), hL=h(0.40, 0.40, -0.72), elbowL=(1, 0.6, 0.2), hR=h(0.46, -0.50, 0.44), elbowR=(1, 0.2, -0.4)), hands(WIDE), face(9, 0.007, (6, 0), 0, 8))
    clip('slide', 0.4, layer(lambda t: sl, lambda t: P(chest=(1.5 * wave(t), 0, 0), loc=(0, 0, 0.004 * wave(t, 2)))), 'Slides under', loop=True, blend=0.06)

    def trip(t):
        k = math.sin(math.pi * min(1, t * 1.15)) ** 1.3
        q = sprint((t * 2) % 1.0)
        a = 2 * math.pi * t * 1.6
        w = M(q, P(hL=h(0.5, -0.6 * math.cos(a), 0.5 * math.sin(a) + 0.1), hR=h(0.5, 0.6 * math.cos(a), -0.5 * math.sin(a) + 0.1)), hands(WIDE), face(15, 0.011, (8, 0), 0, 20))
        return add(blend(q, w, min(1, k * 1.6)), P(loc=(0.03 * math.sin(a), 0, -0.06 * k), hips=(15 * k, 5 * math.sin(a) * k, 0), spine=(11 * k, 0, 0), head=(-18 * k, 0, 0)))
    clip('trip', 0.7, trip, 'Stumbles', blend=0.05)

    # --- fists: a wide stance; blows for the hands to lead or, for a foe, whole ---
    low = P(loc=(0, 0, -0.045), ikL=(0.05, -0.13, 0, 0, 6), ikR=(0.06, 0.13, 0, 8, 34))
    fs = M(BASE, low, P(hips=(4, 0, -16), chest=(6, 0, 4), head=(-4, 0, 12), hL=h(0.02, -0.72, -0.06), hR=h(-0.10, -0.50, -0.14), elbowL=(0.7, 0.2, -1), elbowR=(0.7, 0.2, -1)), grip(FIST), face(0, -0.003, (0, 0), 0, -10))
    clip('fists', 0.7, layer(lambda t: fs, lambda t: P(loc=(0, 0, 0.007 * wave(t)), chest=(1.2 * wave(t), 0, 0))), 'Fists up', loop=True, blend=0.10)
    back = M(fs, P(hips=(2, 0, -30), chest=(2, 0, -24), head=(-2, 0, 44), hR=h(0.40, 0.20, -0.10), elbowR=(1, 0.8, 0)), face(6, -0.003, (0, 0), 0, -14))
    hit = M(fs, P(loc=(0, -0.10, -0.07), hips=(8, 0, 22), chest=(10, 0, 26), head=(-8, 0, -36), hR=h(-0.10, -1.05, 0.10), elbowR=(0.8, 0, -0.6), hL=h(0.24, -0.20, -0.30)), face(12, -0.004, (0, 0), 0, -14))
    clip('punch', 0.75, keys((0, fs), (0.28, back), (0.42, hit, 'in'), (0.55, hit), (1.0, fs)), 'Punches', blend=0.06)
    # a throw over the shoulder, a step into it
    tb = M(BASE, P(loc=(0, 0.05, -0.03), hips=(-4, 0, -26), chest=(-8, 0, -24), head=(2, 0, 44), ikL=(0.03, -0.18, 0.06, -14, 4), ikR=(0.05, 0.12, 0, 0, 40),
                   hR=h(0.55, 0.34, 0.52), elbowR=(1, 0.4, -0.3), hL=h(0.10, -0.90, 0.10), elbowL=(1, 0, -0.5)), hands(SOFT, FIST), face(4, 0.002, (0, 0), 0, -8))
    tf = M(BASE, P(loc=(0, -0.13, -0.06), hips=(12, 0, 20), chest=(14, 0, 24), head=(-14, 0, -34), ikL=(0.03, -0.26, 0, 0, 4), ikR=(0.05, 0.22, 0.04, 34, 24),
                   hR=h(-0.10, -1.0, 0.0), elbowR=(1, 0.2, -0.2), hL=h(0.50, 0.30, -0.50), elbowL=(1, 0.8, 0)), hands(SOFT, WIDE), face(12, 0.003, (0, 0), 0, -8))
    clip('throw', 0.8, keys((0, BASE), (0.36, tb), (0.50, tf, 'in'), (0.66, tf), (1.0, BASE)), 'Throws', blend=0.08)
    clip('wind', 0.6, layer(lambda t: tb, lambda t: P(hR=(0, 0.01 * wave(t), 0), chest=(1.5 * wave(t), 0, 0))), 'Draws back', loop=True, blend=0.10)

    # --- struck, beaten, afraid, glad ---
    hu = M(BASE, P(loc=(0, 0.07, -0.05), hips=(-10, 0, 8), chest=(-10, 6, 14), head=(-14, 6, 12), ikL=(0.04, -0.12, 0.03, -12), ikR=(0.05, 0.16, 0, 0, 24), hL=h(0.70, -0.40, -0.10), hR=h(0.66, 0.10, -0.30)), hands(WIDE), face(13, 0.008, (6, 0), 0.75, 18))
    clip('hurt', 0.5, keys((0, BASE), (0.22, hu, 'out'), (0.45, hu), (1.0, BASE)), 'Is hit', blend=0.04)
    lie = M(BASE, lie_back(s, hands=((0.86, 0.10, 0.10), (0.84, 0.10, -0.24)), head=(4, 0, 16), spread=0.09), hands(SOFT), face(8, 0.0, (0, 0), 1.0))
    mid = M(BASE, P(loc=(0, 0.24, -0.38), hips=(-44, 0, 6), chest=(6, 0, 0), head=(16, 0, 0), ikL=(0.05, -0.34, 0.10, -30), ikR=(0.06, -0.22, 0.03, -14), kneeL=(0.3, -0.6, 1), kneeR=(0.3, -0.6, 1),
                    hL=h(0.60, -0.56, 0.24), hR=h(0.60, -0.50, 0.20)), hands(WIDE), face(16, 0.012, (0, 0), 0, 20))
    clip('die', 0.9, keys((0, hu), (0.40, mid, 'in'), (0.62, lie, 'in'), (0.74, add(lie, P(loc=(0, 0, 0.03), head=(8, 0, 0))), 'out'), (0.84, lie, 'in'), (1.0, lie)), 'Falls dead', blend=0.05)
    af = M(BASE, P(loc=(0, 0.03, -0.06), hips=(-4, 0, 0), chest=(6, 0, 0), head=(-4, 0, 0), ikL=(-0.03, 0, 0, 0, -6), ikR=(-0.03, 0.03, 0, 0, -6), kneeL=(-0.1, -1, 0), kneeR=(-0.1, -1, 0),
                   hL=h(-0.10, -0.52, 0.30), hR=h(-0.10, -0.52, 0.24), elbowL=(0.8, 0, -1), elbowR=(0.8, 0, -1), fingL=(0, -0.2, 1), palmL=(0, -1, 0), fingR=(0, -0.2, 1), palmR=(0, -1, 0), clavL=(0, -9, 0), clavR=(0, -9, 0)),
           hands(WIDE), face(14, 0.010, (3, 0), 0, 22))
    clip('afraid', 0.5, layer(lambda t: af, lambda t: P(chest=(1.0 * wave(t, 2), 0, 0), head=(1.2 * wave(t, 3), 0, 1.0 * wave(t, 2)), loc=(0.003 * wave(t, 3), 0, 0))), 'Afraid', loop=True)
    ch = M(BASE, P(hips=(-2, 0, 0), chest=(-6, 0, 0), head=(-4, 0, 0), clavL=(0, -14, 0), clavR=(0, -14, 0), hL=h(0.42, -0.20, 0.84), hR=h(0.42, -0.20, 0.84), elbowL=(1, -0.2, -0.3), elbowR=(1, -0.2, -0.3)), hands(FIST), face(13, 0.009, (0, 0), 0, 4))

    def cheer(t):
        u = abs(math.sin(2 * math.pi * t))
        return add(ch, P(loc=(0, 0, 0.08 * u - 0.03), ikL=(0.02, 0, 0.09 * max(0, wave(t)), 18 * u), ikR=(0.02, 0, 0.09 * max(0, -wave(t)), 18 * u), chest=(0, 5 * wave(t), 0), head=(0, -5 * wave(t), 0)))
    clip('cheer', 0.7, cheer, 'Is glad', loop=True)
    # he laughs, hands on his belly (the villain, over whom he has beaten)
    la = M(BASE, P(loc=(0, 0.02, -0.02), hips=(-6, 0, 0), chest=(-6, 0, 0), head=(-12, 0, 0), hL=h(-0.20, -0.46, -0.62), hR=h(-0.20, -0.46, -0.62), elbowL=(1, 0.2, 0), elbowR=(1, 0.2, 0)), hands(SOFT), face(15, 0.004, (0, 0), 0.4, -6))
    clip('laugh', 0.5, layer(lambda t: la, lambda t: M(P(chest=(3.5 * wave(t, 2), 0, 0), head=(-4 * wave(t, 2), 0, 0), clavL=(0, -4 * wave(t, 2), 0), clavR=(0, -4 * wave(t, 2), 0), loc=(0, 0, 0.008 * wave(t, 2))), {'jaw': (5 * wave(t, 2), 0, 0)})), 'Laughs', loop=True)
    return out
