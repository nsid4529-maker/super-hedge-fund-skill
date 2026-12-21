import sys,json;sys.path.insert(0,'/tmp/t212/pods');import os;os.chdir('/tmp/t212/pods')
src=open('edge_pod_signals.py').read().split('CASES=')[0];g={'__name__':'x'};exec(src,g)
np,pd,ym,q=g['np'],g['pd'],g['ym'],g['q']
d=g['prepare'](['issuance']);prices=g['prices'];cash=g['cash']
ends=prices[prices.SPY.notna()].groupby(prices[prices.SPY.notna()].index.to_period('M')).tail(1).index
spy=prices.SPY.loc[ends];spy_r=spy/spy.shift(1)-1;spy_r.index=[e.year*12+e.month for e in ends]
out=[];prev=set()
for mth in range(ym('2021-02')-1,ym('2026-11')):
    now=d[d.month==mth].dropna(subset=['rank']);nxt=d[d.month==mth+1].set_index('name').excess
    top=set(now[now['rank']>=.8].name);turn=len(top^prev)/max(len(top),1);prev=top
    out.append((mth+1,float(nxt.reindex(list(top)).mean()),turn*.001))
t=pd.DataFrame(out,columns=['month','top','cost']).set_index('month')
act=t.top+cash.loc[t.index]-spy_r.loc[t.index]-t.cost
r={'months':len(act),'active_a_year':act.mean()*12,'tracking_error':act.std()*12**.5,'info_ratio':act.mean()/act.std()*12**.5,'t':act.mean()/act.std()*len(act)**.5,'dsr_27':q.dsr(act.values,27),'avg_names':float(d.groupby('month')['rank'].count().mean()/5)}
for a,b in [('2021-02','2022-12'),('2023-01','2026-11')]:
    x=act.loc[ym(a):ym(b)];r[f'{a}..{b}']={'active_a_year':x.mean()*12,'t':x.mean()/x.std()*len(x)**.5}
print(json.dumps(r,indent=1,default=float));json.dump({'res':r,'active':act.to_dict()},open('/tmp/e5b/e7_recent.json','w'),default=float)
