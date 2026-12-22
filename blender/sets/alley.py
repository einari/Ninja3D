"""The alley - where the kid is caught, the ninja lands, the fight is fought.

From the paintings gSEQ4_LAYER1 (the chase), gSEQ5_BACK (caught), gSEQ6_BACK (the legs), gSEQ8_BACK
(from above), gSEQ9_LAYER1 (the end of the alley), gSEQ13_BACK (the fence), gSEQ22_BACK (after):
they are one place seen from six cameras. A narrow alley between blue-grey rendered walls ends at a
tall building. In its wall a door sits back in a recess under a lamp, and the lamp throws a cone of
yellow light on the door and the ground: the only warm light in the alley. Two round vents with slats
above, a sewer grating at the foot of the wall. To the right of the building a fence of red-brown
planks with barrels, tyres and crates against it. Drainpipes, a big corner pillar on the left where a
street opens, and at the other end the alley opens on the ruined city.

The camera of the paintings looks along +y at the door.
"""
import math
import random

from core3d import masonry as B
from core3d.rig import V
from sets import kit as K

TITLE = 'The alley'
PAINTINGS = ['gSEQ4_LAYER1', 'gSEQ5_BACK', 'gSEQ6_BACK', 'gSEQ8_BACK', 'gSEQ9_LAYER1', 'gSEQ13_BACK', 'gSEQ22_BACK']
BACK = 8.0          # face of the end wall
WIDTH = 5.0         # half width of the alley
END = -26.0         # where it opens on the city


