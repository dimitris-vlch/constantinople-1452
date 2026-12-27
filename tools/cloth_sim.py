"""Προσομοίωση υφασμάτων: blender -b --factory-startup -P tools/cloth_sim.py -- topA|topB|trA|trB|skK|skB|cape
Διαβάζει source_assets/cloth/in.npz (από body.py), γράφει source_assets/cloth/<όνομα>.npz"""
import bpy,sys,os,math,time,numpy as np
SRC=os.path.dirname(os.path.abspath(__file__))+'/../source_assets/cloth/'; name=sys.argv[sys.argv.index('--')+1]; D=np.load(SRC+'in.npz'); t0=time.time()
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
up=lambda V:np.c_[V[:,0],-V[:,2],V[:,1]]; dn=lambda V:np.c_[V[:,0],V[:,2],-V[:,1]]   # y πάνω <-> z πάνω
def obj(n,V,q):
    m=bpy.data.meshes.new(n); m.from_pydata(up(V).tolist(),[],[list(map(int,f)) for f in q]); m.update(); o=bpy.data.objects.new(n,m); bpy.context.collection.objects.link(o); return o
def normals(V,q):
    n=np.zeros_like(V); fn=np.cross(V[q[:,2]]-V[q[:,0]],V[q[:,3]]-V[q[:,1]])
    for i in range(4): np.add.at(n,q[:,i],fn)
    return n/(np.linalg.norm(n,axis=1)[:,None]+1e-12)
rng=np.random.default_rng(7); C=D['col']; cq=D['colq']; F=48; P=dict(shrink=-.08,mass=.25,bend=.4,tens=12,fric=12,q=9)
sst=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
if name[:3]=='top' or name[:2]=='tr':
    key='top' if name[:3]=='top' else name; V=D[key+'V'].copy(); q=D[key+'q']; bd=np.zeros(len(V),bool); E=np.sort(np.concatenate([q[:,[a,b]] for a,b in((0,1),(1,2),(2,3),(3,0))]),1); U,c=np.unique(E,axis=0,return_counts=True); bd[U[c==1].ravel()]=True
    n=normals(V,q); V=V+rng.normal(0,.0006,V.shape); pin=bd.astype(float)
    if name=='topB': V=V+n*.009*(1-bd)[:,None]; P.update(shrink=-.13,bend=.7)
    if name=='trA': P.update(shrink=-.09)
    if name=='trB': P.update(shrink=-.13,bend=.6)
    P['q']=6; F=32
    # ζώνη στη μέση κρατά το ύφασμα
    if name[:3]=='top': pin=np.maximum(pin,(V[:,1]<1.02)*(np.abs(V[:,2])<.2)*1.)
    else: pin=np.maximum(pin,(V[:,1]>.97)*1.)
elif name in('skK','skB'):
    n,r,y0,L,R0,R1,sl=(132,36,1.015,.70,(.128,.166),.47,.10) if name=='skK' else (120,24,1.0,.465,(.124,.162),.37,0)
    th=np.linspace(sl,2*math.pi-sl,n,endpoint=sl>0); V=[]
    for i in range(r):
        t=i/(r-1); w=.012*t*np.sin(th*11+.7)+.010*t*np.sin(th*17+2); a=R0[0]+(R1-R0[0])*t+w; b=R0[1]+(R1+.02-R0[1])*t+w; dy=L*t*math.sqrt(max(.05,1-((R1-R0[0])/L)**2)); V.append(np.stack([np.cos(th)*a,np.full(n,y0-dy),np.sin(th)*b],1))
    V=np.concatenate(V); e=n if sl==0 else n-1; q=np.array([[i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k] for i in range(r-1) for k in range(e)]); pin=np.zeros(len(V)); pin[:n]=1; P.update(shrink=0,mass=.35,bend=.25,fric=6); F=70
else:
    n,r=96,48; V=[]; # μανδύας: πιέτες στον ώμο, πέφτει στην πλάτη
    for i in range(r):
        t=i/(r-1); u=np.linspace(-1,1,n); half=.200+.14*t; am=.010+.020*t; x=-.015-.095*(1-u*u)*(1-t)-.135*sst(0,.13,t)-.06*t-am*np.cos(u*math.pi*8.5); y=1.545-.018*np.abs(u)**2-.02*sst(0,.13,t)-1.14*np.maximum(0,t-.07); V.append(np.stack([x,y,u*half],1))
    V=np.concatenate(V); q=np.array([[i*n+k,i*n+k+1,(i+1)*n+k+1,(i+1)*n+k] for i in range(r-1) for k in range(n-1)]); pin=np.zeros(len(V)); pin[:n]=1; P.update(shrink=0,mass=.4,bend=1.6,fric=5,q=7); F=64
    o_=C.copy(); nn=normals(C,cq); C=C+nn*np.where((C[:,1]>.95)&(np.abs(C[:,2])<.3),.030,.0)[:,None] # πάχος θώρακα
b=obj('body',C,cq); b.modifiers.new('c','COLLISION'); b.collision.thickness_outer=.004; b.collision.thickness_inner=.02; b.collision.cloth_friction=P['fric']; b.collision.use_culling=False
g=obj('cloth',V,q); vg=g.vertex_groups.new(name='pin')
for w in np.unique(pin): vg.add([int(i) for i in np.where(pin==w)[0]],float(w),'REPLACE')
m=g.modifiers.new('cl','CLOTH'); s=m.settings; s.quality=P['q']; s.mass=P['mass']*.1; s.air_damping=2; s.tension_stiffness=s.compression_stiffness=P['tens']; s.shear_stiffness=5; s.bending_stiffness=P['bend']*.1; s.tension_damping=s.compression_damping=5; s.bending_damping=.5; s.vertex_group_mass='pin'; s.shrink_min=P['shrink']; s.shrink_max=P['shrink']
c=m.collision_settings; c.use_collision=True; c.distance_min=.004; c.collision_quality=3; c.use_self_collision=True; c.self_distance_min=.004; c.self_friction=3
sc=bpy.context.scene; sc.frame_start=1; sc.frame_end=F; m.point_cache.frame_start=1; m.point_cache.frame_end=F
for f in range(1,F+1): sc.frame_set(f)
ev=g.evaluated_get(bpy.context.evaluated_depsgraph_get()); X=np.array([v.co[:] for v in ev.data.vertices]); np.savez(SRC+name+'.npz',V=dn(X).astype(np.float32),q=q.astype(np.int32),V0=V.astype(np.float32),pin=pin); print('SIM',name,len(V),'%.1fs'%(time.time()-t0),'move',np.abs(dn(X)-V).max().round(3),'nan',np.isnan(X).any())
