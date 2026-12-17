"""The outside of a character's body, posed: what hair and cloth must stay out of.

Clothes are hollow shells and what they cover is cut away, so the mesh has
inner walls facing the wrong way.  Only faces that see the open are kept; the
nearest of those tells how deep a point is inside, and which way is out.
"""
from __future__ import annotations

import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

NOT_BODY = ('prop', 'aura', 'index', 'middle', 'ring', 'pinky', 'thumb', 'finger')


def hemisphere(n=40):
    i = np.arange(n) + 0.5
    z = 1 - i / n
    a = i * 2.39996
    r = np.sqrt(1 - z * z)
    return np.stack([r * np.cos(a), r * np.sin(a), z], 1)


class Skin:
    """Vertices, weights and the outer faces of the body; ``loose`` = bones of hair and cloth"""

    def __init__(self, s, obs, loose):
        names = s.order()
        no = {b: i for i, b in enumerate(names)}
        co, idx, wgt, faces = [], [], [], []
        for o in obs:
            g = {v.index: no.get(v.name) for v in o.vertex_groups}
            base = len(co)
            for v in o.data.vertices:
                ws = sorted(((e.weight, g[e.group]) for e in v.groups if g.get(e.group) is not None and e.weight > 0), reverse=True)[:4] or [(1.0, 0)]
                t = sum(w for w, _ in ws)
                ws += [(0.0, 0)] * (4 - len(ws))
                co.append(tuple(v.co))
                idx.append([i for _, i in ws])
                wgt.append([w / t for w, _ in ws])
            o.data.calc_loop_triangles()
            faces += [tuple(base + i for i in t.vertices) for t in o.data.loop_triangles]
        self.names, self.no = names, no
        self.co, self.idx, self.wgt = np.array(co), np.array(idx), np.array(wgt)
        self.rest = np.array([s.head(b) for b in names])
        lo = np.zeros(len(names), bool)
        for b in names:
            lo[no[b]] = b in loose
        nb = np.array([b.startswith(NOT_BODY) for b in names])
        self.hair = (self.wgt * lo[self.idx]).sum(1)                                     # how much of it hangs loose
        body = (self.hair < 0.02) & ~nb[self.idx[:, 0]]
        faces = np.array([f for f in faces if body[list(f)].all()])
        tree = BVHTree.FromPolygons([Vector(c) for c in self.co], [tuple(map(int, f)) for f in faces])
        a, b, c = (self.co[faces[:, k]] for k in range(3))
        n = np.cross(b - a, c - a)
        ln = np.linalg.norm(n, axis=1)
        ok = ln > 1e-10
        faces, n, mid = faces[ok], n[ok] / ln[ok, None], ((a + b + c) / 3)[ok]
        dirs = hemisphere()
        keep = np.zeros(len(faces), bool)
        for i in range(len(faces)):
            z = n[i]
            x = np.cross(z, (1, 0, 0) if abs(z[0]) < 0.7 else (0, 1, 0))
            x /= np.linalg.norm(x)
            R = np.stack([x, np.cross(z, x), z])
            free = 0
            for d in dirs @ R:
                if tree.ray_cast(Vector(mid[i] + z * 0.0015), Vector(d), 3.0)[0] is None:
                    free += 1
                    if free > 4:
                        keep[i] = True
                        break
        faces = faces[keep]
        self.used, inv = np.unique(faces, return_inverse=True)
        self.faces = [tuple(map(int, f)) for f in inv.reshape(-1, 3)]
        # faces of the head, which hair grows out of
        self.top = self.idx[self.used, 0][inv.reshape(-1, 3)[:, 0]]

    def posed(self, head, world, sel):
        R = np.array([np.array(world[b]) for b in self.names])
        off = np.array([head[b] for b in self.names]) - np.einsum('bij,bj->bi', R, self.rest)
        i = self.idx[sel]
        return np.einsum('nk,nkj->nj', self.wgt[sel], np.einsum('nkij,nj->nki', R[i], self.co[sel]) + off[i])

    def tree(self, head, world):
        return self.tree_of(self.posed(head, world, self.used))

    def tree_of(self, verts):
        return BVHTree.FromPolygons([Vector(v) for v in verts], self.faces)

    def rest_tree(self):
        return self.tree_of(self.co[self.used])


