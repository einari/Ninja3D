"""Pixel lettering of one stroke width into vector outlines: the typed text of the title cards.

Most of the text on the cards of 1996 was typed in a paint program in small pixel fonts, every stroke one
or two pixels wide: the melon. logo, SCOOP, PRODUCTION 1995/96. A tracer of filled shapes makes blobs of
those. Here they are read as what they are, pen strokes:

1. the centre line of every stroke is found (the pixel centres, or the skeleton of a wider stroke),
2. joined into chains from end to end, junctions and square corners kept where they are,
3. smoothed (Chaikin), so a stair of diagonal pixels becomes the curve it stands for, a right angle of
   two straight runs stays a right angle,
4. drawn again with a pen of the stroke's width, round joins, square ends at the end of the last pixel.

Out comes assets/vector/<id>.json: polygons with holes, in pixels of the picture (y down), one group per
material, plus an .svg to look at. blender/build_logo.py extrudes them.

    uv run --with scikit-image --with shapely --with pillow python tools/trace/strokes.py
"""
import json
import os

import numpy as np
from PIL import Image
from shapely.geometry import LineString, MultiPolygon, Polygon, box
from shapely.ops import unary_union
from skimage.morphology import skeletonize

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PICS = os.path.join(ROOT, 'raw', 'pictures')
OUT = os.path.join(ROOT, 'assets', 'vector')

N4 = [(1, 0), (-1, 0), (0, 1), (0, -1)]
N8 = N4 + [(1, 1), (1, -1), (-1, 1), (-1, -1)]


def picture(name):
    return np.array(Image.open(os.path.join(PICS, name)).convert('RGB')).astype(int)


def colour_mask(im, colours, tol=12):
    m = np.zeros(im.shape[:2], bool)
    for c in colours:
        rgb = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
        m |= np.abs(im - rgb).sum(2) < tol
    return m


def graph(pix):
    """Neighbours of each stroke pixel: the four sides, and a diagonal only where no side step joins the two."""
    s = set(pix)
    nb = {}
    for (x, y) in s:
        out = [(x + dx, y + dy) for dx, dy in N4 if (x + dx, y + dy) in s]
        for dx, dy in N8[4:]:
            q = (x + dx, y + dy)
            if q in s and (x + dx, y) not in s and (x, y + dy) not in s:
                out.append(q)
        nb[(x, y)] = out
    return nb


def chains(nb):
    """Walk the pixel graph into polylines: from every end or junction along runs of two-neighbour pixels;
    what is left are closed loops."""
    seen = set()
    out = []
    key = lambda a, b: (a, b) if a < b else (b, a)   # noqa: E731
    nodes = [p for p, n in nb.items() if len(n) != 2]
    for p in sorted(nodes):
        for q in nb[p]:
            if key(p, q) in seen:
                continue
            line = [p, q]
            seen.add(key(p, q))
            while len(nb[line[-1]]) == 2:
                a, b = nb[line[-1]]
                nxt = b if a == line[-2] else a
                if key(line[-1], nxt) in seen:
                    break
                seen.add(key(line[-1], nxt))
                line.append(nxt)
            out.append(line)
        if not nb[p]:
            out.append([p])
    for p in sorted(nb):
        for q in nb[p]:
            if key(p, q) in seen:
                continue
            line = [p, q]
            seen.add(key(p, q))
            while True:
                a, b = nb[line[-1]]
                nxt = b if a == line[-2] else a
                if key(line[-1], nxt) in seen:
                    break
                seen.add(key(line[-1], nxt))
                line.append(nxt)
            if line[-1] != line[0]:
                line.append(line[0])
            out.append(line)
    return out


def corner(a, b, c):
    """A square corner: two straight side steps at a right angle (a rounded one is drawn with a diagonal)."""
    d1 = (b[0] - a[0], b[1] - a[1])
    d2 = (c[0] - b[0], c[1] - b[1])
    return abs(d1[0]) + abs(d1[1]) == 1 and abs(d2[0]) + abs(d2[1]) == 1 and d1[0] * d2[0] + d1[1] * d2[1] == 0


