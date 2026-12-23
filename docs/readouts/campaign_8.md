# Campaign 8 readout

**Campaign 8 had no detectable effect on spending.** Recipients' weekly spend changed by $0.16
more per household than other households' (95% interval -$2.49 to $2.90). A lift above about $3 to
$4 a week, or 6% to 8% of what recipients were spending, is unlikely.

Campaign 8 is type A (personalized coupons) and ran May 8 to June 25, 2017.

**Pre-campaign check: pass**, using a simple before-and-after comparison. An earlier version that
matched households on past spend failed and was dropped (see below).

## Results

Difference in weekly spend per household, with 95% intervals:

| | Dollars | Percent |
|---|---|---|
| Whole basket | 0.16 (-2.49 to 2.90) | -0.6 (-7.6 to 7.1) |
| Campaign's coupon products | -0.15 (-1.19 to 0.90) | -2.6 (-10.9 to 6.8) |

![Whole basket change at seven fake start dates and the real start, all with intervals including zero](../../reports/campaign_8/unmatched.png)

The real campaign looks no different from the fake ones.

## Does it hold up?

**At fake start dates, yes.** The method was run at seven fake starts (weeks 10 to 16), where the
answer should be zero. The average gap was $0.02 (-1.94 to 1.96) for the whole basket and $0.18
(-0.58 to 0.94) for coupon products. One of seven dates showed a false effect for coupon products,
and none for the whole basket. The pass rules were written down before the run and are listed in
`analysis/unmatched.py`.

**With other household groups, yes.** Each group also passed its own placebo test:

| Households | Whole basket lift, dollars |
|---|---|
| Headline: no overlapping campaign, and none in the 8 weeks before | 0.16 (-2.49 to 2.90) |
| All with no overlapping campaign | -0.27 (-2.55 to 2.14) |
| Everyone, overlapping campaigns left in | -1.11 (-3.18 to 0.93) |

**With a lift planted on purpose, mostly.** The method finds the right size on average, but it would
catch a $3 lift only about half the time, and its intervals may be somewhat too narrow. Widening them to
allow for that gives -$3.17 to $3.60. See the [planted-lift test](planted_lift.md).

## Method

- **Groups:** 478 recipients and 953 other households. None had an overlapping campaign or
  another campaign in the 8 weeks before, and all had shopped in those 8 weeks.
- **Lift:** change in average weekly spend from the 8 weeks before to the 7 campaign weeks, for
  recipients minus other households.
- **Intervals:** 2,000 resamples of households.

## Why matching was dropped

The first version matched recipients to households with similar past spend. It showed a lift of
$3.17 (-1.42 to 7.44), but also a false "lift" of $2.15 at a fake start date, and $1.82
(0.44 to 3.97) on coupon products. Using households picked for a later campaign was worse, at
$6.45 (0.43 to 11.82).

The matching caused it. Average weekly spend around the fake start:

| | Before | During the fake campaign |
|---|---|---|
| Recipients | $46.3 | $46.1 |
| All other households | $17.1 | $18.4 |
| Matched households | $47.0 | $44.6 |

Most other households spend far less than recipients, so matching picked ones having an unusually
high stretch. They then dropped back toward normal, and recipients appeared to gain. This is
regression to the mean. In the [chart of matched households](../../reports/campaign_8/weekly_spend.png),
the groups look alike only in the weeks used for matching.

## Limits

- **The groups start far apart:** $46 a week for recipients and $20 for the others. The method
  assumes both would have changed by the same amount without the campaign. The placebo tests
  support that but can't prove it.
- **This method was chosen after the matched versions failed**, and after it passed one placebo.
  The seven-date test was set up to check it more strictly, but on the same households.
- **The fake campaigns last 4 weeks and share weeks with each other**, so they are not seven
  independent tests. The real campaign lasts 7 weeks.
- **It is an average.** Some households may have responded, but none of
  [seven segments](campaign_8_segments.md) shows a lift.
- The result covers spending during the campaign only, in revenue, not profit.

## Reproduce

```
python analysis/unmatched.py 8
python analysis/planted_lift.py 8
python analysis/lift.py 8 lift
python analysis/lift.py 8 diagnose
python analysis/lift.py 8 check later
```

Figures are in [reports/campaign_8](../../reports/campaign_8) and
[reports/campaign_8_later](../../reports/campaign_8_later).
