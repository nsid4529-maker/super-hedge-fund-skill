# Industrials, energy, materials and regulated utilities: 22 December 2026

**Result:** longs LMT and EME (both 3/5); short MLM (4/5); reserve short MOS (2/5, I would leave it out by default).
No position in refiners. Paper research, not advice.

Prices are closes for 21 Dec 2026 from Yahoo. `screen.csv` is one session behind: its prices match the 18 Dec close
(MLM 545.24 there, 547.21 on 21 Dec). The screen also uses last year-end's net debt, which badly misleads for MLM, MPC and ALB.
"Yahoo" below means data pulled through the same Yahoo source as `screen.py`. Multiples and scenarios are my arithmetic.

## 1. The industry backdrop

**Oil.** A Gulf war has disrupted supply. The EIA puts Middle East shut-ins at 3.2m barrels a day in November, down from 10.9m in May.
It has Brent averaging $96 in November, $85 in 2027 and $77 by Q4 2027, with stocks building
([EIA, Dec](https://www.eia.gov/outlooks/steo/archives/dec26.pdf)). Brent was about $88 and WTI $81 this week (Yahoo futures).

**Are refining margins at a peak? Yes, and they are already past it.** Futures margin on two barrels of petrol and one of diesel, over WTI (Yahoo, my calculation):

| Date | Margin, $/barrel | Diesel only |
|---|---|---|
| End 2025 | 20 | 32 |
| Late July 2026 | 63 | 88 |
| Mid October 2026 | 56 | 106 |
| Now | 35 | 60 |

- Drivers: war disruption, high freight rates, wide heavy-crude discounts and plants running near full
  ([Argus](https://www.argusmedia.com/en/news-and-insights/latest-market-news/2898859-us-plants-run-hard-margins-triple)).
  Diesel stocks were about 15% below the five-year average while petrol stocks were above theirs
  ([OilPrice, 23 Nov](https://oilprice.com/Energy/Crude-Oil/Americas-Refiners-Drowned-Their-Own-Gasoline-Windfall.html)).
- Q3 margin: MPC $45.70 a barrel against $17.60 a year earlier ([Zacks](https://zacks.com/stock/news/3033223/u-s-refiners-benefit-from-strong-margins-what-s-ahead-in-2027)); VLO $39.24 against $13.14 (OilPrice, above).
- What the price needs: VLO's enterprise value (EV) is about $102bn. EBITDA was $7.0bn in 2024 and $7.9bn in 2025, and $21.1bn in the last 12 months (Yahoo).
  At 6.5x, today's price needs about $15.7bn a year, roughly twice the pre-war level.
- **Why not short them:** at $35 the margin is still well above end 2025, diesel is tight, and VLO cut its share count about 9% in a year (Yahoo).
  After the 2022 peak VLO did not collapse: $127 at end 2022, $130 at end 2023, $123 at end 2024 (Yahoo). A flare-up in the Gulf would hurt a short at once.
- **Why not buy them:** the high cash yields rest on two exceptional quarters. A short needs diesel below about $35 and falling estimates. Revisit then.

**Factories.** The November ISM index was 55.4, the 11th month of growth. New orders rose to 56.9; prices paid stayed high at 70.2
([ISM report](https://www.textileworld.com/textile-world/2026/12/manufacturing-pmi-at-55-4-november-2026-ism-manufacturing-pmi-report/)).

**Construction is two markets.** October spending was down 1.1% on the year. Data centres rose 94% and private power 14%; all other private
non-residential fell 8.5% and housing 6.2% ([AGC](https://www.agc.org/news/2026/12/01/data-centers-power-projects-lead-lopsided-construction-spending-october-uncertain-funding-permitting)).
Planning rose 6.8% in November, though commercial planning was down 11.1% on the year
([Construction Dive](https://constructiondive.com/news/construction-planning-picked-up-november-healthcare-education/876726)).
Contractors to data centres win; suppliers of stone and cement to everything else do not. Diesel, about 61% dearer than a year ago in November
([Fastmarkets](https://www.fastmarkets.com/insights/ip-leader-sees-tough-economy-for-2027-reports-continued-tight-containerboard-supply-in-us/)), squeezes them too.

## 2. Shortlist

| Name | View | Deciding fact |
|---|---|---|
| LMT | Long | Backlog $292bn, from $194bn at year end |
| EME | Long | Contracted work up 47%; no net debt |
| MAS | Near miss, long | 2026 EPS guidance [$4.65 to $4.75](https://www.sec.gov/Archives/edgar/data/0000062996/000006299626000032/a930268-kex99.htm), but about [$85m of tariff refunds](https://nasdaq.com/articles/masco-q3-earnings-call-highlights) flatter it by roughly $0.33 a share |
| NUE | Watch | Q4 EPS guided to [$6.70 to $6.80](https://finviz.com/news/434614/nucor-announces-guidance-for-the-fourth-quarter-of-2026-earnings); near its high on peak-looking steel prices |
| CRH | Watch; possible hedge to MLM | [Cut 2026 EBITDA to $7.8bn to $8.0bn](https://finviz.com/news/411720/crh-misses-and-cuts-its-outlook-then-leans-on-arcosa-velocity-and-a-6-billion-buyback-to-change-the-subject); already down a third |
| FIX | Pass | [59% of revenue from technology](https://finviz.com/news/407457/comfort-systems-posts-a-record-178-billion-backlog-and-raises-guidance-again-as-margins-slip-and-shares-sit-near-30-lower), finance chief leaving; EME is steadier |
| MLM | Short | Hidden cut to the original business, debt more than doubled |
| MOS | Reserve short | Cash burn and curtailed plants, but exposed to a peace rebound |
| IP | Rejected short | See below |
| SRE | Rejected short | [2027 may land in the lower half of $5.10 to $5.70](https://finviz.com/news/417523/sempras-texas-driven-beat-lifts-2026-outlook-but-a-california-ruling-clouds-2027), but that is only about 15x |
| CARR | Rejected short | [Margin squeeze is real, but orders rose about 35%](https://finviz.com/news/411660/carriers-orders-boom-and-sales-guidance-jumps-but-a-refund-aided-beat-and-flat-profit-outlook-expose-a-price-cost-squeeze) |
| ALB | Rejected short | Net debt is only $35m and 12-month free cash flow $1.4bn (Yahoo) |
| IFF | Rejected short | [Softer Q4](https://www.sec.gov/Archives/edgar/data/0000051253/000005125326000039/q32026991pressreleaseofiff.htm), but a food ingredients sale is due by mid 2027 |

APD was read only briefly. AXON and PCAR were searched but their reports not read. CHRW, APD's project risk, CF, EOG and FDX were not researched in depth, so they are neither endorsed nor rejected.

**Why IP is not the short it looks like.** The spin-off of DS Smith completed on [7 December](https://finviz.com/news/430521/international-paper-announces-completion-of-ds-smith-plc-spin-off),
so the screen's debt, sales and margin figures describe a company that no longer exists. Free cash flow is thin ($100m to $200m in 2026) and North American EBITDA guidance fell about $110m
([call](https://s202.q4cdn.com/314366415/files/content_files/IP-3Q26-Earnings-Call-Transcript.pdf)). But a September price rise is still to come through and US supply is tight (Fastmarkets, above).
Short interest is already [9.4% of the float](https://www.marketbeat.com/stocks/NYSE/IP/short-interest/).

## 3. Long: Lockheed Martin (LMT), $609.81, conviction 3

**Financials.** Q3 sales rose 11% to $20.7bn and EPS was $7.97 against $6.95. Backlog was $292.0bn. 2026 guidance: EPS $30.35 to $30.75 and
free cash flow $7.8bn to $8.0bn, raised from $7.0bn to $7.2bn ([release](https://www.sec.gov/Archives/edgar/data/0000936468/000162828026066780/ex991q32026.htm)).
Segment margin was 10.8%. Net debt fell to $14.5bn from $17.6bn at year end (Yahoo). One-off help: the cash figure includes a tax benefit, and Q4 has an extra week
([call](https://singjupost.com/transcript-lockheed-martin-lmt-3q-2026-earnings-results-call/)).

**Management.** Jim Taiclet is chairman and chief executive; Evan Scott is finance chief. The record is mixed: 2025 carried $1.6bn of losses on contracts, none so far in 2026.
There were no buybacks in the first nine months, after the president said in January he [would not permit them](https://finviz.com/news/270245/lmt-stock-whipsaws-after-trump-bans-buybacks-then-calls-for-15-trillion-military-budget).
One insider sold in the last 90 days and none bought ([Equibles](https://equibles.com/stocks/LMT)).

**History.** Peak-to-trough falls on monthly closes: 37% in 2007 to 2009, 13% in 2020, 24% in 2024 to 2026 (Yahoo). Year-end P/E from 2022 to 2025 was 16x to 22x. Today is 20x 2026 guidance, so it is not cheap.

**Value in 12 months** (2027 EPS x multiple + about $14 dividend; EPS are my estimates)
- Bear: $29 x 15 + 14 = **$449** (-26%). Base: $33 x 19.5 + 14 = **$658** (+8%). Bull: $36 x 23 + 14 = **$842** (+38%).

**Catalysts.** Results about 28 January 2027 (estimated, unconfirmed), with 2027 guidance; final prices on PAC-3 and THAAD missiles; next F-35 order; temporary government funding runs to 19 March.

**Against.** Much of the backlog still needs money voted. Defence spending for 2027 is not enacted, and
[Democratic majorities take over in Congress](https://www.steptoe.com/en/news-publications/the-topline-steptoe-appropriations-newsletter-december-11-2026.html).
CSIS thought a separate defence package would land [nearer $60bn than the $350bn requested](https://www.csis.org/analysis/fy-2027-defense-funding-potential-post-midterm-outcomes).
Peace would also hurt the shares.

**Wrong if:** 2027 sales growth is guided below 6% (management sees high single digits); 2027 free cash flow is guided below $7bn; or new contract losses exceed $500m in a quarter.

## 4. Long: EMCOR (EME), $690.30, conviction 3

**Financials.** Q3 revenue rose 28.8% (25.5% excluding deals) to $5.54bn. Adjusted operating margin was 10.5% against 9.4%. Contracted work is $18.57bn, up 47%.
2026 EPS guidance was raised to $34.50 to $35.50 from $32.00 to $33.25. Cash is $775m
([release](https://www.sec.gov/Archives/edgar/data/0000105634/000010563426000132/eme-ex991_2026930xq3.htm)).
Free cash flow was $1.48bn over 12 months, and shares outstanding fell 1.7% (Yahoo). A $34m write-down is excluded from adjusted figures.

**Management.** Tony Guzzi is chief executive and Jason Nalbandian finance chief. Guidance rose again this quarter. Nine-month spending: $797m on deals, $457m on buybacks.
Flag: insiders sold in spring, including [$26.3m by Guzzi under a pre-set plan at about $729](https://massive.com/quote/eme/insider-trading.md). No sales are listed since June.

**History.** Fell 58% in 2007 to 2009 and 31% in 2020 (monthly closes). Year-end EV/EBITDA was 10x to 15x from 2022 to 2025; it is now about 13x. The shares are 27% below their high.

**Value in 12 months.** Base: revenue of $23.7bn (+14%) x 10.1% margin x 0.73 after tax / 43.3m shares = about $40 EPS.
- Bear: $34 x 13 = **$442** (-36%). Base: $40.30 x 19 = **$766** (+11%). Bull: $44 x 22 = **$968** (+40%).

**Catalysts.** Results [expected 28 January](https://www.earningswhispers.com/stocks/eme) (third-party date), with first 2027 guidance; new orders; large customers' spending plans.

**Against.** [Data centres are $8.74bn of contracted work, 47%, and about a third of revenue](https://www.thecerbatgem.com/2026/11/01/emcor-group-q3-earnings-call-highlights.html).
This is partly another AI bet: count it alongside VRT, GEV and any chip longs. Mechanical margins fell 0.8 points as contract terms shifted.

**Wrong if:** contracted work falls from one quarter to the next; adjusted margin drops below 9.3%; or 2027 EPS is guided below $37.

## 5. Short: Martin Marietta (MLM), $547.21, conviction 4

**The point.** In July, guidance was $2.36bn to $2.50bn of 2026 EBITDA, midpoint $2.43bn, [excluding the Lhoist lime business](https://finviz.com/news/374796/martin-marietta-reports-second-quarter-2026-results).
In November the midpoint became [$2.475bn](https://ir.martinmarietta.com/news-releases/news-release-details/martin-marietta-reports-record-third-quarter-2026-results-and), but that includes [about $290m from Lhoist](https://www.webull.com/news/15866354799385600).
So the original business was cut by about **$245m, or 10%**. The release was headlined as a record.

**Financials.** Adjusted EPS fell 11% to $5.47. Profit per ton of stone fell 17%, 8% before depreciation; part of that is the mix of acquired quarries. Like-for-like prices rose only 1.0% (2.7% adjusted for mix) while costs per ton rose 5.1%.
Like-for-like volume fell 1.1%, and Q4 guidance implies a high single-digit fall ([analysis](https://finviz.com/news/416162/martin-marietta-beats-on-lhoist-contribution-but-the-heritage-aggregates-business-is-weakening)).
Net debt went from $5.3bn at year end to $12.7bn, and shares outstanding from 60.1m to 71.1m (Yahoo). The company put debt at [3.7x EBITDA at closing](https://ir.martinmarietta.com/news-releases/news-release-details/martin-marietta-combine-lhoist-north-america-135-billion), with a target below 2.5x within 24 months.

**Management.** Ward Nye is chairman and chief executive, Michael Petro finance chief. Lhoist was bought at about 15x EBITDA including savings not yet made. Buybacks fell to $200m from $450m.
There were [no open-market insider trades in 12 months](https://massive.com/quote/mlm/insider-trading.md), so no signal either way.

**History.** Fell 53% in 2007 to 2009, 32% in 2020 and 32% in 2022 (monthly closes). Year-end EV/EBITDA ran from 14.7x (2022) to 20.5x (2025).
Today it is 16.3x my 2027 estimate: $51.6bn / $3.16bn, where $3.16bn = $2.185bn x 1.07 + $820m guided for Lhoist.

**Value in 12 months** (EBITDA x multiple, less net debt, over 71.1m shares)
- Shares fall most: $3.05bn x 13 - $12.2bn = **$386** (short gains 29%).
- Base: $3.16bn x 14.5 - $12.0bn = **$476** (short gains 13%).
- Shares rise: $3.30bn x 17 - $11.8bn = **$623** (short loses 14%).
- The shares touched [$465 on 14 October](https://finviz.com/news/416162/martin-marietta-beats-on-lhoist-contribution-but-the-heritage-aggregates-business-is-weakening), so the base case is not extreme.

**Short mechanics.** Short interest was [3.4m shares, 4.8% of those outstanding, 3.5 days to cover](https://equibles.com/stocks/mlm/shortinterest) at 13 November. Dividend owed is about $3.34 a year, 0.6%.
Squeeze danger looks low and a takeover unlikely at this size and debt; both are my judgement. Borrow cost was not checked.

**Catalysts.** January price rises; Q4 results and 2027 guidance (February is my guess, date unverified); a slide in diesel would work against us.

**Against.** Local quarries have real pricing power. Management expects mid to high single-digit price rises in 2027 and price ahead of cost again. Cheaper diesel, saving up to about $25m a quarter, and lower interest rates would help fast.
It is also no dearer than Vulcan, at about 17.5x trailing EBITDA.
CRH, at roughly 9x to 10x, could be held against it to remove the construction cycle, but CRH has just cut guidance too.

**Wrong if:** like-for-like prices rise 5% or more in Q1 2027; like-for-like volume turns positive in the first half; or 2027 EBITDA is guided above $3.3bn.

## 6. Reserve short: Mosaic (MOS), $21.98, conviction 2

**Financials.** Q3 adjusted EBITDA was $324m against $806m a year earlier. Phosphate made $49m. The nine-month net loss was $603m, and free cash flow about -$403m
([release](https://www.sec.gov/Archives/edgar/data/0001285785/000128578526000139/pressreleaseq32026-ex991.htm)). Net debt is $5.6bn, up from $4.8bn at year end (Yahoo).
Sulfur in Q4 costs is guided to [$800 to $850 a ton, from $715](https://nasdaq.com/articles/mosaic-q3-earnings-call-highlights), and mines are idled.
RBC [expects minimal free cash flow in 2026 and 2027](https://finimize.com/content/rbc-downgraded-mosaic-as-phosphate-cutbacks-pinched-profits).

**Management.** Bruce Bodine is chief executive. Debt due in 2027 and 2028 was refinanced in August, so there is no near-term funding crunch. Spending is to fall below $1bn in 2027. Insider trades were not checked.

**History.** Fell 76% in 2007 to 2009 and 60% in 2020 (monthly closes).

**Value in 12 months** (EBITDA x 6.5, less net debt, over 318m shares)
- $1.2bn - $5.9bn debt = **$6**. Base $1.6bn - $5.9bn = **$14**. Rise: $2.4bn - $5.7bn = **$31** (short loses 41%).

**Short mechanics.** Short interest was [9.5% of the float](https://www.marketbeat.com/stocks/NYSE/MOS/short-interest/) at 30 September, which is stale. Dividend owed is $0.88, about 4% a year.

**Against.** The EIA expects Gulf output excluding Iran back to pre-war levels by mid 2027. Cheaper sulfur would let plants restart, and with this much debt the shares could jump. That is why I would leave the slot empty unless Q4 results show further cash burn.

**Wrong if:** sulfur contracts settle below $450; phosphate EBITDA tops $150m in a quarter; or free cash flow is positive two quarters running.

## 7. How these fit together

LMT and MOS are both exposed to a Gulf settlement: LMT falls and MOS rises. Holding both doubles that bet, another reason to skip MOS.
Long EME against short MLM isolates the split between data centre work and the rest of construction. EME adds to any AI exposure elsewhere in the fund.
On 25/50/25 weights, my scenarios give only about +7% for each long and about +10% for the MLM short, before costs. These are modest edges, not large ones.

## 8. UNVERIFIED

- Consensus 2027 EPS for LMT and EME. The latest MLM figure found was [$21.29, from 19 October](https://stockanalysis.com/stocks/mlm/forecast/), before the Q3 report.
- Results dates for LMT and EME come from third parties; none found for MLM or MOS.
- Final passage of the funding extension to 19 March. The source, dated 11 December, only expected it.
- Borrow cost for either short; EME short interest; chief executives' start dates and pay terms; any lock-up on the shares issued to Lhoist's owners.
- 2007 to 2009 falls use Yahoo monthly closes and may miss deeper intramonth lows.
- Web pages were read through a summarising tool, and the shared page limit ran out several times. Recheck the MLM guidance figures in the filings before trading.
