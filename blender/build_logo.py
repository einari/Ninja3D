"""Build the logos, title cards and credits of Ninja 3D as real lettering: vector outlines, extruded.

    blender --background --factory-startup --python blender/build_logo.py -- [ids...] [--preview]

Everything that is text in 1996 is set again in a font that matches it (Arial Rounded for SCOOP and
PRODUCTION, Trattatello for THE YEAR IS 2035 A.D., Times New Roman for the credits); the hand-drawn
lettering (the two NINJA logos, the 2 behind the credits' one) is traced into Bezier outlines by
tools/trace/trace.py (assets/vector/*.json). Each piece is fitted to the box it has in the picture of
1996, so the layout is Melon's, then extruded and bevelled. No pixels anywhere: it is sharp at any size.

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
    'year': SUP + 'Trattatello.ttf',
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


def text(body, font, material, name, extrude=0.02, bevel=0.004, spacing=1.0, res=4):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body
    cu.font = bpy.data.fonts.load(FONTS[font], check_existing=True)
    cu.size = 1.0
    cu.extrude = extrude
    cu.bevel_depth = bevel
    cu.bevel_resolution = 1 if bevel else 0
    cu.space_character = spacing
    cu.resolution_u = res
    ob = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(ob)
    return to_mesh(ob, material, name)


def traced(vid, material, name, extrude=0.05, bevel=0.01):
    """A traced outline from assets/vector, in the picture's pixels (y down) as Blender curves."""
    with open(os.path.join(VEC, vid + '.json')) as f:
        v = json.load(f)
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '2D'
    cu.fill_mode = 'BOTH'
    cu.extrude = extrude
    cu.bevel_depth = bevel
    cu.bevel_resolution = 2
    cu.resolution_u = 6
    P = lambda p: (p[0], -p[1], 0.0)   # noqa: E731
    for path in v['paths']:
        segs = path['segments']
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
def melon_plate(prefix, box, light, dark, depth, z, invert=False):
    """The melon. logo: 'mel' dark on a light plate, 'on' light on a dark one, a square dot."""
    x0, y0, x1, y1 = box
    mid = x0 + (x1 - x0) * 0.52
    a, b = (dark, light) if not invert else (light, dark)
    out = [plate(x0, y0, mid, y1, depth, mat(prefix + 'plate_a', a), prefix + 'plate_a', r=0.6),
           plate(mid, y0, x1, y1, depth, mat(prefix + 'plate_b', b), prefix + 'plate_b', r=0.6)]
    h = y1 - y0
    out.append(fit(text('mel', 'round', mat(prefix + 'ink_a', b), prefix + 'mel', extrude=0.08, bevel=0.01),
                   (x0 + h * 0.18, y0 + h * 0.18, mid - h * 0.1, y1 - h * 0.12), keep=0.4, z=depth * 0.5))
    out.append(fit(text('on', 'round', mat(prefix + 'ink_b', a), prefix + 'on', extrude=0.08, bevel=0.01),
                   (mid + h * 0.12, y0 + h * 0.18, x1 - h * 0.18, y1 - h * 0.12), keep=0.4, z=depth * 0.5))
    return out


def build_melonscoop():
    blue, beige, slate, brown = '#3a5a8c', '#d8c0b4', '#34486a', '#b07a4c'
    parts = [fit(text('A', 'round', mat('blue', blue), 'A'), (102 + 47, 87, 102 + 55, 92.5))]
    parts += melon_plate('', (122, 98, 176, 116), beige, slate, 3.0, 0, invert=True)
    parts.append(plate(178, 112.5, 181.5, 116, 2.0, mat('dot', slate), 'dot', r=0.4))
    parts.append(fit(text('&', 'round', mat('blue', blue), 'amp'), (145, 123, 152, 128.5)))
    parts.append(fit(text('SCOOP', 'round', mat('scoop', brown, rough=0.35), 'SCOOP', extrude=0.12, bevel=0.012), (118, 132.5, 185, 145)))
    parts.append(fit(text('PRODUCTION', 'round', mat('blue', blue), 'PRODUCTION', spacing=1.15), (102, 156, 170, 164)))
    parts.append(fit(text('1995/96', 'round', mat('blue', blue), 'year'), (173, 156, 212, 164)))
    return parts, (160, 125), 4.0 / 320


def build_year2035():
    parts = [fit(text('THE YEAR IS', 'year', mat('year', '#d07a5c', rough=0.4), 'THE_YEAR_IS', extrude=0.1, bevel=0.004), (52, 111, 160, 127), keep=0.35),
             fit(text('2035A.D.', 'year', mat('year', '#d07a5c', rough=0.4), 'A_D', extrude=0.1, bevel=0.004), (171, 111, 266, 127), keep=0.35)]
    return parts, (159, 119), 4.0 / 320


def build_ninja():
    n = traced('ninja', mat('ninja_red', '#c40808', metal=0.1, rough=0.3), 'NINJA', extrude=6.0, bevel=0.9)
    parts = [n]
    # the 2, painted on behind the letters in seven strokes: one mesh per stroke, the shot shows one
    for k in range(1, 8):
        t = traced(f'two{k}', mat('two_red', '#7a0000', rough=0.4), f'two{k}', extrude=3.0, bevel=0.5)
        for v in t.data.vertices:
            v.co.z -= 7.0
        t.data.update()
        parts.append(t)
    return parts, (169, 121), 4.0 / 248


def build_credits():
    parts = [traced('credits_ninja', mat('white', '#f4f4f8', rough=0.3), 'NINJA', extrude=6.0, bevel=0.8)]
    two = traced('two7', mat('two', '#6a5e80', rough=0.5), 'TWO', extrude=4.0, bevel=0.6)
    fit(two, (178, 14, 387, 192), keep=0.3, z=-9.0, depth=1.0)
    parts.append(two)
    w = mat('white', '#f4f4f8', rough=0.3)
    parts.append(fit(text('\u00a9', 'symbol', w, 'copy'), (108, 145, 128, 163), keep=0.1))
    parts += melon_plate('c_', (142, 145, 218, 163), '#f4f4f8', '#101018', 2.0, 0)
    parts.append(plate(228, 158, 233, 163, 2.0, w, 'dot', r=0.5))
    parts.append(fit(text('&', 'round', w, 'amp'), (243, 151, 255, 163)))
    parts.append(fit(text('SCOOP', 'round', w, 'SCOOP', extrude=0.1), (268, 145, 368, 163)))
    parts.append(fit(text('1995/96', 'round', w, 'year'), (378, 147, 452, 163)))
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
        ob = text(body, font, w, f'p{page}_{body[:16]}', extrude=0.0, bevel=0.0, res=3)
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
