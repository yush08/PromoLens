# Campaign picks

Three of 27 campaigns pass the screen in `campaign_screen`: **8, 13 and 5**.

| | Campaign 8 | Campaign 13 | Campaign 5 |
|---|---|---|---|
| Role | Main analysis | Repeat of the main analysis | Type B case |
| Type | A | A | B |
| Dates (2017) | May 8 to Jun 25 | Aug 8 to Sep 24 | Apr 3 to May 7 |
| Complete weeks of history | 18 | 31 | 13 |
| Recipients | 1,076 | 1,077 | 166 |
| Clean recipients (no overlapping campaign) | 768 | 636 | 88 |
| ...and no campaign in the 8 weeks before | 485 | 129 | 66 |
| Clean, active comparison households | 1,046 | 1,113 | 1,741 |
| Weekly spend before the start: clean recipients | $50 | $46 | $75 |
| Weekly spend before the start: comparison households | $21 | $21 | $31 |
| Smallest lift likely to be detected, per household per week | about $4 to $5 | about $4 to $5 | about $15 to $18 |

The last row is a rough estimate (80% power, 5% significance, one to three
comparison households per recipient). It uses only the 8 weeks before each start.
No campaign-period spending was looked at when choosing.

## The rules

A campaign passes if it has:

- at least 8 complete weeks of data before it starts
- at least 100 recipients
- at least 500 active non-recipients with no overlapping campaign
- at most 50% of recipients also in an overlapping campaign
- an end date inside the data

The 8 weeks and 100 recipients come from the project plan. The plan gave no number
for "enough" comparison households or "little" overlap, so the 500 and 50% were set
**after** looking at the counts. The 50% matters: campaign 5 passes at 47% and
campaign 18 fails at 55%. All thresholds are variables in `dbt_project.yml`.

## Why not mostly type B or C?

The plan preferred them because type A coupons are personalized, which makes
selection bias worse. But type B and C campaigns went largely to households that
were also in other campaigns. Among those that end inside the data, with 100 or more recipients and enough
history, all except campaign 5 have 45 or fewer clean recipients.

## Notes on each pick

**Campaign 8 (main).** *Update: measured, with no detectable lift. See the
[readout](readouts/campaign_8.md).*
Largest clean group and the cleanest baseline of the two type A picks.
Overlaps campaigns 3, 6, 7 and 9. Most shared recipients are with 7 (177) and 9 (136).
Selection bias is the main risk, because coupons were chosen from past purchases.

**Campaign 13 (repeat).** *Update: failed the pre-campaign check. See the
[readout](readouts/campaign_13.md).*
Similar size and type, so it shows whether campaign 8's result
holds up. Overlaps campaigns 11, 12, 14 and 15. Its weak point is the baseline: only 129
of 636 clean recipients had no other campaign in the 8 weeks before. Report the result for
those 129 as well.

**Campaign 5 (type B).** *Update: inconclusive. See the
[readout](readouts/campaign_5.md).*
The only type B or C campaign that passes. Overlaps campaigns
1, 2, 3, 4, 6 and 7, with most shared recipients in 7 (47). With 88 clean recipients it can
only detect a lift of about 20% or more, so expect a wide interval. "Inconclusive" would be
an honest result, not a failed one.

## Watch for in week 2

- **Recipients already spent about twice as much.** Few comparison households match the
  biggest spenders: for campaign 8, only 52 spend at or above the recipients' 75th
  percentile ($68 a week). Expect to drop some recipients, and say how many.
- **Campaign 8 starts the day after campaign 5 ends**, so campaign 5 sits in its baseline.
- **Campaign 13 starts on a Tuesday.** Its first and last weeks are partly outside the campaign.
- **Fuel is 7% of sales.** Consider reporting whole-basket lift with and without it.

## Watch for in week 3

Most coupon cost during a campaign is not from that campaign's products. For campaign 5 it is
$24 of $475, for campaign 8 $820 of $3,284, for campaign 13 $1,288 of $3,669. `coupon_cost` has
both versions. Charging the full amount to the campaign would overstate its cost.
