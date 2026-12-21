"""E5b and E7 (pre-registered 21 Dec 2026, round 3). Net share issuance on NEW earlier data (SEC dei share counts + Yahoo prices)."""
import sys,json,glob
sys.path.insert(0,'/tmp/t212/pods')
import numpy as np,pandas as pd
from run import cash_returns,simulate,stats,sp500,ym
import fetch_equity as fe,quant as q
cash=cash_returns();rows=fe.members()
adj={};close={};splits={}
for f in glob.glob('/tmp/e5b/raw/*.json'):
    t=f.split('/')[-1][:-5]
    try:c=json.load(open(f))['chart']['result'][0]
    except Exception:continue
    if 'timestamp' not in c or 'adjclose' not in c['indicators']:continue
    idx=pd.to_datetime(c['timestamp'],unit='s',utc=True).tz_convert('America/New_York').tz_localize(None).normalize()
    adj[t]=pd.Series(c['indicators']['adjclose'][0]['adjclose'],index=idx,dtype=float)
    close[t]=pd.Series(c['indicators']['quote'][0]['close'],index=idx,dtype=float)
    splits[t]=[(pd.Timestamp(v['date'],unit='s'),v['numerator']/v['denominator']) for v in c.get('events',{}).get('splits',{}).values()]
inv={v:k for k,v in fe.RENAMED.items()}  # current symbol -> old member symbol (one of them)
def member_name(t):
    t=t.replace('-','.');return t
prices=pd.DataFrame({k:v[~v.index.duplicated()] for k,v in adj.items()}).sort_index()
closes=pd.DataFrame({k:v[~v.index.duplicated()] for k,v in close.items()}).sort_index()
# map member symbols to downloaded symbols
alias={}
for old in set().union(*[s for d,s in rows]):
    sym=fe.RENAMED.get(old,old).replace('.','-')
    if sym not in prices:continue
    since=min(d for d,s in rows if old in s);first=prices[sym].first_valid_index()
    if first is None or first>max(since,pd.Timestamp('2009-12-01'))+pd.Timedelta(days=45):continue  # symbol later reused by another company
    alias[old]=sym
m=json.load(open('/tmp/e5b/match.json'))['match'];sec=pd.read_parquet('/tmp/e5b/sec.parquet')
ends=prices[prices.SPY.notna()].groupby(prices[prices.SPY.notna()].index.to_period('M')).tail(1).index
shares={}
for t,cik in m.items():
    s=sec[sec.cik==cik].sort_values('end')
    if s.empty or t not in prices:continue
    fac=np.array([np.prod([r for d,r in splits.get(t,[]) if d>e]) for e in s.end])
    s=s.assign(adj=s.shares*fac,known=s.end+pd.Timedelta(days=45))
    vals=[];stamps=[]
    for e in ends:
        k=s[s.known<=e]
        if k.empty or (e-k.end.iloc[-1]).days>270:vals.append(np.nan)
        else:vals.append(k.adj.iloc[-1])
    shares[t]=pd.Series(vals,index=ends)
sh=pd.DataFrame(shares)
cap=sh*closes.reindex(ends)[sh.columns]  # split-adjusted shares x split-adjusted close
bad=[t for t in sh if not (1e9<=cap[t].median()<=4e12)] if len(sh) else []
sh=sh.drop(columns=bad);sh.index=[e.year*12+e.month for e in ends]
issuance=(-np.log(sh/sh.shift(12))).replace([np.inf,-np.inf],np.nan)
print('tickers with prices',prices.shape[1],'matched',len(m),'with shares',len(shares),'dropped by cap check',len(bad),flush=True)

