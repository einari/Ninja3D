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
path = os.path.join(HERE, 'out', f'{cid}.blend')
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
anim = next(a for a in mod.anims(s) if a.name == J['clip'])
pose = anim.fn(J['share'])
if J.get('expr'):
    # a pose to try, written as the character's script would write it: M(P(...), H(L=..., R=...), G.FIST)
    from core3d import figure as G, moves as MV          # noqa: E402
    ns = {'P': MV.P, 'M': MV.M, 'G': G, 's': s, 'H': lambda L=None, R=None: MV.arms(s, L=L, R=R), 'BASE': pose}
    pose = eval(J['expr'], ns)
if anim.floor and J.get('plant', True):
    chains = getattr(mod, 'CHAINS', ())
    pose = Body(s, obs, skip=[b for c in chains for b in c.bones]).plant(solver, pose)
quats, hips_loc, scales, _, _ = solver.solve(pose)
if ar.animation_data:
    ar.animation_data.action = None
pbs = ar.pose.bones
for pb in pbs:
    pb.rotation_mode = 'QUATERNION'
    pb.rotation_quaternion = (1, 0, 0, 0)
    pb.location = (0, 0, 0)
    pb.scale = (1, 1, 1)
for b, q in quats.items():
    pbs[b].rotation_quaternion = q
pbs['hips'].location = hips_loc
pbs['root'].location = solver.R['root'].inverted() @ Vector(pose.get('rootloc', (0, 0, 0)))
bl = getattr(solver, 'bone_locs', {})
for b in solver.order:
    if b.startswith('prop'):
        pbs[b].location = bl.get(b, Vector((0, 0, 0)))
    if b in scales:
        pbs[b].scale = (scales[b],) * 3
# the sword: on the back or in the hand, as the clip says
mode = (anim.props or {}).get('sword', 'back')
for o in obs:
    if o.name.endswith('_sword'):
        o.hide_render = mode == 'hand'
    if o.name.endswith(('_blade', '_sheath')):
        o.hide_render = mode != 'hand'

sc = bpy.context.scene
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
