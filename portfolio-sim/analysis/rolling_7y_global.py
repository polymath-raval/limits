"""Full-period and 7-year rolling comparison of mixes that add gold and the S&P 500 (INR).

Run from portfolio-sim/:  PYTHONPATH=. python analysis/rolling_7y_global.py
Writes reports/analysis/rolling_7y_global.csv and summary_global.csv.
"""
import pandas as pd, numpy as np
from portfolio_sim import *
from portfolio_sim.metrics import rolling_cagr, summarize
px=load_prices({'L':'data/nifty100.csv','M':'data/midcap150.csv','S':'data/smallcap250.csv','G':'data/gold_inr.csv','U':'data/sp500tr_inr.csv','N':'data/nifty500.csv'},calendar='L')
A=px[['L','M','S','G','U']]
def C(w,b=None,cal=None): return SimConfig(weights=tuple(np.array(w)/sum(w)),band=b,calendar=cal,tax_rate=.125)
S={
 'Nifty 500 B&H':(px[['N']],C([1])),
 '33/33/33 India ±10':(A,C([1,1,1,0,0],.10)),
 '25/20/15/20/20 B&H':(A,C([25,20,15,20,20])),
 '25/20/15/20/20 ±10':(A,C([25,20,15,20,20],.10)),
 '25/20/15/20/20 ±5':(A,C([25,20,15,20,20],.05)),
 '25/20/15/20/20 annual':(A,C([25,20,15,20,20],None,'annual')),
 '20 each ±10':(A,C([1]*5,.10)),
 'India 33/33/33 + 15% gold ±10':(A,C([28,28,29,15,0],.10)),
 '40/20/10/15/15 ±10':(A,C([40,20,10,15,15],.10)),
}
full={}; roll={}
for k,(p,c) in S.items():
    s=summarize(simulate(p,c)); full[k]=(s['after_tax_cagr']*100,s['max_drawdown']*100,s['worst_year']*100,s['rebalances'])
    roll[k]=rolling_cagr(p,c,7)*100
R=pd.DataFrame(roll); R.to_csv('reports/analysis/rolling_7y_global.csv'); out_path='reports/analysis/summary_global.csv'
out=pd.DataFrame({'full CAGR':[v[0] for v in full.values()],'max DD':[v[1] for v in full.values()],'worst yr':[v[2] for v in full.values()],'rebal':[v[3] for v in full.values()]},index=full.keys())
out['7y median']=R.median(); out['7y worst']=R.min(); out['7y p10']=R.quantile(.1); out['7y best']=R.max()
out['beats N500 %']=(R.gt(R['Nifty 500 B&H'],axis=0)).mean()*100
out.round(3).to_csv(out_path); print(out.round(2).to_string())
d=R['25/20/15/20/20 ±10']-R['25/20/15/20/20 B&H']; print('\n±10 minus B&H (7y windows): median %+.2f min %+.2f max %+.2f, ahead in %.0f%%'%(d.median(),d.min(),d.max(),(d>0).mean()*100))
d=R['25/20/15/20/20 annual']-R['25/20/15/20/20 B&H']; print('annual minus B&H: median %+.2f min %+.2f max %+.2f, ahead in %.0f%%'%(d.median(),d.min(),d.max(),(d>0).mean()*100))
m=A.resample('ME').last().pct_change().dropna(); print('\nmonthly corr:'); print(m.corr().round(2).to_string())
