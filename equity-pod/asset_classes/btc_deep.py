import json, sys, numpy as np, pandas as pd
from scipy.stats import norm, skew, kurtosis
D=sys.argv[1]; rng=np.random.default_rng(7)
def load(s, adj=True, daily=False):
    d=json.load(open(f'{D}/{"d_" if daily else ""}{s}.json'))['chart']['result'][0]
    i=pd.to_datetime(d['timestamp'],unit='s')
    i=i.normalize() if daily else i.to_period('M')
    v=d['indicators']['adjclose'][0]['adjclose'] if adj and 'adjclose' in d['indicators'] else d['indicators']['quote'][0]['close']
    x=pd.Series(v,index=i,dtype=float); return x[~x.index.duplicated(keep='last')].dropna()
P=pd.DataFrame({s:load(s) for s in ['SPY','EFA','IEF']}); R=P.pct_change()
rf=(load('^IRX',False)/100/12).reindex(R.index).ffill()
# Review fix 22 Dec: Yahoo's monthly ^IRX has gaps (45 of 136 months since 2015 are real prints, the rest were forward-filled).
# Use the monthly mean of daily ^IRX where available (from Dec 2006).
_irx=pd.read_csv(f'{D}/irx_monthly_from_daily.csv',index_col=0).iloc[:,0]; _irx.index=pd.PeriodIndex(_irx.index,freq='M')
rf=(_irx/100/12).reindex(R.index).combine_first(rf)
END=pd.Period('2026-11','M'); START=pd.Period('2015-08','M')
bench=(0.4*R.SPY+0.2*R.EFA+0.4*R.IEF)
btc=load('BTC-USD'); eth=load('ETH-USD')
def sleeve(px, n=10, cost=0.01, fee=0.0025, kind='sma'):
    r=px.pct_change()
    sig=(px>px.rolling(n).mean()) if kind=='sma' else (px/px.shift(n)-1>0)
    sig=sig.astype(float); sig[px.rolling(n).mean().isna()]=np.nan
    sig=sig.shift(1).reindex(R.index); r=r.reindex(R.index)
    sw=sig.diff().abs().fillna(0)
    return sig*r+(1-sig)*rf-fee/12-cost*sw, sig, sw
def st(r, m=None):
    if m is not None: r=r[m]
    r=r.dropna(); e=r-rf.reindex(r.index); nav=(1+r).cumprod()
    return dict(cagr=nav.iloc[-1]**(12/len(r))-1, vol=r.std()*np.sqrt(12), sharpe=e.mean()/e.std()*np.sqrt(12),
                maxdd=(nav/nav.cummax()-1).min(), n=len(r))
def win(a,b): return (R.index>=pd.Period(a,'M'))&(R.index<=pd.Period(b,'M'))
FULL=win('2015-08','2026-11'); H1=win('2015-08','2020-12'); H2=win('2021-01','2026-11')
out={}
br=btc.pct_change().reindex(R.index)
bs,sig,sw=sleeve(btc)
# 1 parameter grid
g=[]
for kind in ['sma','mom']:
    for n in [3,4,5,6,7,8,9,10,11,12,14]:
        s,_,w=sleeve(btc,n,kind=kind); bl=0.95*bench+0.05*s
        row=dict(rule=f'{kind}{n}')
        for nm,m in [('full',FULL),('h1',H1),('h2',H2)]:
            row[f'sleeve_sharpe_{nm}']=st(s,m)['sharpe']; row[f'blend_gain_{nm}']=st(bl,m)['sharpe']-st(bench,m)['sharpe']
            row[f'vs_buyhold_{nm}']=st(bl,m)['sharpe']-st(0.95*bench+0.05*br,m)['sharpe']
        row['sleeve_maxdd_full']=st(s,FULL)['maxdd']; row['switches_per_yr']=w[FULL].sum()/FULL.sum()*12
        g.append(row)
out['grid']=g
out['buyhold_full']=st(br,FULL); out['trend10_full']=st(bs,FULL); out['bench_full']=st(bench,FULL)
# 2 sleeve sizes
out['sizes']=[dict(w=w, trend=st((1-w)*bench+w*bs,FULL), buyhold=st((1-w)*bench+w*br,FULL)) for w in [0,0.025,0.05,0.10,0.15,0.20]]
# 3 costs
out['costs']=[dict(cost=c,fee=f,sleeve=st(sleeve(btc,10,c,f)[0],FULL)['sharpe'],
     blend_gain=st(0.95*bench+0.05*sleeve(btc,10,c,f)[0],FULL)['sharpe']-st(bench,FULL)['sharpe'])
     for c in [0.005,0.01,0.02,0.03] for f in [0.0025,0.01]]
