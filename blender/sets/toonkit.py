"""The cel-shaded set kit: flat colours from the paintings of 1996, soft painted mottling, modelled skies.

The sets of the first version wore CORE 3D's photographic textures (grime, stains, masonry); under cel
shading they looked like dirty plastic. The paintings of 1996 are airbrushed: big flat areas of one hue,
soft gradients, a few strokes of detail, dark edges. So are these materials: a base colour picked from
the painting, a low-contrast mottle at the scale of a brush, and the shape and the light doing the rest.
"""
import math
import random

import bmesh
import bpy
import numpy as np
from mathutils import Vector


def rgb(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)])


def to_linear(c):
    c = np.asarray(c, dtype=np.float64)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def image(name, arr):
    """An sRGB float image (h, w, 3|4), origin bottom left as Blender has it, packed into the .blend."""
    h, w = arr.shape[:2]
    if arr.shape[2] == 3:
        arr = np.concatenate([arr, np.ones((h, w, 1))], axis=2)
    img = bpy.data.images.new(name, w, h, alpha=True)
    img.colorspace_settings.name = 'sRGB'
    img.pixels.foreach_set(np.clip(arr, 0, 1).astype(np.float32).ravel())
    img.pack()
    return img


def noise(w, h, scale, seed, octaves=4):
    """Smooth value noise in 0..1, tileable, `scale` cells across at the coarsest octave."""
    rnd = np.random.default_rng(seed)
    out = np.zeros((h, w))
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        n = int(scale * 2 ** o)
        g = rnd.random((n, n))
        ys = np.linspace(0, n, h, endpoint=False)
        xs = np.linspace(0, n, w, endpoint=False)
        y0 = np.floor(ys).astype(int)
        x0 = np.floor(xs).astype(int)
        fy = (ys - y0)[:, None]
        fx = (xs - x0)[None, :]
        fy = fy * fy * (3 - 2 * fy)
        fx = fx * fx * (3 - 2 * fx)
        a = g[y0 % n][:, x0 % n]
        b = g[y0 % n][:, (x0 + 1) % n]
        c = g[(y0 + 1) % n][:, x0 % n]
        d = g[(y0 + 1) % n][:, (x0 + 1) % n]
        out += amp * ((a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy)
        tot += amp
        amp *= 0.5
    return out / tot


def mottle(name, base, dark=None, light=None, size=256, scale=3, seed=1, amount=0.5, streaks=0.0, posterize=0):
    """An airbrushed surface: base colour, darker and lighter clouds of paint, optional vertical streaks
    (rain on render), optionally posterized to a few tones as the 1996 palette is."""
    b = rgb(base)
    d = rgb(dark) if dark else b * 0.7
    l = rgb(light) if light else np.minimum(1, b * 1.25 + 0.02)
    n = noise(size, size, scale, seed)
    n = (n - n.mean()) / (n.std() + 1e-6) * 0.5 * amount
    if streaks:
        s = noise(size, 1, scale * 6, seed + 9, 2)[0]
        v = noise(size, size, scale * 2, seed + 4, 2)
        n -= streaks * np.clip(s[None, :] * 1.6 - 0.9, 0, 1) * v
    if posterize:
        n = np.round(n * posterize) / posterize
    # (never past the dark or the light tone: the streaks ran far below the dark one, where the red of a dark
    # blue-grey is used up first - the walls had teal-green blotches like camouflage)
    t = np.clip(n[..., None], -0.5, 0.5)
    col = np.where(t < 0, b + (b - d) * t * 2, b + (l - b) * t * 2)
    return image(name, col)


def flat(E, name, color, unlit=False, double=False):
    return E.mat(name, color=color, roughness=1.0, unlit=unlit, double_sided=double)


def painted(E, name, base, tile=2.0, unlit=False, **kw):
    """``unlit``: the paint's own colours on the screen whatever the light (far ground, far towers: what a
    painting of 1996 gives one flat tone)"""
    img = mottle('t_' + name, base, **kw)
    m = E.mat(name, color='#ffffff', image=img, tile=tile, roughness=1.0, unlit=unlit)
    tex = next(n for n in E.mats[name][0].node_tree.nodes if n.type == 'TEX_IMAGE')
    tex.interpolation = 'Linear'
    return m


def gradient(name, stops, h=256):
    """A vertical gradient image (stops: [(0..1 from bottom, hex)])."""
    ys = np.linspace(0, 1, h)
    col = np.zeros((h, 4, 3))
    for k in range(3):
        col[:, :, k] = np.interp(ys, [s for s, _ in stops], [rgb(c)[k] for _, c in stops])[:, None]
    return image(name, col)


def obj(E, name, bm, mat, smooth=True):
    """A bmesh as its own object (not merged), with a material of E."""
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    me.materials.append(E.mats[mat][0])
    for p in me.polygons:
        p.use_smooth = smooth
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    E.extra.append(ob)
    return ob


def sky_dome(E, name, stops, radius=3000.0, segs=48, rings=16, low=-0.15):
    """A dome round the origin, unlit, a gradient from the horizon up (stops over elevation 0..1)."""
    img = gradient('t_' + name, stops)
    E.mat(name, color='#ffffff', image=img, unlit=True, double_sided=True)
    tex = next(n for n in E.mats[name][0].node_tree.nodes if n.type == 'TEX_IMAGE')
    tex.interpolation = 'Linear'
    tex.extension = 'EXTEND'
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    grid = []
    for j in range(rings + 1):
        e = low + (math.pi / 2 - low) * j / rings
        row = []
        for i in range(segs + 1):
            a = 2 * math.pi * i / segs
            row.append(bm.verts.new((radius * math.cos(e) * math.cos(a), radius * math.cos(e) * math.sin(a), radius * math.sin(e))))
        grid.append(row)
    for j in range(rings):
        for i in range(segs):
            f = bm.faces.new((grid[j][i], grid[j + 1][i], grid[j + 1][i + 1], grid[j][i + 1]))
            for l, (u, v) in zip(f.loops, ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))):
                l[uvl].uv = (u / segs, max(0.0, v / rings))
    return obj(E, name, bm, name)


