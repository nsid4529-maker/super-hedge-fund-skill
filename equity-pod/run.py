"""Run the bond and equity pods, alone and together, with and without the discipline rules."""
import json,sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from book import np,pd,simulate
import bond,equity,fetch_equity
ROOT=HERE.parent;STOP={'bond':.10,'bond like-for-like':.10,'equity':.20}
number=lambda i:i.year*12+i.month
def ym(text):y,m=text.split('-');return int(y)*12+int(m)
# First and last month of returns. The bond file ends in November 2025.
PERIODS={'2021-22':('2021-02','2022-12'),'2023-Nov 2025':('2023-01','2025-11'),'2023-Nov 2026':('2023-01','2026-11'),'2008-Nov 2025':('2008-01','2025-11')}
START={'bond':'2008-01','bond like-for-like':'2008-01','equity':'2021-02'}

def monthly(daily):return (1+daily).groupby(number(daily.index)).prod()-1
def cash_returns():return monthly(pd.read_parquet(ROOT/'equity_outperformance/data/cash_returns.parquet').cash_return)
def sp500():
    """S&P 500 total return in pounds, from the SPY fund."""
    x=pd.read_parquet(ROOT/'data/references.parquet')[['SP500_ETF_USD','USD_IN_GBP']].dropna().prod(axis=1)
    m=x.groupby(number(x.index)).last();return m.pct_change().dropna()

def run(job):
    pod,rules=job;cash=cash_returns()
    # The like-for-like design was added after seeing the first bond results, so treat its numbers with more caution.
    if pod!='equity':d=bond.prepare(pd.read_parquet(HERE/'data/bonds.parquet'),like_for_like=pod!='bond')
    else:d=equity.prepare(pd.read_parquet(fetch_equity.DATA/'adjusted.parquet'),fetch_equity.members(),cash)
    last=int(d.month.max());start=ym(START[pod]);out={}
    # Each period starts fresh, so an old loss or stop does not leak into a later test.
    for p,(a,b) in PERIODS.items():
        if ym(a)<start or ym(b)>last:continue
        f,_,ep=simulate(d,cash,ym(a),ym(b),stop=STOP[pod] if rules else None);out[p]=(f,ep)
        if p=='2023-Nov 2025':out[p+' double costs']=(simulate(d,cash,ym(a),ym(b),cost_multiplier=2.,stop=STOP[pod] if rules else None)[0],None)
    return job,out

def stats(r,cash,sp):
    n=len(r);nav=np.r_[1,(1+r).cumprod()];x=r-cash.loc[r.index]
    return {'months':n,'cagr':nav[-1]**(12/n)-1,'vol':r.std()*12**.5,'sharpe':x.mean()/x.std()*12**.5 if x.std()>0 else 0.,'max_drawdown':(nav/np.maximum.accumulate(nav)-1).min(),
            'worst_month':r.min(),'corr_sp500':r.corr(sp.loc[r.index])}

def trades(ep):
    done=ep[ep.reason!='still open'];win=done[done.pnl>0];lose=done[done.pnl<=0]
    return {'positions_closed':len(done),'hit_rate':len(win)/max(1,len(done)),'payoff_ratio':win.pnl.mean()/-lose.pnl.mean() if len(win) and len(lose) else None,'position_stops':int((done.reason=='position stop').sum())}

def main():
    with ProcessPoolExecutor(4) as pool:got=dict(pool.map(run,[(p,r) for p in STOP for r in (False,True)]))
    cash=cash_returns();sp=sp500();rows=[];series={};out=HERE/'results';out.mkdir(exist_ok=True)
    for (pod,rules),runs in got.items():
        for p,(f,ep) in runs.items():
            key=f'{pod}{" + rules" if rules else ""}';series[f'{key}|{p}']=f['return']
            rows.append({'pod':key,'period':p,**stats(f['return'],cash,sp),**({} if ep is None else trades(ep)),'long':f.long.mean(),'short':f.short.mean(),'names_long':f.names_long.mean(),'names_short':f.names_short.mean(),
                         **{k:f[k].mean()*12 for k in ['position_pnl','long_pnl','trading_cost','borrow','financing','turnover']},'no_next_price':f.no_next_price.mean(),'months_cut':int((f.cut<1).sum()),'months_stopped':int(f.stopped.sum())})
            if ep is not None:ep.assign(closed_month=[f'{(c-1)//12}-{(c-1)%12+1:02}' for c in ep.closed]).to_csv(out/f'positions_{pod.replace(' ','_')}{"_rules" if rules else ""}_{p.replace(" ","_")}.csv',index=False)
    for first in ('bond','bond like-for-like'):
        for rules in ('',' + rules'):
            for p in ('2021-22','2023-Nov 2025','2023-Nov 2025 double costs'):
                x,y=series[f'{first}{rules}|{p}'],series[f'equity{rules}|{p}'];key=f'{first} & equity{rules}'
                r=(x+y)/2;series[f'{key}|{p}']=r  # half the money each, reset monthly
                rows.append({'pod':key,'period':p,**stats(r,cash,sp),'pod_correlation':x.corr(y)})
    for p,(a,b) in PERIODS.items():rows.append({'pod':'S&P 500','period':p,**stats(sp.loc[ym(a):ym(b)],cash,sp)})
    table=pd.DataFrame(rows);(out/'summary.json').write_text(json.dumps([{k:v for k,v in r.items() if v==v} for r in table.to_dict('records')],indent=2,default=float))
    pd.DataFrame(series).to_csv(out/'monthly_returns.csv')
    pd.set_option('display.width',260,'display.max_columns',40,'display.max_rows',99);print(table.sort_values(['period','pod']).round(3).to_string())
if __name__=='__main__':main()
