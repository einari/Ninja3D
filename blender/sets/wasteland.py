"""The wasteland - where the ninja stands at the start, looking at the city. All of it modelled.

From the paintings gSEQ1_LAYER1 (the storm sky: a dark ceiling of cloud whose lower edge is a row of
swirls, moonlit on their faces), gSEQ1_LAYER2 (a flat dark plain to the horizon, low far skylines on the
left, the city on the right: a crowd of towers and spires with a few yellow and green windows, roads
running from it towards us) and gSEQ1_LAYER3 (the near ground: low black rocks with a dark red edge, a
skull on a pole, a broken purple post).

Real scale: the ninja stands at the origin, the camera 3 m behind him; the city is 2 km away, the clouds
1.5 to 3 km. The shot pans the camera 57 degrees right while it trucks past him, which gives the three
layers of 1996 their three speeds (see apps/web/src/shots/opening.ts). At the end the camera looks along
+y at the city, slightly right of it.
"""
import math
import random

from core3d import masonry as B
from sets import toonkit as T

TITLE = 'The wasteland'
PAINTINGS = ['gSEQ1_LAYER1', 'gSEQ1_LAYER2', 'gSEQ1_LAYER3']

CITY = (330.0, 1900.0)
DROP = 110.0       # how far below him the plain lies


def build(E):
    # (lit: its flat tops take the moon and the lightning, its broken sides stay in the dark red: gSEQ1_LAYER3 has
    # #23131b on what faces up and #1f070b under it)
    T.flat(E, 'rock', '#8a707c')
    T.flat(E, 'rock_side', '#6e3a46')
    T.flat(E, 'rock_deep', '#2c1d2c')
    # (the skull is lit as the rocks are: the rocks' own dark purple-grey, #23131b with #1f070b in its hollows: not bone white, not red: see SKULL_LIT)
    T.flat(E, 'post', '#5a2a6a')
    # gSEQ1_LAYER2: the plain is one dark navy (#001b43) with a few big paler and darker patches (#0b274b,
    # #00133a), the roads darker lines on it, the city the same navy a tone up. Unlit: the colours of the
    # painting itself (lit, the plain came out near black with the texture's cells drawn into stripes by the
    # grazing view). Painted well above those colours: the picture's contrast and tone curve take a dark blue
    # down a long way, and not channel by channel: #19488e comes out #00287f, #00 1d 47 near black.
    # (counted again: #001b43 most of it, #001f47 and #0b274b the paler patches, #00173f the darker; through
    # tools/look/paint.py --exposure 1.1 --contrast 1.15 those are #005d89, #3f6d90, #005786 - the green had been
    # painted far too low and the plain came out black-navy)
    T.painted(E, 'plain', '#005d89', dark='#005383', light='#3f6d90', tile=1500, scale=4, seed=5, amount=1.1, posterize=4, unlit=True)
    # (the city is darker than the plain it stands on: #000b2b, with #000f3b and #001b47 on its lit faces)
    T.painted(E, 'tower', '#003f71', dark='#003a6a', light='#00548a', tile=160, scale=3, seed=8, amount=0.8, posterize=2, unlit=True)
    T.flat(E, 'tower_far', '#004877', unlit=True)
    T.flat(E, 'win_y', '#e0d060', unlit=True)
    T.flat(E, 'win_g', '#70d070', unlit=True)
    rnd = random.Random(3)

    # (the sky and the storm clouds are not modelled here: they are weather, ray marched in the web app,
    # apps/web/src/render/stormsky.ts, the breaks of the painting at SHAFTS)

    # --- the plain and the roads from the city. He stands on a ridge high above it: the painting shows the plain
    # from above (its patches spread out down the picture, the roads fanning towards us, the city's own ground
    # seen), which a plain at his feet cannot give: from 1.4 m everything further than a stone's throw lies in
    # the line of the horizon.
    with E.at((0, 0, -DROP)):
        E.quad([(-40000, -3000, 0), (40000, -3000, 0), (40000, 40000, 0), (-40000, 40000, 0)], 'plain', uv='box')
        # (the dark bands that fan out over the plain in the painting are not roads: they are the shadows of the
        # towers, the light being behind the city. The app casts them: apps/web/src/render/moonlight.ts)
        city(E, rnd)
        # low far skylines on the horizon to the left (the painting has them all along)
        for k in range(60):
            a = math.radians(rnd.uniform(100, 150))
            d = rnd.uniform(4200, 5200)
            x, y = math.cos(a) * d, math.sin(a) * d
            E.box((x, y, 10), (rnd.uniform(30, 90), rnd.uniform(30, 80), rnd.uniform(15, 60)), 'tower_far', rot=(0, 0, math.degrees(a)))

    # --- the near ground he stands on: the ridge of gSEQ1_LAYER3, its skyline taken from the painting itself
    ridge(E)

    # --- the skull on a pole, the broken purple post
    # the skull: as near as he is, big (a mutant's), on a short stake
    sx, sy = -6.1, 0.0
    skull(E, (sx + 0.03, sy, 0.27))
    # the broken purple post: a stump no higher than his shin, waisted (20 pixels of the 256)
    E.cyl((1.1, 0.9, -0.4), (1.1, 0.9, -0.12), 0.07, 'post', r2=0.04, segs=10)
    E.cyl((1.1, 0.9, -0.12), (1.1, 0.9, 0.0), 0.04, 'post', r2=0.075, segs=10)

    # --- the marks
    E.marker('at_ninja', (0, 0.1, 0.02))
    E.marker('city', (CITY[0], CITY[1], 80 - DROP))
    E.marker('cam_intro', (0.4, -3.0, 1.45), 38)
    E.marker('look_intro', (CITY[0], CITY[1], 60))


