#!/usr/bin/env python3
"""Rotomation check: a character as its clip poses it, rendered by the open Blender through the camera of the
shot at moments of the demo, laid over the frames of 1996 of those moments.

    tools/blender/roto.py <ninja|kid|mutant> <out.png> <seconds>... [--clip name] [--share 0..1] [--pose expr] [--web] [--fresh]

One row per moment. Left: 1996. Middle: 1996 with the Blender render over it (yellow outline). Right (--web):
the remake's frame. The clip, how far into it, the camera and where the character stands are read from the
running page (localhost:5190) and remembered per moment (--fresh asks again, after a shot was changed). The
pose is the clip's as blender/characters/<id>.blend has it (the source). `--pose expr` tries another pose
instead, written as the character's script writes them, and prints where the joints fall in the picture;
`--key a,b [--ease frames]` writes that pose into the clip from share a to b (eased in and out) and saves the
Blender file: export it with tools/build-models.sh characters <id>. The Blender scene is left with the camera
`RotoCam` looking through the shot's camera with the picture of 1996 behind it, for posing and keying by hand.

Needs the dev server (yarn dev) and Blender open with the "MCP for Blender" add-on (see live.py).
"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TMP = '/tmp/n3d'
a = sys.argv[1:]
flags = {}
for f in ('--clip', '--share', '--pose', '--key', '--ease'):
    if f in a:
        i = a.index(f)
        flags[f] = a[i + 1]
        del a[i:i + 2]
web, fresh = '--web' in a, '--fresh' in a
a = [x for x in a if not x.startswith('--')]
who, out, times = a[0], a[1], a[2:]
os.makedirs(TMP, exist_ok=True)
W, H = 640, 480

JS = """(() => { const A = ninja3d.actors.%s, c = ninja3d.stage.camera;
  A.root.computeWorldMatrix(true); const inv = A.root.getWorldMatrix().clone().invert();
  const V = c.position.constructor;
  const loc = (v) => V.TransformCoordinates(v, inv).asArray();
  const cur = A.cur; const g = cur ? cur.g : null; const fps = g ? g.targetedAnimations[0].animation.framePerSecond : 60;
  return JSON.stringify({ on: A.root.isEnabled(), clip: cur ? cur.clip.name : null, share: cur ? cur.t / (g.to / fps) : 0,
    eye: loc(c.position), at: loc(c.getTarget()), fov: c.fov, scale: A.root.scaling.x, scene: ninja3d.m.shown.scene }) })()""" % who
JS = ' '.join(JS.split())      # (no "||" in it: that is shot.ts's separator)
rows = []
for t in times:
    key = f'{TMP}/roto_{who}_{t}'
    if fresh or web or not os.path.exists(key + '.json'):
        r = subprocess.run(['node', 'tools/shot/shot.ts', f'http://localhost:5190/#t={t}&freeze', key, f'ready:||wait:3000||eval:{JS}||shot:web'],
                           cwd=ROOT, capture_output=True, text=True, env={**os.environ, 'GPU': '1'})
        line = next((x for x in r.stdout.splitlines() if x.startswith('eval:')), None)
        if not line:
            sys.exit('no answer from the page: ' + r.stdout[-400:] + r.stderr[-400:])
        open(key + '.json', 'w').write(json.loads(line[5:]))
        subprocess.run(['node', 'tools/compare/frames.ts', key + '-1996.png', t], cwd=ROOT, capture_output=True, env={**os.environ, 'PER': '1'})
    st = json.load(open(key + '.json'))
    clip = flags.get('--clip', st['clip'])
    share = float(flags.get('--share', st['share']))
    if not clip or not st['on']:              # not in this shot: the frame of 1996 alone
        if os.path.exists(key + '-bl.png'):
            os.remove(key + '-bl.png')
        rows.append(key)
        print(t, st['scene'], who, '(not on stage)')
        continue
    json.dump({'root': ROOT, 'char': who, 'clip': clip, 'share': share, 'expr': flags.get('--pose'), 'key': [float(x) for x in flags['--key'].split(',')] if '--key' in flags else None, 'ease': float(flags.get('--ease', 4)), 'eye': st['eye'], 'at': st['at'], 'fov': st['fov'],
               'size': [W, H], 'out': key + '-bl.png', 'picture': key + '-1996.png'}, open(f'{TMP}/roto.json', 'w'))
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'tools/blender/live.py'), '-f', os.path.join(ROOT, 'tools/blender/roto_bl.py')], capture_output=True, text=True)
    if r.returncode:
        sys.exit('Blender: ' + r.stdout[-1500:] + r.stderr[-500:])
    rows.append(key)
    print(t, st['scene'], who, clip, round(share, 3), '' if st['on'] else '(not on stage)')
    print('  ' + next((l.split('|', 1)[1].strip() for l in r.stdout.splitlines() if l.startswith('posed') and '|' in l), ''))
comp = f"""
from PIL import Image
rows = {rows!r}
n = 3 if {web} else 2
s = Image.new('RGB', (n * {W}, len(rows) * {H}))
for j, key in enumerate(rows):
    o = Image.open(key + '-1996.png').convert('RGB').resize(({W}, {H}), Image.NEAREST)
    import os
    b = Image.open(key + '-bl.png').convert('RGBA') if os.path.exists(key + '-bl.png') else Image.new('RGBA', o.size, (0, 0, 0, 0))
    m = o.copy().convert('RGBA'); b.putalpha(b.getchannel('A').point(lambda v: int(v * 0.6))); m.alpha_composite(b)
    ims = [o, m.convert('RGB')]
    if {web}: ims.append(Image.open(key + '-web.png').convert('RGB').resize(({W}, {H})))
    for i, im in enumerate(ims): s.paste(im, (i * {W}, j * {H}))
s.save('{out}')
"""
subprocess.run(['uv', 'run', '-q', '--with', 'pillow', 'python', '-c', comp], check=True)
print(out)
