"""Build the logos, title cards and credits of Ninja 3D as real lettering: vector outlines, extruded.

    blender --background --factory-startup --python blender/build_logo.py -- [ids...] [--preview]

Three kinds of lettering, each modelled as what it was in 1996:

- pixel fonts typed in a paint program (the melon. logo, SCOOP, PRODUCTION 1995/96, the line under the
  credits' logo) are pen strokes: tools/trace/strokes.py finds their centre lines and draws them again
  with a pen of their width (assets/vector/melonscoop.json, credits_line.json);
- drawn lettering (NINJA, the 2, THE YEAR IS 2035A.D.) is traced: tools/trace/trace.py follows the middle
  of the drawn edge, fairs out the pixel stairs and keeps the corners (assets/vector/ninja.json, ...);
- the credits' pages, typed in a serif, are set again in Times New Roman, fitted to the boxes of 1996.

Everything is in the picture's pixels, so the layout is Melon's; then extruded and bevelled. No pixels
anywhere: it is sharp at any size.

Output: ``assets/logos/<id>.glb`` (facing -y in Blender, +z in Babylon, centred) and ``<id>.json`` with
the names of its parts (the credits: one node per page, ``page1`` .. ``page8``).
"""
import json
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

OUT = os.path.join(ROOT, 'assets', 'logos')
VEC = os.path.join(ROOT, 'assets', 'vector')
PREVIEW = os.environ.get('NINJA3D_PREVIEW', '/tmp/ninja3d_preview')
SUP = '/System/Library/Fonts/Supplemental/'
FONTS = {
    'round': SUP + 'Arial Rounded Bold.ttf',
    'year': SUP + 'Papyrus.ttc',
    'serif': SUP + 'Times New Roman.ttf',
    'mono': SUP + 'Andale Mono.ttf',
    'symbol': SUP + 'Arial Unicode.ttf',
}


# --- materials ------------------------------------------------------------------------------------
def hexlin(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1.0]


_mats = {}


def mat(name, colour, metal=0.0, rough=0.5, unlit=False):
    key = ('unlit_' if unlit else '') + name
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = hexlin(colour)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    m.diffuse_color = hexlin(colour)
    _mats[key] = m
    return m


# --- pieces -------------------------------------------------------------------------------------
def to_mesh(ob, material, name):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bpy.data.objects.remove(ob)
    me.materials.clear()
    me.materials.append(material)
    out = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(out)
    return out


def text(body, font, material, name, extrude=0.02, bevel=0.004, spacing=1.0, res=4, offset=0.0):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body
    cu.font = bpy.data.fonts.load(FONTS[font], check_existing=True)
    cu.size = 1.0
    cu.extrude = extrude
    cu.bevel_depth = bevel
    cu.bevel_resolution = 1 if bevel else 0
    cu.space_character = spacing
    cu.resolution_u = res
    cu.offset = offset          # fattens the outline (in ems): hairlines that survive a small picture
    ob = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(ob)
    return to_mesh(ob, material, name)


def traced(vid, material, name, extrude=0.05, bevel=0.01, bres=2):
    """A traced outline from assets/vector, in the picture's pixels (y down) as Blender curves. The bevel is
    taken off the outline first (`offset`), so the outer edge of the bevel is where the line was drawn."""
    with open(os.path.join(VEC, vid + '.json')) as f:
        v = json.load(f)
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '2D'
    cu.fill_mode = 'BOTH'
    cu.extrude = extrude
    cu.bevel_depth = bevel
    cu.bevel_resolution = bres
    cu.offset = -bevel
    cu.resolution_u = 6
    P = lambda p: (p[0], -p[1], 0.0)   # noqa: E731
    for path in v['paths']:
        segs = path['segments']
        if all('c' in g for g in segs):
            # a faired polyline (trace.py `fair`): its points as they are
            sp = cu.splines.new('POLY')
            sp.points.add(len(segs) - 1)
            for pt, g in zip(sp.points, segs):
                pt.co = (*P(g['end']), 1.0)
            sp.use_cyclic_u = True
            continue
        sp = cu.splines.new('BEZIER')
        # points: start of each segment; corners are two straight pieces through the corner point
        pts = []   # (co, left handle, right handle)
        cur = path['start']
        for s in segs:
            if 'c' in s:
                pts.append([cur, cur, cur])
                pts.append([s['c'], s['c'], s['c']])
            else:
                pts.append([cur, cur, s['c1']])
                pts.append(None)
                pts[-1] = ('next_left', s['c2'])
            cur = s['end']
        # resolve: a ('next_left', h) entry sets the left handle of the following point
        clean = []
        pending = None
        for p in pts:
            if isinstance(p, tuple):
                pending = p[1]
                continue
            if pending is not None:
                p[1] = pending
                pending = None
            clean.append(p)
        if pending is not None:
            clean[0][1] = pending
        sp.bezier_points.add(len(clean) - 1)
        for bp, (co, hl, hr) in zip(sp.bezier_points, clean):
            bp.co = P(co)
            bp.handle_left_type = 'FREE'
            bp.handle_right_type = 'FREE'
            # straight pieces: handles a third of the way to the neighbours
            bp.handle_left = P(hl)
            bp.handle_right = P(hr)
        n = len(clean)
        for i, bp in enumerate(sp.bezier_points):
            if clean[i][1] == clean[i][0]:
                prev = Vector(P(clean[i - 1][0]))
                bp.handle_left = bp.co + (prev - bp.co) / 3
            if clean[i][2] == clean[i][0]:
                nxt = Vector(P(clean[(i + 1) % n][0]))
                bp.handle_right = bp.co + (nxt - bp.co) / 3
        sp.use_cyclic_u = True
    ob = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(ob)
    return to_mesh(ob, material, name)