# Azimuths (degrees, from +x towards +y) of the four moonlit breaks in the painted sky, where light falls
# through the clouds in shafts; found from where gSEQ1_LAYER1 has them while the camera pans.
SHAFTS = (143, 104, 75, 51)


def city(E, rnd):
    """A crowd of towers on a rise: tall in the middle, spires, lit windows here and there."""
    cx, cy = CITY
    E.cyl((cx, cy, 0), (cx, cy, 8), 520, 'tower', r2=440, segs=18)
    for k in range(95):
        a = rnd.uniform(0, 2 * math.pi)
        r = 220 * math.sqrt(rnd.random())
        x, y = cx + math.cos(a) * r * 2.3, cy + math.sin(a) * r * 0.7      # (a broad low crowd, 300 pixels of the 700 across)
        tall = (1 - r / 240) ** 1.5
        h = rnd.uniform(70, 150) + tall * rnd.uniform(70, 190)       # (it stands 130 rows over the horizon at its tallest)
        w, dpt = rnd.uniform(16, 42), rnd.uniform(16, 42)
        E.box((x, y, h / 2), (w, dpt, h), 'tower')
        if rnd.random() < 0.35:
            E.box((x, y, h + h * 0.08), (w * 0.6, dpt * 0.6, h * 0.16), 'tower')
        if rnd.random() < 0.25:
            E.cyl((x, y, h), (x, y, h + rnd.uniform(30, 90)), rnd.uniform(1.5, 4), 'tower', r2=0.5, segs=6)
        # windows on the face towards the camera (-y)
        T.windows(E, 'win_y' if rnd.random() < 0.7 else 'win_g', x - w / 2, x + w / 2, 8, h - 4, y - dpt / 2, rnd,
                  cols=max(2, int(w / 7)), rows=max(2, int(h / 9)), lit=0.03, w=3.0, h=4.0)
    # the works in front of the towers: the painting's city stands on a great dark mass of terraces, tanks and
    # gantries, wide and low, each with a paler edge along its top
    for (dx, w, h, dy, dpt) in ((-60, 330, 58, -205, 90), (-120, 210, 96, -170, 80), (30, 170, 122, -160, 70), (170, 240, 74, -185, 90),
                                (-250, 190, 42, -190, 70), (300, 200, 52, -175, 80), (-10, 90, 158, -150, 60), (215, 84, 134, -150, 60)):
        E.box((cx + dx, cy + dy, h / 2), (w, dpt, h), 'tower')
        E.box((cx + dx, cy + dy - dpt / 2 - 1, h - 3), (w, 3, 4), 'tower_far')
        for j in range(int(w / 45)):
            x = cx + dx - w / 2 + rnd.uniform(0.05, 0.95) * w
            k = rnd.uniform(8, 26)
            if j % 3 == 0:
                E.cyl((x, cy + dy, h), (x, cy + dy, h + k), k * 0.55, 'tower', segs=10)
            else:
                E.box((x, cy + dy, h + k / 2), (rnd.uniform(12, 34), dpt * 0.5, k), 'tower')
        T.windows(E, 'win_y', cx + dx - w / 2, cx + dx + w / 2, 8, h - 6, cy + dy - dpt / 2 - 0.6, rnd, cols=int(w / 9), rows=max(2, int(h / 10)), lit=0.018, w=3.0, h=3.0)
    # gantries from tower to tower
    for k in range(16):
        x = cx + rnd.uniform(-300, 260)
        E.box((x, cy - rnd.uniform(40, 130), rnd.uniform(70, 200)), (rnd.uniform(50, 130), 7, 5), 'tower')
    # buttresses down to the plain, and the road decks out of the city
    for k in range(9):
        x = cx - 330 + k * 82 + rnd.uniform(-20, 20)
        E.box((x, cy - 265, 9), (rnd.uniform(14, 40), 90, 18), 'tower')
    # the great chimney, the mast with its platforms, a second stack: they stand over everything
    E.cyl((cx - 130, cy + 20, 0), (cx - 130, cy + 20, 372), 13, 'tower', r2=11, segs=10)
    E.cyl((cx - 25, cy + 20, 0), (cx - 25, cy + 20, 330), 7, 'tower', r2=5, segs=8)
    E.cyl((cx + 70, cy + 20, 0), (cx + 70, cy + 20, 395), 4, 'tower', r2=1.2, segs=6)
    E.box((cx + 70, cy + 20, 250), (44, 40, 90), 'tower')
    E.box((cx + 232, cy + 10, 150), (40, 40, 300), 'tower')
    for z in (262, 292, 318):
        E.cyl((cx + 330, cy, z), (cx + 330, cy, z + 9), 26, 'tower', r2=20, segs=12)
    E.cyl((cx + 330, cy, 0), (cx + 330, cy, 330), 12, 'tower', r2=9, segs=10)


