"""The sky - where the ninja's leap takes him, through the clouds and out above them (aSEQ11, gSEQ11).

1996: for the first seconds he shoots up through a blur of blue streaks (gSEQ11_MBLURR scrolling down);
then he is out, over a sea of cloud lit by a beam of moonlight falling from the top of the picture, slows,
turns, and falls back. Modelled: the streaks are a tall tube of painted vertical blur round the path of his
leap, which the shot scrolls; above it the cloud sea, swelling into a peak where the beam falls on it.

He rises along +z through the origin; the cloud tops are at z = 0, the camera looks at him from in front.
"""
import math
import random

import numpy as np

from sets import toonkit as T

TITLE = 'The sky'
PAINTINGS = ['gSEQ11_MBLURR', 'gSEQ11_CLOUDS']


def streak_texture():
    """Vertical blur: thin streaks of blue of every shade, long, overlapping - the 1996 MBLURR picture."""
    W, H = 1024, 256
    rnd = np.random.default_rng(4)
    col = np.zeros((H, W, 3))
    # (the counted colours of gSEQ11_MBLURR, six close soft blues - #0f2763 #072357 #132b67 #001b4b #17336f
    # #1f3777 - written as what shows as them: tools/look/paint.py --exposure 1.1)
    base = T.rgb('#4b70a4')
    col[:] = base
    xs = np.arange(W)
    for k in range(900):
        x = rnd.integers(0, W)
        w = rnd.uniform(1, 9)
        y0 = rnd.uniform(-H, H)
        ln = rnd.uniform(H * 0.3, H * 1.2)
        c = T.rgb(rnd.choice(['#366b9b', '#5374a7', '#006092', '#5a7dac', '#6681b2', '#4b70a4', '#366b9b', '#5374a7']))
        prof = np.exp(-((xs - x + W) % W - W if False else (xs - x)) ** 2 / (2 * w * w))
        ys = np.arange(H)
        along = np.clip(1 - np.abs(((ys - y0) % H) - ln / 2) / (ln / 2), 0, 1) ** 0.5
        a = (prof[None, :] * along[:, None] * rnd.uniform(0.3, 0.8))[..., None]
        col = col * (1 - a) + c * a
    return T.image('t_streaks', col)


def build(E):
    rnd = random.Random(11)
    T.sky_dome(E, 'sky', [(0.0, '#0e1c5a'), (0.3, '#0a1448'), (1.0, '#040a2a')], radius=3000, low=-1.4)
    # (the cloud sea is weather, ray marched in the web app: render/stormsky.ts, Effects.cloudSea)
    # the streaks: a tube round his way up through the clouds, from far below to the cloud tops
    img = streak_texture()
    E.mat('streaks', color='#ffffff', image=img, unlit=True, double_sided=True)
    tex = next(n for n in E.mats['streaks'][0].node_tree.nodes if n.type == 'TEX_IMAGE')
    tex.interpolation = 'Linear'
    import bmesh
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    R, z0, z1, n = 7.0, -140.0, -12.0, 32
    ring0 = [bm.verts.new((R * math.cos(2 * math.pi * i / n), R * math.sin(2 * math.pi * i / n), z0)) for i in range(n + 1)]
    ring1 = [bm.verts.new((R * math.cos(2 * math.pi * i / n), R * math.sin(2 * math.pi * i / n), z1)) for i in range(n + 1)]
    for i in range(n):
        f = bm.faces.new((ring0[i], ring0[i + 1], ring1[i + 1], ring1[i]))
        for l, (u, v) in zip(f.loops, ((i, 0), (i + 1, 0), (i + 1, 1), (i, 1))):
            l[uvl].uv = (u / n * 2, v * 3)
    T.obj(E, 'streaks', bm, 'streaks', smooth=True)
    aura(E)
    E.marker('at_rise', (0, 0, -60))
    E.marker('at_top', (0, 0, 10))


def aura_texture():
    """The fight close-ups' ground (aSEQ14, aSEQ16): saturated blue, torn by jagged pale-blue strokes of
    wind, as if the air itself were charged. Painted procedurally, flat tones."""
    W, H = 2048, 512
    rnd = np.random.default_rng(21)
    col = np.zeros((H, W, 3))
    col[:] = T.rgb('#0a1a8a')
    ys, xs = np.mgrid[0:H, 0:W]
    n = T.warped(W, H, 4, 5, warp=1.6, octaves=3)
    # big strokes: bands of the warped noise
    band = np.abs(np.sin(n * 7.0 + xs / W * 4.0))
    col[band < 0.4] = T.rgb('#1a34b8')
    col[band < 0.14] = T.rgb('#3a5ae0')
    # dark hollows
    col[n < 0.3] = T.rgb('#081478')
    return T.image('t_aura', col)


def aura(E):
    img = aura_texture()
    E.mat('aura', color='#ffffff', image=img, unlit=True, double_sided=True)
    tex = next(n for n in E.mats['aura'][0].node_tree.nodes if n.type == 'TEX_IMAGE')
    tex.interpolation = 'Linear'
    import bmesh
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    R, n, rings = 30.0, 40, 12
    grid = []
    for j in range(rings + 1):
        e = -math.pi / 2 + math.pi * j / rings
        grid.append([bm.verts.new((500 + R * math.cos(e) * math.cos(2 * math.pi * i / n), R * math.cos(e) * math.sin(2 * math.pi * i / n), R * math.sin(e))) for i in range(n + 1)])
    for j in range(rings):
        for i in range(n):
            f = bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
            for l, (u, v) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                l[uvl].uv = (u / n * 2, v / rings)
    T.obj(E, 'aura', bm, 'aura', smooth=False)
    E.marker('at_aura', (500, 0, -1.6))
