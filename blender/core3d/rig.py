"""Skeleton definition, Blender armature creation and a small FK/IK pose solver.

Conventions (Blender space, Z up):
  * Characters stand at the origin and face -Y. Their left side is +X.
  * Bones ending in ``.L`` are mirrored to ``.R`` (x negated).
  * Pose rotations are authored as Euler XYZ degrees in *rest-aligned armature
    axes*: a rotation (x, y, z) on a bone rotates it about the armature axes as
    they are carried along by its parents.  +X tips the top of a bone forward
    (a torso leans forward, a hanging limb swings back), +Y tilts the top
    towards the character's left, +Z turns to the character's left.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from mathutils import Euler, Matrix, Quaternion, Vector

FORWARD = Vector((0.0, -1.0, 0.0))
UP = Vector((0.0, 0.0, 1.0))


def V(*a) -> Vector:
    if len(a) == 1:
        a = a[0]
    return Vector((float(a[0]), float(a[1]), float(a[2])))


def mirror_name(name: str) -> str:
    if name.endswith('.L'):
        return name[:-2] + '.R'
    if name.endswith('.R'):
        return name[:-2] + '.L'
    return name


def mirror_vec(v) -> Vector:
    return Vector((-v[0], v[1], v[2]))


@dataclass
class BoneDef:
    name: str
    head: Vector
    tail: Vector
    parent: str | None
    deform: bool = True
    roll_up: Vector | None = None


@dataclass
class Skeleton:
    bones: dict[str, BoneDef] = field(default_factory=dict)
    # Extra named points (not bones) that shape builders can use, e.g. "eye.L"
    points: dict[str, Vector] = field(default_factory=dict)

    def add(self, name, head, tail, parent=None, deform=True, mirror=True):
        self.bones[name] = BoneDef(name, V(head), V(tail), parent)
        self.bones[name].deform = deform
        if mirror and name.endswith('.L'):
            pr = mirror_name(parent) if parent else None
            self.bones[mirror_name(name)] = BoneDef(mirror_name(name), mirror_vec(V(head)), mirror_vec(V(tail)), pr, deform)
        return self.bones[name]

    def head(self, b):
        return self.bones[b].head.copy()

    def tail(self, b):
        return self.bones[b].tail.copy()

    def at(self, b, t: float) -> Vector:
        bd = self.bones[b]
        return bd.head.lerp(bd.tail, t)

    def length(self, b) -> float:
        bd = self.bones[b]
        return (bd.tail - bd.head).length

    def rest_matrix(self, b) -> Matrix:
        """3x3 rest orientation in armature space (Y along the bone), as Blender computes it."""
        bd = self.bones[b]
        y = (bd.tail - bd.head).normalized()
        up = roll_reference(y)
        x = y.cross(up).normalized()
        z = x.cross(y).normalized()
        return Matrix((x, y, z)).transposed()

    def children(self, b):
        return [c for c, d in self.bones.items() if d.parent == b]

    def order(self):
        """Bones sorted parents first."""
        out, seen = [], set()

        def visit(n):
            if n in seen:
                return
            p = self.bones[n].parent
            if p:
                visit(p)
            seen.add(n)
            out.append(n)

        for n in self.bones:
            visit(n)
        return out


def roll_reference(y: Vector) -> Vector:
    """The direction a bone's Z axis should point to: forward for vertical bones, up otherwise."""
    if abs(y.dot(FORWARD)) > 0.7:
        return UP.copy()
    return FORWARD.copy()


# ---------------------------------------------------------------------------
# Humanoid template
# ---------------------------------------------------------------------------

HUMANOID_DEFAULTS = dict(
    hip_h=0.92,        # height of the hip joints
    pelvis_w=0.10,     # x of the hip joints
    torso=0.56,        # hips -> base of neck
    hunch=0.0,         # forward lean of the spine (degrees)
    neck=0.09,
    head=0.25,         # neck top -> crown
    head_hunch=None,   # forward lean of neck/head; defaults to hunch/2
    shoulder_w=0.20,
    shoulder_drop=0.05,
    upper_arm=0.29,
    forearm=0.26,
    hand=0.19,
    arm_down=52.0,     # A-pose angle below horizontal
    elbow_bend=8.0,    # forward bend of the forearm in rest
    ankle_h=0.085,
    foot=0.24,         # ankle -> toe tip (horizontal)
    heel=0.05,
    stance=0.02,       # extra x of the ankles relative to the hips
    knee_fwd=0.015,
)


