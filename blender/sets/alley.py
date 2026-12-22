"""The alley - where the kid is caught, the ninja lands, the fight is fought.

From the paintings gSEQ4_LAYER1 (the chase), gSEQ5_BACK (caught), gSEQ6_BACK (the legs), gSEQ8_BACK
(from above), gSEQ9_LAYER1 (the end of the alley), gSEQ13_BACK (the fence), gSEQ22_BACK (after):
they are one place seen from six cameras, and it is built as ONE place (round 10, worked out from all of them):

    the alley runs ALONG the wall of the lit door (that wall faces -y, at y = BACK). At its east end the fence of
    red-brown planks shuts it, from the door's wall across to the building opposite, leaning in towards the street; the
    tyres are heaped behind it. At its west end, at the drainpipe on the corner of the door's wall and the pale pier on
    the corner of the building opposite, it opens on the street, and across the street stands the ruined city.

    gSEQ4_LAYER1  from high over the street, north-east at the CORNER of the door's building: its side on the street at the left, the
                  drainpipe on the corner, the wall of the door at the right, the building opposite the dark mass in front of it
    gSEQ5_BACK    from the west into the corner of the wall and the fence
    gSEQ6_BACK    from the street, low, east along the wall: the pipe at the left, the pier at the right, the fence far off
    gSEQ8_BACK    from above, over the building opposite, north-west: the fence below at the right, the street at the left
    gSEQ9_LAYER1  from the FENCE, west along the wall: the drain and the pipe at the right, the pier at the left, the street
    gSEQ13_BACK   the fence again, close, in the dark

The ninja comes in from the street, behind the mutant, who has the kid against the fence; there he jumps, and there he
lands. The building opposite is cut down where a camera looks over it (`cut_down`), as a set's wall is; the rest is the same for all.
"""
import math
import random

from mathutils import Matrix

from core3d import masonry as B
from core3d.rig import V
from sets import kit as K

TITLE = 'The alley'
PAINTINGS = ['gSEQ4_LAYER1', 'gSEQ5_BACK', 'gSEQ6_BACK', 'gSEQ8_BACK', 'gSEQ9_LAYER1', 'gSEQ13_BACK', 'gSEQ22_BACK']
BACK = 8.0          # face of the end wall
WIDTH = 5.0         # half width of the alley
PIER = (-2.75, 4.2)  # the corner of the building opposite: its pier, on the street
SOUTH = 3.6         # face of the building opposite
OPP = 'not_chase_not_turn_'         # the names of what is the building opposite: two cameras look over it (cut_down)
FOOT = 0.28         # how far the wall's foot is built out
EYE = (1.8, 6.0)    # where gSEQ9_LAYER1 is seen from: at the fence, looking west
CHASE = ((-13.64, -5.02, 6.93), (-6.77, 1.78, 4.35))      # where gSEQ4_LAYER1 is seen from, and what it looks at
WEST, EAST = -3.75, 4.6              # the end wall's corners: the drainpipe at the left; past the fence at the right
FENCE = ((2.85, 8.02), (1.75, 3.3))   # the fence, from the door's wall across to the building opposite (fitted: see render/shots, `turn`)
# (the same fence as gSEQ8_BACK draws it from above: slanting right across to the roof the camera hangs over)
FENCE_TURN = ((2.95, 8.02), (0.80, 3.05))


def build(E):
    K.materials(E)
    rnd = random.Random(7)
    more_paint(E)

    # --- ground: concrete slabs, a kerb along the walls
    kerb(E)
    # --- the end wall with the door recess
    top = 13.0
    door_w, door_h = 1.24, 2.46
    drain_wall(E, WEST, -door_w / 2, BACK + 1.2, top)
    E.box_mm((door_w / 2, BACK, 0), (EAST, BACK + 1.2, top), 'stucco')
    E.box_mm((-door_w / 2, BACK, door_h), (door_w / 2, BACK + 1.2, top), 'stucco')
    door(E)
    door_lamp(E)
    E.light((0, BACK - 0.7, door_h + 0.5), color='#ffc84a', intensity=60.0, range_=14.0, name='lamp_door')
    E.marker('door_lamp', (0, BACK - 0.65, 2.80))
    from sets import toonkit as T2
    # over the vents the wall swells, all round the house: it leans out, goes up a little and leans back in, like the foot of it
    # the other way up. NOT a ledge (gSEQ4_LAYER1; Round 20)
    swelling(E, lambda t, o, z: (t, BACK - o, z), WEST - 0.02, EAST, SWELL, 'stucco', 'dressed_smooth', 'iron')
    # the foot of the wall is built out, a hand's length and more, up to the height of a table, and slopes back in to the
    # wall above (gSEQ9_LAYER1 at the right, gSEQ6_BACK at the left, gSEQ5_BACK)
    for x0, x1 in ((WEST - 0.03, -door_w / 2), (door_w / 2, FENCE[0][0])):
        if x0 > 0:
            E.box_mm((x0, BACK - FOOT, 0.0), (x1, BACK, 1.04), 'stucco')
        E.quad([(x0, BACK - FOOT - 0.01, 1.04), (x1, BACK - FOOT - 0.01, 1.04), (x1, BACK - 0.005, 1.30), (x0, BACK - 0.005, 1.30)], 'dressed_smooth', double=True)
        E.quad([(x0, BACK - FOOT, 1.03), (x0, BACK, 1.03), (x0, BACK, 1.30), (x0, BACK, 1.30)], 'dressed_smooth', double=True)
    for x0, z0, w, h in ((-3.1, 7.5, 0.7, 0.5), (-2.3, 7.9, 0.5, 0.8), (0.4, 7.4, 0.8, 0.5), (-1.30, 5.80, 0.45, 0.36)):         # plates let into it, cracks
        E.box_mm((x0, BACK - 0.012 - swell(z0 + 0.1, SWELL), z0), (x0 + w, BACK, z0 + h), 'stucco_dark', solid=False)
    # vents, grating, pipes, a junction box
    T2.painted(E, 'plank_vent', '#565d78', dark='#4a5068', light='#626a86', tile=1.4, scale=4, seed=64, amount=0.6, streaks=0.9, posterize=3)
    for x, k in ((-2.1, 4), (1.1, 9)):
        vent(E, x, 4.1, 0.55, k)
    drain(E)
    E.box_mm((-1.6, BACK - 0.12, 1.5), (-1.25, BACK, 1.85), 'steel')
    E.box_mm((1.25, BACK - 0.12, 1.6), (1.55, BACK, 1.9), 'steel')
    # (the box at the left has the face of a socket, the one at the right a lens and a pipe that runs on along the wall)
    for u in (-1.51, -1.36):
        E.box((u, BACK - 0.125, 1.72), (0.075, 0.02, 0.075), 'void', solid=False)
    E.box((-1.43, BACK - 0.125, 1.58), (0.035, 0.02, 0.07), 'void', solid=False)
    E.cyl((1.40, BACK - 0.13, 1.75), (1.40, BACK - 0.11, 1.75), 0.085, 'void', segs=14, solid=False)
    E.cyl((1.40, BACK - 0.14, 1.75), (1.40, BACK - 0.11, 1.75), 0.05, 'steel_lit', segs=12, solid=False)
    E.cyl((1.55, BACK - 0.05, 1.72), (FENCE[0][0], BACK - 0.05, 1.62), 0.022, 'steel_lit', segs=6)
    for k in range(4):
        E.cyl((1.58 + 0.07 * k, BACK - 0.05, 1.718 - 0.005 * k), (1.61 + 0.07 * k, BACK - 0.05, 1.716 - 0.005 * k), 0.036, 'steel_lit', segs=6)
    E.cyl((-1.6, BACK - 0.05, 1.56), (WEST, BACK - 0.05, 1.50), 0.018, 'steel_lit', segs=6)
    for z0, z1, o in ((1.85, 5.45, 0.02), (5.70, 6.70, SWELL + 0.02), (6.99, top - 1, 0.02)):
        B.cable(E, (-1.4, BACK - o, z0), (-1.4, BACK - o, z1), 0.0, r=0.014)
    # a cornice and a broken skyline
    E.box_mm((WEST - 0.1, BACK - 0.25, top - 0.2), (EAST + 0.1, BACK + 1.2, top + 0.3), 'dressed')
    E.box_mm((WEST, BACK + 1.2, 0), (EAST, BACK + 14, top + 6), 'stucco_dark')

    # --- the fence, out from the wall towards us, and what is piled in the corner before it
    fence(E, rnd)
    fence_turn(E)
    T2.flat(E, 'win_night', '#00001c', unlit=True)
    E.box_mm((18, -4, 0), (18.4, BACK + 3.0, 26), 'win_night', solid=False)
    E.box_mm((EAST, BACK + 2.6, 0), (26, BACK + 3.0, 26), 'win_night', solid=False)     # (gSEQ4_LAYER1: nothing at all behind it, #000017)
    # (gSEQ5_BACK, from the door to the corner: the drum, the open cartons on the ledge, the dead motor)
    K.barrel(E, (1.42, BACK - 0.62, 0), r=0.34, h=0.95, mat='steel_lit')
    E.box((1.98, BACK - 0.36, 0.36), (0.62, 0.50, 0.72), 'cardboard', rot=(0, 0, 8))
    carton(E, (1.98, BACK - 0.36, 0.72), 0.56, 24)
    carton(E, (1.92, BACK - 0.34, 1.14), 0.46, -16)
    junk(E, (2.30, BACK - 1.15, 0))
    # --- behind it the tyres, heaped higher than its top (each heap clear of the planks, the wall and its neighbours:
    # they are 1.27 m across, and stood through the fence)
    for (cx, cy, n) in ((3.72, 7.33, 11), (3.45, 6.05, 10), (3.18, 4.77, 5)):
        for k in range(n):
            slip = 0.02 + 0.007 * k
            tilt = 0.05 if k < n - 2 else 0.38
            B.tyre(E, (cx + rnd.uniform(-slip, slip), cy + rnd.uniform(-slip, slip), 0.16 + 0.292 * k + (0.08 if k == n - 1 else 0)), rnd,
                   # (from above, in `turn`, the tops of the heaps stand over the fence, no towers: gSEQ8_BACK)
                   mat='not_turn_rubber_lit' if k < 3 and cy > 7 else 'not_turn_rubber',
                   axis=(rnd.uniform(-tilt, tilt), rnd.uniform(-tilt, tilt), 1), R=0.47, r=0.165)

    heaps_turn(E)

    # --- the building opposite, and the street
    opposite(E)
    cut_down(E)
    street_side(E)
    pipes(E)
    missing(E)
    # in the street the patrol car, its nose towards us (gSEQ8_BACK)
    car(E, (-9.9, BACK + 12.0, -0.15), rnd)

    all_cracks(E)
    near_shadow(E)

    # --- junk along the walls
    for i in range(9):                                                     # litter on the ground
        x, y = rnd.uniform(-9.0, 1.6), rnd.uniform(4.4, BACK - 0.5)
        E.box((x, y, 0.01), (rnd.uniform(0.05, 0.25), rnd.uniform(0.05, 0.2), 0.02), rnd.choice(['cardboard', 'board', 'steel']), rot=(0, 0, rnd.uniform(0, 180)))

    # --- the ruined city at the open end, in fog (gSEQ9_LAYER1/2): towers in silhouette, paler with distance,
    # a great bank of fog rolling over them; all modelled
    beyond(E, rnd)
    # --- the cone of yellow light under the door lamp (painted as a solid cone of light in 1996)
    cone(E, (0.0, BACK - 0.62, 2.78), 2.1, 2.78)

    # --- where people stand, where the cameras of the paintings are
    E.marker('at_door', (0.3, BACK - 2.0, 0))
    E.marker('at_mutant', (0.6, BACK - 2.6, 0))
    E.marker('at_center', (0, -2.0, 0))
    shots = {
        'chase': (*CHASE, 34),
        'caught': ((1.0, BACK - 5.4, 1.5), (2.2, BACK, 1.9), 52),
        'legs': ((0.7, -6.0, 0.35), (0.2, BACK, 2.0), 58),
        'above': ((0.8, BACK - 8.5, 7.0), (-0.6, BACK - 0.5, 0.2), 52),
        'end': ((EYE[0], EYE[1], 1.0), (EYE[0] - 39.0, EYE[1], 2.6), 46),
        'fence': ((2.4, BACK - 4.6, 1.5), (3.0, BACK, 1.3), 50),
    }
    for name, (pos, look, fov) in shots.items():
        E.marker(f'cam_{name}', pos, fov)
        E.marker(f'look_{name}', look)


