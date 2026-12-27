"""Φωνή του λόγου (Chatterbox, τοπικά) και έλεγχος με whisper. ~/Movies/bio-reels/.venv/bin/python tools/speech.py [ονόματα]
Ο λόγος είναι ελεύθερη απόδοση στα νέα ελληνικά του λόγου που αποδίδεται στον Κωνσταντίνο ΙΑ΄ (28 Μαΐου 1453)."""
import os,sys,json,difflib,subprocess
os.environ["HF_HUB_OFFLINE"]="1"; os.environ["TQDM_DISABLE"]="1"
H=os.path.expanduser('~/Movies/bio-reels'); O=os.path.dirname(os.path.abspath(__file__))+'/../source_assets/speech/'; sys.path.insert(0,H); os.chdir(H)
import numpy as np,soundfile as sf,librosa,make_reels as m
from faster_whisper import WhisperModel
if not getattr(m,'CFG',None): m.CFG=json.load(open('config.json'))
L={'l1':'Άρχοντες, δήμαρχοι, στρατηγοί, και γενναίοι στρατιώτες.','l2':'Η ώρα έφτασε. Ο εχθρός θα μας χτυπήσει από στεριά και θάλασσα, με όλη του τη δύναμη.','l3':'Σας παραδίδω την ένδοξη πατρίδα μας. Τη βασίλισσα των πόλεων.','l4':'Για τέσσερα πράγματα αξίζει να πεθάνουμε. Για την πίστη. Για την πατρίδα. Για τον βασιλέα. Και για τους δικούς μας ανθρώπους.','l5':'Εκείνοι είναι αμέτρητοι, κι εμείς λίγοι. Μη φοβηθείτε. Το τείχος που έπεσε, το ξαναχτίσαμε.','l6':'Η ελπίδα μας είναι στον Θεό, και στα χέρια μας.','l7':'Κρατήστε τις θέσεις σας. Και η μνήμη σας θα μείνει για πάντα.','c1':'Ζήτω η Ρωμανία!','c2':'Ζήτω η Ρωμανία!','c3':'Ζήτω η Ρωμανία!'}
only=sys.argv[1:] or list(L); W=WhisperModel('small',device='cpu',compute_type='int8'); m._load_tts(m._pick_device()); M=m._TTS['model']; sr=M.sr
ph=lambda s:m.phonetic(''.join(m.norm_word(w) for w in s.split()))
for n in only:
    best=None
    for k in range(4 if n[0]=='l' else 3):
        y=m._trim(m._generate(L[n],dict(language_id='el',exaggeration=.75 if n[0]=='l' else 1.0,cfg_weight=.35 if n[0]=='l' else .3)),sr); y16=librosa.resample(np.pad(y,(sr//4,sr//3)).astype('float32'),orig_sr=sr,target_sr=16000); ws=[w for s in W.transcribe(y16,language='el',beam_size=5,word_timestamps=True)[0] for w in (s.words or [])]
        if not ws: continue
        t=' '.join(w.word.strip() for w in ws); q=difflib.SequenceMatcher(None,ph(t),ph(L[n])).ratio(); y=y[:int((ws[-1].end-.25+.3)*sr)]; q-=.2*(len(y)/sr>.115*len(L[n])+1.6)
        if best is None or q>best[0]: best=(q,y,t)
        if q>.95 and k>=1: break
    sf.write(O+n+'-raw.wav',best[1],sr); print(n,round(best[0],2),round(len(best[1])/sr,2),best[2],flush=True)
print('DONE',flush=True)
