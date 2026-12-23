"""The .blend files meant for people: a tidy game file, a lit showcase scene with every
clip on the timeline, and the high resolution sculpt."""
from __future__ import annotations

import math
import os
import tempfile

import bpy
from mathutils import Vector


def viewport(shading='MATERIAL', camera=False):
    """What the file looks like when it is opened."""
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type != 'VIEW_3D':
                continue
            sp = area.spaces.active
            # (which kinds there are depends on the build of Blender, and in the background there may be fewer)
            try:
                sp.shading.type = shading
            except TypeError:
                pass
            sp.overlay.show_extras = False
            r3 = sp.region_3d
            if camera:
                r3.view_perspective = 'CAMERA'
            else:
                r3.view_perspective = 'PERSP'
                r3.view_location = (0, 0, 1.0)
                r3.view_distance = 3.6
                r3.view_rotation = Vector((-0.5, -1, 0.15)).to_track_quat('Z', 'Y')


def tidy(ar, anims):
    """Actions as assets with readable descriptions, the first clip on the rig."""
    for a in anims:
        act = bpy.data.actions.get(a.name)
        if not act:
            continue
        act.use_cyclic = a.loop
        act.asset_mark()
        act.asset_data.description = f'{a.title} ({a.source}, {a.duration:g} s{", loop" if a.loop else ""})'
    if anims:
        ar.animation_data.action = bpy.data.actions[anims[0].name]
        sc = bpy.context.scene
        sc.frame_start, sc.frame_end = 0, int(bpy.data.actions[anims[0].name].frame_range[1])
        sc.frame_set(0)
    viewport()


def _light(col, name, kind, loc, target, energy, color, size=1.0):
    ld = bpy.data.lights.new(name, kind)
    ld.energy, ld.color = energy, color
    if kind == 'AREA':
        ld.size = size
    ob = bpy.data.objects.new(name, ld)
    ob.location = loc
    ob.rotation_euler = (Vector(loc) - Vector(target)).to_track_quat('Z', 'Y').to_euler()
    col.objects.link(ob)
    return ob


def _material(name, color, rough, metal=0.0, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Emission Color'].default_value = (*color, 1)
    b.inputs['Emission Strength'].default_value = emit
    return m


def stage(target_z=1.0, width=3.4, res=(1600, 1600)):
    """Dark studio with a wet floor, warm key, violet rim and a pink glow."""
    sc = bpy.context.scene
    col = bpy.data.collections.new('Stage')
    sc.collection.children.link(col)
    w = bpy.data.worlds.new('Night')
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value = (0.012, 0.010, 0.030, 1)
    bg.inputs[1].default_value = 1.0
    sc.world = w
    me = bpy.data.meshes.new('Floor')
    me.from_pydata([(-60, 60, 0), (-60, -60, 0), (60, -60, 0), (60, 60, 0)], [], [(0, 1, 2, 3)])
    me.materials.append(_material('floor', (0.02, 0.02, 0.035), 0.42))
    fl = bpy.data.objects.new('Floor', me)
    col.objects.link(fl)
    t = (0, 0, target_z)
    _light(col, 'Key', 'AREA', (-2.4, -3.4, 3.4), t, 330, (1.0, 0.90, 0.78), 1.6)
    _light(col, 'Fill', 'AREA', (3.6, -2.6, 1.6), t, 70, (0.45, 0.55, 1.0), 2.5)
    _light(col, 'Rim violet', 'AREA', (2.6, 3.2, 3.0), t, 380, (0.62, 0.25, 1.0), 1.2)
    _light(col, 'Rim pink', 'AREA', (-3.2, 2.6, 1.6), t, 260, (1.0, 0.22, 0.62), 1.2)
    cd = bpy.data.cameras.new('Camera')
    cd.lens = 92
    cam = bpy.data.objects.new('Camera', cd)
    col.objects.link(cam)
    sc.camera = cam
    sc.render.engine = 'BLENDER_EEVEE'
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    for k, v in (('use_raytracing', True), ('taa_render_samples', 48)):
        if hasattr(sc.eevee, k):
            setattr(sc.eevee, k, v)
    return sc, col, cam


def aim(cam, yaw, pitch, dist, target):
    y, p = math.radians(yaw), math.radians(pitch)
    d = Vector((math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p)))
    cam.location = Vector(target) + d * dist
    cam.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()


