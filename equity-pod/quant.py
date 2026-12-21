"""Quant checks for the pods: is the edge real, how risky is it, and how big should it be.

Plain numpy, no scipy. Each function names the formula it uses. Sharpe ratios are per period unless a name says otherwise.
Sources: Lo (2002) Sharpe standard errors; Bailey and Lopez de Prado (2012, 2014) probabilistic and deflated Sharpe and
minimum track record; Ledoit and Wolf (2004) shrinkage; Newey and West (1987) standard errors; Kelly (1956) and Thorp
(continuous Kelly); Hamilton (1989) regime switching, fitted by Baum-Welch.
"""
import math
from statistics import NormalDist
import numpy as np

N=NormalDist();EULER=0.5772156649015329

def moments(r):
    """Mean, sample sd (n-1), skew and raw kurtosis (3 for a normal distribution)."""
    r=np.asarray(r,float);m=r.mean();sd=r.std(ddof=1);z=(r-m)/r.std(ddof=0)
    return m,sd,float((z**3).mean()),float((z**4).mean())

def sharpe(r,rf=0.):
    x=np.asarray(r,float)-rf;return float(x.mean()/x.std(ddof=1))

def sharpe_t(r,lags=None):
    """t = SR*sqrt(T)/eta, eta^2 = 1 + 2*sum (1-k/(q+1)) rho_k (Lo 2002, Bartlett weights). Smaller t when returns trend."""
    r=np.asarray(r,float);T=len(r);q=int(T**(1/3)) if lags is None else lags;d=r-r.mean();acc=sum((1-k/(q+1))*(d[k:]@d[:-k])/(d@d) for k in range(1,q+1))
    return float(sharpe(r)*math.sqrt(T)/math.sqrt(max(1+2*acc,1e-12)))

def psr(sr,n,skew=0.,kurt=3.,benchmark=0.):
    """Probability the true Sharpe beats the benchmark: Phi((SR-SR*)sqrt(n-1)/sqrt(1-skew*SR+(kurt-1)/4*SR^2))."""
    v=1-skew*sr+(kurt-1)/4*sr*sr
    if v<=0:v=1+sr*sr/2  # moments inconsistent with this Sharpe: fall back to normal returns
    return N.cdf((sr-benchmark)*math.sqrt(n-1)/math.sqrt(v))

def expected_max_sharpe(trials,sd):
    """Sharpe the luckiest of `trials` worthless strategies is expected to show: sd*((1-g)Phi^-1(1-1/N)+g*Phi^-1(1-1/(N e)))."""
    if trials<=1:return 0.
    return sd*((1-EULER)*N.inv_cdf(1-1/trials)+EULER*N.inv_cdf(1-1/(trials*math.e)))

def dsr(r,trials,sd=None):
    """Deflated Sharpe: PSR against the best Sharpe expected from `trials` tries at no skill. sd defaults to 1/sqrt(n-1)."""
    n=len(r);_,_,s,k=moments(r);sr=sharpe(r)
    return psr(sr,n,s,k,expected_max_sharpe(trials,sd if sd is not None else 1/math.sqrt(n-1)))

def min_track_record(sr,skew=0.,kurt=3.,benchmark=0.,confidence=.95):
    """Periods needed before PSR reaches `confidence`: 1+(1-skew*SR+(kurt-1)/4*SR^2)*(z/(SR-SR*))^2. None if SR<=SR*."""
    if sr<=benchmark:return None
    return 1+(1-skew*sr+(kurt-1)/4*sr*sr)*(N.inv_cdf(confidence)/(sr-benchmark))**2

def prob_false_win(tests,alpha=.05):return 1-(1-alpha)**tests

def ols_hac(y,x,lags=None):
    """y = a + b'x + e with Newey-West (Bartlett) standard errors, which allow for autocorrelation and changing variance.
    Returns coefficients (intercept first), their t-stats and R^2."""
    y=np.asarray(y,float);X=np.column_stack([np.ones(len(y)),np.asarray(x,float)]);T=len(y);L=int(4*(T/100)**(2/9)) if lags is None else lags
    XtXi=np.linalg.inv(X.T@X);b=XtXi@X.T@y;e=y-X@b;u=X*e[:,None];S=u.T@u
    for k in range(1,L+1):g=u[k:].T@u[:-k];S+=(1-k/(L+1))*(g+g.T)
    cov=XtXi@S@XtXi;r2=1-(e@e)/((y-y.mean())@(y-y.mean()))
    return b,b/np.sqrt(np.diag(cov)),float(r2)

def drawdowns(r):
    """Largest fall from a high, and the longest run of periods below a previous high."""
    nav=np.r_[1,np.cumprod(1+np.asarray(r,float))];peak=np.maximum.accumulate(nav);under=nav<peak;longest=run=0
    for u in under:run=run+1 if u else 0;longest=max(longest,run)
    return float((nav/peak-1).min()),longest

def var_es(r,confidence=.95):
    """Losses as positive fractions: historical VaR and expected shortfall, normal VaR and ES, and Cornish-Fisher VaR,
    which bends the normal quantile for skew and fat tails."""
    r=np.asarray(r,float);m,sd,s,k=moments(r);a=1-confidence;z=N.inv_cdf(a)
    hv=-np.quantile(r,a);tail=r[r<=-hv];ex=k-3
    cf=z+(z*z-1)*s/6+(z**3-3*z)*ex/24-(2*z**3-5*z)*s*s/36
    return {'var_hist':float(hv),'es_hist':float(-tail.mean()) if len(tail) else float(hv),'var_normal':-(m+z*sd),
            'es_normal':-(m-sd*N.pdf(z)/a),'var_cornish_fisher':-(m+cf*sd)}