def tube(E, pts, r, mat, segs=24, flare=None, round_=True):
    """A round pipe through `pts`: one smooth skin, its bends rounded. `flare`: (radius, length) of a mouth that widens at its end."""
    P = [V(*p) for p in pts]
    path = [P[0]]
    for i in range(1, len(P) - 1):                                  # every corner becomes an arc
        a, b, c = P[i - 1], P[i], P[i + 1]
        cut = 0.5 * min((b - a).length, (c - b).length, 5 * r)
        u, w = b + (a - b).normalized() * cut, b + (c - b).normalized() * cut
        path += [u * (1 - t) ** 2 + b * 2 * t * (1 - t) + w * t * t for t in (k / 6 for k in range(7))]
    path.append(P[-1])
    path = [p for i, p in enumerate(path) if i == 0 or (p - path[i - 1]).length > 1e-4]
    radii = [r] * len(path)
    if flare:
        R, L = flare
        end, d = path[-1], (path[-1] - path[-2]).normalized()
        path, radii = path + [end + d * L * k for k in (0.25, 0.5, 0.75, 1.0)], radii + [r + (R - r) * k for k in (0.15, 0.45, 0.8, 1.0)]
    bm = E._bm(mat, False)
    vs, rings, side = [], [], None
    for i, p in enumerate(path):
        d = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        if side is None:
            side = d.cross(V(0, 0, 1) if abs(d.z) < 0.9 else V(1, 0, 0)).normalized()
        side = (side - d * side.dot(d)).normalized()
        up = d.cross(side)
        ring = [bm.verts.new(p + (side * math.cos(math.tau * k / segs) + up * math.sin(math.tau * k / segs)) * radii[i]) for k in range(segs)]
        rings.append(ring)
        vs += ring
    for a, b in zip(rings, rings[1:]):
        for k in range(segs):
            j = (k + 1) % segs
            bm.faces.new((a[k], a[j], b[j], b[k]))
    E._finish_piece(bm, vs, mat, 'box', Matrix.Identity(4), None)
    E.smooth(mat, False)
    return path[-1], (path[-1] - path[-2]).normalized(), radii[-1]


def mouth(E, end, mat, dark):
    """The open end of a pipe: a thick lip, and the black inside it."""
    p, d, r = end
    E.torus(tuple(p), r, 0.13 * r + 0.006, mat, axis=tuple(d), segs=28, rsegs=8)
    q = p - d * 0.01
    E.cyl(tuple(q - d * 0.01), tuple(q), r * 0.97, dark, segs=28, solid=False)


def pipes(E):
    """gSEQ6_BACK, gSEQ4_LAYER1, gSEQ8_BACK. At the corner on the street the drainpipe: a sleeve on it under the ledge, a valve at
    the height of a door, at the foot a bend, and a wide mouth that looks out into the street, water running from it.
    On the building opposite, close by the fence: a thin pipe whole down to its foot, and beside it a thick one that has
    broken - the upper part ends in the air, the lower hangs away from the wall, its torn mouth open upwards."""
    m = 'tube'
    x, y = WEST - 0.11, BACK - 0.13
    end = tube(E, [(x, y, 13.0), (x, y, 0.80), (x - 0.10, y - 0.02, 0.52), (x - 0.30, y - 0.05, 0.40)], 0.066, m, flare=(0.115, 0.14))
    mouth(E, end, m, 'void')
    E.marker('pipe_mouth', tuple(end[0] - V(0, 0, end[2] + 0.01)))
    tube(E, [(x, y, 6.62), (x, y, 5.36)], 0.135, m)
    for z in (6.62, 5.36):
        E.cyl((x, y, z - 0.03), (x, y, z + 0.03), 0.145, 'iron', segs=24, solid=False)
    for z in (1.05, 4.25, 9.0):
        E.cyl((x, y, z - 0.045), (x, y, z + 0.045), 0.092, m, segs=24, solid=False)
        E.box((x + 0.05, y + 0.09, z), (0.06, 0.16, 0.05), 'iron', solid=False)
    vx, vy, vz = x - 0.20, y - 0.10, 2.92                            # the valve
    E.sphere((x, y, vz), 0.15, m, segs=(20, 12))
    E.cyl((x, y, vz), (vx, vy, vz), 0.045, m, segs=14, solid=False)
    E.torus((vx, vy, vz), 0.15, 0.030, m, axis=(-0.9, -0.44, 0), segs=24, rsegs=8)
    for k in range(5):
        a = math.tau * k / 5
        o = (0.44 * math.cos(a) * 0.15, -0.9 * math.cos(a) * 0.15, math.sin(a) * 0.15)
        E.sphere((vx + o[0], vy + o[1], vz + o[2]), 0.052, m, segs=(12, 8))
        E.cyl((vx, vy, vz), (vx + o[0], vy + o[1], vz + o[2]), 0.018, m, segs=8, solid=False)
    # (a torn plate hangs by the pipe)
    E.prism([(-0.17, -0.20), (-0.02, -0.34), (0.14, -0.10), (0.15, 0.30), (-0.17, 0.32)], -0.02, 0.02, 'void', solid=False,
            M=Matrix.Translation((WEST - 0.05, BACK - 0.36, 3.45)) @ Matrix.Rotation(math.pi / 2, 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'X'))
    # the thick one that comes OUT of the foot of the column and runs off over the pavement (gSEQ4_LAYER1 at the left): a dark hole
    # in the wall, a collar round the pipe where it leaves it
    T_ = 'not_turn_'
    from sets import toonkit as T
    T.flat(E, T_ + 'hole', '#0c1024')
    T.flat(E, T_ + 'pipe', '#7c86ae')
    T.flat(E, 'only_turn_tube', '#626c90')
    px, py = street_face(12.35, 0.4, 0.0)[0], 12.35
    E.cyl((px + 0.01, py, 0.30), (px - 0.012, py, 0.30), 0.36, T_ + 'hole', segs=28, solid=False)
    E.cyl((px + 0.10, py, 0.30), (px - 0.09, py, 0.30), 0.275, T_ + 'pipe', segs=28, solid=False)
    E.torus((px - 0.09, py, 0.30), 0.245, 0.045, T_ + 'pipe', axis=(1, 0, 0), segs=28, rsegs=8)
    tube(E, [(px + 0.10, py, 0.30), (px - 0.55, py, 0.28), (px - 7.0, py + 0.35, 0.20)], 0.185, T_ + 'pipe')
    # (and what lies in the street in gSEQ8_BACK, seen from above)
    end = tube(E, [(-7.9, 10.75, 0.13), (-5.75, 11.25, 0.13)], 0.12, 'only_turn_tube', flare=(0.17, 0.10))
    T.flat(E, 'only_turn_void', '#05060c')
    mouth(E, end, 'only_turn_tube', 'only_turn_void')

    n = OPP + 'tube'
    dark = OPP + 'void'
    yy = SOUTH + 0.12
    end = tube(E, [(1.22, yy, 12.0), (1.22, yy, 0.72), (1.18, yy + 0.05, 0.46), (1.02, yy + 0.16, 0.36)], 0.055, n, flare=(0.095, 0.08))
    mouth(E, end, n, dark)
    end = tube(E, [(0.84, yy + 0.02, 12.0), (0.84, yy + 0.02, 3.72), (0.80, yy + 0.08, 3.44)], 0.095, n, flare=(0.125, 0.07))
    mouth(E, end, n, dark)
    E.cyl((0.84, yy + 0.02, 3.92), (0.84, yy + 0.02, 4.02), 0.125, n, segs=24, solid=False)
    low = [(0.50, yy + 0.34, 3.10), (0.68, yy + 0.16, 2.62), (0.80, yy + 0.04, 2.15), (0.84, yy + 0.02, 0.74), (0.80, yy + 0.08, 0.46), (0.62, yy + 0.20, 0.36)]
    end = tube(E, low, 0.09, n, flare=(0.135, 0.09))
    mouth(E, end, n, dark)
    end = tube(E, [low[1], low[0]], 0.09, n, flare=(0.13, 0.08))
    mouth(E, end, n, dark)
    for px, z in ((0.84, 1.9), (0.84, 1.0), (1.22, 2.7), (1.22, 1.2), (1.22, 4.4), (0.84, 5.2)):
        E.cyl((px, yy + 0.01, z - 0.04), (px, yy + 0.01, z + 0.04), 0.118 if px < 1 else 0.075, n, segs=20, solid=False)


