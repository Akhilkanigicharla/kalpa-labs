"""cut.py <up|wide> <out.mp4> : joins the recorded screens, the voice, the word captions and the music. All facts come from timed.json and the recordings."""
import json, os, subprocess as sp, sys
import numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFont, ImageFilter
shape,out=sys.argv[1:3]; up=shape=='up'; W,H=(1080,1920) if up else (1920,1080); FPS=30; SR=48000
S=json.load(open('timed.json')); F='/home/claude/kalpa-labs/00-hq/site/map-story/fonts/'; import glob
def font(w,s):
    p=sorted(glob.glob(f'/home/claude/demo/f/IBMPlexSans-{w}.ttf'))[0]; return ImageFont.truetype(p,s)
BG,FG,GREEN,MUTE=(250,250,248),(14,19,16),(22,101,58),(92,100,95)
CARD=(40,372,1000,1289) if up else (160,96,1600,900)            # x, y, w, h of the recorded screen
CAPY=236 if up else 1026; TY=120 if up else 48
LEAD,TAIL=.12,.4
def dur(s):
    cap=0 if s['id'] in('result','end') else json.load(open(f"cap-{shape}/{s['id']}.json"))['end']
    return round(max(s['seconds']+LEAD+TAIL,cap+.35)*FPS)/FPS
T=0
for s in S: s['at']=T; s['dur']=dur(s); T+=s['dur']
END=1.6; TOTAL=T+END; print('length',round(TOTAL,1))
# captions: up to 4 words at a time, broken at sentence ends
def chunks(ws,room,f):
    o=[[]]
    for w in ws:
        cur=o[-1]
        if cur and (len(cur)>=(4 if up else 7) or f.getlength(' '.join(x[0] for x in cur+[w]))>room or cur[-1][0][-1] in '.?!'): o.append([]); cur=o[-1]
        cur.append(w)
    for i in range(1,len(o)):                      # no word left alone on screen
        if len(o[i])==1 and len(o[i-1])>2 and o[i-1][-1][0][-1] not in '.?!': o[i].insert(0,o[i-1].pop())
    return o
fc=font('Bold',62 if up else 44); ft=font('SemiBold',44 if up else 32); fs=font('SemiBold',30 if up else 26)
def caption(im,s,t,y,light):
    d=ImageDraw.Draw(im); t-=LEAD; ch=s['ch']; k=max([i for i,c in enumerate(ch) if c[0][1]<=t+.05] or [0]); c=ch[k]; tx=' '.join(w[0] for w in c); x=W/2-fc.getlength(tx)/2
    for w in c:
        on=w[1]<=t<w[2]+.06; col=((255,214,92) if on else (255,255,255)) if light else (GREEN if on else FG)
        if light: d.text((x,y),w[0],font=fc,fill=col,anchor='lm',stroke_width=5,stroke_fill=(10,20,30))
        else: d.text((x,y),w[0],font=fc,fill=col,anchor='lm')
        x+=fc.getlength(w[0]+' ')
for s in S: s['ch']=chunks(s['words'],W-(120 if up else 700),fc)
def clip(path,a,n):
    p=sp.Popen(['ffmpeg','-v','error','-ss',str(a),'-i',path,'-vf',f'scale={W}:{H}:flags=lanczos,fps={FPS}','-frames:v',str(n),'-f','rawvideo','-pix_fmt','rgb24','-'],stdout=sp.PIPE)
    while True:
        b=p.stdout.read(W*H*3)
        if len(b)<W*H*3: break
        yield Image.frombytes('RGB',(W,H),b)
x,y,w,h=CARD; R=36
mask=Image.new('L',(w*2,h*2),0); ImageDraw.Draw(mask).rounded_rectangle((0,0,w*2-1,h*2-1),R*2,fill=255); mask=mask.resize((w,h),Image.LANCZOS)
base=Image.new('RGB',(W,H),BG); sh=Image.new('L',(W,H),0); ImageDraw.Draw(sh).rounded_rectangle((x,y+14,x+w,y+h+14),R,fill=60); base.paste((20,40,30),(0,0),sh.filter(ImageFilter.GaussianBlur(24)))
ImageDraw.Draw(base).rounded_rectangle((x-2,y-2,x+w+1,y+h+1),R+2,fill=(225,228,223))
def ease(v): v=min(1,max(0,v)); return v*v*(3-2*v)
def screen(s,t,rec,cache):
    im=base.copy(); F_=rec['F']; k=max([i for i,(a,_) in enumerate(F_) if a<=t] or [0])
    if cache.get('k')!=k: cache['k']=k; cache['im']=Image.open(F_[k][1]).convert('RGB').resize((w,h),Image.LANCZOS)
    ui=cache['im']; vw=412 if up else 1280; q=w/vw
    taps=[(a,p,r) for a,p,r in rec['taps']]
    ui=ui.copy(); d=ImageDraw.Draw(ui,'RGBA')
    if up:
        for a,px,py in taps:
            u=(t-a+.12)/.5
            if 0<=u<=1: r=int((14+26*u)*q); d.ellipse((px*q-r,py*q-r,px*q+r,py*q+r),fill=(22,101,58,int(110*(1-u))),outline=(22,101,58,int(220*(1-u))),width=4)
    elif taps:
        i=max([j for j,z in enumerate(taps) if z[0]<=t] or [-1]); a=taps[i] if i>=0 else (0,vw*.6,520); b=taps[i+1] if i+1<len(taps) else a
        u=ease((t-(b[0]-.45))/.42) if b is not a else 1; cx,cy=(a[1]+(b[1]-a[1])*u)*q,(a[2]+(b[2]-a[2])*u)*q
        for z in taps:
            v=(t-z[0]+.02)/.4
            if 0<=v<=1: r=int((8+22*v)*q); d.ellipse((z[1]*q-r,z[2]*q-r,z[1]*q+r,z[2]*q+r),outline=(22,101,58,int(230*(1-v))),width=4)
        P=[(0,0),(0,17),(4,13.4),(6.6,19.4),(9.2,18.2),(6.7,12.4),(12,12)]; d.polygon([(cx+g*1.5,cy+e*1.5) for g,e in P],fill=(255,255,255,255),outline=(10,14,12,255),width=2)
    im.paste(ui,(x,y),mask); d=ImageDraw.Draw(im); a=ease(t/.25); d.text((W/2,TY+(1-a)*10),s['title'],font=ft,fill=tuple(int(BG[i]+(GREEN[i]-BG[i])*a) for i in range(3)),anchor='mm')
    if s['id'] in('pay','back','restore'): d.text((W/2,y+h+(42 if up else 0)) if up else (W-170,TY),'Test payment, with a stand-in for PayPal’s button',font=fs,fill=MUTE,anchor='mm' if up else 'rm')
    caption(im,s,t,CAPY,False); return im
