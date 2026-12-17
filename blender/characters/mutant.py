"""The mutant - the brute who chases the kid.

From the pictures (assets/sheets/aSEQ3_CHASE, aSEQ14, aSEQ16, aSEQ21_LAUGH, aANGRY): a giant,
hunched so far that the small head sits low between two mountains of shoulder. The skin is a
sickly olive yellow, every muscle drawn. A dark purple-navy vest hangs open over a bare chest and
belly, with a high padded collar that rises behind the head. The head is a blue helmet-mask with a
yellow crest over the crown and a yellow face like a skull, red eyes, round blue discs over the ears;
the jaw opens wide when he roars. Huge grey-blue gauntlets, a blue cuff on the right one. Dark
trousers, brown boots.

What identifies him: the olive mass of shoulders and arms, the tiny blue-and-yellow head, the grey fists.
"""
import math

import numpy as np

from core3d import figure as G
from core3d import sean_sculpt as SS
from core3d.anim import Anim, layer, spline
from core3d.moves import M, P, arms, gait, lie_back, reach, shake
from core3d.rig import humanoid
from core3d.sculpt import Cone, Ell, Field, Fn, smax, smoothstep

NAME = 'Mutant'
TITLE = 'The mutant'
DESCRIPTION = 'Two and a half metres of muscle under a helmet. Laughs a lot, until he stops.'
FPS = 60
EXPORT = dict(export_image_format='WEBP', export_image_quality=86, export_optimize_animation_size=True,
              export_optimize_animation_keep_anim_armature=True)
C = dict(bare=True, skin='#a8a640', dark='#3a3a08', hi='#e0dc80', red='#8a7a30', lip='#3a2a10', brow='#202008', hair='#202008',
         vest='#3a3470', vest_d='#0e0c24', vest_hi='#6a62a8', blue='#1c58a8', blue_d='#061a40', blue_hi='#4a90e0',
         yellow='#f0d000', yellow_d='#7a5a00', glove='#76849a', glove_d='#262c38', glove_hi='#b0bccc',
         pants='#1a2440', pants_d='#060a14', pants_hi='#3a4a70', boot='#6a3a14', boot_d='#200e04', boot_hi='#a0662a')
HEAD_K = 1.15
FACE = G.Face(jaw=1.25, chin=1.2, brow=1.7, cheek=1.6, nose=0.5, nose_w=0.8, lips=0.4, scowl=1.6, neck=2.0, open=0.004, brows=False)
STILLS = [('stance', 0.0, (-30, 4, 9.0, (0, -0.2, 1.3))), ('roar', 0.5, (-20, 2, 7.0, (0, -0.3, 1.6)))]
CHAINS = []


def skeleton():
    s = humanoid(hip_h=1.06, torso=0.86, neck=0.11, head=0.25, shoulder_w=0.47, shoulder_drop=0.06, upper_arm=0.5, forearm=0.46, hand=0.4,
                 arm_down=46, foot=0.34, pelvis_w=0.15, stance=0.1, hunch=30, head_hunch=8, ankle_h=0.1)
    G.add_fingers(s, 2.1)
    hc = s.at('head', 0.4)
    G.add_jaw(s, hc, HEAD_K)
    return s


