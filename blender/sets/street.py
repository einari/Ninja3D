"""The street - the city at night, where the chase begins.

From the paintings gSEQ3_LAYER1 (near: a tall dark tenement on the left, a washing line strung from it,
fire escapes, a satellite dish; at its foot the pink neon WILDHOUSE over an arched door, a street lamp,
a purple pavement), gSEQ3_LAYER2 (middle: a block with cables, a lamp post, a red car) and gSEQ3_LAYER3
(far: the skyline and a glow). The three scroll up at three speeds: here the camera cranes down from the
roofs to the street, and the parallax comes from the depth. Then the kid comes running up the street
with the mutant behind him (aSEQ3_CHASE).

The street runs along +y away from the camera.
"""
import math
import random

import bpy

from core3d import masonry as B
from core3d import surface as U
from core3d.rig import V
from sets import kit as K

TITLE = 'The street'
PAINTINGS = ['gSEQ3_LAYER1', 'gSEQ3_LAYER2', 'gSEQ3_LAYER3']


def build(E):
    K.materials(E)
    E.mat('pavement', tile=3.0, **U.flags('s_pavement', tile=3.0, stone='#4a3a5c', dark='#1c1428', seed=8))
    E.mat('asphalt', tile=6.0, **U.flags('s_asphalt', tile=6.0, stone='#24202e', dark='#0c0a12', seed=12, nx=1, ny=1))
    E.mat('tenement', tile=5.0, **U.stucco('s_tenement', tile=5.0, base='#2c3048', light='#3c4260', stain='#101220', seed=31, bare=0.06,
                                           under=('#2a2a3c', '#1c1c2c')))
    E.mat('block', tile=5.0, **U.stucco('s_block', tile=5.0, base='#1c2244', light='#2a3258', stain='#080a18', seed=37, bare=0.04))
    E.mat('neon', color='#ff4a9a', emission='#ff3a8a', strength=9.0, unlit=True)
    E.mat('neon_board', color='#3a1a3a', roughness=0.5)
    E.mat('window_dark', color='#0a0c18', roughness=0.2, metallic=0.3)
    E.mat('washing', color='#3a4a6a', roughness=0.9, double_sided=True)
    E.mat('car', tile=1.4, **U.metal('s_car', base='#a02020', rust='#3a1010', seed=44, amount=0.15))
    E.mat('glass', color='#1a2238', roughness=0.1, metallic=0.5)
    rnd = random.Random(5)

    # --- ground: the street up the middle, pavements both sides
    E.box_mm((-30, -20, -0.3), (30, 160, 0.0), 'asphalt')
    E.box_mm((-9, -20, 0.0), (-4.5, 160, 0.15), 'pavement')
    E.box_mm((4.5, -20, 0.0), (9, 160, 0.15), 'pavement')

    # --- the tenement on the left: 30 m, windows in rows, fire escapes, the dish
    x0, x1 = -22.0, -9.0
    top = 30.0
    E.box_mm((x0, -4, 0), (x1, 14, top), 'tenement')
    E.box_mm((x1, -4.2, top - 0.3), (x1 + 0.5, 14.2, top + 0.3), 'dressed')
    for fl in range(1, 9):
        z = 3.2 + fl * 3.2
        for y in (-2.5, 0.5, 3.5, 6.5, 9.5, 12.5):
            lit = rnd.random() < 0.18
            E.box_mm((x1 - 0.05, y - 0.55, z), (x1 + 0.02, y + 0.55, z + 1.5), 'window_lit' if lit else 'window_dark')
            E.box_mm((x1, y - 0.7, z - 0.15), (x1 + 0.18, y + 0.7, z), 'dressed')
        if fl % 2 == 0:                                   # a fire escape balcony
            E.box_mm((x1, 1.5, z - 0.2), (x1 + 1.2, 5.5, z - 0.1), 'iron')
            for y in (1.5, 5.5):
                E.cyl((x1 + 1.2, y, z - 0.1), (x1 + 1.2, y, z + 0.9), 0.025, 'iron', segs=6)
            E.cyl((x1 + 1.2, 1.5, z + 0.9), (x1 + 1.2, 5.5, z + 0.9), 0.025, 'iron', segs=6)
    dish = (x1 + 0.6, 2.0, top + 1.4)
    E.cyl((x1 + 0.2, 2.0, top), dish, 0.05, 'iron', segs=6)
    E.sphere(dish, 0.9, 'steel', segs=(16, 6))
    E.box_mm((x0 + 2, 6, top), (x0 + 4, 8, top + 2.5), 'block')               # a roof hut
    # the washing line from the top floor across the street, with washing
    a, b = V(x1 + 0.3, 6.0, top - 4.0), V(9.5, 10.0, 18.0)
    B.cable(E, a, b, sag=1.6, r=0.015)
    for i in range(1, 12):
        t = i / 12
        p = a.lerp(b, t) + V(0, 0, -1.6 * 4 * t * (1 - t))
        w, h = rnd.uniform(0.4, 0.9), rnd.uniform(0.5, 1.1)
        E.quad([(p.x - w / 2, p.y, p.z), (p.x + w / 2, p.y, p.z), (p.x + w / 2, p.y, p.z - h), (p.x - w / 2, p.y, p.z - h)], 'washing', double=True)

    # --- at its foot: the arched door, the neon sign, the lamp
    door_y = 4.0
    E.box_mm((x1 - 0.3, door_y - 1.0, 0), (x1 + 0.05, door_y + 1.0, 2.6), 'void')
    E.torus((x1 + 0.05, door_y, 2.6), 1.0, 0.12, 'dressed', axis=(1, 0, 0), segs=24, rsegs=6)
    E.box_mm((x1 + 0.05, door_y - 2.3, 3.0), (x1 + 0.25, door_y + 2.3, 4.2), 'neon_board')
    neon(E, 'Wildhouse', (x1 + 0.3, door_y, 3.6), 0.9)
    E.light((x1 + 1.5, door_y, 3.6), color='#ff3a8a', intensity=40.0, range_=12.0, name='lamp_neon')
    lamp_post(E, (x1 + 1.4, door_y + 3.8, 0.15), 5.0, rnd)
    E.light((x1 + 2.1, door_y + 3.8, 4.8), color='#c0d0ff', intensity=30.0, range_=12.0, name='lamp_street')

    # --- across the street: the middle block with cables, the car, another lamp
    E.box_mm((9, 6, 0), (24, 30, 22), 'block')
    for fl in range(1, 6):
        for y in (8, 12, 16, 20, 24, 28):
            E.box_mm((8.97, y - 0.5, 1.5 + fl * 3.6), (9.0, y + 0.5, 2.9 + fl * 3.6), 'window_lit' if rnd.random() < 0.12 else 'window_dark')
    for k in range(5):                                                            # cables across
        B.cable(E, V(-9, 16 + k * 7, 12 + rnd.uniform(-2, 4)), V(9, 18 + k * 7, 10 + rnd.uniform(-2, 4)), sag=1.2, r=0.02)
    lamp_post(E, (5.2, 24, 0.15), 5.0, rnd, side=-1)
    car(E, (3.0, 30.0, 0.0), rnd)
    # further up the street: more blocks on both sides, getting darker
    for side in (-1, 1):
        y = 18.0 if side < 0 else 34.0
        while y < 120:
            d = rnd.uniform(8, 16)
            h = rnd.uniform(12, 40)
            x = side * 9.0
            E.box_mm((min(x, x + side * 14), y, 0), (max(x, x + side * 14), y + d, h), 'block')
            y += d + rnd.uniform(0, 1.5)
    K.cityscape(E, -120, 120, 130, rows=((0, 15, 20, 45), (25, 60, 30, 70), (70, 120, 40, 90)), seed=4)

    # --- marks: the crane of the camera, where the chase runs
    E.marker('cam_top', (0.5, -14.0, 27.0), 52)
    E.marker('look_top', (0.5, 40.0, 27.0))
    E.marker('cam_street', (0.5, -14.0, 1.6), 52)
    E.marker('look_street', (0.5, 40.0, 1.9))
    E.marker('chase_far', (0.5, 70.0, 0.0))
    E.marker('chase_near', (2.0, -10.0, 0.0))


