"""The street - the city at night, where the chase begins. All of it modelled.

From the three layers of gSEQ3, which scroll up at three speeds while the camera cranes down from the roofs
to the street (near 315 rows, middle 234, far 86: a crane of 13 m with the middle layer at 14 m and the far
at 36 m and beyond). The composition at the bottom of the crane (the 1996 frame at 50 s):

- right of centre, 10 m away, a street lamp on a tall post with signs (an arrow, a red pennant) and a
  floodlight head, its light a white pool on the ground; from its foot a pipe runs to the bottom right;
- behind it the corner of a tenement, its ground floor rounded at the corner and lit pink by the neon
  WILDHOUSE above an arched door; above, dark floors with windows and a fire escape, a washing line strung
  across the street at the top;
- left, 14 m away, an overpass on a pillar spans the street, round lamps on its deck, cables hanging below;
- through it the ruined city in fog, light falling in shafts; a lamp, a wrecked red car on the road;
- in front, mounds of purple cobbles and rubble.

The street runs along +y away from the camera; the kid comes up it from the car, the mutant after him.
"""
import math
import os
import random

import bmesh
import bpy

from core3d import masonry as B
from sets import cars
from sets import toonkit as T

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TITLE = 'The street'
PAINTINGS = ['gSEQ3_LAYER1', 'gSEQ3_LAYER2', 'gSEQ3_LAYER3']

FRONT = 10.0      # the tenement's front wall (with the neon) is at y = FRONT, its corner at x = CORNER
CORNER = 2.5


