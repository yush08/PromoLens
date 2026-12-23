# Campaign 13 readout

**Pre-campaign check: fail. No lift is claimed.** A larger group of households does pass the check,
and shows no clear lift either.

Campaign 13 is type A (personalized coupons) and ran August 8 to September 24, 2017.

## Results

Whole basket, difference in weekly spend per household, with 95% intervals:

| Households | Recipients | Fake start dates, average | Check | Lift |
|---|---|---|---|---|
| Headline: no overlapping campaign, and none in the 8 weeks before | 126 | -$3.07 (-6.16 to -0.12) | Fail | Not estimated |
| All with no overlapping campaign | 626 | -$0.49 (-2.19 to 1.14) | Pass | $0.73 (-1.57 to 2.91) |
| Everyone, overlapping campaigns left in | 1,063 | -$2.50 (-4.00 to -1.05) | Fail | Not estimated |

## What this means

- **Headline group:** recipients' spending was already falling behind other households before the
  campaign. Three of seven fake start dates show a false effect. The cause wasn't investigated.
- **Larger group:** passes every rule. In percent, its lift is 7.4% (-0.1 to 15.1), just short of
  excluding zero. Coupon products show $0.16 (-1.00 to 1.33). This is a hint at most: most of these
  recipients had another campaign shortly before, and the headline group was fixed in advance.
- **Compared with campaign 8:** this neither confirms nor contradicts that result.

## Method

The same as [campaign 8](campaign_8.md): change in weekly spend from the 8 weeks before to the
campaign weeks, recipients minus other households, tested first at seven fake start dates. The
campaign starts on a Tuesday, so the week of August 7 is left out of both periods. The campaign
weeks are August 14 to September 24.

## Limits

- Leaving out the first week would miss a short burst of spending at the start.
- Fake start dates overlap, so they are not seven independent tests.
- The limits in the campaign 8 readout apply here too.

Reproduce with `python analysis/unmatched.py 13`. Figures are in
[unmatched.json](../../reports/campaign_13/unmatched.json).
