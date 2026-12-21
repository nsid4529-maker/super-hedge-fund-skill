"""Data-quality gates, run before any research or paper run. A failed gate stops the run instead of producing a wrong result.

Added 21 Dec 2026 after a download saved web pages as .xlsx files. Checks: a file is what its name says (not an HTML error or
parking page), prices are not stale or impossible, returns have no unexplained jumps, and filings use filing dates, not
period ends.
"""
from pathlib import Path
import numpy as np,pandas as pd

SIGNATURES={'.parquet':b'PAR1','.xlsx':b'PK\x03\x04','.zip':b'PK\x03\x04','.xls':b'\xd0\xcf\x11\xe0','.json':None,'.csv':None}

class DataError(Exception):pass

def check_file(path,min_bytes=200):
    """Raise DataError if the file is missing, tiny, an HTML page, or lacks its format's magic bytes."""
    p=Path(path)
    if not p.exists():raise DataError(f'{p}: missing')
    head=p.read_bytes()[:512];size=p.stat().st_size
    if size<min_bytes:raise DataError(f'{p}: only {size} bytes')
    low=head.lstrip().lower()
    if low.startswith(b'<!doctype html') or low.startswith(b'<html') or b'<head' in low[:200]:raise DataError(f'{p}: is an HTML page, not data')
    sig=SIGNATURES.get(p.suffix.lower())
    if sig and not head.startswith(sig):raise DataError(f'{p}: does not look like a {p.suffix} file')
    if p.suffix.lower()=='.json' and low[:1] not in (b'{',b'['):raise DataError(f'{p}: not JSON')
    return True

def check_prices(prices,max_stale_days=10,max_daily_move=.6,min_price=.01):
    """Wide price table (dates x names). Returns a DataFrame of problems; empty means clean.
    Stale: the same close for more than `max_stale_days` trading days while the name is live.
    Jump: a one-day move beyond +-max_daily_move that reverses the next day (a typical bad tick)."""
    out=[];p=prices.sort_index()
    bad=(p<=min_price)&p.notna()
    for n in p.columns[bad.any()]:out.append({'name':n,'issue':'price at or below minimum','count':int(bad[n].sum())})
    same=(p.diff()==0)&p.notna()
    run=pd.DataFrame({c:same[c].astype(int).groupby((~same[c]).cumsum()).cumsum() for c in p.columns})
    for n in p.columns[(run>max_stale_days).any()]:out.append({'name':n,'issue':f'stale over {max_stale_days} days','count':int((run[n]>max_stale_days).sum())})
    r=p.pct_change(fill_method=None);rev=(r.abs()>max_daily_move)&((r.shift(-1)*r)<0)&(r.shift(-1).abs()>max_daily_move/2)
    for n in p.columns[rev.any()]:out.append({'name':n,'issue':'jump that reverses next day','count':int(rev[n].sum())})
    return pd.DataFrame(out,columns=['name','issue','count'])

def check_point_in_time(facts,date_col='filed',period_col='end',min_lag_days=1):
    """Filings must be used from their filing date. Flags rows where the filing date is missing or not after the period end."""
    f=facts.copy();lag=(pd.to_datetime(f[date_col])-pd.to_datetime(f[period_col])).dt.days
    return f[(lag.isna())|(lag<min_lag_days)]

def gate(files=(),prices=None,max_problem_share=.02):
    """Run the gates. Files must all pass. Price problems are allowed on at most `max_problem_share` of names."""
    for f in files:check_file(f)
    if prices is not None:
        probs=check_prices(prices);share=probs.name.nunique()/max(prices.shape[1],1)
        if share>max_problem_share:raise DataError(f'{probs.name.nunique()} of {prices.shape[1]} names have price problems:\n{probs.head(20)}')
        return probs
    return pd.DataFrame(columns=['name','issue','count'])
