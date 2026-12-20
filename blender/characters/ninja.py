"""The ninja - hero of Ninja 2.

From the pictures (assets/sheets/aSEQ1_NINJA, aSEQ9_NINJA, aSEQ12_NINJA, aSEQ22_NINJA, gSEQ20_STAND):
a superhero build, enormous shoulders and chest over a narrow waist and long thin legs, in a
skin-tight navy suit that covers the head too. A red scarf is wound round the neck and round the
face, a thick roll framing a dark mask with two red eyes (aSEQ14, aSEQ16); it is knotted at the back
of the head and its two long ends fly in the wind. A red sash with a knot and two tails at the
waist. Forearms and hands wrapped in dusky salmon bandages. A long black sword on the back, hilt
over the right shoulder, the sheath down to the left hip. Feet in navy tabi.

What identifies him at 80 pixels: the wedge of shoulders on stilts of legs, the red of scarf,
tails and sash, the sword's diagonal across the back, and the pale wrapped hands.
"""
import math

import bmesh
import numpy as np
from mathutils import Vector

from core3d import figure as G
from core3d import sculpt as K
from core3d.anim import Anim, layer, spline
from core3d.dynamics import Chain
from core3d.locks import Locks, bez
from core3d.moves import M, P, arms, breathe, gait, lie_front, reach, run
from core3d.rig import V, add_chain, humanoid
from core3d.sculpt import Cone, Ell, Field, Fn, Path, smax, smoothstep

TAU = 2 * math.pi
from core3d.shapes import bm_tube

NAME = 'Ninja'
TITLE = 'The ninja'
DESCRIPTION = 'Masked, a red scarf round his face, and very quiet. He walks out of the fog when somebody needs help.'
FPS = 60
EXPORT = dict(export_image_format='WEBP', export_image_quality=86, export_optimize_animation_size=True,
              export_optimize_animation_keep_anim_armature=True)
# Albedo: the colours of the pictures themselves. The people are cel-painted (render/toon.ts, `cel`): the
# lit tone on the screen is the albedo, the shadow tones shares of it, whatever the light of the place, as a
# sprite of 1996 has its own colours on every background. The suit is #001747 lit and #000737 in shadow, the
# wraps #77433b and #4f1f0f, the red #5f0000 and #370000 (aSEQ12_NINJA); painted a little above those,
# because the mid tone covers most of him.
C = dict(suit='#0a2468', suit_d='#06164a', suit_hi='#102c78', mask='#12226a', mask_d='#06164a', mask_hi='#1a2e80',
         red='#8a0c0c', red_d='#5a0404', red_hi='#a41410', wrap='#9a5a4c', wrap_d='#6a3424', wrap_hi='#aa6a5a',
         lacquer='#06060c', steel='#b8c4d4', hilt='#14143a', gold='#c8682a',
         skin='#b47a60', dark='#4a2418', hi='#e8b090', lip='#2a1c44', brow='#2a1c44', hair='#2a1c44')
HEAD_K = 1.14        # (0.96: beside 1996 his head was a fifth of his shoulders' width; it is drawn over a quarter)
FACE = G.Face(jaw=1.12, chin=1.05, brow=1.25, cheek=0.9, nose=0.8, nose_w=0.9, lips=0.6, scowl=1.2, neck=1.45, brows=False)
STILLS = [('stand', 0.0, (-30, 6, 7.0, (0, 0, 1.1))), ('raise', 0.6, (-40, 4, 7.6, (0, 0, 1.2)))]
# the ends of the scarf and the sash are light cloth: the wind carries them out level (aSEQ1_NINJA), and the
# body stops them (they went through his back and his thigh)
# (the scarf's ends fly free: stopped at the body they lay pinned down his back whatever the wind)
# aSEQ1_NINJA: both the scarf and the sash end in TWO long tails, each near a metre, that fly out level and
# roll in waves; of each pair one flies higher and further, the other hangs lower. Four bones a tail, loose
# towards the tip, so a wave can run along it.
# All four tails are the same cloth in the same wind and move alike; each a little later than the one before,
# so they are never in step.
SWAY = dict(stiffness=(60, 30, 18, 12), damping=4.5, gravity=4.5, max_angle=1.0, wind=1.0, skull=False)
CHAINS = [Chain(['tail1.L', 'tail2.L', 'tail3.L', 'tail4.L'], collide=False, **SWAY),
          Chain(['tail1.R', 'tail2.R', 'tail3.R', 'tail4.R'], collide=False, delay=0.2, **SWAY),
          # (the knot is at his left hip, behind: the tails leave it straight out behind him, see skeleton())
          Chain(['sash1', 'sash2', 'sash3', 'sash4'], collide=False, delay=0.42, **SWAY),
          Chain(['sashb1', 'sashb2', 'sashb3', 'sashb4'], collide=False, delay=0.62, **SWAY)]
TEX = 3072             # the close-ups fill the screen with his chest and face
# (drawn long and broad: in gSEQ20_STAND the blade is as long as his trunk and legs to the knee, and five
# pixels wide; at its true size it was a hair on the screen)
# (aSEQ1_NINJA: on his back it reaches from well above his head to below his knee)
SWORD_BLADE = 1.55     # tsuba to tip
SWORD_GRIP = 0.4


def skeleton():
    s = humanoid(hip_h=1.06, torso=0.70, neck=0.075, head=0.235, shoulder_w=0.375, shoulder_drop=0.06, upper_arm=0.36, forearm=0.34,
                 hand=0.33, arm_down=52, foot=0.29, pelvis_w=0.11, stance=0.06, hunch=4, head_hunch=-2, ankle_h=0.085)
    G.add_fingers(s, 1.35)
    hc = s.at('head', 0.4)
    G.add_jaw(s, hc, HEAD_K)
    G.prop_hand(s, length=0.14)
    k = hc + V(0.02, 0.15, -0.15)                # the scarf's knot, behind the neck
    add_chain(s, 'tail.L', 'head', [k, k + V(0.05, 0.2, -0.08), k + V(0.09, 0.44, -0.18), k + V(0.12, 0.7, -0.3), k + V(0.14, 0.96, -0.44)], mirror=True)
    # The sash and its knot, read from every view of 1996 (aSEQ1 and gSEQ20 from behind, aSEQ7_BODY and aSEQ12
    # from in front, aSEQ11 in the air): a broad band high on the waist, above the hip bones; the knot on his
    # LEFT side, a little to the back, where the sheath crosses his hip; the two tails leave it together, out
    # and back. (Seen from behind in the wind they lie across his back to the right; from in front they fly
    # from the right edge of his body.) Six to nine tenths of a metre long.
    h = V(0.168, 0.075, s.head('hips').z + 0.19)
    # (they leave the knot straight out behind him: a wind from either side then lays them across behind his
    # back or out past his hip, never through him. Stopped by the body instead, they bunched up on his back.)
    add_chain(s, 'sash', 'spine', [h, h + V(0.06, 0.18, -0.03), h + V(0.11, 0.36, -0.09), h + V(0.15, 0.54, -0.18), h + V(0.18, 0.71, -0.3)])
    add_chain(s, 'sashb', 'spine', [h, h + V(0.03, 0.17, -0.08), h + V(0.05, 0.33, -0.19), h + V(0.07, 0.48, -0.33), h + V(0.08, 0.62, -0.49)])
    return s


