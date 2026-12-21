# Matched betting strategies: 500 runs each, 182 days, £250 bank

| Strategy | Median profit | 5th-95th pct | vs baseline | £/hour | Hours | Restricted accounts | Offers skipped (no cash) |
|---|---|---|---|---|---|---|---|
| combined | £1254 | £979 to £1575 | +119 | £13.8 | 92 | 6.0 | 10.4 |
| smarkets | £1207 | £981 to £1500 | +70 | £17.0 | 72 | 10.7 | 3.6 |
| reloads_with_mug_bets | £1179 | £936 to £1466 | +32 | £13.0 | 91 | 6.0 | 3.5 |
| biggest_first | £1149 | £939 to £1414 | +7 | £15.8 | 73 | 10.6 | 7.1 |
| fast_4_a_day | £1145 | £927 to £1433 | +6 | £15.8 | 73 | 10.6 | 20.0 |
| baseline | £1140 | £932 to £1419 | +0 | £16.0 | 72 | 10.6 | 3.5 |
| slow_1_a_day | £1112 | £904 to £1382 | -27 | £16.3 | 69 | 10.0 | 0.3 |
| high_odds_free_bets | £1094 | £884 to £1351 | -43 | £15.8 | 70 | 10.3 | 36.2 |
| low_odds_free_bets | £1064 | £858 to £1328 | -76 | £14.7 | 73 | 10.5 | 0.1 |
| signups_only | £600 | £519 to £671 | -553 | £51.0 | 12 | 0.4 | 2.5 |

## Strategies

- **baseline**: What the paper agent does now: Betfair, 2 sign-ups a day, reloads, free bets at odds 3-10
- **smarkets**: Same, but lay at Smarkets (2% commission)
- **biggest_first**: Same as baseline, biggest sign-up offers first
- **high_odds_free_bets**: Free bets at odds 6-15: keep more of each, but tie up more cash
- **low_odds_free_bets**: Free bets at odds 2-4: keep less, tie up little cash
- **signups_only**: No reload offers
- **slow_1_a_day**: One sign-up a day
- **fast_4_a_day**: Four sign-ups a day
- **reloads_with_mug_bets**: Baseline plus weekly small normal bets to delay restriction (assumed to halve reload restriction risk)
- **combined**: Chosen after seeing the single changes: Smarkets, biggest first, free bets at 4-8, mug bets