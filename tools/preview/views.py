# compose the turnaround renders of a character: views.py <dir> <out.png>
import glob, os, sys
from PIL import Image, ImageDraw
d, out = sys.argv[1], sys.argv[2]
files = sorted(glob.glob(os.path.join(d, 'view_*.png')))
ims = [Image.open(f).convert('RGB') for f in files]
w, h = ims[0].size
S = Image.new('RGB', (w * len(ims), h), 'black')
dr = ImageDraw.Draw(S)
for i, (f, im) in enumerate(zip(files, ims)):
    S.paste(im, (i * w, 0))
    dr.text((i * w + 3, 3), os.path.basename(f)[5:-4], fill='yellow')
S.save(out)
print(out)
