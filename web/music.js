// Μουσική του μενού και της εισαγωγής. Φορτώνει πριν από το παιχνίδι, ώστε να παίζει όσο περιμένεις.
const M={level:1,on:+(localStorage.getItem('cp1452s')??0)===0,buf:null,src:null,c:null,held:false,
  init(){try{const c=this.c=new AudioContext();this.g=c.createGain();this.g.gain.value=0;this.g.connect(c.destination);
    fetch('snd/theme.m4a').then(r=>r.arrayBuffer()).then(b=>c.decodeAudioData(b)).then(b=>{this.buf=b;this.to(this.level,2.5);}).catch(e=>console.warn('μουσική',e));
    const wake=()=>{if(!this.held&&!document.hidden&&c.state!='running')c.resume();};for(const k of['pointerdown','keydown'])addEventListener(k,wake,true);wake();
    document.addEventListener('visibilitychange',()=>document.hidden?c.suspend():wake());}catch(e){console.warn('μουσική',e);}},
  // στάθμη 0..1, σε τόσα δευτερόλεπτα· στο 0 σταματά, και την επόμενη φορά αρχίζει από την αρχή
  to(v,s=2){this.level=v;if(!this.buf)return;const t=this.c.currentTime,k=this.on?v:0;clearTimeout(this.tm);
    if(k>0&&!this.src){const n=this.src=this.c.createBufferSource();n.buffer=this.buf;n.loop=true;n.connect(this.g);n.start();}
    this.g.gain.cancelScheduledValues(t);this.g.gain.setTargetAtTime(k*1.15,t,Math.max(.02,s/3));
    if(!k&&this.src)this.tm=setTimeout(()=>{this.src?.stop();this.src=null;},s*1000+1500);},
  mode(on){if(on===this.on)return;this.on=on;this.to(this.level,.6);},
  hold(v){this.held=v;v?this.c?.suspend():this.c?.resume();}};
M.init();export default M;
