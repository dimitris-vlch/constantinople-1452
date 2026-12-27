"""python3 warriors.py : Βυζαντινοί και Οθωμανοί πολεμιστές -> web/models/war.bin/json
Άξονες όπως στο παιχνίδι: +x εμπρός, +y πάνω, +z δεξιά, μέτρα. Κάθε κορυφή: δύο οστά με βάρη."""
import numpy as np,json,os,math
OUT=os.path.dirname(os.path.abspath(__file__))+'/../web/models/'
B=dict(pelvis=0,chest=1,head=2,uaR=3,faR=4,haR=5,uaL=6,faL=7,haL=8,thR=9,shR=10,ftR=11,thL=12,shL=13,ftL=14,weap=15,shield=16,bow=17,arrow=18,capeA=19,capeB=20,capeC=21,skF=22,skB=23)
MAT=dict(skin=0,cloth=1,cloth2=2,leather=3,iron=4,gold=5,mail=6,wood=7,hair=8,shB=9,shS=10,plume=11,dark=12,fur=13,dye=14)
a35=math.radians(38); AD=lambda s:np.array([0,-math.cos(a35),s*math.sin(a35)])
J=dict(pelvis=[0,.96,0],chest=[0,1.10,0],neck=[0,1.50,0],head=[.01,1.56,0])
for s,k in((1,'R'),(-1,'L')):
    sh=np.array([0,1.44,s*.185]); el=sh+AD(s)*.285; wr=el+AD(s)*.255
    J.update({'ua'+k:sh.tolist(),'fa'+k:el.tolist(),'ha'+k:wr.tolist(),'th'+k:[0,.93,s*.095],'sh'+k:[0,.505,s*.10],'ft'+k:[0,.085,s*.10]})
sst=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1))
rng=np.random.default_rng(1453)
class Mesh:
    def __init__(s): s.P=[];s.N=[];s.C=[];s.M=[];s.B=[];s.W=[];s.I=[];s.n=0
    def add(s,V,F,mat,col,w,flat=False,ao=None):
        """w: dict οστό->βάρος (αριθμός ή πίνακας ανά κορυφή)"""
        V=np.asarray(V,float); T=[]
        for f in F: T+= [(f[0],f[i],f[i+1]) for i in range(1,len(f)-1)]
        T=np.array(T); W=np.zeros((len(V),24))
        for k,x in w.items(): W[:,B[k]]+=x
        col=np.broadcast_to(np.asarray(col,float),(len(V),3)).copy()
        if ao is not None: col*=np.asarray(ao)[:,None]
        if flat: q=T.ravel(); V,W,col=V[q],W[q],col[q]; T=np.arange(len(q)).reshape(-1,3)
        n=np.zeros_like(V); fn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]])
        for i in range(3): np.add.at(n,T[:,i],fn)
        n/=np.linalg.norm(n,axis=1)[:,None]+1e-12
        o=np.argsort(-W,1)[:,:2]; ww=np.take_along_axis(W,o,1); ww/=ww.sum(1)[:,None]
        s.P.append(V);s.N.append(n);s.C.append(col);s.M.append(np.full(len(V),MAT[mat]));s.B.append(o);s.W.append(ww);s.I.append(T+s.n);s.n+=len(V)
    def tris(s): return sum(len(i) for i in s.I)
def norm(v): v=np.asarray(v,float); return v/(np.linalg.norm(v)+1e-12)
def orient(V,F,c=None):
    """στρέφει τις έδρες προς τα έξω (κυρτά κομμάτια)"""
    V=np.asarray(V); c=V.mean(0) if c is None else c; o=[]
    for f in F: p=V[list(f)]; n=np.cross(p[1]-p[0],p[2]-p[0]); o.append(f if np.dot(n,p.mean(0)-c)>=0 else f[::-1])
    return o
def rings(R,n,cap0=True,cap1=True,closed=True):
    m=len(R); V=np.concatenate(R); F=[]; e=n if closed else n-1
    for i in range(m-1):
        for k in range(e): a,b=i*n+k,i*n+(k+1)%n; F.append((a,a+n,b+n,b))
    if cap0 and closed: F.append(tuple(range(n)))
    if cap1 and closed: F.append(tuple(range((m-1)*n,m*n))[::-1])
    return V,F
def fixwind(V,F,axisfn):
    p=np.array([V[list(f)].mean(0) for f in F]); return [f if np.dot(np.cross(V[f[1]]-V[f[0]],V[f[2]]-V[f[0]]),p[i]-axisfn(p[i]))>=0 else f[::-1] for i,f in enumerate(F)]
def tube(m,pts,rad,mat,col,wf,n=14,ref=(1,0,0),cap=True,fold=None,ao=None):
    """pts Nx3, rad N ή Nx2 (κατά ref, κάθετα). wf(t σε 0..1, V)->dict"""
    P=np.asarray(pts,float); r=np.asarray(rad,float); r=np.stack([r,r],1) if r.ndim==1 else r; R=[]; T=[]
    for i,p in enumerate(P):
        d=norm(P[min(i+1,len(P)-1)]-P[max(i-1,0)]); a=norm(np.asarray(ref)-d*np.dot(ref,d)); b=np.cross(d,a); th=np.arange(n)/n*2*math.pi; k=1+(fold(i/(len(P)-1),th) if fold else 0)
        R.append(p+(np.cos(th)*r[i,0]*k)[:,None]*a+(np.sin(th)*r[i,1]*k)[:,None]*b); T+=[i/(len(P)-1)]*n
    V,F=rings(R,n,cap,cap); F=fixwind(V,F,lambda q:P[np.argmin(((P-q)**2).sum(1))]) if not cap else orient2(V,F,P)
    T=np.array(T); m.add(V,F,mat,col,wf(T,V),ao=None if ao is None else ao(T,V))
def orient2(V,F,P):
    o=[]
    for f in F:
        q=V[list(f)]; c=q.mean(0); nn=np.cross(q[1]-q[0],q[2]-q[0]); k=np.argmin(((P-c)**2).sum(1)); ref=c-P[k] if len(f)==4 else (P[0]-P[1] if k==0 else P[-1]-P[-2]); o.append(f if np.dot(nn,ref)>=0 else f[::-1])
    return o
def lathe(m,prof,c,mat,col,w,n=24,ax=(0,1,0),ref=(1,0,0),sq=(1,1),fold=None,cap=True):
    ax=norm(ax); a=norm(np.asarray(ref)-ax*np.dot(ref,ax)); b=np.cross(ax,a); th=np.arange(n)/n*2*math.pi; c=np.asarray(c,float); R=[]
    for r,h in prof: k=1+(fold(th,h) if fold else 0); R.append(c+ax*h+(np.cos(th)*max(r,1e-4)*sq[0]*k)[:,None]*a+(np.sin(th)*max(r,1e-4)*sq[1]*k)[:,None]*b)
    V,F=rings(R,n,cap,cap); hs=[h for _,h in prof]; up=1 if hs[-1]>hs[0] else -1
    F=[f if len(f)>4 else f for f in F]; o=[]
    for f in F:
        q=V[list(f)]; nn=np.cross(q[1]-q[0],q[2]-q[0]); cc=q.mean(0)-c; rd=cc-ax*np.dot(cc,ax); ref_=rd if len(f)==4 and np.linalg.norm(rd)>1e-3 else (ax*up if f[0]>=n else -ax*up); o.append(f if np.dot(nn,ref_)>=0 else f[::-1])
    m.add(V,o,mat,col,w(V) if callable(w) else w)