# The skyline of gSEQ1_LAYER3 by its columns, every tenth of the 1400 (the skull on its pole left out)
SKYLINE = [179, 182, 182, 192, 193, 186, 175, 167, 171, 175, 173, 176, 180, 192, 191, 191, 186, 186, 189, 195, 196, 196, 185, 183,
           143, 142, 149, 159, 159, 163, 177, 184, 184, 183, 183, 190, 192, 194, 194, 195, 195, 197, 197, 197, 198, 198, 199, 197,
           197, 197, 194, 191, 183, 179, 177, 165, 165, 177, 184, 185, 187, 191, 192, 191, 191, 192, 192, 188, 185, 183, 181, 180,
           178, 174, 171, 179, 180, 189, 190, 188, 184, 188, 182, 176, 178, 180, 168, 169, 171, 170, 182, 181, 171, 139, 129, 133,
           143, 152, 176, 187, 190, 188, 187, 180, 165, 163, 167, 176, 182, 183, 187, 186, 187, 187, 189, 189, 187, 185, 186, 188,
           182, 181, 181, 178, 177, 176, 176, 175, 175, 175, 177, 173, 173, 173, 174, 167, 165, 157, 155, 153]


def skyline():
    """(x, height) of the ridge's crest, metres: where the shot's camera (shots/opening.ts: the pan, the truck and the
    lens, 5.25 m in front of it) shows a column of the painting when 1996 scrolls it through the middle."""
    return [crest_at(i * 10, row) for i, row in enumerate(SKYLINE)]


def crest_at(col, row):
    n = min(col - 160, 1045)
    az = math.atan2(1900, 330) + max(0.0, 358 - (109 + (n - 319) * 0.343)) / 490
    az -= math.atan((col - 160 - n) / 490)
    x = 0.007 * (n - 1280) + 5.25 / math.tan(az)
    h = 0.92 + 5.25 / math.sin(az) * math.tan(math.atan((128 - row - 56) / 523) + 0.042)
    return x, h


