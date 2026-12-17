# compose anim preview frames into sheets of N anims each: sheets.py dir outprefix [n]
import sys,glob,os,re,time
from PIL import Image,ImageDraw
d,prefix=sys.argv[1],sys.argv[2]; n=int(sys.argv[3]) if len(sys.argv)>3 else 8
files=sorted(glob.glob(d+'/*.png'))
names=[]
for f in files:
    b=re.sub(r'_\d+\.png$','',os.path.basename(f))
    if b not in names: names.append(b)
stamp=str(int(time.time()))[-5:]
for si in range(0,len(names),n):
    grp=names[si:si+n]
    rows=[sorted(glob.glob(f'{d}/{g}_[0-9].png')) for g in grp]
    w,h=Image.open(rows[0][0]).size
    S=Image.new('RGB',(w*6,h*len(grp)),'black');dr=ImageDraw.Draw(S)
    for r,(g,fs) in enumerate(zip(grp,rows)):
        for c,f in enumerate(fs): S.paste(Image.open(f).convert('RGB'),(c*w,r*h))
        dr.text((3,r*h+3),g,fill='yellow')
    out=f'{prefix}_{si//n}_{stamp}.png';S.save(out);print(out)
