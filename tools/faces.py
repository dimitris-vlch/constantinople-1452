"""python3 faces.py : πρόσωπα πολεμιστών -> web/models/faces.bin/json, web/tex/face_*.jpg
Πηγή: MakeHuman (CC0) στο source_assets/makehuman. Μία τοπολογία, πολλές μορφές· τρίχες ως λεπτές ταινίες.
Άξονες παιχνιδιού: +x εμπρός, +y πάνω, +z δεξιά, μέτρα."""
import numpy as np,json,os,math,sys
from PIL import Image,ImageDraw,ImageFilter
H=os.path.dirname(os.path.abspath(__file__)); S=H+'/../source_assets/makehuman/'; OUT=H+'/../web/'
rng=np.random.default_rng(1071)
sst=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1))
nz=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-12)
# ---------- πλέγμα βάσης
V=[];T=[];G={};g=None
for l in open(S+'base.obj'):
    s=l.split()
    if not s: continue
    if s[0]=='v':V.append([float(x) for x in s[1:4]])
    elif s[0]=='vt':T.append([float(x) for x in s[1:3]])
    elif s[0]=='g':g=s[1]
    elif s[0]=='f':G.setdefault(g,[]).append([tuple(int(q or 0)-1 for q in x.split('/')[:2]) for x in s[1:]])
V=np.array(V);T=np.array(T); TC={}
def tgt(p):
    if p not in TC:
        d=np.zeros_like(V)
        for l in open(S+'targets/'+p+'.target'):
            if l[0]!='#' and l.strip(): s=l.split(); d[int(s[0])]+=[float(x) for x in s[1:4]]
        TC[p]=d
    return TC[p]
def shape(o):
    v=V.copy(); old=o.get('old',0); v+=(1-old)*(tgt('macrodetails/caucasian-male-young')+tgt('macrodetails/universal-male-young-averagemuscle-averageweight'))+old*(tgt('macrodetails/caucasian-male-old')+tgt('macrodetails/universal-male-old-averagemuscle-averageweight'))
    # ίδια θέση ματιών σε όλες τις μορφές
    for k,w in o.items():
        if k in('old',) or k[0]=='_': continue
        if k.startswith('*'): v+=w*(tgt(k[1:].replace('@','l'))+tgt(k[1:].replace('@','r')))
        else: v+=w*tgt(k)
    e=np.mean([0.5*(v[i].min(0)+v[i].max(0)) for i in EY],0); v=v-[0,e[1],e[2]]
    return np.stack([.1*v[:,2]+.080,1.655+.1*v[:,1],-.1*v[:,0]],1)
EY=[np.unique([i[0] for f in G['helper-%s-eye'%s] for i in f]) for s in 'rl']
UE='expression/units/caucasian/'
REST={UE+'eyebrows-left-down':.30,UE+'eyebrows-right-down':.30,UE+'eye-left-slit':.18,UE+'eye-right-slit':.18,UE+'mouth-compression':.12}
BL={UE+'eye-left-closure':1,UE+'eye-right-closure':1}
SH={UE+'mouth-open':.62,UE+'mouth-depression-retraction':.5,UE+'mouth-upward-retraction':.45,UE+'eyebrows-left-down':.6,UE+'eyebrows-right-down':.6,UE+'nose-left-elevation':.5,UE+'nose-right-elevation':.5,UE+'eye-left-slit':.25,UE+'eye-right-slit':.25}
# ---------- περιοχή και λείανση (Catmull-Clark)
N0=shape(REST)
F=[f for f in G['body'] if (lambda c:c[1]>1.455 and c[1]<1.722 and abs(c[2])<.10)(N0[[i[0] for i in f]].mean(0))]
Fv=np.array([[i[0] for i in f] for f in F]); Ft=np.array([[i[1] for i in f] for f in F])
def cc(P,Fv,uv,Ft):
    nV=len(P); E=np.sort(np.stack([Fv,np.roll(Fv,-1,1)],2).reshape(-1,2),1); U,inv,cnt=np.unique(E,axis=0,return_inverse=True,return_counts=True); inv=inv.reshape(-1); fe=inv.reshape(-1,4); nE=len(U)
    fi=np.repeat(np.arange(len(Fv)),4); bnd=cnt==1; val=np.bincount(Fv.ravel(),minlength=nV); bV=np.zeros(nV,bool); bV[U[bnd].ravel()]=True
    def pos(P):
        fc=P[Fv].mean(1); em=P[U].mean(1); s=np.zeros((nE,3)); np.add.at(s,inv,fc[fi]); ep=np.where(bnd[:,None],em,(P[U].sum(1)+s)/4)
        q=np.zeros_like(P); np.add.at(q,Fv.ravel(),np.repeat(fc,4,0)); r=np.zeros_like(P); ne=np.zeros(nV)
        for k in(0,1): np.add.at(r,U[:,k],em); np.add.at(ne,U[:,k],1)
        n=np.maximum(val,1)[:,None]; v=np.where((bV|(val==0))[:,None],P,(q/n+2*r/np.maximum(ne,1)[:,None]+(n-3)*P)/n); return np.concatenate([v,ep,fc])
    a,b=nV,nV+nE; Q=np.array([Fv[:,k] if j==0 else a+fe[:,k] if j==1 else b+np.arange(len(Fv)) if j==2 else a+fe[:,k-1] for k in range(4) for j in range(4)]).reshape(4,4,-1).transpose(2,0,1).reshape(-1,4)
    c=uv[Ft]; m=(c+np.roll(c,-1,1))/2; f=c.mean(1,keepdims=True); qu=np.stack([np.stack([c[:,k],m[:,k],f[:,0],m[:,k-1]],1) for k in range(4)],1).reshape(-1,4,2); return pos,Q,qu
