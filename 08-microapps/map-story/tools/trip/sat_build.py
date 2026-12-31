"""S2 cells + sea depth -> 512 px web-mercator tiles (webp). sat_build.py w s e n zmax out"""
import os,sys,math,io,time,urllib.request,functools
import numpy as np, cv2
from PIL import Image
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,os.path.dirname(__file__)); from s2_fetch import name
SRC=os.environ.get('S2','data/s2_8'); N=int(os.environ.get('S2N','1500')); Q=82
EL='https://s3.amazonaws.com/elevation-tiles-prod/terrarium'
def ll(z,x,y):
    n=2**z; return x/n*360-180, math.degrees(math.atan(math.sinh(math.pi*(1-2*y/n))))
def elev(z,x,y):
    p=f'data/el/{z}_{x}_{y}.png'
    if not os.path.exists(p):
        os.makedirs('data/el',exist_ok=True)
        for t in range(5):
            try: b=urllib.request.urlopen(f'{EL}/{z}/{x}/{y}.png',timeout=40).read(); break
            except Exception:
                if t==4: raise
                time.sleep(1+t)
        with open(f'{p}.{os.getpid()}','wb') as f: f.write(b)
        os.replace(f'{p}.{os.getpid()}',p)   # four processes may want the same file at once
    a=np.asarray(Image.open(p).convert('RGB')).astype(np.float32); return a[...,0]*256+a[...,1]+a[...,2]/256-32768
def elev_for(z,x,y):
    # sea depth is coarse data, so take it 2 levels up and smooth it
    ez=max(0,min(z-1,7)); s=2**(z-ez); tx,ty=x//s,y//s; m=2**ez
    a=np.block([[elev(ez,(tx+i)%m,min(max(ty+j,0),m-1)) for i in(-1,0,1)] for j in(-1,0,1)])
    u=256/s; A=np.arange(-P,512+P); X=(A+.5)/512*u+256+(x%s)*u-.5; Y=(A+.5)/512*u+256+(y%s)*u-.5
    return cv2.remap(a,*np.meshgrid(X.astype(np.float32),Y.astype(np.float32)),cv2.INTER_LINEAR)
@functools.lru_cache(40)
def cell(x,y):
    p=f'{SRC}/{name(x,y)}.npy'
    return np.load(p,mmap_mode='r') if os.path.exists(p) else None
