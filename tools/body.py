"""Σώμα και παλάμες από το MakeHuman (CC0) στη στάση ηρεμίας του παιχνιδιού.
python3 body.py : γράφει source_assets/cloth/in.npz για το cloth_sim.py (Blender)."""
import numpy as np,os,sys,math
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import faces as f
from faces import sst,nz
SRC=os.path.dirname(os.path.abspath(__file__))+'/../source_assets/cloth/'
a35=math.radians(38); AD=lambda s:np.array([0,-math.cos(a35),s*math.sin(a35)])
P0=f.shape(f.REST); Q=np.array([[i[0] for i in q] for q in f.G['body']]); QT=np.array([[i[1] for i in q] for q in f.G['body']])
jt=lambda n:P0[np.unique([i[0] for q in f.G['joint-'+n] for i in q])].mean(0)
SH=lambda s:np.array([0,1.44,s*.185])
def rotab(a,b):
    a,b=nz(a),nz(b); v=np.cross(a,b); c=a@b; K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]); return np.eye(3)+K+K@K/(1+c)
# ---------- αναδιάταξη: κορμός, χέρια, πόδια
def rest():
    P=P0.copy(); out=P.copy(); out[:,0]+=.030-.014*sst(1.44,1.53,P[:,1]); out[:,1]+=.026*sst(1.0,1.40,P[:,1])*(1-sst(1.44,1.54,P[:,1]))
    seg=np.zeros((len(P),4)); seg[:,0]=1 # chest, ua, fa, ha
    for s,k in((1,'r'),(-1,'l')):
        sh,el,wr=jt(k+'-shoulder'),jt(k+'-elbow'),jt(k+'-hand'); a1,a2=nz(el-sh),nz(wr-el); d=AD(s); side=P[:,2]*s
        t1=(P-sh)@a1; t2=(P-el)@a2; ln=np.linalg.norm(el-sh); arm=(side>.105)&(P[:,1]>.62)&((t1>-.09))&(np.abs((P-sh)@np.array([1,0,0]))<.5)&((side>.19)|(t1>-.09))
        # μακριά από μηρούς: οι πατούσες/πόδια έχουν y<.95 και μικρό z
        sg_=lambda A,B_:np.linalg.norm(P-A-np.clip(((P-A)@(B_-A))/((B_-A)@(B_-A)),0,1)[:,None]*(B_-A),axis=1)
        leg=(np.minimum(sg_(sh,el),sg_(el,wr+a2*.2))>.105)|((P[:,1]<1.02)&(side<.30)&(P[:,0]<.13)); arm&=~leg
        wu=sst(-.065,.060,t1)*arm; wf=sst(-.035,.035,t2)*arm*(t1>ln*.6)
        def seg1(p0,R,o,sc,dr):
            q=(P-p0); al=q@dr; q=q+np.outer(al*(sc-1),dr); return q@R.T+o
        U=seg1(sh,rotab(a1,d),SH(s),.285/ln,a1); L=seg1(el,rotab(a2,d),SH(s)+d*.285,.255/np.linalg.norm(wr-el),a2)
        w0=(1-wu)[:,None]; m=arm; out[m]=(out*w0+(U*(1-wf)[:,None]+L*wf[:,None])*wu[:,None])[m]
        # πόδι: άκρη ισχίου και γόνατο στις θέσεις του παιχνιδιού
        hp,kn,an=jt(k+'-upper-leg'),jt(k+'-knee'),jt(k+'-ankle'); lg=(~arm)&(side>-.02)&(P[:,1]<1.0); y=P[:,1]
        zz=np.interp(y,[an[1],kn[1],hp[1]],[an[2]*s,kn[2]*s,hp[2]*s]); gz=np.interp(y,[an[1],kn[1],hp[1]],[.10,.10,.095]); xx=np.interp(y,[an[1],kn[1],hp[1]],[an[0],kn[0],hp[0]]); w=1-sst(.80,.98,y); q=(lg)&(side>0); out[q,2]+=(s*(gz-zz)*w)[q]; out[q,0]=(out[:,0]*(1-w)+(P[:,0]-xx)*w)[q]
    return out