def build_mesh(s, ar, log=print):
    T = G.Torso(s, 1.95, 1.6)
    H = G.HeadSpace(s.at('head', 0.4), HEAD_K, 1.0, 1.0, -0.04)
    core = G.torso_field(T, 0.005, 1.6, chest=1.08, lo=(-0.62, -0.75, T.base - 0.24), hi=(0.62, 0.5, T.base + 1.2))
    sh, el, wr = (np.array(s.head(b)) for b in ('upperarm.L', 'forearm.L', 'hand.L'))
    kn, an = np.array(s.head('shin.L')), np.array(s.head('foot.L'))
    tv = lambda Pw: T.inv(*Pw.T)
    sk = lambda Pw, n, ao, cav, Q: G.skin(Pw, n, ao, cav, C['skin'], C['dark'], C['hi'], C['red'], 0.5)

    # --- the bare body: shoulders like boulders
    B = G.bare_body(s, T, core, 2.5, 2.2, 0.005)
    on = lambda b, t, oz=0.0, ox=0.0: tuple(np.array(s.at(b, t)) + np.array(s.rest_matrix(b).col[2]) * oz + np.array(s.rest_matrix(b).col[0]) * ox)
    B.add(Ell(on('upperarm.L', 0.02), (0.2, 0.2, 0.19)), 0.08, sym=True)                     # deltoid mass
    B.add(Ell(on('clavicle.L', 0.55, 0.03), (0.12, 0.14, 0.1)), 0.07, sym=True)              # trapezius, up round the neck

    def body_paint(Pw, n, ao, cav, Q):
        p = sk(Pw, n, ao, cav, Q)
        p.lay(0.35 * smoothstep(0.3, -0.6, n[:, 2]), C['dark'])                          # drawn with a hard shadow below
        p.lay(0.3 * smoothstep(0.75, 1.0, n[:, 2]), C['hi'])
        return p
    body = G.Piece('body', B, body_paint, G.BODY_BONES, 9000, blur=1, reach=0.012, uv=1.2,
                   hide=lambda Pv, Q: (G.axis_coords(el, wr, np.abs(Pv[:, 0]), Pv[:, 1], Pv[:, 2])[0] > 0.8) | ((tv(Pv)[2] < 0.97) & (np.abs(Pv[:, 0]) < 0.42)))

    # --- the vest: a shell 3 cm off the torso, open at the front, over the tops of the shoulders, a collar behind the neck
    F = Field((-0.75, -0.85, T.base - 0.06), (0.75, 0.6, T.base + 1.3), 0.0045, reach=0.04)
    sl, x, y, z = F._box(F.lo, F.lo + F.n * F.v, 0)
    base = core.on(x, y, z)
    for sg in (1, -1):
        base = np.minimum(base, Ell((sg * 0.0 + np.array(on('upperarm.L', 0.05))[0] * sg, np.array(on('upperarm.L', 0.05))[1],
                                     np.array(on('upperarm.L', 0.05))[2]), (0.22, 0.22, 0.21)).sd(x, y, z))
    cx, cy, cz = T.inv(x, y, z)
    d = np.abs(base - 0.035) - 0.018
    front = (0.14 + 0.08 * smoothstep(1.15, 1.5, cz)) - np.abs(cx)                     # > 0 inside the opening
    d = smax(d, np.where(cy < 0.0, front * 0.6, -1.0), 0.01)
    d = smax(d, (1.03 - cz) * 0.6, 0.01)
    t, _, _ = G.axis_coords(sh, el, np.abs(x), y, z)
    d = smax(d, (t - 0.42) * 0.5, 0.01)
    F.d = d.astype(np.float32)
    nk = np.array(s.head('neck'))
    F.add(Cone(tuple(nk + (0, 0.14, -0.12)), tuple(nk + (0, 0.17, 0.1)), 0.16, 0.15), 0.06)                  # collar behind the neck
    F.cut(Cone(tuple(nk + (0, -0.02, -0.15)), tuple(nk + (0, -0.08, 0.4)), 0.1, 0.13), 0.03)
    F.d -= (0.006 * G.ridge(cz * 30 + 2 * np.sin(np.arctan2(cx, cy) * 3), 1.5)).astype(np.float32)

    def vest_weights(Pv, Q, skin):
        """The body's weights, without head and neck: the collar would hang on them. Where the nearest
        point of the body is on the head, the vertex follows the chest."""
        w = skin.at(Pv, ['hips', 'spine', 'chest', 'clavicle.L', 'clavicle.R', 'upperarm.L', 'upperarm.R'])
        total = sum(w.values()) if w else np.zeros(len(Pv))
        w['chest'] = w.get('chest', np.zeros(len(Pv))) + (total < 0.5) * 1.0
        return w

    def vest_paint(Pw, n, ao, cav, Q):
        p = G.cloth(Pw, n, ao, cav, C['vest'], C['vest_d'], C['vest_hi'], 0.6, 0.1, 5)
        cx, cy, cz = tv(Pw)
        p.lay(0.6 * G.line(np.abs(cx) - 0.18 - 0.06 * smoothstep(1.1, 1.5, cz), 0.006) * (cy < 0), C['vest_hi'])          # padded edge
        p.lay(0.45 * G.line(cz - 1.2, 0.01) * (cy > 0), '#6a2a5a')                                                     # a stripe across the back
        return p
    vest = G.Piece('vest', F, vest_paint, vest_weights, 6000, reach=0.012, uv=1.0)

    # --- gauntlets
    def glove_paint(Pw, n, ao, cav, Q):
        p = G.cloth(Pw, n, ao, cav, C['glove'], C['glove_d'], C['glove_hi'], 0.55, 0.2, 6)
        p.lay(0.4 * smoothstep(0.6, 1.0, n[:, 2]), C['glove_hi'])
        return p
    GF = G.hand_field(s, 0.0026, fat=1.8)
    GF.add(Cone(tuple(el + (el - wr) * -0.35), tuple(wr + (wr - el) * 0.05), 0.12, 0.13), 0.03)     # the cuff of the gauntlet
    hands = G.Piece('gloves', GF, glove_paint, lambda Pv, Q, k: G.hand_weights(s, Pv), 3600, mirror=True, uv=1.1, reach=0.008)
    cuff = Field(wr - 0.22, wr + 0.22, 0.004, reach=0.03)
    cuff.add(Cone(tuple(wr + (el - wr) * 0.16), tuple(wr + (el - wr) * 0.42), 0.145, 0.14), 0.01)
    cuff.cut(Cone(tuple(wr + (el - wr) * 0.0), tuple(wr + (el - wr) * 0.6), 0.125, 0.12), 0.004)

    def cuff_paint(Pw, n, ao, cav, Q):
        p = G.cloth(Pw, n, ao, cav, C['blue'], C['blue_d'], C['blue_hi'], 0.4, 0.05, 4)
        return p
    band = G.Piece('cuff', cuff, cuff_paint, ['forearm.R', 'hand.R'], 1200, out=lambda P: np.asarray(P) * (-1, 1, 1), inv=lambda P: np.asarray(P) * (-1, 1, 1), uv=0.6, reach=0.006)

    # --- trousers and boots
    F = Field((-0.6, -0.5, an[2] + 0.06), (0.6, 0.45, T.p(0, 0, 1.06)[2]), 0.0045, reach=0.06)
    sl, x, y, z = F._box(F.lo, F.lo + F.n * F.v, 0)
    F.d = np.where(z > s.params['hip_h'] - 0.1, core.on(x, y, z) - 0.014, 1.0).astype(np.float32)
    G.legs(F, s, 1.9, 1.7, 0.0)
    F.add(Ell(on('thigh.L', 0.5), (0.17, 0.17, 0.25)), 0.06, sym=True)
    G.apart(F, s, s.params['hip_h'] - 0.13)
    F.warp(G.trouser_folds(s, 2.0, 1.0, (0.55, 0.85)), (0, -0.5, an[2]), (0.6, 0.45, 1.2), sym=True)
    F.d = smax(F.d, (T.inv(x, y, z)[2] - 1.03).astype(np.float32), 0.006)
    F.cut(Fn(lambda x, y, z: z - an[2] - 0.1 + 0 * x, (-0.6, -0.5, 0), (0.6, 0.45, an[2] + 0.1)), 0.01)

    def pants_paint(Pw, n, ao, cav, Q):
        p = G.cloth(Pw, n, ao, cav, C['pants'], C['pants_d'], C['pants_hi'], 0.85, 0.2, 4)
        p.lay(0.6 * G.line(tv(Pw)[2] - 1.0, 0.012), '#2a1a0a')                                # belt
        return p
    pants = G.Piece('pants', F, pants_paint, G.LEGS, 5200, reach=0.012, uv=0.9, hide=lambda Pv, Q: (core.sample(Pv) < 0.004) & (tv(Pv)[2] > 1.0))
    SF, so, si = G.scaled_shoe(SS, s, 0.38, 1.3, 1.25)

    def boot_paint(Pw, n, ao, cav, q):
        p = G.cloth(q, n, ao, cav, C['boot'], C['boot_d'], C['boot_hi'], 0.5, 0.25, 8)
        p.lay(q[:, 2] < 0.03, '#140a04', 0.8)
        return p
    boots = G.Piece('boots', SF, boot_paint, lambda Pv, Q, k: G.foot_weights(s, Pv), 2400, mirror=True, out=so, inv=si, uv=0.8, reach=0.008)

    # --- the head: a skull face, the jaw that opens
    HF = G.head_sculpt(FACE)
    HF.add(Ell((0.088, 0.02, 0.0), (0.018, 0.04, 0.04)), 0.01, sym=True)                         # discs over the ears
    HF.add(Ell((0, 0.02, 0.07), (0.018, 0.1, 0.05)), 0.03)                                       # the crest

    def head_paint(Pw, n, ao, cav, Q):
        p = G.cloth(Q, n, ao, cav, C['blue'], C['blue_d'], C['blue_hi'], 0.35, 0.05, 3)
        face = smoothstep(-0.055, -0.075, Q[:, 1] - 0.25 * np.clip(Q[:, 2] - 0.02, 0, 1)) * (Q[:, 2] < 0.05)
        crest = smoothstep(0.03, 0.022, np.abs(Q[:, 0])) * (Q[:, 2] > 0.0)
        y = G.cloth(Q, n, ao, cav, C['yellow'], C['yellow_d'], '#fff8a0', 0.4, 0.05, 3)
        p.put(np.maximum(face, crest) > 0.5, y)
        ax = np.abs(Q[:, 0])
        p.lay(0.8 * smoothstep(0.03, 0.02, np.hypot(ax - 0.032, Q[:, 2] - 0.008)) * (Q[:, 1] < -0.05), '#1a0404')      # sockets
        p.lay(0.8 * G.line(np.hypot(ax - 0.088, Q[:, 2]) - 0.026, 0.004) * (ax > 0.07), C['blue_d'])                  # rim of the discs
        return p
    head = G.Piece('head', HF, head_paint, lambda Pv, Q, k: G.head_weights(Q, FACE), 6000, out=H.out, inv=H.inv, sym=True, uv=1.4, reach=0.006,
                   hide=lambda Pv, Q: (Q[:, 2] < -0.19) | ((np.abs(Q[:, 0]) < 0.03) & (Q[:, 1] > -0.079) & (Q[:, 1] < -0.008) & (np.abs(Q[:, 2] - G.MOUTH_Z) < 0.018 + FACE.open)))
    em = G.material('mutant_eyes', image=G.eye_texture('mutant_eyes', '#ff1010', '#ff9050', '#300404', '#e8e0a0', glow=True, pupil=0.3), rough=0.3, glow=4.0)
    parts = G.eyes_and_mouth(NAME, H, FACE, em)
    proxy = G.proxy_field(s, T, H, 2.4, 2.1, 1.8, 1.6)
    return G.build(NAME, ar, [head, body, vest, hands, band, pants, boots], proxy, parts, log=log)