def build(E):
    K.materials(E)
    rnd = random.Random(7)
    more_paint(E)

    # --- ground: concrete slabs, a kerb along the walls
    E.box_mm((-16, END - 2, -0.3), (16, BACK + 4, 0.0), 'concrete', uv='box')
    for sx in (-1, 1):
        E.box_mm((sx * WIDTH - (0.35 if sx > 0 else -0.0), END, 0.0), (sx * WIDTH + (0.0 if sx > 0 else 0.35), BACK, 0.12), 'dressed')
    # a pipe lying along the ground on the left (gSEQ4_LAYER1)
    E.cyl((-10.5, 3.2, 0.16), (-7.3, 4.5, 0.16), 0.13, 'pipe', segs=12)
    E.cyl((-7.3, 4.5, 0.16), (-6.95, 4.64, 0.16), 0.18, 'dressed_smooth', segs=12)

    # --- the end wall with the door recess
    top = 13.0
    door_w, door_h, recess = 1.4, 2.5, 0.7
    E.box_mm((-WIDTH - 0.6, BACK, 0), (-door_w / 2, BACK + 1.2, top), 'stucco')
    E.box_mm((door_w / 2, BACK, 0), (2.0, BACK + 1.2, top), 'stucco')
    E.box_mm((-door_w / 2, BACK, door_h), (door_w / 2, BACK + 1.2, top), 'stucco')
    E.box_mm((-door_w / 2 - 0.1, BACK + recess, 0), (door_w / 2 + 0.1, BACK + recess + 0.2, door_h + 0.1), 'door')        # the door
    E.box_mm((-door_w / 2, BACK, 0), (-door_w / 2 + 0.06, BACK + recess, door_h), 'dressed')
    E.box_mm((door_w / 2 - 0.06, BACK, 0), (door_w / 2, BACK + recess, door_h), 'dressed')
    E.box_mm((-door_w / 2 - 0.25, BACK - 0.08, door_h), (door_w / 2 + 0.25, BACK + 0.1, door_h + 0.3), 'dressed')     # lintel
    E.box_mm((-0.12, BACK + recess - 0.02, 1.05), (-0.04, BACK + recess, 1.25), 'iron')                                 # handle
    E.box_mm((-door_w / 2 - 0.3, BACK - 0.25, 0), (door_w / 2 + 0.3, BACK, 0.12), 'dressed')                             # step
    # the lamp over the door, on a bracket
    E.box_mm((-0.06, BACK - 0.6, door_h + 0.9), (0.06, BACK, door_h + 1.0), 'iron')
    E.box_mm((-0.28, BACK - 0.85, door_h + 0.6), (0.28, BACK - 0.45, door_h + 0.9), 'steel')
    E.box_mm((-0.24, BACK - 0.82, door_h + 0.58), (0.24, BACK - 0.48, door_h + 0.6), 'lamp_glow')
    E.light((0, BACK - 0.7, door_h + 0.5), color='#ffc84a', intensity=60.0, range_=14.0, name='lamp_door')
    E.marker('door_lamp', (0, BACK - 0.65, door_h + 0.58))
    # gSEQ4_LAYER1 at four times its size: the door stands OPEN, its leaf swung out to the left with the light on
    # it; in the light a crate, a barrel beside it; the light lies on the ground in a yellow oval
    E.box((-1.02, BACK - 0.52, 1.2), (0.07, 1.25, 2.4), 'door', rot=(0, 0, -32))
    E.box((-1.0, BACK - 0.56, 1.25), (0.1, 0.12, 0.2), 'iron', rot=(0, 0, -32))
    K.crate(E, (0.5, BACK - 0.95, 0), 0.85, 6)
    K.barrel(E, (1.35, BACK - 0.6, 0))
    from sets import toonkit as T2
    T2.flat(E, 'unlit_pool_y', '#c7b700', unlit=True, double=True)
    T2.flat(E, 'unlit_pool_y2', '#baa400', unlit=True, double=True)
    for mat, k, z in (('unlit_pool_y2', 1.0, 0.012), ('unlit_pool_y', 0.82, 0.02)):
        pts = [(0.3 + 1.45 * k * math.cos(math.tau * i / 28), BACK - 1.3 + 0.8 * k * math.sin(math.tau * i / 28), z) for i in range(28)]
        for i in range(1, 27):
            E.quad([pts[0], pts[i], pts[i + 1], pts[i + 1]], mat)
    # its frame stands out of the wall with its corners cut off at the top, and takes the light (gSEQ6_BACK, gSEQ8_BACK)
    for sx in (-1, 1):
        E.box((sx * 0.84, BACK - 0.14, 1.08), (0.22, 0.42, 2.16), 'door')
        E.box((sx * 0.62, BACK - 0.14, 2.46), (0.20, 0.42, 0.84), 'door', rot=(0, -sx * 33, 0))
    E.box((0, BACK - 0.14, 2.80), (0.92, 0.42, 0.18), 'door')
    # the hood of the lamp: two blades that stand up from it
    for sx in (-1, 1):
        E.box((sx * 0.20, BACK - 0.62, door_h + 1.08), (0.05, 0.34, 0.40), 'steel_lit', rot=(0, sx * 24, 0))
    E.box((0, BACK - 0.65, door_h + 0.93), (0.66, 0.46, 0.08), 'steel_lit')
    # a black joint right across the wall under the upper floor, a ledge that catches the light at the height of a table
    E.box_mm((-WIDTH - 0.6, BACK - 0.03, 5.62), (2.02, BACK, 5.74), 'iron', solid=False)
    E.box_mm((-WIDTH - 0.6, BACK - 0.10, 5.44), (2.02, BACK, 5.62), 'stucco')
    E.box_mm((-WIDTH - 0.6, BACK - 0.16, 1.02), (-0.95, BACK, 1.12), 'dressed_smooth')
    E.box_mm((-WIDTH - 0.6, BACK - 0.10, 0.0), (-0.95, BACK, 1.02), 'stucco')
    E.box_mm((0.95, BACK - 0.16, 1.02), (2.02, BACK, 1.12), 'dressed_smooth')
    for x0, z0, w, h in ((-3.1, 6.6, 0.7, 0.5), (-2.3, 6.9, 0.5, 0.8), (0.4, 7.4, 0.8, 0.5), (-1.0, 1.35, 0.25, 0.3)):         # plates let into it, cracks
        E.box_mm((x0, BACK - 0.015, z0), (x0 + w, BACK, z0 + h), 'stucco_dark', solid=False)
    for pts in ([(-3.0, 5.3), (-2.7, 5.0), (-2.75, 4.7), (-2.6, 4.5)], [(0.2, 5.4), (0.35, 5.0), (0.3, 4.8), (0.55, 4.4)], [(-0.7, 7.9), (-0.2, 7.5), (0.1, 7.45), (0.5, 7.0), (1.2, 6.9)], [(1.5, 3.2), (1.35, 2.8), (1.45, 2.5)]):
        for a, b in zip(pts, pts[1:]):
            E.cyl((a[0], BACK - 0.004, a[1]), (b[0], BACK - 0.004, b[1]), 0.011, 'iron', segs=4, solid=False)
    # vents, grating, pipes, a junction box
    for x in (-2.1, 1.1):
        K.porthole(E, (x, BACK, 4.1), 0.55, BACK)
    grating(E, -2.0, BACK - 0.10, 1.0, 0.72, face=-1)
    pools(E, [(-3.3, BACK - 0.9, 0.75, 0.28)])
    K.drainpipe(E, -3.6, BACK - 0.15, 0.0, top)
    E.box_mm((-1.6, BACK - 0.12, 1.5), (-1.25, BACK, 1.85), 'steel')
    E.box_mm((1.25, BACK - 0.12, 1.6), (1.55, BACK, 1.9), 'steel')
    B.cable(E, (-1.4, BACK - 0.1, 1.85), (-1.4, BACK - 0.1, top - 1), 0.0, r=0.02)
    # a cornice and a broken skyline
    E.box_mm((-WIDTH - 0.7, BACK - 0.25, top - 0.2), (2.1, BACK + 1.2, top + 0.3), 'dressed')
    E.box_mm((-WIDTH - 0.6, BACK + 1.2, 0), (2.0, BACK + 6, top + 6), 'stucco_dark')

    # --- the fence right of the building, and what is piled against it
    x = 2.04
    for i in range(9):
        w = (0.36, 0.30, 0.38, 0.27, 0.36, 0.33, 0.38, 0.30, 0.42)[i]
        h = 2.35 + 0.06 * i + (0.10, -0.10, 0.06, 0.16, -0.14, 0.05, -0.04, 0.12, 0.10)[i]
        lean = rnd.uniform(-1.6, 1.6)
        E.box((x + w / 2, BACK + 0.3 + rnd.uniform(-0.03, 0.03), h / 2), (w - 0.018, 0.05, h), 'fence_plank', rot=(rnd.uniform(-2, 2), lean, 0))
        for q in (0.22, 0.6, 0.86):                                 # splintered along the top
            E.box((x + w * q, BACK + 0.3, h), (w * 0.24, 0.05, rnd.uniform(0.05, 0.24)), 'fence_plank', rot=(0, rnd.uniform(-16, 16), 0))
        x += w
    # behind it the tyres are heaped higher than its top (gSEQ5_BACK)
    for x, z, ax in ((2.55, 2.62, (0.15, -0.5, 1)), (3.25, 2.95, (-0.1, -0.62, 1)), (3.95, 2.72, (0.1, -0.5, 1)), (4.65, 2.86, (-0.2, -0.6, 1)), (3.6, 3.22, (0.1, -0.7, 1)), (2.9, 2.40, (0, -0.4, 1))):
        B.tyre(E, (x, BACK + 1.05, z), rnd, mat='rubber_lit', axis=ax, R=0.46, r=0.165)
    E.box_mm((2.1, BACK + 0.6, 0), (WIDTH, BACK + 1.6, 2.3), 'void', solid=False)
    E.box_mm((2.0, BACK + 0.36, 0.5), (WIDTH, BACK + 0.42, 0.62), 'board')
    E.box_mm((2.0, BACK + 0.36, 1.9), (WIDTH, BACK + 0.42, 2.02), 'board')
    T2.flat(E, 'win_night', '#00001c', unlit=True)
    E.box_mm((2.0, BACK + 2.6, 0), (24, BACK + 3.0, 26), 'win_night', solid=False)     # (gSEQ4_LAYER1: nothing at all behind it, #000017)
    K.barrel(E, (2.18, BACK - 0.95, 0), r=0.34, h=0.95, mat='steel_lit')
    junk(E, (2.75, BACK - 0.42, 0))
    carton(E, (2.22, BACK - 0.32, 0.55), 0.56, 24)
    E.box((2.22, BACK - 0.32, 0.28), (0.62, 0.55, 0.55), 'cardboard', rot=(0, 0, 8))
    carton(E, (2.20, BACK - 0.30, 0.98), 0.44, -16)
    # (the kid is cornered against the planks between the barrels and the tyres: aSEQ5_MKID)
    K.tyre_stack(E, (4.6, BACK - 2.9, 0), 4, rnd)
    K.tyre_stack(E, (4.55, BACK - 3.7, 0), 2, rnd)
    K.crate(E, (4.45, BACK - 4.5, 0), 0.6, 14)
    K.crate(E, (4.5, BACK - 4.5, 0.6), 0.45, -8)
    E.box((1.7, BACK - 0.5, 0.25), (0.7, 0.5, 0.5), 'cardboard', rot=(0, 0, 18))

    # --- the side walls
    E.box_mm((WIDTH, END, 0), (WIDTH + 1.0, BACK + 0.4, 11), 'stucco')
    E.box_mm((WIDTH, END, 11), (WIDTH + 1.2, BACK + 0.4, 11.4), 'dressed')
    for y in (-13.0,):                                                     # the grating of gSEQ9_LAYER1, in the right wall
        E.box_mm((WIDTH - 0.02, y - 0.7, 0), (WIDTH + 0.3, y + 0.7, 0.9), 'void', solid=False)
        for i in range(8):
            yy = y - 0.6 + i * 0.17
            E.cyl((WIDTH - 0.04, yy, 0), (WIDTH - 0.04, yy, 0.85 - 0.25 * abs(yy - y)), 0.022, 'iron', segs=6)
        E.torus((WIDTH - 0.05, y, 0), 0.76, 0.08, 'dressed', axis=(1, 0, 0), segs=24, rsegs=6)
    # gSEQ6_BACK: a heavy buttress of lighter dressed stone stands out of the right wall near the camera, the
    # lightest thing in that picture (#283050). Only the legs' camera has it (the tyres and crates stand there).
    E.mats['only_legs_buttress'] = E.mats['masonry']
    E.box_mm((WIDTH - 0.95, 3.1, 0), (WIDTH + 0.1, 5.7, 11), 'only_legs_buttress')
    E.box_mm((WIDTH - 1.1, 2.95, 0), (WIDTH + 0.1, 5.85, 0.7), 'only_legs_buttress')
    K.drainpipe(E, WIDTH - 0.15, -6.0, 0, 11)
    K.drainpipe(E, WIDTH - 0.15, -19.0, 0, 11)
    # (the chase's painting has no left wall: the camera stands in the open side street - `not_chase`)
    E.mats['not_chase_wall'] = E.mats['stucco']
    E.mats['not_chase_cornice'] = E.mats['dressed']
    E.box_mm((-WIDTH - 1.0, END, 0), (-WIDTH, 2.2, 10), 'not_chase_wall')
    E.box_mm((-WIDTH - 1.2, END, 10), (-WIDTH, 2.2, 10.4), 'not_chase_cornice')
    K.drainpipe(E, -WIDTH + 0.15, -8.0, 0, 10)
    # the big corner pillar where the street opens on the left (gSEQ8_BACK). The chase's camera does not have
    # it (`not_chase`): the kid runs in from the side street in front of the building there.
    # (gSEQ20_STAND has the dark wall running on to the end wall there instead)
    E.mats['only_stand_wall'] = E.mats['stucco']
    E.box_mm((-WIDTH - 1.0, 2.2, 0), (-WIDTH, BACK + 0.4, 11), 'only_stand_wall')
    E.mats['not_chase_not_stand_pillar'] = E.mats['dressed']
    E.box_mm((-WIDTH - 0.9, 2.2, 0), (-WIDTH + 0.5, 3.4, 10.5), 'not_chase_not_stand_pillar')
    E.box_mm((-WIDTH - 1.0, 2.1, 0), (-WIDTH + 0.6, 3.5, 0.6), 'not_chase_not_stand_pillar')
    E.cyl((-WIDTH + 0.65, 2.6, 0.25), (-WIDTH + 0.65, 2.6, 10.5), 0.07, 'not_chase_not_stand_pillar', segs=10)
    # gSEQ4_LAYER1: across the side street the building steps out of the end wall, its lit face with panels,
    # its side in shadow back to the drainpipe on the end wall. Only the chase sees it.
    # (round 6, counted on gSEQ4_LAYER1: that face is the lightest thing in the picture after the lamp, #283050
    # and #202040 - in the end wall's own dark stucco it was a black slab)
    T2.painted(E, 'only_chase_front', '#6c7590', dark='#5e6680', light='#747d98', tile=9, scale=3, seed=23, amount=0.6, streaks=0.5, posterize=3)
    T2.flat(E, 'only_chase_ledge2', '#8088a4')
    T2.flat(E, 'only_chase_slot', '#343a50')
    # (its lit face reaches a third of the way across the picture: to x = -3.3. A pier at the left, a dark slot, then
    # plain wall to the pipe; two ledges run right round above, a skirting that slopes out below)
    E.box_mm((-16.0, 5.7, 0), (-6.4, BACK, 13.0), 'only_chase_front')
    E.box_mm((-6.4, 6.6, 0), (-5.4, BACK, 13.0), 'only_chase_slot')
    E.box_mm((-5.4, 6.0, 0), (-3.3, BACK, 13.0), 'only_chase_front')
    for z0, z1, out in ((5.9, 6.1, 0.14), (7.7, 7.95, 0.22)):
        E.box_mm((-16.0, 5.7 - out, z0), (-6.3, 5.75, z1), 'only_chase_ledge2')
        E.box_mm((-5.5, 6.0 - out, z0), (-3.2, 6.05, z1), 'only_chase_ledge2')
    for x0, x1, y in ((-16.0, -6.4, 5.7), (-5.4, -3.3, 6.0)):
        E.box_mm((x0, y - 0.16, 0), (x1, y + 0.05, 1.25), 'only_chase_front')
        E.box(((x0 + x1) / 2, y - 0.09, 1.31), (x1 - x0, 0.26, 0.06), 'only_chase_ledge2', rot=(32, 0, 0))
    for x0, z0, w, h in ((-8.9, 1.9, 0.8, 1.1), (-7.6, 2.2, 0.8, 0.9), (-8.0, 3.8, 0.7, 0.7), (-7.0, 3.3, 0.45, 0.7)):      # plates let into it
        E.box_mm((x0, 5.685, z0), (x0 + w, 5.72, z0 + h), 'only_chase_ledge2', solid=False)
        E.box_mm((x0 + 0.03, 5.68, z0), (x0 + w, 5.72, z0 + h - 0.03), 'only_chase_front', solid=False)
    for x in (-8.7, -7.1):                                              # two small arched openings, the face of a meter
        E.cyl((x, 5.66, 1.75), (x, 5.75, 1.75), 0.24, 'only_chase_slot', segs=18, solid=False)
        E.box_mm((x - 0.24, 5.66, 1.33), (x + 0.24, 5.75, 1.75), 'only_chase_slot', solid=False)
    E.box_mm((-4.7, 5.93, 1.55), (-4.2, 6.0, 2.15), 'only_chase_ledge2')
    for i in range(4):
        E.box_mm((-4.62 + 0.11 * i, 5.92, 1.65), (-4.56 + 0.11 * i, 5.94, 2.05), 'only_chase_slot', solid=False)
    for x, z, s in ((-6.42, 7.3, 0.5), (-6.45, 6.95, 0.34), (-7.6, 7.75, 0.3)):                                        # bitten away
        E.box((x, 5.7, z), (s, 0.24, s * 0.7), 'only_chase_slot', rot=(0, 28 + 70 * s, 0), solid=False)
    # the pipe down its corner, a valve wheel on it, a puddle where it ends
    E.cyl((-3.38, 5.84, 0.25), (-3.38, 5.84, 13.0), 0.075, 'only_chase_ledge2', segs=10)
    E.cyl((-3.38, 5.84, 0.27), (-3.52, 5.62, 0.06), 0.085, 'only_chase_ledge2', segs=10)
    E.cyl((-3.38, 5.84, 5.0), (-3.38, 5.84, 5.8), 0.14, 'only_chase_ledge2', segs=12)
    for z in (2.6, 6.6, 8.8):
        E.cyl((-3.38, 5.84, z), (-3.38, 5.84, z + 0.12), 0.11, 'only_chase_ledge2', segs=12)
    E.torus((-3.55, 5.66, 2.7), 0.17, 0.045, 'only_chase_ledge2', axis=(0.3, 1, 0), segs=18, rsegs=6)
    # the street beyond the pillar, with a wrecked car (gSEQ8_BACK)
    E.box_mm((-WIDTH - 14, 3.4, 0), (-WIDTH - 12, BACK + 4, 12), 'stucco_dark')
    car(E, (-WIDTH - 6.0, 5.6, 0), rnd)

    # --- the open end, framed by two pillars on heavy plinths (gSEQ9_LAYER1); a sewer arch at the right one's foot
    # (the camera of gSEQ9_LAYER1 looks along -y: the picture's left is +x. Left a pier of pale render, broken at its
    # edge, on a plinth with a slanted top; right the dark wall with its box and cable, a grating at its foot)
    E.box_mm((2.10, END - 0.5, 0), (3.30, END, 12), 'dressed_smooth')
    E.box_mm((3.30, END - 0.5, 0), (WIDTH + 1.0, END + 0.9, 12), 'stucco_dark')
    E.prism([(1.96, END - 0.6), (3.45, END - 0.6), (3.45, END + 0.16), (1.96, END + 0.16)], 0.0, 0.62, 'dressed_smooth')
    E.box((2.70, END + 0.05, 0.68), (1.49, 0.34, 0.10), 'dressed_smooth', rot=(-32, 0, 0))
    for z, s in ((2.32, 0.20), (2.18, 0.13), (2.46, 0.12)):                                       # shot away here
        E.box((3.00, END + 0.02, z), (s * 1.5, 0.10, s), 'void', rot=(0, 25 + 160 * s, 0), solid=False)
    E.box_mm((-WIDTH - 1.0, END - 0.5, 0), (-1.42, END, 12), 'stucco')
    E.box_mm((-WIDTH - 1.0, END, 0.92), (-1.42, END + 0.05, 1.0), 'dressed_smooth')
    E.box_mm((-1.54, END, 0), (-1.40, END + 0.06, 12), 'dressed_smooth')
    for z, s in ((2.45, 0.16), (2.28, 0.22), (2.12, 0.12)):
        E.box((-1.45, END + 0.02, z), (s * 0.8, 0.10, s), 'void', rot=(0, 30 + 100 * s, 0), solid=False)
    E.box_mm((-2.32, END, 1.55), (-2.06, END + 0.12, 1.86), 'dressed_smooth')                       # the box, its cable
    E.box_mm((-2.25, END + 0.12, 1.62), (-2.13, END + 0.14, 1.79), 'iron')
    E.cyl((-1.48, END + 0.04, 1.62), (-2.06, END + 0.06, 1.70), 0.016, 'pipe', segs=6)
    grating(E, -2.20, END, 0.98, 0.56)
    pools(E, [(-0.75, END + 1.1, 0.75, 0.22), (0.2, END + 1.9, 0.5, 0.12), (-0.3, END - 1.6, 1.1, 0.4)])

    # --- the dark mass in the foreground on the right of the chase painting (gSEQ4_LAYER2): a low roof the
    # runners vanish behind. Only the chase's camera has it (render/sets.ts: `only_`); its edges are where the
    # painting has them, seen from cam_chase (fitted with compare.ts OVERLAY=1).
    from sets import toonkit as T
    T.flat(E, 'only_chase_roof', '#22225c')       # (round 6: the roof is #000028 on top, #000010 at its side - it stood lit, #182050)
    #       # shows as #171727 and #272b47 in the alley's light, as painted
    T.flat(E, 'only_chase_ledge', '#2c2c66')
    roof = [(-0.23, 2.75), (2.3, 1.46), (5.6, -0.22), (5.6, 9.7)]
    E.prism(roof, 0.0, 1.38, 'only_chase_roof')
    E.prism([(-0.33, 2.70), (2.25, 1.36), (5.6, -0.34), (5.6, 9.8), (-0.33, 2.78)], 1.38, 1.5, 'only_chase_ledge')

    # --- junk along the walls
    for (x, y, s) in ((-4.3, -10, 0.55), (4.2, -17, 0.7), (-4.4, -20, 0.5)):
        K.crate(E, (x, y, 0), s, rnd.uniform(-20, 20))
    K.barrel(E, (4.3, -9.0, 0), mat='steel')
    for i in range(24):                                                     # litter on the ground
        x, y = rnd.uniform(-4.5, 4.5), rnd.uniform(END, BACK - 1)
        E.box((x, y, 0.01), (rnd.uniform(0.05, 0.25), rnd.uniform(0.05, 0.2), 0.02), rnd.choice(['cardboard', 'board', 'steel']), rot=(0, 0, rnd.uniform(0, 180)))

    # --- the ruined city at the open end, in fog (gSEQ9_LAYER1/2): towers in silhouette, paler with distance,
    # a great bank of fog rolling over them; all modelled
    beyond(E, rnd)
    face_wall(E)
    # --- the cone of yellow light under the door lamp (painted as a solid cone of light in 1996)
    cone(E, (0.0, BACK - 0.55, 3.0), 2.2, 3.0)

    # --- where people stand, where the cameras of the paintings are
    E.marker('at_door', (0.3, BACK - 2.0, 0))
    E.marker('at_mutant', (0.6, BACK - 2.6, 0))
    E.marker('at_center', (0, -2.0, 0))
    E.marker('at_end', (0, END + 3, 0))
    shots = {
        'chase': ((-0.9, -2.0, 3.45), (-0.9, BACK, 2.03), 66),
        'caught': ((1.0, BACK - 5.4, 1.5), (2.2, BACK, 1.9), 52),
        'legs': ((0.7, -6.0, 0.35), (0.2, BACK, 2.0), 58),
        'above': ((0.8, BACK - 8.5, 7.0), (-0.6, BACK - 0.5, 0.2), 52),
        'end': ((0.3, END + 5.0, 1.0), (0.3, END - 34, 2.6), 46),
        'fence': ((2.4, BACK - 4.6, 1.5), (3.0, BACK, 1.3), 50),
    }
    for name, (pos, look, fov) in shots.items():
        E.marker(f'cam_{name}', pos, fov)
        E.marker(f'look_{name}', look)


