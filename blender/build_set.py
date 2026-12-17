"""Build the places of Ninja 3D.

    blender --background --factory-startup --python blender/build_set.py -- [ids...] [--preview] [--no-export]

A set is the 3D place behind one or more paintings of 1996 (see docs/sets.md). Each module in
``blender/sets`` builds it with the environment kit (``core3d.env``, ``core3d.masonry``,
``core3d.surface``) and names points in it: where people stand (``at_*``) and where the cameras of
the shots stand and look (``cam_*``, ``look_*``).

Coordinates: metres, Blender z up; the camera of the painting looks along +y. Babylon (right
handed, y up) gets (x, z, -y).

Output: ``assets/sets/<id>.glb`` and ``<id>.json`` (marks and lamps in Babylon coordinates),
``blender/out/set_<id>.blend``; with ``--preview`` workbench renders from every ``cam_*`` mark.
"""
import importlib
import json
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from core3d.env import Env  # noqa: E402

ALL = ['alley', 'wasteland', 'street', 'tower', 'sky']
OUT_BLEND = os.path.join(HERE, 'out')
OUT = os.path.join(ROOT, 'assets', 'sets')
PREVIEW = os.environ.get('NINJA3D_PREVIEW', '/tmp/ninja3d_preview')


def babylon(p):
    p = Vector(p)
    return [round(p.x, 3), round(p.z, 3), round(-p.y, 3)]


def build(sid, args):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mod = importlib.import_module(f'sets.{sid}')
    importlib.reload(mod)
    E = Env(sid)
    mod.build(E)
    objs = E.finish()
    meshes = [o for o in objs if o.type == 'MESH']
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes)
    print(f'[{sid}] {len(meshes)} meshes, {tris} tris, {len(E.lights)} lamps, {len(E.markers)} marks')
    os.makedirs(OUT_BLEND, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_BLEND, f'set_{sid}.blend'), compress=True)
    if args.get('preview'):
        preview(sid, E)
    if not args.get('no_export'):
        for o in objs:
            if o.type == 'EMPTY':
                bpy.data.objects.remove(o)
        os.makedirs(OUT, exist_ok=True)
        bpy.ops.export_scene.gltf(
            filepath=os.path.join(OUT, f'{sid}.glb'), export_format='GLB', export_yup=True, export_apply=True,
            export_lights=False, export_cameras=False, export_extras=False, export_image_format='WEBP',
            export_image_quality=82,
        )
        lamps = [{'name': l['name'], 'pos': babylon(E.markers[l['name']][0]), 'color': l['color'], 'power': l['intensity'],
                  'range': l['range']} for l in E.lights]
        meta = {
            'id': sid,
            'title': getattr(mod, 'TITLE', sid),
            'paintings': getattr(mod, 'PAINTINGS', []),
            'marks': {k: babylon(v[0]) for k, v in E.markers.items() if not any(k == l['name'] for l in E.lights)},
            'lamps': lamps,
            'triangles': tris,
        }
        with open(os.path.join(OUT, f'{sid}.json'), 'w') as f:
            json.dump(meta, f, indent=1)
            f.write('\n')


def preview(sid, E):
    """Workbench renders from every camera mark, looking at its ``look_`` mark."""
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'TEXTURE'
    sc.display.shading.show_cavity = True
    sc.render.resolution_x = 640
    sc.render.resolution_y = 512
    if sc.world is None:
        sc.world = bpy.data.worlds.new('w')
    sc.world.color = (0.02, 0.02, 0.05)
    cd = bpy.data.cameras.new('cam')
    cd.sensor_fit = 'VERTICAL'
    cd.clip_start = 0.05
    cd.clip_end = 20000
    cam = bpy.data.objects.new('cam', cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    d = os.path.join(PREVIEW, 'sets')
    os.makedirs(d, exist_ok=True)
    for name, (pos, fov) in E.markers.items():
        if not name.startswith('cam_'):
            continue
        look = E.markers.get('look_' + name[4:])
        if not look:
            continue
        cd.angle = math.radians(fov) if fov else 0.8
        cam.location = pos
        cam.rotation_euler = (look[0] - pos).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(d, f'{sid}_{name[4:]}.png')
        bpy.ops.render.render(write_still=True)


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    ids = [a for a in argv if not a.startswith('--')]
    args = {'preview': '--preview' in argv, 'no_export': '--no-export' in argv}
    for sid in ids or ALL:
        build(sid, args)


if __name__ == '__main__':
    main()
