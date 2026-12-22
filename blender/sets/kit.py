"""Materials and pieces the sets share: the blue night of 2035.

The paintings are blue-grey and violet at night with one warm light in them (the door lamp, the neon).
Albedos here are the colours a lamp would show; the shots' light brings them down to the night.
"""
import math
import random

from core3d import masonry as B
from core3d import surface as U
from core3d.rig import V


def materials(E):
    """Cel-shaded since the second version: the painted, flat materials of sets/toonkit.py."""
    from sets import toonkit
    return toonkit.toon_kit(E)


def materials_photo(E):
    E.mat('stucco', tile=5.0, **U.stucco('s_stucco_blue', tile=5.0, base='#6a7494', light='#8a96b8', stain='#2a2c44', seed=17, bare=0.12,
                                         under=('#585a78', '#44465e')))
    E.mat('stucco_dark', tile=5.0, **U.stucco('s_stucco_dark', tile=5.0, base='#454a66', light='#5c6484', stain='#1a1a2c', seed=19, bare=0.35,
                                              under=('#3a3a52', '#2c2c40')))
    E.mat('masonry', tile=3.0, **U.masonry('s_masonry_blue', tile=3.0, stone=('#5c6280', '#4c5270', '#6a7090', '#40445e', '#565c7a'), mortar='#1c1c2c',
                                           seed=11, nx=7, ny=11, burnt=0.2))
    E.mat('dressed', tile=1.5, **U.dressed('s_dressed_blue', tile=1.5, base='#7a84a4', dark='#383c58', seed=21))
    E.mat('flags', tile=3.0, **U.flags('s_flags_blue', tile=3.0, stone='#5a6078', dark='#2c2e42', seed=5))
    E.mat('concrete', tile=4.0, **U.flags('s_concrete', tile=4.0, stone='#4c5068', dark='#24263a', seed=9, nx=2, ny=2))
    E.mat('fence', tile=1.6, **U.wood('s_fence', tile=1.6, base='#8a4030', dark='#2a0e0a', seed=29, n=6, vertical=True, gap=0.012, paint='#9a4434', wear=0.6))
    E.mat('board', tile=1.2, **U.wood('s_board', tile=1.2, base='#7a5434', seed=32, n=5, vertical=False))
    E.mat('door', tile=1.2, **U.metal('s_door', tile=1.2, base='#b89a40', rust='#6a3a14', seed=33, amount=0.3, ribs=0))
    E.mat('barrel', tile=1.4, **U.metal('s_barrel', base='#8a8a3a', rust='#5a3416', seed=36, amount=0.35))
    E.mat('steel', tile=1.4, **U.metal('s_steel', base='#3a4258', rust='#4a2c18', seed=38, amount=0.4))
    E.mat('rubber', tile=0.6, **U.rubber(base='#1a1c26'))
    E.mat('pipe', color='#5a6684', metallic=0.7, roughness=0.45)
    E.mat('iron', color='#15141c', metallic=0.6, roughness=0.6)
    E.mat('void', color='#04040a', roughness=1.0)
    E.mat('cable', color='#08080c', roughness=0.8)
    E.mat('crate', tile=1.0, **U.wood('s_crate', tile=1.0, base='#8a6a40', seed=41, n=4, vertical=False))
    E.mat('cardboard', color='#8a6a44', roughness=0.95)
    E.mat('lamp_glow', color='#ffe6a0', emission='#ffd870', strength=6.0, unlit=True)
    E.mat('window_lit', color='#ffcc80', emission='#ffb860', strength=3.0, unlit=True)


def barrel(E, c, r=0.3, h=0.88, mat='barrel', lid=True):
    x, y, z = c
    E.cyl((x, y, z), (x, y, z + h), r, mat, segs=18)
    for k in (0.18, 0.5, 0.82):
        E.torus((x, y, z + h * k), r + 0.004, 0.012, 'iron', segs=24, rsegs=4)
    if lid:
        E.cyl((x, y, z + h), (x, y, z + h + 0.02), r * 0.98, 'iron', segs=18)


def tyre_stack(E, c, n, rnd):
    x, y, z = c
    for i in range(n):
        B.tyre(E, (x + rnd.uniform(-0.05, 0.05), y + rnd.uniform(-0.05, 0.05), z + 0.12 + i * 0.235), rnd, mat='rubber')


def crate(E, c, s, rot=0.0, mat='crate'):
    E.box((c[0], c[1], c[2] + s / 2), (s, s, s), mat, rot=(0, 0, rot))


