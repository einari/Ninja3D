"""Build the Funcom plaque: the viking helmet of 1994 as a sign turning in the middle of the Funcom floor,
in the manner of the DiMaga plate of Core 3D. Outlines from tools/trace/funcom.py (assets/vector/funcom_*.json).

    blender --background --factory-startup --python blender/build_plaque.py -- [--preview]

A thick rounded board (the backing), on it the blue square, the red corner, the white helmet and the letters,
each raised a little more than the one under it; and the same on the back, so that it reads from both sides as
it turns. Out: assets/logos/funcom.glb and funcom.json. Pixels of the picture; one metre is 655 of them.
"""
import json
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_logo as L   # noqa: E402

CX, CY = 678.0, 500.0
BOARD = (-15, -10, 1371, 985)
SCALE = 2.1 / 1386
# part, material, colour, raise above the board (px), height (px), bevel (px)
PARTS = [
    ('square', 'fc_square', '#0a1fb8', 0, 26, 7),
    ('red', 'fc_red', '#e41e00', 22, 14, 5),
    ('helmet', 'fc_helmet', '#f4f4f4', 22, 22, 7),
    ('letters', 'fc_letters', '#0a1fb8', 0, 24, 5),
]
BOARD_DEPTH = 64


def lifted(ob, z0):
    """Move a piece so that its underside is at z0."""
    lo = min(v.co.z for v in ob.data.vertices)
    for v in ob.data.vertices:
        v.co.z += z0 - lo
    ob.data.update()


def mirrored(ob, name):
    """The same piece on the back of the board, turned half a round about its upright axis."""
    me = ob.data.copy()
    for v in me.vertices:
        v.co = Vector((2 * CX - v.co.x, v.co.y, -v.co.z))
    me.polygons.foreach_set('use_smooth', [p.use_smooth for p in ob.data.polygons])
    out = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(out)
    return out


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    L._mats.clear()
    half = BOARD_DEPTH / 2
    board = L.plate(*BOARD, BOARD_DEPTH, L.mat('fc_board', '#d8d4c8', metal=0.0, rough=0.35), 'board', r=48)
    parts = [board]
    for part, mname, colour, up, h, bevel in PARTS:
        ob = L.traced(f'funcom_{part}', L.mat(mname, colour, rough=0.3), part, extrude=h / 2, bevel=bevel, bres=2)
        lifted(ob, half + up)
        parts.append(ob)
        parts.append(mirrored(ob, part + '_back'))
    # (the letters and the red and the helmet rest on the board or on the square; the back ones are the same, turned)
    root = L.place(parts, (CX, CY), SCALE, 'plaque')
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in root.children)
    meta = {'id': 'funcom', 'nodes': ['plaque'], 'width': 2.1, 'triangles': tris,
            'note': 'Funcom logo of 1994; parts named board, square, red, helmet, letters (and _back); material names fc_*'}
    print(f'[funcom] {tris} tris')
    os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'out', 'logo_funcom.blend'), compress=True)
    L.export('funcom', [root], meta)
    if '--preview' in sys.argv:
        L.preview('funcom', 2.1)


if __name__ == '__main__':
    build()
