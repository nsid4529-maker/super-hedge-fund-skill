"""Quant checks on the frozen equity pod and the S&P 500 overlay. Changes no strategy rule: it only measures.

1. Is the edge real? Sharpe t-stats (plain and autocorrelation-adjusted), probabilistic and deflated Sharpe, track record needed.
2. Is it just the market? CAPM alpha and beta with Newey-West t-stats.
3. Tail risk: VaR and expected shortfall (historical, normal, Cornish-Fisher), drawdowns, time under water.
4. How much leverage? Continuous Kelly, and growth at the leverage actually used.
5. Book risk: Ledoit-Wolf covariance, principal components, condition number, and whether the volatility forecast the
   pod sizes with is better or worse than covariance and EWMA forecasts (checked out of sample).
6. Regimes: a two-state hidden Markov model on daily S&P 500 returns, and how the pod did in each state.
7. Multiple testing on the squeeze study.

    python3 -B quant_report.py        # writes results_quant/report.md and summary.json
"""
import json,math
from run import HERE,cash_returns,np,pd,simulate,sp500,ym
from run_equity import panel
import book,equity,fetch_equity,quant as q

TRIALS=25  # strategy versions tried on this S&P 500 data: 16 in ../trial_registry.json, about 9 in the pods work
START,END=ym('2021-02'),ym('2026-11')

def label(m):return f'{(m-1)//12}-{(m-1)%12+1:02}'

def edge(r,name,trials=TRIALS):
    """Sharpe tests on per-month excess returns r."""
    n=len(r);m,sd,s,k=q.moments(r);sr=m/sd;t_iid=sr*math.sqrt(n);t_lo=q.sharpe_t(r)
    need=q.min_track_record(sr,s,k);need_deflated=q.min_track_record(sr,s,k,q.expected_max_sharpe(trials,1/math.sqrt(n-1)))
    return {'series':name,'months':n,'mean_a_year':m*12,'vol_a_year':sd*12**.5,'sharpe_a_year':sr*12**.5,'t':t_iid,'t_autocorr_adjusted':t_lo,
            'psr':q.psr(sr,n,s,k),**{f'dsr_{x}_trials':q.dsr(r,x) if trials>1 else None for x in (10,TRIALS,50)},'skew':s,'kurtosis':k,
            'years_needed_one_trial':None if need is None else need/12,'years_needed_after_trials':None if need_deflated is None else need_deflated/12,
            'chance_of_a_false_winner_at_5pct':q.prob_false_win(trials)}

def unit_books(d,start,end,config=book.CONFIG):
    """The pod's unit-size books, rebuilt exactly as book.simulate builds them before sizing."""
    months={m:g.set_index('name') for m,g in d.groupby('month')};unit=pd.Series(dtype=float);out={}
    for m in range(start-config['warmup_months'],end):unit=book.legs(months[m],unit,config);out[m]=unit
    return out

def book_risk(books,daily,months_end):
    """For each month-end book: ex-ante volatility from the sample and Ledoit-Wolf covariance of the last 252 days, the
    share of that variance in the first principal component of the names held, and the condition number."""
    rows=[]
    for m,b in books.items():
        if m<START-1 or m>END-1 or not len(b):continue
        t=months_end[m];past=daily.loc[:t].iloc[-252:][b.index].dropna(axis=1,thresh=240).fillna(0);w=b.reindex(past.columns).fillna(0).values
        S=np.cov(past.values,rowvar=False,ddof=0);L,delta=q.ledoit_wolf(past.values);vals,vecs=np.linalg.eigh(L);pc1=vecs[:,-1]
        rows.append({'month':m+1,'names':len(w),'vol_sample':math.sqrt(w@S@w*252),'vol_ledoit_wolf':math.sqrt(w@L@w*252),'shrinkage':delta,
                     'pc1_share_of_stock_variance':vals[-1]/vals.sum(),'pc1_share_of_book_variance':(w@pc1)**2*vals[-1]/(w@L@w),
                     'condition_sample':q.condition_number(S),'condition_ledoit_wolf':q.condition_number(L)})
    return pd.DataFrame(rows).set_index('month')

