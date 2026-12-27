"""blender -b --python bike.py [-- preview] : adventure enduro + αναβάτης -> web/models/bike.glb
Άξονες Blender: +X εμπρός, +Z πάνω, μέτρα. Κόμβοι: body, fork (περιστρέφεται στον άξονα τιμονιού), wheelF, wheelR, swing, rider, head"""
import bpy,bmesh,math,sys,os,numpy as np
from mathutils import Vector as V,Matrix as M,Quaternion as Q
T=os.path.dirname(os.path.abspath(__file__)); OUT=T+'/../web/models/bike.glb'
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; COL=sc.collection
def mat(n,c,r=.5,m=0,coat=0,em=None,alpha=1):
    k=bpy.data.materials.new(n); k.use_nodes=True; b=k.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=r; b.inputs['Metallic'].default_value=m; b.inputs['Coat Weight'].default_value=coat; b.inputs['Coat Roughness'].default_value=.05
    if em: b.inputs['Emission Color'].default_value=(*em[:3],1); b.inputs['Emission Strength'].default_value=em[3]
    if alpha<1: b.inputs['Alpha'].default_value=alpha
    return k
MT=dict(paint=mat('paint',(.028,.085,.075),.28,.0,1),paint2=mat('paint2',(.72,.66,.54),.32,0,1),black=mat('black',(.018,.018,.02),.55),plastic=mat('plastic',(.03,.03,.032),.68),rubber=mat('rubber',(.022,.021,.02),.92),alu=mat('alu',(.62,.62,.63),.32,1),dark=mat('darkmetal',(.13,.13,.14),.42,.9),engine=mat('engine',(.22,.22,.225),.48,.85),steel=mat('steel',(.55,.54,.52),.22,1),gold=mat('goldfork',(.72,.47,.16),.28,1),exh=mat('exhaust',(.42,.36,.31),.34,1),seat=mat('seat',(.045,.032,.024),.72),glass=mat('screen',(.55,.62,.65),.05,0,0,None,.28),lens=mat('lens',(.9,.92,.95),.05,0,1,(1,.93,.8,2.2)),red=mat('tail',(.5,.012,.01),.2,0,1,(1,.05,.03,1.2)),amber=mat('amber',(.8,.3,.02),.25,0,1),
 jacket=mat('jacket',(.062,.058,.05),.78),jacket2=mat('jacket2',(.23,.19,.13),.8),pants=mat('pants',(.05,.052,.058),.85),glove=mat('glove',(.03,.025,.02),.65),boot=mat('boot',(.035,.026,.02),.5),helmet=mat('helmet',(.70,.67,.60),.22,0,1),visor=mat('visor',(.012,.013,.016),.06,.2,1),skin=mat('skin',(.45,.27,.19),.55),chain=mat('chain',(.2,.18,.15),.4,1),bag=mat('bag',(.36,.36,.36),.42,.95))
PARTS={k:[] for k in('body','fork','wheelF','wheelR','swing','rider','head')}
def link(me,name,part,m,smooth=True,bev=0,sub=0,seg=2,ang=35):
    o=bpy.data.objects.new(name,me); COL.objects.link(o); me.materials.append(MT[m]) if m else None
    for p in me.polygons: p.use_smooth=smooth
    if bev: b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=seg; b.limit_method='ANGLE'; b.angle_limit=math.radians(ang); b.harden_normals=False
    if sub: s=o.modifiers.new('s','SUBSURF'); s.levels=s.render_levels=sub
    PARTS[part].append(o); return o
def fromdata(v,f,name,part,m,**k): me=bpy.data.meshes.new(name); me.from_pydata([tuple(x) for x in v],[],f); me.validate(); bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free(); return link(me,name,part,m,**k)
def frame(d,up=(0,0,1)):
    d=V(d).normalized(); u=V(up); s=d.cross(u); s=s if s.length>1e-4 else d.cross(V((1,0,0))); s.normalize(); return d,s,s.cross(d)
def tube(pts,r,part,m,n=12,closed=False,cap=True,spl=0,flat=1.0):
    P=[V(p) for p in pts]
    if spl:
        q=[]; E=[P[-1] if closed else P[0]*2-P[1]]+P+([P[0],P[1]] if closed else [P[-1]*2-P[-2]]); L=len(P) if closed else len(P)-1
        for i in range(L):
            a,b,c,d=E[i:i+4]
            for k in range(spl): t=k/spl; q.append(.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3))
        if not closed: q.append(P[-1])
        rr=r; 
        if isinstance(r,(list,tuple)): rr=[np.interp(i/spl,range(len(r)),r) for i in range(len(q))]
        P,r=q,rr
    R=r if isinstance(r,(list,tuple)) else [r]*len(P); v=[];f=[]; N=len(P); ps=None
    for i,p in enumerate(P):
        d=(P[(i+1)%N]-P[i-1]) if closed or 0<i<N-1 else (P[1]-P[0] if i==0 else P[-1]-P[-2]); d.normalize()
        if ps is None: _,s,_u=frame(d)
        else: s=(ps-d*ps.dot(d)).normalized()
        ps=s; u=d.cross(s)
        for k in range(n): a=2*math.pi*k/n; v.append(p+s*math.cos(a)*R[i]+u*math.sin(a)*R[i]*flat)
    for i in range(N if closed else N-1):
        j=(i+1)%N
        for k in range(n): f.append((i*n+k,i*n+(k+1)%n,j*n+(k+1)%n,j*n+k))
    if cap and not closed: f+=[tuple(range(n))[::-1],tuple(range((N-1)*n,N*n))]
    return fromdata(v,f,'tube',part,m,ang=60) if False else fromdata(v,f,'tube',part,m)
