"""Trace the hand-drawn lettering of 1996 into smooth vector outlines (Bezier curves), for Blender to extrude.

The NINJA logos are lettering, not a font: Melon drew them. Their outlines are traced with potrace from a
mask of their colour, upsampled and smoothed first so the curves follow the drawn shape and not its
pixel steps. Out come assets/vector/<id>.svg (to look at, to open in an editor) and <id>.json (for
blender/build_logo.py): closed paths of corner and curve segments, in pixels of the picture, y down.

    uv run --with potracer --with pillow --with numpy python tools/trace/trace.py
"""
import json
import os

import numpy as np
import potrace
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PICS = os.path.join(ROOT, 'raw', 'pictures')
OUT = os.path.join(ROOT, 'assets', 'vector')

# id: (picture, colours that belong to it, rows to keep (y0, y1) or None, upsampling, smoothing radius)
JOBS = {
    'ninja': ('027_gSEQ2_LOGO.png', ['#a70000'], None, 8, 5.0),
    'credits_ninja': ('346_gCREDITSLOGO.png', ['#ffffff'], (40, 136), 6, 3.5),
}
# The 2 of the NINJA 2 logo is painted on in eight strokes (aSEQ2_LOGO); each is traced. The last, whole,
# is also the grey 2 behind the credits' NINJA (blender/build_logo.py fits it to where that one is).
for k in range(8):
    JOBS[f'two{k}'] = (f'{19 + k:03d}_aSEQ2_LOGO{"-" + str(k) if k else ""}.png', None, None, 8, 5.0)


def mask(pic, colours, rows):
    im = np.array(Image.open(os.path.join(PICS, pic)).convert('RGB')).astype(int)
    m = np.zeros(im.shape[:2], bool)
    if colours is None:
        return im.sum(2) > 24
    for c in colours:
        rgb = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
        m |= np.abs(im - rgb).sum(2) < 12
    if rows:
        m[:rows[0]] = False
        m[rows[1]:] = False
    return m


def trace(m, up, blur):
    h, w = m.shape
    big = Image.fromarray((m * 255).astype(np.uint8)).resize((w * up, h * up), Image.BICUBIC)
    big = big.filter(ImageFilter.GaussianBlur(blur))
    b = np.array(big) > 127
    paths = potrace.Bitmap(~b).trace(  # (potracer inverts: dark is ink)
        turdsize=up * up * 2, alphamax=1.1, opticurve=True, opttolerance=0.4)
    out = []
    for curve in paths:
        segs = []
        for s in curve.segments:
            if s.is_corner:
                segs.append({'c': [s.c.x / up, s.c.y / up], 'end': [s.end_point.x / up, s.end_point.y / up]})
            else:
                segs.append({'c1': [s.c1.x / up, s.c1.y / up], 'c2': [s.c2.x / up, s.c2.y / up],
                             'end': [s.end_point.x / up, s.end_point.y / up]})
        out.append({'start': [curve.start_point.x / up, curve.start_point.y / up], 'segments': segs})
    return out


def svg(paths, w, h, colour):
    d = []
    for p in paths:
        x, y = p['start']
        s = f'M{x:.2f},{y:.2f}'
        for g in p['segments']:
            if 'c' in g:
                s += ' L{:.2f},{:.2f} L{:.2f},{:.2f}'.format(*g['c'], *g['end'])
            else:
                s += ' C{:.2f},{:.2f} {:.2f},{:.2f} {:.2f},{:.2f}'.format(*g['c1'], *g['c2'], *g['end'])
        d.append(s + ' Z')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w * 3}" height="{h * 3}">'
            f'<rect width="100%" height="100%" fill="#000"/><path fill="{colour}" fill-rule="evenodd" d="{" ".join(d)}"/></svg>\n')


def parse(d):
    """The small SVG path language of TWO (M, C, L, Z, absolute) into the JSON paths."""
    import re
    tok = re.findall(r'[MCLZ]|-?[0-9.]+', d)
    i, path, cur = 0, None, None
    out = []
    while i < len(tok):
        t = tok[i]
        if t == 'M':
            cur = [float(tok[i + 1]), float(tok[i + 2])]
            path = {'start': cur, 'segments': []}
            i += 3
        elif t == 'C':
            v = [float(x) for x in tok[i + 1:i + 7]]
            path['segments'].append({'c1': v[0:2], 'c2': v[2:4], 'end': v[4:6]})
            i += 7
        elif t == 'L':
            v = [float(x) for x in tok[i + 1:i + 3]]
            mid = [(path['segments'][-1]['end'][0] + v[0]) / 2, (path['segments'][-1]['end'][1] + v[1]) / 2] if path['segments'] else v
            path['segments'].append({'c': mid, 'end': v})
            i += 3
        elif t == 'Z':
            out.append(path)
            i += 1
    return out


def main():
    os.makedirs(OUT, exist_ok=True)

    for job, (pic, colours, rows, up, blur) in JOBS.items():
        m = mask(pic, colours, rows)
        paths = trace(m, up, blur)
        h, w = m.shape
        with open(os.path.join(OUT, f'{job}.json'), 'w') as f:
            json.dump({'id': job, 'picture': pic, 'width': w, 'height': h, 'colour': (colours or ['#6a0000'])[0], 'paths': paths}, f)
        with open(os.path.join(OUT, f'{job}.svg'), 'w') as f:
            f.write(svg(paths, w, h, (colours or ['#6a0000'])[0]))
        print(job, len(paths), 'paths', sum(len(p['segments']) for p in paths), 'segments')


if __name__ == '__main__':
    main()