def smooth(line, rounds=3, square=True, relax=0):
    """Chaikin's corner cutting, with the ends and the square corners pinned."""
    closed = len(line) > 2 and line[0] == line[-1]
    pts = [np.array(p, float) for p in line]
    pin = [False] * len(pts)
    pin[0] = pin[-1] = not closed
    if square:
        for i in range(1, len(line) - 1):
            # a corner is square when both runs at it are at least two pixels long
            if corner(line[i - 1], line[i], line[i + 1]):
                pin[i] = (i < 2 or not corner(line[i - 2], line[i - 1], line[i])) and \
                         (i > len(line) - 3 or not corner(line[i], line[i + 1], line[i + 2]))
    # the skeleton of a wider stroke wobbles by half a pixel: relax it first, pinned points held
    for _ in range(relax):
        q = [p.copy() for p in pts]
        for i in range(len(pts)):
            if pin[i]:
                continue
            if 0 < i < len(pts) - 1:
                q[i] = (pts[i - 1] + 2 * pts[i] + pts[i + 1]) / 4
            elif closed:
                q[i] = (pts[-2] + 2 * pts[i] + pts[1]) / 4
        if closed:
            q[-1] = q[0]
        pts = q
    for _ in range(rounds):
        P, Q = [], []
        n = len(pts)
        for i in range(n - 1):
            a, b = pts[i], pts[i + 1]
            if pin[i]:
                P.append(a)
                Q.append(True)
            P += [0.75 * a + 0.25 * b, 0.25 * a + 0.75 * b]
            Q += [False, False]
        if pin[-1]:
            P.append(pts[-1])
            Q.append(True)
        elif closed:
            P.append(P[0])
            Q.append(Q[0])
        pts, pin = P, Q
    return [tuple(p) for p in pts]


def strokes(mask, width, rounds=3, offset=(0.0, 0.0), scale=1.0, skeleton=False, square=True, relax=0):
    """Polygons of a pixel mask drawn as strokes of `width` pixels (of the mask), in picture pixels."""
    m = skeletonize(mask) if skeleton else mask
    ys, xs = np.nonzero(m)
    nb = graph(list(zip(xs.tolist(), ys.tolist())))
    if skeleton:
        # a skeleton grows little spurs where the stroke bulges: cut ends that hang off a junction
        for _ in range(2):
            spurs = [p for p, n in nb.items() if len(n) == 1 and len(nb[n[0]]) >= 3]
            if not spurs:
                break
            nb = graph([p for p in nb if p not in set(spurs)])
    shapes = []
    for line in chains(nb):
        pts = smooth(line, rounds, square, relax) if len(line) > 2 else [tuple(map(float, p)) for p in line]
        pts = [((x + 0.5) * scale + offset[0], (y + 0.5) * scale + offset[1]) for x, y in pts]
        w = width * scale
        if len(pts) == 1:
            x, y = pts[0]
            shapes.append(box(x - w / 2, y - w / 2, x + w / 2, y + w / 2))
        else:
            # a pixel pen ends square at the end of its last pixel; a skeleton's pieces meet at junctions: round
            shapes.append(LineString(pts).buffer(w / 2, cap_style='round' if skeleton else 'square',
                                                  join_style='round', quad_segs=8))
    return unary_union(shapes)


def polys(geom):
    if geom.is_empty:
        return []
    gs = geom.geoms if isinstance(geom, MultiPolygon) else [geom]
    out = []
    for g in gs:
        if not isinstance(g, Polygon) or g.area < 1e-4:
            continue
        g = g.simplify(0.04)
        out.append({'ext': [[round(x, 3), round(y, 3)] for x, y in g.exterior.coords[:-1]],
                    'holes': [[[round(x, 3), round(y, 3)] for x, y in h.coords[:-1]] for h in g.interiors]})
    return out


def svg(groups, w, h):
    d = []
    for name, (colour, geom) in groups.items():
        path = ''
        for p in polys(geom):
            for ring in [p['ext']] + p['holes']:
                path += 'M' + ' L'.join(f'{x:.2f},{y:.2f}' for x, y in ring) + ' Z '
        d.append(f'<path fill="{colour}" fill-rule="evenodd" d="{path}"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w * 4}" height="{h * 4}">'
            f'<rect width="100%" height="100%" fill="#000"/>{"".join(d)}</svg>\n')


def save(job, pic, groups, w, h):
    with open(os.path.join(OUT, f'{job}.json'), 'w') as f:
        json.dump({'id': job, 'picture': pic, 'width': w, 'height': h,
                   'groups': {k: {'colour': c, 'polys': polys(g)} for k, (c, g) in groups.items()}}, f)
    with open(os.path.join(OUT, f'{job}.svg'), 'w') as f:
        f.write(svg(groups, w, h))
    print(job, {k: len(polys(g)) for k, (c, g) in groups.items()})


# --- the jobs -------------------------------------------------------------------------------------
LIGHT, DARK, BLUE, BROWN = '#b79f97', '#2f3f53', '#233b5f', '#8b5f3f'


