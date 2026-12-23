# Recommendation: what to do after campaign 8

**Don't repeat campaign 8 on the current evidence, and don't target a segment based on it. Run the
next campaign with a randomized holdout group.**

- **There is no evidence it paid off.** The best estimate is a small loss at every cost and margin
  tried below.
- **A profit can't be ruled out either.** The campaign was cheap, so it needed only a small lift to
  break even, smaller than this data can detect.
- **No segment stands out.** None of [seven segments](readouts/campaign_8_segments.md) shows a lift.

## Did campaign 8 pay for itself?

The measured lift is $0.16 per household per week (95% interval -$2.49 to $2.90). It needed:

| Cost to reach a household | Profit margin | Lift needed per week | Best estimate of profit per household | 95% interval |
|---|---|---|---|---|
| $0.50 | 15% | $0.54 | -$0.41 | -$3.18 to $2.48 |
| $0.50 | 25% | $0.32 | -$0.29 | -$4.92 to $4.51 |
| $0.50 | 35% | $0.23 | -$0.17 | -$6.65 to $6.55 |
| $1.00 | 15% | $1.02 | -$0.91 | -$3.68 to $1.98 |
| $1.00 | 25% | $0.61 | -$0.79 | -$5.42 to $4.01 |
| $1.00 | 35% | $0.43 | -$0.67 | -$7.15 to $6.05 |
| $2.00 | 15% | $1.97 | -$1.91 | -$4.68 to $0.98 |
| $2.00 | 25% | $1.18 | -$1.79 | -$6.42 to $3.01 |
| $2.00 | 35% | $0.84 | -$1.67 | -$8.15 to $5.05 |

**The costs and margins are assumptions.** The data has neither. Replace them with real figures before
using this table for a decision.

## The next test

Pick households for the campaign as usual, then hold back a random half. Because chance decides who is
held back, a simple comparison is fair, with none of the matching problems found here.

Households needed in **each** group, for 80% power at 5% significance over 7 weeks:

| Smallest lift to detect, per week | Households per group |
|---|---|
| $3 | 1,290 |
| $2 | 2,901 |
| $1 | 11,604 |
| $0.61 (break-even at $1 cost and 25% margin) | 31,510 |

This panel has only 2,469 households, so a test that can answer the profit question has to run on the
retailer's full loyalty base.

**Decide before it starts:** the real contact cost and margin, the lift that would justify repeating the
campaign, and that no other campaign overlaps the test. Overlaps ruled out most of the 27 campaigns here.

## How profit is calculated

Per household over the campaign: margin x (extra sales + retailer match) - retailer match - contact cost.

- **Manufacturer coupons are not a cost to the retailer.** `sales_value` still includes them, because
  manufacturers pay them back. They came to $0.34 per household on this campaign's products.
- **The retailer's own match is already taken out of `sales_value`.** Subtracting it again in full would
  double-count it. It came to $0.08 per household.
- **Both points were checked in the data,** by comparing coupon purchases with the same product's price
  in the same store and week.

## Limits

- The lift comes from 478 recipients with no other recent campaign, not all 1,076.
- The profit intervals carry the uncertainty in lift only, not in cost or margin.
- The test sizes assume spending varies as much as it did among these recipients.
- Spending after the campaign ended isn't counted.

Reproduce with `python analysis/worth_it.py 8`. Figures are in
[worth_it.json](../reports/campaign_8/worth_it.json).