def plate(m,c,nrm,up,w,h,t,mat,col,wd,lod=0,curve=.0,tipd=0.):
    """έλασμα με στρογγυλεμένη κάτω άκρη"""
    nrm=norm(nrm); up=norm(np.asarray(up)-nrm*np.dot(up,nrm)); s=np.cross(up,nrm); c=np.asarray(c,float)
    out=[(-.5,.5),(.5,.5),(.5,-.28),(.27,-.5),(-.27,-.5),(-.5,-.28)] if lod==0 else [(-.5,.5),(.5,.5),(.5,-.5),(-.5,-.5)]
    f=np.array([c+s*x*w+up*y*h+nrm*(t+tipd*(-y)-curve*abs(x)*2) for x,y in out]); k=np.array([c+s*x*w*1.12+up*y*h*1.08+nrm*(tipd*(-y)-curve*abs(x)*2) for x,y in out]); n=len(out)
    V=np.r_[f,k,[c+nrm*(t+curve*.6)]]; F=[(2*n,i,(i+1)%n) for i in range(n)]+[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)]
    m.add(V,orient(V,F,c-nrm*.05),mat,col,wd,flat=lod>0,ao=np.r_[np.ones(n),np.full(n,.35),[1.06]])
def boxm(m,c,s,mat,col,w,X=(1,0,0),Y=(0,1,0),bev=.15):
    X=norm(X);Y=norm(np.asarray(Y)-X*np.dot(X,Y));Z=np.cross(X,Y); h=np.asarray(s,float)/2; V=[];b=min(h)*bev*2
    for sx in(-1,1):
        for sy in(-1,1):
            for sz in(-1,1):
                for q in range(3): e=h.copy(); e[[i for i in range(3) if i!=q]]-=b; V.append(np.asarray(c)+X*sx*e[0]+Y*sy*e[1]+Z*sz*e[2])
    V=np.array(V); hull(m,V,mat,col,w)
def hull(m,V,mat,col,w):
    # κυρτό περίβλημα με δοκιμή επιπέδων (λίγες κορυφές)
    n=len(V); F=[]; seen=set(); c=V.mean(0)
    for i in range(n):
        for j in range(i+1,n):
            for k in range(j+1,n):
                nn=np.cross(V[j]-V[i],V[k]-V[i]); l=np.linalg.norm(nn)
                if l<1e-9: continue
                nn/=l; d=(V-V[i])@nn
                if (d<1e-6).all() or (d>-1e-6).all():
                    if (d>-1e-6).all() and not (d<1e-6).all(): nn=-nn
                    on=np.where(np.abs(d)<1e-6)[0]; key=tuple(on)
                    if key in seen: continue
                    seen.add(key); q=V[on]; o=q.mean(0); a=norm(q[0]-o); b=np.cross(nn,a); F.append(tuple(on[np.argsort(np.arctan2((q-o)@b,(q-o)@a))]))
    m.add(V,F,mat,col,w,flat=True)
# ---------- σώμα
def armW(k,el=.5,cb=.07,top=True):
    def f(P):
        s=1 if k=='R' else -1; sh=np.array(J['ua'+k]); t=((P-sh)@AD(s)); e=sst(.285-cb*.7,.285+cb*.7,t); c=1-sst(-.06,.05,t); return {'chest':c*.75,'ua'+k:(1-c*.75)*(1-e),'fa'+k:e}
    return f
def torsoW(V): e=sst(.98,1.22,V[:,1]); return {'pelvis':1-e,'chest':e}
def legW(k):
    def f(V): y=V[:,1]; kn=sst(.45,.56,y); hp=sst(.86,1.0,y); an=1-sst(.06,.12,y); return {'pelvis':hp,'th'+k:kn*(1-hp),'sh'+k:(1-kn)*(1-an),'ft'+k:an}
    return f
def skirtW(V,top,bot,follow=.85):
    t=sst(top,bot,V[:,1])if top<bot else 1-sst(bot,top,V[:,1]); z=V[:,2]; x=V[:,0]; R=sst(-.05,.05,z); f=t*follow; fr=sst(.05,.16,x)*.0; return {'pelvis':1-f,'thR':f*R,'thL':f*(1-R)}
TOR=np.array([[.90,.112,.150],[.98,.115,.152],[1.06,.108,.140],[1.14,.112,.145],[1.24,.125,.165],[1.33,.130,.180],[1.40,.120,.186],[1.45,.098,.160],[1.49,.066,.080],[1.53,.058,.060]])
def tor(y,g=0): return np.interp(y,TOR[:,0],TOR[:,1])+g,np.interp(y,TOR[:,0],TOR[:,2])+g
def torso(m,mat,col,n,g=0,y0=.90,y1=1.53,rows=12): 
    ys=np.linspace(y0,y1,rows); tube(m,[(0,y,0) for y in ys],[tor(y,g) for y in ys],mat,col,lambda T,V:torsoW(V),n=n)
def lamellar(m,y0,y1,rows,cnt,g,w,h,mat,cols,lod,arm=True,back=0):
    for r in range(rows):
        y=y1-(y1-y0)*r/(rows-1); a,b=tor(y,g+.0035*(r%2)); per=np.arange(cnt)/cnt*2*math.pi+(r%2)*math.pi/cnt
        for th in per:
            c,s=math.cos(th),math.sin(th)
            if arm and y>1.31 and abs(s)>.72+.25*(1.42-y)/.11: continue
            q_=back*float(sst(-.1,-.6,c)); p=np.array([c*(a-q_),y,s*(b-q_*.4)]); nn=norm([c/a,.0,s/b]); V=p[None]; k=cols[int(rng.integers(len(cols)))]; e=float(sst(.98,1.22,y)); plate(m,p,nn,(0,1,0),w,h,.0045,mat,np.array(k)*rng.uniform(.86,1.1),{'pelvis':1-e,'chest':e},lod,tipd=.010)
def limb(k,part):
    s=1 if k=='R' else -1
    if part=='arm': a=np.array(J['ua'+k]); return a,AD(s)
    return np.array(J['th'+k]),np.array([0,-1,0])
def sleeve(m,k,mat,col,r,n,t0=-.03,t1=.50,rows=11,fold=.0):
    a,d=limb(k,'arm'); t=np.r_[[-.082,-.074,-.052],np.linspace(-.015,t1,rows)]; W=armW(k); tube(m,[a+d*x for x in t],[np.interp(x,[0,.12,.285,.42,.52],r)*float(np.sqrt(max(.02,1-max(0,-x/.084)**2))) for x in t],mat,col,lambda T,V:W(V),n=n,fold=(lambda q,th:fold*np.sin(q*34+np.cos(th)*2)) if fold else None)
def armplates(m,k,t0,t1,rows,cnt,r,w,h,mat,col,lod,only=None):
    a,d=limb(k,'arm'); s=1 if k=='R' else -1; x=np.array([1.,0,0]); z=np.cross(d,x); z=z*np.sign(z@np.array([0,1,s])) # έξω πλευρά
    W=armW(k)
    for i in range(rows):
        t=t0+(t1-t0)*i/max(rows-1,1)
        for j in range(cnt):
            th=(j+(i%2)*.5)/cnt*2*math.pi if only is None else -only+2*only*(j+.25+(i%2)*.5)/cnt; n=z*math.cos(th)+x*math.sin(th); rr=min(DR().surf('topA')(k,t,th),.082)+.009+.002*(i%2); p=a+d*t+n*rr; ww={q:float(v[0]) for q,v in W(p[None]).items()}; plate(m,p,n,-d,w,h,.0045,mat,np.array(col)*rng.uniform(.88,1.1),ww,lod,tipd=.008)