def chip(E, at, u, v, s, seed, mats, tall=0.8, n=17):
    """A piece gone from a wall: a ragged hole in its skin. At the top and the left one looks into the shade under the broken
    edge, below lies the rough wall behind, and along the bottom the thickness of the skin catches the light."""
    rnd = random.Random(seed)
    deep, floor, rim = mats
    # (plaster comes off in slabs: long straight breaks that run along one another, blunt corners, now and then a step)
    pts, turn, long_ = [], rnd.uniform(-0.9, 0.9), rnd.uniform(1.1, 1.9)
    p1, p2 = rnd.uniform(0, math.tau), rnd.uniform(0, math.tau)
    for i in range(n):
        a = math.tau * (i + rnd.uniform(-0.32, 0.32)) / n
        k = s * (0.86 + 0.15 * math.sin(2 * a + p1) + 0.10 * math.sin(3 * a + p2) + (0.13, -0.05, 0.02, -0.14)[i % 4] * rnd.uniform(0.3, 1.0))
        x, y = k * long_ * math.cos(a), k * 0.78 * math.sin(a)
        pts.append((x * math.cos(turn) - y * math.sin(turn), tall * (x * math.sin(turn) + y * math.cos(turn))))

    for i in (rnd.randrange(n), rnd.randrange(n)):                  # it goes on as a crack, away from the hole
        (a, b), w = pts[i], math.atan2(pts[i][1], pts[i][0])
        for k in range(rnd.randint(2, 4)):
            w1 = w + rnd.uniform(-0.8, 0.8)
            d = s * rnd.uniform(0.3, 0.7)
            a1, b1 = a + d * math.cos(w1), b + d * math.sin(w1)
            E.cyl(at(u + a, v + b, 0.002), at(u + a1, v + b1, 0.002), 0.008 - 0.0015 * k, deep, segs=4, solid=False, cap=False)
            a, b = a1, b1

    def fan(q, out, m):
        for i in range(n):
            a, b = q[i], q[(i + 1) % n]
            E.quad([at(u, v, out), at(u + a[0], v + a[1], out), at(u + b[0], v + b[1], out), at(u + b[0], v + b[1], out)], m, double=True)
    fan(pts, 0.004, deep)
    fan([(0.80 * a + 0.09 * s, 0.76 * b - 0.13 * s) for a, b in pts], 0.007, floor)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        if a[1] + b[1] < 0.3 * s * tall and b[0] - a[0] > 0:
            w = 0.035 * s + 0.007
            E.quad([at(u + a[0], v + a[1], 0.010), at(u + b[0], v + b[1], 0.010), at(u + b[0] * 0.96, v + b[1] + w, 0.010), at(u + a[0] * 0.96, v + a[1] + w, 0.010)], rim, double=True)


def column(E, zs, ring, mat, torn):
    """A pier that has lost pieces of its edges: `ring(z)` gives its outline at each height (always as many points), and which
    of its sides are broken there."""
    rings = [ring(z) for z in zs]
    for (a, ba), (b, bb), z0, z1 in zip(rings, rings[1:], zs, zs[1:]):
        k = len(a)
        for i in range(k):
            j = (i + 1) % k
            q = [(*a[i], z0), (*a[j], z0), (*b[j], z1), (*b[i], z1)]
            if math.dist(a[i], a[j]) + math.dist(b[i], b[j]) > 1e-3:
                E.quad(q, torn if i in ba or i in bb else mat, uv='box', double=True)


def bite(z, bites, rest=0.0):
    """How deep an edge is broken away at the height z: bites of (middle, half height, depth)."""
    d = rest
    for z0, h, deep in bites:
        t = (z - z0) / h
        if abs(t) < 1:
            q = (t + 1) / 2 * 6
            i = int(q)
            jag = (0.0, 0.74, 0.96, 0.88, 1.0, 0.66, 0.0)
            d = max(d, deep * (jag[i] + (jag[min(6, i + 1)] - jag[i]) * (q - i)))
    return d


def heights(z0, z1, *bites):
    zs = {z0, z1}
    for b in bites:
        for m, h, _ in b:
            zs |= {round(m - h + h * k / 3, 4) for k in range(7)}
    return sorted(z for z in zs if z0 <= z <= z1)


def opposite(E):
    """The building opposite: a dark wall with two pipes, at its corner on the street a pier of pale stone on a heavy foot with
    a slanted top. Pieces are gone from its edges and one, as big as a head, from its face (gSEQ9_LAYER2 at the left,
    gSEQ6_BACK at the right). Two cameras of 1996 look over it (gSEQ4, gSEQ8): for them it is cut down, `cut_down`."""
    from sets import toonkit as T
    N = OPP
    T.painted(E, N + 'pier', '#727a95', dark='#686e88', light='#7e87a2', tile=5, scale=3, seed=61, amount=0.5, streaks=0.4, posterize=3)
    T.painted(E, N + 'south', '#4a5068', dark='#42465c', light='#535a72', tile=6, scale=3, seed=62, amount=0.5, streaks=0.5, posterize=3)
    T.flat(E, N + 'tube', '#6a76a0')
    T.flat(E, N + 'void', '#06060f')
    T.flat(E, N + 'torn', '#46425c')
    T.flat(E, N + 'deep', '#0e1020')
    T.flat(E, N + 'rim', '#868fb0')
    x, y, top = PIER[0], PIER[1], 12.0
    w = x - 0.55                                                    # its side on the street
    ne = [(3.55, 0.42, 0.24), (5.6, 0.30, 0.12), (0.62, 0.16, 0.10), (2.05, 0.14, 0.07)]
    nw = [(0.70, 0.36, 0.17), (2.62, 0.24, 0.12), (4.4, 0.40, 0.16), (1.62, 0.12, 0.06)]
    foot = lambda z: 0.18 if z <= 1.08 else max(0.0, 0.18 * (1.36 - z) / 0.28)

    def ring(z):
        f = foot(z)
        a, b = bite(z, ne, 0.10), bite(z, nw, 0.012)
        X0, X1, Y1 = w - f, x + f, y + f
        return ([(X0, SOUTH - 0.2), (X1, SOUTH - 0.2), (X1, Y1 - a), (X1 - a, Y1), (X0 + b, Y1), (X0, Y1 - b)],
                ({2} if a > 0.101 else set()) | ({4} if b > 0.02 else set()))
    zs = sorted(set(heights(0.0, top, ne, nw)) | {1.08, 1.36})
    column(E, zs, ring, N + 'pier', N + 'torn')
    E.box_mm((w, SOUTH - 9.0, 0), (x - 0.02, SOUTH, top), N + 'pier')
    E.box_mm((x - 0.02, SOUTH - 9.0, 0), (6.0, SOUTH, top), N + 'south')
    # the foot goes on along the dark wall as far as the fence
    x1 = 1.9
    E.box_mm((x + 0.1, SOUTH - 0.1, 0), (x1, SOUTH + 0.10, 1.08), N + 'south')
    E.quad([(x + 0.1, SOUTH + 0.105, 1.08), (x1, SOUTH + 0.105, 1.08), (x1, SOUTH + 0.004, 1.34), (x + 0.1, SOUTH + 0.004, 1.34)], N + 'pier', double=True)
    pale = (N + 'deep', N + 'torn', N + 'rim')
    east = lambda u, v, o: (x + foot(v) + o, u, v)
    north = lambda u, v, o: (u, y + foot(v) + o, v)
    south = lambda u, v, o: (u, SOUTH + o, v)
    chip(E, east, y - 0.36, 2.28, 0.27, 3, pale, tall=1.0)
    for u, v, s, k in ((y - 0.40, 4.3, 0.12, 5), (y - 0.30, 0.55, 0.10, 6), (y - 0.45, 0.85, 0.07, 7), (y - 0.25, 3.1, 0.07, 8)):
        chip(E, east, u, v, s, k, pale)
    for u, v, s, k in ((x - 0.34, 2.0, 0.10, 11), (x - 0.25, 3.0, 0.12, 12), (x - 0.35, 0.40, 0.09, 13), (x - 0.30, 5.0, 0.16, 14)):
        chip(E, north, u, v, s, k, pale)
    for u, v, s, k in ((-0.9, 2.4, 0.22, 21), (0.1, 3.2, 0.44, 22), (-1.7, 3.9, 0.26, 23), (0.3, 1.75, 0.13, 24), (-1.6, 1.9, 0.11, 25), (-0.4, 5.2, 0.36, 26), (1.5, 2.0, 0.15, 27)):
        chip(E, south, u, v, s, k, pale)


