"""Secondary motion: hair, cloth flaps and ribbons simulated while baking.

Each chain is a row of bones hanging from an animated parent.  Every bone tip is
a damped spring pulled towards its rest direction, so locks lag behind fast
moves, swing through and settle; wind and gravity push on them, and the body
(contact.py) stops them.  Looping clips
are run round a few times first, so the end meets the start.
"""
from __future__ import annotations

from dataclasses import dataclass

from mathutils import Quaternion, Vector


@dataclass
class Chain:
    bones: list
    stiffness: float = 180.0   # 1/s^2; a list gives one per bone (stiff at the root, hanging further down)
    damping: float = 9.0       # 1/s
    gravity: float = 3.0       # m/s^2, beyond the modelled droop
    max_angle: float = 1.0     # radians away from rest per bone
    wind: float = 1.0          # how much the clip's wind moves it
    front: bool = False        # never swing back into the body (vest fronts)
    collide: bool = True       # stops at the body
    skull: bool = True         # and at the head; broad hair that lies on it anyway would be pinched
    delay: float = 0.0         # the clip's wind reaches it this many seconds later (same sway, out of step)


def smooth(out, loop, kernel=(0.30, 0.22, 0.10, 0.03)):
    """Take the trembling of hair that rubs against something out of a clip (a few frames wide)"""
    n = len(out) - 1
    q = [[D.to_quaternion() for _, D in res] for res in out]
    new = []
    for f, res in enumerate(out):
        row = []
        for i, (b, _) in enumerate(res):
            tot = Vector((0, 0, 0, 0))
            for k in range(-3, 4):
                g = (f + k) % n if loop else min(n, max(0, f + k))
                p = q[g][i]
                tot += Vector(p if p.dot(q[f][i]) >= 0 else -p) * kernel[abs(k)]
            row.append((b, Quaternion(tot).normalized().to_matrix()))
        new.append(row)
    return new


