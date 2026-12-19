"""Runs inside the open Blender (sent by tools/blender/roto.py): pose a character at a moment of a clip, as the
build would, and render it through the camera of a shot.  Parameters in /tmp/n3d/roto.json."""
import importlib
import json
import math
import os
import sys

import bpy
from mathutils import Vector

J = json.load(open('/tmp/n3d/roto.json'))
ROOT = J['root']
HERE = os.path.join(ROOT, 'blender')
if HERE not in sys.path:
    sys.path.insert(0, HERE)
for name in [m for m in sys.modules if m.startswith(('core3d', 'characters'))]:
    del sys.modules[name]                      # the modules as they are on disk now
from core3d.rig import Solver                  # noqa: E402
from core3d.ground import Body                 # noqa: E402

cid = J['char']
path = os.path.join(HERE, 'characters', f'{cid}.blend')
seen = bpy.app.driver_namespace.setdefault('roto_built', {})
if os.path.abspath(bpy.data.filepath) != path or seen.get(path) != os.path.getmtime(path):      # another character, or a new build
    bpy.ops.wm.open_mainfile(filepath=path)
    seen[path] = os.path.getmtime(path)
mod = importlib.import_module(f'characters.{cid}')
ar = bpy.data.objects[f'{mod.NAME}_rig']
obs = sorted((o for o in ar.children if o.type == 'MESH'), key=lambda o: o.name)
s = mod.skeleton()
s._blender_rest = {b.name: b.matrix_local.to_3x3() for b in ar.data.bones}
solver = Solver(s)
act = bpy.data.actions.get(J['clip'])
if act is None:
    raise SystemExit(f"no clip {J['clip']} in {path}")
meta = json.loads(act['n3d']) if act.get('n3d') else {}
sc = bpy.context.scene
pbs = ar.pose.bones
for pb in pbs:
    pb.rotation_mode = 'QUATERNION'
ar.animation_data_create()
ar.animation_data.action = act
if getattr(ar.animation_data, 'action_slot', True) is None and act.slots:
    ar.animation_data.action_slot = act.slots[0]
f0, f1 = act.frame_range
frame = f0 + J['share'] * (f1 - f0)


def show(fr):
    sc.frame_set(int(fr), subframe=fr - int(fr))
    bpy.context.view_layer.update()


show(frame)                                    # the clip as the Blender file has it: that is the source
if J.get('expr'):
    # a pose to try, written as the character's script would write it: M(P(...), H(L=..., R=...), G.FIST).
    # BASE is the script's own pose at this moment (not the file's, if that was changed by hand).
    from core3d import figure as G, moves as MV          # noqa: E402
    anim = next((a for a in mod.anims(s) if a.name == J['clip']), None)
    base = anim.fn(J['share']) if anim else {}
    ns = {'P': MV.P, 'M': MV.M, 'G': G, 's': s, 'H': lambda L=None, R=None: MV.arms(s, L=L, R=R), 'BASE': base}
    pose = eval(J['expr'], ns)
    chains = [b for c in getattr(mod, 'CHAINS', ()) for b in c.bones]
    if (anim.floor if anim else True) and J.get('plant', True):
        pose = Body(s, obs, skip=chains).plant(solver, pose)
    quats, hips_loc, scales, _, _ = solver.solve(pose)
    quats = {b: q for b, q in quats.items() if b not in chains}          # hair and cloth keep their own motion
    if J.get('key'):
        # write it into the clip: in full from share a to b, eased in and out over `ease` frames each side
        a, b = (f0 + x * (f1 - f0) for x in J['key'])
        ease = float(J.get('ease', 4))
        old = {n: pbs[n].rotation_quaternion.copy() for n in quats}
        old_loc = pbs['hips'].location.copy()
        delta = {n: old[n].inverted() @ q for n, q in quats.items()}
        dloc = Vector(hips_loc) - old_loc
        from mathutils import Quaternion              # noqa: E402
        ident = Quaternion()
        for fr in range(max(int(f0), math.floor(a - ease)), min(int(f1), math.ceil(b + ease)) + 1):
            w = 1.0 if a <= fr <= b else max(0.0, 1.0 - (a - fr if fr < a else fr - b) / max(ease, 1e-6))
            w = w * w * (3 - 2 * w)
            if w <= 0:
                continue
            show(fr)
            for n, d in delta.items():
                pbs[n].rotation_quaternion = pbs[n].rotation_quaternion @ ident.slerp(d, w)
                pbs[n].keyframe_insert('rotation_quaternion', frame=fr, group=n)
            pbs['hips'].location = pbs['hips'].location + dloc * w
            pbs['hips'].keyframe_insert('location', frame=fr, group='hips')
        bpy.ops.wm.save_mainfile()
        seen[path] = os.path.getmtime(path)
        show(frame)
        print('keyed', J['clip'], 'frames', round(a, 1), 'to', round(b, 1))
    else:
        ar.animation_data.action = None
        for pb in pbs:
            pb.rotation_quaternion = (1, 0, 0, 0)
            pb.location = (0, 0, 0)
            pb.scale = (1, 1, 1)
        for b, q in quats.items():
            pbs[b].rotation_quaternion = q
        pbs['hips'].location = hips_loc
        pbs['root'].location = solver.R['root'].inverted() @ Vector(pose.get('rootloc', (0, 0, 0)))
        for b in solver.order:
            if b in scales:
                pbs[b].scale = (scales[b],) * 3
