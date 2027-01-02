"""Range-reads Overture parquet over HTTPS (no login, public bucket)."""
import io,re,urllib.request,time,sys,json,os
from concurrent.futures import ThreadPoolExecutor
import pyarrow.parquet as pq, pyarrow as pa
B='https://overturemaps-us-west-2.s3.us-west-2.amazonaws.com/'
REL='release/2026-12-16.0/'
def get(k,a,b):
    for t in range(6):
        try:
            r=urllib.request.Request(B+k,headers={'Range':f'bytes={a}-{b-1}'})
            return urllib.request.urlopen(r,timeout=120).read()
        except Exception as e:
            if t==5: raise
            time.sleep(1.5*(t+1))
def ls(p):
    out=[];tok=''
    while 1:
        u=f"{B}?list-type=2&prefix={REL+p}"+(f"&continuation-token={urllib.request.quote(tok,safe='')}" if tok else '')
        x=urllib.request.urlopen(u,timeout=60).read().decode()
        out+=[(k,int(s)) for k,s in re.findall(r'<Key>(.*?)</Key>.*?<Size>(\d+)</Size>',x)]
        m=re.search(r'<NextContinuationToken>(.*?)<',x)
        if not m: return out
        tok=m[1]
class Range(io.RawIOBase):
    """File view: known blocks are kept, anything else is fetched."""
    def __init__(s,k,size): s.k,s.size,s.p,s.bl=k,size,0,[]
    def readable(s): return True
    def seekable(s): return True
    def seek(s,o,w=0): s.p=o if w==0 else s.p+o if w==1 else s.size+o; return s.p
    def tell(s): return s.p
    def load(s,a,b): s.bl.append((a,b,get(s.k,a,b)))
    def read(s,n=-1):
        if n<0: n=s.size-s.p
        a,b=s.p,min(s.size,s.p+n); s.p=b
        for x,y,d in s.bl:
            if x<=a and b<=y: return d[a-x:b-x]
        return get(s.k,a,b)
def footer(ks):
    k,size=ks; f=Range(k,size); f.load(max(0,size-3_000_000),size)
    return pq.read_metadata(f)
def footers(p,cache):
    # cache = a folder: the file list as JSON and each footer as a plain Parquet metadata file
    idx=f'{cache}/list.json'
    if os.path.exists(idx):
        with open(idx,encoding='utf-8') as f: l=[tuple(x) for x in json.load(f)]
        return [(k,pq.read_metadata(f'{cache}/{i}.meta')) for i,k in enumerate(l)]
    l=ls(p)
    with ThreadPoolExecutor(16) as ex: ms=list(ex.map(footer,l))
    os.makedirs(cache,exist_ok=True)
    for i,m in enumerate(ms): m.write_metadata_file(f'{cache}/{i}.meta')
    with open(idx,'w',encoding='utf-8') as f: json.dump(l,f)
    return list(zip(l,ms))
def groups(meta,bbox):
    w,s,e,n=bbox; out=[]
    names=[meta.schema.column(i).path for i in range(meta.num_columns)]
    ix={c:names.index('bbox.'+c) for c in('xmin','xmax','ymin','ymax')}
    for g in range(meta.num_row_groups):
        rg=meta.row_group(g); st={c:rg.column(i).statistics for c,i in ix.items()}
        if st['xmin'].min<=e and st['xmax'].max>=w and st['ymin'].min<=n and st['ymax'].max>=s: out.append(g)
    return out
def read_group(ks,meta,g,cols):
    k,size=ks; f=Range(k,size); rg=meta.row_group(g)
    rs=[]
    for i in range(meta.num_columns):
        c=rg.column(i)
        if c.path_in_schema.split('.')[0] in cols:
            o=c.dictionary_page_offset or c.data_page_offset; o=min(o,c.data_page_offset); rs.append((o,o+c.total_compressed_size))
    rs.sort(); m=[]
    for a,b in rs:
        if m and a-m[-1][1]<200000: m[-1][1]=max(m[-1][1],b)
        else: m.append([a,b])
    for a,b in m: f.load(a,b)
    return pq.ParquetFile(f,metadata=meta).read_row_group(g,columns=cols)
