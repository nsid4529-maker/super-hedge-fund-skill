"""Chance that Ornn's December 2026 H100 average settles above each strike, given the daily values to 20 Dec.
Two simple models bracket the answer. The volatility comes from only 29 daily changes, so treat this as rough."""
import json
import numpy as np
v = np.array([2.89, 2.91, 3.03, 3.16, 3.10, 3.19, 3.07, 3.13, 3.20, 3.13,                       # 21-30 Nov
              2.87, 2.98, 2.92, 3.03, 2.84, 2.85, 2.96, 2.98, 2.90, 2.93, 2.80, 3.02, 2.85,     # 1-13 Dec
              2.71, 2.73, 2.64, 2.52, 2.52, 2.62, 2.63])                                       # 14-20 Dec
dec, left = v[10:], 11
r = np.diff(np.log(v)); rng = np.random.default_rng(0); n = 200_000
rw = v[-1] * np.exp(np.cumsum(rng.choice(r - r.mean(), (n, left)), axis=1))
mu, x = np.log(v).mean(), np.log(v) - np.log(v).mean()          # pulls back to the 30-day mean
phi = (x[1:] @ x[:-1]) / (x[:-1] @ x[:-1]); res = x[1:] - phi * x[:-1]
s, mr = np.full(n, x[-1]), []
for _ in range(left):
    s = phi * s + rng.choice(res, n); mr.append(np.exp(mu + s))
out = {'dec_average_to_20th': dec.mean(), 'ar1': phi, 'lag1_autocorr_of_changes': np.corrcoef(r[1:], r[:-1])[0, 1]}
for name, path in [('random_walk', rw), ('mean_reverting', np.array(mr).T)]:
    a = np.round((dec.sum() + path.sum(1)) / 31, 2)
    out[name] = {f'above_{k:.2f}': float((a > k + 1e-9).mean()) for k in (2.6, 2.7, 2.8, 2.9)}
print(json.dumps(out, indent=1))
