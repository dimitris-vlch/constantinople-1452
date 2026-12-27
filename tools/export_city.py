"""blender -b --python drive/tools/export_city.py
Ξανατρέχει το build.py στη μνήμη (δεν αποθηκεύει .blend) και γράφει την πόλη για το παιχνίδι στο drive/web/data."""
import sys,os,math,json,time,numpy as np,bpy
T0=time.time(); TOOLS=os.path.dirname(os.path.abspath(__file__)); DRIVE=os.path.dirname(TOOLS); ROOT=os.path.dirname(DRIVE); OUT=os.path.join(DRIVE,'web','data'); os.makedirs(OUT,exist_ok=True)
sys.path.insert(0,ROOT); sys.dont_write_bytecode=True
import geo,kit,monuments as mo
K=37.0   # μέτρα ανά μονάδα: τα κτίρια βγαίνουν ~1:1
MID={n:i for i,n in enumerate('stone banded plaster plain brick marble granite tile lead gold bronze glass water dirt wood sail leaf iron hplaster rubble byz oldtile door dark'.split())}
rng=kit.rng; ALL={}
class keep:      # επιπλέον γεωμετρία χωρίς να αλλάζει η τυχαία ακολουθία (ίδια πόλη)
    def __enter__(s): s.st=rng.bit_generator.state
    def __exit__(s,*a): rng.bit_generator.state=s.st
class Rec:
    """μαζεύει έδρες με UV σε μέτρα"""
    def __init__(s): s.P={}
    def put(s,co,nrm,uv,col,mid):   # co (F,n,3) σε μέτρα blender-άξονες
        s.P.setdefault(co.shape[1],[]).append((co,nrm,uv,col,mid))