def metaballs(E, name, balls, mat, resolution=1.0, threshold=0.6, decimate=0.5):
    """Soft blobs merged into one surface (clouds, smoke, splashes): balls = [(x, y, z, r, (sx, sy, sz))]."""
    mb = bpy.data.metaballs.new(name)
    mb.resolution = resolution
    mb.render_resolution = resolution
    mb.threshold = threshold
    for (x, y, z, r, s) in balls:
        el = mb.elements.new(type='ELLIPSOID')
        el.co = (x, y, z)
        el.radius = r
        el.size_x, el.size_y, el.size_z = s
        el.stiffness = 2.0
    ob = bpy.data.objects.new(name, mb)
    bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bpy.data.objects.remove(ob)
    bpy.data.metaballs.remove(mb)
    out = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(out)
    if decimate < 1:
        mod = out.modifiers.new('dec', 'DECIMATE')
        mod.ratio = decimate
        dg = bpy.context.evaluated_depsgraph_get()
        me2 = bpy.data.meshes.new_from_object(out.evaluated_get(dg))
        out.modifiers.clear()
        out.data = me2
    me = out.data
    me.materials.clear()
    me.materials.append(E.mats[mat][0])
    for p in me.polygons:
        p.use_smooth = True
    # planar UVs from above (for a mottle)
    if not me.uv_layers:
        me.uv_layers.new(name='UVMap')
    uv = me.uv_layers[0].data
    for p in me.polygons:
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv[li].uv = (co.x / 60.0, (co.y + co.z) / 60.0)
    E.extra.append(out)
    return out


def rock(E, c, size, mat, rnd, n=18, flat_top=0.0):
    """A boulder with a few big planes, as painted rocks are: a convex hull of jittered points."""
    from core3d import masonry as B
    B.boulder(E, c, size, mat, rnd, n=n)


