"""Trace the Funcom logo of 1994 (the viking helmet in a blue and red square, FUNCOM under it) into outlines
for blender/build_plaque.py, the way trace.py does the NINJA lettering of Melon.

The picture (raw/funcom/logo_1994.png) is the logo as the company showed it at the start of its Mega Drive
games of 1994, cut out of a still. Four masks, by colour: the blue square, the red corner, the white helmet
(with the pom-pom of its tassel) and the letters. Out: assets/vector/funcom_<part>.json and .svg.

    uv run --with potracer --with pillow --with numpy --with scikit-image python tools/trace/funcom.py
"""
import json
import os

import numpy as np
from PIL import Image

from trace import fair, svg   # noqa: E402  (tools/trace/trace.py)

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PIC = os.path.join(ROOT, 'raw', 'funcom', 'logo_1994.png')
OUT = os.path.join(ROOT, 'assets', 'vector')


def masks():
    im = np.array(Image.open(PIC).convert('RGB')).astype(int)
    r, g, b = im[..., 0], im[..., 1], im[..., 2]
    white = (r > 190) & (g > 190) & (b > 190)
    red = (r > 150) & (g < 130) & (b < 110)
    blue = (b > 110) & (r < 110) & (g < 110)
    bluish = (b - r > 70) & (b - g > 50)
    # the square: the rows and columns where the blue and the red are, above the lettering
    h, w = blue.shape
    top = blue | red
    rows = np.nonzero(top[:, :].sum(1) > w * 0.25)[0]
    y0, y1 = rows.min(), rows[rows < h * 0.75].max()
    cols = np.nonzero(top[y0:y1].sum(0) > (y1 - y0) * 0.25)[0]
    x0, x1 = cols.min(), cols.max()
    box = np.zeros_like(white)
    box[y0:y1 + 1, x0:x1 + 1] = True
    letters = bluish.copy()
    letters[:y1 + 8] = False
    helmet = white & box
    redm = red & box
    # (the red tassel runs through the white of the pom-pom's edge: what is neither white nor blue inside the
    # square is red, so the antialiased rims go to it and nothing is left as a hole)
    redm |= box & ~helmet & ~blue & (r > 120) & (b < 150)
    return {'square': box, 'red': redm, 'helmet': helmet, 'letters': letters}, (int(x0), int(y0), int(x1), int(y1)), (w, h)


def rdp(p, eps):
    """Ramer-Douglas-Peucker on a closed polyline (numpy points): fewer points, corners kept."""
    def run(q):
        if len(q) < 3:
            return q
        a, b = q[0], q[-1]
        d = b - a
        n = np.hypot(*d)
        dist = np.abs(d[0] * (q[:, 1] - a[1]) - d[1] * (q[:, 0] - a[0])) / n if n else np.hypot(*(q - a).T)
        i = int(np.argmax(dist))
        if dist[i] <= eps:
            return np.array([a, b])
        l, r = run(q[:i + 1]), run(q[i:])
        return np.vstack([l[:-1], r])
    k = len(p) // 2
    out = np.vstack([run(p[:k + 1])[:-1], run(np.vstack([p[k:], p[:1]]))[:-1]])
    return out


def thin(paths, eps):
    out = []
    for path in paths:
        q = np.array([path['start']] + [g['end'] for g in path['segments'][:-1]])
        q = rdp(q, eps)
        if len(q) < 3:
            continue
        segs = []
        for i in range(len(q)):
            e = q[(i + 1) % len(q)]
            segs.append({'c': [float((q[i][0] + e[0]) / 2), float((q[i][1] + e[1]) / 2)], 'end': [float(e[0]), float(e[1])]})
        out.append({'start': [float(q[0][0]), float(q[0][1])], 'segments': segs})
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    ms, box, (w, h) = masks()
    colours = {'square': '#0a1fb8', 'red': '#e41e00', 'helmet': '#ffffff', 'letters': '#0a1fb8'}
    for k, m in ms.items():
        paths = thin(fair(m.astype(float), 2, 4.0, corner_deg=62, rounds=160), 0.9)
        with open(os.path.join(OUT, f'funcom_{k}.json'), 'w') as f:
            json.dump({'id': f'funcom_{k}', 'picture': 'raw/funcom/logo_1994.png', 'width': w, 'height': h, 'box': box, 'colour': colours[k], 'paths': paths}, f)
        with open(os.path.join(OUT, f'funcom_{k}.svg'), 'w') as f:
            f.write(svg(paths, w, h, colours[k]))
        print(k, len(paths), 'paths', sum(len(p['segments']) for p in paths), 'segments')
    print('square', box)


if __name__ == '__main__':
    main()
