"""Μουσική του μενού, δική μας σύνθεση: λύρα (lyra.py), ταμπουράς, ψαλτήρι και σιγανό τύμπανο σε 7/8.
Κλίμακες με βυζαντινά διαστήματα (72 μόρια στην οκτάβα): πρώτος ήχος και σκληρό χρωματικό.
~/Movies/bio-reels/.venv/bin/python drive/tools/theme.py  ->  web/snd/theme.m4a"""
import os,sys,subprocess,numpy as np; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import lyra
from scipy.signal import lfilter,butter,sosfilt,fftconvolve,iirpeak
H=os.path.dirname(os.path.abspath(__file__))+'/../'; SR=44100; rng=np.random.default_rng(1453)
E=60/172 # όγδοο
D3=146.83; DIA=[0,10,18,30,42,52,60]; CHR=[0,6,26,30,42,48,60] # μόρια
def hz(d,sc=DIA,o=0): q,r=divmod(d,7); return D3*2**(o+q+sc[r]/72)
def string(f,dur,bright,decay,pos=.18):
    """χορδή Karplus-Strong με κλασματικό μήκος και θέση πένας"""
    n=int(dur*SR); P=SR/f; b=.5*(1-bright)*.5; N=int(P-1); fr=P-1-N; taps=np.convolve([b,1-2*b,b],[1-fr,fr]); g=10**(-3/(decay*f)); x=np.zeros(n); L=int(P); e=rng.uniform(-1,1,L); e=lfilter([1-.55],[1,-.55],e) if bright<.8 else lfilter([.75],[1,-.25],e); k=max(1,int(L*pos)); e=e-np.roll(e,k); x[:L]=(e-e.mean())/np.abs(e).max()
    a=np.zeros(N+4); a[0]=1; a[N:N+4]=-g*taps; y=lfilter([1],a,x); return y*np.minimum(1,(n-np.arange(n))/(.06*SR))
def peak(y,f,q,g): bb,aa=iirpeak(f,q,SR); return y+g*lfilter(bb,aa,y)
def tamb(f,dur,v):
    y=string(f,dur,.80,3.0)+.8*string(f*1.0016,dur,.74,2.7,.22); y=peak(peak(peak(y,118,2.2,.5),235,3,.7),470,3,.4); t=np.arange(len(y))/SR; y+=.10*lfilter([.3],[1,-.7],rng.uniform(-1,1,len(y)))*np.exp(-t*260); return v*.30*y
def psal(f,dur,v):
    y=string(f,dur,.95,3.6,.11)+.7*string(f*.9988,dur,.93,3.2,.14); y=peak(y,900,1.5,.35); return v*.17*y
def drum(kind,v):
    n=int((.9 if kind=='d' else .22)*SR); t=np.arange(n)/SR
    if kind=='d': y=np.sin(2*np.pi*(74*t+9*(1-np.exp(-t*26))/26))*np.exp(-t*6.5)+.35*np.sin(2*np.pi*118*t)*np.exp(-t*11); z=lfilter([.06],[1,-.94],rng.uniform(-1,1,n))*np.exp(-t*30); return v*(.55*y+.9*z)*np.minimum(1,t/.003)
    z=sosfilt(butter(2,[500,2600],'bp',fs=SR,output='sos'),rng.uniform(-1,1,n))*np.exp(-t*42); return v*.42*(z+.25*np.sin(2*np.pi*310*t)*np.exp(-t*34))
