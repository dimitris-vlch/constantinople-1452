"""python3 mesh.py : γεωμετρία πόλης ανά τετράγωνο, συγκρούσεις, σπίτια, δέντρα, πλοία"""
import sys,os,pickle,math,json,time,numpy as np
T=os.path.dirname(os.path.abspath(__file__)); R=os.path.dirname(os.path.dirname(T)); sys.path.insert(0,R); sys.dont_write_bytecode=True
C=pickle.load(open(T+'/city.pkl','rb')); K=C['K']; MID=C['MID']; W=T+'/../web/data/'; tz=np.load(T+'/terrain.npz'); Z=tz['Z']; X0,Y0,ST=-36.,-34.,.05
def ground(x,y):
    fx=np.clip((x-X0)/ST,0,Z.shape[1]-1.001); fy=np.clip((y-Y0)/ST,0,Z.shape[0]-1.001); i,j=fx.astype(int),fy.astype(int); a,b=fx-i,fy-j
    return (Z[j,i]*(1-a)+Z[j,i+1]*a)*(1-b)+(Z[j+1,i]*(1-a)+Z[j+1,i+1]*a)*b
t0=time.time()
def flatten(G):
    """λίστα adds -> dict μέγεθος έδρας -> (co,nrm,uv,col,mid)"""
    out={}; 
    byn={}; Vs=[]; n=0
    for gi,(V,faces,mat,col,smooth,fuv,M,_) in enumerate(G):
        Vs.append(V); ax=math.atan2(M[1,0],M[0,0])
        for k,f in enumerate(faces): byn.setdefault(len(f),[]).append(([i+n for i in f],MID[mat],col[:3],smooth,ax,fuv[k] if fuv is not None else None))
        n+=len(V)
    V=np.vstack(Vs)*K; VN=np.zeros_like(V); tmp=[]
    for m,L in byn.items():
        I=np.array([l[0] for l in L]); co=V[I]; nr=np.zeros((len(I),3))
        for a in range(m): p,q=co[:,a],co[:,(a+1)%m]; nr+=np.cross(p,q)
        c0=co-co[:,:1]; nr=sum(np.cross(c0[:,a],c0[:,a+1]) for a in range(1,m-1)); ar=np.linalg.norm(nr,axis=1); ok=ar>1e-7; sm=np.array([l[3] for l in L])
        for a in range(m): np.add.at(VN,I[sm&ok][:,a],nr[sm&ok]) if (sm&ok).any() else None
        tmp.append((m,L,I,co,nr/np.maximum(ar,1e-12)[:,None],sm,ok))
    VN/=np.maximum(np.linalg.norm(VN,axis=1),1e-12)[:,None]
    for m,L,I,co,nf,sm,ok in tmp:
        N=np.repeat(nf[:,None],m,1); N[sm]=VN[I[sm]]
        ax=np.array([l[4] for l in L]); hor=np.abs(nf[:,2])>.96; t=np.stack([-nf[:,1],nf[:,0],0*ax],1); t/=np.maximum(np.linalg.norm(t,axis=1),1e-9)[:,None]; t[hor]=np.stack([np.cos(ax),np.sin(ax),0*ax],1)[hor]; b=np.cross(nf,t)
        uv=np.stack([(co*t[:,None]).sum(-1),(co*b[:,None]).sum(-1)],-1)
        for i,l in enumerate(L):
            if l[5] is not None: uv[i]=l[5]
        out[m]=tuple(q[ok] for q in(co,N,uv,np.array([l[2] for l in L]),np.array([l[1] for l in L])))
    return out
def pack(parts):
    """parts: λίστα (co,N,uv,col,mid) με ίδιο ή διαφορετικό m -> vb,ib"""
    vb=[];ib=[];n=0
    dt=np.dtype([('p','<f4',3),('n','i1',4),('uv','<f4',2),('c','u1',4)])
    for co,N,uv,col,mid in parts:
        F,m=co.shape[:2]; a=np.zeros(F*m,dt); c=co.reshape(-1,3); a['p']=np.stack([c[:,0],c[:,2],-c[:,1]],1); q=N.reshape(-1,3); a['n'][:,:3]=np.round(np.stack([q[:,0],q[:,2],-q[:,1]],1)*127); a['uv']=uv.reshape(-1,2)
        a['c'][:,:3]=np.repeat(np.clip(np.sqrt(np.clip(col,0,1))*255,0,255).astype(np.uint8),m,0); a['c'][:,3]=np.repeat(mid,m); vb.append(a)
        base=np.arange(F)[:,None]*m+n; ib.append(np.concatenate([np.stack([base[:,0],base[:,0]+k,base[:,0]+k+1],1) for k in range(1,m-1)],0).ravel()); n+=F*m
    return np.concatenate(vb),np.concatenate(ib).astype('<u4')
