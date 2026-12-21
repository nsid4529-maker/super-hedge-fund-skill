"""Yahoo daily closes for every S&P 500 member since 2018. Members that were delisted have no free prices."""
import csv,json,sys,time,urllib.error,urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE.parent/'data/python_deps'))
import pandas as pd
DATA=HERE/'data/equity';RAW=DATA/'raw'
END=int(pd.Timestamp('2026-11-28',tz='UTC').timestamp())
# Old symbol -> symbol that now carries the same company's history.
RENAMED={'ABC':'COR','ANTM':'ELV','BLL':'BALL','COG':'CTRA','FB':'META','FBHS':'FBIN','FLT':'CPAY','GPS':'GAP','PKI':'RVTY','RE':'EG','NLOK':'GEN','SYMC':'GEN','LB':'BBWI','PEAK':'DOC','HCP':'DOC',
         'WLTW':'WTW','DISCA':'WBD','HFC':'DINO','ADS':'BFH','CTL':'LUMN','TMK':'GL','BBT':'TFC','UTX':'RTX','JEC':'J','KORS':'CPRI','PCLN':'BKNG','COH':'TPR','HRS':'LHX','CBG':'CBRE','MMC':'MRSH','BK':'BNY','FISV':'FISV','FI':'FISV','CDAY':'DAY','HCN':'WELL','WLP':'ELV'}
# The symbol was later reused by a different company.
REUSED={'BBBY','PARA'}

def members():
    rows=[(pd.Timestamp(r[0]),set(r[1].split(','))) for r in list(csv.reader(open(DATA/'members.csv')))[1:]]
    return rows

def fetch(old):
    symbol=RENAMED.get(old,old).replace('.','-');path=RAW/f'{symbol}.json'
    if not path.exists():
        url=f'https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?period1=1480550400&period2={END}&interval=1d&events=div%2Csplits'
        for attempt in range(4):
            try:path.write_bytes(urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=30).read());break
            except urllib.error.HTTPError as e:
                if e.code in (400,404):return old,None
                if attempt==3:raise
                time.sleep(3*(attempt+1))
            except OSError:
                if attempt==3:raise
                time.sleep(attempt+1)
    chart=json.loads(path.read_bytes())['chart']['result'][0]
    if 'timestamp' not in chart or 'adjclose' not in chart['indicators']:return old,None
    index=pd.to_datetime(chart['timestamp'],unit='s',utc=True).tz_convert('America/New_York').tz_localize(None).normalize()
    return old,pd.Series(chart['indicators']['adjclose'][0]['adjclose'],index=index,dtype=float)

def main():
    RAW.mkdir(parents=True,exist_ok=True);rows=members()
    names=sorted(set().union(*[s for d,s in rows if d>=pd.Timestamp('2017-12-01')])-REUSED)
    with ThreadPoolExecutor(6) as pool:got=dict(pool.map(fetch,names+['SPY']))
    prices=pd.DataFrame({k:v[~v.index.duplicated()] for k,v in got.items() if v is not None}).sort_index()
    prices.to_parquet(DATA/'adjusted.parquet');missing=[k for k,v in got.items() if v is None]
    print(len(names),'members',len(missing),'without prices:',missing)
    for y in range(2018,2027):
        m=[s for d,s in rows if d<=pd.Timestamp(f'{y}-01-05')][-1];row=prices.loc[:f'{y}-01-10'].iloc[-1]
        print(y,len(m),'members, priced',sum(1 for x in m if x in row and row[x]==row[x]))
    r=prices.pct_change(fill_method=None);print(r.stack().nlargest(8),r.stack().nsmallest(8))
if __name__=='__main__':main()
