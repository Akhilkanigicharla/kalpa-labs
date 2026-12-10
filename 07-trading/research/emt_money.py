"""A460 follow-up (Akhil 9 Dec 13:19: 'don't skip it include in brain'): money test of EMT added as a lower-timeframe member.
Usage (from 07-trading): python3 research/emt_money.py. Research only, not investment advice."""
import sys;sys.path.insert(0,'research');sys.path.insert(0,'research/validation')
import pandas as pd, json
import all_tf_firms as A, integrated_brain as I, prop_firms as P, volume_profile_money as VM
base=P.brains()['v1.0.1 + Williams'];a=pd.read_csv(A.V/'all-timeframes-brain-trades-2009-2026.csv',parse_dates=['t_in','t_out']);a['usd_001_one']=a.usd_001
low=a[a.strategy.isin(A.LOWER)];every=I.attach(pd.concat([base,low[base.columns]]),I.scores())
i1=A.one_at_a_time(I.gate(every,'lower'));cols=base.columns
vp=VM.vp_trades()[cols];cur=pd.concat([i1[cols],vp]).sort_values('t_in').reset_index(drop=True)
e=pd.read_csv(A.V/'exhaustion-mean-trades-2009-2026.csv',parse_dates=['t_in','t_out']);e=e.assign(strategy='EMT 5m',w=1.0,usd_001_one=e.usd_001)[cols]
# EMT as a lower-timeframe member: one lower trade at a time with the others
LOW=set(A.LOWER)|{'EMT 5m'};A.LOWER=list(LOW)
withe=A.one_at_a_time(pd.concat([i1[cols],e]).sort_values('t_in').reset_index(drop=True))
withe=pd.concat([withe[cols],vp]).sort_values('t_in').reset_index(drop=True)
out=[]
for fn,f in P.FIRMS.items():
    x0=P.tally(I.run(cur,f));x1=P.tally(I.run(withe,f))
    out.append(dict(firm=fn,now=x0,with_emt=x1));print(fn,'now',x0['mean_paid'],x0['lost'],'| +EMT',x1['mean_paid'],x1['lost'],flush=True)
json.dump(out,open('reports/emt-money-2026-12-09.json','w'),indent=1,default=float)