A=[[(0,3),(1,2),(2,2)],[(3,3),(2,2),(1,2)],[(2,3),(1,1),(0,1),(1,2)],[(0,3),(-1,2),(0,2)],[(4,3),(3,2),(4,2)],[(5,1),(4,1),(3,1),(2,2),(3,2)],[(2,3),(1,2),(-1,2)],[(0,7)]]
B=[[(4,3),(5,2),(6,2)],[(7,3),(6,2),(5,2)],[(6,1),(5,1),(4,1),(5,2),(4,2)],[(4,3),(3,2),(4,2)],[(7,3),(8,2),(7,2)],[(6,3),(5,2),(4,2)],[(3,3),(4,1),(3,1),(2,1),(1,1)],[(0,7)]]
C=[[(4,3),(3,2),(2,2)],[(1,1),(2,1),(1,1),(0,4)],[(2,3),(3,2),(4,2)],[(5,1),(4,1),(3,1),(4,4)],[(7,3),(6,2),(5,2)],[(4,3),(5,1),(4,1),(3,1),(2,1)],[(3,3),(2,2),(1,2)],[(0,7)]]
rA=[0,3,0,0,4,3,6,0]; rB=[0,0,6,4,0,2,6,0]; rC=[0,0,3,3,0,0,1,0]
# μέρος: μελωδία, βάσεις, κλίμακα, ταμπουράς, ψαλτήρι, τύμπανο, συνοδεία
F=[(None,[0,0,3,0,0,4,3,0],DIA,0,0,0,.50,0),(A,rA,DIA,.35,0,0,.7,1),(A,rA,DIA,.8,.5,.55,.85,0),(B,rB,DIA,.35,.35,.8,.85,1),(C,rC,CHR,.9,.6,.65,.85,0),(C,rC,CHR,.3,.35,.8,.85,1),(B,rB,DIA,.45,.75,.9,.95,.95),(A,rA,DIA,.45,.25,.45,.75,1),(None,[0,3,0,0],DIA,0,0,0,.5,0)]
# ταξίμι: η λύρα μόνη, ελεύθερα πάνω από το ταμπούρι. (όγδοα από την αρχή, διάρκεια, βαθμίδα, ένταση, νέα δοξαριά)
TX=[(2,6,4,.55,1),(8,.5,5,.6,0),(8.5,.5,4,.6,0),(9,1,3,.6,0),(10,4,4,.7,1),(15,1,4,.6,1),(16,1,5,.7,0),(17,2,6,.75,0),(19,.5,5,.7,0),(19.5,.5,6,.7,0),(20,5,5,.7,1),(25,1,4,.6,0),(26,3,3,.6,0),(30,1,2,.55,1),(31,1,3,.6,0),(32,1,4,.7,0),(33,2,6,.8,1),(35,6,7,.85,0),(41,.5,8,.8,0),(41.5,.5,7,.8,0),(42,1,6,.75,1),(43,1,5,.7,0),(44,1,4,.7,0),(45,.5,5,.65,0),(45.5,.5,4,.65,0),(46,2,3,.65,0),(48,1,2,.6,1),(49,1,1,.55,0),(50,5,0,.6,0)]
TE=[(2,3,4,.6,1),(5,1,3,.55,0),(6,1,2,.5,0),(7,2,1,.5,1),(9,1,2,.5,0),(10,1,1,.45,0),(11,9,0,.5,0)]
bars=sum(len(r) for _,r,*_ in F); T=bars*7*E+3.2; O={k:np.zeros((int(T*SR),2)) for k in('t','p','d','b')}
def put(k,y,t,pan):
    i=max(0,int((t+rng.normal(0,.006))*SR)); y=y[:len(O[k])-i]; a=(pan+1)*np.pi/4; O[k][i:i+len(y)]+=y[:,None]*[np.cos(a),np.sin(a)]
bar=0
LY=[]
for si,(mel,root,sc,vt,vp,vd,vb,vl) in enumerate(F):
    if mel is None: LY+=[(.25+(bar*7+a)*E,d*E,hz(k,sc),v,nb) for a,d,k,v,nb in (TX if si==0 else TE)]
    for j,r in enumerate(root):
        t0=.25+bar*7*E; last=si==len(F)-1 and j==len(root)-1; low=hz(r,sc,-1 if r<5 else -2); fifth=low*2**(42/72 if not(sc is CHR and r==1) else 24/72)
        pat=[(0,low,1.),(3,fifth,.62),(5,low*2,.72)]+([(2,low*2,.38),(6,fifth,.42)] if j%2 or mel is None else [(4,low*2,.35)])
        if last: pat=[(0,low,1.),(.35,fifth,.7),(.7,low*2,.8),(1.05,low*2*2**(42/72),.6),(1.4,low*4,.6)]
        for e,f,v in pat: put('b',tamb(f,3.2 if not last else 6,v*vb*rng.uniform(.88,1.06)),t0+e*E,-.22)
        
        if mel:
            e=0
            for q,(d,l) in enumerate(mel[j]):
                if vl: # η λύρα ακολουθεί τη μελωδία με ποικίλματα
                    t=t0+e*E; dd=l*E*(1 if l<5 else .80); nb=int(e==0 or l>=3); a=(.86 if e==0 else .74)*vl
                    if l>=3 and d<8 and (j+q)%2==0: LY+=[(t,.085,hz(d,sc),a,nb),(t+.085,.075,hz(d+1,sc),a,0),(t+.16,dd-.16,hz(d,sc),a,0)]
                    elif l==2 and j%4==1: LY+=[(t,dd*.62,hz(d,sc),a,nb),(t+dd*.62,dd*.16,hz(d+1,sc),a,0),(t+dd*.78,dd*.22,hz(d,sc),a,0)]
                    else: LY.append((t,dd,hz(d,sc),a,nb))
                f=hz(d,sc); t=t0+e*E; v=(1.05 if e==0 else .86)*rng.uniform(.92,1.05); du=min(3.6,l*E+1.5)
                if vt:
                    if l>=3 and j%2==0 and d<7: put('t',tamb(hz(d+1,sc),.10,v*vt*.45),t-.075,.05)
                    put('t',tamb(f,du,v*vt),t,.05)
                    if l>=5: put('t',tamb(f,2,v*vt*.45),t+3*E,.05); put('t',tamb(hz(d-3,sc),2,v*vt*.4),t+5*E,.05)
                if vp:
                    put('p',psal(f*2,du,v*vp),t+.004,.38)
                    if l>=3 and vp>.8: # τρέμολο
                        for z in range(1,int(l*E/.105)): put('p',psal(f*2,.9,v*vp*(.24+.16*z*.105/(l*E))),t+z*.105,.38)
                e+=l
        if vd:
            for e,k,v in [(0,'d',1),(3,'t',.55),(5,'d' if j%2 else 't',.5)]+([(6,'t',.3)] if j%4==3 else [])+([(2,'t',.18)] if j%2 else []): put('d',drum(k,v*vd*rng.uniform(.85,1.05)),t0+e*E,-.05)
        bar+=1
