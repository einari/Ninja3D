"""Film strips of the pictures of 1996 for the viewer: every picture of a group at its own size, in a grid,
so the page can play them one after the other (assets/strips/<group>.png and index.json).

    uv run -q --with pillow python tools/raw/strips.py
"""
import glob
import json
import os
import re

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'assets', 'strips')
os.makedirs(OUT, exist_ok=True)
groups = {}
for f in sorted(glob.glob(os.path.join(ROOT, 'raw', 'pictures', '*.png'))):
    m = re.match(r'(\d+)_([A-Za-z0-9_]+?)(?:-(\d+))?\.png$', os.path.basename(f))
    if m and m.group(2).startswith('a'):
        groups.setdefault(m.group(2), []).append(f)
index = {}
for name, files in groups.items():
    ims = [Image.open(f).convert('RGBA') for f in files]
    w, h = max(i.width for i in ims), max(i.height for i in ims)
    cols = min(len(ims), 8)
    rows = -(-len(ims) // cols)
    sheet = Image.new('RGBA', (cols * w, rows * h), (0, 0, 0, 0))
    for k, im in enumerate(ims):
        sheet.paste(im, ((k % cols) * w, (k // cols) * h))
    sheet.save(os.path.join(OUT, name + '.png'), optimize=True)
    index[name] = {'frames': len(ims), 'cols': cols, 'w': w, 'h': h}
json.dump(index, open(os.path.join(OUT, 'index.json'), 'w'), indent=1)
print(len(index), 'strips')