def kelly_leverage(mu,rf,sd):
    """Continuous Kelly: the leverage that maximises long-run growth is (mu - rf)/sd^2 (any consistent period)."""
    return (mu-rf)/sd**2

def growth_at(leverage,mu,rf,sd):
    """Expected log growth per period at a given leverage: rf + L(mu-rf) - L^2 sd^2/2. Volatility drag is the last term."""
    return rf+leverage*(mu-rf)-leverage**2*sd**2/2

def ledoit_wolf(x):
    """Ledoit-Wolf (2004) covariance shrunk toward a scaled identity. x is (T, N) returns. Returns (covariance, intensity)."""
    x=np.asarray(x,float);T,n=x.shape;x=x-x.mean(0);S=x.T@x/T;mu=np.trace(S)/n;F=mu*np.eye(n)
    d2=((S-F)**2).sum();b2=sum(((np.outer(r,r)-S)**2).sum() for r in x)/T**2;delta=min(b2,d2)/d2 if d2>0 else 1.
    return delta*F+(1-delta)*S,float(delta)

def pca_shares(cov):
    """Share of total variance carried by each principal component, largest first."""
    w=np.linalg.eigvalsh(cov)[::-1];return w/w.sum()

def condition_number(cov):
    w=np.linalg.eigvalsh(cov);return float(w.max()/max(w.min(),1e-300))

def ewma_vol(r,lam=.94):
    """RiskMetrics variance: s2_t = lam*s2_{t-1} + (1-lam)*r_{t-1}^2. Returns the forecast for each period (known before it)."""
    r=np.asarray(r,float);s2=np.empty(len(r));s2[0]=r[:20].var() if len(r)>20 else r.var()
    for t in range(1,len(r)):s2[t]=lam*s2[t-1]+(1-lam)*r[t-1]**2
    return np.sqrt(s2)

def garch11(r,iters=200):
    """GARCH(1,1) by maximum likelihood on a coarse grid then local search. Returns omega, alpha, beta and the forecasts."""
    r=np.asarray(r,float)-np.mean(r);v=r.var()
    def path(a,b):
        w=v*(1-a-b);s=np.empty(len(r));s[0]=v
        for t in range(1,len(r)):s[t]=w+a*r[t-1]**2+b*s[t-1]
        return w,s
    def nll(a,b):
        if a<0 or b<0 or a+b>=.999:return np.inf
        _,s=path(a,b);return .5*np.sum(np.log(s)+r*r/s)
    best=min(((nll(a,b),a,b) for a in np.arange(.02,.31,.02) for b in np.arange(.5,.99,.02)),key=lambda t:t[0]);_,a,b=best;step=.01
    for _ in range(iters):
        moved=False
        for da,db in ((step,0),(-step,0),(0,step),(0,-step)):
            f=nll(a+da,b+db)
            if f<best[0]:best=(f,a+da,b+db);_,a,b=best;moved=True
        if not moved:
            step/=2
            if step<1e-5:break
    w,s=path(a,b);return w,a,b,np.sqrt(s)

def hmm2(r,iters=200,seed=0):
    """Two-state Gaussian hidden Markov model fitted by Baum-Welch (maximum likelihood). Returns transition matrix, means,
    sds (state 0 is the calmer, lower-volatility state) and the filtered probability of state 1 using data up to each date."""
    r=np.asarray(r,float);n=len(r);mu=np.array([r.mean(),r.mean()]);sd=np.array([r.std()*.7,r.std()*1.6]);P=np.array([[.97,.03],[.05,.95]]);pi=np.array([.5,.5]);old=-np.inf
    def lik(mu,sd):return np.maximum(np.exp(-.5*((r[:,None]-mu)/sd)**2)/(sd*math.sqrt(2*math.pi)),1e-300)
    for _ in range(iters):
        L=lik(mu,sd);a=np.empty((n,2));c=np.empty(n);x=pi*L[0];c[0]=x.sum();a[0]=x/c[0]
        for t in range(1,n):x=(a[t-1]@P)*L[t];c[t]=x.sum();a[t]=x/c[t]
        b=np.ones((n,2))
        for t in range(n-2,-1,-1):b[t]=(P@(L[t+1]*b[t+1]))/c[t+1]
        g=a*b;g/=g.sum(1,keepdims=True);xi=np.zeros((2,2))
        for t in range(n-1):m=a[t][:,None]*P*(L[t+1]*b[t+1])[None];xi+=m/m.sum()
        pi=g[0];P=xi/xi.sum(1,keepdims=True);w=g.sum(0);mu=(g*r[:,None]).sum(0)/w;sd=np.maximum(np.sqrt((g*(r[:,None]-mu)**2).sum(0)/w),1e-8)
        ll=float(np.log(c).sum())
        if abs(ll-old)<1e-9:break
        old=ll
    if sd[0]>sd[1]:o=[1,0];P=P[np.ix_(o,o)];mu=mu[o];sd=sd[o];a=a[:,o]
    return P,mu,sd,a[:,1]

def sqrt_impact(order_value,daily_value,daily_vol,y=1.):
    """Square-root market impact as a fraction of price: y * daily vol * sqrt(order / daily traded value)."""
    return y*daily_vol*math.sqrt(order_value/daily_value)