def more_paint(E):
    from sets import toonkit as T
    T.painted(E, 'dressed_smooth', '#727a95', dark='#686e88', light='#7e87a2', tile=5, scale=3, seed=61, amount=0.5, streaks=0.4, posterize=3)
    T.flat(E, 'steel_lit', '#5c6480')
    T.flat(E, 'rubber_lit', '#3c4058')
    T.flat(E, 'cable_y', '#b08a30')
    T.painted(E, 'fence_plank', '#a87078', dark='#9a666e', light='#b27a82', tile=1.6, scale=4, seed=63, amount=0.6, streaks=0.9, posterize=3)
    T.flat(E, 'puddle', '#4c5470')
    T.flat(E, 'puddle_rim', '#8a94b4')


def beyond(E, rnd):
    from sets import toonkit as T
    # gSEQ9_LAYER1: the city at the end is dark violet silhouettes (#171337) against paler blue ones (#13274f)
    from sets import ruined
    ruined.materials(E)
    T.sky_dome(E, 'sky', [(0.0, ruined.paint('#1a2a58')), (0.12, ruined.paint('#0c1c48')), (0.4, ruined.paint('#00173b')), (1.0, '#080a22')], radius=2500)
    E.quad([(-200, END - 90, 0.005), (200, END - 90, 0.005), (200, END - 0.5, 0.005), (-200, END - 0.5, 0.005)], 'ruin_mid_street', uv='box')
    ruined.city(E, 0.3, END - 60, -1)
    # the fog bank over the ruins is drawn by the app (render/fogbank.ts): layered soft cards that drift