def forecast_check(paper,risk,daily_book):
    """Out of sample: z = next month's unit-book return / forecast monthly vol. A good forecast gives sd(z) near 1.
    QLIKE (log s^2 + r^2/s^2, lower is better) is the standard loss for volatility forecasts."""
    out={}
    for name,f in risk.items():
        x=pd.concat([paper.rename('r'),f.rename('s')],axis=1).dropna();z=x.r/x.s
        out[name]={'months':len(x),'sd_of_z':float(z.std()),'share_beyond_2sd':float((z.abs()>2).mean()),'qlike':float(np.mean(np.log(x.s**2)+x.r**2/x.s**2))}
    return out

def main():
    cash,sp=cash_returns(),sp500();d=panel(signals=equity.SIGNALS,avoid_squeezes=True)
    pod,_,_=simulate(d,cash,START,END);c=cash.loc[pod.index];spx=sp.loc[pod.index]
    overlay=pd.read_csv(HERE/'results_overlay/monthly_returns.csv',index_col=0)
    base,dear=overlay['base costs|whole'].loc[pod.index],overlay['dear borrowing|whole'].loc[pod.index]
    out={'trials_assumed':TRIALS}
    # 1. Edge
    # The overlay holds the index and adds the pod's profit after costs, so overlay minus index equals the pod over cash.
    out['edge']=[edge((pod['return']-c).values,'pod over cash = overlay minus S&P 500, base costs'),
                 edge((dear-spx).values,'overlay minus S&P 500, dear borrowing'),edge((spx-c).values,'S&P 500 over cash (not a tried strategy)',trials=1)]
    # 2. Alpha and beta
    out['capm']=[]
    for name,r in (('pod alone',pod['return']),('overlay, base costs',base),('overlay, dear borrowing',dear)):
        b,t,r2=q.ols_hac((r-c).values,(spx-c).values);out['capm'].append({'series':name,'alpha_a_year':b[0]*12,'alpha_t':t[0],'beta':b[1],'beta_t':t[1],'r2':r2})
    # 3. Tail risk
    out['risk']=[]
    for name,r in (('overlay, base costs',base),('overlay, dear borrowing',dear),('S&P 500',spx),('pod alone',pod['return'])):
        dd,under=q.drawdowns(r.values);out['risk'].append({'series':name,**q.var_es(r.values),'max_drawdown':dd,'longest_months_under_water':under,'worst_month':float(r.min())})
    # 4. Kelly
    out['kelly']=[]
    for name,r in (('S&P 500',spx),('overlay, base costs',base),('overlay, dear borrowing',dear)):
        m,sd=r.mean(),r.std(ddof=1);rf=c.mean();se=sd/math.sqrt(len(r));k=q.kelly_leverage(m,rf,sd);k_low=q.kelly_leverage(m-se,rf,sd)
        out['kelly'].append({'series':name,'kelly':k,'half_kelly':k/2,'kelly_if_mean_one_se_lower':k_low,'growth_a_year_at_1x':q.growth_at(1,m,rf,sd)*12,'growth_a_year_at_kelly':q.growth_at(k,m,rf,sd)*12})
    # 5. Book risk and volatility forecasts (unit book, before sizing)
    prices=pd.read_parquet(fetch_equity.DATA/'adjusted.parquet');prices=prices[prices.SPY.notna()];daily=prices.pct_change(fill_method=None)
    ends=prices.groupby(prices.index.to_period('M')).tail(1).index;months_end={t.year*12+t.month:t for t in ends}
    books=unit_books(d,START,END);risk=book_risk(books,daily,months_end)
    nxt={m:g.set_index('name').excess for m,g in d.groupby('month')}
    paper=pd.Series({m+1:float((b*nxt[m+1].reindex(b.index).fillna(0)).sum()) for m,b in books.items() if m+1 in nxt and len(b)})
    trailing=paper.shift(1).rolling(book.CONFIG['warmup_months']).std()
    # Daily unit-book returns: hold each month-end book through the next month (weights drift is ignored).
    db=[]
    for m,b in books.items():
        if m+1 not in months_end or not len(b):continue
        days=daily.loc[months_end[m]:months_end[m+1]].iloc[1:];db.append((days[b.index].fillna(0)@b).rename(m+1))
    db=pd.concat(db);db=db[~db.index.duplicated()];ew=pd.Series(q.ewma_vol(db.values),index=db.index)
    month_of=pd.Series(db.index.year*12+db.index.month,index=db.index);ewma=ew.groupby(month_of).first()*math.sqrt(21)
    forecasts={'trailing 24 months (what the pod sizes with)':trailing,'sample covariance, 252 days':risk.vol_sample/12**.5,
               'Ledoit-Wolf covariance, 252 days':risk.vol_ledoit_wolf/12**.5,'EWMA daily, lambda 0.94':ewma}
    out['vol_forecasts']=forecast_check(paper.loc[START:END],forecasts,db)
    out['book']={k:float(v) for k,v in risk.mean().items()}
    w,a,b,_=q.garch11(db.loc[db.index>=months_end[START-1]].values);out['garch_daily_unit_book']={'alpha':a,'beta':b,'persistence':a+b,'half_life_days':math.log(.5)/math.log(a+b)}
    # 6. Regimes on daily S&P 500 returns since 2017
    spy=daily.SPY.dropna();P,mu,sd,p1=q.hmm2(spy.values);state=pd.Series(p1,index=spy.index)
    start_state=pd.Series({m:float(state.loc[:months_end[m-1]].iloc[-1]) for m in pod.index})
    ex=pod['return']-c;calm,rough=ex[start_state<.5],ex[start_state>=.5]
    out['regimes']={'calm_daily_vol_a_year':sd[0]*252**.5,'rough_daily_vol_a_year':sd[1]*252**.5,'stay_calm':P[0,0],'stay_rough':P[1,1],
                    'months_calm':len(calm),'months_rough':len(rough),'pod_excess_calm_a_year':calm.mean()*12,'pod_excess_rough_a_year':rough.mean()*12 if len(rough) else None,
                    't_of_difference':float((calm.mean()-rough.mean())/math.sqrt(calm.var()/len(calm)+rough.var()/len(rough))) if len(rough)>1 else None}
    # 7. Squeeze study under Bonferroni
    sq=HERE/'results_fundamentals/squeeze_study.csv'
    if sq.exists():
        s=pd.read_csv(sq);crit=q.N.inv_cdf(1-.05/2/len(s));out['squeeze_bonferroni']={'groups':len(s),'t_needed':crit,'groups_passing':s.group[s.t.abs()>crit].tolist()}
    res=HERE/'results_quant';res.mkdir(exist_ok=True);(res/'summary.json').write_text(json.dumps(out,indent=2,default=float))
    risk.assign(month=[label(m) for m in risk.index]).to_csv(res/'book_risk.csv',index=False)
    (res/'report.md').write_text(render(out));print(render(out))

