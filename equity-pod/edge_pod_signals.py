"""Edge search, pre-registered 21 Dec 2026 (see results_edges/PREREGISTRATION.md). E3-E6: residual momentum and net share issuance in the S&P 500 pod. Pre-registered."""
import json
from run import HERE,cash_returns,np,pd,simulate,sp500,ym,stats
import equity,fetch_equity,run_equity,quant as q
prices=pd.read_parquet(fetch_equity.DATA/'adjusted.parquet');rows=fetch_equity.members();cash=cash_returns()
ext=run_equity.extras()
f=pd.read_parquet(fetch_equity.DATA/'fundamentals.parquet')

def prepare(signals):
    p=prices[prices.SPY.notna()];daily=p.pct_change(fill_method=None);market=daily.SPY
    ends=p.groupby(p.index.to_period('M')).tail(1).index;close=p.loc[ends];out=[]
    # split-adjusted share count = cap / the adjusted close the cap was computed from (day before month end)
    prev=p.shift(1).loc[ends];prev.index=[t.year*12+t.month for t in ends]
    sh=f.assign(px=[prev.at[m,n] if n in prev.columns and m in prev.index else np.nan for n,m in zip(f.name,f.month)])
    sh['shares']=sh.cap/sh.px;sh=sh.pivot_table(index='month',columns='name',values='shares')
    issuance=-np.log(sh/sh.shift(12))  # low issuance ranks best
    for k in range(1,len(ends)):
        t=ends[k];month=t.year*12+t.month
        frame=pd.DataFrame({'excess':close.iloc[k]/close.iloc[k-1]-1-cash.loc[month]});frame['rank']=np.nan;frame['risk']=np.nan
        if k>=12:
            past=daily.loc[:t].iloc[-253:-1];full=past.notna().sum()>=240
            mk=market[past.index];beta=(past-past.mean()).mul(mk-mk.mean(),axis=0).mean()/mk.var(ddof=0)
            mom=close.iloc[k-1]/close.iloc[k-12]-1
            member=next(s for d,s in reversed(rows) if d<=t)
            ok=full&mom.notna()&frame.excess.notna()&frame.index.isin(list(member))&(beta>.1)
            # residual momentum: residuals of daily returns on SPY over the window, skipping the last month
            resid=past-np.outer(mk.values,beta.values)-((past.mean()-beta*mk.mean()).values)
            r12=resid.iloc[:-21];resmom=r12.sum()/r12.std()
            x=ext[ext.month==month].set_index('name')
            parts={'momentum':mom,'low_vol':-past.std(),'value':x.value.reindex(frame.index),'quality':x.quality.reindex(frame.index),
                   'resmom':resmom,'issuance':issuance.loc[month].reindex(frame.index) if month in issuance.index else pd.Series(np.nan,frame.index)}
            for s in signals:ok&=parts[s].notna()
            frame['borrow_rate']=x.borrow_rate.reindex(frame.index);frame['no_short']=x.no_short.reindex(frame.index).eq(True)
            frame['rank']=sum(parts[s][ok].rank(pct=True) for s in signals).rank(pct=True);frame['risk']=beta
        out.append(frame[frame.excess.notna()].assign(month=month).rename_axis('name').reset_index())
    d=pd.concat(out,ignore_index=True);d['no_short']=d.no_short.eq(True);d['bucket']='US';d['half_spread']=.0005
    return d[d.name!='SPY']

CASES={'base (current pod)':['momentum','low_vol','value','quality'],'E3 residual momentum swap':['resmom','low_vol','value','quality'],
       'E4 add net issuance':['momentum','low_vol','value','quality','issuance'],'E5 net issuance alone':['issuance'],'E6 residual momentum alone':['resmom']}
PER={'2021-22':('2021-02','2022-12'),'2023-Nov 2026':('2023-01','2026-11'),'whole':('2021-02','2026-11')}
(HERE/'results_edges').mkdir(exist_ok=True);res={};series={}

for name,sig in CASES.items():
    d=prepare(sig)
    for p,(a,b) in PER.items():
        fr,_,_=simulate(d,cash,ym(a),ym(b));r=fr['return'];x=r-cash.loc[r.index]
        res[f'{name}|{p}']={**stats(r,cash,sp500()),'t':x.mean()/x.std()*len(x)**.5,'names_ranked':float(d[d.month.between(ym(a)-1,ym(b)-1)].groupby('month')['rank'].count().mean())}
        series[f'{name}|{p}']=x
    res[f'{name}|whole']['dsr_20']=q.dsr(series[f'{name}|whole'].values,20)
    print(name,{p:round(res[f'{name}|{p}']['sharpe'],2) for p in PER},flush=True)
for name in list(CASES)[1:3]:
    for p in PER:
        g=series[f'{name}|{p}']-series[f'base (current pod)|{p}'];res[f'{name}|{p}']['t_vs_base']=g.mean()/g.std()*len(g)**.5;res[f'{name}|{p}']['gap_vs_base_a_year']=g.mean()*12
json.dump(res,open(HERE/'results_edges/pod_signals.json','w'),indent=1,default=float)
print(pd.DataFrame(res).T[['cagr','sharpe','t','max_drawdown']+[c for c in ['t_vs_base','gap_vs_base_a_year','dsr_20','names_ranked'] if c in pd.DataFrame(res).T]].round(3).to_string())
