"""The kid - chased through the streets by the mutant.

From the pictures (assets/sheets/aSEQ3_CHASE, aSEQ4_CHASE, aSEQ5_MKID): a small boy with a big
cartoon head, a wild shock of orange-yellow hair standing up and back, big blue-grey eyes and a
small snub nose; a raspberry-red sweatshirt with long sleeves, dark blue jeans, chunky brown
shoes. He runs leaning far forward with his fists pumping.

What identifies him: the yellow hair (the brightest thing in every picture he is in), the red
of the shirt, his size next to the mutant.
"""
import math

import numpy as np
from mathutils import Matrix, Vector

from core3d import figure as G
from core3d import sean_sculpt as SS
from core3d.anim import Anim, layer, spline
from core3d.dynamics import Chain
from core3d.locks import Locks, bez
from core3d.moves import M, P, arms, lie_back, reach, run
from core3d.rig import V, add_chain, humanoid
from core3d.sculpt import Cone, Ell, Field, Fn, smax, smoothstep

NAME = 'Kid'
TITLE = 'The kid'
DESCRIPTION = 'Out too late in 2035. Runs fast, but not fast enough.'
FPS = 60
EXPORT = dict(export_image_format='WEBP', export_image_quality=86, export_optimize_animation_size=True,
              export_optimize_animation_keep_anim_armature=True)
# lip: drawn faces have no lips, only the dark rim of the mouth
# The colours are 1996's own, counted on aSEQ5_MKID (the one close picture of him): hair #ffd700 / #bf8300, skin
# an orange tan #cb6b2b / #f3a757 / #7f3f0b, sweater #730037 / #470027 / #971757, jeans a grey blue #334f6b /
# #2b3f5b / #002b4b, shoes #5b1b00 / #2b0000, the whites of the eyes #f3ffcb. Written through tools/look/paint.py
# --exposure 1.1 (what to paint for a colour to show so: a texture's colour is squared twice on its way).
C = dict(skin='#ecaa74', dark='#b78841', hi='#ffd19b', red='#ecaa74', lip='#ecaa74', brow='#b78841', hair='#ffee00',
         shirt='#af0081', shirt_d='#8f0070', shirt_hi='#c75a9b', jeans='#7990a4', jeans_d='#007492', jeans_hi='#7990a4',
         shoe='#9e6000', shoe_d='#740000', shoe_hi='#aa6c10', sole='#740000', sole_d='#500000')
# A cartoon boy, as drawn: the head nearly as wide as his shoulders, big round eyes, a button nose
# (measured on aSEQ3_CHASE and aSEQ5_MKID: the head with its hair is 45 percent of his height, the legs short)
# (round 6: at 1.9 with a width of 1.24 the SKULL was 36 cm across, wider than his shoulders, a slab sitting on
# them - 'anatomically crazy'. Measured again on aSEQ5_MKID: the face is 23 pixels across, the shoulders 33, and it is
# the HAIR that is 43: a face narrower than the shoulders under a mop nearly twice its width, the chin on the collar.)
HEAD_AT = 0.55      # where the middle of the head is along the head bone: the chin comes down to the collar, not into the chest
HEAD_K = 1.65        # (2.4 was half his height and was asked down to "normal"; 1.7 read too small against aSEQ5_MKID and the chase, where head and hair are nearly two fifths of him: between the two)
FACE = G.Face(jaw=0.55, chin=0.5, brow=0.1, cheek=0.0, jowl=0.15, nose=0.45, nose_w=1.05, lips=0.3, lid=0.004, scowl=-1.2, neck=0.62, mouth_w=1.45)
# the eyes are drawn on bulges of the face, big ovals, white with a blue iris (the eyeballs of the kit are too
# small for a cartoon face)
EYE_C = (0.026, -0.081, 0.006)       # (close together, as drawn)
EYE_W, EYE_H = 0.0181, 0.0232
STILLS = [('run', 0.25, (-40, 6, 4.4, (0, 0, 0.7)))]
CHAINS = [Chain(['quiff1', 'quiff2'], 260, 10, 2.0, 0.7)]


