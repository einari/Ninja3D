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
    """Height of the street's ground. The bar stands on the top of a hill: to the left and beyond, the ground falls
    six metres into a hollow, with a second, lower hill in it 20 m off. Read from aSEQ3_CHASE: the kid comes down
    the far ground a speck, the mutant shows whole on the far hill, both are gone in the hollow, and they come up
    over the edge of the near hill head first. (The same function is in apps/web/src/shots/city.ts.)"""
    t = -(x + 0.8) * 0.92 + (y - 6.3) * 0.39          # metres beyond the edge of the hill top
    h = -6.0 * smooth01(0.0, 5.0, t)
    h += 4.6 * math.exp(-((x + 8.5) ** 2 + (y - 20.5) ** 2) / (2 * 3.4 ** 2)) * smooth01(3.0, 7.0, t)
    return h


def materials(E):
    # The colours are the paintings', counted (gSEQ3_LAYER1: the tenement #000b1b and #00000b, its lit foot
    # #372f4b and #2f2343, the mounds #27132f; LAYER2: one navy #000b2f with #001337 on its edges; LAYER3: the sky
    # #071f43, silhouettes #072347 to #1f375b paler with distance, the plume of light #2b3f5f). What is written
    # here is what shows as that (tools/look/paint.py). The big dark shapes are unlit: a silhouette of 1996 is
    # one flat tone whatever light is near it.
    T.painted(E, 'cobble', '#6f5277', dark='#4a4068', light='#776a8a', tile=3, scale=8, seed=2, amount=0.9, posterize=3, unlit=True)
    # (round 6: soft and large - at this contrast and grain the far road was a camouflage of blotches)
    T.painted(E, 'road', '#00415f', dark='#00304f', light='#0c4868', tile=8, scale=2, seed=4, amount=0.35, unlit=True)
    T.painted(E, 'pink_wall', '#7f7791', dark='#776a8a', light='#8a7a94', tile=8, scale=2, seed=6, amount=0.5, streaks=0.25, unlit=True)
    T.painted(E, 'tenement', '#00415f', dark='#000041', light='#104a6a', tile=6, scale=3, seed=7, amount=0.5, streaks=0.3, unlit=True)
    T.painted(E, 'ruin', '#004177', dark='#003a6c', light='#00527f', tile=10, scale=3, seed=9, amount=0.5, unlit=True)
    T.flat(E, 'ruin_far', '#4a6f92', unlit=True)
    T.flat(E, 'ruin_mid', '#275a80', unlit=True)
    E.mat('plume', color='#ffffff', image=glow_image(), unlit=True, roughness=1.0)
    T.flat(E, 'haze_ground', '#3a658a', unlit=True)
    T.flat(E, 'haze_near', '#527397', unlit=True)
    T.painted(E, 'concrete', '#004177', dark='#003a6c', light='#00527f', tile=4, scale=4, seed=11, amount=0.5, unlit=True)
    T.flat(E, 'metal', '#00527f', unlit=True)
    T.flat(E, 'post', '#b4aecb', unlit=True)       # (white in the lamp's own light)
    T.flat(E, 'dark', '#0a0a18')
    T.flat(E, 'door', '#6a5a7a')
    T.flat(E, 'door_d', '#2a2038')
    T.flat(E, 'sign_red', '#d02050')
    T.flat(E, 'sign_box', '#944a73', unlit=True)       # (the sign's panel: dark red, #4f0f2b)
    T.flat(E, 'car', '#8a2a1a')
    T.flat(E, 'car_glass', '#1c1c38')
    T.flat(E, 'car_dark', '#0c0c1c')
    T.flat(E, 'car_hub', '#6a6e88')
    T.flat(E, 'car_lamp', '#c8c8a0')
    T.flat(E, 'car_tail', '#7a1418')
    T.flat(E, 'car_bar_red', '#a01820')
    T.flat(E, 'car_bar_blue', '#2030a0')
    T.flat(E, 'tyre', '#0e0e1c')
    T.flat(E, 'cable', '#00003a', unlit=True)
    T.flat(E, 'pipe', '#8f86ac', unlit=True)
    T.flat(E, 'pipe_dark', '#6f5277', unlit=True)
    T.flat(E, 'cloth', '#00003a', unlit=True)
    T.flat(E, 'win_lit', '#e8c060', unlit=True)
    T.flat(E, 'win_cold', '#8ab0e0', unlit=True)
    # the neon: three lengths of tube on circuits of their own (Wil, dho, rse), the frame round them, and the
    # strip over the door; the shots flicker them one by one (shots/city.ts)
    for part in ('a', 'b', 'c', 'frame', 'door'):
        T.flat(E, f'unlit_neon_{part}', '#ff3cb4', unlit=True)
    # (the door: a frame as dark as the wall round leaves of grey-lilac, #434363 with #373b53)
    T.flat(E, 'door_leaf', '#8a8aa2', unlit=True)
    T.flat(E, 'door_frame', '#00415f', unlit=True)
    T.flat(E, 'wall_lit_a', '#7f7791', unlit=True)
    T.flat(E, 'wall_lit_b', '#776a8a', unlit=True)
    T.flat(E, 'wall_lit_c', '#6f5277', unlit=True)
    T.flat(E, 'unlit_lamp', '#f0f4ff', unlit=True)
    T.flat(E, 'unlit_lamp_y', '#ffe0a0', unlit=True)
    T.flat(E, 'shaft', '#7a8fa8', unlit=True, double=True)
    T.flat(E, 'pool', '#b4b4c8', unlit=True, double=True)


