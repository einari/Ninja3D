"""The centre lines of the neon over the Wildhorse (gSEQ3_NEON2), for glass tubes in blender/sets/street.py.

1996 shows "Wildho": the sign runs on out of the right edge of the picture. Those six letters are read
from the lit picture (the pink of the tubes), as strokes: their skeleton, chained, the pixel wobble relaxed,
smoothed (tools/trace/strokes.py). The rest of the word, "rse", is never seen in 1996; it is written in the
same hand: Noteworthy, an upright, narrow hand with tall ascenders like the sign's, drawn large, its skeleton
taken the same way, scaled to the sign's x-height and set on its baseline.

Out: assets/vector/neon.json: polylines in pixels of the 320 x 600 picture (y down), the stroke width,
the baseline and x-height, and an .svg to look at.

    uv run --with scikit-image --with shapely --with pillow python tools/trace/neon.py
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from skimage.morphology import skeletonize

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from strokes import chains, graph, smooth  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PICS = os.path.join(ROOT, 'raw', 'pictures')
OUT = os.path.join(ROOT, 'assets', 'vector')
PINK = (159, 35, 119)
FONT = '/System/Library/Fonts/Noteworthy.ttc'


def centre_lines(mask, prune=3, relax=4, rounds=3, min_len=3):
    m = skeletonize(mask)
    ys, xs = np.nonzero(m)
    nb = graph(list(zip(xs.tolist(), ys.tolist())))
    for _ in range(prune):
        spurs = {p for p, n in nb.items() if len(n) == 1 and len(nb[n[0]]) >= 3}
        if not spurs:
            break
        nb = graph([p for p in nb if p not in spurs])
    out = []
    for line in chains(nb):
        if len(line) < min_len:
            continue
        pts = smooth(line, rounds, square=False, relax=relax)
        out.append([(x + 0.5, y + 0.5) for x, y in pts])
    return out


def main():
    im = np.array(Image.open(os.path.join(PICS, '077_gSEQ3_NEON2.png')).convert('RGB')).astype(int)
    lit = np.abs(im - PINK).sum(2) < 10
    lines = centre_lines(lit)
    ys, xs = np.nonzero(lit)
    # the o: its height is the x-height, its bottom the baseline
    o = lit[:, 300:320]
    oy = np.nonzero(o.any(1))[0]
    x_height = float(oy.max() - oy.min() + 1)
    base = float(oy.max() + 1)
    width = 2.4          # the tubes' stroke, pixels
    # "rse" in the same hand: large, skeleton, scaled onto the sign
    big = 400
    font = ImageFont.truetype(FONT, big)
    cnv = Image.new('L', (int(big * 2.2), int(big * 1.6)), 0)
    d = ImageDraw.Draw(cnv)
    d.text((20, 20), 'rse', font=font, fill=255)
    # the font's x-height and baseline, from an "o" drawn alone
    oc = Image.new('L', cnv.size, 0)
    ImageDraw.Draw(oc).text((20, 20), 'o', font=font, fill=255)
    oa = np.nonzero(np.array(oc).any(1))[0]
    k = x_height / (oa.max() - oa.min() + 1)
    a = np.array(cnv) > 127
    rse = centre_lines(a, relax=6, min_len=8)
    x0 = np.nonzero(a.any(0))[0].min()
    start = float(xs.max() + 1) + 3.0
    for line in rse:
        lines.append([(start + (x - x0) * k, base + (y - (oa.max() + 1)) * k) for x, y in line])
    data = {'picture': '077_gSEQ3_NEON2.png', 'width': width, 'base': base, 'x_height': x_height,
            'box': [float(xs.min()), float(min(ys.min(), min(p[1] for l in lines for p in l))),
                    float(max(p[0] for l in lines for p in l)), base],
            'lines': [[[round(x, 3), round(y, 3)] for x, y in l] for l in lines]}
    with open(os.path.join(OUT, 'neon.json'), 'w') as f:
        json.dump(data, f)
    b = data['box']
    with open(os.path.join(OUT, 'neon.svg'), 'w') as f:
        paths = ''.join(f'<polyline fill="none" stroke="#ff3aa8" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round" '
                        f'points="{" ".join(f"{x:.2f},{y:.2f}" for x, y in l)}"/>' for l in data['lines'])
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{b[0] - 6} {b[1] - 6} {b[2] - b[0] + 12} {b[3] - b[1] + 18}" '
                f'width="{(b[2] - b[0] + 12) * 5}" height="{(b[3] - b[1] + 18) * 5}"><rect x="-1000" y="-1000" width="3000" height="3000" fill="#100008"/>{paths}</svg>\n')
    print('neon', len(lines), 'lines, x-height', x_height, 'baseline', base, 'box', data['box'])


if __name__ == '__main__':
    main()
