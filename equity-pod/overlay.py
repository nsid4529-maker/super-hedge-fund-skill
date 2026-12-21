"""A full S&P 500 holding with the equity pod on top, judged against the index.

All the money sits in the index, so the pod earns no cash: its positions are financed, and only its profit after costs is
added. Both parts are reset to their size every month. The pod keeps its own loss limits; they do not touch the index holding.
"""
import json
from run import HERE,cash_returns,np,pd,simulate,sp500,ym
from run_equity import panel
import book,equity
PERIODS={'2021-22':('2021-02','2022-12'),'2023-Nov 2026':('2023-01','2026-11'),'whole':('2021-02','2026-11')}
# Assumed yearly charges over cash. The second set is nearer what a small account might pay through CFDs.
COSTS={'base costs':{},'dear borrowing':{'financing_margin':.03,'extra_borrow':.025}}

def combine(index,pod):
    """index: monthly index returns. pod: the pod's monthly frame, whose own return includes cash it would not earn here."""
    return index.loc[pod.index]+pod['return']-pod.cash

def compare(total,index):
    index=index.loc[total.index];gap=total-index;n=len(total);growth=lambda r:(1+r).prod()**(12/n)-1
    fall=lambda r:(lambda v:(v/np.maximum.accumulate(v)-1).min())(np.r_[1,(1+r).cumprod()])
    down=index<0
    return {'months':n,'fund':growth(total),'index':growth(index),'gap_a_year':growth(total)-growth(index),'t_of_gap':gap.mean()/gap.std()*n**.5,'gap_volatility':gap.std()*12**.5,
            'months_ahead':(gap>0).mean(),'fund_volatility':total.std()*12**.5,'index_volatility':index.std()*12**.5,'fund_max_fall':fall(total),'index_max_fall':fall(index),
            'gap_in_down_months':gap[down].mean(),'gap_in_up_months':gap[~down].mean(),'worst_gap_fall':fall((1+total)/(1+index)-1),'worst_month':total.min()}

def main():
    d=panel(signals=equity.SIGNALS,avoid_squeezes=True);cash,sp=cash_returns(),sp500();rows=[];series={}
    for label,change in COSTS.items():
        x=d.copy();x['borrow_rate']=x.borrow_rate.fillna(book.CONFIG['borrow']['US'])+change.get('extra_borrow',0)
        config={**book.CONFIG,'financing_margin':change.get('financing_margin',book.CONFIG['financing_margin'])}
        for p,(a,b) in PERIODS.items():
            pod,_,_=simulate(x,cash,ym(a),ym(b),config=config);total=combine(sp,pod);series[f'{label}|{p}']=total
            rows.append({'costs':label,'period':p,**compare(total,sp),'pod_costs':pod[['trading_cost','borrow','financing']].sum(axis=1).mean()*12,'pod_long':pod.long.mean(),'pod_short':pod.short.mean(),
                         'total_positions':1+(pod.long+pod.short).mean(),'most_positions':1+(pod.long+pod.short).max(),'months_pod_cut':int((pod.cut<1).sum())})
            if p=='whole':
                years=pd.Series([(m-1)//12 for m in total.index],index=total.index)
                for y,g in total.groupby(years):rows.append({'costs':label,'period':str(y),'months':len(g),'fund':(1+g).prod()-1,'index':(1+sp.loc[g.index]).prod()-1})
    out=HERE/'results_overlay';out.mkdir(exist_ok=True);t=pd.DataFrame(rows)
    (out/'summary.json').write_text(json.dumps([{k:v for k,v in r.items() if v==v} for r in t.to_dict('records')],indent=2,default=float));pd.DataFrame(series).to_csv(out/'monthly_returns.csv')
    pd.set_option('display.width',250,'display.max_columns',40);print(t[t.fund_volatility.notna()].round(4).T.to_string());print(t[t.fund_volatility.isna()][['costs','period','months','fund','index']].round(4).to_string())
if __name__=='__main__':main()
