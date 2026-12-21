import glob,sys,math
sys.path.insert(0,'.')
from statistics import fmean
from paperbet import quant as q
from paperbet.study import load,prices,OUTCOMES
from paperbet.odds import move_ticks
from paperbet.edges import season,lay
rows=load(sorted(glob.glob('/tmp/fd_old/*.csv')))
xs=[];by={}
for r in rows:
    o=prices(r,'PSC')
    if not o: continue
    p=q.fair_probs(o,'multiplicative')
    for i in range(3):
        if p[i]<0.10:
            v=lay(move_ticks(o[i],1),r['FTR']==OUTCOMES[i],0.02);xs.append(v);by.setdefault(season(r),[]).append(v)
print('matches',len(rows),'lays',len(xs),'return per £1 lay stake %+.2f%%'%(100*fmean(xs)),'t %.2f'%q.t_stat(xs),'DSR24 %.0f%%'%(100*q.dsr(xs,24)))
print('liability-weighted: mean lay odds',round(fmean([0]),2))
for s in sorted(by): print(s,len(by[s]),'%+.1f%%'%(100*fmean(by[s])))
pos=sum(fmean(v)>0 for v in by.values());print('seasons positive',pos,'of',len(by))
