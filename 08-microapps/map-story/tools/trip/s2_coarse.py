"""Whole world at 125 px per degree (from the /16 overview, area-averaged) for zoom 0-6. Resumable, stops after argv[1] seconds."""
import os,sys,time,re,urllib.request
sys.path.insert(0,os.path.dirname(__file__)); from s2_fetch import *
import cv2
OUT='data/s2w'; os.makedirs(OUT,exist_ok=True)
def keys():
    p='data/s2keys.txt'
    if os.path.exists(p): return open(p,encoding='utf-8').read().split()
    r=[]
    dirs=re.findall(r'<Prefix>(rgbnir/2021/[NS]\d\d/)<',urllib.request.urlopen(B+'?list-type=2&delimiter=/&prefix=rgbnir/2021/',timeout=60).read().decode())
    def l(d): return re.findall(r'v200_([NS]\d\d[EW]\d{3})_',urllib.request.urlopen(B+'?list-type=2&prefix='+d,timeout=60).read().decode())
    with ThreadPoolExecutor(16) as ex:
        for k in ex.map(l,dirs): r+=k
    r=sorted(set(r)); open(p,'w',encoding='utf-8').write(' '.join(r)); return r
def one(k):
    p=f'{OUT}/{k}.npy'
    if os.path.exists(p) or time.time()>END: return 0
    for t in range(4):
        try:
            with rasterio.open(f"/vsicurl/{B}rgbnir/2021/{k[:3]}/ESA_WorldCover_10m_2021_v200_{k}_S2RGBNIR.tif",overview_level=3) as d: a=np.moveaxis(d.read(),0,-1).astype(np.float32)
            break
        except Exception:
            if t==3: return 0
            time.sleep(2)
    v=(a.sum(-1)>0).astype(np.float32); h=cv2.resize(v,(125,125),interpolation=cv2.INTER_AREA); m=cv2.resize(a,(125,125),interpolation=cv2.INTER_AREA)
    m=np.where(h[...,None]>.5,m/np.maximum(h,.01)[...,None],0); np.save(p,np.moveaxis(m,-1,0).astype(np.uint16)); return 1
if __name__=='__main__':
    END=time.time()+float(sys.argv[1]); K=keys(); 
    with ThreadPoolExecutor(24) as ex: n=sum(ex.map(one,K))
    print(len(K),n,len(os.listdir(OUT)),flush=True)
