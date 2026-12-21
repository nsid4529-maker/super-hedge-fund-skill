# Matched betting strategies: 500 runs each, 182 days, £100 bank

| Strategy | Median profit | 5th-95th pct | vs baseline | £/hour | Hours | Restricted accounts | Offers skipped (no cash) |
|---|---|---|---|---|---|---|---|
| low_odds_free_bets | £1081 | £861 to £1336 | +106 | £15.7 | 69 | 10.1 | 97.2 |
| smarkets | £1052 | £787 to £1368 | +85 | £17.5 | 61 | 8.8 | 229.1 |
| slow_1_a_day | £990 | £720 to £1257 | +13 | £16.8 | 59 | 8.5 | 161.4 |
| reloads_with_mug_bets | £972 | £670 to £1294 | -1 | £12.8 | 77 | 4.8 | 246.0 |
| fast_4_a_day | £971 | £676 to £1265 | -9 | £16.0 | 61 | 8.9 | 349.1 |
| baseline | £971 | £700 to £1258 | +0 | £16.3 | 60 | 8.7 | 238.0 |
| combined | £787 | £483 to £1157 | -178 | £11.2 | 72 | 4.5 | 307.7 |
| biggest_first | £767 | £410 to £1108 | -215 | £13.4 | 57 | 8.4 | 298.8 |
| high_odds_free_bets | £556 | £356 to £790 | -414 | £12.0 | 47 | 7.1 | 383.5 |
| signups_only | £498 | £339 to £609 | -494 | £45.5 | 11 | 0.4 | 185.9 |

## Strategies

- **baseline**: The paper agent's original set-up: Betfair, 2 sign-ups a day, reloads, free bets at odds 3-10
- **smarkets**: Same, but lay at Smarkets (2% commission)
- **biggest_first**: Same as baseline, biggest sign-up offers first
- **high_odds_free_bets**: Free bets at odds 6-15: keep more of each, but tie up more cash
- **low_odds_free_bets**: Free bets at odds 2-4: keep less, tie up little cash
- **signups_only**: No reload offers
- **slow_1_a_day**: One sign-up a day
- **fast_4_a_day**: Four sign-ups a day
- **reloads_with_mug_bets**: Baseline plus weekly small normal bets to delay restriction (assumed to halve reload restriction risk)
- **combined**: Chosen after seeing the single changes: Smarkets, biggest first, free bets at 4-8, mug bets