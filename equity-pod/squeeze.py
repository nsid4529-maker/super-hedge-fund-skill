"""Free float and short interest for each stock, as published at each date, to spot shorts that could be squeezed."""
import io,sys,time,urllib.error,urllib.request
from concurrent.futures import ThreadPoolExecutor
from book import np,pd
import fetch_equity
from fundamentals import DATA,companies,get,split_factors
import json
# Limits and yearly borrow fees chosen before the run. Free data has no historical borrow fees, so the fees are assumptions.
CROWDED_FLOAT=.10;CROWDED_DAYS=8;SMALL_FLOAT=.50
FEES=[(.20,.10),(.10,.03),(0.,.005)]  # shorted share of the float, fee
PUBLISHED_AFTER=8  # business days from the settlement date until the figure is public (FINRA: the 7th), plus one

def public_float(cik):
    body=get(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010}.json')
    items=[] if body is None else json.loads(body)['facts'].get('dei',{}).get('EntityPublicFloat',{}).get('units',{}).get('USD',[])
    return [(cik,i['end'],float(i['val']),i['filed']) for i in items if i['end']>='2015-01-01']

def short_file(day):
    for back in range(5):
        d=day-pd.Timedelta(days=back)
        if d.weekday()>4:continue
        request=urllib.request.Request(f'https://cdn.finra.org/equity/otcmarket/biweekly/shrt{d:%Y%m%d}.csv',headers={'User-Agent':'research-backtest/1.0'})
        for attempt in range(4):
            try:
                # Some issuer names hold a stray quote mark, so quotes are stripped by hand.
                x=pd.read_csv(io.BytesIO(urllib.request.urlopen(request,timeout=90).read()),sep='|',quoting=3,dtype=str,keep_default_na=False,encoding='latin-1')
                x.columns=x.columns.str.strip('"');x=x[['symbolCode','currentShortPositionQuantity','averageDailyVolumeQuantity']].apply(lambda c:c.str.strip('"'))
                return x.assign(settled=d)
            except urllib.error.HTTPError as e:
                if e.code in (403,404):break
                if attempt==3:raise
            except OSError:
                if attempt==3:raise
            time.sleep(2*(attempt+1))
    raise ValueError(f'No short interest file near {day.date()}')

def download():
    names=[c for c in pd.read_parquet(DATA/'adjusted.parquet').columns if c!='SPY'];known=companies()
    days=[d for m in pd.date_range('2018-01-01','2026-11-01',freq='MS') for d in (m+pd.Timedelta(days=14),m+pd.offsets.MonthEnd(0)) if d<=pd.Timestamp('2026-11-15')]
    with ThreadPoolExecutor(3) as pool:files=list(pool.map(short_file,days))
    x=pd.concat(files).rename(columns={'symbolCode':'symbol','currentShortPositionQuantity':'short','averageDailyVolumeQuantity':'volume'})
    x['symbol']=x.symbol.str.replace('/','.',regex=False).str.replace(r'\s+','.',regex=True)
    wanted=set(names)|{fetch_equity.RENAMED.get(n,n) for n in names}
    x=x[x.symbol.isin(wanted)].copy()
    for c in ('short','volume'):x[c]=pd.to_numeric(x[c])
    x.to_parquet(DATA/'short_interest.parquet');print(len(files),'short interest files,',x.symbol.nunique(),'symbols')
    ids=sorted({c for s in names if s in known for c in known[s][0]})
    with ThreadPoolExecutor(4) as pool:rows=[r for g in pool.map(public_float,ids) for r in g]
    f=pd.DataFrame(rows,columns=['cik','end','value','filed'])
    for c in ('end','filed'):f[c]=pd.to_datetime(f[c])
    f.to_parquet(DATA/'public_float.parquet');print(len(f),'public float figures for',f.cik.nunique(),'companies')

def build(fund):
    """fund: the fundamentals table, whose market value gives today's-basis share counts."""
    si=pd.read_parquet(DATA/'short_interest.parquet').groupby('symbol');pf=pd.read_parquet(DATA/'public_float.parquet');known=companies();out=[]
    for name,rows in fund.groupby('name'):
        close,splits=split_factors(name);later=lambda d:np.prod([f for when,f in splits if when>d])
        new=fetch_equity.RENAMED.get(name,name);parts=[si.get_group(s) for s in dict.fromkeys((name,new)) if s in si.groups]
        s=pd.concat(parts).sort_values('settled').drop_duplicates('settled',keep='first') if parts else None
        p=pf[pf.cik.isin(known[name][0])].sort_values(['filed','end'])
        for r in rows.itertuples():
            month_end=pd.Timestamp(year=(r.month-1)//12,month=(r.month-1)%12+1,day=1)+pd.offsets.MonthEnd(0)
            past=close.loc[:month_end].iloc[:-1];t=close.loc[:month_end].index[-1];shares=r.cap/past.iloc[-1]
            # Share of the company outsiders could trade, measured on the date the company reported it.
            f=p[(p.filed<t)&(p.end>t-pd.Timedelta(days=800))];fraction=np.nan
            if len(f):
                f=f.iloc[-1];then=close.loc[:f.end]
                if len(then):
                    fraction=f.value/(then.iloc[-1]*shares)
                    fraction=np.nan if not .02<fraction<3 else min(1.,fraction)  # outside this range the filing used the wrong unit
            row={'name':name,'month':r.month,'float_fraction':fraction,'short_of_float':np.nan,'days_to_cover':np.nan}
            if s is not None:
                q=s[(s.settled+pd.offsets.BDay(PUBLISHED_AFTER)<t)&(s.settled>t-pd.Timedelta(days=60))]
                if len(q):
                    q=q.iloc[-1];row['short_of_float']=q.short*later(q.settled)/(shares*(1. if fraction!=fraction else fraction));row['days_to_cover']=q.short/max(q.volume,1)
            out.append(row)
    d=pd.DataFrame(out);d.to_parquet(DATA/'squeeze.parquet');return d

def flags(d):
    """Which stocks not to short, and what borrowing them is assumed to cost."""
    d=d.copy();x=d.short_of_float.fillna(0)
    d['no_short']=(x>CROWDED_FLOAT)|(d.days_to_cover>CROWDED_DAYS)|(d.float_fraction<SMALL_FLOAT)
    d['borrow_rate']=np.select([x>a for a,_ in FEES[:-1]],[b for _,b in FEES[:-1]],FEES[-1][1])
    return d

if __name__=='__main__':
    if not (DATA/'public_float.parquet').exists():download()
    d=flags(build(pd.read_parquet(DATA/'fundamentals.parquet')))
    print(d.describe(percentiles=[.01,.05,.5,.95,.99]).T.to_string());print(d.isna().mean());print('flagged',d.no_short.mean())
    z=d[d.month==d.month.max()];print(z.nlargest(10,'short_of_float'));print(z.nsmallest(12,'float_fraction'))
