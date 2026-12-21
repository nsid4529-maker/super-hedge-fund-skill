"""Research-process checks added from the fundamentals gap analysis (21 Dec 2026). Measure, don't change, the pod.

- Signal strength: information coefficient (IC), its t-stat, and the fundamental law of active management
  IR ~ TC * IC * sqrt(breadth) (Grinold 1989; Clarke, de Silva and Thorley 2002), with the break-even IC that costs allow.
- Data snooping across all strategies tried: White's (2000) Reality Check and Hansen's (2005) SPA test (consistent version),
  both with the Politis-Romano stationary bootstrap; probability of backtest overfitting by combinatorially symmetric
  cross-validation (Bailey, Borwein, Lopez de Prado and Zhu 2017).
- Factor attribution: alpha and loadings against any factor returns (HAC t-stats from quant.ols_hac).
- Do stops help? Kaminski and Lo (2014): a stop-loss only adds value when returns are positively autocorrelated.
- Momentum crash protection: Barroso and Santa-Clara (2015) scale momentum by its own recent volatility.
- Capacity: net Sharpe as capital grows, using square-root impact.

Plain numpy; no scipy.
"""
import itertools,math
from statistics import NormalDist
import numpy as np,pandas as pd
import quant as q

N=NormalDist()

# --- signal strength -------------------------------------------------------------------------------------------------
def information_coefficient(d,score='rank',outcome='excess'):
    """Monthly Spearman correlation between a score formed at month t and the outcome on row t+1, for the same names.
    d: rows of month, name, score, outcome (the pod's panel). Returns a Series of ICs by month."""
    nxt=d[['name','month',outcome]].copy();nxt['month']-=1
    x=d[['name','month',score]].dropna().merge(nxt,on=['name','month']).dropna()
    def ic(g):
        if len(g)<10:return np.nan
        return g[score].rank().corr(g[outcome].rank())
    return x.groupby('month').apply(ic).dropna()

def ic_summary(ics,breadth=None,transfer=.5,yearly_cost=None,vol=.10):
    """Mean IC, its t-stat, IC information ratio, and the fundamental-law gross IR = TC*IC*sqrt(12*breadth) a year.
    breadth: independent bets a month. yearly_cost (share of capital) gives the IC needed just to pay costs at `vol`."""
    ics=np.asarray(ics,float);m=ics.mean();sd=ics.std(ddof=1);out={'months':len(ics),'mean_ic':float(m),'t':float(m/sd*math.sqrt(len(ics))),
        'ic_ir_yearly':float(m/sd*math.sqrt(12)),'share_positive':float((ics>0).mean())}
    if breadth:
        out['gross_ir_fundamental_law']=float(transfer*m*math.sqrt(12*breadth))
        if yearly_cost is not None:out['break_even_ic']=float(yearly_cost/vol/(transfer*math.sqrt(12*breadth)))
    return out

# --- data snooping across trials ---------------------------------------------------------------------------------------
def stationary_bootstrap_indices(n,mean_block,rng):
    """Politis and Romano (1994): blocks of geometric length with the given mean, wrapping around the end."""
    idx=np.empty(n,int);i=rng.integers(n);p=1/mean_block
    for t in range(n):
        idx[t]=i;i=rng.integers(n) if rng.random()<p else (i+1)%n
    return idx

def reality_check(losses_or_excess,reps=2000,mean_block=6,seed=0):
    """White's Reality Check and Hansen's consistent SPA p-values for H0: no strategy beats the benchmark.
    Input: T x K array of each strategy's return minus the benchmark (positive = better). Uses all K strategies tried,
    so correlated trials are handled properly, unlike a trial count. Returns {'rc_p','spa_p','best'}."""
    x=np.asarray(losses_or_excess,float);T,K=x.shape;rng=np.random.default_rng(seed);m=x.mean(0)
    # HAC-free scale: bootstrap sd of each mean
    boot=np.empty((reps,K))
    for b in range(reps):boot[b]=x[stationary_bootstrap_indices(T,mean_block,rng)].mean(0)
    sd=np.maximum(boot.std(0,ddof=1),1e-12)
    rc_stat=math.sqrt(T)*m.max();rc_null=math.sqrt(T)*(boot-m).max(1)
    tstat=(m/sd).max();thresh=-np.sqrt(2*np.log(np.log(T)))  # Hansen's consistent re-centring
    mu_c=np.where(m/sd<=thresh,m,0.)  # keep only clearly bad strategies' means (Hansen 2005)
    spa_null=((boot-m+mu_c)/sd).max(1)
    return {'rc_p':float((rc_null>=rc_stat).mean()),'spa_p':float((spa_null>=max(tstat,0)).mean()),'best':int(m.argmax()),'best_t':float(tstat)}

