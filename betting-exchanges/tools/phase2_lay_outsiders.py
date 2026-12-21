"""Phase 2 option 1 replay: lay football outsiders (fair prob <10% at Betfair close) at close +1 tick, 2% commission, from £100. Paper only. Data: football-data.co.uk season files for all agent leagues, 2024/25-2026/27, saved to /tmp/p2/data."""
import sys,glob,random,statistics as S,collections
from datetime import date
sys.path.insert(0,'/home/user/super-hedge-fund-skill/betting-exchanges')
from paperbet.study import load,prices,OUTCOMES
from paperbet import quant as q
from paperbet.odds import move_ticks
rows=load(sorted(glob.glob('/tmp/p2/data/*.csv')))
C=0.02
bets=[]
for r in rows:
    o=prices(r,'BFEC')
    if not o or min(o)<=1.0: continue
    p=q.fair_probs(o,'multiplicative')
    for i in range(3):
        if p[i]<0.10:
            L=move_ticks(o[i],1)
            bets.append(dict(d=r['_date'],div=r['_div'],odds=L,won=r['FTR']==OUTCOMES[i]))
print('bets',len(bets),'from',bets[0]['d'],'to',bets[-1]['d'])
def per_liab(b): return -1.0 if b['won'] else (1-C)/(b['odds']-1)
def sim(bs,mode,bank=100.0):
    eq=bank; peak=bank; mdd=0; n=0; skipped=0; byday=collections.defaultdict(list); monthly=collections.defaultdict(float)
    for b in bs: byday[b['d']].append(b)
    for d in sorted(byday):
        free=eq; pnl=0
        for b in byday[d]:
            if mode=='flat1': liab=1.0*(b['odds']-1)
            else: liab=mode*eq
            if liab>free or eq<=0: skipped+=1; continue
            free-=liab; n+=1; pnl+=liab*per_liab(b)
        eq+=pnl; monthly[f"{d:%Y-%m}"]+=pnl; peak=max(peak,eq); mdd=max(mdd,(peak-eq)/peak if peak else 0)
    return dict(final=round(eq,2),bets=n,skipped=skipped,maxdd=round(100*mdd,1)),monthly
def stats(bs):
    x=[per_liab(b) for b in bs]; m=S.fmean(x); sd=S.pstdev(x)
    return dict(n=len(x),winrate=round(100*S.fmean(b['won'] for b in bs),2),avg_odds=round(S.fmean(b['odds'] for b in bs),2),
                roi_per_liab=round(100*m,2),t=round(m/sd*len(x)**.5,2))
periods={'2024/25 to now':(date(2024,7,1),date(2027,1,1)),'last 12 months':(date(2025,12,15),date(2026,12,21)),
         '2024/25':(date(2024,7,1),date(2025,7,1)),'2025/26':(date(2025,7,1),date(2026,7,1)),'2026/27 so far':(date(2026,7,1),date(2027,1,1))}
for name,(a,z) in periods.items():
    bs=[b for b in bets if a<=b['d']<z]
    print('\n##',name,stats(bs))
    for mode in ('flat1',0.02,0.05):
        res,mon=sim(bs,mode); print(' ',mode,res)
        if name=='last 12 months' and mode==0.02: print('  monthly',{k:round(v,2) for k,v in sorted(mon.items())})
# bootstrap chance of losing over a year at 2% liability, using all per-bet returns, ~ last-12m bet count
bs=[b for b in bets if date(2025,12,15)<=b['d']]
N=len(bs); allx=[per_liab(b) for b in bets]; rng=random.Random(7); out=[]
for _ in range(4000):
    eq=100.0
    for _ in range(N): eq+=0.02*eq*rng.choice(allx)
    out.append(eq)
out.sort(); print('\nbootstrap 1yr 2% liab: p(loss)',round(sum(e<100 for e in out)/len(out),3),'median',round(out[len(out)//2],2),'5%',round(out[len(out)//20],2),'95%',round(out[-len(out)//20],2))
