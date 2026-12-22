"""Runs the three pre-registered listed-property tests. Usage: reit_tests.py DATA_DIR"""
import json, sys
from statistics import NormalDist
import numpy as np, pandas as pd

D = sys.argv[1]
N = NormalDist()
TRIALS = 32

def load(s):
    d = json.load(open(f'{D}/{s}.json'))['chart']['result'][0]
    i = pd.to_datetime(d['timestamp'], unit='s', utc=True).tz_convert(d['meta']['exchangeTimezoneName'])
    i = i.tz_localize(None).to_period('M')
    q = d['indicators']
    v = q['adjclose'][0]['adjclose'] if 'adjclose' in q else q['quote'][0]['close']
    x = pd.Series(v, index=i, dtype=float)
    x = x[~x.index.duplicated(keep='last')].dropna()
    return x[x.index <= pd.Period('2026-11', 'M')]

def stats(r, rf):
    r = r.dropna(); e = r - rf.reindex(r.index); n = len(r)
    nav = (1 + r).cumprod(); sr = e.mean() / e.std()
    return dict(cagr=nav.iloc[-1] ** (12 / n) - 1, excess_ann=e.mean() * 12, vol=e.std() * 12 ** .5,
                sharpe=sr * 12 ** .5, t=sr * n ** .5, maxdd=(nav / nav.cummax().clip(lower=1) - 1).min(), n=n)

def deflated(r, rf, trials=TRIALS):
    """Bailey and Lopez de Prado, with trial Sharpe variance taken as its sampling value 1/n."""
    e = (r - rf.reindex(r.index)).dropna(); n = len(e); sr = e.mean() / e.std()
    g = .5772156649
    sr0 = n ** -.5 * ((1 - g) * N.inv_cdf(1 - 1 / trials) + g * N.inv_cdf(1 - 1 / (trials * np.e)))
    z = (sr - sr0) * (n - 1) ** .5 / (1 - e.skew() * sr + (e.kurt() + 2) / 4 * sr ** 2) ** .5
    return N.cdf(z)

P = {s: load(s) for s in ['SPY', 'EFA', 'IEF', 'VNQ', 'IUKP.L', 'ISF.L', '^IRX', '^TNX', 'DLR', 'EQIX', 'UMG.AS', 'WMG', 'RSVR']}
R = pd.DataFrame({k: v.pct_change() for k, v in P.items() if k[0] != '^'})
rf = (P['^IRX'] / 1200).shift(1).reindex(R.index).ffill()   # yield known at the prior month-end
P2 = {'US': [('2004-11', '2014-12'), ('2015-01', '2026-11')], 'UK': [('2009-11', '2017-12'), ('2018-01', '2026-11')]}

def cut(x, ab): return x[(x.index >= pd.Period(ab[0], 'M')) & (x.index <= pd.Period(ab[1], 'M'))]
def report(series, periods):
    return {n: {k: stats(cut(v, ab), rf) for k, v in series.items()} for n, ab in zip(['discovery', 'heldout'], periods)}
def timed(asset, on, cost):
    """`on` is known at month-end t and is held in month t+1."""
    pos = on.astype(float).shift(1).reindex(R.index)
    return (pos * R[asset] + (1 - pos) * rf - cost * pos.diff().abs().fillna(0)).dropna()
def trend(s): m = P[s].rolling(10).mean(); return (P[s] > m)[m.notna()]

bench = .4 * R.SPY + .2 * R.EFA + .4 * R.IEF
blend = .9 * bench + .1 * R.VNQ - .0002 / 12
out = {'R1_reit_sleeve': report({'bench': bench, 'blend': blend, 'vnq': R.VNQ}, P2['US'])}
r2 = timed('IUKP.L', trend('IUKP.L'), .002)
out['R2_uk_property_trend'] = report({'timed': r2, 'buy_hold': R['IUKP.L'], 'ftse100': R['ISF.L']}, P2['UK'])
out['R2_uk_property_trend']['deflated_sharpe'] = deflated(cut(r2, ('2009-11', '2026-11')), rf)
m = P['^TNX'].rolling(10).mean(); r3 = timed('VNQ', (P['^TNX'] < m)[m.notna()], .001)
out['R3_rate_signal'] = report({'timed': r3, 'buy_hold': R.VNQ, 'spy': R.SPY}, P2['US'])
out['R3_rate_signal']['deflated_sharpe'] = deflated(cut(r3, ('2004-11', '2026-11')), rf)

a, b = out['R1_reit_sleeve']['discovery'], out['R1_reit_sleeve']['heldout']
verdict = {'R1': a['blend']['sharpe'] > a['bench']['sharpe'] and b['blend']['sharpe'] > b['bench']['sharpe']
           and b['blend']['maxdd'] >= b['bench']['maxdd'] - .01}
for k, n in [('R2', 'R2_uk_property_trend'), ('R3', 'R3_rate_signal')]:
    o = out[n]
    verdict[k] = o['discovery']['timed']['excess_ann'] > 0 and o['heldout']['timed']['excess_ann'] > 0 \
        and o['heldout']['timed']['t'] > 2 and o['deflated_sharpe'] > .9
out['pass'] = {k: bool(v) for k, v in verdict.items()}
out['descriptive_since_2021_09'] = {k: stats(cut(R[k], ('2021-10', '2026-11')), rf) for k in ['UMG.AS', 'WMG', 'RSVR', 'DLR', 'EQIX', 'VNQ', 'SPY']}
print(json.dumps(out, indent=1, default=float))
