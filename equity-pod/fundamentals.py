"""Company accounts from SEC filings, using at each date only what had already been filed."""
import csv,io,json,sys,threading,time,urllib.error,urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from book import np,pd
import fetch_equity
DATA=fetch_equity.DATA
# The company list as it stood on several dates, so companies that left the index keep a company number and sector.
LISTS=['fa4536b4f263f7e404655caeaf029c623b3b465f','f56f97a09b3200fa01a2db659600021c42b9b59c','6c7eaf866c320635c1a1ff4ff548178f273bb5ae','84248186c41bd3334e03d6fb8a7aba4a81ae9f1c','bb87609adad5ace4fa52ba0f18085f4df68d0631','357006f917b4371bd027fb9c7311fb41a485f8d4']
FLOWS={'revenue':['RevenueFromContractWithCustomerExcludingAssessedTax','Revenues','SalesRevenueNet','RevenueFromContractWithCustomerIncludingAssessedTax'],
       'cost':['CostOfRevenue','CostOfGoodsAndServicesSold','CostOfGoodsSold'],'gross':['GrossProfit'],'income':['NetIncomeLoss','ProfitLoss'],
       'cashflow':['NetCashProvidedByUsedInOperatingActivities','NetCashProvidedByUsedInOperatingActivitiesContinuingOperations']}
LEVELS={'assets':['Assets'],'equity':['StockholdersEquity','StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest'],
        'shares':['WeightedAverageNumberOfDilutedSharesOutstanding','WeightedAverageNumberOfSharesOutstandingBasic','EntityCommonStockSharesOutstanding']}
TAGS={t for group in (*FLOWS.values(),*LEVELS.values()) for t in group}
STALE=220  # days after a period ends when its numbers are too old to use
gate=threading.Lock();last=[0.]

def get(url):
    """One request at a time every 0.2 seconds, under the SEC's published limit of 10 a second."""
    for attempt in range(4):
        with gate:
            time.sleep(max(0,last[0]+.2-time.monotonic()));last[0]=time.monotonic()
        try:return urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'research-backtest/1.0'}),timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code==404:return None
            if e.code==403 or attempt==3:raise
        except OSError:
            if attempt==3:raise
        time.sleep(5*(attempt+1))

def companies():
    """symbol -> (set of company numbers, sector)"""
    out={}
    for sha in LISTS:
        path=DATA/f'list_{sha[:8]}.csv'
        if not path.exists():path.write_bytes(get(f'https://raw.githubusercontent.com/fja05680/sp500/{sha}/sp500.csv'))
        for r in csv.DictReader(io.StringIO(path.read_text())):
            sector=r.get('GICS Sector') or r.get('GICS\xa0Sector') or r.get('Sector');ids=out.get(r['Symbol'],(set(),''))[0]
            out[r['Symbol']]=(ids|{int(r['CIK'])},sector)
    return out

def facts(cik):
    body=get(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010}.json')
    if body is None:return []
    f=json.loads(body)['facts'];rows=[]
    for space in ('us-gaap','dei'):
        for tag in TAGS&set(f.get(space,{})):
            for unit,items in f[space][tag]['units'].items():
                if unit in ('USD','shares'):rows+=[(cik,tag,i.get('start'),i['end'],float(i['val']),i['filed']) for i in items if i['end']>='2015-06-30' and i['form'].startswith(('10-K','10-Q','8-K'))]
    return rows

def download():
    out=DATA/'facts.parquet';need=sorted({c for s,(ids,_) in companies().items() if s in pd.read_parquet(DATA/'adjusted.parquet').columns for c in ids})
    with ThreadPoolExecutor(4) as pool:got=list(pool.map(facts,need))
    d=pd.DataFrame([r for g in got for r in g],columns=['cik','tag','start','end','val','filed'])
    for c in ('start','end','filed'):d[c]=pd.to_datetime(d[c])
    d.to_parquet(out);print(len(need),'companies,',sum(not g for g in got),'without filings,',len(d),'facts')

def last_year(x):
    """Twelve-month total up to the newest period end, from rows with start, end, val. Returns (end, total)."""
    end=x.end.max();now=x[x.end==end];now=now.loc[now.days.idxmax()]
    if 350<=now.days<=380:return end,now.val
    year=x[(x.days.between(350,380))&((x.end-now.start).dt.days.abs()<=8)]
    before=x[((x.end-(end-pd.Timedelta(days=365))).dt.days.abs()<=10)&((x.days-now.days).abs()<=10)]
    if now.days>300 or year.empty or before.empty:return end,np.nan
    return end,year.val.iloc[-1]+now.val-before.val.iloc[-1]

