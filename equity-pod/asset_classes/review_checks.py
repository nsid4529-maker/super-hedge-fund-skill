import json, sys, numpy as np, pandas as pd
D=sys.argv[1]
def load(s, adj=True, f=None):
    d=json.load(open(f'{D}/{f or s}.json'))['chart']['result'][0]
    i=pd.to_datetime(d['timestamp'],unit='s').to_period('M')
    v=d['indicators']['adjclose'][0]['adjclose'] if adj and 'adjclose' in d['indicators'] else d['indicators']['quote'][0]['close']
    x=pd.Series(v,index=i,dtype=float); return x[~x.index.duplicated(keep='last')].dropna()
P=pd.DataFrame({s:load(s) for s in ['SPY','EFA','IEF']}); R=P.pct_change()
rf=(load('^IRX',False)/100/12).reindex(R.index).ffill()
idx=pd.period_range('2015-08','2026-11',freq='M')
btc=load('BTC-USD'); br=btc.pct_change()
sig=(btc>btc.rolling(10).mean()).astype(float).shift(1)
print('IRX months missing 2015-2026:', rf.loc[idx].isna().sum(), 'irx raw months in window:', load('^IRX',False).index.isin(idx).sum(), '/', len(idx))
def sim(w_btc=0.05, reb='M', cost_reb=0.005, trend=True):
    # holdings in 4 buckets: SPY, EFA, IEF, sleeve(BTC or cash). Rebalance to target on schedule; charge cost on traded value.
    tgt=np.array([0.4,0.2,0.4])*(1-w_btc); tgt=np.append(tgt,w_btc)
    h=tgt.copy(); navs=[]; nav=1.0; prev_in=None
    for t in idx:
        inn = sig[t]==1 if trend else True
        rs=np.array([R.SPY[t],R.EFA[t],R.IEF[t], br[t] if inn else rf[t]])
        cost=0.0
        if trend and prev_in is not None and inn!=prev_in: cost+=0.01*h[3]
        h=h*(1+rs); h[3]-=cost; nav=h.sum()
        if reb=='M' or (reb=='A' and t.month==12) or (reb=='Q' and t.month%3==0):
            new=tgt*nav; tc=cost_reb*np.abs(new[3]-h[3]); h=new; h[3]-=tc; nav=h.sum()
        navs.append(nav); prev_in=inn
    nav=pd.Series(navs,index=idx); r=nav.pct_change().fillna(nav.iloc[0]-1); e=r-rf.loc[idx]
    return round(nav.iloc[-1]**(12/len(idx))-1,4), round(e.mean()/e.std()*12**.5,3), round((nav/nav.cummax()-1).min(),3), round(h[3]/nav,3)
for reb in ['M','Q','A','never']:
    print(reb, 'trend', sim(reb=reb), 'buyhold', sim(reb=reb,trend=False))
b=0.4*R.SPY+0.2*R.EFA+0.4*R.IEF; e=(b-rf).loc[idx]; print('bench', round(e.mean()/e.std()*12**.5,3))
# one-day execution lag, daily data 2017-2026
d=json.load(open(f'{D}/d_BTC10.json'))['chart']['result'][0]
s=pd.Series(d['indicators']['quote'][0]['close'],index=pd.to_datetime(d['timestamp'],unit='s').normalize()).dropna()
me=s.resample('ME').last(); sm=me.rolling(10).mean(); flag=(me>sm).astype(float)
rd=s.pct_change()
for lag in [0,1,2,3]:
    pos=flag.reindex(s.index,method='ffill').shift(1+lag)  # decided at month-end close, executed lag days later
    m=((1+(pos*rd).fillna(0)).resample('ME').prod()-1)['2018-01':'2026-11']
    print('lag',lag,'days: cagr',round((1+m).prod()**(12/len(m))-1,3),'sharpe(no cash)',round(m.mean()/m.std()*12**.5,3))