def shapes(vid, group, material, name, extrude=0.5, bevel=0.0, bres=2, z=0.0, colour=None):
    """Polygons with holes from tools/trace/strokes.py (picture pixels, y down), extruded `extrude` either
    side of z, the bevel inside the outline. The material takes the group's colour of 1996 unless given."""
    with open(os.path.join(VEC, vid + '.json')) as f:
        g = json.load(f)['groups'][group]
    if not isinstance(material, bpy.types.Material):
        material = mat(material, colour or g['colour'], rough=0.35)
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '2D'
    cu.fill_mode = 'BOTH'
    cu.extrude = extrude
    cu.bevel_depth = bevel
    cu.bevel_resolution = bres
    cu.offset = -bevel
    for p in g['polys']:
        for ring in [p['ext']] + p['holes']:
            sp = cu.splines.new('POLY')
            sp.points.add(len(ring) - 1)
            for pt, (x, y) in zip(sp.points, ring):
                pt.co = (x, -y, 0.0, 1.0)
            sp.use_cyclic_u = True
    ob = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(ob)
    out = to_mesh(ob, material, name)
    if z:
        for v in out.data.vertices:
            v.co.z += z
        out.data.update()
    return out


def reveal_uv(ob, order_png, up=4):
    """How far along the brush stroke each vertex of the 2 is (0..1), as its only UV (u): the picture of
    tools/trace/trace.py `two_order`. The 2 is painted on in 3D by showing what is below a limit."""
    import numpy as np
    img = bpy.data.images.load(order_png, check_existing=True)
    w, h = img.size
    a = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, img.channels)[::-1, :, 0]   # row 0 at the top
    ys, xs = np.nonzero(a > 0)
    vals = a[ys, xs]
    me = ob.data
    uv = me.uv_layers.new(name='reveal')
    from mathutils import kdtree
    kd = kdtree.KDTree(len(xs))
    for i, (x, y) in enumerate(zip(xs, ys)):
        kd.insert((float(x), float(y), 0.0), i)
    kd.balance()
    per_vert = []
    for v in me.vertices:
        # (x, -y) in picture pixels: look up the nearest painted point
        _, i, _ = kd.find((v.co.x * up, -v.co.y * up, 0.0))
        per_vert.append(float(vals[i]))
    for loop in me.loops:
        uv.data[loop.index].uv = (per_vert[loop.vertex_index], 0.0)


def plate(x0, y0, x1, y1, depth, material, name, r=0.15):
    """A rounded slab behind lettering, from pixel box to metres later (built in pixels)."""
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector(((x0 + x1) / 2 + v.co.x * (x1 - x0), -(y0 + y1) / 2 - v.co.y * (y1 - y0), v.co.z * depth))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(material)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    mod = ob.modifiers.new('bevel', 'BEVEL')
    mod.width = r
    mod.segments = 3
    return to_mesh(ob, material, name)


def bounds(ob):
    xs = [v.co.x for v in ob.data.vertices]
    ys = [v.co.y for v in ob.data.vertices]
    return min(xs), min(ys), max(xs), max(ys)


