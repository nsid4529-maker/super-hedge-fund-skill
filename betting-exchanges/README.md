# paperbet: paper-only matched betting

Paper matched-betting agents and research on real odds for the UK strategies in [RESEARCH.md](RESEARCH.md).
**Pretend money only.** There is no code that logs in to, or places bets with,
any bookmaker or exchange.

## Account safety

A known Betfair scam: someone offers to "trade your account for you" for a
share of the profits, gets your login, then backs big outsiders from your
account while laying the same bets on their own. When the outsider loses,
your money has moved to them. If it wins, they ask you to deposit more.

- Never share your Betfair (or any bookmaker) password, and never let anyone
  trade your account for you. Nobody legitimate needs your login.
- Keep 2-step verification on.
- The paper agents never need your credentials. They read
  public prices and cannot place bets.
- If it happens to you, contact Betfair security straight away (they can
  trace the other side of the bets), and report it to Action Fraud.

## Run it

```bash
cd betting-exchanges
python3 -m pytest            # no network needed
```

Plain Python 3.11+, no dependencies. What is here:

- `paperbet/agent.py`: the paper matched-betting agents (below).
- `paperbet/odds.py`: lay stakes, free-bet hedges, commission, Betfair tick ladder.
- `paperbet/quant.py`: margin removal, EV, Kelly, ruin, Sharpe tests, drawdowns.
- `paperbet/feeds/footballdata.py`: downloads real odds from football-data.co.uk.
- `paperbet/mb_compare.py`, `paperbet/study.py`, `paperbet/edges.py`: research on real odds.
- `tools/`: year replay, phase 2 lay-outsiders replay, agent role graph.

The synthetic simulator, the arb strategies and the Odds API scanner were
removed on 21 Dec 2026 (arbs don't exist in real prices; see the brain's
facts.md). Their saved outputs are still in `results/` and the code is in git history.

## Paper matched-betting agent (runs on its own)

```bash
python3 -m paperbet.agent run      # one cycle: settle, pick, book, report
python3 -m paperbet.agent report
python3 -m paperbet.agent run --profile betfair   # parallel agent laying at Betfair 5%
python3 -m paperbet.agent demo --start 2026-11-06 --weeks 6 --state-dir /tmp/demo
```

`demo` replays past weeks of this season with a fresh £100: at each Tuesday
and Friday it only sees the next few days' matches and results already played.
A 6-week replay from 6 Nov 2026 is saved in
[`agent_state/demo/DEMO.md`](agent_state/demo/DEMO.md).

Twice a week (after football-data.co.uk publishes Tuesday and Friday
fixtures) the agent settles finished paper bets against real results, then
works through its offers: one £10-bet-get-£20 sign-up per UK bookmaker in the
data, free bets once their qualifier settles, and occasional assumed £5
reloads. For each it picks the real upcoming match that loses least (or
keeps most) across UK and European leagues, sizes the Betfair lay, and books it on paper from a £100
bankroll. State, a bet log and `REPORT.md` live in `agent_state/`.

Prices and results are real; the offers and account restrictions are
assumptions. It never places a bet. The picks it lists are a shortlist you
could follow by hand if you take real offers.

## Real historical odds (no key needed)

```bash
python3 -m paperbet.feeds.footballdata --dest data --seasons 2425,2526,2627 --leagues E0,E1,E2,E3,SC0
```

Downloads match files from [football-data.co.uk](https://www.football-data.co.uk/)
into `data/` for the research tools below. One price snapshot per match
(Friday or Tuesday afternoon) plus closing prices, Betfair back prices only
(lay assumed 1 tick above), no liquidity.

Real-price economics of matched betting at Betfair's 5%: a £10 qualifying bet
costs a median 62p, and a £10 free bet locks in a median £6.86 (69%).
Bookmaker-vs-exchange arbs essentially don't exist in these snapshots: under
1% of selections showed a 0.5%+ arb after commission.

## Agent role graph

`python3 tools/agent_graph.py` writes `graph/agent_graph.html` (open in a
browser) and `graph/graph.json`. It maps the agent's six role steps to the
functions that carry them out and the data they use. Code links are read from
the source; role links are declared, and drawn dashed. Re-run it after
changing the code: it fails if a role step points at a function that no
longer exists.

## Quant maths and the real-odds study

`paperbet/quant.py` (no dependencies, tested in `tests/test_quant.py`) holds the
probability and risk maths: margin removal (multiplicative, power, Shin),
expected value, closing line value, Kelly and its growth rate, gambler's ruin,
a bankroll Monte Carlo, drawdowns, VaR and expected shortfall, t-stats, bets
needed to prove an edge, probabilistic and deflated Sharpe.

It is wired in two places:
- The paper agent's report checks realised profit against what was locked in,
  and profit per £1 of capital tied up.
- `python3 -m paperbet.study data/*.csv --out results/study` runs four tests on
  real odds: which margin-removal method is most accurate, the
  favourite-longshot bias, value betting against Pinnacle's margin-free price
  (graded by deflated Sharpe and closing line value), and Kelly vs flat staking.
  Results from 14,618 matches (2022/23 to 2025/26) are in `results/study/`.

## Comparing matched betting strategies (`paperbet.mb_compare`)

`python3 -m paperbet.mb_compare data/*_2425.csv data/*_2526.csv data/*_2627.csv --runs 500 --days 56 --bank 100`

Runs ten matched betting strategies side by side on real closing odds (UK bookmaker prices and Betfair Exchange), 500 runs each, with every strategy facing the same start date and offer list in a given run. It books like the paper agent: each day it picks among matches 1 to 4 days ahead, and a bet's stake and lay liability stay tied up until the day after the match. The offer list (35 UK bookmakers, £10-£50 sign-up free bets), reload frequency, restriction risk and slippage are assumptions, drawn afresh each run. Results are in `results/mb_compare/` for 8 weeks and 6 months, with £100 and £250 banks.

Findings (21 Dec 2026, 500 runs, nine leagues 2024/25 to 2026/27). With £100 over 8 weeks the bank is the binding limit: the baseline (Betfair, free bets at odds 3-10) makes a median £288 and lets about 6 free bets expire for lack of cash, while free bets at odds 2-4 make £606 and beat the baseline in every paired run. Laying at Smarkets (2%) instead of Betfair adds about £27 over 8 weeks and £85 over 6 months (wins 71% and 89% of paired runs). Free bets at odds 6-15 and biggest-offers-first lose. With £250 or over 6 months cash matters less: Smarkets and low-odds free bets end up close (about £1,050-1,250 over 6 months). Sign-ups alone are worth about £500-600. Reload numbers depend most on the assumptions.

## Risk checks (`paperbet/risk.py`, `RISKS.md`), 21 Dec 2026

Pre-bet checks for the things that break a matched bet: palpable-error prices, rule mismatches between bookmaker and
exchange, thin lay liquidity, stale prices and suspension near the start, exchange minimum stakes, restricted accounts,
and money left at operators whose funds are not protected. Also a gate that rejects web pages saved as odds files.
`python3 -m paperbet.risk agent_state agent_state_betfair` audits the live paper agents read-only. Since 21 Dec the agent
runs `check_matched_bet` before booking every bet (a failed check skips the bet and is noted in the report) and runs the
data gate on every download (a bad fixtures file stops the run before any state is saved). On the 12-month replay the
checks blocked nothing, so past results are unchanged.
