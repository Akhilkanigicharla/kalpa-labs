"""Reads script.json, speaks each line (Kokoro, Apache-2.0) and times every word (PocketSphinx, BSD). Captions use the script's own words."""
import json, re, sys, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
from pocketsphinx import Decoder
V=sys.argv[1] if len(sys.argv)>1 else 'af_heart'; D='/home/claude/voice/'
k=Kokoro(D+'kokoro-v1.0.onnx',D+'voices-v1.0.bin'); S=json.load(open('script.json')); out=[]
for s in S:
    a,sr=k.create(s['say'],voice=V,speed=1.0,lang='en-us'); a=np.asarray(a,np.float32); sf.write(f"v_{s['id']}.wav",a,sr)
    toks=s['say'].split(); w=[re.sub(r"[^a-z']","",x.lower()) for x in toks]
    p=(np.clip(np.interp(np.arange(0,len(a)*16000/sr)*sr/16000,np.arange(len(a)),a),-1,1)*32000).astype(np.int16).tobytes()
    d=Decoder(samprate=16000,lm=None)
    for x in w:
        if d.lookup_word(x) is None: d.add_word(x,{'kalpa':'K AA L P AH','mp':'EH M P IY F AO R','k':'K EY','d':'D IY','g':'JH IY','s':'EH S','p':'P IY','u':'Y UW','i':'AY','pro':'P R OW','paypal':'P EY P AE L'}[x],True)
    d.set_align_text(' '.join(w)); d.start_utt(); d.process_raw(p,full_utt=True); d.end_utt()
    q=[(x.start_frame/100,x.end_frame/100) for x in d.seg() if x.word[0] not in '<[']; assert len(q)==len(toks),(s['id'],len(q),len(toks))
    ws=[[t,*x] for t,x in zip(toks,q)]
    for a_,b_ in (('seven twenty P','720p'),('ten eighty P','1080p'),('four K','4K'),('I D','ID'),('U P I','UPI'),('G P S','GPS'),('five dollars','$5'),('thirty','30'),('nineteen dollars','$19')):
        n=a_.lower().split(); i=0
        while i<=len(ws)-len(n):
            if [x[0].lower().strip('.,') for x in ws[i:i+len(n)]]==n and (a_!='I D' or ws[i+1][0].startswith('D')):
                last=ws[i+len(n)-1][0]; ws[i:i+len(n)]=[[b_+last[len(last.rstrip('.,')):],ws[i][1],ws[i+len(n)-1][2]]]
            i+=1
    out.append({**s,'seconds':len(a)/sr,'words':ws}); print(s['id'],round(len(a)/sr,2))
json.dump(out,open('timed.json','w'),indent=1); print('total',round(sum(x['seconds'] for x in out),1))
