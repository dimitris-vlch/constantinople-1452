// Πολεμιστές: σκελετός με αντίστροφη κινηματική, κινήσεις, ομαδική απόδοση με υφή οστών
import * as THREE from 'three';
import {U,gz} from './gfx.js';
import {Faces,FACES} from './faces.js';
export const NB=24,CAP=560; const BI={pelvis:0,chest:1,head:2,uaR:3,faR:4,haR:5,uaL:6,faL:7,haL:8,thR:9,shR:10,ftR:11,thL:12,shL:13,ftL:14,weap:15,shield:16,bow:17,arrow:18,capeA:19,capeB:20,capeC:21,skF:22,skB:23};
const cl=THREE.MathUtils.clamp,lerp=THREE.MathUtils.lerp,sst=(a,b,x)=>{x=cl((x-a)/(b-a),0,1);return x*x*(3-2*x);};
// ---------- υλικό
const VP=`
attribute vec4 acol; attribute vec2 bi,bw; attribute float iRow; attribute vec3 iA,iB; uniform highp sampler2D tB;
mat4 bm(float b){ int r=int(iRow+.5),c=int(b+.5)*3; vec4 x=texelFetch(tB,ivec2(c,r),0),y=texelFetch(tB,ivec2(c+1,r),0),z=texelFetch(tB,ivec2(c+2,r),0); return transpose(mat4(x,y,z,vec4(0.,0.,0.,1.))); }
mat4 skinM(){ return bm(bi.x)*bw.x+bm(bi.y)*bw.y; }`;
export function warMaterial(tB){
  const m=new THREE.MeshStandardMaterial({roughness:.6,metalness:0,side:THREE.DoubleSide,envMapIntensity:1}); m.customProgramCacheKey=()=>'war1';
  m.onBeforeCompile=s=>{Object.assign(s.uniforms,{tB:{value:tB},tNoise:U.tNoise});
   s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\n'+VP+'\nvarying vec3 vRP,vRN,vCol; flat out float vM;')
    .replace('#include <beginnormal_vertex>','mat4 SK=skinM(); vec3 objectNormal=normalize(mat3(SK)*normal+vec3(0.,1e-6,0.));').replace('#include <begin_vertex>',`vec3 transformed=(SK*vec4(position,1.)).xyz; vRP=position; vRN=normal; vM=floor(acol.a*255.+.5); vCol=acol.rgb*acol.rgb*4.; if(vM==1.||vM==11.) vCol*=iA; if(vM==2.) vCol*=iB;`);
   s.fragmentShader=s.fragmentShader.replace('#include <common>',`#include <common>
varying vec3 vRP,vRN,vCol; flat in float vM; uniform sampler2D tNoise; float hB,rO,mE;
vec4 tri(float k){ vec3 w=pow(abs(normalize(vRN)),vec3(4.)); w/=w.x+w.y+w.z; return texture2D(tNoise,vRP.zy*k)*w.x+texture2D(tNoise,vRP.xz*k)*w.y+texture2D(tNoise,vRP.xy*k)*w.z; }
float sd(float d){ float w=fwidth(d); return 1.-smoothstep(-w,w,d); }
float seg(vec2 p,vec2 a,vec2 b,float r){ vec2 q=p-a,c=b-a; return length(q-c*clamp(dot(q,c)/dot(c,c),0.,1.))-r; }`)
    .replace('#include <map_fragment>',`vec4 n1=tri(1.7),n2=tri(9.); vec3 C=vCol; int M=int(vM+.5); hB=0.; rO=.7; mE=0.; float fw=length(fwidth(vRP)); float dust=smoothstep(.55,.0,vRP.y)*smoothstep(.35,.6,n1.r)*.55;
 if(M==1||M==2||M==14){ C*=.72+.5*n1.g+.12*(n2.r-.5); vec3 aN=abs(normalize(vRN)); vec2 q=vec2(aN.x>aN.z?vRP.z:vRP.x,vRP.y); float k=exp(-fw*4000.*.30),k2=exp(-fw*420.*.5); vec2 t=q*4000.; float tw=sin((t.x+t.y)*.5),th=sin(t.x)*step(0.,tw)+sin(t.y)*step(tw,0.); float sl=texture2D(tNoise,q*vec2(46.,2.2)).r+texture2D(tNoise,q.yx*vec2(46.,2.2)+.37).r-1.;
  C*=1.+.16*th*k+.30*sl*k2; C*=1.+.55*pow(1.-abs(dot(normalize(vViewPosition),normalize(vNormal))),3.); hB=n1.g*.0022+(th*.00006+tw*.00004)*k+sl*.00022*k2; rO=.88; }
 else if(M==0){ C*=.86+.28*n1.r; C=mix(C,C*vec3(1.15,.80,.74),n2.g*.35); vec4 n3=tri(31.); C*=.90+.20*n3.r; hB=n3.g*.00026+n2.b*.0002; rO=.47+.12*n2.r; }
 else if(M==3){ vec4 n3=tri(26.); C*=(.6+.8*n1.r)*(.82+.36*n3.g); hB=n3.r*.00034+n2.r*.0005+n1.b*.0012; rO=.50+.3*n2.g; dust*=.45+.55*smoothstep(.22,.02,vRP.y); float cz=sin(vRP.y*150.+n1.r*9.+sin(atan(vRP.x,abs(vRP.z)-.1)*2.)*1.6)*smoothstep(.05,.10,vRP.y)*smoothstep(.24,.14,vRP.y); hB+=cz*.0011; C*=1.+.16*cz; }
 else if(M==4){ float sc=smoothstep(.60,.72,n2.r); C*=.52+.5*n1.g; C=mix(C,C*vec3(.42,.27,.17),smoothstep(.56,.74,n1.r*.6+n2.g*.4)*.75); hB=n2.r*.00016+n1.b*.0009; rO=.30+.30*n1.r+.14*sc; mE=1.-smoothstep(.62,.8,n1.r)*.5; }
 else if(M==5){ C*=.62+.62*n1.g; hB=n2.r*.00018+n1.b*.0007; rO=.28+.26*n2.g; mE=1.; }
 else if(M==6){ vec3 a=abs(vRN); vec2 u=vec2(vRP.y>1.36&&vRP.y<1.75?atan(vRP.z,vRP.x)*.105:(a.x>a.z?vRP.z:vRP.x),vRP.y)*118.; vec2 f=fract(u)-.5,f2=fract(u+.5)-.5; float r1=abs(length(f)-.43),r2=abs(length(f2)-.43),k=exp(-fw*118.*1.1); float ra=1.-smoothstep(.05,.15,r1),rb=(1.-smoothstep(.05,.15,r2)),up=step(0.,f.x*f2.x+f.y*f2.y); float ring=mix(.60,max(ra*(.72+.5*f.y),rb*(.72+.5*f2.y)),k); C*=mix(.10,1.15,ring)*(.7+.5*n1.g); C=mix(C,C*vec3(.5,.33,.22),smoothstep(.55,.75,n1.r)*.5); hB=ring*.0016*k; rO=.40+.2*n1.r; mE=.92*mix(.35,1.,ring); }
 else if(M==7){ C*=.65+.7*texture2D(tNoise,vRP.zy*vec2(6.,.8)).g; hB=n2.r*.0003+texture2D(tNoise,vRP.zy*vec2(14.,1.1)).r*.0004; rO=.72; }
 else if(M==8){ float st=texture2D(tNoise,vec2(atan(vRP.z,vRP.x)*3.1+vRP.y*.8,vRP.y*.9)).r; C*=.45+1.1*st*n2.r*1.6; hB=st*.0012; rO=.75; }
 else if(M==13){ rO=.85; }
 else if(M==11){ C*=.75+.5*n2.r; rO=.7; }
 else if(M==12){ rO=.08; }
 else if(M==9){ vec2 p=vec2(vRP.z,vRP.y-.06); float ed=length(vec2(p.x/.29,p.y>0.?p.y/.36:p.y/.66)); vec3 red=vec3(.20,.014,.014),gd=vec3(.58,.40,.14);
   float g=max(sd(abs(p.x)-.021)*step(-.40,p.y)*step(p.y,.285),sd(abs(p.y-.02)-.021)*step(abs(p.x),.225)); g=max(g,sd(abs(ed-.885)-.022)); vec2 q=vec2(abs(p.x),abs(p.y-.02)); vec2 e=vec2(q.x-.080,abs(q.y-.110)-.024); float arc=max(abs(length(e*vec2(.62,1.))-.021)-.0068,-e.x); g=max(g,sd(arc)); g=max(g,sd(seg(q,vec2(.080,.064),vec2(.080,.156),.0075))); float wr=smoothstep(.60,.70,n1.b*.55+n2.r*.45); vec3 wood=vec3(.20,.12,.065); C=mix(mix(red,gd,g),wood,wr*.75)*(.72+.5*n1.g); hB=g*.0010+n2.r*.0012-wr*.0012; rO=mix(.42,.7,wr); mE=g*(1.-wr)*.75; }
 else if(M==10){ vec2 p=vRP.zy; float r=length(p),a=atan(p.y,p.x); vec3 bs=mix(vec3(.030,.085,.085),vec3(.18,.03,.02),step(.205,r)); float st=min(max(abs(p.x),abs(p.y)),max(abs(p.x+p.y),abs(p.x-p.y))*.7071)-.105; float g=sd(abs(st)-.007); g=max(g,sd(abs(r-.205)-.008)); g=max(g,sd(abs(r-.268)-.008)); float t=abs(fract(a/6.2832*16.)-.5); g=max(g,sd(length(vec2((t)*r*.39,r-.236))-.0125)); float wr=smoothstep(.58,.70,n1.b*.55+n2.r*.45); C=mix(mix(bs,vec3(.62,.44,.17),g),vec3(.16,.10,.06),wr*.75)*(.7+.5*n1.g); hB=g*.0012+n2.r*.0014-wr*.001; rO=mix(.45,.7,wr); mE=g*(1.-wr)*.8; }
 C=mix(C,vec3(.25,.20,.14),dust*.55*(1.-step(8.5,vM)*step(vM,10.5))); diffuseColor.rgb=C;`)
    .replace('#include <roughnessmap_fragment>','float roughnessFactor=clamp(rO+dust*.3,.05,1.);').replace('#include <metalnessmap_fragment>','float metalnessFactor=mE*(1.-dust*.7);')
    .replace('#include <normal_fragment_maps>','{ vec3 P=-vViewPosition; vec3 a=dFdx(P),b=dFdy(P); vec3 r1=cross(b,normal),r2=cross(normal,a); float det=dot(a,r1); vec3 g=sign(det)*(dFdx(hB)*r1+dFdy(hB)*r2); normal=normalize(abs(det)*normal-g*.9); }');
  }; return m; }