def fit(ob, box, keep=0.2, z=0.0, depth=None):
    """Scale and move a piece (built in any units, y up) onto a pixel box (x0, y0, x1, y1; y down),
    with at most `keep` of distortion of its own proportions."""
    x0, y0, x1, y1 = bounds(ob)
    bx0, by0, bx1, by1 = box
    sy = (by1 - by0) / max(1e-6, y1 - y0)
    sz = sy if depth is None else depth
    sx = (bx1 - bx0) / max(1e-6, x1 - x0)
    sx = min(max(sx, sy * (1 - keep)), sy * (1 + keep))
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    for v in ob.data.vertices:
        v.co = Vector(((v.co.x - cx) * sx + (bx0 + bx1) / 2, (v.co.y - cy) * sy - (by0 + by1) / 2, v.co.z * sz + z))
    ob.data.update()
    return ob


def scale_z(ob, k):
    for v in ob.data.vertices:
        v.co.z *= k
    ob.data.update()


# --- the logos ----------------------------------------------------------------------------------
def melon_card(vid, z=0.0, depth=1.5):
    """The melon. logo as a plate of two halves (light, dark), the five letters cut through it and set in
    a little, in the other half's colour (tools/trace/strokes.py drew them as the pen strokes they are)."""
    out = []
    for g in ('plate_light', 'plate_dark'):
        out.append(shapes(vid, g, vid + '_' + g, vid + '_' + g, extrude=depth, bevel=0.25, z=z))
    for g in ('ink_on_light', 'ink_on_dark'):
        out.append(shapes(vid, g, vid + '_' + g, vid + '_' + g, extrude=depth * 0.8, bevel=0.15, z=z - depth * 0.45))
    return out


def build_melonscoop():
    v = 'melonscoop'
    parts = melon_card(v)
    parts.append(shapes(v, 'dot', 'melonscoop_dot', 'dot', extrude=1.2, bevel=0.25))
    for g in ('A', 'amp', 'production'):
        parts.append(shapes(v, g, 'card_blue', g, extrude=0.5, bevel=0.18))
    parts.append(shapes(v, 'scoop', 'card_scoop', 'SCOOP', extrude=1.0, bevel=0.35, bres=3))
    return parts, (160, 125), 4.0 / 320


def build_year2035():
    """THE YEAR IS 2035A.D.: rough hand lettering, traced (tools/trace/trace.py), not a font."""
    parts = [traced('year2035', mat('year', '#c3735b', rough=0.5), 'YEAR', extrude=0.9, bevel=0.3, bres=2)]
    return parts, (159, 119), 4.0 / 320


def build_ninja():
    """The NINJA of the logo, a red lacquered block with a deep rounded bevel; behind it the 2, one brush
    stroke with a rounded edge, its UV how far along the stroke a point is (painted on in the shot)."""
    n = traced('ninja', mat('ninja_red', '#b00404', metal=0.0, rough=0.28), 'NINJA', extrude=4.5, bevel=1.4, bres=4)
    two = traced('two', mat('two_red', '#8a0606', rough=0.4), 'two', extrude=1.6, bevel=0.9, bres=3)
    reveal_uv(two, os.path.join(VEC, 'two_order.png'))
    for v in two.data.vertices:
        v.co.z -= 7.0
    two.data.update()
    return [n, two], (169, 121), 4.0 / 248


def build_credits():
    """gCREDITSLOGO: the same NINJA in white over a grey 2, and the line of 1996 under it."""
    n = traced('ninja', mat('white', '#f4f4f8', rough=0.3), 'NINJA', extrude=4.5, bevel=1.4, bres=4)
    fit(n, (163, 49, 411, 132), keep=0.05, depth=1.0)
    parts = [n]
    two = traced('two', mat('two', '#394d58', rough=0.5), 'TWO', extrude=2.0, bevel=0.9, bres=3)
    fit(two, (178, 14, 387, 192), keep=0.3, z=-9.0, depth=1.0)
    parts.append(two)
    v = 'credits_line'
    parts.append(shapes(v, 'line', 'white', 'line', extrude=0.6, bevel=0.3, colour='#f4f4f8'))
    parts.append(shapes(v, 'frame', 'white', 'frame', extrude=1.4, bevel=0.3, colour='#f4f4f8'))
    for g in ('plate_dark', 'plate_light'):
        parts.append(shapes(v, g, 'c_' + g, 'c_' + g, extrude=1.2, bevel=0.2))
    for g in ('ink_on_dark', 'ink_on_light'):
        parts.append(shapes(v, g, 'c_' + g, 'c_' + g, extrude=1.0, bevel=0.15, z=-0.6))
    return parts, (280, 104), 6.4 / 640