def pbo(returns,groups=10,metric=lambda r:r.mean(0)/np.maximum(r.std(0,ddof=1),1e-12)):
    """Probability of backtest overfitting by CSCV: split T periods into `groups` blocks; for every half/half split, pick the
    best strategy in-sample and see where it ranks out of sample. PBO = share of splits where it lands below the median."""
    r=np.asarray(returns,float);T,K=r.shape;blocks=np.array_split(np.arange(T),groups);logits=[]
    for ins in itertools.combinations(range(groups),groups//2):
        i=np.concatenate([blocks[k] for k in ins]);o=np.concatenate([blocks[k] for k in range(groups) if k not in ins])
        best=int(np.argmax(metric(r[i])));oos=metric(r[o]);w=(oos<oos[best]).sum()/(K-1) if K>1 else .5
        w=min(max(w,1e-6),1-1e-6);logits.append(math.log(w/(1-w)))
    logits=np.array(logits);return {'pbo':float((logits<=0).mean()),'splits':len(logits)}

# --- attribution, stops, momentum, capacity ----------------------------------------------------------------------------
def factor_attribution(r,factors):
    """Monthly alpha (a year) and loadings of r on factor returns (DataFrame aligned on the same index), HAC t-stats."""
    x=pd.concat([pd.Series(r,name='r'),factors],axis=1).dropna();b,t,r2=q.ols_hac(x.r.values,x.drop(columns='r').values)
    return {'alpha_a_year':float(b[0]*12),'alpha_t':float(t[0]),'r2':r2,**{f'beta_{c}':float(v) for c,v in zip(factors.columns,b[1:])},
            **{f't_{c}':float(v) for c,v in zip(factors.columns,t[1:])},'months':len(x)}

def stop_check(r,lags=3):
    """Autocorrelations of monthly returns. Kaminski and Lo (2014): stop-losses add value only with positive autocorrelation;
    with none (a random walk) they lower the mean return."""
    r=np.asarray(r,float);d=r-r.mean();ac=[float(d[k:]@d[:-k]/(d@d)) for k in range(1,lags+1)]
    se=1/math.sqrt(len(r));return {'autocorr':ac,'se':se,'stops_supported':bool(ac[0]>2*se)}

def momentum_scale(mom_returns,target=.12,window=6,cap=2.):
    """Barroso and Santa-Clara (2015): weight on momentum for month t+1 = target / realised vol of the momentum
    long-short over the last `window` months (annualised), capped. Input: monthly momentum long-short returns."""
    s=pd.Series(mom_returns,dtype=float);vol=s.rolling(window).std(ddof=1)*math.sqrt(12)
    return (target/vol).clip(upper=cap).shift(0)  # value at t uses returns up to t; apply to the book formed at t

def capacity(gross_monthly,turnover,capital_steps,daily_value,daily_vol,names,base_cost):
    """Net Sharpe a year as capital grows. gross_monthly: pod returns before costs; turnover: share of capital traded a month;
    daily_value: typical daily traded value of one name (GBP); names: names traded a month; base_cost: other costs a month."""
    g=np.asarray(gross_monthly,float);out=[]
    for c in capital_steps:
        order=c*turnover/max(names,1);impact=q.sqrt_impact(order,daily_value,daily_vol)  # fraction of order value
        net=g-base_cost-turnover*impact;out.append({'capital':c,'impact_bp':float(impact*1e4),'net_sharpe':float(net.mean()/net.std(ddof=1)*math.sqrt(12))})
    return out
