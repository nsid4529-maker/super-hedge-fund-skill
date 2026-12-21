"""Equity pod with value, quality and short-squeeze protection, added one step at a time."""
import json
from concurrent.futures import ProcessPoolExecutor
from run import HERE,PERIODS,STOP,cash_returns,np,pd,simulate,sp500,stats,trades,ym
import equity,fetch_equity,fundamentals,squeeze
DATA=fetch_equity.DATA;FOUR=equity.SIGNALS
CASES={'1 first version':dict(extra=False),
       '2 same signals, crowded shorts cost more':dict(signals=FOUR[:2]),
       '3 add value and quality':dict(signals=FOUR),
       '4 add squeeze protection':dict(signals=FOUR,avoid_squeezes=True),
       '5 add discipline rules':dict(signals=FOUR,avoid_squeezes=True,rules=True)}
SHOWN=['2021-22','2023-Nov 2025','2023-Nov 2026']

def extras():
    f=fundamentals.score(pd.read_parquet(DATA/'fundamentals.parquet'))
    return f.merge(squeeze.flags(pd.read_parquet(DATA/'squeeze.parquet')),on=['name','month'],how='left',validate='one_to_one')

def panel(extra=True,rules=False,**options):
    return equity.prepare(pd.read_parquet(DATA/'adjusted.parquet'),fetch_equity.members(),cash_returns(),extra=extras() if extra else None,**options)

def run(name):
    d=panel(**CASES[name]);cash=cash_returns();stop=STOP['equity'] if CASES[name].get('rules') else None;out={}
    for p in SHOWN:
        a,b=map(ym,PERIODS[p]);f,books,ep=simulate(d,cash,a,b,stop=stop);twice=simulate(d,cash,a,b,stop=stop,cost_multiplier=2.)[0]
        out[p]=(f,ep,twice['return'],d[d.month.between(a-1,b-1)].groupby('month')['rank'].count().mean())
    return name,out

def squeeze_study():
    """Do crowded, hard-to-borrow stocks rise? Next-month return against the average stock that month."""
    d=panel(signals=FOUR).merge(extras()[['name','month','short_of_float','days_to_cover','float_fraction']],on=['name','month'],how='left')
    after=d[['name','month','excess']].assign(month=d.month-1).rename(columns={'excess':'next'})
    d=d[d['rank'].notna()&d.month.between(ym('2021-01'),ym('2026-10'))].merge(after,on=['name','month']);d['next']-=d.groupby('month').next.transform('mean')
    d['rose']=d.excess>.10
    groups={'shorted over 10% of float':d.short_of_float>.10,'shorted over 10%, and rose over 10% last month':(d.short_of_float>.10)&d.rose,'shorted under 10%':d.short_of_float<=.10,
            'under half the shares trade freely':d.float_fraction<.5,'over 8 days to cover':d.days_to_cover>8,'any squeeze flag, among worst-ranked fifth':(d['rank']<=.2)&squeeze.flags(d).no_short,'no squeeze flag, among worst-ranked fifth':(d['rank']<=.2)&~squeeze.flags(d).no_short}
    rows=[]
    for k,m in groups.items():
        x=d[m];by=x.groupby('month').next.mean();rows.append({'group':k,'stock_months':len(x),'per_month':len(x)/d.month.nunique(),'next_month_vs_average':by.mean(),'t':by.mean()/by.std()*len(by)**.5,'share_up_20pct':(x.next>.2).mean(),'worst_for_a_short':x.next.max()})
    return pd.DataFrame(rows)

def main():
    with ProcessPoolExecutor(5) as pool:got=dict(pool.map(run,CASES))
    cash,sp=cash_returns(),sp500();rows=[];series={};out=HERE/'results_fundamentals';out.mkdir(exist_ok=True)
    for name,runs in got.items():
        for p,(f,ep,twice,names) in runs.items():
            series[f'{name}|{p}']=f['return']
            rows.append({'case':name,'period':p,**stats(f['return'],cash,sp),**trades(ep),'cagr_double_costs':stats(twice,cash,sp)['cagr'],'names_ranked':names,'long':f.long.mean(),'short':f.short.mean(),'names_long':f.names_long.mean(),'names_short':f.names_short.mean(),
                         **{k:f[k].mean()*12 for k in ['position_pnl','long_pnl','trading_cost','borrow','financing','turnover']},'months_stopped':int(f.stopped.sum())})
            ep.assign(closed_month=[f'{(c-1)//12}-{(c-1)%12+1:02}' for c in ep.closed]).to_csv(out/f'positions_{name.split()[0]}_{p.replace(" ","_")}.csv',index=False)
    for p in SHOWN:
        a,b=map(ym,PERIODS[p])
        for k,r in (('S&P 500',sp),('cash',cash)):rows.append({'case':k,'period':p,**stats(r.loc[a:b],cash,sp)})
    table=pd.DataFrame(rows);study=squeeze_study()
    (out/'summary.json').write_text(json.dumps([{k:v for k,v in r.items() if v==v} for r in table.to_dict('records')],indent=2,default=float))
    pd.DataFrame(series).to_csv(out/'monthly_returns.csv');study.to_csv(out/'squeeze_study.csv',index=False)
    pd.set_option('display.width',300,'display.max_columns',40);print(table.sort_values(['period','case']).round(3).to_string());print(study.round(4).to_string())
if __name__=='__main__':main()