def attach(ob, ar):
    ob.parent = ar
    ob.matrix_parent_inverse.identity()
    ob.modifiers.new('Armature', 'ARMATURE').object = ar
    return ob


def build_mesh(s, ar, log=print):
    # aSEQ1_NINJA: a wedge. The back spreads from a waist a third as wide as the shoulders up into broad lats;
    # the arms are as thick as his thighs and hang well clear of the trunk
    T = G.Torso(s, 1.62, 1.3)
    H = G.HeadSpace(s.at('head', 0.4), HEAD_K, 1.0, 1.0, 0.04)
    # (the chest is drawn in a few broad, smooth shapes: with the muscles pushed to 1.5 every pec and ab stood
    # out as a lump of its own, and the cel shading drew each of them)
    core = G.torso_field(T, 0.0042, 0.6, chest=1.08, waist=0.7, lats=1.35, lo=(-0.5, -0.6, T.base - 0.2), hi=(0.5, 0.4, T.base + 1.0))
    sh, el, wr = (np.array(s.head(b)) for b in ('upperarm.L', 'forearm.L', 'hand.L'))
    kn, an = np.array(s.head('shin.L')), np.array(s.head('foot.L'))
    tv = lambda Pw: T.inv(*Pw.T)

    def suit(Pw, n, ao, cav, Q, seams=True):
        p = G.cloth(Pw, n, ao, cav, C['suit'], C['suit_d'], C['suit_hi'], 0.62, 0.08, 3)
        p.lay(0.25 * smoothstep(0.5, 1.0, n[:, 2]), C['suit_hi'])                       # a sheen on what faces up
        return p

    def wraps(Pw, n, ao, cav, a, b, phase=0.0):
        """Bandage wound round the axis a->b: a strip 3 cm wide, edges darker, overlapping."""
        t, ang, _ = G.axis_coords(a, b, np.abs(Pw[:, 0]), Pw[:, 1], Pw[:, 2])
        L = np.linalg.norm(b - a)
        u = t * L / 0.03 + ang / (2 * math.pi) * 1.4 + phase
        p = G.cloth(Pw, n, ao, cav, C['wrap'], C['wrap_d'], C['wrap_hi'], 0.9, 0.2, 9)
        edge = np.abs((u % 1.0) - 0.5) * 2
        p.lay(0.55 * smoothstep(0.75, 0.98, edge), C['wrap_d'])
        p.lay(0.18 * smoothstep(0.2, 0.9, G.noise3(Pw, 90, 4)), '#7a5040')
        return p, t

    def body_paint(Pw, n, ao, cav, Q):
        p = suit(Pw, n, ao, cav, Q)
        w, t = wraps(Pw, n, ao, cav, el, wr)
        on = (t > 0.32)
        p.put(on, w)
        p.lay(0.6 * G.line(t - 0.32, 0.004) * (t > 0.2), C['wrap_d'])
        cx, cy, cz = tv(Pw)
        p.lay(0.45 * G.line(np.abs(cx) - 0.0, 0.0016) * (cy > 0.03) * (cz > 1.05), C['suit_d'])    # seam down the back
        return p
    B = G.bare_body(s, T, core, 1.8, 1.9, 0.0042, box=0.46)
    body = G.Piece('body', B, body_paint, G.BODY_BONES, 8400, blur=3, reach=0.01, uv=1.15,
                   hide=lambda Pv, Q: (G.axis_coords(el, wr, np.abs(Pv[:, 0]), Pv[:, 1], Pv[:, 2])[0] > 0.985) | ((tv(Pv)[2] < 0.97) & (np.abs(Pv[:, 0]) < 0.36)))

    # --- legs: long and slim, the suit to the ankles
    F = Field((-0.42, -0.36, an[2] - 0.02), (0.42, 0.36, T.p(0, 0, 1.06)[2]), 0.0036, reach=0.06)
    sl, x, y, z = F._box(F.lo, F.lo + F.n * F.v, 0)
    F.d = np.where(z > s.params['hip_h'] - 0.08, core.on(x, y, z), 1.0).astype(np.float32)
    G.legs(F, s, 1.18, 1.12, 0.9)
    G.apart(F, s, s.params['hip_h'] - 0.11)
    F.d = smax(F.d, (T.inv(x, y, z)[2] - 1.02).astype(np.float32), 0.006)

    def leg_paint(Pw, n, ao, cav, Q):
        p = suit(Pw, n, ao, cav, Q)
        p.lay(0.5 * G.line(np.abs(Pw[:, 0]) - kn[0] - 0.0, 0.0012) * (Pw[:, 1] > 0) * (Pw[:, 2] < s.params['hip_h'] - 0.1), C['suit_d'])
        return p
    legs = G.Piece('legs', F, leg_paint, G.LEGS, 5200, reach=0.01, uv=0.9, quads=True,
                   hide=lambda Pv, Q: (core.sample(Pv) < -0.004) & (tv(Pv)[2] > 1.0))

    # --- tabi: the foot in navy cloth, ankle wrapped
    ft = G.bare_foot(s, 1.16, 0.0026, toes=2)

    def foot_paint(Pw, n, ao, cav, Q):
        p = G.cloth(Pw, n, ao, cav, C['suit'], C['suit_d'], C['suit_hi'], 0.75, 0.15, 6)
        p.lay(0.7 * smoothstep(0.018, 0.004, Pw[:, 2]), '#0a0c18')                     # the sole
        a = np.abs(Pw[:, 0]) - an[0]
        p.lay(0.6 * G.line(Pw[:, 2] - (an[2] + 0.02 + 0.3 * np.abs(a)), 0.003), C['suit_d'])
        return p
    feet = G.Piece('feet', ft, foot_paint, lambda Pv, Q, k: G.foot_weights(s, Pv, 0.13), 2200, mirror=True, uv=0.8, reach=0.006)

    # --- hands, wrapped
    def hand_paint(Pw, n, ao, cav, Q):
        p, _ = wraps(Pw, n, ao, cav, wr, np.array(s.tail('hand.L')) * (1, 1, 1), 0.3)
        return p
    hands = G.Piece('hands', G.hand_field(s, fat=1.12), hand_paint, lambda Pv, Q, k: G.hand_weights(s, Pv),
                    2800, mirror=True, uv=1.15, reach=0.006, hide=lambda Pv, Q: (Pv - wr) @ G.frame(s, 'hand.L')[1] < -0.06)

    # --- head under a mask; the mouth closed
    HF = G.head_sculpt(FACE)

    def mask_paint(Pw, n, ao, cav, Q):
        p = G.cloth(Q, n, ao, cav, C['mask'], C['mask_d'], C['mask_hi'], 0.8, 0.1, 5)
        p.lay(0.25 * smoothstep(0.03, -0.01, Q[:, 2] + 0.25 * (Q[:, 1] + 0.06)), C['mask_d'])
        return p
    head = G.Piece('head', HF, mask_paint, lambda Pv, Q, k: G.head_weights(Q, FACE), 5200, out=H.out, inv=H.inv, sym=True, uv=1.4, reach=0.006,
                   hide=lambda Pv, Q: (Q[:, 2] < -0.19) | ((Q[:, 1] > -0.01) & (Q[:, 2] > -0.12)))

    # --- the hood: a shell over skull, ears and neck with an opening for the face
    Hd = Field((-0.18, -0.17, -0.26), (0.18, 0.21, 0.16), 0.0022, reach=0.03)
    sl, x, y, z = Hd._box(Hd.lo, Hd.lo + Hd.n * Hd.v, 0)
    skull = np.minimum(Ell((0, 0.02, 0.036), (0.0815, 0.1025, 0.0925)).sd(x, y, z), HF.on(x, y, z))
    neck = Cone((0, 0.025, -0.06), (0, 0.04, -0.27), 0.074, 0.1).sd(x, y, z)
    opening = np.sqrt((x / 0.066) ** 2 + ((z + 0.03) / 0.096) ** 2) - 1.0          # a tall oval round the face, as drawn
    # The whole head is the suit's navy mask, lying close: he has no red hood. The red is a scarf: a thick loose
    # loop of cloth round the neck, lying on the shoulders and standing up over the chin (aSEQ7_HEAD, aSEQ11,
    # aSEQ12), a second turn under it, knotted at the nape, where its two ends fly from. When he ducks his head
    # between his shoulders the loop rings his face (aSEQ14, aSEQ16, gSEQ18_ATTACK).
    shell = smax(np.minimum(skull, neck) - 0.008, -(np.minimum(skull, neck) - 0.003), 0.003)
    shell = smax(shell, np.where(y < -0.03, -opening * 0.05, -1.0), 0.004)
    Hd.d = shell.astype(np.float32)

    def loop(cz, rx, ry, tilt, r, n=20):
        pts = [(rx * math.sin(TAU * i / n), 0.018 - ry * math.cos(TAU * i / n), cz + tilt * math.cos(TAU * i / n)) for i in range(n)]
        return pts + pts[:1], r
    LOOPS = [(-0.128, 0.098, 0.112, 0.016, 0.043), (-0.186, 0.112, 0.122, 0.006, 0.04)]
    for cz, rx, ry, tilt, r in LOOPS:
        pts, rr = loop(cz, rx, ry, tilt, r)
        Hd.add(Path(pts, rr), 0.012)
    a = np.arctan2(x, -(y - 0.018))
    Hd.d -= (0.004 * G.ridge(a * 4 + z * 60, 1.6) * smoothstep(-0.07, -0.1, z)).astype(np.float32)        # folds along the loops
    Hd.add(Ell((0.02, 0.15, -0.15), (0.04, 0.034, 0.036)), 0.01)                     # the knot, at the nape

    def hood_paint(Pw, n, ao, cav, Q):
        p = G.cloth(Q, n, ao, cav, C['suit'], C['suit_d'], C['suit_hi'], 0.8, 0.05, 7)
        r = G.cloth(Q, n, ao, cav, C['red'], C['red_d'], C['red_hi'], 0.8, 0.06, 7)
        ang = np.arctan2(Q[:, 0], -(Q[:, 1] - 0.018))
        scarf = np.sqrt((Q[:, 0] - 0.02) ** 2 + (Q[:, 1] - 0.15) ** 2 + (Q[:, 2] + 0.15) ** 2) < 0.06
        for cz, rx, ry, tilt, rr in LOOPS:
            d = np.sqrt((Q[:, 0] - rx * np.sin(ang)) ** 2 + (Q[:, 1] - 0.018 + ry * np.cos(ang)) ** 2 + (Q[:, 2] - cz - tilt * np.cos(ang)) ** 2)
            scarf |= d < rr + 0.012
        scarf |= Q[:, 2] < -0.2
        p.put(scarf, r)
        return p
    hood = G.Piece('hood', Hd, hood_paint, lambda Pv, Q, k: {'head': np.clip((Q[:, 2] + 0.2) / 0.08, 0, 1),
                                                                 'neck': 1 - np.clip((Q[:, 2] + 0.2) / 0.08, 0, 1)},
                   4200, out=H.out, inv=H.inv, uv=1.1, reach=0.005)

    # --- sash: a broad red band round the waist, knotted at the front left
    # (round the narrow of the waist, close on the suit)
    zc = float(s.head('sash1').z)
    Sa = Field((-0.4, -0.36, zc - 0.12), (0.4, 0.36, zc + 0.12), 0.0028, reach=0.03)
    sl, x, y, z = Sa._box(Sa.lo, Sa.lo + Sa.n * Sa.v, 0)
    c = core.on(x, y, z)
    # (well clear of the suit: the waist bends under it and a thin band let the body through)
    band = np.maximum(np.abs(c - 0.013) - 0.011, np.abs(z - zc - 0.004 * np.sin(np.arctan2(x, y) * 3)) - 0.056)
    Sa.d = band.astype(np.float32)
    kp = np.array(s.head('sash1'))
    # (the knot: a turn of the cloth round the band, as tall as the band, standing off the hip)
    Sa.add(Ell(tuple(kp + (-0.012, -0.005, 0)), (0.038, 0.042, 0.066)), 0.012)
    Sa.cut(Ell(tuple(kp + (0.03, 0.0, 0.0)), (0.03, 0.06, 0.012)), 0.01)
    Sa.d -= (0.004 * G.ridge(z * 140 + 3 * np.sin(np.arctan2(x, y) * 4), 1.5)).astype(np.float32)

    def sash_paint(Pw, n, ao, cav, Q):
        p = G.cloth(Pw, n, ao, cav, C['red'], C['red_d'], C['red_hi'], 0.85, 0.12, 8)
        return p
    sash = G.Piece('sash', Sa, sash_paint, ['hips', 'spine'], 2400, reach=0.006, uv=0.8)

    # --- tails of hood and sash: ribbons on the chains
    rm = G.material('ninja_tails', color=C['red'], rough=0.8, double=True)
    L = Locks()

    def along(b):
        """Weights down a chain of bones ``b`` for a ribbon's share t of its length."""
        def w(t):
            u = t * len(b)
            i = min(len(b) - 1, int(u))
            f = u - i
            out = {b[i]: 1 - f * (i < len(b) - 1)}
            if i < len(b) - 1:
                out[b[i + 1]] = f
            return out
        return w

    def ribbon(b, width, up, seed, lift=V(0, 0, 0)):
        p0, p3 = s.head(b[0]), s.tail(b[-1])
        L.lock(bez(p0, s.head(b[1]) + lift, s.head(b[3]) + lift, p3, 22), width, 0.003, up, along(b),
               profile=lambda t: 0.55 + 0.6 * t if t < 0.85 else 1.06 * (1 - (t - 0.85) * 5.5), seed=seed)
    for sd, sg in (('L', 1), ('R', -1)):
        ribbon([f'tail{i}.{sd}' for i in (1, 2, 3, 4)], 0.06, V(sg * 0.3, 0.2, 1), sg + 3, V(0, 0, 0.02))
    # (thin: asked for twice. Narrow strips of cloth, narrower than the scarf's)
    ribbon(['sash1', 'sash2', 'sash3', 'sash4'], 0.05, V(1, -0.2, 0), 7)
    ribbon(['sashb1', 'sashb2', 'sashb3', 'sashb4'], 0.044, V(1, -0.2, 0), 9)
    tails = L.object('Ninja_tails', rm)

    # --- eyes: two red glints in the dark of the mask
    em = G.material('ninja_eyes', image=G.eye_texture('ninja_eyes', '#ff2010', '#ffa060', '#000000', '#000000', glow=True), rough=0.3, glow=1.0)
    eyes = G.eyes_and_mouth(NAME, H, FACE, em, teeth=False)
    # the mask covers the eyes; in 1996 they glow through it, red: bring them out through the cloth
    for o in eyes:
        if 'eye' in o.name.lower():
            cx = sum(v.co.x for v in o.data.vertices) / len(o.data.vertices)
            cz = sum(v.co.z for v in o.data.vertices) / len(o.data.vertices)
            for v in o.data.vertices:
                v.co.y -= 0.011                            # (only the slits: further out the balls bulged and glowed)
                v.co.x = cx + (v.co.x - cx) * 1.3          # slanted slits, wider than tall, as drawn
                v.co.z = cz + (v.co.z - cz) * 0.8 + (v.co.x - cx) * (0.35 if cx > 0 else -0.35)
            o.data.update()
    parts = [tails] + eyes
    proxy = G.proxy_field(s, T, H, 1.6, 1.6, 1.15, 1.1)
    obs, sculpt = G.build(NAME, ar, [head, hood, body, legs, hands, feet, sash], proxy, parts, tex=TEX, log=log)
    obs += swords(s, ar, core)
    return obs, sculpt


