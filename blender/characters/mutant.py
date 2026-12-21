"""The mutant - remade from scratch after the pictures of 1996 (round 7).

Read from the pictures, not from any earlier model:

- **aANGRY** (the surprise, his head in profile, close) and **gSEQ21_HEAD** (the severed head, profile) for the
  face, the neck and the collar. The head is a helmet of blue over a long skull; a yellow stripe runs over the
  crown and down the whole front of the face, brow, nose, mouth and chin; the jaw is long and juts forward, the
  brow hangs over a black socket with a red eye; a round blue disc, two rings, covers the ear. The neck is olive
  and as thick as the head is deep: it leaves the back of the skull below the disc and sweeps down and back into
  the shoulders. Behind it the collar of the vest stands up, a thick rolled wall of dark navy round the back and
  sides of the neck, higher than the ear, open in front where its edges turn out and show the black of its inside.
- **aSEQ13** (squares up), **aSEQ15**, **aSEQ17** (his face from in front, rising and roaring), **aSEQ21_LAUGH**,
  **aSEQ21_CUT**: from in front he is as broad over the shoulders as he is tall; the head is small and sits low
  in front between two mountains of bare olive shoulder; the vest (dark violet-navy) covers the trunk from the
  collar to the belly and hangs open on a strip of chest and belly, a darker band round it at mid-chest; from in
  front the collar's two edges curl round beside the head like horns with dark violet in their hollows. Arms of
  balls of muscle; grey gauntlets: a bucket from the middle of the forearm to a huge hand, a blue band round the
  left one. A black belt, dark navy trousers on thin legs, big brown boots.
- **aSEQ3/4_CHASE**, **aSEQ5_MKID**, **aSEQ6_LEGS**, **aSEQ8**, **gSEQ20_STAND**, **gSEQ22_LAYER1** for how he
  stands and moves: bent far forward when he runs, the arms reaching out ahead; upright with the arms hanging
  when he stands; on his back, boots to us, at the end.

Colours are 1996's own (counted on aSEQ13, aANGRY, aSEQ17) written through tools/look/paint.py --exposure 1.1.
"""
import math

import numpy as np
from mathutils import Matrix, Vector

from core3d import figure as G
from core3d import sean_sculpt as SS
from core3d.anim import Anim, layer, spline
from core3d.moves import M, P, arms, lie_back, run
from core3d.rig import V, humanoid
from core3d.sculpt import Cone, Ell, Field, Path, smax, smin, smoothstep

NAME = 'Mutant'
TITLE = 'The mutant'
DESCRIPTION = 'A giant under a blue helmet with a yellow face. Laughs a lot, until he stops.'
FPS = 60
EXPORT = dict(export_image_format='WEBP', export_image_quality=86, export_optimize_animation_size=True,
              export_optimize_animation_keep_anim_armature=True)
TEX = 3072

# 1996 on the screen -> what to paint (tools/look/paint.py --exposure 1.1)
#   skin #8b9343 / #574300 / #432300, vest #1b1737 / #2b2743, band #1f0027, gauntlet #434b57, trousers #00172f,
#   helmet #00578b / #002f57, yellow #e3e300 / #af7300, eye #830000, collar #00072b, boots #6f4300
C = dict(skin='#bfc48b', skin_d='#9b8b00', skin_dd='#8b6b00', skin_hi='#d4d79c',
         vest='#605a81', vest_d='#4a4470', vest_hi='#74708b', band='#660070', inside='#2a1840',
         glove='#8b929b', glove_d='#6c727c', glove_hi='#9da3b0', cuff='#00add2',
         pants='#005a79', pants_d='#00405a', belt='#101010',
         blue='#009bbf', blue_d='#00799b', blue_hi='#00add2', yellow='#ffff00', yellow_d='#d7af00', ink='#000000',
         boot='#ac8b00', boot_d='#8b6b00', sole='#5a3a00')

HEAD_OFF = V(0, -0.1, 0.078)   # the middle of the skull from the head bone's root (the top of the neck)
HEAD_K = 1.62         # Sean's head is 15 cm across; the mutant's, drawn, about 25
# (aANGRY: a long skull, the brow hanging over the sockets, the jaw long and jutting, the mouth wide, the nose small
# with its nostrils showing; rigid: the head comes off whole in the end)
FACE = G.Face(jaw=1.1, chin=1.3, brow=2.0, cheek=1.8, jowl=0.0, nose=0.8, nose_w=1.35, nose_bend=0.0, lips=0.55,
              mouth_w=1.7, lid=0.002, scowl=2.4, neck=0.8, brows=False, rigid=True)
STILLS = [('stance', 1.0, (-25, 6, 8.0, (0, 0, 1.2))), ('roar', 0.5, (-10, 4, 3.2, (0, -0.5, 2.0)))]
CHAINS = []