OB=kit.MB
class MB(OB):
    def __init__(s,name,coll): super().__init__(name,coll); s.G=[]; s.nogeo=False
    def add(s,v,faces,mat,col,smooth=False,jit=.05,fuv=None,uvs=None):
        n0=len(s.F); super().add(v,faces,mat,col,smooth,jit)
        if not s.nogeo: s.G.append((s.V[-1],[tuple(f) for f in faces],mat,s.FC[n0],smooth,fuv,s.M.copy(),uvs))
    def _k(s): return float(np.linalg.norm(s.M[:3,0]))*K
    def cyl(s,x,y,r,z0,z1,mat,col,n=24,a0=0,a1=2*math.pi,r1=None,cap=True,smooth=True,capm=None):
        r1=r if r1 is None else r1; full=abs(a1-a0-2*math.pi)<1e-6; m=n if full else n+1
        a=np.linspace(a0,a1,n+1)[:m]; c,q=np.cos(a),np.sin(a); k=s._k(); rm=max(r,r1); da=(a1-a0)/n
        v=np.vstack([np.stack([x+r*c,y+r*q,np.full(m,z0)],1),np.stack([x+r1*c,y+r1*q,np.full(m,z1)],1)]); sl=math.hypot(z1-z0,r-r1)
        f=[(i,(i+1)%m,m+(i+1)%m,m+i) for i in range(n)]; zz=s.M[2,3]*K+z0*k
        fu=[[(i*da*rm*k,zz),((i+1)*da*rm*k,zz),((i+1)*da*rm*k,zz+sl*k),(i*da*rm*k,zz+sl*k)] for i in range(n)]
        s.add(v,f,mat,col,smooth,fuv=fu)
        if cap and r1>1e-6: s.add(v[m:],[tuple(range(m))],*(capm or (mat,col)))
    def dome(s,x,y,r,z,h,mat,col,n=32,rings=8,a0=0,a1=2*math.pi,smooth=True):
        full=abs(a1-a0-2*math.pi)<1e-6; m=n if full else n+1; a=np.linspace(a0,a1,n+1)[:m]; v=[]; k=s._k(); da=(a1-a0)/n
        for q in range(rings):
            t=q/rings*math.pi/2; v.append(np.stack([x+r*math.cos(t)*np.cos(a),y+r*math.cos(t)*np.sin(a),np.full(m,z+h*math.sin(t))],1))
        v=np.vstack(v+[[[x,y,z+h]]]); f=[]; fu=[]; R=(r+h)/2*k*math.pi/2/rings
        for q in range(rings-1):
            for i in range(n): f.append((q*m+i,q*m+(i+1)%m,(q+1)*m+(i+1)%m,(q+1)*m+i)); fu.append([(i*da*r*k,q*R),((i+1)*da*r*k,q*R),((i+1)*da*r*k,(q+1)*R),(i*da*r*k,(q+1)*R)])
        top=rings*m
        for i in range(n): f.append(((rings-1)*m+i,(rings-1)*m+(i+1)%m,top)); fu.append([(i*da*r*k,(rings-1)*R),((i+1)*da*r*k,(rings-1)*R),((i+.5)*da*r*k,rings*R)])
        s.add(v,f,mat,col,smooth,fuv=fu)
    def win(s,x,y,z,a,w,h,col=(.025,.03,.04),mat='glass',e=.0,frame=None):
        """ίδια θέση με το πρωτότυπο, αλλά με ανάγλυφο πλαίσιο και τζάμι σε βάθος"""
        ng=s.nogeo; s.nogeo=True; OB.win(s,x,y,z,a,w,h,col,mat,e,frame); s.nogeo=ng
        if ng: return
        t=np.array([-math.sin(a),math.cos(a),0]); nn=np.array([math.cos(a),math.sin(a),0]); k=s._k(); o=np.array([x,y,0]); W=w*k
        b=np.linspace(0,math.pi,11)
        def prof(g): pu=np.r_[-w/2-g,w/2+g,np.cos(b)*(w/2+g)]; pz=np.r_[z-g*.6,z-g*.6,z+h-w/2+np.sin(b)*(w/2+g)]; return pu,pz
        at=lambda pu,pz,d: o+t[None]*pu[:,None]+nn[None]*d+np.c_[np.zeros((len(pu),2)),pz]
        g=min(.13*w,.45/k); pr=e+min(.34/k,.16*w); gd=e*.4+.03/k; m=len(b)+2; door=(z*k<.75 and h*k>3.2 and frame is not None)
        i0,o0=prof(0),prof(g); fc=frame or (.60,.52,.42); ring=lambda A,B:(np.vstack([A,B]),[(j,(j+1)%m,m+(j+1)%m,m+j) for j in range(m)])
        with keep():
            I,O_=at(*i0,pr),at(*o0,pr); vv,ff=ring(O_,I); s.add(vv,ff,'marble',fc,jit=.03)                 # όψη πλαισίου
            vv,ff=ring(at(*o0,-.02/k),O_); s.add(vv,ff,'marble',fc,jit=0); vv,ff=ring(I,at(*i0,gd)); s.add(vv,ff,'marble',tuple(q*.8 for q in fc),jit=0)
            if h*k>1.5: # ποδιά
                vv=[]; zz=z-g*.6
                for d in (e*.2,pr+.1/k):
                    for u,q in ((-w/2-g*1.5,zz-.16/k),(w/2+g*1.5,zz-.16/k),(w/2+g*1.5,zz),(-w/2-g*1.5,zz)): vv.append(o+t*u+nn*d+np.array([0,0,q]))
                if not door: s.add(vv,[(4,5,6,7),(3,7,6,2),(0,1,5,4),(1,2,6,5),(0,4,7,3)],'marble',fc,jit=0)
            pu,pz=i0; uv=np.stack([(pu+w/2)*k,(pz-z)*k],1)
            s.add(at(pu,pz,gd),[tuple(range(m))],'door' if door else ('gold' if mat=='gold' else 'glass'),(.34,.22,.13) if door else col,jit=0,fuv=[uv.tolist()])
    def build(s):
        if s.n and not s.nogeo: ALL[s.name]=s.G
        return super().build()
class _M(dict):
    def __missing__(s,k): return bpy.data.materials.new(k)
kit.MATS=_M(kit.MATS); kit.MB=MB; mo.MB=MB
def put(mb,x,y,a,s,r=None,dz=0,clear=None):    # πατάει πραγματικά στο έδαφος
    z=geo.pad(x,y,r) if r else geo.h1(x,y); mb.M=kit.T(x,y,z+(.002 if r else 0)+dz,a,s); mo.EX.append((x,y,clear or (r or 1)*1.12)); return z
