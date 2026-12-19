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


def build(E):
    T.flat(E, 'rock', '#4a1e2a')
    T.flat(E, 'rock_dark', '#24101a')
    T.flat(E, 'bone', '#6a4446')
    E.smooth('bone')
    T.flat(E, 'void', '#05030a')
    T.flat(E, 'post', '#5a2a6a')
    T.flat(E, 'pole', '#2a1a1c')
    T.painted(E, 'near', '#120a16', dark='#06030a', light='#1e1222', tile=6, scale=4, seed=3)
    T.painted(E, 'plain', '#2a4682', dark='#1a2e62', light='#3e5a98', tile=900, scale=6, seed=5, amount=1.2, posterize=3)
    T.flat(E, 'road', '#14234c')
    T.painted(E, 'tower', '#1c2a5e', dark='#121c46', light='#2a3c7a', tile=120, scale=3, seed=8, amount=0.5)
    T.flat(E, 'tower_far', '#24346a')
    T.flat(E, 'win_y', '#e0d060', unlit=True)
    T.flat(E, 'win_g', '#70d070', unlit=True)
    cloud_material(E)
    T.flat(E, 'shaft', '#7c88c0', unlit=True, double=True)
    rnd = random.Random(3)

    # --- the sky: a gradient dome, the clouds below it
    T.sky_dome(E, 'sky', [(0.0, '#2e3c6c'), (0.06, '#26346a'), (0.16, '#141a4c'), (0.4, '#080a30'), (1.0, '#04051a')], radius=6000)
    clouds(E, rnd)

    # --- the plain, flat to the horizon, and the roads from the city
    E.quad([(-6000, -800, -0.8), (6000, -800, -0.8), (6000, 6000, -0.8), (-6000, 6000, -0.8)], 'plain', uv='box')
    cx, cy = CITY
    for k in range(7):
        a = math.radians(-115 + k * 9 + rnd.uniform(-3, 3))
        L = rnd.uniform(1100, 1700)
        w = rnd.uniform(6, 16)
        ex, ey = cx + math.cos(a) * L, cy + math.sin(a) * L
        nx, ny = -math.sin(a) * w, math.cos(a) * w
        E.quad([(cx - nx, cy - ny, -0.7), (cx + nx, cy + ny, -0.7), (ex + nx * 2, ey + ny * 2, -0.7), (ex - nx * 2, ey - ny * 2, -0.7)], 'road')

    city(E, rnd)
    # low far skylines on the horizon to the left (the painting has them all along)
    for k in range(60):
        a = math.radians(rnd.uniform(100, 150))
        d = rnd.uniform(4200, 5200)
        x, y = math.cos(a) * d, math.sin(a) * d
        E.box((x, y, 4), (rnd.uniform(20, 70), rnd.uniform(20, 60), rnd.uniform(8, 40)), 'tower_far', rot=(0, 0, math.degrees(a)))

    # --- the near ground he stands on: a dark ridge, low rocks with red edges
    E.quad([(-60, -20, -0.25), (60, -20, -0.25), (60, 3.5, -0.45), (-60, 3.5, -0.45)], 'near', uv='box')
    for k in range(120):
        x = rnd.uniform(-30, 14)
        y = rnd.uniform(-4, 3)
        if (abs(x) < 1.3 and -1.0 < y < 1.2) or y < -3.2:
            continue
        s = rnd.uniform(0.25, 1.1) * (1.0 if y < 3 else 1.8)
        B.boulder(E, (x, y, -0.3 - 0.03 * y), (s * 1.6, s, s * 0.45), 'rock' if rnd.random() < 0.6 else 'rock_dark', rnd)
    # his rock: a flat top at z 0
    E.cyl((0, 0.1, -0.6), (0.05, 0.15, 0.0), 0.95, 'rock', r2=0.8, segs=9)
    B.boulder(E, (1.0, -0.5, -0.35), (1.1, 0.9, 0.35), 'rock_dark', rnd)
    B.boulder(E, (-1.2, 0.6, -0.4), (1.3, 1.0, 0.45), 'rock', rnd)

    # --- the skull on a pole, the broken purple post
    # the skull: as near as he is, big (a mutant's), on a short pole
    sx, sy = -6.1, 0.0
    E.cyl((sx, sy, -0.4), (sx + 0.04, sy, 0.72), 0.05, 'pole', segs=8)
    skull(E, (sx + 0.04, sy, 0.9), 1.3)
    E.cyl((1.1, 1.8, -0.4), (1.12, 1.8, 0.55), 0.07, 'post', segs=10)
    E.cyl((1.12, 1.8, 0.55), (1.1, 1.8, 0.62), 0.11, 'post', segs=10)
    E.cyl((-9.5, 3.0, -0.5), (-9.6, 3.0, 1.0), 0.1, 'pole', segs=8)

    # --- the marks
    E.marker('at_ninja', (0, 0.1, 0.02))
    E.marker('city', (CITY[0], CITY[1], 80))
    E.marker('cam_intro', (0.4, -3.0, 1.45), 38)
    E.marker('look_intro', (CITY[0], CITY[1], 60))