def fist(m,k,mat,col,lod):
    s=1 if k=='R' else -1; d=AD(s); c=np.array(J['ha'+k])+d*.075; W={'ha'+k:1.}
    up=norm(np.cross(d,[1,0,0]))*s
    tube(m,[np.array(J['ha'+k])-d*.02,np.array(J['ha'+k])+d*.03,c],[(.027,.034),(.031,.037),(.036,.033)],mat,col,lambda T,V:W,n=[10,7,5][lod])
    if lod<2:
        for i in range(4):   # δάχτυλα γύρω από τη λαβή (λαβή = +x)
            x=-.036+i*.024; o=c+np.array([x,0,0]); th=np.linspace(-.5,3.9,5 if lod==0 else 4); pts=[o+d*.030*math.cos(q)+up*.030*math.sin(q) for q in th]; tube(m,pts,[.0125]*len(pts),mat,np.array(col)*(.92+.04*i),lambda T,V:W,n=6 if lod==0 else 4,ref=(1,0,0))
        tube(m,[c+np.array([.03,0,0])-up*.01,c+np.array([.052,0,0])+d*.012+up*.022,c+np.array([.046,0,0])+d*.034+up*.030],[.014,.013,.010],mat,col,lambda T,V:W,n=6,ref=(0,1,0))
def boots(m,k,mat,col,lod,h=.30,r=1.):
    s=1 if k=='R' else -1; z=s*.10; n=[14,9,6][lod]; W=legW(k)
    tube(m,[(0,y,z) for y in np.linspace(h,.09,5)],[(np.interp(y,[.09,.18,.32,.46],[.044,.050,.062,.064])*r,np.interp(y,[.09,.18,.32,.46],[.040,.046,.058,.060])*r) for y in np.linspace(h,.09,5)],mat,col,lambda T,V:W(V),n=n)
    xs=np.array([-.085,-.068,-.01,.055,.125,.175,.200]); hh=np.array([.032,.056,.062,.054,.042,.034,.014]); ww=np.array([.022,.036,.040,.043,.044,.034,.014])*1.18
    tube(m,[(x,q+.002,z+s*.006*i/6) for i,(x,q) in enumerate(zip(xs,hh))],np.stack([hh,ww],1),mat,np.array(col)*.9,lambda T,V:{'ft'+k:1.},n=n,ref=(0,1,0))
def legs(m,k,mat,col,r,lod,y0=.10,y1=.96):
    s=1 if k=='R' else -1; ys=np.linspace(y1,y0,[14,8,5][lod] if y1>.9 else 6); W=legW(k); tube(m,[(0,y,s*(.095 if y>.5 else .10)) for y in ys],[(np.interp(y,[.1,.3,.5,.7,.96],r),np.interp(y,[.1,.3,.5,.7,.96],np.array(r)*.96)) for y in ys],mat,col,lambda T,V:W(V),n=[14,9,6][lod],fold=lambda q,th:.03*np.sin(q*26+3*np.sin(th)))
def greaves(m,k,mat,col,lod):
    s=1 if k=='R' else -1; z=s*.10; W=legW(k); ang=np.linspace(-1.75,1.75,7 if lod==0 else 4)
    for i,t in enumerate(ang):
        R=[]; ys=np.linspace(.455,.12,6 if lod==0 else 3); n=np.array([math.cos(t),0,math.sin(t)]); q=np.array([-math.sin(t),0,math.cos(t)]); w=.030 if lod==0 else .05
        for y in ys: r=np.interp(y,[.1,.18,.32,.46],[.052,.056,.071,.070]); p=np.array([0,y,z])+n*r; R.append(np.array([p-q*w/2-n*.004,p-q*w*.3+n*.006,p+q*w*.3+n*.006,p+q*w/2-n*.004]))
        V=np.concatenate(R); F=[(a*4+b,a*4+b+1,a*4+b+5,a*4+b+4) for a in range(len(ys)-1) for b in range(3)]; F=[f if np.dot(np.cross(V[f[1]]-V[f[0]],V[f[2]]-V[f[0]]),n)>0 else f[::-1] for f in F]; m.add(V,F,mat,np.array(col)*(.9+.05*(i%3)),W(V),ao=np.tile([.45,1,1,.45],len(ys)))
    lathe(m,[(.012,.040),(.040,.030),(.056,.004),(.058,-.012)],(.018,.505,z),mat,col,{'sh'+k:.5,'th'+k:.5},n=[14,8,5][lod],ax=(1,0,0),ref=(0,1,0))
def head(m,lod,skin,beard=None,must=None):
    if lod==0: return # από κοντά μπαίνουν τα πρόσωπα του faces.py
    n=[28,14,8][lod]; r=[20,11,7][lod]; V=[]; c=np.array([.012,1.655,0]); F=[]
    for i in range(r+1):
        ph=math.pi*i/r
        for k in range(n):
            th=2*math.pi*k/n; d=np.array([math.sin(ph)*math.cos(th),math.cos(ph),math.sin(ph)*math.sin(th)]); x,y,z=d; p=np.array([x*.098,y*.122,z*.076])
            f=max(x,0); g=lambda cy,cz,sy,sz:math.exp(-((y-cy)/sy)**2-((abs(z)-cz)/sz)**2)*f
            p[0]+=.030*g(-.16,0,.20,.13)+.010*g(.05,0,.2,.12)-.014*g(.06,.36,.12,.16)+.007*g(.24,.28,.08,.3)+.006*g(-.12,.5,.15,.2)+.012*g(-.80,0,.16,.3)+.007*g(-.47,0,.07,.24)-.004*g(-.53,0,.03,.3)
            if y<-.3: p[2]*=1-.22*min(1,(-y-.3)/.6); p[0]*=1-.06*(-y-.3)
            if x<0: p[0]*=1.02
            V.append(c+p)
    V=np.array(V)
    for i in range(r):
        for k in range(n): a,b=i*n+k,i*n+(k+1)%n; F.append((a,b,b+n,a+n))
    F=orient(V,F,c); col=np.tile(skin,(len(V),1)); q=(V-c); lip=np.exp(-((q[:,1]+.058)/.007)**2-(q[:,2]/.024)**2)*(q[:,0]>.06); col*=1-.35*lip[:,None]*np.array([.2,1,1]); ey=np.exp(-((q[:,1]-.008)/.012)**2-((np.abs(q[:,2])-.029)/.018)**2)*(q[:,0]>.05); col*=1-.45*ey[:,None]
    m.add(V,F,'skin',col,{'head':1})
    tube(m,[(0,y,0) for y in(1.44,1.50,1.56,1.60)],[(.060,.062),(.054,.056),(.054,.055),(.056,.056)],'skin',np.array(skin)*.8,lambda T,V:{'chest':1-sst(1.47,1.58,V[:,1]),'head':sst(1.47,1.58,V[:,1])},n=[14,8,6][lod])
    if lod<2:
        for s in(-1,1):
            lathe(m,[(.0112,-.004),(.0106,.004),(.0072,.0086),(.0001,.0104)],(.0885,1.662,s*.0300),'dark',(.30,.26,.22),{'head':1},n=10,ax=(1,0,.12*s),ref=(0,1,0)); lathe(m,[(.0066,.0066),(.0056,.0102),(.0001,.0112)],(.0885,1.662,s*.0300),'dark',(.014,.008,.005),{'head':1},n=8,ax=(1,0,.12*s),ref=(0,1,0))
            tube(m,[(.094,1.6735,s*.014),(.1005,1.6755,s*.030),(.089,1.6715,s*.046)],[.0035,.0052,.0035],'skin',np.array(skin)*.62,lambda T,V:{'head':1},n=6); tube(m,[(.094,1.6510,s*.016),(.0975,1.6485,s*.030),(.090,1.6520,s*.044)],[.003,.0040,.003],'skin',np.array(skin)*.72,lambda T,V:{'head':1},n=6)
            tube(m,[(.093,1.683,s*.012),(.099,1.688,s*.030),(.086,1.683,s*.050)],[.0055,.0068,.003],'hair',(.03,.02,.014),lambda T,V:{'head':1},n=5)
    if must and lod<2:
        for s in(-1,1): tube(m,[(.118,1.612,s*.003),(.113,1.606,s*.024),(.100,1.592,s*.042),(.093,1.572,s*.047)],[.0085,.0085,.006,.002],'hair',must,lambda T,V:{'head':1},n=6)
    if beard and lod<2:
        for i in range(90 if lod==0 else 24):
            t=rng.uniform(-1.15,1.15); y=1.585+.045*abs(t)**1.5-rng.uniform(0,.035); r=.098-.018*abs(t); p=np.array([.010+math.cos(t)*r,y,math.sin(t)*r*.70]); l=rng.uniform(.035,.075)*(1.2-.4*abs(t)); tube(m,[p,p+np.array([.012*math.cos(t),-l*.5,.004*math.sin(t)]),p+np.array([.0,-l,0])],[.010,.007,.001],'hair',np.array(beard)*rng.uniform(.6,1.5),lambda T,V:{'head':1},n=4,cap=False)
