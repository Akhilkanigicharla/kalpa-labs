"""Kept segments -> small static graph tiles the browser can route on.
l/<x>_<y>.bin 1 degree, all classes; m/.. 4 degree, motorway-primary + ferry; r/.. 4 degree rail.
Tile: 'KRT1' | varint n edges | per edge: class u8, varint points, zigzag-delta lng,lat in 1/32768 degree (first point absolute)."""
import sys,os,collections,gzip,shutil,time
import numpy as np, shapely
Q=32768
def split(segs,keep):
    segs=[s for s in segs if s[0] in keep]
    cnt=collections.Counter()
    for k,g,c in segs:
        for h,_ in c: cnt[h]+=1
    for k,g,c in segs:
        cuts=[]
        for h,at in c:
            if 0<at<1 and cnt[h]>1: cuts.append(at)
        if not cuts: yield k,g; continue
        d=np.hypot(np.diff(g[:,0])*np.cos(np.radians(g[0,1])),np.diff(g[:,1])); L=np.concatenate([[0],np.cumsum(d)]); T=L[-1]
        if T==0: continue
        prev=0
        # connector points are vertices of the line: snap each cut to its nearest vertex
        ix=sorted({int(np.argmin(np.abs(L/T-a))) for a in cuts}-{0,len(g)-1})+[len(g)-1]
        for i in ix:
            if i>prev: yield k,g[prev:i+1]
            prev=i
def contract(edges):
    E={}; adj=collections.defaultdict(list); n=0
    for k,g in edges:
        q=np.round(g*Q).astype(np.int64); m=np.ones(len(q),bool); m[1:]=np.any(np.diff(q,axis=0)!=0,axis=1); q=q[m]
        if len(q)<2: continue
        a,b=tuple(q[0]),tuple(q[-1])
        if a==b: continue
        E[n]=[k,q,a,b]; adj[a].append(n); adj[b].append(n); n+=1
    for v in list(adj):
        l=adj[v]
        if len(l)!=2 or l[0]==l[1]: continue
        i,j=l; x,y=E[i],E[j]
        if x[0]!=y[0]: continue
        p=x[1] if x[3]==v else x[1][::-1]; r=y[1] if y[2]==v else y[1][::-1]
        a,b=tuple(p[0]),tuple(r[-1])
        if a==b: continue
        E[i]=[x[0],np.concatenate([p,r[1:]]),a,b]; del E[j]
        adj[v]=[]; adj[b]=[i if z==j else z for z in adj[b]]
    # drop short dead-end stubs of the lowest class is skipped on purpose: small towns sit on them
    return E.values()
def vi(o,n):
    while n>127: o.append(n&127|128); n>>=7
    o.append(n)
zz=lambda n:(n<<1) if n>=0 else ((-n)<<1)-1
def write(edges,size,tol,out,box=None):
    # box = w,s,e,n in degrees: keep only tiles inside it (neighbours are cut with a margin, so both sides agree at the seam)
    os.makedirs(out,exist_ok=True); T=collections.defaultdict(list); tq=tol/111320*Q
    for k,q,a,b in edges:
        g=shapely.simplify(shapely.linestrings(q.astype(float)),tq); c=shapely.get_coordinates(g).astype(np.int64)
        m=c[len(c)//2] ; T[(int(m[0]//(Q*size)),int(m[1]//(Q*size)))].append((k,c))
    tot=0; S=[]
    for (x,y),l in T.items():
        if box and not (box[0]<=x*size<box[2] and box[1]<=y*size<box[3]): continue
        o=bytearray(b'KRT1'); vi(o,len(l))
        for k,c in l:
            o.append(k); vi(o,len(c)); px=py=0
            for X,Y in c.tolist(): vi(o,zz(X-px)); vi(o,zz(Y-py)); px,py=X,Y
        z=gzip.compress(bytes(o),9,mtime=0); open(f'{out}/{x}_{y}.bin','wb').write(z); tot+=len(z); S.append(len(z))
    if not S: return
    S.sort(); print(out,'tiles',len(S),'MB',round(tot/1e6,1),'median KB',S[len(S)//2]//1000,'max KB',S[-1]//1000,'edges',sum(map(len,T.values())))
if __name__=='__main__':
    sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from roads_extract import load; segs=load(sys.argv[1]); out=sys.argv[2]; t=time.time()
    write(contract(split(segs,{0,1,2,3,4,5})),1,25,out+'/l'); print(round(time.time()-t))
    write(contract(split(segs,{0,1,2,5})),4,60,out+'/m')
    write(contract(split(segs,{8})),4,40,out+'/r'); print(round(time.time()-t))
