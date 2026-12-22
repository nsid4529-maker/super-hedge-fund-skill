# Fundamental long/short equity: evidence and costs for a £100 UK account

22 December 2026. "Own calculation" means I computed it from Yahoo monthly prices with dividends. "Inference" means my reasoning, not a source. UNVERIFIED means I could not confirm it.

## Bottom line

- After fees, long/short equity funds have mostly delivered about half the market's movement plus cash. Little or nothing is left over once that is removed.
- Professional buying shows some skill. Shorts show a small gross gain at best, and a typical retail financing charge can be larger than that gain.
- AI stock picking has promising but very short live records. Any backtest on dates a model was trained on is unreliable.
- At £100, financing on the shorts decides whether the structure works. Published rates range from zero (eToro, easy-to-borrow shares) to borrow fee plus 10% a year (Trading 212 help page).

## 1. Fund returns after fees

[UBS bulletin](https://www.ubs.com/us/en/assetmanagement/insights/asset-class-perspectives/hedge-funds/articles/uga-hf-bulletin-nov-2026.html), US dollars, to 30 November 2026:

| | 2026 to date | 3 yr | 5 yr | 10 yr | 10-yr volatility |
|---|---|---|---|---|---|
| HFRI Equity Hedge | 4.20% | 12.51% | 6.78% | 8.05% | 9.00% |
| MSCI World (net) | 7.41% | 17.43% | 10.28% | 12.42% | 14.92% |
| 3-month US T-bills | 3.31% | 4.41% | 3.83% | 2.48% | 2.02% |

- The November figure is an [estimate subject to revision](https://hedgeco.net/news/12/2026/hedge-funds-post-a-third-straight-monthly-loss-as-hfri-composite-falls-an-estimated-0-97-in-november.html). The index gained [17.05% in 2025](https://www.integrity-research.com/2025-year-in-review-hedge-funds-post-strongest-annual-gains-since-2009/).
- The ten years to early 2020 returned only [3.41% a year](https://www.aima.org/asset/905994A5%2D2FC5%2D4FF1%2D9762203514562226).
- The index fell [26% in 2008](https://thehedgefundjournal.com/charting-the-annus-horribilis/), close to this owner's 30% limit. Its exact peak-to-trough fall is UNVERIFIED.
- I found no 20-year figure to 2026, and no current Credit Suisse index figure: UNVERIFIED.

**How much is market exposure? (inference)** Beta cannot exceed the ratio of volatilities, 9.00 / 14.92 = 0.60. A correlation of 0.9 (assumed) gives a beta of 0.54. The market earned 9.9 points a year over cash, so a beta of 0.54 explains 5.4 of the funds' 5.6 points, about 97%. At a correlation of 0.8 it is about 86%. Alpha was therefore roughly 0 to 1 point a year.

**Funds anyone could buy (own calculation, after fund fees, to November 2026, beta against SPY):**

| Fund | From | Return | Worst month-end fall | Beta | Alpha a year (t) | SPY |
|---|---|---|---|---|---|---|
| First Trust Long/Short (FTLS) | Nov 2014 | 8.7% | -13% | 0.53 | +0.7% (0.6) | 13.1% |
| Diamond Hill Long-Short (DIAMX) | Jul 2007 | 5.6% | -37% | 0.65 | -1.6% (-1.2) | 10.5% |
| Boston Partners Long/Short (BPLSX) | Jul 2007 | 10.9% | -33% | 0.64 | +3.7% (1.6) | 10.5% |
| Gotham Absolute Return (GARIX) | Nov 2012 | 9.3% | -17% | 0.59 | +0.1% (0.1) | 14.3% |
| AQR Long-Short Equity (QLEIX) | Sep 2013 | 12.5% | -34% | 0.33 | +6.6% (2.4) | 13.9% |

These are survivors I chose by name, so the group is biased upwards. Only one has alpha that is statistically clear. It is a quantitative fund, not a research-led one. Three of the five fell more than 30%.

## 2. Does stock picking work?

**Best ideas.** Managers' highest-conviction shares beat the market by about [2.8% to 4.5% a year](https://personal.lse.ac.uk/polk/research/BestIdeas.pdf), on 1983 to 2018 holdings. These appear to be before fees, and come from diversified funds. [Acadian's review](https://www.acadian-asset.com/investment-insights/equities/concentrated-portfolio-managers) cites studies finding that concentrated funds themselves do no better, or do worse. Acadian is arguing one side.

**Buying against selling.** Institutional managers averaging $573m show clear skill in buying, but their selling does [worse than selling at random](https://nber.org/papers/w29076).

**Shorts.**
- A [Federal Reserve study](https://www.federalreserve.gov/econres/feds/files/2021022pap.pdf) had full trade records for 21 discretionary long/short funds, 2005 to 2015. Newly opened longs earned about +1% and shorts about -1% (a gain for the short seller) over 125 trading days, after adjusting for four factors. That is roughly 2% a year of short-side skill before financing.
- [Choi, Pearson and Sandy](https://aeaweb.org/conference/2017/preliminary/paper/SQzae4RS) found that hedge fund shorts covered within five days made money, while shorts held longer were indistinguishable from zero. This fund plans to hold for 6 to 18 months.

**AI models.**
- Look-ahead bias is large. In one test, standard models' alpha fell by [15 to 22 points](https://arxiv.org/pdf/2601.13770) outside their training period. That test covered only five shares. A second paper corrected in-sample returns by [as much as 67%](https://arxiv.org/abs/2605.24564), also on five shares.
- Live and favourable: a daily AI ranking of the Russell 1000 found the [top 20 up about 50% against 26%](https://arxiv.org/pdf/2601.11958) over nine months. The bottom 20 were not reliably bad (t = -1.02), and the signal faded at quarterly horizons (t = 1.30). Turnover was about 57% a day.
- Live, written by the vendor: strong buys returned [2.18% a month against 1.15%](https://arxiv.org/html/2604.17327) over 19 months on the S&P 500. The S&P 100 result was not significant (p about 0.17).
- Live and poor: in the Alpha Arena contests, models finished in profit in [6 of 32 results](https://www.business-standard.com/markets/news/ai-bots-auditioning-for-wall-street-trading-are-mostly-losing-money-126050701793_1.html). These were two-week trading contests.
- I found no live evidence at a 6 to 18 month horizon.

## 3. Which fundamentals predicted returns?

Published signals earned [26% less out of sample and 58% less after publication](https://www.gwern.net/doc/economics/2016-mclean.pdf). A 2026 preprint puts the post-publication loss at [47%, with 0.43 to 0.50 of the return retained in larger shares](https://arxiv.org/pdf/2605.23905). When large companies get proper weight, [64% of 447 anomalies](https://www.nber.org/papers/w23394.pdf) are not significant.

The long-run column is from that same replication study unless linked otherwise. The 2010s column is US factor premiums from [Robeco](https://robeco.com/files/docm/docu-robeco-factor-performance-2010-2019-a-lost-decade.pdf); it averages large and small companies equally, so it flatters a large-cap fund.

| Signal | Long run | 2010 to 2019, a year | Use here |
|---|---|---|---|
| Profitability | 0.38% a month (t 2.6) | +1.67%, half the earlier level | Core filter |
| Quality | [0.29% a month, Sharpe 0.47](https://research-api.cbs.dk/ws/portalfiles/portal/60211462/lasse_heje_pedersen_et_al_quality_minus_junk_publishersversion.pdf), 1957 to 2016 | Not found | Core filter |
| Value | 37 of 68 measures not significant | -2.60% | Never alone |
| Momentum | 20 of 57 not significant | +3.45% | Avoid shorting winners |
| Share issuance | Composite: 0.56% a month (t 3.2); two other measures not significant | -0.61% | Warning flag |
| Accruals | 0.27% a month (t 2.1); total accruals not significant | +3.50% | Cash-conversion check |
| Asset growth / investment | 0.46% a month (t 2.9) | +0.22% | Weak flag |
| Analyst revisions | Not collected | +3.69% | Check on shorts |

**Insider trades.** Non-routine insider trades earned [0.82% a month](https://www.nber.org/papers/w16454); routine ones earned nothing. The evidence is older, and its strength in today's large companies is UNVERIFIED.

**Management guidance.** Across 29,559 forecasts issued alongside results (2001 to 2019), investors missed predictable bias at first and [corrected it over about 60 days](https://link.springer.com/10.1007/s11142-022-09683-3). I found no large-company return figure.

**Low-cost US factor funds (own calculation, December 2016 to November 2026):** alpha against SPY was quality (QUAL) -0.4%, value (VLUE) -1.8%, momentum (MTUM) +0.3% and buybacks (PKW) -1.8% a year. None is statistically different from zero. That fits the earlier rules-only version's Sharpe ratio of 0.11.

## 4. How real funds are built

- **Exposure:** Goldman's US fundamental long/short clients ran [207.5% gross and 43.3% net](https://econotimes.com/Goldman-U-S-Long-Short-Clients-Cut-Leverage-as-Tech-Leads-Net-Selling-1774324) in the week to 6 November 2026.
- **Count and split:** in the Federal Reserve sample the median fund held 36 longs and 19 shorts. Shorts were about 30% of the combined book. The planned 8 to 12 longs and 5 to 8 shorts is far more concentrated.
- **Position caps and stops:** I found no reliable survey, so typical rules are UNVERIFIED. The ones below are my judgement.

**Recommended limits (share of the £100):**

| Limit | Level |
|---|---|
| Longs | 75% to 80%, about 10 names |
| Shorts | 25% to 35%, 5 to 7 names |
| Gross / net | At most 115% / 40% to 50% |
| Beta to world shares | At most 0.50, measured and not assumed |
| One long | 8% at entry, 10% maximum |
| One short | 5% at entry, 6% maximum; trim if it grows |
| One industry | 25% gross, 15% net |
| Review | Long down 20% or short up 15% against its sector: re-underwrite in writing within a week |
| Forced cut | Short up 30% from entry: halve or close |
| Fund | Down 12%: halve gross. Down 20%: close shorts and move to a world tracker or cash |

**Check against the 30% limit (inference).** Assume 30% company-specific volatility on longs, 35% on shorts, and 16% on the market. The fund's volatility is then about 12% a year, so a two-standard-deviation year is about -23% before average return. A 50% market crash at 0.48 beta costs 24%, leaving 6 points for bad picks. A net exposure of 60% would use up the whole limit in that crash.

## 5. Costs for a UK resident with £100

### Trading 212

- **Shares:** no commission; [0.15% currency fee per conversion](https://www.trading212.com/legal-documentation/uk/common/Costs-and-Charges-Disclosure_EN.pdf), none on dividends; 0.5% stamp duty on UK purchases.
- **Fractions:** [available on most Invest and ISA shares](https://helpcentre.trading212.com/hc/en-us/articles/9511997937437) at no extra charge. Minimum deposit is [£1 for Invest and ISA, £10 for CFDs](https://wise.com/gb/blog/trading-212-minimum-deposit). The £1 minimum order is UNVERIFIED.
- **ISA:** holds shares but not CFDs, so shorts need a separate, taxable account and separate cash.
- **CFD currency fee:** [0.5% on the profit or loss at closing](https://www.trading212.com/legal-documentation/uk/common/Costs-and-Charges-Disclosure_EN.pdf), not on the whole position.
- **CFD margin:** [maximum leverage of 5:1](https://www.trading212.com/legal-documentation/uk/cfd/Equity-Key-Information-Document_EN.pdf), so at least 20% margin. Positions are closed below 50% of initial margin.
- **Dividends:** [deducted from short positions](https://helpcentre.trading212.com/hc/en-us/articles/11727751837085-How-to-receive-dividends-on-CFD) on the ex-dividend date.
- **Loss rate:** [77% of retail accounts lose money](https://helpcentre.trading212.com/hc/en-us/articles/11727751837085-How-to-receive-dividends-on-CFD) trading its CFDs. An older page says 78%.
- **Overnight interest on short shares: two official pages conflict.**
  - A [help page](https://helpcentre.trading212.com/hc/en-us/articles/18438718955677-How-is-interest-on-short-positions-with-stock-CFDs-calculated) says borrow fee plus a fixed 10% markup, so about 10.5% a year on an easy-to-borrow share. The copy is undated and may be old.
  - The [costs disclosure](https://www.trading212.com/legal-documentation/uk/common/Costs-and-Charges-Disclosure_EN.pdf) example charges 0.00444% a day to short London Stock Exchange Group: about 1.6% a year.
  - In both, the short seller pays. The rate for a US share today is UNVERIFIED and shows only in the app.
- **CFD minimum trade size:** UNVERIFIED. It may rule out £5 shorts in high-priced shares.

### Other platforms

- **eToro:** overnight fee on short shares is [zero when borrowing costs under 10% a year](https://www.etoro.com/help/fees-and-charges/how-are-the-overnight-fees-on-stocks-calculated/), otherwise the borrow cost. Leveraged longs pay 6.4% plus the benchmark. Its fee page lists [$1 or $2 per open and close on shares, and 0.15% each way on "Stock Margin"](https://www.etoro.com/trading/market-hours-fees). Whether either applies to a UK short CFD, and the minimum trade, is UNVERIFIED.
- **Interactive Brokers:** shorts are generally paid interest: [2.64% on small US dollar balances](https://www.interactivebrokers.co.uk/en/trading/ibkr-share-cfds.php), less an extra 1% for retail clients, so about 1.6% (inference), before the borrow fee. 58.9% of its retail CFD accounts lose money. US share orders cost at least [$1.00 fixed, capped at 1% of trade value, or $0.35 tiered](https://www.interactivebrokers.co.uk/en/pricing/commissions-home.php). The CFD commission minimum is UNVERIFIED.

### What to model

| Item | Base | Stress |
|---|---|---|
| US share, round trip | 0.35% (0.30% currency + 0.05% assumed spread) | 0.50% |
| UK share, round trip | 0.60% (0.50% stamp duty + 0.10% assumed spread) | 0.80% |
| Short CFD financing, a year | 10.5% until the app rate is read | Actual borrow + 10% |
| Short CFD financing, alternative | 1.6% if the app confirms it | |
| Short CFD spread, round trip | 0.20% (assumed) | 0.50% |
| Short CFD currency fee | 0.5% of the profit or loss | Same |
| Dividends on shorts | Each company's actual yield | Same |
| US dividend tax on longs | 15% of dividends (UNVERIFIED) | 30% |

With 80% long, 35% short, one full turnover a year and a 1.2% dividend yield on the shorts (assumed), yearly cost is about **£4.40 per £100** at 10.5% financing, or **£1.30** at 1.6%.

**What this means.** At 10.5%, the short book costs about 3.7% of the fund a year in financing. Shorts with the skill seen in the Federal Reserve study (2% a year on 35%) would earn back about 0.7%. On those terms it is cheaper to cut market risk by holding cash: 45% to 50% in longs gives the same net exposure with no financing. Shorts make sense only if the live rate is near zero to 2%, or for rare, strong ideas.

## Tests for the paper fund

1. Record every pick, price and reason before the outcome is known. Never backtest the AI's picks.
2. Compare with a mix of world tracker and cash at the same beta, not with cash alone.
3. Score longs and shorts separately, after financing and dividends.
4. Read the app's overnight rate and minimum size for every short before entering it.
5. Expect a slow verdict. At 9% company-specific volatility, a true 3% a year edge needs about 36 years to reach t = 2 (inference).