def anims(s):
    H = lambda L=None, R=None: arms(s, L=L, R=R)
    TAU = 2 * math.pi
    a = []

    def add(name, src, dur, fn, loop=False, title='', events=(), wind=(0, 0, 0), blend=None, floor=True):
        base = fn if callable(fn) else (lambda t: fn)
        a.append(Anim(name, f'mutant/{src}', dur, base, loop, title, list(events), wind, blend, floor))

    LEGS = P(loc=(0, 0.04, -0.12), hips=(10, 0, 0), spine=(6, 0, 0), chest=(4, 0, 0), head=(-20, 0, 0),
             ikL=(0.14, -0.2, 0, 0, 16), ikR=(0.14, 0.22, 0, 0, 24))
    STANCE = M(LEGS, H(L=(0.3, -0.3, -0.85), R=(0.32, -0.25, -0.86)), P(elbowL=(1, 0.3, 0), elbowR=(1, 0.3, 0)), G.FIST)
    add('stance', 'aSEQ13', 1.6, layer(lambda t: STANCE, lambda t: P(loc=(0, 0, -0.015 * (1 - math.cos(TAU * t))), chest=(2 * math.sin(TAU * t), 0, 0))),
        loop=True, title='Stands')

    # the lumbering chase, reaching for the kid (aSEQ3_CHASE, aSEQ4_CHASE)
    run = gait(P(chest=(12, 0, 0), head=(-30, 0, 0)), stride=1.5, lift=0.26, stance=0.38, bounce=0.07, drop=0.12, lean=14, twist=12,
               reach=reach(s), arm_swing=0.3, fore=0.6, arm_lift=0.3, arm_out=0.16, width=0.05, toe_off=40, heel=-16, sway=0.04)
    add('run', 'aSEQ4_CHASE', 0.62, lambda t: M(run(t), G.CLAW), loop=True, title='Chases', events=[(0.0, 'step'), (0.5, 'step')])

    # holding the kid up in the right fist (aSEQ5_MKID)
    HOLD = M(LEGS, P(chest=(-4, 0, 10), head=(-10, 0, 14)), H(L=(0.3, -0.25, -0.8), R=(0.0, -0.8, 0.3)), P(elbowR=(1, 0.2, -0.3)), G.FIST,
             G.fingers('R', (60, 70, 40), (20, 30, 30)))
    SHAKE = M(HOLD, H(R=(0.04, -0.78, 0.38)), P(chest=(-6, 0, 14)))
    add('hold', 'aSEQ5_MKID', 0.6, spline((0, HOLD), (0.5, SHAKE), (1.0, HOLD), loop=True), loop=True, title='Holds the kid up')

    # turns round, surprised (aANGRY: the head turns; aSEQ8: he swings round)
    LOOK = M(HOLD, P(head=(-30, 0, 70), chest=(-6, 0, 30), hips=(10, 0, 14)))
    add('surprise', 'aANGRY', 1.2, spline((0, HOLD), (0.3, M(HOLD, P(head=(-24, 0, 30)))), (0.5, LOOK), (1.0, LOOK)), title='Hears something', blend=0.1)
    add('turn', 'aSEQ8', 1.0, spline((0, LOOK), (0.6, M(LOOK, P(hips=(10, 0, 50), chest=(-6, 0, 40), head=(-30, 0, 20)))), (1.0, M(LOOK, P(hips=(10, 0, 70), chest=(-6, 0, 30), head=(-26, 0, 0))))),
        title='Turns round')

    # rising to his full size, growling (aSEQ15), roaring (aSEQ17, aSEQ21_LAUGH)
    TALL = M(P(loc=(0, 0.0, 0.02), hips=(-2, 0, 0), spine=(-14, 0, 0), chest=(-14, 0, 0), head=(4, 0, 0),
               ikL=(0.2, -0.16, 0, 0, 20), ikR=(0.2, 0.18, 0, 0, 24)),
             H(L=(0.7, -0.4, -0.45), R=(0.72, -0.4, -0.4)), P(elbowL=(1, 0.5, -0.2), elbowR=(1, 0.5, -0.2)), G.FIST)
    add('rise', 'aSEQ15', 1.2, spline((0, STANCE), (0.6, TALL), (1.0, TALL)), title='Rises', blend=0.1)
    ROAR = M(TALL, P(head=(-24, 0, 0), chest=(-18, 0, 0), jaw=(28, 0, 0)), H(L=(0.85, -0.2, -0.2), R=(0.86, -0.2, -0.18)), G.CLAW)
    add('roar', 'aSEQ17', 1.0, layer(spline((0, TALL), (0.3, ROAR), (1.0, ROAR)), shake(0.6, 9)), title='Roars', events=[(0.3, 'roar')])
    LAUGH = M(TALL, P(head=(-30, 0, 0), chest=(-16, 0, 0), jaw=(22, 0, 0)), H(L=(0.4, -0.5, -0.5), R=(0.42, -0.5, -0.5)))
    add('laugh', 'aSEQ21_LAUGH', 0.7, layer(lambda t: LAUGH, lambda t: P(chest=(-4 * abs(math.sin(TAU * t * 2)), 0, 0), jaw=(8 * abs(math.sin(TAU * t * 2)), 0, 0),
                                                                    loc=(0, 0, 0.02 * abs(math.sin(TAU * t * 2))))), loop=True, title='Laughs')

    # cut through (aSEQ21_CUT): the laugh stops, the cut goes through him, he sags; he never falls in 1996 (gSEQ22 shows him in pieces)
    HIT = M(TALL, P(head=(10, 0, 0), chest=(14, 0, 0), jaw=(10, 0, 0)), H(L=(0.2, -0.6, -0.3), R=(0.25, -0.55, -0.35)), G.OPEN)
    DOWN = M(lie_back(s, hands=((0.8, 0.2, 0.4), (0.7, 0.2, -0.2)), head=(20, 0, 30), knees=0.2, spread=0.2), G.OPEN)
    add('cut', 'aSEQ21_CUT', 2.6, spline((0, LAUGH), (0.12, HIT), (0.6, M(HIT, P(loc=(0, 0.04, -0.1), hips=(14, 0, 0)))), (1.0, M(HIT, P(loc=(0, 0.08, -0.2), hips=(22, 0, 0), head=(24, 0, 0))))),
        title='Cut through', events=[(0.1, 'cut')], blend=0.03)
    add('dead', 'gSEQ22_BACK', 2.0, lambda t: DOWN, loop=True, title='Lies dead')
    return a