def smooth01(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def ground(x, y):
    """Height of the street's ground. The bar stands on the top of a hill; to the left the ground slopes gently away from it, all of it in
    our sight, and beyond it lies the crest of the road twenty metres off, where the wreck is. From the crest the road runs on DOWN
    the hill to the city, the lamps along it (gSEQ3_LAYER2: the road falls away nine centimetres a metre, just under our line of sight).
    Read from aSEQ3_CHASE: the two come up over the crest beside the wreck and run down over the slope towards us, whole, their
    shadows under them; behind the slabs in front they are gone, and come up over the edge of the hill top head first. Two hollows
    hide them, both out of our sight: one behind the crest, one behind the slabs. (Until round 22 all of the left was a pit six metres
    deep; the boy ran at the bottom of it. The same function is in apps/web/src/shots/city.ts.)"""
    t = -(x + 0.8) * 0.92 + (y - 6.3) * 0.39          # metres beyond the edge of the hill top
    h = -1.45 * smooth01(8.0, 20.5, y) - 0.083 * max(0.0, y - 20.5)
    h -= 0.95 * smooth01(0.0, 7.0, t) * (1 - smooth01(12.5, 20.0, y))
    h -= 2.5 * smooth01(0.15, 1.9, t) * (1 - smooth01(7.4, 9.2, y))
    h -= 3.2 * (1 - smooth01(-8.4, -7.2, x)) * smooth01(21.0, 24.0, y) * (1 - smooth01(26.0, 30.0, y))
    return h


def materials(E):
    # The colours are the paintings', counted (gSEQ3_LAYER1: the tenement #000b1b and #00000b, its lit foot
    # #372f4b and #2f2343, the mounds #27132f; LAYER2: one navy #000b2f with #001337 on its edges; LAYER3: the sky
    # #071f43, silhouettes #072347 to #1f375b paler with distance, the plume of light #2b3f5f). What is written
    # here is what shows as that (tools/look/paint.py). The big dark shapes are unlit: a silhouette of 1996 is
    # one flat tone whatever light is near it.
    # What the lamps light (`lit_`): painted as it looks in full light; what it shows in the dark is a share of that,
    # its own for each (apps/web/src/render/sets.ts, LAMPLIT). The pools and the cones are light, nothing is drawn.
    T.painted(E, 'lit_cobble', '#c9bccf', dark='#a99ab8', light='#d8d0dc', tile=3, scale=6, seed=2, amount=0.8)
    T.painted(E, 'lit_road', '#cfceda', dark='#b0aec4', light='#dcdbe4', tile=5, scale=4, seed=4, amount=0.7)
    T.painted(E, 'lit_top', '#cfceda', dark='#b0aec4', light='#dcdbe4', tile=5, scale=4, seed=4, amount=0.7)
    T.painted(E, 'lit_pave', '#6d6380', dark='#5f5672', light='#776c8a', tile=5, scale=4, seed=14, amount=0.6)
    T.painted(E, 'lit_wall', '#8f8499', dark='#7f7791', light='#9a90a4', tile=8, scale=3, seed=6, amount=0.7, streaks=0.3)
    T.painted(E, 'lit_plinth', '#7c5c80', dark='#6f5277', light='#866a8c', tile=5, scale=4, seed=16, amount=0.7)
    T.painted(E, 'lit_leaf', '#8f8899', dark='#857b92', light='#98929f', tile=3, scale=2, seed=17, amount=0.4)
    T.flat(E, 'lit_leaf2', '#a7a7b4')
    T.flat(E, 'lit_frame', '#8d8aa0')
    T.flat(E, 'lit_reveal', '#4a4a68')
    T.flat(E, 'lit_kerb', '#6f86a4')               # (the face of the kerb, blue-grey)
    T.painted(E, 'lit_cobble_side', '#83517c', dark='#744770', light='#8c5a84', tile=3, scale=6, seed=3, amount=0.6)
    T.flat(E, 'lit_paper', '#d9cfe0', double=True)
    T.flat(E, 'lit_rubble', '#4a4668')
    T.flat(E, 'lit_line', '#3e3a55')
    T.flat(E, 'lit_box', '#8d8aa0')
    T.flat(E, 'glass_bridge', '#4f6f9c', double=True)
    T.flat(E, 'glass_edge', '#8fa6c4', unlit=True, double=True)
    T.flat(E, 'car_rust', '#805a50', unlit=True)
    T.painted(E, 'tenement', '#00415f', dark='#000041', light='#104a6a', tile=6, scale=3, seed=7, amount=0.5, streaks=0.3, unlit=True)
    T.painted(E, 'ruin', '#003a86', dark='#00317a', light='#00498c', tile=10, scale=3, seed=9, amount=0.5, unlit=True)
    T.flat(E, 'ruin_far', '#4c7596', unlit=True)
    T.flat(E, 'ruin_mid', '#356a8d', unlit=True)
    T.flat(E, 'hill_post', '#0a4a78', unlit=True)
    T.flat(E, 'hill_pale', '#5a7ea4', unlit=True)
    E.mat('plume', color='#ffffff', image=glow_image(), unlit=True, roughness=1.0)
    T.painted(E, 'haze_ground', '#3a6a8e', dark='#356a8d', light='#5a7a9a', tile=90, scale=4, seed=21, amount=0.9, posterize=3, unlit=True)
    T.flat(E, 'haze_near', '#527397', unlit=True)
    T.painted(E, 'concrete', '#003a86', dark='#00317a', light='#00498c', tile=4, scale=4, seed=11, amount=0.5, unlit=True)
    T.flat(E, 'metal', '#00527f', unlit=True)
    T.flat(E, 'lit_post', '#d6d2de')       # (white in the lamp's own light)
    T.flat(E, 'dark', '#0a0a18')
    T.flat(E, 'sign_red', '#d02050')
    T.flat(E, 'sign_box', '#944a73', unlit=True)       # (the sign's panel: dark red, #4f0f2b)
    T.flat(E, 'sign_board', '#8e4468', unlit=True)
    T.flat(E, 'car', '#94493c', unlit=True)
    T.flat(E, 'car_shade', '#00003e', unlit=True)
    T.flat(E, 'car_glass', '#1c1c38')
    T.flat(E, 'car_dark', '#0c0c1c')
    T.flat(E, 'car_hub', '#6a6e88')
    T.flat(E, 'car_lamp', '#c8c8a0')
    T.flat(E, 'car_tail', '#7a1418')
    T.flat(E, 'car_bar_red', '#a01820')
    T.flat(E, 'car_bar_blue', '#2030a0')
    T.flat(E, 'tyre', '#0e0e1c')
    T.flat(E, 'cable', '#00003a', unlit=True)
    T.flat(E, 'lit_pipe', '#cfc6d6')
    T.flat(E, 'cloth', '#00003a', unlit=True)
    T.flat(E, 'win_lit', '#e8c060', unlit=True)
    T.flat(E, 'win_cold', '#8ab0e0', unlit=True)
    # the neon: three lengths of tube on circuits of their own (Wil, dho, rse), the frame round them, and the
    # strip over the door; the shots flicker them one by one (shots/city.ts)
    for part in ('a', 'b', 'c', 'frame', 'door'):
        T.flat(E, f'unlit_neon_{part}', '#ff3cb4', unlit=True)
    T.flat(E, 'unlit_lamp', '#f0f4ff', unlit=True)
    T.flat(E, 'unlit_lamp_y', '#ffe0a0', unlit=True)
    T.flat(E, 'shaft_lamp', '#9fa8d8', unlit=True, double=True)
    T.flat(E, 'shaft_lamp_far', '#6f8fc8', unlit=True, double=True)


def build(E):
    materials(E)
    rnd = random.Random(5)
    T.sky_dome(E, 'sky', [(0.0, '#3d6c8f'), (0.12, '#35658a'), (0.6, '#35658a'), (1.0, '#2c5c80')], radius=3000)     # (round 6: counted again, the sky is #00183c - it showed #0c2858)
    #     # shows as #071f43: one flat navy, as painted

    # --- the ground: the road up the middle, cobbles, the mounds in front
    xs = [-70 + 2.0 * i for i in range(28)] + [-14 + 0.4 * i for i in range(46)] + [4.4 + 2.0 * i for i in range(20)]
    ys = [-10 + 1.0 * i for i in range(12)] + [2 + 0.4 * i for i in range(51)]
    # (gSEQ3_LAYER1: the hill top before us is nearly black; LAYER2: the slope beyond it navy. Its edge is where the one ends)
    top = lambda x, y: -(x + 0.8) * 0.92 + (y - 6.3) * 0.39 < 0.15
    skin(E, 'road', xs, ys, 'lit_road', lambda x, y: (x / 8.0, y / 8.0), pick=lambda x, y: not top(x, y))
    skin(E, 'hilltop', xs, ys, 'lit_top', lambda x, y: (x / 8.0, y / 8.0), pick=top)
    # over the crest: down the hill, into the haze of the city; past 90 m it is the far city's own ground, which the
    # app leans with the city while the camera comes down (Sets.tiltFar)
    E.mat('haze_slope', color='#ffffff', image=slope_image(), unlit=True, roughness=1.0)
    skin(E, 'slope', [-70 + 5 * i for i in range(11)] + [-15 + 0.8 * i for i in range(20)] + [5 * i for i in range(1, 16)], [22 + 0.5 * i for i in range(20)] + [32 + 2 * i for i in range(30)], 'haze_slope', lambda x, y: (x / 90.0, (y - 22) / 68.0 * 0.98 + 0.01))
    far = lambda x, y: ground(-40, 90) - 0.083 * min(y - 90, 175) - 0.0 * x
    skin(E, 'land', [-420 + 40 * i for i in range(23)], [90, 110, 135, 165, 200, 240, 265, 300, 400, 600, 900], 'haze_ground', lambda x, y: (x / 90.0, y / 360.0), far)
    for k in range(60):
        x, y = rnd.uniform(-9, 9), rnd.uniform(-1, 9)
        if abs(x - 2.2) < 1.8 and y > 7:
            continue
        for _ in range(27):
            rnd.random()              # (stones lay here, sunk in the road and hardly seen: `litter` puts down those of the painting)
    kerbs(E)
    litter(E)
    tenement(E, rnd)
    lamp_post(E, (2.2, 9.6, 0))
    # the pipe that has come down from the wall: from the foot of the lamp, where it is white, out to the bottom right
    # (Round 21: laid down along the painting, straight at us and steeper across the picture)
    way = [(*on_screen(1690, 205, 0.30), 0.30), (*on_screen(1795, 325, 0.22), 0.22), (*on_screen(1925, 470, 0.18), 0.18), (*on_screen(2060, 640, 0.16), 0.16)]
    for n, (a, b) in enumerate(zip(way, way[1:])):
        m = 'lit_pipe'
        E.cyl(a, b, 0.105, m, segs=14)
        q = [a[k] + (b[k] - a[k]) * 0.94 for k in range(3)]
        E.cyl(q, b, 0.14, m, segs=14)                                 # its flanges
    E.sphere(way[2], 0.145, 'lit_pipe', segs=(12, 8))
    E.cyl(way[2], (*on_screen(2085, 512, 0.14), 0.14), 0.10, 'lit_pipe', segs=12)              # (the branch that is broken off)
    overpass(E, rnd)
    middle(E, rnd)
    ruins(E, rnd)

    # --- lights (the shots switch the lamp; the neon is pink, the street lamp white)
    E.light((CORNER + 3.5, FRONT - 1.5, 5.0), color='#ff3a8a', intensity=30.0, range_=12.0, name='lamp_neon')
    # (where the street lamp's light is: out in front of the wall beside the post, so its dome falls on the wall
    # round the corner and the door, and its pool on the ground at the post's foot)
    E.light((CORNER + 0.9, FRONT - 1.3, 3.6), color='#d0c0ff', intensity=40.0, range_=9.0, name='lamp_street')

    E.marker('lamp_head', (1.15, 9.33, 4.60))
    E.marker('lamp_pool', (1.62, 7.75, 0.0))
    E.marker('wall_head', (1.5, 7.0, 7.1))
    E.marker('wall_pool', (3.75, 10.0, 2.5))
    # --- marks: the crane from the roofs to the street, the path of the chase
    # (the camera comes down without tilting; the far city's turn is made by turning the far city, Sets.tiltFar)
    E.marker('cam_top', (0.0, 0.0, 14.0), 55)
    E.marker('look_top', (1.0, 30.0, 18.2))
    E.marker('cam_street', (0.0, 0.0, 1.2), 55)
    E.marker('look_street', (1.0, 30.0, 5.4))
    E.marker('chase_far', (-6.0, 22.0, 0.0))
    E.marker('chase_turn', (-1.5, 6.0, 0.0))
    E.marker('chase_near', (6.0, 3.0, 0.0))


def on_screen(X, Y, z=0.0):
    """Where on the flat top of the hill, ``z`` up, a spot of gSEQ3_LAYER1 lies: X 0..2560 across the screen, Y 0..640 its lower
    third, eight to a pixel of 1996 (through `cam_street`, the last picture of the crane)."""
    sx, sy = (X / 1280 - 1) * 0.6942, (1 - 2 * (640 + Y / 2) / 960) * 0.5206
    f, r, u = (0.0330, 0.9898, 0.1386), (0.9994, -0.0333, 0.0), (-0.0046, -0.1385, 0.9903)
    d = [f[i] + r[i] * sx + u[i] * sy for i in range(3)]
    t = (z - 1.2) / d[2]
    return d[0] * t, d[1] * t


def slab(E, name, top, z0, z1, mat, side, soft=0.05):
    """A slab with an upright, rounded edge: ``top`` its outline, seen from above, anticlockwise."""
    n = len(top)
    in_ = []
    for i in range(n):
        a, b, c = top[i - 1], top[i], top[(i + 1) % n]
        d1, d2 = (b[0] - a[0], b[1] - a[1]), (c[0] - b[0], c[1] - b[1])
        l1, l2 = math.hypot(*d1) or 1, math.hypot(*d2) or 1
        nx, ny = -(d1[1] / l1 + d2[1] / l2), d1[0] / l1 + d2[0] / l2
        l = math.hypot(nx, ny) or 1
        in_.append((nx / l, ny / l))
    ring = lambda o, z: [(p[0] + m[0] * o, p[1] + m[1] * o, z) for p, m in zip(top, in_)]
    rows = [ring(0.0, z0), ring(0.0, z1 - soft), ring(soft * 0.3, z1 - soft * 0.3), ring(soft, z1)]
    for m, k, cap in ((side, (0, 1, 2), False), (mat, (2, 3), True)):
        bm = bmesh.new()
        uv = bm.loops.layers.uv.new('UVMap')
        vs = [[bm.verts.new(p) for p in rows[i]] for i in k]
        for a, b in zip(vs, vs[1:]):
            for i in range(n):
                bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
        if cap:
            bm.faces.new(vs[-1])
        for fc in bm.faces:
            for lp in fc.loops:
                lp[uv].uv = (lp.vert.co.x / 3, lp.vert.co.y / 3 + lp.vert.co.z / 3)
        T.obj(E, f'{name}_{"top" if cap else "side"}', bm, m, smooth=False)


def kerbs(E):
    """The pavements on both sides of the road (gSEQ3_LAYER1). Along the bar, at the foot of the lamp, a step up with a pale stone edge
    and its face in blue shadow; at the left, before us, what is left of the other one: two great slabs, one behind the other, broken off
    round where the road goes down."""
    H = 0.17
    # the bar's side: the edge runs across the picture, bends round the corner of the house and goes on down the hill beside it
    edge = [(14.0, 9.12), (5.2, 9.16), (2.5, 9.20), (1.75, 9.28), (1.42, 9.45), (1.30, 9.8), (1.34, 11.2)]
    slab(E, 'kerb_bar', [(14.0, 10.6), (2.6, 11.2)] + edge[::-1], -0.6, H, 'lit_pave', 'lit_kerb', soft=0.045)
    # its joints, and the stone's own line behind the edge
    for x in [1.7 + 1.15 * i for i in range(9)]:
        E.box((x + 0.9, 9.31 - 0.007 * (x - 1.6), H + 0.001), (0.022, 0.20, 0.004), 'lit_line')
        E.box((x + 0.9, 9.185 - 0.007 * (x - 1.6), H * 0.45), (0.022, 0.012, H * 0.8), 'lit_line')
    for (x0, y0), (x1, y1) in zip(edge, edge[1:-1]):
        a = math.atan2(y1 - y0, x1 - x0)
        nx, ny = math.sin(a), -math.cos(a)
        w, l = 0.012, math.hypot(x1 - x0, y1 - y0)
        E.box(((x0 + x1) / 2 + nx * 0.18, (y0 + y1) / 2 + ny * 0.18, H + 0.001), (l, 2 * w, 0.004), 'lit_line', rot=(0, 0, math.degrees(a)))
    # the left side: read off the painting, the edge first
    z = 0.26
    far = [(340, 485), (480, 425), (620, 370), (740, 324), (790, 312), (832, 322), (858, 345), (874, 380), (878, 412), (866, 446), (838, 474), (780, 520)]
    near = [(-400, 760), (70, 580), (180, 530), (290, 492), (420, 484), (560, 486), (700, 492), (820, 506), (930, 534), (1030, 566), (1120, 600), (1260, 680), (1500, 860)]
    P = [on_screen(*p, z) for p in far]
    slab(E, 'kerb_far', [P[0], (P[0][0] + 0.6, P[0][1] - 1.6)] + P[1:][::-1], -2.6, z, 'lit_cobble', 'lit_cobble_side', soft=0.09)
    z = 0.30
    P = [on_screen(*p, z) for p in near]
    slab(E, 'kerb_near', [(P[0][0] - 1.5, -1.0), (P[-1][0] + 0.2, -1.0)] + P[::-1], -2.6, z, 'lit_cobble', 'lit_cobble_side', soft=0.09)


def litter(E):
    """What lies about (gSEQ3_LAYER1): newspaper, torn sheets, stones that have come down from the front of the house, chips and dark flat
    rubble at the right, a can or two. Each where the painting has it."""
    r = random.Random(41)

    def paper(X, Y, w, d, a, z=0.0, mat='lit_paper', crumple=0.09):
        x, y = on_screen(X, Y, z)
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        N, K = 5, 4
        g = [[None] * (K + 1) for _ in range(N + 1)]
        for i in range(N + 1):
            for j in range(K + 1):
                u, v = (i / N - 0.5) * w, (j / K - 0.5) * d
                rag = 0.10 if i in (0, N) or j in (0, K) else 0.03
                u, v = u + r.uniform(-rag, rag) * w * 0.7, v + r.uniform(-rag, rag) * d
                g[i][j] = (x + u * ca - v * sa, y + u * sa + v * ca, z + 0.012 + 0.38 * crumple * r.random() ** 2)
        for i in range(N):
            for j in range(K):
                if (i, j) in ((0, 0), (N - 1, K - 1)) and r.random() < 0.7:
                    continue
                E.quad([g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]], mat, double=True)

    paper(1010, 388, 0.62, 0.40, -14, crumple=0.17)                                    # the newspaper, open
    paper(965, 362, 0.34, 0.28, 24, crumple=0.13)
    paper(1078, 317, 0.20, 0.13, 8)
    paper(700, 402, 0.26, 0.15, -10, 0.262, 'lit_paper')                              # on the slabs
    paper(430, 548, 0.11, 0.09, 30, 0.302, crumple=0.10)
    paper(545, 542, 0.08, 0.05, -12, 0.302)
    paper(1990, 254, 0.42, 0.26, 12)
    paper(1985, 328, 0.26, 0.18, -20)
    paper(2405, 440, 0.24, 0.14, 5, crumple=0.05)
    paper(2335, 292, 0.16, 0.10, 0)
    paper(1330, 470, 0.20, 0.13, 35, crumple=0.05)
    # the stones: a great flat one, two against the wall at the right, and small ones
    for X, Y, w, h, z in ((2235, 372, 0.88, 0.26, 0), (2335, 178, 0.62, 0.36, 0.17), (2525, 206, 0.62, 0.40, 0.0), (2060, 340, 0.16, 0.09, 0), (1165, 330, 0.09, 0.06, 0), (2150, 235, 0.30, 0.16, 0.0)):
        x, y = on_screen(X, Y, z)
        B.boulder(E, (x, y, z), (w, w * 0.62, h), 'lit_cobble', r, n=13, sink=0.10)
    # dark, flat rubble at the right and here and there on the road
    for n in range(46):
        X, Y = (r.uniform(1980, 2700), r.uniform(215, 480)) if n < 32 else (r.uniform(950, 1700), r.uniform(330, 600))
        x, y = on_screen(X, Y)
        w = r.uniform(0.07, 0.30) * (1.0 if n < 32 else 0.6)
        B.boulder(E, (x, y, 0.0), (w * 1.5, w, w * 0.34), 'lit_rubble', r, n=9, sink=0.15)
    for n in range(26):
        x, y = on_screen(r.uniform(900, 2560), r.uniform(230, 620))
        w = r.uniform(0.025, 0.07)
        B.boulder(E, (x, y, 0.0), (w * 1.3, w, w * 0.6), 'lit_cobble', r, n=8, sink=0.1)
    # two cans
    for X, Y, a in ((1255, 392, 25), (2130, 455, -40)):
        x, y = on_screen(X, Y)
        dx, dy = 0.075 * math.cos(math.radians(a)), 0.075 * math.sin(math.radians(a))
        E.cyl((x - dx, y - dy, 0.04), (x + dx, y + dy, 0.04), 0.038, 'lit_pipe', segs=12)


