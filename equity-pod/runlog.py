"""Reproducibility and paper-to-live tracking, added 21 Dec 2026 from the fundamentals gap analysis.

- manifest(): what produced a result (git commit, whether the tree was clean, a hash of each data file, the config, the time),
  written next to every result so any number can be traced and re-run.
- log_targets() / reconcile(): each paper rebalance records the intended trades with the price at decision time; fills are
  added later (paper fills = next close or auction price). reconcile() gives implementation shortfall (Perold 1988) per trade
  and in total, so backtest costs can be checked against what trading would really have cost.
- kill_check(): pre-declared rules that stop the paper pod (frozen before incubation starts).
"""
import datetime as dt,hashlib,json,subprocess
from pathlib import Path
import pandas as pd

HERE=Path(__file__).resolve().parent

def _git(*args):
    try:return subprocess.run(['git',*args],cwd=HERE,capture_output=True,text=True,timeout=10).stdout.strip()
    except Exception:return ''

def file_hash(path,chunk=1<<20):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for b in iter(lambda:f.read(chunk),b''):h.update(b)
    return h.hexdigest()[:16]

def manifest(out_dir,config=None,data_files=(),note=''):
    m={'time_utc':dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'),'commit':_git('rev-parse','--short','HEAD'),
       'tree_clean':(_git('status','--porcelain')=='') if _git('rev-parse','--short','HEAD') else None,'config':config or {},
       'data':{str(Path(f).name):file_hash(f) for f in data_files if Path(f).exists()},'note':note}
    Path(out_dir).mkdir(parents=True,exist_ok=True);(Path(out_dir)/'run_manifest.json').write_text(json.dumps(m,indent=1,default=str))
    return m

COLUMNS=['date','name','side','target_weight','decision_price','fill_price','fill_date','shares','commission']

def log_targets(path,date,targets,prices):
    """Append intended trades: targets is a Series of weight changes by name; prices the decision-time price by name."""
    rows=pd.DataFrame({'date':str(date),'name':targets.index,'side':['buy' if x>0 else 'sell' for x in targets],'target_weight':targets.values,
                       'decision_price':prices.reindex(targets.index).values,'fill_price':pd.NA,'fill_date':pd.NA,'shares':pd.NA,'commission':pd.NA})
    p=Path(path);old=pd.read_csv(p) if p.exists() else pd.DataFrame(columns=COLUMNS)
    pd.concat([old,rows],ignore_index=True)[COLUMNS].to_csv(p,index=False);return rows

def reconcile(log):
    """Implementation shortfall per filled trade, in basis points of the decision price: sign * (fill - decision)/decision
    plus commission. Positive = cost. Returns (per-trade frame, summary)."""
    x=log.dropna(subset=['fill_price','decision_price']).copy()
    if x.empty:return x,{'trades':0}
    sign=x.side.map({'buy':1,'sell':-1});x['slippage_bp']=sign*(x.fill_price-x.decision_price)/x.decision_price*1e4
    notional=(x.shares.astype(float)*x.fill_price).where(x.shares.notna());x['commission_bp']=(x.commission.astype(float)/notional*1e4).fillna(0)
    x['shortfall_bp']=x.slippage_bp+x.commission_bp
    w=x.target_weight.abs();return x,{'trades':len(x),'mean_shortfall_bp':float(x.shortfall_bp.mean()),
                                       'weighted_shortfall_bp':float((x.shortfall_bp*w).sum()/w.sum()) if w.sum() else 0.}

KILL_RULES={'drawdown':.15,'months_below_backtest_band':6,'shortfall_bp_over_model':25}

def kill_check(paper_returns,backtest_mean,backtest_sd,shortfall_bp=None,model_cost_bp=None,rules=KILL_RULES):
    """Stop the paper pod if: drawdown passes the limit; or live returns sit below backtest mean - 1 sd/sqrt(n) for
    `months_below_backtest_band` months running; or measured shortfall exceeds the cost model by the margin."""
    r=pd.Series(paper_returns,dtype=float);nav=pd.concat([pd.Series([1.]),(1+r).cumprod()],ignore_index=True);dd=float(1-(nav/nav.cummax()).min())
    reasons=[]
    if dd>=rules['drawdown']:reasons.append(f'drawdown {dd:.1%}')
    run=0;worst=0
    for k in range(1,len(r)+1):
        avg=r.iloc[:k].mean();run=run+1 if avg<backtest_mean-backtest_sd/k**.5 else 0;worst=max(worst,run)
    if worst>=rules['months_below_backtest_band']:reasons.append(f'{worst} months below the backtest band')
    if shortfall_bp is not None and model_cost_bp is not None and shortfall_bp-model_cost_bp>rules['shortfall_bp_over_model']:
        reasons.append(f'costs {shortfall_bp-model_cost_bp:.0f}bp above the model')
    return {'stop':bool(reasons),'reasons':reasons,'drawdown':dd}