def skeleton():
    # (gSEQ20_STAND, standing: from the soles to the top of the shoulders 84 px, 72 across the shoulders; the belt
    # at 57 percent of his height: thin legs as long as the trunk is high. The head hangs in front, its crown
    # level with the shoulders. The hands reach the middle of the thighs.)
    s = humanoid(hip_h=1.0, torso=0.86, hunch=28, neck=0.16, head=0.30, head_hunch=52, shoulder_w=0.68, shoulder_drop=0.1,
                 upper_arm=0.5, forearm=0.46, hand=0.3, arm_down=64, elbow_bend=14, pelvis_w=0.13, stance=0.1,
                 foot=0.38, heel=0.08, ankle_h=0.11, knee_fwd=0.03)
    G.add_fingers(s, 2.9)
    # the neck leans forward, the head hangs in front of the collar - but it is upright: its bone stands straight up
    # from the top of the neck (y the crown's way, z the face's, as the shots take it), the skull in front of it
    nt = s.tail('neck')
    s.add('head', nt, nt + V(0, 0, 0.3), 'neck')
    G.add_jaw(s, head_centre(s), HEAD_K)
    return s


def head_centre(s):
    return s.head('head') + HEAD_OFF


def _box(F):
    return F._box(F.lo, F.lo + F.n * F.v, 0)[1:]