def skin(E, name, xs, ys, mat, uv, height=None, pick=None):
    """One smooth skin of ground over a grid."""
    bm = bmesh.new()
    luv = bm.loops.layers.uv.new('UVMap')
    grid = [[bm.verts.new((x, y, (height or ground)(x, y))) for y in ys] for x in xs]
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            if pick and not pick((xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2):
                continue
            f = bm.faces.new([grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]])
            for lp in f.loops:
                lp[luv].uv = uv(lp.vert.co.x, lp.vert.co.y)
    for v in [v for v in bm.verts if not v.link_faces]:
        bm.verts.remove(v)
    T.obj(E, name, bm, mat, smooth=True)


def slope_image():
    """The hillside beyond the crest: the street's own dark blue, paler and paler into the haze."""
    import numpy as np
    W, H = 256, 512
    v = np.linspace(0, 1, H)[:, None]
    n = T.noise(W, H, 5, 77)
    k = np.clip(v ** 0.75 + 0.16 * (n - 0.5), 0, 1)[..., None]
    return T.image('t_slope', T.rgb('#003078') * (1 - k) + T.rgb('#3a6a8e') * k)


def tenement(E, rnd):
    x0, x1 = CORNER, 26.0
    y0, y1 = FRONT, 30.0
    # ground floor, rounded at the corner, lit pink
    r = 1.6
    G = 8.0      # the ground floor is tall: a shop front, the neon on it
    # (the wall is one mauve render; the lamps on the post light a dome of it, the rest is night)
    E.box(((x0 + x1) / 2, (y0 + y1) / 2 + 0.05, G / 2), (x1 - x0, y1 - y0, G), 'tenement')
    bm = bmesh.new()                                                  # (its face in small squares, so that light falls evenly)
    luv = bm.loops.layers.uv.new('UVMap')
    nx, nz = 46, 16
    g = [[bm.verts.new((x0 + (x1 - x0) * i / nx, y0, G * j / nz)) for j in range(nz + 1)] for i in range(nx + 1)]
    for i in range(nx):
        for j in range(nz):
            f = bm.faces.new((g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]))
            for lp in f.loops:
                lp[luv].uv = (lp.vert.co.x / 8, lp.vert.co.z / 8)
    T.obj(E, 'barwall', bm, 'lit_wall', smooth=False)
    for pts in ([(3.0, 3.0), (3.35, 3.12), (3.6, 3.4), (3.95, 3.5)], [(3.1, 6.2), (3.25, 6.5), (3.2, 6.8)], [(4.0, 1.4), (4.2, 1.9), (4.1, 2.3)], [(6.6, 1.0), (6.7, 1.7), (6.6, 2.6), (6.75, 3.3)]):       # cracks
        for a, b in zip(pts, pts[1:]):
            E.cyl((a[0], y0 - 0.004, a[1]), (b[0], y0 - 0.004, b[1]), 0.012, 'lit_line', segs=4, solid=False)
    E.box(((x0 + x1) / 2, y0 - 0.15, G + 0.1), (x1 - x0 + 0.3, 0.6, 0.3), 'concrete')        # a ledge
    # The house stands on the hill top, and the hill falls away along its side: it goes on down into the ground
    # as a footing of the same wall, to below the hollow. (It stopped at the level of its door and hung in the
    # air over the slope.)
    D = 8.0
    E.box(((x0 + x1) / 2, (y0 + y1) / 2, -D / 2), (x1 - x0, y1 - y0, D), 'tenement')
    E.box((x0 - 0.1, (y0 + r + y1) / 2, 0.0), (0.25, y1 - y0 - r, 0.5), 'concrete')          # a course where the floor is
    bar_door(E, y0, x0, x1)
    # the neon over the bar: Wildhorse in pink glass tubes, in a dark frame on the wall, the frame's left
    # edge where the picture of 1996 has it, its length the word's
    w = neon(E, (3.25, y0 - 0.42), 4.6, 1.05)
    cx, wid = 2.7 + (w + 1.1) / 2, w + 1.1
    E.box((cx, y0 - 0.2, 5.15), (wid + 0.6, 0.25, 1.75), 'sign_box')
    E.box((cx, y0 - 0.33, 5.15), (wid + 0.3, 0.03, 1.5), 'sign_box')
    E.box((cx, y0 - 0.36, 5.15), (wid, 0.02, 1.36), 'unlit_neon_frame')
    E.box((cx, y0 - 0.37, 5.15), (wid - 0.1, 0.02, 1.3), 'sign_board')
    # upper floors: dark, windows, a fire escape, up to the roof at 24 m
    E.box(((x0 + x1) / 2, (y0 + y1) / 2 + 0.3, 16.0), (x1 - x0, y1 - y0, 16.0), 'tenement')
    for fl in range(6):
        z = 9.4 + fl * 2.9
        E.box(((x0 + x1) / 2, y0 + 0.05, z - 0.65), (x1 - x0, 0.2, 0.12), 'concrete')
        for i in range(7):
            x = x0 + 1.6 + i * 2.6
            E.box((x, y0 - 0.02, z + 0.6), (1.1, 0.1, 1.5), 'dark')
        for j in range(4):
            y = y0 + 2.2 + j * 4.5
            E.box((x0 - 0.05, y + 0.3, z + 0.6), (0.1, 1.1, 1.5), 'dark')
    fire_escape(E, (x0 + 0.5, y0 - 0.9, 12.3), 4)
    # the roof: a parapet, a water tank, a satellite dish on a mast
    E.box(((x0 + x1) / 2, y0 + 0.2, 24.3), (x1 - x0, 0.4, 0.8), 'concrete')
    E.cyl((x0 + 4, y0 + 4, 24.1), (x0 + 4, y0 + 4, 27.5), 1.4, 'metal', segs=12)
    E.cyl((x0 + 9, y0 + 3, 24.1), (x0 + 9, y0 + 3, 28.5), 0.07, 'metal', segs=6)
    dish(E, (x0 + 9, y0 + 2.6, 28.6), 1.1)
    # the washing line across the street, from the tenement to the ruin opposite
    # (gSEQ3_LAYER1: it runs from the fire escape out of the left of the picture; on it a few big rags, torn - a
    # shirt, trousers, strips - not a row of pennants)
    a, b = (x0 - 0.1, y0 + 2.0, 21.0), (-17.0, 16.0, 19.4)
    B.cable(E, a, b, sag=1.6, r=0.03, mat='cable', n=16)
    for t, w0, kind in ((0.2, 0.5, 'strip'), (0.3, 0.45, 'strip'), (0.42, 1.3, 'rag'), (0.52, 0.4, 'strip'), (0.66, 1.9, 'rag'), (0.86, 2.3, 'rag')):
        x = a[0] + (b[0] - a[0]) * t
        y = a[1] + (b[1] - a[1]) * t
        z = a[2] + (b[2] - a[2]) * t - 1.6 * 4 * t * (1 - t)
        n = 1 if kind == 'strip' else 4
        for q in range(n):
            xa = x - w0 / 2 + w0 * q / n
            xb = xa + w0 / n
            h = rnd.uniform(1.4, 2.4) if kind == 'strip' else rnd.uniform(0.9, 2.2)
            h2 = h + rnd.uniform(-0.5, 0.5)
            E.quad([(xa, y, z), (xb, y, z), (xb, y, z - h2), (xa, y, z - h)], 'cloth', double=True)