def depth(tree, p, reach=0.4):
    """(distance outside the body, the way out, face); negative = inside"""
    loc, n, face, _ = tree.find_nearest(p, reach)
    if loc is None:
        return reach, None, None
    d = p - loc
    # straight behind a face = inside; past the rim of the surface the normal says nothing
    return (-d.length if d.dot(n) < -0.75 * d.length else d.length), n, face


class Collider:
    """Keeps chains of loose bones (dynamics.py) out of the body, all the way through a clip.

    Each bone carries sample points taken from the hair that hangs on it, so a
    broad mane stops at the shoulders and not at its middle line.  A bone whose
    points are inside turns about its head until they are out.
    """

    def __init__(self, s, obs, chains, gap=0.009, samples=40):
        self.skin = sk = Skin(s, obs, {b for c in chains for b in c.bones})
        self.gap = gap
        rest = sk.rest_tree()
        head = [i for i, b in enumerate(sk.names) if b in ('head', 'jaw')]
        self.is_head = np.isin(sk.top, head)
        self.points = {}
        self.axis = {b: (s.bones[b].tail - s.bones[b].head).normalized() for c in chains for b in c.bones}
        for c in chains:
            if not c.collide:
                continue
            row = [sk.no[b] for b in c.bones]
            hang = (sk.wgt * np.isin(sk.idx, row)).sum(1)
            top = sk.idx[:, 0]
            for k, b in enumerate(c.bones):
                ids = np.where((top == row[k]) & (hang > 0.35))[0]
                pick = []
                if len(ids):
                    co = sk.co[ids]
                    pick = [int(np.linalg.norm(co - np.array(s.bones[b].tail), axis=1).argmin())]
                    far = np.linalg.norm(co - co[pick[0]], axis=1)
                    while len(pick) < samples and far.max() > 0.012:
                        pick.append(int(far.argmax()))
                        far = np.minimum(far, np.linalg.norm(co - co[pick[-1]], axis=1))
                res = []
                for i in ids[pick] if pick else []:
                    q = Vector(sk.co[i])
                    d, _, f = depth(rest, q)
                    # roots stay in the scalp they grow from
                    if k == 0 and d < gap and f is not None and self.is_head[f]:
                        continue
                    # as the skin does it: bones above this one hold a part of the point
                    w = [float(sk.wgt[i][sk.idx[i] == r].sum()) for r in row]
                    held = [(1.0 - sum(w), q - s.bones[s.bones[c.bones[0]].parent].head)]
                    held += [(w[j], q - s.bones[c.bones[j]].head) for j in range(k)]
                    res.append((sum(w[k:]), q - s.bones[b].head, held))
                self.points[b] = res
        self.trees = []

    def clip(self, frames):
        self.trees = [self.skin.tree(f[4], f[5]) for f in frames]

    def resolve(self, frame, bone, hd, W, above, to, back, own_head, turns=12, most=0.2):
        """Turn ``W`` (bone at ``hd``) until its points are outside the body of ``frame``; -> W, whether it had to.
        ``above`` = (position, rotation) of the parent and the bones before it;
        ``to`` maps a point of this moment into that frame, ``back`` its directions the other way."""
        tree = self.trees[frame]
        pts = self.points.get(bone)
        if not pts:
            return W, False
        hit = False
        pts = [(w, q, sum((k * (above[j][0] + above[j][1] @ r - hd) for j, (k, r) in enumerate(held) if k > 1e-4), Vector())) for w, q, held in pts]
        for _ in range(turns):
            # every point that is inside has its say, the deepest the most: following only the worst one
            # makes a broad lock jump from side to side
            along = W @ self.axis[bone]
            push, want = Vector(), []
            for w, q, rest in pts:
                r = w * (W @ q)
                d, n, f = depth(tree, to(hd + rest + r))
                if d < self.gap - 0.0005 and n is not None and not (own_head and self.is_head[f]):
                    ax = r.cross(back(n))
                    ax -= along * ax.dot(along)              # swing only: a twist would not last
                    if ax.length > 0.012:
                        push += ax.normalized() * (self.gap - d)
                        want.append((self.gap - d, ax))
            if push.length < 1e-6:
                break
            push.normalize()
            turn = max((g / ax.dot(push) for g, ax in want if ax.dot(push) > 0.3 * ax.length), default=0.0)
            if turn <= 0:
                break
            hit = True
            turn = min(most, 0.08, turn)
            most -= turn
            W = Matrix.Rotation(turn, 3, push) @ W
            if most < 1e-4:                                  # the rest in the next step: nothing jumps
                break
        return W, hit
