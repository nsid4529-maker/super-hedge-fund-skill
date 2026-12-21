import sys,json,time,urllib.request,urllib.error
sys.path.insert(0,'/tmp/t212/pods')
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pandas as pd
import fetch_equity as fe
RAW=Path('/tmp/e5b/raw')
P1=int(pd.Timestamp('2009-12-01',tz='UTC').timestamp());P2=int(pd.Timestamp('2021-02-05',tz='UTC').timestamp())
def get(old):
    sym=fe.RENAMED.get(old,old).replace('.','-');path=RAW/f'{sym}.json'
    if path.exists():return old,'cached'
    url=f'https://query1.finance.yahoo.com/v8/finance/chart/{sym}?period1={P1}&period2={P2}&interval=1d&events=div%2Csplits'
    for a in range(6):
        try:
            path.write_bytes(urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'research-script'}),timeout=30).read());return old,'ok'
        except urllib.error.HTTPError as e:
            if e.code in (400,404):path.write_text('{}');return old,'missing'
            time.sleep(5*(a+1))
        except OSError:time.sleep(2*(a+1))
    return old,'fail'
rows=fe.members()
names=sorted(set().union(*[s for d,s in rows if pd.Timestamp('2009-12-01')<=d<=pd.Timestamp('2020-12-31')])-fe.REUSED)
print(len(names),flush=True)
with ThreadPoolExecutor(3) as p:res=list(p.map(get,names+['SPY']))
from collections import Counter;print(Counter(s for _,s in res))