# The great boulder of gSEQ1_LAYER3 (columns 920 to 990), its outline in the painting's columns and rows: it hangs over
# at the left, a slab for a head, a step down to a shoulder at the right.
BOULDER = [(918, 186), (923, 176), (932, 169), (930, 164), (928, 157), (931, 145), (938, 132), (941, 128), (948, 131), (956, 135), (956.5, 142),
           (965, 143.5), (973, 147), (976, 154), (980, 162), (980, 171), (987, 182), (993, 190), (992, 212), (957, 216), (916, 212)]


def great_boulder(E):
    """BOULDER as a solid: the outline stands at the crest, its front swells towards the lens in broken planes, black but
    for the ledges that catch the light from above."""
    import bmesh
    from mathutils import noise as mn, Vector as Ve
    out = [crest_at(c, r) for c, r in BOULDER]
    mx, mz = sum(p[0] for p in out) / len(out), sum(p[1] for p in out) / len(out)
    bm = bmesh.new()
    rings = []
    for y, k in ((0.55, 0.62), (0.28, 0.9), (0.0, 1.0), (-0.12, 0.93), (-0.30, 0.68), (-0.40, 0.36)):
        ring = []
        for i, (x, z) in enumerate(out):
            w = mn.noise(Ve((x * 4.0, y * 5.0, z * 4.0)))
            q = k + (0 if y == 0 else 0.10 * w)
            ring.append(bm.verts.new((mx + (x - mx) * q, y + (0 if y == 0 else 0.10 * w), mz + (z - mz) * q)))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for i in range(len(out)):
            bm.faces.new((a[i], b[i], b[(i + 1) % len(out)])), bm.faces.new((a[i], b[(i + 1) % len(out)], a[(i + 1) % len(out)]))
    tip = bm.verts.new((mx, -0.46, mz))
    for i in range(len(out)):
        bm.faces.new((rings[-1][i], tip, rings[-1][(i + 1) % len(out)]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = T.obj(E, 'great_boulder', bm, 'rock', smooth=False)
    for m in ('rock_side', 'rock_deep'):
        ob.data.materials.append(E.mats[m][0])
    for p in ob.data.polygons:
        front = p.center.y < 0.02
        patch = mn.noise(Ve((p.center.x * 5.0, 2.0, p.center.z * 5.0)))
        p.material_index = 0 if p.normal.z > 0.62 else 1 if p.normal.z > 0.42 or (front and patch > 0.42) else 2


def ridge(E):
    """Broken rock: a skin over the skyline, in big planes. Where it faces up it is `rock`, where it breaks away `rock_side`."""
    import bmesh
    import numpy as np
    from mathutils import noise as mn, Vector as Ve
    pts = skyline()
    # (the great boulder is a solid of its own: the ridge runs low behind it)
    for i, row in zip(range(93, 99), (173, 176, 178, 180, 182, 184)):
        pts[i] = crest_at(i * 10, row)
    px, ph = np.array([p[0] for p in pts]), np.array([p[1] for p in pts])
    order = np.argsort(px)
    px, ph = px[order], ph[order]
    rnd = random.Random(12)
    bm = bmesh.new()
    xs = np.arange(-20, 8, 0.105)
    # (from the lens' feet over the crest at y 0 and down the far side)
    rows = [-3.6, -2.9, -2.35, -1.9, -1.5, -1.15, -0.85, -0.6, -0.4, -0.24, -0.1, 0.0, 0.14, 0.32, 0.6, 1.0, 1.6, 2.4]
    grid = []
    for j, y in enumerate(rows):
        line = []
        for x in xs:
            crest = float(np.interp(x, px, ph))
            base = -0.34 - 0.03 * y
            # near him the rock is a table: he stands on it
            table = math.exp(-((x + 0.3) / 1.15) ** 4)
            lump = mn.noise(Ve((x * 0.9, y * 1.1, 3.0))) * 0.22 + mn.noise(Ve((x * 2.6, y * 2.6, 9.0))) * 0.09
            back = math.exp(-(y / 0.62) ** 2) if y < 0 else math.exp(-(y / 0.8) ** 2)
            h = base + (crest - base) * back + lump * (1 - back) * min(1.0, abs(y))
            step = 0.13 + 0.05 * mn.noise(Ve((x * 0.7, y, 5.0)))
            if y != 0:
                q = math.floor(h / step) * step
                h = q + (h - q) * 0.25 + 0.03 * mn.noise(Ve((x * 5, y * 5, 2)))
            flat = 0.0 if -0.95 < y < 0.75 else min(1.0, (abs(y + 0.1) - 0.85) / 0.9)
            h = h * (1 - table * (1 - flat)) + (-0.015 + 0.02 * mn.noise(Ve((x * 3, y * 3, 1)))) * table * (1 - flat)
            jx, jy = rnd.uniform(-0.045, 0.045), rnd.uniform(-0.05, 0.05) * (0 if y == 0 else 1)
            line.append(bm.verts.new((x + jx, y + jy, h)))
        grid.append(line)
    for j in range(len(rows) - 1):
        for i in range(len(xs) - 1):
            a, b, c, d = grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]
            if rnd.random() < 0.5:
                bm.faces.new((a, b, c)), bm.faces.new((a, c, d))
            else:
                bm.faces.new((a, b, d)), bm.faces.new((b, c, d))
    ob = T.obj(E, 'ridge', bm, 'rock', smooth=False)
    for m in ('rock_side', 'rock_deep'):
        ob.data.materials.append(E.mats[m][0])
    for p in ob.data.polygons:
        # (under his feet and in front of him it is all in the dark, but for a slab here and there)
        up = p.normal.z + 0.12 * mn.noise(p.center * 1.7) - (0.32 * max(0.0, 0.55 + mn.noise(Ve((p.center.x * 0.8, p.center.y * 2.2, 4.0))) * 1.6) if p.center.y < -0.1 else 0)
        p.material_index = 0 if up > 0.86 else 1 if up > 0.70 else 2
    great_boulder(E)
    # stones lying about on it
    for k in range(46):
        x, y = rnd.uniform(-13, 3), rnd.uniform(-1.6, 0.35)
        if abs(x + 0.3) < 1.2:
            continue
        s = rnd.uniform(0.06, 0.22)
        crest = float(np.interp(x, px, ph))
        z = -0.34 + (crest + 0.34) * math.exp(-(y / 0.62) ** 2)
        B.boulder(E, (x, y, z), (s * 1.5, s, s * 0.7), 'rock' if k % 3 == 0 else 'rock_side' if k % 3 == 1 else 'rock_deep', rnd)


# The skull of gSEQ1_LAYER3, traced: 15 units to a pixel of 1996, x to the right and y down, from the corner of the piece looked at.
# What the moon lights of it (its crown, the band from the brow down over the temple, the bridge of the nose, the snout with
# the rim of the far eye) - all the rest is black -, and the red glints on the stake.
SKULL_LIT = [
    [(150, 308), (190, 270), (270, 205), (360, 150), (520, 150), (600, 180), (640, 235), (652, 340), (604, 380), (512, 380), (462, 356), (436, 330), (385, 306), (330, 294), (336, 314), (388, 336),
     (424, 366), (426, 424), (362, 422), (326, 392), (290, 352), (256, 318), (226, 304)],
    [(238, 372), (276, 384), (274, 440), (290, 470), (304, 506), (344, 508), (300, 524), (228, 512), (184, 566), (120, 562), (128, 508), (158, 456), (228, 462)],
    [(110, 384), (184, 356), (184, 418), (136, 426)],
]
SKULL_RED = [
    [(386, 616), (412, 584), (448, 590), (466, 630), (462, 690), (440, 730), (420, 690), (386, 690)],
    [(450, 812), (468, 812), (466, 884), (450, 880)], [(418, 1204), (436, 1210), (434, 1226), (420, 1222)], [(404, 1262), (436, 1284), (432, 1346), (406, 1376)],
    [(450, 1318), (478, 1322), (496, 1384), (470, 1380), (450, 1350)], [(446, 1404), (464, 1406), (460, 1422), (448, 1418)],
]


def skull(E, foot, face=40.0):
    """The skull on its stake, one piece of bone and wood (round 22 traced it anew; before, it was lumps on a pole). Built in the plane
    of the picture as the camera passes it - it looks along +y there -, with its depth behind: a long cranium tipped back, the face
    turned ``face`` degrees towards us so that both sockets show, and the sky through them; a thin jaw hanging open, its chin a hook;
    the neck's last bones, a stake that spreads at its foot like a root. Lit and black are cut apart in the paint, as it is drawn."""
    import bmesh
    import bpy
    import numpy as np
    from core3d.sculpt import Cone, Ell, Field, Path, apply_mod
    K = 0.00073
    cf, sf = math.cos(math.radians(face)), math.sin(math.radians(face))

    def at(X, Y, d=0.0):
        """The place that shows at X, Y of the tracing, ``d`` metres nearer to us than the stake"""
        return ((X - 440) * K, -d, (1115 - Y) * K)

    def side(X, Y, f, s):
        """The same for a thing ``s`` to the near (+) or the far (-) side of the face's middle at X, Y"""
        u, y, z = at(X, Y)
        return (u + s * sf, y - f * sf - s * cf, z)
    F = Field((-0.30, -0.30, -0.36), (0.28, 0.26, 0.80), 0.0042, reach=0.05)
    tip = (0, 9, 0)
    F.add(Ell(at(478, 352), (0.176, 0.135, 0.146), tip))                                                # the cranium, long and low
    F.add(Ell(at(560, 400), (0.110, 0.118, 0.112)), 0.03)                                                # its back, hanging
    F.add(Ell(at(330, 330, 0.03), (0.100, 0.105, 0.075), (0, 30, 0)), 0.03)                              # the forehead
    F.add(Ell(at(400, 500), (0.110, 0.080, 0.050)), 0.03)                                                # its base
    F.cut(Ell(at(505, 470, 0.150), (0.075, 0.040, 0.055)), 0.02)                                         # the hollow of the temple
    brow = lambda s, X, Y: side(X, Y, 0.115, s)
    F.add(Path([brow(-0.085, 262, 326), brow(-0.040, 262, 308), brow(0.0, 250, 312), brow(0.045, 268, 312), brow(0.085, 300, 352)], [0.013, 0.017, 0.016, 0.016, 0.012]), 0.022)
    for s in (-1, 1):                                                                                      # the cheekbones, round the sockets and back
        q = 48 if s > 0 else -8
        F.add(Path([brow(s * 0.092, 262 + q, 370), brow(s * 0.090, 262 + q, 450), brow(s * 0.062, 256 + q * 0.6, 506), brow(s * 0.020, 240, 512)], [0.013, 0.013, 0.018, 0.024]), 0.010)
        F.add(Path([brow(s * 0.088, 262 + q, 476), side(350, 500, 0.02, s * 0.098), side(420, 480, -0.05, s * 0.095)], [0.013, 0.010, 0.012]), 0.010)
    F.add(Ell(side(248, 522, 0.115, 0.0), (0.058, 0.060, 0.038), (0, -14, 0)), 0.016)
    F.add(Ell(side(292, 556, 0.070, 0.0), (0.064, 0.056, 0.026), (0, 10, 0)), 0.016)                       # the snout
    for n in range(7):                                                                                   # its teeth
        a = math.radians(-75 + 25 * n)
        p = side(262 - 50 * math.cos(a), 560, 0.105 + 0.026 * math.cos(a), 0.050 * math.sin(a))
        F.add(Cone(p, (p[0] - 0.002, p[1], p[2] - 0.020), 0.0090, 0.0060), 0.003)
    # the sockets: right through, along the way we look, wider behind so that the sky stays in them as the camera passes
    F.cut(Cone(at(322, 434, 0.26), at(330, 436, -0.24), 0.031, 0.040), 0.006)
    F.cut(Cone(at(302, 392, 0.26), at(306, 394, -0.24), 0.018, 0.026), 0.006)
    F.cut(Cone(at(286, 446, 0.26), at(288, 446, -0.24), 0.026, 0.032), 0.006)
    F.cut(Cone(at(204, 432, 0.26), at(200, 434, -0.24), 0.019, 0.028), 0.006)
    F.add(Path([brow(0.0, 250, 316), brow(0.0, 238, 390), brow(0.0, 230, 490)], [0.015, 0.012, 0.014]), 0.010)                       # the bridge of the nose
    # the jaw: two thin bars from behind the cheeks, a chin turned up into a hook, a tooth left in it
    for s, bars in ((0.060, [(398, 556), (386, 640), (330, 682), (262, 726), (228, 716)]), (-0.060, [(392, 556), (396, 640), (352, 690), (290, 728), (252, 722)])):
        F.add(Path([side(X - s / 0.06 * 24, Y, 0.10 * i / 4, s * (1 - 0.8 * (i / 4) ** 2)) for i, (X, Y) in enumerate(bars)], [0.012, 0.012, 0.012, 0.015, 0.018]), 0.006)
    F.add(Path([side(246, 726, 0.11, 0), side(210, 716, 0.12, 0), side(196, 660, 0.12, 0)], [0.018, 0.017, 0.010]), 0.008)
    F.add(Cone(side(262, 700, 0.10, 0.02), side(258, 664, 0.10, 0.02), 0.009, 0.006), 0.004)
    # the neck's bones and the stake
    F.add(Path([at(450, 520), at(446, 640), at(440, 780), at(438, 960), at(424, 1100), at(424, 1230), at(436, 1330), at(450, 1420), at(456, 1520)],
               [0.036, 0.030, 0.029, 0.029, 0.033, 0.040, 0.058, 0.090, 0.130]), 0.012)
    F.add(Ell(at(428, 618, 0.030), (0.034, 0.026, 0.030)), 0.006)
    F.add(Ell(at(438, 692, 0.026), (0.030, 0.024, 0.024)), 0.006)
    for X, Y, X1, Y1 in ((400, 1380, 300, 1440), (500, 1370, 600, 1440)):
        F.add(Cone(at(X, Y, 0.03), at(X1, Y1, 0.06), 0.034, 0.016), 0.020)
    F.warp(lambda x, y, z: np.where(z < 0.36, 0.0035 * np.sin(np.arctan2(y, x + 0.006) * 7 + 9 * z), 0.0), (-0.30, -0.30, -0.36), (0.28, 0.26, 0.40))   # the grain of the wood
    hi = F.mesh('skull_hi', keep_largest=True)
    apply_mod(hi, 'DECIMATE', ratio=0.16)

    # the paint: laid on along the way we look
    W, H = 384, 768
    X, Y = np.meshgrid(np.linspace(40, 760, W), np.linspace(1560, 120, H))                              # (Blender's pictures start at the foot)

    def inside(poly):
        q, r = np.zeros(X.shape, bool), len(poly)
        for a in range(r):
            (x0, y0), (x1, y1) = poly[a], poly[(a + 1) % r]
            if y0 != y1:
                q ^= ((y0 > Y) != (y1 > Y)) & (X < (x1 - x0) * (Y - y0) / (y1 - y0) + x0)
        return q

    def soft(polys):
        m = np.zeros(X.shape)
        for p in polys:
            m = np.maximum(m, inside(p).astype(float))
        for _ in range(3):
            m[1:-1, 1:-1] = (m[1:-1, 1:-1] * 4 + m[:-2, 1:-1] + m[2:, 1:-1] + m[1:-1, :-2] + m[1:-1, 2:]) / 8
        return np.clip((m - 0.5) * 3 + 0.5, 0, 1)[..., None]
    tone = lambda h: np.array([int(h[a:a + 2], 16) / 255 for a in (1, 3, 5)])
    col = np.ones(X.shape + (3,)) * tone('#140c12')
    for polys, h in ((SKULL_LIT, '#9a7a84'), (SKULL_RED, '#6e3a46')):
        m = soft(polys)
        col = col * (1 - m) + tone(h) * m
    img = bpy.data.images.new('t_skull', W, H, alpha=False)
    img.pixels = np.concatenate([col, np.ones(X.shape + (1,))], axis=2).astype(np.float32).ravel().tolist()
    img.pack()
    E.mat('skull', color='#ffffff', image=img, roughness=1.0)
    bm = bmesh.new()
    bm.from_mesh(hi.data)
    bpy.data.objects.remove(hi)
    uv = bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        for lp in f.loops:
            x, _, z = lp.vert.co
            lp[uv].uv = ((x / K + 440 - 40) / 720, (1560 - (1115 - z / K)) / 1440)
    for v in bm.verts:
        v.co = (v.co.x + foot[0], v.co.y + foot[1], v.co.z + foot[2])
    T.obj(E, 'skull', bm, 'skull')

