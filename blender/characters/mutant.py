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
from core3d.moves import M, P, arms, lie_back, reach, run, shake
from core3d.rig import humanoid
from core3d.sculpt import Cone, Ell, Field, Fn, Path, smax, smoothstep

NAME = 'Mutant'
TITLE = 'The mutant'
DESCRIPTION = 'Two and a half metres of muscle under a helmet. Laughs a lot, until he stops.'
FPS = 60
EXPORT = dict(export_image_format='WEBP', export_image_quality=86, export_optimize_animation_size=True,
              export_optimize_animation_keep_anim_armature=True)
# The colours of the pictures (aSEQ13, aSEQ17): he is a cel, lit tone = albedo (render/toon.ts). Skin #8b9343,
# the hood #00578b, the stripe of the face #e3e300, the vest #1b1737 with a #1f0027 stripe, the gauntlets
# #434b57, trousers #00172f, boots #6f4300.
# (written through tools/look/paint.py --exposure 1.1, as the kid's: painted as counted they came out a dark
# green-olive, navy and charcoal beside 1996's pale olive, clear blue and light grey)
C = dict(bare=True, skin='#bfc48b', dark='#9ea474', hi='#cfd49e', red='#aaaf6b', lip='#6a5a30', brow='#404018', hair='#404018',
         vest='#605a81', vest_d='#534b74', vest_hi='#746b8f', band='#660070', blue='#007ea8', blue_d='#006690', blue_hi='#0a8cb4',
         yellow='#ffff00', yellow_d='#d8c400', glove='#8b929b', glove_d='#747b88', glove_hi='#9ea4ac',
         pants='#005a79', pants_d='#004b6b', pants_hi='#0a6484', boot='#ac8b00', boot_d='#927400', boot_hi='#c09a10')
TEX = 3072
# the head is small on him: in aSEQ13 it is a ninth of the width of his shoulders
HEAD_K = 1.12
# the face of aSEQ17 and aSEQ21_LAUGH: a big square jaw and chin, a heavy brow knotted down into a V over
# narrow eyes, the forehead furrowed up from it, a small flat nose, and a mouth as wide as the face that
# opens on both rows of teeth when he roars
FACE = G.Face(jaw=1.5, chin=1.35, brow=2.0, cheek=1.2, nose=0.45, nose_w=1.3, lips=0.7, scowl=3.0, neck=1.15, open=0.004, brows=True, rigid=True, mouth_w=1.85,
              lid=-0.0012)
STILLS = [('stance', 0.0, (-30, 4, 9.0, (0, -0.2, 1.3))), ('roar', 0.5, (-20, 2, 7.0, (0, -0.3, 1.6)))]
CHAINS = []


def skeleton():
    # aSEQ13, measured: as broad over the shoulders as he is tall, the trunk as long as the legs, the head an
    # eighth of the shoulders' width and sunk between them
    s = humanoid(hip_h=0.98, torso=0.9, neck=0.06, head=0.25, shoulder_w=0.76, shoulder_drop=0.04, upper_arm=0.5, forearm=0.46, hand=0.5,
                 arm_down=46, foot=0.34, pelvis_w=0.15, stance=0.1, hunch=30, head_hunch=8, ankle_h=0.1)
    G.add_fingers(s, 2.8)
    hc = s.at('head', 0.4)
    G.add_jaw(s, hc, HEAD_K)
    return s


