# Would we have found a real lift?

**Yes, if it was about $5 a week or more. Smaller lifts could be missed.** The final method finds the
right size on average, while matching overstates every lift by about $5.

**The method missed two of three rules set in advance, both narrowly.** Its intervals may be somewhat too
narrow, so treat campaign 8's range as roughly -$3 to $4, not -$2.49 to $2.90.

## The test

Real households, in weeks when nothing happened, with a lift added on purpose. In each of 2,000 simulated
campaigns, a random quarter of recipients spent more in the weeks they shopped. Both methods then tried to
find the lift.

| Lift planted | Final method: average found | Final method: how often detected | Matching: average found |
|---|---|---|---|
| $0 | $0.02 | 5% | $5.46 |
| $1 | $1.02 | 14% | $6.46 |
| $2 | $2.02 | 30% | $7.46 |
| $3 | $3.02 | 50% | $8.46 |
| $4 | $4.02 | 70% | $9.46 |
| $5 | $5.02 | 85% | $10.46 |
| $6 | $6.02 | 94% | $11.45 |
| $8 | $8.02 | 99.8% | $13.45 |

![Average lift found against lift planted: the final method follows the perfect line and matching sits about $5 above it](../../reports/campaign_8/planted_lift.png)

"Detected" means the 95% interval was entirely above zero. The $0 row is therefore the rate of falsely
finding a gain.

## The rules

| Rule, set before running | Result | |
|---|---|---|
| Average within $0.50 of the planted lift at every size | Within $0.02 | Pass |
| Interval contains the true lift at least 90% of the time | 87.6% at worst | **Miss** |
| False alarms, up or down, at most 10% of the time | 12.4% | **Miss** |

The test itself probably causes some of this. Each simulation picks one of seven fake start dates, and each
date already has its own random gap. Resampling households then adds noise on top, so noise counts twice.
The gaps between dates ($1.31) are no bigger than ordinary sampling noise ($1.50), which fits that
explanation but doesn't prove it.

Taking the misses at face value means widening the intervals by about 26%. Campaign 8's lift becomes $0.16
(-$3.17 to $3.60). The conclusion stays the same: no detectable effect.

## Limits

- The simulated campaigns last 4 weeks and the real one lasted 7, so the detection rates are approximate.
- Matching here uses 8 weeks of history instead of the 12 in the original attempt, so its false lift isn't
  directly comparable with the $2.15 found there.
- The planted lift is an assumption about how people respond. A lift spread differently could be easier or
  harder to detect.

Reproduce with `python analysis/planted_lift.py 8`. Figures are in
[planted_lift.json](../../reports/campaign_8/planted_lift.json).
