# Matched betting strategies: 500 runs each, 56 days, £250 bank

| Strategy | Median profit | 5th-95th pct | vs baseline | £/hour | Hours | Restricted accounts | Offers skipped (no cash) |
|---|---|---|---|---|---|---|---|
| smarkets | £797 | £686 to £937 | +39 | £26.8 | 30 | 3.5 | 3.5 |
| combined | £787 | £656 to £925 | +31 | £23.3 | 34 | 2.0 | 10.7 |
| biggest_first | £764 | £651 to £887 | +1 | £25.2 | 30 | 3.5 | 7.3 |
| fast_4_a_day | £763 | £650 to £896 | +3 | £25.0 | 31 | 3.6 | 20.6 |
| baseline | £760 | £656 to £893 | +0 | £25.5 | 30 | 3.4 | 3.5 |
| reloads_with_mug_bets | £759 | £647 to £902 | -1 | £22.1 | 35 | 1.9 | 3.6 |
| slow_1_a_day | £724 | £617 to £842 | -39 | £28.1 | 26 | 2.8 | 0.3 |
| high_odds_free_bets | £718 | £597 to £858 | -42 | £26.4 | 27 | 3.1 | 35.2 |
| low_odds_free_bets | £712 | £611 to £823 | -51 | £23.4 | 30 | 3.5 | 0.1 |
| signups_only | £599 | £520 to £674 | -166 | £51.1 | 12 | 0.4 | 2.5 |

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