E_LINES=[('Map Story',font('Bold',110 if up else 96),FG),('Trip video maker',font('SemiBold',50 if up else 42),GREEN),('Free: 720p with a small mark',font('SemiBold',40 if up else 34),MUTE),('Pro: $19 once or $5 for 30 days',font('SemiBold',40 if up else 34),MUTE),('India: ₹999 once or ₹249 for 30 days',font('SemiBold',40 if up else 34),MUTE),('kalpalabs.dpdns.org/map-story',font('Bold',46 if up else 42),GREEN)]
def endcard(s,t):
    im=Image.new('RGB',(W,H),BG); d=ImageDraw.Draw(im); yy=H*.30
    for i,(tx,f,c) in enumerate(E_LINES):
        a=ease((t-i*.12)/.35); d.text((W/2,yy+(1-a)*18),tx,font=f,fill=tuple(int(BG[j]+(c[j]-BG[j])*a) for j in range(3)),anchor='mm'); yy+=[110,110,70,60,110,0][i]*(1.25 if up else 1)
    if t<s['seconds']+LEAD+.3: caption(im,s,t,H*.86 if not up else H*.76,False)
    return im
# sound: the voice, the trip film's own sound under the first scene, then a quiet bed that steps back while someone speaks
voice=np.zeros(int(TOTAL*SR)+SR,np.float32)
for s in S:
    a,sr=sf.read(f"v_{s['id']}.wav",dtype='float32'); a=a*(0 if os.environ.get('NOVOICE') else 1); a=np.interp(np.arange(int(len(a)*SR/sr))*sr/SR,np.arange(len(a)),a); i=int((s['at']+LEAD)*SR); voice[i:i+len(a)]+=a
def load(p,a=0,d=None):
    r=sp.run(['ffmpeg','-v','error','-ss',str(a),'-i',p]+(['-t',str(d)] if d else [])+['-ac','2','-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout; return np.frombuffer(r,np.float32).reshape(-1,2).copy()
n=len(voice); bed=load('bed.mp3'); bed=np.concatenate([bed]*(n//len(bed)+1))[:n]; rms=lambda z:float(np.sqrt((z**2).mean())+1e-9)
v=voice/rms(voice[np.abs(voice)>.02])*.115 if np.abs(voice).max()>.02 else voice; k=int(.03*SR); env=np.convolve(np.abs(v)[::480],np.ones(40)/40,'same'); env=np.interp(np.arange(n),np.arange(len(env))*480,env); duck=1-.62*np.clip(env/.05,0,1)
m=bed/rms(bed)*.052*duck[:,None]; f=np.minimum(1,np.minimum(np.arange(n)/(.4*SR),np.maximum(0,(TOTAL*SR-np.arange(n))/(1.4*SR)))); mix=(m*f[:,None]+v[:,None])[:int(TOTAL*SR)]
sf.write(f'mix-{shape}.wav',mix/max(1,np.abs(mix).max()/.89),SR)
enc=sp.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i',f'mix-{shape}.wav','-af','loudnorm=I=-14:TP=-1.5:LRA=9','-c:v','libx264','-preset','medium','-crf','19','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-ar','48000','-movflags','+faststart','-shortest',out],stdin=sp.PIPE)
film='trip-9x16b.mp4' if up else 'trip-16x9.mp4'
for s in S:
    N=round((s['dur']+(END if s['id']=='end' else 0))*FPS)
    if s['id']=='result':
        for i,im in enumerate(clip(film,8.2 if up else 8.2,N)): caption(im,s,i/FPS,H*.62 if up else H*.88,True); enc.stdin.write(im.tobytes())
        continue
    rec=None if s['id']=='end' else json.load(open(f"cap-{shape}/{s['id']}.json")); cache={}
    for i in range(N): enc.stdin.write((endcard(s,i/FPS) if rec is None else screen(s,i/FPS,rec,cache)).tobytes())
    print(s['id'],round(s['at'],1),flush=True)
enc.stdin.close(); enc.wait()
