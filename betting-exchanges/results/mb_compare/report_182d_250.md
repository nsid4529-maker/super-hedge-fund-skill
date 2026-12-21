# Matched betting strategies: 500 runs each, 182 days, £250 bank

| Strategy | Median profit | 5th-95th pct | vs baseline | £/hour | Hours | Restricted accounts | Offers skipped (no cash) |
|---|---|---|---|---|---|---|---|
| combined | £1258 | £938 to £1595 | +84 | £13.7 | 92 | 6.1 | 135.5 |
| smarkets | £1252 | £999 to £1573 | +87 | £17.7 | 72 | 10.5 | 122.0 |
| reloads_with_mug_bets | £1205 | £933 to £1553 | +34 | £13.4 | 90 | 5.9 | 128.6 |
| slow_1_a_day | £1188 | £956 to £1487 | +15 | £16.8 | 71 | 10.4 | 62.3 |
| baseline | £1171 | £928 to £1482 | +0 | £16.6 | 71 | 10.6 | 126.4 |
| fast_4_a_day | £1152 | £919 to £1454 | -14 | £16.4 | 71 | 10.5 | 205.3 |
| low_odds_free_bets | £1139 | £918 to £1420 | -29 | £15.1 | 76 | 11.3 | 45.5 |
| biggest_first | £1127 | £867 to £1425 | -44 | £15.7 | 73 | 10.7 | 140.3 |
| high_odds_free_bets | £978 | £760 to £1240 | -201 | £14.8 | 66 | 10.0 | 220.6 |
| signups_only | £592 | £493 to £674 | -591 | £51.4 | 12 | 0.3 | 94.4 |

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