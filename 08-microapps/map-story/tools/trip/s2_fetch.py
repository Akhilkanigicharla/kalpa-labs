"""WorldCover S2 composite cells -> data/s2/<cell>.npy at a coarser grid (factor 8 = 80 m). s2_fetch.py w s e n [factor]"""
import os,sys,re,urllib.request,time
os.environ.update(AWS_NO_SIGN_REQUEST='YES',GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',VSI_CACHE='TRUE',GDAL_HTTP_MAX_RETRY='5',GDAL_HTTP_RETRY_DELAY='2',GDAL_INGESTED_BYTES_AT_OPEN='65536')
import numpy as np, rasterio
from concurrent.futures import ThreadPoolExecutor
B='https://esa-worldcover-s2.s3.eu-central-1.amazonaws.com/'
def name(x,y): return f"{'N' if y>=0 else 'S'}{abs(y):02d}{'E' if x>=0 else 'W'}{abs(x):03d}"
def url(x,y): n=name(x,y); return f"{B}rgbnir/2021/{n[:3]}/ESA_WorldCover_10m_2021_v200_{n}_S2RGBNIR.tif"
def one(a):
    x,y,f,out=a; p=f"{out}/{name(x,y)}.npy"
    if os.path.exists(p) or os.path.exists(p+'.none'): return 0
    head=urllib.request.Request(url(x,y),method='HEAD')
    try: urllib.request.urlopen(head,timeout=30)
    except urllib.error.HTTPError as e:
        if e.code in(403,404): open(p+'.none','wb').close(); return 0
        raise
    with rasterio.open('/vsicurl/'+url(x,y),overview_level=int(np.log2(f))-1) as d: a=d.read()
    np.save(p,a); return a.nbytes
if __name__=='__main__':
    w,s,e,n=map(int,sys.argv[1:5]); f=int(sys.argv[5]) if len(sys.argv)>5 else 8; out=f'data/s2_{f}'; os.makedirs(out,exist_ok=True); t=time.time()
    J=[(x,y,f,out) for x in range(w,e) for y in range(s,n)]
    with ThreadPoolExecutor(16) as ex: r=list(ex.map(one,J))
    print(len(J),sum(1 for q in r if q),sum(r)/1e9,time.time()-t)