def build(E):
    materials(E)
    rnd = random.Random(5)
    T.sky_dome(E, 'sky', [(0.0, '#2c5c80'), (0.12, '#1c5078'), (1.0, '#124a74')], radius=3000)     # (round 6: counted again, the sky is #00183c - it showed #0c2858)
    #     # shows as #071f43: one flat navy, as painted

    # --- the ground: the road up the middle, cobbles, the mounds in front
    xs = [-70 + 1.5 * i for i in range(75)]
    # (to 64 m: beyond, the land falls away to the far city - a road going on up the picture hid it)
    ys = [-10 + 1.5 * i for i in range(35)] + [46 + 6 * i for i in range(4)]
    # (round 6: one smooth skin with shared corners. As separate flat squares every one took the light at its own
    # angle and the hills were a chequerboard.)
    # (from 60 m on it lies in the haze: 1996 has dark ground only along the very foot of the picture)
    rb = bmesh.new()
    ruv = rb.loops.layers.uv.new('UVMap')
    grid = [[rb.verts.new((x, y, ground(x, y))) for y in ys] for x in xs]
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            f = rb.faces.new([grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]])
            for lp in f.loops:
                lp[ruv].uv = (lp.vert.co.x / 8.0, lp.vert.co.y / 8.0)
    T.obj(E, 'road', rb, 'road', smooth=True)
    for k in range(60):
        x, y = rnd.uniform(-9, 9), rnd.uniform(-1, 9)
        if abs(x - 2.2) < 1.8 and y > 7:
            continue
        s = rnd.uniform(0.5, 1.6) * (1.4 if y < 3 else 1.0)
        B.boulder(E, (x, y, ground(x, y) - 0.25), (s * 1.4, s, s * 0.32), 'cobble', rnd, n=12)
    # the pool of the lamp's light round its foot
    # (it lies on the ground: over the edge of the hill it follows the slope down)
    bm = bmesh.new()
    c = 0.5
    for i in range(-10, 10):
        for j in range(-5, 5):
            x0, y0 = 1.2 + i * c, 8.6 + j * c
            if ((x0 + c / 2 - 1.5) / 2.7) ** 2 + ((y0 + c / 2 - 8.9) / 1.2) ** 2 > 1:
                continue
            bm.faces.new([bm.verts.new((x, y, ground(x, y) + 0.04)) for x, y in ((x0, y0), (x0 + c, y0), (x0 + c, y0 + c), (x0, y0 + c))])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
    T.obj(E, 'pool', bm, 'pool', smooth=False)

    tenement(E, rnd)
    lamp_post(E, (2.2, 9.6, 0))
    # the pipe that has come down from the wall: from the foot of the lamp, where it is white, out to the bottom right
    way = [(2.2, 9.4, 0.18), (2.55, 7.4, 0.24), (2.9, 5.6, 0.22), (3.2, 3.4, 0.18), (3.6, 1.0, 0.14)]
    for n, (a, b) in enumerate(zip(way, way[1:])):
        m = 'pipe' if n < 2 else 'pipe_dark'
        E.cyl(a, b, 0.17, m, segs=14)
        q = [a[k] + (b[k] - a[k]) * 0.94 for k in range(3)]
        E.cyl(q, b, 0.23, m, segs=14)                                 # its flanges
    E.sphere(way[2], 0.25, 'pipe', segs=(12, 8))
    # two mounds of purple in front at the left, smooth as they are painted
    for x, y, r, h in ((-3.3, 3.5, 2.5, 0.50), (-1.9, 5.3, 1.7, 0.34)):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=36, v_segments=14, radius=1.0)
        uv = bm.loops.layers.uv.new('UVMap')
        for v in bm.verts:
            v.co = (x + v.co.x * r, y + v.co.y * r * 0.62, ground(x, y) - 0.02 + v.co.z * h * (1 + 0.12 * math.sin(3 * v.co.x + x)))
        for fc in bm.faces:
            for lp in fc.loops:
                lp[uv].uv = (lp.vert.co.x / 3, lp.vert.co.y / 3)
        T.obj(E, f'mound{int(r * 10)}', bm, 'cobble', smooth=True)

    overpass(E, rnd)
    middle(E, rnd)
    ruins(E, rnd)

    # --- lights (the shots switch the lamp; the neon is pink, the street lamp white)
    E.light((CORNER + 3.5, FRONT - 1.5, 5.0), color='#ff3a8a', intensity=30.0, range_=12.0, name='lamp_neon')
    # (where the street lamp's light is: out in front of the wall beside the post, so its dome falls on the wall
    # round the corner and the door, and its pool on the ground at the post's foot)
    E.light((CORNER + 0.9, FRONT - 1.3, 3.6), color='#d0c0ff', intensity=40.0, range_=9.0, name='lamp_street')

    # --- marks: the crane from the roofs to the street, the path of the chase
    # (the camera comes down without tilting; the far city's turn is made by turning the far city, Sets.tiltFar)
    E.marker('cam_top', (0.0, 0.0, 14.0), 55)
    E.marker('look_top', (1.0, 30.0, 18.2))
    E.marker('cam_street', (0.0, 0.0, 1.2), 55)
    E.marker('look_street', (1.0, 30.0, 5.4))
    E.marker('chase_far', (-6.0, 22.0, 0.0))
    E.marker('chase_turn', (-1.5, 6.0, 0.0))
    E.marker('chase_near', (6.0, 3.0, 0.0))


