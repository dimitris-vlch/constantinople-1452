"""python3 houses.py : πρότυπα σπιτιών (κοντινά + μακρινά) σε μέτρα -> web/data/houses_t.bin/json"""
import math,json,numpy as np,mesh
from mesh import flatten,pack,K,MID,W
I4=np.eye(4); WOOD=(.26,.17,.10); STONE=(.52,.46,.37); WH=(1,1,1)
class G_:
    def __init__(s): s.G=[]
    def add(s,v,f,mat,col=WH,smooth=False,fuv=None,ang=0): M=I4.copy(); M[0,0]=math.cos(ang); M[1,0]=math.sin(ang); s.G.append((np.asarray(v,float)/K,f,mat,tuple(col)+(1,),smooth,fuv,M,None))
    def box(s,o,ux,uy,uz,mat,col=WH,faces=(0,1,2,3,4,5)):
        o,ux,uy,uz=(np.asarray(q,float) for q in(o,ux,uy,uz)); v=[o,o+ux,o+ux+uy,o+uy]; v+=[q+uz for q in v]; F=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]; s.add(v,[F[i] for i in faces],mat,col)
    def abox(s,x0,x1,y0,y1,z0,z1,mat,col=WH,faces=(0,1,2,3,4,5)): s.box((x0,y0,z0),(x1-x0,0,0),(0,y1-y0,0),(0,0,z1-z0),mat,col,faces)
def jw(r,c=WOOD,a=.18): q=1+r.uniform(-a,a); return tuple(x*q for x in c)
def face(g,r,o,u,n,w,z0,z1,ops,mat,lod,shut):
    """τοίχος με ανοίγματα· ops: (u0,u1,za,zb,kind)"""
    o,u,n=(np.asarray(q,float) for q in(o,u,n)); up=np.array([0,0,1.]); P=lambda a,z,d=0:o+u*a+up*z-n*d
    U=sorted({0,w,*[q for p in ops for q in p[:2]]}); V=sorted({z0,z1,*[q for p in ops for q in p[2:4]]})
    if lod:
        g.add([P(0,z0),P(w,z0),P(w,z1),P(0,z1)],[(0,1,2,3)],mat)
        for a,b,c,d,k in ops: g.add([P(a,c,-.03),P(b,c,-.03),P(b,d,-.03),P(a,d,-.03)],[(0,1,2,3)],'door' if k=='door' else 'dark',(.30,.19,.11) if k=='door' else (.05,.045,.04))
        return
    for i in range(len(U)-1):
        for j in range(len(V)-1):
            cu,cv=(U[i]+U[i+1])/2,(V[j]+V[j+1])/2
            if any(a<cu<b and c<cv<d for a,b,c,d,k in ops): continue
            g.add([P(U[i],V[j]),P(U[i+1],V[j]),P(U[i+1],V[j+1]),P(U[i],V[j+1])],[(0,1,2,3)],mat)
    for a,b,c,d,k in ops:
        D=.30 if k!='door' else .22; vf=[P(a,c),P(b,c),P(b,d),P(a,d),P(a,c,D),P(b,c,D),P(b,d,D),P(a,d,D)]; g.add(vf,[(1,0,4,5),(2,1,5,6),(3,2,6,7),(0,3,7,4)],mat)
        wd=b-a; lc=jw(r); g.box(P(a-.18,d-.02,-.05),u*(wd+.36),-n*.3,up*.17,'wood',lc)
        if k=='door':
            g.add([P(a,c,D-.02),P(b,c,D-.02),P(b,d,D-.02),P(a,d,D-.02)],[(0,1,2,3)],'door',jw(r,(.33,.21,.12)),fuv=[[(0,0),(wd,0),(wd,d-c),(0,d-c)]])
            for q in(.35,1.05,1.75): g.box(P(a+.03,c+q,D-.03),u*(wd-.06),n*.035,up*.1,'wood',jw(r,(.2,.13,.08)))
            g.box(P(b-.2,c+1.0,D-.02),u*.05,n*.08,up*.14,'iron',(.1,.09,.08))
            for q in range(3): g.box(P(a-.25,c-.17*(q+1),0),u*(wd+.5),n*(.35*(q+1)),up*.17,'stone',STONE)
            g.box(P(a-.13,c,-.03),u*.13,-n*.12,up*(d-c),'wood',lc); g.box(P(b,c,-.03),u*.13,-n*.12,up*(d-c),'wood',lc)
        else:
            g.add([P(a,c,D),P(b,c,D),P(b,d,D),P(a,d,D)],[(0,1,2,3)],'dark',(.035,.03,.026)); g.box(P(a-.1,c-.08,-.09),u*(wd+.2),-n*.34,up*.08,'stone',STONE)
            m=r.random()
            if m<.55:   # καφασωτό
                for q in range(1,4): g.box(P(a+wd*q/4-.014,c,.15),u*.028,-n*.028,up*(d-c),'wood',lc)
                for q in range(1,5): g.box(P(a,c+(d-c)*q/5-.014,.14),u*wd,-n*.028,up*.028,'wood',lc)
            if shut:
                sc=jw(r,shut,.12)
                for sd in(0,1):
                    th=r.uniform(.08,.5) if r.random()<.75 else r.uniform(1.0,1.9)
                    if m>.9: th=math.pi-.02
                    h0=P(a,c+.01,-.03) if sd==0 else P(b,c+.01,-.03); dr=(-u if sd==0 else u)*math.cos(th)+n*math.sin(th); nn=np.cross(dr,up)
                    g.box(h0,dr*(wd/2-.01),nn*.04,up*(d-c-.02),'door',sc)
                    for q in(.14,.78): g.box(h0+up*(d-c)*q+nn*.04,dr*(wd/2-.03),nn*.025,up*.07,'wood',sc); g.box(h0+up*(d-c)*q-nn*.025,dr*(wd/2-.03),nn*.025,up*.07,'wood',sc)