def lathe(prof,c,axis,part,m,n=48,bev=0,smooth=True,closed=False):
    """prof: [(r,h)] γύρω από axis"""
    d,s,u=frame(axis); c=V(c); v=[c+d*h+(s*math.cos(2*math.pi*k/n)+u*math.sin(2*math.pi*k/n))*r for r,h in prof for k in range(n)]; L=len(prof); f=[]
    for i in range(L if closed else L-1):
        j=(i+1)%L; f+=[(i*n+k,i*n+(k+1)%n,j*n+(k+1)%n,j*n+k) for k in range(n)]
    if not closed:
        if prof[0][0]>1e-5: f.append(tuple(range(n)))
        if prof[-1][0]>1e-5: f.append(tuple(range((L-1)*n,L*n)))
    o=fromdata(v,f,'lathe',part,m,smooth=smooth,bev=bev); e=o.modifiers.new('e','EDGE_SPLIT') if smooth else None
    if e: e.split_angle=math.radians(38)
    return o
def cyl(a,b,r,part,m,n=24,bev=.002,r1=None): a,b=V(a),V(b); h=(b-a).length; r1=r if r1 is None else r1; return lathe([(r-bev,0),(r,bev),(r1,h-bev),(r1-bev,h)],a,b-a,part,m,n)
def box(c,s,part,m,rot=(0,0,0),bev=.006,seg=2):
    from mathutils import Euler
    R=Euler([math.radians(q) for q in rot]).to_matrix(); v=[V(c)+R@V((x*s[0]/2,y*s[1]/2,z*s[2]/2)) for z in(-1,1) for y in(-1,1) for x in(-1,1)]; return fromdata(v,[(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)],'box',part,m,bev=bev,seg=seg)
def loft(secs,part,m,sub=2,cap=True,closed_ring=True,bev=0):
    """secs: λίστα από δαχτυλίδια σημείων ίδιου πλήθους"""
    n=len(secs[0]); v=[p for s in secs for p in s]; f=[]
    for i in range(len(secs)-1):
        for k in range(n if closed_ring else n-1): f.append((i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k))
    if cap and closed_ring: f+=[tuple(range(n)),tuple(range((len(secs)-1)*n,len(secs)*n))]
    return fromdata(v,f,'loft',part,m,sub=sub,bev=bev)
def ring(x,z,hw,hh,e=.6,n=12,ytop=1.,zs=0,tilt=0):   # υπερέλλειψη στο επίπεδο yz
    r=[]
    for k in range(n):
        a=2*math.pi*k/n+math.pi/n; c,s=math.cos(a),math.sin(a); y=hw*math.copysign(abs(c)**e,c); q=hh*math.copysign(abs(s)**e,s); y*=(ytop if s>0 else 1); r.append((x+tilt*q,y,z+q+zs))
    return r
