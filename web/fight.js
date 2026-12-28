// Κανόνες της μάχης σώμα με σώμα: χτυπήματα, ασπίδα, αντοχή, τακτική των αντιπάλων.
// Εγκαθίσταται πάνω στην Battle από το battle.js.
import * as THREE from 'three';
import {CLIP} from './army.js';
import {R} from './siege.js';
const {clamp:cl,damp}=THREE.MathUtils,hyp=Math.hypot,wrap=a=>Math.atan2(Math.sin(a),Math.cos(a));
const PUSH=[.8,.6,26],HOOK=22; // σκάλα: βασικός χρόνος, επιπλέον ανά άντρα πάνω, αντοχή ανά δευτερόλεπτο, και πόσο κρατούν οι γάντζοι
const HARD={dmg:1.2,gap:[1.1,1],calm:6.5,heal:4}; // δυσκολία: ζημιά αντιπάλων, παύση ανάμεσα στα χτυπήματά τους (αρχή, τέλος), πότε και πόσο γρήγορα γυρίζει η ζωή
const COST={light:6,sweep:10,lunge:10,heavy:12,riposte:0,bash:10,dodge:14};
const PARRY=.32;                      // δευτερόλεπτα μετά το σήκωμα της ασπίδας που μετράνε για απόκρουση
const COMBO=['slash1','slash2','thrust'],LIGHT=[32,34,46];
const FULL=.48;                       // κράτημα για πλήρες βαρύ χτύπημα
const isAtk=f=>!!(f.act&&CLIP[f.act].hit&&f.act!='shoot');
const left=u=>(CLIP[u.f.act].hit-u.f.at)/(u.rt||u.f.rate||1)+Math.max(0,u.wait||0); // χρόνος ως το χτύπημα

