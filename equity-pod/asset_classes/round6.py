import json, sys, numpy as np, pandas as pd
D=sys.argv[1]
def load(s, adj=True):
    d=json.load(open(f'{D}/{s}.json'))['chart']['result'][0]
    i=pd.to_datetime(d['timestamp'],unit='s').to_period('M')
    v=d['indicators']['adjclose'][0]['adjclose'] if adj and 'adjclose' in d['indicators'] else d['indicators']['quote'][0]['close']
    x=pd.Series(v,index=i,dtype=float); return x[~x.index.duplicated(keep='last')].dropna()
E=['SPY','EFA','EEM','IEF','TLT','GLD','DBC','FXE','UUP','VNQ']
P=pd.DataFrame({s:load(s) for s in E}); R=P.pct_change()
rf=(load('^IRX',False)/100/12).reindex(R.index).ffill()
# Review fix 22 Dec: Yahoo's monthly ^IRX has gaps (45 of 136 months since 2015 are real prints, the rest were forward-filled).
# Use the monthly mean of daily ^IRX where available (from Dec 2006).
_irx=pd.read_csv(f'{D}/irx_monthly_from_daily.csv',index_col=0).iloc[:,0]; _irx.index=pd.PeriodIndex(_irx.index,freq='M')
rf=(_irx/100/12).reindex(R.index).combine_first(rf)
R=R[R.index<=pd.Period('2026-11','M')]; rf=rf.reindex(R.index)
X=R.sub(rf,axis=0)
bench=0.4*R.SPY+0.2*R.EFA+0.4*R.IEF
# A1 trend sleeve
mom=(1+X).rolling(12).apply(np.prod,raw=True)-1
vol=X.rolling(36).std()*np.sqrt(12)
w=np.sign(mom)*(0.10/vol); n=w.notna().sum(axis=1); w=w.div(n,axis=0)
w=w.shift(1)  # decided at prior month-end
turn=w.fillna(0).diff().abs().sum(axis=1)
sleeve=rf+(w*X).sum(axis=1,min_count=1)-0.0075/12-0.001*turn
blend=0.8*bench+0.2*sleeve
def st(r,rfr):
    r=r.dropna(); e=r-rfr.reindex(r.index)
    nav=(1+r).cumprod(); dd=(nav/nav.cummax()-1).min()
    sr=e.mean()/e.std()*np.sqrt(12); t=e.mean()/e.std()*np.sqrt(len(e))
    return dict(cagr=nav.iloc[-1]**(12/len(r))-1, sharpe=sr, t=t, maxdd=dd, n=len(r))
out={}
for name,(a,b) in {'discovery':('2004-01','2014-12'),'heldout':('2015-01','2026-11')}.items():
    m=(R.index>=pd.Period(a,'M'))&(R.index<=pd.Period(b,'M'))
    out[name]={k:st(v[m],rf[m]) for k,v in dict(bench=bench,sleeve=sleeve,blend=blend).items()}
    out[name]['corr_sleeve_bench']=float(np.corrcoef(sleeve[m].dropna(),bench[m].reindex(sleeve[m].dropna().index))[0,1])
    out[name]['assets_live_end']=int(n[m].iloc[-1])
yr=pd.DataFrame({'bench':bench,'sleeve':sleeve,'blend':blend}); yr=yr[yr.index>=pd.Period('2004-01','M')]
out['A1_by_year']=((1+yr).groupby(yr.index.year).prod()-1).round(3).to_dict('index')
# A2 bitcoin
btc=load('BTC-USD'); br=btc.pct_change().reindex(R.index)
sig=(btc>btc.rolling(10).mean()).astype(float).reindex(R.index).shift(1)
sw=sig.diff().abs().fillna(0)
bs=sig*br+(1-sig)*rf-0.0025/12-0.01*sw
b2=0.95*bench+0.05*bs; bh=0.95*bench+0.05*br
for name,(a,b) in {'A2_discovery':('2015-08','2020-12'),'A2_heldout':('2021-01','2026-11')}.items():
    m=(R.index>=pd.Period(a,'M'))&(R.index<=pd.Period(b,'M'))
    out[name]={k:st(v[m],rf[m]) for k,v in dict(bench=bench,btc_trend_sleeve=bs,blend_trend=b2,blend_buyhold=bh).items()}
print(json.dumps(out,indent=1,default=float))
