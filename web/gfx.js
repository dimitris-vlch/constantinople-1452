// Υλικά, σκιές τριών ζωνών, ομίχλη, μεταεπεξεργασία
import * as THREE from 'three';
// συμπιεσμένα αρχεία: tools/pack.py
export const gz=async u=>{const r=await fetch(u+'.gz');if(!r.ok)throw new Error(u);return new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();};
export const G={time:{value:0},sunDir:new THREE.Vector3(),tex:{}};
export const LAYER={ashlar:0,brick:1,byz:2,rubble:3,worn:4,plaster:5,clay:6,oldtile:7,cobble:8,mud:9,leafy:10,withered:11,coast:12,marble:13,planks:14,rock:15};
const v3=a=>`vec3(${a.map(x=>Number(x).toFixed(4)).join(',')})`;
export function patchChunks(info){
  const C=THREE.ShaderChunk,s=G.sunDir;
  // ένας ήλιος, τρεις ζώνες σκιάς: διαλέγεται η λεπτότερη που περιέχει το σημείο
  const re=/#if \( NUM_DIR_LIGHTS > 0 \) && defined\( RE_Direct \)[\s\S]*?#pragma unroll_loop_end\s*#endif/;
  if(!re.test(C.lights_fragment_begin)) throw new Error('lights chunk');
  C.lights_fragment_begin='float sunVis=1.;\n'+C.lights_fragment_begin.replace(re,`
#if ( NUM_DIR_LIGHTS > 0 ) && defined( RE_Direct )
  { DirectionalLight sunL=directionalLights[0]; getDirectionalLightInfo(sunL,directLight);
  #if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 2
    if(receiveShadow){ sunVis=sunShadow(); }
  #endif
  directLight.color*=sunVis; RE_Direct(directLight,geometryPosition,geometryNormal,geometryViewDir,geometryClearcoatNormal,material,reflectedLight); }
#endif`);
  C.shadowmap_pars_fragment+=`
#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 2
float edgeW(vec4 c){ vec3 p=abs(c.xyz-.5)*2.; return 1.-smoothstep(.86,.98,max(p.x,p.y))*1.; }
float oneSh(int i){ 
  if(i==0) return getShadow(directionalShadowMap[0],directionalLightShadows[0].shadowMapSize,1.,directionalLightShadows[0].shadowBias,directionalLightShadows[0].shadowRadius,vDirectionalShadowCoord[0]);
  if(i==1) return getShadow(directionalShadowMap[1],directionalLightShadows[1].shadowMapSize,1.,directionalLightShadows[1].shadowBias,directionalLightShadows[1].shadowRadius,vDirectionalShadowCoord[1]);
  return getShadow(directionalShadowMap[2],directionalLightShadows[2].shadowMapSize,1.,directionalLightShadows[2].shadowBias,directionalLightShadows[2].shadowRadius,vDirectionalShadowCoord[2]); }
float sunShadow(){
  float a=edgeW(vDirectionalShadowCoord[0]),b=edgeW(vDirectionalShadowCoord[1]),c=edgeW(vDirectionalShadowCoord[2]);
  if(a>=1.) return oneSh(0);
  float far=1.; if(c>0.&&b<1.) far=mix(1.,oneSh(2),c);
  float mid=b>0.?mix(far,oneSh(1),b):far; return a>0.?mix(mid,oneSh(0),a):mid; }
#endif`;
  // ατμόσφαιρα: πάχος με το ύψος + λάμψη προς τον ήλιο
  C.fog_pars_vertex='#ifdef USE_FOG\n varying vec3 vFogV;\n#endif'; C.fog_vertex='#ifdef USE_FOG\n vFogV=mvPosition.xyz;\n#endif';
  G.fogGLSL=`
vec3 fogSky(vec3 d){ float nk=clamp(1.-fogDensity*1e4,0.,1.); float m=max(dot(d,${v3(s.toArray())}),0.); vec3 c=mix(vec3(.50,.56,.64),vec3(.66,.60,.54),.35+.35*m); return mix(c*(.62+.25*m)+vec3(1.15,.74,.40)*(pow(m,5.)*.42+pow(m,40.)*.75),vec3(.020,.030,.052),nk); }
vec3 applyFog(vec3 col,vec3 w,vec3 cam){ float L=length(w); vec3 d=w/max(L,1e-3); float b=.0075,a=.00034,h=max(cam.y,0.); float k=d.y*b; float t=a*exp(-h*b)*(abs(k)>1e-5?(1.-exp(-L*k))/k:L)+.000028*L; return mix(col,fogSky(d),1.-exp(-t)); }`;
  C.fog_pars_fragment='#ifdef USE_FOG\n uniform vec3 fogColor; uniform float fogDensity; varying vec3 vFogV;\n'+G.fogGLSL+'\n#endif';
  C.fog_fragment='{ uvec3 nb=floatBitsToUint(gl_FragColor.rgb)&0x7f800000u; if(nb.x==0x7f800000u||nb.y==0x7f800000u||nb.z==0x7f800000u) gl_FragColor.rgb=vec3(.02); gl_FragColor.rgb=clamp(gl_FragColor.rgb,0.,400.); }\n#ifdef USE_FOG\n gl_FragColor.rgb=applyFog(gl_FragColor.rgb,(vec4(vFogV,0.)*viewMatrix).xyz,cameraPosition);\n#endif';
}
export async function texArrays(renderer,res,n,onp){
  const gl=renderer.getContext(),mk=(fmt)=>{const t=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D_ARRAY,t);gl.texStorage3D(gl.TEXTURE_2D_ARRAY,Math.log2(res)+1,fmt,res,res,n);return t;};
  const A=mk(gl.SRGB8_ALPHA8),N=mk(gl.RGBA8); let done=0;
  const load=async(i,k,t)=>{const b=await (await fetch(`tex/${i}_${k}_${res}.webp`)).blob(),im=await createImageBitmap(b,{colorSpaceConversion:'none',premultiplyAlpha:'none',imageOrientation:'flipY'});
    gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D_ARRAY,t);gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,false);gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,false);gl.pixelStorei(gl.UNPACK_ALIGNMENT,4);gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL,gl.NONE);
    gl.texSubImage3D(gl.TEXTURE_2D_ARRAY,0,0,0,i,res,res,1,gl.RGBA,gl.UNSIGNED_BYTE,im);im.close();onp(++done/(n*2));};
  const jobs=[];for(let i=0;i<n;i++)jobs.push([i,'a',A],[i,'n',N]); await Promise.all([0,1,2,3,4,5].map(async()=>{while(jobs.length)await load(...jobs.shift());}));
  const ext=gl.getExtension('EXT_texture_filter_anisotropic'); const out=[];
  for(const t of[A,N]){gl.bindTexture(gl.TEXTURE_2D_ARRAY,t);gl.generateMipmap(gl.TEXTURE_2D_ARRAY);gl.texParameteri(gl.TEXTURE_2D_ARRAY,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);gl.texParameteri(gl.TEXTURE_2D_ARRAY,gl.TEXTURE_MAG_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D_ARRAY,gl.TEXTURE_WRAP_S,gl.REPEAT);gl.texParameteri(gl.TEXTURE_2D_ARRAY,gl.TEXTURE_WRAP_T,gl.REPEAT);if(ext)gl.texParameterf(gl.TEXTURE_2D_ARRAY,ext.TEXTURE_MAX_ANISOTROPY_EXT,8);
    const T=new THREE.DataArrayTexture(null,1,1,1);const p=renderer.properties.get(T);p.__webglTexture=t;p.__webglInit=true;T.version=0;out.push(T);}
  renderer.resetState(); return out;
}
const COMMON=`
uniform sampler2DArray tA,tN; uniform sampler2D tNoise,tH,tSA,tSB,tSC,tWave; uniform vec4 uTer; uniform vec2 uHr; uniform float uTime; uniform vec4 uMean[16];
vec2 terUV(vec2 w){ return (vec2(w.x,-w.y)-uTer.xy)/uTer.zw; }
float hAt(vec2 w){ return texture2D(tH,terUV(w)).r; }
float hash1(vec2 p){ return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453); }
vec3 bumpN(vec3 N,vec3 P,vec2 uv,vec2 dx,vec2 dy,vec3 px,vec3 py,vec2 n,float k){ // κάθετο από υφή, βάση από παραγώγους UV
  vec3 T=(px*dy.y-py*dx.y),B=(py*dx.x-px*dy.x); float d=dx.x*dy.y-dx.y*dy.x; if(d<0.){T=-T;B=-B;} float m=inversesqrt(max(max(dot(T,T),dot(B,B)),1e-20)); T*=m;B*=m; T-=N*dot(N,T);B-=N*dot(N,B);
  return normalize(N+(T*n.x+B*n.y)*k); }
`;
export const U={}; // κοινά uniforms
const TB=[ // ανά υλικό: στρώση, επανάληψη ανά μέτρο, δύναμη χρώματος, τραχύτητα, μεταλλικότητα, ανάγλυφο
 /*stone*/[0,.30,.55,1,0,1.1],/*banded*/[0,.27,.45,1,0,1.2],/*plaster*/[5,.33,.93,1.02,0,1.3],/*plain*/[0,.30,.92,1,0,1],/*brick*/[1,.44,.42,1,0,1.2],/*marble*/[13,.24,.78,1.05,0,.8],/*granite*/[5,.4,.95,.62,0,.6],/*tile*/[6,.24,.45,.95,0,1.5],/*lead*/[5,.22,.95,.62,.55,.7],/*gold*/[5,.5,1,.28,1,.2],/*bronze*/[5,.5,1,.5,.75,.6],/*glass*/[5,.3,1,.12,0,0],/*water*/[5,.1,1,.06,0,0],/*dirt*/[9,.36,.35,1.05,0,1.2],/*wood*/[14,.55,.80,1.05,0,1.1],/*sail*/[5,.6,1,1.05,0,.5],/*leaf*/[10,.4,.3,1.1,0,1.1],/*iron*/[5,.7,1,.6,.8,.8],/*hplaster*/[4,.31,.88,1,0,1.2],/*rubble*/[3,.36,.55,1.1,0,1.4],/*byz*/[2,.33,.40,1,0,1.3],/*oldtile*/[7,.3,.5,1,0,1.3],/*door*/[14,.8,.75,1,0,1.2],/*dark*/[5,.3,1,1,0,0]];