def bar_door(E, y0, x0, x1):
    """The way into the Wildhorse, from gSEQ3_LAYER1 at five times its size (4.2 cm to a pixel): a plain sliding door of
    two tall leaves in a deep dark arch with round shoulders; round that a paler frame that stands out of the wall,
    round-shouldered too; on top of the frame, sunk into it, a box with a dark glass. Each leaf has a paler strip
    along the seam, a small bar across the seam at the height of a hand; no windows. A plinth of plum-coloured stone
    comes up to the frame from both sides, a barred drain in it at the left."""
    dx = 5.08

    def arch(w, h, r, n=10):
        """Counter-clockwise from the bottom left: a doorway with round shoulders"""
        pts = [(dx - w / 2, 0.0), (dx + w / 2, 0.0)]
        pts += [(dx + w / 2 - r + r * math.cos(math.pi / 2 * i / n), h - r + r * math.sin(math.pi / 2 * i / n)) for i in range(n + 1)]
        pts += [(dx - w / 2 + r - r * math.sin(math.pi / 2 * i / n), h - r + r * math.cos(math.pi / 2 * i / n)) for i in range(n + 1)]
        return pts

    def ring(out, inn, y, depth, mat):
        """What lies between two arches, standing `depth` out of the plane y"""
        o, i = out[1:] + out[:1], inn[1:] + inn[:1]                      # (from the bottom right round to the bottom left)
        for a, b, c, d in zip(o, o[1:], i, i[1:]):
            E.quad([(a[0], y - depth, a[1]), (b[0], y - depth, b[1]), (d[0], y - depth, d[1]), (c[0], y - depth, c[1])], mat)
            E.quad([(a[0], y, a[1]), (b[0], y, b[1]), (b[0], y - depth, b[1]), (a[0], y - depth, a[1])], mat, double=True)
            E.quad([(c[0], y, c[1]), (d[0], y, d[1]), (d[0], y - depth, d[1]), (c[0], y - depth, c[1])], 'lit_reveal', double=True)

    OUT, MID, IN = arch(2.06, 3.18, 0.62), arch(1.82, 3.02, 0.52), arch(1.40, 2.66, 0.30)
    ring(OUT, MID, y0, 0.34, 'lit_frame')
    ring(MID, IN, y0, 0.20, 'lit_reveal')
    T.slab(E, IN, y0 - 0.03, y0 - 0.01, 'lit_line', solid=False)
    # the leaves
    for sg in (-1, 1):
        half = [(px, pz) for px, pz in IN if (px - dx) * sg >= -1e-6]
        if sg < 0:
            pts = [(dx - 0.012, 0.03)] + [(dx - 0.012, 2.64)] + [q for q in half if q[1] > 0] + [(dx - 0.70, 0.03)]
        else:
            pts = [(dx + 0.012, 0.03), (dx + 0.70, 0.03)] + [q for q in half if q[1] > 0] + [(dx + 0.012, 2.64)]
        T.slab(E, pts, y0 - 0.075, y0 - 0.03, 'lit_leaf', solid=False)
        a, b = sorted((dx + sg * 0.016, dx + sg * 0.165))
        E.box_mm((a, y0 - 0.095, 0.03), (b, y0 - 0.07, 2.62), 'lit_leaf2')                    # the paler strip at the seam
    E.box_mm((dx + 0.185, y0 - 0.085, 0.03), (dx + 0.215, y0 - 0.07, 2.62), 'lit_reveal')        # a groove down the right leaf
    E.box_mm((dx - 0.16, y0 - 0.12, 0.80), (dx + 0.16, y0 - 0.09, 0.84), 'lit_line')             # the bar across the seam
    E.box_mm((dx - 0.02, y0 - 0.125, 0.70), (dx + 0.02, y0 - 0.09, 0.94), 'lit_line')
    # the box over it, its glass dark, the neon caught along its rim
    E.box_mm((dx - 0.64, y0 - 0.50, 2.98), (dx + 0.60, y0 - 0.02, 3.50), 'lit_box')
    E.box_mm((dx - 0.57, y0 - 0.515, 3.04), (dx + 0.53, y0 - 0.49, 3.44), 'dark')
    E.box_mm((dx - 0.60, y0 - 0.51, 3.485), (dx + 0.56, y0 - 0.48, 3.51), 'unlit_neon_door')
    E.box_mm((dx + 0.60, y0 - 0.46, 2.94), (dx + 0.80, y0 - 0.02, 3.40), 'lit_reveal')
    # the plinth, the drain in it
    for a, b in ((x0 - 0.02, dx - 1.03), (dx + 1.03, x1)):
        E.box_mm((a, y0 - 0.16, 0.0), (b, y0 + 0.05, 0.86), 'lit_plinth')
        E.box_mm((a, y0 - 0.19, 0.84), (b, y0 + 0.05, 0.89), 'lit_wall')
    gx = 3.55
    for i in range(12):
        a, b = math.pi * i / 12, math.pi * (i + 1) / 12
        E.quad([(gx, y0 - 0.165, 0.0), (gx + 0.29 * math.cos(a), y0 - 0.165, 0.27 * math.sin(a)), (gx + 0.29 * math.cos(b), y0 - 0.165, 0.27 * math.sin(b)), (gx + 0.29 * math.cos(b), y0 - 0.165, 0.27 * math.sin(b))], 'dark')
    E.torus((gx, y0 - 0.165, 0.0), 0.30, 0.025, 'lit_line', axis=(0, 1, 0), segs=24, rsegs=6)
    for i in range(5):
        x = gx - 0.2 + 0.1 * i
        E.cyl((x, y0 - 0.18, 0.0), (x, y0 - 0.18, 0.25 - 2.2 * (x - gx) ** 2), 0.016, 'lit_frame', segs=6)
    E.box_mm((dx - 1.05, y0 - 0.55, 0.0), (dx + 1.05, y0, 0.05), 'lit_plinth')                    # the sill