def melon_card():
    """gMELONSCOOP. The card is drawn in double pixels; the melon. logo on a grid of them: a plate of two
    halves, light and dark, the five letters cut through it in the other half's colour, one pen stroke wide.
    The l's foot crosses from the light half into the dark one and changes colour there."""
    pic = '355_gMELONSCOOP.png'
    im = picture(pic)
    # the logo's box in double pixels: plate columns 61..87, rows 49..57 (picture x 122..176, y 98..116)
    g = im[::2, ::2]
    x0, y0, x1, y1 = 61, 49, 88, 58
    split = 75                                   # first column of the dark half
    sub = g[y0:y1, x0:x1]
    light = colour_mask(sub, [LIGHT])
    dark = colour_mask(sub, [DARK])
    letters = np.zeros_like(light)
    letters[:, :split - x0] = dark[:, :split - x0]
    letters[:, split - x0:] = light[:, split - x0:]
    ink = strokes(letters, 1.0, rounds=3, offset=(x0 * 2, y0 * 2), scale=2.0)
    plate_l = box(x0 * 2, y0 * 2, split * 2, y1 * 2)
    plate_d = box(split * 2, y0 * 2, x1 * 2, y1 * 2)
    groups = {
        'plate_light': (LIGHT, plate_l.difference(ink)),
        'plate_dark': (DARK, plate_d.difference(ink)),
        'ink_on_light': (DARK, ink.intersection(plate_l)),
        'ink_on_dark': (LIGHT, ink.intersection(plate_d)),
        'dot': (DARK, box(89 * 2, 56 * 2, 91 * 2, 58 * 2)),
    }
    # the rest of the card: one-pixel pens, SCOOP a two-pixel one
    full = colour_mask(im, [BLUE])
    a = full.copy()
    a[95:, :] = False
    amp = full.copy()
    amp[:118, :] = False
    amp[130:, :] = False
    prod = full.copy()
    prod[:150, :] = False
    scoop = colour_mask(im, [BROWN])
    groups['A'] = (BLUE, strokes(a, 1.0, rounds=2))
    groups['amp'] = (BLUE, strokes(amp, 1.0, rounds=2))
    groups['production'] = (BLUE, strokes(prod, 1.0, rounds=2))
    groups['scoop'] = (BROWN, strokes(scoop, 2.0, rounds=3, skeleton=True, square=False, relax=8))
    save('melonscoop', pic, groups, im.shape[1], im.shape[0])


def credits_line():
    """gCREDITSLOGO's line under the NINJA (640 x 512, single pixels): © melon. & SCOOP 1995/96, white.
    The melon. here is a white frame, 'mel' white on black, 'on' black on white."""
    pic = '346_gCREDITSLOGO.png'
    im = picture(pic)
    white = colour_mask(im, ['#ffffff'])
    white[:140, :] = False
    white[195:, :] = False
    # the plate: a frame two pixels wide round x 141..218, y 144..163; inside, 'mel' white on black and 'on'
    # black on white, the letters pen strokes four pixels wide (the card's design, twice as bold)
    fx0, fy0, fx1, fy1 = 141, 144, 219, 164
    split = 183
    rest = white.copy()
    rest[fy0 - 1:fy1 + 1, fx0 - 1:fx1 + 1] = False
    rest[156:170, 220:236] = white[156:170, 220:236]      # (the full stop after it)
    inner = np.zeros_like(white)
    inner[fy0 + 4:fy1 - 4, fx0 + 4:fx1 - 4] = True
    letters = inner & np.where(np.arange(white.shape[1])[None, :] < split, white, ~white)
    ink = strokes(letters, 4.0, rounds=3, skeleton=True, relax=2)
    frame = box(fx0, fy0, fx1, fy1).difference(box(fx0 + 2, fy0 + 2, fx1 - 2, fy1 - 2))
    left, right = box(fx0 + 2, fy0 + 2, split, fy1 - 2), box(split, fy0 + 2, fx1 - 2, fy1 - 2)
    groups = {
        'line': ('#ffffff', strokes(rest, 2.0, rounds=3, skeleton=True, square=False, relax=4)),
        'frame': ('#ffffff', frame),
        'plate_dark': ('#101018', left.difference(ink)),
        'plate_light': ('#ffffff', right.difference(ink)),
        'ink_on_dark': ('#ffffff', ink.intersection(left)),
        'ink_on_light': ('#101018', ink.intersection(right)),
    }
    save('credits_line', pic, groups, im.shape[1], im.shape[0])


def main():
    os.makedirs(OUT, exist_ok=True)
    melon_card()
    credits_line()


if __name__ == '__main__':
    main()
