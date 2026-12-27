"""Φοράει στους πολεμιστές τα προσομοιωμένα ρούχα και τις παλάμες (καλείται από το warriors.py)."""
import numpy as np,math,os
import body as BD
from PIL import Image
import warriors as W_
SRC=BD.SRC; sst=W_.sst; AD=W_.AD; J=W_.J; tor=W_.tor; IN=np.load(SRC+'in.npz'); _c={}
def edges(q): return np.unique(np.sort(np.concatenate([q[:,[a,b]] for a,b in((0,1),(1,2),(2,3),(3,0))]),1),axis=0)
def lap(X,E,n,k=.5,keep=None):
    d=np.bincount(E.ravel(),minlength=len(X)).astype(float)
    if X.ndim==1: return lap(X[:,None],E,n,k,keep)[:,0]
    for _ in range(n):
        a=np.stack([np.bincount(E[:,0],X[E[:,1],j],len(X))+np.bincount(E[:,1],X[E[:,0],j],len(X)) for j in range(X.shape[1])],1); L=a/np.maximum(d,1)[:,None]-X
        if keep is not None: L[keep]=0
        X=X+L*k
    return X
def nrm(V,q):
    n=np.zeros_like(V); fn=np.cross(V[q[:,2]]-V[q[:,0]],V[q[:,3]]-V[q[:,1]])
    for i in range(4): np.add.at(n,q[:,i],fn)
    return n/(np.linalg.norm(n,axis=1)[:,None]+1e-12)
def load(name,sm):
    """πτυχές μετά από λίγη λείανση και σκίαση στις κοιλότητες"""
    if (name,sm) in _c: return _c[name,sm]
    z=np.load(SRC+name+'.npz'); V,q=z['V'].astype(float),z['q']; E=edges(q); pin=z['pin']>.5; V=lap(V,E,sm,.5,pin)
    if name[:3]=='top': # το στήθος απλώνει χωρίς τσάκισμα
        g=(1-sst(.060,.105,np.hypot(V[:,1]-1.305,(np.abs(V[:,2])-.095)*.9)))*(V[:,0]>.02); V=V+(lap(V,E,160,.5,pin)-V)*g[:,None]
    S=lap(V,E,40,.5); n=nrm(S,q); d=((V-S)*n).sum(1); d=lap(d,E,2); s=np.percentile(np.abs(d),90)+1e-6; ao=np.clip(1+.42*np.minimum(d/s,.6)+.10*np.maximum(-1.6,np.minimum(0,d/s)),.38,1.22); _c[name,sm]=(V,q,ao,E); return _c[name,sm]
def polar(P,k):
    s=1 if k=='R' else -1; a=np.array(J['ua'+k]); d=AD(s); t=(P-a)@d; r=P-a-t[:,None]*d; return t,np.linalg.norm(r,axis=1),r
def clampR(V,k,m,ts,rs):
    t,l,r=polar(V,k); lim=np.interp(t,ts,rs); f=np.where(m&(l>lim),lim/np.maximum(l,1e-6)-1,0); return V+r*f[:,None]
def armweights(V,E):
    w={}
    for k in'RL':
        s=1 if k=='R' else -1; t,l,_=polar(V,k); w[k]=lap(sst(-.05,.065,t)*(1-sst(.080+.03*sst(.2,.3,t),.105+.03*sst(.2,.3,t),l))*(V[:,2]*s>.08),E,14)
    return w
def grid(V,ao,n,sx,sy):
    r=len(V)//n; i=np.unique(np.r_[np.arange(0,r,sy),r-1]); return i,r
def faces_of(q,keep): m=keep[q].all(1); return q[m]
def main_part(q,n):
    p=np.arange(n)
    while True: # ετικέτες ως το μικρότερο δείκτη
        m=p[q].min(1); r=p.copy(); [np.minimum.at(r,q[:,i],m) for i in range(4)]; r=r[r]
        if (r==p).all(): break
        p=r
    l=p[q[:,0]]; v,c=np.unique(l,return_counts=True); return q[l==v[c.argmax()]]
def thin(m,V,q,mat,col,W,cell):
    """λιγότερα τρίγωνα για μακριά: ενώνει κορυφές ανά κύβο"""
    T=np.r_[q[:,[0,1,2]],q[:,[0,2,3]]]; k=np.floor(V/cell+.5).astype(int); _,g=np.unique(k,axis=0,return_inverse=True); g=g.ravel(); n=g.max()+1; c=np.bincount(g,minlength=n)[:,None]; av=lambda A:np.stack([np.bincount(g,A[:,i],n) for i in range(A.shape[1])],1)/c
    T=g[T]; T=T[(T[:,0]!=T[:,1])&(T[:,1]!=T[:,2])&(T[:,0]!=T[:,2])]; _,i=np.unique(np.sort(T,1),axis=0,return_index=True); T=T[np.sort(i)]; m.add(av(V),T,mat,av(np.broadcast_to(col,(len(V),3)).astype(float)),{a:av(np.asarray(x,float).reshape(-1,1))[:,0] for a,x in W.items()})
