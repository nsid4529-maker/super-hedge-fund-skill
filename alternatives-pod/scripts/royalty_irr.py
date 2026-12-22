"""Yearly return on a royalty bought at a multiple of last year's income, if income falls by a fixed share each year.
Multiples are the medians in AltStreet's marketplace data (Aug 2026). No fees, tax or resale value."""
import json

def irr(price, flows):
    lo, hi = -.99, 5.
    for _ in range(200):
        mid = (lo + hi) / 2
        npv = sum(f / (1 + mid) ** (i + 1) for i, f in enumerate(flows)) - price
        lo, hi = (mid, hi) if npv > 0 else (lo, mid)
    return mid

out = {}
for name, mult, years in [('10-year term, 4.38x', 4.38, 10), ('life of rights, 6.91x, 30 years counted', 6.91, 30),
                          ('ANote-like, 8.6% trailing yield, 30 years counted', 1 / .086, 30)]:
    out[name] = {f'income falls {d:.0%}/yr': round(irr(mult, [(1 - d) ** (i + 1) for i in range(years)]), 3)
                 for d in (0, .02, .05, .10, .15, .20)}
print(json.dumps(out, indent=1))
