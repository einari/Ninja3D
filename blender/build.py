"""The characters of Ninja 3D.  Their Blender files are the source.

    blender --background --factory-startup --python blender/build.py -- [ids...] [--generate | --anims] [--only=a,b] [--force] [--preview] [--anim-preview] [--no-export] [--showcase]

``blender/characters/<id>.blend`` holds a character: the rig, the skinned and painted mesh, and one action per
clip (its title, source, events and so on in the action's custom property ``n3d``).  Sculpt, paint, pose and key
in it by hand and save; then

- no flag: **export** what is in the file to ``assets/characters/<id>.glb`` and ``<id>.json``.  Nothing is made
  by script.
- ``--anims`` (also ``--reuse-mesh``): write the clips of ``blender/characters/<id>.py`` into the file again, then
  export.  A clip that was changed in Blender since the script wrote it is left alone (its keys no longer match
  the mark the script left, ``n3d_hash``); ``--force`` overwrites those too, ``--only=a,b`` limits it to some.
- ``--generate``: make the mesh again from the script as well.  Work done on the mesh by hand is lost; clips
  changed by hand are carried over.

The viewer's ``assets/characters/index.json`` is regenerated from all the ``<id>.json``.
``--showcase`` also writes ``out/<id>_showcase.blend`` (lit scene, every clip on the timeline) and ``<id>_sculpt.blend``.
"""
import hashlib
import importlib
import json
import math
import os
import sys
import tempfile

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from core3d.anim import FPS, bake, reset_pose  # noqa: E402
from core3d.contact import Collider  # noqa: E402
from core3d.ground import Body  # noqa: E402
from core3d import showcase  # noqa: E402
from core3d.rig import Solver, build_armature  # noqa: E402
from core3d.shapes import Builder, make_material  # noqa: E402

TEAM = ['eivind', 'jack', 'joachim', 'mikael', 'olepetter', 'kim', 'stein', 'einar', 'sigurd', 'roar', 'chester', 'jan', 'badla', 'che']   # one body, a table of numbers: characters/cast.py
ALL = ['ninja', 'kid', 'mutant', *TEAM]
OUT_BLEND = os.path.join(HERE, 'out')
SRC = os.path.join(HERE, 'characters')            # the characters' own Blender files: the source
OUT_ASSETS = os.path.join(ROOT, 'assets', 'characters')
PREVIEW = os.environ.get('NINJA3D_PREVIEW', '/tmp/ninja3d_preview')


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = FPS
    bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'


def build_parts(mod, s):
    """The simple characters: one mesh made of coloured parts."""
    ar = build_armature(s, mod.NAME)
    mats = {}
    for k, v in mod.materials().items():
        if isinstance(v, str):
            v = {'color': v}
        mats[k] = make_material(k, **v)
    B = Builder(s, mats)
    mod.body(B)
    return ar, [B.finish(mod.NAME, ar, **getattr(mod, 'BUILD', {}))]


def build_sculpted(cid, mod, s, reuse):
    """Characters with their own ``build_mesh`` (sculpt, retopology, bakes).  The sculpt goes
    to ``<id>_sculpt.blend``; ``reuse`` takes the finished mesh from the last ``<id>.blend``."""
    path = os.path.join(SRC, f'{cid}.blend')
    if reuse and os.path.exists(path):
        ar, obs = open_source(cid, mod.NAME)
        s._blender_rest = {b.name: b.matrix_local.to_3x3() for b in ar.data.bones}
        return ar, obs
    ar = build_armature(s, mod.NAME)
    obs, sculpt = mod.build_mesh(s, ar)
    for im in bpy.data.images:
        if im.has_data and not im.packed_file:
            im.pack()
    for o in sculpt:
        o.hide_render = False
        o.hide_set(False)
    bpy.data.libraries.write(os.path.join(tempfile.gettempdir(), f'{cid}_sculpt_parts.blend'), set(sculpt))
    for o in sculpt:
        bpy.data.objects.remove(o)
    bpy.data.orphans_purge(do_recursive=True)
    col = bpy.data.collections.new(mod.NAME)
    bpy.context.scene.collection.children.link(col)
    for o in (ar, *obs):
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
    ar.show_in_front = True
    ar.data.display_type = 'STICK'
    return ar, obs