def sword_line(s, core):
    """Where the sheath lies: from above the right shoulder, across the back, to the left hip."""
    top = np.array(s.head('upperarm.R')) + (0.04, 0.12, 0.2)
    low = np.array(s.head('thigh.L')) + (0.12, 0.2, -0.02)
    pts = [top + (low - top) * t for t in np.linspace(0, 1, 9)]
    out = []
    for q in pts:                                       # lie on the back, 3.5 cm from it
        for _ in range(40):
            if core.sample(q[None])[0] > 0.035:
                break
            q = q + (0, 0.004, 0)
        out.append(q)
    a, b = out[0], out[-1]
    d = (b - a) / np.linalg.norm(b - a)
    return a, d


def tube(bm, mat, *a, **k):
    """bm_tube, with the new faces given material slot ``mat``."""
    before = set(bm.faces)
    bm_tube(bm, *a, **k)
    for f in bm.faces:
        if f not in before:
            f.material_index = mat


def sword_mesh(bm, base, d, side, grip=True, sheath=False, blade=False):
    """A katana along ``d`` from ``base`` (the tsuba): grip behind, sheath or blade in front; ``side``
    is the direction of the edge.  Material slots: 0 lacquer, 1 grip, 2 steel, 3 gold."""
    d, side = Vector(d).normalized(), Vector(side).normalized()
    up = d.cross(side).normalized()
    side = up.cross(d).normalized()
    pt = lambda u, curve=0.0: Vector(base) + d * u + side * curve
    if grip:
        n = 12
        tube(bm, 1, [pt(-SWORD_GRIP + (SWORD_GRIP - 0.012) * i / (n - 1)) for i in range(n)],
             [0.024 + 0.0015 * math.sin(i * 2.4) for i in range(n)], segs=12, ellipse=(1.0, 0.8))
        tube(bm, 3, [pt(-SWORD_GRIP - 0.014), pt(-SWORD_GRIP + 0.004)], [0.026, 0.026], segs=12, ellipse=(1.0, 0.8))
        # (gSEQ7: the grip as thick as his wrist, navy-black, the guard a broad dark disc)
        tube(bm, 0, [pt(-0.018), pt(-0.002)], [0.066, 0.066], segs=20, ellipse=(1.0, 0.85))      # tsuba
    if sheath:
        n = 14
        pts = [pt(0.002 + (SWORD_BLADE + 0.03) * i / (n - 1), 0.03 * ((i / (n - 1)) ** 2)) for i in range(n)]
        tube(bm, 0, pts, [0.034] * (n - 1) + [0.024], segs=12, ellipse=(0.55, 1.0))
    if blade:
        n = 18
        pts = [pt(SWORD_BLADE * i / (n - 1), 0.026 * ((i / (n - 1)) ** 2)) for i in range(n)]
        # (gSEQ20_STAND, gSEQ18: a broad blade, a hand's breadth, bright along its whole length)
        tube(bm, 2, pts, [0.05 * (1 - 0.25 * i / (n - 1)) for i in range(n - 1)] + [0.004], segs=8, ellipse=(0.22, 1.0))