def cone(E, top, radius, h):
    """A cone of light: open at the bottom, glowing, added to what is behind it (see render/sets.ts: 'shaft')."""
    from sets import toonkit as T
    T.flat(E, 'shaft_lamp', '#ffd040', unlit=True, double=True)
    x, y, z = top
    # (round and smooth: the page fades it out towards its outline by its normals, see render/sets.ts)
    E.cyl((x, y, z), (x, y + 0.2, z - h), 0.12, 'shaft_lamp', r2=radius, segs=64, cap=False, solid=False)
    E.smooth('shaft_lamp', False)


def car(E, c, rnd):
    """A wrecked patrol car on the street, lights on the roof."""
    from sets import cars
    from sets import toonkit as T
    for n, col in (('car_glass', '#1c1c38'), ('car_dark', '#0c0c1c'), ('car_hub', '#6a6e88'), ('car_lamp', '#c8c8a0'), ('car_tail', '#7a1418'),
                   ('car_bar_red', '#a01820'), ('car_bar_blue', '#2030a0'), ('car_paint', '#3a4664')):
        T.flat(E, n, col)
    cars.car(E, c, 98, kind='patrol', paint='car_paint', tyre='rubber', wreck=True)


def grating(E, cx, y, w, h, face=1):
    """The mouth of a drain at the foot of a wall that faces +y: an arch of stone, bars bent with it, black behind."""
    E.torus((cx, y + 0.03 * face, 0), w / 2 + 0.05, 0.075, 'dressed_smooth', axis=(0, 1, 0), segs=28, rsegs=6)
    n = 26
    pts = [(cx + w / 2 * math.cos(math.pi * i / n), y + 0.03 * face, h * math.sin(math.pi * i / n)) for i in range(n + 1)]
    for a, b in zip(pts, pts[1:]):
        E.quad([(cx, y + 0.03 * face, 0), a, b, b], 'void', double=True)
    for i in range(8):
        u = -0.44 + 0.88 * i / 7
        z = h * math.sqrt(max(0.0, 1 - (2 * u) ** 2))
        E.cyl((cx + u * w, y + 0.06 * face, 0), (cx + u * w * 0.94, y + 0.06 * face, z), 0.024, 'steel', segs=6)