P=48
def surf(z,x,y):
    n=2**z; u=(np.arange(-P,512+P)+.5)/512; lon=(x+u)/n*360-180
    lat=np.degrees(np.arctan(np.sinh(np.pi*(1-2*(y+u)/n))))
    out=np.zeros((512+2*P,512+2*P,4),np.float32)
    for cy in range(math.floor(lat[-1]),math.floor(lat[0])+1):
        for cx in range(math.floor(lon[0]),math.floor(lon[-1])+1):
            a=cell(cx,cy)
            if a is None: continue
            iy=np.nonzero(np.floor(lat)==cy)[0]; ix=np.nonzero(np.floor(lon)==cx)[0]
            if not len(iy) or not len(ix): continue
            fx=((lon[ix]-cx)*N-.5).astype(np.float32); fy=((cy+1-lat[iy])*N-.5).astype(np.float32)
            y0,y1=max(0,int(fy[0])-2),min(N,int(fy[-1])+3); x0,x1=max(0,int(fx[0])-2),min(N,int(fx[-1])+3)
            sub=np.moveaxis(np.asarray(a[:,y0:y1,x0:x1]),0,-1).astype(np.float32).copy(order='C')
            r=len(sub) and cv2.remap(sub,*np.meshgrid(fx-x0,fy-y0),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
            out[iy[0]:iy[-1]+1,ix[0]:ix[-1]+1]=r
    return out
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
D=np.array([-8000,-5000,-3000,-1500,-400,-120,-40,-12,0],np.float32)
C=np.array([[3,8,24],[5,14,38],[7,22,52],[9,32,66],[12,48,84],[16,70,100],[24,96,116],[40,124,132],[64,146,146]],np.float32)
def tone(s):
    c=np.clip(s[...,:3]/10000,0,1)
    c=np.clip((c-.018)/.30,0,1)**(1/1.75)            # lift the land out of the dark
    c=c*c*(3-2*c)*.45+c*.55                             # gentle S-curve
    l=(c@np.array([.3,.59,.11],np.float32))[...,None]; c=l+(c-l)*1.38
    c*=np.array([1.0,.985,.95],np.float32)
    return np.clip(c*.93,0,1)*255
SNOW=np.array([232,236,238],np.float32)
def ocean(e): return np.stack([np.interp(e,D,C[:,i]) for i in range(3)],-1).astype(np.float32)
def tile(z,x,y):
    s=surf(z,x,y); e=elev_for(z,x,y); has=s[...,:3].sum(-1)>0; land=tone(s)
    ice=~has&(e>60)                                     # bright glaciers and ice caps have no reading: fill from the snow around them, not with sea
    if ice.any():
        ice=(cv2.dilate(ice.astype(np.uint8),np.ones((5,5),np.uint8))>0)&(e>60); has=has&~ice   # the edge pixels are mixed with zero and come out black
        k=cv2.GaussianBlur(has.astype(np.float32),(0,0),9)[...,None]; near=cv2.GaussianBlur(land*has[...,None],(0,0),9)/np.maximum(k,1e-4); near=near+(SNOW-near)*.75
        land=np.where(ice[...,None],SNOW+(near-SNOW)*np.clip(k*2,0,1),land); has=has|ice
    o=ocean(cv2.GaussianBlur(e,(0,0),6))
    nd=(s[...,1]-s[...,3])/(s[...,1]+s[...,3]+1); w=ss(.0,.25,nd)*ss(14,2,e)     # open water near sea level
    vi=(s[...,3]-s[...,0])/(s[...,3]+s[...,0]+1); junk=ss(-1.5,-5,e)*ss(.34,.18,vi)*ss(3200,2200,s[...,0]); w=np.maximum(w,junk)  # leftover cloud over deep sea
    # the pictures stop a few km offshore: fade them out before that edge so no box shows in the sea
    f=ss(3,P-4,cv2.distanceTransform(has.astype(np.uint8),cv2.DIST_L2,5))
    w=cv2.GaussianBlur(np.where(has,np.maximum(w,(1-f)*(e<2)),1),(0,0),1.1)[...,None]
    glow=np.clip(land-np.array([34,78,92],np.float32),0,None)*.55*f[...,None]*ss(-55,-8,cv2.GaussianBlur(e,(0,0),6))[...,None]      # reefs and sand bars show through
    c=np.where(has[...,None],land,o)*(1-w)+(o+glow)*w
    return np.clip(c[P:-P,P:-P],0,255).astype(np.uint8)
def save(a,p): os.makedirs(os.path.dirname(p),exist_ok=True); Image.fromarray(a).save(p,'WEBP',quality=Q,method=4)
def job(a):
    z,x,y,out=a; p=f'{out}/{z}/{x}/{y}.webp'
    if not os.path.exists(p): save(tile(z,x,y),p)
def rng(w,s,e,n,z):
    m=2**z; f=lambda la:(1-math.asinh(math.tan(math.radians(la)))/math.pi)/2*m
    return [(x,y) for x in range(int((w+180)/360*m),int(math.ceil((e+180)/360*m))) for y in range(int(f(n)),int(math.ceil(f(s))))]
if __name__=='__main__':
    w,s,e,n=map(float,sys.argv[1:5]); zm=int(sys.argv[5]); out=sys.argv[6]; t=time.time()
    J=[(zm,x,y,out) for x,y in rng(w,s,e,n,zm)]
    with ProcessPoolExecutor(4) as ex: list(ex.map(job,J,chunksize=8))
    print(zm,len(J),time.time()-t)