mo.put=put
SKIPS=[]
def wall(mb,path,off,th,h,mer=.1,col=mo.ST,mat='banded',floor=-.35,skip=None,inner=False):
    def run(skip,geo_on):
        P=geo.resample(path,mer or .15); N,A=geo.normals(P); C=P+N*off; g=mo.smooth(geo.H(C),8); top=g+h; mb.M=np.eye(4); n=len(C); ng=mb.nogeo; mb.nogeo=not geo_on
        I,O=C-N*th/2,C+N*th/2; v=np.vstack([np.c_[I,g+floor],np.c_[O,g+floor],np.c_[O,top],np.c_[I,top]]); f=[]; fu=[]; u=np.r_[0,np.cumsum(np.hypot(*np.diff(C,axis=0).T))]*K
        for i in range(n-1):
            if skip is not None and any(np.hypot(*(C[i]-s[:2]))<s[2] for s in skip): continue
            f+=[(n+i,i+n+1,2*n+i+1,2*n+i),(i+1,i,3*n+i,3*n+i+1),(2*n+i,2*n+i+1,3*n+i+1,3*n+i)]; z=lambda a:a*K
            fu+=[[(u[i],z(g[i]+floor)),(u[i+1],z(g[i+1]+floor)),(u[i+1],z(top[i+1])),(u[i],z(top[i]))],[(u[i+1],z(g[i+1]+floor)),(u[i],z(g[i]+floor)),(u[i],z(top[i])),(u[i+1],z(top[i+1]))],[(u[i],0),(u[i+1],0),(u[i+1],th*K),(u[i],th*K)]]
            if mer and i%2==0:
                for sd in ((1,-1) if inner else (1,)):
                    mb.M=kit.T(*(C[i]+N[i]*sd*(th/2-.012)),top[i],A[i]); mb.box(-mer*.33,mer*.33,-.012,.012,0,.055,mat,col,jit=.03)
        mb.M=np.eye(4)
        if geo_on:
            q=len(v)//4
            mb.add(v,f,mat,col,jit=0,fuv=fu)
        else: mb.add(v,f,mat,col,jit=0)
        mb.nogeo=ng; return C,A,g
    r=run(skip,False)
    with keep(): run(list(skip or [])+SKIPS,True)
    return r
mo.wall=wall
SC=[]; GR={}
def scatter(name,coll,tv,tf,pos,scale,rot,cols,mat,zs=None): SC.append((name,np.asarray(pos),np.asarray(scale),np.asarray(rot),np.asarray(cols)))
kit.scatter_mesh=scatter
def grid(name,coll,xs,ys,Z,attrs,mat,smooth=True,keep=None): GR[name]=(xs,ys,Z,attrs)
kit.grid_mesh=grid
src=open(os.path.join(ROOT,'build.py')).read()
def rep(a,b,cnt=1):
    global src
    assert src.count(a)==cnt,(src.count(a),a[:70]); src=src.replace(a,b)
rep("bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE,'constantinople_1452.blend'),compress=True)","pass")
# πύλες χερσαίων τειχών: αληθινά ανοίγματα
rep("skipG=[(*gold,.62)]","skipG=[(*gold,.62)]; XP.land_gates(LW,gates,SKIPS)")
rep("tw.box(-.09,.09,-.08,.12,-.2,.5,'marble',MA); tw.win(0,.12,0,math.pi/2,.11,.26,e=.004); tw.win(0,-.08,0,-math.pi/2,.11,.26,e=.004)",
    "ng=tw.nogeo; tw.nogeo=True; tw.box(-.09,.09,-.08,.12,-.2,.5,'marble',MA); tw.win(0,.12,0,math.pi/2,.11,.26,e=.004); tw.win(0,-.08,0,-math.pi/2,.11,.26,e=.004); tw.nogeo=ng; XP.gate(tw,-.1,.1,.02,.22,.46)")
