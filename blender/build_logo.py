"""Build the logos and title cards of Ninja 3D by extruding the pictures of 1996.

    blender --background --factory-startup --python blender/build_logo.py -- [ids...] [--preview]

A logo is not redrawn: its outline *is* the picture. The picture's mask (every pixel that is not
colour 0) becomes a signed distance field, the field is extruded and rounded at the edges, meshed, and
the picture itself is projected on the front as the colour map; the sides take the colour of the edge.
So the 3D NINJA has exactly the letters Melon painted, at any size.

Input: ``raw/pictures/<index>_<name>.png`` (tools/raw/dump.ts). Output: ``assets/logos/<id>.glb``.
"""
import math
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from core3d import sculpt as K  # noqa: E402
from core3d.figure import material  # noqa: E402

OUT = os.path.join(ROOT, 'assets', 'logos')
PREVIEW = os.environ.get('NINJA3D_PREVIEW', '/tmp/ninja3d_preview')

# id: (picture file, width in metres, depth (m), edge radius (m), brighten, upsampling, metal, rough)
# Thin pixel text needs the mask upsampled before the distance field, or its 1-pixel strokes melt away.
LOGOS = {
    'ninja': ('027_gSEQ2_LOGO.png', 4.0, 0.42, 0.06, 1.25, 1, 0.55, 0.3),
    'melonscoop': ('355_gMELONSCOOP.png', 4.0, 0.1, 0.008, 1.8, 3, 0.2, 0.5),
    'year2035': ('345_g2035.png', 4.0, 0.08, 0.006, 1.6, 3, 0.3, 0.45),
    'credits': ('346_gCREDITSLOGO.png', 4.0, 0.24, 0.02, 1.4, 2, 0.5, 0.35),
}


def load_png(path):
    im = bpy.data.images.load(path)
    w, h = im.size
    px = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1]       # top row first
    return im, px


def distance(mask, reach=24):
    """Signed distance in pixels to the edge of ``mask`` (negative inside), up to ``reach``."""
    inside = np.zeros(mask.shape, np.float32)
    outside = np.zeros(mask.shape, np.float32)
    cur = mask.copy()
    for i in range(reach):                       # erosion: how deep inside
        n = cur & np.roll(cur, 1, 0) & np.roll(cur, -1, 0) & np.roll(cur, 1, 1) & np.roll(cur, -1, 1)
        inside += n
        cur = n
    cur = mask.copy()
    for i in range(reach):                       # dilation: how far outside
        n = cur | np.roll(cur, 1, 0) | np.roll(cur, -1, 0) | np.roll(cur, 1, 1) | np.roll(cur, -1, 1)
        outside += ~n
        cur = n
    d = np.where(mask, -(inside + 0.5), outside + 0.5)
    for _ in range(4):                           # the city-block steps and the pixel stairs, smoothed
        d = (d * 4 + np.roll(d, 1, 0) + np.roll(d, -1, 0) + np.roll(d, 1, 1) + np.roll(d, -1, 1)) / 8
    return d