def tenement(E, rnd):
    x0, x1 = CORNER, 26.0
    y0, y1 = FRONT, 30.0
    # ground floor, rounded at the corner, lit pink
    r = 1.6
    G = 8.0      # the ground floor is tall: a shop front, the neon on it
    # (gSEQ3_LAYER1 at four times its size: the wall is flat and as navy-black as the house over it; on it the
    # street lamp's light lies in a DOME - straight up the corner by the post, over the sign, and down in a curve
    # to the right of the door - lilac #372f4b, with a rim of #2f2343 and of #27132f round it. Three flat
    # patches, one in the other; the lamps of the place add to them (the neon's pink comes and goes on them).)
    E.box(((x0 + x1) / 2, (y0 + y1) / 2, G / 2), (x1 - x0, y1 - y0, G), 'tenement')
    for k, (mat, grow) in enumerate((('wall_lit_c', 0.5), ('wall_lit_b', 0.25), ('wall_lit_a', 0.0))):
        pts = [(x0 + 0.02, y0 - 0.02 - 0.01 * k, 0.0)]
        H, W = 6.9 + grow, 3.9 + grow
        for i in range(25):
            a = math.pi / 2 * i / 24
            pts.append((x0 + 0.02 + W * math.cos(a), y0 - 0.02 - 0.01 * k, H * math.sin(a)))
        for i in range(1, len(pts) - 1):
            E.quad([pts[0], pts[i], pts[i + 1], pts[i + 1]], mat)
    E.box(((x0 + x1) / 2, y0 - 0.15, G + 0.1), (x1 - x0 + 0.3, 0.6, 0.3), 'concrete')        # a ledge
    # The house stands on the hill top, and the hill falls away along its side: it goes on down into the ground
    # as a footing of the same wall, to below the hollow. (It stopped at the level of its door and hung in the
    # air over the slope.)
    D = 8.0
    E.box(((x0 + x1) / 2, (y0 + y1) / 2, -D / 2), (x1 - x0, y1 - y0, D), 'tenement')
    E.box((x0 - 0.1, (y0 + r + y1) / 2, 0.0), (0.25, y1 - y0 - r, 0.5), 'concrete')          # a course where the floor is
    E.box(((x0 + x1) / 2, y0 - 0.05, 0.35), (x1 - x0, 0.3, 0.7), 'concrete')                 # the plinth
    # the door of the bar (gSEQ3_NEON1/2): a lift door. A heavy metal frame with rounded shoulders stands out
    # of the wall; in it two sliding leaves that meet at a seam down the middle, a rail across each, a small
    # barred window low at the seam; over it the indicator box, its strip lit pink with the neon
    dx, dw, dh = 4.9, 1.3, 2.7
    E.box((dx, y0 - 0.1, (dh + 0.25) / 2), (dw + 0.7, 0.3, dh + 0.25), 'door_frame')
    for sg in (-1, 1):                                             # the rounded shoulders of the frame
        E.cyl((dx + sg * (dw / 2 + 0.0), y0 + 0.05, dh + 0.05), (dx + sg * (dw / 2 + 0.0), y0 - 0.25, dh + 0.05), 0.4, 'door_frame', segs=20)
    E.box((dx, y0 - 0.1, dh + 0.25), (dw, 0.3, 0.4), 'door_frame')
    E.box((dx, y0 - 0.2, dh / 2 + 0.02), (dw, 0.14, dh), 'dark')                       # the opening
    for sg in (-1, 1):
        cxl = dx + sg * (dw / 4 + 0.006)
        E.box((cxl, y0 - 0.22, dh / 2 + 0.02), (dw / 2 - 0.03, 0.12, dh - 0.06), 'door_leaf')
        E.box((cxl, y0 - 0.29, 1.05), (dw / 2 - 0.03, 0.03, 0.07), 'door_frame')         # rails
        E.box((cxl, y0 - 0.29, 2.05), (dw / 2 - 0.03, 0.03, 0.05), 'door_frame')
        E.box((cxl, y0 - 0.285, 2.4), (dw / 2 - 0.2, 0.02, 0.4), 'door_frame')           # a sunk panel above
    E.box((dx, y0 - 0.29, dh / 2), (0.035, 0.03, dh - 0.06), 'dark')                      # the seam
    E.box((dx, y0 - 0.292, 0.62), (0.42, 0.03, 0.36), 'dark')                             # the barred window
    for k in range(4):
        E.box((dx - 0.15 + k * 0.1, y0 - 0.3, 0.62), (0.02, 0.02, 0.36), 'door_frame')
    E.box((dx, y0 - 0.3, 0.62), (0.42, 0.02, 0.02), 'door_frame')
    E.box((dx, y0 - 0.2, 0.06), (dw + 0.3, 0.5, 0.12), 'concrete')                        # the sill
    E.box((dx, y0 - 0.3, dh + 0.78), (1.5, 0.36, 0.46), 'sign_box')                       # the indicator
    E.box((dx, y0 - 0.49, dh + 0.78), (1.3, 0.03, 0.26), 'dark')
    E.box((dx, y0 - 0.5, dh + 0.86), (1.2, 0.02, 0.05), 'unlit_neon_door')
    # the neon over the bar: Wildhorse in pink glass tubes, in a dark frame on the wall, the frame's left
    # edge where the picture of 1996 has it, its length the word's
    w = neon(E, (3.25, y0 - 0.42), 4.6, 1.05)
    cx, wid = 2.7 + (w + 1.1) / 2, w + 1.1
    E.box((cx, y0 - 0.2, 5.15), (wid + 0.6, 0.25, 1.75), 'sign_box')
    E.box((cx, y0 - 0.33, 5.15), (wid + 0.3, 0.03, 1.5), 'dark')
    E.box((cx, y0 - 0.36, 5.15), (wid, 0.02, 1.36), 'unlit_neon_frame')
    E.box((cx, y0 - 0.37, 5.15), (wid - 0.1, 0.02, 1.3), 'dark')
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
    fire_escape(E, (x0 + 5.5, y0 - 0.9, 9.4), 5)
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
    E.cyl((x, y, z), (x, y, z + 0.9), 0.24, 'post', r2=0.14, segs=14)
    E.cyl((x, y, z + 0.9), (x, y, z + 12.0), 0.1, 'post', r2=0.08, segs=12)
    E.torus((x, y, z + 0.9), 0.15, 0.04, 'post')
    for k in range(4):
        E.torus((x, y, z + 3.0 + k * 2.4), 0.1, 0.03, 'post')
    # the floodlight: an arm to the left, a wedge of a head pointing down at the street
    E.cyl((x, y, z + 4.6), (x - 0.9, y - 0.2, z + 4.9), 0.05, 'post', segs=6)
    # (a big pale capsule of a head, 40 pixels long in the picture, lit underneath)
    E.box((x - 1.3, y - 0.25, z + 4.85), (1.05, 0.44, 0.34), 'post', rot=(0, -12, 8))
    E.cyl((x - 1.8, y - 0.32, z + 4.74), (x - 1.84, y - 0.33, z + 4.73), 0.2, 'post', segs=12)
    E.box((x - 1.3, y - 0.25, z + 4.66), (0.95, 0.36, 0.04), 'unlit_lamp', rot=(0, -12, 8))
    # a sign with an arrow under it, the red pennant over it
    E.box((x - 0.75, y - 0.1, z + 4.15), (1.0, 0.06, 0.32), 'dark')
    E.box((x - 0.75, y - 0.14, z + 4.15), (0.8, 0.02, 0.06), 'sign_red')
    # the pennant: a red triangle flying to the left
    E.quad([(x - 0.08, y - 0.14, z + 5.2), (x - 0.08, y - 0.14, z + 5.75), (x - 0.95, y - 0.16, z + 5.42), (x - 0.95, y - 0.16, z + 5.42)], 'sign_red', double=True)
    E.box((x - 0.05, y - 0.12, z + 4.7), (0.24, 0.24, 0.5), 'metal')
    # a bracket of small lamps at the top
    E.cyl((x, y, z + 11.6), (x - 0.8, y - 0.1, z + 11.8), 0.04, 'post', segs=6)
    E.box((x - 0.9, y - 0.1, z + 11.75), (0.4, 0.22, 0.14), 'post')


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
    y = 13.4
    z0, z1 = 7.5, 8.9
    xl, xr = -8.4, 2.1
    E.box(((xl + xr) / 2, y, (z0 + z1) / 2), (xr - xl, 2.6, z1 - z0), 'concrete')
    E.box(((xl + xr) / 2, y - 1.35, z1 + 0.15), (xr - xl, 0.2, 0.3), 'concrete')     # the parapet
    for x in (-6.0, -3.4, -0.8):                                                       # the ports: long ovals
        for (mat, ry, hw, d) in (('metal', 0.44, 0.52, 0.06), ('ruin', 0.32, 0.5, 0.1)):
            E.box((x, y - 1.3 - d, 8.2), (hw * 2, 0.06, ry * 2), mat)
            for sg in (-1, 1):
                E.cyl((x + sg * hw, y - 1.3 - d + 0.03, 8.2), (x + sg * hw, y - 1.3 - d - 0.03, 8.2), ry, mat, segs=16)
    # the arch: the underside comes down to the pylon and to the ruin in two haunches
    E.box((xl + 1.4, y, 6.5), (3.2, 2.4, 1.3), 'concrete', rot=(0, -40, 0))
    E.box((xr - 1.4, y, 6.5), (3.2, 2.4, 1.3), 'concrete', rot=(0, 40, 0))
    # the pylon: a square tower from the hollow's floor to far over the bridge, knobbed with platforms, the dish
    # on its top leaning out to the right
    px = xl + 0.3
    E.box((px, y, 7.0), (0.95, 1.2, 32.0), 'concrete')
    for z in (11.0, 14.0, 17.0, 20.0):
        E.box((px + 0.2, y - 0.2, z), (1.5, 1.6, 0.3), 'concrete')
        E.box((px + 1.3, y - 0.9, z + 0.9), (0.1, 0.1, 1.4), 'metal')
    E.cyl((px, y, 28.0), (px + 0.3, y, 23.6), 0.1, 'metal', segs=6)
    dish(E, (px + 0.8, y - 0.6, 23.4), 1.1)
    E.cyl((px + 0.8, y - 0.9, 23.6), (px + 3.0, y - 1.4, 25.0), 0.05, 'metal', segs=5)    # its feed arm, far out
    # the ruin the bridge runs into: against the side of the bar's house, leaning, to the top of the picture
    E.box((1.9, y + 0.5, 20.0), (1.3, 5.0, 60.0), 'ruin')
    E.box((1.4, y + 0.5, 15.0), (1.0, 4.0, 14.0), 'ruin', rot=(0, -7, 0))
    E.box((1.0, y + 0.5, 10.3), (0.9, 3.4, 3.4), 'ruin', rot=(0, -15, 0))
    for (mx, mz, mh) in ((0.5, 21.5, 1.8), (0.9, 22.0, 2.5), (1.3, 22.2, 1.3)):
        E.cyl((mx, y, mz), (mx + 0.12, y, mz + mh), 0.05, 'metal', segs=5)
    # cables hanging from the deck in loops, and a few broken ends
    for k in range(8):
        x0 = xl + 0.9 + k * 1.05 + rnd.uniform(-0.25, 0.25)
        x1 = x0 + rnd.uniform(0.9, 2.4)
        B.cable(E, (x0, y - 1.2, z0), (min(x1, xr - 0.4), y - 1.2 + rnd.uniform(-0.3, 0.3), z0), sag=rnd.uniform(0.8, 2.8), r=0.05, mat='cable', n=14)
    for k in range(4):
        x = xl + 1.8 + k * 2.1
        E.cyl((x, y - 1.2, z0), (x + 0.15, y - 1.2, z0 - rnd.uniform(1.8, 4.0)), 0.05, 'cable', segs=5)


