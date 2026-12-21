"""Fundamentals-gap checks on the frozen pod (21 Dec 2026). Measures only: no rule is changed and nothing here is a new trial.

1. Data gates on every input file and on the price table.
2. Signal strength: monthly information coefficient of each signal and of the composite, and what the fundamental law says
   the pod could earn before costs.
3. Data snooping across the five pod versions tried (base, E3-E6): Reality Check, SPA and probability of backtest overfitting.
4. Do the stop rules have a reason to work? (autocorrelation, Kaminski and Lo)
5. Realistic broker costs: the frozen pod with Interactive Brokers' per-order minimum at three account sizes.

    python3 -B gap_report.py   -> results_gaps/report.md, summary.json, run_manifest.json
"""
import json
from run import HERE,cash_returns,np,pd,simulate,ym,stats,sp500
import book,dataqa,diagnostics as dg,fetch_equity,runlog

src=(HERE/'edge_pod_signals.py').read_text().split('CASES=')[0];g={'__name__':'gap_report','__file__':str(HERE/'edge_pod_signals.py')};exec(src,g)
prepare=g['prepare'];OUT=HERE/'results_gaps';OUT.mkdir(exist_ok=True)
files=[fetch_equity.DATA/'adjusted.parquet',fetch_equity.DATA/'fundamentals.parquet',fetch_equity.DATA/'squeeze.parquet']
res={}

# 1. data gates
probs=dataqa.gate(files,g['prices'].loc['2017':])
res['data_gates']={'files_checked':len(files),'names':int(g['prices'].shape[1]),'names_with_price_issues':int(probs.name.nunique()),
                   'issues':probs.groupby('issue')['name'].count().to_dict()}

# 2. information coefficients
SIGNALS={'momentum':['momentum'],'low_vol':['low_vol'],'value':['value'],'quality':['quality'],'issuance':['issuance'],'composite (current pod)':['momentum','low_vol','value','quality']}
cash=cash_returns();A,B=ym('2021-02'),ym('2026-11');res['ic']={};panels={}
for name,sig in SIGNALS.items():
    d=prepare(sig);panels[name]=d;ic=dg.information_coefficient(d[d.month.between(A-1,B-1)])
    res['ic'][name]=dg.ic_summary(ic,breadth=20,transfer=.5,yearly_cost=.015,vol=.10)
    print(name,{k:round(v,3) for k,v in res['ic'][name].items()},flush=True)

# 3. data snooping across pod versions (whole period, excess of cash)
CASES={'base':['momentum','low_vol','value','quality'],'E3':['resmom','low_vol','value','quality'],'E4':['momentum','low_vol','value','quality','issuance'],
       'E5':['issuance'],'E6':['resmom']}
series={}
for name,sig in CASES.items():
    d=panels.get('composite (current pod)') if name=='base' else prepare(sig)
    fr,_,_=simulate(d,cash,A,B);series[name]=fr['return']-cash.loc[fr.index]
X=pd.DataFrame(series).dropna()
res['snooping']={**dg.reality_check(X.values,reps=2000),'pbo':dg.pbo(X.values,groups=10)['pbo'],'strategies':list(X.columns),'months':len(X)}
res['snooping']['best_name']=X.columns[res['snooping']['best']]

# 4. stops
res['stops']=dg.stop_check(series['base'].values)

# 5. broker minimums
base_fr,_,_=simulate(panels['composite (current pod)'],cash,A,B);res['broker']={'none':{'sharpe':stats(base_fr['return'],cash,sp500())['sharpe'],'cost_a_year':float(base_fr.trading_cost.mean()*12)}}
for cap in (30_000,50_000,100_000):
    fr,_,_=simulate(panels['composite (current pod)'],cash,A,B,config={**book.CONFIG,'broker':{'capital':cap}})
    res['broker'][f'GBP {cap:,}']={'sharpe':stats(fr['return'],cash,sp500())['sharpe'],'cost_a_year':float(fr.trading_cost.mean()*12)}

json.dump(res,open(OUT/'summary.json','w'),indent=1,default=float)
runlog.manifest(OUT,book.CONFIG,files,'gap_report: measurement only, frozen pod')
L=['# Fundamentals-gap checks on the frozen pod','',f"Period Feb 2021 - Nov 2026. Data gates: {res['data_gates']['names_with_price_issues']} of {res['data_gates']['names']} names flagged ({res['data_gates']['issues']}).",'',
   '## Signal strength (monthly information coefficient vs next month)','','| Signal | Mean IC | t | Share of months > 0 | Gross IR (fundamental law, 20 bets, TC 0.5) | IC needed to pay 1.5% costs |','|---|---|---|---|---|---|']
for k,v in res['ic'].items():L.append(f"| {k} | {v['mean_ic']:.3f} | {v['t']:.2f} | {v['share_positive']:.0%} | {v['gross_ir_fundamental_law']:.2f} | {v['break_even_ic']:.3f} |")
s=res['snooping'];L+=['','## Data snooping across the five pod versions',f"Best: {s['best_name']} (t {s['best_t']:.2f}). Reality Check p = {s['rc_p']:.2f}; SPA p = {s['spa_p']:.2f}; probability of backtest overfitting = {s['pbo']:.0%}.",'',
   '## Stop rules',f"First-order autocorrelation of monthly pod returns {res['stops']['autocorr'][0]:+.2f} (se {res['stops']['se']:.2f}). Stops supported: {res['stops']['stops_supported']}.",'',
   '## Interactive Brokers per-order minimum','','| Account | Sharpe | Trading cost a year |','|---|---|---|']
for k,v in res['broker'].items():L.append(f"| {k} | {v['sharpe']:.2f} | {v['cost_a_year']:.2%} |")
(OUT/'report.md').write_text('\n'.join(L)+'\n');print('\n'.join(L))