def build_mesh(s, ar, log=print):
    T = G.Torso(s, 3.1, 2.0)
    H = G.HeadSpace(s.at('head', 0.4), HEAD_K, 1.18, 1.08, -0.12)
    core = G.torso_field(T, 0.005, 1.6, chest=1.08, lo=(-0.95, -0.85, T.base - 0.24), hi=(0.95, 0.65, T.base + 1.25))
    sh, el, wr = (np.array(s.head(b)) for b in ('upperarm.L', 'forearm.L', 'hand.L'))
    kn, an = np.array(s.head('shin.L')), np.array(s.head('foot.L'))
    tv = lambda Pw: T.inv(*Pw.T)
    sk = lambda Pw, n, ao, cav, Q: G.skin(Pw, n, ao, cav, C['skin'], C['dark'], C['hi'], C['red'], 0.5)

    # --- the bare body: shoulders like boulders
    B = G.bare_body(s, T, core, 3.3, 2.5, 0.005, box=0.8, depth=(-0.82, 0.6))
    on = lambda b, t, oz=0.0, ox=0.0: tuple(np.array(s.at(b, t)) + np.array(s.rest_matrix(b).col[2]) * oz + np.array(s.rest_matrix(b).col[0]) * ox)
    B.add(Ell(tuple(np.array(on('upperarm.L', 0.1)) + (0, 0, 0.07)), (0.31, 0.3, 0.3)), 0.06, sym=True)                   # deltoid mass: a ball as big as his head twice over
    B.add(Ell(on('clavicle.L', 0.55, 0.03), (0.12, 0.14, 0.1)), 0.07, sym=True)              # trapezius, up round the neck

    # the head sits low in front of the chest: the chest gives way round it and in front of it, down to where
    # the jaw drops in a roar
    hc0 = np.array(s.at('head', 0.4))
    B.cut(Cone(tuple(hc0 + (0, 0.06, 0.0)), tuple(hc0 + (0, -0.6, -0.03)), 0.2, 0.27), 0.04)

    def body_paint(Pw, n, ao, cav, Q):
        p = sk(Pw, n, ao, cav, Q)
        p.lay(0.35 * smoothstep(0.3, -0.6, n[:, 2]), C['dark'])                          # drawn with a hard shadow below
        p.lay(0.3 * smoothstep(0.75, 1.0, n[:, 2]), C['hi'])
        # the chest as aSEQ15 draws it: two slabs, a dark line under each with its shadow below, and the
        # breastbone's line between them
        cx, cy, cz = tv(Pw)
        ax = np.abs(cx)
        # (the trunk's own measure: the fold under the pecs is at 1.2, the collar bones near 2)
        p.lay(0.7 * G.line(cx, 0.002) * (cy < 0) * smoothstep(1.2, 1.26, cz) * smoothstep(1.95, 1.7, cz), '#3a2a00')
        p.lay(0.45 * smoothstep(1.2, 1.32, cz) * smoothstep(1.5, 1.32, cz) * (cy < 0) * (ax < 0.2), C['dark'])      # the slabs' undersides, shaded
        return p
    body = G.Piece('body', B, body_paint, G.BODY_BONES, 9000, blur=1, reach=0.012, uv=1.2,
                   hide=lambda Pv, Q: (G.axis_coords(el, wr, np.abs(Pv[:, 0]), Pv[:, 1], Pv[:, 2])[0] > 0.8) | ((tv(Pv)[2] < 0.97) & (np.abs(Pv[:, 0]) < 0.6)))

    # --- the vest: a shell 3 cm off the torso, open at the front, over the tops of the shoulders, a collar behind the neck
    F = Field((-1.0, -0.9, T.base - 0.06), (1.0, 0.7, T.base + 1.35), 0.005, reach=0.04)
    sl, x, y, z = F._box(F.lo, F.lo + F.n * F.v, 0)
    base = core.on(x, y, z)
    # (the trunk only: the shoulders are bare, two olive balls beside it, in every picture)
    cx, cy, cz = T.inv(x, y, z)
    # (round 6, aSEQ13 and aSEQ21_LAUGH beside ours: the vest is a BIG thing - it stands well off him, and its yoke
    # lies out over the inner third of each shoulder ball; ours was a waistcoat)
    d = np.abs(base - 0.062) - 0.04              # padded: a thick quilted thing, not a shirt
    # (aSEQ13: the vest covers the trunk from the collar to the belt; it hangs open on a strip of chest and belly
    # a quarter of the trunk wide)
    # (cx is in the trunk's own measure, a third of a metre to the unit here: seen in Blender, 0.1 left the vest
    # two rags at the armpits)
    # (a V: a hand wide at the belt, the whole chest between the pecs at the top, as aSEQ15 shows it from below)
    # (aSEQ15: above the belly it falls wide open, off the pecs)
    front = (0.045 + 0.055 * smoothstep(1.05, 1.45, cz)) - np.abs(cx)                       # > 0 inside the opening
    d = smax(d, np.where(cy < 0.0, front * 0.6, -1.0), 0.01)
    d = smax(d, (0.88 - cz) * 0.6, 0.01)
    t, _, _ = G.axis_coords(sh, el, np.abs(x), y, z)
    d = smax(d, (t - 0.3) * 0.5, 0.01)
    F.d = d.astype(np.float32)
    nk = np.array(s.head('neck'))
    # No hood and no high collar: in every picture the vest lies over the shoulders as a yoke and its collar is a
    # low padded roll round the back of the neck, ending at the front in two short points beside the jaw.
    # (only behind the neck, a quarter turn to each side, tapering out: round to the front it lay through his
    # jaw whenever the head came forward or turned)
    AR = np.linspace(-1.15, 1.15, 11)
    ring = [(0.21 * math.sin(a), 0.1 + 0.15 * math.cos(a), 0.03) for a in AR]
    F.add(Path([tuple(nk + q) for q in ring], [0.012 + 0.034 * math.cos(a / 1.15 * 1.4) ** 2 for a in AR]), 0.03)
    # and the vest keeps clear of the head: a hollow round where the head is and where it goes when he thrusts
    # it forward and down
    F.cut(Cone(tuple(nk + (0, 0.02, 0.02)), tuple(nk + (0, -0.3, -0.1)), 0.2, 0.22), 0.03)
    F.cut(Ell(tuple(nk + (0, -0.02, 0.14)), (0.19, 0.2, 0.2)), 0.03)
    F.d -= (0.006 * G.ridge(cz * 30 + 2 * np.sin(np.arctan2(cx, cy) * 3), 1.5)).astype(np.float32)

    def vest_weights(Pv, Q, skin):
        """The body's weights, without head and neck: the collar would hang on them. Where the nearest
        point of the body is on the head, the vertex follows the chest."""
        # (nor the arms: hung on them, the front flew open as soon as he lifted his fists)
        w = skin.at(Pv, ['hips', 'spine', 'chest'])
        total = sum(w.values()) if w else np.zeros(len(Pv))
        w['chest'] = w.get('chest', np.zeros(len(Pv))) + (total < 0.5) * 1.0
        return w

    def vest_paint(Pw, n, ao, cav, Q):
        p = G.cloth(Pw, n, ao, cav, C['vest'], C['vest_d'], C['vest_hi'], 0.6, 0.1, 5)
        cx, cy, cz = tv(Pw)
        p.lay(0.6 * G.line(np.abs(cx) - 0.06 - 0.055 * smoothstep(1.05, 1.45, cz), 0.004) * (cy < 0), C['vest_hi'])         # padded edge
        p.lay(0.9 * smoothstep(0.03, 0.022, np.abs(cz - 1.27)) * (cy < 0.02), C['band'])                                  # the purple band across the chest
        p.lay(0.45 * G.line(cz - 1.2, 0.01) * (cy > 0), '#6a2a5a')                                                     # a stripe across the back
        return p
    vest = G.Piece('vest', F, vest_paint, vest_weights, 6000, reach=0.012, uv=1.0)

    # --- gauntlets
    def glove_paint(Pw, n, ao, cav, Q):
        p = G.cloth(Pw, n, ao, cav, C['glove'], C['glove_d'], C['glove_hi'], 0.55, 0.2, 6)
        p.lay(0.4 * smoothstep(0.6, 1.0, n[:, 2]), C['glove_hi'])
        return p
    GF = G.hand_field(s, 0.003, fat=2.2)
    # the gauntlet: a bucket of a cuff from the middle of the forearm to the wrist, wider at its mouth (aSEQ13)
    BK = Field(np.minimum(el, wr) - 0.34, np.maximum(el, wr) + 0.34, 0.005, reach=0.03)
    BK.add(Cone(tuple(el + (wr - el) * 0.28), tuple(wr + (wr - el) * 0.08), 0.24, 0.19), 0.02)
    BK.cut(Cone(tuple(el + (wr - el) * 0.0), tuple(el + (wr - el) * 0.4), 0.2, 0.2), 0.01)                 # its open mouth
    bucket = G.Piece('bucket', BK, glove_paint, lambda Pv, Q, k: {'forearm.L': (Pv[:, 0] > 0) * 1.0, 'forearm.R': (Pv[:, 0] <= 0) * 1.0},
                     1600, mirror=True, uv=0.8, reach=0.008)
    hands = G.Piece('gloves', GF, glove_paint, lambda Pv, Q, k: G.hand_weights(s, Pv), 3600, mirror=True, uv=1.1, reach=0.008)
    cuff = Field(wr - 0.36, wr + 0.36, 0.005, reach=0.03)
    cuff.add(Cone(tuple(wr + (el - wr) * 0.12), tuple(wr + (el - wr) * 0.3), 0.215, 0.235), 0.01)     # a band at the wrist, under the fist
    cuff.cut(Cone(tuple(wr + (el - wr) * 0.0), tuple(wr + (el - wr) * 0.8), 0.19, 0.21), 0.004)

    def cuff_paint(Pw, n, ao, cav, Q):
        p = G.cloth(Pw, n, ao, cav, C['blue'], C['blue_d'], C['blue_hi'], 0.4, 0.05, 4)
        return p
    # (on his left arm: aSEQ13 faces us and has it at the right of the picture)
    band = G.Piece('cuff', cuff, cuff_paint, ['forearm.L', 'hand.L'], 1200, uv=0.6, reach=0.006)

    # --- trousers and boots
    F = Field((-0.6, -0.5, an[2] + 0.06), (0.6, 0.45, T.p(0, 0, 1.06)[2]), 0.0045, reach=0.06)
    sl, x, y, z = F._box(F.lo, F.lo + F.n * F.v, 0)
    # the seat of the trousers: the trunk where it lies within a round of the hips. (Taken as all of the trunk
    # above a level, its underside was a flat shelf sticking out between and behind the legs.)
    hp = np.array(s.head('hips'))
    seat = (np.sqrt(((x - hp[0]) / 0.46) ** 2 + ((y - hp[1]) / 0.3) ** 2 + ((z - hp[2] - 0.04) / 0.3) ** 2) - 1.0) * 0.3
    F.d = smax(core.on(x, y, z) - 0.014, seat, 0.04).astype(np.float32)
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
    def helmet(F):
        # the helmet-hood: a tall skull, a raised crest from the brow over the crown (aSEQ17)
        F.add(Ell((0, 0.03, 0.05), (0.08, 0.108, 0.102)), 0.02)
        F.add(Ell((0, 0.05, -0.04), (0.078, 0.075, 0.07)), 0.03)                                 # down over the back of the neck
        # (low and broad: a crest, not a knob on a dome)
        F.add(Path([(0, -0.072, 0.05), (0, -0.04, 0.12), (0, 0.04, 0.135), (0, 0.11, 0.08)], [0.02, 0.03, 0.03, 0.018]), 0.02)
        # discs over the ears: aANGRY draws one a quarter of the head high, a rim round a sunk middle
        F.add(Cone((0.08, 0.012, -0.002), (0.098, 0.012, -0.002), 0.042, 0.039), 0.006, sym=True)
        F.cut(Cone((0.093, 0.012, -0.002), (0.12, 0.012, -0.002), 0.024, 0.026), 0.004, sym=True)
        F.cut(Ell((0.104, 0.012, -0.002), (0.008, 0.02, 0.02)), 0.004, sym=True)
        # the face of a skull, drawn big so that it reads under flat light: a heavy brow low in the middle,
        # deep sockets under it, high cheekbones, a nose of two holes, a square chin
        F.add(Path([(0.064, -0.074, 0.026), (0.03, -0.1, 0.016), (0.0, -0.106, 0.006)], [0.009, 0.013, 0.012]), 0.008, sym=True)
        F.cut(Ell((0.031, -0.104, -0.008), (0.021, 0.022, 0.016), (0, 0, -10)), 0.005, sym=True)
        F.add(Ell((0.054, -0.08, -0.03), (0.022, 0.02, 0.014)), 0.01, sym=True)
        F.add(Ell((0, -0.074, -0.114), (0.046, 0.032, 0.02)), 0.02)
        F.cut(Ell((0.0075, -0.106, -0.032), (0.0065, 0.012, 0.008)), 0.003, sym=True)
        # he has no neck to see: the head sits between the shoulders, the jaw on the chest. The column under the
        # head is cut off just below the chin (it hung in front of the chest as a block when he raised his head)
        F.cut(Ell((0, 0.0, -0.27), (0.3, 0.3, 0.125)), 0.012)
    HF = G.head_sculpt(FACE, extra=helmet)

    def head_paint(Pw, n, ao, cav, Q):
        p = G.cloth(Q, n, ao, cav, C['blue'], C['blue_d'], C['blue_hi'], 0.35, 0.05, 3)
        # the yellow face: the whole front from the brow to the chin, a blue rim round it at the temples and jaw
        ax = np.abs(Q[:, 0])
        # (the hood frames it in blue: at the temples, down the cheeks, round under the chin, as aSEQ17 draws it)
        # aSEQ17: a broad yellow stripe runs from the crown down the middle of the face, over the furrowed brow,
        # between the eyes, the nose and the mouth, to the lower lip; everything beside it is the blue hood:
        # temples, cheeks, the jaw, and the chin piece under the mouth
        # (sweep 3, the book at 106-112 s and 124-128 s: the stripe is broadest over the cheekbones, ends at the
        # upper lip - the jaw is blue - and the eyes are slanting slits in it, not black hollows across it)
        wide = 0.04 + 0.004 * smoothstep(0.02, 0.1, Q[:, 2]) + 0.016 * np.exp(-((Q[:, 2] + 0.028) / 0.028) ** 2)
        face = smoothstep(wide + 0.003, wide - 0.003, ax) * smoothstep(G.MOUTH_Z - 0.012, G.MOUTH_Z - 0.004, Q[:, 2]) * (Q[:, 1] < 0.09)
        crest = face * 0
        y = G.cloth(Q, n, ao, cav, C['yellow'], C['yellow_d'], '#ffff40', 0.4, 0.03, 3)
        p.put(np.maximum(face, crest) > 0.5, y)
        # the sockets: black under the knotted brow, out to the temples (the red eyes glow in them)
        sock = np.hypot((ax - 0.031) / 0.021, (Q[:, 2] + 0.004 - 0.45 * (ax - 0.03)) / 0.0085)
        p.lay(1.0 * smoothstep(1.15, 0.85, sock) * (Q[:, 1] < -0.04), '#08040c')
        # the lips: a dark line round the mouth, the chin piece blue below it
        p.lay(0.85 * smoothstep(0.012, 0.004, np.abs(np.abs(Q[:, 2] - G.MOUTH_Z) - 0.02)) * (ax < 0.05) * (Q[:, 1] < -0.05), '#2a1400')
        # the front of the neck under the chin is bare: olive, as the chest (aSEQ17)
        neck = smoothstep(-0.115, -0.135, Q[:, 2]) * (Q[:, 1] < 0.02)
        p.put(neck > 0.5, sk(Pw, n, ao, cav, Q))
        # the shadow under the knotted brow: a dark wedge round each eye, deepest at the nose
        under = (Q[:, 2] - 0.004) + 0.35 * (0.05 - ax)
        p.lay(0.9 * smoothstep(0.012, 0.004, np.abs(under)) * smoothstep(0.062, 0.05, ax) * smoothstep(0.012, 0.016, ax) * (Q[:, 1] < -0.05), '#2a1004')
        # furrows up the forehead from the knot of the brow, as drawn
        fur = np.abs(np.sin((ax * 1.6 + (Q[:, 2] - 0.03) * 0.5) * 200)) < 0.1
        p.lay(0.8 * fur * smoothstep(0.02, 0.035, Q[:, 2]) * smoothstep(0.085, 0.06, Q[:, 2]) * (face > 0.5) * (ax < 0.04), C['yellow_d'])
        p.lay(0.7 * G.line(np.hypot(ax - 0.1, Q[:, 2] + 0.002) - 0.026, 0.004) * (ax > 0.085), C['blue_d'])          # rim of the discs
        p.lay(0.6 * smoothstep(0.76, 0.6, cav) * (face > 0.5), C['yellow_d'])    # wrinkles drawn in the creases
        p.lay(0.9 * smoothstep(0.58, 0.42, cav) * (face > 0.5), '#3a2a00')      # and the deepest ones inked
        return p
    head = G.Piece('head', HF, head_paint, lambda Pv, Q, k: G.head_weights(Q, FACE), 6000, out=H.out, inv=H.inv, sym=True, uv=1.4, reach=0.006,
                   hide=lambda Pv, Q: (Q[:, 2] < -0.145) | ((np.abs(Q[:, 0]) < 0.03) & (Q[:, 1] > -0.079) & (Q[:, 1] < -0.008) & (np.abs(Q[:, 2] - G.MOUTH_Z) < 0.018 + FACE.open))
                   | ((np.hypot(Q[:, 0] / (0.03 * FACE.mouth_w), (Q[:, 2] - G.MOUTH_Z) / (0.016 + FACE.open)) < 1) & (Q[:, 1] > -0.079) & (Q[:, 1] < -0.008)),
                   # the lips part all along the mouth: every face touching the line between them goes
                   cut=lambda Pv, Q: ((np.abs(Q[:, 0]) < 0.031 * FACE.mouth_w) & (Q[:, 1] < -0.008) & (np.abs(Q[:, 2] - G.MOUTH_Z) < 0.02), Q[:, 2] - G.MOUTH_Z - 0.001))
    em = G.material('mutant_eyes', image=G.eye_texture('mutant_eyes', '#ff1010', '#ff9050', '#0a0204', '#f0ecd0', glow=True, pupil=0.12, mouth=('#3a0206', '#c01828'),
                                                      tongue=('#5a0410', '#e03040')), rough=0.3, glow=0.8)
    mm = G.material('mutant_mouth', image=G.eye_texture('mutant_mouth', '#ff1010', '#ff9050', '#ff3010', '#f0ecd0', glow=True, pupil=0.12, mouth=('#3a0206', '#c01828'),
                                                        tongue=('#5a0410', '#e03040')), rough=0.4)
    parts = G.eyes_and_mouth(NAME, H, FACE, em, teeth=True, tongue=True, mouth_mat=mm, roomy=True)
    proxy = G.proxy_field(s, T, H, 3.2, 2.5, 1.8, 1.6, box=0.8)
    return G.build(NAME, ar, [head, body, vest, hands, bucket, band, pants, boots], proxy, parts, tex=TEX, log=log)


