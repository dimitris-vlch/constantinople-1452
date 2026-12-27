"""κάρτες φυλλώματος, κορμοί, κυπαρίσσι, εικόνες μακρινών δέντρων"""
import bpy,os,math,json,subprocess,numpy as np
from mathutils import Vector,Matrix
T=os.path.dirname(os.path.abspath(__file__)); O=T+'/../web/models'; D=T+'/../web/data'; rng=np.random.default_rng(11)
DT=np.dtype([('p','<f4',3),('n','i1',4),('uv','<f4',2),('c','u1',4)])
def emis(name,img,alpha=False,vc=False):
    m=bpy.data.materials.new(name); m.use_nodes=True; t=m.node_tree; t.nodes.clear(); e=t.nodes.new('ShaderNodeEmission'); o=t.nodes.new('ShaderNodeOutputMaterial'); im=t.nodes.new('ShaderNodeTexImage'); im.image=img; col=im.outputs[0]
    if vc: a=t.nodes.new('ShaderNodeVertexColor'); a.layer_name='C'; x=t.nodes.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[0].default_value=1; t.links.new(col,x.inputs[6]); t.links.new(a.outputs[0],x.inputs[7]); col=x.outputs[2]
    t.links.new(col,e.inputs[0]); sh=e.outputs[0]
    if alpha: tr=t.nodes.new('ShaderNodeBsdfTransparent'); mx=t.nodes.new('ShaderNodeMixShader'); g=t.nodes.new('ShaderNodeMath'); g.operation='GREATER_THAN'; g.inputs[1].default_value=.4; t.links.new(im.outputs[1],g.inputs[0]); t.links.new(g.outputs[0],mx.inputs[0]); t.links.new(tr.outputs[0],mx.inputs[1]); t.links.new(sh,mx.inputs[2]); sh=mx.outputs[0]
    t.links.new(sh,o.inputs[0]); return m
def trimesh(name,co,uv,mat,col=None):
    me=bpy.data.meshes.new(name); F=len(co); me.vertices.add(F*3); me.vertices.foreach_set('co',co.reshape(-1).astype(np.float32)); me.loops.add(F*3); me.loops.foreach_set('vertex_index',np.arange(F*3,dtype=np.int32)); me.polygons.add(F); me.polygons.foreach_set('loop_start',np.arange(0,F*3,3,dtype=np.int32)); me.materials.append(mat); me.update(calc_edges=True); me.uv_layers.new(name='UVMap').data.foreach_set('uv',uv.reshape(-1).astype(np.float32))
    if col is not None: a=me.color_attributes.new('C','FLOAT_COLOR','CORNER'); a.data.foreach_set('color',np.c_[col.reshape(-1,3),np.ones(F*3)].astype(np.float32).ravel())
    o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); return o
def render(objs,center,dirv,size,px,path,upv=(0,0,1),aspect=1):
    sc=bpy.context.scene
    for o in bpy.data.objects: o.hide_render=o not in objs
    c=bpy.data.cameras.new('c'); c.type='ORTHO'; c.ortho_scale=size; c.clip_end=100; ob=bpy.data.objects.new('c',c); sc.collection.objects.link(ob); d=Vector(dirv).normalized(); q=d.to_track_quat('Z','Y'); ob.rotation_mode='QUATERNION'; ob.rotation_quaternion=q; ob.location=Vector(center)+d*20
    sc.camera=ob; sc.render.engine='BLENDER_EEVEE'; sc.render.film_transparent=True; sc.render.resolution_x=int(px*aspect) if aspect<1 else px; sc.render.resolution_y=px; sc.render.resolution_percentage=100; sc.view_settings.view_transform='Standard'; sc.eevee.taa_render_samples=16; sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGBA'; sc.render.filepath=path; bpy.ops.render.render(write_still=True)
    M=np.array(q.to_matrix()); bpy.data.objects.remove(ob); return M