export function cityMaterial(inst){
  const m=new THREE.MeshStandardMaterial({side:THREE.DoubleSide,roughness:1,metalness:0});
  m.defines={...(m.defines||{}),...(inst?{HOUSE:1}:{})};
  m.customProgramCacheKey=()=>'city'+(inst?1:0);
  m.onBeforeCompile=s=>{Object.assign(s.uniforms,U,{uM:{value:TB.map(a=>new THREE.Vector4(a[0],a[1],a[2],a[3]))},uM2:{value:TB.map(a=>new THREE.Vector2(a[4],a[5]))}});
   s.vertexShader=s.vertexShader.replace('#include <common>',`#include <common>
attribute vec2 auv; attribute vec4 acol; varying vec2 vU; varying vec3 vC; flat varying float vMid; varying vec3 vW;
#ifdef HOUSE
attribute vec3 iWall,iRoof; flat varying float vSeed;
#endif`).replace('#include <project_vertex>',`#include <project_vertex>
 vU=auv; vC=acol.rgb*acol.rgb; vMid=floor(acol.a*255.+.5); vec4 wp4=vec4(transformed,1.);
#ifdef HOUSE
 wp4=instanceMatrix*wp4; vSeed=fract(instanceMatrix[3].x*.137+instanceMatrix[3].z*.271); vU+=vSeed*vec2(37.,0.); if(vMid==18.||vMid==20.||vMid==19.) vC*=iWall*iWall/(vMid==18.?1.:.7); if(vMid==7.) vC*=iRoof*iRoof*1.25;
#endif
 vW=(modelMatrix*wp4).xyz;`);
   s.fragmentShader=s.fragmentShader.replace('#include <common>',`#include <common>
varying vec2 vU; varying vec3 vC; flat varying float vMid; varying vec3 vW; uniform vec4 uM[24]; uniform vec2 uM2[24]; float gRough,gMetal,gAO; vec3 gN;
#ifdef HOUSE
flat varying float vSeed;
#endif
`+COMMON).replace('#include <map_fragment>',`
 { int mid=int(vMid+.5); vec4 M=uM[mid]; vec2 M2=uM2[mid]; vec2 dx=dFdx(vU),dy=dFdy(vU); vec3 px=dFdx(vW),py=dFdy(vW); vec3 Nw=normalize(cross(px,py)); float lay=M.x,sc=M.y,tk=M.z; vec2 uv=vU; vec3 tint=vC;
  if(mid==1){ float f=fract((vW.y+.0)/3.36); if(f>.735){ lay=1.;sc=.42;tk=.25;tint=vec3(.40,.21,.14);} }
  if(mid==4){ float f=fract(vW.y/2.1); if(f>.80){lay=0.;sc=.33;tk=.6;tint=vec3(.60,.52,.42);} }
  if(mid==3){ if(tint.r<.62&&tint.b<.3){lay=1.;sc=.42;tk=.4;} }
  float mac=texture2D(tNoise,vW.xz*.021+vW.y*.013).r, mac2=texture2D(tNoise,(abs(Nw.x)>abs(Nw.z)?vW.zy:vW.xy)*vec2(.11,.013)).g, mac3=texture2D(tNoise,vW.xz*.13+vW.yy*.09).b;
  vec4 a=textureGrad(tA,vec3(uv*sc,lay),dx*sc,dy*sc); vec4 n=textureGrad(tN,vec3(uv*sc,lay),dx*sc,dy*sc); vec3 mean=uMean[int(lay+.5)].rgb;
  if(mid==2||mid==18||mid==6||mid==20||mid==0){ // σπάει την επανάληψη: δεύτερη, στραμμένη δειγματοληψία
    bool pl=mid==2||mid==6; float k2=pl?.61:.83; vec2 o2=vec2(.37,.61); mat2 R2=pl?mat2(.6,.8,-.8,.6):mat2(1.,0.,0.,1.); vec2 u2=R2*uv*sc*k2+o2; vec4 a2=textureGrad(tA,vec3(u2,lay),R2*dx*sc*k2,R2*dy*sc*k2),n2=textureGrad(tN,vec3(u2,lay),R2*dx*sc*k2,R2*dy*sc*k2); float w=smoothstep(.44,.56,texture2D(tNoise,uv*.043+vW.xz*.003).g*.75+mac3*.25); a=mix(a,a2,w); n=mix(n,n2,w);
    if(pl){ float fd=smoothstep(25.,140.,length(vViewPosition)); a.rgb=mix(a.rgb,uMean[int(lay+.5)].rgb*mix(.86,1.12,mac3),fd*.85); } }
  vec3 col=a.rgb/mean*mix(mean,tint,tk); vec2 nn=n.xy*2.-1.; gRough=clamp(n.b*M.w,.04,1.); gMetal=M2.x; float ns=M2.y;
  if(mid==18){ // σοβάς που έχει πέσει: φαίνεται η λιθοδομή
    float w=smoothstep(.60,.66,mac3*.55+mac*.35+.16*(1.-smoothstep(0.,2.5,vW.y-hAt(vW.xz)))); if(w>0.){ vec4 b=textureGrad(tA,vec3(uv*.36,3.),dx*.36,dy*.36),bn=textureGrad(tN,vec3(uv*.36,3.),dx*.36,dy*.36); col=mix(col,b.rgb*.85,w); nn=mix(nn,bn.xy*2.-1.,w); } }
  if(mid==8){ float u=fract(uv.x/1.15)-.5, r=smoothstep(.075,.0,abs(u)); float v=fract(uv.y/2.6+floor(uv.x/1.15)*.37)-.5; float l=smoothstep(.012,.0,abs(v)); nn.x+=sign(u)*r*1.2*step(.01,abs(u)); nn.y+=l*1.2; col*=1.-.25*l; col=mix(col,vec3(.42,.46,.46),mac2*.35); gRough=.42+.25*mac3; }
  if(mid==11){ // διάτρητο μαρμάρινο διάφραγμα με υαλοπίνακες
    vec2 q=uv/vec2(.42,.46); vec2 id=floor(q),f=abs(fract(q)-.5); float e=max(f.x,f.y),aa=fwidth(uv.x/.42)*1.2; float fr=smoothstep(.36-aa,.36+aa,e); fr=mix(fr,.35,clamp(aa*1.5,0.,1.)); float h=hash1(id+floor(vW.xz*.2)); vec3 gl=mix(vec3(.018,.026,.032),vec3(.05,.055,.045),h); col=mix(gl,vec3(.40,.35,.28)*(.8+.4*mac3),fr); gRough=mix(.07+.12*h,.8,fr); nn=(vec2(h,hash1(id+7.3))-.5)*.14*(1.-fr); ns=1.; }
  if(mid==12){ vec2 w=vW.xz; nn=(texture2D(tWave,w*.11+uTime*.012).xy+texture2D(tWave,w*.17-uTime*.01).yx-1.)*.35; ns=1.; col=vec3(.030,.042,.026); gRough=.09; Nw=vec3(0.,1.,0.); }
  if(mid==23){ col=tint; gRough=1.; }
  if(mid==5){ col*=mix(vec3(1.),vec3(.72,.66,.56),smoothstep(.45,.8,mac2)*.7); }
  // λεκέδες, νερά, σκόνη κοντά στο έδαφος
  if(mid!=11&&mid!=12&&mid!=23&&mid!=9){ float wall=1.-smoothstep(.3,.7,abs(Nw.y)); float hg=vW.y-hAt(vW.xz); col*=mix(.80,1.163,mac); col*=1.-wall*smoothstep(.52,.85,mac2)*.34; float d=(1.-smoothstep(.0,1.5+1.3*mac3,hg)); col=mix(col,col*vec3(.70,.62,.52),d*.75); col=mix(col,vec3(.10,.115,.055)*(.6+a.g*1.6),wall*d*smoothstep(.55,.8,mac3)*.55);
    if(mid==7||mid==21){ col*=mix(vec3(1.),vec3(.62,.66,.50),smoothstep(.5,.82,mac3)*.75); } }
  diffuseColor.rgb=clamp(col,0.,.92);
  vec3 Ng=normalize(vNormal)*(gl_FrontFacing?1.:-1.); vec3 Ngw=normalize((vec4(Ng,0.)*viewMatrix).xyz); if(mid==12) Ngw=vec3(0.,1.,0.);
  float fade=clamp(1.-length(vViewPosition)/900.,.15,1.); gN=bumpN(Ngw,vW,uv,dx,dy,px,py,nn,ns*fade);
  float oc=texture2D(tSB,terUV(vW.xz)).g, hg=max(vW.y-hAt(vW.xz),0.); gAO=mix(1.,.50,oc*exp(-hg/5.5))*mix(.72,1.,smoothstep(0.,1.1,hg)); if(Ngw.y<-.5) gAO*=.55; }
`).replace('#include <roughnessmap_fragment>','float roughnessFactor=gRough;').replace('#include <metalnessmap_fragment>','float metalnessFactor=gMetal;')
   .replace('#include <normal_fragment_maps>','normal=normalize((viewMatrix*vec4(gN,0.)).xyz);')
   .replace('#include <aomap_fragment>',`{ reflectedLight.indirectDiffuse*=gAO; reflectedLight.indirectSpecular*=gAO*gAO; }`);
  }; return m; }
