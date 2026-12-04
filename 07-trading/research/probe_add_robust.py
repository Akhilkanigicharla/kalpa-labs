"""A364 Test A re-check: the A4 added position simulated minute by minute on M1. Run from 07-trading/research."""
# A4 robustness: the add's exit simulated on M1 (stop = entry -1 sd, target = entry +2 sd, else close 1h after main exit)
import sys, pickle, json, numpy as np, pandas as pd
sys.path.insert(0,'.'); sys.path.insert(0,'validation')
from winner_anatomy import srv_to_utc
import probe_confirm as P, long_history_test as L
t=pickle.load(open('/tmp/wa21_1x.pkl','rb')).sort_values(['t_in','strategy'],kind='mergesort').reset_index(drop=True)
h=L.gold(); atrs={'1h':P.atr(h)}
for k in ('2h','4h'): atrs[k]=P.atr(h.resample(k).agg({'open':'first','high':'max','low':'min','close':'last'}).dropna())
m=pd.read_parquet('/tmp/hfdata/data/bars_reference/xauusd_M1.parquet',columns=['time_utc','open','high','low','close'])
m=m.set_index(pd.DatetimeIndex(m.pop('time_utc')).tz_convert('UTC').tz_localize(None)).sort_index(); m=m[~m.index.duplicated()]
m5=m.resample('5min').agg({'open':'first','high':'max','low':'min','close':'last'}).dropna()
t['u_in'],t['u_out']=srv_to_utc(t.t_in),srv_to_utc(t.t_out)+pd.Timedelta('1h')
t=t[(t.u_in>=m.index[0]+pd.Timedelta('1D'))&(t.u_out<=m.index[-1])].reset_index(drop=True)
t['sd']=[P.stop_dist(s,ti,atrs) for s,ti in zip(t.strategy,t.t_in)]
t=t[np.isfinite(t.sd)&(t.sd>0)].reset_index(drop=True)
H,Lo,C,O=m.high.values,m.low.values,m.close.values,m.open.values; idx=m.index
add=np.zeros(len(t)); add2=np.zeros(len(t)); fired=np.zeros(len(t),bool)
for j,row in enumerate(t.itertuples()):
    i0=m5.index.searchsorted(row.u_in); i1=m5.index.searchsorted(min(row.u_out-pd.Timedelta('1h'),row.u_in+P.MAX_PROBE))
    seg=m5.iloc[i0:i1]
    if len(seg)<2: continue
    entry=float(seg.open.iloc[0]); P.ref_open[0]=entry
    k,what,w,l=P.probes(seg.high.values,seg.low.values,seg.close.values,row.side,0.25*row.sd)
    if what!='add': continue
    pa=float(seg.close.iloc[k]); stop=entry-row.side*row.sd; tgt=entry+row.side*2*row.sd
    a0=idx.searchsorted(seg.index[k]+pd.Timedelta('5min')); a1=idx.searchsorted(row.u_out)
    ex=None
    for q in range(a0,a1):
        if (Lo[q]<=stop) if row.side>0 else (H[q]>=stop): ex=stop;break
        if (H[q]>=tgt) if row.side>0 else (Lo[q]<=tgt): ex=tgt;break
    if ex is None: ex=C[a1-1] if a1>a0 else pa
    risk=abs(pa-stop)
    if risk<=0 or row.side*(pa-stop)<=0: continue
    fired[j]=True
    add[j]=0.5*(row.side*(ex-pa)-P.COST)/risk; add2[j]=0.5*(row.side*(ex-pa)-2*P.COST)/risk
t['add']=add; half=np.where(t.u_in<P.SPLIT,'a','b')
out=dict(trades=len(t),adds=int(fired.sum()),avg_add_r_when_fired=round(float(add[fired].mean()),4),
 add_win_pct=round(float((add[fired]>0).mean()*100),1),
 gain_per_trade=round(float(add.mean()),4),gain_2009_2017=round(float(add[half=='a'].mean()),4),gain_2018_2026=round(float(add[half=='b'].mean()),4),
 gain_2x_cost=round(float(add2.mean()),4), weighted_r_added=round(float((add*t.w).sum()),1),
 by_year={int(y):round(float(g),1) for y,g in pd.Series(add*t.w.values).groupby(t.u_in.dt.year.values).sum().items()})
print(json.dumps(out,indent=1)); open('/home/claude/kalpa-labs/07-trading/reports/probe-add-robust-2026-12-04.json','w').write(json.dumps(out,indent=1))
