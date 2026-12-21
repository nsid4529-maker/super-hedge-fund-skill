# Matched betting strategies: 500 runs each, 56 days, £100 bank

| Strategy | Median profit | 5th-95th pct | vs baseline | £/hour | Hours | Restricted accounts | Offers skipped (no cash) |
|---|---|---|---|---|---|---|---|
| smarkets | £768 | £656 to £906 | +35 | £27.9 | 28 | 3.1 | 21.6 |
| baseline | £737 | £629 to £854 | +0 | £26.5 | 28 | 3.0 | 22.5 |
| fast_4_a_day | £731 | £619 to £843 | -5 | £26.2 | 28 | 3.1 | 56.3 |
| reloads_with_mug_bets | £729 | £616 to £850 | -6 | £22.9 | 32 | 1.7 | 23.2 |
| slow_1_a_day | £705 | £593 to £817 | -31 | £28.7 | 25 | 2.6 | 8.4 |
| low_odds_free_bets | £700 | £604 to £809 | -34 | £24.0 | 29 | 3.5 | 5.7 |
| biggest_first | £683 | £526 to £826 | -57 | £24.7 | 28 | 3.2 | 49.3 |
| combined | £640 | £428 to £813 | -106 | £20.8 | 30 | 1.7 | 68.7 |
| signups_only | £594 | £514 to £664 | -146 | £50.6 | 12 | 0.4 | 18.8 |
| high_odds_free_bets | £530 | £319 to £700 | -218 | £23.2 | 22 | 2.5 | 106.6 |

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