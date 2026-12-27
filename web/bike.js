// Μοτοσυκλέτα: μοντέλο, φυσική, σκόνη
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {U} from './gfx.js';
const cl=THREE.MathUtils.clamp,lerp=THREE.MathUtils.lerp,damp=THREE.MathUtils.damp;
const WB=1.53,G9=9.81,TOP=[44,72,100,130,160,192]; // km/h ανά σχέση
function dress(m){ // ύφασμα, δέρμα, σκόνη δρόμου
  const n=m.name,cloth=/jacket|pants|bag2/.test(n)?1:/seat|glove|boot/.test(n)?.55:0,dust=/rubber/.test(n)?.34:/jacket|pants|helmet/.test(n)?.10:/screen|lens|tail|visor/.test(n)?0:/paint|helmet/.test(n)?.16:.30;
  if(/screen/.test(n)){m.transparent=true;m.depthWrite=false;m.side=THREE.DoubleSide;}
  m.customProgramCacheKey=()=>'bike'+cloth+'_'+dust; m.onBeforeCompile=s=>{s.uniforms.tNoise=U.tNoise;
   s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 vO,vON;').replace('#include <begin_vertex>','#include <begin_vertex>\nvO=position;vON=normal;');
   s.fragmentShader=s.fragmentShader.replace('#include <common>',`#include <common>
varying vec3 vO,vON; uniform sampler2D tNoise; vec4 tri(float k){ vec3 w=pow(abs(normalize(vON)),vec3(4.)); w/=w.x+w.y+w.z; return texture2D(tNoise,vO.yz*k)*w.x+texture2D(tNoise,vO.xz*k)*w.y+texture2D(tNoise,vO.xy*k)*w.z; } float dst;`)
    .replace('#include <map_fragment>',`vec4 n1=tri(1.3),n2=tri(6.); dst=${dust.toFixed(2)}*smoothstep(.40,.72,n1.r*.6+n2.b*.4)*(1.-.4*smoothstep(-.1,.9,vO.y)); diffuseColor.rgb*=mix(1.,.72+.56*n2.g,${(cloth*.8+.1).toFixed(2)}); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.30,.24,.17),dst);`)
    .replace('#include <roughnessmap_fragment>','float roughnessFactor=clamp(roughness*(.85+.3*n2.r)+dst*.5,.04,1.);').replace('#include <metalnessmap_fragment>','float metalnessFactor=metalness*(1.-dst);')
    .replace('#include <normal_fragment_maps>',cloth?`{ float h=tri(2.1).g*.020+tri(30.).b*.0016; vec3 P=-vViewPosition; vec3 a=dFdx(P),b=dFdy(P); vec3 r1=cross(b,normal),r2=cross(normal,a); float det=dot(a,r1); vec3 g=sign(det)*(dFdx(h)*r1+dFdy(h)*r2); normal=normalize(abs(det)*normal-g*${(cloth*.9).toFixed(2)}); }`:'');};
}
export class Bike{
  constructor(scene,world){this.w=world;this.scene=scene;this.root=new THREE.Group();this.pit=new THREE.Group();this.rol=new THREE.Group();this.root.rotation.order='YXZ';this.root.add(this.pit);this.pit.add(this.rol);scene.add(this.root);
    Object.assign(this,{x:0,z:0,y:0,psi:0,vx:0,vz:0,vy:0,lean:0,steer:0,pitch:0,air:false,spd:0,rpm:1200,gear:0,thr:0,shake:0,spin:0,spinF:0,comp:0,cv:0,rough:0,slip:0,wet:0,t:0,wheelie:0,odo:0});}
  async load(){const g=await new GLTFLoader().loadAsync('models/bike.glb');const P=this.P={};g.scene.updateMatrixWorld(true);for(const k of['body','fork','wheelF','wheelR','swing','rider','head'])P[k]=g.scene.getObjectByName(k);
    const c=new THREE.Group();c.position.x=-WB/2;this.rol.add(c);this.m=c;for(const k in P)c.add(P[k]);P.fork.attach(P.wheelF);P.rider.attach(P.head);this.forkY=P.fork.position.y;this.bodyY=0;this.fq=P.fork.quaternion.clone();this.wq=P.wheelF.quaternion.clone();
    const seen=new Set();c.traverse(o=>{if(o.isMesh){o.castShadow=o.receiveShadow=true;if(!seen.has(o.material)){seen.add(o.material);dress(o.material);}}}); this.lights=[...seen].filter(m=>/tail/.test(m.name));
    this.ax=new THREE.Vector3(-.454,.891,0).normalize();
    const N=this.dN=260,p=new Float32Array(N*3),a=new Float32Array(N*4);this.d=Array.from({length:N},()=>({l:0}));const bg=new THREE.BufferGeometry();bg.setAttribute('position',new THREE.BufferAttribute(p,3));bg.setAttribute('a',new THREE.BufferAttribute(a,4));
    this.dust=new THREE.Points(bg,new THREE.ShaderMaterial({transparent:true,depthWrite:false,uniforms:{h:{value:900},tN:U.tNoise},vertexShader:'attribute vec4 a; varying vec4 q; varying float r; uniform float h; void main(){ q=a; vec4 m=viewMatrix*vec4(position,1.); r=fract(position.x*3.7+a.w); gl_Position=projectionMatrix*m; gl_PointSize=min(a.x*h/max(-m.z,.4),420.); }',fragmentShader:'varying vec4 q; varying float r; uniform sampler2D tN; void main(){ vec2 u=gl_PointCoord-.5; float d=length(u)*2.; float n=texture2D(tN,gl_PointCoord*.35+q.w).r; float k=smoothstep(1.,.15,d+(n-.5)*.9)*q.y; if(k<.003) discard; gl_FragColor=vec4(mix(vec3(.62,.50,.36),vec3(.85,.72,.55),n)*q.z,k); }'}));this.dust.frustumCulled=false;this.scene.add(this.dust);}
  // επαναφορά: στο τελευταίο ελεύθερο σημείο, και αν ξαναπατηθεί σύντομα, όλο και πιο πίσω
  back(){const t=performance.now(),L=this.safes;if(t-(this.bt||-1e9)<8000&&L.length>1)L.pop();this.bt=t;return L[L.length-1]||this.safe;}
  place(x,z,psi,y){Object.assign(this,{x,z,psi,vx:0,vz:0,vy:0,lean:0,steer:0,wheelie:0,air:false,thr:0,wet:0});this.y=this.ys=this.w.floor(x,z,(y??this.w.H_(x,z)+1.2)+.4);this.wF=this.wR=this.y;this.sl=this.gv=0;this.stuck=0;this.pv=0;this.at=0;this.pitch=0;this.safe=[x,z,psi,this.y];if(!this.safes||y===undefined)this.safes=[this.safe];this.gl=this.ground();this.sync(0);}
  f(){return[Math.cos(this.psi),-Math.sin(this.psi)];}
  step(dt,I){ const w=this.w,[fx,fz]=this.f(),rx=-fz,rz=fx; let v=this.vx*fx+this.vz*fz,u=this.vx*rx+this.vz*rz; // εμπρός, δεξιά
    const h0=w.H_(this.x,this.z),over=w.floor(this.x,this.z,this.y+.35)-h0>.06,s=over?0:w.surface(this.x,this.z),moat=this.y-h0<2&&w.sp_(2,1,this.x,this.z)>.45,mu=[.92,.74,.62][s],hF=this.wF,hR=this.wR,gy=(hF+hR)/2,slope=this.sl=damp(this.sl||0,Math.atan2(hF-hR,WB),22,dt),gr=!this.air||this.at<.16;
    const kmh=Math.abs(v)*3.6; this.thr=damp(this.thr,I.t,8,dt);
    if(gr){
      if(I.t>0.02){const P=62000*this.thr,a=Math.min(P/(265*Math.max(v,3)),mu*7.6+G9*.85*Math.max(0,Math.sin(slope))*cl((1.02-slope)/.16,0,1));v+=a*dt*(v<0?1.6:1);} 
      if(I.b>0){if(v>.25)v=Math.max(0,v-(3+8.2*mu)*I.b*dt);else v=Math.max(v-2.6*I.b*dt,-2.6);} 
      if(I.h)v-=Math.sign(v)*Math.min(Math.abs(v),4.2*mu*dt);
      v-=(.0016*v*Math.abs(v)+Math.sign(v)*Math.min(Math.abs(v)*2,[.22,.34,.62][s]+(I.t<.05?.5:0)))*dt; v-=G9*Math.sin(slope)*dt*.85;
      if(I.t<.02&&I.b<.02&&Math.abs(v)<.35&&Math.abs(slope)<.5)v*=Math.exp(-6*dt);
      const grip=(I.h?1.5:[9,5.5,4.4][s]);u*=Math.exp(-grip*dt);
      // στροφή: κλίση στη μεγάλη ταχύτητα, τιμόνι στη μικρή
      const mx=Math.atan(mu*1.02)*cl((v-1.5)/7,0,1),tl=I.s*mx*(1-.18*cl((kmh-90)/90,0,1)),rate=lerp(3.4,2.1,cl(kmh/140,0,1));this.lean+=cl(tl-this.lean,-rate*dt,rate*dt)*Math.min(1,.35+Math.abs(tl-this.lean)*2.2);
      this.steer=damp(this.steer,I.s*lerp(.62,.05,cl(kmh/45,0,1)),9,dt);
      const lo=v*Math.tan(this.steer)/WB,hi=v>1?G9*Math.tan(this.lean)/v:0,k=cl((v-3)/5,0,1);let yr=lerp(lo,hi,k)*(I.h?1.55:1);yr=cl(yr,-2.4,2.4);this.yr=yr;this.psi-=yr*dt;
      const [nx,nz]=this.f(),c=1-Math.exp(-grip*dt*1.6),tx=nx*v,tz=nz*v,ox=fx*v+rx*u,oz=fz*v+rz*u;this.vx=lerp(ox,tx,c);this.vz=lerp(oz,tz,c);
    } else {this.lean=damp(this.lean,I.s*.35,2,dt);this.psi-=I.s*.5*dt;this.vx*=1-.02*dt;this.vz*=1-.02*dt;}
    this.slip=Math.abs(this.vx*-this.f()[1]+this.vz*this.f()[0]);
    this.x+=this.vx*dt;this.z+=this.vz*dt;
    // άκρη του χάρτη: γυρίζει πίσω
    {const m=14,x0=w.X0+m,x1=w.X0+(w.nx-1)*w.S-m,z1=-w.Y0-m,z0=-w.Y0-(w.ny-1)*w.S+m,X=cl(this.x,x0,x1),Z=cl(this.z,z0,z1);if(X!==this.x||Z!==this.z){const ex=X!==this.x,c=Math.cos(this.psi)*(ex?-1:1),s=Math.sin(this.psi)*(ex?1:-1);this.x=X;this.z=Z;this.psi=Math.atan2(s,c);this.vx*=ex?-.4:.4;this.vz*=ex?.4:-.4;this.lean=0;}}
    // τοίχοι: δύο κύκλοι στους τροχούς, στο ύψος που πατάει ο καθένας
    const [cx,cz]=this.f();for(const q of[.62,-.62]){const r=w.push(this.x+cx*q,this.z+cz*q,.40,Math.max(this.air?this.y:-9,q>0?this.wF:this.wR));if(r){const [ox,oz,nx,nz]=r;this.x+=ox;this.z+=oz;const vn=this.vx*nx+this.vz*nz;if(vn<0){const im=-vn;this.vx-=nx*vn*1.12;this.vz-=nz*vn*1.12;const f=cl(1-im*.035,.35,1);this.vx*=f;this.vz*=f;if(im>1.5){this.shake=Math.min(1,this.shake+im*.07);this.hit=Math.max(this.hit||0,im);}const t=nx*cz-nz*cx; if(q>0)this.psi+=cl(t*im*.05,-.05,.05);}
      const t=nx*cz-nz*cx;if(q>0&&I.t>.1&&nx*cx+nz*cz<0&&Math.abs(t)>.12)this.psi+=Math.sign(t)*1.5*dt;}} // με γκάζι γλιστρά κατά μήκος του τοίχου
    // κατακόρυφα
    const g2=this.ground();const dg=this.gv=damp(this.gv||0,cl((g2-this.gl)/dt,-14,14),this.air?60:16,dt);this.gl=g2;
    if(this.air){this.vy-=G9*dt;this.y+=this.vy*dt;this.at=(this.at||0)+dt;if(this.y<=g2){this.y=g2;const im=Math.max(0,dg-this.vy);this.cv-=im*.55;if(im>3)this.shake=Math.min(1,this.shake+im*.05);this.air=false;this.vy=dg;if(this.at>.35)this.land=im;this.at=0;}}
    else{this.vy-=G9*dt;const ny=this.y+this.vy*dt;if((ny>g2+.012&&Math.hypot(this.vx,this.vz)>5)||this.y>g2+.16){this.air=true;this.y=ny;this.at=0;}else{this.y=g2;this.vy=cl(dg,-14,14);}}
    this.ys=Math.max(damp(this.ys??this.y,this.y,this.air?60:32,dt),this.y-.22);
    const sp=Math.hypot(this.vx,this.vz),amp=[.010,.007,.012][s]*cl(sp/9,0,1.4),b=Math.sin(this.odo*[7.3,2.9,3.4][s])*.6+Math.sin(this.odo*[13.1,5.7,6.1][s]+1.3)*.4;this.odo+=sp*dt;this.rough=damp(this.rough,this.air?0:amp*b,40,dt);
    const acc=(v-(this.pv??v))/dt;this.pv=v;this.acc=damp(this.acc||0,cl(acc,-11,9),6,dt);this.cv+=(-this.comp*170-this.cv*15-(this.air?-1.2:0))*dt;this.comp=cl(this.comp+this.cv*dt,-.14,.07);
    const wl=!this.air&&this.acc>5.2&&I.t>.9&&v<16?cl((this.acc-5.2)*.07,0,.16):0;this.wheelie=damp(this.wheelie,wl,wl?2.5:5,dt);
    this.pitch=this.air?damp(this.pitch,cl(Math.atan2(this.vy,sp+4)*.6,-.4,.4),1.5,dt):damp(this.pitch,slope,18,dt);
    this.spin-=v/.325*dt*(this.air&&I.t>.5?1.6:1);this.spinF-=v/.335*dt;this.spd=v;this.s=s;
    let gi=this.gear;const kk=Math.abs(v)*3.6;if(kk>TOP[gi]*.93&&gi<5){gi++;this.sh=.16;}else if(gi>0&&kk<TOP[gi-1]*.62){gi--;this.sh=.1;}this.gear=gi;this.sh=Math.max(0,(this.sh||0)-dt);const tr=1350+cl(kk/TOP[gi],0,1.05)*7400+(gi===0&&kk<14?this.thr*2600:0)+(this.air?this.thr*1800:0);this.rpm=damp(this.rpm,tr,11,dt);
    if(gy<-.55||moat){this.wet+=dt;this.vx*=1-2.8*dt;this.vz*=1-2.8*dt;}else{this.wet=0;if(!this.air&&sp>2&&gy>1&&(this.st=(this.st||0)+dt)>1){this.st=0;if(Math.abs(slope)<.35&&w.clear(this.x,this.z,1.4,this.y)){this.safe=[this.x,this.z,this.psi,this.y];this.safes.push(this.safe);if(this.safes.length>40)this.safes.shift();}}}
    this.stuck=I.t>.3&&sp<.6?(this.stuck||0)+dt:0;
    this.shake*=Math.exp(-4.5*dt); }
  ground(){const [c,s]=this.f(),w=this.w,h=WB/2,up=.45;this.wF=w.wheel(this.x+c*h,this.z+s*h,c,s,(this.air?this.y:this.wF??this.y)+up);this.wR=w.wheel(this.x-c*h,this.z-s*h,c,s,(this.air?this.y:this.wR??this.y)+up);return Math.max((this.wF+this.wR)/2,-1.6);}
  sync(dt){const P=this.P;if(!P)return;this.gl??=this.ground();this.root.position.set(this.x,this.ys??this.y,this.z);this.root.rotation.set(0,this.psi,0);this.pit.rotation.z=this.pitch;const wh=this.wheelie;this.m.position.set(-WB/2,0,0);this.rol.rotation.x=this.lean;this.rol.rotation.z=wh;this.rol.position.set(-WB/2*(1-Math.cos(wh)),Math.sin(wh)*WB/2,0);
    const c=this.comp+this.rough,dive=cl(-(this.acc||0)*.0045,-.03,.045);P.body.position.y=c;P.body.rotation.z=0;P.rider.position.y=c*1.25-.004;P.rider.rotation.x=this.lean*.05;P.rider.rotation.z=cl((this.acc||0)*.006,-.045,.03);P.head.rotation.y=-cl(this.lean*.45+this.steer*.7,-.6,.6);P.head.rotation.x=-this.lean*.42;P.head.rotation.z=-P.rider.rotation.z*1.5;
    const vis=-cl(this.steer*.85+this.lean*.06,-.30,.30);P.fork.quaternion.setFromAxisAngle(this.ax,vis).multiply(this.fq);P.fork.position.y=this.forkY;P.wheelF.quaternion.copy(this.wq).multiply(this.qz(this.spinF,'qf'));P.wheelR.rotation.set(0,0,this.spin);}
  qz(a,k){this[k]??=new THREE.Quaternion();return this[k].setFromAxisAngle(this.zv??=new THREE.Vector3(0,0,1),a);}
  dusty(dt,H){const sp=Math.hypot(this.vx,this.vz),[fx,fz]=this.f();this.de=(this.de||0)+(!this.air&&this.y>.4?dt*[3,26,15][this.s||0]*cl(sp/14,0,1.7)*(1+this.slip*.5+(this.thr>.8&&sp<9?1.4:0)):0);
    for(const q of this.d){if(q.l>0){q.l-=dt;q.x+=q.vx*dt;q.y+=q.vy*dt;q.z+=q.vz*dt;q.vx*=1-1.9*dt;q.vz*=1-1.9*dt;q.vy*=1-1.5*dt;q.s+=dt*(1.5-q.s*.28);}else if(this.de>1){this.de--;q.m=q.l=1.1+Math.random()*1.2;q.x=this.x-fx*.95+(Math.random()-.5)*.25;q.z=this.z-fz*.95+(Math.random()-.5)*.25;q.y=this.y+.1;q.vx=this.vx*.22+(Math.random()-.5)*1.1;q.vz=this.vz*.22+(Math.random()-.5)*1.1;q.vy=.35+Math.random()*.8;q.s=.28+Math.random()*.25;q.k=Math.random();q.o=[.05,.15,.10][this.s||0]*(.6+Math.random()*.7);}}
    const g=this.dust.geometry.attributes;this.d.forEach((q,i)=>{g.position.setXYZ(i,q.x||0,q.y||0,q.z||0);const f=q.l>0?q.l/q.m:0;g.a.setXYZW(i,q.s||0,q.l>0?q.o*Math.min(1,f*1.3)*Math.min(1,(1-f)*8):0,1.0,q.k||0);});g.position.needsUpdate=g.a.needsUpdate=true;this.dust.material.uniforms.h.value=H;}
}
export class Sound{
  constructor(ctx){const C=this.c=ctx||new AudioContext(),o=this.out=C.createGain();o.gain.value=.55;const cp=this.cp=C.createDynamicsCompressor();o.connect(cp);cp.connect(C.destination);const n=C.createBuffer(1,C.sampleRate*2,C.sampleRate),d=n.getChannelData(0);for(let i=0;i<d.length;i++)d[i]=Math.random()*2-1;const ns=()=>{const s=C.createBufferSource();s.buffer=n;s.loop=true;s.start();return s;},fl=(t,f,q=1)=>{const b=C.createBiquadFilter();b.type=t;b.frequency.value=f;b.Q.value=q;return b;},gn=v=>{const g=C.createGain();g.gain.value=v;return g;};
    // δικύλινδρος 270°: ανομοιόμορφη ακολουθία εκρήξεων ως περιοδικό κύμα
    const N=48,re=new Float32Array(N),im=new Float32Array(N);for(let k=1;k<N;k++){const e=Math.exp(-k*.075)*(k%2?.82:1);const a=-2*Math.PI*k*.375;re[k]=e*(1+.86*Math.cos(a))/Math.pow(k,.35);im[k]=e*.86*Math.sin(a)/Math.pow(k,.35);}this.wv=C.createPeriodicWave(re,im);
    this.o=C.createOscillator();this.o.setPeriodicWave(this.wv);this.o2=C.createOscillator();this.o2.setPeriodicWave(this.wv);this.o2.detune.value=9;const ws=C.createWaveShaper(),cv=new Float32Array(1024);for(let i=0;i<1024;i++){const x=i/511.5-1;cv[i]=Math.tanh(x*2.6);}ws.curve=cv;this.pre=gn(.4);this.lp=fl('lowpass',500,.8);const pk=fl('peaking',170,1.1);pk.gain.value=7;const pk2=fl('peaking',620,1.4);pk2.gain.value=4;this.eg=gn(0);this.o.connect(this.pre);this.o2.connect(this.pre);this.pre.connect(ws);ws.connect(this.lp);this.lp.connect(pk);pk.connect(pk2);pk2.connect(this.eg);this.eg.connect(o);this.o.start();this.o2.start();
    const am=gn(0);const ino=ns();this.ig=gn(0);ino.connect(fl('bandpass',900,.6)).connect(am);this.o.connect(am.gain);am.connect(this.ig);this.ig.connect(o);
    this.wn=fl('bandpass',500,.5);this.wg=gn(0);ns().connect(this.wn).connect(this.wg).connect(o);this.tn=fl('lowpass',420,.7);this.tg=gn(0);ns().connect(this.tn).connect(this.tg).connect(o);this.sg=gn(0);ns().connect(fl('bandpass',1500,2.5)).connect(this.sg).connect(o);
    this.amb=new Audio('ambience.mp3');this.amb.loop=true;this.ag=gn(.5);C.createMediaElementSource(this.amb).connect(this.ag).connect(o);this.amb.play().catch(()=>{}); this.ns=ns;this.fl=fl;this.gn=gn;}
  upd(b,sea){const t=this.c.currentTime,q=(p,v,k=.04)=>p.setTargetAtTime(v,t,k),f=b.rpm/120,th=b.thr*(b.sh>0?.15:1),sp=Math.abs(b.spd);q(this.o.frequency,f);q(this.o2.frequency,f);q(this.lp.frequency,260+b.rpm*.10+th*1900);q(this.pre.gain,.28+th*.5);q(this.eg.gain,.10+th*.13+b.rpm/9000*.05);q(this.ig.gain,.02+th*.10);q(this.wg.gain,Math.min(.34,sp*sp*.00022));q(this.wn.frequency,300+sp*22);q(this.tg.gain,b.air?0:Math.min(.22,sp*.011)*[1,.8,.6][b.s||0]);q(this.tn.frequency,[620,380,300][b.s||0]+sp*9);q(this.sg.gain,!b.air&&b.slip>1.6?Math.min(.10,b.slip*.018):0);q(this.ag.gain,.18+sea*.7,.5);}
  thud(v){const s=this.ns(),g=this.gn(Math.min(.9,v*.07)),f=this.fl('lowpass',220+v*30,1),t=this.c.currentTime;s.connect(f).connect(g).connect(this.out);g.gain.exponentialRampToValueAtTime(.001,t+.32);s.stop(t+.4);}
}