for a_ in ("tower(tw,*c,h1(*c),A[i],.27,.72*dm,k,win=True)","tower(tw,*c,h1(*c),A[i],.19,.36,4 if i%2 else 10,win=False)"):
    rep(a_,"tw.nogeo=XP.atgate(c); "+a_+"; tw.nogeo=False")
rep("tw.box(-.07,.07,.5,1.6,-.12,.035,'stone',ST)","ng=tw.nogeo; tw.nogeo=True; tw.box(-.07,.07,.5,1.6,-.12,.035,'stone',ST); tw.nogeo=ng")
# τάφρος κάτω από το έδαφος αντί για πάνω
rep("strip(mt,1.04,.02,1.04,.12,'stone',ST); strip(mt,1.04,.12,1.10,.12,'stone',ST); strip(mt,1.10,.12,1.12,.05,'stone',(.4,.36,.3)); strip(mt,1.12,.05,1.42,.05,'water',(.035,.09,.08)); strip(mt,1.42,.05,1.44,.12,'stone',(.4,.36,.3)); strip(mt,1.44,.12,1.50,.12,'stone',ST); strip(mt,1.50,.12,1.56,-.1,'stone',ST)",
    "XP.moat(mt,R,N,g,G,gold)")
rep("mt.box(-.025,.025,-.17,.17,0,.11,'stone',ST)","mt.box(-.025,.025,-.17,.17,-.2,-.03,'stone',ST)")
rep("mt.box(-.09,.09,-.36,.36,.06,.15,'wood',(.30,.19,.10))","BRG.append((*R[i],*N[i],A[i])); mt.box(-.16,.16,-.16,.16,-.3,-.006,'stone',ST)")
# Χρυσή Πύλη: τρεις ανοιχτές καμάρες
rep("m.box(-.30,.30,.0,.10,-.2,.52,'marble',(.82,.80,.75))","m.nogeo=True; m.box(-.30,.30,.0,.10,-.2,.52,'marble',(.82,.80,.75))")
rep("m.cross(0,.05,.70,.2); m.build(); lab('Χρυσή Πύλη',gold,1.9)","m.nogeo=False; XP.golden(m); m.cross(0,.05,.70,.2); m.build(); lab('Χρυσή Πύλη',gold,1.9)")
# θαλάσσιες πύλες και πύλες Γαλατά
rep("SW=SEA+NN*.42; wall(sw,SW,0,.11,.30,.1)","SW=SEA+NN*.42; XP.sea_gates(sw,SW,[7,15,24,33,41,49,55],.95,.30,SKIPS); wall(sw,SW,0,.11,.30,.1)")
rep("wall(gl,GP,0,.11,.32,.1)","XP.sea_gates(gl,GP,[2,6,10],1.1,.32,SKIPS); wall(gl,GP,0,.11,.32,.1)")
rep("m.M=T(hp[0],hp[1],hz_h+.03,hippo_ang,.0165)","m.M=T(hp[0],hp[1],hz_h+.002,hippo_ang,.0165)")
rep("    if ru: continue\n","    HL.append((x,y,z,a,L,Wd,int(fl),h,bool(ru),tuple(w),tuple(r)))\n    if ru: continue\n")
rep("hb.build()","")
class XP:
    @staticmethod
    def frame_at(path,p):
        q=geo.resample(path,.02); n,a=geo.normals(q); j=np.argmin(np.hypot(*(q-p).T)); return q[j],n[j],a[j]
    @staticmethod
    def atgate(c): return any(abs((c[0]-g[0])*math.cos(g[2])+(c[1]-g[1])*math.sin(g[2]))<.27 and np.hypot(c[0]-g[0],c[1]-g[1])<1. for g in GATES)
    @staticmethod
    def land_gates(LW,gates,sk):
        for g in gates:
            p,n,a=XP.frame_at(LW,geo.ll(*g)); GATES.append((*p,a,*n))
            for o in (0,.6,1.0): sk.append((*(p+n*o),.10))
    @staticmethod
    def gate(m,x0,x1,y,th,z1):
        with keep():
            m.arcade(x0,x1,y,-.06,z1,1,'marble',mo.MA,th,.68,.55); m.box(x0-.005,x1+.005,y-th/2-.006,y+th/2+.006,z1,z1+.012,'marble',mo.MA,bottom=True)
            for i in range(5): u=x0+(x1-x0)*(i+.5)/5; m.box(u-.012,u+.012,y+th/2-.02,y+th/2,z1+.012,z1+.065,'banded',mo.ST)
    @staticmethod
    def golden(m):
        with keep(): m.arcade(-.30,.30,.05,-.06,.52,3,'marble',(.82,.80,.75),.12,.70,.5)
    @staticmethod
    def sea_gates(m,path,js,step,h,sk):
        P=geo.resample(path,step); q=geo.resample(path,.02); n,a=geo.normals(q)
        for j in js:
            if j+1>=len(P): continue
            c=(P[j]+P[j+1])/2; i=np.argmin(np.hypot(*(q-c).T)); c=q[i]; sk.append((*c,.075)); SEAG.append((*c,a[i],*n[i]))
            with keep():
                M=m.M; m.M=kit.T(*c,geo.h1(*c),a[i]); m.arcade(-.135,.135,0,-.12,h,1,'stone',mo.ST,.13,.50,.60); m.M=M
    @staticmethod
    def moat(m,R,N,g,G,gold):
        MOAT['R'],MOAT['N'],MOAT['g']=R.copy(),N.copy(),g.copy(); n=len(R); u=np.r_[0,np.cumsum(np.hypot(*np.diff(R,axis=0).T))]*K
        bi=[int(np.argmin(np.hypot(*(R-q).T))) for q in list(G)+[gold]]; opn=np.array([min(np.hypot(*(R[i]-R[j])) for j in bi)<.17 for i in range(n)])
        def st(o0,z0,o1,z1,mat,col,par=False):
            v=np.vstack([np.c_[R+N*o0,g+z0],np.c_[R+N*o1,g+z1]]); w=math.hypot(o1-o0,z1-z0)*K
            I=[i for i in range(n-1) if not(par and (opn[i] or opn[i+1]))]; m.add(v,[(i,i+1,n+i+1,n+i) for i in I],mat,col,jit=0,fuv=[[(u[i],0),(u[i+1],0),(u[i+1],w),(u[i],w)] for i in I])
        S,D_=mo.ST,(.42,.38,.31)
        for _ in range(0): pass
        with keep():
            for a,b in((1.075,1.135),(1.405,1.465)):
                st(a,-.05,a,.030,'stone',S,True); st(a,.030,b,.030,'stone',S,True); st(b,.030,b,-.05,'stone',S,True)
            st(1.135,-.004,1.135,-.26,'stone',D_); st(1.405,-.26,1.405,-.004,'stone',D_); st(1.13,-.095,1.41,-.095,'water',(.035,.09,.08))
        for _ in range(7): rng.uniform(-0.0,0.0)