def windows(E, mat_lit, x0, x1, z0, z1, y, rnd, cols, rows, lit=0.12, w=0.5, h=0.7, face=-1, axis='x'):
    """Lit windows on a facade (only the lit ones are geometry: small unlit quads just off the wall)."""
    for i in range(cols):
        for j in range(rows):
            if rnd.random() > lit:
                continue
            u = x0 + (x1 - x0) * (i + 0.5) / cols
            v = z0 + (z1 - z0) * (j + 0.5) / rows
            if axis == 'x':
                pts = [(u - w / 2, y + face * 0.02, v - h / 2), (u + w / 2, y + face * 0.02, v - h / 2),
                       (u + w / 2, y + face * 0.02, v + h / 2), (u - w / 2, y + face * 0.02, v + h / 2)]
            else:
                pts = [(y + face * 0.02, u - w / 2, v - h / 2), (y + face * 0.02, u + w / 2, v - h / 2),
                       (y + face * 0.02, u + w / 2, v + h / 2), (y + face * 0.02, u - w / 2, v + h / 2)]
            E.quad(pts, mat_lit, double=True)


def warped(w, h, scale, seed, warp=1.5, octaves=5):
    """Domain-warped noise: swirls and curls, as airbrushed clouds are."""
    a = noise(w, h, scale, seed, octaves)
    b = noise(w, h, scale, seed + 1, octaves)
    ys, xs = np.mgrid[0:h, 0:w]
    xs = ((xs + (a - 0.5) * warp * w / scale) % w).astype(int)
    ys = np.clip(ys + (b - 0.5) * warp * h / scale, 0, h - 1).astype(int)
    c = noise(w, h, scale * 1.6, seed + 2, octaves)
    return c[ys, xs]


def sky_uv(me, origin=(0.0, 0.0, 0.0), az0=0.0, az1=360.0, el0=0.0, el1=40.0):
    """UVs by direction from a point: u along the azimuth, v up the elevation (degrees)."""
    if not me.uv_layers:
        me.uv_layers.new(name='UVMap')
    uv = me.uv_layers[0].data
    ox, oy, oz = origin
    for p in me.polygons:
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            az = math.degrees(math.atan2(co.y - oy, co.x - ox)) % 360
            el = math.degrees(math.atan2(co.z - oz, math.hypot(co.x - ox, co.y - oy)))
            uv[li].uv = ((az - az0) / (az1 - az0), (el - el0) / (el1 - el0))