BODY=rest()
# ---------- παλάμη σε λαβή· άξονας λαβής +x, κέντρο στο .075 μετά τον καρπό
def hand(k,r=.0155,open_=0.):
    s=1 if k=='R' else -1; kk='r' if s>0 else 'l'; d=AD(s); up=nz(np.cross(d,[1.,0,0]))*s; X=np.array([1.,0,0])
    sh,el,wr=jt(kk+'-shoulder'),jt(kk+'-elbow'),jt(kk+'-hand'); a2=nz(wr-el); F=[[jt(f'{kk}-finger-{i}-{j}') for j in(1,2,3,4)] for i in range(1,6)]
    C=P0[Q].mean(1); m=((C-wr)@a2>-.055)&(C[:,2]*s>.2)&(C[:,1]>.80)&(np.linalg.norm(C-wr,axis=1)<.27); q=Q[m]; qt=QT[m]; ids,inv=np.unique(q,return_inverse=True); q=inv.reshape(q.shape); V=P0[ids]
    # βάση παλάμης: X' μικρό→δείκτης, D' καρπός→μέσος
    Dm=nz(F[2][0]-wr); Xm=F[1][0]-F[4][0]; Xm=nz(Xm-Dm*(Xm@Dm)); Um=nz(np.cross(Dm,Xm))*s; Mb=np.stack([Xm,Dm,Um],1)
    tilt=.10; Dg=nz(d*math.cos(tilt)+up*math.sin(tilt)); Ug=nz(np.cross(Dg,X))*s; Mg=np.stack([X,Dg,Ug],1); R=Mg@Mb.T; W0=wr
    J0=SH(s)+d*(.285+.255); org=J0+up*.012; T=lambda p:(p-W0)@R.T+org; V1=T(V); FJ=[[T(p) for p in g] for g in F]
    c=J0+d*.075; # λαβή
    # μετατόπιση ώστε οι κόμποι να στέκουν πάνω από τη λαβή
    kn=np.mean([FJ[i][0] for i in(1,2,3,4)],0); want=c+up*(r+.0135)+d*.008; sh_=(want-kn); sh_-=X*(sh_@X); sx=c[0]-np.mean([FJ[i][0][0] for i in(1,2,3,4)]); sh_=sh_+X*sx; V1=V1+0; reach=np.clip(((V1-org)@Dg)/.075,0,1)
    V1=V1+sh_*(sst(-.02,1,reach))[:,None]; FJ=[[p+sh_*float(sst(-.02,1,np.clip((p-org)@Dg/.075,0,1))) for p in g] for g in FJ]
    B=[(V1.copy(),None)]; NJ=[None]*5
    def ang(p): z=p-c; return math.atan2(z@up,z@d)
    for i in(1,2,3,4):
        g=FJ[i]; L=[np.linalg.norm(g[j+1]-g[j]) for j in range(3)]; p=[g[0]]; rr=[r+.0105,r+.0090,r+.0080]; cx=g[0][0]
        for j in range(3): # επόμενος κόμβος σε απόσταση rr από τον άξονα, προς τα εμπρός και κάτω
            z=p[-1]-c; z=z-X*(z@X); D_=np.linalg.norm(z); R1=rr[j]+(.010 if j==0 else 0); co=np.clip((D_*D_+R1*R1-L[j]**2)/(2*D_*R1+1e-9),-1,1); th0=math.atan2(z@up,z@d); th=th0-math.acos(co)
            n=c+X*(cx-c[0])+R1*(d*math.cos(th)+up*math.sin(th)); dv=n-p[-1]; n=p[-1]+dv/np.linalg.norm(dv)*L[j]; p.append(n)
        NJ[i]=p
    g=FJ[0]; L=[np.linalg.norm(g[j+1]-g[j]) for j in range(3)]; t1=g[0]; aim=[c+X*.040+up*.004-d*.004,c+X*.038-up*.022+d*.012,c+X*.026-up*.027+d*.034]; p=[t1]
    for j in range(3): p.append(p[-1]+nz(aim[j]-p[-1])*L[j])
    NJ[0]=p
    # βάρη ανά φάλαγγα
    n=len(V1); best=np.full(n,9.); W=np.zeros((n,16)); 
    def sdist(P,a,b): t=np.clip(((P-a)@(b-a))/((b-a)@(b-a)),0,1); return np.linalg.norm(P-a-t[:,None]*(b-a),axis=1),((P-a)@nz(b-a))
    dF=[]; 
    for i in range(5): dF.append(np.min([sdist(V1,FJ[i][j],FJ[i][j+1])[0] for j in range(3)],0))
    own=np.argmin(dF,0); 
    out=V1.copy()
    for i in range(5):
        g=FJ[i]; w=own==i; lim=.0 
        prev=np.ones(n); acc=np.zeros((n,3)); tot=np.zeros(n); a0=nz(g[1]-g[0]); t0=(V1-g[0])@a0; blend=[sst(-.012,.010,t0) if i else sst(-.012,.018,t0)]
        for j in(1,2): blend.append(sst(-.006,.006,(V1-g[j])@nz(nz(g[j+1]-g[j])+nz(g[j]-g[j-1]))))
        pos=V1.copy()
        Rm=np.eye(3)
        for j in range(3):
            o=nz(g[j+1]-g[j]); nn=nz(NJ[i][j+1]-NJ[i][j]); base=Rm; R_=rotab(base@o,nn)@base; Rm=R_; pj=(V1-g[j])@R_.T+NJ[i][j]; pos=pos*(1-blend[j])[:,None]+pj*blend[j][:,None]
        out[w]=pos[w]
    # λείανση στις κλειδώσεις
    E=np.concatenate([q[:,[a,b]] for a,b in((0,1),(1,2),(2,3),(3,0))]); E=np.unique(np.sort(E,1),axis=0); deg=np.bincount(E.ravel(),minlength=n)[:,None]
    nearj=np.min([np.linalg.norm(V1-FJ[i][j],axis=1) for i in range(5) for j in range(3)],0); wj=np.exp(-(nearj/.011)**2)[:,None]*.6
    for _ in range(4): a=np.zeros_like(out); np.add.at(a,E[:,0],out[E[:,1]]); np.add.at(a,E[:,1],out[E[:,0]]); out=out+(a/np.maximum(deg,1)-out)*wj*.5
    # αντιβράχιο: ακολουθεί τον άξονα
    t=(out-J0)@d; uv=f.T[qt]
    return out,q,uv,t