def cut_down(E):
    """The building opposite for the two cameras that look over it: gSEQ4_LAYER2, cut off at the slanted top of its foot, a taller
    part of it at the back; gSEQ8_BACK, only the edge of the dark roof the camera hangs over."""
    from sets import toonkit as T
    T.flat(E, 'only_chase_roof', '#12125a', double=True)           # (lit: the outlines of what is behind show through unlit paint)
    T.flat(E, 'only_chase_side', '#0a0a48', double=True)
    # (Round 19: not a slab but a whole corner of the building: the wide top of its foot, the house rising from the back of it,
    # with its ledge, and under the front edge the wall, broken off ragged at the corner, down past the bottom of the picture.
    # The outlines are gSEQ4_LAYER2's, in its pixels of 320 x 240, put down in the room from the camera of the chase)
    eye, look, half = V(*CHASE[0]), V(*CHASE[1]), math.tan(0.3)
    f = (look - eye).normalized()
    r = f.cross(V(0, 0, 1)).normalized()
    u = r.cross(f)
    ray = lambda px, py: f + r * ((px - 160) / 120 * half) + u * ((120 - py) / 120 * half)
    high = 4.0

    def flat_at(px, py):
        d = ray(px, py)
        return eye + d * ((high - eye.z) / d.z)

    def wall_at(p, q):
        """The upright plane over the line p-q of the top: what a point of the picture is on it."""
        n = (q - p).cross(V(0, 0, 1))

        def at(px, py):
            d = ray(px, py)
            return tuple(eye + d * ((p - eye).dot(n) / d.dot(n)))
        return at
    front = [(186, 171), (203, 175.5), (240, 180.5), (320, 191.5), (345, 195)]
    back = [(186, 161.5), (208, 151), (227, 140), (267, 120.5), (320, 125), (345, 127)]
    ring = [flat_at(*p) for p in back + front[::-1]]
    mid = flat_at(270, 155)
    for i in range(len(ring)):
        E.quad([tuple(mid), tuple(ring[i]), tuple(ring[(i + 1) % len(ring)]), tuple(ring[(i + 1) % len(ring)])], 'only_chase_roof', double=True)
    at = wall_at(flat_at(203, 175.5), flat_at(320, 191.5))
    torn = [(186, 171), (186.3, 176), (193, 184), (198, 192), (198.3, 206), (204, 212), (216.5, 219.5), (219, 230), (221, 241), (223, 262)]
    top = [(186, 171), (190, 172.4), (203, 175.5), (345, 195)]
    edge = lambda py: next(a[0] + (b[0] - a[0]) * (py - a[1]) / (b[1] - a[1]) for a, b in zip(torn, torn[1:]) if a[1] <= py <= b[1])
    lid = lambda px: next(a[1] + (b[1] - a[1]) * (px - a[0]) / (b[0] - a[0]) for a, b in zip(top, top[1:]) if a[0] <= px <= b[0])
    for a, b in zip(torn, torn[1:]):                                 # (strips from the broken edge to a line inside, then the rest)
        E.quad([at(*a), at(240, max(a[1], 180)), at(240, max(b[1], 180)), at(*b)], 'only_chase_side', double=True)
    E.quad([at(186, 171), at(203, 175.5), at(240, 180.5), at(240, 180)], 'only_chase_side', double=True)
    E.quad([at(239.5, lid(239.5)), at(345, 195), at(345, 262), at(239.5, 262)], 'only_chase_side', double=True)
    up = wall_at(flat_at(267, 120.5), flat_at(320, 125))
    house = [(267, 120.5), (266, 93), (273, 87), (272, 60), (271, 14), (272, -20)]
    for a, b in zip(house, house[1:]):
        E.quad([up(*a), up(345, 127 if a[1] > 120 else a[1]), up(345, b[1]), up(*b)], 'only_chase_side', double=True)
    T.flat(E, 'only_turn_roof', '#0a0a4c', double=True, unlit=True)
    # (four metres before the eye of `turn`, where the painting has it: the navy edge from the left down to the foot, black under it)
    E.quad([(-1.553, -3.64, 5.991), (1.588, -3.505, 5.25), (0.493, -3.742, 5.051), (-1.531, -3.799, 5.603)], 'only_turn_roof', double=True)
    T.flat(E, 'only_turn_under', '#000004', double=True, unlit=True)
    E.quad([(-1.498, -3.828, 5.652), (0.611, -3.769, 5.079), (-1.458, -4.117, 4.945), (-1.459, -4.117, 4.945)], 'only_turn_under', double=True)
    # (and nothing but the dark behind the fence)
    T.painted(E, 'only_turn_street', '#66627c', dark='#605c75', light='#6b6782', tile=9, scale=5, seed=78, amount=0.4, streaks=0.2, posterize=3)
    E.quad([(-80, 8.0, -0.135), (-8.85, 8.0, -0.135), (-8.85, 95, -0.135), (-80, 95, -0.135)], 'only_turn_street', uv='box')          # (gSEQ8_BACK: one violet grey, bare)
    (ax, ay), (bx, by) = FENCE_TURN
    E.quad([(4.6, 7.9, 0.03), (40, 7.9, 0.03), (40, 60, 0.03), (4.6, 60, 0.03)], 'only_turn_under', double=True)
    E.quad([(ax + 0.12, ay - 0.05, 0.02), (16, ay - 0.05, 0.02), (16, -6, 0.02), (bx + 0.12 + (bx - ax) / (by - ay) * (-6 - by), -6, 0.02)], 'only_turn_under', double=True)


def near_shadow(E):
    """The buildings' shadow on the ground of the alley, its edge running from the pier's foot to the pipe."""
    from sets import toonkit as T
    T.painted(E, 'not_stand_ground_shade', '#4b4a5e', dark='#474659', light='#504f64', tile=6, scale=3, seed=77, amount=0.35, streaks=0.3, posterize=3)
    E.quad([(-0.6, -9.0, 0.004), (6.0, -9.0, 0.004), (6.0, BACK, 0.004), (WEST, BACK, 0.004)], 'not_stand_ground_shade', uv='box')


def kerb(E):
    """The pavement runs round the corner of the door's building and across the mouth of the alley, a hand higher than the street.
    Its edge steps back in two bends (gSEQ4_LAYER1 at the bottom, gSEQ8_BACK at the left): a rounded kerbstone, a dark joint
    behind it, the gutter in the shade below."""
    from sets import toonkit as T
    T.flat(E, 'kerb', '#6e7693')
    T.flat(E, 'kerb_side', '#2a2e46')
    T.painted(E, 'street_ground', '#66627c', dark='#605c75', light='#6b6782', tile=9, scale=5, seed=78, amount=0.4, streaks=0.2, posterize=3)
    P = [(-8.6, 60.0), (-8.6, 8.3), (-8.05, 6.5), (-6.5, 5.95), (-5.95, 3.75), (-5.5, 2.3), (-5.5, -30.0)]
    line = [P[0]]
    for i in range(1, len(P) - 1):
        a, b, c = (V(*p, 0) for p in P[i - 1:i + 2])
        k = min(0.42, 0.5 * (b - a).length, 0.5 * (c - b).length)
        u, w = b + (a - b).normalized() * k, b + (c - b).normalized() * k
        line += [tuple((u * (1 - t) ** 2 + b * 2 * t * (1 - t) + w * t * t)[:2]) for t in (j / 6 for j in range(7))]
    line.append(P[-1])

    def off(d):
        out = []
        for i, p in enumerate(line):
            a, b = line[max(0, i - 1)], line[min(len(line) - 1, i + 1)]
            dx, dy = b[0] - a[0], b[1] - a[1]
            n = math.hypot(dx, dy)
            out.append((p[0] - dy / n * d, p[1] + dx / n * d))       # d > 0: in from the edge, under the houses
        return out
    LOW = -0.15
    rows = [(off(0.23), 0.0), (off(0.20), 0.012), (off(0.045), 0.012), (off(0.0), -0.03), (off(-0.012), LOW), ]
    for (a, za), (b, zb), m in zip(rows, rows[1:], ('void', 'kerb', 'kerb', 'kerb_side')):
        for i in range(len(line) - 1):
            E.quad([(*a[i], za), (*a[i + 1], za), (*b[i + 1], zb), (*b[i], zb)], m, uv='box', double=True)
    gut = off(-0.20)
    for i in range(len(line) - 1):
        E.quad([(*line[i], LOW + 0.004), (*line[i + 1], LOW + 0.004), (*gut[i + 1], LOW + 0.004), (*gut[i], LOW + 0.004)], 'kerb_side', uv='box', double=True)
    inner = off(0.21)
    for i in range(len(line) - 1):
        E.quad([(*inner[i], 0.0), (*inner[i + 1], 0.0), (16.0, inner[i + 1][1], 0.0), (16.0, inner[i][1], 0.0)], 'concrete', uv='box', double=True)
    E.quad([(-60, -60, LOW), (-4, -60, LOW), (-4, 90, LOW), (-60, 90, LOW)], 'street_ground', uv='box')


