import glob,sys
sys.path.insert(0,'.')
from statistics import fmean
from paperbet import quant as q
from paperbet.study import load,prices,OUTCOMES
from paperbet.odds import move_ticks,snap_to_tick
from paperbet.edges import season,lay
rows=load(sorted(glob.glob('/tmp/fd_old/*.csv')))
sel=[]
for r in rows:
    o=prices(r,'PSC')
    if not o: continue
    pm=q.fair_probs(o,'multiplicative');ps=q.fair_probs(o,'shin');pp=q.fair_probs(o,'power')
    for i in range(3):
        if pm[i]<0.10: sel.append((o[i],pm[i],ps[i],pp[i],r['FTR']==OUTCOMES[i],season(r)))
won=fmean([s[4] for s in sel]);print('n',len(sel),'won %.2f%%'%(100*won),'implied: raw %.2f%% mult %.2f%% shin %.2f%% power %.2f%%'%tuple(100*fmean(x) for x in ([1/s[0] for s in sel],[s[1] for s in sel],[s[2] for s in sel],[s[3] for s in sel])))
for name,k in (('Shin fair',2),('power fair',3),('multiplicative fair',1)):
    xs=[lay(move_ticks(snap_to_tick(1/s[k],'up'),1),s[4],0.02) for s in sel]
    by={}
    for s,v in zip(sel,xs): by.setdefault(s[5],[]).append(v)
    print(f'lay at {name} odds +1 tick, 2%: {100*fmean(xs):+.2f}% t {q.t_stat(xs):.2f} DSR24 {100*q.dsr(xs,24):.0f}% seasons+ {sum(fmean(v)>0 for v in by.values())}/12')