CL=0 # ελαφρύτερα ρούχα για τη μεσαία απόσταση
def compact(V,q,*A):
    ids,inv=np.unique(q,return_inverse=True); return V[ids],inv.reshape(q.shape),[a[ids] for a in A]
def top(m,lod,name,mat,armour,cuff=None,sm=5,collar=False):
    if lod==2: return False
    lod=max(lod,CL)
    V,q,ao,E=load(name,sm); V=V.copy()
    if lod==1: n=len(IN['topV0']); V,q,ao=V[:n].copy(),IN['topq0'],ao[:n]; E=edges(q)
    ec,cn=np.unique(np.sort(np.concatenate([q[:,[a,b]] for a,b in((0,1),(1,2),(2,3),(3,0))]),1),axis=0,return_counts=True); BE=ec[cn==1]; bd=np.zeros(len(V),bool); bd[BE.ravel()]=True
    for k in'RL': # ίσια άκρη μανικιού
        t,l,_=polar(V,k); g=bd&(t>.46)&(l<.09); V[g]+=(.508-t[g])[:,None]*AD(1 if k=='R' else -1)
    nb=bd&(V[:,1]>1.42); ne=BE[nb[BE].all(1)]; Z=lap(V,ne,60,.5); V[nb]=Z[nb] # λεία λαιμόκοψη
    if collar:
        c_=V[nb].mean(0); an=np.arctan2(V[nb][:,2]-c_[2],V[nb][:,0]-c_[0]); o=np.argsort(an); L=V[nb][o]; L=np.r_[L,L[:1]]; up_=np.array([0,1.,0])
        for h,rr in((.004,.0085),(.016,.0075),(.027,.0065)): W_.tube(m,L+up_*h+(c_-L)*[.03,0,.03]*(h/.01),[rr]*len(L),mat,(.40,.34,.32) if h<.02 else (.62,.50,.30),lambda T,V:{'chest':1.},n=6 if lod==0 else 4,ref=(0,1,0),cap=False)
    w=armweights(V,E); wa=w['R']+w['L']
    y0=np.load(SRC+name+'.npz')['V0'][:len(V),1]; q=main_part(faces_of(q,y0>.981),len(V))
    if armour:
        for k in'RL':
            on=w[k]>.35; V=clampR(V,k,on,[-.09,-.02,.10,.20,.27,.305,.33,.40,.50,.53],[.074,.080,.080,.078,.075,.058,.047,.043,.034,.032] if armour!='bare' else [.2]*10)
        a,b=tor(V[:,1],.012); rr=np.sqrt((V[:,0]/a)**2+(V[:,2]/b)**2); f=np.where((wa<.3)&(rr>1),1/np.maximum(rr,1e-6),1); V[:,0]*=f; V[:,2]*=f
        q=faces_of(q,(V[:,1]>1.315)|(wa>.25))
    V,q,(ao,wr,wl)=compact(V,q,ao,w['R'],w['L']); W={}; tw=W_.torsoW(V)
    for k,x in tw.items(): W[k]=x*np.clip(1-wr-wl,0,1)
    col=np.repeat(ao[:,None],3,1)
    for k,x in(('R',wr),('L',wl)):
        t,_,_=polar(V,k); e=sst(.285-.055,.285+.055,t); W['ua'+k]=x*(1-e); W['fa'+k]=x*e
        if cuff is not None: c=(x>.5)&(t>.455); col[c]*=cuff
    thin(m,V,q,mat,col,W,.036) if lod==1 and not CL else m.add(V,q,mat,col,W); return True
def pants(m,lod,name,mat,kind,sm=5):
    if lod==2: return False
    lod=max(lod,CL)
    V,q,ao,E=load(name,sm); V=V.copy()
    if lod==1: n=len(IN[name+'V0']); V,q,ao=V[:n].copy(),IN[name+'q0'],ao[:n]
    s=np.where(V[:,2]>=0,1,-1); y=V[:,1]; c=np.stack([0*y,y,s*np.interp(y,[.5,.93],[.10,.095])],1); r=V-c; l=np.hypot(r[:,0],r[:,2])
    ys,rs=dict(greave=([.28,.32,.46,.53,.60,.72,.9],[.058,.062,.064,.066,.082,.080,.070]),kaftan=([.28,.40,.44,.58,.70,.9],[.056,.062,.080,.086,.074,.068]),coat=([.28,.38,.42,.55,.68,.9],[.056,.060,.080,.086,.074,.068]))[kind]
    f=np.minimum(1,np.interp(y,ys,rs)/np.maximum(l,1e-6)); V=c+r*np.stack([f,1+0*f,f],1); R=sst(-.03,.03,V[:,2]); kn=sst(.44,.57,y); hp=sst(.86,1.0,y); col=np.repeat(ao[:,None],3,1); W=({'pelvis':hp,'thR':kn*(1-hp)*R,'thL':kn*(1-hp)*(1-R),'shR':(1-kn)*R,'shL':(1-kn)*(1-R)}); thin(m,V,q,mat,col,W,.040) if lod==1 and not CL else m.add(V,q,mat,col,W); return True