# the sword: on the back or in the hand, as the clip says
mode = (meta.get('props') or {}).get('sword', 'back')
for o in obs:
    if o.name.endswith('_sword'):
        o.hide_render = mode == 'hand'
    if o.name.endswith(('_blade', '_sheath')):
        o.hide_render = mode != 'hand'

cam = bpy.data.objects.get('RotoCam')
if cam is None:
    cam = bpy.data.objects.new('RotoCam', bpy.data.cameras.new('RotoCam'))
    sc.collection.objects.link(cam)
g2b = lambda v: Vector((v[0], -v[2], v[1]))    # glTF (y up) to Blender (z up)
eye, at = g2b(J['eye']), g2b(J['at'])
cam.location = eye
cam.rotation_euler = (eye - at).to_track_quat('Z', 'Y').to_euler()
cam.data.sensor_fit = 'VERTICAL'
cam.data.angle_y = J['fov']
cam.data.clip_start, cam.data.clip_end = 0.02, 500
# the picture of 1996 behind the camera's view, for posing by hand in the viewport
cam.data.show_background_images = True
cam.data.background_images.clear()
if J.get('picture'):
    bg = cam.data.background_images.new()
    bg.image = bpy.data.images.load(J['picture'], check_existing=False)
    bg.alpha = 0.5
    bg.frame_method = 'STRETCH'
    bg.display_depth = 'FRONT'
sc.camera = cam
sc.render.engine = 'BLENDER_WORKBENCH'
sc.display.shading.light = 'FLAT'
sc.display.shading.color_type = 'TEXTURE'
sc.display.shading.show_object_outline = True
sc.display.shading.object_outline_color = (1, 1, 0)
sc.render.resolution_x, sc.render.resolution_y = J['size']
sc.render.resolution_percentage = 100
sc.render.film_transparent = True
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGBA'
sc.render.filepath = J['out']
bpy.context.view_layer.update()
bpy.ops.render.render(write_still=True)
# where the joints fall in the picture (pixels, from the top left), to fit a pose by numbers
from bpy_extras.object_utils import world_to_camera_view      # noqa: E402
W, Hh = J['size']
out = []
for b in ('head', 'chest', 'hips', 'upperarm.L', 'forearm.L', 'hand.L', 'upperarm.R', 'forearm.R', 'hand.R', 'shin.L', 'foot.L', 'shin.R', 'foot.R'):
    if b in pbs:
        v = world_to_camera_view(sc, cam, ar.matrix_world @ pbs[b].head)
        out.append(f'{b} {round(v.x * W)},{round((1 - v.y) * Hh)} d{v.z:.2f}')
# which way the face looks, seen from the camera (x right, y up, z at us): 0,0,1 is straight into the lens
Rc = cam.matrix_world.to_3x3().inverted() @ (ar.matrix_world @ pbs['head'].matrix).to_3x3()
for nm, col in (('face', 2), ('crown', 1)):
    v = Rc.col[col]
    out.append(f'{nm} {v.x:.2f},{v.y:.2f},{v.z:.2f}')
print('posed', cid, J['clip'], round(J['share'], 3), '|', '  '.join(out))