def aventail(m,lod,col,faceopen=.55,y0=1.702,low=1.40,cover=False):
    """αλυσιδωτό από το κράνος ως τους ώμους· άνοιγμα στα μάτια ή σε όλο το πρόσωπο"""
    n=[40,20,10][lod]; ys=np.linspace(y0,low,[12,7,4][lod]); R=[]; op=faceopen
    th=np.linspace(op,2*math.pi-op,n)
    for y in ys:
        rx=np.interp(y,[1.36,1.42,1.48,1.54,1.60,1.67],[.150,.142,.108,.100,.108,.110]); rz=np.interp(y,[1.36,1.42,1.48,1.54,1.60,1.67],[.185,.172,.112,.092,.094,.090]); w=1+.018*np.sin(th*11+y*20)*(1.6-y)*3
        R.append(np.stack([.008+np.cos(th)*rx*w,np.full(n,y)-(.03*np.cos(th*2)*(y<1.45)),np.sin(th)*rz*w],1))
    V,F=rings(R,n,False,False,False); F=fixwind(V,F,lambda q:np.array([0,q[1],0])); e=sst(1.45,1.58,V[:,1]); m.add(V,F,'mail',col,{'head':e,'chest':1-e})
    if lod<2: # δερμάτινο σιρίτι στο άνοιγμα
        for sd in(0,-1): pts=[q[sd]*[1,1,1]+[.0008,0,0] for q in R if q[sd][1]>1.452]; tube(m,pts,[.0042]*len(pts),'leather',(.10,.045,.022),lambda T,V:{'head':sst(1.45,1.58,V[:,1]),'chest':1-sst(1.45,1.58,V[:,1])},n=[7,4][lod],ref=(0,0,1))
    if cover: # μάσκα κάτω από τα μάτια
        ys=np.linspace(1.640,low,[10,6,4][lod]); th=np.linspace(-op-.05,op+.05,[14,8,5][lod]); R=[]
        for y in ys: rx=np.interp(y,[1.36,1.42,1.48,1.54,1.60,1.64],[.150,.142,.112,.112,.124,.126]); rz=np.interp(y,[1.36,1.42,1.48,1.54,1.60,1.64],[.185,.172,.112,.094,.092,.088]); R.append(np.stack([.008+np.cos(th)*rx,np.full(len(th),y),np.sin(th)*rz],1))
        V,F=rings(R,len(th),False,False,False); F=fixwind(V,F,lambda q:np.array([0,q[1],0])); e=sst(1.45,1.58,V[:,1]); m.add(V,F,'mail',col,{'head':e,'chest':1-e})
def skirt(m,mat,col,lod,y0,y1,r0,r1,folds=9,amp=.07,slit=0,follow=.85,rows=9):
    n=[54,26,12][lod]; ys=np.linspace(y0,y1,[rows,5,3][lod]); th=np.linspace(slit,2*math.pi-slit,n,endpoint=slit>0); R=[]
    for i,y in enumerate(ys): t=i/(len(ys)-1); k=1+amp*t*np.sin(th*folds+math.sin(3*t))+amp*.4*t*np.sin(th*folds*2.3+1); R.append(np.stack([np.cos(th)*(r0[0]*(1-t)+r1[0]*t)*k,np.full(n,y)+.012*t*np.sin(th*5),np.sin(th)*(r0[1]*(1-t)+r1[1]*t)*k],1))
    V,F=rings(R,n,False,False,slit==0); F=fixwind(V,F,lambda q:np.array([0,q[1],0])); t=(y0-V[:,1])/(y0-y1); a=np.tile(np.sin(th*folds),len(ys)); m.add(V,F,mat,col,skirtW(V,y0-.02,y1+.02,follow),ao=1+.22*a*np.clip(t,0,1))
def pteruges(m,lod,y,l,cnt,g,col,stud,follow=.7):
    for i in range(cnt):
        th=i/cnt*2*math.pi; a,b=.128+g,.166+g; c,s=math.cos(th),math.sin(th); n=norm([c/a,0,s/b]); q=np.array([-n[2],0,n[0]]); w=2*math.pi*.15/cnt*.86; R=[]; L=[4,3,2][lod]
        for k in range(L): t=k/(L-1); p=np.array([c*(a+.045*t),y-l*t,s*(b+.045*t)]); R+=[p-q*w/2,p+n*.004,p+q*w/2]
        V=np.array(R); F=[(k*3+j,k*3+j+1,k*3+j+4,k*3+j+3) for k in range(L-1) for j in range(2)]; F=[f if np.dot(np.cross(V[f[1]]-V[f[0]],V[f[2]]-V[f[0]]),n)>0 else f[::-1] for f in F]; m.add(V,F,'leather',np.array(col)*rng.uniform(.85,1.15),skirtW(V,y-.01,y-l,follow),ao=np.tile([.6,1,.6],L))
        if lod==0: p=np.array([c*(a+.045),y-l*.93,s*(b+.045)]); e=skirtW(p[None],y-.01,y-l,follow); lathe(m,[(.011,0),(.009,.006),(.001,.009)],p,'gold',stud,{k:float(np.ravel(v)[0]) for k,v in e.items()},n=6,ax=n,ref=(0,1,0))
def belt(m,lod,y,col,buck,w=.035):
    a,b=tor(y,.026); lathe(m,[(1,-w/2),(1.03,-w/4),(1.03,w/4),(1,w/2)],(0,y,0),'leather',col,torsoW(np.array([[0,y,0]])),n=[36,18,10][lod],sq=(a,b),cap=False)
    if lod==0: boxm(m,(a+.004,y,0),(.012,.044,.052),'gold',buck,{k:float(v[0]) for k,v in torsoW(np.array([[0,y,0]])).items()})