def pools(E, spots):
    """Water standing on the ground: thin dark shapes with a pale rim on one side."""
    for x, y, rx, ry in spots:
        for m, k, z in (('puddle_rim', 1.0, 0.006), ('puddle', 0.93, 0.010)):
            p = [(x + 0.03 * (k < 1) + rx * k * (1 + 0.14 * math.sin(3 * a + x)) * math.cos(a), y + ry * k * (1 + 0.18 * math.sin(2 * a + 1)) * math.sin(a), z)
                 for a in (math.tau * i / 30 for i in range(30))]
            for i in range(1, 29):
                E.quad([p[0], p[i], p[i + 1], p[i + 1]], m)


def junk(E, c):
    """The dead outboard motor of gSEQ5_BACK, propped on its bracket, one yellow cable."""
    x, y, z = c
    E.box((x, y, z + 0.92), (0.36, 0.34, 0.26), 'steel', rot=(8, 6, 14))
    E.cyl((x, y, z + 1.04), (x + 0.02, y - 0.02, z + 1.16), 0.13, 'steel_lit', segs=14)
    E.cyl((x + 0.16, y - 0.12, z + 0.90), (x + 0.24, y - 0.20, z + 0.90), 0.11, 'steel_lit', segs=14)
    E.cyl((x, y, z + 0.80), (x + 0.03, y - 0.04, z + 0.30), 0.085, 'steel_lit', segs=10)
    E.box((x - 0.02, y - 0.02, z + 0.62), (0.24, 0.20, 0.16), 'steel', rot=(0, 0, 20))
    for a, b in (((-0.10, -0.05, 0.72), (-0.42, -0.30, 0.04)), ((0.12, -0.05, 0.70), (0.36, -0.22, 0.03)), ((0.0, 0.05, 0.70), (0.05, 0.30, 0.03))):
        E.cyl((x + a[0], y + a[1], z + a[2]), (x + b[0], y + b[1], z + b[2]), 0.032, 'steel_lit', segs=8)
    E.box((x - 0.44, y - 0.34, z + 0.05), (0.30, 0.10, 0.06), 'steel_lit', rot=(0, 0, 24))
    E.cyl((x + 0.05, y - 0.16, z + 0.78), (x - 0.12, y - 0.30, z + 0.12), 0.016, 'cable_y', segs=6)


