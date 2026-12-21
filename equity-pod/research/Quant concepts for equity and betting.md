# Measure costs, shrink bets, freeze rules, prove edges

Siddarth's two systems sit at opposite ends of the same question. **The equity pod has no detectable edge: its Sharpe over cash is 0.11 (t = 0.36 even after Lo's autocorrelation adjustment), its deflated Sharpe after 25 tried variants is only 4%, and with realistic ("dear") borrowing costs its Sharpe turns to −0.34 and its alpha to −3.1% a year.** It is already sized at about full Kelly for that tiny Sharpe and adds risk to the S&P 500 holding without adding return. The quant toolkit therefore points to cutting the pod's risk, rerouting short financing, freezing the rules, and running it as an implementation test rather than an alpha source. The betting project is the reverse. Its locked-in strategies (matched betting, and to a lesser degree arbitrage) need execution accounting rather than statistics. Its value-betting rules all lost money on 14,618 real matches, even where they beat the closing line, which confirms that UK football closing prices are close to efficient. Several generic textbook recommendations do not survive contact with the project's own data. Switching the pod's volatility forecast to EWMA would have made it *worse*. An HMM regime layer shows no significant effect. Kelly staking on the best-looking value rule simply lost money more slowly or more quickly. The most useful ideas are the unglamorous ones: count every trial, measure costs and closing-line value, shrink every estimate toward "no edge", and write the rules down before the next month or the next bet. Ernie Chan's legitimately available writing supports the same conclusion. His backtest hygiene, half-Kelly cap, CPPI-style drawdown budget and scepticism about significance tests all transfer. His pairs, intraday and Kalman machinery does not.

## What the project's own tests measured, and why they outrank the textbooks