if __name__=='__main__':
    CS=5.0; cells={}; solid=[]; ships={}
    for name,G in C['ALL'].items():
        if name in('Δρόμοι','Σπίτια'): continue
        fl=flatten(G)
        if name in {s[1].split('.')[0] for s in C['SHIPS']} or name in('Δρόμων','Δρόμων αραγμένος','Κόκκα','Κόκκα αραγμένη','Βάρκα'): ships[name]=list(fl.values()); continue
        for m,(co,N,uv,col,mid) in fl.items():
            c=co.mean(1); key=(np.floor(c[:,0]/K/CS).astype(int)*1000+np.floor(c[:,1]/K/CS).astype(int))
            for k in np.unique(key): q=key==k; cells.setdefault(int(k),[]).append((co[q],N[q],uv[q],col[q],mid[q]))
            # τομή στο ύψος του καβαλάρη
            s=(mid!=MID['water'])&(mid!=MID['glass'])&(mid!=MID['leaf']); cs=co[s]
            if len(cs): solid.append((m,cs))
    # --- δάπεδα που πατιούνται (πλατείες, σκαλιά, εξέδρες, γεφύρια) και τοίχοι σε στάθμες ανά 25 εκ.
    LV=.25; FT=[]; tri=[cs[:,[0,a,a+1]] for m,cs in solid for a in range(1,m-1)]; T3=np.concatenate(tri); n=np.cross(T3[:,1]-T3[:,0],T3[:,2]-T3[:,0]); ar=np.linalg.norm(n,axis=1); T3,n,ar=T3[ar>1e-5],n[ar>1e-5],ar[ar>1e-5]
    c=T3.mean(1); h=T3[...,2].min(1)-ground(c[:,0]/K,c[:,1]/K)*K; F=T3[(np.abs(n[:,2])/ar>.6)&(ar>.03)&(h<9)&(T3[...,2].max(1)>-.5)]
    # κελιά 1 μ. γύρω από κάθε δάπεδο: ποιες στάθμες τοίχων έχουν νόημα εκεί
    ok=set()
    for t in F:
        a,b=t.min(0),t.max(0); X=np.arange(int(np.floor(a[0]))-1,int(np.floor(b[0]))+2); Y=np.arange(int(np.floor(a[1]))-1,int(np.floor(b[1]))+2); L=range(int(np.ceil((a[2]+.3)/LV)),int(np.floor((b[2]+1.35)/LV))+1)
        if len(X)*len(Y)>9:   # μεγάλη έδρα: μόνο κελιά κοντά στο τρίγωνο
            gx,gy=[q.ravel()+.5 for q in np.meshgrid(X,Y)]; p=t[:,:2]; s_=np.sign((p[1,0]-p[0,0])*(p[2,1]-p[0,1])-(p[1,1]-p[0,1])*(p[2,0]-p[0,0])); q=np.ones(len(gx),bool)
            for u,v in((0,1),(1,2),(2,0)): e=p[v]-p[u]; q&=s_*(e[0]*(gy-p[u,1])-e[1]*(gx-p[u,0]))>-1.6*np.hypot(*e)
            cl_=zip((gx[q]-.5).astype(int).tolist(),(gy[q]-.5).astype(int).tolist())
        else: cl_=[(x,y) for x in X.tolist() for y in Y.tolist()]
        for x,y in cl_:
            for l in L: ok.add((x,y,l))
    lo,hi=T3[...,2].min(1),T3[...,2].max(1); st=np.abs(n[:,2])/ar<=.985; T4,lo,hi=T3[st],lo[st],hi[st]; g=ground(T4[...,0]/K,T4[...,1]/K)*K; q=(lo<g.max(1)+10)&(hi>g.min(1)+.2)&(hi>.2); T4,lo,hi=T4[q],lo[q],hi[q]
    out=[]
    for l in range(int(np.floor(max(lo.min(),0)/LV)),int(np.ceil(hi.max()/LV))+1):
        z=l*LV+.003; q=(lo<z)&(hi>z)
        if not q.any(): continue
        t=T4[q]; d=t[...,2]-z; E=[]; M=[]
        for u,v in((0,1),(1,2),(2,0)):
            x=(d[:,u]<0)!=(d[:,v]<0); w=d[:,u]/np.where(x,d[:,u]-d[:,v],1); E.append(t[:,u,:2]+(t[:,v,:2]-t[:,u,:2])*w[:,None]); M.append(x)
        M=np.array(M).T; E=np.stack(E,1); o=np.argsort(~M,1,kind='stable')[:,:2]; r=np.arange(len(o)); A,B=E[r,o[:,0]],E[r,o[:,1]]
        keep=np.hypot(*(B-A).T)>.10; A,B=A[keep],B[keep]; use=np.zeros(len(A),bool)
        for w in(0,.25,.5,.75,1):
            P=A+(B-A)*w; e=z-ground(P[:,0]/K,P[:,1]/K)*K; use|=(e>.3)&(e<1.35); fx=np.floor(P).astype(int).tolist(); use|=np.array([(x,y,l) in ok for x,y in fx],bool)
        A,B=A[use],B[use]; out.append(np.stack([A[:,0],-A[:,1],B[:,0],-B[:,1],np.full(len(A),float(l))],1))
    S=np.unique(np.round(np.vstack(out),2),axis=0); S.astype('<f4').tofile(W+'segs.bin'); f=np.stack([F[...,0],F[...,2],-F[...,1]],-1); f.reshape(-1,9).astype('<f4').tofile(W+'floors.bin'); print('segments',len(S),'floors',len(F))
    man=dict(cells=[]); off=0
    with open(W+'city.bin','wb') as f:
        def emit(parts,key):
            global off
            vb,ib=pack(parts); b=vb.tobytes()+ib.tobytes(); f.write(b); r=dict(k=key,o=off,v=len(vb),i=len(ib)); off+=len(b); return r
        for k,p in sorted(cells.items()): man['cells'].append(emit(p,k))
        man['ships']={k:emit(p,k) for k,p in ships.items()}
    man['shipInst']=[(s[1].split('.')[0] if s[1].split('.')[0] in ships else s[0][:-3],[s[2][0]*K,s[2][2]*K,-s[2][1]*K],s[3][2],s[4][0]) for s in C['SHIPS']]
    print('cells',len(cells),'verts',sum(c['v'] for c in man['cells']),'tris',sum(c['i'] for c in man['cells'])//3,off/1e6,'MB')
    # σπίτια
    H=[]
    for x,y,z,a,L,Wd,fl,h,ru,w,r in C['HL']:
        c,s=math.cos(a),math.sin(a); g=[float(ground(np.array(x+c*u*L/2-s*v*Wd/2),np.array(y+s*u*L/2+c*v*Wd/2))) for u in(-1,1) for v in(-1,1)]; gc=float(ground(np.array(x),np.array(y)))
        z=max(gc,sorted(g)[2]); H.append([x*K,z*K,-y*K,a,L*K,Wd*K,fl,h*K,int(ru),*[math.sqrt(q) for q in w],*[math.sqrt(q) for q in r],min(g)*K])
    np.array(H,'<f4').tofile(W+'houses.bin')
    # δέντρα: είδος, θέση, κλίμακα, στροφή, χρώμα
    Tq=[]; NZ=[]
    for k,(n,p,s,r,c) in enumerate(C['SC']):
        ok=(np.abs(p[:,0]-2)<37.9)&(p[:,1]>-33.9)&(p[:,1]<65.9); road=np.zeros(len(p)); 
        i=np.clip(((p[:,0]-X0)/ST).round().astype(int),0,Z.shape[1]-1); j=np.clip(((p[:,1]-Y0)/ST).round().astype(int),0,Z.shape[0]-1); bad=ok&((tz['road'][j,i]<.05)|(tz['sd'][j,i]<.1))
        h=np.where(ok,ground(p[:,0],p[:,1]),p[:,2]+.02); q=~bad; Tq.append(np.stack([np.full(len(p),k),p[:,0]*K,h*K,-p[:,1]*K,s*K,r,*c.T],1)[q])
    Tq=np.vstack(Tq); Tq.astype('<f4').tofile(W+'trees.bin'); print('trees',len(Tq))
    # μακρινό έδαφος
    xs,ys,Zf,at=C['GR']['Έδαφος']; Zf=Zf.reshape(len(ys),len(xs)); X,Y=np.meshgrid(xs,ys); inn=(X>-35.9)&(X<39.9)&(Y>-33.9)&(Y<65.9); zz=np.where(inn,Zf-.6,Zf); st=4
    ii=np.unique(np.r_[np.arange(0,len(xs)),0]); q=lambda v,a,b:[k for k in range(len(v)) if v[k]<a-.01 or v[k]>b+.01 or k%6==0]
    ix,iy=q(xs,-36.2,40.2),q(ys,-34.2,66.2); X,Y,zz,inn=(a[np.ix_(iy,ix)] for a in(X,Y,zz,inn)); col=at['Col'].reshape(len(ys),len(xs),3)[np.ix_(iy,ix)]; nx,ny=len(ix),len(iy)
    I=np.arange(nx*ny).reshape(ny,nx); Q=np.stack([I[:-1,:-1],I[:-1,1:],I[1:,1:],I[1:,:-1]],-1).reshape(-1,4); Q=Q[~inn.ravel()[Q].all(1)]; ib=np.concatenate([Q[:,[0,1,2]],Q[:,[0,2,3]]]).astype('<u4'); vb=np.stack([X.ravel()*K,zz.ravel()*K,-Y.ravel()*K,*np.sqrt(np.clip(col.reshape(-1,3),0,1)).T],1).astype('<f4')
    open(W+'far.bin','wb').write(vb.tobytes()+ib.tobytes()); man['far']=dict(v=len(vb),i=len(ib)); print('far',len(vb),len(ib)//3)
    g=lambda p:[p[0]*K,float(ground(np.array(p[0]),np.array(p[1])))*K,-p[1]*K]
    man['labels']=[(l[0],g((l[1],l[2]))) for l in C['LAB']]; man['gates']=[(*g(q),q[2]) for q in C['GATES']+C['SEAG']]; man['roads']=[[(round(p[0]*K,1),round(-p[1]*K,1)) for p in L[::6]] for L in C['ROADS']]; man['MID']=MID; hip=C['hip']; man['hippo']=[*g(hip[0]),hip[1]]
    json.dump(man,open(W+'city.json','w'),ensure_ascii=False); print('DONE',round(time.time()-t0,1))