export const fight={
  // ---------- κοινά
  once(k,t,ms=5200){this.told??=new Set();if(this.film||this.told.has(k))return;this.told.add(k);this.hint(t,ms);},
  spend(n){const h=this.hero;h.st=Math.max(0,h.st-n);h.rest=.4;},
  threat(){const h=this.hero.f;let b=null,bt=9;for(const u of this.units){if(u.team!='sel'||u.dead||u.foe!==this.hero||!isAtk(u.f)||u.f.hitDone||hyp(u.f.x-h.x,u.f.z-h.z)>3.8)continue;const t=left(u);if(t<bt){bt=t;b=u;}}return b;},
  stagger(t,d){const f=t.f;t.stun=d;t.gT=0;t.gd=false;t.wait=0;t.next=null;t.kind='';t.block=false;f.play('stag',1.5/d);},
  guardBreak(t,d){const p=t.f.w.w(t.f.w.shield);this.stagger(t,d);t.gp=t.gm;this.S.shield(p,1.3);this.S.thunk(p,.9);this.fx.burst('chip',p,10,3,.6);this.fx.burst('spark',p,18,5);},

  strike(u){
    const f=u.f,k=u.kind,wide=k=='sweep',reach=(u.type=='selB'?2.0:2.15)*(u.boss?1.15:1)+(k=='lunge'?.45:wide?.25:0),arc=wide?1.55:k=='crush'?.62:.95,L=[];
    for(const t of this.units){if(t.team==u.team||t.dead||t.air||t.st=='climb'&&!u.hero)continue;const dx=t.f.x-f.x,dz=t.f.z-f.z,d=hyp(dx,dz),a=Math.abs(wrap(Math.atan2(-dz,dx)-f.psi));if(d>reach+(t.st=='climb'?.5:0)||a>arc||Math.abs(t.f.y-f.y)>1.9)continue;L.push([d+a*1.2-(t===u.aimT?.8:0),t]);}
    L.sort((a,b)=>a[0]-b[0]);
    const amt=u.hero?{light:LIGHT[u.combo||0],sweep:30,lunge:48,heavy:72+48*Math.min(1,(u.ch||0)/FULL),riposte:130}[k]||28
      :k=='crush'?(u.boss?32:26):u.boss?16:u.team=='byz'?(this.film?17:14):({over:12,thrust:11,lunge:12}[f.act]||9);
    for(const [,t] of L.slice(0,wide?3:1))this.damage(t,amt,u);
  },

  damage(t,amt,s,arrow){
    if(t.dead)return false;if(t.boss&&s.team=='byz'&&!s.hero)amt*=.3; // ο επικεφαλής είναι δική σου δουλειά
    const f=t.f,h=t.hero,k=arrow?'':s.kind;
    if(t.inv>0){if(h&&!arrow&&f.act=='dodge'&&!t.pd&&!this.film){t.pd=true;t.edge=1.3;t.st=Math.min(100,t.st+16);this.slow(.35,.30);this.S.whoosh([f.x,f.y+1.3,f.z],1.2);}return false;}
    const dx=s.f.x-f.x,dz=s.f.z-f.z,off=Math.abs(wrap(Math.atan2(-dz,dx)-f.psi)),facing=off<1.25,m=1/(hyp(dx,dz)||1),p=[f.x+dx*.25,f.y+1.25,f.z+dz*.25];
    if(h){
      if(t.block&&facing){const sp=f.w.w(f.w.shield);
        if(k!='crush'&&!arrow&&t.blockT<t.pw){ // απόκρουση
          this.S.clang(sp,1.4);this.S.shield(sp,.9);this.fx.burst('spark',sp,36,6);this.stagger(s,s.boss?1.35:1.75);f.play('deflect');t.rip=1.7;t.st=Math.min(100,t.st+24);this.hs=.07;this.slow(.28,.30);this.shake=Math.max(this.shake,.25);
          this.text('.hint','Απόκρουση! Χτύπα τώρα.',1100);return true;}
        this.S.shield(sp,k=='crush'?1.5:1);this.fx.burst('spark',sp,10,3.5);t.kx=-dx*m*1.5;t.kz=-dz*m*1.5;this.shake=Math.max(this.shake,.28);
        this.spend(arrow?6:k=='crush'?50:s.boss?20:14);
        if(k=='crush'||t.st<=0){this.stagger(t,k=='crush'?.8:1.3);t.st=Math.max(t.st,30);s.cd=Math.min(s.cd??9,.15); // όποιος σπάσει την άμυνα ακολουθεί
          this.once('broke',k=='crush'?'Το κόκκινο χτύπημα σπάει την άμυνα. Πάτα Κενό για να το αποφύγεις.':'Η αντοχή σου τελείωσε και η άμυνα έσπασε. Κατέβαζε την ασπίδα για να ξεκουραστείς.');if(k!='crush')return true;amt*=.45;}
        else{f.play('parry');return true;}
      }
      amt*=this.film?.35:HARD.dmg;
    }else if(s.hero&&!arrow){
      if(t.gd&&off<1.3&&k!='riposte'){const sp=f.w.w(f.w.shield);
        if(k=='heavy'){this.guardBreak(t,t.boss?1.2:1.6);this.hs=.09;amt*=.55;}
        else{ // η ασπίδα του κρατά: το σπαθί αναπηδά και ανοίγεσαι σε αντεπίθεση
          t.gp-=k=='lunge'?2:1;this.S.shield(sp,1);this.S.clang(sp,.6);this.fx.burst('spark',sp,14,4.5);this.shake=Math.max(this.shake,.15);
          if(t.gp<=0){this.guardBreak(t,1.5);return true;}
          f.play('parry');t.hp=Math.max(1,t.hp-amt*.25);t.cd=Math.max(t.cd,.45);
          this.once('guard','Κρατά ψηλά την ασπίδα. Κράτα πατημένο το χτύπημα, ή πάτα E, για να του την ανοίξεις.');return true;}
      }
    }else if(facing&&!t.stun&&!isAtk(f)&&!arrow&&f.mode!='bow'&&R()<(t.boss?.5:t.heavy?.36:.24)){const sp=f.w.w(f.w.shield);f.play('parry');this.S.shield(sp,.9);if(R()<.6)this.S.clang(sp,.7);this.fx.burst('spark',sp,14,4.5);t.cd=Math.min(t.cd,.5);return true;}
    const big=k=='heavy'||k=='riposte'||k=='crush';
    if(s.hero&&!arrow){if(t.stun>0)amt*=1.3;else if(off>2)amt*=1.35;if(s.edge>0){amt*=1.35;s.edge=0;}this.hs=Math.max(this.hs||0,k=='riposte'?.12:big?.09:.045);this.shake=Math.max(this.shake,big?.34:.12);}
    t.hp-=amt;const kb=s.hero?(big?3.4:1.5):k=='crush'?3.6:1.6;t.kx=-dx*m*kb;t.kz=-dz*m*kb;this.fx.burst('blood',p,arrow?6:big?22:13,big?3.2:2.4,1,[-dx*m*1.4,.8,-dz*m*1.4]);if(!arrow&&t.heavy)this.fx.burst('spark',p,8,4);this.S.flesh(p,big?1.3:s.hero?1:.7);if(t.heavy&&!arrow)this.S.clang(p,.55);
    if(h){t.calm=0;this.shake=Math.max(this.shake,big?.7:.4);this.$('.hurt').style.opacity=.9;}
    if(t.hp<=0){this.die(t,s);return true;}if(t.st=='climb')return true;
    if(h){if(t.stun>0)return true;t.inv=.35;if(k=='crush')this.stagger(t,.9);else if(!(t.kind=='heavy'&&isAtk(f)&&!f.hitDone))f.play('hurt');return true;} // το βαρύ δεν διακόπτεται από ελαφρύ χτύπημα
    t.poise=(t.poise||0)+1;t.chain=(t.chain||0)+(s.hero?1:0);
    if(t.stun>0&&!big)return true;
    const armored=t.kind=='crush'&&isAtk(f)&&!f.hitDone;
    if(big?true:!armored&&(!t.boss||t.poise%4==0)){t.wait=0;t.next=null;f.play('hurt');t.cd=Math.max(t.cd,.35);if(big&&s.hero&&t.stun<=0&&!t.boss)this.stagger(t,1);}
    return true;
  },

  // ---------- ο ήρωας
  heroTick(dt){
    const h=this.hero,f=h.f;if(h.dead){f.vx=f.vz=0;return;}
    const i=this.input();for(const k of['rip','edge','rest'])h[k]=Math.max(0,(h[k]||0)-dt);h.stun=Math.max(0,h.stun-dt);h.since=(h.since||0)+dt;h.pw??=PARRY;
    if(f.act!='dodge')h.pd=false;
    const shove=f.act=='shove',atk=isAtk(f),done=atk&&f.at>CLIP[f.act].hit+.13,down=f.act=='hurt'||f.act=='stag'||f.act=='bounce',busy=down||f.act=='dodge'||atk&&!done;
    h.calm=(h.calm||0)+dt;if(this.film||h.calm>HARD.calm)h.hp=Math.min(h.max,h.hp+dt*(this.film?5:HARD.heal));
    if(!h.rest&&!atk)h.st=Math.min(100,h.st+dt*(h.block?5:34));
    // κίνηση και στόχος
    let mx=Math.cos(i.yaw)*i.y+Math.sin(i.yaw)*i.x,mz=-Math.sin(i.yaw)*i.y+Math.cos(i.yaw)*i.x;const ml=hyp(mx,mz);if(ml>1){mx/=ml;mz/=ml;}
    if(this.bow&&(i.block||i.e&&this.mode!='wall')){this.setBow(false);} // η ασπίδα δουλεύει και με το τόξο στο χέρι: το αφήνει
    const thr=this.threat(),near=this.target(h,4.2,i.ai?null:ml>.2?Math.atan2(-mz,mx):this.cy);
    const t=h.tg=atk&&h.aimT&&!h.aimT.dead&&!h.aimT.air&&hyp(h.aimT.f.x-f.x,h.aimT.f.z-f.z)<4.5?h.aimT:i.block&&thr?thr:near;
    const dT=t?hyp(t.f.x-f.x,t.f.z-f.z):99,aiming=this.bow&&i.held;
    let sp=this.bow?(aiming?1.1:2.9):h.block?1.5:i.run&&!t?4.8:i.run?4.2:t?2.7:3.3;if(atk)sp*=.2;if(down)sp*=.2;if(f.act=='dodge'||h.push)sp=0;
    let want=f.psi;if(this.bow&&aiming||h.block&&!t)want=i.yaw;else if(t&&!(i.run&&ml>.2&&!atk))want=Math.atan2(-(t.f.z-f.z),t.f.x-f.x);else if(i.ai)want=i.yaw;else if(ml>.2)want=Math.atan2(-mz,mx);else if(this.bow)want=i.yaw;
    if(f.act!='dodge'&&f.act!='stag')f.psi+=wrap(want-f.psi)*(1-Math.exp(-(atk?(f.hitDone?3:15):14)*dt));
    // η κάμερα ακολουθεί απαλά τον αντίπαλο που πάει να βγει από το κάδρο, εκτός αν κουνάς το ποντίκι
    if(t&&!this.bow&&!i.ai&&performance.now()-(this.lookT||0)>450){const e=wrap(Math.atan2(-(t.f.z-f.z),t.f.x-f.x)-this.cy),o=Math.abs(e)-.28;if(o>0)this.cy+=Math.sign(e)*o*(1-Math.exp(-3.2*dt));}
    // ασπίδα: διακόπτει την αρχή ή το τέλος ενός χτυπήματος, όχι τη μέση
    const free=!down&&f.act!='dodge'&&!(atk&&!done&&f.at>.12)&&!shove,bl=!this.bow&&!!i.block&&free;
    if(bl&&!h.block){h.pw=h.lastB<.45?.10:PARRY;h.blockT=0;h.lastB=0;if(f.act!='deflect')f.play('block',1.5);this.S.noise(900,2,.10,.09,'bandpass',[f.x,f.y+1.3,f.z],500);}
    else if(bl&&(!f.act||atk))f.play('block',1.5);
    if(!bl&&h.block&&f.act=='block')f.stop();h.block=bl;h.blockT+=dt;h.lastB=(h.lastB??9)+(bl?0:dt);
    // αποφυγή
    if(i.dodge&&!busy&&!shove){if(h.st>8){this.spend(COST.dodge);const q=ml>.2?[mx,mz]:[-Math.cos(f.psi),Math.sin(f.psi)];h.dv=[q[0]*7.4,q[1]*7.4];f.play('dodge');h.inv=.34;h.pd=false;this.S.whoosh([f.x,f.y+1,f.z],.5);this.dust(f,6);h.block=false;h.kind='';}else this.tired();}
    // σκάλα ή ώθηση με την ασπίδα
    if(this.mode=='wall')this.heave(i,busy,shove,dt);
    if(i.e&&!busy&&!shove&&!h.push&&!this.bow&&!(this.mode=='wall'&&this.nearLad())){if(h.st>5){this.spend(COST.bash);f.play('shove',1.1);h.block=false;}else this.tired();}
    if(this.bow)this.bowTick(i,busy,aiming,ml,dt);
    else{f.aim=0;this.swordTick(i,t,dT,ml,atk,down,dt);}
    this.swing(h);
    if(f.act=='shove'&&!f.hitDone&&f.at>.24){f.hitDone=true;const p=f.w.w(f.w.shield);{this.S.shield(p,.8);const q=this.target(h,2.1);if(q&&(!q.boss||q.gd)){this.guardBreak(q,q.boss?.8:1.3);q.kx=Math.cos(f.psi)*3.4;q.kz=-Math.sin(f.psi)*3.4;this.hs=.05;}}}
    // βήμα προς τον στόχο, ώστε το χτύπημα να φτάνει
    const a2=isAtk(f)&&f.act!='shove';let lun=0;if(a2&&t&&!f.hitDone&&f.rate>0){const need=dT-1.4,rem=Math.max(.06,(CLIP[f.act].hit-f.at)/f.rate);if(need>0)lun=Math.min(h.kind=='lunge'?7.5:4.4,need/rem);}
    const gx=mx*sp+Math.cos(f.psi)*lun,gz=mz*sp-Math.sin(f.psi)*lun,q=a2?20:11;f.vx=damp(f.vx,gx,q,dt);f.vz=damp(f.vz,gz,q,dt);if(f.act=='dodge'){const k=Math.max(0,1-f.at/.46);f.vx=h.dv[0]*k;f.vz=h.dv[1]*k;}
    this.move(h,dt);
  },
  // ---------- σκάλα: κρατάς E και σπρώχνεις. Βαραίνει με όσους είναι πάνω, τρώει αντοχή, και μετά από κάθε ρίξιμο τη δένουν με γάντζους.
  nearLad(){const [d,l]=this.siege.L(this.hero.f.x,this.hero.f.z);return this.siege.ladders.find(q=>q.s==2&&!q.on.some(u=>u.boss)&&hyp(d-22.6,l-q.l)<1.9);},
  heave(i,busy,shove,dt){const h=this.hero,f=h.f,L=h.push,held=i.eh||i.ai&&i.e;h.hook=Math.max(0,(h.hook||0)-dt);
    if(!L){const q=(i.e||held)&&!busy&&!shove&&this.nearLad();if(!q)return;
      if(h.hook>0){if(i.e){this.tired();this.S.clang([f.x,f.y+1,f.z],.35);this.hint('Την έδεσαν με γάντζους και δεν ξεκολλά. Πολέμησε όσους ανεβαίνουν.',2600);}return;}
      if(h.st<25){if(i.e)this.tired();return;}
      if(this.bow)this.setBow(false);h.push=q;h.pp=0;h.cr=0;h.block=false;h.hold=false;f.play('shove');return;}
    const men=L.on.length,end=()=>{L.sh=0;h.push=null;h.pp=0;};
    if(L.s!=2||f.act!='shove'){end();return;}
    if(!held||h.st<=0){if(h.st<=0)this.tired();end();f.at=.40;f.hitDone=true;return;}
    h.pp+=dt/(PUSH[0]+PUSH[1]*men);this.spend(dt*PUSH[2]);f.psi+=wrap(this.siege.out-f.psi)*Math.min(1,dt*12);f.at=Math.min(f.at,.17+.05*h.pp);L.sh=.055*h.pp+Math.sin(this.time*21)*.006;
    if((h.cr-=dt)<0){h.cr=.34;this.S.noise(300+R(160),7,.30,.16,'bandpass',[f.x,f.y+1,f.z],190,.02);}
    if(h.pp>=1){end();h.hook=HOOK;f.at=.24;f.hitDone=true;this.shake=Math.max(this.shake,.25);this.pushLadder(L,h);this.after(2.2,()=>this.once('hook','Τώρα δένουν τις σκάλες με γάντζους. Για λίγη ώρα δεν ρίχνονται.',5200));}},
  tired(){this.hero.rest=Math.max(this.hero.rest,.3);this.$('.st .s').animate?.([{background:'#c2372b'},{background:'#0008'}],350);this.once('tired','Λαχάνιασες. Κάνε ένα βήμα πίσω και η αντοχή γυρίζει.');},
  swordTick(i,t,dT,ml,atk,down,dt){
    const h=this.hero,f=h.f;if(!i.held)h.hold=false;
    const go=(name,kind,rate)=>{if(h.st<=3&&kind!='riposte'){this.tired();return;}this.spend(COST[kind]);f.play(name,rate);f.wh=false;h.kind=kind;h.aimT=t;h.ch=0;h.q=false;h.hold=!!i.held;h.block=false;h.since=0;h.sw=(h.sw||0)+1;};
    const next=()=>{ // τι χτύπημα βγαίνει: από την απόκρουση, την κίνηση ή τη σειρά
      if(h.rip>0&&t){h.rip=0;go('over','riposte',1.5);this.slow(.45,.35);return;}
      const x=i.ai?(i.side||0):i.x,y=i.ai?(i.fwd||0):i.y;
      if(y>.5&&dT>2.3&&dT<4.2)return go('lunge','lunge',1.15);
      if(Math.abs(x)>.5&&Math.abs(y)<.5)return go('sweep','sweep',1.12);
      h.combo=h.since<1.15&&h.kind=='light'?((h.combo||0)+1)%3:0;go(COMBO[h.combo],'light',[1.2,1.2,1.15][h.combo]);};
    if(i.atk&&!down){if(!f.act||['block','parry','deflect'].includes(f.act)||f.act=='dodge'&&f.at>.26)next();else if(atk&&h.kind!='heavy'&&f.at>.12||f.act=='dodge'||f.act=='shove'&&f.hitDone||atk&&f.hitDone)h.q=true;}
    else if(h.q&&(atk&&f.at>CLIP[f.act].hit+.14||f.act=='dodge'&&f.at>.26||!f.act)){h.q=false;if(!down)next();}
    if(down)h.q=false;
    // κράτημα: το ελαφρύ γίνεται βαρύ και φορτίζει
    if(isAtk(f)&&h.kind=='light'&&h.hold&&f.at>.2&&!f.hitDone&&f.at<CLIP[f.act].hit){if(h.st>3){this.spend(COST.heavy);f.play('over',1.25);f.at=.10;h.kind='heavy';h.ch=0;h.sw++;}else h.hold=false;}
    if(h.kind=='heavy'&&f.act=='over'&&!f.hitDone){if(f.at>=.29&&h.hold&&h.ch<1.5){f.rate=0;const c=h.ch;h.ch+=dt;if(c<FULL&&h.ch>=FULL){const p=f.w.w(f.w.head);this.S.tone(1250,'sine',.10,.28,p,1500,.004,.4);this.fx.burst('spark',[p[0],p[1]+.35,p[2]],7,1.6);}}else if(f.rate==0)f.rate=1.2;}
  },
  // ο ήρωας στην ταινία: διαβάζει τον αντίπαλο αλλά κάνει και λάθη
  duelAI(i,t){
    const h=this.hero,f=h.f,dx=t.f.x-f.x,dz=t.f.z-f.z,d=hyp(dx,dz),inc=this.threat(),a=isAtk(f);i.yaw=Math.atan2(-dz,dx);
    if(d>1.95)i.y=d>3.5?1:.75;else if(d<1.1)i.y=-.6;i.x=Math.sin(this.time*.9)*.35;
    if(inc&&(!a||f.at<.12)){const l=left(inc);inc.rd=inc.rd&&inc.rdA===inc.sw?inc.rd:(inc.rdA=inc.sw,.01+R());if(inc.kind=='crush'){if(l<.24){i.dodge=true;i.x=1;i.y=0;}}else if(l<(inc.rd<.35?.2:.55))i.block=true;return i;}
    if((h.aiH=(h.aiH||0)-1)>0){i.held=true;return i;}
    if(h.rip>0){i.atk=true;return i;}
    if(d<3.4&&!f.act){if(t.gd){if(R()<.05){if(R()<.4)i.e=true;else{i.atk=true;i.held=true;h.aiH=52;}}}
      else if(d>2.4){if(R()<.03){i.atk=true;i.fwd=1;}}else if(R()<.10){i.atk=true;i.side=R()<.2?1:0;if(t.stun>.8){i.held=true;h.aiH=44;}}}
    else if(a&&h.kind=='light'&&R()<.08)i.atk=true;
    return i;
  },

  // ---------- οι αντίπαλοι
  begin(u,act,o={}){const f=u.f;u.kind=o.kind||'';u.rt=o.rate||.75;f.play(act,u.rt);f.wh=false;u.wait=o.wait||0;u.waitAt=o.at||.22;u.next=o.next||null;u.gd=false;u.gT=0;u.sw=(u.sw||0)+1;
    if(u.kind=='crush'){const p=f.w.w(f.w.head);this.S.tone(150,'sawtooth',.16,.5,p,95,.02,.4);this.fx.burst('fire',[p[0],p[1]+.3,p[2]],5,.8,.4);}},
  hop(u,a,side){const f=u.f,k=side*1.1,c=Math.cos(a+Math.PI+k),s=-Math.sin(a+Math.PI+k);f.play('dodge');u.dv=[c*6,s*6];u.inv=.26;u.chain=0;u.gd=false;u.gT=0;u.cd=Math.min(u.cd,R(.15,.5));this.dust(f,3);},
  choose(u,d,lv){ // [βάρος, κίνηση, μέγιστη απόσταση]
    const B=u.type=='selB',L=u.boss?[[2,'cut'],[3,'two'],[2.4,'crush'],[1.8,'late'],[1.6,'lunge']]:B?[[3,'cut'],[lv>1?2.6:0,'two'],[lv>1?2.2:.4,'lunge'],[lv>3?1.2:0,'three']]:[[2.4,'cut'],[1.2,'thrust'],[lv>1?2:0,'crush'],[lv>2?1.6:0,'late'],[lv>2?1.4:0,'two']];
    let V=L.filter(q=>q[0]>0&&(q[1]=='lunge'?d>1.9:d<2.2));if(V.length>1)V=V.filter(q=>q[1]!=u.lastM);let s=V.reduce((a,q)=>a+q[0],0)*R();for(const q of V)if((s-=q[0])<=0)return q[1];return null;},
  brawl(u,foe,dt){ // μάχη με τον ήρωα
    const f=u.f,dx=foe.f.x-f.x,dz=foe.f.z-f.z,d=hyp(dx,dz)||.01,a=Math.atan2(-dz,dx),lv=this.mode=='duel'?this.phase:Math.min(4,this.phase+1),atk=isAtk(f),B=u.type=='selB',cx=dx/d,cz=dz/d;
    u.foe=foe;u.gm??=u.boss?3:B?1:2;u.gp??=u.gm;u.gT=Math.max(0,(u.gT||0)-dt);if(!u.gT&&u.gp<u.gm)u.gp=Math.min(u.gm,u.gp+dt*.35);if(!foe.stun&&(u.calm=(u.calm||0)+dt)>1.6){u.chain=0;u.calm=0;}
    if(atk){const c=CLIP[f.act],pre=f.at<c.hit;u.gd=false;
      if(u.wait>0&&f.at>=u.waitAt){f.rate=0;u.wait-=dt;if(u.wait<=0)f.rate=u.rt;}
      f.psi+=wrap(a-f.psi)*(1-Math.exp(-(pre?(u.kind=='crush'?(f.rate?1.5:6):6):1)*dt));
      const l=pre&&f.rate>0&&d>1.5?(f.act=='lunge'?6.2:u.kind=='crush'?3.6:2.8):0;f.vx=damp(f.vx,Math.cos(f.psi)*l,9,dt);f.vz=damp(f.vz,-Math.sin(f.psi)*l,9,dt);
      this.swing(u);
      if(u.next&&f.hitDone&&f.at>c.hit+.15){const n=u.next;if(d<3)this.begin(u,n[0],{rate:.92,next:n[1]});else u.next=null;}
    }else if(u.stun>0||['hurt','stag','bounce'].includes(f.act)){u.gd=false;f.vx=damp(f.vx,0,8,dt);f.vz=damp(f.vz,0,8,dt);if(f.act=='hurt'&&u.chain>=5&&f.at>.2){B||R()<.35?this.hop(u,a,R(-1,1)):(u.gT=R(.9,1.6),u.chain=0,f.stop());}}
    else if(f.act=='dodge'){const k=Math.max(0,1-f.at/.46);f.vx=u.dv[0]*k;f.vz=u.dv[1]*k;}
    else{
      const hs=isAtk(foe.f)&&!foe.f.hitDone&&foe.f.act!='shove';
      if(hs&&foe.aimT===u&&u.seen!==foe.sw&&d<3.4){u.seen=foe.sw;const heavy=foe.kind=='heavy',r=R()/(lv<2?.5:1);if(r<(B?(heavy?.2:.10):u.boss?.10:heavy?.06:.03))this.hop(u,a,R(-1,1));else if(foe.kind!='riposte'&&r<(u.boss?.42:B?.18:.30))u.gT=Math.max(u.gT,R(.6,1.1));}
      if(f.act!='dodge'){
        const mates=this.units.filter(q=>q!==u&&q.team==u.team&&!q.dead&&q.foe===foe&&isAtk(q.f)).length,max=(lv>=4||this.stage=='last'?2:1)+(this.film?1:0),ready=u.cd<0&&mates<max&&!foe.dead;
        if((u.th=(u.th||0)-dt)<0){u.th=R(.7,1.3);if(!ready&&d<3.6&&R()<(u.boss?.3:B?.06:.25))u.gT=R(.7,1.5);}
        const want=ready?1.7:B?2.9:2.6;let vx=0,vz=0;if(d>want+.25){const k=d>5?3.6:u.gT?1.5:2.3;vx=cx*k;vz=cz*k;}else if(d<want-.5){vx=-cx*1.6;vz=-cz*1.6;}
        if(!ready&&d<5){const k=B?1.3:.8;vx+=-cz*u.strafe*k;vz+=cx*u.strafe*k;if(R()<dt*.35)u.strafe*=-1;}
        f.vx=damp(f.vx,vx,7,dt);f.vz=damp(f.vz,vz,7,dt);f.psi+=wrap(a-f.psi)*(1-Math.exp(-8*dt));
        const g=u.gT>0;if(g&&!f.act)f.play('block');else if(!g&&f.act=='block')f.stop();u.gd=g&&(f.act=='block'||f.act=='parry');
        if(ready&&d<3.3&&(!f.act||f.act=='block')&&Math.abs(wrap(a-f.psi))<.6){const m=this.choose(u,d,lv);if(m){u.lastM=m;const s=['slash1','slash2'][R(2)|0],q=s=='slash1'?'slash2':'slash1',rt=u.boss?.82:R(.68,.8);
          if(m=='cut')this.begin(u,B&&R()<.5?'over':s,{rate:rt});else if(m=='thrust')this.begin(u,'thrust',{rate:rt});else if(m=='two')this.begin(u,s,{rate:rt,next:[q,null]});else if(m=='three')this.begin(u,s,{rate:rt,next:[q,['over',null]]});
          else if(m=='late')this.begin(u,s,{rate:.95,wait:R(.3,.6),at:.2});else if(m=='lunge')this.begin(u,'lunge',{rate:.72});else if(m=='crush')this.begin(u,'over',{rate:1,wait:R(.5,.7),at:.29,kind:'crush'});
          u.cd=u.boss?R(.6,1.3)*(u.hp<u.max*.5?.6:1):(B?R(1,2.1):R(1.2,2.5))*(this.film?1.4:HARD.gap[lv<4?0:1]);
          if(u.kind=='crush')this.once('crush','Κόκκινο σημάδι: δεν το σταματά η ασπίδα. Κενό για αποφυγή.');else this.once('ring','Όταν ο χρυσός κύκλος κλείσει, σήκωσε την ασπίδα: δεξί κλικ ή F.',6000);}}
      }}
    if(u.boss&&u.hp<u.max*.5&&!u.mad&&!u.stun){u.mad=true;u.cd=.2;this.S.horn(.35,-5);}
    this.sep(u,dt);this.move(u,dt);
  },

  // ---------- σημάδια πάνω από τους αντιπάλους
  marks(){
    const W=this.w;if(!this.mk){this.mk=[];for(let i=0;i<4;i++){const e=document.createElement('div');e.className='mk';e.innerHTML='<i></i><b></b><u></u>';W.append(e);this.mk.push(e);}}
    const L=[];if(!this.film&&!this.cine&&!this.over&&!this.shot){const h=this.hero;for(const u of this.units){if(u.team!='sel'||u.dead||u.air||u.foe!==h)continue;const d=hyp(u.f.x-h.f.x,u.f.z-h.f.z);if(d>4.6)continue;const at=isAtk(u.f)&&!u.f.hitDone;if(at||u.gd||u.stun>.15)L.push([at?left(u):5+d,u,at]);}for(const u of this.aimedBy())L.push([Math.max(0,(.73-u.f.at)/.55+hyp(u.f.x-h.f.x,u.f.z-h.f.z)/42),u,true]);L.sort((a,b)=>a[0]-b[0]);}
    const v=this.mv??=new THREE.Vector3(),w=innerWidth,H=innerHeight;
    {const h=this.hero,on=this.mode=='wall'&&!this.film&&!this.cine&&!this.over&&!h.dead&&!this.shot,q=on&&(h.push||this.nearLad());let e=this.lp;if(!e){e=this.lp=document.createElement('div');e.className='lp';e.innerHTML='<b></b><i><u></u></i>';W.append(e);}
      e.style.opacity=q?1:0;if(q){const p=this.siege.ladPos(q,1);v.set(p[0],p[1]+.35,p[2]).project(this.cam);const bk=v.z>1;e.style.transform=`translate(${cl(bk?w/2:(v.x*.5+.5)*w,120,w-120).toFixed(1)}px,${cl(bk?H*.7:(.5-v.y*.5)*H,H*.15,H*.74).toFixed(1)}px)`;const k=h.hook>0,t=k?'Δεμένη με γάντζους':h.push?'Σπρώξε':'Κράτα E, ρίξε τη σκάλα';if(e.t!==t){e.t=t;e.firstChild.textContent=t;e.classList.toggle('no',k);}e.lastChild.firstChild.style.transform=`scaleX(${k?1-h.hook/HOOK:h.push?h.pp:0})`;}}
    this.mk.forEach((e,n)=>{const q=L[n];if(!q){if(e.on){e.on=false;e.style.opacity=0;}return;}const [t,u,at]=q,f=u.f,p=f.w.head?f.w.w(f.w.head):[f.x,f.y+1.7,f.z];v.set(p[0],p[1]+.36,p[2]).project(this.cam);let x=(v.x*.5+.5)*w,y=(.5-v.y*.5)*H;const back=v.z>1;if(back){x=v.x>0?0:w;y=H*.6;}x=cl(x,46,w-46);y=cl(y,H*.12,H*.8);
      e.on=true;e.style.opacity=1;e.style.transform=`translate(${x.toFixed(1)}px,${y.toFixed(1)}px)`;const c='mk '+(at?(u.kind=='crush'?'red':t<PARRY?'now':'inc'):u.stun>.15?'open':'grd');if(e.className!=c)e.className=c;
      if(at)e.firstChild.style.transform=`scale(${(1+Math.min(1.1,t)*2.1).toFixed(3)})`;else if(u.gd&&!u.stun){const s='▮'.repeat(Math.max(1,Math.ceil(u.gp)));if(e.lastChild.textContent!=s)e.lastChild.textContent=s;}});
  },
};
