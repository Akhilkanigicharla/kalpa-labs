"""Overture divisions -> static search shards p/<prefix>.json.gz-like (plain JSON lines, gzip on disk)."""
import sys,os,json,unicodedata,re,gzip,collections,math
import pyarrow.parquet as pq, shapely, numpy as np
def norm(s):
    s=unicodedata.normalize('NFKD',s.lower()); s=''.join(c for c in s if not (unicodedata.category(c)=='Mn' and ord(c)<0x0900))
    return re.sub(r"[\s\-'’.,/()]+",' ',unicodedata.normalize('NFC',s)).strip()
def bucket(n):
    h=2166136261
    for c in n.replace(' ','')[:3]: h=((h^ord(c))*16777619)&0xffffffff
    return h%4096
def main(src,out,only=None):
    t=pq.read_table(src,columns=['subtype','class','names','country','population','geometry','region'])
    if only: 
        import pyarrow.compute as pc; t=t.filter(pc.is_in(t['country'],pa.array(only)))
    g=shapely.from_wkb(t['geometry'].to_numpy(zero_copy_only=False)); xy=shapely.get_coordinates(shapely.centroid(g))
    st=t['subtype'].to_pylist(); cl=t['class'].to_pylist(); co=t['country'].to_pylist(); po=t['population'].to_pylist(); rg=t['region'].to_pylist(); rg0=rg; nms=t['names'].to_pylist()
    W={'city':5,'town':4,None:3,'village':2,'hamlet':1}
    S=collections.defaultdict(dict); n=0
    RN={}
    for a,b,c in zip(st,rg0,nms):
        if a=='region' and b and c: RN[b]=dict(c['common'] or []).get('en') or c['primary']
    dup={}
    for i,nm in enumerate(nms):
        if st[i] not in('locality','region','country','macrohood','neighborhood','county') or not nm or not nm['primary']: continue
        rank=W.get(cl[i],2) if st[i]=='locality' else {'country':3,'region':6,'county':1,'macrohood':1,'neighborhood':0}[st[i]]
        p=po[i] or 0
        if st[i]=='neighborhood' and not p: continue
        c=dict(nm['common'] or []); en=c.get('en') or nm['primary']
        score=round(rank+ (math.log10(p) if p>0 else 0)*1.3,1)
        alts={en,nm['primary'],*[c[l] for l in ('te','hi','ta','kn','ml','mr','bn','es','fr','de','pt','ar','id','ru','ja','zh') if l in c]}
        for r in (nm['rules'] or []):
            if r['variant'] in('alternate','short','common') and r['value']: alts.add(r['value'])
        local=nm['primary'] if nm['primary']!=en else ''
        rec=[en,round(float(xy[i,1]),4),round(float(xy[i,0]),4),co[i] or '',RN.get(rg[i] or '',''),score,local]
        if score<3 and st[i]=='locality':   # a tiny place with the same name in the same state adds noise, not choice
            k=(en.lower(),rg[i]); 
            if k in dup: continue
            dup[k]=1
        n+=1; seen=set()
        for a in alts:
            q=norm(a)
            if len(q)<2: continue
            k=bucket(q)
            S[k][(q,rec[1],rec[2])]=rec if a in(en,) else rec+[a]
    os.makedirs(out,exist_ok=True); tot=0; big=[]
    top=sorted({(r[5],r[1],r[2]):r for d in S.values() for r in d.values()}.values(),key=lambda r:-r[5])[:5000]; open(f'{out}/top.json','wb').write(gzip.compress(json.dumps(top,ensure_ascii=False,separators=(',',':')).encode(),9,mtime=0))
    for k,d in S.items():
        l=sorted(d.values(),key=lambda r:-r[5]); b=gzip.compress(json.dumps(l,ensure_ascii=False,separators=(',',':')).encode(),9,mtime=0)
        tot+=len(b); big.append((len(b),k)); open(f'{out}/{k}.json','wb').write(b)
    big.sort(); print('places',n,'shards',len(S),'MB',tot/1e6,'biggest',big[-3:])
if __name__=='__main__':
    import pyarrow as pa
    main(sys.argv[1],sys.argv[2],sys.argv[3].split(',') if len(sys.argv)>3 else None)
