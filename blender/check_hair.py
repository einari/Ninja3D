"""Does hair (or loose cloth) go into the body?  Measures the finished characters, every clip.

    blender --background --factory-startup --python blender/check_hair.py -- [ids...] [--all-chains] [--step=2]

For each clip: how many of the loose vertices are more than 8 mm inside the body, and
deeper than they are modelled (roots are in the scalp), at worst and on average (percent), how deep, and when.
"""
import importlib
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from core3d.contact import Skin, depth  # noqa: E402

CLOTH = ('kilt', 'rag', 'cape', 'hem', 'flap', 'paunch', 'medal', 'prop')


def check(cid, every, step):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'characters', f'{cid}.blend'))
    mod = importlib.import_module(f'characters.{cid}')
    s = mod.skeleton()
    ar = bpy.data.objects[f'{mod.NAME}_rig']
    obs = sorted((o for o in ar.children if o.type == 'MESH'), key=lambda o: o.name)
    loose = [b for c in mod.CHAINS for b in c.bones]
    hair = [b for b in loose if every or not b.startswith(CLOTH)]
    if not hair:
        return
    sk = Skin(s, obs, loose)
    hb = np.array([b in hair for b in sk.names])
    sel = np.where((sk.wgt * hb[sk.idx]).sum(1) > 0.5)[0]
    sel = sel[:: max(1, len(sel) // 700)]
    rest = sk.rest_tree()
    d0 = np.array([depth(rest, Vector(sk.co[i]))[0] for i in sel])
    print(f'== {cid}: {len(sk.faces)} outer faces, {len(sel)} loose points; at rest {100 * (d0 < -0.008).mean():.0f}% inside, {d0.min() * 100:.1f} cm')
    sc = bpy.context.scene
    inv = {b.name: b.matrix_local.inverted() for b in ar.data.bones}
    for act in bpy.data.actions:
        if act.name not in {a.name for a in mod.anims(s)}:
            continue
        ar.animation_data.action = act
        if hasattr(ar.animation_data, 'action_slot') and act.slots:
            ar.animation_data.action_slot = act.slots[0]
        res = []
        for f in range(0, int(act.frame_range[1]) + 1, step):
            sc.frame_set(f)
            M = np.array([np.array(ar.pose.bones[b].matrix @ inv[b]) for b in sk.names])

            def at(i):
                p = np.concatenate([sk.co[i], np.ones((len(i), 1))], 1)
                return np.einsum('nk,nki->ni', sk.wgt[i], np.einsum('nkij,nj->nki', M[sk.idx[i]], p)[..., :3])
            t = sk.tree_of(at(sk.used))
            hit = [depth(t, Vector(p)) for p in at(sel)]
            d = np.array([h[0] for h in hit])
            skull = np.array([h[2] is not None and sk.names[sk.top[h[2]]] in ('head', 'jaw') for h in hit])
            bad = d < np.minimum(-0.008, d0 - 0.008)
            res.append((100 * bad.mean(), d[bad].min() * 100 if bad.any() else 0, f, 100 * (bad & ~skull).mean()))
        w = max(res)
        print(f'   {act.name:14s} worst {w[0]:3.0f}% (frame {w[2]:3d})  mean {np.mean([r[0] for r in res]):3.0f}%  without the head {max(r[3] for r in res):3.0f}% / {np.mean([r[3] for r in res]):3.0f}%  deepest {min(r[1] for r in res):6.1f} cm')


argv = sys.argv[sys.argv.index('--') + 1:]
step = next((int(a[7:]) for a in argv if a.startswith('--step=')), 2)
for c in [a for a in argv if not a.startswith('--')] or ['sean', 'manolo', 'fatsy', 'scotty', 'willy', 'rastaman', 'stinky']:
    check(c, '--all-chains' in argv, step)