def anims(s):
    H = lambda L=None, R=None: arms(s, L=L, R=R)
    TAU = 2 * math.pi
    a = []

    def add(name, src, dur, fn, loop=False, title='', events=(), wind=(0, 0, 0), blend=None, floor=True):
        base = fn if callable(fn) else (lambda t: fn)
        a.append(Anim(name, f'mutant/{src}', dur, base, loop, title, list(events), wind, blend, floor))

    LEGS = P(loc=(0, 0.04, -0.12), hips=(10, 0, 0), spine=(6, 0, 0), chest=(4, 0, 0), head=(-20, 0, 0),
             ikL=(0.14, -0.2, 0, 0, 16), ikR=(0.14, 0.22, 0, 0, 24))
    # aSEQ13: squared up to the ninja, legs wide and bent, the fists out to the sides at belly height, half open
    WIDE = P(loc=(0, 0.04, -0.2), hips=(10, 0, 0), spine=(6, 0, 0), chest=(4, 0, 0), head=(-20, 0, 0),
             ikL=(0.3, -0.12, 0, 0, 24), ikR=(0.3, 0.05, 0, 0, 30))
    # (roto.py over aSEQ13: the arms hang, the upper arms straight down from the shoulders, the gauntlets in front
    # of the thighs, the hands open)
    STANCE = M(WIDE, H(L=(0.26, -0.3, -0.84), R=(0.26, -0.3, -0.84)), P(elbowL=(1, 0.3, -0.1), elbowR=(1, 0.3, -0.1)), G.OPEN)
    # aSEQ13 is four pictures: he stands square to us, the arms hanging (0); swings round to his right, the fists
    # coming up (1); and is in his fighting stance (2, 3): the left side forward, the left fist with its blue
    # cuff thrust at us, the right fist up beside the chin, the legs in a long stride
    # (fitted by numbers with roto.py --pose: the camera is at his knees, he leans down at it with the trunk
    # swung to his right, so the left shoulder and fist come at us and the head sits below the shoulders)
    # aSEQ13, looked at again beside ours (sweep 3): he does not turn or lean aside - he stands square to us,
    # sunk in the knees with the feet wide, the trunk a little forward, the head up in the middle of the picture
    # between the two great shoulders, and both fists held out in front of him low and wide, as big as his chest.
    # The four pictures only rock him: no change of pose.
    # (that reading was wrong: laid over aSEQ13 by roto.py at 103 s the square pose misses every joint, and the
    # first fitting - the trunk swung to his right, his left shoulder and fist at us - falls on the picture's
    # head, near shoulder and far fist. Back to it, the near fist a little higher.)
    FIGHT = M(P(loc=(0, 0.1, -0.12), hips=(22, 5, -24), spine=(8, 0, -8), chest=(8, 0, -10), head=(-26, 18, 42), ikL=(0.8, -0.4, 0, 0, 20), ikR=(0.8, 0.3, 0, 0, 50)),
              H(L=(0.3, -0.22, -0.18), R=(-0.55, -0.65, -0.15)), P(elbowL=(1, 0.4, 0.7), elbowR=(1, 0.4, 0.7)), G.FIST)
    add('stance', 'aSEQ13', 1.6, layer(lambda t: FIGHT,
                                       lambda t: P(loc=(0, 0, -0.02 * (1 - math.cos(TAU * t * 2))), chest=(2 * math.sin(TAU * t * 2), 0, 0))),
        title='Squares up', blend=0.05)

    # the lumbering chase, reaching for the kid (aSEQ3_CHASE, aSEQ4_CHASE)
    # a heavy run: long strides, the body low and far forward, the claws reaching out in front
    # (aSEQ3_CHASE 32-42, where he is near: the trunk nearly upright, long strides, and both huge gloves held out
    # in front of him, reaching for the kid, one higher than the other, swaying with the stride)
    lumber = run(P(chest=(8, 0, 0), head=(-18, 0, 0)), stride=1.6, lift=0.36, stance=0.36, bounce=0.08, drop=0.1, lean=9, twist=10,
                 reach=reach(s), pump=0.7, arm_out=0.18, width=0.06, toe_off=45, heel=-14)
    grab = lambda t: H(L=(0.34, -0.82, -0.12 + 0.07 * math.sin(TAU * t)), R=(0.38, -0.78, -0.3 - 0.07 * math.sin(TAU * t)))    # noqa: E731
    add('run', 'aSEQ4_CHASE', 0.62, lambda t: M(lumber(t), grab(t), P(elbowL=(1, 0.2, -0.5), elbowR=(1, 0.2, -0.5)), G.CLAW, P(jaw=(14, 0, 0))),
        loop=True, title='Chases', events=[(0.0, 'step'), (0.5, 'step')])

    # aSEQ3_CHASE 39-41: he lunges for the kid - bent double as he runs, the back a hump higher than his head,
    # the helmet down between the shoulders, both gloves stretched out low in front of him, fingers spread
    # (round 6: bent double he lay level in the air, long and flat; the pictures have a round hunched ball of him, the
    # trunk at some thirty degrees, the helmet up and showing its face, both gauntlets out ahead at chest height)
    lope = run(P(chest=(8, 0, 0), head=(-18, 0, 0), clavL=(0, 0, 12), clavR=(0, 0, 12)), stride=1.2, lift=0.3, stance=0.4, bounce=0.06, drop=0.3, lean=26, twist=8,
               reach=reach(s), pump=0.5, arm_out=0.18, width=0.06, toe_off=45, heel=-14)
    # (the arms are told in the chest's own frame, and the chest lies level: forward in the street is up along it)
    grasp = lambda t: H(L=(0.1, -0.9, 0.12 + 0.05 * math.sin(TAU * t)), R=(0.16, -0.86, -0.1 - 0.05 * math.sin(TAU * t)))    # noqa: E731
    add('lunge', 'aSEQ3_CHASE', 0.62, lambda t: M(lope(t), P(spine=(8, 0, 0), chest=(10, 0, 0), head=(-34, 0, 0)), grasp(t),
                                                 P(elbowL=(1, 0.2, -0.5), elbowR=(1, 0.2, -0.5)), G.CLAW, P(jaw=(14, 0, 0))),
        loop=True, title='Lunges for the kid', events=[(0.0, 'step'), (0.5, 'step')])

    # aSEQ3_CHASE 33-37 (round 6, the pictures at four times their size): he comes at us over the mound in great
    # bounds, both feet off the ground between them, hunched - the shoulders up round the helmet - and COMPACT:
    # the arms hang down in front of his belly, the grey gauntlets together between his knees. No wider than tall.
    bnd = run(P(chest=(10, 0, 0), head=(-6, 0, 0), clavL=(0, 0, 14), clavR=(0, 0, 14)), stride=1.0, lift=0.4, stance=0.3, bounce=0.26, drop=0.16, lean=20, twist=6,
              reach=reach(s), pump=0.2, arm_out=0.05, width=0.08, toe_off=45, heel=-14)
    dangle = lambda t: H(L=(-0.3, -0.5, -0.66 + 0.05 * math.sin(TAU * t)), R=(-0.26, -0.44, -0.7 - 0.05 * math.sin(TAU * t)))    # noqa: E731
    add('bound', 'aSEQ3_CHASE', 0.62, lambda t: M(bnd(t), dangle(t), P(elbowL=(0.35, 1, -0.2), elbowR=(0.35, 1, -0.2)), G.CLAW),
        loop=True, title='Bounds over the mound', events=[(0.0, 'step'), (0.5, 'step')])

    # reaching for the kid at the fence (aSEQ5_MKID): leaning in, the right arm out low, the gloved hand open
    REACH = M(LEGS, P(hips=(14, 0, 6), spine=(8, 0, 0), chest=(14, 0, 10), head=(-18, 0, 8)),
              H(R=(0.0, -0.9, -0.3), L=(0.3, -0.3, -0.72)), P(elbowR=(1, 0.3, -0.2)), G.CLAW)
    GRAB = M(REACH, H(R=(-0.04, -0.96, -0.22)), P(chest=(16, 0, 12)))
    add('reach', 'aSEQ5_MKID', 0.6, spline((0, REACH), (0.5, GRAB), (1.0, REACH), loop=True), loop=True, title='Reaches for the kid')
    # bent over the kid in the lamplight (aSEQ6_LEGS, 16 pictures): down over him, the claws reaching; at the
    # end he straightens up, hearing the ninja
    BEND = M(LEGS, P(hips=(34, 0, 0), spine=(16, 0, 0), chest=(16, 0, 0), head=(-24, 0, 0)),
             H(L=(0.16, -0.6, -0.72), R=(0.2, -0.55, -0.78)), P(elbowL=(1, 0.3, 0), elbowR=(1, 0.3, 0)), G.CLAW)
    BEND2 = M(BEND, H(L=(0.12, -0.66, -0.66), R=(0.22, -0.5, -0.82)), P(chest=(18, 0, 4)))
    UPRIGHT = M(LEGS, P(hips=(10, 0, 0), chest=(2, 0, 0), head=(-14, 0, -20)), H(L=(0.3, -0.3, -0.75), R=(0.32, -0.3, -0.75)), G.CLAW)
    k = lambda n: n / 15  # noqa: E731
    add('loom', 'aSEQ6_LEGS', 2.3, spline((0, BEND), (k(4), BEND2), (k(8), BEND), (k(11), BEND2), (k(13), BEND), (k(15), UPRIGHT)), title='Looms over the kid')
    HOLD = BEND
    # (he looks over his right shoulder: aANGRY has the head in profile facing the left of the picture with the
    # collar behind it, so the camera is in front of him and the head turned to his right)
    LOOK = M(UPRIGHT, P(head=(6, 0, -78), chest=(-6, 0, -24), hips=(10, 0, -10), jaw=(-4, 0, 0)))
    # aANGRY, nine pictures: he is scowling down at the kid, the head low and half turned (picture 0, 0.3 s);
    # he hears it: the head jerks up into full profile, the mouth falls open (1-3, in a tenth of a second each,
    # the last held 0.6 s); then it comes down and round again, the jaw set (4-8, held to the cut).
    # (not quite side on: turned a fifth towards us, so the yellow of his face shows as the band 1996 draws down
    # the front of the profile)
    SCOWL = M(LOOK, P(head=(15, 0, -10), jaw=(-4, 0, 0)))
    START = M(LOOK, P(head=(-9, 0, -24), chest=(-11, 0, -24), jaw=(13, 0, 0)))
    GLARE = M(LOOK, P(head=(16, 0, -8), chest=(-3, 0, -22), jaw=(-4, 0, 0)))
    add('surprise', 'aANGRY', 2.45, spline((0, SCOWL), (0.12, SCOWL), (0.19, M(START, P(head=(-13, 0, -42)))), (0.25, START), (0.47, START),
                                           (0.56, M(GLARE, P(head=(4, 0, -70)))), (0.65, GLARE), (1.0, GLARE)), title='Hears something', blend=0.02)
    add('turn', 'aSEQ8', 1.0, spline((0, LOOK), (0.6, M(LOOK, P(hips=(10, 0, -50), chest=(-6, 0, -40), head=(-30, 0, -20)))), (1.0, M(LOOK, P(hips=(10, 0, -70), chest=(-6, 0, -30), head=(-26, 0, 0))))),
        title='Turns round')

    # gSEQ20_STAND: after the slash he stands as he stood, upright, feet together, the arms hanging at his sides
    STILL = M(P(loc=(0, 0, 0), hips=(4, 0, 0), spine=(2, 0, 0), chest=(2, 0, 0), head=(-12, 0, 0), ikL=(0.05, 0.0, 0, 0, 10), ikR=(0.05, 0.02, 0, 0, 12)),
              H(L=(0.3, -0.12, -0.9), R=(0.3, -0.12, -0.9)), P(elbowL=(1, 0.3, 0), elbowR=(1, 0.3, 0)), G.RELAX)
    add('beaten', 'gSEQ20_STAND', 2.0, layer(lambda t: STILL, lambda t: P(chest=(1.5 * math.sin(TAU * t), 0, 0))), loop=True, title='Stands, cut')

    # rising to his full size, growling (aSEQ15), roaring (aSEQ17, aSEQ21_LAUGH)
    TALL = M(P(loc=(0, 0.0, 0.02), hips=(-2, 0, 0), spine=(-14, 0, 0), chest=(-14, 0, 0), head=(4, 0, 0),
               ikL=(0.2, -0.16, 0, 0, 20), ikR=(0.2, 0.18, 0, 0, 24)),
             H(L=(0.7, -0.4, -0.45), R=(0.72, -0.4, -0.4)), P(elbowL=(1, 0.5, -0.2), elbowR=(1, 0.5, -0.2)), G.FIST)
    # aSEQ15 (two pictures, all but the same): he looms at us hunched, the head low in front of the chest and
    # the back in its vest rising behind and above it; only the chest heaves
    GROWL = M(P(loc=(0, 0, -0.04), hips=(3, 0, 0), spine=(8, 0, 0), chest=(10, 0, 0), head=(-18, 0, 0), jaw=(8, 0, 0),
                ikL=(0.2, -0.16, 0, 0, 20), ikR=(0.2, 0.18, 0, 0, 24)),
              # (the arms hang: aSEQ15 shows no arm at all, only the chest widening down out of the collar)
              H(L=(0.4, -0.05, -0.86), R=(0.42, -0.05, -0.86)), P(elbowL=(1, 0.5, -0.2), elbowR=(1, 0.5, -0.2)), G.FIST)
    add('rise', 'aSEQ15', 1.2, layer(lambda t: GROWL, lambda t: P(chest=(1.5 * math.sin(TAU * t), 0, 0), jaw=(3 * math.sin(TAU * 2 * t), 0, 0))), title='Looms, growling', blend=0.1)
    ROAR = M(TALL, P(head=(8, 0, 0), chest=(-8, 0, 0), jaw=(36, 0, 0)), H(L=(0.45, -0.1, -0.8), R=(0.46, -0.1, -0.8)), G.CLAW)
    # (aSEQ17 is two pictures, both roaring: the mouth is wide open from the first)
    add('roar', 'aSEQ17', 1.0, layer(spline((0, M(TALL, P(jaw=(24, 0, 0)))), (0.12, ROAR), (1.0, ROAR)), shake(0.6, 9)), title='Roars', events=[(0.1, 'roar')])
    # aSEQ21_LAUGH (two pictures, turn about): he stands up straight, the chest out, the head thrown back and
    # the mouth open at the sky, the arms hanging heavy at his sides. A slow, heavy laugh: twice a second.
    UPRIGHT = P(loc=(0, 0, 0), hips=(0, 0, 0), spine=(-5, 0, 0), chest=(-7, 0, 0), ikL=(0.08, 0.0, 0, 0, 12), ikR=(0.08, 0.02, 0, 0, 14))
    HANG = M(H(L=(0.42, -0.12, -0.86), R=(0.44, -0.12, -0.86)), P(elbowL=(1, 0.3, 0), elbowR=(1, 0.3, 0)), G.FIST)
    LAUGH = M(UPRIGHT, P(head=(-30, 0, 0), jaw=(24, 0, 0)), HANG)
    ha = lambda t: 0.5 - 0.5 * math.cos(TAU * t * 2)
    add('laugh', 'aSEQ21_LAUGH', 1.0, layer(lambda t: LAUGH, lambda t: P(head=(-7 * ha(t), 0, 0), chest=(-3 * ha(t), 0, 0), jaw=(8 * ha(t), 0, 0),
                                                                    loc=(0, 0, 0.015 * ha(t)))), loop=True, title='Laughs')

    # aSEQ21_CUT, eleven pictures: the laugh stops, he looks down at us; while the lines are drawn on him he
    # hunches forward, the head sinking between the shoulders (pictures 0-8); at 9 the blood bursts out and his
    # hands fly up open. He does not fall in 1996 (gSEQ22 shows him in pieces).
    STOP = M(UPRIGHT, P(spine=(2, 0, 0), chest=(4, 0, 0), head=(10, 0, 0), jaw=(6, 0, 0)), HANG)
    SINK = M(UPRIGHT, P(loc=(0, 0.02, -0.04), hips=(3, 0, 0), spine=(8, 0, 0), chest=(11, 0, 0), head=(0, 0, 0), jaw=(4, 0, 0)), HANG)
    # (the hands come up open in front of him, low at the sides of the picture)
    HIT = M(SINK, P(head=(-12, 0, 0), jaw=(30, 0, 0)), H(L=(0.62, -0.42, -0.6), R=(0.64, -0.42, -0.6)), G.CLAW)
    DOWN = M(lie_back(s, hands=((0.8, 0.2, 0.4), (0.7, 0.2, -0.2)), head=(20, 0, 30), knees=0.2, spread=0.2), G.OPEN)
    add('cut', 'aSEQ21_CUT', 2.6, layer(spline((0, STOP), (0.12, STOP), (0.5, SINK), (0.63, SINK), (0.7, HIT), (1.0, HIT)),
                                         lambda t: P(chest=(1.2 * math.sin(TAU * t * 9) * smoothstep(0.66, 0.72, t), 0, 0))),
        title='Cut through', events=[(0.1, 'cut')], blend=0.03)
    add('dead', 'gSEQ22_BACK', 2.0, lambda t: DOWN, loop=True, title='Lies dead')
    return a
