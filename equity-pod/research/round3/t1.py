"""T1 (pre-registered round 4): lay tennis longshots at Shin fair odds +1 tick, 2% commission."""
import glob,sys,warnings;warnings.filterwarnings('ignore')
sys.path.insert(0,'.')
from statistics import fmean
import pandas as pd
from paperbet import quant as q
from paperbet.odds import move_ticks,snap_to_tick
from paperbet.edges import lay
sel=[]
for f in sorted(glob.glob('/mnt/user-data/uploads/Downloads/20*.xls*')):
    d=pd.read_excel(f);y=int(f.split('/')[-1][:4])
    d=d[(d.Comment=='Completed')&(d.PSW>1)&(d.PSL>1)]
    for w,l in zip(d.PSW,d.PSL):
        o=[float(w),float(l)];fp={m:q.fair_probs(o,m) for m in ('shin','power','multiplicative')}
        for i in range(2):
            if fp['shin'][i]<0.10:sel.append((o[i],fp['shin'][i],fp['power'][i],fp['multiplicative'][i],i==0,y))
won=fmean(s[4] for s in sel)
print('years',sorted({s[5] for s in sel}),'n',len(sel),'won %.2f%%'%(100*won),'implied raw %.2f shin %.2f power %.2f mult %.2f'%tuple(100*fmean(x) for x in ([1/s[0] for s in sel],[s[1] for s in sel],[s[2] for s in sel],[s[3] for s in sel])))
for name,k in (('Shin (pre-registered)',1),('power (sensitivity)',2),('multiplicative (sensitivity)',3)):
    xs=[(lay(move_ticks(snap_to_tick(1/s[k],'up'),1),s[4],0.02),s[5]) for s in sel]
    for lab,a,b in (('2012-18',2012,2018),('2019-25',2019,2025)):
        v=[x for x,y in xs if a<=y<=b];by={}
        for x,y in xs:
            if a<=y<=b:by.setdefault(y,[]).append(x)
        print(f'{name} {lab}: n {len(v)} {100*fmean(v):+.2f}% per £1 t {q.t_stat(v):.2f} DSR27 {100*q.dsr(v,27):.0f}% years+ {sum(fmean(u)>0 for u in by.values())}/{len(by)}')