def upr(uv): return np.stack([1-((1-uv[...,1])-.26)/.52,(uv[...,0]-.74)/.26],-1) # όρθιο πρόσωπο: 0..1, y κάτω
pos1,Q1,QU=cc(N0,Fv,T,Ft); QU=upr(QU); INN=np.array([806/1597,540/800]) # εσωτερικό στόματος, βλεφάρων, μύτης: άλλο σημείο του άτλαντα
NEC=np.array([640/1597,640/800])
def inner(q,c): m=((q<.001)|(q>.999)).any((1,2)); nk=(c[:,1]<1.556)|(c[:,0]<.02); q=q.copy(); q[m&~nk]=INN; k=m&nk; q[k]=NEC+(np.random.default_rng(3).random((k.sum(),1,2))-.5)*0; return q
QU=inner(QU,pos1(N0)[Q1].mean(1))
def weld(Q,qu):
    k=np.concatenate([Q.reshape(-1,1),np.round(qu.reshape(-1,2)*32768).astype(int)],1); u,first,inv=np.unique(k,axis=0,return_index=True,return_inverse=True); return u[:,0],qu.reshape(-1,2)[first],inv.reshape(-1).reshape(Q.shape)
SRC=[weld(Q1,QU),weld(Fv,inner(upr(T[Ft]),N0[Fv].mean(1)))] # ανά επίπεδο: δείκτης θέσης, uv, τετράπλευρα
def normals(P,Q):
    n=np.zeros_like(P); c=np.cross(P[Q[:,2]]-P[Q[:,0]],P[Q[:,3]]-P[Q[:,1]])
    for k in range(4): np.add.at(n,Q[:,k],c)
    return nz(n)
def verts(o,l):
    P=shape(o); return (pos1(P) if l==0 else P),P
def fixneck(P,mail):
    P=P.copy(); k=1-sst(1.500,1.560,P[:,1]); P[:,0]+=.016*k; r=np.hypot((P[:,0]-.002)/.060,P[:,2]/.062); s=np.where(r>1,1/np.maximum(r,1e-6),1); s=1+(s-1)*(1-sst(1.515,1.545,P[:,1])); P[:,0]=.002+(P[:,0]-.002)*s; P[:,2]*=s
    if mail: # αυτιά κάτω από το αλυσιδωτό
        th=np.arctan2(P[:,2],P[:,0]-.008); r=np.hypot((P[:,0]-.008)/.098,P[:,2]/.083); s=np.where((r>1)&(np.abs(th)>.75),1/np.maximum(r,1e-6),1); P[:,0]=.008+(P[:,0]-.008)*s; P[:,2]*=s
    return P