def skeleton():
    s = humanoid(hip_h=0.47, torso=0.36, neck=0.05, head=0.23, shoulder_w=0.15, shoulder_drop=0.035, upper_arm=0.17, forearm=0.16,
                 hand=0.15, arm_down=55, foot=0.2, pelvis_w=0.07, stance=0.03, ankle_h=0.06)
    G.add_fingers(s, 0.95)       # (big cartoon hands, as drawn)
    hc = s.at('head', HEAD_AT)
    G.add_jaw(s, hc, HEAD_K)
    # the eyelids hang on a bone of their own inside the head: at its rest size they are shut over the eyes; the
    # page keeps it shrunk to nothing (render/actors.ts) until a shot shuts his eyes (the end: he is dead)
    s.add('lids', Vector(hc) + Vector((0, -0.03, 0.008)) * HEAD_K, Vector(hc) + Vector((0, -0.06, 0.008)) * HEAD_K, 'head')
    s.add('flame', Vector(hc) + Vector((0, 0.02, 0.08)) * HEAD_K, Vector(hc) + Vector((0, 0.02, 0.14)) * HEAD_K, 'head')
    k = hc + V(0, 0.05, 0.12)
    add_chain(s, 'quiff', 'head', [k, k + V(0, 0.07, 0.05), k + V(0, 0.15, 0.06)])
    return s