def middle(E, rnd):
    """The street beyond: the lamps down in the hollow, the wrecked red car far off, rubble; the leaning ruin
    behind the bar that the bridge runs into."""
    # (the lamps as the picture has them under the bridge: one big, two small behind it, each further off)
    for (lx, ly) in ((-3.3, 26.0), (-3.6, 50.0), (-1.0, 90.0)):
        lamp(E, (lx, ly, ground(lx, ly)), 6.0 + 6.0)
    car(E, (-8.2, 20.0, ground(-8.2, 20.0)))            # a speck of red at the foot of the picture, left
    for k in range(20):
        bx, by = rnd.uniform(-10, 4), rnd.uniform(18, 34)
        B.boulder(E, (bx, by, ground(bx, by) - 0.1), (rnd.uniform(0.4, 1.2),) * 2 + (0.4,), 'concrete', rnd, n=10)
    # behind the tenement on the right: more blocks, darker
    E.box((10.0, 40.0, 14.0), (14.0, 8.0, 28.0), 'ruin')


def lamp(E, c, h):
    x, y, z = c
    E.cyl((x, y, z), (x, y, z + h), 0.08, 'post', segs=8)
    E.cyl((x, y, z + h), (x + 0.5, y, z + h + 0.1), 0.05, 'post', segs=6)
    E.box((x + 0.6, y, z + h + 0.05), (0.4, 0.2, 0.1), 'post')
    E.box((x + 0.6, y, z + h - 0.01), (0.34, 0.16, 0.02), 'unlit_lamp')