def build_mesh(s, ar, log=print):
    T = G.Torso(s, 2.9, 2.3)
    H = Wedge(head_centre(s), HEAD_K, 0.98, 1.0, -0.1)
    tv = lambda Pw: T.inv(*Pw.T)
    sh = np.array(s.head('upperarm.L'))
    el, wr = np.array(s.head('forearm.L')), np.array(s.head('hand.L'))
    an = np.array(s.head('foot.L'))
    nk0, nk1 = np.array(s.head('neck')), np.array(s.head('head'))
    hc = np.array(H.hc)
    top = float(hc[2]) + 0.05

    # --- the trunk: Sean's torso made a giant's - three times as wide and deep, the waist narrow under it
    core = G.torso_field(T, 0.0065, 1.0, chest=1.05, waist=0.55, lats=1.3, lo=(-0.85, -1.0, T.base - 0.25), hi=(0.85, 0.55, top))
    # the trapezius: a slope of muscle from the neck out to the shoulders, high, so the head sits low between them
    tr = lambda F: (F.add(Cone(tuple(nk0 + (0.0, 0.12, -0.06)), tuple(sh + (-0.1, 0.06, 0.04)), 0.18, 0.15), 0.12, sym=True),
                    F.add(Ell(tuple(nk0 + (0, 0.16, -0.16)), (0.42, 0.26, 0.26)), 0.12))
    tr(core)
    DELT = sh + (0.05, 0.0, 0.04)
    DELT_R = 0.235

    # --- bare skin: trunk, arms of balls of muscle, the neck up to the skull
    F = Field((-1.2, -1.1, 0.72), (1.2, 0.62, top), 0.0065, reach=0.07)
    x, y, z = _box(F)
    F.d = np.minimum(F.d, core.on(x, y, z))
    G.arms(F, s, 2.5, 2.2)
    F.add(Ell(tuple(DELT), (DELT_R, DELT_R * 0.95, DELT_R * 0.92)), 0.07, sym=True)                         # the deltoid: a ball
    F.add(Ell(tuple(np.array(s.at('upperarm.L', 0.55)) + (0.0, -0.08, 0.0)), (0.15, 0.14, 0.19)), 0.05, sym=True)  # biceps
    F.add(Ell(tuple(np.array(s.at('upperarm.L', 0.5)) + (0.05, 0.09, 0.0)), (0.14, 0.13, 0.2)), 0.05, sym=True)  # triceps
    F.add(Ell(tuple(np.array(s.at('forearm.L', 0.2)) + (0.03, -0.03, 0.0)), (0.14, 0.13, 0.16)), 0.05, sym=True)  # forearm
    # the neck: as thick as the head is deep, from the back of the skull down and back into the shoulders (aANGRY)
    # (a bull's neck: its back rises to the back of the skull at the height of the ear discs)
    F.add(Cone(tuple(nk0 + (0, 0.1, -0.15)), tuple(hc + (0, 0.08, 0.0)), 0.24, 0.13), 0.08)
    F.add(Cone(tuple(nk0 + (0, -0.1, -0.1)), tuple(hc + (0, -0.02, -0.1)), 0.17, 0.11), 0.06)

    def body_paint(Pw, n, ao, cav, Q):
        p = G.skin(Pw, n, ao, cav, C['skin'], C['skin_d'], C['skin_hi'], C['skin'], 0.6, 5)
        # the drawings ink every muscle: the creases between them dark olive-brown
        p.lay(np.clip((0.86 - cav) * 4.0, 0, 1) * 0.8, C['skin_dd'])
        return p
    body = G.Piece('body', F, body_paint, G.BODY_BONES, 9000, blur=2, reach=0.012, uv=1.3,
                   hide=lambda Pv, Q: (G.axis_coords(el, wr, np.abs(Pv[:, 0]), Pv[:, 1], Pv[:, 2])[0] > 0.6) | (tv(Pv)[2] < 1.08))

    # --- the vest: a shell over the trunk from the collar to the belly, open in front, the shoulders bare
    VF = Field((-0.9, -1.05, T.base - 0.1), (0.9, 0.62, top + 0.12), 0.0065, reach=0.07)
    x, y, z = _box(VF)
    tk = core.on(x, y, z)
    cx, cy, cz = T.inv(x, y, z)
    d = np.maximum(tk - 0.06, -(tk + 0.02))
    # (the shoulders bare: it stops where the deltoid's ball begins)
    for sg in (1, -1):
        dc = np.sqrt((x - sg * DELT[0]) ** 2 + (y - DELT[1]) ** 2 + (z - DELT[2]) ** 2) - (DELT_R + 0.015)
        d = smax(d, -dc, 0.02)
    # (open in front on a strip of chest and belly a quarter of the trunk wide)
    opn = 0.056 + 0.022 * smoothstep(1.25, 1.5, cz)
    d = smax(d, -np.maximum((np.abs(cx) - opn) * T.w, (cy + 0.02) * T.d), 0.01)
    d = smax(d, 1.06 - cz, 0.01)                                                     # the hem, over the belly
    # (round the neck: a hole the neck goes up through; the collar stands round it)

    # the collar (aANGRY, aSEQ15): a thick wall stood up round the back and sides of the neck, its top rolled, higher
    # behind than at the sides, open in front where its edges turn out
    # Seen from above it is a U as wide as the trunk behind, its sides converging forward along the neck to end
    # beside the ear discs (aSEQ13: the straight top edge between the deltoids is the collar's back, at the height
    # of his eyes; the head sits forward in the U; the ends stand beside the head like horns). From the side
    # (aANGRY) one dark mass with the vest, its top a little below the crown, its front edge leaning back as it
    # rises just behind the disc, the inside of the far side black through the opening.
    yb, yf = float(nk0[1]) + 0.4, float(hc[1]) + 0.12
    U = [(-0.21, yf), (-0.38, yf + 0.18), (-0.42, yb - 0.2), (-0.38, yb - 0.08), (-0.26, yb), (0.26, yb), (0.38, yb - 0.08), (0.42, yb - 0.2), (0.38, yf + 0.18), (0.21, yf)]
    du = np.full(np.broadcast(x, y).shape, 9.0, np.float32)
    for (ax_, ay_), (bx_, by_) in zip(U[:-1], U[1:]):
        ex_, ey_ = bx_ - ax_, by_ - ay_
        t_ = np.clip(((x - ax_) * ex_ + (y - ay_) * ey_) / (ex_ * ex_ + ey_ * ey_), 0, 1)
        du = np.minimum(du, np.hypot(x - ax_ - t_ * ex_, y - ay_ - t_ * ey_))
    ctop = float(hc[2]) + 0.03
    front = smoothstep(yf + 0.16, yf, y)                                             # 0 behind .. 1 at the end
    top_z = ctop - 0.32 * front
    base_z = float(nk0[2]) - 0.28
    thick = 0.065 + 0.06 * smoothstep(ctop - 0.12, base_z, z)                        # it thickens into the vest
    col = smax(du - thick, np.maximum(z - top_z, base_z - z), 0.06)                # its top edge rolled
    col = np.maximum(col, yf - 0.02 - y)
    cc = np.array((0.0, (yb + yf) / 2, base_z))
    # (inside the U the neck rises bare: the shell is cut away there)
    wu = np.interp(y, [yf, yb - 0.2, yb], [0.21, 0.42, 0.34]) - 0.06
    d = smax(d, -np.maximum(np.maximum(np.abs(x) - wu, y - yb + 0.06), base_z + 0.12 - z), 0.03)
    VF.d = smin(d, col.astype(np.float32), 0.06).astype(np.float32)

    def vest_paint(Pw, n, ao, cav, Q):
        p = G.cloth(Pw, n, ao, cav, C['vest'], C['vest_d'], C['vest_hi'], 0.85, 0.05, 7)
        px, py, pz = tv(Pw)
        # a darker band round it at mid-chest (aSEQ13, aSEQ21_CUT; across the back in aSEQ4), and the hem
        p.lay(smoothstep(0.035, 0.02, np.abs(pz - 1.28)), C['band'])
        p.lay(0.8 * smoothstep(0.022, 0.012, pz - 1.06), C['band'])
        # the inside of the collar and its turned-out edges: black-violet (aANGRY, aSEQ15)
        q = Pw - cc
        rr = np.hypot(q[:, 0], q[:, 1])
        inward = -(n[:, 0] * q[:, 0] + n[:, 1] * q[:, 1]) / np.maximum(rr, 1e-6)
        hi_ = (Pw[:, 2] > cc[2] + 0.1) & (core.sample(Pw) > 0.08)
        p.lay(smoothstep(0.1, 0.5, inward) * hi_, C['inside'])
        return p
    vest = G.Piece('vest', VF, vest_paint, ['hips', 'spine', 'chest', 'neck', 'clavicle.L', 'clavicle.R'], 7000, blur=1, reach=0.012, uv=1.1,
                   hide=lambda Pv, Q: core.sample(Pv) < -0.012)

    # --- gauntlets: a grey bucket from the middle of the forearm to the wrist, and a huge grey hand
    HF = G.hand_field(s, 0.0014, 1.6)
    GF = Field(tuple(np.minimum(el, wr) - (0.25, 0.25, 0.45)), tuple(np.maximum(el, wr) + (0.3, 0.25, 0.05)), 0.0045, reach=0.05)
    x, y, z = _box(GF)
    inside = ((x >= HF.lo[0]) & (y >= HF.lo[1]) & (z >= HF.lo[2]) &
              (x <= HF.lo[0] + HF.n[0] * HF.v) & (y <= HF.lo[1] + HF.n[1] * HF.v) & (z <= HF.lo[2] + HF.n[2] * HF.v))
    GF.d = np.where(inside, HF.on(x, y, z), 1.0).astype(np.float32)
    a, b = np.array(s.at('forearm.L', 0.35)), np.array(s.at('forearm.L', 1.02))
    GF.add(Cone(tuple(a), tuple(b), 0.19, 0.22), 0.02)
    GF.add(Path([tuple(a + (b - a) * 0.0), tuple(a + (b - a) * 0.05)], [0.2, 0.2]), 0.01)              # its rolled rim
    GF.cut(Cone(tuple(a - (b - a) * 0.1), tuple(a + (b - a) * 0.07), 0.155, 0.155), 0.01)               # open at the top

    def glove_paint(Pw, n, ao, cav, Q):
        p = G.cloth(Pw, n, ao, cav, C['glove'], C['glove_d'], C['glove_hi'], 0.7, 0.05, 11)
        p.lay(np.clip((0.86 - cav) * 3.0, 0, 1) * 0.7, C['glove_d'])
        return p
    gloves = G.Piece('gloves', GF, glove_paint, lambda Pv, Q, sk: G.hand_weights(s, Pv), 3400, mirror=True, uv=0.8, reach=0.006)

    # --- trousers on thin legs, a black belt
    LF = Field((-0.45, -0.45, an[2] - 0.02), (0.45, 0.45, T.base + 0.3), 0.0045, reach=0.05)
    x, y, z = _box(LF)
    LF.d = np.where(z > s.params['hip_h'] - 0.1, core.on(x, y, z) - 0.004 - 0.014 * smoothstep(0.99, 1.01, T.inv(x, y, z)[2]), 1.0).astype(np.float32)
    G.legs(LF, s, 1.25, 1.1, 0.4)
    G.apart(LF, s, s.params['hip_h'] - 0.1)
    LF.warp(G.trouser_folds(s, 1.2, 1.0, (0.55, 0.85)), (0, -0.45, an[2]), (0.45, 0.45, T.base), sym=True)
    LF.d = smax(LF.d, (T.inv(x, y, z)[2] - 1.13).astype(np.float32), 0.006)

    def pants_paint(Pw, n, ao, cav, Q):
        p = G.cloth(Pw, n, ao, cav, C['pants'], C['pants_d'], C['pants'], 0.9, 0.06, 4)
        cz_ = tv(Pw)[2]
        p.lay(smoothstep(0.985, 1.0, cz_), C['belt'], 0.5)
        return p
    pants = G.Piece('pants', LF, pants_paint, G.LEGS, 4200, quads=True, reach=0.008, uv=0.9,
                    hide=lambda Pv, Q: core.sample(Pv) < -0.01)

    # --- boots: big and round, brown
    BF, bo, bi = G.scaled_shoe(SS, s, 0.42, 1.35, 1.25)

    def boot_paint(Pw, n, ao, cav, q):
        p = G.cloth(q, n, ao, cav, C['boot'], C['boot_d'], C['boot'], 0.55, 0.05, 8)
        p.lay((q[:, 2] < 0.03).astype(float), C['sole'], 0.7)
        return p
    boots = G.Piece('boots', BF, boot_paint, lambda Pv, Q, sk: G.foot_weights(s, Pv), 2200, mirror=True, out=bo, inv=bi, uv=0.6, reach=0.006)

    # --- the head
    def features(F):
        # a long skull: more of it behind and above, the forehead sloping back from the brow (aANGRY)
        F.add(Ell((0, 0.04, 0.05), (0.072, 0.105, 0.09)), 0.03)
        # the brow hangs over the sockets, a ridge right across
        F.add(Cone((0.0, -0.1, 0.024), (0.052, -0.078, 0.03), 0.014, 0.011), 0.014, sym=True)
        # high cheekbones over hollow cheeks; the chin long and square, forward
        F.add(Ell((0.05, -0.062, -0.004), (0.024, 0.026, 0.016)), 0.016, sym=True)
        F.add(Ell((0, -0.082, -0.1), (0.028, 0.02, 0.024)), 0.022)
        # deep sockets
        F.cut(Ell((0.033, -0.096, 0.006), (0.019, 0.012, 0.012), (0, 0, 12)), 0.008, sym=True)
        # (and open to the side: in profile, aANGRY, the socket is a black notch under the brow with the red eye in it)
        F.cut(Ell((0.05, -0.08, 0.004), (0.016, 0.016, 0.01), (0, 0, 30)), 0.006, sym=True)
        # the ear discs, big (a third of the head's height): a thick rim round a sunk ring, a boss in the middle
        # (aANGRY, gSEQ21_HEAD)
        F.add(Cone((0.06, 0.042, 0.008), (0.1, 0.042, 0.008), 0.05, 0.047), 0.008, sym=True)
        F.cut(Cone((0.094, 0.042, 0.008), (0.12, 0.042, 0.008), 0.034, 0.034), 0.004, sym=True)
        F.add(Cone((0.085, 0.042, 0.008), (0.101, 0.042, 0.008), 0.022, 0.02), 0.004, sym=True)
        # nothing below the helmet's edge: the body's neck is the neck (a neck in the head's sculpt went into the
        # chest and the bake drew its outline there)
        sl, X, Y, Z = F._box(F.lo, F.lo + F.n * F.v, 0)
        F.d[sl] = smax(F.d[sl], (np.interp(Y, [-0.08, -0.02, 0.03, 0.09], [-0.15, -0.12, -0.09, -0.07]) - Z).astype(np.float32), 0.006)

    HFd = G.head_sculpt(FACE, extra=features, lo=(-0.12, -0.16, -0.2), hi=(0.12, 0.16, 0.16))

    def head_paint(Pw, n, ao, cav, Q):
        qx, qy, qz = Q[:, 0], Q[:, 1], Q[:, 2]
        ax = np.abs(qx)
        p = G.Paint(len(Q), C['blue'], 0.45)
        p.lay(0.35 * smoothstep(0.2, 0.9, n[:, 2]), C['blue_hi'])
        # the yellow face: over the crown and down the front, broadest at the brow (aSEQ17), the profile's front in
        # aANGRY; under the chin blue
        w = np.interp(qz, [-0.125, -0.105, -0.07, -0.03, 0.0, 0.025, 0.06, 0.1, 0.14], [0.0, 0.03, 0.045, 0.058, 0.06, 0.062, 0.05, 0.04, 0.034])
        front = qy < np.interp(qz, [-0.12, 0.0, 0.08, 0.13], [-0.02, -0.035, 0.01, 0.07])
        yel = smoothstep(0.003, -0.003, ax - w) * front
        p.lay(yel, C['yellow'], 0.5)
        p.lay(yel * 0.6 * np.clip((0.88 - cav) * 4.0, 0, 1), C['yellow_d'])
        # creases inked across the brow and the forehead (aSEQ17, gSEQ21_HEAD)
        for zc, k in ((0.042, 1.0), (0.056, 0.8), (0.07, 0.6)):
            p.lay(yel * k * G.line(qz - zc - 0.01 * np.cos(qx * 60), 0.0012), C['yellow_d'])
        # black sockets, slanted down to the nose (angry), a red eye in each (the eyeball glows through)
        ex, ez = ax - G.EYE[0], qz - G.EYE[2] + 0.006 * (ax - G.EYE[0]) / 0.02
        sock = smoothstep(1.0, 0.85, np.hypot((ax - 0.042) / 0.034, ez / 0.014)) * (qy < -0.02)
        p.lay(sock, C['ink'], 0.3)
        # nostrils, the mouth's dark rim
        p.lay(G.line(qz - G.MOUTH_Z, 0.0016) * (ax < 0.028 * FACE.mouth_w) * (qy < -0.07), C['ink'])
        # the ear disc's rings
        er = np.hypot(qy - 0.042, qz - 0.008)
        disc = (ax > 0.07) & (er < 0.052)
        p.lay(disc * G.line(er - 0.034, 0.002), C['blue_d'])
        p.lay(disc * G.line(er - 0.049, 0.002), C['blue_d'])
        p.lay(disc * smoothstep(0.024, 0.018, er) * 0.5, C['blue_hi'])
        # the neck below the helmet: olive (the helmet's edge runs from under the chin back under the disc)
        edge = np.interp(qy, [-0.08, -0.02, 0.03, 0.09], [-0.128, -0.1, -0.07, -0.05])
        neck = smoothstep(0.004, -0.004, qz - edge)
        sk = G.skin(Pw, n, ao, cav, C['skin'], C['skin_d'], C['skin_hi'], C['skin'], 0.6, 5)
        p.c = p.c * (1 - neck[:, None]) + sk.c * neck[:, None]
        p.lay(G.line(qz - edge, 0.0018), C['ink'])
        return G.shade(p, ao, cav, '#002050', 0.5, 0.5)
    # (the lips part cleanly when the jaw drops: the faces across the mouth's line go)
    lips = lambda Pv, Q: ((np.abs(Q[:, 0]) < 0.027 * FACE.mouth_w) & (Q[:, 1] < -0.05) & (np.abs(Q[:, 2] - G.MOUTH_Z) < 0.012), Q[:, 2] - G.MOUTH_Z)
    head = G.Piece('head', HFd, head_paint, lambda Pv, Q, sk: G.head_weights(Q, FACE), 7600, out=H.out, inv=H.inv, sym=True, uv=2.0, reach=0.005, cut=lips,
                   hide=lambda Pv, Q: (Q[:, 2] < np.interp(Q[:, 1], [-0.08, -0.02, 0.03, 0.09], [-0.135, -0.105, -0.075, -0.055])) | ((np.abs(Q[:, 0]) < 0.03 * FACE.mouth_w) & (Q[:, 1] > -0.079) & (Q[:, 1] < -0.008) & (np.abs(Q[:, 2] - G.MOUTH_Z) < 0.02)))

    # eyes: red, glowing; a mouth that roars, laughs and growls on teeth (both rows), a tongue
    em = G.material('mutant_eyes', image=G.eye_texture('mutant_eyes', '#ff1000', '#ff6040', '#300000', '#f0f0dc', glow=True, pupil=0.12, size=0.5), rough=0.3, glow=1.0)
    mm = G.material('mutant_mouth', image=G.eye_texture('mutant_mouth', '#ff1000', '#ff6040', '#300000', '#f0f0dc', mouth=('#100004', '#700a18'),
                                                       tongue=('#600010', '#c02030')), rough=0.4)
    parts = G.eyes_and_mouth(NAME, H, FACE, em, teeth=True, tongue=True, mouth_mat=mm, roomy=True, side_iris=True)
    parts.append(cuff(s))
    proxy = G.proxy_field(s, T, H, 2.4, 2.1, 1.2, 1.1, box=0.8,
                          hunch_extra=lambda Fp: (Fp.add(Ell(tuple(DELT), DELT_R * 0.9), 0.05, sym=True), tr(Fp)))  # noqa
    return G.build(NAME, ar, [head, body, vest, gloves, pants, boots], proxy, parts, tex=TEX, log=log)


