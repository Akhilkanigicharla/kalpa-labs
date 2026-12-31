"""Averages finished tiles into the coarser zooms above them: pyramid.py <dir> <from zoom> <to zoom>. A parent needs all 4 children."""
import os,sys,glob
import pic
from concurrent.futures import ProcessPoolExecutor
D=sys.argv[1]
def up(a):
    z,x,y=a; four={(i,j):f'{D}/{z+1}/{2*x+i}/{2*y+j}.webp' for i in(0,1) for j in(0,1)}
    if not all(os.path.exists(p) for p in four.values()): return 0
    os.makedirs(f'{D}/{z}/{x}',exist_ok=True); pic.parent(four,f'{D}/{z}/{x}/{y}.webp'); return 1
if __name__=='__main__':
    for z in range(int(sys.argv[2])-1,int(sys.argv[3])-1,-1):
        s={(int(p.split('/')[-2])//2,int(p.split('/')[-1][:-5])//2) for p in glob.glob(f'{D}/{z+1}/*/*.webp')}
        with ProcessPoolExecutor(4) as ex: print(z,len(s),sum(ex.map(up,[(z,*q) for q in s],chunksize=4)),flush=True)
