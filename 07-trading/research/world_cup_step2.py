"""A433 step 2: v1.0.1 plus each World Cup method on the final simulator. Usage (from 07-trading): python3 research/world_cup_step2.py"""
import sys, json, pandas as pd
sys.path.insert(0,'research'); sys.path.insert(0,'research/validation'); import exits as X
rel=pd.read_csv('research/validation/release-v1.0.1-trades.csv',parse_dates=['t_in','t_out'])
out={}
base=X.summary(rel); out['v1.0.1']=base
for nm,f in (('Williams volatility breakout','world-cup-williams-trades-2009-2026.csv'),("Unger yesterday's-extreme breakout",'world-cup-unger-trades-2009-2026.csv')):
    n=pd.read_csv('research/validation/'+f,parse_dates=['t_in','t_out']); n=n.assign(strategy=nm.split()[0],w=1.0,usd_001_one=n.usd_001)[['strategy','w','t_in','t_out','side','entry','stop','usd_001','usd_001_one','r']]
    c=pd.concat([rel,n]).sort_values('t_in').reset_index(drop=True); s=X.summary(c)
    a,b=s['f100k_050'],s['f10k_030']; ok=a['mean_paid']>base['f100k_050']['mean_paid'] and a['lost_share']<=0.10 and b['lost']<=base['f10k_030']['lost']
    out['v1.0.1 + '+nm]=dict(s,passed=bool(ok)); print(nm, ok)
r=json.load(open('reports/world-cup-methods-2026-12-07.json')); r['step2']=out; json.dump(r,open('reports/world-cup-methods-2026-12-07.json','w'),indent=1,default=float)
for k,s in out.items():
    a,b=s['f100k_050'],s['f10k_030']; print(f"{k:45} tr/y {s['per_year']:.0f} R/y {s['r_a_year']:+.1f} drop {s['worst_drop_r']} halves {s['r_year_first_half']}/{s['r_year_second_half']} 2026 {s['r_2026']:+.1f} | 100K pass {a['passed']} paid {a['paid']} lost {a['lost']} mean ${a['mean_paid']:.0f} dPass {a['median_days_to_pass']} dPay {a['median_days_to_first_payout']} | 10K pass {b['passed']} paid {b['paid']} lost {b['lost']} mean ${b['mean_paid']:.0f}")