def halfcyl(g,p,d,r,l,up,mat,col,n=4,cap=True):
    d=np.asarray(d,float); s=np.cross(d,up); s/=np.linalg.norm(s); a=np.linspace(0,math.pi,n+1); R=[s*math.cos(t)*r+np.asarray(up)*math.sin(t)*r for t in a]; v=[np.asarray(p)+q for q in R]+[np.asarray(p)+d*l+q for q in R]; m=n+1
    f=[(i,i+1,m+i+1,m+i) for i in range(n)]; sl=[(0,0)]; g.add(v,f,mat,col,True,fuv=[[(.02+.04*i,0),(.02+.04*(i+1),0),(.02+.04*(i+1),l),(.02+.04*i,l)] for i in range(n)])
    if cap: g.add(v[m:],[tuple(range(m))],'dark',(.12,.07,.05))
def roof(g,r,x0,x1,y0,y1,z,h,kind,lod,wallmat):
    ov=.48; ym=(y0+y1)/2; hw=(y1-y0)/2; sl=h/hw; X0,X1=x0-ov,x1+ov; Y0,Y1=y0-ov,y1+ov; ze=z-ov*sl; zr=z+h; th=.13; tc=WH
    q=min(hw+ov,(X1-X0)/2-.3) if kind=='hip' else 0; A,B=np.array([X0+q,ym,zr]),np.array([X1-q,ym,zr]); c=[np.array(p) for p in((X0,Y0,ze),(X1,Y0,ze),(X1,Y1,ze),(X0,Y1,ze))]
    faces=[(c[0],c[1],B,A),(c[2],c[3],A,B)]+([(c[1],c[2],B),(c[3],c[0],A)] if kind=='hip' else [])
    for f in faces:
        g.add(f,[tuple(range(len(f)))],'tile',tc)
        if not lod: g.add([p-np.array([0,0,th]) for p in f],[tuple(range(len(f)))[::-1]],'wood',(.20,.13,.08))
    if kind=='gable':
        for xx in(x0,x1): g.add([(xx,y0,z),(xx,y1,z),(xx,ym,zr-.1)],[(0,1,2)],wallmat)
    if lod: return
    dn=np.array([0,0,th]); L=[(c[0],c[1]),(c[2],c[3])]+([(c[1],c[2]),(c[3],c[0])] if kind=='hip' else [])
    for a,b in L: g.add([a-dn,b-dn,b,a],[(0,1,2,3)],'wood',(.24,.15,.09))
    if kind=='gable':
        for xx,s in((X0,-1),(X1,1)):
            for a,yy in((c[0],Y0),(c[3],Y1)):
                p=np.array([xx,yy,ze]); t=np.array([xx,ym,zr]); g.add([p-dn*1.6,t-dn*1.6,t+dn*.25,p+dn*.25],[(0,1,2,3)],'wood',(.24,.15,.09))
    for a,b in L:   # άκρες κεραμιδιών
        e=b-a; l=np.linalg.norm(e); e/=l; out=np.cross(e,[0,0,1.]); n=int(l/.2); s=math.hypot(1,sl); d=(out-np.array([0,0,sl]))/s; up=np.cross(e,d); up=up if up[2]>0 else -up
        for i in range(n):
            j=r.uniform(-.02,.02); cc=r.uniform(.75,1.12); halfcyl(g,a+e*((i+.5)*l/n)-d*(.36)+up*.012,d,.082,.43+j,up,'tile',(cc,cc*r.uniform(.9,1.04),cc*r.uniform(.85,1.05)),3)
        m=int((l-2*ov)/.62)
        for i in range(m+1): p=a+e*(ov+(l-2*ov)*i/max(m,1)-.045)-d*(ov+.1)*s*.0-out*(ov+.12)+np.array([0,0,(ov+.12)*sl-th-.13]); g.box(p,e*.09,d*(ov*s*.93),up*.12,'wood',jw(r))
    ln=[(A,B)]+([(c[0],A),(c[3],A),(c[1],B),(c[2],B)] if kind=='hip' else [])
    for a,b in ln:
        e=b-a; l=np.linalg.norm(e)
        if l<.3: continue
        e/=l; n=max(1,int(l/.42)); up=np.cross(np.cross(e,[0,0,1.]),e); up/=np.linalg.norm(up)
        for i in range(n): cc=r.uniform(.72,1.05); halfcyl(g,a+e*(l*i/n)+up*(.0+.018*(i%2)),e,.135,l/n+.05,up,'tile',(cc,cc*.97,cc*.95),4,False)