def build_mesh(s, ar, log=print):
    T = G.Torso(s, 0.74, 0.8)
    H = G.HeadSpace(s.at('head', HEAD_AT), HEAD_K, 1.1, 1.0, -0.1)        # (a wide round head, as drawn)
    core = G.torso_field(T, 0.003, 0.3, lo=(-0.3, -0.3, T.base - 0.12), hi=(0.3, 0.25, T.base + 0.6))
    sh, el, wr = (np.array(s.head(b)) for b in ('upperarm.L', 'forearm.L', 'hand.L'))
    kn, an = np.array(s.head('shin.L')), np.array(s.head('foot.L'))
    wz = T.p(0, 0, 1.08)[2]
    tv = lambda Pw: T.inv(*Pw.T)

    # --- sweatshirt, long sleeves, loose over the jeans
    F = Field((-0.34, -0.2, wz - 0.06), (0.34, 0.2, T.p(0, 0, 1.62)[2]), 0.0022, reach=0.04)
    sl, x, y, z = F._box(F.lo, F.lo + F.n * F.v, 0)
    F.d = (core.on(x, y, z) - 0.012).astype(np.float32)
    G.arms(F, s, 0.82, 0.8)
    F.d -= 0.008
    F.add(T.cone((0, 0.01, 1.5), (0, 0.006, 1.55), 0.076, 0.072), 0.015)
    cx, cy, cz = T.inv(x, y, z)
    rr = np.sqrt(cx ** 2 + (cy - 0.006) ** 2)
    F.d = smax(F.d, np.where(cz > 1.46, 0.064 - rr, -1.0).astype(np.float32), 0.004)
    reach_t = np.linalg.norm(wr - sh) / np.linalg.norm(el - sh)

    def cuff(x, y, z):
        t, _, _ = G.axis_coords(sh, el, np.abs(x), y, z)
        return t - (reach_t - 0.06)
    F.d = smax(F.d, cuff(x, y, z).astype(np.float32) * 0.15, 0.004)
    F.d = smax(F.d, (wz - 0.03 - z).astype(np.float32), 0.004)

    def folds(x, y, z):
        cx, cy, cz = T.inv(x, y, z)
        a = np.arctan2(cx, -cy)
        d = 0.004 * np.exp(-((cz - 1.1) / 0.06) ** 2) * G.ridge(cz * 260 + 2.5 * np.sin(a * 2), 1.4)
        t, b, _ = G.axis_coords(sh, el, np.abs(x), y, z)
        return d + 0.004 * smoothstep(0.7, 1.0, t) * (np.abs(x) > 0.1) * G.ridge(b * 3 + t * 30, 1.5)
    F.warp(folds, F.lo, F.lo + F.n * F.v)

    def shirt_paint(Pw, n, ao, cav, Q):
        p = G.cloth(Pw, n, ao, cav, C['shirt'], C['shirt_d'], C['shirt_hi'], 0.88, 0.04, 2)
        cx, cy, cz = T.inv(*Pw.T)
        t, _, _ = G.axis_coords(sh, el, np.abs(Pw[:, 0]), Pw[:, 1], Pw[:, 2])
        p.lay(0.6 * G.line(np.hypot(cx, cy - 0.006) - 0.07, 0.003) * (cz > 1.45), C['shirt_d'])      # ribbed collar
        p.lay(0.6 * smoothstep(reach_t - 0.2, reach_t - 0.16, t) * (np.abs(Pw[:, 0]) > 0.1), C['shirt_d'])
        p.lay(0.5 * smoothstep(wz + 0.02, wz - 0.01, Pw[:, 2]), C['shirt_d'])
        return p
    shirt = G.Piece('shirt', F, shirt_paint, G.TORSO + ['forearm.L', 'forearm.R'], 4400, quads=True, blur=1, reach=0.007, uv=1.0)

    hands = G.Piece('hands', G.hand_field(s, 0.0011), lambda Pw, n, ao, cav, Q: G.hand_paint(s, Pw, n, ao, cav, C), lambda Pv, Q, sk: G.hand_weights(s, Pv),
                    2000, mirror=True, uv=0.8, reach=0.003, hide=lambda Pv, Q: (Pv - wr) @ G.frame(s, 'hand.L')[1] < -0.03)

    # --- jeans
    F = Field((-0.24, -0.2, an[2]), (0.24, 0.2, wz + 0.02), 0.0024, reach=0.04)
    sl, x, y, z = F._box(F.lo, F.lo + F.n * F.v, 0)
    F.d = np.where(z > s.params['hip_h'] - 0.04, core.on(x, y, z) - 0.008, 1.0).astype(np.float32)
    G.legs(F, s, 0.72, 0.7, 0.0)
    on = lambda b, t: tuple(np.array(s.at(b, t)))
    F.add(Ell(on('thigh.L', 0.5), (0.068, 0.068, 0.13)), 0.03, sym=True)
    F.add(Ell(on('shin.L', 0.5), (0.052, 0.054, 0.13)), 0.03, sym=True)
    G.apart(F, s, s.params['hip_h'] - 0.06)
    F.warp(G.trouser_folds(s, 0.8, 1.0, (0.55, 0.85)), (0, -0.2, an[2]), (0.24, 0.2, wz), sym=True)
    F.cut(Fn(lambda x, y, z: z - an[2] - 0.035 + 0 * x, (-0.3, -0.2, 0), (0.3, 0.2, an[2] + 0.035)), 0.008)

    def jeans_paint(Pw, n, ao, cav, Q):
        p = G.cloth(Pw, n, ao, cav, C['jeans'], C['jeans_d'], C['jeans_hi'], 0.9, 0.06, 4)
        side = n[:, 0] * np.sign(Pw[:, 0]) > 0.5
        p.lay(0.5 * G.line(Pw[:, 1] - 0.002, 0.0012) * side, C['jeans_d'])
        return p
    jeans = G.Piece('jeans', F, jeans_paint, G.LEGS, 3600, quads=True, blur=1, reach=0.008, uv=0.85,
                    hide=lambda Pv, Q: (Pv[:, 2] > wz - 0.02) & (core.sample(Pv) < 0.004))

    # --- chunky shoes (Sean's high-tops, short and wide)
    SF, so, si = G.scaled_shoe(SS, s, 0.235, 1.45, 1.15)      # (big round brown shoes)

    def shoe_paint(Pw, n, ao, cav, q):
        p = G.cloth(q, n, ao, cav, C['shoe'], C['shoe_d'], C['shoe_hi'], 0.55, 0.05, 8)
        ol = SS.shoe_outline(q[:, 0], q[:, 1], 0.118, -0.0005)
        sole = (q[:, 2] < 0.035) & ((ol > 0) | (q[:, 2] < 0.03))
        p.lay(sole, C['sole'], 0.7)
        return p
    shoes = G.Piece('shoes', SF, shoe_paint, lambda Pv, Q, sk: G.foot_weights(s, Pv), 1800, mirror=True, out=so, inv=si, uv=0.75, reach=0.006)

    # --- the big head
    def bulges(F):
        F.add(Ell(EYE_C, (EYE_W, 0.012, EYE_H)), 0.008, sym=True)

    def head_paint(Pw, n, ao, cav, Q):
        p = G.face_paint(Q, n, ao, cav, FACE, C, None, 0.0, 0.6)
        ax = np.abs(Q[:, 0])
        front = Q[:, 1] < -0.06
        e = np.hypot((ax - EYE_C[0]) / EYE_W, (Q[:, 2] - EYE_C[2]) / EYE_H)
        p.lay(smoothstep(1.1, 0.98, e) * front, '#003840')                        # the ink round the eye
        p.lay(smoothstep(0.98, 0.9, e) * front, '#f4f4dc')                        # the white
        # a small black pupil high in the white: he looks up at the mutant (aSEQ5_MKID; no coloured iris)
        ir = np.hypot(ax - EYE_C[0] + 0.004, Q[:, 2] - EYE_C[2] - 0.011)
        p.lay(smoothstep(0.0115, 0.0105, ir) * front, '#003840')
        # brows: thin dark strokes high over the eyes, lifted in the middle (afraid)
        bz = EYE_C[2] + EYE_H + 0.008 + 0.008 * smoothstep(0.045, 0.015, ax)
        p.lay(smoothstep(0.003, 0.0018, np.abs(Q[:, 2] - bz)) * (ax > 0.012) * (ax < 0.048) * front, '#b78841')
        # the nose: a round button a shade darker under the eyes, a dark stroke under it; and the cheek's line
        nz = np.hypot(Q[:, 0], (Q[:, 2] + 0.026) * 1.1)
        p.lay(0.55 * smoothstep(0.014, 0.008, nz) * front, '#b78841')
        p.lay(smoothstep(0.003, 0.0015, np.abs(nz - 0.014)) * (Q[:, 2] < -0.026) * front, '#7a5020')
        return p
    HF = G.head_sculpt(FACE, extra=bulges)
    head = G.Piece('head', HF, head_paint,
                   lambda Pv, Q, sk: G.head_weights(Q, FACE), 6800, out=H.out, inv=H.inv, sym=True, uv=2.0, reach=0.005,
                   hide=lambda Pv, Q: (Q[:, 2] < -0.19) | ((np.abs(Q[:, 0]) < 0.03 * FACE.mouth_w) & (Q[:, 1] > -0.079) & (Q[:, 1] < -0.008) & (np.abs(Q[:, 2] - G.MOUTH_Z) < 0.02)))

    # --- the hair, as aSEQ5_MKID draws it (the one close picture): a thick smooth MOP of plain bright yellow, a
    # bowl over the whole top of the head and bigger than it - down over the forehead in a fringe that sweeps
    # across to his left, down to the ears at the sides, to the nape behind, its lower rim round and heavy - and
    # just a few short tufts sticking up from the crown. No spikes, no flame.
    Sc = Field((-0.22, -0.22, -0.12), (0.22, 0.26, 0.3), 0.0028, reach=0.02)
    sl, x, y, z = Sc._box(Sc.lo, Sc.lo + Sc.n * Sc.v, 0)
    mop = Ell((0, 0.014, 0.064), (0.146, 0.148, 0.122)).sd(x, y, z)       # (at 0.168 across it was a sombrero)       # (nearly twice the face's width, as drawn)
    # the rim: over the brows in front (lower on his left: the sweep), at the top of the ears, low on the nape
    # (the fringe hangs to the brows in points)
    rim = np.interp(y, [-0.12, -0.07, -0.02, 0.03, 0.09, 0.14], [0.04, 0.038, 0.028, 0.022, -0.035, -0.06]) \
        - 0.16 * x * smoothstep(-0.02, -0.07, y) + 0.007 * np.sin(np.arctan2(x, -y) * 13)      # a ragged edge
    d = smax(mop, rim - z, 0.014)
    # (never into the face: in front it stays outside the skull's own surface)
    d = smax(d, 0.004 - HF.on(x, y, z), 0.006)
    Sc.d = d.astype(np.float32)
    # (the chase pictures, aSEQ3/4_CHASE, draw him in profile with the hair standing in points up and back off the
    # crown: the tufts are long enough to read so from the side, and lean back)
    # (the mop of aSEQ5_MKID is smooth: only a few short locks stand off its crown, leaning back; where he runs
    # the flame is over it)
    for a_, b_, r_ in (((0.0, 0.0, 0.15), (0.0, 0.03, 0.178), 0.02), ((0.04, 0.02, 0.143), (0.058, 0.055, 0.166), 0.018),
                       ((-0.04, 0.02, 0.143), (-0.06, 0.06, 0.163), 0.018), ((0.0, 0.07, 0.135), (0.0, 0.12, 0.15), 0.02)):
        Sc.add(Cone(tuple(np.add(a_, (0, 0, 0.024))), tuple(np.add(b_, (0, 0, 0.024))), r_, 0.003), 0.012)

    def scalp_paint(Pw, n, ao, cav, Q):
        # plain yellow; the darker gold only under the rim and down the back, as the picture shades it
        p = G.Paint(len(Q), C['hair'], 0.6)
        p.lay(0.85 * smoothstep(-0.25, -0.7, n[:, 2]), '#e3ba00')
        p.lay(0.5 * smoothstep(0.05, 0.11, Q[:, 1]) * smoothstep(0.06, -0.02, Q[:, 2]), '#e3ba00')
        # a few strands combed from the crown
        p.lay(0.3 * G.ridge(np.arctan2(Q[:, 0], -Q[:, 1] + 0.02) * 9, 3.0) * smoothstep(0.14, 0.08, Q[:, 2]), '#e3ba00')
        return p
    scalp = G.Piece('scalp', Sc, scalp_paint, 'head', 3600, out=H.out, inv=H.inv, uv=0.7, reach=0.004)

    # the open mouth as drawn in aSEQ5_MKID: a big dark hole, nearly black-blue inside, a dark red tongue low in
    # it, the upper teeth only a sliver under the lip
    em = G.material('kid_eyes', image=G.eye_texture('kid_eyes', '#3a5a7a', '#8ab0d0', '#f4f0ec', '#f0ece0', pupil=0.2, size=0.36,
                                                    mouth=('#04070e', '#141a2a'), tongue=('#3a0610', '#8a1a28')), rough=0.15)
    parts = [o for o in G.eyes_and_mouth(NAME, H, FACE, em, teeth='upper', tongue=True) if 'eye' not in o.name]
    parts += eyelids(H)
    parts += flame(H)
    proxy = G.proxy_field(s, T, H, 0.8, 0.8, 0.72, 0.7)
    return G.build(NAME, ar, [head, scalp, shirt, hands, jeans, shoes], proxy, parts, log=log)


