"""The street of the chase, in East City (levels/chase.py)"""
from levels import paints
from levels.chase import CELL, PERIOD, dusk, street_of  # noqa: F401
from levels.eastcity import LOOK as DUSK_LOOK

TITLE = 'The chase'
MUSIC = 'rooftops'
FLOOR = -8
LOOK = dict(DUSK_LOOK, fog=0.0105)


def build(E):
    paints.kit(E, paints.DUSK)
    paints.far(E, ('#6c2048', '#842c54', '#9c3a5e'), '#ffc070')
    street_of(E, dusk(), False)
