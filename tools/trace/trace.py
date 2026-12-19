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
    # the NINJA of the logo: the same drawing is in the credits' logo (pixel for pixel the same size, rendered
    # apart): both are read, and where they differ the line runs between them (see `ninja_mask`)
    'ninja': ('027_gSEQ2_LOGO.png', ['#a70000'], None, 8, 4.0),
    # the 2: one brush stroke, painted on in seven pictures (aSEQ2_LOGO-1..7); the outline is the last one's,
    # how far along the stroke each point is comes from the picture it first appears in (`two_order`)
    'two': ('026_aSEQ2_LOGO-7.png', None, None, 8, 5.0),
    # THE YEAR IS 2035A.D.: lettering drawn with a rough brush two or three pixels wide
    'year2035': ('345_g2035.png', None, None, 8, 3.0),
}
# how much the outline is smoothed (rounds of `fair`): the small letters of 2035 less
ROUNDS = {'year2035': 30}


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


def ninja_mask():
    """Coverage of the NINJA from both pictures that have it, the credits' one moved onto the logo's."""
    a = mask('027_gSEQ2_LOGO.png', ['#a70000'], None).astype(float)
    b = mask('346_gCREDITSLOGO.png', ['#ffffff'], (40, 137)).astype(float)
    ya, xa = [v.min() for v in np.nonzero(a)]
    yb, xb = [v.min() for v in np.nonzero(b)]
    out = np.zeros_like(a)
    h, w = a.shape
    sub = b[yb:yb + h - ya, xb:xb + w - xa]
    out[ya:ya + sub.shape[0], xa:xa + sub.shape[1]] = sub
    return (a + out) / 2


def two_order(up=4):
    """How far along the brush stroke of the 2 each point is, 0..7: the picture it first shows in, and
    within that picture the distance (along the stroke, through the paint) from where the last one ended.
    Saved as a 16-bit picture at `up` times the picture's size, value = order / 7 * 65535 (0 = no paint)."""
    from collections import deque
    frames = [mask(f'{19 + k:03d}_aSEQ2_LOGO-{k}.png', None, None) for k in range(1, 8)]
    h, w = frames[0].shape

    def big(m):
        im = Image.fromarray((m * 255).astype(np.uint8)).resize((w * up, h * up), Image.BICUBIC)
        return np.array(im.filter(ImageFilter.GaussianBlur(up * 0.6))) > 127

    F = [big(m) for m in frames]
    order = np.full(F[0].shape, -1.0)
    done = np.zeros(F[0].shape, bool)
    for k, m in enumerate(F):
        new = m & ~done
        if not new.any():
            continue
        # walk through the new paint from the old (or, the first time, from its leftmost point: the tip)
        dist = np.full(m.shape, -1.0)
        q = deque()
        if done.any():
            ys, xs = np.nonzero(new)
            for y, x in zip(ys, xs):
                if done[max(0, y - 1):y + 2, max(0, x - 1):x + 2].any():
                    dist[y, x] = 0
                    q.append((y, x))
        else:
            ys, xs = np.nonzero(new)
            i = np.argmin(xs)
            dist[ys[i], xs[i]] = 0
            q.append((ys[i], xs[i]))
        while q:
            y, x = q.popleft()
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                yy, xx = y + dy, x + dx
                if 0 <= yy < m.shape[0] and 0 <= xx < m.shape[1] and new[yy, xx] and dist[yy, xx] < 0:
                    dist[yy, xx] = dist[y, x] + 1
                    q.append((yy, xx))
        reach = dist.max()
        sel = new & (dist >= 0)
        order[sel] = k + dist[sel] / max(1.0, reach)
        done |= m
    v = np.where(order >= 0, np.clip(order / 7, 0, 1) * 65534 + 1, 0).astype(np.uint16)
    Image.fromarray(v).save(os.path.join(OUT, 'two_order.png'))
    print('two_order', v.shape, 'painted', (order >= 0).sum())