def solid(o,t,off=-1): s=o.modifiers.new('so','SOLIDIFY'); s.thickness=t; s.offset=off; return o
def mirror_y(fn): fn(1); fn(-1)
RF,RR=.335,.325; WB=1.53; AR=V((0,0,RR)); AF=V((WB,0,RF)); RAKE=math.radians(27); SD=V((-math.sin(RAKE),0,math.cos(RAKE)))  # άξονας τιμονιού προς τα πάνω
HEAD=AF+V((-.055,0,0))+SD*.60    # κάτω πλάκα
# ---------------- τροχοί
def wheel(c,R,tw,rim,part,disc_y,discs,spr):
    c=V(c); w=tw/2; pr=[]
    for a in np.linspace(-1.25,1.25,15): pr.append((R-.012-w*.62*(1-math.cos(a*1.05)),w*math.sin(a)/math.sin(1.25)))
    pr=[(rim+.004,-w*.62)]+pr+[(rim+.004,w*.62)]; lathe(pr,c,(0,1,0),part,'rubber',72,closed=True)
    # τακούνια
    n=30; v=[];f=[]
    def knob(a,y,l,wd,h,sk):
        base=[]; 
        for hh,sc_ in((-.006,1.),(h,.86)):
            for u,t in((-1,-1),(1,-1),(1,1),(-1,1)):
                yy=y+t*wd/2*sc_; r0=R-.012-w*.62*(1-math.cos(math.asin(min(1,abs(yy)/w*math.sin(1.25)))*1.05)); aa=a+(u*l/2*sc_+t*sk)/R; r=r0+hh; v.append((c.x+math.cos(aa)*r,c.y+yy,c.z+math.sin(aa)*r))
        b=len(v)-8; f.extend([(b+4,b+5,b+6,b+7),(b,b+1,b+5,b+4),(b+1,b+2,b+6,b+5),(b+2,b+3,b+7,b+6),(b+3,b,b+4,b+7)])
    for i in range(n):
        a=2*math.pi*i/n
        for s in(-1,1): knob(a,s*w*.24,.040,w*.40,.012,s*.006); knob(a+math.pi/n,s*w*.66,.034,w*.34,.012,-s*.005)
    fromdata(v,f,'knobs',part,'rubber',smooth=False,bev=.0015,seg=1)
    lathe([(rim+.008,-w*.66),(rim+.012,-w*.60),(rim-.006,-w*.54),(rim-.022,-w*.2),(rim-.024,0),(rim-.022,w*.2),(rim-.006,w*.54),(rim+.012,w*.60),(rim+.008,w*.66),(rim-.004,w*.6),(rim-.032,w*.2),(rim-.034,0),(rim-.032,-w*.2),(rim-.004,-w*.6)],c,(0,1,0),part,'black' if part=='wheelF' or 1 else 'alu',72,closed=True)
    lathe([(.018,-.075),(.05,-.072),(.05,-.05),(.032,-.045),(.028,0),(.032,.045),(.05,.05),(.05,.072),(.018,.075)],c,(0,1,0),part,'engine',32)
    for i in range(spr):
        a=2*math.pi*i/spr; s=1 if i%2 else -1; b=a+(.32 if (i//2)%2 else -.32); p=c+V((math.cos(b)*.046,s*.058,math.sin(b)*.046)); q=c+V((math.cos(a)*(rim-.026),s*.012,math.sin(a)*(rim-.026))); tube([p,q],.0021,part,'steel',6); tube([q+(p-q).normalized()*.022,q],.0036,part,'alu',6)
    for s in discs:
        y=s*disc_y; Rd=.152 if part=='wheelF' else .12; lathe([(Rd-.034,-.0022),(Rd,-.0022),(Rd,.0022),(Rd-.034,.0022)],c+V((0,y,0)),(0,1,0),part,'steel',72,closed=True)
        for i in range(6): a=2*math.pi*i/6; tube([c+V((math.cos(a)*.045,y*.9,math.sin(a)*.045)),c+V((math.cos(a+.22)*(Rd-.03),y,math.sin(a+.22)*(Rd-.03)))],.006,part,'dark',6)
        for i in range(36):
            a=2*math.pi*i/36; r=Rd-.008-.0085*(i%3); lathe([(.0034,-.0029),(.0034,.0029)],c+V((math.cos(a)*r,y,math.sin(a)*r)),(0,1,0),part,'black',8)
wheel(AF,RF,.095,.262,'wheelF',.066,(1,-1),36); wheel(AR,RR,.145,.235,'wheelR',.078,(-1,),36)
# γρανάζι & αλυσίδα
lathe([(.075,-.003),(.112,-.003),(.112,.003),(.075,.003)],AR+V((0,.085,0)),(0,1,0),'wheelR','dark',42,closed=True)
for i in range(42): a=2*math.pi*i/42; box(AR+V((math.cos(a)*.1135,.085,math.sin(a)*.1135)),(.007,.0055,.007),'wheelR','dark',(0,-math.degrees(a),0),.001,1)
# ---------------- ψαλίδι
PV=V((.545,0,.375))
for s in(1,-1):
    loft([[tuple(PV+V((.02,s*(.085+dy),dz))) for dy,dz in((-.02,-.035),(.02,-.035),(.02,.035),(-.02,.035))],[(.33,s*(.105+dy),.375+dz) for dy,dz in((-.018,-.04),(.018,-.04),(.018,.032),(-.018,.032))],[(.02,s*(.118+dy),.33+dz) for dy,dz in((-.013,-.026),(.013,-.026),(.013,.026),(-.013,.026))],[(-.055,s*(.118+dy),.325+dz) for dy,dz in((-.012,-.02),(.012,-.02),(.012,.02),(-.012,.02))]],'swing','alu',1,bev=.004)
    cyl((0,s*.128,RR),(0,s*.142,RR),.017,'swing','steel',6); box((-.045,s*.118,RR),(.03,.034,.05),'swing','dark')
cyl((.42,-.1,.38),(.42,.1,.38),.022,'swing','alu'); box((.02,-.085,RR+.085),(.075,.034,.05),'swing','gold',(0,20,0))
for zc in(1,-1):
    n=46
    for i in range(n):
        t=i/(n-1); p=V((.0+.565*t,.085,RR+zc*.113*(1-t)+t*(.03+zc*.032))); box(p,(.0135,.012 if i%2 else .008,.011),'swing','chain',(0,-math.degrees(math.atan2(.03+zc*(.032-.113),.565)),0),.002,1)
solid(loft([[(.10,.07+.03*k,RR+.13+.012*(k in(1,2))) for k in range(4)][::1],[(.36,.07+.03*k,RR+.12+.012*(k in(1,2))) for k in range(4)],[(.5,.07+.03*k,RR+.095+.01*(k in(1,2))) for k in range(4)]],'swing','plastic',1,closed_ring=False),.003)
# ---------------- σκελετός
FR='dark'
for s in(1,-1):
    tube([HEAD+SD*.16+V((-.03,s*.03,0)),(1.02,s*.115,.86),(.80,s*.125,.77),(.60,s*.12,.60),(.555,s*.115,.42),(.60,s*.10,.26)],.019,'body',FR,12,spl=6)
    tube([HEAD+SD*.02+V((-.03,s*.03,0)),(1.12,s*.09,.60),(1.06,s*.11,.36),(.94,s*.12,.235),(.60,s*.11,.235)],.0165,'body',FR,12,spl=6)
    tube([(.70,s*.11,.75),(.42,s*.105,.80),(.05,s*.095,.86),(-.20,s*.085,.90)],.0125,'body',FR,10,spl=5); tube([(.60,s*.115,.55),(.36,s*.115,.68),(.10,s*.098,.84)],.0115,'body',FR,10,spl=4)
    # προφυλακτήρες
    tube([(1.10,s*.06,.72),(1.13,s*.20,.68),(1.12,s*.245,.55),(1.05,s*.24,.38),(.98,s*.14,.27)],.0125,'body','steel',12,spl=7); tube([(1.125,s*.245,.56),(1.0,s*.235,.60),(.88,s*.13,.66)],.011,'body','steel',10,spl=5)
    # μαρσπιέ, λεβιέδες
    cyl((.53,s*.12,.33),(.53,s*.225,.325),.011,'body','dark'); box((.53,s*.185,.334),(.052,.075,.016),'body','steel',bev=.003); tube([(.60,s*.12,.40),(.56,s*.135,.34)],.011,'body','dark',8)
    tube([(.55,s*.13,.36),(.68,s*.145,.30),(.72,s*.17,.305)],.008,'body','alu',8,spl=4); cyl((.72,s*.15,.305),(.72,s*.195,.305),.011,'body','rubber')
    tube([(.24,s*.12,.60),(.20,s*.15,.50)],.010,'body','dark',8); cyl((.20,s*.14,.50),(.20,s*.215,.50),.013,'body','rubber')
cyl(HEAD+SD*(-.01),HEAD+SD*.19,.034,'body',FR); cyl((.56,-.13,.375),(.56,.13,.375),.026,'body','dark')
tube([(.62,.13,.235),(.50,.15,.225),(.34,.165,.235),(.25,.175,.25)],.010,'body','dark',8,spl=4)
# ποδιά κινητήρα
solid(loft([[(1.13,y,z) for y,z in((-.15,.42),(-.12,.33),(0,.31),(.12,.33),(.15,.42))],[(1.04,y,z) for y,z in((-.165,.32),(-.13,.215),(0,.20),(.13,.215),(.165,.32))],[(.85,y,z) for y,z in((-.17,.27),(-.135,.185),(0,.178),(.135,.185),(.17,.27))],[(.62,y,z) for y,z in((-.15,.25),(-.125,.19),(0,.185),(.125,.19),(.15,.25))]],'body','alu',2,closed_ring=False),.004)
# ---------------- κινητήρας (δικύλινδρος εν σειρά)
box((.80,0,.365),(.36,.24,.20),'body','engine',(0,0,0),.03,4); box((.70,0,.45),(.24,.21,.14),'body','engine',(0,-12,0),.025,3); box((.86,0,.255),(.24,.19,.06),'body','engine',bev=.015)
AX=V((math.sin(math.radians(14)),0,math.cos(math.radians(14)))); B0=V((.875,0,.45))
for i in range(9): c=B0+AX*(.018+i*.0185); box(c,(.205,.255,.0075),'body','engine',(0,14,0),.003,1)
box(B0+AX*.09,(.175,.225,.18),'body','engine',(0,14,0),.012); box(B0+AX*.215,(.20,.25,.075),'body','engine',(0,14,0),.014,3); box(B0+AX*.268,(.175,.235,.045),'body','black',(0,14,0),.016,3)
for x in(-.07,.07):
    for y in(-.1,0,.1): cyl(B0+AX*.285+V((x,y,-x*.25)),B0+AX*.297+V((x,y,-x*.25)),.008,'body','steel',6,.001)
for s in(1,-1):
    lathe([(.03,0),(.098,0),(.105,.006),(.104,.022),(.092,.034),(.055,.038),(.05,.044),(.0,.044)] ,(.885,s*.118,.36),(0,s,0),'body','dark' if s>0 else 'engine',48); lathe([(.0,.001),(.066,.001),(.072,.012),(.062,.022),(.0,.024)],(.70,s*.116,.385),(0,s,0),'body','engine',36)
    for k in range(8): a=2*math.pi*k/8; cyl((.885+math.cos(a)*.094,s*.142,.36+math.sin(a)*.094),(.885+math.cos(a)*.094,s*.150,.36+math.sin(a)*.094),.0055,'body','steel',6,.001)
tube([(.98,-.10,.33),(1.0,-.14,.36),(.93,-.155,.52),(.80,-.14,.66)],.008,'body','rubber',8,spl=6)
# ψυγείο
box((1.075,0,.665),(.035,.30,.23),'body','black',(0,-18,0),.006)
for i in range(17): box(V((1.094,0,.665))+V((-.31*(i-8)*.0125,0,.95*(i-8)*.0125)),(.006,.27,.0035),'body','dark',(0,-18,0),.0008,1)
# εξάτμιση
for s in(1,-1): tube([B0+AX*.20+V((.10,s*.055,0)),(1.12,s*.06,.58),(1.13,s*.062,.42),(1.05,s*.055,.265),(.90,s*.04-.02,.222),(.76,-.03,.222)],.0195,'body','exh',14,spl=8)
tube([(.78,-.03,.222),(.66,-.05,.225),(.50,-.10,.27),(.36,-.142,.40),(.24,-.158,.51)],[.028,.03,.028,.026,.025],'body','exh',16,spl=8)
E0,E1=V((.27,-.162,.48)),V((-.27,-.185,.70)); d=(E1-E0).normalized(); L=(E1-E0).length
lathe([(.022,0),(.034,.02),(.056,.07),(.058,.09),(.058,L-.06),(.053,L-.02),(.030,L),(.026,L),(.026,L-.05),(0,L-.05)],E0,d,'body','alu',32); 
for t in(.12,.5): lathe([(.0605,-.012),(.0605,.012),(.0575,.012),(.0575,-.012)],E0+d*t,d,'body','dark',32,closed=True)
solid(loft([[tuple(E0+d*t+V((0,-.064*math.cos(a),.064*math.sin(a)))) for a in np.linspace(-.8,.9,6)] for t in(.16,.28,.42)],'body','black',1,closed_ring=False),.003)
# αμορτισέρ
A_,B_=V((.44,0,.42)),V((.50,0,.72)); cyl(A_,B_,.013,'body','steel'); tube([A_+(B_-A_)*(.12+.7*t)+V((math.cos(t*2*math.pi*7)*.036,math.sin(t*2*math.pi*7)*.036,0)) for t in np.linspace(0,1,120)],.0062,'body','gold',8)
# ---------------- ρεζερβουάρ, σέλα, φέρινγκ
S=[ring(.56,.835,.085,.05,.8),ring(.64,.865,.125,.085,.7),ring(.78,.90,.165,.125,.68,ytop=.86),ring(.94,.925,.178,.135,.66,ytop=.80),ring(1.07,.925,.150,.115,.7,ytop=.78),ring(1.14,.915,.10,.075,.8)]; loft(S,'body','paint',2)
lathe([(.0,.018),(.028,.018),(.034,.012),(.036,0),(.04,-.01)],(.93,0,1.052),(-.03,0,1),'body','alu',36)
for s in(1,-1):
    solid(loft([[(.70,s*.150,.80),(.70,s*.168,.86),(.72,s*.160,.92)],[(.88,s*.185,.72),(.90,s*.205,.84),(.92,s*.178,.945)],[(1.08,s*.205,.60),(1.12,s*.222,.76),(1.10,s*.165,.945)],[(1.20,s*.178,.62),(1.255,s*.175,.77),(1.215,s*.115,.94)]],'body','paint',2,closed_ring=False),.005)
    solid(loft([[(.93,s*.200,.75),(.94,s*.209,.79)],[(1.06,s*.222,.70),(1.08,s*.226,.755)],[(1.20,s*.188,.68),(1.225,s*.187,.745)]],'body','paint2',2,closed_ring=False),.004)
    solid(loft([[(.66,s*.13,.74),(.66,s*.142,.83)],[(.44,s*.135,.70),(.44,s*.142,.83)],[(.20,s*.125,.76),(.20,s*.13,.87)],[(.02,s*.11,.85),(.02,s*.112,.90)]],'body','plastic',2,closed_ring=False),.004)
S=[ring(.66,.885,.075,.035,.7),ring(.54,.880,.125,.045,.6),ring(.38,.872,.155,.045,.55),ring(.22,.880,.155,.045,.55),ring(.13,.905,.145,.055,.55),ring(.0,.930,.135,.05,.55),ring(-.18,.945,.115,.042,.6),ring(-.25,.945,.09,.028,.7)]; loft(S,'body','seat',2)
for s in(1,-1): tube([(.60,s*.105,.895),(.40,s*.148,.882),(.22,s*.148,.892),(.10,s*.140,.925),(-.15,s*.115,.955)],.0028,'body','jacket2',6,spl=6)
# ουρά, σχάρα, φτερό
solid(loft([[(-.12,y,z) for y,z in((-.11,.86),(0,.90),(.11,.86))],[(-.26,y,z) for y,z in((-.09,.85),(0,.885),(.09,.85))],[(-.36,y,z) for y,z in((-.075,.76),(0,.79),(.075,.76))],[(-.44,y,z) for y,z in((-.065,.62),(0,.64),(.065,.62))]],'body','plastic',2,closed_ring=False),.005)
box((-.285,0,.885),(.035,.15,.035),'body','red',(0,15,0),.01); box((-.43,0,.70),(.004,.19,.13),'body','plastic',(0,20,0),.002)
for s in(1,-1): tube([(-.30,s*.07,.85),(-.31,s*.15,.85)],.006,'body','black',8); lathe([(.0,-.02),(.016,-.015),(.02,.01),(.0,.018)],(-.31,s*.165,.85),(-1,0,0),'body','amber',16)
for s in(1,-1): tube([(-.05,s*.12,.99),(-.38,s*.11,1.0),(-.40,s*.06,1.0)],.0085,'body','black',10,spl=5); tube([(-.05,s*.12,.99),(-.02,s*.115,.93)],.0085,'body','black',10)
for x in(-.1,-.2,-.3): tube([(x,-.115,.995),(x,.115,.995)],.007,'body','black',8)
# πλαϊνές βαλίτσες αλουμινίου
for s,sx in((1,0),(-1,0)):
    c=V((-.09,s*(.265 if s>0 else .315),.70)); box(c,(.40,.17,.33),'body','bag',(0,0,0),.016,3); box(c+V((0,0,.172)),(.412,.182,.03),'body','bag',(0,0,0),.012,3)
    for x in(-.13,.13): box(c+V((x,s*.09,.14)),(.03,.012,.07),'body','black',bev=.003); box(c+V((x,s*.088,-.02)),(.012,.006,.30),'body','dark',bev=.002)
    for x in(-.19,.19):
        for z in(-.155,.145): box(c+V((x,s*.076,z)),(.045,.034,.045),'body','black',bev=.010)
    tube([(.05,s*.13,.86),(.05,s*(.17 if s>0 else .22),.80),(.05,s*(.17 if s>0 else .22),.60),(.18,s*.13,.55)],.009,'body','black',8,spl=4)
# ρολό αποσκευών
S=[]; tube([(-.20,-.23,1.075),(-.20,.23,1.075)],.074,'body','jacket2',24); 
for y in(-.13,.13): lathe([(.0765,-.012),(.0765,.012),(.074,.012),(.074,-.012)],(-.20,y,1.075),(0,1,0),'body','boot',28,closed=True)
# ---------------- πιρούνι + τιμόνι (part fork)
SY=.098
for s in(1,-1):
    a=AF+V((-.055,s*SY,0)); cyl(a+SD*-.02,a+SD*.33,.0275,'fork','dark',24); cyl(a+SD*.33,a+SD*.345,.031,'fork','rubber',24); cyl(a+SD*.34,a+SD*.80,.0245,'fork','gold',24); box(a+V((.045,0,0))+SD*.0,(.085,.038,.05),'fork','dark',(0,0,0),.012,3); cyl(a+SD*.80,a+SD*.815,.018,'fork','alu',24)
    box(AF+V((-.115,s*.074,.085)),(.05,.036,.10),'fork','gold',(0,-20,0),.010,3); tube([AF+V((-.12,s*.085,.12)),AF+V((-.17,s*.105,.33)),HEAD+V((.02,s*.06,.02))],.0045,'fork','rubber',8,spl=6)
cyl(AF+V((0,-.115,0)),AF+V((0,.115,0)),.013,'fork','steel')
for t in(.0,.19): box(HEAD+SD*t+V((-.005,0,0)),(.075,.255,.030),'fork','dark',(0,-27,0),.012,3)
# μπροστινό φτερό («ράμφος») και χαμηλό φτερό
solid(loft([[AF+V((math.cos(a)*(RF+.028),y,math.sin(a)*(RF+.028)-abs(y)*.35)) for y in(-.062,-.03,0,.03,.062)] for a in np.radians([55,80,105,130,150])],'fork','plastic',2,closed_ring=False),.004)
F0=HEAD+V((.03,0,-.02))
solid(loft([[(1.20,-.10,.87),(1.20,0,.90),(1.20,.10,.87)],[(1.34,-.095,.86),(1.34,0,.90),(1.34,.095,.86)],[(1.52,-.075,.845),(1.52,0,.88),(1.52,.075,.845)],[(1.70,-.04,.80),(1.71,0,.82),(1.70,.04,.80)]],'fork','paint',2,closed_ring=False),.005)
# φανάρι
HL=V((1.335,0,.985)); loft([ring(1.19,.985,.075,.07,.7),ring(1.25,.985,.115,.10,.6),ring(1.325,.985,.125,.098,.55),ring(1.345,.985,.118,.09,.55)],'fork','black',2)
for s in(1,-1):
    lathe([(.0,.012),(.030,.009),(.043,.0)],HL+V((.004,s*.056,.0)),(1,0,0),'fork','lens',32); lathe([(.049,-.02),(.049,.007),(.043,.007),(.043,-.02)],HL+V((.006,s*.056,0)),(1,0,0),'fork','steel',32,closed=True)
box(HL+V((.006,0,.075)),(.012,.17,.014),'fork','lens',bev=.004)
# ζελατίνα + καθρέφτες + όργανα
solid(loft([[(1.27,y*.115,1.09-.015*y*y) for y in(-1,-.6,0,.6,1)],[(1.225,y*.145,1.22-.01*y*y) for y in(-1,-.6,0,.6,1)],[(1.15,y*.135,1.36-.02*y*y) for y in(-1,-.6,0,.6,1)],[(1.10,y*.10,1.42-.03*y*y) for y in(-1,-.6,0,.6,1)]],'fork','glass',2,closed_ring=False),.004)
box((1.15,0,1.15),(.018,.17,.10),'fork','black',(0,-28,0),.010,3); box((1.141,0,1.153),(.004,.145,.08),'fork','visor',(0,-28,0),.002)
HB=HEAD+SD*.25; HC=HB+V((-.03,0,.075))
for s in(1,-1):
    cyl(HB+V((-.005,s*.03,-.05)),HC+V((0,s*.03,.01)),.012,'fork','dark')
    tube([HC,HC+V((0,s*.09,0)),HC+V((-.02,s*.20,.055)),HC+V((-.055,s*.30,.075)),HC+V((-.11,s*.425,.07))],.0112,'fork','black',12,spl=7)
    g0,g1=HC+V((-.063,s*.32,.075)),HC+V((-.11,s*.425,.07)); cyl(g0,g1,.0168,'fork','rubber',20); cyl(g1,g1+(g1-g0).normalized()*.02,.018,'fork','alu',20); box(HC+V((-.048,s*.285,.076)),(.034,.05,.036),'fork','black',(0,0,s*-24),.006)
    tube([HC+V((-.03,s*.285,.075)),HC+V((.012,s*.33,.066)),HC+V((-.022,s*.44,.058))],[.007,.006,.0045],'fork','alu',8,spl=6)   # μανέτα
    solid(loft([[HC+V((.030,s*.285,.02)),HC+V((.046,s*.285,.075)),HC+V((.030,s*.285,.125))],[HC+V((.045,s*.36,.005)),HC+V((.066,s*.36,.07)),HC+V((.045,s*.36,.135))],[HC+V((-.0,s*.455,.02)),HC+V((.012,s*.462,.07)),HC+V((-.0,s*.455,.115))],[HC+V((-.08,s*.478,.05)),HC+V((-.08,s*.482,.07)),HC+V((-.08,s*.478,.09))]],'fork','plastic',2,closed_ring=False),.004)
    m=HC+V((-.02,s*.36,.27)); tube([HC+V((-.045,s*.27,.09)),HC+V((-.03,s*.30,.20)),m],.0052,'fork','black',8,spl=5); lathe([(.0,.022),(.032,.018),(.047,.006),(.049,0),(.046,-.003)],m+V((-.0,s*.01,.0)),(1,0,.05),'fork','black',28); lathe([(.0,.001),(.045,.001)],m+V((-.004,s*.01,0)),(-1,0,-.05),'fork','steel',28)
    tube([HC+V((-.045,s*.28,.06)),HC+V((.02,s*.16,.0)),HEAD+SD*.1+V((.05,s*.05,0)),HEAD+V((.0,s*.06,-.08))],.0045,'fork','rubber',8,spl=7)
# ---------------- αναβάτης (μεταμπάλες -> mesh)
def limb(pts,rad,part,m,res=.014,extra=()):
    mb=bpy.data.metaballs.new('mb'); mb.resolution=mb.render_resolution=res; mb.threshold=.6; o=bpy.data.objects.new('mb%d'%len(PARTS[part]),mb); COL.objects.link(o)
    for P,R in zip(pts,rad):
        P=[V(p) for p in P]
        for i in range(len(P)-1):
            n=max(2,int((P[i+1]-P[i]).length/.022))
            for k in range(n+(i==len(P)-2)): t=k/n; e=mb.elements.new(); e.co=P[i].lerp(P[i+1],t); r=R[i]*(1-t)+R[i+1]*t; e.radius=r*1.42; e.stiffness=2
    bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); me=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o); me.materials.clear(); q=link(me,'limb',part,m); s=q.modifiers.new('sm','SMOOTH'); s.iterations=4; s.factor=.5; return q