def flame(H):
    """His hair as the chase draws it (aSEQ3_CHASE, aSEQ4_CHASE - not the mop of aSEQ5): orange, #ff9f00, flying
    back off his head in a flame of big pointed locks, one lock forward over the brow. A cap over the mop and
    the locks on it, on the bone `flame`: the clips of the chase let it out, in the others it is shrunk to
    nothing inside the mop."""
    import bmesh
    import bpy
    from core3d import sculpt as K
    bm = bmesh.new()
    vs = bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, radius=1.0)['verts']
    for v in vs:
        v.co = Vector((v.co.x * 0.152, 0.014 + v.co.y * 0.155, 0.066 + v.co.z * 0.128))
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < 0.04 - 0.62 * max(0.0, v.co.y + 0.02) - 0.1 * abs(v.co.x)], context='VERTS')
    # (a compact mass, no bigger than his face, its points all flying back and a little up; one lock over the brow)
    for a_, b_, r_ in (((0.0, -0.02, 0.135), (0.0, 0.06, 0.212), 0.05), ((0.03, 0.04, 0.125), (0.045, 0.165, 0.195), 0.055),
                       ((-0.03, 0.06, 0.105), (-0.045, 0.195, 0.15), 0.055), ((0.0, 0.09, 0.065), (0.0, 0.22, 0.09), 0.055),
                       ((0.02, 0.1, 0.02), (0.03, 0.195, 0.0), 0.045), ((0.03, -0.1, 0.1), (0.05, -0.162, 0.132), 0.034)):
        a_, b_ = Vector(a_) * 1.08, Vector(b_) * 1.08       # (with the mop)
        d = b_ - a_
        M = Matrix.Translation((a_ + b_) / 2) @ Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
        bmesh.ops.create_cone(bm, cap_ends=False, segments=12, radius1=r_ * 1.08, radius2=0.002, depth=d.length, matrix=M)
    for v in bm.verts:
        v.co = Vector(H.out(np.array([v.co]))[0])
    me = bpy.data.meshes.new(f'{NAME}_flame')
    bm.to_mesh(me)
    bm.free()
    me.materials.append(G.material('kid_flame', color='#ffbe00', rough=0.8))
    ob = bpy.data.objects.new(f'{NAME}_flame', me)
    bpy.context.scene.collection.objects.link(ob)
    K.shade(ob)
    K.set_weights(ob, {'flame': np.ones(len(me.vertices))})
    return [ob]