def car(E, c):
    """The wreck on the far hill: a saloon down on its rims, a wheel gone, the bonnet up, nose down the slope."""
    cars.car(E, c, 18, kind='saloon', paint='car', tyre='tyre', pitch=4, wreck=True)


def ruins(E, rnd):
    """The ruined city beyond, in the fog (LAYER3 and the back of LAYER2): towers in silhouette, paler with
    distance, gantries between them; moonlight falls through the clouds in shafts from the upper left."""
    # LAYER3: far off and low, a skyline of works and chimneys in the haze, paler with distance; over it a great
    # plume of lit cloud, a mountain of it, brightest at its heart; a pale flat ground from there to the street
    # (in the street's picture it lies under the bridge, six degrees BELOW the level of the lens: the land falls
    # away beyond the hollow, the city stands 30 m lower, 300 m off; its light a mound no higher than our eyes)
    E.quad([(-400, 60, -5.9), (400, 60, -5.9), (400, 215, -5.9), (-400, 215, -5.9)], 'haze_ground')
    E.quad([(-400, 215, -5.9), (400, 215, -5.9), (400, 262, -26), (-400, 262, -26)], 'haze_ground')
    E.quad([(-400, 262, -26), (400, 262, -26), (400, 900, -26), (-400, 900, -26)], 'haze_ground')
    for k in range(70):
        y = rnd.uniform(275, 360)
        x = rnd.uniform(-230, 40)
        far = y > 320
        h = rnd.uniform(14, 40) + (rnd.uniform(15, 55) if abs(x + 98) < 70 else 0)       # (towers: they stand tall in the light)
        w, d = rnd.uniform(6, 22), rnd.uniform(6, 14)
        mat = 'ruin_far' if far else 'ruin_mid'
        E.box((x, y, -26 + h / 2), (w, d, h), mat)
        if rnd.random() < 0.4:                           # a chimney, a mast
            cx = x + rnd.uniform(-w / 3, w / 3)
            E.cyl((cx, y, -26 + h), (cx, y, -26 + h + rnd.uniform(15, 60)), rnd.uniform(1.0, 2.4), mat, segs=6)
        if rnd.random() < 0.3:
            E.box((x + w * 0.2, y, -26 + h + 2.5), (w * 0.5, d * 0.5, 5), mat)
    # the lit cloud behind it (gSEQ3_LAYER3): one great picture of light in haze, melting into the sky all round
    E.quad_uv([(-430, 420, -60), (230, 420, -60), (230, 420, 930), (-430, 420, 930)], [(0, 0), (1, 0), (1, 1), (0, 1)], 'plume')