HIP=V((.36,0,.985)); CH=V((.545,0,1.40)); NK=V((.60,0,1.555))
limb([[HIP+V((-.02,.07,.03)),HIP+V((.03,.075,.17)),CH+V((-.03,.085,-.08)),CH+V((0,.10,.05))],[HIP+V((-.02,-.07,.03)),HIP+V((.03,-.075,.17)),CH+V((-.03,-.085,-.08)),CH+V((0,-.10,.05))],[CH+V((.01,-.17,.10)),CH+V((.02,0,.13)),CH+V((.01,.17,.10))],[CH+V((0,0,.08)),NK]],[[.105,.10,.115,.10],[.105,.10,.115,.10],[.072,.085,.072],[.08,.055]],'rider','jacket')
for s in(1,-1):
    SH=CH+V((.01,s*.195,.095)); EL=V((.80,s*.375,1.225)); HA=HC+V((-.095,s*.372,.092)); limb([[SH,SH.lerp(EL,.5)+V((-.01,s*.012,.01)),EL,EL.lerp(HA,.5),HA+V((-.045,-s*.01,.01))]],[[.075,.062,.054,.047,.036]],'rider','jacket',.012)
    limb([[SH+V((.01,s*.01,.03)),SH+V((.05,s*.035,-.0))]],[[.066,.058]],'rider','jacket2',.013); limb([[EL+V((-.02,s*.012,.0)),EL+V((.035,s*.0,.012))]],[[.05,.047]],'rider','jacket2',.012)
    limb([[HA+V((-.075,-s*.012,.012)),HA+V((-.03,0,.006)),HA+V((.0,.0,-.004))]]+[[HA+V((.0,s*(j-1.5)*.022,.004)),HA+V((.036,s*(j-1.5)*.022,-.012)),HA+V((.032,s*(j-1.5)*.022,-.042))] for j in range(4)]+[[HA+V((-.02,-s*.04,-.005)),HA+V((.012,-s*.05,-.034))]],[[.040,.040,.036]]+[[.0155,.0145,.0135]]*4+[[.016,.014]],'rider','glove',.008)
    KN=V((.80,s*.215,.835)); AN=V((.485,s*.185,.44)); TH=HIP+V((.0,s*.095,.0)); limb([[TH,TH.lerp(KN,.5)+V((0,s*.02,.025)),KN,KN.lerp(AN,.35)+V((-.03,0,.01)),AN+V((0,0,.05))]],[[.105,.088,.069,.066,.052]],'rider','pants',.014)
    limb([[KN+V((.02,s*.004,.035)),KN+V((.028,s*.004,-.045))]],[[.056,.05]],'rider','jacket',.012)
    limb([[AN+V((-.025,0,.15)),AN+V((-.0,0,.03)),AN+V((-.02,s*.004,-.045))],[AN+V((-.03,s*.004,-.062)),AN+V((.05,s*.006,-.062)),AN+V((.165,s*.01,-.068))]],[[.064,.054,.047],[.040,.043,.034]],'rider','boot',.011); box(AN+V((.06,s*.007,-.108)),(.275,.088,.022),'rider','rubber',(0,-1,0),.010,3)
    for z in(.10,.02): box(AN+V((.02-.0,s*.052,z)),(.05,.012,.022),'rider','steel',(0,0,0),.004)