BRG=[];GATES=[];SEAG=[];MOAT={};HL=[]
ns=dict(__name__='city',__file__=os.path.join(ROOT,'build.py'),XP=XP,SKIPS=SKIPS,HL=HL,BRG=BRG)
exec(compile(src,'build_patched','exec'),ns); print('BUILD',round(time.time()-T0,1),'houses',len(HL))
H=geo.H; ROADS=ns['ROADS']; hp,ha,hzh=ns['hp'],ns['hippo_ang'],ns['hz_h']
import pickle
SHIPS=[(o.name,o.data.name,tuple(o.location),tuple(o.rotation_euler),tuple(o.scale)) for o in ns['SH'].objects if o.name[:4] in('Δρόμ','Κόκκ','Βάρκ')]
pickle.dump(dict(ALL=ALL,SC=SC,GR=GR,HL=HL,ROADS=ROADS,GATES=GATES,SEAG=SEAG,MOAT=MOAT,BR=BRG,PADS=geo.PADS,LAB=ns['LAB'],SHIPS=SHIPS,hip=(tuple(hp),ha,hzh),gold=tuple(ns['gold']),MID=MID,K=K,EX=mo.EX),open(os.path.join(TOOLS,'city.pkl'),'wb'))
print('CAPTURED',round(time.time()-T0,1),{k:len(v) for k,v in list(ALL.items())[:5]},[(s[0],len(s[1])) for s in SC],len(SHIPS))