def neon(E, text, c, size):
    """A neon word: Blender's text, bevelled into round tubes, standing out from a wall that faces +x."""
    cu = bpy.data.curves.new('neon', 'FONT')
    cu.body = text
    cu.size = size
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    cu.fill_mode = 'NONE'
    cu.bevel_depth = 0.035
    cu.bevel_resolution = 2
    cu.offset = 0.0
    ob = bpy.data.objects.new('neon_sign', cu)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = c
    ob.rotation_euler = (math.radians(90), 0, math.radians(90))
    ob.data.materials.append(E.mats['neon'][0])
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.convert(target='MESH')
    E.extra.append(ob)


def lamp_post(E, c, h, rnd, side=1):
    x, y, z = c
    E.cyl((x, y, z), (x, y, z + h), 0.08, 'iron', segs=8)
    E.cyl((x, y, z + h), (x + side * 0.8, y, z + h + 0.2), 0.05, 'iron', segs=6)
    E.box((x + side * 0.85, y, z + h + 0.1), (0.5, 0.28, 0.14), 'steel')
    E.box((x + side * 0.85, y, z + h + 0.02), (0.42, 0.22, 0.03), 'lamp_glow')


def car(E, c, rnd):
    x, y, z = c
    E.box((x, y, z + 0.6), (1.8, 4.3, 0.6), 'car')
    E.box((x, y - 0.2, z + 1.15), (1.6, 2.2, 0.5), 'glass')
    for dx, dy in ((-0.85, 1.35), (0.85, 1.35), (-0.85, -1.35), (0.85, -1.35)):
        B.tyre(E, (x + dx, y + dy, z + 0.33), rnd, mat='rubber', axis=(1, 0, 0), R=0.32, r=0.12)
