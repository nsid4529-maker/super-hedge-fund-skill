"""Edge search, pre-registered 21 Dec 2026. E1 and E2: 10-month moving-average trend rules, GBP, monthly. Pre-registered."""
import json
from run import HERE,ROOT
import numpy as np,pandas as pd,quant as q
ref=pd.read_parquet(ROOT/'data/references.parquet')
cash=pd.read_parquet(ROOT/'equity_outperformance/data/cash_returns.parquet').cash_return
fx=ref.USD_IN_GBP
gbp={'S&P 500':ref.SP500_ETF_USD*fx,'FTSE 100':ref.FTSE100_GBP,'US 7-10y':ref.TREASURY_7_10_USD*fx,'US 20y+':ref.TREASURY_20_USD*fx,'Gilts':ref.GILTS_GBP,'Gold':ref.GOLD_ETF_USD*fx}
px=pd.DataFrame(gbp).dropna().loc['2007-01-01':]
m=px.resample('ME').last();ret=m.pct_change()
cm=(1+cash).resample('ME').prod()-1
sig=(m>m.rolling(10).mean()).shift(1)  # decided at last month-end, held this month
COST=.001
def trend(cols):
    w=sig[cols].astype(float)/len(cols);held=w.sum(1)
    r=(w*ret[cols]).sum(1)+(1-held)*cm
    turn=(w.diff().abs()).sum(1)  # ignores drift: rebalanced each month to equal weight
    rebal=(1/len(cols))*0  # equal-weight rebalancing cost ignored for both sides
    return r-turn*COST
def bh(cols):return ret[cols].mean(1)
start='2008-01-01'
(HERE/'results_edges').mkdir(exist_ok=True);out={}
for name,cols in (('E1 S&P 500 trend',['S&P 500']),('E2 multi-asset trend',list(gbp))):
    t=trend(cols).loc[start:];b=bh(cols).loc[start:];c=cm.loc[start:]
    for per,(a,z) in {'2008-2015':('2008','2015'),'2016-2026':('2016','2026')}.items():
        tt,bb,cc=t.loc[a:z].dropna(),b.loc[a:z].dropna(),c.loc[a:z]
        cc=cc.loc[tt.index]
        def st(r):
            x=r-cc;dd,_=q.drawdowns(r.values)
            return {'cagr':(1+r).prod()**(12/len(r))-1,'vol':r.std()*12**.5,'sharpe':x.mean()/x.std()*12**.5,'max_dd':dd}
        g=tt-bb;out[f'{name}|{per}']={'trend':st(tt),'buy_hold':st(bb),'gap_a_year':g.mean()*12,'t_gap':g.mean()/g.std()*len(g)**.5,'t_trend_excess':(tt-cc).mean()/(tt-cc).std()*len(tt)**.5,'months':len(tt)}
    full=(t-c).dropna();out[f'{name}|full']={'dsr_20_trials':q.dsr(full.values,20),'sharpe':full.mean()/full.std()*12**.5}
print(json.dumps(out,indent=1,default=float))
json.dump(out,open(HERE/'results_edges/multi_asset.json','w'),indent=1,default=float)