# Azimuths (degrees, from +x towards +y) of the four moonlit breaks in the painted sky, where light falls
# through the clouds in shafts; found from where gSEQ1_LAYER1 has them while the camera pans.
SHAFTS = (143, 104, 75, 51)


SKY_UV = ((0.0, 0.0, 1.0), 0.0, 360.0, 0.0, 60.0)


def cloud_material(E):
    """The clouds' paint, by direction from the camera: dark swirls; round each break in the clouds the
    curls pale, brightest at the bottom, in a peak, as gSEQ1_LAYER1 has them."""
    import numpy as np
    W, H = 4096, 512
    sw = T.warped(W, H, 14, 31, warp=2.6)
    az = np.linspace(0, 360, W, endpoint=False)[None, :]
    el = np.linspace(0, 60, H)[:, None]
    glow = np.zeros((H, W))
    for s in SHAFTS:
        # a peak: wide at the bottom of the deck (el 3..6), narrowing upwards
        half = np.clip(22 - (el - 3) * 1.3, 0, None)
        glow = np.maximum(glow, np.clip(1 - np.abs(az - s) / np.maximum(half, 1e-3), 0, 1) * np.clip(1 - (el - 3) / 17, 0, 1) ** 0.6)
    v = sw * 0.8 + glow * 0.85 * (0.6 + sw * 0.8) - el / 60 * 0.6
    tones = [T.rgb(c) for c in ('#0a0c3c', '#141c56', '#22307a', '#3a4c92', '#7482b8', '#b4bcdc')]
    k = np.clip(((v - 0.05) / 1.1 * len(tones)).astype(int), 0, len(tones) - 1)
    T.image('t_cloud_preview', np.array(tones)[k]).save_render('/tmp/n3d/cloudtex.png')
    col = np.array(tones)[k]
    img = T.image('t_cloud', col)
    E.mat('cloud', color='#ffffff', image=img, roughness=1.0)
    tex = next(n for n in E.mats['cloud'][0].node_tree.nodes if n.type == 'TEX_IMAGE')
    tex.interpolation = 'Linear'