class Wedge(G.HeadSpace):
    """The head space with the face drawn forward into a wedge: narrower towards the front and longer (aANGRY: in
    profile the yellow of the face is a broad band in front of the eye; from in front, aSEQ17, the face is a narrow
    keel between the blue of the cheeks)"""

    @staticmethod
    def _f(y):
        return 1 - 0.14 * smoothstep(0.02, -0.11, y)

    @staticmethod
    def _g(y):
        return 1 + 0.18 * smoothstep(0.0, -0.1, y)

    @staticmethod
    def _h(z):
        # (aANGRY: brow to chin is two thirds of the head, crown to brow one third - the face long, the dome low)
        return 1.02 - 0.06 * np.tanh(np.asarray(z) / 0.03)

    def out(self, P):
        P = np.asarray(P, float)
        f = self._f(P[:, 1])
        return super().out(np.stack([P[:, 0] * f, P[:, 1] * self._g(P[:, 1]), P[:, 2] * self._h(P[:, 2])], 1))

    def inv(self, P):
        Q = super().inv(P)
        zz = Q[:, 2] / 1.02
        for _ in range(8):
            h = 1e-4
            fz = zz * self._h(zz) - Q[:, 2]
            dz = ((zz + h) * self._h(zz + h) - (zz - h) * self._h(zz - h)) / (2 * h)
            zz = zz - fz / np.maximum(dz, 1e-3)
        Q[:, 2] = zz
        # y * g(y) is monotonic: invert it by a few steps of Newton on the forward map
        yy = Q[:, 1].copy()
        for _ in range(6):
            h = 1e-4
            fy = yy * self._g(yy) - Q[:, 1]
            dy = ((yy + h) * self._g(yy + h) - (yy - h) * self._g(yy - h)) / (2 * h)
            yy = yy - fy / np.maximum(dy, 1e-3)
        return np.stack([Q[:, 0] / self._f(yy), yy, Q[:, 2]], 1)