def street_side(E):
    """The other side of the door's building, on the street, in the moonlight (gSEQ4_LAYER1, the left third): round the corner at
    the drainpipe it goes away from us - a strip of wall, a column that stands out of it (COLUMN; its side is the dark band), then
    the long front. The foot, the black joint and the ledge run on round the corner from the wall of the door."""
    from sets import toonkit as T
    T.painted(E, 'front', '#6c7590', dark='#5e6680', light='#747d98', tile=9, scale=3, seed=23, amount=0.6, streaks=0.5, posterize=3)
    T.flat(E, 'front_shade', '#565d7a')
    T.flat(E, 'front_ledge', '#8088a4')
    T.flat(E, 'front_dark', '#23273c')
    T.flat(E, 'front_torn', '#4c4862')
    T.flat(E, 'front_rim', '#8a93b4')
    n = 'not_turn_'                     # (gSEQ8_BACK, from above the alley, shows only the street beyond the drainpipe)
    T.painted(E, n + 'front', '#6c7590', dark='#5e6680', light='#747d98', tile=9, scale=3, seed=23, amount=0.6, streaks=0.5, posterize=3)
    for name, colour in (('front_shade', '#565d7a'), ('front_ledge', '#8088a4'), ('front_dark', '#23273c'), ('front_torn', '#4c4862'), ('front_rim', '#8a93b4'), ('column_side', '#2f354c'), ('front_far', '#5a6280')):
        T.flat(E, n + name, colour)
    TOP = 15.0
    # (Round 19: no slot. By the corner a strip of wall; then a column stands OUT of it, its side to us in the shade - that is the
    # dark band in the painting; beyond it the front, a little behind its face. Round 20: over the joint all three swell out,
    # go up a little and lean back in; over that the column and the front are one wall)
    E.box_mm((WEST - 0.02, 10.5, 0), (WEST + 1.0, 42.0, TOP), 'front')
    for y0, y1, out, over, low, pre in ((BACK, 10.55, 0.0, SWELL, None, ''), (COLUMN[0], COLUMN[1], COLUMN[2], 0.30, 5.20, n), (COLUMN[1], 42.0, COLUMN[2] - 0.14, 0.44, 5.50, n)):
        X = WEST - 0.02 - out
        body = pre + ('front' if y0 < COLUMN[1] else 'front_far')
        E.box_mm((X, y0 + 0.001, 0), (WEST + (1.0 if not out else 0.0), y1, TOP if y0 < COLUMN[1] else 6.8), body)
        if y0 == COLUMN[1]:
            E.box_mm((WEST - 0.02 - COLUMN[2], y0, 6.98), (WEST, y1, TOP), n + 'front')
        back = COLUMN[2] - out if y0 == COLUMN[1] else 0.0
        torn = {COLUMN[0]: ((12.0, 0.66, 0.46),), COLUMN[1]: ((15.6, 0.5, 0.22),)}.get(y0, ())
        swelling(E, lambda t, o, z, X=X: (X - o, t, z), y0, y1, over, body, pre + 'front_ledge', pre + ('column_side' if pre else 'front_dark'), low=low, back=back, torn=torn,
                 marks=(pre + 'front_torn', pre + 'front_rim'), caps=pre + 'column_side' if y0 == COLUMN[0] else body)
        if y0 == COLUMN[0]:                                         # its side, from top to bottom in the shade
            for x0, z0, z1 in ((X, 0, TOP), (X - 0.26, 0, 1.10)):
                E.quad([(x0, y0 - 0.006, z0), (WEST, y0 - 0.006, z0), (WEST, y0 - 0.006, z1), (x0, y0 - 0.006, z1)], pre + 'column_side', double=True)
            E.quad([(X - 0.26, y0 - 0.006, 1.10), (X, y0 - 0.006, 1.10), (X, y0 - 0.006, 1.38), (X, y0 - 0.006, 1.38)], pre + 'column_side', double=True)
        E.box_mm((X - 0.26, y0, 0), (X, y1, 1.10), body)             # the foot, its slanted top
        E.quad([(X - 0.27, y0, 1.10), (X - 0.27, y1, 1.10), (X - 0.004, y1, 1.38), (X - 0.004, y0, 1.38)], pre + 'front_ledge', double=True)
        for y in (y0 + 0.001, y1):
            E.quad([(X - 0.26, y, 1.09), (X, y, 1.09), (X, y, 1.38), (X, y, 1.38)], body, double=True)
        # the shadow of the houses across the street, climbing it
        climb = lambda y: min(5.15, 2.05 + 0.165 * (y - 10))
        ym = min(y1, 28.0)
        E.quad([(X - 0.003, y0, 1.38), (X - 0.003, ym, 1.38), (X - 0.003, ym, climb(ym)), (X - 0.003, y0, climb(y0))], pre + 'front_shade', double=True)
    face = street_face
    near = lambda u, v, o: (WEST - 0.02 - (0.26 if v < 1.10 else swell(v, SWELL)) - 0.003 - o, u, v)
    # no windows: the outlines of two arches worn into the plaster, dark along the top and the sides, lit along the bottom; of the
    # farther one only a part is left
    for y, z0, r, a0, a1 in ((11.15, 1.62, 0.27, -8, 188), (12.88, 1.66, 0.40, 88, 188)):
        up = [(y + r * math.cos(math.radians(a0 + (a1 - a0) * k / 14)), z0 + 0.62 + r * math.sin(math.radians(a0 + (a1 - a0) * k / 14))) for k in range(15)]
        dark = ([(y + r, z0 + 0.12)] if a0 < 0 else []) + up + [(y - r, z0 + (0.05 if a0 < 0 else 0.40))]
        lit = [(y + r * math.cos(math.radians(d)), z0 + 0.12 + 0.62 * r * math.sin(math.radians(d))) for d in range(-165, 1 if a0 < 0 else -80, 15)]
        for line, m, w in ((dark, 'front_dark', 0.034), (lit, 'front_ledge', 0.030)):
            for i, (p, q) in enumerate(zip(line, line[1:])):
                d = math.dist(p, q) or 1.0
                k0, k1 = (w * (0.72 + 0.28 * math.sin(2.1 * j + 7 * y)) for j in (i, i + 1))      # (worn: thick and thin)
                nx, nz = -(q[1] - p[1]) / d, (q[0] - p[0]) / d
                E.quad([face(p[0] - nx * k0, p[1] - nz * k0, 0.014), face(q[0] - nx * k1, q[1] - nz * k1, 0.014), face(q[0] + nx * k1, q[1] + nz * k1, 0.014), face(p[0] + nx * k0, p[1] + nz * k0, 0.014)], n + m, double=True)
    for u, v, w, h in ((10.85, 2.75, 0.80, 0.70), (12.0, 3.1, 0.95, 1.2), (14.2, 3.3, 1.2, 1.3), (16.2, 3.6, 1.4, 1.2)):              # plates let into it: a dark joint, a lit lower edge
        for a, b, c, d, m in ((u, v, w, 0.036, n + 'front_ledge'), (u, v + h, w, 0.034, n + 'front_dark'), (u, v, 0.036, h, n + 'front_dark'), (u + w, v, 0.036, h, n + 'front_dark')):
            E.quad([face(a, b, 0.012), face(a + c, b, 0.012), face(a + c, b + d, 0.012), face(a, b + d, 0.012)], m, double=True)
    # a notice pasted by the corner, its lines washed out
    E.quad([near(9.05, 1.62, 0.006), near(9.85, 1.62, 0.006), near(9.85, 2.32, 0.006), near(9.05, 2.32, 0.006)], 'front_ledge', double=True)
    for i in range(4):
        for j in range(3):
            E.quad([near(9.15 + 0.22 * j, 1.72 + 0.14 * i, 0.010), near(9.29 + 0.22 * j, 1.72 + 0.14 * i, 0.010), near(9.29 + 0.22 * j, 1.77 + 0.14 * i, 0.010), near(9.15 + 0.22 * j, 1.77 + 0.14 * i, 0.010)], 'front_torn', double=True)
    pale = ('front_dark', 'front_torn', 'front_rim')
    far = tuple(n + m for m in pale)
    for u, v, s, k in ((11.45, 7.62, 0.30, 31), (15.6, 7.9, 0.40, 34),
                       (15.9, 2.0, 0.22, 37), (12.6, 2.3, 0.16, 38), (11.6, 0.55, 0.15, 39), (15.5, 0.5, 0.2, 40)):
        chip(E, lambda a, b, o: face(a, b, o), u, v, s, k, far)
    for u, v, s, k in ((9.6, 4.6, 0.36, 41), (8.7, 3.7, 0.15, 42), (10.2, 6.2, 0.20, 43), (10.25, 3.2, 0.17, 44), (9.4, 0.6, 0.13, 45), (8.8, 7.9, 0.3, 46)):
        chip(E, near, u, v, s, k, pale)


def swell(v, o, low=None):
    """How far the wall stands out at the height `v` where it swells (swelling) by `o`."""
    z0, z1, z2, z3 = SWELL_Z
    z0 = low or z0
    return o * max(0.0, min(1.0, (v - z0) / (z1 - z0), (z3 - v) / (z3 - z2)))


def swelling(E, at, a, b, o, body, light, dark, low=None, back=0.0, torn=(), marks=None, caps=None):
    """The belt of the house, from `a` to `b` along a wall, `at(t, out, z)` its face: out at a slant that lies in the dark, straight up,
    and back in at a slant that takes the light (`back`: how far the wall over it stands before the one under it).
    `torn`: (middle, half width, depth) of the pieces broken off its upper edge; the break is dark above and catches the light below."""
    z0, z1, z2, z3 = SWELL_Z
    z0 = low or z0
    ts = {a, b}
    for m, h, d in torn:
        ts |= {m + h * (k / 6 * 2 - 1) for k in range(7)}
    ts = sorted(t for t in ts if a <= t <= b)
    row = []
    for t in ts:
        d = max([0.0] + [bite(t, [q]) for q in torn])
        g = min(0.8, 1.5 * d)                                      # how much of the slanted top went with it
        lean = lambda k: (o + (back - o) * k, z2 + (z3 - z2) * k)
        row.append((t, d, (0.0, z0), (o, z1), (o, z2 - d), (max(0.05, o - 0.55 * d), z2 - 0.42 * d), lean(g), (back, z3)))
    for p, q in zip(row, row[1:]):
        broken = p[1] > 0 or q[1] > 0
        for i, m in ((2, dark), (3, body), (4, marks and marks[1]), (5, marks and marks[0]), (6, light)):
            if i in (4, 5) and not broken:
                continue
            E.quad([at(p[0], *p[i]), at(q[0], *q[i]), at(q[0], *q[i + 1]), at(p[0], *p[i + 1])], m, uv='box', double=True)
    for t, side in ((a, -0.007), (b, 0.0)):
        for q in ([(0, z0), (o, z1), (o, z2), (0, z2)], [(0, z2), (o, z2), (back, z3), (0, z3)]):
            E.quad([at(t + side, *c) for c in q], caps or body, uv='box', double=True)


def street_face(u, v, o):
    """A point `o` before the front on the street, `u` along it and `v` up: on the column or on the wall behind it."""
    if v < 1.10:
        out = COLUMN[2] + 0.26 - (0.0 if u < COLUMN[1] else 0.14)
    elif u < COLUMN[1] or v > SWELL_Z[2]:
        out = COLUMN[2] + swell(v, 0.30, 5.20)
    else:
        out = COLUMN[2] - 0.14 + swell(v, 0.44, 5.50)
    return (WEST - 0.02 - out - 0.003 - o, u, v)


def vent(E, x, z, r, seed):
    """A vent (gSEQ4_LAYER1, gSEQ8_BACK): an upright oval sunk in the wall, a thick rounded edge round it that is dark above and
    catches the light below - and nailed across it BOARDS, broad and close together, hardly a finger between them, each a
    little askew; one has slipped, one is broken off."""
    rnd = random.Random(seed)
    hi, n = 1.20, 36
    P = lambda a, k=1.0: (x + r * k * math.cos(a), z + r * k * hi * math.sin(a))
    for i in range(n):
        a0, a1 = math.tau * i / n, math.tau * (i + 1) / n
        (x0, z0), (x1, z1) = P(a0), P(a1)
        lit = math.sin(a0) < 0.1 and math.cos(a0) > -0.75
        E.cyl((x0, BACK - 0.03, z0), (x1, BACK - 0.03, z1), 0.075, 'plank_vent' if lit else 'stucco', segs=10, solid=False)
        E.quad([(x, BACK - 0.010, z), (x0, BACK - 0.010, z0), (x1, BACK - 0.010, z1), (x1, BACK - 0.010, z1)], 'void', double=True)
    R = r * 0.93
    half = lambda v: R * math.sqrt(max(0.0, 1 - (v / (R * hi)) ** 2))
    rows, v = 6, -R * hi
    h = 2 * R * hi / rows
    for i in range(rows):
        lo, up = v + 0.010, v + h - 0.010
        sl, su = rnd.uniform(-0.035, 0.035), rnd.uniform(-0.035, 0.035)
        q = [(-half(lo - sl) if i else -0.12, lo - sl), (half(lo + sl) if i else 0.12, lo + sl), (half(up + su) if i < rows - 1 else 0.12, up + su), (-half(up - su) if i < rows - 1 else -0.12, up - su)]
        if i == 3:                                                  # the broken one: it ends in splinters
            e = q[1][0] * 0.58
            q = [q[0], (e, q[1][1]), (e + 0.10, (q[1][1] + q[2][1]) / 2), (e - 0.04, q[2][1]), q[3]]
        out = 0.034 + 0.010 * (i % 3)
        f = [(x + a, BACK - out, z + b) for a, b in q]
        E.quad(f, 'plank_vent', uv='box', double=True)
        b0, b1 = f[-1], f[2] if len(f) == 4 else f[3]              # its upper edge, lit
        E.quad([b0, b1, (b1[0], b1[1], b1[2] - 0.016), (b0[0], b0[1], b0[2] - 0.016)] if False else [(b0[0], b0[1] - 0.004, b0[2]), (b1[0], b1[1] - 0.004, b1[2]), (b1[0], b1[1] - 0.004, b1[2] - 0.018), (b0[0], b0[1] - 0.004, b0[2] - 0.014)], 'stucco', double=True)
        v += h