# ---------- μάσκες στο όρθιο πρόσωπο (συντεταγμένες 1597x800, συμμετρικά στο 805)
TW,TH=2048,1024; SX=TW/1597; mir=lambda L:[(1610-x,y) for x,y in L]
def poly(L,blur,both=True):
    im=Image.new('L',(TW,TH),0); d=ImageDraw.Draw(im)
    for q in([L,mir(L)] if both else [L]): d.polygon([(x*SX,y*SX) for x,y in q],fill=255)
    return np.asarray(im.filter(ImageFilter.GaussianBlur(blur*SX)),float)/255
def ell(cx,cy,rx,ry,blur): 
    im=Image.new('L',(TW,TH),0); ImageDraw.Draw(im).ellipse([(cx-rx)*SX,(cy-ry)*SX,(cx+rx)*SX,(cy+ry)*SX],fill=255); return np.asarray(im.filter(ImageFilter.GaussianBlur(blur*SX)),float)/255
LIP=ell(805,522,64,40,5)
BEARD=np.clip(poly([(452,285),(500,290),(515,380),(565,445),(640,487),(706,500),(742,462),(770,442),(806,446),(806,750),(700,735),(560,672),(450,600),(405,520),(425,400)],9)*(1-ell(805,522,70,44,4)),0,1)
MUST=np.clip(poly([(806,446),(770,440),(742,458),(716,500),(712,545),(738,545),(748,508),(806,478)],4),0,1)
BROW=poly([(625,262),(650,243),(690,232),(735,240),(768,256),(764,268),(730,256),(690,250),(655,256)],3)
samp=lambda M,uv:M[np.clip((uv[:,1]*TH).astype(int),0,TH-1),np.clip((uv[:,0]*TW).astype(int),0,TW-1)]
# ---------- σκίαση κοιλοτήτων
def occl(P,N,src=None):
    a=np.zeros(len(P)); Q=P if src is None else src
    for i in range(0,len(P),400):
        d=Q[None]-P[i:i+400,None]; r=np.linalg.norm(d,axis=2)+1e-9; c=(d*N[i:i+400,None]).sum(2)/r; w=np.exp(-(r/.018)**2); a[i:i+400]=(np.clip(c-.12,0,1)*w).sum(1)/w.sum(1)
    return np.clip(1-3.4*a,.22,1)
AO0=[None,None]
def AO1(L): # κοντινότερη κορυφή του λεπτομερούς
    P,a=AO0; return np.array([a[np.argmin(((P-q)**2).sum(1))] for q in L.P0])
# ---------- σταθερή τοπολογία ανά επίπεδο
MT=dict(skin=0,eye=1,hair=2,brow=3,lash=4,teeth=5)
class Lod: pass
def build(l):
    L=Lod(); ix,uv,Q=SRC[l]; L.ix,L.uv,L.Q=ix,uv,Q; P,_=verts(REST,l); P=P[ix]; N=normals(P,Q); L.P0=P
    tri=np.concatenate([Q[:,[0,1,2]],Q[:,[0,2,3]]]); L.tri=tri; ar=np.linalg.norm(np.cross(P[tri[:,1]]-P[tri[:,0]],P[tri[:,2]]-P[tri[:,0]]),axis=1); cen=uv[tri].mean(1)
    L.ao=occl(P,N)*np.where(np.abs(uv-INN).max(1)<1e-4,.30,1) if l==0 else None
    if l==0: AO0[:]=[P,L.ao]
    def roots(M,n,extra=1):
        w=ar*samp(M,cen)*extra; t=rng.choice(len(tri),n,p=w/w.sum()); a,b=rng.random(n),rng.random(n); s=a+b>1; a[s],b[s]=1-a[s],1-b[s]; return t,np.stack([1-a-b,a,b],1)
    front=(N[tri].mean(1)[:,0]>-.45)
    nb,nm,nw=[(9000,1900,820),(900,220,120)][l]; L.hair=[]
    for kind,M,n in(('beard',BEARD*(1-.8*MUST),nb),('must',MUST,nm),('brow',BROW,nw)):
        t,b=roots(M,n,front); L.hair.append((kind,t,b,rng.random((n,6)),rng.integers(0,1<<30)))
    L.seg=[3,2][l]; return L
