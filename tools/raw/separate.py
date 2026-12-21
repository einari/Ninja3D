#!/usr/bin/env python3
"""Pulls the three characters apart in the pictures of 1996.

  .scratch/venv/bin/python tools/raw/separate.py

Reads raw/pictures (made by tools/raw/dump.ts) and writes assets/original/characters/:
  <character>/<group>/<NNN>_<name>.png   the picture with only that character's pixels left (320x256, same place
                                         on the canvas as in the demo, colour 0 transparent)
  <character>/<group>.png                a contact sheet of them, cropped to the drawn pixels
  index.json                             for every picture: which characters are in it and each one's box

Most groups hold one character and go to him whole (GROUP_OWNER). Where two share a picture (the chase, the
kid in the mutant's fist, the turn, the stand) the picture is split in connected pieces and each piece is given
to the one whose colours it has (the kid's yellow hair and raspberry sweater, the ninja's red scarf).
"""
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[2]
PICS = ROOT / 'raw' / 'pictures'
OUT = ROOT / 'assets' / 'original' / 'characters'

# whole groups
GROUP_OWNER = {
    'aSEQ1_NINJA': 'ninja', 'aSEQ7_BODY': 'ninja', 'aSEQ7_HEAD': 'ninja', 'gSEQ7_NINJA': 'ninja',
    'aSEQ9_NINJA': 'ninja', 'aSEQ11_NINJA': 'ninja', 'aSEQ12_NINJA': 'ninja', 'aSEQ14': 'ninja',
    'aSEQ16': 'ninja', 'gSEQ18_ATTACK': 'ninja', 'aSEQ19': 'ninja', 'aSEQ22_NINJA': 'ninja',
    'aANGRY': 'mutant', 'aSEQ13': 'mutant', 'aSEQ15': 'mutant', 'aSEQ17': 'mutant',
    'aSEQ21_LAUGH': 'mutant', 'aSEQ21_CUT': 'mutant', 'aSEQ21_GUSH': 'mutant', 'gSEQ21_HEAD': 'mutant',
}
# groups that hold more than one: split by colour, the rest goes to this one
MIXED = {
    'aSEQ3_CHASE': 'mutant', 'aSEQ4_CHASE': 'mutant', 'aSEQ5_MKID': 'mutant', 'aSEQ6_LEGS': 'mutant',  # (its giant legs go to the ninja)
    'aSEQ8': 'mutant', 'gSEQ20_STAND': 'mutant',
}


def kid_like(rgb: np.ndarray) -> float:
    """Share of pixels in the kid's colours: bright yellow or orange hair and skin, raspberry sweater. (The
    mutant's skin is olive, G over R, and never as bright in the blue channel's absence.)"""
    r, g, b = (rgb[..., i].astype(int) for i in range(3))
    bright = (r > 180) & (g > 120) & (b < 60)
    sweater = (r > 140) & (g < 70) & (b > 40) & (b < 110) & (r - g > 80)
    return float((bright | sweater).sum()) / max(1, len(r))


