# Campaign 5 readout

**Inconclusive. The pre-campaign check fails, and the campaign is too small to measure.**

Campaign 5 is type B and ran April 3 to May 7, 2017.

## Results

Whole basket, difference in weekly spend per household, with 95% intervals:

| Households | Recipients | Fake start dates, average | Check | Lift |
|---|---|---|---|---|
| Headline: no overlapping campaign, and none in the 8 weeks before | 66 | -$2.34 (-9.53 to 4.81) | Fail | Not estimated |
| All with no overlapping campaign | 87 | -$0.27 (-7.06 to 6.37) | Pass | -$1.49 (-8.30 to 5.57) |
| Everyone, overlapping campaigns left in | 165 | -$0.85 (-6.65 to 5.00) | Pass | $0.94 (-4.79 to 6.50) |

## What this means

- **The failure comes from noise.** The headline gap can't be told apart from zero, but it is over
  the $2 limit. With 66 recipients, the method can't show that it works.
- **The other two groups pass, but weakly.** Their intervals are wide enough to hide a gain or a loss
  of $5 a week or more. They say almost nothing about whether the campaign worked.

## Method

The same as [campaign 8](campaign_8.md), with one difference. There are only 13 complete weeks of
data before the start, enough for two fake start dates instead of seven. No false effects were
allowed, and this was decided before the run.

Reproduce with `python analysis/unmatched.py 5`. Figures are in
[unmatched.json](../../reports/campaign_5/unmatched.json).