def fire_escape(E, c, floors):
    x, y, z = c
    for f in range(floors):
        zz = z + f * 2.9
        E.box((x, y, zz), (3.2, 1.6, 0.08), 'metal')
        E.box((x, y - 0.8, zz + 0.5), (3.2, 0.04, 0.04), 'metal')
        E.box((x, y - 0.8, zz + 0.95), (3.2, 0.04, 0.04), 'metal')
        for k in range(9):
            E.box((x - 1.6 + k * 0.4, y - 0.8, zz + 0.48), (0.03, 0.03, 0.95), 'metal')
        E.cyl((x - 1.4, y - 0.1, zz), (x + 1.2, y - 0.1, zz + 2.9), 0.05, 'metal', segs=4)


def dish(E, c, r):
    x, y, z = c
    E.sphere((x, y - 0.3, z + 0.2), r, 'metal', segs=(16, 6), rot=(70, 0, 20))
    E.cyl((x, y - 0.3, z + 0.2), (x - 0.3, y - 1.4, z + 0.7), 0.04, 'metal', segs=4)


def lamp_post(E, c):
    """The street lamp at the corner: a tall post, a flared foot, signs, a floodlight head."""
    x, y, z = c
    # a fluted foot, rings over it, the post in two lengths, dark above its lamps
    E.cyl((x, y, z), (x, y, z + 0.10), 0.27, 'lit_post', r2=0.24, segs=20)
    E.cyl((x, y, z + 0.10), (x, y, z + 0.98), 0.165, 'lit_post', segs=16)
    for k in range(12):
        a = math.tau * k / 12
        E.cyl((x + 0.17 * math.cos(a), y + 0.17 * math.sin(a), z + 0.10), (x + 0.17 * math.cos(a), y + 0.17 * math.sin(a), z + 0.95), 0.032, 'lit_post', segs=8)
    for dz, rr in ((0.98, 0.17), (1.08, 0.15), (1.17, 0.165)):
        E.torus((x, y, z + dz), rr, 0.035, 'lit_post')
    E.cyl((x, y, z + 1.0), (x, y, z + 7.9), 0.095, 'lit_post', r2=0.085, segs=14)
    E.cyl((x, y, z + 7.9), (x, y, z + 12.0), 0.08, 'metal', r2=0.06, segs=10)
    for k in range(4):
        E.torus((x, y, z + 3.0 + k * 2.4), 0.1, 0.03, 'lit_post')
    # the floodlight: an arm to the left, a wedge of a head pointing down at the street
    E.cyl((x, y, z + 4.6), (x - 0.9, y - 0.2, z + 4.9), 0.05, 'lit_post', segs=6)
    # (a big pale capsule of a head, 40 pixels long in the picture, lit underneath)
    E.box((x - 1.3, y - 0.25, z + 4.85), (1.05, 0.44, 0.34), 'lit_post', rot=(0, -12, 8))
    E.cyl((x - 1.8, y - 0.32, z + 4.74), (x - 1.84, y - 0.33, z + 4.73), 0.2, 'lit_post', segs=12)
    E.box((x - 1.3, y - 0.25, z + 4.66), (0.95, 0.36, 0.04), 'unlit_lamp', rot=(0, -12, 8))
    # a sign with an arrow under it, the red pennant over it
    E.box((x - 0.75, y - 0.1, z + 4.15), (1.0, 0.06, 0.32), 'dark')
    E.box((x - 0.75, y - 0.14, z + 4.15), (0.8, 0.02, 0.06), 'sign_red')
    # the pennant: a red triangle flying to the left
    E.quad([(x - 0.08, y - 0.14, z + 5.2), (x - 0.08, y - 0.14, z + 5.75), (x - 0.95, y - 0.16, z + 5.42), (x - 0.95, y - 0.16, z + 5.42)], 'sign_red', double=True)
    E.box((x - 0.05, y - 0.12, z + 4.7), (0.24, 0.24, 0.5), 'metal')
    # two lamps on a bracket, high: they light the wall
    for dz, L in ((7.62, 0.95), (7.22, 0.62)):
        E.cyl((x, y, z + dz - 0.1), (x - L * 0.5, y - 0.1, z + dz), 0.035, 'lit_post', segs=6)
        E.sphere((x - L * 0.78, y - 0.14, z + dz), 0.24, 'lit_post', segs=(16, 10), rot=(0, -12, 0))
        E.cyl((x - L * 0.78 - 0.02, y - 0.14, z + dz - 0.20), (x - L * 0.78 - 0.03, y - 0.14, z + dz - 0.24), 0.16, 'unlit_lamp', segs=14)
    # the light that stands in the air under the big lamp (its own small shader in render/sets.ts)
    E.cyl((x - 1.05, y - 0.27, z + 4.62), (x - 0.55, y - 1.7, z + 0.02), 0.22, 'shaft_lamp', r2=1.75, segs=48, cap=False, solid=False)
    E.smooth('shaft_lamp', False)


def neon(E, left, base, height):
    """The neon: glass tubes bent along the centre lines of the letters (tools/trace/neon.py: "Wildho" from
    the lit picture of 1996, "rse" in the same hand), `height` metres from the top of the l to the baseline,
    the first letter's left at `left`, the baseline at `base` (x, y, z)."""
    import json
    with open(os.path.join(ROOT, 'assets', 'vector', 'neon.json')) as f:
        v = json.load(f)
    x0, y0, x1, yb = v['box']
    k = height / (yb - y0)
    # three lengths of tube, each its own mesh and material: W-i-l, d-h-o, r-s-e (by where a stroke lies)
    cuts = (x0 + (x1 - x0) * 0.29, x0 + (x1 - x0) * 0.72)
    for part, lo, hi in (('a', -1e9, cuts[0]), ('b', cuts[0], cuts[1]), ('c', cuts[1], 1e9)):
        cu = bpy.data.curves.new(f'neon_{part}', 'CURVE')
        cu.dimensions = '3D'
        cu.bevel_depth = v['width'] / 2 * k
        cu.bevel_resolution = 3
        cu.use_fill_caps = True
        for line in v['lines']:
            mid = sum(px for px, _ in line) / len(line)
            if not lo <= mid < hi:
                continue
            sp = cu.splines.new('POLY')
            sp.points.add(len(line) - 1)
            for pt, (px, py) in zip(sp.points, line):
                pt.co = (left[0] + (px - x0) * k, left[1], base - (py - yb) * k, 1.0)
        ob = bpy.data.objects.new(f'neon_{part}', cu)
        bpy.context.scene.collection.objects.link(ob)
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        bpy.data.objects.remove(ob)
        me.materials.append(E.mats[f'unlit_neon_{part}'][0])
        out = bpy.data.objects.new(f'neon_{part}', me)
        bpy.context.scene.collection.objects.link(out)
        E.extra.append(out)
    return (x1 - x0) * k