def _grid(m,name,n,closed,lod,st,sm):
    V,q,ao,E=load(name,sm); r=len(V)//n; sx,sy=st[lod]; I=np.unique(np.r_[np.arange(0,r,sy),r-1]); K=np.arange(0,n,sx); K=K if closed else np.unique(np.r_[K,n-1]); ids=(I[:,None]*n+K[None]).ravel(); a=len(K); e=a if closed else a-1
    F=np.array([[i*a+k,i*a+(k+1)%a,(i+1)*a+(k+1)%a,(i+1)*a+k] for i in range(len(I)-1) for k in range(e)]); return V[ids].copy(),F,ao[ids],np.repeat(I/(r-1),a),np.tile(K/(n-1),len(I))
def skirtw(V,top,full,z=.06):
    f=1-sst(full,top,V[:,1]); f=f*.93; R=sst(-z,z,V[:,2]); return {'pelvis':1-f,'thR':f*R,'thL':f*(1-R)}
def skirt(m,lod,name,mat,hem=None,sm=2,edge=False):
    n,cl,st=dict(skK=(132,False,[(1,1),(3,3),(11,9)]),skB=(120,True,[(1,1),(3,3),(10,8)]))[name]; lod=max(lod,CL); V,F,ao,t,u=_grid(m,name,n,cl,lod,st,sm); nn=np.stack([V[:,0],0*t,V[:,2]],1); F=F if (np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]])*nn[F].mean(1)).sum()>0 else F[:,::-1]; col=np.repeat(ao[:,None],3,1)
    if hem is not None and lod<2: h=(t>.955)|((edge)&((u<.018)|(u>.982))); col[h]*=hem
    m.add(V,F,mat,col,skirtw(V,1.0,.70)); return True
def cape(m,lod):
    V,F,ao,t,u=_grid(m,'cape',96,False,lod,[(1,1),(3,3),(8,7)],3); r=np.round(t*47).astype(int); mz=np.array([V[r==i][:,2].mean() if (r==i).any() else 0 for i in range(48)]); V[:,2]-=mz[r]; V[:,0]-=.046*sst(.05,.15,t)*(1-sst(.50,.85,t)*.6); F=F if np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]])[:,0].sum()<0 else F[:,::-1]; col=np.repeat(ao[:,None],3,1)
    if lod<2: h=(t>.965)|(u<.016)|(u>.984); col[h]*=(2.2,1.3,.35)
    m.add(V,F,'cloth',col,{'chest':1-sst(.14,.40,t),'capeA':sst(.14,.40,t)*(1-sst(.40,.55,t)),'capeB':sst(.40,.55,t)*(1-sst(.66,.86,t)),'capeC':sst(.66,.86,t)}); return V,t,u
_sk=None
def hand(m,k,lod,mat,col):
    if lod>0 or CL: return False
    global _sk
    V,q,uv,t=BD.hand(k); E=edges(q); n=nrm(V,q); S=lap(V,E,12); d=((V-S)*n).sum(1); ao=np.clip(1+d/.0035*.30,.45,1.12)
    if _sk is None:
        d_=BD.f.__file__.rsplit('/',2)[0]+'/source_assets/makehuman/skins/'; _sk=np.asarray(Image.open(d_+sorted(x for x in os.listdir(d_) if x.endswith('.png'))[0]).convert('RGB').resize((1024,1024),Image.LANCZOS),float)/255
    c=np.repeat(ao[:,None],3,1)*np.asarray(col)
    if mat=='skin':
        x=np.zeros((len(V),3)); w=np.zeros(len(V)); px=np.clip(uv*1024,0,1023).astype(int); T=_sk[1023-px[...,1],px[...,0]]**2.2
        for i in range(4): np.add.at(x,q[:,i],T[:,i]); np.add.at(w,q[:,i],1)
        x/=w[:,None]; c=c*.74*np.clip(x/np.median(x,0),.45,1.7)
    else: V=V+n*.0016
    s=sst(-.035,.015,t); m.add(V,q,mat,c,{'ha'+k:s,'fa'+k:1-s}); return True
