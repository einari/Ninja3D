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

    # --- ground: concrete slabs, a kerb along the walls
    E.box_mm((-16, END - 30, -0.3), (16, BACK + 4, 0.0), 'concrete', uv='box')
    for sx in (-1, 1):
        E.box_mm((sx * WIDTH - (0.35 if sx > 0 else -0.0), END, 0.0), (sx * WIDTH + (0.0 if sx > 0 else 0.35), BACK, 0.12), 'dressed')
    # a pipe lying along the ground on the left (gSEQ4_LAYER1)
    E.cyl((-4.6, -3.0, 0.14), (-1.5, 1.5, 0.14), 0.12, 'pipe', segs=12)
    E.cyl((-1.5, 1.5, 0.14), (-1.3, 1.9, 0.14), 0.15, 'iron', segs=12)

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
    # vents, grating, pipes, a junction box
    for x in (-2.1, 1.1):
        K.porthole(E, (x, BACK, 4.1), 0.55, BACK)
    K.sewer_arch(E, -2.0, BACK, 0.9, 0.55)
    K.drainpipe(E, -3.6, BACK - 0.15, 0.0, top)
    E.box_mm((-1.6, BACK - 0.12, 1.5), (-1.25, BACK, 1.85), 'steel')
    E.box_mm((1.25, BACK - 0.12, 1.6), (1.55, BACK, 1.9), 'steel')
    B.cable(E, (-1.4, BACK - 0.1, 1.85), (-1.4, BACK - 0.1, top - 1), 0.0, r=0.02)
    # a cornice and a broken skyline
    E.box_mm((-WIDTH - 0.7, BACK - 0.25, top - 0.2), (2.1, BACK + 1.2, top + 0.3), 'dressed')
    E.box_mm((-WIDTH - 0.6, BACK + 1.2, 0), (2.0, BACK + 6, top + 6), 'stucco_dark')

    # --- the fence right of the building, and what is piled against it
    for i in range(14):
        x = 2.05 + i * 0.22
        h = 2.6 + rnd.uniform(-0.35, 0.3)
        E.box((x, BACK + 0.3 + rnd.uniform(-0.03, 0.03), h / 2), (0.2, 0.05, h), 'fence', rot=(rnd.uniform(-3, 3), rnd.uniform(-4, 4), 0))
    E.box_mm((2.0, BACK + 0.36, 0.5), (WIDTH, BACK + 0.42, 0.62), 'board')
    E.box_mm((2.0, BACK + 0.36, 1.9), (WIDTH, BACK + 0.42, 2.02), 'board')
    E.box_mm((2.0, BACK + 3, 0), (WIDTH + 1, BACK + 8, 8), 'stucco_dark', solid=False)     # a house in the dark behind it
    K.barrel(E, (2.45, BACK - 0.45, 0))
    K.barrel(E, (2.95, BACK - 0.3, 0))
    K.barrel(E, (2.3, BACK - 1.05, 0), mat='steel')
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
    E.mat('only_chase_front', color='#ffffff', image=T2.mottle('t_chase_front', '#6c7590', dark='#646c86', light='#747d98', scale=2, seed=23, amount=0.3, posterize=3), tile=8.0, roughness=1.0)
    E.mats['only_chase_dressed'] = E.mats['dressed']
    # (its lit face reaches a third of the way across the picture: to x = -3.3)
    E.box_mm((-16.0, 6.0, 0), (-3.3, BACK, 13.0), 'only_chase_front')
    E.box_mm((-16.0, 5.85, 0), (-3.15, 6.1, 0.5), 'only_chase_dressed')
    E.box_mm((-16.0, 5.8, 9.6), (-3.15, 6.1, 10.0), 'only_chase_dressed')
    for x in (-12.0, -9.0, -6.6):
        E.box_mm((x, 5.92, 2.2), (x + 1.4, 6.0, 4.0), 'only_chase_dressed')
        E.box_mm((x, 5.92, 5.0), (x + 1.4, 6.0, 7.6), 'only_chase_dressed')
    E.box_mm((-3.6, 5.85, 0), (-3.3, 6.0, 13.0), 'only_chase_dressed')
    # the street beyond the pillar, with a wrecked car (gSEQ8_BACK)
    E.box_mm((-WIDTH - 14, 3.4, 0), (-WIDTH - 12, BACK + 4, 12), 'stucco_dark')
    car(E, (-WIDTH - 6.0, 5.6, 0), rnd)

    # --- the open end, framed by two pillars on heavy plinths (gSEQ9_LAYER1); a sewer arch at the right one's foot
    for sx, x0, x1 in ((-1, -WIDTH - 0.5, -1.8), (1, 2.4, WIDTH + 0.5)):
        E.box_mm((x0, END - 0.8, 0), (x1, END + 1.4, 12), 'masonry')
        E.box_mm((x0 - 0.15 * sx, END - 0.95, 0), (x1 + 0.15 * (1 if sx < 0 else 0), END + 1.6, 1.6), 'dressed')
        E.box_mm((x0, END - 0.9, 1.6), (x1, END + 1.5, 1.9), 'dressed')
    K.sewer_arch(E, 3.4, END + 1.6, 0.8, 0.5)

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


def beyond(E, rnd):
    from sets import toonkit as T
    # gSEQ9_LAYER1: the city at the end is dark violet silhouettes (#171337) against paler blue ones (#13274f)
    T.flat(E, 'ruin_near', '#5a5282', unlit=True)
    T.flat(E, 'ruin_mid', '#526f94', unlit=True)
    T.flat(E, 'ruin_far', '#5e7a9c', unlit=True)
    T.sky_dome(E, 'sky', [(0.0, '#3a4478'), (0.15, '#262e5c'), (0.5, '#10163a'), (1.0, '#080a22')], radius=2500)
    E.quad([(-200, END, 0), (200, END, 0), (200, END - 400, 0), (-200, END - 400, 0)], 'flags', uv='box')
    for k in range(70):
        d = rnd.uniform(30, 170)
        y = END - d
        x = rnd.uniform(-1.0, 1.0) * (8 + d * 0.7)
        h = rnd.uniform(8, 26) * (1 + d / 120)
        w, dp = rnd.uniform(3, 9), rnd.uniform(3, 9)
        mat = 'ruin_near' if d < 60 else ('ruin_mid' if d < 110 else 'ruin_far')
        E.box((x, y, h / 2), (w, dp, h), mat, rot=(0, rnd.uniform(-4, 4), rnd.uniform(-12, 12)))
        if rnd.random() < 0.4:
            E.box((x + rnd.uniform(-1, 1), y, h + 1.5), (w * 0.5, dp * 0.5, 3), mat, rot=(rnd.uniform(-10, 10), rnd.uniform(-10, 10), 0))
        if rnd.random() < 0.25:
            E.cyl((x, y, h), (x + rnd.uniform(-2, 2), y, h + rnd.uniform(5, 16)), rnd.uniform(0.3, 0.8), mat, segs=6)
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
