"""Build the levels of the game.

    blender --background --factory-startup --python blender/build_level.py -- [ids...] [--save]

Each module in ``blender/levels`` builds one place one can walk about in (see levels/common.py).
Output: ``assets/levels/<id>.glb``, its meshes cut up into squares of the ground so that what is out of sight is not drawn, and
``<id>.json``: the look, the lamps, the loose things, the marks (start, foe_<who>_<n>, boss_<who>, kid, heart_<n>, gate_<level>), in Babylon coordinates.
``--save``: the .blend too (``blender/out/level_<id>.blend``).
"""
import importlib
import json
import math
import os
import sys
import time

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from levels.common import LevelEnv  # noqa: E402

ALL = ['alleys', 'eastcity', 'rooftops', 'swamp', 'things', 'hurdles', 'chase', 'chase_east']
OUT = os.path.join(ROOT, 'assets', 'levels')
CELL = 30.0


def babylon(p):
    p = Vector(p)
    return [round(p.x, 3), round(p.z, 3), round(-p.y, 3)]


def cells(bm, name, mat, smooth, cell=CELL):
    """One object for each square of the ground its faces lie on"""
    uvl = bm.loops.layers.uv[0]
    groups = {}
    for f in bm.faces:
        c = f.calc_center_median()
        k = (0, 0) if name.startswith(('far_', 'collide')) else (math.floor(c.x / cell), math.floor(c.y / cell))
        groups.setdefault(k, []).append(f)
    out = []
    for (i, j), faces in groups.items():
        idx, verts, polys, uvs = {}, [], [], []
        for f in faces:
            p = []
            for l in f.loops:
                v = l.vert
                if v.index not in idx:
                    idx[v.index] = len(verts)
                    verts.append(v.co[:])
                p.append(idx[v.index])
                uvs.append(l[uvl].uv[:])
            polys.append(p)
        me = bpy.data.meshes.new(f'{name}@{i}_{j}')
        me.from_pydata(verts, [], polys)
        lay = me.uv_layers.new(name='UVMap')
        lay.data.foreach_set('uv', [c for q in uvs for c in q])
        me.materials.append(mat)
        me.polygons.foreach_set('use_smooth', [smooth] * len(polys))
        me.validate()
        if smooth:
            me.set_sharp_from_angle(angle=math.radians(42))
        ob = bpy.data.objects.new(me.name, me)
        bpy.context.scene.collection.objects.link(ob)
        out.append(ob)
    return out


def build(lid, save):
    t = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mod = importlib.import_module(f'levels.{lid}')
    E = LevelEnv(lid)
    E.mat('collide', color='#ff00ff')
    mod.build(E)
    for o in E.extra:
        if len(o.data.polygons) > 4000:                                  # (the neon's tubes)
            d = o.modifiers.new('d', 'DECIMATE')
            d.ratio = 0.1
            o.data = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            o.modifiers.clear()
        o.name = o.data.name = o.name + '_soft'
    for (mat, solid), bm in E.bms.items():
        bm.verts.index_update()
        bm.normal_update()
        sm = (mat, solid) in E.meta.get('smooth', set()) or (mat, False) in E.meta.get('smooth', set())
        cells(bm, mat + ('' if solid else '_soft'), E.mats[mat][0], sm, getattr(mod, 'CELL', CELL))
        bm.free()
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes)
    os.makedirs(OUT, exist_ok=True)
    if save:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'out', f'level_{lid}.blend'), compress=True)
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(OUT, f'{lid}.glb'), export_format='GLB', export_yup=True, export_apply=True, export_lights=False, export_cameras=False,
        export_extras=False, export_image_format='WEBP', export_image_quality=82)
    lamps = [{'pos': babylon(E.markers[l['name']][0]), 'color': l['color'], 'power': l['intensity'], 'range': l['range'], 'flicker': l['flicker'], 'fire': l['fire'], **({'cone': 1} if l.get('cone') else {})} for l in E.lights]
    names = {l['name'] for l in E.lights}
    marks = {k: {'p': babylon(p), 'yaw': round(math.atan2(math.cos(math.radians(a)), -math.sin(math.radians(a))), 3)}
             for k, (p, a) in E.markers.items() if k not in names and k.split('_')[0] in ('start', 'foe', 'boss', 'kid', 'heart', 'gate')}
    things = []
    for k, (p, a) in E.markers.items():
        if k.startswith('thing_'):
            _, kind, size, _n = k.split('_')
            things.append([kind, *babylon(p), round(math.radians(a), 2), int(size) / 100])
    with open(os.path.join(OUT, f'{lid}.json'), 'w') as f:
        json.dump({'id': lid, 'title': mod.TITLE, 'music': mod.MUSIC, 'floor': mod.FLOOR, **({'period': mod.PERIOD} if hasattr(mod, 'PERIOD') else {}), 'look': mod.LOOK, 'marks': marks, 'lamps': lamps, 'things': things, 'triangles': tris}, f, indent=1)
        f.write('\n')
    size = os.path.getsize(os.path.join(OUT, f'{lid}.glb')) / 1e6
    print(f'[{lid}] {len(meshes)} meshes, {tris} triangles, {len(lamps)} lamps, {len(marks)} marks, {size:.1f} MB, {time.time() - t:.0f} s')


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    for lid in [a for a in argv if not a.startswith('--')] or ALL:
        build(lid, '--save' in argv)