if __name__=='__main__':
    os.makedirs(SRC,exist_ok=True); B=BODY; C=B[Q].mean(1); s=np.sign(C[:,2]); out={}
    t=np.array([(c-SH(1 if x>=0 else -1))@AD(1 if x>=0 else -1) for c,x in zip(C,s)]); arm=(np.abs(C[:,2])>.15)&(C[:,1]>.95)&(t>-.09); head=C[:,1]>1.60
    out['col']=B; out['colq']=Q[(~head)&~((t>.50)&arm)]
    def garment(m,off,smooth,ns=1):
        q=Q[m]; ids,inv=np.unique(q,return_inverse=True); q=inv.reshape(q.shape); V=B[ids]; n=f.normals(V,q); E=np.concatenate([q[:,[a,b]] for a,b in((0,1),(1,2),(2,3),(3,0))]); Es=np.sort(E,1); U,c=np.unique(Es,axis=0,return_counts=True); bd=np.zeros(len(V),bool); bd[U[c==1].ravel()]=True; deg=np.bincount(U.ravel(),minlength=len(V))[:,None]; X=V+n*off
        for _ in range(smooth): a=np.zeros_like(X); np.add.at(a,U[:,0],X[U[:,1]]); np.add.at(a,U[:,1],X[U[:,0]]); L=a/np.maximum(deg,1)-X; L[bd]*=0; X=X+L*.5; d=((X-V)*n).sum(1); X=X+n*np.maximum(off*.8-d,0)[:,None]
        pos,q2,_=f.cc(X,q,f.T,QT[m]); return dict(V=pos(X),q=q2,V0=X,q0=q,bd=bd)
    torso=(C[:,1]>.985)&(C[:,1]<1.525)&(np.abs(C[:,2])<.30); inside=np.zeros(len(C),bool)
    for nm,off in(('top',.012),): 
        g=garment((torso|arm)&(t<.515)&(C[:,1]>.985)&(C[:,1]<1.528)&(~head),off,10); [out.__setitem__(nm+k,v) for k,v in g.items()]
    legs=(C[:,1]<1.02)&(C[:,1]>.30)&~arm&(np.abs(C[:,2])<.30)
    for nm,off in(('trA',.012),('trB',.026)): g=garment(legs,off,14); [out.__setitem__(nm+k,v) for k,v in g.items()]
    np.savez(SRC+'in.npz',**out); print({k:v.shape for k,v in out.items()})
