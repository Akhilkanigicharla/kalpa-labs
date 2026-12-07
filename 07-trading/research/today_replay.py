"""A439: replay of the release + "everything" bot on 30 Nov to today. Needs /tmp/gold_m1_plus_today.parquet (M1 history + Yahoo GC=F 1-minute bars shifted by the 4 Dec futures-spot gap, -23.35). Research only."""
import sys, json, numpy as np, pandas as pd
sys.path.insert(0,'research'); sys.path.insert(0,'research/validation')
import last_week as LW, new_families as N, live_gates as L, world_cup as W, e8_account as E, all_tf_firms as A
P='/tmp/gold_m1_plus_today.parquet'
t,last=LW.members(P,'/tmp/mq/5m')
m=L.load(P); gs,ge=L.gates(m,extended=True); closed=N.closed_mask(m,gs,ge); mm=m[m.index>='2026-09-01']; cl=closed[-len(mm):]
N._run=LW._keep_open
try: w=N.trades(mm,cl,W.williams(mm),N.SPREAD)
finally: N._run=LW._orig
fix=lambda x: x if x.dtype.kind in 'OUT' or str(x.dtype).startswith('str') else pd.Series(np.where(x>0,'buy','sell'),index=x.index)
w=w.assign(strategy='Williams breakout', w=1.0, side=fix(w.side))
t=t.assign(side=fix(t.side))
cols=['strategy','w','t_in','t_out','side','entry','stop','usd_001','r']
allt=pd.concat([t[cols],w[cols]]).sort_values('t_in').reset_index(drop=True)
allt['status']=np.where(allt.t_out>=last-pd.Timedelta(minutes=1),'open','closed')
ev=A.one_at_a_time(allt[allt.t_in>='2026-11-01'])
wk=ev[(ev.t_out>='2026-11-30')|(ev.status=='open')]
wk=wk.assign(lots=[E.lots(10000,abs(a-b),0.30*x) for a,b,x in zip(wk.entry,wk.stop,wk.w)])
wk['usd_10k_030']=(wk.lots*wk.usd_001).round(2)
pd.set_option('display.width',250)
print('data ends', last)
print(wk[['strategy','w','t_in','t_out','side','entry','stop','r','status','lots','usd_10k_030']].round(3).to_string(index=False))
wk.to_csv('/tmp/today_trades.csv',index=False)
