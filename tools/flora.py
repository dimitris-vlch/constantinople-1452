"""blender -b --python flora.py : δέντρα/κυπαρίσσια/θάμνοι με LOD και εικόνες για τα μακρινά"""
import bpy,os,sys,math,numpy as np
T=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,T); sys.dont_write_bytecode=True; M=T+'/../source_assets/models'; O=T+'/../web/models'; os.makedirs(O,exist_ok=True); rng=np.random.default_rng(7)
def load(m): bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f'{M}/{m}/{m}.gltf'); return [o for o in bpy.data.objects if o.type=='MESH']
def arrays(me):
    me.calc_loop_triangles(); n=len(me.loop_triangles); L=np.empty(n*3,np.int32); me.loop_triangles.foreach_get('loops',L); V=np.empty(n*3,np.int32); me.loop_triangles.foreach_get('vertices',V); mi=np.empty(n,np.int32); me.loop_triangles.foreach_get('material_index',mi)
    co=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',co); uv=np.empty(len(me.loops)*2,np.float32); me.uv_layers[0].data.foreach_get('uv',uv); return co.reshape(-1,3),V.reshape(-1,3),L.reshape(-1,3),uv.reshape(-1,2),mi
def comps(V,nv):
    p=np.arange(nv)
    for _ in range(60):
        m=p[V].min(1); q=p.copy(); 
        for k in range(3): np.minimum.at(q,V[:,k],m)
        q=q[q]
        if (q==p).all(): break
        p=q
    return p
def mk(name,co,uv,mat,nrm=None):   # τρίγωνα (F,3,3),(F,3,2)
    me=bpy.data.meshes.new(name); F=len(co); me.vertices.add(F*3); me.vertices.foreach_set('co',co.reshape(-1).astype(np.float32)); me.loops.add(F*3); me.loops.foreach_set('vertex_index',np.arange(F*3,dtype=np.int32)); me.polygons.add(F); me.polygons.foreach_set('loop_start',np.arange(0,F*3,3,dtype=np.int32)); me.materials.append(mat); me.update(calc_edges=True)
    me.uv_layers.new(name='UVMap').data.foreach_set('uv',uv.reshape(-1).astype(np.float32)); 
    if nrm is not None: me.normals_split_custom_set(nrm.reshape(-1,3).tolist())
    o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); return o
def dec(o,ratio):
    bpy.context.view_layer.objects.active=o; m=o.modifiers.new('d','DECIMATE'); m.ratio=ratio; bpy.ops.object.modifier_apply(modifier='d')
def exp(name,objs):
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in objs]; bpy.ops.export_scene.gltf(filepath=f'{O}/{name}.glb',use_selection=True,export_image_format='JPEG' if False else 'AUTO',export_apply=True); print('EXP',name,sum(len(o.data.polygons) for o in objs),os.path.getsize(f'{O}/{name}.glb')/1e6)
def sub(o,mi_):   # ένα υλικό ως ξεχωριστό αντικείμενο με ενωμένες κορυφές
    co,V,L,uv,mi=arrays(o.data); s=mi==mi_; return co,V[s],uv[L[s]]
if __name__=='__main__':
    o=load('island_tree_02')[0]; mats=[s.material for s in o.material_slots]; print('MATS',[m.name for m in mats]); W=np.array(o.matrix_world); base=[]
    wood=[]
    for k in(0,2):
        co,V,uv=sub(o,k); print('part',k,len(V),co[V].reshape(-1,3).min(0),co[V].reshape(-1,3).max(0)); p=comps(V,len(co)); ids,cnt=np.unique(p[V[:,0]],return_counts=True); print(' comps',len(ids),cnt.max()); wood.append((co,V,uv,p))
    co,V,uv=sub(o,1); p=comps(V,len(co)); cid=p[V[:,0]]; ids,inv,cnt=np.unique(cid,return_inverse=True,return_counts=True); print('leaves',len(V),'comps',len(ids),np.percentile(cnt,[5,50,95]))
    import kit2; kit2.run(o,mats,wood,co,V,uv,inv,W)