# 4 GBP view: convert all to GBP (unhedged), cash approx US T-bill
fx=load('GBPUSD=X',False).reindex(R.index); fxr=fx.pct_change()
tog=lambda r:(1+r)/(1+fxr)-1
out['gbp']=dict(bench=st(tog(bench),FULL), blend_trend=st(0.95*tog(bench)+0.05*tog(bs),FULL),
                blend_buyhold=st(0.95*tog(bench)+0.05*tog(br),FULL), sleeve=st(tog(bs),FULL))
# 5 bootstrap of Sharpe gain
def boot(a,b,m,B=5000,L=6):
    a=(a-rf)[m].values; b=(b-rf)[m].values; T=len(a); d=[]
    for _ in range(B):
        idx=[]; 
        while len(idx)<T:
            s=rng.integers(T); l=rng.geometric(1/L); idx+= [(s+k)%T for k in range(l)]
        idx=np.array(idx[:T]); x,y=a[idx],b[idx]
        d.append(x.mean()/x.std()*np.sqrt(12)-y.mean()/y.std()*np.sqrt(12))
    d=np.array(d); return dict(mean=d.mean(), lo=np.percentile(d,5), hi=np.percentile(d,95), p_le0=(d<=0).mean())
bl=0.95*bench+0.05*bs; bh=0.95*bench+0.05*br
out['boot_trend_vs_bench']=boot(bl,bench,FULL); out['boot_trend_vs_buyhold']=boot(bl,bh,FULL)
# 6 deflated Sharpe of the sleeve, 29 trials
e=(bs-rf)[FULL].dropna(); T=len(e); sr=e.mean()/e.std()
sk,ku=skew(e),kurtosis(e,fisher=False); N=29; gam=0.5772
sd0=np.sqrt(1/T)  # null sd of monthly SR estimate
sr0=sd0*((1-gam)*norm.ppf(1-1/N)+gam*norm.ppf(1-1/(N*np.e)))
psr=lambda bm: norm.cdf((sr-bm)*np.sqrt(T-1)/np.sqrt(1-sk*sr+(ku-1)/4*sr**2))
out['dsr']=dict(sr_annual=sr*np.sqrt(12), skew=sk, kurt=ku, psr0=psr(0), sr0_annual=sr0*np.sqrt(12), dsr=psr(sr0))
eb=(br-rf)[FULL].dropna(); out['buyhold_psr0']=float(norm.cdf((eb.mean()/eb.std())*np.sqrt(len(eb)-1)))
# 7 attribution
inv=sig[FULL]==1
out['attrib']=dict(time_in=float(inv.mean()), btc_ret_when_in=float(br[FULL][inv].mean()*12), btc_ret_when_out=float(br[FULL][~inv].mean()*12),
   months_in=int(inv.sum()), months_out=int((~inv).sum()))
yr=pd.DataFrame({'btc':br,'trend':bs})[FULL]; out['by_year']=((1+yr).groupby(yr.index.year).prod()-1).round(3).to_dict('index')
# 8 risk
s=bs[FULL]; out['worst_months_trend']=s.nsmallest(5).round(3).rename(str).to_dict(); out['worst_months_btc']=br[FULL].nsmallest(5).round(3).rename(str).to_dict()
out['switches_total']=int(sw[FULL].sum())
# whipsaws: invested spells of <=2 months that lost money
spells=[];cur=None
for t,v in sig[FULL].items():
    if v==1 and cur is None: cur=[t,1.0,0]
    if v==1: cur[1]*=1+br[t]; cur[2]+=1
    if v==0 and cur is not None: spells.append(cur); cur=None
if cur: spells.append(cur)
out['spells']=[dict(start=str(a),ret=round(b-1,3),months=c) for a,b,c in spells]
# 9 rolling 36m gain
gain=[]
for i in range(36,FULL.sum()+1):
    m=np.zeros(len(R),bool); idx=np.where(FULL)[0][i-36:i]; m[idx]=True
    gain.append(st(bl,m)['sharpe']-st(bench,m)['sharpe'])
gain=np.array(gain); out['rolling36']=dict(n=len(gain),share_positive=float((gain>0).mean()),min=float(gain.min()),max=float(gain.max()))
gain2=[]
for i in range(36,FULL.sum()+1):
    m=np.zeros(len(R),bool); idx=np.where(FULL)[0][i-36:i]; m[idx]=True
    gain2.append(st(bl,m)['sharpe']-st(bh,m)['sharpe'])
out['rolling36_vs_buyhold_share_positive']=float((np.array(gain2)>0).mean())
# 10 ETH as untouched asset
es,_,_=sleeve(eth); er=eth.pct_change().reindex(R.index); ME=win('2018-11','2026-11')
out['eth']=dict(bench=st(bench,ME), trend=st(0.95*bench+0.05*es,ME), buyhold=st(0.95*bench+0.05*er,ME), sleeve=st(es,ME), eth=st(er,ME))
# 11 daily checks: removed in review (22 Dec). The range=max daily request returns monthly bars, so the old block
# computed nothing. The daily 100/150/200-day check is in review_checks.py using a 10-year daily file.
print(json.dumps(out,indent=1,default=float))