# The credits' text: (page, text, font, size class, box in the 640 x 512 picture)
CREDITS = [
    (1, 'Casting in order of appearance', 'serif', (174, 244, 399, 259)),
    (1, 'NINJA', 'serif', (259, 294, 310, 306)), (1, '\u262f', 'symbol', (275, 315, 288, 328)),
    (1, 'Character design', 'serif', (221, 334, 344, 350)), (1, 'Joachim Barrum', 'serif', (200, 357, 364, 373)),
    (1, 'Character Animation', 'serif', (202, 409, 363, 421)), (1, 'Joachim Barrum', 'serif', (200, 433, 364, 449)),
    (2, 'MUTANT', 'serif', (244, 294, 322, 306)), (2, '\u262f', 'symbol', (275, 315, 288, 328)),
    (2, 'Character design', 'serif', (221, 334, 344, 350)), (2, 'Mikael Noguchi', 'serif', (203, 357, 360, 378)),
    (2, 'Character Animation', 'serif', (202, 409, 363, 421)), (2, 'Mikael Noguchi', 'serif', (205, 433, 362, 454)),
    (3, 'BOY', 'serif', (264, 294, 300, 306)), (3, '\u262f', 'symbol', (275, 315, 288, 328)),
    (3, 'Character design', 'serif', (221, 334, 344, 350)),
    (3, 'Joachim Barrum', 'serif', (83, 363, 247, 379)), (3, 'Mikael Noguchi', 'serif', (327, 363, 484, 384)),
    (3, 'Character Animation', 'serif', (202, 409, 363, 421)),
    (3, 'Joachim Barrum', 'serif', (83, 438, 247, 454)), (3, 'Mikael Noguchi', 'serif', (327, 438, 484, 459)),
    (4, 'Backgrounds', 'serif', (236, 334, 329, 350)),
    (4, 'Joachim Barrum', 'serif', (79, 362, 243, 378)), (4, 'Mikael Noguchi', 'serif', (323, 362, 480, 383)),
    (5, 'Programming', 'serif', (231, 334, 332, 350)), (5, 'Einar Ingebrigtsen', 'serif', (196, 362, 376, 383)),
    (5, 'a.k.a "Adept/Scoop"', 'serif', (241, 387, 325, 396)),
    (6, 'Original score composed and arranged by', 'serif', (133, 334, 436, 350)), (6, 'Kim M. Jensen', 'serif', (209, 362, 359, 378)),
    (6, 'a.k.a. "Jason"', 'serif', (260, 383, 312, 389)),
    (7, 'Story', 'serif', (269, 245, 306, 257)),
    (7, 'Joachim Barrum', 'serif', (101, 273, 265, 289)), (7, 'Kim M. Jensen', 'serif', (310, 273, 460, 289)),
    (7, 'Mikael Noguchi', 'serif', (202, 307, 359, 328)),
    (7, 'Additional artwork', 'serif', (211, 358, 354, 370)),
    (7, 'Joachim Barrum', 'serif', (93, 389, 257, 405)), (7, 'Mikael Noguchi', 'serif', (312, 389, 469, 410)),
    (7, 'Timing', 'serif', (256, 431, 309, 447)),
    (7, 'Einar Ingebrigtsen', 'serif', (193, 464, 373, 485)), (7, 'Kim M. Jensen', 'serif', (206, 494, 356, 510)),
    (8, '\u221e', 'symbol', (283, 221, 297, 226)),
    (8, 'Everybody remembers their past.', 'serif', (166, 233, 406, 249)),
    (8, 'Writing books, building monuments...', 'serif', (156, 254, 415, 268)),
    (8, 'So that their children\u2019s children will never forget...', 'serif', (99, 273, 471, 288)),
    (8, '\u221e', 'symbol', (283, 295, 297, 300)),
    (8, 'Mutabaruka 1993', 'serif', (252, 307, 324, 313)),
    (8, 'Order your favourite ninja articles from:', 'serif', (184, 343, 407, 355)),
    (8, 'Norsk Ninja Utleie A/S', 'serif', (227, 372, 358, 384)),
    (8, 'Smalgangen 23', 'serif', (250, 388, 337, 400)),
    (8, '0188 Oslo', 'serif', (264, 405, 319, 414)),
    (8, 'Norway', 'serif', (269, 421, 315, 433)),
    (8, 'Thanks to everybody at Funcom!', 'mono', (106, 486, 459, 507)),
]
# Underlined headings (a line under them in 1996)
UNDERLINE = {(1, 'Casting in order of appearance'): (174, 399, 261), (8, 'Order your favourite ninja articles from:'): (184, 408, 358)}