def pct(x,d=1):return 'n/a' if x is None else f'{x*100:.{d}f}%'
def num(x,d=2):return 'n/a' if x is None else f'{x:.{d}f}'

def render(o):
    L=['# Quant checks on the equity pod and the S&P 500 overlay','',f'Monthly, Feb 2021 to Nov 2026. Strategy versions assumed tried on this data: {o["trials_assumed"]}.','',
       '## 1. Is the edge real?','','| Series | Sharpe | t | t, autocorrelation-adjusted | Prob. true Sharpe > 0 | Deflated, 10 / 25 / 50 trials | Years needed (1 trial / after trials) |','|---|---|---|---|---|---|---|']
    for e in o['edge']:
        L.append(f"| {e['series']} | {num(e['sharpe_a_year'])} | {num(e['t'])} | {num(e['t_autocorr_adjusted'])} | {pct(e['psr'],0)} | {pct(e['dsr_10_trials'],0)} / {pct(e[f'dsr_{o['trials_assumed']}_trials'],0)} / {pct(e['dsr_50_trials'],0)} | {num(e['years_needed_one_trial'],1)} / {num(e['years_needed_after_trials'],1)} |")
    L+=['',f"With {o['trials_assumed']} tries at a 5% test, the chance that at least one looks significant by luck alone is {pct(o['edge'][0]['chance_of_a_false_winner_at_5pct'],0)}.",'',
        '## 2. Alpha and beta against the S&P 500 (Newey-West t-stats)','','| Series | Alpha a year | t | Beta | R² |','|---|---|---|---|---|']
    L+=[f"| {c['series']} | {pct(c['alpha_a_year'])} | {num(c['alpha_t'])} | {num(c['beta'])} | {num(c['r2'])} |" for c in o['capm']]
    L+=['','## 3. Tail risk, one month at 95%','','| Series | VaR hist | ES hist | VaR normal | VaR Cornish-Fisher | Max drawdown | Longest months under water | Worst month |','|---|---|---|---|---|---|---|---|']
    L+=[f"| {r['series']} | {pct(r['var_hist'])} | {pct(r['es_hist'])} | {pct(r['var_normal'])} | {pct(r['var_cornish_fisher'])} | {pct(r['max_drawdown'])} | {r['longest_months_under_water']} | {pct(r['worst_month'])} |" for r in o['risk']]
    L+=['','## 4. Leverage (continuous Kelly)','','| Series | Kelly | Half Kelly | Kelly if the mean is one standard error lower | Log growth a year at 1x | at Kelly |','|---|---|---|---|---|---|']
    L+=[f"| {k['series']} | {num(k['kelly'],1)}x | {num(k['half_kelly'],1)}x | {num(k['kelly_if_mean_one_se_lower'],1)}x | {pct(k['growth_a_year_at_1x'])} | {pct(k['growth_a_year_at_kelly'])} |" for k in o['kelly']]
    b=o['book'];L+=['','## 5. Book risk (unit-size book, before the pod scales it)','',f"- Names held: {b['names']:.0f}. Ledoit-Wolf shrinkage intensity: {b['shrinkage']:.2f}.",
        f"- Ex-ante volatility a year: {pct(b['vol_sample'])} from the sample covariance, {pct(b['vol_ledoit_wolf'])} after shrinkage.",
        f"- The first principal component (the market) carries {pct(b['pc1_share_of_stock_variance'],0)} of the stocks' variance but {pct(b['pc1_share_of_book_variance'],0)} of the book's.",
        f"- Condition number: {'effectively infinite (the sample matrix is singular)' if b['condition_sample']>1e12 else format(b['condition_sample'],',.0f')} for the sample covariance, {b['condition_ledoit_wolf']:,.0f} after shrinkage, so only the shrunk matrix can be inverted for optimisation.",'',
        'Volatility forecasts against the next month (sd of z near 1 is unbiased; lower QLIKE is better):','','| Forecast | Months | sd of z | Share beyond 2 sd | QLIKE |','|---|---|---|---|---|']
    L+=[f"| {k} | {v['months']} | {num(v['sd_of_z'])} | {pct(v['share_beyond_2sd'],0)} | {num(v['qlike'],3)} |" for k,v in o['vol_forecasts'].items()]
    g=o['garch_daily_unit_book'];L+=['',f"GARCH(1,1) on the book's daily returns: alpha {g['alpha']:.3f}, beta {g['beta']:.3f}, so a volatility shock halves in about {g['half_life_days']:.0f} trading days."]
    r=o['regimes'];L+=['','## 6. Regimes (two-state hidden Markov model on daily S&P 500 returns)','',
        f"- Calm state: {pct(r['calm_daily_vol_a_year'],0)} volatility a year; rough state: {pct(r['rough_daily_vol_a_year'],0)}. Chance of staying calm each day {pct(r['stay_calm'])}, rough {pct(r['stay_rough'])}.",
        f"- Pod excess return a year in months that started calm: {pct(r['pod_excess_calm_a_year'])} ({r['months_calm']} months); started rough: {pct(r['pod_excess_rough_a_year'])} ({r['months_rough']} months). t of the difference: {num(r['t_of_difference'])}.",
        '- The model is fitted on the whole history, so this is a description, not a trading signal.']
    if 'squeeze_bonferroni' in o:
        s=o['squeeze_bonferroni'];L+=['','## 7. Squeeze study after a multiple-testing correction','',f"{s['groups']} groups were compared, so Bonferroni needs |t| above {s['t_needed']:.2f}. Groups passing: {', '.join(s['groups_passing']) or 'none'}."]
    return '\n'.join(L)+'\n'

if __name__=='__main__':main()
