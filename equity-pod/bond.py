"""Bond pod: signals for individual US corporate bonds.

Signals on row t are seen before the month-end trade price of t, and earn the return on row t+1.
"""
from book import np,pd

COLUMNS=['cusip','issuer_cusip','date','ret_type','ret_vw','tret','cs','md_dur','tmat','fce_val','144a','country','spc_rat','val_ipr','spd_rel']
CONFIG={'min_face_thousands':300_000,'max_spread':.10}

def prepare(panel,config=CONFIG,like_for_like=False):
    """Add the credit return, signals and eligibility. Every input is known at the row's own month end."""
    d=panel.sort_values(['cusip','date']).reset_index(drop=True)
    if d.duplicated(['cusip','date']).any():raise ValueError('Duplicate bond months')
    d['name']=d.cusip
    d['month']=d.date.dt.year*12+d.date.dt.month
    d['excess']=d.ret_vw-d.tret
    d['risk']=d.md_dur*d.cs
    d['half_spread']=d.spd_rel/2
    d['bucket']=np.where(d.spc_rat<=10,'IG','HY')
    by=d.groupby('cusip');log=np.log1p(d.excess.clip(lower=-.99))
    # Six-month momentum that skips the latest month; a gap in the bond's history voids it.
    d['mom']=sum(log.groupby(d.cusip).shift(k) for k in range(1,6)).where(d.month-by.month.shift(5)==5)
    ok=(d.ret_type=='standard')&(d['144a']==0)&(d.country=='USA')&d.spc_rat.notna()&(d.fce_val>=config['min_face_thousands'])&d.tmat.between(1,15)&d.cs.between(.0005,config['max_spread'])&(d.md_dur>0)
    d['eligible']=ok&d[['excess','mom','val_ipr']].notna().all(axis=1)
    live=d[d.eligible].sort_values(['fce_val','cusip'],ascending=[False,True]).drop_duplicates(['date','issuer_cusip'])
    # The second design compares each bond only with bonds of similar risk, so neither side is loaded with safe or risky names.
    groups=['date','bucket']
    if like_for_like:
        live['risk_group']=np.ceil(live.groupby(groups).risk.rank(pct=True)*5);groups=groups+['risk_group']
    live=live.assign(**{k:live.groupby(groups)[c].rank(pct=True) for k,c in [('r_carry','cs'),('r_value','val_ipr'),('r_mom','mom')]})
    live['score']=live[['r_carry','r_value','r_mom']].mean(axis=1)
    live['rank']=live.groupby(groups).score.rank(pct=True)
    d['rank']=live['rank']
    return d