export function terrainMaterial(){
  const m=new THREE.MeshStandardMaterial({roughness:1}); m.customProgramCacheKey=()=>'ter';
  m.onBeforeCompile=s=>{Object.assign(s.uniforms,U);
   s.vertexShader=s.vertexShader.replace('#include <common>',`#include <common>
attribute vec3 iOff; varying vec3 vW; uniform sampler2D tH; uniform vec4 uTer; `).replace('#include <begin_vertex>',`vec3 transformed=vec3(position.x*iOff.z+iOff.x,0.,position.z*iOff.z+iOff.y); vec2 tuv=(vec2(transformed.x,-transformed.z)-uTer.xy)/uTer.zw; transformed.y=texture2D(tH,tuv).r-position.y*8.; vW=transformed;`);
   s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nvarying vec3 vW; float gRough,gAO; vec3 gN;\n'+COMMON+`
vec4 smp(sampler2DArray t,vec2 uv,float l,vec2 dx,vec2 dy){ return textureGrad(t,vec3(uv,l),dx,dy); }`).replace('#include <map_fragment>',`
 { vec2 w=vec2(vW.x,-vW.z); vec2 tu=terUV(vW.xz); vec3 A=texture2D(tSA,tu).rgb,B=texture2D(tSB,tu).rgb,C=texture2D(tSC,tu).rgb; float e=uTer.z/1520.*37./37.; 
  vec2 px=vec2(1.85/uTer.z,0.),py=vec2(0.,1.85/uTer.w); float hx=texture2D(tH,tu+px).r-texture2D(tH,tu-px).r,hy=texture2D(tH,tu+py).r-texture2D(tH,tu-py).r; vec3 Ng=normalize(vec3(-hx/3.7,1.,hy/3.7));
  float road=(A.r*.5-.1)*37., urb=A.g, shore=(A.b*2.2-.2)*37., wall=B.r*.4*37., oc=B.g, field=B.b, lush=C.r, moat=C.g, track=C.b; float dist=length(vViewPosition);
  float n1=texture2D(tNoise,w*.017).r,n2=texture2D(tNoise,w*.071+.3).g,n3=texture2D(tNoise,w*.29).b, n4=texture2D(tNoise,w*.0043).r;
  vec2 dx=dFdx(w),dy=dFdy(w); 
  // χόρτο: δύο κλίμακες για να μη φαίνεται η επανάληψη
  float g=clamp(.15+lush*.75+(n1-.5)*1.1-urb*.2,0.,1.); mat2 R=mat2(.8,.6,-.6,.8); vec2 w2=R*w; vec2 dx2=R*dx,dy2=R*dy; float am=smoothstep(.42,.58,n2);
  vec4 l1=smp(tA,w*.36,10.,dx*.36,dy*.36),l2=smp(tA,w2*.23,10.,dx2*.23,dy2*.23),d1=smp(tA,w*.31,11.,dx*.31,dy*.31); vec3 grass=mix(mix(l1.rgb,l2.rgb,am)*vec3(.50,.70,.36),d1.rgb*vec3(.58,.56,.36),1.-smoothstep(.25,.75,g+(l1.g-.18)*.8)); 
  vec4 ng=mix(smp(tN,w*.36,10.,dx*.36,dy*.36),smp(tN,w*.31,11.,dx*.31,dy*.31),1.-g); vec3 col=grass; vec4 nr=ng; 
  // χωράφια
  if(field>.02){ vec2 c=floor(w/vec2(62.,44.)+n4*2.); float h=hash1(c); vec3 fc=h<.3?vec3(.42,.33,.15):h<.55?vec3(.17,.20,.07):h<.75?vec3(.24,.17,.10):vec3(.36,.31,.13); float row=.86+.14*sin((h>.5?w.x:w.y)*5.2); col=mix(col,(d1.rgb/.25)*fc*row,field*.8); }
  // πατημένο χώμα
  float dirt=max(urb*1.25-.12,0.)+(1.-smoothstep(.2,2.2+n2*2.,wall))*.75+track; dirt=max(dirt,(1.-smoothstep(1.,4.5,road))*.8)*(.62+.76*n2); vec4 md=smp(tA,w*.29,9.,dx*.29,dy*.29),mn=smp(tN,w*.29,9.,dx*.29,dy*.29); float veg=clamp((md.g-md.r)*9.+.45,0.,1.); vec3 dcol=mix(vec3(.30,.235,.165)*(.55+md.r*3.4),md.rgb*vec3(.9,.95,.7),veg*(1.-.75*track)); dcol=mix(dcol,vec3(.42,.34,.24)*(.6+md.r*3.3),track*.8);
  float wd=smoothstep(.32,.60,dirt+(l1.g-.2)*.55); col=mix(col,dcol,wd); nr=mix(nr,mn,wd);
  // άμμος, βράχος
  float sand=1.-smoothstep(4.,13.,shore+(n2-.5)*9.); if(sand>0.){ vec3 sc=d1.rgb/vec3(.348,.251,.168)*vec3(.44,.37,.27); col=mix(col,sc,sand); }
  float st=smoothstep(.80,.66,Ng.y+(n3-.5)*.12)*(1.-track); if(st>0.){ vec4 rk=smp(tA,w*.13,15.,dx*.13,dy*.13); col=mix(col,rk.rgb*vec3(1.5,2.5,3.6)*.85,st*.8); nr=mix(nr,smp(tN,w*.13,15.,dx*.13,dy*.13),st); }
  // καλντερίμι
  vec4 cb=smp(tA,w*.40,8.,dx*.40,dy*.40),cn=smp(tN,w*.40,8.,dx*.40,dy*.40); float cw=smoothstep(.55,-.45,road+(n2-.5)*2.6+(n3-.5)*1.2-(cb.r-.2)*1.6); float alley=smoothstep(.72,.95,urb)*smoothstep(.50,.62,n1)*smoothstep(.35,.6,cb.r+n3*.4); cw=max(cw,alley*.9); vec3 cc=cb.rgb*vec3(.98,.96,.92)*mix(.72,1.12,n1); cc=mix(cc,dcol,smoothstep(.55,.85,n2)*.55*(1.-smoothstep(.12,.32,cb.r)*.6)); col=mix(col,cc,cw); nr=mix(nr,cn,cw);
  // υγρή ακτή, τάφρος
  float wet=1.-smoothstep(.15,1.1,vW.y+(n3-.5)*.5); col*=mix(1.,.42,wet); col=mix(col,vec3(.05,.055,.035),moat*.7);
  col*=mix(.80,1.183,n1)*mix(.90,1.08,n4); diffuseColor.rgb=clamp(col,0.,.9); gRough=clamp(mix(nr.b*1.05,.25,wet*.8),.05,1.);
  float nf=clamp(1.-dist/420.,.0,1.); vec2 nn=(nr.xy*2.-1.)*1.25*nf; gN=normalize(Ng+vec3(nn.x,0.,-nn.y)); gAO=mix(1.,.42,oc*.95)*mix(.60,1.,smoothstep(0.,1.6,wall)); }
`).replace('#include <roughnessmap_fragment>','float roughnessFactor=gRough;').replace('#include <normal_fragment_maps>','normal=normalize((viewMatrix*vec4(gN,0.)).xyz);')
   .replace('#include <aomap_fragment>','{ reflectedLight.indirectDiffuse*=gAO; reflectedLight.indirectSpecular*=gAO*gAO; }');
  }; return m; }
export function farMaterial(){ const m=new THREE.MeshStandardMaterial({roughness:1,vertexColors:true}); m.customProgramCacheKey=()=>'far';
  m.onBeforeCompile=s=>{Object.assign(s.uniforms,U); s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 vW;').replace('#include <begin_vertex>','#include <begin_vertex>\nvW=position;').replace('#include <color_vertex>','#include <color_vertex>\n vColor.rgb*=vColor.rgb;');
   s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nvarying vec3 vW;\n'+COMMON).replace('#include <map_fragment>',`{ vec2 w=vec2(vW.x,-vW.z); float n=texture2D(tNoise,w*.0021).r,n2=texture2D(tNoise,w*.0117).g,n3=texture2D(tNoise,w*.05).b; diffuseColor.rgb*=mix(.6,1.25,n)*mix(.75,1.2,n2)*mix(.8,1.15,n3); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.045,.065,.022),smoothstep(.52,.62,n2*.6+n*.45)*.75); }`);}; return m; }
export function waterMaterial(){
  const m=new THREE.MeshStandardMaterial({roughness:.08,metalness:0}); m.customProgramCacheKey=()=>'sea';
  m.onBeforeCompile=s=>{Object.assign(s.uniforms,U);
   s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 vW;').replace('#include <begin_vertex>','#include <begin_vertex>\nvW=(modelMatrix*vec4(position,1.)).xyz;');
   s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nvarying vec3 vW; float gR; vec3 gN;\n'+COMMON).replace('#include <map_fragment>',`
 { vec2 w=vec2(vW.x,-vW.z); vec2 tu=terUV(vW.xz); bool in_=tu.x>0.&&tu.x<1.&&tu.y>0.&&tu.y<1.; float dep=in_?max(-hAt(vW.xz),0.):30.; float d=length(vViewPosition),t=uTime;
  vec2 a=texture2D(tWave,w*.0125+vec2(.010,.006)*t).xy+texture2D(tWave,w*.0287-vec2(.007,-.012)*t).yx-1.; vec2 b=texture2D(tWave,w*.093+vec2(.031,.02)*t).xy+texture2D(tWave,w.yx*.171-vec2(.03,.041)*t).xy-1.; vec2 c=texture2D(tWave,w*.41+vec2(-.06,.08)*t).xy-.5;
  float gust=mix(.55,1.25,texture2D(tNoise,w*.0016+t*.0006).r); float sh=smoothstep(0.,3.,dep)*.75+.25; vec2 s=(a*.20+b*.17*exp(-d/900.)+c*.16*exp(-d/140.))*gust*sh; gN=normalize(vec3(-s.x,1.,s.y)); gR=clamp(.05+.16*(1.-exp(-d/700.)),.05,.3);
  vec3 deep=vec3(.006,.030,.040),mid_=vec3(.022,.085,.088),shal=vec3(.17,.20,.145); vec3 col=mix(mix(shal,mid_,1.-exp(-dep*.55)),deep,1.-exp(-dep*.11)); 
  float f=texture2D(tNoise,w*.06+t*.010).b*.6+texture2D(tNoise,w*.19-t*.017).b*.4; float band=sin(dep*3.4-t*1.1+f*5.)*.5+.5; float foam=smoothstep(.62,.80,f+band*.22*exp(-dep*1.1)+exp(-dep*2.6)*.38-.10); foam*=exp(-dep*.75); float cap=smoothstep(1.0,1.35,length(s)*4.2+(f-.5)*1.1)*smoothstep(.95,1.2,gust)*exp(-d/500.)*.22*step(4.,dep); foam=max(foam,cap); diffuseColor.rgb=mix(col,vec3(.72,.74,.72),foam); gR=mix(gR,.7,foam); }