def blocks(name, tones, mortar, size=512, rows=6, cols=3, seed=1, line=3, mottle_amt=0.25, edge=None):
    """Big dressed stones as painted: each a flat tone (from `tones`), a soft mottle, dark mortar lines,
    a lighter top edge (moonlight from above) - as the alley walls of 1996 are drawn."""
    rnd = np.random.default_rng(seed)
    T = np.array([rgb(t) for t in tones])
    out = np.zeros((size, size, 3))
    bh = size // rows
    n = noise(size, size, 6, seed + 3)
    for r in range(rows):
        off = rnd.integers(0, size // cols) if r % 2 else 0
        bw = size // cols
        for c in range(-1, cols + 1):
            x0 = c * bw + off
            col = T[rnd.integers(0, len(T))]
            xs = np.arange(max(0, x0), min(size, x0 + bw))
            if len(xs) == 0:
                continue
            out[r * bh:(r + 1) * bh, xs] = col
            if edge:
                out[r * bh + line:r * bh + line + 2, xs] = rgb(edge)
    out *= (1 + (n[..., None] - 0.5) * mottle_amt)
    m = rgb(mortar)
    for r in range(rows + 1):
        out[max(0, r * bh - line // 2):r * bh + (line + 1) // 2] = m
    for r in range(rows):
        off = np.random.default_rng(seed + r).integers(0, size // cols) if r % 2 else 0
    # vertical joints (recomputed with the same offsets)
    rnd = np.random.default_rng(seed)
    for r in range(rows):
        off = rnd.integers(0, size // cols) if r % 2 else 0
        for c in range(-1, cols + 1):
            rnd.integers(0, len(T))
            x = c * (size // cols) + off
            if 0 <= x < size:
                out[r * bh:(r + 1) * bh, max(0, x - line // 2):x + (line + 1) // 2] = m
    return image(name, np.clip(out, 0, 1))


def toon_kit(E):
    """The kit's materials (sets/kit.py names) as painted, flat, in the palette of the alley of 1996."""
    def tex(name, img, tile):
        E.mat(name, color='#ffffff', image=img, tile=tile, roughness=1.0)
        n = next(n for n in E.mats[name][0].node_tree.nodes if n.type == 'TEX_IMAGE')
        n.interpolation = 'Linear'
    # (written as tools/look/paint.py gives them for the colours wanted on the screen: a dark colour that is not
    # nearly grey loses its red on the way and shows as teal)
    # (measured against gSEQ4/6/8/9: the walls are the darkest thing, #0f1323 with #000017 shadows; the ground and
    # the dressed stone the lightest, #2b3353 and #272b47; the fence a dull #4b272f)
    tex('stucco', mottle('t_stucco', '#4b536b', dark='#424a60', light='#555d76', scale=2, seed=17, amount=0.3, streaks=0.3, posterize=3), 8.0)
    tex('stucco_dark', mottle('t_stucco_dark', '#3c4258', dark='#34394e', light='#444a62', scale=2, seed=19, amount=0.3, streaks=0.3, posterize=3), 8.0)
    tex('masonry', blocks('t_masonry', ('#747d98', '#70748f', '#78819c'), '#5a5a70', seed=3, edge='#8a93ae'), 3.0)
    tex('dressed', blocks('t_dressed', ('#747d98', '#70748f'), '#5a5a70', rows=3, cols=2, seed=5, edge='#8a93ae'), 1.5)
    tex('flags', blocks('t_flags', ('#747d98', '#70748f', '#78819c'), '#5a5a70', rows=4, cols=4, seed=7), 3.0)
    tex('concrete', mottle('t_concrete', '#727a95', dark='#6a6e88', light='#7a839e', scale=4, seed=9, amount=0.5, posterize=3), 4.0)
    tex('fence', blocks('t_fence', ('#9b747d', '#937078', '#a07a82'), '#6a5060', rows=1, cols=10, seed=29, line=4), 1.6)
    tex('board', mottle('t_board', '#6a4a30', dark='#4a3020', light='#7a5a3a', scale=4, seed=32), 1.2)
    tex('door', mottle('t_door', '#c0a040', dark='#a08030', light='#d0b050', scale=2, seed=33, amount=0.2, posterize=2), 1.2)
    tex('barrel', mottle('t_barrel', '#8a8a3a', dark='#5a5a20', light='#aaa850', scale=3, seed=36, amount=0.4, posterize=3), 1.4)
    tex('steel', mottle('t_steel', '#3a4258', dark='#262c3c', light='#4a5470', scale=3, seed=38, amount=0.4), 1.4)
    tex('crate', blocks('t_crate', ('#8a6a40', '#7a5c38'), '#3a2a14', rows=4, cols=1, seed=41, line=4), 1.0)
    E.mat('rubber', color='#1a1c26', roughness=1.0)
    E.mat('pipe', color='#5a6684', roughness=1.0)
    E.mat('iron', color='#15141c', roughness=1.0)
    E.mat('void', color='#04040a', roughness=1.0)
    E.mat('cable', color='#08080c', roughness=1.0)
    E.mat('cardboard', color='#8a6a44', roughness=1.0)
    E.mat('lamp_glow', color='#ffe6a0', unlit=True)
    E.mat('window_lit', color='#ffcc80', unlit=True)


def slab(E, pts, y0, y1, mat, solid=True):
    """A shape cut out of a slab: its outline as the camera sees it, [(x, z)] counter-clockwise, from y0 (near) to y1."""
    from mathutils import Matrix
    E.prism(pts, -y1, -y0, mat, solid=solid, M=Matrix.Rotation(math.pi / 2, 4, 'X'))
