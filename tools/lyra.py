"""Λύρα με δοξάρι: φυσικό μοντέλο χορδής (τριβή κόλλησης-ολίσθησης), σώμα και θόρυβος δοξαριού."""
import numpy as np
from numba import njit
from scipy.signal import lfilter,iirpeak,butter,sosfilt,resample_poly
OS=88200
@njit(cache=True)
def bow(f,v,pr,beta,comp,g,pole,noise,seed=-.12):
    n=len(f); N=4096; a=np.zeros(N); b=np.zeros(N); out=np.zeros(n); lp=0.; w=0
    for i in range(n):
        D=OS/f[i]-comp
        if v[i]>1e-4 and (i==0 or v[i-1]<=1e-4): # η δοξαριά πιάνει τη χορδή καθαρά, στη θεμελιώδη
            for q in range(int(D)+3): h=seed*.35*(1-2*(q/D)); a[(w-q)%N]=h; b[(w-q)%N]=-h
        d1=D*beta; d2=D*(1-beta)
        def_=w-d1; k=int(np.floor(def_)); fr=def_-k; bo=b[k%N]*(1-fr)+b[(k+1)%N]*fr
        def_=w-d2; k=int(np.floor(def_)); fr=def_-k; no=a[k%N]*(1-fr)+a[(k+1)%N]*fr
        lp=(1-pole)*bo*g+pole*lp; br=-lp; nr=-no; vb=v[i]*(1+noise[i]); dv=vb-(br+nr)
        x=abs(dv*(5.-4.*pr[i]))+.75; t=x**-4.; t=min(.98,max(.01,t)); nv=dv*t if v[i]>1e-5 else 0.
        a[w%N]=br+nv; b[w%N]=nr+nv; out[i]=bo; w+=1
    return out
def raw(f,v,pr,seed=1):
    r=np.random.default_rng(seed); nz=lfilter([.25],[1,-.75],r.normal(0,1,len(f)))*.10
    return bow(f,v,pr,.08,COMP,.975,.60,nz)
COMP=2.0
def calibrate():
    """διόρθωση κουρδίσματος: πόσα δείγματα καθυστέρησης προσθέτει το φίλτρο"""
    global COMP
    for _ in range(3):
        E=[]
        for f in(220.,293.66,440.,587.3):
            n=OS; y=raw(np.full(n,f),np.full(n,.08),np.full(n,.90))[OS//4:]; y=y*np.hanning(len(y)); X=np.abs(np.fft.rfft(y,len(y)*6)); k=np.arange(len(X))*OS/(len(y)*6); m=(k>f*.9)&(k<f*1.1); E.append(OS/k[m][X[m].argmax()]-OS/f)
        COMP+=float(np.median(E))
    return COMP,E
def render(notes,T,sr=44100,seed=3):
    """notes: (αρχή, διάρκεια, συχνότητα, ένταση, νέα δοξαριά)"""
    n=int(T*OS); r=np.random.default_rng(seed); ts=np.arange(n)/OS; lf=np.zeros(n); vv=np.zeros(n); lf[:]=np.log2(notes[0][2]); last=None
    for q,(t,d,f,a,nb) in enumerate(notes):
        i=int(t*OS); j=min(n,int((t+d)*OS)); m=j-i; x=np.arange(m)/OS; lf[i:]=np.log2(f)
        vib=np.clip((x-.28)/.45,0,1)*.0075*np.sin(2*np.pi*(5.1+.25*r.normal())*x+r.uniform(0,6))*(d>.55); lf[i:j]+=vib
        nxt=notes[q+1] if q+1<len(notes) else None; tied=nxt is not None and nxt[0]-(t+d)<.02 and not nxt[4]
        env=np.ones(m)*a*(.90+.16*np.sin(np.pi*np.clip(x/max(d,.01),0,1)))
        if nb or last is None or t-last>.03: env*=np.clip(x/.055,0,1)**.7*(1 if last is not None and t-last<.03 else 1)
        if not tied: env*=np.clip((d-x)/(.05 if nxt is not None and nxt[0]-(t+d)<.02 else .16),0,1)**.8
        vv[i:j]=env; last=t+d
    k=int(.030*OS); w=np.hanning(k); w/=w.sum(); lf=np.convolve(np.r_[np.full(k,lf[0]),lf,np.full(k,lf[-1])],w,'same')[k:-k]  # γλίστρημα του νυχιού
    k=int(.012*OS); w=np.hanning(k); w/=w.sum(); vv=np.convolve(vv,w,'same')
    y=raw(2**lf,np.where(vv>2e-3,.034+.052*np.clip(vv,0,1.1),0)*np.clip(vv/.10,0,1),.84+.08*np.clip(vv,0,1),seed); on=np.convolve(vv>.004,np.ones(int(.05*OS))/int(.05*OS),'same'); y=y*np.clip(on*1.2,0,1)
    y=resample_poly(y,sr,OS); o=y*.55  # σώμα: μικρό αχλαδόσχημο ηχείο
    for fc,Q,g in((285,4,.9),(470,5,1.0),(780,5,.55),(1250,4,.75),(1900,4,.55),(2900,3.5,.40)): bb,aa=iirpeak(fc,Q,sr); o=o+g*lfilter(bb,aa,y)
    # συμπαθητικές χορδές στο ρε και στο λα
    for f in(146.83,220.0,293.66):
        P=int(sr/f); a=np.zeros(P+2); a[0]=1; a[P]=-.497; a[P+1]=-.497; o=o+.012*lfilter([1],a,y)
    o=o*np.clip(np.interp(np.arange(len(o))/sr,ts[::200],np.sqrt(np.clip(vv[::200],0,1.2))),0,1.1)
    o=sosfilt(butter(2,[170,7200],'bp',fs=sr,output='sos'),o); return o/np.abs(o).max()
