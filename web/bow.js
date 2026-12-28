// Το τόξο: τέντωμα, σημάδι, πύρινα βέλη, τοξότες αντίπαλοι. Εγκαθίσταται πάνω στην Battle από το battle.js.
import * as THREE from 'three';
import {R} from './siege.js';
import {CLIP} from './army.js';
const {clamp:cl,damp,lerp}=THREE.MathUtils,hyp=Math.hypot,wrap=a=>Math.atan2(Math.sin(a),Math.cos(a)),sst=(a,b,x)=>{x=cl((x-a)/(b-a),0,1);return x*x*(3-2*x);};
const FULL=.95,BEST=.45,TIRE=1.9;        // πλήρες τέντωμα, παράθυρο τέλειας βολής μετά από αυτό, πότε τρέμει το χέρι
const speed=p=>30+34*p,FIRES=6;
export const bow={
  // μπροστά στα ξύλα και κοιτώντας έξω: ο ήρωας σκύβει πάνω από το οχύρωμα
  front(){if(this.mode!='wall')return false;const f=this.hero.f,[d,l]=this.siege.L(f.x,f.z);return d>20.4&&l>-6.6&&l<4.5&&Math.abs(wrap(this.cy-this.siege.out))<2.1;},
  pull(){return cl(((this.hero.dt0||0)-.12)/(FULL-.12),0,1);},
  // πού δείχνει το σταυρόνημα: μορφή, έδαφος ή τα ξύλα του τείχους
  aimPoint(){
    const c=this.cam.position,cp=Math.cos(this.cp),d=[Math.cos(this.cy)*cp,Math.sin(this.cp),-Math.sin(this.cy)*cp],s=this.siege,wall=this.mode=='wall';let best=220,hit=null,wood=false,near=null,na=.075;
    const v=speed(this.pull());
    for(const u of this.units){if(u.team=='byz'||u.dead||u.air)continue;const x=u.f.x-c.x,y=u.f.y+.95-c.y,z=u.f.z-c.z,k=x*d[0]+y*d[1]+z*d[2];if(k<2)continue;const ex=x-d[0]*k,ey=y-d[1]*k,ez=z-d[2]*k;if(k<best&&hyp(ex,ez)<.42+k*.004&&Math.abs(ey)<.98){best=k;hit=u;}
      const t=k/v,lx=ex+u.f.vx*t,lz=ez+u.f.vz*t,a=hyp(lx,ey,lz)/k;if(a<na){na=a;near={u,k,t};}}
    if(!hit&&near)best=near.k;
    for(let k=.6;k<best;k+=k<14?.35:2){const x=c.x+d[0]*k,y=c.y+d[1]*k,z=c.z+d[2]*k;if(wall&&k<14){const [D,l]=s.L(x,z);if(D>11.4&&D<23&&l>-13&&l<11&&y<s.top||D>23&&D<23.5&&l>-7&&l<4.6&&y<s.top+(s.lad.some(q=>Math.abs(l-q)<.6)?.75:1.55)){best=k;hit=null;near=null;wood=true;break;}}if(y<this.world.H_(x,z)){if(!near||k<near.k-6){best=k;hit=null;}break;}}
    if(this.ram&&this.ram.hp>0)for(let k=3;k<Math.min(best+8,90);k+=.6)if(this.ramIn(c.x+d[0]*k,c.y+d[1]*k,c.z+d[2]*k)){best=k;hit=null;near=null;wood=false;break;}
    return{p:[c.x+d[0]*best,c.y+d[1]*best,c.z+d[2]*best],hit,near,wood};
  },
  bowTick(i,busy,aiming,ml,dt){
    const h=this.hero,f=h.f,X=this.$('.x');X.style.opacity=aiming&&!busy&&!this.film?1:0;
    // πύρινα βέλη: ανάβουν στα μαγκάλια του τείχους
    if(this.mode=='wall'){h.fa??=FIRES;for(const q of this.siege.fires)if(hyp(q[0]-f.x,q[2]-f.z)<1.7&&h.fa<FIRES){h.fa=FIRES;this.S.noise(500,1,.35,.5,'lowpass',q,180,.02);this.hint('Πήρες φωτιά από το μαγκάλι.',1800);}}
    if(this.K.r){this.K.r=false;if(h.fa>0)h.fl=!h.fl;else this.hint('Τα πύρινα βέλη τελείωσαν. Πλησίασε ένα μαγκάλι.',2600);}
    if(h.fa<FIRES&&(h.ft=(h.ft||0)+dt)>(this.stage=='ram'?2.2:11)){h.ft=0;h.fa++;} // σου δίνουν καινούρια
    if(i.ai)h.fl=!!i.fire&&h.fa>0;
    if(i.held&&!busy){
      if(!h.draw){if(h.st<=5){this.tired();return;}h.draw=true;h.dt0=0;h.full=false;f.play('aim',1.25);this.S.noise(300,4,.10,.6,'bandpass',[f.x,f.y+1.3,f.z],560,.2,0);}
      h.dt0+=dt;const p=this.pull();if(!h.full&&h.dt0>=FULL){h.full=true;this.S.tone(720,'triangle',.05,.07,[f.x,f.y+1.4,f.z],900);}
      if(h.dt0>FULL)h.rest=Math.max(h.rest,.3);if(h.dt0>TIRE&&!i.ai){h.st=Math.max(0,h.st-15*dt);const A=(h.st<12?.075:.03)*Math.min(1,h.dt0-TIRE),t=this.time;this.cy+=Math.cos(t*2.3)*A*dt*2;this.cp=cl(this.cp+Math.sin(t*3.1)*A*dt*2,-1.25,.6);}
      let ap;if(i.aimAt){const q=i.aimAt.f,tt=hyp(q.x-f.x,q.z-f.z)/speed(1);ap={p:[q.x+q.vx*tt,q.y+1.1,q.z+q.vz*tt]};}else ap=this.aimPoint();
      h.ap=ap;const g=[f.x,f.y+1.46,f.z],v=this.aimV(g,ap.p,speed(p));f.aim=damp(f.aim,Math.atan2(v[1],hyp(v[0],v[2])),14,dt);
      if(h.fl){const q=f.w.w(f.w.bowG);if(R()<.6)this.fx.add('fire',q[0]+Math.cos(f.psi)*.34,q[1]+.03,q[2]-Math.sin(f.psi)*.34,0,.2,0,.24);}
      const best=h.dt0>=FULL&&h.dt0<FULL+BEST;X.style.setProperty('--g',lerp(24,7,p).toFixed(1)+'px');X.className='x'+(ap.wood?' no':best?' best':h.dt0>=FULL?' full':'')+(ap.hit?' tgt':'');
      this.lead(p>.25&&!i.ai&&!this.film?ap.near:null,p);
    }else{
      this.lead(null);
      if(h.draw){h.draw=false;
        if(h.dt0>.3&&h.ap){const p=this.pull(),best=h.dt0>=FULL&&h.dt0<FULL+BEST;let a=f.w.w(f.w.bowG);a[1]+=.03;
          if(!i.ai&&!h.ap.wood&&this.front()){const s=this.siege,[,l]=s.L(a[0],a[2]);a=s.P(23.55,l,Math.max(a[1],s.top+1.68));}
          const fl=h.fl&&h.fa>0,o=this.fire(a,h.ap.p,'byz',speed(p),(i.ai?.35:0)+(1-p)*.9,fl,h);if(o){o.pw=p;o.best=best||i.ai;if(fl&&--h.fa<=0)h.fl=false;}
          this.last=o;this.shots++;this.spend(8);this.S.bow(a,.7+p*.6);if(best)this.S.tone(150,'sine',.22,.14,a,70);f.play('loose');this.kick=.5+p*.5;if(!i.ai)this.scare(h.ap.p);this.shake=Math.max(this.shake,.05+.07*p);
        }else f.stop();}
      f.aim=damp(f.aim,0,8,dt);}
  },
  // μικρό σημάδι μπροστά από αυτόν που τρέχει: εκεί πρέπει να πάει το βέλος
  lead(n,p){const e=this.$('.ld');if(!n||hyp(n.u.f.vx,n.u.f.vz)<.8){e.style.opacity=0;return;}const f=n.u.f,t=hyp(f.x-this.cam.position.x,f.z-this.cam.position.z)/speed(p)/Math.max(.4,Math.cos(this.cp)),v=(this.lv??=new THREE.Vector3()).set(f.x+f.vx*t,f.y+1.1,f.z+f.vz*t).project(this.cam);if(v.z>1){e.style.opacity=0;return;}e.style.opacity=.9;e.style.transform=`translate(${((v.x*.5+.5)*innerWidth).toFixed(1)}px,${((.5-v.y*.5)*innerHeight).toFixed(1)}px)`;},
  mark(k){const e=this.$('.hm');if(this.film)return;e.className='hm '+k;e.getAnimations?.().forEach(a=>a.cancel());e.animate?.([{opacity:1,transform:'scale(1.5)'},{opacity:1,transform:'scale(1)',offset:.25},{opacity:0,transform:'scale(1)'}],{duration:k=='kill'?620:420,easing:'ease-out'});},
  // βέλος του ήρωα πάνω σε αντίπαλο. y: ύψος στο σώμα, e: απόσταση από τον άξονα
  arrowHit(u,a,p,y,e){
    const f=u.f,head=y>1.48&&e<.30,dx=a.v[0],dz=a.v[2],m=hyp(dx,dz)||1,front=(-dx*Math.cos(f.psi)+dz*Math.sin(f.psi))/m>.15,sh=(f.act=='block'||f.act=='parry'||u.gd)&&front&&y>.62&&!head;
    let amt=lerp(20,60,a.pw??1)*(a.best?1.2:1);this.hits++;
    if(sh&&!a.best){ // η ασπίδα το κρατά
      const q=f.w.w(f.w.shield);this.S.thunk(q,1.1);this.S.shield(q,.5);this.fx.burst('chip',q,6,2,.5);u.kx=dx/m*1.2;u.kz=dz/m*1.2;this.mark('sh');this.once('shield','Κρατούν ασπίδα. Χτύπα κεφάλι ή πόδια, ή άφησε το βέλος μόλις το σταυρόνημα γίνει χρυσό.');if(a.fire)this.burn(u);return;}
    if(sh)amt*=.7;if(head)amt*=2.3;else if(y<.62){amt*=.7;u.slowT=2.5;}
    if(a.fire&&u.st=='climb'&&u.L&&u.L.s==2&&!(u.L.burn>0)){u.L.burn=3;u.L.bp=u.p;} // μαζί με αυτόν πιάνει φωτιά και η σκάλα
    if(a.fire&&this.mode=='wall')this.ignite(p);
    this.damage(u,amt,this.hero,true);if(head&&!u.dead)this.S.clang(p,.5);
    this.mark(u.dead?'kill':head?'head':'ok');this.S.tone(head?1150:760,'triangle',.07,.07,null,head?1500:900,.002,0);
    if(u.dead&&head)this.S.clang(p,.8);if(a.fire&&!u.dead)this.burn(u);else if(a.fire)this.fx.burst('fire',p,16,1.4,1);
  },
  // όσοι τρέχουν κοντά στο σημείο που ρίχνεις σηκώνουν ασπίδα
  scare(p){for(const u of this.units)if(u.st=='run'&&!u.dead&&!u.f.act&&hyp(u.f.x-p[0],u.f.z-p[2])<9&&R()<(u.type=='selA'?.6:.28))this.after(R(.15,.7),()=>{if(!u.dead&&u.st=='run'&&!u.f.act){u.f.play('block');u.bt=R(1.4,2.8);}});},
  runTick(u,dt){const f=u.f;u.slowT=Math.max(0,(u.slowT||0)-dt);if(u.bt>0&&(u.bt-=dt)<=0&&f.act=='block')f.stop();if(u.type=='selB'){u.wv??=R(1.3,2.4);const q=Math.sin(this.time*u.wv+u.wv*9)*1.5*7*dt;f.vx+=Math.sin(f.psi)*q;f.vz+=Math.cos(f.psi)*q;}return u.sp*(u.slowT>0?.5:1)*(f.act=='block'?.8:1);},
  burn(u){u.burn=3;},
  burnTick(dt){ // φωτιά πάνω σε ανθρώπους και σκάλες
    for(const u of this.units)if(u.burn>0){u.burn-=dt;const f=u.f;if(R()<dt*40)this.fx.add('fire',f.x+R(-.2,.2),f.y+R(.6,1.5),f.z+R(-.2,.2),R(-.2,.2),R(.6,1.2),R(-.2,.2),.8);if(!u.dead){u.hp-=dt*11;if(u.hp<=0)this.die(u,this.hero);}}
    if(this.mode=='wall')for(const L of this.siege.ladders)if(L.burn>0){if(L.s!=2){L.burn=0;continue;}L.burn-=dt;for(let i=0;i<3;i++)if(R()<dt*45){const q=this.siege.ladPos(L,cl(L.bp+R(-.16,.16)*(3.4-L.burn),0,1));this.fx.add('fire',q[0]+R(-.2,.2),q[1],q[2]+R(-.2,.2),R(-.2,.2),R(.8,1.6),R(-.2,.2),1.2);}if(L.burn<=0)this.pushLadder(L,this.hero);}
  },
  ladderHit(a,o,p){for(const L of this.siege.ladders)if(L.s==2&&!(L.burn>0))for(let k=0;k<=14;k++){const q=this.siege.ladPos(L,k/14),vx=p[0]-o[0],vy=p[1]-o[1],vz=p[2]-o[2],t=cl(((q[0]-o[0])*vx+(q[1]-o[1])*vy+(q[2]-o[2])*vz)/(vx*vx+vy*vy+vz*vz+1e-9),0,1);if(hyp(o[0]+vx*t-q[0],o[1]+vy*t-q[1],o[2]+vz*t-q[2])<.55){L.burn=3;L.bp=k/14;this.fx.burst('fire',q,26,1.6,1.3);this.S.noise(600,.8,.6,.6,'lowpass',q,200,.01);this.mark('head');return true;}}return false;},

  // ---------- τοξότες των Οθωμανών: στέκονται μακριά και σε σημαδεύουν
  bowmen(n){const c=[[.05,.03,.02],[.09,.07,.05]];for(let i=0;i<n;i++){const u=this.unit('selC','sel',{hp:46,A:c[0].map(v=>v*R(.8,1.6)),B:c[1]}),l=(i-(n-1)/2)*7+R(-1.5,1.5);this.setPos(u,R(66,72),l*1.2,undefined,this.siege.out+Math.PI);u.st='bowman';u.to=[R(43,50),l];u.cd=R(1,3.5);u.heavy=false;}},
  bowmanTick(u,dt,go){
    const f=u.f,h=this.hero,s=this.siege,p=s.P(u.to[0],u.to[1]);if(f.act=='hurt'||u.stun>0){f.vx=f.vz=0;u.shoot=false;this.move(u,dt);return;}
    if(hyp(p[0]-f.x,p[2]-f.z)>.8&&!u.shoot){go(p[0],p[2],4);this.sep(u,dt);this.move(u,dt);return;}
    f.vx=damp(f.vx,0,8,dt);f.vz=damp(f.vz,0,8,dt);u.cd-=dt;
    const T=h.dead?null:h.f;if(T){const a=Math.atan2(-(T.z-f.z),T.x-f.x);f.psi+=wrap(a-f.psi)*Math.min(1,dt*6);}
    if(!u.shoot&&u.cd<0&&T&&!f.act&&!this.units.some(q=>q!==u&&q.shoot)){u.shoot=true;f.play('shoot',.55);this.once('bowmen','Τοξότης σε σημαδεύει. Ρίξ’ τον, καλύψου πίσω από τα ξύλα ή σήκωσε ασπίδα.');}
    if(u.shoot&&f.act=='shoot'){const a=[f.x,f.y+1.46,f.z],b=[T?T.x+(T.vx||0)*.35:f.x,T?T.y+1.15:f.y,T?T.z+(T.vz||0)*.35:f.z],v=this.aimV(a,b,42);f.aim=damp(f.aim,Math.atan2(v[1],hyp(v[0],v[2])),8,dt);if(!f.hitDone&&f.at>.73){f.hitDone=true;const o=this.fire(f.w.w(f.w.bowG),b,'sel',42,.35,this.siege.night>.4&&R()<.4,u);if(o)o.dm=11;this.S.bow(a,.9);}}
    else if(u.shoot){u.shoot=false;u.cd=R(2.4,4.6);if(R()<.45)u.to=[cl(u.to[0]+R(-4,4),40,54),cl(u.to[1]+R(-6,6),-14,14)];}
    if(!u.shoot)f.aim=damp(f.aim,0,6,dt);this.sep(u,dt);this.move(u,dt);
  },
  aimedBy(){return this.units.filter(u=>u.st=='bowman'&&!u.dead&&u.shoot&&u.f.act=='shoot');},
};