def build_credit_pages():
    """Eight pages of white serif text, one node each. The boxes are the ink of 1996 (ascenders to
    descenders), so each line is fitted to its box with the proportions of the font kept."""
    w = mat('credit_text', '#ffffff', unlit=True)
    pages = {}
    for page, body, font, box in CREDITS:
        # (round curves and a little weight: at three segments a curve and Times' hairlines, the small lines broke
        # up into dots on the screen and looked like a bitmap)
        ob = text(body, font, w, f'p{page}_{body[:16]}', extrude=0.0, bevel=0.0, res=12, offset=0.012 if font == 'serif' else 0.0)
        fit(ob, box, keep=0.12)
        pages.setdefault(page, []).append(ob)
    for (page, body), (x0, x1, y) in UNDERLINE.items():
        pages[page].append(plate(x0, y, x1, y + 1.2, 0.6, w, f'p{page}_line'))
    return pages


def place(parts, centre, scale, root_name):
    """Pixels (y down, built as y up negative) to metres; Blender: face -y, so rotate the xy plane up."""
    cx, cy = centre
    root = bpy.data.objects.new(root_name, None)
    bpy.context.scene.collection.objects.link(root)
    for ob in parts:
        for v in ob.data.vertices:
            x, y, z = v.co
            # built: x right, y = -pixel row, z out of the picture
            v.co = Vector(((x - cx) * scale, -z * scale, (y + cy) * scale))
        ob.data.update()
        ob.parent = root
    return root


def export(lid, roots, meta):
    bpy.ops.object.select_all(action='DESELECT')
    for r in roots:
        r.select_set(True)
        for c in r.children_recursive:
            c.select_set(True)
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, f'{lid}.glb'), export_format='GLB', use_selection=True,
                              export_yup=True, export_apply=True)
    with open(os.path.join(OUT, f'{lid}.json'), 'w') as f:
        json.dump(meta, f, indent=1)
        f.write('\n')


def preview(lid, width):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'MATERIAL'
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    if sc.world is None:
        sc.world = bpy.data.worlds.new('w')
    sc.world.color = (0, 0, 0)
    cd = bpy.data.cameras.new('cam')
    cd.type = 'ORTHO'
    cd.ortho_scale = width * 1.15
    cam = bpy.data.objects.new('cam', cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.location = (width * 0.25, -20, width * 0.12)
    cam.rotation_euler = (Vector((0, 0, 0)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    os.makedirs(os.path.join(PREVIEW, 'logos'), exist_ok=True)
    sc.render.filepath = os.path.join(PREVIEW, 'logos', f'{lid}.png')
    bpy.ops.render.render(write_still=True)


BUILDERS = {'melonscoop': build_melonscoop, 'year2035': build_year2035, 'ninja': build_ninja, 'credits': build_credits}


def build(lid, args):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _mats.clear()
    if lid == 'credits':
        parts, centre, scale = build_credits()
        roots = [place(parts, centre, scale, 'logo')]
        for page, obs in build_credit_pages().items():
            roots.append(place(obs, (320, 256), 6.4 / 640, f'page{page}'))
        meta = {'id': lid, 'nodes': ['logo'] + [f'page{p}' for p in range(1, 9)], 'width': 6.4,
                'note': 'logo centred on the card logo; pages centred on the 640x512 page, 1 cm per pixel'}
    else:
        parts, centre, scale = BUILDERS[lid]()
        roots = [place(parts, centre, scale, 'logo')]
        meta = {'id': lid, 'nodes': ['logo'], 'width': 4.0}
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for r in roots for o in r.children)
    meta['triangles'] = tris
    print(f'[{lid}] {tris} tris')
    os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'out', f'logo_{lid}.blend'), compress=True)
    export(lid, roots, meta)
    if args.get('preview'):
        preview(lid, 6.4 if lid == 'credits' else 4.0)


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    ids = [a for a in argv if not a.startswith('--')]
    for lid in ids or list(BUILDERS):
        build(lid, {'preview': '--preview' in argv})


if __name__ == '__main__':
    main()
