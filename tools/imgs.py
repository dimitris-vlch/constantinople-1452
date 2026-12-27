"""βοηθητικό (PIL) για το kit2.py"""
import sys,math,numpy as np
from PIL import Image
rng=np.random.default_rng(5); O=sys.argv[2]; S=sys.argv[3]
def bleed(im):   # χρώμα κάτω από τα διάφανα για να μη φαίνεται μαύρο περίγραμμα
    a=np.asarray(im).astype(np.float32); al=a[...,3:]/255; m=(a[...,:3]*al).sum((0,1))/al.sum(); rgb=a[...,:3]*al+m*(1-al); 
    from PIL import ImageFilter
    bl=np.asarray(Image.fromarray(np.uint8(np.concatenate([a[...,:3]*al,a[...,3:]],-1))).filter(ImageFilter.GaussianBlur(9))).astype(np.float32); ba=np.maximum(bl[...,3:]/255,1e-3); f=np.where(bl[...,3:]>2,np.clip(bl[...,:3]/ba,0,255),m); return Image.fromarray(np.uint8(np.concatenate([a[...,:3]*al+f*(1-al),a[...,3:]],-1)),'RGBA')
if sys.argv[1]=='atlas':
    tiles=[Image.open(f'{S}/card{t}.png').convert('RGBA') for t in range(4)]
    at=Image.new('RGBA',(2048,2048)); 
    for t,im in enumerate(tiles): at.paste(bleed(im),((t%2)*1024,1024-(t//2)*1024))
    at.save(O+'/leaves.png'); print('cov',[round(float((np.asarray(i)[...,3]>100).mean()),2) for i in tiles])
    # κυπαρίσσι: κλαδάκια με πινελιές
    cw=np.zeros((1024,1024,4),np.float32); from PIL import ImageDraw; im=Image.new('RGBA',(1024,1024),(38,52,24,0)); dr=ImageDraw.Draw(im); L=[]
    for k in range(5200):
        y=rng.beta(1.6,1.7); w=.46*(1-abs(2*y-.75)**2.2*.6); x=.5+rng.normal(0,.42)*w; 
        if abs(x-.5)>.47: continue
        L.append((rng.random(),x*1024,(1-y)*1024,rng.uniform(26,75),(x-.5)*1.3+rng.normal(0,.28),rng.uniform(4,9)))
    for z,x,y,l,a,w in sorted(L): b=.42+.75*z; g=np.array([44,62,27])*b*rng.uniform(.85,1.15); dr.line([(x,y),(x+math.sin(a)*l,y-math.cos(a)*l)],fill=(int(g[0]),int(g[1]),int(g[2]),255),width=int(w))
    bleed(im).save(O+'/cypress.png')
else:
    for k in('imp_tree','imp_cyp'): bleed(Image.open(f'{O}/{k}.png').convert('RGBA')).save(f'{O}/{k}.png')
