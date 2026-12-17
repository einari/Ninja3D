import sys
from PIL import Image
fs=sys.argv[2:]
ims=[Image.open(f).convert('RGB') for f in fs]
w,h=ims[0].size
S=Image.new('RGB',(w*len(ims),h))
[S.paste(im,(i*w,0)) for i,im in enumerate(ims)]
S.save(sys.argv[1])
