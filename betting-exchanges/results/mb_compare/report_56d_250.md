# Matched betting strategies: 500 runs each, 56 days, £250 bank

| Strategy | Median profit | 5th-95th pct | vs baseline | £/hour | Hours | Restricted accounts | Offers skipped (no cash) |
|---|---|---|---|---|---|---|---|
| smarkets | £703 | £554 to £810 | +35 | £35.1 | 20 | 1.9 | 127.6 |
| low_odds_free_bets | £697 | £604 to £795 | +39 | £26.4 | 26 | 3.0 | 45.9 |
| baseline | £671 | £528 to £770 | +0 | £33.3 | 20 | 1.9 | 129.5 |
| slow_1_a_day | £654 | £471 to £760 | -22 | £33.2 | 19 | 1.9 | 65.3 |
| reloads_with_mug_bets | £654 | £506 to £753 | -13 | £27.6 | 24 | 1.1 | 132.0 |
| fast_4_a_day | £654 | £507 to £766 | -12 | £32.7 | 20 | 2.1 | 210.2 |
| combined | £647 | £457 to £793 | -24 | £25.8 | 25 | 1.2 | 142.0 |
| biggest_first | £608 | £436 to £742 | -58 | £29.5 | 20 | 2.1 | 149.6 |
| signups_only | £591 | £474 to £675 | -74 | £51.5 | 11 | 0.3 | 98.8 |
| high_odds_free_bets | £482 | £326 to £635 | -179 | £32.0 | 15 | 1.3 | 211.8 |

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