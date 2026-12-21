"""Monthly long/short book shared by the pods. Research only, no broker access.

A pod supplies one row per name and month: month, bucket, rank (1 is best), risk, half_spread and excess, the return over
that month above its hedge. The book formed on month t earns the excess return on row t+1.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'data/python_deps'))
import numpy as np,pandas as pd

CONFIG={'target_vol':.10,'max_leg':2.0,'stress_limit':.08,'circuit_breaker':.12,'hard_stop':.20,'entry':.20,'keep':.40,'min_names':20,'warmup_months':24,
        # Assumptions, not quotes: yearly fee to borrow a shorted name, and the margin paid over cash on borrowed money.
        'borrow':{'IG':.005,'HY':.015,'US':.005},'financing_margin':.005,'min_half_spread':{'IG':.001,'HY':.001,'US':.0005},
        # Options added 21 Dec 2026 from the fundamentals gap analysis. The defaults reproduce the frozen pod exactly; any other
        # value is a pre-registered trial (results_edges/PREREGISTRATION.md) and must not be used for decisions until it passes.
        'vol_model':'trailing',        # 'trailing' (24 months, equal weight) or 'ewma' (Moreira-Muir / Harvey et al. volatility targeting)
        'ewma_halflife':2.,            # months, for vol_model='ewma'
        'trade_fraction':1.,           # Garleanu-Pedersen: move only this share of the way to the target each month (1 = all the way)
        'broker':None}                 # None, or {'capital':GBP,'per_share':0.0035,'min_order':0.35,'avg_price':150,'gbpusd':1.27}
                                       # to add Interactive Brokers' per-order minimum commission (tiered pricing)
# Written in advance and not tuned. 'stop' is the loss on one position since it was opened.
RULES={'bar_months':3,'playbook':[(.05,.75),(.08,.50)]}

def pick(row,held,config):
    """Names for one side: new ones from the best fifth, existing ones kept until they leave the best two fifths."""
    return row.index[(row['rank']>1-config['entry'])|((row['rank']>1-config['keep'])&row.index.isin(held))]

def legs(now,held,config):
    """Unit-size long and short legs, equal weight, with the short leg scaled to carry the same risk as the long leg."""
    ranked=now[now['rank'].notna()]
    long=pick(ranked,held[held>0].index,config)
    allowed=ranked[~ranked.no_short.astype(bool)] if 'no_short' in ranked else ranked
    short=pick(allowed.assign(rank=1-allowed['rank']+1e-9),held[held<0].index,config)
    if min(len(long),len(short))<config['min_names']:return pd.Series(dtype=float)
    scale=ranked.risk[long].mean()/ranked.risk[short].mean()
    book=pd.concat([pd.Series(1/len(long),long),pd.Series(-scale/len(short),short)])
    return book/max(1,scale)

def forecast_vol(past,config):
    """Annualised volatility forecast of the unit book from its past monthly paper returns."""
    if config.get('vol_model','trailing')=='ewma':
        h=config.get('ewma_halflife',2.);x=past[-config['warmup_months']:];wts=.5**(np.arange(len(x))[::-1]/h)
        m=(wts*x).sum()/wts.sum();return float(np.sqrt((wts*(x-m)**2).sum()/wts.sum()*len(x)/(len(x)-1))*12**.5)
    return float(past[-config['warmup_months']:].std(ddof=1)*12**.5)

def commission(trade,config):
    """Broker commission as a share of capital per name traded: max(per-share fee, per-order minimum). Zero unless config['broker'] is set."""
    b=config.get('broker')
    if not b:return trade*0.
    usd=trade*b['capital']*b.get('gbpusd',1.27);fee=np.maximum(usd/b.get('avg_price',150.)*b.get('per_share',.0035),b.get('min_order',.35))
    return (fee*(trade>0))/(b['capital']*b.get('gbpusd',1.27))

def simulate(d,cash,start,end,config=CONFIG,cost_multiplier=1.,stop=None):
    """cash: monthly cash return by month number. stop: per-position loss limit, which also turns on the discipline rules."""
    months={m:g.set_index('name') for m,g in d.groupby('month')}
    w=pd.Series(dtype=float);unit=live=w;paper=[];nav=high=1.;stopped=False;rows=[];books={}
    open_=pd.DataFrame(columns=['side','entered','gain','pnl']);episodes=[];barred={};last_size=None;last_net=0.
    for m in range(start-config['warmup_months'],end):
        now=months[m];nxt=months.get(m+1)
        if nxt is None:raise ValueError(f'Missing month {m+1}')
        unit=legs(now,unit,config)
        paper_now=float((unit*nxt.excess.reindex(unit.index).fillna(0)).sum())
        if m>=start-1:
            past=np.array(paper);vol=forecast_vol(past,config);worst=-min(0,past.min())
            size=min(config['target_vol']/vol,config['max_leg'],config['stress_limit']/worst if worst else np.inf)
            drawdown=1-nav/high;stopped=stopped or drawdown>=config['hard_stop']
            cut=.5 if drawdown>=config['circuit_breaker'] else 1.;exits={}
            if stop is None:live=unit
            else:
                exits={x:'position stop' for x in open_.index[open_.gain<=-stop]}
                # Fresh start: a name down more than half its stop must earn its place as if it were new.
                stale=open_.index[(open_.gain<=-stop/2)&~open_.index.isin(list(exits))]
                barred.update({x:m+RULES['bar_months'] for x in exits})
                pool=now[~now.index.isin([x for x,until in barred.items() if m<until])]
                live=legs(pool,live.drop(stale,errors='ignore'),config)
                for level,keep in RULES['playbook']:
                    if drawdown>=level:cut=min(cut,keep)
                if last_net<0 and last_size is not None:size=min(size,last_size)  # no larger bets after a losing month
            last_size=size
            target=live*(0 if stopped else size*cut)
            if stop is not None:
                losing=open_.index[open_.gain<0].intersection(target.index);same=losing[np.sign(target[losing])==np.sign(w[losing])]
                target[same]=np.sign(target[same])*np.minimum(target[same].abs(),w[same].abs())  # never add to a loser
            if config.get('trade_fraction',1.)<1:
                allnames=w.index.union(target.index);f=config['trade_fraction']
                target=w.reindex(allnames,fill_value=0)+f*(target.reindex(allnames,fill_value=0)-w.reindex(allnames,fill_value=0))
                target=target[target.abs()>1e-6]
            target=target[target!=0]
            names=w.index.union(target.index);trade=(target.reindex(names,fill_value=0)-w.reindex(names,fill_value=0)).abs()
            info=now.reindex(names);floor=info.bucket.map(config['min_half_spread']).astype(float).fillna(max(config['min_half_spread'].values()))
            half=np.maximum(info.half_spread.astype(float).fillna(now.half_spread.median()),floor)
            paid=(trade*half+commission(trade,config))*cost_multiplier
            got=nxt.excess.reindex(target.index);pnl=target*got.fillna(0)
            shorts=-target[target<0];longs=target[target>0]
            rate=now.bucket.map(config['borrow']).astype(float)
            if 'borrow_rate' in now:rate=now.borrow_rate.fillna(rate)
            borrow=float((shorts*rate.reindex(shorts.index)).sum())/12
            financing=float(longs.sum())*config['financing_margin']/12
            # Close, open and mark positions so wins and losses are counted per investment, not per month.
            side=np.sign(target);unpaid=paid.copy()
            for x in open_.index:
                if x not in side.index or side[x]!=open_.side[x]:
                    episodes.append({'name':x,**open_.loc[x].to_dict(),'closed':m,'pnl':open_.pnl[x]-paid.get(x,0),
                                     'reason':'pod stopped' if stopped else exits.get(x,'ranking'),'rank_at_exit':float(now['rank'].get(x,np.nan))});unpaid[x]=0.
            fresh=[x for x in side.index if x not in open_.index or open_.side[x]!=side[x]]
            kept=open_.loc[[x for x in side.index if x not in fresh]]
            new=pd.DataFrame({'side':side[fresh],'entered':m,'gain':0.,'pnl':0.},index=fresh)
            open_=pd.concat([x for x in (kept,new) if len(x)]) if len(side) else open_.iloc[:0]
            if len(open_):
                # A name can double against a short, so a short's loss is measured on the opening price.
                step=got.reindex(open_.index).fillna(0);path=(1+open_.side*open_.gain)*(1+step)
                open_=open_.assign(gain=(path-1)*open_.side,pnl=open_.pnl+pnl.reindex(open_.index)-unpaid.reindex(open_.index).fillna(0))
            c=float(cash.loc[m+1]);cost=float(paid.sum());net=c+float(pnl.sum())-cost-borrow-financing
            nav*=1+net;high=max(high,nav);last_net=net
            rows.append({'month':m+1,'return':net,'cash':c,'position_pnl':float(pnl.sum()),'long_pnl':float(pnl[target>0].sum()),'trading_cost':cost,'borrow':borrow,'financing':financing,
                         'long':float(longs.sum()),'short':float(shorts.sum()),'names_long':len(longs),'names_short':len(shorts),'turnover':float(trade.sum()),
                         'net_risk':float((target*now.risk.reindex(target.index)).sum()),'no_next_price':float(target[got.isna()].abs().sum()),'cut':cut,'stopped':stopped,'position_stops':len(exits)})
            books[m]=target;w=(target*(1+got.fillna(0)))/(1+net)
        paper.append(paper_now)
    episodes+=[{'name':x,**r.to_dict(),'closed':end,'reason':'still open','rank_at_exit':np.nan} for x,r in open_.iterrows()]
    columns=['name','side','entered','gain','pnl','closed','reason','rank_at_exit']
    return pd.DataFrame(rows).set_index('month'),books,pd.DataFrame(episodes,columns=columns)