def rigid(name, bm, mats, bone, ar):
    ob = G.rigid(name, bm, mats[0], bone)
    for m in mats[1:]:
        ob.data.materials.append(m)
    return attach(ob, ar)


def swords(s, ar, core):
    """The game shows either ``Ninja_sword`` (in its sheath on the back) or ``Ninja_sheath`` with
    ``Ninja_blade`` (drawn, in the right hand).  ``sword`` in a clip's JSON says which."""
    mats = [G.material('ninja_lacquer', color=C['lacquer'], rough=0.28),
            G.material('ninja_grip', color=C['hilt'], rough=0.85),
            G.material('ninja_steel', color=C['steel'], rough=0.14, metal=1.0),
            G.material('ninja_gold', color=C['gold'], rough=0.35, metal=0.9)]
    a, d = sword_line(s, core)
    side = np.cross(d, (0, 1, 0))
    # (the guard sits at the top of his shoulder: all of the grip stands up past his head)
    tsuba = a + d * 0.1
    bm = bmesh.new()
    sword_mesh(bm, tsuba, d, side, grip=True, sheath=True)
    obs = [rigid('Ninja_sword', bm, mats, 'chest', ar)]
    bm = bmesh.new()
    sword_mesh(bm, tsuba, d, side, grip=False, sheath=True)
    obs.append(rigid('Ninja_sheath', bm, mats, 'chest', ar))
    # the blade, in the prop bone's own space (x along it, y the side of the edge), the grip in the fist
    out, _ = G.prop_space(s)
    bm = bmesh.new()
    sword_mesh(bm, (SWORD_GRIP * 0.55, 0, 0), (1, 0, 0), (0, 1, 0), grip=True, blade=True)
    for v in bm.verts:
        v.co = Vector(out(np.array([v.co]))[0])
    obs.append(rigid('Ninja_blade', bm, mats, 'prop.R', ar))
    return obs


def BL(d, c=(0, 0, 1)):
    """The blade pointing to ``d``, its edge towards ``c`` (armature space: x+ his left, y- forward, z+ up)."""
    return P(blade=(*d, *c))


