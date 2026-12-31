"""Each of the team in numbers: read off his drawing (Site/Images) with the grid of ``team.py``, in centimetres from the ear.

``hairs``: volumes ((x, f, u), (rx, rf, ru)), ``low`` how far down it hangs, by degrees round the head from the front (0) to the
nape (180), ``locks`` that stand out of it (``both`` sides, or ``one`` as given). Clothes are ours: the drawings end at the collar.
"""
from core3d.people import edge
from core3d.sculpt import smoothstep  # noqa: F401  (for prints)

import numpy as np


# ---------------------------------------------------------------------------
# What is on their clothes
# ---------------------------------------------------------------------------

def _front(P):
    return P[:, 1] < 0


def stripes(p, c, P, X, z, t):
    c.lay('collar', edge(np.abs(z - 1.06) - 0.030, 0.001) * (X < 0.20))
    c.lay('collar', (X > 0.19) * edge(np.abs(t - 0.115) - 0.018, 0.001))
    for d in (0.0335, -0.0335):
        c.lay('top_l', edge(np.abs(z - 1.06 - d) - 0.0014, 0.0006) * (X < 0.20))


def hoops(p, c, P, X, z, t):
    q = np.where(X < 0.17, z, 1.2 - t)
    c.lay('collar', edge(np.abs(((q * 12.5) % 1.0) - 0.5) - 0.24, 0.02))


def checks(p, c, P, X, z, t):
    a = edge(np.abs(((P[:, 0] * 16) % 1.0) - 0.5) - 0.22, 0.02)
    b = edge(np.abs(((np.where(X < 0.17, z, 1.2 - t) * 16) % 1.0) - 0.5) - 0.22, 0.02)
    c.lay('top_d', a * 0.75)
    c.lay('collar', b * 0.45)


def bolt(p, c, P, X, z, t):
    x, y = P[:, 0] / 0.055, (z - 1.095) / 0.075
    d = np.minimum(np.maximum(np.abs(x + 0.35 * y - 0.30) - 0.34, np.abs(y - 0.45) - 0.55), np.maximum(np.abs(x + 0.35 * y + 0.22) - 0.30 * np.clip(1.0 + y, 0, 1), np.abs(y + 0.45) - 0.55))
    c.lay('top_l', edge(d - 0.12, 0.02) * _front(P))
    c.lay('collar', edge(d, 0.02) * _front(P))


def disc(p, c, P, X, z, t):
    r = np.hypot(P[:, 0], z - 1.10)
    c.lay('collar', edge(np.abs(r - 0.036) - 0.024, 0.001) * _front(P))
    c.lay('top_l', edge(np.abs(np.abs(r - 0.036) - 0.024) - 0.0015, 0.0006) * _front(P))


def pixels(p, c, P, X, z, t):
    """A small beast of eleven by eight, as in every arcade."""
    art = ['  #     #  ', '   #   #   ', '  #######  ', ' ## ### ## ', '###########', '# ####### #', '# #     # #', '   ## ##   ']
    A = np.array([[ch == '#' for ch in r] for r in art])
    i, j = np.floor((P[:, 0] + 0.066) / 0.012).astype(int), np.floor((1.145 - z) / 0.012).astype(int)
    ok = (i >= 0) & (i < 11) & (j >= 0) & (j < 8) & _front(P)
    c.lay('collar', ok & A[np.clip(j, 0, 7), np.clip(i, 0, 10)])


def yoke(p, c, P, X, z, t):
    c.lay('collar', edge(1.135 - z, 0.001) * (X < 0.17) + (X >= 0.17) * edge(t - 0.10, 0.001))
    c.lay('top_l', edge(np.abs(1.135 - z) - 0.0016, 0.0006) * (X < 0.17))


# ---------------------------------------------------------------------------
# Hair colours: light, dark, line
# ---------------------------------------------------------------------------
BLACK = dict(hair='#2a2834', hair_dark='#101018', hair_line='#040408', brow='#14121a')
BROWN = dict(hair='#6a4426', hair_dark='#3a2212', hair_line='#140a04', brow='#2e1a0c')
DARK = dict(hair='#40291c', hair_dark='#20130c', hair_line='#0a0504', brow='#20130c')
BLOND = dict(hair='#e2b34c', hair_dark='#a8762a', hair_line='#503410', brow='#8a5c20')
SAND = dict(hair='#c08a48', hair_dark='#80542a', hair_line='#3a2210', brow='#5a3818')
FAIR = dict(skin='#e0a478', skin_dark='#b0704a', line='#54281a', lipc='#b25e4c')