function depthMat(tB){const m=new THREE.MeshDepthMaterial({side:THREE.DoubleSide});m.customProgramCacheKey=()=>'warD';m.onBeforeCompile=s=>{s.uniforms.tB={value:tB};s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\n'+VP).replace('#include <begin_vertex>','vec3 transformed=(skinM()*vec4(position,1.)).xyz;');};return m;}
const MID={byz:0,selA:1,selB:2,selC:3},HI=6;
export class Army{
  constructor(scene){this.scene=scene;this.data=new Float32Array(NB*3*4*CAP);this.tex=new THREE.DataTexture(this.data,NB*3,CAP,THREE.RGBAFormat,THREE.FloatType);this.tex.needsUpdate=true;this.free=Array.from({length:CAP},(_,i)=>CAP-1-i);this.g=new THREE.Group();scene.add(this.g);this.g.visible=false;}
  async load(){const [man,ab]=await Promise.all([(await fetch('models/war.json')).json(),gz('models/war.bin')]);setJ(man.joints);this.faces=new Faces();const fl=this.faces.load(this.g,this.tex);const mt=this.mat=warMaterial(this.tex),dm=depthMat(this.tex);this.T={};
    const caps={hero:[2,2],byz:[40,60,60],selA:[40,60,220],selB:[40,60,220],selC:[30,60,160],arrow:[200],mid:[36,36,36,36]};
    for(const k in caps)this.T[k]=caps[k].map((cap,l)=>{const e=man.mesh[k][l],ib=new THREE.InterleavedBuffer(new Float32Array(ab,e.o,e.v*6),6),g=new THREE.InstancedBufferGeometry(),i8=new THREE.InterleavedBuffer(new Int8Array(ab,e.o,e.v*24),24),u8=new THREE.InterleavedBuffer(new Uint8Array(ab,e.o,e.v*24),24);
      g.setAttribute('position',new THREE.InterleavedBufferAttribute(ib,3,0));g.setAttribute('normal',new THREE.InterleavedBufferAttribute(i8,3,12,true));g.setAttribute('acol',new THREE.InterleavedBufferAttribute(u8,4,16,true));g.setAttribute('bi',new THREE.InterleavedBufferAttribute(u8,2,20,false));g.setAttribute('bw',new THREE.InterleavedBufferAttribute(u8,2,22,true));g.setIndex(new THREE.BufferAttribute(new Uint32Array(ab,e.o+e.v*24,e.i),1));
      for(const [n,s] of [['iRow',1],['iA',3],['iB',3]])g.setAttribute(n,new THREE.InstancedBufferAttribute(new Float32Array(cap*s),s).setUsage(THREE.DynamicDrawUsage));g.instanceCount=0;const m=new THREE.Mesh(g,mt);m.customDepthMaterial=dm;m.frustumCulled=false;m.castShadow=m.receiveShadow=true;this.g.add(m);return {m,g,cap,n:0};});await fl;}
  row(){return this.free.pop();} release(r){if(r!==undefined)this.free.push(r);}
  begin(){for(const k in this.T)for(const t of this.T[k])t.n=0;this.faces.begin();}
  put(type,lod,row,A,Bc,f,d=0){if(f&&lod==0)this.faces.put(f,d);const L=this.T[type],mi=MID[type];let t=L[Math.min(lod,L.length-1)];if(lod==0&&mi!==undefined&&(d>5.5||t.n>=HI))t=this.T.mid[mi];if(t.n>=t.cap)return;const i=t.n++,a=t.g.attributes;a.iRow.array[i]=row;a.iA.array.set(A,i*3);a.iB.array.set(Bc,i*3);}
  end(){this.faces.end();for(const k in this.T)for(const t of this.T[k]){t.g.instanceCount=t.n;t.m.visible=t.n>0;if(t.n)for(const n of['iRow','iA','iB']){t.g.attributes[n].needsUpdate=true;}}this.tex.needsUpdate=true;}
  // απλή θέση (βέλη στον αέρα): βάση x=κατεύθυνση
  raw(row,b,p,d,s=1){const h=Math.hypot(d[0],d[2])||1e-6,z=[-d[2]/h,0,d[0]/h],y=[z[1]*d[2]-z[2]*d[1],z[2]*d[0]-z[0]*d[2],z[0]*d[1]-z[1]*d[0]];const o=(row*NB+b)*12,D=this.data;for(let i=0;i<3;i++){D[o+i*4]=d[i]*s;D[o+i*4+1]=y[i]*s;D[o+i*4+2]=z[i]*s;D[o+i*4+3]=p[i];}}
}
// ---------- πόζα: επίπεδος πίνακας
const F=['px','py','pz','pyaw','plean','proll','cyaw','clean','croll','hyaw','hlean','hroll','rx','ry','rz','bx','by','bz','ex','ey','ez','lx','ly','lz','nx','ny','nz','ux','uy','uz','sp','frx','fry','frz','frw','frp','flx','fly','flz','flw','flp','rsw','lsw','draw','tilt','tiltr','lift'];
export const FI=Object.fromEntries(F.map((k,i)=>[k,i])),NF=F.length;
const mk=(o,base)=>{const a=new Float32Array(base||NF);if(o)for(const k in o)a[FI[k]]=o[k];return a;};
const GUARD=mk({py:-.045,clean:.06,cyaw:-.22,pyaw:-.18,hlean:.02,rx:.20,ry:1.17,rz:.33,bx:.42,by:.90,bz:-.12,ex:.90,ey:-.42,ez:0,lx:.36,ly:1.20,lz:-.13,nx:.97,ny:.05,nz:-.12,ux:-.05,uy:1,uz:0,frx:-.20,frz:.15,frw:-.55,flx:.21,flz:-.12,flw:.08});
const EASY=mk({py:-.012,clean:.0,rx:.06,ry:.86,rz:.30,bx:.75,by:-.62,bz:.18,ex:-.6,ey:-.75,ez:0,lx:.16,ly:1.02,lz:-.33,nx:.45,ny:.05,nz:-.88,ux:0,uy:1,uz:0,cyaw:0,pyaw:0,frx:-.03,frz:.13,frw:-.3,flx:.04,flz:-.13,flw:.25},GUARD);
const RUN=mk({py:-.05,clean:.20,cyaw:0,pyaw:0,rx:.12,ry:1.08,rz:.34,bx:.35,by:.90,bz:.22,lx:.30,ly:1.12,lz:-.20,nx:.85,nz:-.5},GUARD);
const BOW=mk({pyaw:-.75,cyaw:-1.15,clean:.02,hyaw:0,sp:1,rx:.38,ry:1.40,rz:.06,bx:0,by:1,bz:.2,ex:1,ey:0,ez:0,lx:.60,ly:1.46,lz:-.06,nx:1,ny:0,nz:0,ux:0,uy:.97,uz:.24,frx:-.24,frz:.10,frw:-1.2,flx:.24,flz:-.06,flw:-.2},GUARD);
const BOWI=mk({pyaw:-.3,cyaw:-.45,sp:1,rx:.12,ry:1.08,rz:.22,lx:.36,ly:1.10,lz:-.26,nx:.86,ny:-.45,nz:-.05,ux:.40,uy:.82,uz:.4,frx:-.16,flx:.18,frw:-.7},BOW);
const K=(base,...ks)=>{const out=[];let c=base;for(const [t,o] of ks){c=mk(o,c);out.push([t,c]);}return out;};
const G=Object.fromEntries(F.map((k,i)=>[k,GUARD[i]]));
export const CLIP={
  slash1:{hit:.36,end:.86,keys:K(GUARD,[0,{}],[.20,{cyaw:-.80,pyaw:-.35,croll:.06,clean:-.06,rx:-.12,ry:1.60,rz:.42,bx:-.55,by:.72,bz:.42,ex:.45,ey:.65,ez:.4,lx:.40,lz:-.10}],[.35,{cyaw:.10,pyaw:.0,clean:.18,px:.10,py:-.09,rx:.56,ry:1.36,rz:.10,bx:.93,by:.22,bz:-.12,ex:.1,ey:-.45,ez:-.88,flx:.42}],[.46,{cyaw:.62,pyaw:.15,clean:.26,px:.13,rx:.30,ry:1.02,rz:-.26,bx:.35,by:-.48,bz:-.80,ex:-.3,ey:-.6,ez:-.6,lx:.26,ly:1.16,lz:-.34}],[.86,{...G}])},
  slash2:{hit:.33,end:.80,keys:K(GUARD,[0,{cyaw:.3}],[.18,{cyaw:.62,pyaw:.15,clean:.05,px:.05,rx:.20,ry:1.40,rz:-.28,bx:-.15,by:.55,bz:-.82,ex:.7,ey:.3,ez:.2,lx:.28,ly:1.15,lz:-.34}],[.32,{cyaw:-.05,clean:.15,px:.14,py:-.08,rx:.58,ry:1.30,rz:.12,bx:.97,by:.08,bz:.12,ex:0,ey:-.15,ez:.98,flx:.44}],[.43,{cyaw:-.62,pyaw:-.35,clean:.12,rx:.16,ry:1.14,rz:.56,bx:.10,by:-.22,bz:.96,ex:-.95,ey:-.2,ez:.1}],[.80,{...G}])},
  over:{hit:.50,end:1.10,keys:K(GUARD,[0,{}],[.30,{cyaw:-.42,clean:-.20,py:.0,rx:-.02,ry:1.84,rz:.14,bx:-.78,by:.55,bz:.05,ex:.55,ey:.80,ez:0,lx:.42,ly:1.28,lz:-.12}],[.49,{cyaw:.05,clean:.30,px:.18,py:-.13,rx:.56,ry:1.50,rz:.03,bx:.93,by:.36,bz:0,ex:.36,ey:-.93,ez:0,flx:.52,frx:-.26}],[.60,{clean:.46,py:-.17,rx:.46,ry:1.02,rz:-.02,bx:.84,by:-.54,bz:-.04,ex:-.54,ey:-.84,ez:0}],[.76,{}],[1.10,{...G}])},
  thrust:{hit:.40,end:.92,keys:K(GUARD,[0,{}],[.24,{cyaw:-.75,pyaw:-.4,rx:-.18,ry:1.26,rz:.36,bx:.98,by:.10,bz:-.12,ex:.1,ey:-.99,ez:0}],[.39,{cyaw:.34,pyaw:.05,clean:.22,px:.20,py:-.12,rx:.60,ry:1.34,rz:.06,bx:.99,by:.05,bz:-.06,flx:.54,frx:-.28}],[.52,{}],[.92,{...G}])},
  block:{end:9e9,keys:K(GUARD,[0,{}],[.12,{py:-.17,px:.03,cyaw:.02,clean:.24,hlean:-.10,lx:.50,ly:1.42,lz:.05,nx:1,ny:.06,nz:.0,rx:-.08,ry:1.40,rz:.38,bx:-.20,by:.93,bz:.18,frx:-.30,flx:.32}],[9e8,{}])},
  parry:{end:.34,keys:K(GUARD,[0,{py:-.17,px:.03,cyaw:.02,clean:.24,hlean:-.10,lx:.50,ly:1.42,lz:.05,nx:1,ny:.06,nz:.0,rx:-.08,ry:1.40,rz:.38,bx:-.20,by:.93,bz:.18,frx:-.30,flx:.32}],[.07,{px:-.14,cyaw:.30,clean:.02,lx:.30,ly:1.36,lz:-.02,py:-.20}],[.34,{py:-.17,px:.03,cyaw:.02,clean:.24,hlean:-.10,lx:.50,ly:1.42,lz:.05,nx:1,ny:.06,nz:.0,rx:-.08,ry:1.40,rz:.38,bx:-.20,by:.93,bz:.18,frx:-.30,flx:.32}])},
  deflect:{end:.46,keys:K(GUARD,[0,{py:-.17,px:.03,cyaw:.02,clean:.24,hlean:-.10,lx:.50,ly:1.42,lz:.05,nx:1,ny:.06,nz:.0,rx:-.08,ry:1.40,rz:.38,bx:-.20,by:.93,bz:.18,frx:-.30,flx:.32}],[.09,{px:.12,cyaw:-.62,clean:.10,lx:.56,ly:1.50,lz:-.30,nx:.72,nz:-.68,rx:-.16,ry:1.55,rz:.44}],[.24,{}],[.46,{...G}])},
  bounce:{end:.46,keys:K(GUARD,[0,{}],[.09,{px:-.10,cyaw:-.60,clean:-.16,rx:-.08,ry:1.58,rz:.52,bx:-.45,by:.80,bz:.40,lx:.26,ly:1.08,lz:-.30}],[.22,{}],[.46,{...G}])},
  stag:{end:1.5,keys:K(GUARD,[0,{}],[.13,{px:-.18,clean:-.36,cyaw:.46,croll:.14,hlean:-.34,rx:-.02,ry:1.02,rz:.60,bx:.30,by:-.30,bz:.90,lx:.02,ly:.98,lz:-.56,nx:.35,nz:-.92,py:-.10,frx:-.34,flx:.16}],[.45,{clean:.34,hlean:.34,py:-.24,px:-.08,cyaw:.18,croll:.06,rx:.16,ry:.92,rz:.44,by:-.62,bx:.55,bz:.40}],[.80,{clean:.28,cyaw:.02,croll:-.05}],[1.15,{clean:.32,py:-.20}],[1.5,{...G}])},
  sweep:{hit:.42,end:1.02,keys:K(GUARD,[0,{}],[.24,{cyaw:-1.12,pyaw:-.55,clean:.10,py:-.14,rx:-.16,ry:1.22,rz:.44,bx:-.72,by:.12,bz:.68,ex:.6,ey:.0,ez:.8,lx:.36,lz:-.02}],[.41,{cyaw:.05,pyaw:.0,clean:.22,px:.12,py:-.17,rx:.58,ry:1.20,rz:.12,bx:.99,by:.02,bz:-.05,ex:.05,ey:-.05,ez:-.99,flx:.44}],[.56,{cyaw:.92,pyaw:.30,clean:.20,px:.12,rx:.16,ry:1.12,rz:-.36,bx:-.05,by:-.08,bz:-.99,ex:-.99,ey:0,ez:0,lx:.18,ly:1.16,lz:-.42}],[.70,{}],[1.02,{...G}])},
  lunge:{hit:.44,end:1.06,keys:K(GUARD,[0,{}],[.24,{cyaw:-.92,pyaw:-.5,px:-.06,py:-.14,clean:.10,rx:-.24,ry:1.24,rz:.38,bx:.98,by:.12,bz:-.12,ex:.1,ey:-.99,ez:0,lx:.46,ly:1.30}],[.43,{cyaw:.46,pyaw:.15,clean:.38,px:.30,py:-.24,rx:.64,ry:1.30,rz:.04,bx:.99,by:.0,bz:-.04,flx:.66,frx:-.42,frp:-.4,lx:.10,ly:1.10,lz:-.44}],[.60,{}],[1.06,{...G}])},
  hurt:{end:.52,keys:K(GUARD,[0,{}],[.09,{px:-.12,clean:-.30,cyaw:.35,croll:.12,hlean:-.3,rx:.10,ry:1.10,rz:.50,bx:.5,by:.5,bz:.6,lx:.22,ly:1.05,lz:-.40,py:-.09}],[.26,{clean:.10,px:-.14,cyaw:.12}],[.52,{...G}])},
  dodge:{end:.46,keys:K(GUARD,[0,{}],[.13,{py:-.27,clean:.42,lx:.34,ly:1.10,lz:-.02,rx:.05,rz:.36}],[.30,{py:-.20,clean:.28}],[.46,{...G}])},
  shove:{hit:.24,end:.66,keys:K(GUARD,[0,{}],[.12,{cyaw:.42,lx:.18,ly:1.22,lz:-.08,px:-.05,nx:1,nz:0}],[.24,{cyaw:-.55,pyaw:-.3,clean:.22,px:.24,py:-.12,lx:.56,ly:1.26,lz:-.06,flx:.56}],[.38,{}],[.66,{...G}])},
  shoot:{hit:.72,end:1.15,keys:K(BOWI,[0,{}],[.22,{...Object.fromEntries(F.map((k,i)=>[k,BOW[i]])),rx:.42,draw:.001}],[.60,{rx:-.03,ry:1.49,rz:.13,draw:1,cyaw:-1.28}],[.72,{draw:1}],[.75,{draw:0,rx:-.17,ry:1.47,rz:.24}],[.90,{}],[1.15,{...Object.fromEntries(F.map((k,i)=>[k,BOWI[i]]))}])},
  aim:{end:9e9,keys:K(BOWI,[0,{}],[.20,{...Object.fromEntries(F.map((k,i)=>[k,BOW[i]])),rx:.42,draw:.001}],[.55,{rx:-.03,ry:1.49,rz:.13,draw:1,cyaw:-1.28}],[9e8,{}])},
  loose:{end:.40,keys:K(BOW,[0,{rx:-.17,ry:1.47,rz:.24,cyaw:-1.28,draw:0}],[.16,{}],[.40,{...Object.fromEntries(F.map((k,i)=>[k,BOWI[i]]))}])},
  cheer:{end:2.4,keys:K(EASY,[0,{}],[.35,{rx:.10,ry:1.98,rz:.24,bx:.12,by:.99,bz:.08,ex:1,ey:0,ez:0,clean:-.12,hlean:-.22,lx:.30,ly:1.20,lz:-.36}],[.75,{ry:1.86,by:.9,bx:.35}],[1.15,{ry:2.0,bx:.06}],[1.55,{ry:1.87,bx:.3}],[1.95,{ry:1.98,bx:.08}],[2.4,{...Object.fromEntries(F.map((k,i)=>[k,EASY[i]]))}])},
  raise:{end:9e9,keys:K(EASY,[0,{}],[.9,{rx:.12,ry:2.0,rz:.20,bx:.05,by:1,bz:.05,ex:1,ey:0,ez:0,clean:-.09,hlean:-.18,lx:.10,ly:.98,lz:-.44,nx:.35,ny:.0,nz:-.94}],[9e8,{}])},
  dieB:{end:9e9,keys:K(GUARD,[0,{}],[.12,{clean:-.34,hlean:-.4,px:-.08,rx:.1,ry:1.2,rz:.55,bx:.3,by:.4,bz:.8,lx:.15,ly:1.1,lz:-.5,nz:-.8,nx:.4}],[.50,{tilt:-.62,py:-.24,clean:-.20,frx:.12,flx:.30,rx:-.1,ry:1.55,rz:.62,ly:1.45,lz:-.66,lx:-.05}],[.80,{tilt:-1.50,py:-.05,lift:.13,clean:.04,hlean:-.10,frx:-.02,flx:.10,fly:.10,frz:.22,flz:-.20,frp:-.7,flp:-.5,rx:.05,ry:1.42,rz:.70,bx:.1,by:.2,bz:.97,lx:-.02,ly:1.30,lz:-.72,nx:1,ny:.1,nz:0}],[.90,{tilt:-1.45}],[1.0,{tilt:-1.50}],[9e8,{}])},
  dieF:{end:9e9,keys:K(GUARD,[0,{}],[.16,{clean:.55,hlean:.5,py:-.16,rx:.30,ry:1.0,rz:.3,lx:.25,ly:1.05,lz:-.1}],[.55,{py:-.50,clean:.62,frx:-.32,frp:-1.0,fry:.10,flx:-.02,hlean:.6,rx:.35,ry:1.05,rz:.42,bx:.8,by:-.5,bz:.3}],[1.02,{tilt:1.44,py:-.06,lift:.15,clean:.0,hlean:.05,frx:-.05,flx:.06,fry:-.02,frp:-1.3,flp:-1.3,rx:.16,ry:1.66,rz:.46,lx:.14,ly:1.50,lz:-.52,nx:-.9,ny:.2}],[1.12,{tilt:1.40}],[1.22,{tilt:1.45}],[9e8,{}])},
  fall:{end:9e9,keys:K(GUARD,[0,{}],[.3,{clean:-.3,hlean:-.35,rx:.1,ry:1.75,rz:.55,bx:.2,by:.7,bz:.6,lx:.1,ly:1.70,lz:-.6,frx:.25,fry:.15,flx:-.15,fly:.05}],[.6,{rx:.25,ry:1.55,rz:.65,lx:.25,ly:1.85,lz:-.5,frx:-.1,flx:.30,fly:.2}],[.9,{rx:.0,ry:1.80,rz:.5,frx:.2,flx:-.05}],[9e8,{}])},
};
const cr=(a,b,c,d,t0,t1,t2,t3,t)=>{const h=t2-t1,u=(t-t1)/h,m1=t2>t0?(c-a)/(t2-t0)*h:0,m2=t3>t1?(d-b)/(t3-t1)*h:0,u2=u*u,u3=u2*u;return (2*u3-3*u2+1)*b+(u3-2*u2+u)*m1+(-2*u3+3*u2)*c+(u3-u2)*m2;};
function sample(c,t,out){const k=c.keys;let i=0;while(i<k.length-2&&t>k[i+1][0])i++;const A=k[Math.max(0,i-1)],P=k[i],Q=k[i+1],D=k[Math.min(k.length-1,i+2)];if(t>=Q[0]||Q[0]>1e6){const s=Q[0]>1e6?P[1]:Q[1];out.set(s);return;}
  const still=D[0]>1e6;for(let j=0;j<NF;j++){const b=P[1][j],cc=Q[1][j];out[j]=b===cc?b:cr(i?A[1][j]:b,b,cc,still?cc:D[1][j],i?A[0]:P[0],P[0],Q[0],still?Q[0]+.3:D[0]===Q[0]?Q[0]+.3:D[0],t);}}
// ---------- σκελετός
let J=null;const REST={};function setJ(j){J=j;for(const [s,k] of [[1,'R'],[-1,'L']]){const d=[0,-Math.cos(38*Math.PI/180),s*Math.sin(38*Math.PI/180)];REST['a'+k]=basis(d,[1,0,0]);}REST.leg=basis([0,-1,0],[1,0,0]);}
const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],nrm=a=>{const l=Math.hypot(a[0],a[1],a[2])||1e-9;return[a[0]/l,a[1]/l,a[2]/l];},add=(a,b,k=1)=>[a[0]+b[0]*k,a[1]+b[1]*k,a[2]+b[2]*k],orth=(v,d)=>{const k=dot(v,d);return[v[0]-d[0]*k,v[1]-d[1]*k,v[2]-d[2]*k];};
function basis(d,x){d=nrm(d);x=nrm(orth(x,d));const z=cross(d,x);return[...d,...x,...z];} // στήλες
const mulT=(A,Bm)=>{const o=new Array(9);for(let c=0;c<3;c++)for(let r=0;r<3;r++)o[c*3+r]=A[r]*Bm[c]+A[3+r]*Bm[3+c]+A[6+r]*Bm[6+c];return o;}; // A·Bᵀ
const mul=(A,Bm)=>{const o=new Array(9);for(let c=0;c<3;c++)for(let r=0;r<3;r++)o[c*3+r]=A[r]*Bm[c*3]+A[3+r]*Bm[c*3+1]+A[6+r]*Bm[c*3+2];return o;};
const ap=(A,v)=>[A[0]*v[0]+A[3]*v[1]+A[6]*v[2],A[1]*v[0]+A[4]*v[1]+A[7]*v[2],A[2]*v[0]+A[5]*v[1]+A[8]*v[2]];
export const rot=(yaw,lean,roll)=>{const cy=Math.cos(yaw),sy=Math.sin(yaw),cp=Math.cos(-lean),sp=Math.sin(-lean),cr=Math.cos(roll),sr=Math.sin(roll);const Y=[cy,0,-sy,0,1,0,sy,0,cy],P=[cp,sp,0,-sp,cp,0,0,0,1],Rm=[1,0,0,0,cr,sr,0,-sr,cr];return mul(mul(Y,P),Rm);};
function ik(a,t,l1,l2,pole){let v=add(t,a,-1),d=Math.hypot(...v);const m=l1+l2-.004,u=[v[0]/d,v[1]/d,v[2]/d];d=cl(d,Math.abs(l1-l2)+.03,m);const c=(l1*l1+d*d-l2*l2)/(2*l1*d),s=Math.sqrt(Math.max(0,1-c*c)),p=nrm(orth(pole,u));const k=[a[0]+u[0]*l1*c+p[0]*l1*s,a[1]+u[1]*l1*c+p[1]*l1*s,a[2]+u[2]*l1*c+p[2]*l1*s],e=add(a,u,d);return{k,e,d1:nrm(add(k,a,-1)),d2:nrm(add(e,k,-1)),p};}
const I3=[1,0,0,0,1,0,0,0,1],tmp=new Float32Array(NF);let seed=1;const rn=()=>{seed=(seed*16807)%2147483647;return seed/2147483647;};
export class Fighter{
  constructor(army,type,o={}){this.a=army;this.type=type;this.row=army.row();this.x=0;this.y=0;this.z=0;this.psi=0;this.vx=0;this.vz=0;this.scale=o.scale||(.97+rn()*.06);this.A=o.A||[1,1,1];this.B=o.B||[1,1,1];this.ph=rn();this.act=null;this.at=0;this.rate=1;this.P=new Float32Array(GUARD);this.from=new Float32Array(NF);this.bl=1;this.mode=o.mode||(type=='selC'?'bow':'sword');this.stance=1;this.look=[0,0];this.cape=[.1,.1,.1];this.cv=[0,0,0];this.aim=0;this.w={};this.idle=rn()*10;this.lod=0;this.climb=null;this.spin=0;this.grip=[0,0,0];this.tip=[0,0,0];this.vr=1;const fs=FACES[type]||[0];this.face=o.face??fs[Math.floor(rn()*fs.length)];this.tone=type=='hero'?1:.9+rn()*.2;this.ex=[0,0,0,0];this.bk=rn()*4;this.gz=[0,0];this.gt=0;}
  mood(dt){const e=this.ex,a=this.act,dead=a&&a[0]=='d'&&a[1]=='i';this.bk-=dt;if(this.bk<-.16)this.bk=1.6+rn()*4.2;const b=this.bk<0?Math.sin(-this.bk/.16*Math.PI):0,c=a&&CLIP[a],sh=dead?.35:this.talk>.02?this.talk:a=='cheer'||a=='fall'?1:a=='hurt'?.75:c&&c.hit&&a!='shoot'?sst(.02,c.hit*.6,this.at)*(1-sst(c.hit+.12,c.hit+.40,this.at)):a=='shove'?.6:0;e[0]=dead?Math.min(.8,this.at*.9):Math.max(b,a=='hurt'?.55*(1-sst(.1,.45,this.at)):0);e[1]+=(sh-e[1])*(1-Math.exp(-14*dt));this.gt-=dt;if(this.gt<0){this.gt=.5+rn()*2.2;this.gz=[(rn()-.5)*.34,(rn()-.5)*.14-.02];}if(!dead){e[2]+=(this.gz[0]-e[2])*Math.min(1,dt*26);e[3]+=(this.gz[1]-e[3])*Math.min(1,dt*26);}}
  free(){this.a.release(this.row);this.row=undefined;}
  play(n,rate=1){this.from.set(this.P);this.bl=0;this.act=n;this.at=0;this.rate=rate;this.hitDone=false;return this;}
  stop(){if(this.act){this.from.set(this.P);this.bl=0;this.act=null;}}
  get clip(){return this.act&&CLIP[this.act];}
  // υπολογισμός πόζας
  pose(dt){ const T=tmp,sp=Math.hypot(this.vx,this.vz),c=Math.cos(this.psi),s=Math.sin(this.psi),vf=this.vx*c-this.vz*s,vr=this.vx*s+this.vz*c;this.idle+=dt;
    if(this.act){this.at+=dt*this.rate;const C=CLIP[this.act];if(this.at>=C.end){this.from.set(this.P);this.bl=0;this.act=null;}}
    const run=sst(2.2,4.2,sp),st=this.stance; if(this.act)sample(CLIP[this.act],this.at,T);else{const b=this.mode=='bow'?BOWI:GUARD,k=(1-st);for(let i=0;i<NF;i++)T[i]=lerp(lerp(b[i],EASY[i],k*(this.mode=='bow'?0:1)),this.mode=='bow'?b[i]:RUN[i],run*.95);}
    if(this.bl<1){this.bl=Math.min(1,this.bl+dt/.11);const k=this.bl*this.bl*(3-2*this.bl);for(let i=0;i<NF;i++)T[i]=lerp(this.from[i],T[i],k);} this.P.set(T);
    const dead=this.act&&this.act[0]=='d'&&this.act[1]=='i'||this.act=='fall',P=T,f=FI; if(!dead){const b=Math.sin(this.idle*1.9);P[f.py]+=b*.004;P[f.clean]+=b*.012;P[f.ry]+=b*.006;P[f.ly]+=b*.005;P[f.cyaw]+=Math.sin(this.idle*.7)*.02;}
    // βηματισμός
    if(!dead&&!this.climb){const fr=Math.min(.78+.165*sp,1.62),k=sst(.12,.9,sp);this.ph=(this.ph+fr*dt*(sp>.05?1:0))%1;if(k>0){const stn=lerp(.64,.36,run),D=Math.min(sp*stn/fr,1.25),ux=vf/(sp||1),uz=vr/(sp||1);for(const [q,o,z] of [['fr',0,.10],['fl',.5,-.10]]){const p=(this.ph+o)%1;let a,y=0,pt=0;if(p<stn){a=.5-p/stn;pt=run*.0+(a<-.25?(-.25-a)*2.2:0)*-1;}else{const u=(p-stn)/(1-stn);a=-.5+u*u*(3-2*u);y=Math.sin(u*Math.PI)*(.07+.05*Math.min(sp,5)*(run*.75+.25));pt=-Math.sin(Math.min(1,u*1.4)*Math.PI)*(.35+.65*run)+u*.25;}
        const bx=lerp(P[f[q+'x']],a*D*ux+.02+run*.05,k),bz=lerp(P[f[q+'z']],a*D*uz+z*(1-.25*run),k);P[f[q+'x']]=bx;P[f[q+'z']]=bz;P[f[q+'y']]+=y*k;P[f[q+'p']]=lerp(P[f[q+'p']],pt*(ux>=-.2?1:-.4),k);P[f[q+'w']]=lerp(P[f[q+'w']],q=='fr'?-.12:.12,k*.85);}
       const w=this.ph*2*Math.PI,bob=Math.cos(w*2)*(.016+.022*run)*k,sw=Math.sin(w)*k;P[f.py]+=-bob-.012*k-.03*run;P[f.pyaw]+=sw*.10*ux;P[f.pz]+=Math.sin(w+.4)*.016*k;P[f.plean]+=.05*k*ux+.05*run;P[f.clean]+=(.05*Math.min(sp,2.5)/2.5*ux)*(this.act?.4:1);if(!this.act){P[f.cyaw]-=sw*.12*ux;P[f.rx]+=-Math.cos(w)*(.05+.10*run)*k;P[f.ry]+=Math.abs(sw)*.04*run;P[f.lx]+=Math.cos(w)*(.03+.05*run)*k;}else P[f.cyaw]-=sw*.03;}
      }
    if(this.climb){const q=this.climb.p*3.2,w=q*Math.PI,L=this.climb.lean,h=Math.sin(w),h2=Math.sin(w+Math.PI);P[f.clean]=L+.05;P[f.plean]=L*.8;P[f.cyaw]=h*.10;P[f.pyaw]=-h*.08;P[f.py]=-.06;P[f.sp]=1;P[f.rx]=.40+(1.5+.2*h)*Math.tan(L)*.62;P[f.ry]=1.52+.22*h;P[f.rz]=.20;P[f.lx]=.40+(1.5+.2*h2)*Math.tan(L)*.62;P[f.ly]=1.50+.22*h2;P[f.lz]=-.21;P[f.nx]=-.35;P[f.ny]=.2;P[f.nz]=-.9;P[f.bx]=.12;P[f.by]=.55;P[f.bz]=.82;P[f.frx]=.24+.10*h;P[f.fry]=.17+.17*h2;P[f.frz]=.12;P[f.flx]=.24+.10*h2;P[f.fly]=.17+.17*h;P[f.flz]=-.12;P[f.frp]=P[f.flp]=.1;P[f.hlean]=-.35;}
    return P;}
  solve(P,dt){ const f=FI,W=this.w,D=this.a.data,ro=this.row*NB*12,S=this.scale;
    // ρίζα: θέση, γωνία, κλίση πτώσης
    let Rr=rot(this.psi,P[f.tilt]+this.spin,P[f.tiltr]);const O=[this.x,this.y+P[f.lift]*S,this.z];
    const put=(b,R,p,r,k=1)=>{const w=mul(Rr,R),q=ap(Rr,p),o=ro+b*12;for(let i=0;i<3;i++){const a=w[i]*S*k,bb=w[3+i]*S*k,c=w[6+i]*S*k;D[o+i*4]=a;D[o+i*4+1]=bb;D[o+i*4+2]=c;D[o+i*4+3]=O[i]+q[i]*S-(a*r[0]+bb*r[1]+c*r[2]);}};
    const Rp=rot(P[f.pyaw],P[f.plean],P[f.proll]),pp=[P[f.px],J.pelvis[1]+P[f.py],P[f.pz]];put(0,Rp,pp,J.pelvis);put(22,Rp,pp,J.pelvis);put(23,Rp,pp,J.pelvis);
    const Rc=rot(P[f.cyaw],P[f.clean],P[f.croll]),cp=add(pp,ap(Rp,[0,J.chest[1]-J.pelvis[1],0]));put(1,Rc,cp,J.chest);const C=v=>add(cp,ap(Rc,add(v,J.chest,-1)));
    const hy=cl(P[f.cyaw]*.25+this.look[0],-1.3,1.3),Rh=rot(hy,P[f.hlean]+P[f.clean]*.25+this.look[1],P[f.hroll]);const np=C([0,1.50,0]);put(2,Rh,np,[0,1.50,0]);W.head=add(np,ap(Rh,[.10,.165,0]));W.Rh=Rh;
    // χέρια
    const spc=P[f.sp],tilt=this.aim*spc,ta=(v)=>{if(!tilt)return v;const c=Math.cos(tilt),s=Math.sin(tilt),y=v[1]-1.44;return[v[0]*c-y*s,1.44+v[0]*s+y*c,v[2]];},td=v=>{if(!tilt)return v;const c=Math.cos(tilt),s=Math.sin(tilt);return[v[0]*c-v[1]*s,v[0]*s+v[1]*c,v[2]];};
    const tg=(x,y,z)=>{const a=C([x,y,z]),b=ta([x,y,z]);return[lerp(a[0],b[0],spc),lerp(a[1],b[1],spc),lerp(a[2],b[2],spc)];},dr=(x,y,z)=>{const a=ap(Rc,[x,y,z]),b=td([x,y,z]);return nrm([lerp(a[0],b[0],spc),lerp(a[1],b[1],spc),lerp(a[2],b[2],spc)]);};
    const arm=(k,s,t,grip)=>{const sh=C(J['ua'+k]),pole=add(ap(Rc,[-.45,-.85,s*.55]),[0,-.15,0]),q=ik(sh,t,.285,.33,pole),bend=[-q.p[0],-q.p[1],-q.p[2]],b=s>0?3:6,rest=REST['a'+k];put(b,mulT(basis(q.d1,bend),rest),sh,J['ua'+k]);const Rf=mulT(basis(q.d2,bend),rest);put(b+1,Rf,q.k,J['fa'+k]);const wr=add(q.k,q.d2,.255),xh=add(orth(grip,q.d2),bend,.08);put(b+2,mulT(basis(q.d2,xh),rest),wr,J['ha'+k]);return q;};
    const bow=this.mode=='bow',bd=dr(P[f.bx],P[f.by],P[f.bz]),ed=dr(P[f.ex],P[f.ey],P[f.ez]),ln=dr(P[f.nx],P[f.ny],P[f.nz]),lu=dr(P[f.ux],P[f.uy],P[f.uz]);
    const qr=arm('R',1,tg(P[f.rx],P[f.ry],P[f.rz]),bow?lu:bd),ql=arm('L',-1,tg(P[f.lx],P[f.ly],P[f.lz]),bow?lu:[lu[0],lu[1],lu[2]]);
    { const y=bd,x=nrm(orth(ed,y)),z=cross(x,y),R=[...x,...y,...z];put(15,R,qr.e,[0,0,0],bow?0:1);this.grip=qr.e;W.tip=add(qr.e,y,this.type=='selB'?.62:.86);W.mid=add(qr.e,y,.5); }
    const lb=(()=>{const x=ln,y=nrm(orth(lu,x)),z=cross(x,y);return[...x,...y,...z];})();put(16,lb,add(ql.e,ln,.045),[0,0,0],bow||this.noShield?0:1);W.shield=add(ql.e,ln,.1);put(17,lb,ql.e,[0,0,0],bow?1:0);
    const dw=P[f.draw],rs=add(ql.e,ap(lb,[-.125,0,0]));let nk=rs;if(dw>.01){nk=[lerp(rs[0],qr.e[0],Math.min(1,dw*1.2)),lerp(rs[1],qr.e[1],Math.min(1,dw*1.2)),lerp(rs[2],qr.e[2],Math.min(1,dw*1.2))];}put(18,(()=>{const x=nrm(add(add(ql.e,lu,.03),nk,-1)),y=nrm(orth(lu,x));return[...x,...y,...cross(x,y)];})(),nk,[0,0,0],bow&&dw>0&&dw<=1?1:0);if(bow&&!(dw>0)){const o=ro+18*12,q=ap(Rr,rs);for(let i=0;i<3;i++){D[o+i*4]=D[o+i*4+1]=D[o+i*4+2]=0;D[o+i*4+3]=O[i]+q[i]*S;}}W.nock=nk;W.bowG=ql.e;
    W.kn=[];
    for(const [k,b,s,q] of [['R',9,1,'fr'],['L',12,-1,'fl']]){const hp=add(pp,ap(Rp,add(J['th'+k],J.pelvis,-1))),yw=P[f[q+'w']]+(this.climb?0:P[f.pyaw]*.0),fp=P[f[q+'p']];const Rt=rot(yw,-fp,0),ank=add([P[f[q+'x']],P[f[q+'y']]+Math.max(0,-fp)*.10+.0,P[f[q+'z']]],ap(rot(yw,0,0),[0,.085,0])),pole=[Math.cos(yw)*.9+.3,.12,-Math.sin(yw)*.9+s*.10],r=ik(hp,ank,.425,.42,pole);W.kn.push(r.k);put(b,mulT(basis(r.d1,r.p),REST.leg),hp,J['th'+k]);put(b+1,mulT(basis(r.d2,r.p),REST.leg),r.k,J['sh'+k]);put(b+2,Rt,r.e,J['ft'+k]);}
    if(this.type=='hero'){const sp=Math.hypot(this.vx,this.vz),wn=Math.sin(this.idle*2.1)*.05+Math.sin(this.idle*3.7+1)*.03,tg_=[.06+sp*.09+wn*.5,.10+sp*.13+wn+Math.abs(this.yv||0)*.03,.12+sp*.15+wn*1.6];for(let i=0;i<3;i++){const h=Math.min(dt,.033);this.cv[i]+=((tg_[i]-(P[f.clean]*.6)-this.cape[i])*60-this.cv[i]*8)*h;this.cape[i]+=this.cv[i]*h;}let [a0,a1,a2]=this.cape.map(v=>cl(v,-.05,1.5));const yw=P[f.cyaw],r1=[-.135,1.42,0],r2=[-.16,1.12,0],r3=[-.19,.75,0],Q=(a)=>rot(yw*.9,0,0).length&&mul(rot(yw*.9,0,0),rot(0,a,0));const bk=ap(rot(yw*.9,0,0),[-1,0,0]),mn=(from,pt,m,off)=>{const q=add(pt,from,-1),h=Math.max(.18,-q[1]);return Math.asin(cl((dot(q,bk)+m-off)/h,-.4,.97));};
      // επαφή: μέση, γοφοί και γόνατα σπρώχνουν τον μανδύα προς τα πίσω
      const p1=C(r1),wa=add(pp,ap(Rp,[-.155,.02,0])),hi=add(pp,ap(Rp,[-.20,-.20,0]));a0=Math.max(a0,mn(p1,wa,.045,.03),mn(p1,hi,.03,.045));const M1=Q(a0),p2=add(p1,ap(M1,add(r2,r1,-1)));a1=Math.max(a1,mn(p2,hi,.05,.035),...W.kn.map(k=>mn(p2,k,.13,.05)));a2=Math.max(a2,a1*.35);const M2=Q(a1),p3=add(p2,ap(M2,add(r3,r2,-1)));put(19,M1,p1,r1);put(20,M2,p2,r2);put(21,Q(a2),p3,r3);}
    // σε κόσμο
    W.w=(v)=>{const q=ap(Rr,v);return[O[0]+q[0]*S,O[1]+q[1]*S,O[2]+q[2]*S];};}
  update(dt){this.mood(dt);this.solve(this.pose(dt),dt);}
}
