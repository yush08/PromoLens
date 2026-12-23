"""Did a campaign work for some households? Seven segments, fixed before the first run.

    python analysis/segments.py 8

- Past spend: low, middle, high. Measured in weeks 2-7 only, before every comparison
  period, because sorting on the comparison weeks themselves would bring back
  regression to the mean. Cut points are the recipients' own thirds.
- Kids: none, or one or more. Income: under $50K, or $50K and over. These exist only for
  households with demographics.

Outcome: whole-basket weekly spend, recipients minus other households, using the same
households as the headline result. A segment counts as a finding only if
1. its placebo passes: the average gap's 95% interval includes zero, and no fake start
   shows a false effect (one is allowed when all seven dates are available)
2. its lift interval excludes zero at 99.3%, which allows for seven tests
"""
import sys

import duckdb
import numpy as np

from lift import ROOT, Panel, active, save, window
from unmatched import TEST, gaps, household_draws, summary, text

TIER_WEEKS, TESTS = (2, 7), 7
UNDER_50K = {"Under 15K", "15-24K", "25-34K", "35-49K"}


def segments(p, sample):
    """name -> (members, weeks in the before period, earliest week it may use)"""
    con = duckdb.connect(str(ROOT / "data" / "promolens.duckdb"), read_only=True)
    rows = con.execute("select household_id, income, kids_count from stg_demographics").fetchall()
    income, kids = {r[0]: r[1] for r in rows}, {r[0]: r[2] for r in rows}
    known = np.isin(p.ids, list(income))
    low_income = np.array([income.get(i) in UNDER_50K for i in p.ids])
    no_kids = np.array([kids.get(i) == "0" for i in p.ids])

    past = p.spend[:, window(*TIER_WEEKS)].mean(1)
    cuts = np.quantile(past[sample & p.treated & active(p, (p.before_week - 7, p.before_week))], [1 / 3, 2 / 3])
    tier = np.digitize(past, cuts)
    print("past-spend cut points", cuts.round(2))
    early = TIER_WEEKS[1] + 1
    return {
        f"past spend: low (under ${cuts[0]:.0f})": (tier == 0, 6, early),
        "past spend: middle": (tier == 1, 6, early),
        f"past spend: high (${cuts[1]:.0f} and over)": (tier == 2, 6, early),
        "no kids": (known & no_kids, 8, 2),
        "kids": (known & ~no_kids, 8, 2),
        "income under $50K": (known & low_income, 8, 2),
        "income $50K and over": (known & ~low_income, 8, 2),
    }


def main(campaign):
    p = Panel(campaign)
    sample = p.clean & p.no_recent
    groups = segments(p, sample)
    assert len(groups) == TESTS
    full = Panel(campaign, last_week=p.end_week)
    report = {}
    for name, (members, before, earliest) in groups.items():
        keep = sample & members
        t, y = p.treated[keep], p.spend[keep]
        counts = household_draws(t)
        last = p.before_week + 1 - TEST
        starts = range(max(earliest + before, last - 6), last + 1)
        runs = [gaps(y, active(p, (s - before, s - 1))[keep], t, counts, (s - before, s - 1), (s, s + TEST - 1))["dollars"] for s in starts]
        dates = [summary(r) for r in runs]
        average = summary(np.mean(runs, axis=0))
        false = sum(r["low"] > 0 or r["high"] < 0 for r in dates)
        ok = average["low"] <= 0 <= average["high"] and false <= (1 if len(starts) == 7 else 0)

        span = (p.before_week - before + 1, p.before_week)
        on = active(p, span)[keep]
        values = gaps(full.spend[keep], on, t, counts, span, (p.start_week, p.end_week))
        lift = summary(values["dollars"])
        strict = np.percentile(values["dollars"][1:], [100 * 0.025 / TESTS, 100 * (1 - 0.025 / TESTS)])
        report[name] = {
            "recipients": int((t & on).sum()), "others": int((~t & on).sum()),
            "before_spend": [y[t & on][:, window(*span)].mean(), y[~t & on][:, window(*span)].mean()],
            "placebo_average": average, "placebo_dates": len(starts), "false_effects": false, "placebo_pass": bool(ok),
            "lift": lift, "lift_percent": summary(values["percent"]), "strict": strict.tolist(),
            "finding": bool(ok and (strict[0] > 0 or strict[1] < 0)),
        }
        r = report[name]
        print(f"\n{name}: {r['recipients']} recipients, {r['others']} others, before ${r['before_spend'][0]:.0f} vs ${r['before_spend'][1]:.0f}")
        print(f"  placebo  {text(average)}  {'PASS' if ok else 'FAIL'} ({false} of {len(starts)} false)")
        print(f"  lift     {text(lift)}  strict [{strict[0]:.2f}, {strict[1]:.2f}]  percent {text(r['lift_percent'])}  finding: {r['finding']}")
    save(report, campaign, "any", "segments.json")


if __name__ == "__main__":
    main(int(sys.argv[1]))
