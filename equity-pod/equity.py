"""Equity pod: price signals for stocks that were in the S&P 500 on each date."""
from book import np,pd

SIGNALS=('momentum','low_vol','value','quality')

def prepare(prices,rows,cash,extra=None,signals=SIGNALS[:2],avoid_squeezes=False):
    """prices: adjusted daily closes with SPY. rows: (date, set of members). cash: monthly cash return by month number.
    extra: value, quality, no_short and borrow_rate by name and month. Names missing value or quality are then left out."""
    prices=prices[prices.SPY.notna()]
    daily=prices.pct_change(fill_method=None);market=daily.SPY
    ends=prices.groupby(prices.index.to_period('M')).tail(1).index;close=prices.loc[ends];out=[]
    for k in range(1,len(ends)):
        t=ends[k];month=t.year*12+t.month
        frame=pd.DataFrame({'excess':close.iloc[k]/close.iloc[k-1]-1-cash.loc[month]})
        frame['rank']=np.nan;frame['risk']=np.nan
        if k>=12:
            past=daily.loc[:t].iloc[-253:-1]  # stops a day early, so the trade at t never uses its own close
            full=past.notna().sum()>=240;dev=past-past.mean();beta=(dev.mul(market[past.index]-market[past.index].mean(),axis=0)).mean()/market[past.index].var(ddof=0)
            mom=close.iloc[k-1]/close.iloc[k-12]-1
            member=next(s for d,s in reversed(rows) if d<=t)
            ok=full&mom.notna()&frame.excess.notna()&frame.index.isin(list(member))&(beta>.1)
            parts={'momentum':mom,'low_vol':-past.std()}
            if extra is not None:
                x=extra[extra.month==month].set_index('name');parts.update(value=x.value.reindex(frame.index),quality=x.quality.reindex(frame.index))
                ok&=parts['value'].notna()&parts['quality'].notna()
                frame['borrow_rate']=x.borrow_rate.reindex(frame.index)
                if avoid_squeezes:frame['no_short']=x.no_short.reindex(frame.index).eq(True)
            frame['rank']=sum(parts[k][ok].rank(pct=True) for k in signals).rank(pct=True);frame['risk']=beta
        out.append(frame[frame.excess.notna()].assign(month=month).rename_axis('name').reset_index())
    d=pd.concat(out,ignore_index=True)
    if 'no_short' in d:d['no_short']=d.no_short.eq(True)
    d['bucket']='US';d['half_spread']=.0005
    return d[d.name!='SPY']
