"""Overture segments -> kept roads, rails and ferries. Usage: roads_extract.py w,s,e,n out.pkl [part/of]"""
import sys,os,pickle,time
from concurrent.futures import ThreadPoolExecutor
import numpy as np, shapely, pyarrow.compute as pc
sys.path.insert(0,os.path.dirname(__file__)); import ov
ROAD={'motorway':0,'trunk':1,'primary':2,'secondary':3,'tertiary':4}
RAIL={'standard_gauge':8,'narrow_gauge':8,'unknown':8}
def run(bbox,out,part=0,of=1):
    F=ov.footers('theme=transportation/type=segment/','data/seg.pkl'); jobs=[]
    for i,(ks,m) in enumerate(F):
        if i%of==part: jobs+=[(ks,m,g) for g in ov.groups(m,bbox)]
    w,s,e,n=bbox
    def one(j):
        t=ov.read_group(*j,['subtype','class','connectors','geometry','bbox'])
        st=np.array(t['subtype'].to_pylist(),object); cl=np.array(t['class'].to_pylist(),object)
        k=np.full(len(st),-1,np.int8)
        for i in range(len(st)):
            if st[i]=='road': k[i]=ROAD.get(cl[i],-1)
            elif st[i]=='rail': k[i]=RAIL.get(cl[i],-1)
            elif st[i]=='water': k[i]=5
        b=t['bbox'].combine_chunks()
        f=lambda c:b.field(c).to_numpy(zero_copy_only=False)
        k[(f('xmin')>e)|(f('xmax')<w)|(f('ymin')>n)|(f('ymax')<s)]=-1
        ix=np.nonzero(k>=0)[0]
        if not len(ix): return []
        t=t.take(ix); g=shapely.from_wkb(t['geometry'].to_numpy(zero_copy_only=False)); cs=t['connectors'].to_pylist()
        r=[]
        for q,geom,c in zip(k[ix],g,cs):
            if geom.geom_type!='LineString': continue
            r.append((int(q),shapely.get_coordinates(geom).astype(np.float64),[(hash_id(x['connector_id']),x['at']) for x in (c or [])]))
        return r
    t0=time.time(); res=[]
    with ThreadPoolExecutor(12) as ex:
        for i,r in enumerate(ex.map(one,jobs)):
            res+=r
            if i%50==0: print(i,len(jobs),len(res),round(time.time()-t0),flush=True)
    pickle.dump(res,open(out,'wb'),protocol=5); print('kept',len(res),round(time.time()-t0))
def hash_id(s): 
    import hashlib
    return int.from_bytes(hashlib.blake2b(s.encode(),digest_size=8).digest(),'little')
if __name__=='__main__':
    p=[int(x) for x in (sys.argv[3] if len(sys.argv)>3 else '0/1').split('/')]
    run([float(x) for x in sys.argv[1].split(',')],sys.argv[2],*p)