def flow(kind,p,n,r):
    s=np.sign(p[:,2]); az=np.abs(p[:,2])
    if kind=='brow': d=np.stack([-.25*np.ones(len(p)),.55-15*(az-.012),s*1.0],1)
    elif kind=='must': d=np.stack([.05*np.ones(len(p)),-.55-14*az,s*(.55+10*az)],1)
    else: d=np.stack([.30*sst(.03,.0,az),-np.ones(len(p)),-s*.12*sst(.02,.06,az)],1)
    d=d+ (r[:,:3]-.5)*(.5 if kind!='brow' else .35); d=d-(d*n).sum(1)[:,None]*n; return nz(d)
def strands(L,P,N,st,l):
    """ταινίες: 2 κορυφές ανά κόμβο, μύτη μηδενικού πλάτους"""
    out=[]
    for kind,t,b,r,_ in L.hair:
        q=L.tri[t]; p=(P[q]*b[:,:,None]).sum(1); n=nz((N[q]*b[:,:,None]).sum(1)); d=flow(kind,p,n,r); az=np.abs(p[:,2])
        chin=sst(.045,.0,az)*sst(1.60,1.55,p[:,1])
        if kind=='brow': ln=(.0075+.004*r[:,3])*st['brow']; lift=.20; w=.00026
        elif kind=='must': ln=(.010+.009*r[:,3])*st['must']; lift=.20; w=.00032
        else: ln=(.35+.65*r[:,3])*(st['len']*(.45+.55*chin)+.0*az)*(.55+.45*sst(1.645,1.585,p[:,1])); lift=.30-.12*min(1,st['len']/.05); w=.00034 if st['len']>.007 else .00020
        w*=[1,3.6][l]; g=np.array([0,-1.,0]); cp=[]; k=L.seg
        # τούφες: οι μύτες μαζεύονται σε λίγα κέντρα
        tip=p+(d*(1-lift)+n*lift)*ln[:,None]
        if kind=='beard' and st['len']>.012:
            c=(np.arange(len(p))%[280,50][l]); ct=np.array([tip[c==i].mean(0) for i in range(c.max()+1)]); o=np.argmin(((tip[:,None]-tip[None,:[280,50][l]])**2).sum(2),1); tip=tip+(tip[o]-tip)*(.25+.45*r[:,4])[:,None]*min(1,st['len']/.03)
        R=[]
        for i in range(k+1):
            u=i/k; x=p*(1-u)+tip*u+n*(math.sin(u*math.pi)*.10*ln[:,None])*(1 if kind!='brow' else .5); x=x+g*(u*u*.12*ln[:,None])*(kind=='beard'); x=x+np.stack([np.sin(u*5+r[:,5]*6.28),0*u*r[:,0],np.cos(u*4.3+r[:,2]*6.28)],1)*(u*ln*st['curl'])[:,None]; R.append(x)
        R=np.array(R); R[0]-=n*.0006; dd=nz(R[-1]-R[0]); sd=nz(np.cross(dd,nz(n+(r[:,:3]-.5)*.9))); W=[1,.95,.65,.10] if k==3 else [1,.8,.12]
        A=np.stack([np.stack([R[i]-sd*w*W[i],R[i]+sd*w*W[i]],1) for i in range(k+1)],1) # n,k+1,2,3
        nn=nz(n*.75+dd*-.0+nz(R[-1]-[.0,1.60,0])*.5); out.append((A.reshape(-1,3),np.repeat(nn,2*(k+1),0)))
    return out
def eyes(P,l):
    """βολβός με κερατοειδή, στραμμένος εμπρός· uv = γωνιακή απόσταση από το κέντρο"""
    n,m=[(28,14),(12,6)][l]; VV=[];NN=[];UU=[];I=[];o=0
    for e in EY:
        a,b=P[e].min(0),P[e].max(0); c=(a+b)/2; r=((b-a)[1]+(b-a)[2])/4
        th=np.linspace(0,1.75,m+1); A=np.arange(n)/n*2*math.pi; ct,st_=np.cos(th)[:,None],np.sin(th)[:,None]; d=np.stack([ct*np.ones(n),st_*np.sin(A),st_*np.cos(A)],2).reshape(-1,3); q=np.repeat(th,n); bulge=.055*np.clip(1-(q/.52)**2,0,1)
        VV.append(c+d*(r*(.985+bulge))[:,None]); NN.append(d); UU.append(np.stack([d[:,2],d[:,1]],1)*(q/np.maximum(np.sin(q),1e-6))[:,None])
        F=[(i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k) for i in range(m) for k in range(n)]; F=np.array(F); tr=np.concatenate([F[:,[0,1,2]],F[:,[0,2,3]]]); x=VV[-1]; f=np.cross(x[tr[:,1]]-x[tr[:,0]],x[tr[:,2]]-x[tr[:,0]]); s=(f*(x[tr].mean(1)-c)).sum(1)<0; tr[s]=tr[s][:,::-1]; I.append(tr+o); o+=len(d)
    return np.concatenate(VV),np.concatenate(NN),np.concatenate(UU),np.concatenate(I)
