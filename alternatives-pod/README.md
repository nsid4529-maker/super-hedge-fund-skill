# Alternatives pod: REITs, music royalties, AI compute

Researched 22 Dec 2026 for a UK retail investor. Paper only. Prices are from 21 Dec 2026 and go stale quickly.

| Area | Verdict | Why |
|---|---|---|
| REITs | **Rejected as a rules-based strategy.** Property takeovers go to the takeover-arbitrage strategy | All 3 pre-registered tests failed |
| Music royalties | **Rejected** | Returns depend on how fast songs fade, and the platforms are thin or unregulated |
| AI compute on Polymarket | **Closed to UK users. Watch only** | Polymarket lists the UK as close-only: no new positions |

## 1. REITs

Rules were written in [PREREGISTRATION.md](PREREGISTRATION.md) and committed before any result was computed.
The project's trial count goes from 29 to 32. Returns are a year, above cash where stated.

| Test | 2015-2026 or 2018-2026 result | Verdict |
|---|---|---|
| R1. Put 10% of a 60/40 portfolio into US REITs | Sharpe 0.55, against 0.59 without them. Also worse in 2004-2014 (0.61 against 0.64) | Fail |
| R2. Hold UK property only when it is above its 10-month average | 3.1% a year below cash (t -0.8). Deflated Sharpe 7% | Fail |
| R3. Hold US REITs only when 10-year yields are falling | 1.0% a year above cash (t 0.3). Simply holding them made 4.7% above cash. Deflated Sharpe 21% | Fail |

UK property held throughout lost 3.9% a year from 2018 to Nov 2026, with a 44% fall at worst.

**Discounts.** The median UK REIT trades 26% below its last reported net asset value (24 REITs, excluding two under
offer; [table](results/uk_reit_discounts.csv)). That is not an edge by itself: the discounts are well known, net
asset values lag, and there is no free history to test on. They do attract bidders. The sector
[shrank from 82 to 39 companies in five years](https://quoteddata.com/2026/01/is-there-anything-left-to-buy-the-relentless-consolidation-of-uk-reits/).

**Live property takeovers checked.** Neither is worth buying today.
- Alternative Income REIT: Glenstone is [paying 70p in cash](https://6ix.com/news/offer-closure-and-delisting-update-for-aire),
  and the deal is certain. Recent daily ranges ran from about 67p to 74p, and the only trades on 21 Dec were at 74p. The apparent 2p gain is the bid-offer spread.
- SEGRO: Prologis is [offering 0.0920 of its shares](https://www.investegate.co.uk/announcement/rns/segro--sgro/recommended-combination/9702353)
  for each SEGRO share. That was worth about 927p on 21 Dec, plus a final dividend of up to 22.6p, against a
  950p share price. No gap is left. It would also need a short position in Prologis.

New cash bids for REITs should be judged by the rules in the takeover-arbitrage strategy (`arb-pod/`, PR 15), not here.

## 2. Music royalties

**Buying royalties directly.** The median deal across
[2,552 priced marketplace sales](https://altstreet.investments/blog/what-music-royalties-actually-sell-for-marketplace-data)
went for 6.1 times last year's income. The advertised yield of about 16% isn't the return, because income fades.
In that data 74% of catalogues earned less than their peak year, and 35% earned less than half of it.

Yearly return before fees and tax, with no resale value ([script](scripts/royalty_irr.py)):

| Purchase | Income flat | Falls 5% a year | Falls 10% a year | Falls 15% a year |
|---|---|---|---|---|
| 10-year term at 4.38x | 18.7% | 12.8% | 6.9% | 0.9% |
| Life of rights at 6.91x (30 years counted) | 14.2% | 8.5% | 2.8% | -2.9% |
| ANote-style share at an 8.6% yield (30 years counted) | 7.7% | 2.3% | -3.1% | -8.5% |

No source found reports what buyers actually earned. Royalty Exchange's buyer fees and UK eligibility could not be confirmed.

**ANote Music** (Luxembourg) is the most accessible platform found. It [reports 9.9% a year](https://www.anotemusic.com/news/articles/how-anote-music-works-a-complete-guide-for-investors)
in total since 2020, before fees and tax. That is its own index. It charges 4% to 8% of each payout, says it is
not supervised by the Luxembourg regulator, and selling depends on finding a buyer. UK eligibility isn't stated.

**Listed companies.** Both London-listed royalty funds have been bought out, Round Hill in 2023 and
Hipgnosis in 2024. Hipgnosis had traded at [71p before a 104p bid](https://www.lse.co.uk/rns/recommended-cash-acquisition-of-hipgnosis-flbj8whm94cqlgk.html),
so the money was in the takeover. From Oct 2021 to Nov 2026, Universal Music returned -3.3% a year,
Warner Music -3.0% and Reservoir Media +3.7%, against +12.4% for the S&P 500.

## 3. AI compute on Polymarket

**Access.** Polymarket's [own list](https://docs.polymarket.com/api-reference/geoblock) has the UK as close-only on
the website and the API, and it [bans VPNs](https://help.polymarket.com/en/articles/13364163-geographic-restrictions).
Its separate list for perpetual contracts doesn't name the UK, but says other notices and laws can still apply. That
isn't permission, so it is not treated as a route. Kalshi is reported closed to the UK too. The FCA was
[reported in September](https://www.coindesk.com/policy/2026/09/07/uk-regulator-weighs-easing-financial-prediction-market-ban-times)
to be considering easing its ban, with no date given.

**What trades there.** Monthly markets on the average rental price of Nvidia chips, settled on Ornn's index. The
[December H100 market](https://polymarket.com/event/h100-average-rental-price-in-december-2026) has traded $4.8m.

**Is it mispriced?** One snapshot, late on 21 Dec. The index averaged $2.815 for 1-20 December and last stood at $2.63.

| December average above | Polymarket (Yes price) | Random-walk model | Mean-reverting model |
|---|---|---|---|
| $2.70 | 92% | 74% | 97% |
| $2.80 | 41% | 24% | 38% |
| $2.90 | 5% | 2% | 1% |

The prices sit close to the mean-reverting model. Both models rest on 29 daily changes, so this shows no
clear mispricing, and a UK user couldn't trade it.

**Possible legal route later.** CME has proposed H100 and B200 rental futures. The US regulator's review
[runs to 8 January 2027](https://askthegrid.com/blog/ai-compute-futures). A contract covers 730 GPU-hours, about
$1,900 at today's price. If approved, a UK account at a futures broker might be able to trade them, subject to the broker.

## Caveats
- US T-bills stand in for UK cash in R2, because the Bank of England site was unreachable.
- Net asset values come from a [secondary table](https://www.propertyfundsworld.com/funds/uk-reits/) and are up to 7 months old.
- Polymarket pages were read as stored copies, without order-book depth.

## Rerun
```
sh scripts/fetch_prices.sh DATA_DIR
python3 scripts/reit_tests.py DATA_DIR > results/reit_tests.json
python3 scripts/royalty_irr.py > results/royalty_irr.json
python3 scripts/h100_fair.py > results/h100_fair.json
```