def overpass(E, rnd):
    """gSEQ3_LAYER2. Where it is follows from how the layers scroll while the camera comes down 12.8 m without
    tilting: the house (LAYER1, 10 m off) 315 rows, this one 256: it is 13.4 m off. (The far city, LAYER3, 94
    rows: that is done by turning it, Sets.tiltFar.) In the picture at the end (49 s) its deck lies 28 degrees
    up, 21 rows thick, from 31 degrees left to 6 degrees right: 7.5 to 8.9 m up, from x = -8.1 to 2. Three oval
    ports in its face, cables hanging from it in loops; its underside comes down in a curve at both ends, an
    arch the far city shows through. At the left it stands on a pylon that goes up to a dish; at the right it
    runs into a dark leaning ruin against the side of the bar's house."""
    y, ya, yb = 13.4, 12.2, 14.7
    T0, C0, U0 = 8.70, 7.87, 6.45                # the top of the parapet, the floor of the capsules, the underside
    caps = ((-6.85, 1.02), (-3.62, 1.02), (-0.72, 0.98))

    def bowl(cx, hw, sg=1, n=14):
        """The rounded bottom of a capsule from its left lip to its right one"""
        d = T0 - C0
        return [(cx - hw * math.cos(math.pi * i / n) * (1 if True else 0), T0 - d * math.sin(math.pi * i / n) ** 0.55) for i in range(n + 1)]

    # the deck: its top line dips round every capsule; its right end is broken off short of the ruin
    top = []
    for cx, hw in caps:
        top += bowl(cx, hw)
    right = [(0.42, T0 - 0.55), (0.50, 7.62), (0.30, 7.44), (0.62, 7.25), (0.95, 7.36), (1.25, 7.10), (1.60, 7.22), (2.2, 7.05)]
    under = [(2.2, 4.0), (1.92, 4.2), (1.88, 4.9), (1.70, 5.5), (1.36, 6.0), (0.85, 6.32), (0.30, U0 - 0.02), (-0.9, U0 + 0.03), (-1.35, 6.42), (-1.62, 6.02), (-1.95, 5.98), (-2.2, 6.38),
             (-3.6, U0), (-5.4, U0 + 0.05), (-5.75, 6.66), (-6.1, 6.88), (-6.6, 7.02), (-7.1, 6.95), (-7.45, 6.7), (-7.62, 6.2), (-7.60, 5.4), (-7.7, 4.6), (-8.4, 4.2)]
    left = [(-8.4, T0)]
    T.slab(E, list(reversed(left + top + right + under)), ya, yb, 'concrete')
    # a ledge and a gutter along it, plates, bolts: the paler edges of the painting
    for z, h, d in ((C0 - 0.10, 0.09, 0.10), (U0 + 0.28, 0.07, 0.07)):
        E.box_mm((-8.3, ya - d, z), (0.28, ya, z + h), 'metal')
    for k in range(9):
        E.box_mm((-7.9 + k * 0.95, ya - 0.04, U0 + 0.42), (-7.86 + k * 0.95, ya, C0 - 0.16), 'metal')
    # the capsules: tubes of glass lying along the bridge, half sunk in the parapet. You look right through two of them;
    # the third is smashed, its teeth standing in the frame, splinters on the ledge
    for n, (cx, hw) in enumerate(caps):
        for yy in (ya - 0.03, yb + 0.03):                                    # the frame round the hole, front and back
            q = [(cx - hw, T0 + 0.02)] + bowl(cx, hw) + [(cx + hw, T0 + 0.02)]
            for a, b in zip(q, q[1:]):
                E.cyl((a[0], yy, a[1]), (b[0], yy, b[1]), 0.045, 'metal', segs=6)
        if n < 2:
            glass_capsule(E, cx, y, T0 - 0.42, hw - 0.05, 0.43)
        else:
            glass_teeth(E, cx, hw - 0.04, C0, T0, ya + 0.12, bowl(cx, hw - 0.04), rnd)
            glass_teeth(E, cx, hw - 0.04, C0, T0, yb - 0.12, bowl(cx, hw - 0.04), rnd)
    # iron out of the broken end
    for k in range(9):
        a = (rnd.uniform(0.25, 0.5), rnd.uniform(ya, yb), rnd.uniform(7.3, 8.1))
        c = (a[0] + rnd.uniform(0.25, 0.8), a[1] + rnd.uniform(-0.2, 0.2), a[2] + rnd.uniform(-0.45, 0.25))
        E.cyl(a, c, 0.022, 'metal', segs=5)
    # the pylon at the left: a ruined tower with blind windows, to a dish far over the bridge
    T.slab(E, [(-12.0, -8.0), (-7.62, -8.0), (-7.5, 0.0), (-7.62, 2.0), (-7.55, 4.4), (-8.05, 5.0), (-8.05, 12.0), (-8.15, 14.2), (-7.85, 14.9), (-7.2, 15.1), (-7.9, 15.5), (-8.15, 17.0),
              (-8.05, 20.5), (-8.4, 21.0), (-8.3, 22.6), (-12.0, 23.0)], y - 0.9, y + 1.6, 'concrete')
    for zc in (11.3, 12.7, 14.0, 17.6, 19.0):
        E.box_mm((-8.85, y - 0.93, zc), (-8.40, y - 0.90, zc + 0.8), 'dark')
    # its foot stands ON the slope: a broad footing, and what has come down from it heaped round it (gSEQ3_LAYER2, at the left)
    g = ground(-8.0, y - 1.0)
    T.slab(E, [(-12.0, -8.0), (-7.05, -8.0), (-7.12, g + 0.10), (-7.34, g + 0.34), (-7.60, g + 0.42), (-12.0, g + 0.42)], y - 1.25, y + 1.8, 'concrete')
    for k in range(26):
        bx, by = rnd.uniform(-11.5, -6.5), y - 1.35 - abs(rnd.gauss(0, 0.55))
        w = rnd.uniform(0.18, 0.75) * (1.0 if bx < -7.4 else 0.55)
        B.boulder(E, (bx, by, ground(bx, by)), (w * 1.3, w, w * 0.6), 'concrete' if k % 3 else 'metal', rnd, n=10, sink=0.2)
    dish(E, (-7.2, y - 0.6, 23.6), 1.3)
    E.cyl((-7.2, y - 0.9, 23.8), (-5.0, y - 1.4, 25.4), 0.05, 'metal', segs=5)
    for k in range(4):
        E.cyl((-7.6 + 0.25 * k, y - 0.7, 15.1), (-7.3 + 0.3 * k, y - 0.7, 15.1 + 0.5 * (k % 3) + 0.3), 0.03, 'metal', segs=5)
    # the ruin the bridge has broken off from: a torn edge from the ground to the top of the picture, windows in it
    T.slab(E, [(1.55, -6.0), (4.0, -6.0), (4.0, 24.0), (3.2, 24.0), (3.1, 21.4), (2.6, 21.0), (2.55, 19.4), (1.9, 19.0), (1.75, 18.1), (1.15, 17.6), (1.0, 16.4), (1.35, 15.9), (1.2, 13.2), (1.3, 11.4),
              (1.05, 9.9), (1.25, 9.0), (1.1, 8.1), (1.45, 7.3), (1.9, 7.0), (1.95, 4.2), (1.6, 3.6), (1.62, 1.0), (1.35, 0.4)], y - 0.4, y + 4.0, 'ruin')
    for xc, zc in ((1.55, 9.6), (2.1, 9.7), (1.5, 11.6), (2.15, 11.8), (2.1, 13.9), (1.6, 14.2)):
        E.box_mm((xc, y - 0.43, zc), (xc + 0.34, y - 0.40, zc + 0.75), 'dark')
    E.cyl((1.02, y, 13.6), (0.86, y, 10.2), 0.05, 'metal', segs=5)                       # a pipe torn off it
    for k in range(7):
        x = 1.3 + 0.32 * k
        z = 17.8 + 0.55 * k
        E.cyl((x, y + 0.5, z), (x + rnd.uniform(-0.15, 0.2), y + 0.5, z + rnd.uniform(0.7, 1.7)), 0.03, 'metal', segs=5)
        E.cyl((x, y + 0.5, z + 0.6), (x + 0.36, y + 0.5, z + 1.0), 0.02, 'metal', segs=4)
    # the few cables that hang under it (gSEQ3_LAYER2): two slung from the left end up to the middle, one in the right
    # arch, one from the bracket in the middle, straight down
    for a, c, sag, r in (((-7.5, 5.55), (-4.35, U0), 0.75, 0.055), ((-6.3, 5.25), (-4.85, U0), 0.35, 0.05), ((-0.35, U0), (1.85, 4.75), 0.85, 0.045)):
        B.cable(E, (a[0], ya - 0.05, a[1]), (c[0], ya - 0.05, c[1]), sag=sag, r=r, mat='cable', n=22)
    E.cyl((-6.75, ya, 7.0), (-6.68, ya, 5.75), 0.035, 'cable', segs=5)
    E.cyl((-1.78, ya, 6.0), (-1.95, ya, 4.35), 0.045, 'cable', segs=6)
    E.cyl((-1.95, ya, 4.35), (-1.90, ya, 4.05), 0.06, 'cable', segs=6)


