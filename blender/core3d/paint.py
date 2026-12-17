"""Tiny numpy rasterizer for procedural textures (faces, clothes, level surfaces).

Coordinates are UV (0..1, v up).  Shapes are anti-aliased by supersampling.
"""
from __future__ import annotations

import math

import numpy as np


def rgb(h):
    if isinstance(h, (tuple, list, np.ndarray)):
        return np.array(h[:3], dtype=np.float32)
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float32)


def mix(a, b, t):
    return rgb(a) * (1 - t) + rgb(b) * t


class Canvas:
    def __init__(self, w, h=None, color='#808080', ss=2):
        h = h or w
        self.w, self.h, self.ss = w, h, ss
        W, H = w * ss, h * ss
        self.c = np.zeros((H, W, 3), dtype=np.float32)
        self.c[:] = rgb(color)
        xs = (np.arange(W) + 0.5) / W
        ys = 1.0 - (np.arange(H) + 0.5) / H
        self.U, self.V = np.meshgrid(xs, ys)

    # --- primitives -----------------------------------------------------
    def blend(self, mask, color, alpha=1.0):
        m = np.clip(mask, 0, 1)[..., None] * alpha
        if isinstance(color, np.ndarray) and color.ndim == 3:
            self.c = self.c * (1 - m) + color * m
        else:
            self.c = self.c * (1 - m) + rgb(color) * m

    def ellipse_mask(self, c, r, rot=0.0, soft=0.0):
        a = math.radians(rot)
        du, dv = self.U - c[0], self.V - c[1]
        x = du * math.cos(a) + dv * math.sin(a)
        y = -du * math.sin(a) + dv * math.cos(a)
        d = np.sqrt((x / r[0]) ** 2 + (y / r[1]) ** 2)
        if soft:
            return np.clip((1 - d) / soft, 0, 1)
        return (d <= 1).astype(np.float32)

    def ellipse(self, c, r, color, rot=0.0, soft=0.0, alpha=1.0):
        self.blend(self.ellipse_mask(c, r, rot, soft), color, alpha)

    def poly_mask(self, pts):
        x, y = self.U, self.V
        inside = np.zeros_like(x, dtype=bool)
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if y1 == y2:
                continue
            cond = ((y1 > y) != (y2 > y))
            xi = (x2 - x1) * (y - y1) / (y2 - y1) + x1
            inside ^= cond & (x < xi)
        return inside.astype(np.float32)

    def poly(self, pts, color, alpha=1.0):
        self.blend(self.poly_mask(pts), color, alpha)

    def line_mask(self, pts, width, taper=None):
        best = np.full(self.U.shape, 1e9, dtype=np.float32)
        wmap = np.full(self.U.shape, width, dtype=np.float32)
        n = len(pts) - 1
        for i in range(n):
            (x1, y1), (x2, y2) = pts[i], pts[i + 1]
            dx, dy = x2 - x1, y2 - y1
            L2 = max(dx * dx + dy * dy, 1e-12)
            t = np.clip(((self.U - x1) * dx + (self.V - y1) * dy) / L2, 0, 1)
            d = np.hypot(self.U - (x1 + t * dx), self.V - (y1 + t * dy))
            upd = d < best
            best = np.where(upd, d, best)
            if taper:
                g = (i + t) / n
                wmap = np.where(upd, width * (taper[0] + (taper[1] - taper[0]) * g), wmap)
        return (best <= wmap / 2).astype(np.float32)

    def line(self, pts, width, color, alpha=1.0, taper=None):
        self.blend(self.line_mask(pts, width, taper), color, alpha)

    def rect(self, x0, y0, x1, y1, color, alpha=1.0):
        m = ((self.U >= x0) & (self.U <= x1) & (self.V >= y0) & (self.V <= y1)).astype(np.float32)
        self.blend(m, color, alpha)

    def gradient(self, color, f, alpha=1.0):
        """Blend ``color`` with a per-pixel weight f(U, V)."""
        self.blend(f(self.U, self.V), color, alpha)

    def noise(self, amount=0.05, scale=1, seed=1):
        rng = np.random.default_rng(seed)
        H, W = self.c.shape[:2]
        n = rng.random((H // scale + 1, W // scale + 1)).astype(np.float32)
        n = np.kron(n, np.ones((scale, scale), dtype=np.float32))[:H, :W]
        self.c *= (1 - amount + 2 * amount * n)[..., None]

    def value_noise(self, freq=8, seed=1, octaves=3):
        """Smooth tileable value noise in 0..1 (same size as the canvas)."""
        rng = np.random.default_rng(seed)
        out = np.zeros(self.U.shape, dtype=np.float32)
        amp, tot = 1.0, 0.0
        for o in range(octaves):
            f = freq * (2 ** o)
            g = rng.random((f, f)).astype(np.float32)
            x = self.U * f
            y = self.V * f
            x0 = np.floor(x).astype(int) % f
            y0 = np.floor(y).astype(int) % f
            x1, y1 = (x0 + 1) % f, (y0 + 1) % f
            fx = x - np.floor(x)
            fy = y - np.floor(y)
            fx = fx * fx * (3 - 2 * fx)
            fy = fy * fy * (3 - 2 * fy)
            v = (g[y0, x0] * (1 - fx) + g[y0, x1] * fx) * (1 - fy) + (g[y1, x0] * (1 - fx) + g[y1, x1] * fx) * fy
            out += v * amp
            tot += amp
            amp *= 0.5
        return out / tot

    # --- output -----------------------------------------------------------
    def pixels(self):
        ss = self.ss
        H, W = self.h, self.w
        c = self.c.reshape(H, ss, W, ss, 3).mean(axis=(1, 3))
        return np.clip(c, 0, 1)

    def to_image(self, name):
        import bpy
        px = self.pixels()[::-1]  # blender images start at the bottom row
        img = bpy.data.images.new(name, self.w, self.h, alpha=False)
        rgba = np.ones((self.h, self.w, 4), dtype=np.float32)
        rgba[..., :3] = px
        img.pixels.foreach_set(rgba.ravel())
        img.pack()
        return img

    def save_png(self, path):
        """Write a PNG without Blender (used by tests / previews)."""
        import struct
        import zlib
        px = (self.pixels() * 255 + 0.5).astype(np.uint8)
        raw = b''.join(b'\x00' + px[y].tobytes() for y in range(self.h))

        def chunk(t, d):
            return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
        with open(path, 'wb') as f:
            f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', self.w, self.h, 8, 2, 0, 0, 0))
                    + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))


