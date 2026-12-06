"""A432: can the brain pass E8 and be paid within 8 weeks? Exploratory (no rule changed, not a trial). Usage (from 07-trading): python3 research/eight_weeks.py"""
import sys, json, numpy as np, pandas as pd
sys.path.insert(0,'research'); sys.path.insert(0,'research/validation'); import e8_account as E, e8_funded as F
t=pd.read_csv('research/validation/release-v1.0.1-trades.csv',parse_dates=['t_in','t_out']).sort_values('t_in')
ar=F.arrays(t); one=t.usd_001_one.values
st=[int(x.timestamp()) for x in E.starts(pd.DatetimeIndex(t.t_in),'2010-01-01','2026-09-30')]
out=[]
for risk in (0.30,0.50,1.0,1.5,2.0,3.0,4.0):
    rows=pd.DataFrame([F.simulate(*ar[:4],s0,10_000.0,risk,ar[4],False,0.01,56,60,True,True,2.0,one) for s0 in st])
    pass8=(rows.challenge=='pass').mean(); pay8=(rows.payouts>0).mean()
    lost=((rows.challenge.isin(['fail','idle']))|(rows.funded.isin(['fail','idle']))).mean()
    out.append(dict(risk=risk, starts=len(rows), passed_in_8w=round(pass8*100,1), paid_in_8w=round(pay8*100,1), account_lost_in_8w=round(lost*100,1), mean_paid=round(rows.paid.mean(),1)))
print(pd.DataFrame(out).to_string(index=False)); json.dump(out,open('reports/eight-weeks-2026-12-06.json','w'),indent=1)