def cuff(s):
    """The blue band round the left gauntlet (aSEQ13, aSEQ21_LAUGH): a broad ring, a rim at each edge."""
    import bmesh
    import bpy
    from core3d import sculpt as K
    a, b = Vector(s.at('forearm.L', 0.62)), Vector(s.at('forearm.L', 0.8))
    ax = (b - a).normalized()
    Mx = Matrix.Translation((a + b) / 2) @ Vector((0, 0, 1)).rotation_difference(ax).to_matrix().to_4x4()
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=False, segments=28, radius1=0.214, radius2=0.218, depth=(b - a).length, matrix=Mx)
    for t, rr in ((-0.5, 0.224), (0.5, 0.228)):
        bmesh.ops.create_cone(bm, cap_ends=False, segments=28, radius1=rr, radius2=rr, depth=0.025,
                              matrix=Mx @ Matrix.Translation((0, 0, t * (b - a).length)))
    me = bpy.data.meshes.new(f'{NAME}_cuff')
    bm.to_mesh(me)
    bm.free()
    me.materials.append(G.material('mutant_cuff', color=C['cuff'], rough=0.4))
    ob = bpy.data.objects.new(f'{NAME}_cuff', me)
    bpy.context.scene.collection.objects.link(ob)
    K.shade(ob)
    K.set_weights(ob, {'forearm.L': np.ones(len(me.vertices))})
    return ob


