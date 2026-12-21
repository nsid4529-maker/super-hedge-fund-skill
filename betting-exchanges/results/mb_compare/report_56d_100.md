# Matched betting strategies: 500 runs each, 56 days, £100 bank

| Strategy | Median profit | 5th-95th pct | vs baseline | £/hour | Hours | Restricted accounts | Offers skipped (no cash) |
|---|---|---|---|---|---|---|---|
| low_odds_free_bets | £606 | £450 to £698 | +308 | £34.8 | 17 | 1.5 | 95.8 |
| fast_4_a_day | £319 | £139 to £503 | +28 | £35.1 | 9 | 0.5 | 315.1 |
| smarkets | £315 | £140 to £487 | +27 | £35.4 | 9 | 0.5 | 193.3 |
| signups_only | £289 | £122 to £467 | +3 | £36.4 | 8 | 0.3 | 173.3 |
| baseline | £288 | £133 to £449 | +0 | £32.5 | 9 | 0.5 | 198.2 |
| reloads_with_mug_bets | £261 | £98 to £417 | -28 | £21.1 | 12 | 0.4 | 198.5 |
| slow_1_a_day | £248 | £109 to £387 | -38 | £29.9 | 8 | 0.7 | 119.9 |
| biggest_first | £169 | £25 to £377 | -112 | £25.1 | 7 | 0.5 | 243.2 |
| combined | £121 | £3 to £334 | -151 | £13.7 | 10 | 0.3 | 239.8 |
| high_odds_free_bets | £92 | £28 to £180 | -190 | £14.0 | 7 | 0.5 | 244.0 |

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