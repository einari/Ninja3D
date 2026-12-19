#!/usr/bin/env python3
"""What to paint so that a colour comes out on the screen as wanted.

    tools/look/paint.py [--exposure 1.15] [--contrast 1.25] [--sky] '#071f43' ...

The picture goes through Babylon's image processing: to linear light, times the exposure, the standard tone
curve 1 - 2^(-1.59 x), back to gamma, then the contrast curve. A set's colour (a flat material or a texture)
arrives as linear light and is taken for gamma once more on the way, so it is squared twice: an unlit '#3a5a8c'
shows as about '#0a1f44'. `--sky`: for colours given to the stage directly (sky, fog), which are squared once.
Prints, for each colour wanted on the screen, the colour to write (for an unlit material or a fully lit one).
"""
import sys

a = sys.argv[1:]
def opt(name, d):
    if name in a:
        i = a.index(name); v = float(a[i + 1]); del a[i:i + 2]; return v
    return d
E, C = opt('--exposure', 1.0), opt('--contrast', 1.25)
sky = '--sky' in a
a = [x for x in a if x != '--sky']

def screen(g, twice=True):
    lin = g ** 2.2 if twice else g
    lin = (lin ** 2.2) * E
    out = (1 - 2 ** (-1.590579 * lin)) ** (1 / 2.2)
    k = C - 1
    return out + k * (out * out * (3 - 2 * out) - out) if k >= 0 else 0.5 + (out - 0.5) * C

def inverse(t, twice):
    lo, hi = 0.0, 1.0
    for _ in range(40):
        m = (lo + hi) / 2
        if screen(m, twice) < t: lo = m
        else: hi = m
    return (lo + hi) / 2

for h in a:
    rgb = [int(h.lstrip('#')[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    w = [round(inverse(c, not sky) * 255) for c in rgb]
    print(h, '->', '#%02x%02x%02x' % tuple(w))
