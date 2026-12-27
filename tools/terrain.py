"""python3 terrain.py : υψόμετρα + χάρτες εδάφους από το city.pkl"""
import sys,os,pickle,math,time,numpy as np
from multiprocessing import Pool
T=os.path.dirname(os.path.abspath(__file__)); R=os.path.dirname(os.path.dirname(T)); sys.path.insert(0,R); sys.dont_write_bytecode=True
import geo
C=pickle.load(open(T+'/city.pkl','rb')); geo.PADS[:]=C['PADS']
X0,X1,Y0,Y1,ST=-36.,40.,-34.,66.,.05
xs=np.arange(round((X1-X0)/ST)+1)*ST+X0; ys=np.arange(round((Y1-Y0)/ST)+1)*ST+Y0
def row(j):
    P=np.stack([np.tile(xs,len(j)),np.repeat(ys[j],len(xs))],1); sd=geo.signed(P); return geo.H(P,sd).astype(np.float32),sd.astype(np.float32),geo.inside(P,geo.CITY_POLY)|geo.inside(P,geo.GALATA_POLY)
def sst(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def splat(D,pts,rad,val=None,V=None):   # ελάχιστη απόσταση από σημεία
    n=int(rad/ST)+1
    for k,p in enumerate(pts):
        i=int((p[0]-X0)/ST); j=int((p[1]-Y0)/ST); a,b=max(i-n,0),min(i+n+2,len(xs)); c,d=max(j-n,0),min(j+n+2,len(ys))
        if a>=b or c>=d: continue
        q=np.hypot(xs[a:b][None]-p[0],ys[c:d][:,None]-p[1]); S=D[c:d,a:b]; m=q<S; S[m]=q[m]
        if V is not None: V[c:d,a:b][m]=val[k]
def blur(A,s):
    fy=np.exp(-2*(math.pi*s*np.fft.fftfreq(A.shape[0],ST))**2)[:,None]; fx=np.exp(-2*(math.pi*s*np.fft.rfftfreq(A.shape[1],ST))**2)[None]; return np.fft.irfft2(np.fft.rfft2(A)*fy*fx,A.shape).astype(np.float32)
if __name__=='__main__':
    t0=time.time(); sh=(len(ys),len(xs))
    with Pool(8) as p: r=p.map(row,np.array_split(np.arange(len(ys)),160))
    Z,sd,urbin=(np.concatenate([q[k] for q in r]).reshape(sh) for k in range(3)); print('H',round(time.time()-t0,1),Z.min(),Z.max())
    X,Y=np.meshgrid(xs,ys)
    # δρόμοι: ομαλή διατομή
    Dr=np.full(sh,.6,np.float32); Vr=np.zeros(sh,np.float32)
    for L in C['ROADS']:
        L=geo.resample(L,.04); h=geo.H(L); k=np.ones(25)/25; h=np.convolve(np.pad(h,12,mode='edge'),k,'valid'); splat(Dr,L,.45,h,Vr)
    w=1-sst(.08,.26,Dr); Z=Z*(1-w)+Vr*w
    # ιππόδρομος
    (hx,hy),ha,hz=C['hip']; s=.0165; u=((X-hx)*math.cos(ha)+(Y-hy)*math.sin(ha))/s; v=(-(X-hx)*math.sin(ha)+(Y-hy)*math.cos(ha))/s
    d=np.where(u>150,np.hypot(u-150,v),np.maximum(np.abs(v),np.where(u<-150,-150-u+37,0))); w=1-sst(39,62,d); Z=Z*(1-w)+(hz+.009)*w; track=d<37
    # τάφρος
    Rm,Nm,g=C['MOAT']['R'],C['MOAT']['N'],C['MOAT']['g']; m=np.zeros(sh,bool); q=np.full(sh,9.,np.float32); splat(q,Rm+Nm*1.25,.8); I=np.argwhere(q<.62)
    P=np.stack([xs[I[:,1]],ys[I[:,0]]],1); near=np.concatenate([np.argmin(((c[:,None]-(Rm+Nm*1.25)[None])**2).sum(-1),1) for c in np.array_split(P,40)])
    o=((P-Rm[near])*Nm[near]).sum(1); wb=sst(.88,1.02,o)*(1-sst(1.52,1.72,o)); cv=sst(1.085,1.135,o)*(1-sst(1.405,1.455,o))
    for bx,by,nx,ny,a in C['BR']:
        al=np.abs((P[:,0]-bx)*math.cos(a)+(P[:,1]-by)*math.sin(a)); f=np.hypot(P[:,0]-bx,P[:,1]-by)<2; cv=np.where(f,cv*sst(.115,.155,al),cv)
    ends=np.minimum(np.hypot(*(P-Rm[0]).T),np.hypot(*(P-Rm[-1]).T)); z=Z[I[:,0],I[:,1]]; z=z*(1-wb)+g[near]*wb-cv*.24; Z[I[:,0],I[:,1]]=z; moat=np.zeros(sh,np.float32); moat[I[:,0],I[:,1]]=cv
    # πυκνότητα σπιτιών, αποστάσεις
    F=np.zeros(sh,np.float32); Dw=np.full(sh,.4,np.float32)
    for x,y,zz,a,L,W,*_ in C['HL']:
        i=int((x-X0)/ST); j=int((y-Y0)/ST); s_=np.s_[max(j-10,0):j+11,max(i-10,0):i+11]; dx,dy=X[s_]-x,Y[s_]-y; p,q=np.abs(dx*math.cos(a)+dy*math.sin(a))-L/2,np.abs(-dx*math.sin(a)+dy*math.cos(a))-W/2
        e=np.hypot(np.maximum(p,0),np.maximum(q,0)); np.minimum(Dw[s_],e,out=Dw[s_]); F[s_]+=(e<=ST*.5)
    dens=blur(np.minimum(F,1),.35); urban=np.clip(dens*4.2,0,1)
    pl=np.full(sh,.6,np.float32); nm=[(l[1],l[2],r) for l,r in ((l,1.0) for l in C['LAB'] if any(k in l[0] for k in('Φόρος','Στήλη','Αγία Σοφία','Απόστολοι')))]
    for x,y,r in nm: r=2.75 if (x,y)==tuple(C['LAB'][0][1:3]) else 1.15 if 'x' else r; pl=np.minimum(pl,np.maximum(np.hypot(X-x,Y-y)-r*.8,0))
    road=np.minimum(Dr-.075,pl); road=np.where(track,.6,road)
    n1=geo.fbm(X*.12,Y*.12)*.5+.5; n3=geo.fbm(X*.035+3,Y*.035+8)*.5+.5
    field=np.where(urbin,0,np.clip((.56-n3)*6,0,1))*np.clip((sd-1.2),0,1); lush=np.clip((n3-.35)*2.2,0,1)*np.clip(1-urban,0,1)
    occ=np.clip(blur(np.minimum(F,1),.12)*1.3,0,1)
    u8=lambda a,hi:np.clip(a/hi*255,0,255).astype(np.uint8)
    from PIL import Image
    W=T+'/../web/data/'
    A=np.stack([u8(road+.1,.5),u8(np.where(track,1,urban),1),u8(sd+.2,2.2)],-1); B=np.stack([u8(np.minimum(Dw,.4),.4),u8(occ,1),u8(np.where(track,0,field),1)],-1); D=np.stack([u8(lush,1),u8(moat,1),u8(np.where(track,1,0),1)],-1)
    for n,a in(('splatA',A),('splatB',B),('splatC',D)): Image.fromarray(a).save(W+n+'.png')
    zm=Z*C['K']; lo,hi=float(zm.min()),float(zm.max()); ((zm-lo)/(hi-lo)*65535).round().astype('<u2').tofile(W+'height.bin')
    np.savez(T+'/terrain.npz',Z=Z,sd=sd,Dw=Dw,road=road,dens=dens); import json; json.dump(dict(x0=X0,y0=Y0,step=ST,nx=len(xs),ny=len(ys),lo=lo,hi=hi,K=C['K']),open(W+'terrain.json','w'))
    print('DONE',round(time.time()-t0,1),lo,hi)