def simulate(solver, frames, chains, dt, anim, sub=10, body=None):
    s = solver.s
    if body:
        body.clip(frames)
    n = len(frames) - 1
    wind = anim.wind if callable(anim.wind) else (lambda t, w=Vector(anim.wind): w)
    loops = max(3, int(1.5 / max(anim.duration, 0.05)) + 1) if anim.loop else 1
    h = dt / sub
    floor = getattr(anim, 'floor', True)
    for ch in chains:
        parent = s.bones[ch.bones[0]].parent
        pb = s.bones[parent]
        rest = [(s.bones[b].tail - s.bones[b].head) for b in ch.bones]
        lens = [r.length for r in rest]
        off = s.bones[ch.bones[0]].head - pb.head
        Wq = [f[5][parent].to_quaternion() for f in frames]
        Hp = [f[4][parent] + f[5][parent] @ off for f in frames]
        tip, vel, last = [], [], []
        stiff = ch.stiffness if isinstance(ch.stiffness, (list, tuple)) else [ch.stiffness] * len(ch.bones)

        Wm = [f[5][parent].to_matrix() if hasattr(f[5][parent], 'to_matrix') else f[5][parent].copy() for f in frames]

        def lie(hd, nd, length):
            """Hair lies on the ground"""
            if not floor or hd.z + nd.z * length >= 0.012:
                return nd
            z = max(-1.0, min(1.0, (0.012 - hd.z) / length))
            flat = Vector((nd.x, nd.y, 0))
            flat = flat.normalized() if flat.length > 1e-4 else Vector((0, 1, 0))
            return flat * (1 - z * z) ** 0.5 + Vector((0, 0, z))

        give = 0.9 if ch.skull else 0.5             # how far the body may bend a bone past its limit

        def step(q, root, t, dt_, f=0):
            W = q.to_matrix()
            # the body is posed on whole frames: meet it where it was around this moment
            turn = Wm[f] @ W.inverted()
            unturn = turn.inverted()
            to = lambda p: Hp[f] + turn @ (p - root)
            back = lambda n: unturn @ n
            hd = root
            res = []
            above = [(root - W @ off, W)]
            root_v = (root - last[0]) / dt_ if last else Vector()
            last[:] = [root.copy()]
            shift, touch = Vector(), False
            for i, b in enumerate(ch.bones):
                d = (W @ rest[i]).normalized()
                goal = hd + d * lens[i]
                if len(tip) <= i:
                    tip.append(goal.copy())
                    vel.append(Vector((0, 0, 0)))
                a = (goal - tip[i]) * stiff[i] - vel[i] * ch.damping + Vector((0, 0, -ch.gravity)) + Vector(wind(t - ch.delay / max(anim.duration, 0.05))) * ch.wind
                v = vel[i] + a * dt_
                x = tip[i] + v * dt_
                nd = (x - hd).normalized()
                ang = nd.angle(d, 0.0)
                if ang > ch.max_angle:
                    # with a body in the way the limit gives in: otherwise it would press the hair into it
                    lim = ch.max_angle + (give * (ang - ch.max_angle) if body and ch.collide else 0)
                    nd = d.slerp(nd, lim / ang)
                if ch.front:
                    loc = q.inverted() @ nd
                    lim = (rest[i].normalized()).y
                    if loc.y > lim:
                        loc.y = lim
                        nd = (q @ loc).normalized()
                nd = lie(hd, nd, lens[i])
                Wn = d.rotation_difference(nd).to_matrix() @ W
                free, hit = hd + nd * lens[i], False
                if body and ch.collide:
                    Wn, hit = body.resolve(f, b, hd, Wn, above, to, back, i == 0 or not ch.skull)
                    if hit:
                        nd = (Wn @ rest[i]).normalized()
                x = hd + nd * lens[i]
                v = (free - shift - tip[i]) / dt_        # being moved out of the way is no speed of its own
                touch = touch or hit
                if hit:
                    # it lands softly: nothing left of the speed into the body, and it drags along it
                    n = (x - free)
                    if n.length > 1e-6:
                        n.normalize()
                        v -= n * min(0.0, v.dot(n))
                    shift = shift + (x - free)
                if touch:
                    v = root_v + (v - root_v) * max(0.0, 1 - 70 * dt_)
                r = v - root_v                        # no whipping about faster than the head that swings it, plus some
                top = 5 + 0.5 * root_v.length
                if r.length > top:
                    v = root_v + r * (top / r.length)
                vel[i] = v
                tip[i] = x
                res.append((b, W.inverted() @ Wn))
                above.append((hd, Wn))
                W, hd = Wn, x
            return res

        def settle(f, res):
            """The finished pose of a frame, once more taken out of the body"""
            W, hd = Wm[f], Hp[f]
            above = [(hd - W @ off, W)]
            new = []
            for i, (b, D) in enumerate(res):
                Wn = W @ D
                for _ in range(3):
                    Wn, hit = body.resolve(f, b, hd, Wn, above, lambda p: p, lambda v: v, i == 0 or not ch.skull, most=0.5)
                    if not hit:
                        break
                d = (W @ rest[i]).normalized()
                nd = (Wn @ rest[i]).normalized()
                ang, top = nd.angle(d, 0.0), ch.max_angle + 0.5 * give
                if ang > top:
                    nd = d.slerp(nd, top / ang)
                nd = lie(hd, nd, lens[i])
                Wn = d.rotation_difference(nd).to_matrix() @ W
                new.append((b, W.inverted() @ Wn))
                above.append((hd, Wn))
                W, hd = Wn, hd + Wn @ rest[i]
            return new

        out = [None] * (n + 1)
        for _ in range(int(1.2 / h)):       # settle in the first pose
            r = step(Wq[0], Hp[0], 0.0, h)
        out[0] = r
        before = None
        for lp in range(loops):
            before = list(out)
            for f in range(1, n + 1):
                for k in range(1, sub + 1):
                    u = k / sub
                    r = step(Wq[f - 1].slerp(Wq[f], u), Hp[f - 1].lerp(Hp[f], u), (f - 1 + u) / n, h, f)
                out[f] = r
        if anim.loop and before[n]:
            # no two rounds are quite alike once things touch: ease the end into the round before this one
            out[0] = before[n]
            k = max(2, n // 3)
            for f in range(n - k, n + 1):
                u = (f - (n - k)) / k
                u = u * u * (3 - 2 * u)
                out[f] = [(b, D.to_quaternion().slerp(E.to_quaternion(), u).to_matrix()) for (b, D), (_, E) in zip(out[f], before[f])]
        if body and ch.collide:
            for _ in range(6):                       # calm and clear of the body at the same time
                out = smooth(out, anim.loop)
                out = [settle(f, res) for f, res in enumerate(out)]
            out = smooth(out, anim.loop, (0.5, 0.25, 0, 0))
            if anim.loop:
                out[n] = out[0]
        for f, res in enumerate(out):
            for b, D in res:
                R = solver.R[b]
                frames[f][1][b] = (R.inverted() @ D @ R).to_quaternion()