def shot(path, cam, yaw, pitch, dist, target, res=None):
    sc = bpy.context.scene
    if res:
        sc.render.resolution_x, sc.render.resolution_y = res
    aim(cam, yaw, pitch, dist, target)
    sc.render.image_settings.file_format = 'PNG'
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


# clip, moment (0..1), camera (yaw, pitch, distance, target)
STILLS = {'sean': [('idle', 0.0, (-38, 4, 6.2, (0, -0.02, 0.98))), ('charged', 0.3, (-46, 3, 6.4, (0, 0.1, 0.86))),
                   ('intro_pose', 0.2, (-12, 0, 8.2, (0, 0, 1.2))), ('run', 0.34, (-62, 5, 6.2, (0, 0, 0.9)))]}


def build(cid, name, anims, out, render=True, gap=14, stills=None):
    """``<id>_showcase.blend`` from ``<id>.blend``: all clips as NLA strips one after the other."""
    parts = os.path.join(tempfile.gettempdir(), f'{cid}_sculpt_parts.blend')
    bpy.ops.wm.open_mainfile(filepath=os.path.join(out, f'{cid}.blend'))
    sc, col, cam = stage(res=(1600, 1600))
    ar = bpy.data.objects[f'{name}_rig']
    ar.hide_render = False
    ar.hide_set(True)
    ad = ar.animation_data
    ad.action = None
    track = ad.nla_tracks.new()
    track.name = 'Reel'
    f = 1
    fps = sc.render.fps
    for a in anims:
        act = bpy.data.actions[a.name]
        n = int(act.frame_range[1])
        st = track.strips.new(a.name, f, act)
        st.extrapolation = 'HOLD'
        if a.loop:
            st.repeat = max(1, math.ceil(1.6 * fps / n))
        sc.timeline_markers.new(a.title, frame=f)
        f = int(st.frame_end) + gap
    sc.frame_start, sc.frame_end = 1, f
    sc.frame_set(1)
    aim(cam, -48, 6, 6.4 if cid == 'sean' else 7.6, (0, 0, 0.98))
    viewport('MATERIAL', camera=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, f'{cid}_showcase.blend'), compress=True)
    if render:
        track.mute = True
        for clip, t, view in stills or STILLS.get(cid) or [(anims[0].name, 0.0, (-38, 4, 7.4, (0, -0.02, 1.05)))]:
            act = bpy.data.actions[clip]
            ad.action = act
            sc.frame_set(round(act.frame_range[1] * t))
            shot(os.path.join(out, f'{cid}_{clip}.png'), cam, *view, res=(1200, 1200))
    if os.path.exists(parts):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        with bpy.data.libraries.load(parts) as (src, dst):
            dst.objects = list(src.objects)
        sc, col, cam = stage()
        grp = bpy.data.collections.new(f'{name} sculpt')
        sc.collection.children.link(grp)
        for o in dst.objects:
            o.name = o.data.name = o.name.replace('_hi_', ' ').strip()
            grp.objects.link(o)
            md = o.modifiers.new('Decimate', 'DECIMATE')
            md.ratio = 0.35 if cid == 'sean' else 0.22
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.modifier_apply(modifier=md.name)
            o.data.shade_smooth()
        aim(cam, -30, 4, 6.2, (0, 0, 0.98))
        viewport('MATERIAL', camera=True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, f'{cid}_sculpt.blend'), compress=True)
        if render:
            shot(os.path.join(out, f'{cid}_sculpt.png'), cam, -30, 4, 6.2, (0, 0, 0.98), (1200, 1200))