print('λύρα',lyra.calibrate()); y=lyra.render([(t,d,f*2,a,nb) for t,d,f,a,nb in LY],T,SR); O['l']=np.zeros((int(T*SR),2)); y=y[:len(O['l'])]; O['l'][:len(y)]=y[:,None]*[.72,.68]*.62
n=int(2.6*SR); tt=np.arange(n)/SR; ir=rng.normal(0,1,(n,2))*np.exp(-tt*2.7)[:,None]; ir=lfilter([.34],[1,-.66],ir,axis=0); ir[:int(.018*SR)]=0; ir/=np.sqrt((ir**2).sum(0))
mix=O['l']+O['t']*1.0+O['b']*.95+O['p']*1.0+O['d']*.48; send=O['l']*.95+O['t']*.8+O['b']*.45+O['p']*1.1+O['d']*.5; wet=np.stack([fftconvolve(send[:,c],ir[:,c])[:len(mix)] for c in(0,1)],1)
y=mix+.30*wet; y=sosfilt(butter(2,38,'hp',fs=SR,output='sos'),y,axis=0); y=np.tanh(y/np.abs(y).max()*1.15); y[-int(2*SR):]*=np.linspace(1,0,int(2*SR))[:,None]
import soundfile as sf; os.makedirs(H+'web/snd',exist_ok=True); w=H+'source_assets/speech/theme.wav'; sf.write(w,y*.7,SR); os.environ.get('STEMS') and sf.write(os.environ['STEMS'],O['l'],SR)
subprocess.run(['/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg','-v','error','-y','-i',w,'-af','loudnorm=I=-19:TP=-2:LRA=11,aresample=44100','-c:a','aac','-b:a','160k',H+'web/snd/theme.m4a'],check=True); os.remove(w); print('διάρκεια',round(len(y)/SR,1),'μέτρα',bars)
if os.environ.get('STEMS'): # έλεγχος: κάθε νότα της λύρας στη σωστή συχνότητα και χωρίς σφύριγμα
    m=O['l'].mean(1); bad=[]
    for t,d,f,a,nb in LY:
        if d<.2: continue
        s=m[int((t+.06)*SR):int((t+d-.03)*SR)]; H=np.abs(np.fft.rfft(s*np.hanning(len(s)),8*len(s))); k=np.arange(len(H))*SR/(8*len(s)); h=[H[(k>f*2*q*.95)&(k<f*2*q*1.05)].max() for q in range(1,9)]; b=(k>f*2*.95)&(k<f*2*1.05); c=1200*np.log2(k[b][H[b].argmax()]/(f*2))
        if h[0]<max(h)*.35 or abs(c)>25: bad.append((round(t,1),round(f*2),round(d,2),round(c),[int(20*np.log10(x/max(h))) for x in h]))
    print('νότες λύρας',len(LY),'προβληματικές',len(bad),bad[:8])