def known(x,t):
    """What a reader had on day t: for every item, the newest figure filed strictly before t."""
    x=x[x.filed<t];out={}
    if x.empty:return out
    for group,flow in ((FLOWS,True),(LEVELS,False)):
        for item,tags in group.items():
            for tag in tags:
                y=x[x.tag==tag]
                if y.empty or (t-y.end.max()).days>STALE:continue
                y=y.sort_values('filed').drop_duplicates(['start','end'],keep='last')
                if flow:end,v=last_year(y[y.start.notna()])
                else:
                    y=y[y.end==y.end.max()].sort_values('start',na_position='first').iloc[-1];end,v=y.end,y.val
                    if item=='shares':out['shares_filed']=y.filed
                if v==v:out[item]=v;break
    return out

def split_factors(symbol):
    path=DATA/f"raw/{fetch_equity.RENAMED.get(symbol,symbol).replace('.','-')}.json"
    chart=json.loads(path.read_bytes())['chart']['result'][0]
    index=pd.to_datetime(chart['timestamp'],unit='s',utc=True).tz_convert('America/New_York').tz_localize(None).normalize()
    close=pd.Series(chart['indicators']['quote'][0]['close'],index=index,dtype=float)
    splits=[(pd.Timestamp(s['date'],unit='s').normalize(),s['numerator']/s['denominator']) for s in chart.get('events',{}).get('splits',{}).values()]
    return close[~close.index.duplicated()].ffill(),splits

def measure(a,cap):
    """Value and quality ratios from one company's known accounts and its market value."""
    g=a.get('gross',a.get('revenue',np.nan)-a.get('cost',np.nan));n=a.get('income',np.nan);c=a.get('cashflow',np.nan);s=a.get('assets',np.nan)
    if not s>0:s=np.nan
    return {'earnings_yield':n/cap,'cash_yield':c/cap,'book_yield':a.get('equity',np.nan)/cap,'gross_profitability':g/s,'return_on_assets':n/s,'cash_backing':(c-n)/s}

def one(job):
    symbol,ids,sector,dates=job;d=pd.read_parquet(DATA/'facts.parquet',filters=[('cik','in',list(ids))]);d['days']=(d.end-d.start).dt.days+1
    close,splits=split_factors(symbol);rows=[]
    for t in dates:
        past=close.loc[:t].iloc[:-1]  # the price the day before the trade
        a=known(d,t) if len(past) else {}
        if not a.get('shares',0)>0:continue
        # Yahoo prices are restated for later splits, so shares filed before a split need the same restatement.
        cap=past.iloc[-1]*a['shares']*np.prod([f for when,f in splits if when>a['shares_filed']])
        if not 5e8<cap<8e12:continue  # outside any S&P 500 company, so the share count was filed in the wrong unit
        rows.append({'name':symbol,'month':t.year*12+t.month,'sector':sector,'cap':cap,**measure(a,cap)})
    return rows

def build():
    from concurrent.futures import ProcessPoolExecutor
    prices=pd.read_parquet(DATA/'adjusted.parquet');prices=prices[prices.SPY.notna()]
    dates=[t for t in prices.groupby(prices.index.to_period('M')).tail(1).index if t>=pd.Timestamp('2017-12-01')]
    jobs=[(s,ids,sector,dates) for s,(ids,sector) in companies().items() if s in prices]
    with ProcessPoolExecutor(6) as pool:rows=[r for got in pool.map(one,jobs,chunksize=8) for r in got]
    d=pd.DataFrame(rows);d.to_parquet(DATA/'fundamentals.parquet');return d

VALUE=['earnings_yield','cash_yield','book_yield'];QUALITY=['gross_profitability','return_on_assets','cash_backing']
def score(d):
    """Rank every ratio against the same sector in the same month, then average; needs two of three in each group."""
    d=d.copy();ranks=d.groupby(['month','sector'])[VALUE+QUALITY].rank(pct=True)
    for name,cols in (('value',VALUE),('quality',QUALITY)):d[name]=ranks[cols].mean(axis=1).where(ranks[cols].notna().sum(axis=1)>=2)
    return d

if __name__=='__main__':
    if not (DATA/'facts.parquet').exists():download()
    d=build();print(d.groupby('month').size().iloc[::12]);print(d.describe(percentiles=[.01,.5,.99]).T.to_string())
    print(d[d.month==d.month.max()].nlargest(12,'cap')[['name','cap','earnings_yield','gross_profitability']])