def humanoid(**kw) -> Skeleton:
    p = dict(HUMANOID_DEFAULTS)
    p.update(kw)
    s = Skeleton()
    hunch = math.radians(p['hunch'])
    hh = math.radians(p['head_hunch'] if p['head_hunch'] is not None else p['hunch'] / 2)
    spine_dir = Vector((0, -math.sin(hunch), math.cos(hunch)))
    head_dir = Vector((0, -math.sin(hh), math.cos(hh)))

    base = Vector((0, 0, p['hip_h'] + 0.03))
    spine_p = base + spine_dir * p['torso'] * 0.30
    chest_p = base + spine_dir * p['torso'] * 0.62
    neck_p = base + spine_dir * p['torso']
    head_p = neck_p + head_dir * p['neck']
    crown = head_p + head_dir * p['head']

    s.add('root', (0, 0, 0), (0, 0, 0.12), None, deform=False)
    s.add('hips', base, spine_p, 'root')
    s.add('spine', spine_p, chest_p, 'hips')
    s.add('chest', chest_p, neck_p, 'spine')
    s.add('neck', neck_p, head_p, 'chest')
    s.add('head', head_p, crown, 'neck')

    # arms
    sh = neck_p + Vector((p['shoulder_w'], 0, -p['shoulder_drop']))
    cl = neck_p + Vector((0.035, 0, -p['shoulder_drop'] - 0.01))
    a = math.radians(p['arm_down'])
    arm_dir = Vector((math.cos(a), 0, -math.sin(a)))
    elbow = sh + arm_dir * p['upper_arm']
    eb = math.radians(p['elbow_bend'])
    fore_dir = (arm_dir * math.cos(eb) + FORWARD * math.sin(eb)).normalized()
    wrist = elbow + fore_dir * p['forearm']
    hand_mid = wrist + fore_dir * p['hand'] * 0.5
    hand_end = wrist + fore_dir * p['hand']
    s.add('clavicle.L', cl, sh, 'chest')
    s.add('upperarm.L', sh, elbow, 'clavicle.L')
    s.add('forearm.L', elbow, wrist, 'upperarm.L')
    s.add('hand.L', wrist, hand_mid, 'forearm.L')
    s.add('fingers.L', hand_mid, hand_end, 'hand.L')

    # legs
    hip = Vector((p['pelvis_w'], 0, p['hip_h']))
    ankle = Vector((p['pelvis_w'] + p['stance'], 0.0, p['ankle_h']))
    knee = hip.lerp(ankle, 0.5) + Vector((0, -p['knee_fwd'], 0))
    ball = Vector((ankle.x, -(p['foot'] - p['heel']) * 0.68, 0.035))
    toe = Vector((ankle.x, -(p['foot'] - p['heel']), 0.03))
    s.add('thigh.L', hip, knee, 'hips')
    s.add('shin.L', knee, ankle, 'thigh.L')
    s.add('foot.L', ankle, ball, 'shin.L')
    s.add('toe.L', ball, toe, 'foot.L')

    s.points['ankle_h'] = Vector((0, 0, p['ankle_h']))
    s.params = p  # type: ignore[attr-defined]
    return s


def add_prop_bone(s: Skeleton, name: str, hand: str, offset=(0, 0, 0), length=0.12, direction=(0, -1, 0)):
    """A bone parented to a hand, used to hold (and throw) props."""
    h = s.head(hand) + V(offset)
    s.add(name, h, h + V(direction).normalized() * length, hand, mirror=False)


def add_chain(s: Skeleton, base: str, parent: str, points, mirror=False):
    """A chain of bones through the given points (ponytails, braids, coat tails)."""
    names = []
    prev = parent
    for i in range(len(points) - 1):
        n = f'{base}{i + 1}' if not base.endswith('.L') else f'{base[:-2]}{i + 1}.L'
        s.add(n, points[i], points[i + 1], prev, mirror=mirror)
        names.append(n)
        prev = n
    return names


# ---------------------------------------------------------------------------
# Blender armature
# ---------------------------------------------------------------------------

def build_armature(s: Skeleton, name: str):
    import bpy

    ad = bpy.data.armatures.new(name + '_rig')
    ar = bpy.data.objects.new(name + '_rig', ad)
    bpy.context.scene.collection.objects.link(ar)
    bpy.context.view_layer.objects.active = ar
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    ar.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for n in s.order():
        bd = s.bones[n]
        eb = ad.edit_bones.new(n)
        eb.head = bd.head
        eb.tail = bd.tail
        y = (bd.tail - bd.head).normalized()
        eb.align_roll(roll_reference(y))
        eb.use_deform = bd.deform
        if bd.parent:
            eb.parent = ad.edit_bones[bd.parent]
            eb.use_connect = False
    bpy.ops.object.mode_set(mode='OBJECT')
    for pb in ar.pose.bones:
        pb.rotation_mode = 'QUATERNION'
    # Keep our rest matrices in sync with what Blender computed (roll)
    s._blender_rest = {b.name: b.matrix_local.to_3x3() for b in ad.bones}  # type: ignore[attr-defined]
    return ar