def house(L,Wd,fl,kind,style,seed,lod):
    r=np.random.default_rng(seed); g=G_(); x0,x1,y0,y1=-L/2,L/2,-Wd/2,Wd/2; top=3.1*fl+1.1; mats=[('rubble','hplaster'),('hplaster','hplaster'),('byz','byz'),('byz','hplaster')][style]; shut=[(.28,.19,.12),(.17,.24,.22),(.32,.14,.09),(.30,.24,.16)][seed%4]
    g.abox(x0-.06,x1+.06,y0-.06,y1+.06,-9,.32,'rubble' if style!=2 else 'byz',(.92,.9,.88),(1,2,3,4,5)); jet=fl>1 and seed%3!=0; z=0
    for f in range(fl):
        zt=z+3.1 if f<fl-1 else top; Y0=y0-(.55 if jet and f>0 else 0); m=mats[0] if f==0 else mats[1]
        for si,(o,u,n,w) in enumerate((((x0,Y0,0),(1,0,0),(0,-1,0),L),((x1,Y0,0),(0,1,0),(1,0,0),y1-Y0),((x1,y1,0),(-1,0,0),(0,1,0),L),((x0,y1,0),(0,-1,0),(-1,0,0),y1-Y0))):
            ops=[]; nw=(3 if si%2==0 else 2); dr=si==0 and f==0 or (si==2 and f==0 and seed%2)
            for k in range(nw):
                c=w*(k+.5)/nw+r.uniform(-.15,.15)
                if dr and k==1: ops.append((c-.6,c+.6,.32,2.45,'door')); continue
                if r.random()<(.45 if f==0 else .78): ww=r.uniform(.38,.5) if f==0 else r.uniform(.42,.58); zb=z+(1.35 if f==0 else 1.0); ops.append((c-ww,c+ww,zb,zb+(1.0 if f==0 else 1.35),'win'))
            r2=np.random.default_rng(seed*31+f*7+si); face(g,r2,o,u,n,w,z,zt,ops,m,lod,shut if r2.random()<.85 else None)
        if jet and f==1:
            if lod: g.add([(x0,Y0,z),(x1,Y0,z),(x1,y0,z),(x0,y0,z)],[(0,3,2,1)],'wood',WOOD)
            else:
                g.abox(x0-.03,x1+.03,Y0-.04,y0,z-.02,z+.16,'wood',WOOD); n=int(L/.7)
                for i in range(n+1): xx=x0+.08+(L-.16)*i/n; g.abox(xx-.07,xx+.07,Y0-.12,y0+.02,z-.2,z-.01,'wood',jw(r))
                for xx in(x0+.1,(x0+x1)/2,x1-.1): g.box((xx-.06,y0,z-1.0),(.12,0,0),(0,-.5,.8),(0,-.02,.12),'wood',WOOD)
        if not lod and m=='hplaster' and f>0 and seed%2==0:   # ξυλοδεσιά
            for xx in(x0,x1): 
                for yy in(Y0,y1): g.abox(xx-.09,xx+.09,yy-.09,yy+.09,z,zt,'wood',WOOD,(2,3,4,5))
            for yy,s in((Y0,-1),(y1,1)): g.abox(x0,x1,min(yy,yy+s*.05),max(yy,yy+s*.05),zt-.2,zt-.03,'wood',WOOD); g.abox(x0,x1,min(yy,yy+s*.05),max(yy,yy+s*.05),z,z+.15,'wood',WOOD)
        z=zt
    Y0=y0-(.55 if jet else 0); roof(g,r,x0,x1,Y0,y1,top,1.75 if kind=='gable' else 1.6,kind,lod,mats[1])
    if seed%5<3:
        cx=x0+L*.24; cy=Y0+(y1-Y0)*.3; zc=top+.4; g.abox(cx-.3,cx+.3,cy-.26,cy+.26,zc,zc+1.7,'brick',(.55,.35,.26),(2,3,4,5)); g.abox(cx-.36,cx+.36,cy-.32,cy+.32,zc+1.7,zc+1.8,'stone',STONE)
        if not lod: g.box((cx-.3,cy-.06,zc+1.8),(.12,0,0),(0,.12,0),(.18,0,.3),'tile',(.7,.6,.55)); g.box((cx+.18,cy-.06,zc+1.8),(.12,0,0),(0,.12,0),(-.18,0,.3),'tile',(.7,.6,.55))
    return g