def helmet(m,lod,mat,col,band,kind):
    n=[36,18,10][lod]; W={'head':1}; c=(.006,1.690,0)
    P=dict(byz=[(.1105,-.012),(.1120,.010),(.1085,.045),(.096,.082),(.072,.112),(.040,.134),(.017,.146),(.010,.170)],sel=[(.1100,-.010),(.1110,.012),(.105,.050),(.088,.095),(.060,.140),(.032,.180),(.013,.212),(.006,.262)])[kind]
    rib=(lambda th,h:.022*np.abs(np.cos(th*(6 if kind=='byz' else 8)))**(6)*(h>.012)) if lod==0 else None
    if lod==0: n=72
    lathe(m,P+[(.0001,P[-1][1]+.004)],c,mat,col,W,n=n,sq=(1.06,.90),fold=rib)
    lathe(m,[(.1125,-.016),(.1165,-.012),(.1170,.012),(.1125,.017)],c,'gold',band,W,n=[40,18,10][lod],sq=(1.06,.90),cap=False)
    if lod<2: # επιρρίνιο: ενιαίο καμπύλο έλασμα με νεύρο
        k=[12,4][lod]; q=[7,3][lod]; R=[]
        for i in range(k+1):
            t=i/k; y=1.716-.090*t; x=np.interp(y,[1.620,1.640,1.665,1.690,1.716],[.1425,.1420,.1375,.1310,.1255]); w=np.interp(t,[0,.25,.5,.8,1],[.016,.0105,.0080,.0098,.0060]); a=np.linspace(-1,1,q); R.append(np.stack([x+.0052*(1-a**2)-.0012+.0010*np.exp(-(a/.22)**2),np.full(q,y),a*w],1))
        V=np.concatenate(R); F=[(a*q+b,a*q+b+1,a*q+b+q+1,a*q+b+q) for a in range(k) for b in range(q-1)]; F=[f if np.cross(V[f[1]]-V[f[0]],V[f[2]]-V[f[0]])[0]>0 else f[::-1] for f in F]; Bk=V.copy(); Bk[:,0]-=.0022; m.add(V,F,mat,np.array(col)*.95,W); m.add(Bk,[f[::-1] for f in F],mat,np.array(col)*.5,W)
        if lod==0:
            for y in(1.704,1.684): lathe(m,[(.0036,0),(.0030,.0022),(.0004,.0034)],(np.interp(y,[1.665,1.690,1.716],[.1375,.1310,.1255])+.0045,y,0),'gold',band,W,n=8,ax=(1,0,0),ref=(0,1,0))
    if kind=='byz' and lod==0:
        for i in range(24): th=i/24*2*math.pi; p=np.array([.006+math.cos(th)*.124,1.690,math.sin(th)*.1055]); lathe(m,[(.005,0),(.004,.003),(.0005,.0045)],p,'gold',np.array(band)*1.1,W,n=6,ax=(math.cos(th),0,math.sin(th)),ref=(0,1,0))
