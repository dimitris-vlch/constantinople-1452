// Σιγανή μουσική υπόκρουση: κάθε σκηνή έχει τη δική της λίστα, και κάθε φάση της μάχης μπορεί να ζητήσει κομμάτι. Φορτώνει πριν από το παιχνίδι, ώστε να παίζει όσο περιμένεις.
const SETS={ride:['m1','m7','m8','m9'],wall:['m2','m5','m4','m6'],duel:['m4','m5','m6']},GAP=2500,GAIN=.62; // GAIN: η γενική ένταση της μουσικής
const M={level:1,on:+(localStorage.getItem('cp1452s')??0)===0,src:null,c:null,held:false,list:SETS.ride,i:0,ask:null,cur:'',busy:false,job:0,B:{},
  init(){try{const c=this.c=new AudioContext();this.g=c.createGain();this.g.gain.value=0;this.g.connect(c.destination);this.to(this.level,2.5);
    const wake=()=>{if(!this.held&&!document.hidden&&c.state!='running')c.resume();};for(const k of['pointerdown','keydown'])addEventListener(k,wake,true);wake();
    document.addEventListener('visibilitychange',()=>document.hidden?c.suspend():wake());}catch(e){console.warn('μουσική',e);}},
  get(n){return this.B[n]??=fetch(`snd/${n}.m4a`).then(r=>r.arrayBuffer()).then(b=>this.c.decodeAudioData(b)).catch(e=>{delete this.B[n];throw e;});},
  async play(){this.busy=true;const j=++this.job,n=this.ask||this.list[this.i%this.list.length];this.ask=null;const at=this.list.indexOf(n);if(at>=0)this.i=at+1; // από εδώ συνεχίζει η λίστα
    this.cur=n;let b;try{b=await this.get(n);}catch(e){console.warn('μουσική',n,e);if(j===this.job)this.busy=false;return;}if(j!==this.job)return;this.busy=false;
    const s=this.src=this.c.createBufferSource(),g=s.g=this.c.createGain();s.buffer=b;s.connect(g);g.connect(this.g);s.start();
    const nx=this.list[this.i%this.list.length];for(const k in this.B)if(k!==n&&k!==nx)delete this.B[k]; // στη μνήμη μόνο το τωρινό και το επόμενο
    this.get(nx).catch(()=>{});s.onended=()=>{if(this.src!==s)return;this.src=null;this.wait(GAP);};},
  wait(ms){this.busy=true;clearTimeout(this.nx);this.nx=setTimeout(()=>{this.busy=false;if(this.want()&&!this.src)this.play();},ms);},
  want(){return this.on&&this.level>0;},
  halt(s=1.2){clearTimeout(this.nx);this.busy=false;this.job++;const q=this.src;this.src=null;this.cur='';if(!q)return;const t=this.c.currentTime;q.g.gain.setTargetAtTime(0,t,s/3);try{q.stop(t+s*1.6);}catch{}},
  // στάθμη 0..1, σε τόσα δευτερόλεπτα· στο 0 σταματά, και την επόμενη φορά πιάνει το επόμενο κομμάτι
  to(v,s=2){this.level=v;if(!this.c)return;const t=this.c.currentTime,k=this.on?v:0;clearTimeout(this.tm);if(k>0&&!this.src&&!this.busy)this.play();
    this.g.gain.cancelScheduledValues(t);this.g.gain.setTargetAtTime(k*GAIN,t,Math.max(.02,s/3));if(!k&&this.src)this.tm=setTimeout(()=>this.halt(.1),s*1000+1500);},
  // πέρνα σε συγκεκριμένο κομμάτι με σβήσιμο, και αν δοθεί, σε άλλη λίστα
  cue(n,set){if(set){this.list=SETS[set];this.i=0;}if(!this.c||this.cur===n)return;this.halt(2.4);this.cur=this.ask=n;if(this.on)this.wait(900);},
  mode(on){if(on===this.on)return;this.on=on;this.to(this.level,.6);},
  hold(v){this.held=v;v?this.c?.suspend():this.c?.resume();}};
M.init();export default M;