def kmeans(P,k,it=12):
    c=P[rng.choice(len(P),k,replace=False)]
    for _ in range(it):
        lab=np.concatenate([np.argmin(((q[:,None]-c[None])**2).sum(-1),1) for q in np.array_split(P,60)]); 
        for j in range(3): s=np.bincount(lab,P[:,j],k); n=np.maximum(np.bincount(lab,minlength=k),1); c[:,j]=s/n
    return c,lab
def pk(co,nr,uv,col,a):
    v=np.zeros(len(co),DT); v['p']=np.stack([co[:,0],co[:,2],-co[:,1]],1); v['n'][:,:3]=np.clip(np.stack([nr[:,0],nr[:,2],-nr[:,1]],1)*127,-127,127); v['uv']=uv; v['c'][:,:3]=np.clip(col*255,0,255); v['c'][:,3]=a; return v
def cards(C,out,size,tiles,crown,AO,asp=1.,grid=2,upright=None,ncross=2):
    """δύο σταυρωτές κάρτες ανά συστάδα· επιστρέφει τρίγωνα"""
    P=[];U=[];N=[];A=[]
    for i,(c,o,s,t) in enumerate(zip(C,out,size,tiles)):
        for k in range(ncross):
            n=o+rng.normal(0,.35,3); n/=np.linalg.norm(n); up=np.array([0,0,1.]) if upright is None else upright[i]; x=np.cross(up,n); x/=np.linalg.norm(x)+1e-9; y=np.cross(n,x)
            if upright is None: r=rng.uniform(0,2*math.pi); x,y=x*math.cos(r)+y*math.sin(r),-x*math.sin(r)+y*math.cos(r)
            if k==1: x=x*.25+n*.97
            if k==2: y=y*.25+n*.97
            q=[c-x*s-y*s*asp,c+x*s-y*s*asp,c+x*s+y*s*asp,c-x*s+y*s*asp]; u0,v0=(t%grid)/grid,(t//grid)/grid; w=1/grid; uv=[(u0,v0),(u0+w,v0),(u0+w,v0+w),(u0,v0+w)]
            for j in(0,1,2,0,2,3): P.append(q[j]); U.append(uv[j]); nn=(q[j]-crown)*np.array([1,1,1.1]); nn=nn/np.linalg.norm(nn)+np.array([0,0,.35]); N.append(nn/np.linalg.norm(nn)); A.append(AO[i]*rng.uniform(.95,1.05) if j else AO[i])
    return np.array(P),np.array(N),np.array(U),np.array(A)
def run(o,mats,wood,co,V,uv,inv,W):
    img={m.name:next(n.image for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and 'diff' in n.image.name) for m in mats}; print('IMG',{k:v.name for k,v in img.items()})
    leafT=co[V]; ctr=leafT.reshape(-1,24*3,3).mean(1) if len(V)%24==0 else None; order=np.argsort(inv,kind='stable'); leafT=leafT[order].reshape(-1,24,3,3); uvT=uv[order].reshape(-1,24,3,2); ctr=leafT.mean((1,2)); print('leaf size',np.ptp(leafT[0].reshape(-1,3),0))
    crown=np.array([*ctr[:,:2].mean(0),np.percentile(ctr[:,2],35)]); K0=430; c,lab=kmeans(ctr,K0); n=np.bincount(lab,minlength=K0); rad=np.array([np.percentile(np.linalg.norm(ctr[lab==i]-c[i],axis=1),88) if n[i] else 0 for i in range(K0)]); print('clusters r',np.percentile(rad,[5,50,95]),'n',np.percentile(n,[5,50,95]))
    em=emis('leafE',img['island_tree_02_leaves']); eb=emis('brE',img['island_tree_02_branches']); bco,bV,buv,bp=wood[1]; bT=bco[bV]; bc=bT.mean(1)
    big=np.argsort(-n)[:60]; pick=[]; 
    for i in big:
        if all(np.linalg.norm(c[i]-c[j])>.7 for j in pick): pick.append(i)
        if len(pick)==4: break
    tiles=[]
    for t,i in enumerate(pick):
        s=np.linalg.norm(ctr-c[i],axis=1)<.30; ob=[trimesh(f'l{t}',leafT[s].reshape(-1,3,3),uvT[s].reshape(-1,3,2),em)]; b=np.linalg.norm(bc-c[i],axis=1)<.30; 
        if b.any(): ob.append(trimesh(f'b{t}',bT[b],buv[b],eb))
        d=c[i]-crown; d/=np.linalg.norm(d); render(ob,c[i],d,.72,1024,f'/tmp/card{t}.png')
    SC_='/tmp'; PIL_=lambda c: subprocess.run(['/Library/Developer/CommandLineTools/usr/bin/python3',T+'/imgs.py',c,O,SC_],check=True)
    PIL_('atlas')
    # κορμός + κλαδιά
    def woodmesh(rt,rb,nb):
        P=[];N=[];U=[]
        for (wc,wV,wuv,wp),ratio,keep in((wood[0],rt,None),(wood[1],rb,nb)):
            s=np.ones(len(wV),bool)
            if keep:
                ids,iv=np.unique(wp[wV[:,0]],return_inverse=True); T3=wc[wV]; ext=np.array([0.]*len(ids)); mn=np.full((len(ids),3),9.); mx=-mn
                np.minimum.at(mn,iv,T3.min(1)); np.maximum.at(mx,iv,T3.max(1)); ext=np.linalg.norm(mx-mn,axis=1); s=np.isin(iv,np.argsort(-ext)[:keep])
            VV=wV[s]; used,ni=np.unique(VV,return_inverse=True); me=bpy.data.meshes.new('w'); ni=ni.reshape(-1,3); me.from_pydata(wc[used].tolist(),[],ni.tolist()); me.uv_layers.new(name='UVMap').data.foreach_set('uv',wuv[s].reshape(-1)); ob=bpy.data.objects.new('w',me); bpy.context.scene.collection.objects.link(ob); bpy.context.view_layer.objects.active=ob; me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool))
            md=ob.modifiers.new('d','DECIMATE'); md.ratio=ratio; bpy.ops.object.modifier_apply(modifier='d'); me=ob.data; me.calc_loop_triangles()
            for lt in me.loop_triangles:
                for l,v in zip(lt.loops,lt.vertices): P.append(me.vertices[v].co[:]); N.append(me.vertices[v].normal[:]); U.append(me.uv_layers[0].data[l].uv[:])
            bpy.data.objects.remove(ob)
        return np.array(P),np.array(N),np.array(U)
    dist=np.linalg.norm((c-crown)*np.array([1,1,1.3]),axis=1); AO=np.clip(.42+.62*dist/np.percentile(dist,90),0,1); out=c-crown; out/=np.linalg.norm(out,axis=1)[:,None]
    base=np.array([*wood[0][0][wood[0][0][:,2]<.15][:,:2].mean(0),0]); ht=float(ctr[:,2].max()); print('height',ht,'base',base)
    man={}; off=0; f=open(D+'/flora.bin','wb')
    def emit(k,v): nonlocal off; b=v.tobytes(); f.write(b); man[k]=dict(o=off,v=len(v)); off+=len(b)
    LOD={}
    for l,(rt,rb,nb,kc,sz,nc) in enumerate(((.10,.10,90,430,1.0,3),(.03,.05,25,150,1.75,2))):
        P,N,U=woodmesh(rt,rb,nb); P=P-base; emit(f'tree{l}_wood',pk(P,N,U,np.full((len(P),3),.8),0)); LOD[l]=[(P,U)]
        s=np.arange(430) if kc==430 else np.argsort(-n)[rng.permutation(300)[:kc]]; q=cards(c[s]-base,out[s],np.clip(rad[s],.16,.36)*1.30*sz,rng.integers(4,size=len(s)),crown-base,AO[s],ncross=nc); emit(f'tree{l}_leaf',pk(q[0],q[1],q[2],np.repeat(q[3][:,None],3,1),255)); LOD[l].append(q); print('LOD',l,len(P)//3,len(q[0])//3)
    # κυπαρίσσι ύψους 1: ακτίνα ~.1
    prof=lambda z:.105*np.sin(np.clip(z*1.02+.02,0,1)**.62*math.pi)**.8*(1-.35*z)+.012
    for l,(m_,sz,nc) in enumerate(((300,.075,2),(70,.14,2))):
        z=rng.uniform(.05,.97,m_); a=rng.uniform(0,2*math.pi,m_); rr=prof(z)*rng.uniform(.45,.9,m_); C=np.stack([rr*np.cos(a),rr*np.sin(a),z],1); o_=np.stack([np.cos(a),np.sin(a),0*a+.1],1); up=np.stack([np.cos(a)*.16,np.sin(a)*.16,1+0*a],1); q=cards(C,o_,np.full(m_,sz)*np.clip(prof(z)/.09,.45,1),np.zeros(m_,int),np.array([0,0,.42]),np.clip(.5+.5*rr/prof(z),0,1),asp=1.25,grid=1,upright=up,ncross=nc); nr=np.repeat(np.repeat(o_,nc,0),6,0)+rng.normal(0,.12,(len(q[0]),3)); nr/=np.linalg.norm(nr,axis=1)[:,None]; emit(f'cyp{l}_leaf',pk(q[0],nr,q[2],np.repeat(q[3][:,None],3,1),255)); LOD['c%d'%l]=q
    t=np.linspace(0,2*math.pi,9); w=[]
    for i in range(8):
        a,b=[(math.cos(x)*.013,math.sin(x)*.013) for x in(t[i],t[i+1])]; w+=[(*a,-.03),(*b,-.03),(*b,.2),(*a,-.03),(*b,.2),(*a,.2)]
    w=np.array(w); emit('cyp0_wood',pk(w,w/np.linalg.norm(w,axis=1)[:,None],np.stack([w[:,0]*20,w[:,2]*4],1),np.full((len(w),3),.7),0)); f.close()
    # εικόνες μακρινών
    li=bpy.data.images.load(O+'/leaves.png'); ci=bpy.data.images.load(O+'/cypress.png'); me=emis('lE',li,True,True); ce=emis('cE',ci,True,True); we=emis('wE',img['island_tree_02'])
    P,U=LOD[0][0]; q=LOD[0][1]; a=trimesh('T',q[0].reshape(-1,3,3),q[2].reshape(-1,3,2),me,np.repeat(q[3][:,None],3,1).reshape(-1,3,3)**1.6); b=trimesh('TW',P.reshape(-1,3,3),U.reshape(-1,3,2),we); mid=(q[0].min(0)+q[0].max(0))/2; ext=max(np.ptp(q[0][:,0]),np.ptp(q[0][:,1]),q[0][:,2].max())*1.04
    man['imp_tree']=dict(size=float(ext),cx=float(mid[0]),cy=float(mid[1]),cz=float(ext/2-.05))
    render([a,b],(mid[0],mid[1],ext/2-.05),(0,-1,0),ext,512,O+'/imp_tree.png')
    q=LOD['c0']; a=trimesh('Cy',q[0].reshape(-1,3,3),q[2].reshape(-1,3,2),ce,np.repeat(q[3][:,None],3,1).reshape(-1,3,3)**1.6); render([a],(0,0,.5),(0,-1,0),1.08,512,O+'/imp_cyp.png')
    PIL_('imp')
    im=img['island_tree_02']; man['height']=ht; json.dump(man,open(D+'/flora.json','w')); print('FLORA',off/1e6,man)