def plume(m,lod,col,cnt,l=.34):
    for i in range([cnt,cnt//4,8][lod]):
        a=rng.uniform(-.55,.55); r=rng.uniform(.7,1.); s=rng.uniform(.004,.007)*[1,1.8,3][lod]; p0=np.array([.006,1.852,0]); z=math.sin(a)*.05; k=[p0,p0+np.array([-.015,.085*r,z*.4]),p0+np.array([-.085,.115*r,z]),p0+np.array([-.165,.045*r,z*1.5]),p0+np.array([-.20,-l*.55*r,z*1.9]),p0+np.array([-.185-.03*r,-l*r,z*2.0])]; tube(m,k,[s*.8,s*1.3,s*1.5,s*1.5,s*1.2,s*.2],'plume',np.ones(3)*rng.uniform(.6,1.1),lambda T,V:{'head':1-.0*T},n=4,ref=(0,0,1),cap=False)
# ---------- όπλα (τοπικός χώρος: λαβή στο 0, λεπίδα +y, κόψη +x)
def blade(m,pts,wid,th,mat,col,lod,W):
    R=[]; 
    for i,(p,w,t) in enumerate(zip(pts,wid,th)): p=np.array(p,float); R.append(np.array([p+[w/2,0,0],p+[0,0,t],p-[w/2,0,0],p-[0,0,t]]))
    V,F=rings(R,4); F=orient2(V,F,np.array(pts,float)); m.add(V,F,mat,col,W,flat=True)
def sword(m,lod,gold=(.72,.52,.20)):
    W={'weap':1}; blade(m,[(0,.06,0),(0,.62,0),(0,.80,0),(0,.90,0)],[.050,.043,.034,.002],[.0042,.0036,.003,.0005],'iron',(.72,.74,.77),lod,W); boxm(m,(0,.055,0),(.17,.020,.026),'gold',gold,W); tube(m,[(0,-.055,0),(0,0,0),(0,.05,0)],[.013,.0155,.013],'leather',(.10,.035,.02),lambda T,V:W,n=[10,7,4][lod]); lathe(m,[(.004,-.022),(.022,-.014),(.025,0),(.020,.013),(.010,.02)],(0,-.070,0),'gold',gold,W,n=[14,8,5][lod])
def kilij(m,lod):
    W={'weap':1}; P=[];w=[];t=[]
    for q in np.linspace(0,1,[14,7,4][lod]): P.append((-.17*q**2.0,.05+.80*q,0)); w.append(np.interp(q,[0,.62,.70,.94,1],[.036,.034,.046,.030,.003])); t.append(np.interp(q,[0,1],[.0042,.0018]))
    blade(m,P,w,t,'iron',(.66,.68,.70),lod,W); boxm(m,(0,.045,0),(.13,.016,.024),'gold',(.55,.40,.18),W); tube(m,[(.004,-.06,0),(0,-.01,0),(0,.045,0)],[(.016,.012),(.015,.012),(.014,.012)],'leather',(.05,.03,.025),lambda T,V:W,n=[9,6,4][lod]); lathe(m,[(.012,-.02),(.018,0),(.014,.018)],(.016,-.070,0),'gold',(.5,.38,.18),W,n=[10,6,4][lod],ax=(.4,-1,0))
def spear(m,lod): 
    W={'weap':1}; tube(m,[(0,-.95,0),(0,.2,0),(0,1.10,0)],[.013,.0145,.012],'wood',(.20,.12,.06),lambda T,V:W,n=[8,6,4][lod]); blade(m,[(0,1.08,0),(0,1.16,0),(0,1.24,0),(0,1.40,0)],[.018,.030,.046,.002],[.009,.007,.005,.0005],'iron',(.6,.62,.64),lod,W)
def axe(m,lod):
    W={'weap':1}; tube(m,[(0,-.30,0),(0,.2,0),(0,.62,0)],[.014,.016,.014],'wood',(.16,.09,.045),lambda T,V:W,n=[8,6,4][lod]); V=np.array([(.02,.50,.010),(.02,.60,.010),(.02,.50,-.010),(.02,.60,-.010),(.15,.43,0),(.165,.55,0),(.15,.67,0)]); hull(m,V,'iron',(.55,.56,.58),W); boxm(m,(-.03,.55,0),(.06,.05,.03),'iron',(.4,.4,.42),W)
def shieldB(m,lod):
    """αμυγδαλόσχημη ασπίδα· x εμπρός"""
    n=[28,16,10][lod]; R=[]; W={'shield':1}; K=[6,4,2][lod]
    def pt(th,r): 
        z=math.sin(th)*.29*r; y=math.cos(th); y=y*.36*r if y>0 else y*.66*r; z*=1 if y>0 else (1-(abs(y)/.66)**2.2*.45); return np.array([.075-.95*z*z-.10*y*y-.0*r,y+.06,z])
    for k in range(K+1): R.append(np.array([pt(2*math.pi*i/n,max(k/K,.02)) for i in range(n)]))
    V,F=rings(R,n,False,False); F=[f if np.cross(V[f[1]]-V[f[0]],V[f[2]]-V[f[0]])[0]>0 else f[::-1] for f in F]; m.add(V,F,'shB',(1,1,1),W); m.add(V-[.014,0,0],[f[::-1] for f in F],'wood',(.22,.14,.08),W)
    P=[pt(2*math.pi*i/n,1.0)-[.006,0,0] for i in range(n+1)]; tube(m,P,[.0115]*(n+1),'gold',(.50,.36,.15),lambda T,V:W,n=[7,5,3][lod],ref=(1,0,0),cap=False)
    lathe(m,[(.062,-.004),(.060,.012),(.045,.034),(.020,.047),(.001,.050)],(.072,.06,0),'iron',(.62,.60,.55),W,n=[20,10,6][lod],ax=(1,0,0),ref=(0,1,0))
def shieldS(m,lod):
    W={'shield':1}; n=[32,16,10][lod]; r=.29; prof=[(r*q,.075*(1-q**2)) for q in np.linspace(1,.03,[8,5,3][lod])]; 
    lathe(m,prof,(0,0,0),'shS',(1,1,1),W,n=n,ax=(1,0,0),ref=(0,1,0),cap=False); lathe(m,[(r,-.004),(.02,.02)],(-.008,0,0),'wood',(.20,.13,.08),W,n=n,ax=(-1,0,0),ref=(0,1,0),cap=False)
    P=[(0,math.cos(a)*r,math.sin(a)*r) for a in np.linspace(0,2*math.pi,n+1)]; tube(m,P,[.010]*(n+1),'iron',(.36,.34,.32),lambda T,V:W,n=[7,5,3][lod],ref=(1,0,0),cap=False); lathe(m,[(.055,0),(.050,.018),(.028,.036),(.006,.050),(.001,.075)],(.070,0,0),'iron',(.6,.58,.54),W,n=[18,10,6][lod],ax=(1,0,0),ref=(0,1,0))
def bow(m,lod):
    """τόξο: λαβή στο 0, χορδή προς -x, y πάνω· η μέση της χορδής ακολουθεί το οστό arrow"""
    W={'bow':1}; P=[(-.13,-.60,0),(-.03,-.56,0),(-.035,-.46,0),(.045,-.28,0),(.045,-.10,0),(0,0,0),(.045,.10,0),(.045,.28,0),(-.035,.46,0),(-.03,.56,0),(-.13,.60,0)]; q=[]
    for i in range(len(P)-1):
        for k in range([4,2,1][lod]): q.append(np.array(P[i])*(1-k/[4,2,1][lod])+np.array(P[i+1])*k/[4,2,1][lod])
    q.append(np.array(P[-1])); q=np.array(q)
    for _ in range([3,1,0][lod]): q[1:-1]=(q[:-2]+2*q[1:-1]+q[2:])/4
    L=len(q); tube(m,q,[(.006,.007+.007*math.sin(math.pi*i/(L-1))) for i in range(L)],'wood',(.17,.075,.035),lambda T,V:W,n=[8,5,3][lod],ref=(1,0,0))
    for s in(-1,1): a=np.array([-.125,.592*s,0]); V=np.array([a+[0,0,.0016],a+[.003,0,-.0012],a+[-.003,0,-.0012],[0,0,.0016],[.003,0,-.0012],[-.003,0,-.0012]]); F=orient(V,[(0,1,4,3),(1,2,5,4),(2,0,3,5)]); m.add(V,F,'leather',(.5,.45,.35),{'bow':np.array([1,1,1,0,0,0]),'arrow':np.array([0,0,0,1,1,1])})
def arrow(m,lod,bone='arrow'): # εγκοπή στο 0, μύτη +x
    W={bone:1}; tube(m,[(0,0,0),(.72,0,0)],[.0042,.0042],'wood',(.42,.29,.16),lambda T,V:W,n=[6,4,3][lod],ref=(0,1,0)); blade2=np.array([(.80,0,0),(.715,.012,0),(.715,-.012,0),(.715,0,.006),(.715,0,-.006)]); hull(m,blade2,'iron',(.45,.45,.47),W)
    for a in(0,2.094,4.189): d=np.array([0,math.cos(a),math.sin(a)]); V=np.array([[.03,0,0],[.02,0,0]+d*.02,[.12,0,0]+d*.018,[.15,0,0]]); m.add(np.r_[V,V],[(0,1,2,3),(7,6,5,4)],'hair',(.55,.50,.44),W,flat=True)
def cape(m,lod):
    a,b=[(13,15),(8,8),(4,4)][lod]; V=[];U=[]
    for j in range(b):
        t=j/(b-1); y=1.455-1.10*t
        for i in range(a): u=i/(a-1)*2-1; w=.175+.17*t; f=.020*math.sin(u*9+1.2)*t+.012*math.sin(u*17)*t; V.append((-.128-.05*t-.035*(1-u*u)*(1-t*.3)-f+(.10*(1-t)**6)*abs(u)**3,y+.012*u*u,u*w)); U.append((u,t,f))
    V=np.array(V);U=np.array(U); F=[(j*a+i,j*a+i+1,(j+1)*a+i+1,(j+1)*a+i) for j in range(b-1) for i in range(a-1)]; F=[f if np.cross(V[f[1]]-V[f[0]],V[f[2]]-V[f[0]])[0]<0 else f[::-1] for f in F]; t=U[:,1]; W={'chest':1-sst(0,.12,t),'capeA':sst(0,.12,t)*(1-sst(.25,.42,t)),'capeB':sst(.25,.42,t)*(1-sst(.60,.80,t)),'capeC':sst(.60,.80,t)}; col=np.ones((len(V),3))*(1+U[:,2:3]*9); col[t>.955]=(2.2,1.3,.35); m.add(V,F,'cloth',col,W); m.add(V+[.006,0,0],[f[::-1] for f in F],'cloth',col*.55,W)
IR=(.46,.47,.49); GO=(.74,.53,.20)
def DR():
    import dress; return dress
def byz(lod,hero):
    X=DR()
    m=Mesh(); cl=(1,1,1); n=[26,14,8][lod]
    torso(m,'leather',(.16,.045,.03),n,.008,y1=1.375 if lod<2 else 1.53); X.top(m,lod,'topA','cloth',True)
    for k in'RL': legs(m,k,'cloth2',(1,1,1),[.046,.060,.070,.088,.10],lod,y1=.33 if lod<2 else .96); boots(m,k,'leather',(.075,.042,.025),lod,.20); greaves(m,k,'iron' if not hero else 'iron',(.50,.50,.52),lod); lod==2 and sleeve(m,k,'cloth',cl,[.070,.063,.052,.046,.036],6,fold=.03); X.hand(m,k,lod,'leather',(.13,.075,.042)) or fist(m,k,'leather',(.12,.07,.04),lod)
    X.pants(m,lod,'trA','cloth2','greave'); X.skirt(m,lod,'skB','cloth',hem=(2.2,1.3,.35) if hero else (.55,.45,.40))
    if lod<2: skirt(m,'gold' if hero else 'cloth2',np.array(GO)*.8 if hero else (1,1,1),lod,.572,.543,(.214,.244),(.2175,.2475),11,.075,rows=2) if False else None
    lame=[(.50,.50,.51),(.44,.45,.47),(.55,.54,.52)] if not hero else [(.70,.51,.22),(.66,.47,.19),(.76,.57,.27)]; lm='iron' if not hero else 'gold'
    if lod<2: lamellar(m,.965,1.425,[11,6][lod],[38,18][lod],.020,[.034,.070][lod],[.064,.105][lod],lm,lame,lod,back=.012 if hero else 0)
    else: torso(m,lm,lame[0],n,.022,.95,1.43,5)
    # δερμάτινες λωρίδες στέρνου, ώμοι
    if lod<2:
        for k in'RL': armplates(m,k,-.055,.155,[7,3][lod],[8,4][lod],[.088,.082],[.039,.07][lod],[.056,.095][lod],lm,lame[0],lod,only=1.85)
        for k in'RL': pter_arm(m,k,lod)
        for k in'RL': vamb(m,k,lod,'gold' if hero else 'iron',np.array(GO)*.95 if hero else IR)
    pteruges(m,lod,.975,.25,[24,14,9][lod],.012,(.30,.055,.035) if not hero else (.36,.04,.035),np.array(GO)); pteruges(m,lod,.985,.155,[22,12,8][lod],.024,(.22,.035,.025),np.array(GO)) if lod<2 else None
    belt(m,lod,.995,(.09,.04,.02),GO)
    if hero and lod<2: # ιμάντας και πόρπες
        for s in(-1,1): lathe(m,[(.026,0),(.024,.008),(.012,.014),(.001,.016)],(.088,1.430,s*.115),'gold',np.array(GO)*1.1,{'chest':1},n=14,ax=(.8,.35,s*.3),ref=(0,1,0))
    head(m,lod,(.52,.33,.22),beard=(.045,.028,.018)); helmet(m,lod,'iron',(.60,.61,.63) if not hero else (.72,.70,.66),GO,'byz'); aventail(m,lod,(.42,.43,.45),.70)
    if hero: plume(m,lod,None,110); X.cape(m,lod); X.clasp(m,lod,GO)
    sword(m,lod); shieldB(m,lod); bow(m,lod); arrow(m,lod); return m
def pter_arm(m,k,lod):
    a,d=limb(k,'arm'); W=armW(k); s=1 if k=='R' else -1; x=np.array([1.,0,0]); z=norm(np.cross(d,x)); c=[13,7][lod]
    for j in range(c):
        th=j/c*2*math.pi; n=z*math.cos(th)+x*math.sin(th); q=np.cross(d,n); w=2*math.pi*.078/c*.84; V=np.array([v for t in(.10,.16,.225) for v in(a+d*t+n*(.079+.014*(t-.1)/.12)-q*w/2,a+d*t+n*(.083+.014*(t-.1)/.12),a+d*t+n*(.079+.014*(t-.1)/.12)+q*w/2)]); F=[(i*3+u,i*3+u+1,i*3+u+4,i*3+u+3) for i in(0,1) for u in(0,1)]; F=[f if np.dot(np.cross(V[f[1]]-V[f[0]],V[f[2]]-V[f[0]]),n)>0 else f[::-1] for f in F]; m.add(V,F,'leather',np.array((.20,.036,.024))*rng.uniform(.85,1.15),W(V),ao=np.tile([.6,1,.6],3))
def vamb(m,k,lod,mat,col):
    a,d=limb(k,'arm'); x=np.array([1.,0,0]); z=norm(np.cross(d,x)); c=[9,6][lod]
    for j in range(c):
        th=j/c*2*math.pi; n=z*math.cos(th)+x*math.sin(th); q=np.cross(d,n); V=[]
        for t in(.315,.40,.50): r=np.interp(t,[.31,.40,.51],[.054,.051,.040]); w=2*math.pi*r/c*.86; V+=[a+d*t+n*r-q*w/2,a+d*t+n*(r+.006),a+d*t+n*r+q*w/2]
        V=np.array(V); F=[(i*3+u,i*3+u+1,i*3+u+4,i*3+u+3) for i in(0,1) for u in(0,1)]; F=[f if np.dot(np.cross(V[f[1]]-V[f[0]],V[f[2]]-V[f[0]]),n)>0 else f[::-1] for f in F]; m.add(V,F,mat,np.array(col)*rng.uniform(.9,1.08),{'fa'+k:1},ao=np.tile([.5,1,.5],3))
def selA(lod): # βαρύς: ελασματοειδής θώρακας, κωνικό κράνος, στρογγυλή ασπίδα, κιλίτζ
    m=Mesh(); n=[26,14,8][lod]; X=DR(); torso(m,'cloth',(1,1,1),n,.012,y1=1.375 if lod<2 else 1.53); X.top(m,lod,'topA','cloth',True)
    for k in'RL': lod==2 and legs(m,k,'cloth2',(1,1,1),[.070,.088,.098,.108,.112],lod,.16); boots(m,k,'leather',(.055,.035,.025),lod,.40,1.12); lod==2 and sleeve(m,k,'cloth',(1,1,1),[.073,.069,.060,.053,.042],6,fold=.045); X.hand(m,k,lod,'skin',(.46,.29,.19)) or fist(m,k,'skin',(.46,.29,.19),lod)
    X.pants(m,lod,'trB','cloth2','coat'); X.skirt(m,lod,'skK','cloth',hem=(.45,.38,.34),edge=True)
    L=[(.30,.29,.28),(.34,.32,.30),(.26,.25,.25)]
    if lod<2: lamellar(m,.80,1.415,[13,7][lod],[32,16][lod],.024,[.041,.078][lod],[.068,.115][lod],'iron',L,lod) if False else lamellar(m,.955,1.415,[10,5][lod],[32,16][lod],.024,[.041,.078][lod],[.068,.125][lod],'iron',L,lod); lamskirt(m,lod,L)
    else: torso(m,'iron',L[0],n,.026,.95,1.43,5)
    if lod<2:
        for k in'RL': armplates(m,k,-.055,.19,[7,3][lod],[7,4][lod],[.094,.086],[.044,.08][lod],[.062,.11][lod],'iron',L[1],lod,only=1.9); vamb(m,k,lod,'iron',(.30,.29,.28))
    belt(m,lod,.99,(.05,.03,.02),(.55,.42,.2)); head(m,lod,(.45,.28,.18),beard=(.02,.014,.01),must=(.018,.012,.009)); helmet(m,lod,'iron',(.40,.39,.38),(.45,.32,.14),'sel'); aventail(m,lod,(.27,.26,.26),.72,low=1.385)
    if lod<2: tube(m,[(.006,1.93,0),(-.01,1.985,.0),(-.05,1.975,.004),(-.085,1.90,.006)],[.006,.016,.014,.002],'plume',(1,1,1),lambda T,V:{'head':1},n=6)
    kilij(m,lod); shieldS(m,lod); return m
def lamskirt(m,lod,L):
    for r in range([4,2][lod]):
        y=.935-.055*r*(1 if lod==0 else 1.9); c=[30,14][lod]
        for j in range(c):
            th=(j+(r%2)*.5)/c*2*math.pi
            if min(th,2*math.pi-th)<.16: continue
            t=(.99-y)/.5; a,b=.146+.16*t,.186+.15*t; p=np.array([math.cos(th)*a,y,math.sin(th)*b]); w=skirtW(p[None],.98,.50,.85); plate(m,p,norm([math.cos(th)/a,.12,math.sin(th)/b]),(0,1,0),[.044,.088][lod],[.068,.11][lod],.0045,'iron',np.array(L[j%3])*rng.uniform(.85,1.1),{k:float(np.ravel(v)[0]) for k,v in w.items()},lod,tipd=.009)
def turban(m,lod):
    """σαρίκι: σκούφος και λωρίδες που σταυρώνουν μπροστά"""
    W={'head':1}; red=np.array((.165,.016,.013)); c0=np.array([.004,1.70,0])
    lathe(m,[(.104,-.012),(.107,.03),(.100,.080),(.080,.118),(.045,.140),(.0001,.147)],c0,'dye',red*.8,W,n=[32,16,8][lod],sq=(1.05,.92),fold=(lambda th,h:.012*np.sin(th*7+h*50)))
    if lod==2: lathe(m,[(.10,-.022),(.140,.006),(.146,.040),(.10,.078)],c0,'dye',red,W,n=10,sq=(1.05,.95),cap=False); return
    N=[15,7][lod]; K=[56,20][lod]
    for b in range(N):
        t=b/(N-1); y0=-.010+.072*t; r=.112+.020*math.sin(math.pi*(.12+.80*t)); s=1 if b%2 else -1; tl=s*(.017-.008*abs(t-.5))*(1+.2*math.sin(b*2.1)); ph=.25*math.sin(b*1.7); P=[]
        for a in np.linspace(0,2*math.pi,K+1): q=r+.0035*math.sin(3*a+b*1.3)+.003*(b%3); P.append(c0+[math.cos(a)*q*1.06,y0+tl*math.cos(a+ph)*1.0+.003*math.sin(2*a+b),math.sin(a)*q*.95])
        h=[.0125,.021][lod]; tube(m,P,[(h*.80,h*(1+.18*math.sin(a*2+b))) for a in np.linspace(0,2*math.pi,K+1)],'dye',red*(.86+.28*((b*7)%5)/5),lambda T,V:W,n=[9,6][lod],ref=(0,1,.001),cap=False,fold=(lambda q,th:.09*np.sin(th*4+q*50)) if lod==0 else None)
    # η άκρη του υφάσματος, πίσω
    P=[(-.125,1.735,.030),(-.150,1.700,.036),(-.152,1.640,.040),(-.146,1.570,.046),(-.140,1.515,.050)]; tube(m,P,[(.004,.012),(.006,.022),(.006,.026),(.005,.030),(.003,.033)],'dye',red*.92,lambda T,V:{'head':1-.6*T,'chest':.6*T},n=[10,6][lod],ref=(1,0,0))
def selB(lod,arch): # ελαφρύς: καφτάνι, κόκκινο σαρίκι (Μπάρμπαρο, 21 Απριλίου 1453), τσεκούρι ή τόξο
    m=Mesh(); n=[26,14,8][lod]; X=DR(); lod==2 and torso(m,'cloth',(1,1,1),n,.022); X.top(m,lod,'topB','cloth','' ,cuff=(.40,.34,.32),collar=True)
    for k in'RL': lod==2 and legs(m,k,'cloth2',(1,1,1),[.070,.092,.104,.112,.114],lod,.16); boots(m,k,'leather',(.09,.05,.03),lod,.42,1.12); lod==2 and sleeve(m,k,'cloth',(1,1,1),[.074,.070,.062,.057,.046],6,fold=.05); X.hand(m,k,lod,'skin',(.45,.28,.18)) or fist(m,k,'skin',(.45,.28,.18),lod)
    X.pants(m,lod,'trB','cloth2','kaftan'); X.skirt(m,lod,'skK','cloth',hem=(.40,.34,.32),edge=True)
    if lod<2: # τραχηλιά, κουμπώματα, ζωνάρι
        for i in range(7 if lod==0 else 3): y=1.40-.052*i*(1 if lod==0 else 2.3); a=X.front('topB',y)+.001; boxm(m,(a,y,.0),(.006,.012,.085*(1-.05*i)),'gold',(.50,.36,.15),{'chest':1} if y>1.15 else {'chest':.6,'pelvis':.4},bev=.2)
    if lod==0: X.sash(m)
    else:
        a,b=tor(1.0,.030); lathe(m,[(1,-.045),(1.06,-.022),(1.07,.012),(1.0,.045)],(0,1.005,0),'cloth2',(1.3,.5,.3),torsoW(np.array([[0,1.0,0]])),n=[36,16,9][lod],sq=(a,b),cap=False,fold=(lambda th,h:.02*np.sin(th*9+h*90)) if lod==0 else None)
    head(m,lod,(.44,.27,.17),beard=None if arch else (.02,.014,.01),must=(.018,.012,.009)); W={'head':1}
    turban(m,lod)
    if arch:
        bow(m,lod); arrow(m,lod); q=np.array([-.06,.98,.20]); d=norm([-.35,1,.12]); W={'pelvis':1}; tube(m,[q-d*.22,q+d*.05,q+d*.24],[.036,.046,.052],'leather',(.12,.05,.03),lambda T,V:W,n=[12,7,5][lod])
        if lod<2:
            for i in range(9): e=q+d*.24+np.array([rng.uniform(-.03,.03),0,rng.uniform(-.03,.03)]); tube(m,[e,e+d*rng.uniform(.12,.17)],[.009,.007],'hair',(.55,.48,.40),lambda T,V:W,n=4)
    else: axe(m,lod); shieldS(m,lod)
    return m
if __name__=='__main__':
    blob=b''; man=dict(bones=B,joints=J,mats=MAT,mesh={}); 
    def put(name,ms):
        global blob; L=[]
        for m in ms:
            P,N,C=np.concatenate(m.P),np.concatenate(m.N),np.concatenate(m.C); n=len(P); a=np.zeros(n,np.dtype([('p','<f4',3),('n','i1',4),('c','u1',4),('b','u1',2),('w','u1',2)])); a['p']=P; a['n'][:,:3]=np.round(N*127); a['c'][:,:3]=np.clip(np.sqrt(np.clip(C,0,4)/4)*255,0,255); a['c'][:,3]=np.concatenate(m.M); a['b']=np.concatenate(m.B); w0=np.round(np.concatenate(m.W)[:,0]*255).astype(int); a['w']=np.stack([w0,255-w0],1); I=np.concatenate(m.I).ravel().astype('<u4'); L.append(dict(o=len(blob),v=n,i=len(I))); blob+=a.tobytes()+I.tobytes()
        man['mesh'][name]=L; print(name,[m.tris() for m in ms])
    put('hero',[byz(0,True),byz(1,True)]); put('byz',[byz(0,False),byz(1,False),byz(2,False)]); put('selA',[selA(l) for l in range(3)]); put('selB',[selB(l,False) for l in range(3)]); put('selC',[selB(l,True) for l in range(3)])
    ms=[]
    for l in(0,2): m=Mesh(); arrow(m,l,'weap'); ms.append(m)
    put('arrow',ms); D=DR(); D.CL=1; put('mid',[byz(0,False),selA(0),selB(0,False),selB(0,True)]); D.CL=0; open(OUT+'war.bin','wb').write(blob); json.dump(man,open(OUT+'war.json','w')); print(len(blob)/1e6,'MB')