def lashes(P,l):
    out=[]; rr=np.random.default_rng(5); c0=[34,0][l]
    for e,s in zip(EY,'rl'):
        c=(P[e].min(0)+P[e].max(0))/2
        for part,cnt,ln in((2,c0*2,.0085),(1,c0,.0048)):
            h=np.unique([i[0] for f in G['helper-%s-eyelashes-%d'%(s,part)] for i in f]); D=np.linalg.norm(P[h]-c,axis=1); k=len(h)//5; ro=P[h][np.argsort(D)[:k]]; ti=P[h][np.argsort(-D)[:k]]; ro=ro[np.argsort(ro[:,2])]; ti=ti[np.argsort(ti[:,2])]
            for _ in range(cnt):
                u=rr.random()*(k-1); i=min(int(u),k-2); f=u-i; a=ro[i]*(1-f)+ro[i+1]*f; b=ti[i]*(1-f)+ti[i+1]*f; d=b-a; d=d/np.linalg.norm(d)*ln*rr.uniform(.6,1); d[1]+=(.0028 if part==2 else -.0012); w=np.array([0,0,.00016]); out.append(np.array([a-w,a+w,a+d*.55-[0,.0006*(part==2),0]-w*.8,a+d*.55-[0,.0006*(part==2),0]+w*.8,a+d-w*.1,a+d+w*.1]))
    return np.array(out).reshape(-1,3) if out else np.zeros((0,3))
TE=[(k,np.unique([i[0] for f in G[k] for i in f])) for k in('helper-upper-teeth','helper-lower-teeth')]
def assemble(o,st,L,l,mail,info=False):
    P,B=verts({**REST,**o},l); P=fixneck(P[L.ix],mail); N=normals(P,L.Q); B2=B; out=[(P,N)]; ev,en,eu,ei=eyes(B2,l); out.append((ev,en)); out+=strands(L,P,N,st,l); la=lashes(B2,l); out.append((la,np.tile([.8,.6,0],(len(la),1)))); 
    te=[]; ti=[]; n=0
    for k,ids in TE: m={v:i for i,v in enumerate(ids)}; te.append(B2[ids]-[.0025,0,0]); F=np.array([[m[i[0]] for i in f] for f in G[k]]); ti.append(np.concatenate([F[:,[0,1,2]],F[:,[0,2,3]]])+n); n+=len(ids)
    te=np.concatenate(te); out.append((te,np.tile([1.,0,0],(len(te),1))))
    PP=np.concatenate([a for a,_ in out]); NN=np.concatenate([b for _,b in out])
    if not info: return PP,NN
    I=[L.tri]; mat=[np.full(len(P),0)]; uv=[L.uv]; t=[np.zeros(len(P))]; off=len(P); I.append(ei+off); mat.append(np.full(len(ev),1)); uv.append(eu*.25+.5); t.append(np.zeros(len(ev))); off+=len(ev); roots=[np.arange(len(P)),np.full(len(ev),-1)]
    k=L.seg
    for (kind,tt,b,r,_),(a,_) in zip(L.hair,out[2:5]):
        n=len(tt); base=off+np.arange(n)[:,None]*(2*(k+1)); q=np.concatenate([np.stack([base[:,0]+2*i+x for x in y],1) for i in range(k) for y in((0,1,2),(1,3,2))]); I.append(q); mat.append(np.full(len(a),MT['brow'] if kind=='brow' else MT['hair'])); u=(L.uv[L.tri[tt]]*b[:,:,None]).sum(1); uv.append(np.repeat(u,2*(k+1),0)); t.append(np.tile(np.repeat(np.linspace(0,1,k+1),2),n)*.98+.01*np.repeat(r[:,3],2*(k+1))); roots.append(np.repeat(L.tri[tt][np.arange(n),b.argmax(1)],2*(k+1))); off+=len(a)
    n=len(la)//6; base=off+np.arange(n)[:,None]*6; I.append(np.concatenate([np.stack([base[:,0]+2*i+x for x in y],1) for i in range(2) for y in((0,1,2),(1,3,2))]).astype(int) if n else np.zeros((0,3),int)); mat.append(np.full(len(la),4)); uv.append(np.zeros((len(la),2))); t.append(np.zeros(len(la))); roots.append(np.array([np.argmin(((P-la[i//6*6])**2).sum(1)) for i in range(len(la))],int)); off+=len(la)
    I.append(np.concatenate(ti)+off); mat.append(np.full(len(te),5)); uv.append(np.clip(np.stack([te[:,2]*10+.5,(te[:,1]-1.45)*5],1),0,1)); t.append(np.zeros(len(te))); roots.append(np.full(len(te),-2))
    return dict(P=PP,I=np.concatenate(I),mat=np.concatenate(mat),uv=np.concatenate(uv),t=np.concatenate(t),root=np.concatenate(roots),nskin=len(P),nte=len(te),nup=len(TE[0][1]))