def carton(E, c, s, rot):
    """An open cardboard box, its flaps out."""
    x, y, z = c
    a = math.radians(rot)
    ux, uy = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
    E.box((x, y, z + s * 0.36), (s, s, s * 0.72), 'cardboard', rot=(0, 0, rot))
    E.box((x, y, z + s * 0.725), (s * 0.9, s * 0.9, 0.01), 'void', rot=(0, 0, rot), solid=False)
    for (dx, dy), tip in (((ux[0], ux[1]), (0, 28, rot)), ((-ux[0], -ux[1]), (0, -34, rot)), ((-uy[0], -uy[1]), (-30, 0, rot))):
        E.box((x + dx * s * 0.68, y + dy * s * 0.68, z + s * 0.80), (s * 0.42 if tip[1] else s * 0.96, s * 0.96 if tip[1] else s * 0.42, 0.015), 'cardboard', rot=tip)


def face_wall(E):
    """gSEQ13_BACK, behind the mutant squared up to the ninja: broad brown planks, ragged at the top, cartons and a drum
    in the dark at the left. It stands by itself, away from the alley."""
    from sets import toonkit as T
    from sets.ruined import paint
    for n, c in (('aura_dark', '#10000a'), ('aura_plank', '#241414'), ('aura_plank2', '#2a1a16'), ('aura_gap', '#160510'), ('aura_box', '#1c0a26'), ('aura_box2', '#241c34'),
                 ('aura_drum', '#141026'), ('aura_drum2', '#1e1a34')):
        T.flat(E, n, paint(c), unlit=True)
    ox, oy = 60.0, 0.0
    E.box_mm((ox - 9, oy + 4.0, -2), (ox + 9, oy + 4.1, 7), 'aura_dark', solid=False)
    E.box_mm((ox - 9, oy - 3, -0.1), (ox + 9, oy + 4, -0.02), 'aura_dark', solid=False)
    rnd = random.Random(3)
    x = -0.9
    for i, (w, h) in enumerate(((0.62, 2.60), (0.50, 2.72), (0.44, 2.45), (0.34, 2.34), (0.40, 2.40), (0.62, 2.62), (0.70, 2.55), (0.66, 2.66), (0.6, 2.4), (0.7, 2.6), (0.7, 2.5), (0.6, 2.65))):
        m = 'aura_plank' if i % 3 else 'aura_plank2'
        E.box((ox + x + w / 2, oy + 3.4, h / 2), (w - 0.035, 0.05, h), m, rot=(0, rnd.uniform(-1.2, 1.2), 0), solid=False)
        for q in (0.2, 0.55, 0.85):                                 # splintered tops
            E.box((ox + x + w * q, oy + 3.4, h + 0.02), (w * 0.26, 0.05, rnd.uniform(0.06, 0.22)), m, rot=(0, rnd.uniform(-14, 14), 0), solid=False)
        E.box((ox + x + w * rnd.uniform(0.3, 0.7), oy + 3.36, h * rnd.uniform(0.4, 0.7)), (0.012, 0.02, h * 0.5), 'aura_gap', solid=False)
        x += w
    E.box((ox - 2.1, oy + 2.9, 1.35), (1.3, 0.8, 0.62), 'aura_box', rot=(0, 0, 14), solid=False)
    E.box((ox - 2.1, oy + 2.9, 1.68), (1.42, 0.86, 0.04), 'aura_box2', rot=(4, 6, 14), solid=False)
    E.box((ox - 2.3, oy + 3.0, 2.0), (0.9, 0.7, 0.5), 'aura_box', rot=(0, 0, -10), solid=False)
    E.cyl((ox - 1.9, oy + 2.3, 0), (ox - 1.9, oy + 2.3, 1.0), 0.50, 'aura_drum', segs=26, solid=False)
    for z in (0.32, 0.66, 0.97):
        E.torus((ox - 1.9, oy + 2.3, z), 0.505, 0.028, 'aura_drum2', segs=30, rsegs=6)
    E.cyl((ox - 1.9, oy + 2.3, 1.0), (ox - 1.9, oy + 2.3, 1.02), 0.47, 'aura_drum2', segs=26, solid=False)
    E.marker('at_face', (ox, oy, 0))