def prepare():
    p=prices[prices.SPY.notna()];daily=p.pct_change(fill_method=None);market=daily.SPY
    close_m=p.loc[ends];out=[];cov=[]
    for k in range(1,len(ends)):
        t=ends[k];month=t.year*12+t.month
        frame=pd.DataFrame({'excess':close_m.iloc[k]/close_m.iloc[k-1]-1-cash.loc[month]});frame['rank']=np.nan;frame['risk']=np.nan
        if k>=12:
            past=daily.loc[:t].iloc[-253:-1];full=past.notna().sum()>=240
            mk=market[past.index];beta=(past-past.mean()).mul(mk-mk.mean(),axis=0).mean()/mk.var(ddof=0)
            member={alias[x] for x in next(s for d,s in reversed(rows) if d<=t) if x in alias}
            iss=issuance.loc[month].reindex(frame.index) if month in issuance.index else pd.Series(np.nan,frame.index)
            ok=full&frame.excess.notna()&frame.index.isin(list(member))&(beta>.1)&iss.notna()
            frame['rank']=iss[ok].rank(pct=True);frame['risk']=beta
            cov.append((month,len(member),int(ok.sum())))
        out.append(frame[frame.excess.notna()].assign(month=month).rename_axis('name').reset_index())
    d=pd.concat(out,ignore_index=True);d['no_short']=False;d['borrow_rate']=np.nan;d['bucket']='US';d['half_spread']=.0005
    return d[d.name!='SPY'],pd.DataFrame(cov,columns=['month','members','ranked'])
d,cov=prepare()
first=int(cov[cov.ranked>=100].month.min())
print('coverage',cov.set_index('month').iloc[::12].to_string(),flush=True)
res={}
start=first+24+1;end=ym('2020-12')
fr,_,_=simulate(d,cash,start,end);r=fr['return'];x=r-cash.loc[r.index]
res['E5b']={**stats(r,cash,sp500()),'t':x.mean()/x.std()*len(x)**.5,'dsr_27':q.dsr(x.values,27),'start':start,'end':end,'names_ranked':float(cov[cov.month.between(start-1,end-1)].ranked.mean()),'members':float(cov[cov.month.between(start-1,end-1)].members.mean())}
# E7: long-only tilt = equal-weight top fifth by low issuance minus SPY, 0.1% per trade
def tilt(d,a,b):
    out=[];prev=set()
    for mth in range(a-1,b):
        now=d[d.month==mth].dropna(subset=['rank']);nxt=d[d.month==mth+1].set_index('name').excess
        top=set(now[now['rank']>=.8].name)
        if not top:continue
        turn=len(top^prev)/max(len(top),1);prev=top
        spy=float(nxt.get('SPY',np.nan)) if 'SPY' in nxt else np.nan
        out.append((mth+1,float(nxt.reindex(list(top)).mean()),turn*.001))
    return pd.DataFrame(out,columns=['month','top','cost']).set_index('month')
spy_m=prices.SPY.loc[ends];spy_r=(spy_m/spy_m.shift(1)-1);spy_r.index=[e.year*12+e.month for e in ends]
dd=d.copy()
t7=tilt(dd,start,end);act=t7.top+cash.loc[t7.index]-spy_r.loc[t7.index]-t7.cost
res['E7 new period']={'months':len(act),'active_a_year':act.mean()*12,'tracking_error':act.std()*12**.5,'info_ratio':act.mean()/act.std()*12**.5,'t':act.mean()/act.std()*len(act)**.5,'dsr_27':q.dsr(act.values,27)}
json.dump({'res':res,'coverage':cov.to_dict('list'),'active_E7':act.to_dict()},open('/tmp/e5b/e5b.json','w'),indent=1,default=float)
print(pd.DataFrame(res).T.round(3).to_string())
# diagnostics: raw quintile spread by year (no sizing, no costs)
iss_vals=issuance.stack();print('issuance pctiles',iss_vals.quantile([.05,.25,.5,.75,.95]).round(3).to_dict())
dd=d.dropna(subset=['rank']).copy();dd['q']=(dd['rank']*5).clip(upper=4.999).astype(int)
nx=d[['name','month','excess']].copy();nx['month']-=1
z=dd[['name','month','q']].merge(nx,on=['name','month'])
spread=z.groupby(['month','q']).excess.mean().unstack();ls=spread[4]-spread[0]
print('raw top-minus-bottom fifth a year by calendar year:');print((ls.groupby((ls.index-1)//12).mean()*12).round(3).to_dict())
x=ls.loc[start-1:end-1];print('raw L/S',round(x.mean()*12,4),'t',round(x.mean()/x.std()*len(x)**.5,2))