# ---------- μορφές: 0 ήρωας, 1-5 Βυζαντινοί, 6-9 βαριοί Σελτζούκοι, 10-13 ελαφριοί
A='*'; N_='nose/nose-'; C_='chin/chin-'; HD='head/head-'
ST=dict(len=.03,must=1,brow=1,curl=.05); s_=lambda **k:{**ST,**k}
FC=[
 ({'old':.12,N_+'hump-incr':.45,N_+'greek-incr':.35,C_+'bones-incr':.5,C_+'prominent-incr':.3,'*cheek/@-cheek-bones-incr':.45,HD+'fat-decr':.35,HD+'rectangular':.3},s_(len=.026,must=1.15,brow=1.15,curl=.06),'middleage_caucasian_male',(.63,.60,.56),(.030,.017,.010)),
 ({N_+'hump-incr':.8,HD+'fat-decr':.5,'*cheek/@-cheek-inner-decr':.4,C_+'width-decr':.3},s_(len=.015,must=.9),'young_caucasian_male',(.58,.56,.52),(.020,.012,.008)),
 ({'old':.55,N_+'width1-incr' if os.path.exists(S+'targets/nose/nose-width1-incr.target') else N_+'point-width-incr':.6,HD+'square':.5,'*eyes/@-eye-bag-incr':.6},s_(len=.045,must=1.3,brow=1.3,curl=.10),'old_caucasian_male',(.55,.56,.56),(.16,.145,.13)),
 ({HD+'round':.5,N_+'curve-concave':.4,C_+'width-incr':.4,'*cheek/@-cheek-volume-incr':.4},s_(len=.008,must=.8),'young_caucasian_male2',(.66,.62,.58),(.055,.030,.014)),
 ({'old':.25,HD+'oval':.6,N_+'point-down':.6,N_+'hump-incr':.4,'mouth/mouth-scale-horiz-incr':.3},s_(len=.032,must=1.2,curl=.12),'middleage_caucasian_male',(.56,.54,.52),(.022,.014,.010)),
 ({HD+'rectangular':.6,N_+'greek-incr':.7,'*eyes/@-eye-height2-decr':.5,C_+'cleft-incr':.5},s_(len=.0045,must=.45),'young_caucasian_male',(.62,.60,.57),(.035,.022,.013)),
 ({'old':.2,'*cheek/@-cheek-bones-incr':.8,'*eyes/@-eye-epicanthus-in':.35,'*eyes/@-eye-height2-decr':.5,N_+'point-width-incr':.3,HD+'square':.4},s_(len=.030,must=1.4,brow=1.2),'middleage_asian_male',(.50,.46,.41),(.014,.010,.008)),
 ({'old':.45,'*cheek/@-cheek-bones-incr':.7,N_+'hump-incr':.7,HD+'fat-decr':.5,'*eyes/@-eye-bag-incr':.5},s_(len=.050,must=1.5,brow=1.2),'old_asian_male',(.56,.55,.52),(.035,.028,.024)),
 ({'*cheek/@-cheek-bones-incr':.5,'*eyes/@-eye-epicanthus-in':.5,HD+'round':.3,'*eyes/@-eye-corner2-up':.3},s_(len=.018,must=1.3),'middleage_asian_male',(.46,.42,.37),(.012,.009,.008)),
 ({'old':.3,N_+'hump-incr':1.0,N_+'point-down':.5,C_+'prominent-incr':.4,HD+'triangular':.4},s_(len=.036,must=1.3,curl=.08),'middleage_caucasian_male',(.46,.43,.39),(.016,.011,.009)),
 ({'*cheek/@-cheek-bones-incr':.8,'*eyes/@-eye-epicanthus-in':.5,HD+'round':.5,'*eyes/@-eye-height2-decr':.4},s_(len=.010,must=1.35),'middleage_asian_male',(.47,.43,.38),(.013,.010,.008)),
 ({'old':.5,'*cheek/@-cheek-bones-incr':.6,HD+'fat-decr':.6,'*eyes/@-eye-epicanthus-in':.3},s_(len=.040,must=1.5),'old_asian_male',(.54,.52,.49),(.06,.052,.046)),
 ({HD+'fat-decr':.3,N_+'hump-incr':.5,'*eyes/@-eye-corner2-up':.4},s_(len=.0045,must=1.2),'young_caucasian_male2',(.47,.42,.37),(.013,.009,.007)),
 ({'old':.2,HD+'oval':.5,'*cheek/@-cheek-volume-decr':.5,N_+'point-down':.4},s_(len=.022,must=1.4,curl=.09),'middleage_caucasian_male',(.45,.41,.36),(.014,.010,.008)),
]
SK=['middleage_caucasian_male','old_caucasian_male','young_caucasian_male','young_caucasian_male2','middleage_asian_male','old_asian_male']
def textures():
    for i,n in enumerate(SK):
        im=Image.open(S+'skins/'+n+'.png').convert('RGB'); s=im.size[0]; c=im.crop((int(.74*s),int(.26*s),s,int(.78*s))).rotate(-90,expand=True)
        c=c.resize((TW,TH),Image.LANCZOS); a=np.asarray(c,float)/255
        # χείλη: σβήνω τα ζωγραφισμένα δόντια
        lp=np.array([.66,.36,.31])*a[int(560*SX),int(805*SX)]/np.array([.80,.60,.50]); yy,xx=np.mgrid[0:TH,0:TW]; m=ell(805,521,52,26,6)[...,None]*.9; st=1+.05*np.sin(xx*.55+np.sin(yy*.06)*2)+.04*rng.standard_normal((TH,TW)); a=a*(1-m)+lp*st[...,None]*m
        L=a.mean(2); bl=np.asarray(Image.fromarray((np.clip(L,0,1)*255).astype('uint8')).filter(ImageFilter.GaussianBlur(9)),float)/255; hp=L-bl
        # ζωντάνια: κοκκινίλα σε μύτη, μάγουλα, αυτιά
        red=np.clip(ell(805,395,42,40,16)*.55+ell(640,400,70,40,30)*.45+ell(970,400,70,40,30)*.45,0,1)[...,None]; a=a*(1-red*np.array([.02,.15,.15]))
        a=np.clip(a*(1+hp[...,None]*.9),0,1); Image.fromarray((a*255).astype('uint8')).save(OUT+f'tex/face_{i}.jpg',quality=91)
        h=np.clip(.5+hp*2.6,0,1); oil=np.clip(ell(805,330,30,95,14)*.9+ell(805,150,190,60,40)*.7+ell(655,370,60,30,20)*.35+ell(955,370,60,30,20)*.35,0,1); Image.fromarray((np.stack([h,oil,np.maximum(BEARD,MUST)],2)*255).astype('uint8')).save(OUT+f'tex/faced_{i}.jpg',quality=92,subsampling=0)
    # μικροανάγλυφο: πόροι και λεπτές γραμμές, επαναλαμβανόμενο
    n=512; yy,xx=np.mgrid[0:n,0:n]; F1=np.full((n,n),9e9); F2=F1.copy(); g=36; jit=rng.random((g,g,2)); cell=n/g
    for di in(-1,0,1):
        for dj in(-1,0,1):
            ci=(yy//cell).astype(int)+di; cj=(xx//cell).astype(int)+dj; j=jit[ci%g,cj%g]; d=np.hypot((ci+j[...,0])*cell-yy,(cj+j[...,1])*cell-xx); F2=np.minimum(np.maximum(F1,d),F2); F1=np.minimum(F1,d)
    pore=np.clip(1-F1/(cell*.30),0,1)**1.5; line=np.clip(1-(F2-F1)/(cell*.18),0,1); h=np.clip(.75-.6*pore-.28*line+.05*rng.standard_normal((n,n)),0,1); Image.fromarray((h*255).astype('uint8')).filter(ImageFilter.GaussianBlur(.8)).save(OUT+'tex/face_pore.png')
def oct_(N): N=N/np.abs(N).sum(1)[:,None]; o=N[:,[0,2]].copy(); m=N[:,1]<0; s=np.where(o>=0,1,-1); o[m]=((1-np.abs(o[:,::-1]))*s)[m]; q=np.round((o*.5+.5)*255).astype('<u2'); return q[:,0]*256+q[:,1]
if __name__=='__main__':
    if '--mesh' not in sys.argv: textures()
    blob=b''; man=dict(lods=[],faces=[dict(skin=SK.index(f[2]),tint=f[3],hair=f[4],len=f[1]['len'],must=f[1]['must']) for f in FC],scale=.25/32767,org=[0,1.6,0])
    for l in(0,1):
        L=build(l); I=assemble({},ST,L,l,False,True); n=len(I['P']); ns=I['nskin']; P0=I['P']
        def delta(T):
            a=verts(REST,l)[0][L.ix]; b,_=verts({**REST,**{k:w+REST.get(k,0) for k,w in T.items()}},l); d=b[L.ix]-a; o=np.zeros((n,3)); r=I['root']; m=r>=0; o[m]=d[r[m]]; B1=shape(REST); B2=shape({**REST,**{k:w+REST.get(k,0) for k,w in T.items()}}); te=np.concatenate([B2[i]-B1[i] for _,i in TE]); o[n-I['nte']:]=te; return o
        bl,sh=delta(BL),delta(SH); ao=np.ones(n); a=L.ao if l==0 else AO1(L); r=np.clip(I['root'],0,ns-1); ao=np.where(I['root']>=0,a[r],1); hw=sst(1.47,1.565,P0[:,1]); hw[I['mat']!=0]=sst(1.47,1.565,P0[r,1])[I['mat']!=0]; hw[(I['mat']==1)|(I['mat']==5)]=1
        ny=sst(1.70,1.655,P0[:,1])*.75+.25
        at=np.zeros(n,np.dtype([('u','<u2',2),('m','u1',4),('b','<i2',3),('s','<i2',3)])); at['u']=np.round(np.clip(I['uv'],0,1)*65535); at['m']=np.stack([I['mat'],np.round(I['t']*255),np.round(hw*255),np.round(np.clip(ao*np.where(I['mat']==0,ny,np.maximum(ny,.6)),0,1)*255)],1); q=lambda d:np.round(np.clip(d/man['scale'],-32767,32767)); at['b']=q(bl); at['s']=q(sh)
        e=dict(n=n,attr=len(blob)); blob+=at.tobytes(); e['idx']=len(blob); e['ni']=I['I'].size; blob+=I['I'].ravel().astype('<u4').tobytes(); e['pos']=len(blob); hs=np.where((I['mat']!=2)&(I['mat']!=3)&(I['mat']!=4))[0]
        # οι τρίχες δεν ρίχνουν σκιά: οι δείκτες δέρματος πρώτα
        e['nsh']=int(sum(len(x) for x in [L.tri])*3+len(eyes(shape(REST),l)[3])*3)
        for i,f in enumerate(FC):
            P,N=assemble(f[0],f[1],L,l,i<10); a=np.zeros((n,4),'<i2'); a[:,:3]=q(P-man['org']); a[:,3]=oct_(N).astype('<u2').view('<i2'); blob+=a.tobytes()
        man['lods'].append(e); print('lod',l,'κορυφές',n,'τρίγωνα',e['ni']//3,'δέρμα',ns)
    open(OUT+'models/faces.bin','wb').write(blob); json.dump(man,open(OUT+'models/faces.json','w')); print(round(len(blob)/1e6,1),'MB')