This report takes each concept in turn, explains it in plain terms, weighs the published evidence, and then lets the project's own measurements decide. Those measurements come from the pod's quant report (monthly, February 2021 to November 2026, 70 months, 25 strategy versions assumed tried) and from the betting study and simulator in the betting repository ([PR 1](https://github.com/nsid4529-maker/super-hedge-fund-skill/pull/1)). Where a textbook rule and the project's numbers disagree, the numbers win, because they describe this book, this universe and this cost stack.

| Headline measurement | Equity pod | Betting project |
|---|---|---|
| Is there an edge? | Sharpe 0.11, t 0.36 (autocorrelation-adjusted), 60% probability true Sharpe > 0, deflated 4% at 25 trials | Every value rule lost money (−2% to −60% per £1); deflated Sharpe ≤ 4% |
| Effect of real costs | Dear borrowing: Sharpe −0.34, alpha −3.1%/yr (t −1.29) | Median exchange commission £36.73 over 8 simulated weeks |
| Best diagnostic | Pod-only excess return vs cash | Closing line value (CLV): +1.1% (t 2.1) on bookmaker rule at 2% EV, but ≈0 or negative on Betfair |
| What works | The S&P 500 itself (Sharpe 0.90, t 2.55) | Matched betting in simulation: median +£345 over 8 weeks, 0% of runs down |
| Data needed to prove the edge | 252 years at the measured Sharpe | 487+ bets on CLV; thousands on profit |

The one comparison that calibrates everything else is the S&P 500 line. Over the same 70 months, the index over cash shows a Sharpe of 0.90, a t-statistic of 2.55 and a 98% probability of a positive true Sharpe. The statistical tools *can* detect a real, strong effect in this window. They simply find nothing in the pod.

## Edge or luck: the statistics that decide whether to keep going

### Probability and expected value are the only lens that matters for betting

**What it is.** Expected value (EV) is the probability-weighted average outcome of a bet or trade. A bet at decimal odds O with true win probability p has EV per £1 of p·O − 1. Bookmaker odds embed a margin (the "overround"), so turning prices into probabilities means removing it ("de-vigging").

**Evidence.** Simple proportional normalisation is the crudest de-vig. The power method "universally outperforms the multiplicative method" and matches or beats Shin's method ([Clarke, Kovalchik & Ingram 2017](https://www.sciencepublishinggroup.com/article/10.11648/j.ajss.20170506.12); [implied vignette](https://search.r-project.org/CRAN/packages/implied/vignettes/introduction.html)). Football closing odds are close to efficient after the margin. In 84,230 matches only 0.14% of bets at average closing odds had a predicted payout above 1, and average payout per £1 was below 1 in every odds decile ([Hegarty & Whelan 2024](https://www.ucd.ie/economics/t4media/WP24_03.pdf)).

**What this project measured.** On 14,618 matches the power method gave the lowest log loss for both market-average closes (0.99287 against 0.99346 multiplicative) and Pinnacle closes (0.99194). Shin was a hair behind. Pinnacle's 3.2%-margin close beat the 5.6%-margin market average under every method. The favourite-longshot bias is clearly present. Selections priced at 0–10% won only 5.4% of the time against 7.6% implied (t −2.89), while 70–100% favourites won 80.0% against 76.6% implied (t 2.79). Backing at the Betfair close still lost money in every band except heavy favourites, which made +0.5% per £1 with a t of only 0.24.

**Pitfalls.** Multiplicative de-vigging overstates longshot probabilities, so a "soft price beats fair price" filter selects longshots and manufactures fake value. The bias is significant in probability terms yet not profitable after Betfair commission.

**Recommendations.** *Betting:* make power the default de-vig, use Shin as a cross-check, and use Pinnacle's close as the reference "true" probability. Treat the favourite-longshot finding as a warning, not a strategy, because the only positive band is statistically indistinguishable from zero. *Equity:* the same discipline applies in a different form. The pod's expected return is its alpha, measured at 0.3% a year (t 0.12) at base costs and −3.1% with dear borrowing. Its EV is not reliably positive, so every pound of risk it takes is a bet without a proven edge.

### Lo's autocorrelation-adjusted Sharpe confirms the pod is noise

**What it is.** The Sharpe ratio is average excess return divided by volatility. Its sampling error is roughly √((1 + ½·SR²)/T) per period, so a t-statistic is about SR × √T. Lo showed that the usual "multiply the monthly Sharpe by √12" rule is wrong when returns are serially correlated ([Lo 2002](https://traders.studentorg.berkeley.edu/papers/The-Statistics-of-Sharpe-Ratios.pdf)).

**Evidence.** In Lo's hedge-fund data, positive autocorrelation overstated annual Sharpe ratios "by more than 65 percent", while negative autocorrelation pushes the other way ([Lo 2002](https://traders.studentorg.berkeley.edu/papers/The-Statistics-of-Sharpe-Ratios.pdf)). With 70 monthly observations, the standard error of an annualised Sharpe is about 0.41. A Sharpe of 0.1 therefore has a 95% interval of roughly −0.7 to +0.9, and proving a true Sharpe of 0.5 at t = 2 would take about 16 years ([Lo 2002](https://traders.studentorg.berkeley.edu/papers/The-Statistics-of-Sharpe-Ratios.pdf); [quant-trading-math](https://github.com/51bodila/quant-trading-math)).

**What this project measured.** The pod's t-statistic is 0.25 under the simple formula and 0.36 after Lo's adjustment. The adjustment slightly *helps* because the series is mildly negatively autocorrelated, but it changes nothing material. At the measured Sharpe, about 252 years of data would be needed to reach significance. Under dear borrowing the t is −1.15.

**Pitfalls.** Measuring the whole portfolio's Sharpe hides the sleeve under the S&P 500's beta. Fat tails and negative skew from momentum crashes and short squeezes widen the true error further.

**Recommendations.** *Equity:* always report the pod-only (or overlay-minus-index) series with simple, Lo-adjusted and Newey–West t-statistics, plus skew and kurtosis. Accept that no realistic retail track record can prove this pod has an edge; it can only reveal a broken one. *Betting:* the same arithmetic applies per bet. Per-bet volatility is roughly √(O − 1) stakes, so a 3% edge at odds of 5 needs about 18,000 bets for t = 2. Profit is the wrong yardstick for a £100 paper project.

### Probabilistic and deflated Sharpe show what 25 tries cost

**What it is.** The probabilistic Sharpe ratio (PSR) is the probability that the true Sharpe exceeds a threshold, allowing for sample length, skew and fat tails. The deflated Sharpe ratio (DSR) raises that threshold to the Sharpe you would expect from the *luckiest* of N worthless strategies ([Bailey & López de Prado 2014](https://papers.ssrn.com/abstract=2460551); [Wikipedia: Deflated Sharpe ratio](https://en.wikipedia.org/wiki/Deflated_Sharpe_ratio)).

**Evidence.** A single-trial Sharpe of 2.5 over five years of daily data carries about 99.99% confidence, but after 89 independent trials it falls below 95%. With 1,000 null trials the luckiest one is expected to show an annual Sharpe of 3.26 ([Bailey & López de Prado](https://escholarship.org/content/qt95t7k79q/qt95t7k79q.pdf)).

**What this project measured.** The pod's PSR against zero is 60%, essentially a coin flip. Its DSR is 10% at 10 trials, **4% at 25** and 2% at 50. With 25 variants on 70 months, the best worthless variant would be expected to show an annualised Sharpe of about 0.8, so the observed 0.11 is far below even the luck hurdle. In betting, the ten value rules scored deflated values of 0–4%.

**Pitfalls.** The trial count is always a lower bound, because ideas rejected in your head and ideas borrowed from papers already selected for success also count. Correlated variants mean the *effective* N is smaller than the raw count, so cluster the variants' returns before deflating.

**Recommendations.** *Equity:* log every variant from now on, record the effective N, and stop adding variants, because each one raises the bar further. Never promote the in-sample best version; keep the one chosen on economic grounds, or an equal blend. *Betting:* compute DSR across all rules, leagues and thresholds tried, and record every filter in a ledger before looking at results.

### Multiple testing has already produced false positives elsewhere in the project

**What it is.** Test enough ideas at a 5% threshold and some will pass by chance. The chance of at least one false win across N tests is 1 − 0.95^N. Bonferroni and Holm corrections tighten the threshold; Benjamini–Hochberg controls the share of false discoveries instead.

**Evidence.** Harvey, Liu and Zhu catalogue hundreds of proposed equity factors and conclude that a new one needs a t-statistic above 3.0 ([NBER w20592](https://nber.org/papers/w20592)). The probability-of-backtest-overfitting method (CSCV) found a 55% chance that a pure-noise seasonal strategy's in-sample winner would underperform out of sample ([Bailey et al.](https://escholarship.org/content/qt4w1110bb/qt4w1110bb.pdf)).

**What this project measured.** With 25 equity variants, the chance that at least one looks significant by luck alone is **72%**. In the short-squeeze study, seven groups were compared; Bonferroni required |t| above 2.69 and **none passed**. In betting, ten value rules gave a 40% chance of at least one spurious winner. One bookmaker rule did show t = 2.1 on CLV, which is exactly the borderline result that multiple testing warns against celebrating.

**Pitfalls.** Slicing betting results by league, odds band or day of week is variant mining under another name. Using PBO to *choose* a strategy overfits again.

**Recommendations.** *Equity:* keep the squeeze filter as tail protection, since there is no statistical evidence that its thresholds add return. Run a shadow book to measure what it costs. Use t > 3 as the bar for any new signal, and run CSCV on the 25-variant matrix as a diagnostic. *Betting:* apply Benjamini–Hochberg across all angles, and treat a single t ≈ 2 among ten rules as a lead to test prospectively, not a finding.

### Bayesian updating says start from zero edge and let evidence move you slowly

**What it is.** Bayesian updating blends a prior belief with new data, weighting each by its precision. For a Sharpe ratio the backtest's weight is roughly τ²/(τ² + SE²), where τ is the prior uncertainty and SE the backtest's standard error.

**Evidence.** Published predictors earn about 26% less out of sample and about 58% less after publication ([McLean & Pontiff via CFA Institute](https://rpc.cfainstitute.org/research/cfa-digest/2016/06/does-academic-research-destroy-stock-return-predictability-digest-summary)). That decay is a strong prior that any backtest overstates live results.

**What this project measured.** With an SE of about 0.41 and a generous prior of 0.2 ± 0.2, the 70-month backtest gets only about 19% weight and the posterior Sharpe is about 0.18. The data barely move the prior, so the prior does all the work. And the prior must be *net of costs*. Under dear borrowing the measured Sharpe is −0.34, which pulls any honest net-of-cost prior toward zero or below. In betting, the market itself is the prior: the de-vigged Pinnacle close is better calibrated than the market average, and every "value" rule that disagreed with Pinnacle's opening price went on to lose money.

**Pitfalls.** An optimistic prior taken from gross academic factor returns quietly assumes away retail costs. A model that disagrees with the sharp close is usually wrong, not early.

**Recommendations.** *Equity:* plan around a net incremental Sharpe of 0 to 0.2 and size for the lower end. Update the prior only on live, cost-inclusive returns. *Betting:* shrink any model probability heavily toward the de-vigged Pinnacle price, p = w·p_model + (1 − w)·p_Pinnacle, with w fitted out of sample and expected to be small ([Constantinou 2022](https://pdf.arxiv.org/pdf/2003.09384)).

### Walk-forward and paper trading verify plumbing, not alpha

**What it is.** Walk-forward validation trains on the past, tests on the next unseen block, then rolls forward. Purging and embargoing remove training data that overlaps the test window. Paper trading is the cleanest out-of-sample test there is.

**Evidence.** "Any counter-overfitting technique used to select an optimal strategy will result in overfitting", and hold-out tests with fewer than 1,000 observations are discouraged ([Bailey et al., PBO](https://escholarship.org/content/qt4w1110bb/qt4w1110bb.pdf)). Chan's Chapter 1 adds the practical pitfalls: look-ahead bias, survivorship bias, unadjusted splits and dividends, consolidated rather than auction closing prices, and unrealistic shorts ([Chan, Wiley Ch1 excerpt](https://catalogimages.wiley.com/images/db/pdf/9781118460146.excerpt.pdf)). He later found that even a once-a-month strategy's Sharpe of 1.5 changed when re-tested on proper closing prices ([Chan blog, Apr 2015](https://epchan.blogspot.com/2015/04/beware-of-low-frequency-data.html)).

**What this project measured.** Twelve more months of monthly paper trading leaves the Sharpe's 95% interval about ±2 wide, and 24 months leaves it about ±1.4. The betting study shows why realism matters as much as sample size. Betfair "value" bets showed a **negative CLV of −1.7% (t −3.2)** at the 0% threshold, which means Betfair opening back prices drift against the bettor before the close. The simulator found that 21 of 36 bookmaker arbs and 10 of 18 cross-exchange arbs were "gone before we acted" on delayed data.

**Pitfalls.** Survivorship bias flatters long mean-reversion books and hurts momentum and short books ([Chan Ch1](https://catalogimages.wiley.com/images/db/pdf/9781118460146.excerpt.pdf)). Value and quality need point-in-time fundamentals lagged by their reporting delay. In betting, the "max" closing price across all bookmakers was never simultaneously available, and same-timestamp fair prices give zero CLV by construction.

**Recommendations.** *Equity:* pre-register the rulebook (universe, signals, rebalance date, costs, squeeze thresholds, benchmark, kill rules) as a dated git commit and treat any change as a new trial. Use live months to check fills, turnover, borrow and financing costs and tracking error against the backtest, with a 36-month review horizon. *Betting:* forward-test with every bet logged (odds taken, time, stake, Pinnacle and Betfair close, result), test only "opening soft price versus Pinnacle closing fair price", and treat anything found on the delayed API key as stale.

## Building the equity book: covariance, weighting, momentum, mean reversion and regimes

### Ledoit–Wolf shrinkage and PCA belong in risk measurement, not weighting

**What it is.** A covariance matrix records how every stock moves with every other. With 237 names and far fewer independent observations, the raw sample matrix is unreliable and cannot be inverted. Ledoit–Wolf shrinkage pulls it toward a simple structured target. Principal component analysis (PCA) finds the few common drivers, the first usually being "the market". The condition number (largest eigenvalue over smallest) measures how much an optimiser would amplify noise.

**Evidence.** Shrinkage raises realised information ratios with nothing else changed ([Ledoit & Wolf](https://econ-papers.upf.edu/en/onepaper.php?id=691)). Sample mean-variance needs roughly 3,000 months of data with 25 assets to beat a simple 1/N portfolio ([DeMiguel, Garlappi & Uppal 2009](https://ideas.repec.org/a/oup/rfinst/v22y2009i5p1915-1953.html)).

**What this project measured.** The sample matrix is singular (condition number effectively infinite). After shrinkage, at an intensity of only 0.08, the condition number is 1,304. Ex-ante book volatility is 8.2% from the sample matrix and 8.0% after shrinkage, so shrinkage changes the *risk number* very little but makes inversion possible. The first principal component carries 30% of the stocks' variance but only **3% of the book's**, which confirms that the beta-scaled short leg neutralises the market as designed (measured pod beta 0.05).

**Pitfalls.** Any optimiser fed the raw sample matrix will produce garbage weights. A condition number above about 1,000 is a warning even after shrinkage.

**Recommendations.** *Equity:* keep equal-weight legs. Use the shrunk matrix only for risk reporting, beta neutrality and factor-exposure checks; log the condition number each month and raise shrinkage if it exceeds about 1,000. *Betting:* PCA has no role, but the underlying idea, that correlated positions are not independent, does. Bets on the same match are mutually exclusive, and bets on the same day are correlated, so they must be sized jointly, not one at a time.

### Equal weight beats mean-variance; risk parity across factors is the one upgrade

**What it is.** Mean-variance optimisation chooses weights from forecast returns and covariances. Risk parity gives each component an equal share of risk, most simply by weighting inversely to volatility.

**Evidence.** In 14 models across seven datasets, none consistently beat 1/N out of sample ([DeMiguel et al. 2009](https://ideas.repec.org/a/oup/rfinst/v22y2009i5p1915-1953.html)). Chan endorses equal-weight linear factor models because equal weights resist "sampling accidents" ([Chan Ch1](https://catalogimages.wiley.com/images/db/pdf/9781118460146.excerpt.pdf)). Beta-scaling a low-beta leg is the betting-against-beta construction ([Frazzini & Pedersen](https://www.nber.org/papers/W16601)), but much of that factor's reported return comes from construction choices ([Novy-Marx & Velikov](https://mysimon.rochester.edu/novy-marx/research/BABAB.pdf)).

**What this project measured.** Nothing directly compares weighting schemes on this book. However, a composite rank weights the four signals equally by rank, not by risk, so the most volatile factor (normally momentum) dominates pod variance.

**Pitfalls.** Mean-variance treats noisy expected returns as facts. Beta-scaling relies on noisy individual betas, which should be shrunk toward 1.

**Recommendations.** *Equity:* keep equal weights within each leg. Either build four sub-books scaled to equal ex-ante volatility and sum them, or keep the composite but cap any one factor at about 40% of pod variance. *Betting:* "allocation" here means where to put £100 of capital. Matched betting earned a median £345 of the simulated £360 total, against £10.84 for bookmaker arbs (12% of runs down) and £4.06 for cross-exchange arbs, so capital and attention should go to matched betting first.

### Momentum earns its place only with crash protection and low turnover

**What it is.** Cross-sectional momentum buys recent winners and shorts recent losers, here using 12-month returns skipping the latest month.

**Evidence.** Momentum has the highest Sharpe among classic factors but the worst crashes. Scaling it by its own recent volatility "virtually eliminates crashes and nearly doubles the Sharpe ratio" ([Barroso & Santa-Clara](https://econpapers.repec.org/RePEc:eee:jfinec:v:116:y:2015:i:1:p:111-120)). Crashes cluster in "panic" states after market falls with high volatility, when the short-loser leg behaves like a short call on a rebounding market ([Daniel & Moskowitz](https://www.nber.org/papers/w20439)). Chan gives four causes of momentum, including slow diffusion of information and forced fund flows. He finds momentum strategies harder to build and lower-Sharpe than mean reversion ([O'Reilly Ch6 preview](https://www.oreilly.com/library/view/algorithmic-trading-winning/9781118746912/OEBPS/9781118746912_epub_c06.htm); [Investing.com review](https://www.investing.com/analysis/book-review:-algorithmic-trading-168692)). He also warns that after crises "we shouldn't be trading trend strategies for a while" ([Chan blog, Jul 2013](https://epchan.blogspot.com/2013/07/momentum-crash-and-recovery.html?m=1)). Anomalies with one-sided monthly turnover under 50% mostly survive costs, and high-turnover ones mostly do not ([Novy-Marx & Velikov 2016](https://www.nber.org/papers/w20721)).

**What this project measured.** The 70-month window does not isolate momentum's contribution. The S&P 500 universe and post-publication decay predict a weak spread ([McLean & Pontiff](https://econpapers.repec.org/RePEc:bla:jfinan:v:71:y:2016:i:1:p:5-32)), which fits the pod's 0.11 Sharpe.

**Pitfalls.** Momentum's monthly turnover is the highest of the four factors, and its short-loser leg has the most convexity against you after crashes.

**Recommendations.** *Equity:* compute momentum's own live and backtest Sharpe net of costs. Add rank buffers (enter in the top 20%, exit only below 30–40%), scale the momentum sub-book by its own volatility, and keep it smaller than value, quality and low-vol. *Betting:* the analogue is odds "steam", where prices shorten as information reaches sharp books first. The bookmaker rule's positive CLV (+1.1% to +3.4%) shows that the bet direction often anticipated the close, but that was still not enough to overcome the price paid.

### Mean reversion, cointegration and half-life: one useful number, little else

**What it is.** A mean-reverting series is pulled back toward an average. Two prices that are individually random walks are cointegrated if some combination of them is stationary. The half-life, −ln 2 divided by the speed of reversion, says how long a deviation takes to halve.

**Evidence.** Chan tests mean reversion with ADF, the Hurst exponent and the variance ratio. He uses the Ornstein–Uhlenbeck model "only… to extract the halflife", uses Kalman filters where "there is no true cointegration", and notes these "need constant rebalancing" ([Chan blog, Nov 2013](https://epchan.blogspot.com/2013/11/cointegration-trading-with-log-prices.html?m=1)). He calls stock pairs difficult and prefers time stops of about 3–4 half-lives to price stops for mean-reversion trades ([Chan blog, Jan 2007](https://epchan.blogspot.com/2007/01/what-is-your-stop-loss-strategy.html)). His Hurst analysis shows assets switching between momentum and mean reversion depending on horizon ([Chan blog, Apr 2016](https://epchan.blogspot.com/2016/04/mean-reversion-momentum-and-volatility.html?m=1)).

**What this project measured.** The most useful half-life in the project is not a price spread but volatility. The GARCH fit on the book's daily returns (alpha 0.046, beta 0.939) implies that **a volatility shock halves in about 46 trading days**, roughly two months. A monthly-rebalanced book with a slow forecast is therefore not badly out of step with how quickly its own risk decays.

**Pitfalls.** Pairs and Kalman-hedged spreads trade too often for a retail book paying spread, FX and borrow. In betting, arbitrage converges by settlement, so stationarity tests answer a question nobody needs to ask.

**Recommendations.** *Equity:* do not add pairs or short-horizon reversal. Use the 46-day volatility half-life to set how often to recheck risk; a mid-month check is enough. *Betting:* skip cointegration tooling. The one transferable idea is timing: estimate how quickly soft prices converge toward the sharp close, and bet early in that window.

### Hidden Markov regimes describe the past and predict nothing yet

**What it is.** A hidden Markov model (HMM) assumes the market switches between unobserved states, such as calm and rough, each with its own return distribution, and infers which state it is probably in.

**Evidence.** HMMs identify past volatility regimes well, but out-of-sample evidence for timing equity factors with them is thin and comes mostly from working papers and theses ([arXiv 2410.14841](https://arxiv.org/html/2410.14841v1); [JRFM 2020](https://www.mdpi.com/1911-8074/13/12/311/htm)). The Daniel–Moskowitz panic state is a simpler observable regime that does forecast momentum crashes ([NBER w20439](https://www.nber.org/papers/w20439)). Chan's recent conditional-optimisation work reports gains, but in vendor-authored, short tests with no independent replication ([Chan blog, Oct 2022](https://epchan.blogspot.com/2022/10/conditional-portfolio-optimization.html)).

**What this project measured.** A two-state model on daily S&P 500 returns finds a calm state (10% annual volatility, 98.2% daily persistence) and a rough state (30%, 95.6%). The pod made 1.6% a year in months that started calm and −0.7% in months that started rough, but the **t-statistic of the difference is 0.30**. The model was fitted on the whole history, so even that is a description, not a signal.

**Pitfalls.** Using smoothed rather than real-time ("filtered") probabilities is look-ahead bias. Few regime switches and many parameters mean severe overfitting.

**Recommendations.** *Equity:* do not add an HMM layer. If a regime rule is wanted, use the transparent Daniel–Moskowitz condition (cut momentum when the trailing 24-month market return is negative and market volatility is in its top third) and test it with real-time data only. *Betting:* no role, beyond monitoring whether a league or season behaves differently, which is itself a multiple-testing trap.

## Sizing and survival: volatility, Kelly, tail risk, drawdowns and costs

### Keep the 24-month volatility forecast; the data reject switching to EWMA

**What it is.** Volatility targeting scales exposure so forecast risk stays near a target, here 10% a year. EWMA weights recent returns more heavily, with a decay of 0.94 for daily data. GARCH adds mean reversion toward a long-run level.

**Evidence.** Volatility-managed portfolios showed large alphas in Moreira and Muir's tests ([NBER w22208](https://www.nber.org/papers/w22208)). But across 103 strategies, realistic out-of-sample versions "usually earn lower Sharpe ratios" than unmanaged ones ([Cederburg et al. 2020](https://econpapers.repec.org/RePEc:eee:jfinec:v:138:y:2020:i:1:p:95-117)). The exception is momentum, where volatility scaling reliably cuts crashes ([Barroso & Santa-Clara](https://econpapers.repec.org/RePEc:eee:jfinec:v:116:y:2015:i:1:p:111-120)). Generic advice therefore favours a faster daily EWMA or GARCH forecast over a slow trailing window.

**What this project measured, and why it overrides the generic advice.** In the pod's own out-of-sample test against next-month outcomes, the current trailing-24-month forecast was well calibrated: the standard deviation of standardised surprises was 0.94 (1.0 is perfect), with 3% beyond two standard deviations. The **EWMA daily forecast was the worst** of the four, at 1.12, with 7% beyond two standard deviations and the worst QLIKE score (−6.398, where lower is better). The holdings-based 252-day sample covariance had the best QLIKE (−6.493) and a calibration of 1.04, with Ledoit–Wolf close behind (−6.478, 1.07). **The data do not support switching to EWMA or GARCH.** The 46-day GARCH half-life explains why: this book's risk does not swing fast enough to reward a twitchy forecast.

**Pitfalls.** Expecting volatility targeting to raise the Sharpe rather than simply stabilise risk. Leverage caps matter, because a calm spell drives the scale factor up.

**Recommendations.** *Equity:* keep the trailing-24-month forecast as the sizing input. Add the holdings-based 252-day (or Ledoit–Wolf) forecast as a cross-check, and investigate whenever the two differ by more than about 30%. Apply volatility scaling specifically to the momentum sub-book. *Betting:* volatility targeting maps to capping total open liability as a share of bankroll (20–30%), rather than to any forecast.

### Kelly sizing says the pod is too big and the value bets should not be made

**What it is.** The Kelly criterion picks the bet size that maximises long-run growth. For continuous returns, the optimal leverage is mean excess return divided by variance, and the resulting portfolio volatility equals the Sharpe ratio. For a single bet it is edge divided by (odds − 1). Betting twice Kelly gives zero growth, and fractional Kelly trades some growth for much lower drawdowns ([MacLean, Thorp & Ziemba](https://www.stat.berkeley.edu/~aldous/157/Papers/Good_Bad_Kelly.pdf)). When probabilities are estimated rather than known, the optimal bet is a shrunken Kelly bet ([Baker & McHale 2013](https://pubsonline.informs.org/doi/fpi/10.1287/deca.2013.0271)). Chan caps leverage at half Kelly because of estimation error, says "it is never advisable to set L to be more than K/2", and notes his Gaussian formula is "valid only if the P&L distributions are Gaussian", which win/lose bets are not ([Chan blog, Feb 2009](https://epchan.blogspot.com/2009/02/kelly-formula-revisited.html); [Chan blog, Apr 2010](https://epchan.blogspot.com/2010/04/how-do-you-limit-drawdown-using-kelly.html?m=1)).

**What this project measured (equity).** Continuous Kelly gives 7.2x for the S&P 500 and 5.3x for the overlay at base costs. With dear borrowing the overlay's Kelly is 3.9x, falling to **1.1x if the mean is one standard error lower**. These large numbers reflect an unusually strong 2021–26 market (S&P Sharpe 0.90). They are not a licence to lever. The pod alone, with a Sharpe of 0.11 at a 10% volatility target, is already at about **full Kelly for its point estimate**, and at zero for any net-of-cost estimate below zero. Log growth at 1x shows the pod's real contribution: 14.2% a year for the overlay at base costs against 13.8% for the index, a gain of 0.4 points, but **10.9% with dear borrowing, a loss of nearly 3 points**.

**What this project measured (betting).** Staking £100 on the bookmaker rule with a 4%+ edge threshold, an edge that turned out not to exist, gave the expected pattern. Flat £2 stakes ended at £68.48 with a 48.3% drawdown. Full Kelly ended at £81.99 with a 50.2% drawdown. Half Kelly ended at £86.14, and quarter Kelly at £98.58 after only seven bets, because most quarter-Kelly stakes fell below the minimum. Kelly on a phantom edge does not create profit. Small fractions simply limit the damage. These replays place bets one at a time although many ran on the same day, which understates simultaneous exposure.

**Recommendations.** *Equity:* halve the pod's volatility target to about 5% (half Kelly at best) and keep the S&P 500 core unlevered. Raise the target only if three years of live, cost-inclusive Sharpe exceed about 0.3. *Betting:* use quarter Kelly with a per-bet cap of 5%, skip bets whose Kelly stake falls below the exchange minimum, solve same-match bets jointly with a log-utility optimiser, and stake nothing on value rules until CLV has proved an edge. For matched betting and true arbitrage, outcome risk is hedged and Kelly is irrelevant; the constraints are liability, stake limits and account restrictions.

### Expected shortfall shows the 8% worst-month limit is already at the edge

**What it is.** Value at risk (VaR) is the loss exceeded only, say, 5% of the time. Expected shortfall (ES) is the average loss in that worst 5%. Basel's trading-book rules replaced 99% VaR with 97.5% ES to capture the tail beyond the cut-off ([BIS MAR33](https://www.bis.org/committees/bcbs/basel-framework/81304/chapter.pdf)). Cornish–Fisher adjusts a normal VaR for skew and fat tails.

**What this project measured.** For one month at 95%, the overlay's historical VaR is 7.0% and its ES **8.0%**, exactly the pod's worst-month limit. The normal-distribution VaR (5.9%) understates the historical figure by over a point, and Cornish–Fisher (6.3%) closes only part of that gap. The overlay's tail is fatter than the index's (historical ES 8.0% against 6.1%). The pod alone has a historical VaR of 2.4% but an ES of 4.8%, double its VaR, and its **worst month was −9.2%, already beyond the 8% limit**.

**Pitfalls.** Normal-distribution risk numbers understate tails for momentum and short books. Cornish–Fisher breaks down when skew or kurtosis are extreme.

**Recommendations.** *Equity:* replace any normal-distribution worst-month check with historical ES of current holdings over at least ten years of daily data, and size so that ES stays within the limit. Treat the measured −9.2% month as proof that the limit is not currently binding as intended. *Betting:* VaR is irrelevant for hedged trades. For any unhedged value stake, report Monte Carlo ruin probability instead; with £2 flat stakes, a true 3% edge at odds of about 2.5 still carries roughly a 12% chance of ruin, and with zero edge ruin becomes certain over a long horizon.

### Drawdown rules should trigger reviews, not automatic liquidation

**What it is.** A drawdown is the fall from a previous peak. Stop rules cut exposure after a set loss. CPPI keeps a fixed "cushion" of capital at risk and resets it at new highs.

**Evidence.** If returns are a random walk, stop-loss rules always reduce expected return. They help only when returns show momentum or regime persistence ([Kaminski & Lo 2014](https://econpapers.repec.org/RePEc:eee:finmar:v:18:y:2014:i:c:p:234-254)). Factor drawdowns are often followed by sharp rebounds, the case where stops hurt. Chan's alternative is to trade only D% of equity as a sub-account at Kelly leverage and reset at each new high, which is "*not* equivalent to just using a leverage of L=K*D%" ([Chan blog, Apr 2010](https://epchan.blogspot.com/2010/04/how-do-you-limit-drawdown-using-kelly.html?m=1)). He supports stops for trend strategies but prefers time-based exits for mean reversion ([Chan blog, Jan 2007](https://epchan.blogspot.com/2007/01/what-is-your-stop-loss-strategy.html)).

**What this project measured.** The overlay's maximum drawdown was −15.3% (11 months under water) against −14.4% (17 months) for the S&P 500. With dear borrowing it was −16.1% with **24 months under water**. The pod alone fell 9.2% at worst, so a 12% de-gross rule applied to the pod would never have fired, while the same rule applied to the combined fund would have. In betting, the flat-stake replay fell 48% and spent 119 bets under water.

**Pitfalls.** With a near-zero true Sharpe, a 20% stop is likely to be hit eventually by chance alone, often near a low point.

**Recommendations.** *Equity:* state clearly whether drawdown rules apply to the pod or the fund. Make the 12% trigger a pre-committed de-gross to half risk with a written re-entry rule (for example after three months or on recovery to 6%). Make the 20% level a mandatory review of whether live results have diverged from the backtest by more than two standard errors, not an automatic exit. Chan's CPPI framing fits well: treat the pod as a fixed slice of wealth at risk on top of the core. *Betting:* run the bankroll as a CPPI-style sub-account. Never top it up after losses, and halt value betting if cumulative CLV turns negative rather than reacting to profit and loss.

### Financing, not market impact, decides whether the pod makes money

**What it is.** Trading costs include spreads, commissions, market impact (the price moving against your own order) and, for leveraged books, financing and borrow fees. Impact scales roughly with the square root of order size relative to daily volume ([Tóth et al. 2011](https://www.arxiv.org/abs/1105.1694v3)).

**Evidence.** For a $20k order in a name trading $500m a day, square-root impact is about 1.3 basis points, which is negligible. Rank buffers are the most effective simple cost reducer ([Novy-Marx & Velikov](https://www.nber.org/papers/w20721)). IG's share CFDs charge a 3% admin fee around the benchmark rate on both long and short positions, plus a stock-specific borrow charge on shorts ([IG UK](https://www.ig.com/uk/help-and-support/spread-betting-and-cfds/fees-and-charges/why-is-overnight-funding-charged-and-how-is-it-calculated-)). On roughly 1.3x of extra gross exposure, that admin fee alone could cost several percent of capital a year.

**What this project measured.** This is the single most decisive result in the equity work. Moving from base to dear borrowing assumptions turns the overlay's alpha from **+0.3% to −3.1% a year**, the Sharpe from +0.11 to −0.34, and the longest time under water from 11 to 24 months. In betting, the simulator's median exchange commission was £36.73 against £360 of profit, about 10%. Of the bookmaker arbs spotted, 21 of 36 were gone before the simulator could act, and four placed arbs had a slipped second leg. Of 100 matched-betting trades, 10 had a slipped second leg.

**Pitfalls.** Backtests that ignore borrow availability and recall risk on short legs ([Chan Ch1](https://catalogimages.wiley.com/images/db/pdf/9781118460146.excerpt.pdf)). Arbitrage margins of 1–3% vanish with a void probability of only 1–2.5% on the bookmaker leg.

**Recommendations.** *Equity:* route shorts through direct stock borrow (for example at IBKR) rather than 3%-admin CFDs, unless the all-in CFD short cost is verified below 1%. Add buy/hold rank buffers to every leg. Record realised financing, borrow and trading costs monthly against gross alpha, and shrink gross exposure whenever costs exceed it. *Betting:* model 5% Betfair and about 2% for other exchanges, a one-tick slippage probability on the lay leg, a void probability on bookmaker legs, and per-bookmaker stake caps. Count only arbs with more than 2% margin after these haircuts, and prefer 2% exchanges when their price is within a tick of Betfair.

## Betting validation: closing line value, restrictions and what the simulator can and cannot claim

Closing line value deserves its own section because it is the betting project's equivalent of the deflated Sharpe: the one statistic that converges fast enough to matter. CLV is the ratio of odds taken to the de-vigged closing odds, minus one. Its per-bet standard deviation is about 0.1, against about 1.0 for profit and loss, so a consistent edge can show up in tens to hundreds of bets rather than thousands ([Buchdahl, "CLV demystified"](https://pod-d614f9k2t-pod-team.vercel.app/blog/closing-line-value--clv-demystified-by-expert-joseph-buchdahl)). That source is a mirror copy of uncertain provenance and should be checked against Buchdahl's own publications. The counter-evidence is serious. In 3,670 NBA games, three of five positive-CLV deciles were unprofitable, and only the top decile earned meaningfully (about 11%). Whelan calls the belief that CLV guarantees long-run profit "largely wrong" ([Whelan](https://www.karlwhelan.com/?p=2595)).

The project's own numbers land squarely between the two views. The bookmaker rule at a 2% EV threshold beat Pinnacle's close by 1.1% (t 2.1) yet lost 2.2% per £1. At a 6% threshold, CLV was 3.4% (t 2.1) but the loss was 25.3%. **Positive CLV against Pinnacle's close was necessary but nowhere near sufficient**, because the "expected EV" measured against Pinnacle's *opening* price (4.2% to 9.1%) was mostly illusory: openers are noisy, and the close corrected them. Raising the EV threshold mainly selected longer odds (average odds rose from 4.35 to 10.18), which is the favourite-longshot trap in action. On Betfair, CLV was zero or negative throughout. A 2017 study that did beat soft bookmakers (8.5% on 265 real bets) also had its accounts restricted to stakes as low as $1.25 within months, and its combined result was only 1.34 standard deviations above chance ([Kaunitz, Zhong & Kreiner](https://pdf.arxiv.org/pdf/1710.02824)).

The simulator's matched-betting result (median £345 over eight weeks on £100, no losing runs, worst drawdown about £1) is real arithmetic but not market evidence. Matched betting locks in a known profit per offer: a qualifying bet typically costs a few percent of stake (about 2.6% at even odds with 5% commission, 1% with 2% commission), and a stake-not-returned free bet laid at odds of about 5 retains about 77% of its face value. The return is therefore limited by the finite pool of sign-up offers and by account restrictions (median 3 of 12 bookmakers restricted in eight weeks), not by statistics. The £45-a-week median cannot persist once the offers run out. UK gambling winnings are untaxed for customers ([Gambling Commission](https://www.gamblingcommission.gov.uk/about-us/freedomofinformation/winnings-from-gambling-for-customers)), and bookmakers must settle bets under published rules, including palpable-error clauses ([Gambling Commission](https://www.gamblingcommission.gov.uk/licensees-and-businesses/page/settling-bets-in-accordance-with-published-rules)). Those clauses are exactly what makes the arbitrage legs risky. Validation for these strategies is a reconciled ledger of expected against realised profit per trade, void rates, slippage and capital tied up in liability. A significance test adds nothing.

## Ernie Chan and Warren Buffett: what to borrow and what to leave

Chan's 2013 book is mostly about higher-frequency, instrument-specific trading: stock and ETF pairs, buy-on-gap, opening-gap and news momentum, futures roll returns, FX crosses and Kalman market-making ([O'Reilly TOC](https://oreilly.com/library/view/algorithmic-trading-winning/9781118746912)). This report used only the publisher's Chapter 1 excerpt, O'Reilly previews, Chan's own blog and published reviews; unauthorised copies of the book were not used. Little of the book's strategy content suits either system, but four ideas transfer cleanly. First, his backtest hygiene list (survivorship, look-ahead, auction prices, short constraints, data errors creating "fictitious profits") is a ready-made audit for the pod, and his "use the venue's real executable prices" maps directly onto stale betting odds and phantom arbs ([Chan Ch1](https://catalogimages.wiley.com/images/db/pdf/9781118460146.excerpt.pdf)). Second, his half-Kelly cap and CPPI drawdown budget fit the pod-on-a-core structure and a ring-fenced betting bankroll. Third, his own later verdict that hypothesis testing of backtests is "quite meaningless and often misleading" as proof of a good strategy, though still useful for rejecting weak ones, is exactly how to read the pod's numbers: they reject nothing and prove nothing ([Chan blog, Jan 2013](https://epchan.blogspot.com/2013/01/the-pseudo-science-of-hypothesis-testing.html?m=1)). Fourth, his short-interest test (long most-shorted, short least-shorted S&P 500 names) earned about 2.8% a year with a Sharpe of 0.5 over 2007–2013, which he called "not particularly impressive". That supports using short interest only as a squeeze filter ([Chan blog, May 2014](https://epchan.blogspot.com/2014/05/short-interest-as-factor.html)). His recent emphasis on machine learning for risk and allocation rather than alpha is sensible, but with 12 data points a year the pod cannot feed such a model. Chan himself says enduring ML alpha "has been very hard" ([IBKR interview](https://ibkrcampus.com/campus/ibkr-quant-news/dr-ernest-chans-journey-the-promise-and-limits-of-ai-and-machine-learning-for-investing/)).

Investor psychology is where both systems are most likely to fail in practice. The Trustnet profile of Buffett, which notes it was written with AI assistance and is secondary material, stresses patience, emotional control, a long horizon, not checking prices daily, keeping cash for downturns and "no need to invest just for the sake of being active" ([Trustnet](https://www.trustnet.com/investing/13445215/the-psychology-of-warren-buffett-understanding-the-mind-of-an-investor-extraordinaire)). For a systematic pod, the costliest emotional act is not panic-selling but *tinkering*: every rule change after a bad month adds a trial, raises the deflated-Sharpe hurdle and invalidates the backtest. With 25 variants already tried and a 72% chance that at least one looked good by luck, the project has already paid this cost. Buffett's well-known aversion to leverage is not covered by the Trustnet article, but it points the same way as the Kelly and cost results: 2.3x gross exposure financed through CFDs is the opposite of a margin of safety. For betting, discipline means logging every bet before the result, never chasing losses with larger stakes, never adding filters after seeing results, and walking away from value betting if CLV says there is no edge, however good the profit and loss looks over a lucky few hundred bets.

| Concept | Equity pod recommendation | Betting recommendation |
|---|---|---|
| Probability / EV | Alpha 0.3% (t 0.12): treat EV as ≈0 net | Power de-vig; Pinnacle close as truth |
| Sharpe significance (Lo) | Report pod-only t (simple, Lo, Newey–West) | Per-bet t; profit is too noisy |
| PSR / DSR | DSR 4% at 25 trials: freeze variants | Deflate across all rules tried |
| Multiple testing | t > 3 for new signals; CSCV diagnostic | Benjamini–Hochberg across angles |
| Bayesian updating | Net prior 0–0.2; size for low end | Shrink models hard toward Pinnacle |
| Shrinkage / PCA | Risk reporting only; watch condition number | Size correlated bets jointly |
| Mean-variance / risk parity | Equal weight; cap any factor at ~40% of risk | Capital to matched betting first |
| Cointegration / half-life | No pairs; 46-day vol half-life sets check frequency | Not applicable beyond bet timing |
| Momentum | Buffers, own vol scaling, smaller weight | Steam/CLV as diagnostic, not strategy |
| GARCH / EWMA | Keep 24-month forecast; do not switch to EWMA | Cap open liability instead |
| Kelly | Cut pod vol target to ~5% | Quarter Kelly, min-stake floor, zero on unproven value |
| VaR / ES | Historical ES ≤ limit; −9.2% month already breached 8% | Monte Carlo ruin for unhedged stakes |
| Drawdown control | De-gross with re-entry; 20% = review | CPPI bankroll; halt on negative CLV |
| Costs / impact | Direct borrow not CFDs; rank buffers | Commission, slippage, voids in every trade |
| Walk-forward | Pre-register; paper checks plumbing | Forward test, full bet log |
| HMM regimes | Do not add (t 0.30) | No role |
| Psychology | No tinkering; rulebook frozen 12+ months | Log first, no chasing, no post-hoc filters |

## Prioritised actions

**Equity pod**

1. Re-cost the pod with the actual broker rate card. If shorts run through 3%-admin CFDs, move them to direct borrow, because dear borrowing alone turns the measured alpha from +0.3% to −3.1% a year.
2. Cut the pod's volatility target from 10% to about 5% until three years of live, cost-inclusive returns show a Sharpe above about 0.3. Keep the S&P 500 core unlevered.
3. Freeze and date-stamp the rulebook, log the trial count (now at least 25), and treat any change as a new trial with a 36-month review horizon.
4. Replace the normal-distribution worst-month check with historical expected shortfall of current holdings, and decide whether drawdown triggers apply to the pod or the fund. Convert the 12% trigger into a de-gross with written re-entry, and the 20% level into a review.
5. Add rank buffers and volatility-scale the momentum sub-book. Measure each factor's own net Sharpe and drop any factor that is non-positive over a long, cost-inclusive history.
6. Keep the trailing-24-month volatility forecast, with the holdings-based 252-day covariance as a cross-check. Do not add EWMA, GARCH sizing or an HMM layer.
7. Seriously consider replacing the pod with cash or a low-cost multi-factor fund if steps 1–2 leave the expected net contribution at zero.

**Betting paper project**

1. Prioritise matched betting as the core strategy, tracked as a reconciled ledger of expected and realised profit, slippage, voids, liability and account restrictions. Model the offer pool as finite.
2. Log every value bet with odds taken, time, stake and the de-vigged (power-method) Pinnacle and Betfair closes, and make mean CLV with its t-statistic the primary metric.
3. Stake zero real money on value rules. None of the ten tested made money, and the positive bookmaker CLV did not translate into profit. Require roughly 500+ prospectively logged bets with CLV clearly above the bookmaker margin before revisiting.
4. Drop longshot-heavy thresholds. Higher EV cut-offs mainly selected longer odds and lost the most (−60% per £1 at 8%).
5. Treat bookmaker and cross-exchange arbs as marginal. Require a margin above 2% after modelled commission, slippage and void risk, and stop using the delayed API key for arb detection.
6. Use quarter Kelly with a 5% per-bet cap and a minimum-stake floor, size same-match and same-day bets jointly, and run the £100 as a ring-fenced CPPI-style bankroll that is never topped up after losses.

## Conclusion

The most important lesson is that measurement beats methodology. Sophisticated tools such as GARCH, HMMs and Kelly optimisation did not rescue either system, and in the volatility case the textbook upgrade would have made things worse. The simplest measurements were decisive: an honest trial count, a realistic financing rate, and closing line value against a sharp price. In both projects, the apparent edges evaporated once costs and selection were counted, while the one reliably profitable activity in each domain (holding the index, and matched betting) is one that requires no forecasting skill at all.

That reframes what the two projects are for. The equity pod's value is as a laboratory for disciplined, low-risk implementation, a way to learn factor investing without paying for the lesson with the S&P 500 core. It should be sized like an experiment, not an engine. The betting project's value is in understanding market efficiency at first hand. The data show UK football closing prices are hard to beat, so the realistic profit comes from bookmaker promotions, and that profit is capped by account restrictions rather than by statistics. The unresolved question in both cases, whether a modest true edge exists, cannot be answered from the data available. The rational response is to size as if it does not, and to let years of pre-registered, cost-inclusive evidence change that view.