`).replace('#include <roughnessmap_fragment>','float roughnessFactor=gR;').replace('#include <normal_fragment_maps>','normal=normalize((viewMatrix*vec4(gN,0.)).xyz);');
  }; return m; }
// φύλλωμα με διάχυση φωτός από πίσω
export function leafMaterial(map,opt={}){
  const m=new THREE.MeshStandardMaterial({map,side:THREE.DoubleSide,alphaTest:.42,roughness:.62,envMapIntensity:.8}); m.customProgramCacheKey=()=>'leaf'+(opt.bill?1:0)+(opt.plain?2:0)+(opt.sway||0)+(opt.up?'u':'')+(opt.wood?'w':'');
  m.onBeforeCompile=s=>{Object.assign(s.uniforms,U); const W=opt.sway??1;
   s.vertexShader=s.vertexShader.replace('#include <common>',`#include <common>
uniform float uTime; varying vec3 vTint; varying float vAOc; ${opt.plain?'':'attribute vec4 acol;'} attribute vec3 iTint;`).replace('#include <project_vertex>',(opt.bill?`
 vec3 ip=instanceMatrix[3].xyz; float is=length(instanceMatrix[1].xyz),ix=length(instanceMatrix[0].xyz); vec3 toC=cameraPosition-ip; toC.y=0.; toC=normalize(toC); vec3 rt=vec3(toC.z,0.,-toC.x); vec3 bw=ip+rt*position.x*ix+vec3(0.,position.y*is,0.); vec4 mvPosition=viewMatrix*vec4(bw,1.); gl_Position=projectionMatrix*mvPosition;`:`
 vec4 mvPosition=vec4(transformed,1.); vec4 iw=instanceMatrix*mvPosition; vec3 ip=instanceMatrix[3].xyz; float fl=${opt.plain?'max(transformed.y,0.)*2.2':'acol.a'}; float ph=ip.x*.13+ip.z*.17; iw.xyz+=fl*${W.toFixed(2)}*(vec3(.8,0.,.5)*(sin(uTime*1.3+ph)*.045+sin(uTime*2.9+ph*3.+iw.x)*.02)+vec3(sin(uTime*6.+iw.y*5.+ph)*.008)); mvPosition=viewMatrix*iw; gl_Position=projectionMatrix*mvPosition;`)+`
 vTint=iTint; vAOc=${opt.plain?'clamp(.45+position.y*3.,.45,1.)':opt.bill?'1.':'acol.r'};`)
    .replace('#include <beginnormal_vertex>',opt.bill?'vec3 bc=cameraPosition-instanceMatrix[3].xyz; bc.y=0.; bc=normalize(bc); vec3 objectNormal=normalize(bc*.55+vec3(bc.z,0.,-bc.x)*position.x*1.6+vec3(0.,.55+position.y*.3,0.));':'#include <beginnormal_vertex>')
    .replace('#include <defaultnormal_vertex>',opt.bill?'vec3 transformedNormal=(viewMatrix*vec4(objectNormal,0.)).xyz;':opt.up?'vec3 transformedNormal=(viewMatrix*vec4(normalize(vec3(0.,1.,0.)+.35*(mat3(instanceMatrix)*objectNormal)),0.)).xyz;':'#include <defaultnormal_vertex>')
    .replace('#include <worldpos_vertex>',opt.bill?'vec4 worldPosition=vec4(bw,1.);':'#include <worldpos_vertex>');
   s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nvarying vec3 vTint; varying float vAOc;')
    .replace('#include <map_fragment>',`vec4 tx=texture2D(map,vMapUv); vec2 tsz=vec2(textureSize(map,0)); float lod=max(0.,.5*log2(max(dot(dFdx(vMapUv*tsz),dFdx(vMapUv*tsz)),dot(dFdy(vMapUv*tsz),dFdy(vMapUv*tsz))))); tx.a*=1.+lod*.22; diffuseColor*=tx; diffuseColor.rgb*=vTint*${opt.bill?'1.':'mix(.62,1.,vAOc)'};`)
    .replace('float faceDirection = gl_FrontFacing ? 1.0 : - 1.0;','float faceDirection = 1.0;').replace('#include <normal_fragment_begin>','float faceDirection=1.; vec3 normal=normalize(vNormal); vec3 nonPerturbedNormal=normal;')
    .replace('#include <aomap_fragment>',`{ float back=pow(clamp(dot(normalize(-vViewPosition),(viewMatrix*vec4(${v3(G.sunDir.toArray())},0.)).xyz),0.,1.),3.); reflectedLight.directDiffuse+=diffuseColor.rgb*vec3(.95,1.15,.40)*directionalLights[0].color*(.022+.15*back)*sunVis*${opt.wood?'0.':'1.'}; reflectedLight.indirectDiffuse*=mix(.45,1.,vAOc); reflectedLight.indirectSpecular*=vAOc*.6; }`);
  }; return m; }
const FSV='varying vec2 v; void main(){ v=uv; gl_Position=vec4(position.xy,0.,1.); }';
export class Post{
  constructor(r,scene,cam,Bloom){this.r=r;this.scene=scene;this.cam=cam;const g=new THREE.PlaneGeometry(2,2);this.q=new THREE.Mesh(g);this.q.frustumCulled=false;this.qs=new THREE.Scene();this.qs.add(this.q);this.qc=new THREE.OrthographicCamera(-1,1,1,-1,0,1);
   this.bloom=new Bloom(new THREE.Vector2(1,1),.16,.55,1.6);
   const mk=(u,f)=>new THREE.ShaderMaterial({uniforms:u,vertexShader:FSV,fragmentShader:f,depthTest:false,depthWrite:false,toneMapped:false});
   const cu={tD:{value:null},iP:{value:new THREE.Matrix4()},P:{value:new THREE.Matrix4()},res:{value:new THREE.Vector2()}}; this.cu=cu;
   const REC=`uniform sampler2D tD; uniform mat4 iP,P; uniform vec2 res; varying vec2 v; vec3 vp(vec2 u){ float d=texture2D(tD,u).r; vec4 p=iP*vec4(vec3(u,d)*2.-1.,1.); return p.xyz/p.w; }`;
   this.ao=mk({...cu,fr:{value:0}},REC+`uniform float fr; void main(){ float d0=texture2D(tD,v).r; if(d0>=1.){gl_FragColor=vec4(1.);return;} vec3 p=vp(v); vec2 e=1./res; vec3 a=vp(v+vec2(e.x,0.))-p,b=p-vp(v-vec2(e.x,0.)),c=vp(v+vec2(0.,e.y))-p,d=p-vp(v-vec2(0.,e.y)); vec3 n=normalize(cross(abs(a.z)<abs(b.z)?a:b,abs(c.z)<abs(d.z)?c:d));
     float ph=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))*6.2831; float R=clamp(-p.z*.10,.35,3.2),sr=min(R*P[1][1]/-p.z*.5,.22),o=0.; for(int i=0;i<14;i++){ float f=(float(i)+.5)/14.; float an=ph+float(i)*2.39996; vec2 u=v+vec2(cos(an)*res.y/res.x,sin(an))*sr*sqrt(f)*mix(.35,1.,f); vec3 q=vp(u)-p; float l=length(q); float k=max(dot(q/max(l,1e-4),n)-.06,0.); o+=k*smoothstep(1.,.0,l/(R*1.6)); } float A=clamp(1.-o/14.*2.3,0.,1.); gl_FragColor=vec4(A,A,A,1.); }`);
   this.blur=mk({t:{value:null},dir:{value:new THREE.Vector2()},...cu},REC+`uniform sampler2D t; uniform vec2 dir; void main(){ float z=vp(v).z,s=0.,w=0.; for(int i=-4;i<=4;i++){ vec2 u=v+dir*float(i); float k=exp(-float(i*i)*.09)*exp(-abs(vp(u).z-z)/(.03*-z+.05)); s+=texture2D(t,u).r*k; w+=k; } gl_FragColor=vec4(vec3(s/w),1.); }`);
   this.comp=mk({t:{value:null},tAO:{value:null},...cu,camW:{value:new THREE.Matrix4()},pVP:{value:new THREE.Matrix4()},mb:{value:0},near:{value:9},dof:{value:new THREE.Vector2(6,0)}},REC+`uniform sampler2D t,tAO; uniform mat4 camW,pVP; uniform float mb,near; uniform vec2 dof; float coc(float z){ return clamp(abs(1.-dof.x/max(z,.1))*dof.y*(z<dof.x?1.3:1.),0.,1.); } void main(){ vec3 p=vp(v); vec3 c=texture2D(t,v).rgb;
     if(mb>.01&&-p.z>near){ vec4 w=camW*vec4(p,1.); vec4 q=pVP*w; vec2 vel=(v-(q.xy/q.w*.5+.5))*mb; float l=length(vel); vel*=min(1.,.028/max(l,1e-5)); float j=fract(52.98*fract(dot(gl_FragCoord.xy,vec2(.0671,.00583))))-.5; float n=1.; if(l>.0006) for(int i=1;i<9;i++){ vec2 u=v-vel*((float(i)+j)/9.); float dz=-vp(u).z; if(dz>near*.95){ c+=texture2D(t,u).rgb; n+=1.; } } c/=n; }
     if(dof.y>.01){ float z0=-p.z,c0=coc(z0),ph=fract(52.98*fract(dot(gl_FragCoord.xy,vec2(.0671,.00583))))*6.2831; vec3 q=c; float n=1.; float mR=.0095; for(int i=0;i<28;i++){ float f=sqrt((float(i)+.5)/28.),an=ph+float(i)*2.39996; vec2 u=v+vec2(cos(an)*res.y/res.x,sin(an))*f*mR; float z=-vp(u).z,k=coc(z); if(z>z0) k=min(k,c0); float w=smoothstep(f-.12,f+.12,k); q+=min(texture2D(t,u).rgb,vec3(14.))*w; n+=w; } c=q/n; }
     float a=texture2D(tAO,v).r; float lu=dot(c,vec3(.3,.59,.11)); a=mix(a,1.,smoothstep(.8,3.,lu)*.6); a=mix(a,1.,1.-exp(p.z/900.)); c*=mix(vec3(1.),vec3(pow(a,1.0),pow(a,1.08),pow(a,1.15)),.92); gl_FragColor=vec4(min(c,vec3(60.)),1.); }`);
   this.fin=mk({t:{value:null},tB:{value:null},ex:{value:1},time:{value:0},res:cu.res,fade:{value:1},toneMappingExposure:{value:1}},`uniform sampler2D t; uniform float ex,time,fade; uniform vec2 res; varying vec2 v;