def surf(name,sm=5):
    V=load(name,sm)[0]
    def at(k,t,th): # ακτίνα υφάσματος γύρω από το χέρι
        s=1 if k=='R' else -1; d=AD(s); x=np.array([1.,0,0]); z=np.cross(d,x); z=z*np.sign(z@np.array([0,1,s])); T,l,r=polar(V,k); a=np.arctan2(r@x,r@z); da=np.abs((a-th+math.pi)%(2*math.pi)-math.pi); g=(np.abs(T-t)<.022)&(da<.30)&(l<.13); return float(np.percentile(l[g],80)) if g.sum()>3 else .080
    return at

def front(name,y): V=load(name,5)[0]; g=(np.abs(V[:,1]-y)<.012)&(np.abs(V[:,2])<.03); return float(V[g,0].max())
def sash(m):
    """ζωνάρι: τυλιγμένες λωρίδες, κόμπος και δύο άκρες"""
    V=load('topB',5)[0]; K=load('skK',2)[0]; th=np.linspace(0,2*math.pi,49); P=np.r_[V[(np.abs(V[:,1]-1.01)<.05)&(np.abs(V[:,2])<.21)],K[np.abs(K[:,1]-.985)<.03]]; an=np.arctan2(P[:,2]/1.3,P[:,0]); R=np.array([np.hypot(P[:,0],P[:,2])[np.abs((an-t+math.pi)%(2*math.pi)-math.pi)<.16].max() for t in th[:-1]]); R=np.convolve(np.r_[R[-3:],R,R[:3]],np.ones(7)/7,'valid')+.004
    c=np.array((1.3,.5,.3))
    for b,(y,tl,r,br) in enumerate(((1.028,.010,.013,.9),(1.006,-.012,.016,1.05),(.984,.007,.014,.8),(1.012,.022,.010,1.12))):
        pts=[]; 
        for t,q in zip(th,np.r_[R,R[:1]]): a=t; l=q+.003*(b==3)+.0015*math.sin(5*a+b*2); ang=math.atan2(math.sin(a)*1.3,math.cos(a)); pts.append((math.cos(ang)*l,y+tl*math.sin(a+b*.7)+.003*math.sin(a*3+b),math.sin(ang)*l))
        W_.tube(m,pts,[(.0075,r*(1+.12*math.sin(a*7+b*3))) for a in th],'cloth2',c*br,lambda T,V:{'pelvis':1-sst(.98,1.22,V[:,1]),'chest':sst(.98,1.22,V[:,1])},n=8,ref=(0,0,0) if 0 else (1,0,.001),cap=False,fold=lambda q,t:.10*np.sin(t*4+q*60))
    a=-.62; l=float(np.interp(a%(2*math.pi),th,np.r_[R,R[:1]])); ang=math.atan2(math.sin(a)*1.3,math.cos(a)); o=np.array([math.cos(ang)*(l+.010),1.006,math.sin(ang)*(l+.010)]); W_.lathe(m,[(.004,-.012),(.021,-.008),(.025,.002),(.017,.012),(.002,.016)],o,'cloth2',c,{'pelvis':1.},n=12,ax=(math.cos(ang),.1,math.sin(ang)),ref=(0,1,0),fold=lambda t,h:.10*np.sin(t*3+h*200))
    f=np.array([math.cos(ang),0,math.sin(ang)]); s=np.array([-f[2],0,f[0]])
    for q,L in((-.016,.30),(.020,.24)):
        n=9; k=14; V=[]; 
        for i in range(k):
            t=i/(k-1); w=.016+.020*t; ce=o+s*(q+q*1.4*t)+np.array([0,-.012-L*t,0]); out=.006+.105*t*L/.30
            for j in range(n): u=j/(n-1)*2-1; V.append(ce+s*u*w+f*(out+.007*math.sin(u*5+t*3+q*90)*(.4+t)))
        V=np.array(V); F=np.array([[i*n+j,i*n+j+1,(i+1)*n+j+1,(i+1)*n+j] for i in range(k-1) for j in range(n-1)]); F=F if np.dot(np.cross(V[1]-V[0],V[n]-V[0]),f)>0 else F[:,::-1]; col=np.tile(c,(len(V),1)); col[np.repeat(np.arange(k)>=k-2,n)]*=(1.6,1.6,.6); m.add(V,F,'cloth2',col,skirtw(V,1.0,.70))
def clasp(m,lod,GO):
    if lod>1: return
    V=load('cape',3)[0]
    for s in(-1,1):
        i=95 if s>0 else 0; p=V[i]*[1,1,1]; p[2]=abs(p[2])*s*.96; W_.lathe(m,[(.026,-.002),(.027,.004),(.022,.009),(.010,.012),(.001,.014)],p+[.006,.002,0],'gold',np.array(GO)*1.1,{'chest':1},n=[18,8][lod],ax=(.45,.85,s*.25),ref=(0,0,1))