# ---------------------------------------------------------------------------
# Pose solver
# ---------------------------------------------------------------------------

def euler_m(rot) -> Matrix:
    if rot is None:
        return Matrix.Identity(3)
    if isinstance(rot, Matrix):
        return rot.to_3x3()
    return Euler([math.radians(a) for a in rot], 'XYZ').to_matrix()


def frame_from(y: Vector, z_hint: Vector) -> Matrix:
    y = y.normalized()
    z = (z_hint - y * z_hint.dot(y))
    if z.length < 1e-6:
        z = roll_reference(y)
        z = (z - y * z.dot(y))
    z.normalize()
    x = y.cross(z).normalized()
    return Matrix((x, y, z)).transposed()


class Solver:
    """Turns authored poses into local bone quaternions.

    A pose is a dict:
      ``bone: (x, y, z)``      rest-aligned rotation in degrees
      ``'loc': (x, y, z)``     hips offset in armature space (meters)
      ``'ik': {'L': {...}}``   leg IK: ``off`` ankle offset from rest (or ``pos``),
                               ``rot`` world foot rotation, ``pole`` knee direction
      ``'ika': {'L': {...}}``  arm IK: ``pos``/``off`` wrist target, ``pole`` elbow dir,
                               ``rot`` hand rotation relative to forearm (degrees)
      ``'scale': {bone: s}``   uniform bone scale (used to hide thrown props)
      ``'flex': {bone: deg}``  rotation about the bone's own hinge (``Skeleton.flex_axis``): finger curls
      ``'blade': (dx, dy, dz, cx, cy, cz)``  where a held weapon points and where its curve opens to, in
                               armature space; the forearm, the wrist and the grip share the turn
      ``'free': (px, py, pz, dx, dy, dz, cx, cy, cz, w)``  the weapon let go: position and direction in
                               armature space, weight 1 = completely free of the hand
    An arm's ``'aim': (dx, dy, dz)`` turns the thumb side of that hand (length = weight).
    """

    def __init__(self, s: Skeleton):
        self.s = s
        self.order = s.order()
        br = getattr(s, '_blender_rest', {})
        self.R = {b: (br[b] if b in br else s.rest_matrix(b)) for b in self.order}

    def solve(self, pose: dict):
        s = self.s
        delta = {b: euler_m(pose.get(b)) for b in self.order}
        axes = getattr(s, 'flex_axis', {})
        for b, deg in pose.get('flex', {}).items():
            if deg and b in axes:
                delta[b] = Matrix.Rotation(math.radians(deg), 3, axes[b]) @ delta[b]
        blade, free = pose.get('blade'), pose.get('free')
        prop_loc = {}
        world = {}
        head = {}
        loc = V(pose.get('loc', (0, 0, 0)))
        locs = pose.get('locs', {})

        def fk(b):
            bd = s.bones[b]
            if bd.parent:
                pw = world[bd.parent]
                world[b] = pw @ delta[b]
                head[b] = head[bd.parent] + pw @ (bd.head - s.bones[bd.parent].head)
            else:
                world[b] = delta[b]
                head[b] = bd.head.copy()
            if b == 'hips':
                head[b] = head[b] + world[bd.parent] @ loc
            elif b in locs:
                head[b] = head[b] + (world[bd.parent] if bd.parent else Matrix.Identity(3)) @ V(locs[b])
            if b == 'root':
                head[b] = head[b] + V(pose.get('rootloc', (0, 0, 0)))

        ik = pose.get('ik', {})
        ika = dict(pose.get('ika', {}))
        if blade and 'R' in ika:
            ika['R'] = {**ika['R'], 'aim': tuple(blade[:3])}
        self._root = delta['root'] if 'root' in delta else Matrix.Identity(3)
        self._root_loc = V(pose.get('rootloc', (0, 0, 0)))
        solved = set()
        for b in self.order:
            side = b[-1] if b[-2:] in ('.L', '.R') else None
            stem = b[:-2] if side else b
            if b in solved:
                continue
            fk(b)
            if b == 'prop.R' and (blade or free) and hasattr(s, 'prop_frame'):
                self._weapon(b, blade, free, delta, world, head, prop_loc)
            if stem == 'thigh' and side in ik:
                self._leg(side, ik[side], delta, world, head)
                solved |= {f'shin.{side}', f'foot.{side}'}
            elif stem == 'upperarm' and side in ika:
                self._arm(side, ika[side], delta, world, head)
                solved |= {f'forearm.{side}', f'hand.{side}'}

        out = {}
        for b in self.order:
            R = self.R[b]
            q = (R.inverted() @ delta[b] @ R).to_quaternion()
            out[b] = q
        hips_loc = self.R['hips'].inverted() @ loc
        scales = pose.get('scale', {})
        self.bone_locs = {b: self.R[b].inverted() @ V(v) for b, v in {**locs, **prop_loc}.items()}
        return out, hips_loc, scales, head, world

    def _weapon(self, b, blade, free, delta, world, head, prop_loc):
        """Point the weapon exactly where the pose wants it, in the hand or flying."""
        s = self.s
        par = s.bones[b].parent
        u0, v0 = s.prop_frame                  # rest direction and curve of the weapon

        def orient(d, c):
            d = V(d)
            c = V(c)
            if d.length < 1e-6:
                return None
            d.normalize()
            c = c - d * c.dot(d)
            if c.length < 1e-4:
                c = world[par] @ v0
                c = c - d * c.dot(d)
            c.normalize()
            rest = Matrix((u0, v0, u0.cross(v0))).transposed()
            return Matrix((d, c, d.cross(c))).transposed() @ rest.inverted()
        W = world[b]
        if blade:
            W = orient(self._root @ V(blade[:3]), self._root @ V(blade[3:6])) or W
        if free and free[9] > 0.001:
            w = min(1.0, free[9])
            F = orient(free[3:6], free[6:9]) or W
            W = W.to_quaternion().slerp(F.to_quaternion(), w).to_matrix()
            p = head[b].lerp(V(free[:3]), w)
            prop_loc[b] = world[par].inverted() @ (p - head[b])
            head[b] = p
        world[b] = W
        delta[b] = world[par].inverted() @ W

    def _two_bone(self, a0: Vector, a1: Vector, a2: Vector, target: Vector, start: Vector, pole: Vector):
        """Returns world directions for the two segments reaching from start towards target."""
        la = (a1 - a0).length
        lb = (a2 - a1).length
        d = target - start
        dist = min(d.length, (la + lb) * 0.9995)
        dist = max(dist, abs(la - lb) + 1e-4)
        dn = d.normalized() if d.length > 1e-6 else Vector((0, 0, -1))
        along = (la * la - lb * lb + dist * dist) / (2 * dist)
        h = math.sqrt(max(la * la - along * along, 0.0))
        pn = pole - dn * pole.dot(dn)
        if pn.length < 1e-6:
            pn = roll_reference(dn)
            pn = pn - dn * pn.dot(dn)
        pn.normalize()
        mid = start + dn * along + pn * h
        end = start + dn * dist
        return mid, end, pn

    def _leg(self, side, spec, delta, world, head):
        s = self.s
        th, sh, ft = f'thigh.{side}', f'shin.{side}', f'foot.{side}'
        a0, a1, a2 = s.head(th), s.head(sh), s.head(ft)
        hip = head[th]
        if 'pos' in spec:
            target = V(spec['pos'])
        else:
            target = a2 + V(spec.get('off', (0, 0, 0)))
        target = self._root @ target + self._root_loc
        foot_rot = self._root @ euler_m(spec.get('rot'))
        pole = self._root @ V(spec['pole']) if 'pole' in spec else foot_rot @ FORWARD
        knee, ank, pn = self._two_bone(a0, a1, a2, target, hip, pole)
        parent_w = world[s.bones[th].parent]
        rest_t = frame_from(a1 - a0, FORWARD)
        rest_s = frame_from(a2 - a1, FORWARD)
        w_t = frame_from(knee - hip, pn)
        w_s = frame_from(ank - knee, pn)
        D_t = w_t @ rest_t.inverted()
        D_s = w_s @ rest_s.inverted()
        delta[th] = parent_w.inverted() @ D_t
        delta[sh] = D_t.inverted() @ D_s
        world[th] = D_t
        world[sh] = D_s
        head[sh] = knee
        delta[ft] = D_s.inverted() @ foot_rot
        world[ft] = foot_rot
        head[ft] = ank

    def _arm(self, side, spec, delta, world, head):
        s = self.s
        ua, fa, hd = f'upperarm.{side}', f'forearm.{side}', f'hand.{side}'
        a0, a1, a2 = s.head(ua), s.head(fa), s.head(hd)
        sh = head[ua]
        sx = 1 if side == 'L' else -1
        if 'rel' in spec:
            # target relative to the (posed) shoulder, in the chest's frame
            Rc = world.get('chest', Matrix.Identity(3))
            target = sh + Rc @ V(spec['rel'])
            pole = Rc @ V(spec.get('pole', (0.5 * sx, 0.6, -0.4)))
        else:
            target = V(spec['pos']) if 'pos' in spec else a2 + V(spec.get('off', (0, 0, 0)))
            target = self._root @ target + self._root_loc
            pole = self._root @ V(spec.get('pole', (0.3 * sx, 0.6, -0.3)))
        elbow, wr, pn = self._two_bone(a0, a1, a2, target, sh, pole)
        parent_w = world[s.bones[ua].parent]
        rest_pole = Vector((0, 1, 0))
        rest_u = frame_from(a1 - a0, rest_pole)
        rest_f = frame_from(a2 - a1, rest_pole)
        w_u = frame_from(elbow - sh, pn)
        w_f = frame_from(wr - elbow, pn)
        D_u = w_u @ rest_u.inverted()
        D_f = w_f @ rest_f.inverted()
        # optional twist of the forearm frame (degrees about the forearm)
        tw = spec.get('twist', 0.0)
        if tw:
            ax = (wr - elbow).normalized()
            D_f = Matrix.Rotation(math.radians(tw * sx), 3, ax) @ D_f
        delta[ua] = parent_w.inverted() @ D_u
        delta[fa] = D_u.inverted() @ D_f
        world[ua] = D_u
        world[fa] = D_f
        head[fa] = elbow
        hr = spec.get('rot')
        delta[hd] = euler_m(hr) if hr is not None else delta[hd]
        world[hd] = D_f @ delta[hd]
        fing, n0 = spec.get('fing'), s.params.get('palm')
        if fing is not None and n0 is not None and V(fing).length > 1e-3:
            # the fingers point along ``fing`` and the palm looks along ``palm``: half of the turn about the arm is
            # the forearm's, or the wrist wrings
            k = min(1.0, V(fing).length)
            f = (wr - elbow).normalized()
            y0 = s.rest_matrix(hd).col[1].copy()
            H = frame_from(V(fing), V(spec.get('palm', (0, -1, 0)))) @ frame_from(y0, V((n0[0] * sx, n0[1], n0[2]))).inverted()
            H = world[hd].to_quaternion().slerp(H.to_quaternion(), k).to_matrix()
            q = (H @ D_f.inverted()).to_quaternion()
            tau = 2 * math.atan2(Vector((q.x, q.y, q.z)).dot(f), q.w)
            tau = (tau + math.pi) % (2 * math.pi) - math.pi
            D_f = Matrix.Rotation(tau * 0.5, 3, f) @ D_f
            delta[fa] = D_u.inverted() @ D_f
            world[fa] = D_f
            delta[hd] = D_f.inverted() @ H
            world[hd] = H
        aim = spec.get('aim')
        if aim is not None and V(aim).length > 1e-3:
            # turn the thumb side to ``aim``: pronation shared by forearm and wrist, then a limited wrist bend
            k = min(1.0, V(aim).length)
            d = (self._root @ V(aim)).normalized()
            f = (wr - elbow).normalized()
            t0 = self.s.rest_matrix(f'hand.{side}').col[2]
            h0 = world[hd] @ t0
            a = (h0 - f * h0.dot(f))
            c = (d - f * d.dot(f))
            tau = 0.0
            if a.length > 1e-4 and c.length > 0.05:
                a.normalize()
                cn = c.normalized()
                tau = math.atan2(a.cross(cn).dot(f), max(-1.0, min(1.0, a.dot(cn)))) * k * min(1.0, c.length / 0.3)
            H = Matrix.Rotation(tau, 3, f) @ world[hd]
            h1 = H @ t0
            ang = min(h1.angle(d, 0.0), math.radians(42)) * k
            ax = h1.cross(d)
            if ax.length > 1e-5:
                H = Matrix.Rotation(ang, 3, ax.normalized()) @ H
            D_f = Matrix.Rotation(tau * 0.5, 3, f) @ D_f
            delta[fa] = D_u.inverted() @ D_f
            world[fa] = D_f
            delta[hd] = D_f.inverted() @ H
            world[hd] = H
        head[hd] = wr
