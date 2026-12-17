"""The tower - the ninja on a rooftop high over the city, arms crossed.

From gSEQ7_NINJA (he stands, seen from the front and a little below, 800 rows from crown to sole) and
gSEQ7_BACK (the city behind him, ruined blocks, factories, a haze). The camera of 1996 scrolls up him
from his shins to his head while the city behind scrolls slower: here it cranes up in front of him.

Built: the roof he stands on (a parapet, a water tank, vents, an antenna), and the city far below.
"""
import random

from core3d import surface as U
from core3d.rig import V
from sets import kit as K

TITLE = 'The tower'
PAINTINGS = ['gSEQ7_BACK', 'gSEQ7_NINJA']
HIGH = 60.0          # the roof's height over the street


def build(E):
    K.materials(E)
    E.mat('roof', tile=4.0, **U.felt('s_roof', tile=4.0, base='#2a2c3c', seed=37, tar='#0c0c14'))
    E.mat('block', tile=5.0, **U.stucco('s_block_t', tile=5.0, base='#1c2244', light='#2a3258', stain='#080a18', seed=37, bare=0.05))
    rnd = random.Random(9)
    z = HIGH
    # the roof and the building under it
    E.box_mm((-8, -6, 0), (8, 10, z), 'stucco_dark')
    E.box_mm((-8, -6, z), (8, 10, z + 0.1), 'roof')
    for (a, b) in (((-8, -6), (8, -5.6)), ((-8, 9.6), (8, 10)), ((-8, -6), (-7.6, 10)), ((7.6, -6), (8, 10))):
        E.box_mm((a[0], a[1], z), (b[0], b[1], z + 0.9), 'dressed')                           # parapet
    # the water tank on legs, vents, an antenna
    for dx, dy in ((-0.9, -0.9), (0.9, -0.9), (-0.9, 0.9), (0.9, 0.9)):
        E.cyl((4 + dx, 6 + dy, z), (4 + dx, 6 + dy, z + 3), 0.08, 'iron', segs=6)
    E.cyl((4, 6, z + 3), (4, 6, z + 5.4), 1.4, 'board', segs=20)
    E.cyl((4, 6, z + 5.4), (4, 6, z + 6.2), 1.5, 'iron', r2=0.2, segs=20)
    for (x, y) in ((-4, 3), (-2, 7), (1, 8.5)):
        E.box((x, y, z + 0.5), (0.8, 0.8, 1.0), 'steel')
        E.cyl((x, y, z + 1.0), (x, y, z + 1.4), 0.3, 'iron', segs=10)
    E.cyl((-5.5, 8, z), (-5.5, 8, z + 9), 0.06, 'iron', segs=6)
    for k in range(4):
        E.cyl((-5.5, 8, z + 4 + k * 1.3), (-4.6, 8, z + 3.6 + k * 1.3), 0.02, 'iron', segs=4)
    E.light((-5.5, 8, z + 9.1), color='#ff2020', intensity=6.0, range_=5.0, name='lamp_antenna')
    E.box_mm((-5.62, 7.88, z + 9), (-5.38, 8.12, z + 9.2), 'lamp_glow')
    # the city below and around: blocks reaching up to a third of the way
    K.cityscape(E, -260, 260, 200, rows=((0, 40, 30, 70), (50, 120, 40, 90), (130, 220, 60, 120)), seed=6)
    for k in range(260):
        x, y = rnd.uniform(-160, 160), rnd.uniform(-40, 220)
        if -12 < x < 12 and -10 < y < 14:
            continue
        w, d, h = rnd.uniform(8, 20), rnd.uniform(8, 20), rnd.uniform(10, HIGH * 0.95) * (0.6 + 0.4 * min(1.0, y / 100 + 0.4))
        E.box_mm((x, y, 0), (x + w, y + d, h), rnd.choice(['block', 'stucco_dark', 'city0', 'city1']), solid=False)
    # marks: where he stands (facing the camera, -y), where the crane goes
    E.marker('at_ninja', (0, 0.5, z + 0.1))
    E.marker('cam_low', (0.2, -2.6, z + 0.4), 40)
    E.marker('look_low', (0, 0.5, z + 0.5))
    E.marker('cam_high', (0.2, -2.6, z + 1.7), 40)
    E.marker('look_high', (0, 0.5, z + 1.7))
