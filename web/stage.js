// Οι φάσεις της πολιορκίας: πρώτο κύμα, σκάλες, ενισχύσεις, κριός, τελευταίο κύμα, επικεφαλής. Και η πίσσα στη βάση του τείχους.
import * as THREE from 'three';
import {R} from './siege.js';
const {clamp:cl,lerp,damp}=THREE.MathUtils,hyp=Math.hypot,ease=t=>t*t*(3-2*t);
// πόσοι έρχονται συνολικά (q), πόσο συχνά (r ανά δευτερόλεπτο), πόσοι το πολύ ταυτόχρονα (cap), πόσοι πάνω στο δάπεδο (deck)
export const SG={wave:{n:1,t:'Το πρώτο κύμα',q:17,r:.62,cap:12,deck:0},climb:{n:2,t:'Οι σκάλες',q:13,r:.46,cap:12,deck:4},relief:{n:3,t:'Οι ενισχύσεις',q:0,r:0,cap:0,deck:0},ram:{n:4,t:'Ο κριός',q:10,r:.26,cap:14,deck:2},last:{n:5,t:'Το τελευταίο κύμα',q:22,r:.62,cap:14,deck:5},boss:{n:6,t:'Ο επικεφαλής της εφόδου',q:0,r:0,cap:0,deck:4}};
const PD=[25.2,32.6],PL=[-7.4,5.2],HITS=5; // πού είναι χυμένη η πίσσα, και πόσα πύρινα βέλη θέλει ο κριός
export const stage={
  setStage(n){const g=SG[n];this.stage=n;this.quota=g.q;this.rate=g.r;this.st0=0;this.wallT=0;this.tell();},
  tell(){const g=SG[this.stage];if(!g)return;const left=this.quota+this.units.filter(u=>u.team=='sel'&&!u.dead&&u.st!='flee'&&u.st!='bowman').length;
    const s={wave:`Σταμάτησέ τους πριν φτάσουν στο τείχος. Έπεσαν ${this.kills}.`,climb:`Κράτα το δάπεδο. Απομένουν ${left}.`,relief:'Πάρε ανάσα.',ram:this.ram&&this.ram.hp>0?`Κάψε τον με πύρινα βέλη. Θέλει ακόμη ${this.ram.hp}.`:`Καίγεται. Απομένουν ${left}.`,last:`Κράτα το δάπεδο. Απομένουν ${left}.`,boss:'Νίκησέ τον.'}[this.stage];
    const k=this.stage+s;if(k===this.told0)return;this.told0=k;this.ob(g.t,`Φάση ${g.n} από 6. ${s}`);},
  deckMax(){return this.film?SG[this.stage].deck+1:SG[this.stage].deck;},
  onDeck(){return this.units.filter(q=>q.team=='sel'&&!q.dead&&(q.st=='fight'||q.st=='mount')).length;},
  stageTick(dt,alive){const g=SG[this.stage];if(!g)return;this.wallT+=dt;this.st0-=dt;this.climbT=(this.climbT||0)-dt;
    if(this.quota>0&&this.st0<0&&alive.length<g.cap){this.st0=1/g.r*R(.6,1.4);const n=R()<.22?3:1;if(n>1)this.st0*=2;for(let i=0;i<n&&this.quota>0;i++){this.quota--;this.runner(R(74,82),R(-6,6));}}
    this.pitTick(dt);this.ramTick(dt);this.tell();if(this.cine)return;const few=this.quota<=0&&alive.length<=2;
    if(this.stage=='wave'&&(this.wallT>36||this.quota<=0&&alive.length<5))this.wave2();
    else if(this.stage=='climb'&&(few||this.wallT>100))this.relief();
    else if(this.stage=='relief'&&this.wallT>13)this.ramStage();
    else if(this.stage=='ram'&&!this.ram&&(few||this.wallT>130))this.lastStage();
    else if(this.stage=='last'&&(few||this.wallT>110))this.wave3();},
  wave1(){this.setStage('wave');this.after(12,()=>this.stage=='wave'&&this.bowmen(2));},
  wave2(){this.phase=2;this.setStage('climb');this.music(.35,3,'m5');this.S.horn(.9,2);this.after(12,()=>this.stage=='climb'&&this.bowmen(3));this.hint('Σκάλες! Q για σπαθί. Κράτα E στο στηθαίο για να ρίξεις τη σκάλα. Δεξί κλικ ή F, ασπίδα.',6500);
    this.after(9,()=>{if(this.stage=='climb'){this.pour();this.once('pit','Κάτω από τις σκάλες έχυσαν πίσσα. Πάρε τόξο με Q, άναψε βέλος με R και ρίξ’ το στη βάση του τείχους.',8000);}});},
  // οι αντίπαλοι κάτω από το τείχος αποσύρονται και οι σκάλες πέφτουν
  retreat(){for(const L of this.siege.ladders){if(L.s==1||L.s==2){L.s=3;L.a=0;L.v=.3;L.burn=0;for(const u of [...L.on]){u.dead=true;u.dt=0;this.drop(u,3);}L.on=[];}L.nq=0;}
    for(const u of this.units)if(u.team=='sel'&&!u.dead&&['run','wait','bowman','push'].includes(u.st)){u.st='flee';u.shoot=false;u.f.climb=null;u.f.stop();}},
  safe(t){this.hero.inv=Math.max(this.hero.inv,t);},
  // ---------- ενισχύσεις
  relief(){this.retreat();this.setStage('relief');const s=this.siege,h=this.hero,T=s.top;for(const u of this.units)if(u.team=='sel'&&!u.dead&&u.deck){u.st='flee';}
    this.S.horn(.8,7);this.music(.5,2,'m3');const free=[[21.9,-5.4],[21.9,3.5],[17.6,-7.2],[17.4,5.4],[19.0,-3.9],[19.0,1.9]].filter(q=>!this.units.some(u=>u.home&&!u.dead&&hyp(u.home[0]-q[0],u.home[1]-q[1])<.3)).slice(0,3);
    const L=[...free.map(q=>[q,0]),[[20.4,-2.9],0],[[20.4,.7],0],[[18.2,-1.1],0],[[22.35,-4.2],1],[[22.35,2.0],1]];this.fresh=L.map(([q,bow],i)=>{const c=[[.17,.018,.016],[.09,.075,.055]],u=this.unit('byz','byz',{hp:bow?120:160,A:c[0].map(v=>v*R(.7,1.3)),B:c[1]});this.setPos(u,12.1+(i%3)*.75,-2.7+(i%4)*1.25+R(-.2,.2),T,s.out);u.home=q;u.heavy=!bow;u.nx=bow?'archer':'fight';u.st='march';u.sp=R(2.7,3.3);u.wt=(i/3|0)*.45+R(.25);u.cd=R(1,2);return u;});
    if(this.hero.dead)return;const f=h.f;f.stop();h.block=false;h.draw=false;this.setPos(h,20.9,-1.1,T,s.out+Math.PI);this.safe(9);h.hp=Math.min(h.max,h.hp+80);h.st=100;h.fa=6;
    this.play([{d:4.4,text:'Λίγοι δικοί μας φτάνουν από το διπλανό τείχος.',f:t=>{const e=ease(t);this.look(s.P(lerp(21.5,22.3,e),lerp(.95,.6,e),T+lerp(2.3,1.95,e)),s.P(lerp(13,16.5,e),-1.4,T+1.1),44);this.dof(6,.2);}},
     {d:3.8,text:'',on:()=>{this.fresh.forEach(u=>this.after(1+R(1.2),()=>!u.dead&&!u.f.act&&u.f.play('cheer',R(.85,1.15))));this.after(.5,()=>f.play('raise',.7));},f:t=>{const e=ease(t);this.look(s.P(lerp(22.3,22.1,e),lerp(.55,.25,e),T+lerp(1.95,1.85,e)),s.P(17,-1.7,T+1.25),50);this.dof(3.6,.25);}}],
     ()=>{f.stop();f.psi=s.out;this.cy=s.out;this.music(.3,3);this.hint('Οι ενισχύσεις πήραν θέση. Πήρες και νέα πύρινα βέλη.',4200);});},
  marchTick(u,dt,go){const f=u.f,p=this.siege.P(...u.home);if((u.wt-=dt)>0){f.vx=f.vz=0;return;}if(f.act=='cheer'){f.vx=f.vz=0;return;}if(go(p[0],p[2],u.sp)<.45){u.st=u.nx;if(u.nx=='archer')f.mode='bow';}this.sep(u,dt);this.move(u,dt);},
  // ---------- κριός κάτω από σκεπή: μόνο η φωτιά τον σταματά
  ramStage(){this.setStage('ram');this.music(.35,3,'m4');const s=this.siege,m=s.ram;const r=this.ram={d:73,l:-.9,hp:HITS,burn:[],stop:29.3,ht:2.4,sw:0,knock:0,out:0,men:[],y:0,p:0};m.g.visible=true;m.log.position.x=0;this.ramPlace(0);
    for(let i=0;i<6;i++){const u=this.runner(r.d,r.l,'selB');u.st='push';u.off=[(i/2|0)*1.55-1.5,i%2?.72:-.72];r.men.push(u);}
    this.S.horn(1,-5);this.safe(6);this.hero.block=false;this.after(20,()=>this.stage=='ram'&&this.bowmen(2));this.pour();
    this.play([{d:4.8,text:'Φέρνουν κριό κάτω από σκεπή. Τα απλά βέλη δεν τον πιάνουν.',f:t=>{const e=ease(t),d=r.d-lerp(8.5,6.6,e),l=r.l+lerp(5.6,4.4,e);this.look(s.P(d,l,s.gy(d,l)+lerp(1.5,1.9,e)),s.P(r.d+.4,r.l,r.y+1.45),44);this.dof(hyp(d-r.d,l-r.l),.3);}},
     {d:3,text:'',f:t=>{const e=ease(t);this.look(s.P(19.6,lerp(1.9,1.5,e),s.top+2.45),s.P(lerp(60,56,e),-1.2,s.y0+1.2),34);this.dof(30,.12);}}],
     ()=>{if(this.film)return;this.setBow(true);this.hero.fa=Math.max(this.hero.fa??0,6);this.hero.fl=true;this.cy=s.out;this.hint(`Πύρινα βέλη! Χτύπα τη σκεπή του κριού ${HITS} φορές πριν φτάσει στην πύλη. Με R ανάβεις και σβήνεις.`,7500);});},
  ramPlace(dt){const r=this.ram,s=this.siege,m=s.ram.g,a=s.gy(r.d-2,r.l),b=s.gy(r.d+2,r.l),y=(a+b)/2;r.y=dt?damp(r.y,y,8,dt):y;r.p=dt?damp(r.p,Math.atan2(a-b,4),6,dt):Math.atan2(a-b,4);const p=s.P(r.d,r.l,r.y-r.out*2.9);m.position.set(...p);m.quaternion.setFromAxisAngle(this.yy??=new THREE.Vector3(0,1,0),s.out+Math.PI).multiply((this.qq??=new THREE.Quaternion()).setFromAxisAngle(this.zz??=new THREE.Vector3(0,0,1),r.p+r.out*.10));},
  ramIn(x,y,z){const r=this.ram;if(!r||r.hp<=0)return false;const [d,l]=this.siege.L(x,z);return Math.abs(d-r.d)<2.85&&Math.abs(l-r.l)<1.5&&y>r.y&&y<r.y+2.95-Math.abs(l-r.l)*.75;},
  ramHit(a,o,p){if(!this.ram||this.ram.hp<=0)return false;for(let k=0;k<=6;k++){const t=k/6,x=lerp(o[0],p[0],t),y=lerp(o[1],p[1],t),z=lerp(o[2],p[2],t);if(!this.ramIn(x,y,z))continue;const r=this.ram,[d,l]=this.siege.L(x,z),hero=a.src?.hero;this.S.thunk([x,y,z],1);
      if(!a.fire){if(hero){this.mark('sh');this.once('ramdry','Το βέλος καρφώθηκε στα δέρματα. Πάτα R για πύρινο βέλος.');}return true;}
      if(hero){this.hits++;this.mark('head');this.S.tone(760,'triangle',.07,.07,null,900,.002,0);}r.burn.push([d-r.d,l-r.l,y-r.y]);this.fx.burst('fire',[x,y,z],30,2,1.4);this.S.noise(600,.8,.7,.8,'lowpass',[x,y,z],200,.01);if(--r.hp<=0)this.ramDown();return true;}return false;},
  ramDown(){const r=this.ram,s=this.siege,c=s.P(r.d,r.l,r.y+1.4);this.S.boom(c,1);this.fx.burst('fire',c,70,4,2);this.fx.burst('chip',c,40,6,1.4);this.shake=Math.max(this.shake,.35);
    r.men.forEach((u,i)=>{if(u.dead)return;if(i%2){u.burn=1.6;u.hp=Math.min(u.hp,9);}u.st='flee';u.f.stop();});this.event('ram',2.8);this.slow(.55,1);this.text('.big','Ο κριός καίγεται',2600);},
  ramTick(dt){const r=this.ram,s=this.siege,h=this.hero;if(!r){const b=this.pit?.s=='burn';if(!b&&s.fl2.intensity<30)s.fl2.position.set(...s.P(31.5,-1,s.y0+3.2));s.fl2.intensity=damp(s.fl2.intensity,b?70*(.85+R(.3)):this.stage=='wave'||this.stage=='relief'?0:24*(.9+R(.2)),6,dt);return;}
    if(r.hp>0){const n=r.men.filter(u=>!u.dead).length;
      if(r.d>r.stop)r.d-=dt*(.42+.09*n);
      else{r.ht-=dt;const q=r.ht<.55?1-r.ht/.55:0;s.ram.log.position.x=q>0?lerp(-.75,.72,q*q):damp(s.ram.log.position.x,-.75,2,dt);if(r.ht<=0){r.ht=3.4;r.knock++;const c=s.P(24.9,r.l,r.y+1.3);this.S.boom(c,1.3);this.fx.burst('chip',c,26,5,1.1,[s.cx*2,1,s.cz*2]);this.fx.burst('dust',c,20,3,1.6);this.shake=Math.max(this.shake,.6);if(!h.dead&&!this.cine&&h.hp>30)h.hp-=4;this.once('ramgate','Ο κριός χτυπά την πύλη! Σκύψε πάνω από τα ξύλα και κάψ’ τον.');
          if(r.knock>=3){r.burn.push([R(-1.5,1.5),R(-.6,.6),2.2]);if(--r.hp<=0)this.ramDown();}}}} // αν αργήσεις, ρίχνουν δαυλούς και οι δικοί μας
    else{r.out+=dt/5.5;if(r.out>=1){s.ram.g.visible=false;this.ram=null;return;}}
    this.ramPlace(dt);const k=r.hp<=0?1-r.out:1;for(const b of r.burn)for(let i=0;i<2;i++)if(R()<dt*34*k){const p=s.P(r.d+b[0]+R(-.5,.5),r.l+b[1]*.8+R(-.4,.4),r.y+b[2]+R(-.1,.2)-r.out*2);this.fx.add('fire',p[0],p[1],p[2],R(-.2,.3),R(1,2),R(-.2,.2),1.5);}
    if(r.hp>0&&R()<dt*16){const p=s.P(r.d-2.3,r.l+1.45,r.y+2.25);this.fx.add('fire',p[0],p[1],p[2],0,1,0,.9);}
    if(!r.burn.length)s.fl2.position.set(...s.P(r.d-3.2,r.l+2.2,r.y+2.7));else{if(R()<dt*3*k*r.burn.length){const p=s.P(r.d,r.l,r.y+2.4);this.fx.add('smoke',p[0],p[1],p[2],.6,1.8,.3,1.4);}s.fl2.position.set(...s.P(r.d,r.l+.5,r.y+3.6));}
    s.fl2.intensity=damp(s.fl2.intensity,(r.burn.length?(20+r.burn.length*22)*k:this.pit?.s=='burn'?60:26)*(.85+R(.3)),6,dt);},
  pushTick(u,dt){const r=this.ram,f=u.f,s=this.siege;if(!r||r.hp<=0){u.st='flee';return;}const p=s.P(r.d+u.off[0],r.l+u.off[1]);f.vx=(p[0]-f.x)/Math.max(dt,.004);f.vz=(p[2]-f.z)/Math.max(dt,.004);const v=hyp(f.vx,f.vz);if(v>3){f.vx*=3/v;f.vz*=3/v;}f.x=p[0];f.z=p[2];f.y=s.gy(r.d+u.off[0],r.l+u.off[1]);f.psi=s.out+Math.PI;},
  // ---------- πίσσα: μια λίμνη στη βάση, ένα πύρινο βέλος την ανάβει
  pour(){this.pit={s:'on',t:0};this.siege.pitM.visible=true;},
  ignite(p){const q=this.pit;if(!q||q.s!='on')return false;const [d,l]=this.siege.L(p[0],p[2]);if(d<PD[0]-.6||d>PD[1]+.6||l<PL[0]||l>PL[1])return false;q.s='burn';q.t=7.5;q.o=[d,l];q.r=0;this.S.noise(300,.7,1.1,1.6,'lowpass',p,90,.05);this.S.boom(p,.5);this.mark('kill');this.slow(.5,.7);this.once('pitok','Η φωτιά κρατά τις σκάλες μακριά για λίγο. Σε λίγη ώρα θα ρίξουν ξανά πίσσα.');return true;},
  pitTick(dt){const q=this.pit,s=this.siege;if(!q)return;if(q.s=='off'){if((q.t-=dt)<=0&&(this.stage=='climb'||this.stage=='ram'||this.stage=='last')){this.pour();this.hint('Έριξαν ξανά πίσσα στη βάση του τείχους.',2600);}return;}if(q.s!='burn')return;
    q.t-=dt;q.r+=dt*9;const k=Math.min(1,q.t/1.6);for(let i=0;i<14;i++)if(R()<dt*32*k){const d=R(...PD),l=R(...PL);if(hyp(d-q.o[0],l-q.o[1])>q.r)continue;const p=s.P(d,l,s.gy(d,l)+.1);this.fx.add('fire',p[0],p[1],p[2],R(-.2,.3),R(1.2,2.6),R(-.2,.2),2.1);if(R()<.06)this.fx.add('smoke',p[0],p[1]+1.5,p[2],.5,1.8,.3,1.3);}
    if(!this.ram?.burn.length)s.fl2.position.set(...s.P(28.6,-1,s.y0+2.6));
    for(const u of this.units){if(u.team!='sel'||u.dead||u.air||!(u.st=='run'||u.st=='wait'||u.st=='push'||u.st=='climb'&&u.p<.3))continue;const [d,l]=s.L(u.f.x,u.f.z);if(d<PD[0]||d>PD[1]+.3||l<PL[0]||l>PL[1]||hyp(d-q.o[0],l-q.o[1])>q.r)continue;u.burn=Math.max(u.burn||0,1.4);u.hp-=dt*45;if(u.hp<=0)this.die(u,this.hero);}
    for(const L of s.ladders)if(L.s==2&&!(L.burn>0)&&q.r>5&&q.t>2){L.burn=2.4;L.bp=.12;}
    if(this.ram&&this.ram.hp>0&&this.ram.d<PD[1]+1.5&&!q.ram){q.ram=1;this.ram.burn.push([1,0,1.8]);if(--this.ram.hp<=0)this.ramDown();}
    if(q.t<=0){q.s='off';q.t=26;s.pitM.visible=false;}},
  hot(){return this.pit?.s=='burn'&&this.pit.t>1;},
  // ---------- τελευταίο κύμα και επικεφαλής
  lastStage(){this.setStage('last');this.music(.42,3,'m6');this.S.horn(1,2);this.hint('Έρχονται όλοι μαζί. Έχεις πια κι άλλους δίπλα σου.',4200);this.after(8,()=>this.stage=='last'&&this.bowmen(3));const h=this.hero;h.hp=Math.min(h.max,h.hp+40);},
  wave3(){this.phase=3;this.retreat();this.setStage('boss');this.pit=null;this.siege.pitM.visible=false;const L=this.siege.ladders[1];L.s=2;L.a=0;L.v=0;L.burn=0;const c=[[.10,.016,.055],[.22,.15,.05]],u=this.boss=this.unit('selA','sel',{hp:620,A:c[0],B:c[1],scale:1.1});u.boss=true;u.st='climb';u.L=L;u.p=.55;u.f.psi=this.siege.out+Math.PI;L.on.push(u);this.S.horn(1,-3);this.text('.big','Ο επικεφαλής της εφόδου',3200);this.safe(6);const f=u.f,s=this.siege;
    this.play([{d:4.4,f:t=>{const w=f.w.w?f.w.w(f.w.head):[f.x,f.y+1.6,f.z];this.look(s.P(23.1,-1.05+.95-t*.4,s.top+2.35),w,36);this.dof(hyp(w[1]-s.top-2.35,2),.7);}}],()=>{if(!this.film)this.setBow(false);});},
};
