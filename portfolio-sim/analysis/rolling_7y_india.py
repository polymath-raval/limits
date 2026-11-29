"""7-year rolling windows (monthly starts) for India-only strategies vs Nifty 500.

Run from portfolio-sim/:  PYTHONPATH=. python analysis/rolling_7y_india.py
Writes reports/analysis/rolling_7y_india.csv and summary_india.csv.
"""
import pandas as pd, numpy as np
from portfolio_sim import *
px=load_prices({'L':'data/nifty100.csv','M':'data/midcap150.csv','S':'data/smallcap250.csv','N':'data/nifty500.csv'})
p3=px[['L','M','S']]
E=(1/3,)*3
strats={
 'Nifty 500 B&H':(px[['N']],(1,),None,None),
 'Nifty 100 B&H':(px[['L']],(1,),None,None),
 'Midcap 150 B&H':(px[['M']],(1,),None,None),
 'Smallcap 250 B&H':(px[['S']],(1,),None,None),
 '33/33/33 B&H':(p3,E,None,None),
 '33/33/33 ±5':(p3,E,.05,None),
 '33/33/33 ±10':(p3,E,.10,None),
 '33/33/33 annual':(p3,E,None,'annual'),
 '50/30/20 ±10':(p3,(.5,.3,.2),.10,None),
}
starts=px.resample('MS').first().index
rows={}
for st in starts:
    s=px.index[px.index>=st][0]; e=s+pd.DateOffset(years=7)
    if e>px.index[-1]: break
    out={}
    for k,(p,w,b,cal) in strats.items():
        q=p.loc[s:e]; r=simulate(q,SimConfig(weights=w,band=b,calendar=cal,tax_rate=.125))
        yrs=(q.index[-1]-q.index[0]).days/365.25
        out[k]=(r.liquidation_value/1e5)**(1/yrs)-1
    rows[s.date()]=out
df=pd.DataFrame(rows).T*100
df.to_csv('reports/analysis/rolling_7y_india.csv')
best=df.idxmax(axis=1).value_counts()
summ=pd.DataFrame({'median':df.median(),'mean':df.mean(),'worst':df.min(),'best':df.max(),
  'p10':df.quantile(.1),'<8%':(df<8).mean()*100,'beats N500':(df.gt(df['Nifty 500 B&H'],axis=0)).mean()*100,
  'top of 9':best.reindex(df.columns).fillna(0)})
print(len(df),'windows, starts',df.index[0],'→',df.index[-1])
summ.sort_values('median',ascending=False).round(3).to_csv('reports/analysis/summary_india.csv'); print(summ.sort_values('median',ascending=False).round(2).to_string())
print(); print('worst window per strategy:'); print(df.idxmin().to_string())
c=df[['33/33/33 B&H','33/33/33 ±5','33/33/33 ±10','33/33/33 annual']]
print(); print('±10 minus B&H: median %+.2f, min %+.2f, max %+.2f' % tuple((c['33/33/33 ±10']-c['33/33/33 B&H']).agg(['median','min','max'])))
print('±5 minus B&H: median %+.2f, min %+.2f, max %+.2f' % tuple((c['33/33/33 ±5']-c['33/33/33 B&H']).agg(['median','min','max'])))