def eyelids(H):
    """Shut eyes: a lid of skin over each painted eye and the dark line of the lashes across it, on the bone
    `lids`."""
    import bmesh
    import bpy
    from core3d import sculpt as K
    out = []
    # (the lid in the face's own tone as the page shows it: in the skin's paint colour it stood out white, and
    # from a few metres off read as an open eye)
    for name, colour, rad, dz in (('lid', '#ecaa74', (EYE_W * 1.16, 0.026, EYE_H * 1.16), 0.0),
                                  ('lash', '#3a1c08', (EYE_W * 1.0, 0.029, 0.0024), -0.009)):
        bm = bmesh.new()
        for sx in (-1, 1):
            vs = bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=1.0)['verts']
            for v in vs:
                v.co = Vector((sx * EYE_C[0] + v.co.x * rad[0], EYE_C[1] + 0.004 + v.co.y * rad[1], EYE_C[2] + dz + v.co.z * rad[2]))
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y > EYE_C[1] + 0.004], context='VERTS')
        for v in bm.verts:
            v.co = Vector(H.out(np.array([v.co]))[0])
        me = bpy.data.meshes.new(f'{NAME}_{name}')
        bm.to_mesh(me)
        bm.free()
        me.materials.append(G.material(f'kid_{name}', color=colour, rough=0.8))
        ob = bpy.data.objects.new(f'{NAME}_{name}', me)
        bpy.context.scene.collection.objects.link(ob)
        K.shade(ob)
        K.set_weights(ob, {'lids': np.ones(len(me.vertices))})
        out.append(ob)
    return out


