"""A565 (24 Dec 2026): FTMO-style 2-step challenge (+10%, then +5%; -5% day, -10% total) replayed on the v1.8 trade list,
rolling starts every 14 days 2016-2025, risk x1/x2/x3 of 0.30%. Run: python3 research/v21_prop_challenge.py research/validation/final-bot-account-trades.csv"""
import sys, pandas as pd, numpy as np
sys.argv=[sys.argv[0], sys.argv[1]]
d=pd.read_csv(sys.argv[1],parse_dates=["t_in","t_out"]); v=d[d.variant=="v1.8"].sort_values("t_out").reset_index(drop=True)
def run(tr, start, target, maxloss=1000, dayloss=500, days=None):
    x=tr[tr.t_in>=start]
    if days: x=x[x.t_in<start+pd.Timedelta(days=days)]
    bal=0.0; day=None; dbal=0.0
    for to,u in zip(x.t_out,x.usd):
        dd=to.date()
        if dd!=day: day=dd; dbal=bal
        bal+=u
        if bal<=-maxloss or bal-dbal<=-dayloss: return "fail", to
        if bal>=target: return "pass", to
    return "open", None
starts=pd.date_range("2016-02-01","2025-12-01",freq="14D")
for mult in [1,2,3]:
    tr=v.copy(); tr["usd"]=tr.usd*mult
    res=[]; 
    for s in starts:
        r1,t1=run(tr,s,1000)
        if r1!="pass": res.append((r1,None,None)); continue
        r2,t2=run(tr,t1,500)
        res.append(("p1",r2,(t1-s).days if t1 is not None else None))
    p1=sum(1 for r in res if r[0]=="p1"); both=sum(1 for r in res if r[1]=="pass")
    days=[r[2] for r in res if r[0]=="p1"]
    f1=sum(1 for r in res if r[0]=="fail")
    print(f"risk x{mult} ({0.30*mult:.2f}%): starts {len(res)}  phase1 pass {p1/len(res):.0%} (fail {f1/len(res):.0%}, still open {1-(p1+f1)/len(res):.0%}), both phases {both/len(res):.0%}, median days to pass P1 {np.median(days) if days else 0:.0f}")
    # funded: from random starts, P(-10% before +2% payout / per 30 days)
    out=[]
    for s in starts:
        x=tr[(tr.t_in>=s)&(tr.t_in<s+pd.Timedelta(days=180))]; eq=x.usd.cumsum()
        blown=(eq<=-1000).any(); out.append((blown, 0 if blown else max(eq.iloc[-1],0) if len(eq) else 0))
    o=np.array(out,dtype=float); print(f"   funded 6 months: account lost {o[:,0].mean():.0%}; average profit if kept ${o[:,1][o[:,0]==0].mean():.0f} (trader share 80% = ${0.8*o[:,1][o[:,0]==0].mean():.0f})")
