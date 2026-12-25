"""Write REPORT.md from results.json, inputs.csv and commentary.csv.  python3 equity-research/value/report.py"""
import csv
import json
from pathlib import Path

HERE = Path(__file__).parent
SIGN = {"USD": "$", "EUR": "€", "KRW": "₩"}
GROUP = {"fund": "Held", "dropped": "Dropped", "other": "Other"}


def pct(v, spec=".0%"):
    return "n/a" if v is None else format(v, spec)


def table(head, rows):
    return "\n".join(["| " + " | ".join(map(str, r)) + " |" for r in [head, ["---"] * len(head), *rows]]) + "\n"


def main() -> None:
    d = json.loads((HERE / "results.json").read_text())
    rows, usual = d["companies"], d["typical"]
    inputs = {r["ticker"]: r for r in csv.DictReader((HERE / "inputs.csv").open())}
    meaning = {r["ticker"]: r["meaning"] for r in csv.DictReader((HERE / "commentary.csv").open())}
    money = lambda r, k: f"{SIGN[r['currency']]}{r[k]:,.0f}" if r[k] >= 20 or r[k] < .005 else f"{SIGN[r['currency']]}{r[k]:,.2f}"
    span = lambda i, k: f"{float(i[k + '_low']):g} / {float(i[k + '_mode']):g} / {float(i[k + '_high']):g}"
    out = [f"""# What each stock is worth: a Monte Carlo test

Prices at the close on 21 December 2026. {len(rows)} companies, 50,000 trials each.

**Only Intuit, Booking and Deckers come out worth clearly more than their price.** Salesforce, Travelers and Samsung are close to fair. The other 18 are priced above what I think their future cash is worth.

**Most large US shares fail this test too.** A made-up company with the middle figures of {usual['companies']} large US companies would be worth {pct(-usual['gap_0.095'])} less than its price at a 9.5% rate. Its price implies a return of about {pct(usual['implied_return'], '.1%')} a year. With 10-year US government bonds paying 5%, the test is strict. So compare each stock with the typical company as well as with its own price.

These are estimates built on my assumptions, not forecasts of the share price or personal financial advice. The adjusted figures are mine, built from company filings.

## Ranking

Ranked on margin of safety, the chance of being worth 30% less than the price, and how narrow the range is. "Held" are the paper Share Fund's picks and "Dropped" are its original picks since removed.
"""]
    out.append(table(["Rank", "Company", "Group", "Price", "Median value", "Gap", "Typical company's gap", "Trials above price", "Trials 30%+ below", "Confidence"],
        [[i, r["name"], GROUP[r["set"]], money(r, "price"), money(r, "median"), f"{r['gap']:+.0%}".replace("-0%", "0%") if abs(r["gap"]) < .005 else f"{r['gap']:+.0%}", pct(r["typical_gap"], "+.0%"), pct(r["above"]), pct(r["below30"]), r["confidence"]]
         for i, r in enumerate(rows, 1)]))
    out.append("## What it means for each business\n\nBusiness, balance sheet and moat are rated apart from the price.\n")
    for r in rows:
        out.append(f"**{r['name']}.** Business {r['quality']}, balance sheet {r['balance']}, moat {r['moat']}. {meaning[r['ticker']]} *What would prove this wrong or change it: {r['breaks'][0].lower() if r['breaks'][:2] not in ('AI', 'HO') and not r['breaks'].startswith(('Coach', 'Gulf', 'Quick', 'A US')) else r['breaks'][0]}{r['breaks'][1:]}.*\n")
    out.append("## Range of values per share\n\nMargin of safety is measured against the median. A minus figure means the price is above it.\n")
    out.append(table(["Company", "P5", "P25", "Median", "P75", "P95", "Margin of safety", "Value from after year 10"],
        [[r["name"], *[money(r, k) for k in ("p5", "p25", "median", "p75", "p95")], pct(r["margin_of_safety"]) if r["median"] > r["price"] / 100 else "none", pct(r["terminal"])] for r in rows]))
    out.append("SpaceX's share is above 100% because it uses cash for most of the first ten years.\n")
    out.append("## What moves the result\n\nThe discount rate is fixed in the main run, then moved by one point on its own.\n")
    out.append(table(["Company", "Three biggest drivers (share of variance)", "Rate", "Gap at 1 point less / more", "Return the price implies"],
        [[r["name"], ", ".join(f"{a} {b:.0%}" for a, b in r["drivers"]), pct(r["discount"], ".1%"), f"{r['low_rate'] / r['price'] - 1:+.0%} / {r['high_rate'] / r['price'] - 1:+.0%}", pct(r["implied_return"], ".1%")] for r in rows]))
    out.append("## What today's price needs\n\nEach side is solved on its own: growth with my margin, then margin with my growth. The comparison group is 835 US companies with over $1bn of sales, 2015 to 2025. It leaves out companies that failed, so the true odds are lower.\n")
    out.append(table(["Company", "Growth needed, 10 years", "Growth I expect", "Large companies that did it", "Its own past", "Margin needed", "Its own years at that margin"],
        [[r["name"], pct(r["implied_sales_10y"], ".1%"), pct(r["expected_sales_10y"], ".1%"), pct(r["often_all"]), f"{pct(r['often_own'])} of {len(r['own_windows'])} {r['own_years']}-year spells" if r["own_windows"] else "too short",
          pct(r["implied_margin"], ".1%"), f"{pct(r['often_margin'])} of {r['margin_years']}"] for r in rows]))
    out.append("## Peer multiples\n\nEnterprise value over operating profit, regressed on growth, return on capital and debt. The fits are weak, so they carry little weight. Fewer than 20 peers is indicative only. SpaceX, Travelers and Skydance have no usable peer figures.\n")
    out.append(table(["Company", "Peers", "R-squared", "Multiple", "Fitted", "Residual"],
        [[r["name"], f"{p['n']}{' (indicative)' if p['n'] < 20 else ''}", f"{p['r2']:.2f}", f"{p['multiple']:.1f}", f"{p['fitted']:.1f}", f"{p['residual']:+.0%}"] for r in rows if (p := r.get("peers"))]))
    out.append("## Bad scenarios\n\nMedian value against today's price in the trials where each one happens. Each company's event is named.\n")
    out.append(table(["Company", "Recession", "Share issue", "Distress", "Company event", "Event"],
        [[r["name"], *[pct(r[f"if_{k}"] / r["price"] - 1, "+.0%") if r[f"if_{k}"] is not None else "n/a" for k in ("recession", "dilution", "distress", "event")], r["event"]] for r in rows]))
    out.append("## Share price behaviour\n\nFor risk and position size only. None of this sets value. Five years of weekly returns against exchange-traded funds that stand in for each factor; falls are over up to ten years.\n")
    out.append(table(["Company", "Market", "Size", "Value", "Quality", "R-squared", "Worst fall", "Fall now"],
        [[r["name"], *[f"{r['factors'][k]:.2f}" for k in ("market", "size", "value_factor", "quality_factor", "r2")], pct(r["factors"]["worst_fall"]), pct(r["factors"]["fall_now"])] for r in rows]))
    out.append("SpaceX has only 28 weeks of prices, so its row means little.\n\n## Inputs and reasons\n\nLow, most likely and high, in percent. Capital is sales gained per 1 of money put in.\n")
    out.append(table(["Company", "Sales, bn", "Margin now", "Growth, year 1", "Growth, years 2-4", "Long-run margin", "Capital", "Tax", "Basis"],
        [[r["name"], f"{float(i['revenue_bn']):,.1f}", f"{float(i['margin_now']):.1%}", span(i, "y1"), span(i, "growth"), span(i, "margin"), span(i, "sales_to_capital"), f"{float(i['tax']):.0%} ±3", i["basis"]] for r in rows for i in [inputs[r["ticker"]]]]))
    out.append(f"""## Method and limits

- **Model:** ten years of cash flow, then a terminal value. Growth fades from year 4 to 1.5-3.5% a year by year 10, below the discount rate and long-run US growth of about 4%. Margins move to their long-run level by year 5.
- **Draws:** bounded, skewed (PERT) ranges. Growth, margin and capital needs are linked. Tax, share count and terminal growth also vary.
- **Discount rate:** 5.0% government bond yield plus a premium for business risk, giving 8.5% to 11.5%. It is not taken from share price swings.
- **Scenarios:** a 50% chance of a recession in five years, plus each company's own event, a large share issue and distress.
- **Stability:** seed 20261221. With 100,000 trials and a new seed, no figure moved by more than {pct(max(r['stable'] for r in rows), '.1%')} of the share price.
- **Share pay** counts as a cost for every company. Write-offs from past purchases do not.
- **Weakest inputs:** the ranges are my judgement. SpaceX, ASM International, Samsung and Eli Lilly had under five years of margins in the data. Skydance's combined figures come partly from a credit research summary.
- **The typical company** is a single central run without bad scenarios, which flatters it by a few points.

## Sources

Accounts come from [SEC company filings data](https://data.sec.gov/) and Yahoo Finance. Prices are Yahoo closes. Guidance and adjustments for the companies added last: [Salesforce Q3](https://investor.salesforce.com/news/news-details/2026/Salesforce-Delivers-Record-Third-Quarter-Fiscal-2027-Results/default.aspx), [Martin Marietta Q3](https://ir.martinmarietta.com/news-releases/news-release-details/martin-marietta-reports-record-third-quarter-2026-results-and), [Lhoist pro forma figures](https://dealroom.co/news/169811-martin-marietta-s-12-9b-lhoist-deal-cuts-pro-forma-2025-eps-to-14-17/), [Tractor Supply Q3](https://www.sec.gov/Archives/edgar/data/0000916365/000091636526000069/ex991-q32026earningsrelease.htm), [Travelers Q3](https://www.sec.gov/Archives/edgar/data/0000086312/000008631226000180/a991pressrelease93026.htm), [Intel Q3](https://www.intc.com/news-events/press-releases/detail/1786/intel-reports-third-quarter-2026-financial-results), [Skydance filings summary](https://sec-api.io/insights/paramount-skydance-skyd-q3-2026-results-before-wbd-and-the-pro-forma-combined-company-sec-filing-analysis) and [Debtwire on Skydance](https://ionanalytics.com/insights/debtwire/skydance-corporation-synergies-alone-wont-hit-leverage-targets-credit-report/). Conflict: [Intuit and Anthropic](https://investors.intuit.com/news-events/press-releases/detail/1305/intuit-and-anthropic-partner-to-bring-trusted-financial-intelligence-and-custom-ai-agents-to-consumers-and-businesses).
""")
    (HERE / "REPORT.md").write_text("\n".join(out))


if __name__ == "__main__":
    main()