CAST = {
    # black, short, swept up and back in points; high temples; a long pointed nose
    'eivind': dict(
        name='Eivind', title='Eivind', about='Programmer. Thin, sharp, and faster than his own code.', **BLACK, **FAIR,
        leg=0.045, girth=0.10, neck=5.8, skull=13.4, jaw=9.8, chinw=0.80, cheek=0.86,
        browp=(20.5, 9), root=(21.0, 5.5), tip=(28.5, 0.5), base=(23.0, -2.2), lip=(24.5, -4.5), mouth=-5.6, low=(23.5, -7.5), chin=(24.5, -10.5), under=(15, -14), nose=0.95,
        back=-10.5, top=21, eye=(5.3, 5.4), eye_r=3.9, browu=4.3, browt=1.35, browa=0.6, mw=3.9, smile=0.6, grin=0.0, iris='#4a7090',
        shave=[(0, 40), (77, 40), (80, 3), (92, 3), (108, 6), (125, -7), (180, -9)],
        hairs=[dict(vols=[((0, -0.8, 9.5), (14.8, 11.8, 15.2)), ((0, 6, 18.5), (10.5, 9.5, 6.4))], low=[(0, 17.0), (40, 17.0), (62, 13.5), (76, 4.0), (92, 2.6), (104, 6.4), (122, -6.0), (180, -8.0)],
                    comb='back', ragged=1.0, teeth=6.0,
                    locks=[(((3, 9, 21), (3.4, 14, 24.0), (3.0, 18.5, 22.6)), (3.4, 2.4, 0.5)), (((7, 6, 20), (8.0, 11, 23), (7.4, 15.5, 21.8)), (3.2, 2.2, 0.5)),
                           (((5, 0, 22), (6, 4, 26.0), (5.6, 8.0, 27)), (3.0, 2.2, 0.5)), (((9, -4, 17), (12.0, -8, 21), (12.6, -11.5, 22.4)), (3.2, 2.0, 0.4)), (((6, -8, 18), (6.6, -13, 20.4), (6.0, -16, 20)), (3.2, 1.8, 0.4))], both=True,
                    one=[(((0, 8, 22), (0.4, 14, 25.5), (0, 19, 24.4)), (3.4, 2.4, 0.5)), (((0, -2, 23), (0, 3, 27), (0, 7.5, 28)), (3.0, 2.0, 0.5))])],
        top_c='#2f8f5a', top_d='#1a5a38', top_l='#08281a', collar_c='#e8e4c0', print=pixels, sleeve='short', collar='crew',
        thing='floppy', stance=dict(pose='loose', brow=0.002)),
    # a light bowl of long straight hair down over the eyes; a round jaw
    'jack': dict(
        name='Jack', title='Jack', about='Producer. Has not seen where he is going since 1989.', **SAND, **FAIR,
        leg=-0.02, girth=0.95, belly=0.75, neck=7.4, skull=14.2, jaw=13.2, chinw=1.35, cheek=1.12, jowl=0.9,
        browp=(18.5, 7), root=(18.6, 4), tip=(21.4, -2.0), base=(18.6, -3.4), lip=(20.0, -5.0), mouth=-6.4, low=(19.4, -8.0), chin=(18.8, -12.0), under=(12, -14.5), nose=0.95,
        back=-12.5, top=20.5, eye=(5.4, 2.6), eye_r=3.9, browu=3.4, mw=4.0, smile=1.0, iris='#5a7848',
        hairs=[dict(vols=[((0, 3.2, 8.5), (17.8, 18.6, 18.8))], low=[(0, 5.4), (30, 4.6), (52, 5.6), (66, 5.8), (84, 5.4), (104, 5.0), (122, -3.5), (180, -5.5)], comb='down', ragged=1.5, teeth=5.0, deep=1.5,
                    locks=[(((3, 5, 27), (8, 14, 25), (9.5, 20.0, 15), (9.0, 21.6, 6.0)), (1.4, 2.0, 2.0, 0.6)), (((2, 0, 27.4), (12, 6, 24), (17.0, 9, 13), (16.6, 10.0, 5.0)), (1.4, 2.0, 2.0, 0.6)),
                           (((2, -2, 27.2), (11, -8, 23), (15.8, -10, 10), (14.0, -10, -3)), (1.4, 2.0, 2.2, 0.8))], both=True, soft=0.020,
                    one=[(((1, 3, 27.6), (2.6, 16, 26), (2.4, 21.8, 16), (2.0, 23.4, 5.6)), (1.4, 2.0, 2.0, 0.6)), (((-1, 3, 27.6), (-2.6, 16, 26), (-3.0, 21.8, 16), (-3.0, 23.0, 6.4)), (1.4, 2.0, 1.9, 0.6))])],
        top_c='#7a5aa8', top_d='#4c3472', top_l='#1c1030', collar_c='#e8dcc0', collar='polo', sleeve='short', print=stripes, jeans='#6a6250', jeans_d='#443e32', jeans_l='#1c1812',
        thing='phone', stance=dict(pose='both', brow=0.002)),
    # a mushroom: lighter above, dark and short below; heavy lids; a turned up nose, a pout
    'joachim': dict(
        name='Joachim', title='Joachim', about='Graphic artist. Slept four hours this week. Do not ask.', **BROWN, **FAIR,
        leg=0.0, girth=0.75, belly=0.5, neck=7.0, skull=13.6, jaw=12.6, chinw=1.15, cheek=1.05, jowl=0.7,
        browp=(16.6, 6), root=(16.4, 2.5), tip=(19.6, -3.8), base=(16.2, -4.8), lip=(18.0, -6.4), mouth=-7.7, low=(17.4, -9.4), chin=(16.8, -13.0), under=(9, -17), nose=0.92,
        back=-10.5, top=20.5, eye=(5.2, 1.2), eye_r=3.8, lid=0.42, browu=2.9, browt=1.25, browa=0.8, mw=3.5, smile=-1.5, lips=1.25, iris='#5a6a50',
        shave=[(0, 40), (59, 40), (62, 3), (74, 1.0), (92, 1.0), (102, 4), (124, -1.0), (180, -2.5)],
        hairs=[dict(vols=[((0, 4.8, 11.0), (16.6, 17.2, 15.6))], low=[(0, 6.4), (30, 5.0), (52, 6.8), (74, 9.2), (100, 9.6), (140, 9.0), (180, 8.0)], comb='down', ragged=1.3, teeth=5.0,
                    one=[(((0, 14, 23), (5, 20.6, 17), (6.4, 21.6, 6.4)), (2.4, 2.0, 0.6)), (((-1, 14, 23), (-4, 21, 17), (-4.4, 22.2, 7.0)), (2.4, 2.0, 0.6))]),
               dict(vols=[((0, 0.6, 5.0), (14.6, 12.2, 9.0))], low=[(0, 30), (54, 26), (64, 6.0), (80, 3.0), (95, 5.8), (108, 5.0), (124, -0.6), (180, -2.0)], comb='crop', ragged=0.4, colour=('hair_dark', 'hair_line', 'hair_line'), tris=2200)],
        top_c='#c86a28', top_d='#884014', top_l='#341404', collar_c='#f0d8a0', collar='hood', sleeve='long',
        thing='pencil', stance=dict(pose='pocket', lid=0.0, brow=-0.002)),
    # black, a flat top, the fringe brushed forward and down his temple; a long slim jaw, full lips
    'mikael': dict(
        name='Mikael', title='Mikael', about='Graphic artist. Draws one line. It is the right one.', **BLACK,
        skin='#dca668', skin_dark='#a8703c', line='#4a240e', lipc='#8c3c30',
        leg=0.05, girth=0.15, neck=6.0, skull=13.8, jaw=9.8, chinw=0.82, cheek=0.95, earu=-0.8, ear=1.15,
        browp=(19.0, 9), root=(18.6, 4), tip=(22.0, -5.4), base=(18.8, -6.6), lip=(20.2, -9.6), mouth=-11.2, low=(18.8, -13.2), chin=(17.6, -17.0), under=(11, -20), nose=0.98,
        back=-13.5, top=18.5, eye=(5.4, 4.0), eye_r=3.7, lid=0.40, browu=3.9, browt=0.78, browa=1.0, mw=3.7, smile=-0.6, lips=1.7, iris='#3a2414',
        hairs=[dict(vols=[((0, 0.5, 8.5), (15.6, 15.6, 13.6)), ((0, 5, 16.2), (13.4, 15.4, 6.6))], low=[(0, 14.6), (28, 14.0), (46, 13.6), (64, 4.0), (78, -0.6), (90, 0.0), (104, 5.0), (124, -6.0), (180, -9.0)], comb='back', ragged=1.2, teeth=5.4, deep=0.8,
                    locks=[(((4, 14, 20), (4.6, 20, 20), (4.4, 22.6, 14.8)), (3.0, 2.0, 0.4)), (((9, 11, 19), (10.8, 16.8, 18), (10.6, 18.4, 12.8)), (3.0, 2.0, 0.4))], both=True,
                    one=[(((0, 15, 20), (0.6, 21, 20), (0.2, 23.6, 15.0)), (3.0, 2.0, 0.4)), (((7, -12, 18), (8, -15.5, 21), (7, -17, 21.6)), (2.4, 1.4, 0.4))])],
        top_c='#23242c', top_d='#101116', top_l='#030305', collar='turtle', sleeve='long', jeans='#5a5e6a', jeans_d='#363a44', jeans_l='#121418', shoe='#24242c', shoe_d='#101016', shoe_l='#000000', sole='#c0c0bc',
        thing='pencil', stance=dict(pose='think')),
    # long waves parted in the middle, dark below, cut to the nape; a long straight nose, a small chin
    'olepetter': dict(
        name='Ole Petter', title='Ole Petter', about='Graphic artist. The hair takes an hour. It is worth it.', **BROWN, **FAIR,
        leg=0.02, girth=0.15, neck=5.8, skull=13.8, jaw=10.2, chinw=0.85, cheek=0.88,
        browp=(18.8, 7), root=(18.6, 3.6), tip=(23.4, -4.8), base=(18.6, -5.8), lip=(19.0, -7.6), mouth=-8.7, low=(18.4, -9.8), chin=(17.6, -12.8), under=(11, -15), nose=0.95,
        back=-13.0, top=20.5, eye=(5.3, 2.6), eye_r=3.8, lid=0.16, browu=3.6, browt=0.95, mw=3.6, smile=0.8, iris='#4a6a80',
        shave=[(0, 40), (63, 40), (66, 3), (76, 2.0), (92, 2.6), (104, 5), (124, -5.0), (180, -9)],
        hairs=[dict(vols=[((0, -0.5, 11.5), (17.6, 18.6, 15.8)), ((5, 11, 17), (9.0, 9.6, 8.6)), ((-5, 11, 17), (9.0, 9.6, 8.6))], low=[(0, 15.5), (16, 14.5), (34, 9.0), (56, 6.6), (74, 7.0), (96, 8.6), (116, 6.0), (146, 3.0), (180, 2.0)], comb='side', ragged=0.8, deep=1.7,
                    locks=[(((1.0, 17, 23.6), (4.6, 22.6, 21.4), (8.6, 23.0, 13), (11.2, 20.6, 3.6)), (2.0, 2.8, 2.7, 0.5)), (((1.2, 15, 24), (8, 18.6, 22.6), (13.4, 17.4, 14), (15.4, 14.0, 4.6)), (2.0, 3.0, 2.8, 0.5)),
                           (((1.5, 8, 26), (11, 9, 23), (17.0, 5, 14), (17.4, -4, 7.6), (14, -14, 4)), (1.6, 2.6, 2.8, 2.6, 0.8))], both=True, soft=0.018),
               dict(vols=[((0, -1.2, 3.0), (14.6, 14.0, 12.5))], low=[(0, 30), (58, 26), (68, 5.0), (80, 1.4), (92, 5.6), (106, 4.4), (124, -4.6), (180, -8.4)], comb='crop', ragged=0.4, colour=('hair_dark', 'hair_line', 'hair_line'), tris=2200)],
        top_c='#d8d4c4', top_d='#a09a88', top_l='#38342a', collar='shirt', sleeve='long', print=None, jeans='#3a3a44', jeans_d='#22222a', jeans_l='#08080c', shoe='#6a3c1c', shoe_d='#402010', shoe_l='#180a04', sole='#201410',
        thing='pencil', stance=dict(pose='hip', brow=0.002)),
    # black curtains with a shine on top, shaven below; round as a ball, a pointed nose
    'kim': dict(
        name='Kim', title='Kim', about='Musician. Four channels are plenty.', **BLACK, **FAIR,
        leg=-0.035, girth=1.05, belly=0.95, neck=8.0, skull=15.4, jaw=14.6, chinw=1.45, cheek=1.25, jowl=1.2,
        browp=(20.0, 7), root=(20.2, 5), tip=(25.6, -1.0), base=(21.4, -2.4), lip=(23.0, -4.4), mouth=-6.0, low=(22.4, -7.6), chin=(21.6, -11.4), under=(12, -17), nose=1.0,
        back=-14.0, top=21, eye=(5.8, 3.4), eye_r=3.9, browu=3.9, browt=1.05, mw=3.7, smile=1.1, iris='#3a5a40',
        shave=[(0, 40), (61, 40), (64, 3), (74, 2.0), (92, 2.6), (106, 4), (126, -4.0), (180, -6.6)],
        hairs=[dict(vols=[((0, 1.8, 10.0), (18.6, 20.0, 15.8))], low=[(0, 15.5), (12, 14.0), (26, 6.0), (44, 3.4), (62, 3.0), (90, 4.6), (120, 3.2), (180, 2.2)], comb='down', ragged=1.2, teeth=6.0, deep=1.2,
                    locks=[(((1.6, 16, 23), (6.4, 21.4, 18), (9.2, 21.4, 10), (10.4, 19.8, 3.0)), (2.0, 2.4, 2.4, 0.6))], both=True),
               dict(vols=[((0, -1.6, 2.0), (16.0, 14.0, 10.5))], low=[(0, 30), (60, 26), (70, 4.0), (82, 2.0), (95, 4.4), (108, 3.0), (126, -3.6), (180, -6.2)], comb='crop', ragged=0.4, colour=('hair_dark', 'hair_line', 'hair_line'), tris=2200)],
        top_c='#b8242c', top_d='#781018', top_l='#2a0408', collar_c='#e8e4dc', collar='shirt', sleeve='short', print=checks,
        thing='cd', stance=dict(pose='loose', jaw=2, brow=0.003)),
    # fair and short, one wild curl out in front; a grin full of teeth, one long neck
    'stein': dict(
        name='Stein', title='Stein', about='Programmer. It compiles. That is why he grins.', **BLOND, **FAIR,
        leg=0.05, girth=0.35, shoulders=0.010, neck=6.4, skull=13.4, jaw=11.2, chinw=1.10, cheek=1.02,
        browp=(21.4, 6), root=(21.2, 2.5), tip=(26.4, -7.0), base=(21.4, -8.6), lip=(23.4, -10.0), mouth=-10.6, low=(22.0, -13.2), chin=(21.8, -17.4), under=(11, -20.0), nose=1.02,
        back=-12.4, top=20.5, eye=(5.5, 1.8), eye_r=3.8, lid=0.30, browu=3.3, browt=1.0, mw=5.8, smile=2.2, grin=2.1, lips=0.7, iris='#4a80a8',
        shave=[(0, 40), (61, 40), (64, 3), (74, 0.6), (86, 1.0), (98, 4), (112, 4), (126, -6.0), (180, -8)],
        hairs=[dict(vols=[((0, 2.2, 9.0), (15.0, 15.4, 14.6)), ((0, 9, 17.0), (11.6, 11.6, 6.2))], low=[(0, 15.4), (30, 13.6), (50, 11.6), (68, 11.8), (90, 9.4), (112, 6.0), (140, 1.0), (180, -1.5)], comb='side', ragged=0.8, deep=1.0,
                    locks=[(((6, 14, 18), (9, 18, 16), (11.4, 17, 11.6)), (2.6, 2.0, 0.5))],
                    one=[(((1, 13, 20.5), (3, 21, 20.6), (4.5, 27.0, 17.4), (4.0, 31.0, 17.6), (2.2, 32.6, 20.2), (0.6, 30.6, 21.6)), (3.4, 3.0, 2.4, 2.0, 1.5, 0.5)), (((-2, 14, 20), (-3.5, 20.4, 22.6), (-3.0, 23.6, 24.6), (-1.6, 23.2, 26.6)), (2.8, 2.2, 1.6, 0.4)),
                         (((-3, 15, 18.6), (-5.6, 22, 17.4), (-6.0, 26, 13.6), (-5.0, 27, 10.4)), (2.8, 2.3, 1.7, 0.4)), (((3, 16, 18), (6.0, 22.6, 15.6), (6.4, 25.0, 11.6), (5.4, 25.4, 8.8)), (2.6, 2.1, 1.5, 0.4))], soft=0.014)],
        top_c='#282a34', top_d='#14151c', top_l='#040408', collar_c='#e8b830', collar='crew', sleeve='short', print=bolt,
        thing='floppy', stance=dict(pose='hip', brow=0.004)),
    # a dark wave over a high forehead; heavy straight brows; big, round, a small pout
    'einar': dict(
        name='Einar', title='Einar', about='Programmer. Just one more small fix. He said that in 1996, too.', **DARK, **FAIR,
        leg=0.02, girth=1.0, belly=0.75, shoulders=0.014, neck=7.8, skull=14.4, jaw=13.6, chinw=1.25, cheek=1.12, jowl=0.9,
        browp=(19.6, 7), root=(19.0, 3.5), tip=(22.6, -3.6), base=(19.2, -4.8), lip=(20.2, -7.4), mouth=-8.8, low=(19.6, -10.6), chin=(19.4, -13.8), under=(11, -18), nose=1.08,
        back=-12.5, top=21.0, eye=(5.7, 2.8), eye_r=3.8, lid=0.16, browu=3.3, browt=1.7, browa=0.4, mw=3.5, smile=-0.4, lips=1.35, iris='#4a6070',
        shave=[(0, 40), (65, 40), (68, 3), (78, -1.4), (90, 0), (102, 4), (124, -5.0), (180, -8)],
        hairs=[dict(vols=[((0, 0.4, 9.6), (15.6, 14.6, 14.6)), ((-1, 8.5, 19.2), (11.4, 10.0, 7.2))], low=[(0, 17.6), (30, 16.6), (50, 13.6), (66, 8.0), (80, 3.0), (92, 5.0), (108, 5.0), (126, -3.6), (180, -6.4)], comb='side', ragged=0.6, deep=1.5,
                    one=[(((6, 11, 19), (2.5, 18.0, 24.0), (-3.5, 18.6, 24.6), (-8.4, 15.4, 21.4)), (2.6, 3.4, 3.2, 1.2)), (((8, 9, 18), (6, 15.8, 21.4), (1.5, 19.0, 21.4), (-2.0, 19.6, 18.4)), (2.6, 2.8, 2.3, 0.6)),
                         (((-4, 14, 21), (-9, 15.0, 20.6), (-12.0, 12.0, 16.4)), (2.8, 2.8, 0.8)), (((3, 0, 24.6), (-3, 6, 28.4), (-9, 6, 25)), (2.4, 2.8, 1.0))], soft=0.018)],
        top_c='#3a62a0', top_d='#223e6c', top_l='#0a1628', collar='shirt', sleeve='long', print=None, jeans='#2a2c34', jeans_d='#16171c', jeans_l='#040406',
        thing='floppy', stance=dict(pose='fists', brow=-0.001)),
    # from his photograph; long hair as he never wore it there, a leather jacket, chains, and his mug
    'sigurd': dict(
        name='Sigurd', title='Sigurd', about='Graphic artist. Hard rock, black leather, black coffee. Duck.', **BROWN,
        skin='#dda072', skin_dark='#a86a44', line='#50281a', lipc='#a45444',
        leg=0.04, girth=0.45, shoulders=0.014, neck=6.8, skull=13.2, jaw=11.0, chinw=1.05, cheek=0.98,
        browp=(19.4, 7.5), root=(18.8, 4), tip=(23.0, -3.4), base=(19.4, -4.8), lip=(20.4, -7.4), mouth=-8.8, low=(19.8, -10.6), chin=(20.0, -15.0), under=(11, -18), nose=1.18,
        back=-12.0, top=21.0, eye=(5.4, 3.0), eye_r=3.8, lid=0.20, browu=3.6, browt=1.35, browa=0.2, mw=4.8, smile=1.6, lips=0.9, stubble=0.85, iris='#6a98b0',
        hairs=[dict(vols=[((0, 0.2, 9.6), (16.6, 15.6, 16.4)), ((0, -4.2, -4.0), (18.0, 11.6, 24.0)), ((0, -6.0, -18.0), (16.4, 9.6, 15.0))],
                    low=[(0, 17.0), (16, 15.6), (32, 12.0), (48, 3.0), (60, -8.0), (74, -24.0), (100, -29.0), (180, -32.0)], comb='down', long=True, ragged=3.0, teeth=6.0, deep=1.4, tris=7600,
                    locks=[(((0.8, 8, 25.4), (7.0, 16.6, 22), (12.6, 16.6, 12.6), (15.6, 12.4, 0), (15.0, 13.6, -12), (17.0, 13.0, -22), (15.6, 15.0, -29)), (1.4, 2.2, 2.4, 2.4, 2.2, 1.6, 0.3)),
                           (((1.0, 5, 26), (10.0, 12.0, 21), (16.2, 9.4, 10), (17.4, 6.0, -4), (18.8, 7.4, -16), (17.4, 7.0, -26), (19.6, 8.4, -34)), (1.4, 2.0, 2.3, 2.3, 2.1, 1.6, 0.3)),
                           (((1.0, 1, 26.4), (11.6, 3, 21), (18.0, 0, 7), (18.2, -2.0, -8), (20.0, -1.4, -19), (18.6, -2.4, -29), (21.0, -2.4, -37)), (1.4, 2.2, 2.4, 2.4, 2.2, 1.6, 0.3)),
                           (((1.0, -3, 26), (10.0, -9, 19), (15.0, -12.6, 4), (15.6, -14.6, -10), (17.0, -14.4, -21), (15.6, -15, -31), (17.4, -16.4, -39)), (1.4, 2.2, 2.5, 2.5, 2.2, 1.6, 0.3)),
                           (((0.6, -6, 25), (4.8, -13, 16), (6.8, -16.4, 2), (6.6, -17, -12), (8.0, -16.6, -24), (6.6, -17, -33), (8.0, -18.6, -41)), (1.4, 2.2, 2.5, 2.5, 2.2, 1.6, 0.3))], both=True,
                    one=[(((1.6, 12, 24.0), (4.4, 18.4, 21), (8.2, 20.2, 14), (9.6, 19.4, 7.0)), (1.6, 1.8, 1.3, 0.3))], soft=0.036)],
        top_c='#262630', top_d='#121218', top_l='#020204', jacket=True, collar='crew', chains=True, jeans='#1c1c24', jeans_d='#0e0e14', jeans_l='#000002', shoe='#1e1a18', shoe_d='#0c0a0a', shoe_l='#000000', sole='#3a3632', belt='#0a0808',
        thing='mug', stance=dict(pose='mug', brow=0.003)),
    # a great fair wave rolling over his forehead; a grin from ear to ear, a long drooping nose, a chin
    'roar': dict(
        name='Roar', title='Roar', about='Programmer. The hair arrives a second before he does.', **BLOND, **FAIR,
        leg=0.03, girth=0.45, shoulders=0.010, neck=6.8, skull=13.4, jaw=11.8, chinw=1.12, cheek=1.12, earu=-0.6,
        browp=(22.8, 7), root=(22.2, 4.5), tip=(27.2, -5.2), base=(22.8, -6.2), lip=(24.0, -8.4), mouth=-9.4, low=(24.0, -11.8), chin=(25.2, -15.2), under=(11, -17.6), nose=1.12,
        back=-12.0, top=21.0, eye=(5.6, 2.4), eye_r=3.7, lid=0.34, browu=3.3, browt=1.0, browa=0.4, mw=6.2, smile=3.4, grin=2.3, lips=0.7, iris='#4a7898',
        shave=[(0, 40), (63, 40), (66, 3), (76, 3.4), (88, 2.0), (98, 4), (110, 2.0), (126, -8.0), (180, -13)],
        hairs=[dict(vols=[((0, 1.4, 9.4), (15.6, 15.0, 16.0)), ((0, 12.5, 20.4), (12.4, 12.6, 6.4))], low=[(0, 14.8), (30, 14.4), (46, 12.6), (62, 8.4), (76, 6.0), (90, 6.2), (110, -1.0), (128, -8.6), (180, -12.0)], comb='back', ragged=0.5, deep=1.7,
                    locks=[(((8, 4, 20), (9.4, 15, 22.6), (7.0, 23.4, 20.2), (4.6, 24.6, 16.6)), (3.4, 3.4, 2.8, 1.0)), (((12, 0, 15), (12.6, 9, 16.6), (11.0, 16.4, 17.0)), (3.0, 3.0, 1.6))], both=True,
                    one=[(((0, 4, 24), (0, 16, 25.0), (0, 25.0, 21.4), (0, 26.0, 17.2), (0, 22.8, 15.6)), (3.4, 3.8, 3.4, 2.6, 1.2))], soft=0.018)],
        top_c='#2c7c88', top_d='#174c56', top_l='#061c22', collar='turtle', sleeve='long', thing='floppy', stance=dict(pose='both', brow=0.003)),
    # cropped to a shadow, a tall forehead, eyes nearly shut, full lips, a beard on his chin only
    'chester': dict(
        name='Chester', title='Chester', about='Graphic artist. Has seen you coming. Was not impressed.',
        hair='#2c2624', hair_dark='#14100e', hair_line='#050404', brow='#120c0a', skin='#b47844', skin_dark='#7c4a22', line='#331606', lipc='#7c3426',
        leg=0.03, girth=0.30, neck=6.2, skull=13.6, jaw=10.8, chinw=1.0, cheek=0.96, earu=0.6, ear=1.18,
        browp=(24.4, 10), root=(24.0, 3.6), tip=(25.6, -5.0), base=(22.4, -6.2), lip=(23.6, -9.4), mouth=-10.9, low=(22.6, -13.0), chin=(21.4, -17.0), under=(11, -20), nose=1.15,
        back=-9.6, top=21.0, eye=(5.7, 3.6), eye_r=3.8, lid=0.62, browu=3.7, browt=0.72, browa=1.0, mw=4.0, smile=-0.3, lips=1.75, goatee=True, iris='#2a1a10',
        shave=[(0, 22.0), (20, 20.0), (38, 18.5), (54, 14.0), (64, 6.5), (76, -5.6), (86, -5.0), (94, 5), (106, 3), (126, -8.0), (180, -10)],
        hairs=[dict(vols=[((0, 5.2, 7.6), (13.8, 15.2, 16.4))], low=[(0, 21.0), (20, 19.6), (38, 18.0), (54, 14.4), (66, 9.0), (90, 8.4), (112, 4.0), (140, -2.0), (180, -4.5)], comb='crop', ragged=0.5, teeth=6, deep=0.7, tris=3000)],
        top_c='#d8a820', top_d='#946c0c', top_l='#342402', collar_c='#20242c', collar='crew', sleeve='short', print=stripes, jeans='#3a4a3a', jeans_d='#223022', jeans_l='#0a120a',
        thing='pencil', stance=dict(pose='think', lid=0.0)),
    # FunCom, mid-1990s: a broad open face and a wide grin, light eyes under a strong brow, no beard; dark waves swept over his forehead;
    # a brown leather jacket over a knitted sweater, jeans, boots. A cucumber in his fist: he throws it and it comes back
    'badla': dict(
        name='Badla', title='Badla', about='FunCom. Style in leather, a cucumber in his fist. Throw it, and it comes back.',
        hair='#3c2618', hair_dark='#1e120a', hair_line='#0c0604', brow='#2c1a10',
        skin='#e6aa84', skin_dark='#b87450', line='#5a2c1c', lipc='#b86054',
        leg=0.04, girth=0.55, belly=0.15, shoulders=0.012, neck=7.0, skull=14.4, jaw=12.4, chinw=1.2, cheek=1.12,
        browp=(20.5, 8), root=(20.0, 4.6), tip=(24.2, -3.0), base=(20.4, -4.4), lip=(21.4, -7.0), mouth=-8.4, low=(20.6, -10.2), chin=(20.6, -14.4), under=(11, -18), nose=1.0,
        back=-12.5, top=21.0, eye=(5.6, 2.8), eye_r=3.6, lid=0.30, browu=3.4, browt=1.3, browa=0.3, mw=5.4, smile=2.6, grin=1.4, lips=1.0, iris='#5a8cb8',
        hairs=[dict(vols=[((0, 0.6, 9.8), (15.8, 15.0, 15.6)), ((-1.5, 9.0, 19.4), (11.8, 10.6, 7.4))],
                    low=[(0, 13.2), (30, 12.8), (50, 11.4), (66, 8.4), (80, 4.6), (92, 5.8), (108, 4.4), (126, -2.2), (180, -5.0)], comb='side', ragged=0.55, teeth=5.0, deep=1.8,
                    locks=[(((8, 5, 20), (12.5, 8, 17), (14.2, 6, 10), (14, 2, 6)), (2.6, 2.6, 2.2, 0.8)), (((6, -6, 22), (11, -9, 16), (13, -10, 8), (12, -11, 2)), (2.6, 2.6, 2.2, 0.8))], both=True,
                    one=[(((-3, 7, 25.6), (1.5, 15, 25.2), (7, 20.2, 22.6), (10.5, 22.0, 17.0), (12.0, 21, 11.0)), (3.4, 3.2, 2.8, 2.2, 1.0)),
                         (((2, 9, 25), (8, 17, 23.8), (12.8, 19.5, 18.5), (14.6, 16.5, 11.5)), (3.0, 2.8, 2.4, 0.9)),
                         (((-6, 5, 25), (-2, 13, 26.4), (3, 19.6, 25), (6.5, 22, 21.6)), (3.0, 3.0, 2.4, 0.8))], soft=0.016)],
        top_c='#6e4020', top_d='#3e2010', top_l='#1a0c04', jacket=True, collar='crew', under_c='#cbbd9c', under_k=0.0, knit=True,
        jeans='#3e5f92', jeans_d='#26406a', jeans_l='#0c1a38', shoe='#3a2616', shoe_d='#1c110a', shoe_l='#080402', sole='#1a1410', belt='#1a1210',
        thing='cucumber', stance=dict(pose='mug', brow=0.003)),
    # the villain: he signed the cheques. Tousled, tired, tight in the lips; a suit, a red tie
    'jan': dict(
        name='Jan', title='Jan', about='The boss. Your deadline was yesterday.', **DARK, **FAIR,
        leg=0.05, girth=0.20, neck=6.0, skull=13.4, jaw=10.0, chinw=0.86, cheek=0.86,
        browp=(18.8, 6), root=(18.4, 3), tip=(21.2, -5.6), base=(16.8, -6.8), lip=(16.8, -8.4), mouth=-9.6, low=(16.4, -10.8), chin=(15.6, -15.0), under=(9, -17), nose=1.02,
        back=-11.5, top=21, eye=(5.2, 2.4), eye_r=3.7, lid=0.36, browu=2.9, browt=1.25, browa=1.7, mw=3.9, smile=-1.8, lips=0.55, iris='#6a7078',
        hairs=[dict(vols=[((0, 1.4, 9.4), (15.8, 15.4, 16.0)), ((0, 9, 17.0), (12.8, 13.6, 7.8))], low=[(0, 9.0), (26, 8.0), (46, 6.0), (62, 1.4), (76, -1.0), (90, 0.5), (104, 3.4), (124, -6.0), (180, -9.0)], comb='back', ragged=1.6, teeth=6.0, deep=1.2,
                    locks=[(((5, 13, 17), (6.4, 20.6, 14.6), (6.0, 24.0, 8.0)), (3.0, 2.4, 0.4)), (((9, 11, 16), (11.4, 17.0, 12.6), (11.0, 19.0, 5.6)), (3.0, 2.2, 0.4)), (((6, -2, 23), (8.4, -5, 27), (8.0, -8.6, 28.4)), (2.6, 1.7, 0.4)), (((11, -4, 18), (15, -9, 20.4), (15.4, -12, 20)), (2.8, 1.8, 0.4))], both=True,
                    one=[(((0, 14, 19), (0.6, 22.4, 16.4), (0, 26.0, 10.4)), (3.2, 2.5, 0.4)), (((1, 1, 24), (0, -2, 28), (-1.6, -5.2, 29.6)), (2.6, 1.8, 0.4))])],
        top_c='#3c404c', top_d='#22252e', top_l='#08090c', jacket=True, collar='shirt', tie='#b01828', jeans='#343844', jeans_d='#1e212a', jeans_l='#07080a', shoe='#1a1412', shoe_d='#0a0606', shoe_l='#000000', sole='#0c0a0a',
        thing='case', stance=dict(pose='hip', brow=-0.003, worry=-8)),
}


