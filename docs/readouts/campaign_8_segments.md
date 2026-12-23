# Campaign 8: who did it work for?

**No segment shows a lift.** Seven segments were tested, and every 95% interval includes zero. There
is no basis here for targeting one group over another.

## Results

Whole-basket lift per household per week, with 95% intervals:

| Segment | Recipients | Other households | Fake start dates, average | Check | Lift |
|---|---|---|---|---|---|
| Past spend: under $27 a week | 155 | 747 | $0.80 (-2.13 to 3.77) | Pass | $1.55 (-1.35 to 4.50) |
| Past spend: $27 to $52 | 159 | 84 | $2.73 (-2.87 to 8.25) | Pass | $3.41 (-3.02 to 9.92) |
| Past spend: $52 and over | 158 | 68 | $2.13 (-7.83 to 11.92) | Pass | -$2.87 (-13.68 to 7.83) |
| No kids | 147 | 97 | -$0.69 (-6.42 to 4.86) | Pass | -$0.80 (-7.39 to 6.17) |
| Kids | 79 | 58 | $4.64 (-3.00 to 12.88) | Pass | -$5.64 (-16.90 to 4.77) |
| Income under $50K | 122 | 75 | $3.89 (-1.96 to 9.97) | **Fail** | -$4.91 (-13.13 to 3.56) |
| Income $50K and over | 104 | 80 | -$1.33 (-8.72 to 5.95) | Pass | $0.10 (-8.46 to 8.51) |

The failed segment is shown for completeness. Its lift shouldn't be used.

## What this means

- **The low-spend segment is the only one measured fairly well.** A lift above about $4.50 a week is
  unlikely there.
- **The other six are too small to settle.** Their intervals would miss gains of $6 to $11 a week, so
  "no lift found" is not "no lift". Passing the fake-start check is also weak evidence when intervals
  are this wide.
- **Don't read a pattern into the estimates.** The low and middle spenders look better than the high
  spenders, but the differences are well within the noise.

## Method

The same comparison and households as the [campaign 8 readout](campaign_8.md), split by segment.

- **Set in advance:** the seven segments, the outcome and the pass rules were written into
  `analysis/segments.py` before the first run.
- **Allowing for seven tests:** a lift had to clear a 99.3% interval, not 95%, to count. None cleared
  either.
- **Past spend comes from weeks 2 to 7,** before any comparison period. Sorting on the comparison weeks
  would bring back the false gain described in the campaign 8 readout. This leaves a 6-week "before"
  period and three fake start dates for these segments, against 8 weeks and seven dates for the others.
- **Kids and income** are known only for households with demographics: 226 of the 478 recipients.

Coupon redeemers were deliberately not a segment. Households choose to redeem, so redeemers would look
better even if the campaign did nothing.

Reproduce with `python analysis/segments.py 8`. Figures, including the 99.3% intervals, are in
[segments.json](../../reports/campaign_8/segments.json).