def glass_capsule(E, cx, y, z, hw, r):
    """A tube of glass with round ends, thin: the app makes it glass (render/sets.ts)."""
    bm = bmesh.new()
    n, m = 22, 16
    rows = []
    for i in range(n + 1):
        t = -1 + 2 * i / n
        k = max(0.0, 1 - max(0.0, (abs(t) - 0.55) / 0.45) ** 2.2) ** 0.5
        rows.append([bm.verts.new((cx + t * hw, y - 1.05 * math.cos(math.tau * j / m) * k, z + r * math.sin(math.tau * j / m) * k)) for j in range(m)])
    for a, b in zip(rows, rows[1:]):
        for j in range(m):
            bm.faces.new((a[j], b[j], b[(j + 1) % m], a[(j + 1) % m]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
    T.obj(E, f'capsule{int(-cx)}', bm, 'glass_bridge')
    # what the light catches on it: a long streak along the upper front, a thin line at the crown
    E.quad([(cx - hw * 0.72, y - 1.0, z + 0.13), (cx + hw * 0.18, y - 1.0, z + 0.13), (cx + hw * 0.02, y - 0.96, z + 0.24), (cx - hw * 0.78, y - 0.96, z + 0.24)], 'glass_edge')
    E.cyl((cx - hw * 0.8, y - 0.35, z + r * 0.95), (cx + hw * 0.8, y - 0.35, z + r * 0.95), 0.014, 'glass_edge', segs=5)


def glass_teeth(E, cx, hw, z0, z1, y, rim, rnd):
    """A smashed pane: a row of long splinters still in the frame, and the bright line of the break."""
    pts = [p for p in rim]
    last = None
    for a, b in zip(pts, pts[1:]):
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        L = rnd.uniform(0.12, 0.46) * (1.3 if mid[0] < cx else 0.8)
        dx, dz = cx - mid[0], (z1 + 0.25) - mid[1]
        q = math.hypot(dx, dz) or 1
        tip = (mid[0] + dx / q * L + rnd.uniform(-0.07, 0.07), min(z1 + 0.05, mid[1] + dz / q * L))
        E.quad([(a[0], y, a[1]), (b[0], y, b[1]), (tip[0], y, tip[1]), (tip[0], y, tip[1])], 'glass_bridge', double=True)
        for s, e in ((a, tip), (tip, b)):
            E.cyl((s[0], y - 0.01, s[1]), (e[0], y - 0.01, e[1]), 0.011, 'glass_edge', segs=4)
        last = tip
    for k in range(6):                                                          # splinters lying on the ledge
        x = cx + rnd.uniform(-0.9, 1.1)
        E.quad([(x, y - 0.25, z0 - 0.01), (x + 0.12, y - 0.3, z0 - 0.01), (x + 0.05, y - 0.22, z0 + 0.1), (x + 0.05, y - 0.22, z0 + 0.1)], 'glass_edge', double=True)


def middle(E, rnd):
    """The street beyond: the lamps down in the hollow, the wrecked red car far off, rubble; the leaning ruin
    behind the bar that the bridge runs into."""
    # The road goes down the hill, and the lamps go with it: 7 m each, their feet on the falling ground, the tops lower
    # and lower (23, 52 and 86 m off in the painting; the row goes on into the haze). The third burns (the first one's light stood across the wreck; the painting has none there).
    for i, (lx, ly) in enumerate(((-3.0, 23.0), (-7.9, 36.0), (-3.2, 52.0), (-10.5, 68.0), (-0.6, 86.0))):
        lamp(E, (lx, ly, ground(lx, ly)), 7.0, on=i in (2, 4), sign=i % 2 == 0, face=-1 if i % 2 == 0 else 1)
    wreck(E, (-5.05, 21.4, ground(-5.05, 21.4)), rnd)
    # the rail along the edge at the right, bent, and the rubble under it
    for a, c in (((-1.15, 22.6, 0.0), (-1.15, 22.6, 1.35)), ((-0.55, 22.8, 0.0), (-0.55, 22.8, 1.75)), ((0.2, 23.0, 0.0), (0.2, 23.0, 2.1)), ((-1.2, 22.6, 1.3), (0.75, 23.1, 2.45)), ((-1.0, 22.6, 0.75), (0.5, 23.1, 1.5))):
        g = ground(-1.0, 22.6)
        E.cyl((a[0], a[1], a[2] + g), (c[0], c[1], c[2] + g), 0.045, 'hill_post', segs=6)
    for k in range(34):
        bx, by = (rnd.uniform(-2.6, 2.4), rnd.uniform(19.5, 23.5)) if k < 22 else (rnd.uniform(-13, -8), rnd.uniform(19, 23))
        w = rnd.uniform(0.3, 1.1)
        B.boulder(E, (bx, by, ground(bx, by) + 0.02), (w, w * 0.8, w * 0.45), 'concrete' if k % 3 else 'metal', rnd, n=10)
    # a hydrant leaning at the left (the little figure of the painting)
    gx, gy = -10.6, 21.0
    g = ground(gx, gy)
    E.cyl((gx, gy, g), (gx + 0.12, gy, g + 0.75), 0.17, 'hill_post', segs=10)
    E.sphere((gx + 0.14, gy, g + 0.85), 0.24, 'hill_post', segs=(10, 8))
    E.box((gx - 0.05, gy, g + 0.62), (0.75, 0.2, 0.18), 'hill_post', rot=(0, -18, 0))
    # behind the tenement on the right: more blocks, darker
    E.box((10.0, 40.0, 14.0), (14.0, 8.0, 28.0), 'ruin')


def lamp(E, c, h, on=True, sign=False, face=-1):
    """A street lamp on the hill, its head out over the road; if it burns, its light stands under it in the haze."""
    x, y, z = c
    E.cyl((x, y, z - 0.6), (x, y, z + 0.8), 0.15, 'hill_post', r2=0.1, segs=8)
    E.cyl((x, y, z + 0.8), (x, y, z + h), 0.075, 'hill_post', r2=0.055, segs=8)
    E.cyl((x, y, z + h), (x + face * 0.55, y - 0.1, z + h + 0.12), 0.05, 'hill_post', segs=6)
    E.box((x + face * 0.75, y - 0.1, z + h + 0.08), (0.62, 0.30, 0.16), 'hill_pale', rot=(0, face * 8, 0))
    if sign:
        E.box((x, y - 0.06, z + h * 0.60), (0.55, 0.05, 0.34), 'hill_pale')
    if on:
        E.box((x + face * 0.75, y - 0.1, z + h - 0.02), (0.50, 0.24, 0.05), 'unlit_lamp', rot=(0, face * 8, 0))
        E.cyl((x + face * 0.75, y - 0.1, z + h - 0.05), (x + face * 1.1, y - 0.6, z + 0.05), 0.12, 'shaft_lamp_far', r2=2.1, segs=32, cap=False, solid=False)
        E.smooth('shaft_lamp_far', False)


def wreck(E, c, rnd):
    """The red car, dead where the road goes over the hill (gSEQ3_LAYER2), seen from the front, its nose to us and a little to the
    left. Everything under the bonnet is black; the bonnet and the frame of the windscreen are red, the screen smashed, pale
    splinters still in it; its flank at our right is torn open, sheets of rust standing up over the roof."""
    from mathutils import Matrix, Vector
    k = 1.28                                                       # (drawn as big as that beside the two who run past)
    M = Matrix.Translation(Vector(c)) @ Matrix.Rotation(math.radians(271), 4, 'Z') @ Matrix.Rotation(math.radians(-3), 4, 'X') @ Matrix.Diagonal((k, -k, k, 1))
    at = lambda p: tuple(M @ Vector(p))
    q = lambda m, *p: E.quad([at(v) for v in p], m, double=True)
    # x to its nose, y to our left of it, z up. The hull, black
    W = 0.84
    for x0, x1, z0, z1, w in ((1.98, -1.9, 0.14, 0.64, W), (0.95, -1.7, 0.60, 0.88, W - 0.05)):
        P = [(x, y, z) for x in (x0, x1) for y in (w, -w) for z in (z0, z1)]
        for f in ((0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (1, 3, 7, 5)):
            q('car_shade', *(P[n] for n in f))
    # the lip of the bonnet, the bonnet, a patch of rust on it, the wings
    q('car', (2.00, W, 0.62), (2.00, -W, 0.62), (2.00, -W * 0.97, 0.73), (2.00, W * 0.97, 0.73))
    q('car', (2.00, W * 0.97, 0.73), (2.00, -W * 0.97, 0.73), (0.93, -W * 0.93, 0.90), (0.93, W * 0.93, 0.90))
    q('car_rust', (2.006, 0.35, 0.63), (2.006, -0.22, 0.63), (2.006, -0.10, 0.69), (2.006, 0.22, 0.70))
    q('car', (2.0, W + 0.01, 0.56), (2.0, W + 0.01, 0.73), (0.93, W, 0.90), (0.6, W + 0.01, 0.56))
    q('car', (2.03, W + 0.12, 0.36), (2.03, W - 0.10, 0.33), (2.03, W - 0.05, 0.22), (2.03, W + 0.05, 0.25))                          # what is left of the bumper
    # the windscreen: black, leaning back, splinters in it; its frame
    A = [(0.93, 0.74, 0.90), (0.93, -0.72, 0.90), (0.36, -0.62, 1.36), (0.36, 0.60, 1.34)]
    q('car_shade', *A)
    q('car_shade', (0.36, 0.60, 1.34), (0.36, -0.62, 1.36), (-1.2, -0.62, 1.10), (-1.2, 0.62, 1.10))
    r2 = random.Random(8)
    for n in range(17):
        u, v, e = r2.uniform(0.08, 0.80), r2.uniform(0.12, 0.92), r2.uniform(0.04, 0.10)
        p = lambda a, b: tuple(A[0][i] * (1 - a) * (1 - b) + A[1][i] * a * (1 - b) + A[2][i] * a * b + A[3][i] * (1 - a) * b + (0.02 if i != 1 else 0) for i in range(3))
        q('glass_edge' if n % 3 else 'metal', p(u, v), p(u + e, v - e * r2.uniform(0, 1)), p(u + e * 0.8, v + e * 0.7), p(u + e * 0.1, v + e * 1.3))
    for a, b, r in ((A[0], A[3], 0.045), (A[3], (0.40, 0.18, 1.37), 0.03), (A[1], A[2], 0.05), ((0.44, 0.44, 1.32), (0.40, 0.36, 1.47), 0.025)):
        E.cyl(at(a), at(b), r * k, 'car', segs=8)
    # the flank at our right: a sheet of rust, the arch and the wheel in it
    q('car_rust', (1.96, -W - 0.02, 0.18), (1.96, -W - 0.02, 0.73), (0.93, -W - 0.02, 0.90), (0.75, -W - 0.02, 0.18))
    q('car_rust', (0.93, -W - 0.02, 0.90), (0.80, -W - 0.03, 0.30), (-1.7, -W - 0.03, 0.34), (-1.6, -W, 0.98))
    q('car', (2.01, -W + 0.10, 0.10), (2.01, -W + 0.12, 0.75), (2.0, -W - 0.05, 0.75), (2.0, -W - 0.06, 0.02))
    E.cyl(at((1.10, -W - 0.05, 0.30)), at((1.10, -W + 0.1, 0.30)), 0.34 * k, 'car_shade', segs=18)
    E.cyl(at((1.10, -W - 0.07, 0.30)), at((1.10, -W + 0.1, 0.30)), 0.16 * k, 'metal', segs=12)
    E.cyl(at((-1.15, -W - 0.05, 0.30)), at((-1.15, -W + 0.1, 0.30)), 0.34 * k, 'car_shade', segs=18)
    # and its sheets, peeled up and out past the roof: ragged, the first of them still red
    for x0, x1, y0, y1, h, lean, m in ((0.95, 0.30, -0.60, -0.92, 1.72, 0.10, 'car'), (0.35, -0.30, -0.70, -1.05, 1.55, -0.16, 'car_rust'), (-0.2, -0.9, -0.74, -1.20, 1.66, -0.30, 'car_rust'),
                                       (-0.8, -1.6, -0.60, -1.12, 1.46, -0.42, 'car_rust'), (0.7, 0.2, -0.36, -0.66, 1.62, 0.12, 'car')):
        q(m, (x0, y0, 0.86), (x1, y1, 0.74), (x1, y1 + lean, h * 0.80), (x0, y0 + lean * 0.6, h * 0.86))
        for a, b, up in ((0.0, 0.30, 1.0), (0.38, 0.62, 0.92), (0.66, 1.0, 1.06)):
            f = lambda t, z: (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + lean * (0.6 + 0.4 * t), z)
            q(m, f(a, h * 0.80), f(b, h * 0.78), f(b * 0.75 + a * 0.25 + lean * 0.4, h * up), f(a * 0.6 + b * 0.4 + lean * 0.5, h * up * 1.01))
    x, y, z = c
    for n in range(12):
        w = r2.uniform(0.12, 0.42)
        px, py = x + r2.uniform(-1.6, 2.4), y - r2.uniform(3.0, 3.6)
        E.box((px, py, ground(px, py) + 0.03), (w, w * 0.6, 0.05), 'car_rust' if n % 3 == 0 else 'metal', rot=(r2.uniform(-12, 12), r2.uniform(-12, 12), r2.uniform(0, 180)))


def ruins(E, rnd):
    """The ruined city beyond, in the fog (LAYER3 and the back of LAYER2): towers in silhouette, paler with
    distance, gantries between them; moonlight falls through the clouds in shafts from the upper left."""
    # LAYER3: far off and low, a skyline of works and chimneys in the haze, paler with distance; over it a great
    # plume of lit cloud, a mountain of it, brightest at its heart; a pale flat ground from there to the street
    # (in the street's picture it lies under the bridge, six degrees BELOW the level of the lens: the land falls
    # away beyond the hollow, the city stands 30 m lower, 300 m off; its light a mound no higher than our eyes)
    G0 = ground(-40, 90) - 0.083 * 175                                   # the city's ground, down the hill
    # its tallest things as the painting has them (azimuth of the picture, top row over the level): the great chimney in the
    # light, two thinner stacks right of it, the block of the works
    for x, y, top, r in ((-47, 300, 62, 3.2), (-22, 310, 56, 1.4), (-58, 330, 44, 1.6), (-8, 290, 36, 1.6), (-88, 320, 34, 2.0), (12, 300, 30, 2.0)):
        E.cyl((x, y, G0), (x, y, top), r, 'ruin_mid', r2=r * 0.8, segs=10)
        E.cyl((x, y, top - 4), (x, y, top - 2.6), r * 1.35, 'ruin_mid', segs=10)
    for x, w, h, y in ((-16, 34, 46, 262), (36, 40, 38, 266), (-44, 60, 13, 258), (-105, 70, 8, 258), (0, 120, 8, 255)):       # the dark blocks of the works in front
        E.box((x, y, G0 + h / 2), (w, 14, h), 'ruin_mid')
        E.box((x, y - 7.2, G0 + h - 0.7), (w, 0.4, 1.2), 'ruin_far')
    for k in range(120):
        y = rnd.uniform(270, 380)
        x = rnd.gauss(-38, 52)
        far = y > 312
        e = math.exp(-((x + 36) / 52) ** 2)
        h = rnd.uniform(5, 15) + e * rnd.uniform(6, 46)
        w, d = rnd.uniform(4, 15), rnd.uniform(5, 12)
        mat = 'ruin_far' if far else 'ruin_mid'
        E.box((x, y, G0 + h / 2), (w, d, h), mat)
        for q in range(rnd.randint(0, 3)):                                     # broken off in steps
            s = rnd.uniform(0.2, 0.45)
            E.box((x + rnd.uniform(-0.3, 0.3) * w, y, G0 + h + s * 2.5), (w * s, d * 0.6, 5 * s), mat)
        if rnd.random() < 0.3:
            cx = x + rnd.uniform(-w / 3, w / 3)
            E.cyl((cx, y, G0 + h), (cx, y, G0 + h + rnd.uniform(5, 20)), rnd.uniform(0.25, 0.8), mat, segs=6)
        if rnd.random() < 0.22:
            E.box((x + w, y, G0 + h * rnd.uniform(0.4, 0.9)), (w * 1.6, 1.6, 1.3), mat)
    # the lit cloud behind it (gSEQ3_LAYER3): one great picture of light in haze, melting into the sky all round
    E.quad_uv([(-395, 420, -70), (265, 420, -70), (265, 420, 920), (-395, 420, 920)], [(0, 0), (1, 0), (1, 1), (0, 1)], 'plume')


def glow_image():
    """gSEQ3_LAYER3: light in haze. Palest round the tall chimney, two shafts of it slanting down to the left to a bank of
    lit mist on the horizon; over it curls of cloud. In the painting's own colours (counted), melting into the sky."""
    import numpy as np
    W, H = 1024, 1536
    ys, xs = np.mgrid[0:H, 0:W]
    X, Z = -395 + 660 * xs / W, -70 + 990 * ys / H                      # metres on the plane it hangs in, 420 m off
    n = T.warped(W, H, 7, 41, warp=1.8, octaves=5) - 0.5
    n2 = T.warped(W, H, 13, 47, warp=1.6, octaves=4)
    curl = np.clip((n2 - 0.50) * 3.4, 0, 1)
    def blob(cx, cz, rx, up, dn):
        dz = Z - cz
        return np.exp(-(((X - cx) / rx) ** 2 + (dz / np.where(dz > 0, up, dn)) ** 2))
    heart = blob(-66, 58, 38, 44, 46)
    halo = blob(-60, 40, 120, 120, 90)
    bank = blob(-215, -14, 90, 40, 30)
    k = 0.95 * heart * (0.75 + 1.0 * n) + 0.52 * halo * (0.55 + 0.9 * curl) + 0.62 * bank * (0.7 + 0.8 * curl)
    # the shafts: from the heart down to the left
    for off, w, a in ((0, 9, 0.42), (-26, 7, 0.30), (20, 5, 0.22)):
        d = (X + 78) * 0.52 - (Z - 66 - off) * 0.85
        along = np.clip((-70 - X) / 230, 0, 1)
        k = k + a * np.exp(-(d / (w * (1 + 2.2 * along))) ** 2) * (X < -66) * (1 - along) ** 0.6 * np.clip((-66 - X) / 14, 0, 1)
    wisps = 0.20 * curl * np.clip(1 - (Z - 60) / 520, 0, 1)
    k = np.clip(k + wisps, 0, 1)
    u = xs / W
    edge = np.clip(np.minimum(np.minimum(u, 1 - u) / 0.12, (1 - ys / H) / 0.3), 0, 1)
    k = (np.round(k * edge * 12) / 12 * 0.6 + k * edge * 0.4)
    tones = [T.rgb(c) for c in ('#35658a', '#4a7394', '#657f9d', '#7f8ea4', '#a2a8b0')]
    col = np.stack([np.interp(k, (0, 0.18, 0.42, 0.68, 1.0), [t[c] for t in tones]) for c in range(3)], axis=-1)
    return T.image('t_plume', col)