# ---------------------------------------------------------------------------
# Faces
# ---------------------------------------------------------------------------

FACE_DEFAULTS = dict(
    skin='#c98a5e', shade='#8f5a3a', line='#2a1410',
    eye_y=0.52, eye_dx=0.17, eye_w=0.085, eye_h=0.032, eye_tilt=-8.0, eye_white='#f4efe6', iris='#2a2018',
    iris_r=0.6, highlight=True,
    brow='#1a1418', brow_y=0.6, brow_w=0.11, brow_t=0.03, brow_tilt=-14.0, brow_gap=0.0,
    mouth_y=0.27, mouth_w=0.12, mouth_open=0.0, mouth_color='#5a2020', teeth=False, lip='#9a5040', frown=0.01,
    nose_y=0.38, nose=True,
    beard=None, beard_color='#1a1010', beard_top=0.33, stubble=False,
    extra=None,
)


def face_texture(name, size=256, **kw):
    """Paint a 90s-manga style face.  The texture maps the front of the head:
    u = 0.5 is the middle of the face, v = 0.5 the eye line (roughly)."""
    p = dict(FACE_DEFAULTS)
    p.update(kw)
    cv = Canvas(size, size, p['skin'], ss=3)
    sk = rgb(p['skin'])
    shade = rgb(p['shade'])
    # soft shading towards the sides and under the jaw
    cv.gradient(shade, lambda U, V: np.clip((np.abs(U - 0.5) - 0.28) / 0.22, 0, 1) * 0.55)
    cv.gradient(shade, lambda U, V: np.clip((0.16 - V) / 0.16, 0, 1) * 0.5)
    cv.gradient(shade, lambda U, V: np.clip(1 - np.hypot((U - 0.5) / 0.05, (V - p['nose_y'] + 0.02) / 0.03), 0, 1) * 0.35)
    if p['stubble']:
        cv.gradient(p['beard_color'], lambda U, V: np.clip((p['beard_top'] - V) / 0.08, 0, 1) * (np.abs(U - 0.5) < 0.3) * 0.35)
    # beard
    if p['beard']:
        bt = p['beard_top']
        if p['beard'] == 'full':
            pts = [(0.14, bt + 0.12), (0.2, bt), (0.32, bt - 0.04), (0.5, bt - 0.02), (0.68, bt - 0.04), (0.8, bt), (0.86, bt + 0.12),
                   (0.92, 0.1), (0.7, 0.0), (0.3, 0.0), (0.08, 0.1)]
        elif p['beard'] == 'goatee':
            pts = [(0.36, bt - 0.02), (0.5, bt + 0.005), (0.64, bt - 0.02), (0.62, 0.08), (0.5, 0.02), (0.38, 0.08)]
        else:  # chin strap
            pts = [(0.12, bt + 0.15), (0.2, 0.12), (0.4, 0.1), (0.5, 0.11), (0.6, 0.1), (0.8, 0.12), (0.88, bt + 0.15),
                   (0.94, 0.1), (0.7, 0.0), (0.3, 0.0), (0.06, 0.1)]
        cv.poly(pts, p['beard_color'])
        cv.noise(0.0)
    # nose: a little shadow line and nostrils
    if p['nose']:
        ny = p['nose_y']
        cv.line([(0.5 - 0.012, ny + 0.1), (0.5 - 0.02, ny + 0.02), (0.5 - 0.005, ny - 0.005)], 0.008, p['line'], alpha=0.35)
        for s in (-1, 1):
            cv.ellipse((0.5 + s * 0.025, ny - 0.012), (0.011, 0.006), p['line'], alpha=0.6)
    # mouth
    my, mw = p['mouth_y'], p['mouth_w']
    if p['mouth_open'] > 0:
        oh = p['mouth_open']
        cv.ellipse((0.5, my - oh * 0.4), (mw * 0.55, oh * 0.6), p['mouth_color'])
        if p['teeth']:
            cv.ellipse((0.5, my - oh * 0.05), (mw * 0.45, oh * 0.18), '#f0ece0')
        cv.ellipse((0.5, my - oh * 0.4), (mw * 0.55, oh * 0.6), p['line'], alpha=0.0)
    cv.line([(0.5 - mw / 2, my - p['frown']), (0.5 - mw / 4, my), (0.5 + mw / 4, my), (0.5 + mw / 2, my - p['frown'])], 0.012, p['line'], alpha=0.85)
    cv.line([(0.5 - mw / 4, my - 0.03), (0.5 + mw / 4, my - 0.03)], 0.01, p['lip'], alpha=0.4)
    # eyes
    for s in (-1, 1):
        cx = 0.5 + s * p['eye_dx']
        cy = p['eye_y']
        w, h = p['eye_w'], p['eye_h']
        tilt = p['eye_tilt'] * s
        a = math.radians(tilt)

        def R(x, y):
            return (cx + x * math.cos(a) * s - y * math.sin(a), cy + x * math.sin(a) * s + y * math.cos(a))
        outline = [R(-w, 0.0), R(-w * 0.5, h), R(w * 0.4, h * 1.05), R(w, h * 0.2), R(w * 0.6, -h * 0.7), R(-w * 0.3, -h * 0.8)]
        cv.poly(outline, p['eye_white'])
        cv.ellipse(R(0.0, 0.0), (h * p['iris_r'] * 1.25, h * 1.0), p['iris'])
        if p['highlight']:
            cv.ellipse(R(-w * 0.15, h * 0.35), (h * 0.25, h * 0.25), '#ffffff', alpha=0.9)
        # upper lid (thick) and lower lid line
        cv.line([R(-w * 1.05, -h * 0.05), R(-w * 0.5, h * 1.05), R(w * 0.4, h * 1.1), R(w * 1.05, h * 0.15)], 0.016, p['line'])
        cv.line([R(-w * 0.3, -h * 0.85), R(w * 0.6, -h * 0.75), R(w * 0.95, h * 0.1)], 0.007, p['line'], alpha=0.7)
        # brow
        if not p['brow'] or not p['brow_t']:
            continue
        by = p['brow_y']
        bw = p['brow_w']
        bt = math.radians(p['brow_tilt'])
        inner = (0.5 + s * (p['eye_dx'] - bw * 0.75 + p['brow_gap']), by - math.sin(bt) * bw * 0.6)
        outer = (0.5 + s * (p['eye_dx'] + bw * 0.85), by + math.sin(bt) * bw * 0.6)
        cv.line([inner, ((inner[0] + outer[0]) / 2, (inner[1] + outer[1]) / 2 + 0.01), outer], p['brow_t'], p['brow'], taper=(1.0, 0.45))
    if p['extra']:
        p['extra'](cv)
    return cv.to_image(name)