def ruin(L,Wd,seed,lod):
    r=np.random.default_rng(seed); g=G_(); t=.45
    for (o,u,n,w) in(((-L/2,-Wd/2),(1,0),(0,1),L),((-L/2,Wd/2-t),(1,0),(0,1),L),((-L/2,-Wd/2),(0,1),(1,0),Wd),((L/2-t,-Wd/2),(0,1),(1,0),Wd)):
        k=5 if lod else 14; h=1.6
        for i in range(k): h=np.clip(h+r.uniform(-.8,.8),.3,3.4); g.box((o[0]+u[0]*w*i/k,o[1]+u[1]*w*i/k,-9),(u[0]*w/k,u[1]*w/k,0),(n[0]*t,n[1]*t,0),(0,0,9+h),'rubble',(.85,.82,.78),(1,2,3,4,5))
    return g
def main():
    man=[];off=0
    with open(W+'houses_t.bin','wb') as f:
        T=[(fl,kind,st) for fl in(1,2,3) for kind in('gable','hip') for st in range(4)]
        for i,(fl,kind,st) in enumerate(T+[('ruin',0,0)]):
            L,Wd=(8.6,5.8); e=dict(fl=fl if fl!='ruin' else 0,kind=kind,L=L,W=Wd,h=3.1*fl+1.1 if fl!='ruin' else 1,lod=[])
            for lod in(0,1):
                g=ruin(L,Wd,9,lod) if fl=='ruin' else house(L,Wd,fl,kind,st,i+1,lod); vb,ib=pack(list(flatten(g.G).values())); b=vb.tobytes()+ib.tobytes(); f.write(b); e['lod'].append(dict(o=off,v=len(vb),i=len(ib))); off+=len(b)
            man.append(e)
    json.dump(man,open(W+'houses_t.json','w')); print([(e['lod'][0]['i']//3,e['lod'][1]['i']//3) for e in man],off/1e6,'MB')
main()