def trace(m, up, blur):
    h, w = m.shape
    big = Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8)).resize((w * up, h * up), Image.BICUBIC)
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


def fair(m, up, blur, corner_deg=65.0, rounds=110):
    """The outline of a coverage picture with its pixel noise faired out and its corners kept (as CORE 3D's
    logo was traced): the coverage is enlarged smoothly, the line through its middle is followed with
    marching squares, every point where it turns more than `corner_deg` within a pixel is pinned, and the
    rest is smoothed along the line by about 1.5 pixels. Out: closed polylines in picture pixels, as paths of
    straight segments."""
    from skimage.measure import find_contours
    h, w = m.shape
    big = Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8)).resize((w * up, h * up), Image.BICUBIC)
    big = np.array(big.filter(ImageFilter.GaussianBlur(blur)), float)
    big = np.pad(big, 1)
    out = []
    for c in find_contours(big, 127.5):
        p = (c[:, ::-1] - 1 + 0.5) / up                  # (x, y) in picture pixels
        if len(p) < 8:
            continue
        # even spacing of a fifth of a pixel
        seg = np.linalg.norm(np.diff(p, axis=0), axis=1)
        s = np.concatenate([[0], np.cumsum(seg)])
        if s[-1] < 3:
            continue
        n = max(12, int(s[-1] / 0.2))
        t = np.linspace(0, s[-1], n, endpoint=False)
        p = np.stack([np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])], 1)
        # corners: the turn over a pixel either side
        k = 8
        a = p - np.roll(p, k, 0)
        b = np.roll(p, -k, 0) - p
        ang = np.degrees(np.arccos(np.clip((a * b).sum(1) / (np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1) + 1e-9), -1, 1)))
        pin = (ang > corner_deg) & (ang >= np.roll(ang, 1)) & (ang >= np.roll(ang, -1))
        # a Gaussian of `sigma` pixels along the line (rounds of half a Laplacian step), pinned at corners:
        # a stair of pixels three to five pixels long goes, a drawn curve of more than that stays
        for _ in range(rounds):
            lap = (np.roll(p, 1, 0) + np.roll(p, -1, 0)) / 2 - p
            p = p + 0.5 * lap * (~pin)[:, None]
        # fewer points where it is straight
        keep = [0]
        for i in range(1, n):
            a0 = p[keep[-1]]
            j = i + 1 if i + 1 < n else 0
            d = p[j] - a0
            L = np.linalg.norm(d) + 1e-9
            # drop i when the chord from the last kept to the next stays within 0.05 px of it
            if not pin[i] and abs(d[0] * (p[i] - a0)[1] - d[1] * (p[i] - a0)[0]) / L < 0.05 and np.linalg.norm(p[i] - a0) < 4.0:
                continue
            keep.append(i)
        q = p[keep]
        segs = []
        for i in range(len(q)):
            e = q[(i + 1) % len(q)]
            segs.append({'c': [float((q[i][0] + e[0]) / 2), float((q[i][1] + e[1]) / 2)], 'end': [float(e[0]), float(e[1])]})
        out.append({'start': [float(q[0][0]), float(q[0][1])], 'segments': segs})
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
        m = ninja_mask() if job == 'ninja' else mask(pic, colours, rows)
        paths = fair(m, up, blur, rounds=ROUNDS.get(job, 110))
        h, w = m.shape
        with open(os.path.join(OUT, f'{job}.json'), 'w') as f:
            json.dump({'id': job, 'picture': pic, 'width': w, 'height': h, 'colour': (colours or ['#6a0000'])[0], 'paths': paths}, f)
        with open(os.path.join(OUT, f'{job}.svg'), 'w') as f:
            f.write(svg(paths, w, h, (colours or ['#6a0000'])[0]))
        print(job, len(paths), 'paths', sum(len(p['segments']) for p in paths), 'segments')
    two_order()


if __name__ == '__main__':
    main()
