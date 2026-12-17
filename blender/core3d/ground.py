"""Keeps characters on the ground.

The poses are authored around the ankles, so a pitched foot, a thick sole or a
body lying down would otherwise sink into the floor.  ``Body.plant`` poses the
real mesh: each foot that dips below the floor gets its ankle raised by as much
(the knee takes it up), and whatever is still below lifts the whole body.
"""
from __future__ import annotations

import copy

import numpy as np
from mathutils import Vector


class Body:
    def __init__(self, s, obs, skip=()):
        self.s = s
        co, idx, wgt = [], [], []
        names = s.order()
        no = {b: i for i, b in enumerate(names)}
        for o in obs:
            g = {v.index: v.name for v in o.vertex_groups}
            for v in o.data.vertices:
                ws = sorted(((e.weight, no[g[e.group]]) for e in v.groups if g.get(e.group) in no and e.weight > 0), reverse=True)[:4]
                if not ws:
                    continue
                top = names[ws[0][1]]
                if top.startswith(('prop', 'aura')) or top in skip:
                    continue                    # weapons, props and hair may touch the floor
                t = sum(w for w, _ in ws)
                ws += [(0.0, 0)] * (4 - len(ws))
                co.append((*v.co, 1.0))
                idx.append([i for _, i in ws])
                wgt.append([w / t for w, _ in ws])
        self.co, self.idx, self.wgt = np.array(co), np.array(idx), np.array(wgt)
        self.names = names
        self.rest = np.array([s.head(b) for b in names])
        dom = self.idx[:, 0]
        self.sole = {}
        for side in 'LR':
            ids = [no[b] for b in (f'foot.{side}', f'toe.{side}') if b in no]
            if ids:
                self.sole[side] = np.isin(dom, ids)

    def heights(self, head, world, sel=None):
        """Height of the posed vertices above the floor"""
        co, idx, wgt = (self.co, self.idx, self.wgt) if sel is None else (self.co[sel], self.idx[sel], self.wgt[sel])
        row = np.array([np.array(world[b])[2] for b in self.names])     # z row of each bone's rotation
        off = np.array([head[b][2] for b in self.names]) - (row * self.rest).sum(1)
        z = np.einsum('nkj,nj->nk', row[idx], co[:, :3]) + off[idx]
        return (z * wgt).sum(1)

    def plant(self, solver, pose):
        pose = copy.deepcopy(pose)
        for _ in range(2):
            _, _, _, head, world = solver.solve(pose)
            done = True
            for side, sel in self.sole.items():
                spec = pose.get('ik', {}).get(side)
                if spec is None or not sel.any():
                    continue
                low = float(self.heights(head, world, sel).min())
                if low < -1e-4:
                    up = solver._root.inverted() @ Vector((0, 0, -low))
                    k = 'pos' if 'pos' in spec else 'off'
                    spec[k] = tuple(a + b for a, b in zip(spec.get(k, (0, 0, 0)), up))
                    done = False
            if done:
                break
        _, _, _, head, world = solver.solve(pose)
        low = float(self.heights(head, world).min())
        if low < -1e-4:
            r = pose.get('rootloc', (0, 0, 0))
            pose['rootloc'] = (r[0], r[1], r[2] - low)
        return pose
