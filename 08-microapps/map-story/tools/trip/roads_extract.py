"""Overture segments -> kept roads, rails and ferries. Usage: roads_extract.py w,s,e,n out.npz [part/of]"""
import sys,os,time
from concurrent.futures import ThreadPoolExecutor
import numpy as np, shapely, pyarrow.compute as pc
sys.path.insert(0,os.path.dirname(__file__)); import ov
ROAD={'motorway':0,'trunk':1,'primary':2,'secondary':3,'tertiary':4}
RAIL={'standard_gauge':8,'narrow_gauge':8,'unknown':8}
SHUT={'is_under_construction','is_abandoned','is_disused'}
def shut(flags):
    """True when nothing can travel here: half or more of the piece is closed or still being built."""
    return sum((x['between'] or [0,1])[1]-(x['between'] or [0,1])[0] for x in flags or [] if SHUT&set(x['values'] or []))>=.5
def run(bbox,out,part=0,of=1,footers=None):
    F=footers or ov.footers('theme=transportation/type=segment/','data/seg-footers'); jobs=[]
    for i,(ks,m) in enumerate(F):
        if i%of==part: jobs+=[(ks,m,g) for g in ov.groups(m,bbox)]
    w,s,e,n=bbox
    def one(j):
        t=ov.read_group(*j,['subtype','class','connectors','geometry','bbox','rail_flags','road_flags'])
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
        r=[]; fl=zip(t['rail_flags'].to_pylist(),t['road_flags'].to_pylist())
        for q,geom,c,(a,b) in zip(k[ix],g,cs,fl):
            if geom.geom_type!='LineString' or shut(a) or shut(b): continue
            r.append((int(q),shapely.get_coordinates(geom).astype(np.float64),[(hash_id(x['connector_id']),x['at']) for x in (c or [])]))
        return r
    t0=time.time(); res=[]
    with ThreadPoolExecutor(12) as ex:
        for i,r in enumerate(ex.map(one,jobs)):
            res+=r
            if i%50==0: print(i,len(jobs),len(res),round(time.time()-t0),flush=True)
    print('kept',len(res),round(time.time()-t0),flush=True)
    if out: save(res,out)
    return res
# Segments as flat arrays: class, points per segment, points, connectors per segment, connector ids and their place along the line.
def save(res,out):
    np.savez_compressed(out,cls=np.array([r[0] for r in res],np.int8),n=np.array([len(r[1]) for r in res],np.int64),xy=np.concatenate([r[1] for r in res]) if res else np.zeros((0,2)),
        cn=np.array([len(r[2]) for r in res],np.int64),cid=np.array([h for r in res for h,_ in r[2]],np.uint64),cat=np.array([a for r in res for _,a in r[2]],np.float64))
def load(path):
    with np.load(path,allow_pickle=False) as z: cls,n,xy,cn,cid,cat=(z[k] for k in('cls','n','xy','cn','cid','cat'))
    a=np.concatenate([[0],np.cumsum(n)]); b=np.concatenate([[0],np.cumsum(cn)])
    return [(int(cls[i]),xy[a[i]:a[i+1]],list(zip(cid[b[i]:b[i+1]].tolist(),cat[b[i]:b[i+1]].tolist()))) for i in range(len(cls))]
def hash_id(s): 
    import hashlib
    return int.from_bytes(hashlib.blake2b(s.encode(),digest_size=8).digest(),'little')
if __name__=='__main__':
    p=[int(x) for x in (sys.argv[3] if len(sys.argv)>3 else '0/1').split('/')]
    run([float(x) for x in sys.argv[1].split(',')],sys.argv[2],*p)