def door(E):
    """The door (gSEQ8_BACK from in front, gSEQ4_LAYER1 and gSEQ6_BACK from the side). A deep opening in the wall, NOT a housing on
    it: upright sides, the upper LEFT corner cut off aslant, the upper right one SQUARE (Round 19: both were cut), a flat top;
    a plain rim round it; the foot of the wall breaks off at both sides, its ends lit. Far back in it one leaf of the same
    shape, a handle at the right. Before it a thick step with rounded corners."""
    w, side, tw, high = 0.62, 2.04, 0.20, 2.46
    shape = [(-w, 0.0), (-w, side), (-tw, high), (w, high), (w, 0.0)]
    far = BACK + 0.52
    P = lambda p, y: (p[0], y, p[1])
    # the wall over the cut corner
    E.quad([(-w, BACK - 0.001, side), (-w, BACK - 0.001, high + 0.01), (-tw, BACK - 0.001, high + 0.01), (-tw, BACK - 0.001, high)], 'stucco', uv='box', double=True)
    # the inside of the opening
    for i in range(1, 3):
        a, b = shape[i], shape[i + 1]
        E.quad([P(a, BACK), P(b, BACK), P(b, far), P(a, far)], 'door' if i != 2 else 'door_leaf', uv='box', double=True)
    for sx in (-1, 1):
        x = sx * w
        E.quad([(x, BACK - FOOT, 0), (x, far, 0), (x, far, 1.30), (x, BACK, 1.30), (x, BACK - FOOT, 1.04)], 'door', uv='box', double=True)
        E.quad([(x, BACK, 1.30), (x, far, 1.30), (x, far, side if sx < 0 else high), (x, BACK, side if sx < 0 else high)], 'door', uv='box', double=True)
    # the rim: a flat band on the wall, thick enough to throw an edge
    g = 0.085
    outer = [(-w - g, 0.0), (-w - g, side + 0.42 * g), (-tw - 0.42 * g, high + g), (w + g, high + g), (w + g, 0.0)]
    cutz = lambda a, b, z: (a[0] + (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1]), z)
    for i in range(4):
        a, b, c, d = shape[i], shape[i + 1], outer[i + 1], outer[i]
        if i == 0:
            a, d = cutz(a, b, 1.30), cutz(d, c, 1.30)
        if i == 3:
            b, c = cutz(a, b, 1.30), cutz(d, c, 1.30)
        y = BACK - 0.045
        E.quad([P(a, y), P(b, y), P(c, y), P(d, y)], 'door', uv='box', double=True)
        E.quad([P(d, y), P(c, y), P(c, BACK), P(d, BACK)], 'door_leaf', uv='box', double=True)
    # the leaf: panel within a joint
    mid = (0.0, 1.2)
    for k, m, o in ((1.0, 'void', 0.0), (0.955, 'door_leaf', 0.012)):
        q = [(p[0] * k, p[1] if p[1] == 0 else mid[1] + (p[1] - mid[1]) * (1 - (1 - k) * 0.55)) for p in shape]
        for i in range(5):
            E.quad([P(mid, far - o - 0.002), P(q[i], far - o - 0.002), P(q[(i + 1) % 5], far - o - 0.002), P(q[(i + 1) % 5], far - o - 0.002)], m, uv='box', double=True)
    # the handle: a plate standing on its point, a knob, a lever hanging from it
    E.prism([(-0.075, 0.0), (0.0, -0.15), (0.075, 0.0), (0.04, 0.10), (-0.04, 0.10)], 0.0, 0.05, 'door', solid=False,
            M=Matrix.Translation((0.40, far - 0.012, 1.08)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
    E.cyl((0.40, far - 0.03, 1.13), (0.40, far - 0.14, 1.13), 0.036, 'door', segs=14, solid=False)
    E.box((0.36, far - 0.13, 1.04), (0.045, 0.04, 0.20), 'door', rot=(0, 22, 0), solid=False)
    # the step
    n, r, x1, y0, y1 = 8, 0.20, w + 0.02, BACK - FOOT - 0.34, BACK + 0.2
    ring = [(-x1, y1), (-x1, y0 + r)] + [(-x1 + r - r * math.cos(math.pi / 2 * k / n), y0 + r - r * math.sin(math.pi / 2 * k / n)) for k in range(1, n + 1)]
    ring += [(-a, b) for a, b in reversed(ring)]
    E.prism(ring, 0.0, 0.10, 'door_leaf')
    k = 0.965
    E.prism([(a * k, BACK + (b - BACK) * k) for a, b in ring], 0.10, 0.135, 'door')


def missing(E):
    """The door's wall: pieces gone from its skin everywhere, notches out of the edge of its foot, what fell lying below."""
    from sets import toonkit as T
    T.flat(E, 'torn', '#3a374c')
    T.flat(E, 'deep', '#0c0d1a')
    T.flat(E, 'rim', '#5e6684')
    m = ('deep', 'torn', 'rim')
    wall = lambda u, v, o: (u, BACK - 0.002 - o - swell(v, SWELL), v)
    foot = lambda u, v, o: (u, BACK - FOOT - 0.003 - o, v)
    for u, v, s, k in ((-3.2, 4.75, 0.26, 51), (-0.65, 4.85, 0.46, 52), (-2.95, 2.5, 0.38, 53), (2.30, 3.2, 0.44, 54), (0.25, 4.45, 0.17, 55), (-1.05, 3.1, 0.15, 56), (2.05, 5.0, 0.20, 57),
                       (-2.6, 6.2, 0.5, 58), (0.7, 7.6, 0.55, 59), (2.4, 6.3, 0.30, 60), (-1.2, 7.9, 0.34, 61), (-3.2, 8.3, 0.30, 62), (1.9, 8.4, 0.46, 63), (-1.9, 9.4, 0.4, 64), (0.5, 9.0, 0.3, 65),
                       (-3.45, 1.75, 0.13, 66), (2.55, 2.15, 0.17, 67), (-2.2, 1.95, 0.12, 68), (1.05, 2.45, 0.11, 69)):
        chip(E, wall, u, v, s, k, m)
    for u, v, s, k in ((-3.3, 0.5, 0.24, 71), (-1.05, 0.42, 0.13, 72), (-3.0, 0.80, 0.10, 73), (1.05, 0.35, 0.12, 74), (2.35, 0.55, 0.24, 75)):
        chip(E, foot, u, v, s, k, m)
    rnd = random.Random(12)
    for u, s in ((-3.55, 0.12), (-2.75, 0.09), (-1.0, 0.13), (1.15, 0.10), (2.1, 0.12)):                       # out of the slanted top of the foot
        q = [(u - s, 1.04), (u - 0.5 * s, 0.93), (u + 0.1 * s, 0.97), (u + 0.6 * s, 0.90), (u + s, 1.04)]
        for a, b in zip(q, q[1:]):
            E.quad([(a[0], BACK - FOOT - 0.016, a[1]), (b[0], BACK - FOOT - 0.016, b[1]), (b[0] * 0.5 + u * 0.5, BACK - FOOT + 0.13, 1.182), (a[0] * 0.5 + u * 0.5, BACK - FOOT + 0.13, 1.182)], 'torn', double=True)
            E.quad([(a[0], BACK - FOOT - 0.018, a[1]), (b[0], BACK - FOOT - 0.018, b[1]), (b[0], BACK - FOOT - 0.018, b[1] - 0.02), (a[0], BACK - FOOT - 0.018, a[1] - 0.02)], 'rim', double=True)
    for i in range(34):                                                                                       # and the pieces, on the ground
        if i < 18:
            x, y = rnd.uniform(-3.6, 2.4), BACK - FOOT - rnd.uniform(0.05, 0.5)
            if abs(x) < 1.0:
                continue
        elif i < 27:
            x, y = rnd.uniform(-3.8, 1.2), rnd.uniform(SOUTH + 0.5, BACK - 0.8)
        else:
            x, y = rnd.uniform(-6.0, -4.0), rnd.uniform(4.6, 11.0)
        s = rnd.choice((0.03, 0.045, 0.07, 0.11))
        k = 6
        base = [(x + s * rnd.uniform(0.7, 1.3) * math.cos(math.tau * j / k), y + s * rnd.uniform(0.7, 1.3) * math.sin(math.tau * j / k), 0.004) for j in range(k)]
        tip = (x + rnd.uniform(-0.3, 0.3) * s, y + rnd.uniform(-0.3, 0.3) * s, s * rnd.uniform(0.5, 0.9))
        for j in range(k):
            E.quad([base[j], base[(j + 1) % k], tip, tip], 'dressed_smooth' if j in (2, 3) else 'stucco', uv='box', double=True)


def fence(E, rnd):
    """Broad red-brown planks nailed to two rails, splintered along the top, a gap broken in it near the wall."""
    (ax, ay), (bx, by) = FENCE
    L = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / L, (by - ay) / L
    nx, ny = uy, -ux                                      # towards the alley
    turn = math.degrees(math.atan2(uy, ux))
    at = lambda s, o, z: (ax + ux * s + nx * o, ay + uy * s + ny * o, z)
    widths = (0.34, 0.42, 0.36, 0.30, 0.44, 0.38, 0.33, 0.45, 0.36, 0.40, 0.42)
    k = L / sum(widths)
    s = 0.0
    for i, w in enumerate(widths):
        w *= k
        h = 2.30 + 0.035 * i + (0.0, 0.14, 0.02, 0.10, -0.62, -0.20, 0.06, 0.02, 0.14, 0.05, 0.10)[i]
        E.box(at(s + w / 2, rnd.uniform(-0.02, 0.02), h / 2), (w - 0.02, 0.05, h), 'not_turn_fence_plank', rot=(rnd.uniform(-1.6, 1.6), rnd.uniform(-1.4, 1.4), turn))
        for q in (0.2, 0.55, 0.85):
            E.box(at(s + w * q, 0, h), (w * 0.26, 0.05, rnd.uniform(0.06, 0.26)), 'not_turn_fence_plank', rot=(0, rnd.uniform(-16, 16), turn))
        s += w
    for z in (0.55, 1.75):
        E.box(at(L / 2, -0.055, z), (L, 0.05, 0.12), 'not_turn_fence_board', rot=(0, 0, turn))
    for q in (0.03, 0.5, 0.985):
        E.box(at(L * q, -0.12, 1.1), (0.11, 0.11, 2.2), 'not_turn_fence_board', rot=(0, 0, turn))


def fence_turn(E):
    """The fence from above (gSEQ8_BACK): all we see of it is its splintered red top, running from the wall of the door right down to
    the roof before us, and its back in the dark. It is broken off low there, or it would hide the boy who stands against it."""
    from sets import toonkit as T
    T.painted(E, 'only_turn_plank', '#a07677', dark='#936c6d', light='#aa8081', tile=1.6, scale=4, seed=63, amount=0.6, streaks=0.9, posterize=3)
    T.flat(E, 'only_turn_plank_back', '#1c1624')
    r = random.Random(23)
    (ax, ay), (bx, by) = FENCE_TURN
    L = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / L, (by - ay) / L
    nx, ny = uy, -ux                                      # towards the alley
    turn = math.degrees(math.atan2(uy, ux))
    at = lambda s, o, z: (ax + ux * s + nx * o, ay + uy * s + ny * o, z)
    s, i = 0.0, 0
    while s < L - 0.05:
        w = min(L - s, r.uniform(0.30, 0.44))
        f = s / L
        h = 1.22 - 0.25 * f + r.uniform(-0.12, 0.14)
        lean = (r.uniform(-1.6, 1.6), r.uniform(-1.6, 1.6), turn)
        E.box(at(s + w / 2, r.uniform(-0.02, 0.02), h / 2), (w - 0.02, 0.07, h), 'only_turn_plank', rot=lean)
        E.box(at(s + w / 2, -0.06, h / 2 - 0.05), (w - 0.01, 0.03, h - 0.04), 'only_turn_plank_back', rot=lean)
        for q in (0.2, 0.5, 0.82):                                    # the splinters
            E.box(at(s + w * q, 0, h), (w * 0.28, 0.06, r.uniform(0.08, 0.34)), 'only_turn_plank', rot=(0, r.uniform(-14, 14), turn))
        s += w
        i += 1


def heaps_turn(E):
    """The tyres behind the fence as the camera over the roof sees them: heaps of big ones, slid askew, higher than the fence."""
    from sets import toonkit as T
    T.flat(E, 'only_turn_rubber', '#26306a')
    T.flat(E, 'only_turn_rubber2', '#1b2350')
    r = random.Random(8)
    for n, (cx, cy, count) in enumerate(((3.95, 7.05, 9), (5.0, 6.7, 7), (3.55, 5.85, 7), (4.75, 5.5, 3), (3.1, 4.6, 4), (5.95, 7.2, 4))):
        x, y = cx, cy
        for k in range(count):
            x, y = cx + r.uniform(-0.11, 0.11), cy + r.uniform(-0.11, 0.11)
            t = 0.05 if k < count - 1 else 0.24
            B.tyre(E, (x, y, 0.17 + 0.30 * k + (0.05 if k == count - 1 else 0)), r, mat='only_turn_rubber' if (k + n) % 2 else 'only_turn_rubber2',
                   axis=(r.uniform(-t, t), r.uniform(-t, t), 1), R=0.47, r=0.165)


def more_paint(E):
    from sets import toonkit as T
    T.painted(E, 'dressed_smooth', '#727a95', dark='#686e88', light='#7e87a2', tile=5, scale=3, seed=61, amount=0.5, streaks=0.4, posterize=3)
    T.flat(E, 'steel_lit', '#5c6480')
    T.flat(E, 'tube', '#626c90')
    T.flat(E, 'spike_edge', '#9a9eb8')
    T.flat(E, 'spike', '#5e5d76')
    T.flat(E, 'door_leaf', '#7a5a22')
    T.flat(E, 'rubber_lit', '#3c4058')
    T.flat(E, 'not_turn_rubber_lit', '#3c4058')
    from core3d import surface as U
    E.mat('not_turn_fence_board', tile=1.2, **U.wood('s_board', tile=1.2, base='#7a5434', seed=32, n=5, vertical=False))
    T.flat(E, 'not_turn_rubber', '#3c4058')
    T.flat(E, 'cable_y', '#b08a30')
    T.painted(E, 'not_turn_fence_plank', '#a07677', dark='#936c6d', light='#aa8081', tile=1.6, scale=4, seed=63, amount=0.6, streaks=0.9, posterize=3)


class West:
    """The ruins are drawn facing a camera that looks along -y; the street lies to the west: the same, turned."""

    def __init__(self, E):
        self.E = E

    def box(self, c, size, mat, rot=None, **kw):
        rx, ry, rz = rot or (0, 0, 0)
        return self.E.box((EYE[0] + c[1] + 21.0, EYE[1] - c[0] + 0.3, c[2]), size, mat, rot=(rx, ry, rz - 90), **kw)

    def prism(self, outline, z0, z1, mat, M=None, **kw):
        turn = Matrix.Translation((EYE[0] + 21.0, EYE[1] + 0.3, 0)) @ Matrix.Rotation(-math.pi / 2, 4, 'Z')
        return self.E.prism(outline, z0, z1, mat, M=turn @ (M or Matrix.Identity(4)), **kw)

    def cyl(self, a, b, r, mat, **kw):
        at = lambda p: (EYE[0] + p[1] + 21.0, EYE[1] - p[0] + 0.3, p[2])
        return self.E.cyl(at(a), at(b), r, mat, **kw)

    def box_mm(self, lo, hi, mat, **kw):
        return self.box([(a + b) / 2 for a, b in zip(lo, hi)], [b - a for a, b in zip(lo, hi)], mat, **kw)


def beyond(E, rnd):
    from sets import toonkit as T
    # gSEQ9_LAYER1: the city at the end is dark violet silhouettes (#171337) against paler blue ones (#13274f)
    from sets import ruined
    ruined.materials(E)
    T.sky_dome(E, 'sky', [(0.0, ruined.paint('#1a2a58')), (0.12, ruined.paint('#0c1c48')), (0.4, ruined.paint('#00173b')), (1.0, '#080a22')], radius=2500)
    E.quad([(-160, -160, -0.145), (-13.0, -160, -0.145), (-13.0, 160, -0.145), (-160, 160, -0.145)], 'ruin_mid_street', uv='box')
    west = West(E)
    ruined.city(west, 0.3, -86.0, -1)
    ruined.spires(west, 0.3, -133.0, -1, n=72, rise=2.3)
    tower(E)
    # the fog bank over the ruins is drawn by the app (render/fogbank.ts): layered soft cards that drift


def tower(E):
    """Where he watches over the city before he comes (gSEQ7_NINJA in front of gSEQ7_BACK): open ground, the SAME ruins behind him, no
    fog. He stands 118 m from them, so that they are as small behind him as in the painting; the houses of the alley, which
    would be round him, are not there in that shot (render/sets.ts: `use('alley', 'tower')` leaves the backdrop alone)."""
    from sets import ruined
    from sets import toonkit as T
    x, y, z = 54.8, 42.0, -0.145
    T.painted(E, 'only_tower_ruin_mid_square', ruined.paint('#1a2345'), dark=ruined.paint('#032146'), light=ruined.paint('#1f2747'), tile=9, scale=4, seed=4, amount=0.6, posterize=3, unlit=True)
    T.flat(E, 'only_tower_ruin_mid_stone', ruined.paint('#2b3763'), unlit=True)
    E.quad([(-13.0, -160, z), (170, -160, z), (170, 200, z), (-13.0, 200, z)], 'only_tower_ruin_mid_square', uv='box')
    rnd = random.Random(9)
    for _ in range(60):                                                # stones lying about
        T.rock(E, (x - rnd.uniform(1.5, 22), y + rnd.uniform(-12, 6), z), (rnd.uniform(0.04, 0.12), rnd.uniform(0.04, 0.16), rnd.uniform(0.03, 0.07)), 'only_tower_ruin_mid_stone', rnd, n=9)
    E.marker('at_tower', (x, y, z))


def cone(E, top, radius, h):
    """A cone of light: open at the bottom, glowing, added to what is behind it (see render/sets.ts: 'shaft')."""
    from sets import toonkit as T
    T.flat(E, 'shaft_lamp', '#ffd040', unlit=True, double=True)
    x, y, z = top
    # (round and smooth: the page fades it out towards its outline by its normals, see render/sets.ts)
    E.cyl((x, y, z), (x, y + 0.2, z - h), 0.12, 'shaft_lamp', r2=radius, segs=64, cap=False, solid=False)
    E.smooth('shaft_lamp', False)


def car(E, c, rnd):
    """The patrol car in the street, pale and black, red lamps on its roof (gSEQ8_BACK)."""
    from sets import cars
    from sets import toonkit as T
    for n, col in (('car_glass', '#04040e'), ('car_dark', '#04040c'), ('car_hub', '#5a607c'), ('car_bar_red', '#a80c10'), ('car_paint', '#8f98b4'), ('car_tyre', '#0e0e1c')):
        T.flat(E, 'not_chase_' + n, col)
    # (every part of it goes by a name of its own: the chase, twenty seconds before, does not have it)
    part = lambda n: 'not_chase_' + n
    cars.bubble(E, c, -62, paint=part('car_paint'), glass=part('car_glass'), tyre=part('car_tyre'), dark=part('car_dark'), hub=part('car_hub'), lamp=part('car_bar_red'), scale=1.42)


SWELL, SWELL_Z = 0.17, (5.46, 5.70, 6.70, 6.98)       # where the wall swells out over the vents: how far; out from, to; in from, to
COLUMN = (10.55, 12.95, 0.76)       # on the street, past the drainpipe: from, to, how far it stands out of the wall
DRAIN = dict(cx=-1.86, w=1.36, h=0.55, deep=1.35)      # the mouth of the storm drain in the foot of the wall


def drain_wall(E, x0, x1, y1, top):
    """The wall from x0 to x1 with the drain's mouth really let into it: the built-out foot in front, the wall itself behind."""
    cx, w, h, deep = DRAIN['cx'], DRAIN['w'], DRAIN['h'], DRAIN['deep']
    l, r, z, y = cx - w / 2, cx + w / 2, h + 0.02, BACK - FOOT
    E.box_mm((x0, BACK, z), (x1, y1, top), 'stucco')
    for a, b in ((x0, l), (r, x1)):
        E.box_mm((a, BACK, 0), (b, y1, z), 'stucco')
        E.box_mm((a, y, 0), (b, BACK, 1.04), 'stucco')
    E.box_mm((l, y, z), (r, BACK, 1.04), 'stucco')
    pts = drain_arc(0.0)
    for (u0, v0), (u1, v1) in zip(pts, pts[1:]):
        E.quad([(cx + u0, y, v0), (cx + u1, y, v1), (cx + u1, y, z), (cx + u0, y, z)], 'stucco', uv='box', double=True)


def drain_arc(grow, n=28):
    """The arch, from its right foot to its left: a round barrel, a little flat on top (gSEQ9_LAYER1, gSEQ6_BACK)."""
    w, h = DRAIN['w'] / 2 + grow, DRAIN['h'] + grow
    out = []
    for k in range(n + 1):
        a = math.pi * k / n
        out.append((w * math.copysign(abs(math.cos(a)) ** 0.86, math.cos(a)), h * math.sin(a) ** 0.86))
    return out


def drain(E):
    """The storm drain (gSEQ9_LAYER1, gSEQ6_BACK, gSEQ4_LAYER1): a round pale lip like the end of a pipe set in the wall, a barrel
    that runs back into the dark, and just inside it seven stout iron spikes, a second row dim behind them. Each stands ALONE, a gap to the
    next, round, up from the ground to a point at half the height of the arch, one pale edge on the side of the street.
    (They were flat blades that met at their feet: together a zigzag.) The water runs in between them: render/water.ts."""
    from sets import toonkit as T
    cx, w, h, deep, y = DRAIN['cx'], DRAIN['w'], DRAIN['h'], DRAIN['deep'], BACK - FOOT
    T.flat(E, 'drain_lip', '#7a83a0')
    T.flat(E, 'drain_side', '#565a7c')
    T.flat(E, 'drain_mid', '#666c8d')
    T.flat(E, 'drain_in', '#2c3150')
    T.flat(E, 'drain_glow', '#a08438')
    T.flat(E, 'drain_back', '#0d2444', unlit=True)
    T.flat(E, 'drain_deep', '#0c1836', unlit=True)
    T.flat(E, 'drain_end', '#030318', unlit=True)
    # the lip: rounded over, from the wall out and back in
    prof = [(0.115, 0.0, 'drain_side'), (0.105, -0.045, 'drain_side'), (0.070, -0.075, 'drain_lip'), (0.025, -0.078, 'drain_lip'), (0.0, -0.050, 'drain_lip'), (-0.006, 0.02, 'drain_in'),
            (-0.006, 0.34, 'drain_deep'), (-0.006, deep, None)]
    for (g0, d0, mat), (g1, d1, _) in zip(prof, prof[1:]):
        a, b = drain_arc(g0), drain_arc(g1)
        for k in range(len(a) - 1):
            p = lambda q, d: (cx + q[0], y + d, q[1])
            m = mat
            if mat == 'drain_lip' and not 6 <= k < len(a) - 9:
                m = 'drain_mid' if 3 <= k < len(a) - 5 else 'drain_side'                                  # pale only over the crown: its feet are as dark as the wall
            if d0 == -0.050 and 3 <= k < 13:
                m = 'drain_glow'                                  # and a thin edge of the door lamp's yellow, on the inside
            E.quad([p(a[k], d0), p(a[k + 1], d0), p(b[k + 1], d1), p(b[k], d1)], m, double=True)
    E.quad([(cx - w / 2, y + deep - 0.01, 0), (cx + w / 2, y + deep - 0.01, 0), (cx + w / 2, y + deep - 0.01, h), (cx - w / 2, y + deep - 0.01, h)], 'drain_end', double=True)
    E.quad([(cx - w / 2, y - 0.0, 0.006), (cx + w / 2, y - 0.0, 0.006), (cx + w / 2, y + deep, 0.006), (cx - w / 2, y + deep, 0.006)], 'drain_deep', double=True)
    m = 7
    for i in range(m - 1):
        u = (i + 1) / m * w - w / 2
        E.cyl((cx + u, y + 0.55, 0.0), (cx + u, y + 0.57, min(0.42, h * 0.84 * max(0.0, 1 - (2 * u / w) ** 2) ** 0.43)), 0.05, 'drain_back', r2=0.012, segs=10, solid=False)
    for i in range(m):
        u = (i + 0.5) / m * w - w / 2
        roof = h * max(0.0, 1 - (2 * u / w) ** 2) ** 0.43
        tall = min(roof * 0.80, h * (0.60, 0.66, 0.61, 0.68, 0.63, 0.66, 0.60)[i])
        foot, tip = (cx + u, y + 0.10, 0.0), (cx + u, y + 0.15, tall)
        E.cyl(foot, tip, 0.064, 'spike', r2=0.005, segs=14, solid=False)
        E.cyl((foot[0] - 0.012, foot[1] - 0.054, 0.0), (tip[0], tip[1] - 0.004, tall - 0.01), 0.014, 'spike_edge', r2=0.002, segs=6, solid=False)


def door_lamp(E):
    """The lamp over it: a plate on the wall, a short thick neck in two blocks, and a square hood that widens downward,
    tipped out over the step (gSEQ6_BACK from the side, gSEQ8_BACK from above); three insulators beside it (gSEQ4_LAYER1)."""
    def taper(a, b, ha, hb, mat, end=None):
        a, b = V(*a), V(*b)
        d = (b - a).normalized()
        s = V(1, 0, 0)
        t = d.cross(s).normalized()
        c = lambda o, h, i: tuple(o + s * h[0] * (-1, 1, 1, -1)[i] + t * h[1] * (-1, -1, 1, 1)[i])
        for i in range(4):
            j = (i + 1) % 4
            E.quad([c(a, ha, i), c(a, ha, j), c(b, hb, j), c(b, hb, i)], mat if i != 1 else 'steel', double=True)
        E.quad([c(a, ha, i) for i in range(4)], mat, double=True)
        E.quad([c(b, hb, i) for i in range(4)], end or mat, double=True)
    taper((0, BACK, 3.640), (0, BACK - 0.07, 3.620), (0.30, 0.21), (0.25, 0.17), 'steel_lit')
    taper((0, BACK - 0.05, 3.600), (0, BACK - 0.24, 3.420), (0.075, 0.075), (0.075, 0.075), 'steel_lit')
    taper((0, BACK - 0.20, 3.460), (0, BACK - 0.37, 3.300), (0.14, 0.11), (0.14, 0.11), 'steel_lit')
    taper((0, BACK - 0.34, 3.320), (0, BACK - 0.43, 3.200), (0.08, 0.08), (0.10, 0.09), 'steel')
    taper((0, BACK - 0.42, 3.220), (0, BACK - 0.68, 2.820), (0.16, 0.13), (0.29, 0.20), 'steel_lit', 'steel')
    taper((0, BACK - 0.678, 2.823), (0, BACK - 0.69, 2.805), (0.25, 0.165), (0.25, 0.165), 'lamp_glow')
    E.box((-0.46, BACK - 0.10, 2.740), (0.40, 0.10, 0.05), 'steel')
    for i in range(3):
        E.cyl((-0.60 + 0.14 * i, BACK - 0.10, 2.750), (-0.60 + 0.14 * i, BACK - 0.10, 2.920 + 0.04 * (i % 2)), 0.036, 'steel_lit', segs=8)


def cracks(E, at, spots, mat, seed, r=0.010):
    """Cracks in a wall: `at(u, v)` is the wall's face; each of `spots` (u, v, way in degrees, length) runs off jerkily, thinner
    and thinner, with a twig or two; where it is widest a flake has come off."""
    rnd = random.Random(seed)

    def run(u, v, way, left, w, twigs):
        while left > 0:
            step = min(left, rnd.uniform(0.10, 0.30))
            a = math.radians(way + rnd.choice((-1, 1)) * rnd.uniform(12, 48))
            u1, v1 = u + step * math.cos(a), v + step * math.sin(a)
            E.cyl(at(u, v), at(u1, v1), w, mat, segs=4, solid=False, cap=False)
            if twigs and rnd.random() < 0.34:
                run(u1, v1, way + rnd.choice((-1, 1)) * rnd.uniform(40, 80), left * rnd.uniform(0.25, 0.5), w * 0.65, False)
            u, v, left = u1, v1, left - step
            w = max(0.0035, w * 0.88)
    for u, v, way, length in spots:
        run(u, v, way, length, r, True)
        if rnd.random() < 0.3:
            k, s = rnd.randint(5, 7), rnd.uniform(0.03, 0.06)
            ring = [at(u + s * rnd.uniform(0.6, 1.3) * math.cos(math.tau * i / k), v + 0.7 * s * rnd.uniform(0.6, 1.3) * math.sin(math.tau * i / k)) for i in range(k)]
            for i in range(k):
                E.quad([at(u, v), ring[i], ring[(i + 1) % k], ring[(i + 1) % k]], mat, double=True)


def all_cracks(E):
    """gSEQ4_LAYER1, 6, 8, 9: the walls are old - long cracks from the joints and the vents, short ones everywhere."""
    wall = lambda u, v: (u, BACK - 0.005 - swell(v, SWELL), v)
    cracks(E, wall, [(-3.0, 5.4, -75, 1.3), (0.2, 5.4, -70, 1.2), (-0.9, 8.2, -25, 2.8), (1.4, 3.3, -100, 0.9), (-2.7, 3.4, -60, 0.9), (-1.5, 4.5, 20, 0.8), (1.75, 4.4, 10, 1.2), (2.3, 5.4, -110, 1.6),
                     (-3.4, 7.6, -40, 1.5), (2.6, 8.6, -150, 1.8), (-2.1, 9.8, -80, 1.6), (0.9, 10.2, -60, 1.7), (-3.3, 2.1, 40, 0.8), (2.2, 2.3, -70, 0.9), (-1.2, 2.5, 100, 0.7), (-0.8, 6.4, -20, 0.9)], 'iron', 5)
    foot = lambda u, v: (u, BACK - FOOT - 0.012, v)
    cracks(E, foot, [(-3.3, 1.0, -70, 0.7), (-2.72, 0.75, -120, 0.5), (-0.90, 0.95, -80, 0.55), (2.0, 1.0, -100, 0.6)], 'iron', 6, 0.008)
    N = 'not_chase_not_turn_'
    x, y = PIER
    cracks(E, lambda u, v: (x + 0.006, u, v), [(y - 0.15, 3.4, -100, 0.9), (y - 0.35, 1.75, 70, 0.6), (y - 0.1, 5.2, -110, 1.2)], N + 'void', 8, 0.005)
    cracks(E, lambda u, v: (x + 0.188, u, v), [(y + 0.05, 0.95, -100, 0.7), (y - 0.3, 0.6, -60, 0.4)], N + 'void', 9, 0.005)
    cracks(E, lambda u, v: (u, y + 0.006, v), [(x - 0.3, 2.9, -80, 1.1), (x - 0.12, 4.6, -100, 0.9), (x - 0.4, 1.9, -70, 0.5)], N + 'void', 10, 0.005)
    cracks(E, lambda u, v: (u, SOUTH + 0.006, v), [(-1.6, 3.6, -70, 1.5), (0.6, 4.6, -110, 1.6), (1.4, 2.2, -60, 0.9), (-0.8, 6.2, -40, 1.4), (-1.9, 1.7, -50, 0.7)], N + 'void', 11)
    cracks(E, lambda u, v: (WEST - 0.025 - swell(v, SWELL), u, v), [(8.6, 5.4, -70, 1.1), (9.9, 6.6, -110, 1.3), (9.3, 3.4, -60, 0.8)], 'front_dark', 12, 0.012)
    cracks(E, lambda u, v: street_face(u, v, 0.003), [(12.4, 5.0, -100, 1.3), (14.8, 6.6, -60, 0.8), (16.5, 3.2, -80, 1.2), (11.6, 8.6, -80, 0.9), (14.3, 9.2, -40, 1.7)], 'not_turn_front_dark', 13, 0.014)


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