# ---------------------------------------------------------------------------
# The Blender file as the source: clips and what the game needs to know of them
# ---------------------------------------------------------------------------

def fcurves(act):
    """All F-curves of an action (Blender 5: in the channel bags of its layers)."""
    if hasattr(act, 'fcurves'):
        return list(act.fcurves)
    out = []
    for layer in act.layers:
        for strip in layer.strips:
            for slot in act.slots:
                bag = strip.channelbag(slot)
                if bag:
                    out.extend(bag.fcurves)
    return out


def action_hash(act):
    """A mark of an action's keys: differs as soon as a key is moved, added or removed by hand."""
    h = hashlib.md5()
    for fc in sorted(fcurves(act), key=lambda f: (f.data_path, f.array_index)):
        n = len(fc.keyframe_points)
        co = [0.0] * (2 * n)
        fc.keyframe_points.foreach_get('co', co)
        h.update(f'{fc.data_path}[{fc.array_index}]{n}'.encode())
        h.update(','.join(f'{v:.4f}' for v in co).encode())
    return h.hexdigest()


def by_hand(act):
    """Was this clip changed (or made) in Blender, not by the script?"""
    return act.get('n3d_hash') != action_hash(act)


def meta_of(act, fps, order=999):
    """What the game is told about a clip: from the action's ``n3d`` property, or from the action itself."""
    m = json.loads(act['n3d']) if act.get('n3d') else {}
    n = act.frame_range[1] - act.frame_range[0]
    m.setdefault('name', act.name)
    m.setdefault('title', act.name)
    m.setdefault('source', '')
    m.setdefault('loop', bool(act.use_cyclic))
    m.setdefault('events', [])
    m.setdefault('order', order)
    m['duration'] = round(n / fps, 3)          # the keys decide how long it is
    return m


def stamp(act, a, order):
    """Write a script clip's data on its action, and the mark of its keys."""
    act['n3d'] = json.dumps({
        'name': a.name, 'title': a.title or a.name, 'source': a.source, 'loop': a.loop, 'order': order,
        'events': [{'time': round(t, 3), 'name': n} for t, n in a.events],
        **({'blend': a.blend} if a.blend is not None else {}),
        **({'props': a.props} if a.props else {}),
    })
    act['n3d_hash'] = action_hash(act)


def open_source(cid, name):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(SRC, f'{cid}.blend'))
    ar = bpy.data.objects[f'{name}_rig']
    reset_pose(ar)
    return ar, sorted((o for o in ar.children if o.type == 'MESH'), key=lambda o: o.name)


def carry_over(cid, names):
    """Bring the named actions over from the character's file as it was before this build."""
    path = os.path.join(SRC, f'{cid}.blend')
    if not names or not os.path.exists(path):
        return
    with bpy.data.libraries.load(path) as (src, dst):
        dst.actions = [n for n in src.actions if n in names]
    for act in dst.actions:
        act.use_fake_user = True


def hand_made(cid):
    """Names of the clips in the character's file that were changed in Blender."""
    path = os.path.join(SRC, f'{cid}.blend')
    if not os.path.exists(path):
        return []
    with bpy.data.libraries.load(path) as (src, dst):
        dst.actions = list(src.actions)
    names = [a.name for a in dst.actions if by_hand(a)]
    for a in dst.actions:
        bpy.data.actions.remove(a)
    return names