def anims(s):
    """One clip per animation of the 1996 pictures; ``source`` names the picture group in assets/sheets."""
    H = lambda L=None, R=None: arms(s, L=L, R=R)
    TAU = 2 * math.pi
    a = []

    def add(name, src, dur, fn, loop=False, title='', events=(), wind=(0, 0, 0), blend=None, sword='back', floor=True):
        base = fn if callable(fn) else (lambda t: fn)
        if hasattr(wind, 'make'):
            wind = wind.make(dur, loop)
        a.append(Anim(name, f'ninja/{src}', dur, base, loop, title, list(events), wind, blend, floor, {'sword': sword}))

    SWELL = 1.4      # seconds: one slow roll of the tails, as aSEQ1_NINJA's sixteen pictures go round

    def windy(x, y=5.0, up=10.0):
        """A steady wind that carries the scarf's and the sash's ends out level, swelling slowly (armature space:
        x+ his left, y+ behind him). In every picture of 1996 they fly to the right of the screen: which side of
        him that is depends on where the camera of the shot stands. The swell takes SWELL seconds in every clip,
        whatever its length, so the cloth waves at one speed all through the demo: `add` makes the wind for the
        clip's length (a looping clip gets a whole number of swells; one shorter than a swell gets a steady wind -
        a swell squeezed into half a second was a flutter)."""
        def make(dur, loop):
            n = round(dur / SWELL) if loop else dur / SWELL
            if n < 0.75:
                return lambda t: (x * 0.85, y, up * 0.4)
            return lambda t: (x * (0.8 + 0.35 * math.sin(TAU * t * n)), y * (1 + 0.5 * math.sin(TAU * t * n + 1)), up * (0.3 + 1.1 * math.sin(TAU * t * n + 2.2)))
        f = make(SWELL, True)
        f.make = make
        return f

    # --- standing on the rock above the city (aSEQ1_NINJA, 15 pictures in a loop)
    TALL = P(loc=(0, 0.0, -0.01), hips=(0, 0, 4), spine=(-2, 0, 0), chest=(-4, 0, -2), head=(-4, 0, -6),
             ikL=(0.06, -0.06, 0, 0, 12), ikR=(0.08, 0.1, 0, 0, 22))
    STAND = M(TALL, H(L=(0.2, -0.02, -0.92), R=(0.22, 0.02, -0.9)), P(elbowL=(1, 0.5, 0), elbowR=(1, 0.5, 0)), G.FIST)
    # aSEQ1_NINJA (roto.py): seen from behind, his weight on the left leg, the right foot set back and across, so
    # the legs are one narrow column under the wedge of his back; the arms hang clear of the body, fists closed;
    # the head turned a little to the left, towards the city
    ROCK = M(P(loc=(0.03, 0.0, -0.02), hips=(0, 0, 10), spine=(-2, -3, 0), chest=(-4, -3, -6), head=(-4, 0, 14),
               ikL=(-0.1, -0.08, 0, 0, 6), ikR=(-0.12, 0.14, 0, 0, 34)),
             H(L=(0.27, 0.0, -0.9), R=(0.27, 0.04, -0.88)), P(elbowL=(1, 0.5, 0), elbowR=(1, 0.5, 0)), G.FIST)
    # He breathes heavily: the fifteen pictures go round in 1.4 s; in the first ten the body is still (only the
    # cloth flies), in the last five the chest fills - the shoulders rise and spread 14 pixels, the arms are
    # pushed out from his sides by five each (six centimetres) - and sinks again.
    FULL = M(ROCK, P(loc=(0.03, 0.0, -0.005), spine=(-5, -3, 0), chest=(-10, -3, -6), head=(-1, 0, 14), clavL=(0, 0, 11), clavR=(0, 0, 11)),
             H(L=(0.38, 0.0, -0.85), R=(0.38, 0.04, -0.83)))
    add('stand', 'aSEQ1_NINJA', 1.4, spline((0, ROCK), (0.62, ROCK), (0.82, FULL), (1.0, ROCK), loop=True), loop=True,
        title='Stands above the city, breathing hard', wind=windy(-80, 14, 11))

    # --- arms crossed on the tower (aSEQ7_BODY / aSEQ7_HEAD)
    # Folded properly, high on the chest under the scarf (aSEQ7_HEAD and the user's two references): the forearms
    # lie level across each other and BOTH fists show - the left on the right arm, the right one out in front of
    # the left forearm (it was tucked away under it)
    CROSS = M(TALL, P(chest=(-6, 0, 0), head=(4, 0, -2)), H(L=(-0.56, -0.44, -0.31), R=(-0.46, -0.38, -0.4)),
              # (fitted over aSEQ7_HEAD with roto.py: the hands are measured from the shoulders; the elbows out and
              # forward, so the forearms lie level; he looks away to his right)
              # (sweep 3: seen from the front the fitted pose was an X of forearms with the fists standing out; folded now -
              # the elbows down and out, the forearms level one over the other, each hand at the other arm)
              P(elbowL=(1.0, -0.2, -0.9), elbowR=(1.0, -0.2, -0.9)), G.FIST)
    add('cross', 'aSEQ7_BODY', 2.4, layer(lambda t: CROSS, breathe(1.0, 1)), loop=True, title='Arms crossed', wind=windy(30, 4, 9))

    # --- walking (aSEQ6_LEGS walks in, aSEQ22_NINJA walks away into the fog)
    walk = gait(P(chest=(-4, 0, 0), head=(-2, 0, 0)), stride=0.92, lift=0.16, stance=0.58, bounce=0.03, drop=0.05, lean=4, twist=7,
                reach=reach(s), arm_swing=0.22, fore=0.5, arm_lift=0.06, arm_out=0.12, width=0.02, sway=0.02, toe_off=30, heel=-14)
    add('walk', 'aSEQ22_NINJA', 1.3, lambda t: M(walk(t), G.FIST), loop=True, title='Walks', wind=windy(-1.5, 2, 0.5))

    # --- aSEQ6_LEGS (16 pictures, seen from the floor, side on): a foot comes down into the picture and plants
    # (0-4), the other leg swings through and plants a long stride on (5-9), and he stands astride, both legs
    # straight (10-15). The clip is made where he ends: he begins a stride and a half behind (+y).
    def step(y, lift=0.0, pitch=0.0, side=-0.1, yaw=4):        # (both feet on one line: the camera is half a metre from them, and a foot nearer it is twice the size)
        return (side, y, lift, pitch, yaw)
    # (a foot and a half apart, measured on the pictures; drawn with both legs upright)
    ASTRIDE = M(P(loc=(0, 0.0, -0.03), hips=(2, 0, 0), chest=(-2, 0, 0), ikL=step(0.21), ikR=step(-0.21)),
                H(L=(0.24, 0.0, -0.9), R=(0.24, 0.0, -0.9)), G.FIST)
    # He does not only step in: he TURNS to face the mutant down the alley (pictures 5-15). The foot that came
    # down first swivels on its ball while the other leg swings through, till its heel is to us and its toes
    # point away into the picture; the hips and shoulders come round with it; the second foot lands still
    # pointing along his path. (Away from the camera is his left.)
    FACING = M(ASTRIDE, P(hips=(2, 0, 36), chest=(-2, 0, 22), head=(0, 0, 24), ikL=step(0.21, yaw=78), ikR=step(-0.21, yaw=10)))
    add('stride', 'aSEQ6_LEGS', 1.9, spline(
        (0.0, M(ASTRIDE, P(loc=(0, 0.8, -0.06), ikL=step(0.6, 0.3, 28), ikR=step(1.2, 0.02, -20)))),
        (0.16, M(ASTRIDE, P(loc=(0, 0.6, -0.06), ikL=step(0.32, 0.1, 12), ikR=step(1.1, 0.05, -34)))),
        (0.27, M(ASTRIDE, P(loc=(0, 0.45, -0.06), ikL=step(0.21), ikR=step(0.95, 0.12, -40)))),
        (0.4, M(ASTRIDE, P(loc=(0, 0.25, -0.04), hips=(2, 0, 14), chest=(-2, 0, 8), ikL=step(0.21, yaw=34), ikR=step(0.3, 0.26, -24)))),
        (0.52, M(FACING, P(loc=(0, 0.08, -0.04), ikR=step(-0.12, 0.14, 16, yaw=8)))),
        (0.62, FACING), (1.0, FACING)), title='Steps in, turns to face him, stands astride', wind=windy(-8, 10, 3))

    # --- the end (aSEQ22_NINJA, its first picture held six seconds): he stands over what is left, his back to
    # us, the shoulders turned a little, looking back over his left shoulder; then he walks away
    BACK = M(TALL, P(hips=(0, 0, 10), chest=(-2, 0, 22), head=(4, 0, 58)), H(L=(0.2, 0.0, -0.92), R=(0.22, 0.02, -0.9)),
             P(elbowL=(1, 0.5, 0), elbowR=(1, 0.5, 0)), G.FIST)
    add('lookback', 'aSEQ22_NINJA', 4.0, layer(lambda t: BACK, breathe(0.8, 1)), loop=True, title='Looks back', wind=windy(-1.5, 2, 0.5))

    # --- crouch and leap off the roof (aSEQ9_NINJA: 4 pictures twice, then 14)
    CROUCH = M(P(loc=(0, 0.04, -0.42), hips=(34, 0, 0), spine=(14, 0, 0), chest=(10, 0, 0), head=(-38, 0, 0),
                 ikL=(0.16, -0.1, 0, 0, 16), ikR=(0.16, 0.18, 0, 14, 20)),
               H(L=(0.36, -0.5, -0.5), R=(0.4, -0.3, -0.6)), G.CLAW)
    DEEP = M(CROUCH, P(loc=(0, 0.06, -0.5), hips=(42, 0, 0)), H(L=(0.4, -0.2, -0.7), R=(0.42, -0.1, -0.72)))
    # 1996: four pictures twice (he stands, ready, the wind in his tails), then fourteen: down into a deep
    # crouch (4-9), up like a shot, straight as a spear, arms at his sides (10), gone out of the top (11-17)
    # (fitted over the pictures with tools/blender/roto.py: feet as wide as the shoulders, the arms held out from
    # the body like a wrestler's)
    READY = M(STAND, P(loc=(0, 0.0, -0.08), hips=(8, 0, 0), chest=(4, 0, 0), head=(-6, 0, 0), ikL=(0.14, -0.04, 0, 0, 16), ikR=(0.14, 0.04, 0, 0, 16)),
              H(L=(0.42, -0.06, -0.8), R=(0.42, -0.06, -0.8)))
    add('crouch', 'aSEQ9_NINJA', 0.7, spline((0, READY), (0.5, M(READY, P(loc=(0, 0.0, -0.08)))), (1.0, READY), loop=True), loop=True,
        title='Ready to jump', wind=windy(30, 2, 12))
    # the deep crouch (pictures 6-9): squatting upright, knees splayed wide, the fists outside the knees
    LOW = M(P(loc=(0, 0.04, -0.52), hips=(14, 0, 0), spine=(6, 0, 0), chest=(4, 0, 0), head=(-10, 0, 0),
              ikL=(0.24, -0.04, 0, 0, 34), ikR=(0.24, 0.04, 0, 0, 34)),
            H(L=(0.56, -0.2, -0.6), R=(0.56, -0.2, -0.6)), P(elbowL=(1, 0.4, 0), elbowR=(1, 0.4, 0)), G.FIST)
    SHOT = M(P(loc=(0, 0.0, 1.1), hips=(-4, 0, 0), spine=(-2, 0, 0), chest=(-2, 0, 0), head=(-6, 0, 0),
               ikL=(0.0, 0.02, 0.0, 50, 0), ikR=(0.0, 0.0, 0.02, 50, 0)),
             H(L=(0.12, 0.08, -0.95), R=(0.14, 0.1, -0.94)), G.FIST)
    GONE = M(SHOT, P(loc=(0, 0.0, 7.0)))
    add('leap', 'aSEQ9_NINJA', 0.98, spline((0, READY), (0.16, LOW), (0.42, M(LOW, P(loc=(0, 0.06, -0.58)))), (0.47, M(SHOT, P(loc=(0, 0, 0.3)))),
                                            (0.53, M(SHOT, P(loc=(0, 0, 2.6)))), (0.6, GONE, 'stop'), (1.0, GONE)),
        title='Leaps', events=[(0.45, 'jump')], wind=(0, 0, -30), floor=False, blend=0.05)

    # --- in the air (aSEQ11_NINJA, 30 pictures), as 1996 plays them: pictures 0-2 over and over for four seconds
    # while he shoots up (upright, drawn in on himself: one fist at his chest, the other hand out beside it, one
    # knee bent with the foot at the other knee, head bowed); 3-9 he opens out; 10-23 arms straight out level,
    # the body tilted, the legs trailing together; then 24-28 over and over: he wheels his arms and pedals.
    # Everything loose trails down behind him: he is going up.
    # (aSEQ11 3-12: his head is bowed right down between the hunched shoulders - we see none of his face, only the
    # shoulders' line with the hilt standing over it - and the body hangs long and straight under them)
    TUCK = M(P(loc=(0, 0, 0), hips=(0, 0, 0), spine=(8, 0, 0), chest=(16, 0, 0), head=(58, 0, 0), clavL=(0, 0, 16), clavR=(0, 0, 16),
               ikL=(-0.03, -0.1, 0.22, 30, -20), ikR=(0.0, 0.06, 0.0, 44, 0), kneeL=(1, -0.5, 0)),
             # (seen from in front and above: his right hand hangs open out from his hip, the left is held out
             # open at chest height, fingers spread)
             H(L=(0.55, -0.4, -0.08), R=(0.42, -0.3, -0.5)), P(elbowL=(1, 0.3, -0.6), elbowR=(1, 0.4, -0.5)), G.OPEN)
    # (13-23: the arms straight out, the head still down - the back of the hood, the hilt over it)
    SPREAD = M(P(root=(0, 14, 0)), P(loc=(0, 0, 0), hips=(-8, -16, 0), spine=(-2, -4, 0), chest=(6, 0, 0), head=(46, 10, 0),
                 ikL=(-0.02, 0.1, 0.03, 36, 6), ikR=(0.0, 0.02, 0.1, 30, 6)),
               H(L=(0.98, -0.06, 0.12), R=(0.98, -0.04, 0.04)), G.OPEN)
    updraft = lambda t: (-9, 4, -34)      # noqa: E731  (steady: the rush of air; the tails stream, they do not flutter)
    flutter = lambda n: (lambda t: P(hips=(0, 2 * math.sin(TAU * t * n), 0), chest=(1.5 * math.sin(TAU * t * 2 * n), 0, 0),  # noqa: E731
                                     **{'forearm.L': (-4 * math.sin(TAU * t * n), 0, 0)}))
    add('tuck', 'aSEQ11_NINJA', 0.9, layer(lambda t: TUCK, flutter(1)), loop=True, title='Shoots up', wind=updraft, floor=False)
    add('fall', 'aSEQ11_NINJA', 2.5, layer(spline((0, TUCK), (0.3, SPREAD), (1.0, SPREAD)), flutter(2)),
        title='Opens his arms', wind=updraft, floor=False, blend=0.08)
    # Pictures 24-28, over and over (half a second round): he does not turn over, he flails to keep his balance.
    # We see him from in front and above, as all of aSEQ11. His RIGHT arm (at the left of the picture) wheels
    # right round in front of him, the open hand thrust big at us: out level, down, low across before his hips,
    # up beside his head, high, out again. The left arm stays up and rocks between high and level. The legs
    # pedal: trailing, one kicked out with the other straight down, both knees drawn up, both feet up behind.
    def wheel(tilt, turn, legA, legB, hand, other, big):
        # (the poses were first read for a view from behind, his left arm wheeling behind him: the same, mirrored
        # and turned about - `hand` is the wheeling hand, `other` the rocking one)
        # (the hand that wheels is drawn two to three times the size of his head)
        return M(P(root=(0, 8, 0)), P(loc=(0, 0, 0), hips=(-6, -tilt * 0.5, -20), spine=(-5, -tilt * 0.2, 8 - turn * 0.4), chest=(-6, 0, 8 - turn),
                   head=(-8, 6, turn * 0.5), ikL=legB, ikR=legA),
                 H(L=(other[0], -other[1], other[2]), R=(hand[0], -hand[1], hand[2])), P(elbowL=(1, 0.3, 0.2), elbowR=(1, 0.5, -0.2)), G.OPEN,
                 # (the wrist bent back: the palm and the spread fingers face us)
                 P(scale={'hand.R': big, 'hand.L': 1.25}), P(**{'hand.R': (-55, 0, 0)}))
    W0 = wheel(24, 14, (0.2, 0.3, 0.15, 40, 6), (-0.2, 0.15, 0.25, 40, 6), (0.28, 0.85, -0.3), (0.7, 0.0, 0.6), 2.0)
    W1 = wheel(16, 18, (0.3, -0.55, 0.5, -10, 20), (-0.1, 0.1, 0.0, 40, 0), (0.15, 0.85, -0.45), (0.65, 0.0, 0.65), 2.2)
    W2 = wheel(10, 8, (0.1, -0.4, 0.5, 20, 0), (-0.1, -0.2, 0.4, 30, 0), (0.15, 0.9, 0.2), (0.75, 0.1, 0.5), 2.3)
    W3 = wheel(16, -4, (0.2, 0.5, 0.45, 70, 0), (-0.2, 0.35, 0.35, 60, 0), (0.35, 0.8, 0.4), (0.85, 0.1, 0.3), 2.3)
    W4 = wheel(22, 0, (0.2, 0.55, 0.5, 80, 0), (-0.25, -0.1, 0.1, 30, 0), (0.6, 0.65, 0.15), (0.9, 0.05, 0.25), 1.9)
    add('tumble', 'aSEQ11_NINJA', 0.525, spline((0, W0), (0.2, W1), (0.4, W2), (0.6, W3), (0.8, W4), (1.0, W0), loop=True), loop=True,
        title='Wheels his arms', wind=lambda t: (0, 0, 30), floor=False, blend=0.08)

    # --- landing (aSEQ12_NINJA, 35 pictures), read picture by picture at four times their size:
    #   0-6    he is above the picture, only his shadow grows on the ground
    #   7, 8   head first, straight as a post, the fists by his hips, one knee a little bent
    #   9      his head and shoulders are on the ground, the trunk crumpled over them, one leg still straight
    #          up, the other folding at the knee, the hands open beside him
    #   10     flat on his face, seen from his head: a low mound, the hands either side of it with the fingers
    #          up, the hilt standing up behind his neck; dust at both sides
    #   11     the mound a little higher (he bounces), 12-24 still, 25 pressed flat again
    #   26     on hands and feet, back up, head down towards us
    #   27     on his feet facing us, hunched, shoulders up, the fists out at both sides at belly height
    #   28-34  his fighting stance, and he HOLDS it (only scarf and sash move, both flying to the right of the
    #          picture): turned half to the left, leaning back, the forward arm out level at head height with
    #          the palm open at us and the fingers spread, the other hand clawed over his head; the legs long,
    #          one out to the left, one under him
    # (the legs of the dive by FK: leg IK aims at the floor, and the floor is above him)
    DIVE = M(P(root=(180, 0, 0), rootloc=(0, 0, 2.02), hips=(0, 0, 4), spine=(-2, 0, 0), chest=(-4, 0, 0), head=(14, 0, 0),
               thighL=(-2, 2, 0), thighR=(-14, 2, 0), shinR=(30, 0, 0), footL=(30, 0, 0), footR=(36, 0, 0)),
             H(L=(0.25, -0.12, -0.78), R=(0.25, -0.12, -0.78)), P(elbowL=(1, 0.5, 0.0), elbowR=(1, 0.5, 0.0)), G.FIST)
    CRUMPLE = M(P(root=(180, 0, 0), rootloc=(0, 0.1, 1.25), hips=(34, 0, 6), spine=(30, 0, 0), chest=(34, 0, 0), head=(30, 0, 0),
                  thighL=(-30, 4, 0), thighR=(-96, 10, 0), shinR=(110, 0, 0), footL=(30, 0, 0), footR=(20, 0, 0)),
                H(L=(0.8, -0.2, -0.1), R=(0.8, -0.2, -0.1)), P(elbowL=(1, 0.3, 0.2), elbowR=(1, 0.3, 0.2)), G.OPEN)
    FLAT = M(lie_front(s, hands=((0.22, 0.14, -0.05), (0.22, 0.14, -0.05)), head=(-24, 0, 0), spread=0.1), G.OPEN)
    BOUNCE = M(FLAT, P(loc=(0, 0, 0.05), chest=(-6, 0, 0)))
    UP1 = M(P(loc=(0, 0.1, -0.62), hips=(74, 0, 0), spine=(18, 0, 0), chest=(8, 0, 0), head=(-44, 0, 0),
              ikL=(0.2, 0.22, 0, 30, 16), ikR=(0.2, 0.3, 0, 40, 20)),
            H(L=(0.45, -0.55, -0.62), R=(0.45, -0.55, -0.62)), G.FIST)
    HUNCH = M(TALL, P(loc=(0, 0, -0.12), hips=(16, 0, 0), spine=(8, 0, 0), chest=(16, 0, 0), head=(-22, 0, 0), ikL=(0.08, -0.04, 0, 0, 12), ikR=(0.08, 0.06, 0, 0, 12)),
              H(L=(0.5, -0.45, -0.45), R=(0.5, -0.45, -0.45)), P(elbowL=(1, 0.4, 0.3), elbowR=(1, 0.4, 0.3)), G.FIST,
              P(scale={'hand.L': 1.4, 'hand.R': 1.4}))
    # (fitted by numbers, roto.py --pose over picture 29: the forward arm is his right, out level to the left of
    # the picture; the left hand is over his head; he leans back from the hips)
    READY2 = M(TALL, P(root=(0, 0, -45)), P(loc=(0, 0.12, 0.0), hips=(-24, 0, 0), spine=(-10, 0, 0), chest=(-6, 0, -6), head=(30, 0, 14),
                       ikL=(-0.15, -0.65, 0, 0, 14), ikR=(-0.09, 0.35, 0, 0, 40)),
               H(L=(-0.5, -0.6, 0.5), R=(0.23, -0.85, -0.44)), P(elbowL=(1, 0.3, 0.4), elbowR=(1, 0.2, -0.3)), G.OPEN,
               # (the hands are drawn half as big again as his head: thrust at us)
               P(scale={'hand.L': 1.5, 'hand.R': 1.7}))
    k = lambda n: n / 34  # noqa: E731
    add('land', 'aSEQ12_NINJA', 4.9, spline((0, DIVE), (k(8.4), DIVE), (k(9.2), CRUMPLE), (k(10), FLAT), (k(11), BOUNCE), (k(12.5), FLAT),
                                            (k(24.6), FLAT), (k(26), UP1), (k(27), HUNCH), (k(28), READY2), (1.0, READY2)),
        title='Lands', events=[(k(9.4), 'impact')], blend=0.05, floor=False,
        wind=lambda t: (62 * (0.8 + 0.3 * math.sin(TAU * t * 4.9 / SWELL)), -8, 8 + 8 * math.sin(TAU * t * 4.9 / SWELL + 2.2)) if t > k(26.5) else (0, 0, 0))

    # --- the fight: he comes on, fists ready (aSEQ14, aSEQ16)
    GUARD = M(P(loc=(0, 0.02, -0.12), hips=(8, 0, 12), spine=(6, 0, -4), chest=(6, 0, -8), head=(-10, 0, 0),
                ikL=(0.12, -0.24, 0, 0, 14), ikR=(0.14, 0.24, 0, 0, 30)),
              H(L=(-0.06, -0.62, -0.1), R=(0.06, -0.42, -0.3)), P(elbowL=(1, 0.3, -0.2), elbowR=(1, 0.3, -0.2)), G.FIST)
    add('guard', 'aSEQ14', 0.7, layer(lambda t: GUARD, lambda t: P(chest=(2 * math.sin(TAU * t), 0, 0), **{'hand.L': (0, 0, 4 * math.sin(TAU * t))})),
        loop=True, title='Ready to fight', wind=windy(12, 10, 18))

    # aSEQ14 and aSEQ16 (6 pictures each, a cycle): he runs at us, hunched, the fists pumping one after the
    # other in front of the chest, the shoulders rolling
    # (bent over, the shoulders up round the ears, the face lifted to look straight at us from between them)
    # (sweep 3 tried him bent much further, seen from above, to bring the face inside the scarf's ring as 1996 draws
    # it: the ring stayed a bib and the sheath lay across the picture. 1996's body is as upright as this; what
    # differs is the scarf, drawn there as a hood round the face - a matter of the model, on the list.)
    charge = run(P(hips=(8, 0, 0), chest=(16, 0, 0), head=(-20, 0, 0), clavL=(0, 0, 22), clavR=(0, 0, 22)), stride=1.05, lift=0.3, stance=0.34,
                 lean=28, twist=18, reach=reach(s), pump=1.2, arm_out=-0.06, width=0.05)

    def pump(t):
        # the fists in front of the belly, elbows out, one up and forward as the other drops back
        u = math.sin(TAU * t)
        # (the fist that comes forward comes right up to the lens: an arm's length in front of the chest)
        return M(charge(t), H(L=(-0.14, -0.58 - 0.34 * u, 0.1 + 0.14 * u), R=(-0.14, -0.58 + 0.34 * u, 0.1 - 0.14 * u)),
                 P(elbowL=(1, 0.1, 0.1), elbowR=(1, 0.1, 0.1)), G.FIST)
    add('charge', 'aSEQ14', 0.63, pump, loop=True, title='Runs at him', wind=windy(6, 26, 14))

    # --- the sword drawn and held level over his head, the open hand thrown out at us (gSEQ18_ATTACK)
    # gSEQ18_ATTACK is one picture, seen from above and in front: he leaps at us bent far forward, the face
    # turned up; the right fist over his right shoulder holds the sword level above his head, the blade
    # pointing across to his left; the left hand thrown out at us, open, the fingers spread wide
    # (sweep 3, fitted by numbers with roto.py --pose at 112.6 s: the trunk turned so the sword arm comes across,
    # the fist with the hilt above and in front of his head, the blade level and towards us to his left - short
    # in the picture -, the open hand up beside it nearer the lens. Before, the fist was out of the picture at the
    # left, the blade a bar across the whole of it and the open hand below its edge.)
    HOLD = M(P(loc=(0, -0.1, -0.2), hips=(16, 0, 0), spine=(8, 0, 8), chest=(6, 0, 16), head=(-30, 0, -10),
               ikL=(0.2, -0.5, 0.25, 30, 10), ikR=(0.14, 0.5, 0.1, 40, 20)),
             H(L=(0.05, -0.6, 1.0), R=(-0.45, -0.25, 1.0)), P(elbowL=(1, -0.2, -0.4), elbowR=(1, -0.5, 0.6)),
             G.fingers('L', (0, 4, 2), (-16, 0, 0), 1.0), G.fingers('R', (58, 72, 42), (26, 30, 34)), BL((1, 0.15, 0.0), (0, -0.3, 1)))
    add('draw', 'gSEQ18_ATTACK', 1.1, layer(lambda t: HOLD, lambda t: P(chest=(1.5 * math.sin(TAU * t * 2), 0, 0))),
        title='Leaps with the sword', sword='hand', blend=0.05, floor=False, wind=windy(-20, 22, 10))

    # --- the slash (aSEQ19: only its white arc is drawn)
    WIND = M(GUARD, P(hips=(4, 0, 28), chest=(-6, 0, 30), head=(-6, 0, -24)), H(L=(0.1, -0.4, -0.5), R=(-0.3, -0.1, 0.62)),
             G.GRIP, BL((0.5, 0.2, 0.85), (0, -1, 0)))
    CUT = M(P(loc=(0, -0.1, -0.3), hips=(22, 0, 10), spine=(12, 0, 8), chest=(10, 0, 12), head=(-26, 0, -14),
              ikL=(0.12, -0.42, 0, 0, 10), ikR=(0.16, 0.36, 0, 10, 30)),
            H(L=(0.5, 0.1, -0.7), R=(-0.32, -0.62, -0.42)), P(elbowR=(1, 0, -0.5)), G.GRIP, BL((-0.5, -0.45, -0.75), (-0.3, 0.6, 0)))
    add('slash', 'aSEQ19', 0.9, spline((0, HOLD), (0.25, WIND), (0.45, CUT), (0.7, M(CUT, P(loc=(0, -0.14, -0.34)))), (1.0, CUT)),
        title='Slashes', events=[(0.36, 'slash')], sword='hand', blend=0.04)

    # --- the sword raised over the beaten mutant (gSEQ20_STAND)
    # gSEQ20_STAND, seen from behind him: the cut is done; he stands tall, leaning away to his left, the right
    # arm up over his head, the sword in it pointing down and forward at the mutant; the left arm thrown out
    # low to his left, the hand open; scarf and sash flying to his left
    RAISE = M(TALL, P(loc=(0, 0, 0), hips=(-2, 6, 0), spine=(-2, 6, 0), chest=(-4, 8, 6), head=(6, 0, -8), ikL=(0.04, -0.02, 0, 0, 8), ikR=(0.04, 0.06, 0, 0, 12)),
              H(L=(0.86, 0.1, -0.42), R=(0.12, -0.2, 0.86)), G.OPEN, G.fingers('R', (58, 72, 42), (26, 30, 34)),
              P(elbowR=(1, 0.2, 0.3), elbowL=(1, 0.4, -0.2)), # (the blade hangs down to his right, its flat to us: it ends by the mutant's feet in the picture)
              BL((-0.52, -0.05, -0.85), (0.0, 1.0, 0.0)))
    add('raise', 'gSEQ20_STAND', 2.0, layer(lambda t: RAISE, breathe(1.2, 1)), loop=True, title='Raises the sword', sword='hand', wind=windy(30, 5, 8))
    return a