def anims(s):
    H = lambda L=None, R=None: arms(s, L=L, R=R)
    TAU = 2 * math.pi
    a = []

    def add(name, src, dur, fn, loop=False, title='', events=(), wind=(0, 0, 0), blend=None, floor=True):
        base = fn if callable(fn) else (lambda t: fn)
        # his eyes are open in every clip but the last: the eyelids' bone is shrunk to nothing inside the head
        # (keyed in every clip, shut ones too: a bone not keyed keeps what the clip before left on it)
        lids = 1.0 if name == 'lie' else 0.001
        # (and his hair flies in a flame where he runs: the chase draws it so, the close picture a mop)
        fl = 1.0 if name in ('run', 'hop', 'afraid') else 0.001
        base = layer(base, lambda t: P(scale={'lids': lids, 'flame': fl}))
        a.append(Anim(name, f'kid/{src}', dur, base, loop, title, list(events), wind, blend, floor))

    # running for his life, leaning far forward, fists pumping (aSEQ3_CHASE, aSEQ4_CHASE)
    sprint = run(P(chest=(8, 0, 0), head=(-12, 0, 0)), stride=0.78, lift=0.26, stance=0.3, bounce=0.045, drop=0.07, lean=24, twist=16,
                 reach=reach(s), pump=1.1, arm_out=0.1, width=0.02, toe_off=55, heel=-14)
    add('run', 'aSEQ3_CHASE', 0.42, lambda t: M(sprint(t), G.FIST), loop=True, title='Runs', wind=(0, 6, 0))

    # aSEQ3_CHASE pictures 24-29 and again 32-35: he does not only run, he LEAPS - up over the edge of the hill
    # and on in bounds, 0.8 m off the ground: the trunk upright and forward, both fists up in front of his chest,
    # the knees drawn up under him (one ahead, one trailing), the mouth open
    HOP = M(P(loc=(0, 0, 0), hips=(14, 0, 0), spine=(8, 0, 0), chest=(8, 0, 0), head=(-16, 0, 0),
              ikL=(0.04, -0.24, 0.3, 10, 0), ikR=(0.04, 0.2, 0.36, 60, 0)),
            H(L=(0.2, -0.6, -0.22), R=(0.2, -0.55, -0.34)), G.FIST, P(jaw=(20, 0, 0)))
    HOP2 = M(HOP, P(ikL=(0.04, -0.14, 0.36, 20, 0), ikR=(0.04, 0.26, 0.3, 70, 0), chest=(12, 0, 0)), H(L=(0.2, -0.56, -0.3), R=(0.2, -0.6, -0.24)))
    add('hop', 'aSEQ3_CHASE', 0.6, spline((0, HOP), (0.5, HOP2), (1.0, HOP), loop=True), loop=True, title='Leaps', wind=(0, 6, 0), floor=False, blend=0.07)

    # cornered (aSEQ5_MKID, 6 pictures in a loop): his back flat to the fence, up on his toes, the arms spread
    # out against the planks, the head tipped back to look up at the mutant, screaming; squirming
    # (over the pictures with tools/blender/roto.py: he leans back on the planks, his feet out in front of him,
    # knees bent; the arms out level, the right hand open towards the mutant)
    # (aSEQ5_MKID: he stands backed against the planks, leaning back, the feet apart and a little in front of
    # him, the knees giving; the arms flung wide and a little up, the mouth a great black hole, the eyes rolled
    # up at the mutant, the head tipped back)
    CORNER = M(P(loc=(0, 0.1, -0.09), hips=(-16, 0, 0), spine=(-2, 0, 0), chest=(2, 0, 0), head=(-12, 0, 12),
                 ikL=(0.1, -0.2, 0, 0, 12), ikR=(0.12, -0.24, 0, 0, 16)),
               H(L=(0.9, 0.1, 0.12), R=(0.88, -0.18, 0.16)), G.OPEN, P(jaw=(38, 0, 0)))
    SQUIRM = M(CORNER, P(head=(-8, 0, 4), hips=(-18, 0, 5), ikL=(0.1, -0.22, 0.03, 0, 12)), H(L=(0.92, 0.06, 0.02), R=(0.88, -0.28, -0.08)))
    add('cornered', 'aSEQ5_MKID', 0.6, spline((0, CORNER), (0.5, SQUIRM), (1.0, CORNER), loop=True), loop=True, title='Cornered at the fence',
        events=[(0.2, 'scream')])
    # cowering on the ground at the mutant's feet (aSEQ6_LEGS, aSEQ8): down on his heels, the arms over his head
    COWER = M(P(loc=(0, 0.05, -0.38), hips=(36, 0, 0), spine=(18, 0, 0), chest=(10, 0, 0), head=(-34, 0, 0),
                ikL=(0.14, -0.02, 0, 0, 14), ikR=(0.12, 0.04, 0, 0, 16)),
              H(L=(0.12, -0.3, 0.42), R=(0.1, -0.32, 0.36)), G.OPEN, P(jaw=(18, 0, 0)))
    add('cower', 'aSEQ6_LEGS', 0.8, layer(lambda t: COWER, lambda t: P(chest=(0, 0, 3 * math.sin(TAU * t * 2)), head=(0, 0, -4 * math.sin(TAU * t * 2)))),
        loop=True, title='Cowers')

    # lying where he fell (gSEQ22_BACK)
    # gSEQ22_LAYER1: flat on his back, the feet towards us (we see the soles), the legs a little apart, both arms
    # thrown out to the sides with the hands open, palms up, the head back. He is dead: nothing moves.
    # (at eight times its size: the soles of both shoes to us, the feet fallen apart, the knees a little up; the
    # arms thrown up beside his head, elbows bent, the hands lying open by his ears, palms up; the head rolled to
    # his left, flat on the ground)
    # gSEQ22_LAYER1 at six times its size: FLAT on his back, feet to us (the soles of both shoes), the legs
    # apart and straight, the head back on the ground at the far end, rolled to his left; his right arm bent up
    # with the hand beside his head, the left arm thrown straight out to the side, hand open on the ground.
    # (Propped up with his knees and hands raised he sat there like a doll.)
    LIE = M(lie_back(s, hands=((0.95, 0.16, -0.05), (0.55, 0.16, 0.7)), head=(8, 0, 24), knees=0.05, spread=0.13), G.OPEN)
    add('lie', 'gSEQ22_BACK', 2.0, lambda t: LIE, loop=True, title='Lies dead')

    # standing, afraid (the chase begins)
    AFRAID = M(P(loc=(0, 0.02, -0.03), hips=(-4, 0, 0), chest=(-8, 0, 0), head=(-10, 0, 0), ikL=(0.03, -0.04, 0, 0, 10), ikR=(0.03, 0.06, 0, 0, 14)),
               H(L=(-0.1, -0.6, 0.1), R=(-0.12, -0.6, 0.06)), G.FIST)
    add('afraid', 'aSEQ3_CHASE', 0.5, layer(lambda t: AFRAID, lambda t: P(chest=(0, 0, 2 * math.sin(TAU * t * 2)), head=(0, 0, -3 * math.sin(TAU * t * 2)))),
        loop=True, title='Afraid')
    return a