limb([[HIP+V((-.03,-.07,-.0)),HIP+V((-.03,.07,-.0))]],[[.115,.115]],'rider','pants',.016)
box(HIP+V((.02,0,.075)),(.02,.0,.0),'rider','boot',bev=0) if False else None
# σακίδιο
loft([[tuple(CH+V((x,y*w,z))) for x,y in((-.125,-1),(-.125,1),(-.125-dp,.85),(-.125-dp,-.85))] for z,w,dp in((-.27,.10,.05),(-.22,.135,.10),(-.02,.14,.12),(.09,.125,.09),(.13,.09,.05))],'rider','jacket2',2)
for s in(1,-1): tube([CH+V((-.12,s*.09,.10)),CH+V((-.02,s*.105,.185)),CH+V((.10,s*.105,.06)),CH+V((.06,s*.13,-.13)),CH+V((-.11,s*.12,-.20))],.014,'rider','boot',8,spl=6,flat=.35)
# κράνος
HD=V((.665,0,1.70)); v=[];f=[];nu,nv=28,20
def hel(u,w):   # u γύρω, w κατακόρυφα
    a=w; b=u; x=math.cos(b)*math.sin(a); y=math.sin(b)*math.sin(a); z=math.cos(a); X=.150*x*(1.04 if x<0 else 1.0); Y=.122*y; Z=.140*z
    if x>0: X+=.045*max(0,x)**2*max(0,-z+.25)*1.6; Y*=1-.18*max(0,x)*max(0,-z)
    return HD+V((X,Y,Z))