# Che: long dark hair parted in the middle, the hair of Sigurd's kind; a long goatee that comes to a point; a pale denim jacket
# open over a grey henley. A laugh with every tooth. And what hangs about him (flies, the smell) is not in the file: the game adds it.
CAST['che'] = dict(
    name='Che', title='Che', about='FunCom. Laughs with all his teeth. Nobody stands near him for long. Nobody knows why.',
    hair='#1e1612', hair_dark='#0c0806', hair_line='#030202', brow='#120c08',
    skin='#dca27c', skin_dark='#a8683f', line='#4a2414', lipc='#a85a4a',
    leg=0.05, girth=0.20, shoulders=0.010, neck=6.4, skull=12.6, jaw=10.2, chinw=0.9, cheek=0.86,
    browp=(20.6, 8.5), root=(20.2, 4.2), tip=(27.2, -2.4), base=(21.8, -4.2), lip=(22.2, -7.0), mouth=-8.6, low=(21.6, -10.4), chin=(21.4, -14.4), under=(11, -18), nose=1.16,
    back=-12.0, top=21.5, eye=(5.4, 3.0), eye_r=3.5, lid=0.42, browu=3.7, browt=1.5, browa=0.3, mw=6.4, smile=3.2, grin=2.6, lips=0.8, iris='#3a2414',
    hairs=[dict(vols=[((0, 0.2, 9.6), (15.0, 14.8, 16.0)), ((0, -4.2, -4.0), (17.0, 11.6, 24.0)), ((0, -6.0, -18.0), (15.4, 9.6, 15.0))],
                low=[(0, 19.5), (16, 18.5), (32, 15.0), (48, 5.0), (60, -6.0), (74, -24.0), (100, -29.0), (180, -32.0)], comb='back', long=True, ragged=2.2, teeth=6.0, deep=1.2, tris=7000,
                locks=[(((0.8, 6, 25), (7, 9, 22), (12.6, 3, 12), (15.4, -2, 0), (14.6, -4, -12), (15.6, -4, -22), (13.6, -5, -30)), (1.4, 2.2, 2.4, 2.4, 2.2, 1.6, 0.3)),
                       (((1.0, 2, 26), (10, -1, 21), (15.6, -4, 8), (16.6, -7, -6), (16.6, -9, -18), (14.6, -10, -28), (15.4, -11, -34)), (1.4, 2.0, 2.3, 2.3, 2.1, 1.6, 0.3)),
                       (((1.0, -3, 26), (9, -8, 20), (13.4, -12, 6), (13.6, -14, -8), (13.6, -15, -20), (11.6, -15, -30)), (1.4, 2.2, 2.5, 2.2, 1.6, 0.3))], both=True, soft=0.030)],
    beard=[(((0, 21.2, -12.2), (0, 22.0, -15.0), (0, 21.0, -21.0), (0, 19.5, -28.0)), (3.3, 3.4, 2.4, 0.4)),
           (((9.5, 8, -6.0), (9.0, 13, -11.0), (6.4, 18, -14.0), (3, 21, -15.5)), (1.8, 2.4, 2.6, 2.6)),
           (((0.8, 22.8, -5.4), (3.0, 22.4, -5.8), (5.6, 20.4, -7.2), (6.6, 17.0, -8.4)), (1.2, 1.3, 1.2, 0.9))],
    top_c='#d4dee8', top_d='#a2b0c2', top_l='#4a5a70', jacket=True, collar='crew', under_c='#7c7a74', under_k=0.0, knit=False,
    jeans='#2c3448', jeans_d='#1a2030', jeans_l='#060a14', shoe='#2a2220', shoe_d='#120e0c', shoe_l='#040202', sole='#3a3632', belt='#1a1210',
    rings=('brow', 'ear'),
    thing='floppy', stance=dict(pose='hip', brow=0.003))


def character(cid):
    """What build.py wants of a character: his name, bones, body and clips."""
    from types import SimpleNamespace
    from . import team
    kw = dict(CAST[cid])
    name = kw.pop('name').replace(' ', '')
    p = team.Person(name, **kw)
    return SimpleNamespace(NAME=name, TITLE=p.title, DESCRIPTION=p.about, FPS=30, skeleton=p.skeleton, build_mesh=p.build_mesh, anims=p.anims, PERSON=p, EXPORT={'export_image_format': 'WEBP', 'export_image_quality': 88})