def build(lid):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fname, width, depth, edge, brighten, up, metal, rough = LOGOS[lid]
    im, px = load_png(os.path.join(ROOT, 'raw', 'pictures', fname))
    mask = px[..., 3] > 0.5
    ys, xs = np.nonzero(mask)
    x0, x1, y0, y1 = xs.min() - 4, xs.max() + 5, ys.min() - 4, ys.max() + 5
    H, W = mask.shape
    m = mask[max(0, y0):y1, max(0, x0):x1]
    k = width / m.shape[1]                       # metres per pixel of the picture
    m = np.repeat(np.repeat(m, up, 0), up, 1)
    d2 = distance(m, 24 * up) * k / up
    k /= up                                      # from here on: per upsampled pixel
    x0, y0 = x0 * up, y0 * up
    H, W = H * up, W * up
    # the field: x across, z up (picture rows down), y the depth
    vox = k * (0.5 if up == 1 else 0.9)
    F = K.Field((-width / 2 - 0.05, -depth / 2 - 0.05, -m.shape[0] * k / 2 - 0.05), (width / 2 + 0.05, depth / 2 + 0.05, m.shape[0] * k / 2 + 0.05), vox, reach=0.1)
    sl, x, y, z = F._box(F.lo, F.lo + F.n * F.v, 0)
    # bilinear lookup between pixel centres, so the outline is no staircase
    fc = np.clip((x + width / 2) / k - 0.5, 0, m.shape[1] - 1.001)
    fr = np.clip((m.shape[0] * k / 2 - z) / k - 0.5, 0, m.shape[0] - 1.001)
    c0, r0 = fc.astype(int), fr.astype(int)
    tc, tr = fc - c0, fr - r0
    a = (d2[r0, c0] * (1 - tc) * (1 - tr) + d2[r0, c0 + 1] * tc * (1 - tr) + d2[r0 + 1, c0] * (1 - tc) * tr + d2[r0 + 1, c0 + 1] * tc * tr) + edge
    b = np.abs(y) - depth / 2 + edge
    F.d = (np.sqrt(np.maximum(a, 0) ** 2 + np.maximum(b, 0) ** 2) + np.minimum(np.maximum(a, b), 0) - edge).astype(np.float32)
    ob = F.mesh(f'logo_{lid}')
    K.islands_keep(ob, 0.002)
    lo = K.lowpoly(ob, f'Logo_{lid}', 30000)
    bpy.data.objects.remove(ob)
    # the picture, projected from the front
    P = K.verts_np(lo)
    me = lo.data
    uvl = me.uv_layers.new(name='UVMap')
    for poly in me.polygons:
        for li in poly.loop_indices:
            v = P[me.loops[li].vertex_index]
            u = (v[0] + width / 2) / k + max(0, x0)
            r = (m.shape[0] * k / 2 - v[2]) / k + max(0, y0)
            uvl.data[li].uv = (u / W, 1 - r / H)
    # colour image: the picture brightened, with its colours grown outwards over the transparent pixels
    rgb = px[..., :3] * brighten
    known = mask.copy()
    for _ in range(12):
        grow = ~known & (np.roll(known, 1, 0) | np.roll(known, -1, 0) | np.roll(known, 1, 1) | np.roll(known, -1, 1))
        if not grow.any():
            break
        acc = np.zeros_like(rgb)
        cnt = np.zeros(rgb.shape[:2], np.float32)
        for sh in ((1, 0), (-1, 0), (1, 1), (-1, 1)):
            kk = np.roll(known, sh[0], sh[1])
            acc += np.roll(rgb, sh[0], sh[1]) * kk[..., None]
            cnt += kk
        rgb = np.where(grow[..., None], acc / np.maximum(cnt, 1)[..., None], rgb)
        known |= grow
    img = K.np_image(f'logo_{lid}_color', np.clip(rgb[::-1], 0, 1).astype(np.float32))
    mat = material(f'logo_{lid}', image=img, rough=rough, metal=metal)
    me.materials.clear()
    me.materials.append(mat)
    K.shade(lo)
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    lo.select_set(True)
    bpy.context.view_layer.objects.active = lo
    print(f'[{lid}] {len(me.polygons)} faces, {width:.1f} x {m.shape[0] * k:.2f} x {depth:.2f} m')
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, f'{lid}.glb'), export_format='GLB', use_selection=True,
                              export_yup=True, export_apply=True, export_image_format='WEBP', export_image_quality=90)
    os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'out', f'logo_{lid}.blend'), compress=True)
    if '--preview' in sys.argv:
        preview(lid, lo, width)


def preview(lid, ob, width):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'TEXTURE'
    sc.render.resolution_x, sc.render.resolution_y = 800, 500
    cd = bpy.data.cameras.new('cam')
    cam = bpy.data.objects.new('cam', cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.location = (width * 0.3, -width * 1.6, width * 0.15)
    from mathutils import Vector
    cam.rotation_euler = (Vector((0, 0, 0)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    os.makedirs(os.path.join(PREVIEW, 'logos'), exist_ok=True)
    sc.render.filepath = os.path.join(PREVIEW, 'logos', f'{lid}.png')
    bpy.ops.render.render(write_still=True)


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    ids = [a for a in argv if not a.startswith('--')]
    for lid in ids or LOGOS:
        build(lid)


if __name__ == '__main__':
    main()