for j in range(nv+1):
    w=.02+(2.42-.02)*j/nv
    for i in range(nu): v.append(hel(2*math.pi*i/nu,w))
hole=lambda i,j:(abs(((2*math.pi*(i+.5)/nu+math.pi)%(2*math.pi))-math.pi)<.98 and 1.18<.02+2.4*(j+.5)/nv<1.86)
for j in range(nv):
    for i in range(nu):
        if not hole(i,j): f.append((j*nu+i,j*nu+(i+1)%nu,(j+1)*nu+(i+1)%nu,(j+1)*nu+i))
f.append(tuple(range(nu))); h=fromdata(v,f,'helmet','head','helmet'); solid(h,.012); s_=h.modifiers.new('s','SUBSURF'); s_.levels=s_.render_levels=1
solid(loft([[HD+(hel(b,w)-HD)*1.012 for w in(1.12,1.35,1.6,1.9)] for b in np.linspace(-1.05,1.05,13)],'head','visor',1,closed_ring=False),.003)
solid(loft([[HD+V((.10,y*.105,.085-.02*y*y)) for y in(-1,-.5,0,.5,1)],[HD+V((.17,y*.10,.115-.025*y*y)) for y in(-1,-.5,0,.5,1)],[HD+V((.25,y*.075,.125-.03*y*y)) for y in(-1,-.5,0,.5,1)]],'head','black',2,closed_ring=False),.004)
for s in(1,-1): lathe([(0,.006),(.016,.004),(.018,-.004)],HD+V((.0,s*.122,.01)),(0,s,0),'head','black',20)
limb([[NK+V((0,0,-.02)),HD+V((-.01,0,-.07))]],[[.062,.066]],'head','black',.014); solid(loft([[HD+(hel(b,w)-HD)*1.006 for w in(.35,.5,.65)] for b in np.linspace(.25,2*math.pi-.25,30)],'head','paint',1,closed_ring=False),.0015)
# ---------------- ένωση ανά κόμβο
PIV=dict(body=V((0,0,0)),fork=HEAD,wheelF=AF,wheelR=AR,swing=PV,rider=V((0,0,0)),head=NK); tot=0; FIN=[]
for k,L in PARTS.items():
    dg=bpy.context.evaluated_depsgraph_get(); new=[]
    for o in L:
        me=bpy.data.meshes.new_from_object(o.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg); q=bpy.data.objects.new('t',me); COL.objects.link(q); new.append(q)
    for o in L: bpy.data.objects.remove(o)
    if k in('rider','head'):
        for q in new:
            if len(q.data.polygons)>1500: d=q.modifiers.new('d','DECIMATE'); d.ratio=.45; bpy.context.view_layer.objects.active=q; bpy.ops.object.modifier_apply(modifier='d')
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in new]; bpy.context.view_layer.objects.active=new[0]; bpy.ops.object.join(); o=bpy.context.view_layer.objects.active; o.name=o.data.name=k; o.data.transform(M.Translation(-PIV[k])); o.location=PIV[k]; n=sum(len(p.vertices)-2 for p in o.data.polygons); tot+=n; print('PART',k,n); FIN.append(o)
print('BIKE tris',tot,'HEAD',tuple(round(x,3) for x in HEAD),'axis',tuple(round(x,3) for x in SD),'PV',tuple(PV),'NK',tuple(NK))
bpy.ops.object.select_all(action='SELECT'); bpy.ops.export_scene.gltf(filepath=OUT,use_selection=True); print('SIZE',os.path.getsize(OUT)/1e6)
if 'preview' in sys.argv:
    w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; e=w.node_tree.nodes.new('ShaderNodeTexEnvironment'); e.image=bpy.data.images.load(T+'/../source_assets/sky/sky_4k.hdr'); w.node_tree.links.new(e.outputs[0],w.node_tree.nodes['Background'].inputs[0])
    g=bpy.data.meshes.new('g'); g.from_pydata([(-9,-9,0),(9,-9,0),(9,9,0),(-9,9,0)],[],[(0,1,2,3)]); g.materials.append(mat('g',(.3,.27,.23),.9)); COL.objects.link(bpy.data.objects.new('g',g)); sun=bpy.data.lights.new('s','SUN'); sun.energy=4; so=bpy.data.objects.new('s',sun); so.rotation_euler=(.8,.3,.6); COL.objects.link(so)
    c=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',c); COL.objects.link(co); sc.camera=co; sc.render.engine='BLENDER_EEVEE'; sc.render.resolution_x,sc.render.resolution_y=1100,800; sc.view_settings.view_transform='AgX'
    for i,(p,t,l) in enumerate((((3.1,-2.6,1.5),(.72,0,.82),50),((-2.4,1.9,1.7),(.6,0,.85),45),((.75,-4.2,1.0),(.72,0,.85),55))): co.location=p; c.lens=l; co.rotation_euler=(V(p)-V(t)).to_track_quat('Z','Y').to_euler(); sc.render.filepath=f'/tmp/bike{i}.png'; bpy.ops.render.render(write_still=True)
