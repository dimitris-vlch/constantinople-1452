"""python3 textures.py : υφές σε στρώσεις, ουρανός, κύματα, θόρυβος"""
import os,json,math,numpy as np
from PIL import Image
from multiprocessing import Pool
T=os.path.dirname(os.path.abspath(__file__)); S=T+'/../source_assets/'; O=T+'/../web/tex/'; os.makedirs(O,exist_ok=True)
L=['large_sandstone_blocks_01','castle_brick_02_red','byzantine_stone_wall','medieval_blocks_02','worn_plaster_wall','plastered_stone_wall','clay_roof_tiles_02','roof_07','cobblestone_floor_04','brown_mud_leaves_01','leafy_grass','withered_grass','coast_sand_rocks_02','marble_01','weathered_planks','rock_face']
def lin(a): a=a/255.; return np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)
AZT=math.radians(126)   # αζιμούθιο ήλιου στη σκηνή (ΝΔ, όπως στο build.py)
def one(k):
    i,n=k; d=Image.open(f'{S}textures/{n}_Diffuse.jpg').convert('RGB'); nr=np.asarray(Image.open(f'{S}textures/{n}_nor_gl.jpg').convert('RGB')); arm=np.asarray(Image.open(f'{S}textures/{n}_arm.jpg').convert('RGB'))
    a=np.asarray(d).astype(np.float32); ao=arm[...,:1]/255.; 
    if n=='worn_plaster_wall': pass
    a=np.clip(a*(ao**.45),0,255).astype(np.uint8); b=np.dstack([nr[...,0],nr[...,1],arm[...,1]])
    for r in(2048,1024): Image.fromarray(a).resize((r,r),Image.LANCZOS).save(f'{O}{i}_a_{r}.jpg',quality=88,subsampling=0 if r==2048 else 1); Image.fromarray(b).resize((r,r),Image.LANCZOS).save(f'{O}{i}_n_{r}.jpg',quality=90,subsampling=0)
    return [round(float(x),4) for x in lin(a[::4,::4].astype(np.float32)).mean((0,1))]+[round(float(arm[...,1].mean()/255),3)]
def rgbe(p):
    f=open(p,'rb'); 
    while f.readline().strip(): pass
    h=f.readline().split(); H,W=int(h[1]),int(h[3]); d=np.frombuffer(f.read(),np.uint8); out=np.empty((H,W,4),np.uint8); p=0
    d=bytes(d)
    for y in range(H):
        p+=4
        for c in range(4):
            x=0; row=bytearray()
            while x<W:
                n=d[p]; p+=1
                if n>128: row+=d[p:p+1]*(n-128); p+=1; x+=n-128
                else: row+=d[p:p+n]; p+=n; x+=n
            out[y,:,c]=np.frombuffer(bytes(row),np.uint8)
    e=np.ldexp(1.,out[...,3].astype(int)-136)[...,None]; return out[...,:3]*e
def wr(p,a):
    m=a.max(-1); e=np.zeros_like(m,int); fr,ex=np.frexp(np.maximum(m,1e-9)); s=fr*256/np.maximum(m,1e-9); o=np.dstack([np.clip(a*s[...,None],0,255),ex+128]).astype(np.uint8); o[m<1e-8]=0
    open(p,'wb').write(b'#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y %d +X %d\n'%a.shape[:2]+o.tobytes())
def tile_noise(n,beta,seed,aniso=None):
    r=np.random.default_rng(seed); fx,fy=np.meshgrid(np.fft.fftfreq(n)*n,np.fft.fftfreq(n)*n); k=np.hypot(fx,fy); k[0,0]=1; A=k**-beta
    if aniso: A=A*aniso(fx,fy,k)
    A[0,0]=0; z=np.fft.ifft2(np.fft.fft2(r.normal(size=(n,n)))*A).real; return (z-z.mean())/z.std()
if __name__=='__main__':
    import sys
    if 'sky' in sys.argv: mean=json.load(open(O+'tex.json'))['mean']
    else:
        with Pool(8) as p: mean=p.map(one,list(enumerate(L)))
    sky=rgbe(S+'sky/sky_4k.hdr'); H,W=sky.shape[:2]; lum=sky@np.array([.2126,.7152,.0722]); y,x=np.unravel_index(lum.argmax(),lum.shape); m=lum>lum.max()*.3; ys,xs=np.nonzero(m); w=lum[m]; y=(ys*w).sum()/w.sum(); x=(xs*w).sum()/w.sum()
    u,v=(x+.5)/W,1-(y+.5)/H; el=(v-.5)*math.pi; az=(u-.5)*2*math.pi    # three: x=cos(az)cos(el), z=sin(az)cos(el)
    om=(2*math.pi/W)*(math.pi/H)*np.cos((.5-(np.arange(H)+.5)/H)*math.pi)[:,None]; c=np.minimum(sky,12.); up=np.sin((.5-(np.arange(H)+.5)/H)*math.pi)[:,None]; E=lambda q:[(q[...,i]*om*np.maximum(up,0)).sum() for i in range(3)]
    print('SUN el',math.degrees(el),'az',math.degrees(az),'max',lum.max(),'E sky clamped',E(c),'E full',E(sky)); hor=sky[H//2-60:H//2-20].mean(0); 
    sh=int(round((AZT-az)/(2*math.pi)*W/4))*4; c=np.roll(c,sh,1); sky=np.roll(sky,sh,1); az=AZT; small=c.reshape(H//4,4,W//4,4,3).mean((1,3)); wr(O+'env.hdr',small); wr(O+'sky.hdr',np.minimum(sky,60.).astype(np.float32))
    hz=[float(q) for q in np.median(hor,0)]; sunside=[float(q) for q in np.median(hor[max(0,int(x)-150):int(x)+150],0)]; print('horizon',hz,sunside)
    wind=lambda fx,fy,k:(.25+np.abs(fx*.8+fy*.6)/k)**2*np.exp(-(k/150)**2); h=tile_noise(512,1.25,3,wind); gx=(np.roll(h,-1,1)-np.roll(h,1,1)); gy=(np.roll(h,-1,0)-np.roll(h,1,0)); s=.9/np.std(gx); N=np.dstack([-gx*s*.5,-gy*s*.5,np.ones_like(h)]); N/=np.linalg.norm(N,axis=2)[...,None]; Image.fromarray(np.uint8(N*127+128)).save(O+'waves.png')
    q=[tile_noise(512,b,s) for b,s in((1.0,1),(1.6,2),(.7,4))]; Image.fromarray(np.uint8(np.clip(np.dstack(q)*42+128,0,255))).save(O+'noise.png')
    json.dump(dict(layers=L,mean=mean,sun=dict(el=el,az=az),horizon=hz,sunside=sunside),open(O+'tex.json','w')); print(mean)