def clouds(E, rnd):
    """The storm: a ceiling of cloud over everything, its underside rolling down in curls towards the
    horizon; at four breaks moonlight falls through in shafts and lights the curls round them, as painted."""
    for k in range(32):
        a0 = 18 + k * 5.8
        lit = min(abs(a0 - s) for s in SHAFTS) < 4.5
        balls = []
        for j in range(34):
            a = math.radians(a0 + rnd.uniform(-4, 4))
            d = rnd.uniform(1300, 2900)
            r = rnd.uniform(110, 230)
            # the underside rises with distance; curls hang below it; the deck is thick above
            z = 140 + (d - 1300) * 0.12 + r * 0.4 + rnd.random() ** 2 * 420
            balls.append((math.cos(a) * d, math.sin(a) * d, z, r, (1.3, 1.3, 0.8)))
        T.sky_uv(T.metaballs(E, f'cloud{k}', balls, 'cloud', resolution=18, decimate=0.12).data, *SKY_UV)
        # the frilled underside: small curls along the bottom of the deck, the moonlit ones pale
        balls = []
        for j in range(40):
            a = math.radians(a0 + rnd.uniform(-3.2, 3.2))
            d = rnd.uniform(1300, 2000)
            r = rnd.uniform(35, 80)
            z = 120 + (d - 1300) * 0.12 + rnd.uniform(0, 160)
            balls.append((math.cos(a) * d, math.sin(a) * d, z, r, (1.6, 1.6, 0.9)))
        T.sky_uv(T.metaballs(E, f'curls{k}', balls, 'cloud', resolution=12, decimate=0.2).data, *SKY_UV)
    # the ceiling: nearer and higher, darker, covering the top of the picture down to the deck
    for k in range(6):
        balls = []
        for j in range(70):
            a = math.radians(rnd.uniform(8 + k * 33, 48 + k * 33))
            d = rnd.uniform(450, 1500)
            balls.append((math.cos(a) * d, math.sin(a) * d, 380 + d * 0.12 + rnd.uniform(0, 120), rnd.uniform(150, 260), (1.6, 1.6, 0.55)))
        T.sky_uv(T.metaballs(E, f'ceiling{k}', balls, 'cloud', resolution=26, decimate=0.12).data, *SKY_UV)
    # the shafts: flat wedges of light, from the break down to the plain, facing the camera
    for s in SHAFTS:
        for w0, dw in ((-60, 90), (50, 60)):
            a = math.radians(s)
            d = 2100
            cx, cy = math.cos(a) * d, math.sin(a) * d
            tx, ty = -math.sin(a), math.cos(a)
            top = 330
            u0, u1 = w0, w0 + dw
            pts = [(cx + tx * u0 * 0.4, cy + ty * u0 * 0.4, top), (cx + tx * u1 * 0.4, cy + ty * u1 * 0.4, top),
                   (cx + tx * (u1 * 2.2 + 120), cy + ty * (u1 * 2.2 + 120), 0), (cx + tx * (u0 * 2.2 + 120), cy + ty * (u0 * 2.2 + 120), 0)]
            E.quad(pts, 'shaft', double=True)


def city(E, rnd):
    """A crowd of towers on a rise: tall in the middle, spires, lit windows here and there."""
    cx, cy = CITY
    E.cyl((cx, cy, -0.8), (cx, cy, 6), 260, 'tower', r2=200, segs=14)
    for k in range(95):
        a = rnd.uniform(0, 2 * math.pi)
        r = 220 * math.sqrt(rnd.random())
        x, y = cx + math.cos(a) * r * 1.4, cy + math.sin(a) * r * 0.7
        tall = (1 - r / 240) ** 1.5
        h = rnd.uniform(25, 60) + tall * rnd.uniform(60, 230)
        w, dpt = rnd.uniform(16, 42), rnd.uniform(16, 42)
        E.box((x, y, h / 2), (w, dpt, h), 'tower')
        if rnd.random() < 0.35:
            E.box((x, y, h + h * 0.08), (w * 0.6, dpt * 0.6, h * 0.16), 'tower')
        if rnd.random() < 0.25:
            E.cyl((x, y, h), (x, y, h + rnd.uniform(30, 90)), rnd.uniform(1.5, 4), 'tower', r2=0.5, segs=6)
        # windows on the face towards the camera (-y)
        T.windows(E, 'win_y' if rnd.random() < 0.7 else 'win_g', x - w / 2, x + w / 2, 8, h - 4, y - dpt / 2, rnd,
                  cols=max(2, int(w / 7)), rows=max(2, int(h / 9)), lit=0.07, w=3.0, h=4.0)
    # two needles over everything, as in the painting
    for (dx, h) in ((-60, 420), (90, 360)):
        E.cyl((cx + dx, cy + 20, 0), (cx + dx, cy + 20, h), 9, 'tower', r2=3, segs=8)


def skull(E, c, k=1.0):
    from core3d import env  # noqa: F401
    x, y, z = c
    with E.at((x, y, z)):
        _skull(E, k)


def _skull(E, k):
    x, y, z = 0, 0, 0
    E.sphere((x, y + 0.01 * k, z + 0.02 * k), 0.13 * k, 'bone', segs=(16, 12))
    E.sphere((x, y - 0.06 * k, z - 0.06 * k), 0.09 * k, 'bone', segs=(12, 8))      # face
    E.box((x, y - 0.06 * k, z - 0.15 * k), (0.12 * k, 0.09 * k, 0.05 * k), 'bone')  # jaw
    for sx in (-1, 1):
        E.sphere((x + sx * 0.045 * k, y - 0.125 * k, z - 0.03 * k), 0.035 * k, 'void', segs=(8, 6))
    E.box((x, y - 0.15 * k, z - 0.09 * k), (0.025 * k, 0.02 * k, 0.03 * k), 'void')