def build(cid, args):
    reset_scene()
    mod = importlib.import_module('characters.cast' if cid in TEAM else f'characters.{cid}')
    importlib.reload(mod)
    if cid in TEAM:
        mod = mod.character(cid)
    s = mod.skeleton()
    script = args.get('generate') or args.get('reuse')          # is anything made by the script this time?
    keep = []
    if not script:
        ar, obs = open_source(cid, mod.NAME)
    elif hasattr(mod, 'build_mesh'):
        if args.get('generate') and not args.get('force'):
            keep = hand_made(cid)
            reset_scene()
        ar, obs = build_sculpted(cid, mod, s, args.get('reuse'))
        if keep:
            carry_over(cid, keep)
    else:
        ar, obs = build_parts(mod, s)
    fps = getattr(mod, 'FPS', FPS)
    sc = bpy.context.scene
    sc.render.fps = fps
    ob = obs[0]
    tris = sum(len(p.vertices) - 2 for o in obs for p in o.data.polygons)
    zs = [v.co.z for v in ob.data.vertices]
    height = max(zs) - min(zs)
    print(f'[{cid}] mesh: {sum(len(o.data.vertices) for o in obs)} verts, {tris} tris, height {height:.2f} m, '
          f'{sum(len(o.data.materials) for o in obs)} materials')

    anims = []
    if script:
        solver = Solver(s)
        anims = mod.anims(s) if not args.get('no_anims') else []
        chains = getattr(mod, 'CHAINS', ())
        body = Body(s, [o for o in obs if not o.name.endswith(('_cross', '_drape', '_knot', '_flap', '_loom'))], skip=[b for c in chains for b in c.bones])
        contact = Collider(s, obs, chains) if chains and anims else None
        only = args.get('only')
        for i, a in enumerate(anims):
            old = bpy.data.actions.get(a.name)
            if old is not None:
                if only and a.name not in only:
                    continue
                if not args.get('force') and by_hand(old):
                    print(f'[{cid}] {a.name}: changed in Blender, kept (--force to write it from the script)')
                    continue
                bpy.data.actions.remove(old)
            stamp(bake(ar, solver, a, fps, chains, body, contact), a, i)
        reset_pose(ar)
        sc.frame_set(0)
        os.makedirs(SRC, exist_ok=True)
        if hasattr(mod, 'build_mesh'):
            showcase.tidy(ar, anims)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SRC, f'{cid}.blend'), compress=hasattr(mod, 'build_mesh'))
        reset_pose(ar)
    # the clips as the file has them now, in the script's order, then any made by hand
    clips = sorted((meta_of(act, fps, 999) for act in bpy.data.actions if fcurves(act)), key=lambda m: (m['order'], m['name']))
    hand = [m['name'] for m in clips if by_hand(bpy.data.actions[m['name']])]
    print(f'[{cid}] {len(clips)} clips' + (f', by hand: {", ".join(hand)}' if hand else ''))

    if not args.get('no_export'):
        os.makedirs(OUT_ASSETS, exist_ok=True)
        bpy.ops.object.select_all(action='DESELECT')
        for o in (ar, *obs):
            o.select_set(True)
        bpy.context.view_layer.objects.active = ar
        bpy.ops.export_scene.gltf(
            filepath=os.path.join(OUT_ASSETS, f'{cid}.glb'),
            export_format='GLB',
            use_selection=True,
            export_animation_mode='ACTIONS',
            export_anim_single_armature=True,
            export_force_sampling=True,
            export_frame_step=1,
            export_def_bones=False,
            export_yup=True,
            export_apply=False,
            **{'export_image_format': 'AUTO', **getattr(mod, 'EXPORT', {})},
        )
        meta = {
            'id': cid,
            'name': mod.NAME,
            'title': getattr(mod, 'TITLE', mod.NAME),
            'description': getattr(mod, 'DESCRIPTION', ''),
            'file': f'characters/{cid}.glb',
            'height': round(height, 3),
            'triangles': tris,
            'animations': [{k: v for k, v in m.items() if k != 'order'} for m in clips],
        }
        with open(os.path.join(OUT_ASSETS, f'{cid}.json'), 'w') as f:
            json.dump(meta, f, indent=2)
            f.write('\n')
    if args.get('preview'):
        preview_views(cid, ar, ob)
    if args.get('anim_preview'):
        preview_anims(cid, ar, ob, anims, args.get('only'))
    if hasattr(mod, 'build_mesh') and args.get('showcase'):
        showcase.build(cid, mod.NAME, anims, OUT_BLEND, render=True, stills=getattr(mod, 'STILLS', None))


