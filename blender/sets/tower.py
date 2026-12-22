"""The ninja watching over the city, arms crossed (gSEQ7_NINJA in front of gSEQ7_BACK). All of it modelled.

The painting behind him: he stands on open ground; far behind him a kerb with wrecked cars heaped along it, the tenements
and the violet hulks of sets/ruined.py, and over their roofs spires and gantries, paler and paler, under a violet sky. The
camera of 1996 scrolls up him from his feet to his head while the city scrolls slower: here it cranes up in front of him
and tilts so that the kerb is where the painting has it (shots/city.ts).
"""
import random

from sets import ruined
from sets import toonkit as T

TITLE = 'The city at his back'
PAINTINGS = ['gSEQ7_BACK', 'gSEQ7_NINJA']
HIGH = 1.2           # the low wall he stands on


def build(E):
    # (counted on gSEQ7_BACK: the sky one violet, #2f2f5b; the ground #1f2747 with streaks of #002347, #131f43 at his feet)
    ruined.materials(E, ruined.TOWER)
    T.painted(E, 'ruin_mid_square', ruined.paint('#1a2345'), dark=ruined.paint('#032146'), light=ruined.paint('#1f2747'), tile=9, scale=4, seed=4, amount=0.6, posterize=3, unlit=True)
    s = ruined.paint('#2f2f5b')
    T.sky_dome(E, 'sky', [(0.0, s), (0.5, s), (1.0, ruined.paint('#26264e'))], radius=2500)
    z = HIGH + 0.12
    E.quad([(-200, -40, z), (200, -40, z), (200, 110, z), (-200, 110, z)], 'ruin_mid_square', uv='box')
    E.quad([(-200, 109, z + 0.01), (200, 109, z + 0.01), (200, 145, z + 0.01), (-200, 145, z + 0.01)], 'ruin_mid_street', uv='box')
    rnd = random.Random(9)
    for _ in range(60):                                                # stones lying about
        x, y = rnd.uniform(-9, 5), rnd.uniform(1.5, 22)
        T.rock(E, (x, y, z), (rnd.uniform(0.04, 0.16), rnd.uniform(0.04, 0.12), rnd.uniform(0.03, 0.07)), 'ruin_mid_edge', rnd, n=9)
    # the same dead city as at the end of the alley, to its tops, and what stands behind it
    ruined.city(E, -36.0, 118.0, 1, k=0.19, base=z, tall=True)
    ruined.spires(E, -46.0, 165.0, 1, n=72, rise=2.3)

    E.marker('at_ninja', (0.0, 0.1, HIGH + 0.12))
    E.marker('cam_tower', (0.25, -2.6, HIGH + 1.0), 40)
    E.marker('look_tower', (0.0, 0.1, HIGH + 1.0))
