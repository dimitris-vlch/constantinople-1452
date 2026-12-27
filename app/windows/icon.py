"""python3 icon.py εικόνα.png έξοδος.syso έκδοση : εικονίδιο και στοιχεία εκδότη του .exe (πόροι COFF για amd64)"""
import sys,io,struct
from PIL import Image
im=Image.open(sys.argv[1]).convert('RGBA'); P=[]
for s in(16,32,48,64,128,256): b=io.BytesIO(); im.resize((s,s),Image.LANCZOS).save(b,'PNG'); P.append((s,b.getvalue()))
grp=struct.pack('<HHH',0,1,len(P))+b''.join(struct.pack('<BBBBHHIH',s%256,s%256,0,0,1,32,len(b),i+1) for i,(s,b) in enumerate(P))
# στοιχεία έκδοσης (VERSIONINFO): Ιδιότητες > Λεπτομέρειες στα Windows
V=[int(x) for x in sys.argv[3].split('.')]; V=(V+[0]*4)[:4]
pad=lambda b:b+b'\0'*(-len(b)%4)
def node(key,val=b'',kids=(),text=0):
    h=pad(b'\0'*6+(key+'\0').encode('utf-16le'))+val
    for k in kids: h=pad(h)+k
    return struct.pack('<HHH',len(h),len(val)//2 if text else len(val),text)+h[6:]
st=lambda k,v:node(k,(v+'\0').encode('utf-16le'),text=1)
N='Κωνσταντινούπολη 1452'; info={'CompanyName':'Dimitris','FileDescription':N,'FileVersion':sys.argv[3],'InternalName':'Constantinople1452','LegalCopyright':'© 2026 Dimitris','OriginalFilename':'Constantinople1452-Windows.exe','ProductName':N,'ProductVersion':sys.argv[3]}
ms,ls=V[0]<<16|V[1],V[2]<<16|V[3]
ver=node('VS_VERSION_INFO',struct.pack('<13I',0xFEEF04BD,0x10000,ms,ls,ms,ls,0x3f,0,0x40004,1,0,0,0),[node('StringFileInfo',kids=[node('040904B0',kids=[st(k,v) for k,v in info.items()],text=1)],text=1),node('VarFileInfo',kids=[node('Translation',struct.pack('<HH',0x409,1200))],text=1)])
items=[(3,i+1,b) for i,(s,b) in enumerate(P)]+[(14,1,grp),(16,1,ver)]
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