# ---------------------------------------------------------------------------
# Clips
# ---------------------------------------------------------------------------

def anims(s):
    H = lambda L=None, R=None: arms(s, L=L, R=R)
    TAU = 2 * math.pi
    a = []

    def add(name, src, dur, fn, loop=False, title='', events=(), blend=None, floor=True):
        a.append(Anim(name, f'mutant/{src}', dur, fn if callable(fn) else (lambda t: fn), loop, title, list(events), (0, 0, 0), blend, floor))

    breathe = lambda amp=1.0, n=1: (lambda t: P(chest=(-1.5 * amp * math.sin(TAU * t * n), 0, 0), head=(1.5 * amp * math.sin(TAU * t * n), 0, 0)))

    # aSEQ13: squares up to the ninja - feet wide, knees bent, the fists hanging, then his right hand comes up open,
    # fingers spread, and the left fist forward at us
    # (the four pictures: the fists hang in front of his thighs; they come up to the belly; then his right hand
    # opens out beside him at chest height, fingers spread, and the left fist comes at us. The legs wide, the knees
    # bent out.)
    LEGS = P(loc=(0, 0.06, -0.16), hips=(8, 0, 0), spine=(6, 0, 0), chest=(4, 0, 0), neck=(0, 0, 0), head=(-6, 0, 0),
             ikL=(0.26, -0.02, 0, 0, 24), ikR=(0.26, 0.04, 0, 0, 26))
    S0 = M(LEGS, H(L=(-0.2, -0.24, -0.86), R=(-0.2, -0.24, -0.86)), G.FIST)
    S1 = M(LEGS, P(loc=(0, 0.06, -0.18)), H(L=(-0.32, -0.45, -0.68), R=(-0.3, -0.42, -0.7)), G.FIST)
    S2 = M(LEGS, P(loc=(0, 0.06, -0.2), chest=(4, 0, -5)), H(L=(-0.34, -0.62, -0.6), R=(0.28, -0.31, -0.3)),
           G.fingers('R', (4, 6, 6), (-10, 0, 0), 0.6), G.fingers('L', (40, 60, 40), (10, 20, 20)))
    add('stance', 'aSEQ13', 1.6, spline((0, S0), (0.12, S0), (0.2, S1), (0.4, S1), (0.5, S2), (1.0, M(S2, P(chest=(4, 0, -7))))), title='Squares up', blend=0.05)

    # aSEQ4_CHASE: running, bent far forward, the arms reaching out ahead, hands open to grab
    reachfwd = lambda t: M(H(L=(0.18, -0.62 - 0.08 * math.sin(TAU * t), -0.45), R=(0.18, -0.62 + 0.08 * math.sin(TAU * t), -0.45)), G.CLAW)
    gallop = run(P(chest=(10, 0, 0), head=(-34, 0, 0)), stride=1.15, lift=0.3, stance=0.34, bounce=0.06, drop=0.14, lean=26, twist=8,
                 width=0.1, toe_off=40, heel=-10)
    add('run', 'aSEQ4_CHASE', 0.617, lambda t: M(gallop(t), reachfwd(t)), loop=True, title='Chases', events=[(0, 'step'), (0.31, 'step')])
    # aSEQ3_CHASE 38-44: lunging for the kid, the trunk near level, both arms out straight ahead
    lng = run(P(hips=(10, 0, 0), spine=(14, 0, 0), chest=(10, 0, 0), head=(-50, 0, 0)), stride=1.2, lift=0.28, stance=0.34, bounce=0.05,
              drop=0.18, lean=26, twist=6, width=0.1, toe_off=40, heel=-10)
    add('lunge', 'aSEQ3_CHASE', 0.617, lambda t: M(lng(t), H(L=(0.1, -0.92, -0.12), R=(0.1, -0.9, -0.15)), G.CLAW), loop=True,
        title='Lunges for the kid', events=[(0, 'step'), (0.31, 'step')])
    # aSEQ3_CHASE 33-37: bounding over the mound, hunched, the arms hanging forward, long flights
    bnd = run(P(chest=(8, 0, 0), head=(-30, 0, 0)), stride=1.3, lift=0.45, stance=0.26, bounce=0.12, drop=0.1, lean=22, twist=6,
              width=0.1, toe_off=45, heel=-10)
    add('bound', 'aSEQ3_CHASE', 0.617, lambda t: M(bnd(t), H(L=(0.25, -0.4, -0.72), R=(0.25, -0.4, -0.72)), G.RELAX), loop=True,
        title='Bounds over the mound', events=[(0, 'step'), (0.31, 'step')])

    # aSEQ5_MKID: seen past his right shoulder, his right arm reaching down for the kid, the hand opening and closing
    R0 = M(P(loc=(0, 0.0, -0.1), spine=(10, 0, -6), chest=(8, 0, -8), head=(-20, 0, -10), ikL=(0.1, 0.08, 0, 0, 10), ikR=(0.1, -0.08, 0, 0, 10)),
           H(L=(0.3, -0.3, -0.75), R=(0.05, -0.85, -0.42)), G.CLAW)
    R1 = M(R0, H(R=(0.05, -0.9, -0.48)), G.fingers('R', (30, 50, 40), (0, 20, 20)))
    add('reach', 'aSEQ5_MKID', 0.6, spline((0, R0), (0.5, R1), (1.0, R0), loop=True), loop=True, title='Reaches for the kid')

    # aSEQ6_LEGS: bent over the kid at his feet, both hands down at him
    L0 = M(P(loc=(0, 0.12, -0.16), hips=(18, 0, 0), spine=(14, 0, 0), chest=(8, 0, 0), head=(-20, 0, 0),
             ikL=(0.14, -0.06, 0, 0, 14), ikR=(0.14, 0.08, 0, 0, 14)), H(L=(0.2, -0.55, -0.78), R=(0.2, -0.6, -0.74)), G.CLAW)
    L1 = M(L0, P(spine=(18, 0, 0), head=(-16, 0, 0)), H(L=(0.18, -0.62, -0.82), R=(0.18, -0.66, -0.8)))
    add('loom', 'aSEQ6_LEGS', 2.3, layer(spline((0, L0), (0.5, L1), (1.0, L0)), breathe(1.0, 2)), title='Looms over the kid')

    # aANGRY: he faces us, and his head is turned right round to his right, in profile: the face at the left of the
    # picture, the throat going down into the vest's opening, the collar's left side and its black inside at the right.
    # He hears something: the eye opens wide and the jaw drops a little, then the mouth shuts and he glares.
    U0 = M(P(loc=(0, 0.04, -0.04), hips=(6, 0, 0), spine=(4, 0, 0), chest=(2, 0, 0), neck=(-4, 0, -28), head=(4, 0, -58), jaw=(0, 0, 0)),
           H(L=(-0.1, -0.35, -0.8), R=(-0.1, -0.35, -0.8)), G.RELAX)
    U1 = M(U0, P(neck=(-6, 0, -30), head=(0, 0, -60), jaw=(9, 0, 0)))
    U2 = M(U0, P(neck=(-6, 0, -30), head=(-2, 0, -60), jaw=(13, 0, 0)))
    U3 = M(U0, P(neck=(-5, 0, -29), head=(2, 0, -59), jaw=(2, 0, 0)))
    add('surprise', 'aANGRY', 2.4, spline((0, U0), (0.18, U1), (0.4, U2), (0.62, U3), (1.0, U3)), title='Hears something', blend=0.02)

    # aSEQ8: from above, his back to us, upright, the arms hanging
    UP = M(P(loc=(0, 0.04, -0.02), hips=(-4, 0, 0), spine=(-8, 0, 0), chest=(-6, 0, 0), head=(-10, 0, 0),
             ikL=(0.06, 0, 0, 0, 8), ikR=(0.06, 0, 0, 0, 8)), H(L=(0.38, -0.06, -0.86), R=(0.38, -0.06, -0.86)), G.RELAX)
    add('turn', 'aSEQ8', 1.0, layer(lambda t: UP, breathe(1.0)), loop=True, title='Stands over the kid, back to us')
    # gSEQ20_STAND: standing straight, the legs straight, the arms hanging at his sides - he does not know yet
    ST = M(UP, P(spine=(-10, 0, 0), chest=(-8, 0, 0), head=(-14, 0, 0)), H(L=(0.42, 0.0, -0.86), R=(0.42, 0.0, -0.86)))
    add('beaten', 'gSEQ20_STAND', 2.0, layer(lambda t: ST, breathe(0.6)), loop=True, title='Stands, cut')

    # aSEQ15: his face rises into the picture, growling, the teeth bared
    RI0 = M(UP, P(spine=(4, 0, 0), chest=(6, 0, 0), neck=(10, 0, 0), head=(18, 0, 0), jaw=(4, 0, 0)))
    RI1 = M(UP, P(spine=(2, 0, 0), chest=(0, 0, 0), neck=(4, 0, 0), head=(-12, 0, 0), jaw=(7, 0, 0)))
    add('rise', 'aSEQ15', 1.2, spline((0, RI0), (0.7, RI1), (1.0, M(RI1, P(jaw=(9, 0, 0))))), title='Looms, growling', blend=0.1)
    # aSEQ17: he roars at us, the mouth wide open, the head thrust forward
    RO0 = M(RI1, P(jaw=(6, 0, 0)))
    RO1 = M(RI1, P(neck=(10, 0, 0), head=(-18, 0, 0), jaw=(34, 0, 0)))
    add('roar', 'aSEQ17', 1.0, spline((0, RO0), (0.15, RO1), (0.85, M(RO1, P(jaw=(32, 0, 0), head=(-16, 0, 0)))), (1.0, RO1)),
        title='Roars', events=[(0.1, 'roar')])

    # aSEQ21_LAUGH: the head thrown back, laughing, the shoulders shaking
    LA = M(UP, P(spine=(-6, 0, 0), chest=(-8, 0, 0), neck=(-6, 0, 0), head=(-22, 0, 6), jaw=(22, 0, 0)), H(L=(0.4, -0.3, -0.7), R=(0.35, -0.35, -0.7)), G.RELAX)
    add('laugh', 'aSEQ21_LAUGH', 1.0, layer(lambda t: LA, lambda t: P(chest=(-3 * math.sin(TAU * t * 3), 0, 0), head=(-4 * math.sin(TAU * t * 3), 0, 0),
                                                                    jaw=(8 * math.sin(TAU * t * 3), 0, 0))), loop=True, title='Laughs')

    # aSEQ21_CUT: he stands; the line of the blade appears across him; then he throws the arms out, the hands open
    C0 = M(UP, P(head=(-14, 0, 0), jaw=(10, 0, 0)), H(L=(0.45, -0.25, -0.72), R=(0.45, -0.25, -0.72)), G.FIST)
    C1 = M(C0, P(chest=(-10, 0, 0), head=(-20, 0, 0), jaw=(28, 0, 0)), H(L=(0.85, -0.3, -0.2), R=(0.85, -0.3, -0.2)), G.OPEN)
    add('cut', 'aSEQ21_CUT', 2.6, spline((0, C0), (0.55, C0), (0.85, C1), (1.0, C1)), title='Cut through', events=[(0.1, 'cut')], blend=0.03)

    # gSEQ22_LAYER1: on his back, the boots to us
    DE = M(lie_back(s, hands=((0.9, 0.2, 0.1), (0.8, 0.2, -0.1)), head=(10, 0, 20), knees=0.1, spread=0.2), G.OPEN)
    add('dead', 'gSEQ22_BACK', 2.0, lambda t: DE, loop=True, title='Lies dead', floor=False)
    return a
