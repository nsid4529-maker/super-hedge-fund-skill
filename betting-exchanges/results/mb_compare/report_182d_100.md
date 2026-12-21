# Matched betting strategies: 500 runs each, 182 days, £100 bank

| Strategy | Median profit | 5th-95th pct | vs baseline | £/hour | Hours | Restricted accounts | Offers skipped (no cash) |
|---|---|---|---|---|---|---|---|
| smarkets | £1193 | £965 to £1485 | +69 | £17.0 | 71 | 10.0 | 21.1 |
| reloads_with_mug_bets | £1151 | £914 to £1442 | +27 | £13.0 | 89 | 5.6 | 22.7 |
| baseline | £1122 | £907 to £1389 | +0 | £15.9 | 71 | 10.1 | 22.2 |
| fast_4_a_day | £1120 | £902 to £1359 | -9 | £15.9 | 71 | 10.2 | 56.3 |
| slow_1_a_day | £1110 | £894 to £1352 | -23 | £16.3 | 68 | 9.7 | 7.8 |
| combined | £1108 | £771 to £1414 | -37 | £12.4 | 88 | 5.6 | 64.9 |
| biggest_first | £1078 | £822 to £1336 | -58 | £15.2 | 71 | 10.1 | 46.6 |
| low_odds_free_bets | £1050 | £847 to £1313 | -72 | £14.8 | 72 | 10.6 | 5.6 |
| high_odds_free_bets | £913 | £648 to £1186 | -221 | £13.8 | 66 | 9.6 | 103.9 |
| signups_only | £589 | £509 to £663 | -546 | £50.4 | 12 | 0.4 | 18.4 |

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