def porthole(E, c, r, y_face, depth=0.25):
    """A round vent in a wall facing -y: a deep ring of stone, dark inside, three slats across."""
    x, _, z = c
    # (gSEQ4_LAYER1: the ring is as dark as the wall, a shade lighter on its lower lip - not pale stone)
    # (round 8: taller than wide; behind it the wall goes on in the dark, crossed by slats that hang loose in it)
    hi = 1.22
    n = 30
    P = lambda a, k=1.0: (x + r * k * math.cos(a), z + r * k * hi * math.sin(a))
    for i in range(n):
        (x0, z0), (x1, z1) = P(math.tau * i / n), P(math.tau * (i + 1) / n)
        E.cyl((x0, y_face - 0.03, z0), (x1, y_face - 0.03, z1), 0.062, 'dressed' if z0 < z - 0.35 * r else 'stucco', segs=8)
        (x0, z0), (x1, z1) = P(math.tau * i / n, 0.97), P(math.tau * (i + 1) / n, 0.97)
        E.quad([(x, y_face - 0.012, z), (x0, y_face - 0.012, z0), (x1, y_face - 0.012, z1), (x1, y_face - 0.012, z1)], 'iron', double=True)
    for k, a in ((-0.62, 4), (-0.28, -7), (0.10, 3), (0.42, 9), (0.70, -3)):
        E.box((x, y_face - 0.035, z + k * r * hi), (2 * r * math.sqrt(max(0.0, 1 - k * k)) - 0.05, 0.03, 0.10), 'stucco', rot=(24, a, 0))


def sewer_arch(E, cx, y_face, w, h):
    """A low arched opening at the foot of a wall with a grating of bars."""
    E.box((cx, y_face + 0.1, h / 2), (w, 0.2, h), 'void', solid=False)
    for i in range(9):
        x = cx - w / 2 + w * (i + 0.5) / 9
        E.cyl((x, y_face - 0.02, 0), (x, y_face - 0.02, h * (1 - ((x - cx) / (w / 2)) ** 2 * 0.35)), 0.022, 'iron', segs=6)
    E.torus((cx, y_face - 0.05, 0), w / 2 + 0.06, 0.08, 'dressed', axis=(0, 1, 0), segs=24, rsegs=6)


def drainpipe(E, x, y, z0, z1, r=0.07):
    E.cyl((x, y, z0 + 0.25), (x, y, z1), r, 'pipe', segs=10)
    E.cyl((x, y, z0 + 0.25), (x, y - 0.25, z0 + 0.05), r, 'pipe', segs=10)
    for z in range(int(z0 + 1), int(z1), 2):
        E.cyl((x, y + 0.02, z), (x, y + 0.02, z + 0.06), r + 0.015, 'iron', segs=10)


def cityscape(E, x0, x1, y0, rows=((30, 45, 8, 22), (50, 80, 15, 40), (90, 140, 25, 70)), seed=1, sign=1):
    """The city beyond, rows of blocks with a few lit windows; the haze of the shots does the rest."""
    rnd = random.Random(seed)
    for k, (d0, d1, h0, h1) in enumerate(rows):
        m = f'city{k}'
        if m not in E.mats:
            t = (8.0, 11.0, 15.0)[k]
            E.mat(m, tile=t, strength=0.8, **U.city(f's_city{k}', tile=t, wall=('#2a3050', '#232846', '#1c2040')[k], dark=('#121628', '#0e1222', '#0a0c1a')[k],
                                                    window='#0a0c18', lit='#a8c0ff', seed=70 + k, nx=(6, 8, 12)[k], ny=(5, 7, 10)[k], share=0.06))
        x = x0 + rnd.uniform(0, 5)
        while x < x1:
            w = rnd.uniform(5, 12) * (1 + 0.4 * k)
            if rnd.random() < 0.2:
                x += w * 0.5
                continue
            y, h, dp = y0 + sign * rnd.uniform(d0, d1), rnd.uniform(h0, h1), rnd.uniform(5, 10)
            E.box_mm((x, min(y, y + sign * dp), -2), (x + w, max(y, y + sign * dp), h), m, solid=False)
            if rnd.random() < 0.25:                                      # a spire, an antenna
                E.cyl((x + w / 2, y + sign * dp / 2, h), (x + w / 2, y + sign * dp / 2, h + rnd.uniform(4, 14)), 0.25 + 0.2 * k, m, segs=6)
            x += w + rnd.uniform(0.5, 3)