def split(name_group: str, rgba: np.ndarray) -> dict[str, np.ndarray]:
    mask = rgba[..., 3] > 0
    if not mask.any():
        return {}
    rest = MIXED[name_group]
    owners: dict[str, np.ndarray] = {}

    def give(who: str, piece: np.ndarray) -> None:
        owners.setdefault(who, np.zeros_like(mask))
        owners[who] |= piece

    if name_group == 'gSEQ20_STAND':
        # the ninja's sword crosses the mutant, so the pieces are one: the mutant is what stands in his box
        # (right of x 100, below y 85) in anything but the blade's greys and blues
        ys, xs = np.mgrid[0:mask.shape[0], 0:mask.shape[1]]
        r, g, b = (rgba[..., i].astype(int) for i in range(3))
        blade = (b > r + 20) & (r > 40) & (g > 55) | ((r > 150) & (b > 150))
        box = mask & (xs >= 100) & (ys >= 85) & ~blade
        give(rest, box)
        give('ninja', mask & ~box)
        return owners
    if name_group == 'aSEQ8':
        # two figures side by side: the ninja is the left one, pieces go to the nearer of the two
        grown = ndimage.binary_dilation(mask, iterations=6)
        labels, n = ndimage.label(grown, structure=np.ones((3, 3)))
        areas = ndimage.sum(mask, labels, range(1, n + 1))
        big = [k + 1 for k in range(n) if areas[k] >= 0.25 * max(areas)]
        cent = {k: ndimage.center_of_mass(mask, labels, k) for k in range(1, n + 1)}
        big.sort(key=lambda k: cent[k][1])
        ninja = big[0]
        for k in range(1, n + 1):
            near = min(big, key=lambda j: (cent[j][0] - cent[k][0]) ** 2 + (cent[j][1] - cent[k][1]) ** 2)
            give('ninja' if near == ninja else rest, (labels == k) & mask)
        return owners
    # the kid's hand almost touches the gauntlet, the far pair in aSEQ6 touch: no growing there
    grow = 0 if name_group in ('aSEQ5_MKID', 'aSEQ6_LEGS') else 3
    grown = ndimage.binary_dilation(mask, iterations=grow) if grow else mask
    labels, n = ndimage.label(grown, structure=np.ones((3, 3)))
    for k in range(1, n + 1):
        piece = (labels == k) & mask
        if not piece.any():
            continue
        if name_group == 'aSEQ6_LEGS' and piece.sum() > 3000:
            give('ninja', piece)          # the giant legs are the ninja's, stepping into the picture
            continue
        give('kid' if kid_like(rgba[piece][:, :3]) > 0.2 else rest, piece)
    return owners


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    index = json.loads((PICS / 'index.json').read_text())
    result: dict[int, dict] = {}
    sheets: dict[tuple[str, str], list[tuple[int, Image.Image, tuple[int, int, int, int]]]] = {}
    for e in index:
        group = e['name'].split('+')[0]
        if group not in GROUP_OWNER and group not in MIXED:
            continue
        rgba = np.array(Image.open(PICS / e['file']).convert('RGBA'))
        if group in GROUP_OWNER:
            owners = {GROUP_OWNER[group]: rgba[..., 3] > 0}
        else:
            owners = split(group, rgba)
        result[e['index']] = {'name': e['name'], 'group': group, 'characters': {}}
        for who, m in owners.items():
            ys, xs = np.nonzero(m)
            if not len(xs):
                continue
            box = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
            out = rgba.copy()
            out[~m] = 0
            d = OUT / who / group
            d.mkdir(parents=True, exist_ok=True)
            img = Image.fromarray(out, 'RGBA')
            img.save(d / f"{e['index']:03d}_{e['name'].replace('+', '-')}.png")
            result[e['index']]['characters'][who] = {'box': box, 'pixels': int(m.sum())}
            sheets.setdefault((who, group), []).append((e['index'], img, box))
    # contact sheets: every picture of a group side by side in the group's union box
    for (who, group), items in sheets.items():
        x0 = min(b[0] for _, _, b in items); y0 = min(b[1] for _, _, b in items)
        x1 = max(b[2] for _, _, b in items); y1 = max(b[3] for _, _, b in items)
        w, h = x1 - x0, y1 - y0
        cols = max(1, min(len(items), 1600 // (w + 4)))
        rows = -(-len(items) // cols)
        sheet = Image.new('RGBA', (cols * (w + 4), rows * (h + 4)), (58, 58, 58, 255))
        for i, (_, img, _) in enumerate(items):
            tile = img.crop((x0, y0, x1, y1))
            sheet.alpha_composite(tile, ((i % cols) * (w + 4), (i // cols) * (h + 4)))
        sheet.convert('RGB').save(OUT / who / f'{group}.png')
    (OUT / 'index.json').write_text(json.dumps({str(k): v for k, v in sorted(result.items())}, indent=1))
    counts = {}
    for v in result.values():
        for who in v['characters']:
            counts[who] = counts.get(who, 0) + 1
    print('pictures per character:', counts)


if __name__ == '__main__':
    main()
