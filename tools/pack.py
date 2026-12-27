"""python3 pack.py : μικραίνει το web/ στον δίσκο. Τρέχει μετά από κάθε εργαλείο που γράφει .bin, .hdr ή .jpg.
.bin/.hdr -> .gz χωρίς απώλεια (ο ουρανός πρώτα στη μισή ανάλυση), υφές .jpg -> .webp. Τα ασυμπίεστα σβήνονται μόνο αφού ελεγχθεί το νέο αρχείο."""
import os,sys,glob,gzip,json,subprocess,numpy as np
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
W=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../web/')
def sky(p): # RGBE 4096x2048 -> 2048x1024, μέση διαφορά 0,3%
    b=open(p,'rb').read(); k=b.index(b'\n-Y ')+1; e=b.index(b'\n',k)+1; _,h,_,w=b[k:e].split(); h,w=int(h),int(w)
    if w<4096: return
    a=np.frombuffer(b[e:],'u1').reshape(h,w,4); f=a[...,:3].astype('f4')*np.exp2(a[...,3:].astype('f4')-136); g=f.reshape(h//2,2,w//2,2,3).mean((1,3)); x=np.ceil(np.log2(np.maximum(g.max(-1),1e-32))); q=np.clip(g/np.exp2(x)[...,None]*256,0,255)
    open(p,'wb').write(b[:k]+f'-Y {h//2} +X {w//2}\n'.encode()+np.concatenate([q,(x+128)[...,None]],-1).astype('u1').tobytes())
def gz(p):
    b=open(p,'rb').read(); open(p+'.gz','wb').write(gzip.compress(b,9,mtime=0)); assert gzip.open(p+'.gz').read()==b; os.remove(p)
def webp(p):
    o=p[:-4]+'.webp'; subprocess.run(['cwebp','-quiet','-m','6','-sharp_yuv','-q','84',p,'-o',o],check=True); assert Image.open(o).size==Image.open(p).size; os.remove(p)
if __name__=='__main__':
    if os.path.exists(W+'tex/sky.hdr'): sky(W+'tex/sky.hdr')
    G=glob.glob(W+'data/*.bin')+[W+'models/'+n for n in('war.bin','faces.bin') if os.path.exists(W+'models/'+n)]+glob.glob(W+'tex/*.hdr')
    J=[p for p in glob.glob(W+'tex/[0-9]*.jpg')]; T=glob.glob(W+'models/*/textures/*.jpg')
    with ThreadPoolExecutor(6) as X: list(X.map(gz,G)); list(X.map(webp,J+T))
    for p in glob.glob(W+'models/*/*.gltf'): s=open(p).read(); n=s.replace('.jpg"','.webp"').replace('image/jpeg','image/webp'); n!=s and open(p,'w').write(n)
    print('web/ MB',round(sum(os.path.getsize(os.path.join(d,f)) for d,_,F in os.walk(W) for f in F)/1e6,1))
