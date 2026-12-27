"""python3 icon.py εικόνα.png έξοδος.syso : εικονίδιο του .exe (πόρος COFF για amd64)"""
import sys,io,struct
from PIL import Image
im=Image.open(sys.argv[1]).convert('RGBA'); P=[]
for s in(16,32,48,64,128,256): b=io.BytesIO(); im.resize((s,s),Image.LANCZOS).save(b,'PNG'); P.append((s,b.getvalue()))
grp=struct.pack('<HHH',0,1,len(P))+b''.join(struct.pack('<BBBBHHIH',s%256,s%256,0,0,1,32,len(b),i+1) for i,(s,b) in enumerate(P))
items=[(3,i+1,b) for i,(s,b) in enumerate(P)]+[(14,1,grp)]
dirh=lambda n:struct.pack('<IIHHHH',0,0,0,0,0,n); types={}
for t,i,b in items: types.setdefault(t,[]).append((i,b))
off=16+8*len(types); L2={}; 
for t,v in types.items(): L2[t]=off; off+=16+8*len(v)
L3={}
for t,v in types.items():
    for i,b in v: L3[t,i]=off; off+=24
DE={}
for t,i,b in items: DE[t,i]=off; off+=16
DA={}
for t,i,b in items: off=(off+7)//8*8; DA[t,i]=off; off+=len(b)
o=bytearray(off); w=lambda p,b:o.__setitem__(slice(p,p+len(b)),b)
w(0,dirh(len(types))+b''.join(struct.pack('<II',t,L2[t]|1<<31) for t in sorted(types))); R=[]
for t,v in types.items():
    w(L2[t],dirh(len(v))+b''.join(struct.pack('<II',i,L3[t,i]|1<<31) for i,_ in v))
    for i,b in v: w(L3[t,i],dirh(1)+struct.pack('<II',1033,DE[t,i])); w(DE[t,i],struct.pack('<IIII',DA[t,i],len(b),0,0)); w(DA[t,i],b); R.append(DE[t,i])
rel=b''.join(struct.pack('<IIH',r,0,3) for r in R); h=20+40
f=struct.pack('<HHIIIHH',0x8664,1,0,h+len(o)+len(rel),1,0,0)+b'.rsrc\0\0\0'+struct.pack('<IIIIIIHHI',0,0,len(o),h,h+len(o),0,len(R),0,0x40000040)
open(sys.argv[2],'wb').write(f+bytes(o)+rel+b'.rsrc\0\0\0'+struct.pack('<IhHBB',0,1,0,3,0)+struct.pack('<I',4))
