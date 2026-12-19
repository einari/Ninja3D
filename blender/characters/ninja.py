"""The ninja - hero of Ninja 2.

From the pictures (assets/sheets/aSEQ1_NINJA, aSEQ9_NINJA, aSEQ12_NINJA, aSEQ22_NINJA, gSEQ20_STAND):
a superhero build, enormous shoulders and chest over a narrow waist and long thin legs, in a
skin-tight navy suit. A red hood frames a face hidden behind a dark mask, with two red eyes;
two long red tails fly from the back of the hood. A red sash with a knot and two tails at the
waist. Forearms and hands wrapped in dusky salmon bandages. A long black sword on the back, hilt
over the right shoulder, the sheath down to the left hip. Feet in navy tabi.

What identifies him at 80 pixels: the wedge of shoulders on stilts of legs, the red of hood,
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
from core3d.moves import M, P, arms, breathe, gait, lie_front, reach
from core3d.rig import V, add_chain, humanoid
from core3d.sculpt import Cone, Ell, Field, Fn, smax, smoothstep
from core3d.shapes import bm_tube

NAME = 'Ninja'
TITLE = 'The ninja'
DESCRIPTION = 'Masked, red-hooded and very quiet. He walks out of the fog when somebody needs help.'
FPS = 60
EXPORT = dict(export_image_format='WEBP', export_image_quality=86, export_optimize_animation_size=True,
              export_optimize_animation_keep_anim_armature=True)
# Albedo: the pictures are lit by night, so their navy is near black (#000737 .. #001747); the suit is
# painted the navy a lamp would show, and the scenes' light brings it back down.
C = dict(suit='#563e86', suit_d='#24143e', suit_hi='#8068b8', mask='#5e4488', mask_d='#24143e', mask_hi='#8a70bc',
         red='#b0161c', red_d='#3a0206', red_hi='#ff5a40', wrap='#b47a60', wrap_d='#4a2418', wrap_hi='#e8b090',
         lacquer='#0c0c14', steel='#b8c4d4', hilt='#5a0a0e', gold='#c89a3a',
         skin='#b47a60', dark='#4a2418', hi='#e8b090', lip='#2a1c44', brow='#2a1c44', hair='#2a1c44')
HEAD_K = 0.96
FACE = G.Face(jaw=1.12, chin=1.05, brow=1.25, cheek=0.9, nose=0.8, nose_w=0.9, lips=0.6, scowl=1.2, neck=1.45, brows=False)
STILLS = [('stand', 0.0, (-30, 6, 7.0, (0, 0, 1.1))), ('raise', 0.6, (-40, 4, 7.6, (0, 0, 1.2)))]
CHAINS = [Chain(['tail1.L', 'tail2.L', 'tail3.L'], (90, 50, 30), 6, 6.0, 1.3, collide=False, skull=False),
          Chain(['tail1.R', 'tail2.R', 'tail3.R'], (90, 50, 30), 6, 6.0, 1.3, collide=False, skull=False),
          Chain(['sash1', 'sash2'], (110, 60), 7, 6.0, 1.1, collide=False)]
SWORD_BLADE = 0.74     # tsuba to tip
SWORD_GRIP = 0.27


def skeleton():
    s = humanoid(hip_h=1.06, torso=0.70, neck=0.075, head=0.235, shoulder_w=0.345, shoulder_drop=0.06, upper_arm=0.36, forearm=0.34,
                 hand=0.27, arm_down=52, foot=0.29, pelvis_w=0.11, stance=0.06, hunch=4, head_hunch=-2, ankle_h=0.085)
    G.add_fingers(s, 1.35)
    hc = s.at('head', 0.4)
    G.add_jaw(s, hc, HEAD_K)
    G.prop_hand(s, length=0.14)
    k = hc + V(0.02, 0.105, 0.0)                 # the hood's knot, behind the head
    add_chain(s, 'tail.L', 'head', [k, k + V(0.05, 0.14, -0.08), k + V(0.09, 0.3, -0.18), k + V(0.12, 0.46, -0.3)], mirror=True)
    h = s.head('hips') + V(0.1, -0.12, 0.02)      # the sash's knot, front left
    add_chain(s, 'sash', 'hips', [h, h + V(0.04, -0.02, -0.18), h + V(0.07, -0.02, -0.4)])
    return s


def attach(ob, ar):
    ob.parent = ar
    ob.matrix_parent_inverse.identity()
    ob.modifiers.new('Armature', 'ARMATURE').object = ar
    return ob


def build_mesh(s, ar, log=print):
    T = G.Torso(s, 1.62, 1.3)
    H = G.HeadSpace(s.at('head', 0.4), HEAD_K, 1.0, 1.0, 0.04)
    core = G.torso_field(T, 0.0042, 1.5, chest=1.12, lo=(-0.5, -0.6, T.base - 0.2), hi=(0.5, 0.4, T.base + 1.0))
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
    B = G.bare_body(s, T, core, 1.62, 1.68, 0.0042)
    body = G.Piece('body', B, body_paint, G.BODY_BONES, 8400, blur=1, reach=0.01, uv=1.15,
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
    Hd = Field((-0.15, -0.16, -0.26), (0.15, 0.2, 0.16), 0.0022, reach=0.03)
    sl, x, y, z = Hd._box(Hd.lo, Hd.lo + Hd.n * Hd.v, 0)
    skull = np.minimum(Ell((0, 0.02, 0.036), (0.0815, 0.1025, 0.0925)).sd(x, y, z), HF.on(x, y, z))
    neck = Cone((0, 0.025, -0.06), (0, 0.04, -0.27), 0.074, 0.1).sd(x, y, z)
    shell = smax(np.minimum(skull, neck) - 0.02, -(np.minimum(skull, neck) - 0.006), 0.004)
    opening = np.sqrt((x / 0.072) ** 2 + ((z + 0.03) / 0.092) ** 2) - 1.0          # a wide oval round the face, as drawn
    shell = smax(shell, np.where(y < -0.03, -opening * 0.05, -1.0), 0.004)
    Hd.d = shell.astype(np.float32)
    a = np.arctan2(x, -(y - 0.02))
    Hd.d -= (0.003 * G.ridge(z * 120 + 2.0 * np.sin(a * 3), 1.6) * smoothstep(-0.05, -0.2, z)).astype(np.float32)   # folds round the neck
    Hd.d -= (0.0025 * G.ridge(a * 5 + z * 30, 1.8) * smoothstep(0.02, 0.12, y)).astype(np.float32)
    Hd.add(Ell((0.012, 0.118, 0.0), (0.032, 0.026, 0.03)), 0.008)                    # the knot

    def hood_paint(Pw, n, ao, cav, Q):
        p = G.cloth(Q, n, ao, cav, C['red'], C['red_d'], C['red_hi'], 0.8, 0.12, 7)
        op = np.sqrt((Q[:, 0] / 0.072) ** 2 + ((Q[:, 2] + 0.03) / 0.092) ** 2)
        p.lay(0.6 * smoothstep(1.25, 1.02, op) * (Q[:, 1] < -0.02), C['red_d'])      # the edge rolls in
        return p
    hood = G.Piece('hood', Hd, hood_paint, lambda Pv, Q, k: {'head': np.clip((Q[:, 2] + 0.2) / 0.08, 0, 1),
                                                                 'neck': 1 - np.clip((Q[:, 2] + 0.2) / 0.08, 0, 1)},
                   4200, out=H.out, inv=H.inv, uv=1.1, reach=0.005)

    # --- sash: a broad red band round the waist, knotted at the front left
    zc = float(T.p(0, 0, 1.0)[2])
    Sa = Field((-0.4, -0.36, zc - 0.12), (0.4, 0.36, zc + 0.12), 0.0028, reach=0.03)
    sl, x, y, z = Sa._box(Sa.lo, Sa.lo + Sa.n * Sa.v, 0)
    c = core.on(x, y, z)
    band = np.maximum(np.abs(c - 0.014) - 0.009, np.abs(z - zc - 0.004 * np.sin(np.arctan2(x, y) * 3)) - 0.05)
    Sa.d = band.astype(np.float32)
    kp = np.array(s.head('sash1'))
    Sa.add(Ell(tuple(kp + (0, 0.012, 0)), (0.05, 0.034, 0.042)), 0.012)
    Sa.d -= (0.004 * G.ridge(z * 140 + 3 * np.sin(np.arctan2(x, y) * 4), 1.5)).astype(np.float32)

    def sash_paint(Pw, n, ao, cav, Q):
        p = G.cloth(Pw, n, ao, cav, C['red'], C['red_d'], C['red_hi'], 0.85, 0.12, 8)
        return p
    sash = G.Piece('sash', Sa, sash_paint, ['hips', 'spine'], 2400, reach=0.006, uv=0.8)

    # --- tails of hood and sash: ribbons on the chains
    rm = G.material('ninja_tails', color=C['red'], rough=0.8, double=True)
    L = Locks()
    for sd, sg in (('L', 1), ('R', -1)):
        bones = [f'tail{i}.{sd}' for i in (1, 2, 3)]
        p0, p1, p2, p3 = s.head(bones[0]), s.head(bones[1]), s.head(bones[2]), s.tail(bones[2])

        def w(t, b=bones):
            u = t * 3
            i = min(2, int(u))
            f = u - i
            out = {b[i]: 1 - f * (i < 2)}
            if i < 2:
                out[b[i + 1]] = f
            return out
        L.lock(bez(p0, p1 + V(0, 0, 0.02), p2, p3, 14), 0.034, 0.003, V(sg * 0.3, 0.2, 1), w,
               profile=lambda t: 0.6 + 0.5 * t if t < 0.85 else 1.02 * (1 - (t - 0.85) * 4.5), seed=sg + 3)
    ks = s.head('sash1')
    L.lock(bez(ks, ks + V(0.01, -0.03, -0.12), s.head('sash2') + V(0, -0.02, 0), s.tail('sash2'), 10), 0.045, 0.003, V(0, -1, 0.1),
           lambda t: {'sash1': 1 - t, 'sash2': t}, profile=lambda t: 0.7 + 0.4 * t if t < 0.9 else 1.1 * (1 - (t - 0.9) * 8), seed=7)
    L.lock(bez(ks + V(0.02, 0, 0), ks + V(0.05, -0.04, -0.1), s.head('sash2') + V(0.06, -0.03, 0.04), s.tail('sash2') + V(0.07, 0, 0.12), 10),
           0.04, 0.003, V(0, -1, 0.1), lambda t: {'sash1': 1 - t, 'sash2': t}, profile=lambda t: 0.7 + 0.4 * t if t < 0.9 else 1.1 * (1 - (t - 0.9) * 8), seed=8)
    tails = L.object('Ninja_tails', rm)

    # --- eyes: two red glints in the dark of the mask
    em = G.material('ninja_eyes', image=G.eye_texture('ninja_eyes', '#ff2010', '#ffa060', '#200404', '#200404', glow=True), rough=0.3, glow=3.0)
    eyes = G.eyes_and_mouth(NAME, H, FACE, em, teeth=False)
    # the mask covers the eyes; in 1996 they glow through it, red: bring them out through the cloth
    for o in eyes:
        if 'eye' in o.name.lower():
            cx = sum(v.co.x for v in o.data.vertices) / len(o.data.vertices)
            cz = sum(v.co.z for v in o.data.vertices) / len(o.data.vertices)
            for v in o.data.vertices:
                v.co.y -= 0.02
                v.co.x = cx + (v.co.x - cx) * 1.5          # slanted slits, wider than tall, as drawn
                v.co.z = cz + (v.co.z - cz) * 0.8 + (v.co.x - cx) * (0.35 if cx > 0 else -0.35)
            o.data.update()
    parts = [tails] + eyes
    proxy = G.proxy_field(s, T, H, 1.6, 1.6, 1.15, 1.1)
    obs, sculpt = G.build(NAME, ar, [head, hood, body, legs, hands, feet, sash], proxy, parts, log=log)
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
             [0.0155 + 0.0012 * math.sin(i * 2.4) for i in range(n)], segs=10, ellipse=(1.0, 0.8))
        tube(bm, 3, [pt(-SWORD_GRIP - 0.012), pt(-SWORD_GRIP + 0.004)], [0.017, 0.017], segs=10, ellipse=(1.0, 0.8))
        tube(bm, 3, [pt(-0.014), pt(-0.002)], [0.044, 0.044], segs=16, ellipse=(1.0, 0.8))      # tsuba
    if sheath:
        n = 14
        pts = [pt(0.002 + (SWORD_BLADE + 0.03) * i / (n - 1), 0.03 * ((i / (n - 1)) ** 2)) for i in range(n)]
        tube(bm, 0, pts, [0.021] * (n - 1) + [0.016], segs=12, ellipse=(0.62, 1.0))
    if blade:
        n = 18
        pts = [pt(SWORD_BLADE * i / (n - 1), 0.026 * ((i / (n - 1)) ** 2)) for i in range(n)]
        tube(bm, 2, pts, [0.0145 * (1 - 0.25 * i / (n - 1)) for i in range(n - 1)] + [0.002], segs=8, ellipse=(0.18, 1.0))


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
    tsuba = a + d * (SWORD_GRIP + 0.02)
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
        a.append(Anim(name, f'ninja/{src}', dur, base, loop, title, list(events), wind, blend, floor, {'sword': sword}))

    def windy(k=1.0, up=0.0):
        """The wind of the intro: from his left front, gusting."""
        return lambda t: (k * (-5 - 2.5 * math.sin(TAU * t * 2)), k * (6 + 3 * math.sin(TAU * t + 1)), up + 1.5 * k * math.sin(TAU * t * 3))

    # --- standing on the rock above the city (aSEQ1_NINJA, 15 pictures in a loop)
    TALL = P(loc=(0, 0.0, -0.01), hips=(0, 0, 4), spine=(-2, 0, 0), chest=(-4, 0, -2), head=(-4, 0, -6),
             ikL=(0.06, -0.06, 0, 0, 12), ikR=(0.08, 0.1, 0, 0, 22))
    STAND = M(TALL, H(L=(0.2, -0.02, -0.92), R=(0.22, 0.02, -0.9)), P(elbowL=(1, 0.5, 0), elbowR=(1, 0.5, 0)), G.FIST)
    add('stand', 'aSEQ1_NINJA', 3.6, layer(lambda t: STAND, breathe(0.8, 2)), loop=True, title='Stands above the city', wind=windy(1.3))

    # --- arms crossed on the tower (aSEQ7_BODY / aSEQ7_HEAD)
    CROSS = M(TALL, P(chest=(-6, 0, 0), head=(4, 0, 0)), H(L=(-0.72, -0.36, -0.1), R=(-0.64, -0.28, -0.22)),
              P(elbowL=(1.2, -0.3, -0.4), elbowR=(1.2, -0.3, -0.6)), G.FIST)
    add('cross', 'aSEQ7_BODY', 2.4, layer(lambda t: CROSS, breathe(1.0, 1)), loop=True, title='Arms crossed', wind=windy(1.0))

    # --- walking (aSEQ6_LEGS walks in, aSEQ22_NINJA walks away into the fog)
    walk = gait(P(chest=(-4, 0, 0), head=(-2, 0, 0)), stride=0.92, lift=0.16, stance=0.58, bounce=0.03, drop=0.05, lean=4, twist=7,
                reach=reach(s), arm_swing=0.22, fore=0.5, arm_lift=0.06, arm_out=0.12, width=0.02, sway=0.02, toe_off=30, heel=-14)
    add('walk', 'aSEQ22_NINJA', 1.3, lambda t: M(walk(t), G.FIST), loop=True, title='Walks', wind=(0, 3, 0.5))

    # --- crouch and leap off the roof (aSEQ9_NINJA: 4 pictures twice, then 14)
    CROUCH = M(P(loc=(0, 0.04, -0.42), hips=(34, 0, 0), spine=(14, 0, 0), chest=(10, 0, 0), head=(-38, 0, 0),
                 ikL=(0.16, -0.1, 0, 0, 16), ikR=(0.16, 0.18, 0, 14, 20)),
               H(L=(0.36, -0.5, -0.5), R=(0.4, -0.3, -0.6)), G.CLAW)
    DEEP = M(CROUCH, P(loc=(0, 0.06, -0.5), hips=(42, 0, 0)), H(L=(0.4, -0.2, -0.7), R=(0.42, -0.1, -0.72)))
    # 1996: four pictures twice (he stands, ready, the wind in his tails), then fourteen: down into a deep
    # crouch (4-9), up like a shot, straight as a spear, arms at his sides (10), gone out of the top (11-17)
    READY = M(STAND, P(loc=(0, 0.0, -0.06), hips=(8, 0, 0), chest=(4, 0, 0), head=(-6, 0, 0), ikL=(0.0, -0.04, 0, 0, 6), ikR=(0.0, 0.08, 0, 0, 8)))
    add('crouch', 'aSEQ9_NINJA', 0.7, spline((0, READY), (0.5, M(READY, P(loc=(0, 0.0, -0.08)))), (1.0, READY), loop=True), loop=True,
        title='Ready to jump', wind=windy(0.6))
    LOW = M(DEEP, H(L=(0.3, 0.2, -0.75), R=(0.32, 0.25, -0.72)), G.FIST)
    SHOT = M(P(loc=(0, 0.0, 1.1), hips=(-4, 0, 0), spine=(-2, 0, 0), chest=(-2, 0, 0), head=(-6, 0, 0),
               ikL=(0.0, 0.02, 0.0, 50, 0), ikR=(0.0, 0.0, 0.02, 50, 0)),
             H(L=(0.12, 0.08, -0.95), R=(0.14, 0.1, -0.94)), G.FIST)
    GONE = M(SHOT, P(loc=(0, 0.0, 7.0)))
    add('leap', 'aSEQ9_NINJA', 0.98, spline((0, READY), (0.14, LOW), (0.38, M(LOW, P(loc=(0, 0.06, -0.56)))), (0.45, M(SHOT, P(loc=(0, 0, 0.3)))),
                                            (0.53, M(SHOT, P(loc=(0, 0, 2.6)))), (0.6, GONE, 'stop'), (1.0, GONE)),
        title='Leaps', events=[(0.44, 'jump')], wind=(0, 0, -6), floor=False, blend=0.05)

    # --- falling through the clouds, arms spread (aSEQ11_NINJA, 30 pictures)
    SPREAD = M(P(loc=(0, 0, 0), hips=(-10, 0, 0), spine=(-8, 0, 0), chest=(-10, 0, 0), head=(-20, 0, 0),
                 ikL=(0.18, 0.06, 0.12, 40, 10), ikR=(0.04, -0.12, 0.3, 20, 10)),
               H(L=(0.9, -0.1, 0.2), R=(0.92, 0.0, 0.1)), G.OPEN)
    add('fall', 'aSEQ11_NINJA', 1.6, layer(lambda t: SPREAD, lambda t: P(hips=(0, 3 * math.sin(TAU * t), 0), chest=(2 * math.sin(TAU * t * 2), 0, 0),
                                                                       **{'forearm.L': (-6 * math.sin(TAU * t), 0, 0)})),
        loop=True, title='Falls', wind=(0, 0, 18), floor=False)

    # --- landing (aSEQ12_NINJA, 35 pictures): head first, flat on the ground, up into a crouch, stands and beckons
    # aSEQ12, as drawn: he comes down head first, straight as a post, legs together, fists by his ears (7-9);
    # flat on his face, elbows bent, hands up by his head (10-25); up on his hands, head down (26); standing,
    # hunched, fists low in front (27); then leaning in, both hands up and open, the left high: come on (28-34)
    # (the legs by FK: leg IK aims at the floor, and the floor is above him)
    DIVE = M(P(root=(180, 0, 0), rootloc=(0, 0, 2.02), hips=(0, 0, 4), spine=(-2, 0, 0), chest=(-4, 0, 0), head=(14, 0, 0),
               thighL=(-2, 2, 0), thighR=(-8, 2, 0), shinR=(16, 0, 0), footL=(30, 0, 0), footR=(36, 0, 0)),
             H(L=(0.24, -0.2, 0.06), R=(0.24, -0.2, 0.06)), P(elbowL=(1, 0.1, 0.4), elbowR=(1, 0.1, 0.4)), G.FIST)
    FLAT = M(lie_front(s, hands=((0.34, -0.16, 0.42), (0.34, -0.16, 0.42)), head=(-24, 0, 0), spread=0.16), G.OPEN)
    TWITCH = M(FLAT, H(L=(0.36, -0.08, 0.5), R=(0.38, -0.06, 0.48)), P(head=(-30, 0, 6)))
    UP1 = M(P(loc=(0, 0.1, -0.62), hips=(74, 0, 0), spine=(18, 0, 0), chest=(8, 0, 0), head=(-44, 0, 0),
              ikL=(0.2, 0.22, 0, 30, 16), ikR=(0.2, 0.3, 0, 40, 20)),
            H(L=(0.45, -0.55, -0.62), R=(0.45, -0.55, -0.62)), G.OPEN)
    HUNCH = M(TALL, P(loc=(0, 0, -0.14), hips=(14, 0, 0), chest=(14, 0, 0), head=(-16, 0, 0), ikL=(0.18, 0.0, 0, 0, 12), ikR=(0.18, 0.02, 0, 0, 12)),
              H(L=(-0.04, -0.5, -0.3), R=(-0.04, -0.5, -0.3)), P(elbowL=(1, 0.2, 0), elbowR=(1, 0.2, 0)), G.FIST)
    CALL = M(TALL, P(loc=(0, 0, -0.07), hips=(8, 0, 0), chest=(10, 0, 6), head=(-10, 0, 0), ikL=(0.18, 0.06, 0, 0, 12), ikR=(0.16, -0.04, 0, 0, 12)),
             H(L=(0.08, -0.55, 0.45), R=(-0.02, -0.68, 0.02)), P(elbowL=(1, 0.2, -0.2), elbowR=(1, 0.2, -0.2)), G.OPEN)
    BECKON = M(CALL, G.fingers('L', (40, 50, 30), (0, 10, 10)), G.fingers('R', (40, 50, 30), (0, 10, 10)))
    # keyed on the pictures of 1996 (picture n at n/34): 0-6 he is above the picture (only his shadow grows),
    # 7 head first at the top, 8 halfway, 9 his head and shoulders hit the ground, 10-25 flat on his face,
    # twitching, 26 up on his hands, 27 standing, 28-34 beckoning. The fall itself is the shot's.
    k = lambda n: n / 34  # noqa: E731
    add('land', 'aSEQ12_NINJA', 4.9, spline((0, DIVE), (k(7), DIVE), (k(9), M(DIVE, P(loc=(0, -0.1, 0.0)))), (k(10), FLAT, 'cut'),
                                            (k(14), TWITCH), (k(18), FLAT), (k(21), TWITCH), (k(25), FLAT), (k(26), UP1), (k(27), HUNCH),
                                            (k(28.5), BECKON), (k(30), CALL), (k(31.5), BECKON), (k(33), CALL), (1.0, BECKON)),
        title='Lands', events=[(k(9.5), 'impact')], blend=0.05, floor=False)

    # --- the fight: he comes on, fists ready (aSEQ14, aSEQ16)
    GUARD = M(P(loc=(0, 0.02, -0.12), hips=(8, 0, 12), spine=(6, 0, -4), chest=(6, 0, -8), head=(-10, 0, 0),
                ikL=(0.12, -0.24, 0, 0, 14), ikR=(0.14, 0.24, 0, 0, 30)),
              H(L=(-0.06, -0.62, -0.1), R=(0.06, -0.42, -0.3)), P(elbowL=(1, 0.3, -0.2), elbowR=(1, 0.3, -0.2)), G.FIST)
    add('guard', 'aSEQ14', 0.7, layer(lambda t: GUARD, lambda t: P(chest=(2 * math.sin(TAU * t), 0, 0), **{'hand.L': (0, 0, 4 * math.sin(TAU * t))})),
        loop=True, title='Ready to fight', wind=(0, 2, 0))

    # --- the sword drawn from the back and held before the eyes (gSEQ18_ATTACK)
    REACH = M(GUARD, P(chest=(-4, 0, 10), head=(-6, 0, -6)), H(R=(-0.1, 0.12, 0.62)), P(elbowR=(1, -0.3, 1)), G.fingers('R', (40, 50, 30), (10, 20, 20)))
    PULL = M(GUARD, P(chest=(-6, 0, -14)), H(R=(0.5, -0.3, 0.5)), P(elbowR=(1, 0, 0.6)), G.GRIP, BL((0.6, 0.3, -0.75), (0, -1, 0)))
    HOLD = M(GUARD, P(chest=(-2, 0, -6), head=(-4, 0, 4)), H(L=(-0.1, -0.62, 0.32), R=(-0.12, -0.5, 0.3)), G.GRIP,
             BL((-1, -0.1, 0.08), (0, 0, 1)))
    add('draw', 'gSEQ18_ATTACK', 1.1, spline((0, GUARD), (0.3, REACH), (0.42, REACH, 'stop'), (0.62, PULL), (0.85, HOLD), (1.0, HOLD)),
        title='Draws the sword', events=[(0.42, 'draw')], sword='draw', blend=0.05)

    # --- the slash (aSEQ19: only its white arc is drawn)
    WIND = M(GUARD, P(hips=(4, 0, 28), chest=(-6, 0, 30), head=(-6, 0, -24)), H(L=(0.1, -0.4, -0.5), R=(-0.3, -0.1, 0.62)),
             G.GRIP, BL((0.5, 0.2, 0.85), (0, -1, 0)))
    CUT = M(P(loc=(0, -0.1, -0.3), hips=(22, 0, 10), spine=(12, 0, 8), chest=(10, 0, 12), head=(-26, 0, -14),
              ikL=(0.12, -0.42, 0, 0, 10), ikR=(0.16, 0.36, 0, 10, 30)),
            H(L=(0.5, 0.1, -0.7), R=(-0.32, -0.62, -0.42)), P(elbowR=(1, 0, -0.5)), G.GRIP, BL((-0.5, -0.45, -0.75), (-0.3, 0.6, 0)))
    add('slash', 'aSEQ19', 0.9, spline((0, HOLD), (0.25, WIND), (0.45, CUT), (0.7, M(CUT, P(loc=(0, -0.14, -0.34)))), (1.0, CUT)),
        title='Slashes', events=[(0.36, 'slash')], sword='hand', blend=0.04)

    # --- the sword raised over the beaten mutant (gSEQ20_STAND)
    RAISE = M(TALL, P(chest=(-8, 0, -10), head=(-6, 0, 14)), H(L=(0.3, -0.75, -0.2), R=(0.24, -0.25, 0.7)), G.OPEN, G.GRIP,
              P(elbowR=(1, 0.2, 0.3)), BL((-0.2, -0.7, -0.6), (0, -0.4, 1)))
    add('raise', 'gSEQ20_STAND', 2.0, layer(lambda t: RAISE, breathe(1.2, 1)), loop=True, title='Raises the sword', sword='hand', wind=windy(0.5))
    return a
