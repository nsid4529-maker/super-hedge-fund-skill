"""Evidence for README.md. Inputs, downloaded separately:
  /tmp/fd/<season>-<league>.csv  football-data.co.uk results files (2425, 2526, 2627)
  /tmp/px/<ticker>.json          Yahoo v8 chart, range=20y, interval=1mo
Prints bookmaker-vs-bookmaker arbs, then merger-arb funds against T-bills (BIL).
"""
import csv,glob,json,math,statistics as st,datetime as D
UK=["B365","BW","BF","WH","BFD","BV","PP","SKB","LB","CL"]
def f(r,k):
    try: v=float(r.get(k) or 0); return v if v>1 else None
    except: return None
for s in("2425","2526","2627"):
  for suf in("","C"):
    n=a=0;pr=[];gross=0;ex=0;books=set()
    for p in glob.glob(f"/tmp/fd/{s}-*.csv"):
      for r in csv.DictReader(open(p,encoding="latin-1")):
        q={o:[(f(r,b+suf+o),b) for b in UK if f(r,b+suf+o)] for o in"HDA"}
        if min(len(v) for v in q.values())<3: continue
        n+=1; books|={b for v in q.values() for _,b in v}
        # sanity: drop price >25% over the mean of the others
        S=0
        for o in"HDA":
            m=sum(x for x,_ in q[o])/len(q[o]); S+=1/max(x for x,_ in q[o] if x<=1.25*m)
        if S<1: a+=1;pr.append(1/S-1)
        if all(f(r,"BFE"+suf+o) for o in"HDA"):
            pass
    print(s,suf or"pre",n,"arbs",a,f"{a/max(n,1):.2%}","median",f"{st.median(pr):.2%}" if pr else"-","over1%",sum(x>.01 for x in pr),"over2%",sum(x>.02 for x in pr),"sum",round(sum(pr),3),sorted(books))
def ser(t):
    j=json.load(open(f"/tmp/px/{t}.json"))["chart"]["result"][0]
    return {D.datetime.utcfromtimestamp(x+86400).strftime("%Y-%m"):c for x,c in zip(j["timestamp"],j["indicators"]["adjclose"][0]["adjclose"]) if c}
P={t:ser(t) for t in"MNA ARB MRGR GABCX MERFX SPY BIL".split()}
def ret(t): 
    k=sorted(P[t]); return {b:P[t][b]/P[t][a]-1 for a,b in zip(k,k[1:])}
R={t:ret(t) for t in P}
for t in"MNA ARB MRGR GABCX MERFX".split():
  for lo,hi in(("2007-01","2015-12"),("2016-01","2020-12"),("2021-01","2026-11")):
    m=[k for k in R[t] if lo<=k<=hi and k in R["BIL"] and k in R["SPY"]]
    if len(m)<24: continue
    x=[R[t][k]-R["BIL"][k] for k in m]; y=[R["SPY"][k]-R["BIL"][k] for k in m]
    mx,my=st.mean(x),st.mean(y); b=sum((i-mx)*(j-my) for i,j in zip(x,y))/sum((j-my)**2 for j in y)
    print(t,m[0],m[-1],f"excess {mx*12:.2%} vol {st.stdev(x)*12**.5:.2%} t {mx/st.stdev(x)*len(x)**.5:.2f} beta {b:.2f} alpha {12*(mx-b*my):.2%}")

# £100 in each fund for every 12-month stretch from Dec 2020 to Nov 2026, against T-bills
gaps=[]
for t in "MNA ARB MRGR GABCX MERFX".split():
    k=[m for m in sorted(P[t]) if "2020-12"<=m<="2026-11"]
    w=[(100*P[t][y]/P[t][x],100*P["BIL"][y]/P["BIL"][x]) for x,y in zip(k,k[12:])]
    gaps+=[a-c for a,c in w]
    print(t,len(w),"stretches: average end",round(st.mean(a for a,_ in w),2),"worst",round(min(a for a,_ in w),2),
          "best",round(max(a for a,_ in w),2),"average vs T-bills",round(st.mean(a-c for a,c in w),2))
print("all",len(gaps),"average vs T-bills",round(st.mean(gaps),2),"behind T-bills",round(sum(g<0 for g in gaps)/len(gaps),2))