def glow_image():
    """gSEQ3_LAYER3: light in haze. Palest round the tall chimney, swirls of cloud over it, strokes of light down to the left."""
    import numpy as np
    W, H = 1024, 1536
    ys, xs = np.mgrid[0:H, 0:W]
    u, v = xs / W, ys / H * 2.54                                       # (v from the bottom, 1 at 390 m)
    n = T.warped(W, H, 6, 41, warp=1.8, octaves=5)
    n2 = T.warped(W, H, 12, 47, warp=1.4, octaves=4)
    dx, dy = (u - 0.50) / 0.40, (v - 0.30) / 0.60
    r = np.sqrt(dx ** 2 + np.where(dy > 0, dy, dy * 1.6) ** 2)
    glow = np.clip(1.05 - r + 0.55 * (n - 0.5), 0, 1)
    curl = np.clip((n2 - 0.52) * 4, 0, 1)
    k = np.clip(glow ** 1.15 * (0.62 + 0.75 * curl), 0, 1)
    ray = np.clip(1 - np.abs((u - 0.50) + (0.30 - v) * 0.95 - 0.02) / 0.05, 0, 1) * (v < 0.36) * np.clip(v / 0.36, 0, 1)
    k = np.clip(k + 0.22 * ray, 0, 1)
    edge = np.clip(np.minimum(np.minimum(u, 1 - u) / 0.12, (1.3 - v) / 0.3), 0, 1)
    k = (np.round(k * edge * 14) / 14 * 0.6 + k * edge * 0.4)[..., None]
    sky, mid, pale = T.rgb('#0c4068'), T.rgb('#4a769c'), T.rgb('#b6c4d6')
    col = np.where(k < 0.45, sky + (mid - sky) * (k / 0.45), mid + (pale - mid) * ((k - 0.45) / 0.55))
    return T.image('t_plume', col)
