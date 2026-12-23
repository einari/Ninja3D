"""Shared stage building blocks."""
import os



S = 1 / 40


def slab(E, L, chain, mat, front=-4.0, back=4.0, bottom=None, top_mat=None, solid=True, edge=None, tile=None):
    """Walkable ground following a chain of slopes, extruded in depth, with a body below.

    bottom: level y of the bottom of the body (default: level height + 40)."""
    bottom = L.height + 40 if bottom is None else bottom
    pts = [(c['x'], c['y']) for c in chain] + [(chain[-1]['x'] + chain[-1]['dx'], chain[-1]['y'] + chain[-1]['dy'])]
    zb = L.Z(bottom)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x1 <= x0:
            continue
        a0, a1 = L.X(x0), L.X(x1)
        z0, z1 = L.Z(y0), L.Z(y1)
        # top surface
        E.quad([(a0, front, z0), (a1, front, z1), (a1, back, z1), (a0, back, z0)], top_mat or mat, solid=solid, uv='box', tile=tile)
        # front face (towards the camera)
        E.quad([(a0, front, zb), (a1, front, zb), (a1, front, z1), (a0, front, z0)], mat, solid=solid, uv='box', tile=tile)
        if edge:
            E.box_mm((a0, front - 0.06, min(z0, z1) - 0.12), (a1, front + 0.08, max(z0, z1) + 0.02), edge, solid=False)
    # end caps
    for (x, y) in (pts[0], pts[-1]):
        a = L.X(x)
        z = L.Z(y)
        E.quad([(a, back, zb), (a, front, zb), (a, front, z), (a, back, z)], mat, solid=solid, uv='box', tile=tile, double=True)


def layer_mask(L, lid, layer_filter=lambda l: l['scrollX'] == 1):
    """Alpha mask (H x W numpy bool, row 0 = level top) of the level's main painted layer."""
    import bpy
    import numpy as np
    from build_stage import COREWEB
    H, W = L.height, L.width
    mask = np.zeros((H, W), dtype=bool)
    for layer in L.def_['layers']:
        if not layer_filter(layer):
            continue
        for im in layer['images']:
            img = bpy.data.images.load(os.path.join(COREWEB, 'levels', lid, im['src']), check_existing=True)
            w, h = img.size
            px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1]   # top row first
            a = px[:, :, 3] > 0.5
            x0 = im['x'] + layer.get('x', 0)
            y0 = layer.get('y', 0)
            xs0, xs1 = max(0, x0), min(W, x0 + w)
            ys0, ys1 = max(0, y0), min(H, y0 + h)
            if xs1 > xs0 and ys1 > ys0:
                mask[ys0:ys1, xs0:xs1] |= a[ys0 - y0:ys1 - y0, xs0 - x0:xs1 - x0]
    return mask


def support_mask(L, mask, slack=6):
    """Split a painted mask into what holds up the walkable lines (the opaque runs
    straight below every ground line) and the rest (decor seen behind the lane)."""
    import numpy as np
    H, W = mask.shape
    support = np.zeros_like(mask)
    for s in L.ground:
        if s['dx'] <= 0:
            continue
        for x in range(max(0, s['x']), min(W, s['x'] + s['dx'] + 1)):
            yg = int(round(s['y'] + s['dy'] * (x - s['x']) / s['dx']))
            col = mask[:, x]
            y = max(0, yg - slack)
            # skip a small gap right under the line
            while y < min(H, yg + 12) and not col[y]:
                y += 1
            while y < H and col[y]:
                support[y, x] = True
                y += 1
    # where people walk in front of painted masonry it belongs behind the lane
    for s in L.ground:
        if s['dx'] <= 0:
            continue
        for x in range(max(0, s['x'] - 8), min(W, s['x'] + s['dx'] + 8)):
            yg = int(round(s['y'] + s['dy'] * min(1.0, max(0.0, (x - s['x']) / s['dx']))))
            support[max(0, yg - 72):yg + 2, x] = False
    return support, mask & ~support