def write_index():
    chars = []
    for cid in ALL:
        p = os.path.join(OUT_ASSETS, f'{cid}.json')
        if os.path.exists(p):
            with open(p) as f:
                m = json.load(f)
            chars.append({k: m[k] for k in ('id', 'name', 'title', 'description', 'file', 'height')} | {
                'animations': [a['name'] for a in m['animations']]})
    os.makedirs(OUT_ASSETS, exist_ok=True)
    with open(os.path.join(OUT_ASSETS, 'index.json'), 'w') as f:
        json.dump({'characters': chars}, f, indent=2)
        f.write('\n')


# ---------------------------------------------------------------------------
# Previews (workbench renders for checking shapes and poses)
# ---------------------------------------------------------------------------

def _setup_render(size=360):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'TEXTURE'
    sc.display.shading.show_cavity = True
    sc.display.shading.show_object_outline = True
    sc.render.resolution_x = size
    sc.render.resolution_y = size
    sc.render.film_transparent = False
    if sc.world is None:
        sc.world = bpy.data.worlds.new('w')
    sc.world.color = (0.18, 0.18, 0.2)
    cam = bpy.data.objects.get('PreviewCam')
    if cam is None:
        cd = bpy.data.cameras.new('PreviewCam')
        cd.type = 'ORTHO'
        cam = bpy.data.objects.new('PreviewCam', cd)
        sc.collection.objects.link(cam)
    sc.camera = cam
    return sc, cam


def _aim(cam, yaw_deg, height, dist=6.0, pitch=8.0, scale=2.4):
    from mathutils import Euler, Vector
    yaw = math.radians(yaw_deg)
    p = math.radians(pitch)
    target = Vector((0, 0, height / 2))
    d = Vector((math.sin(yaw) * math.cos(p), -math.cos(yaw) * math.cos(p), math.sin(p)))
    cam.location = target + d * dist
    cam.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    cam.data.ortho_scale = scale


def preview_views(cid, ar, ob):
    sc, cam = _setup_render(420)
    zs = [v.co.z for v in ob.data.vertices]
    h = max(zs)
    os.makedirs(os.path.join(PREVIEW, cid), exist_ok=True)
    for yaw in (0, 35, 90, 180):
        _aim(cam, yaw, h, scale=max(h * 1.15, 1.2))
        sc.render.filepath = os.path.join(PREVIEW, cid, f'view_{yaw:03d}.png')
        bpy.ops.render.render(write_still=True)
    # head close up
    hz = max((v.co.z for v in ob.data.vertices if abs(v.co.x) < 0.02 and v.co.y < 0), default=h)
    _aim(cam, 20, (hz - 0.12) * 2, scale=0.42, pitch=4)
    sc.render.filepath = os.path.join(PREVIEW, cid, 'view_head.png')
    bpy.ops.render.render(write_still=True)


def preview_anims(cid, ar, ob, anims, only=None, frames=6, yaw=35):
    sc, cam = _setup_render(300)
    zs = [v.co.z for v in ob.data.vertices]
    h = max(zs)
    d = os.path.join(PREVIEW, cid, 'anims')
    os.makedirs(d, exist_ok=True)
    for a in anims:
        if only and a.name not in only:
            continue
        act = bpy.data.actions[a.name]
        ar.animation_data.action = act
        n = int(act.frame_range[1])
        for i in range(frames):
            f = round(i * n / max(frames - 1, 1))
            sc.frame_set(f)
            _aim(cam, yaw, h, scale=max(h * 1.4, 1.4))
            sc.render.filepath = os.path.join(d, f'{a.name}_{i}.png')
            bpy.ops.render.render(write_still=True)
    ar.animation_data.action = None


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    ids = [a for a in argv if not a.startswith('--')]
    args = {
        'preview': '--preview' in argv,
        'anim_preview': '--anim-preview' in argv,
        'no_export': '--no-export' in argv,
        'no_anims': '--no-anims' in argv,
        'reuse': '--reuse-mesh' in argv or '--anims' in argv,
        'generate': '--generate' in argv,
        'force': '--force' in argv,
        'showcase': '--showcase' in argv,
    }
    for a in argv:
        if a.startswith('--only='):
            args['only'] = a.split('=', 1)[1].split(',')
    for cid in ids or ALL:
        build(cid, args)
    write_index()


if __name__ == '__main__':
    main()
