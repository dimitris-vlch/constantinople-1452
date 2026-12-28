// Σιγανή μουσική υπόκρουση: έξι αποσπάσματα που διαδέχονται το ένα το άλλο. Φορτώνει πριν από το παιχνίδι, ώστε να παίζει όσο περιμένεις.
const LIST=['m1','m2','m3','m6','m4','m5'],GAP=1400;
const M={level:1,on:+(localStorage.getItem('cp1452s')??0)===0,src:null,c:null,held:false,i:0,job:0,B:{},
  init(){try{const c=this.c=new AudioContext();this.g=c.createGain();this.g.gain.value=0;this.g.connect(c.destination);this.to(this.level,2.5);
    const wake=()=>{if(!this.held&&!document.hidden&&c.state!='running')c.resume();};for(const k of['pointerdown','keydown'])addEventListener(k,wake,true);wake();
    document.addEventListener('visibilitychange',()=>document.hidden?c.suspend():wake());}catch(e){console.warn('μουσική',e);}},
  get(n){return this.B[n]??=fetch(`snd/${n}.m4a`).then(r=>r.arrayBuffer()).then(b=>this.c.decodeAudioData(b)).catch(e=>{delete this.B[n];throw e;});},
  async play(){const j=++this.job,n=LIST[this.i%LIST.length];let b;try{b=await this.get(n);}catch(e){console.warn('μουσική',n,e);return;}if(j!==this.job)return;
    const s=this.src=this.c.createBufferSource(),g=s.g=this.c.createGain();s.buffer=b;s.connect(g);g.connect(this.g);s.start();
    const nx=LIST[(this.i+1)%LIST.length];for(const k in this.B)if(k!==n&&k!==nx)delete this.B[k]; // στη μνήμη μόνο το τωρινό και το επόμενο
    this.get(nx).catch(()=>{});s.onended=()=>{if(this.src!==s)return;this.src=null;this.i++;this.nx=setTimeout(()=>this.want()&&!this.src&&this.play(),GAP);};},
  want(){return this.on&&this.level>0;},
  halt(s=1.2){clearTimeout(this.nx);this.job++;const q=this.src;this.src=null;if(!q)return;const t=this.c.currentTime;q.g.gain.setTargetAtTime(0,t,s/3);try{q.stop(t+s*1.6);}catch{}},
  // στάθμη 0..1, σε τόσα δευτερόλεπτα· στο 0 σταματά, και την επόμενη φορά πιάνει το επόμενο κομμάτι
  to(v,s=2){this.level=v;if(!this.c)return;const t=this.c.currentTime,k=this.on?v:0;clearTimeout(this.tm);if(k>0&&!this.src){clearTimeout(this.nx);this.play();}
    this.g.gain.cancelScheduledValues(t);this.g.gain.setTargetAtTime(k*1.15,t,Math.max(.02,s/3));if(!k&&this.src)this.tm=setTimeout(()=>{this.halt(.1);this.i++;},s*1000+1500);},
  // πέρνα σε συγκεκριμένο κομμάτι με σβήσιμο
  cue(n){const i=LIST.indexOf(n);if(i<0||!this.c||this.src&&this.i%LIST.length===i)return;this.halt(2.4);this.i=i;if(this.want())this.nx=setTimeout(()=>this.play(),900);},
  mode(on){if(on===this.on)return;this.on=on;this.to(this.level,.6);},
  hold(v){this.held=v;v?this.c?.suspend():this.c?.resume();}};
M.init();export default M;