#include <common>
vec3 agxC(vec3 x){ vec3 x2=x*x,x4=x2*x2; return 15.5*x4*x2-40.14*x4*x+31.96*x4-6.868*x2*x+.4298*x2+.1191*x-.00232; }
vec3 agx(vec3 c){ const mat3 m=mat3(.842479062253094,.0423282422610123,.0423756549057051,.0784335999999992,.878468636469772,.0784336,.0792237451477643,.0791661274605434,.879142973793104); const mat3 mi=mat3(1.19687900512017,-.0528968517574562,-.0529716355144438,-.0980208811401368,1.15190312990417,-.0980434501171241,-.0990297440797205,-.0989611768448433,1.15107367264116); c=m*c; c=clamp(log2(max(c,1e-10)),-12.47393,4.026069); c=(c+12.47393)/16.5; c=agxC(clamp(c,0.,1.));
  float l=dot(c,vec3(.2126,.7152,.0722)); c=pow(max(c,0.),vec3(1.22)); c=l+(c-l)*1.0; l=dot(c,vec3(.2126,.7152,.0722)); c=l+1.22*(c-l); c*=vec3(1.012,1.0,.985)*1.0003; return clamp(mi*c,0.,1.); }
void main(){ vec2 q=v-.5; float r2=dot(q,q); vec3 c; vec2 off=q*r2*.0045; c.r=texture2D(t,v+off).r; c.g=texture2D(t,v).g; c.b=texture2D(t,v-off).b; vec2 e=1./res; vec3 b=texture2D(t,v+vec2(e.x,0.)).rgb+texture2D(t,v-vec2(e.x,0.)).rgb+texture2D(t,v+vec2(0.,e.y)).rgb+texture2D(t,v-vec2(0.,e.y)).rgb; vec3 k=c-b*.25; c+=k*.22/(1.+abs(k)*2.); c=max(c,0.)*ex*(1.-r2*.62); c=agx(c); 
  float n=fract(sin(dot(gl_FragCoord.xy+time*61.,vec2(12.9898,78.233)))*43758.5453)-.5; c+=n*.018*(1.-c*.6); gl_FragColor=vec4(c*fade,1.); }`);
   this.pvp=new THREE.Matrix4();this.first=true;}
  size(w,h,samples){const H=THREE.HalfFloatType,o={type:H,minFilter:THREE.LinearFilter,magFilter:THREE.LinearFilter}; for(const k of['A','B','C','D'])this[k]?.dispose(); this.A=new THREE.WebGLRenderTarget(w,h,{...o,samples,depthTexture:new THREE.DepthTexture(w,h,THREE.UnsignedIntType)}); this.B=new THREE.WebGLRenderTarget(w,h,o); const a=Math.ceil(w/2),b=Math.ceil(h/2); this.C=new THREE.WebGLRenderTarget(a,b,{...o,type:THREE.UnsignedByteType,depthBuffer:false}); this.D=this.C.clone(); this.bloom.setSize(w,h); this.w=w;this.h=h;}
  pass(m,t){this.q.material=m;this.r.setRenderTarget(t);this.r.render(this.qs,this.qc);}
  render(dt){const r=this.r,c=this.cam,cu=this.cu; r.setRenderTarget(this.A);r.clear();r.render(this.scene,c); const sm=r.shadowMap.autoUpdate; r.shadowMap.autoUpdate=false; const sn=r.shadowMap.needsUpdate; r.shadowMap.needsUpdate=false;
   cu.tD.value=this.A.depthTexture;cu.iP.value.copy(c.projectionMatrixInverse);cu.P.value.copy(c.projectionMatrix);cu.res.value.set(this.w/2,this.h/2); if(this.aoOn!==false){this.pass(this.ao,this.C); this.blur.uniforms.t.value=this.C.texture;this.blur.uniforms.dir.value.set(2/this.w,0);this.pass(this.blur,this.D);this.blur.uniforms.t.value=this.D.texture;this.blur.uniforms.dir.value.set(0,2/this.h);this.pass(this.blur,this.C);}
   const u=this.comp.uniforms;u.t.value=this.A.texture;u.tAO.value=this.C.texture;u.camW.value.copy(c.matrixWorld);if(this.first){this.pvp.multiplyMatrices(c.projectionMatrix,c.matrixWorldInverse);this.first=false;}u.pVP.value.copy(this.pvp);u.mb.value=(this.mb??1)*Math.min(1,.0111/Math.max(dt,.004)); this.pass(this.comp,this.B); this.pvp.multiplyMatrices(c.projectionMatrix,c.matrixWorldInverse);
   this.bloom.render(r,null,this.B,dt,false); cu.res.value.set(this.w,this.h); this.fin.uniforms.t.value=this.B.texture;this.fin.uniforms.time.value=(performance.now()/1000)%10;this.pass(this.fin,null); r.shadowMap.autoUpdate=sm;r.shadowMap.needsUpdate=sn;}
}
