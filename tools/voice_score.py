"""Rank candidate transcriptions of short unclear clips by Whisper's token probabilities.  voice_score.py  (guesses in work/source/voice/candidates.json)"""
import sys,os,glob,json,ctypes,subprocess,site
for p in site.getsitepackages()+[site.getusersitepackages()]:
    for d in glob.glob(p+'/nvidia/*/bin/*.dll'):
        try: ctypes.CDLL(d)
        except OSError: pass
import numpy as np
from faster_whisper import WhisperModel
from faster_whisper.tokenizer import Tokenizer
from faster_whisper.audio import pad_or_trim
m=WhisperModel('large-v3',device='cuda',compute_type='float16')
tk=Tokenizer(m.hf_tokenizer,True,task='transcribe',language='ja')
def load(f):
    b=subprocess.run(['ffmpeg','-v','quiet','-i',f,'-ac','1','-ar','16000','-f','f32le','-'],capture_output=True).stdout
    a=np.frombuffer(b,'f4'); return np.concatenate([np.zeros(4000,'f4'),a/np.abs(a).max()*.9,np.zeros(8000,'f4')])
C=json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'work/source/voice/candidates.json'),encoding='utf-8'))    # {clip: [Japanese guesses]}, kept out of git
for n,cs in C.items():
    a=load('work/source/files/%s.AIF'%n); f=m.feature_extractor(a); nf=f.shape[-1]; enc=m.encode(pad_or_trim(f))
    r=[]
    for c in cs:
        t=tk.encode(c); x=m.model.align(enc,tk.sot_sequence,[t],min(nf,3000))[0]
        r.append((float(np.mean(np.log(np.maximum(x.text_token_probs,1e-9)))),c))
    print(n,[(c,round(s,2)) for s,c in sorted(r,reverse=True)[:5]])
