"""Difference-in-differences without matching, tested at several fake start dates.

    python analysis/unmatched.py 8

Rules, fixed before the first run. For whole-basket AND coupon-product spend, in
dollars AND in percent:
1. the average gap over all fake starts has a 95% interval that includes zero
   (and is under $2 per household per week in dollars)
2. at most one of seven fake starts has an interval that excludes zero; none may if the
   campaign has too little history for seven
Real lift is estimated only if every rule passes. Campaign-period data is not
loaded otherwise.
"""
import sys

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from lift import Panel, active, save, window

BEFORE, TEST, DATES, DRAWS, MAX_GAP = 8, 4, 7, 2000, 2.0


def household_draws(t, seed=0):
    """Bootstrap counts: how often each household appears in each resample."""
    rng, counts = np.random.default_rng(seed), np.zeros((DRAWS + 1, len(t)))
    counts[0] = 1  # row 0 is the actual sample
    for group in (np.flatnonzero(t), np.flatnonzero(~t)):
        counts[1:, group] = rng.multinomial(len(group), np.full(len(group), 1 / len(group)), DRAWS)
    return counts


def gaps(y, on, t, counts, before, during):
    """Dollar and percent gap for every resample, among households active before."""
    b, d = y[:, window(*before)].mean(1), y[:, window(*during)].mean(1)

    def mean(v, group):
        keep = group & on
        return counts[:, keep] @ v[keep] / counts[:, keep].sum(1)

    tb, td, cb, cd = mean(b, t), mean(d, t), mean(b, ~t), mean(d, ~t)
    return {"dollars": (td - tb) - (cd - cb), "percent": 100 * ((td / tb) / (cd / cb) - 1)}


def summary(values):
    low, high = np.percentile(values[1:], [2.5, 97.5])
    return {"estimate": values[0], "low": low, "high": high}


def text(r):
    return f"{r['estimate']:>7.2f} [{r['low']:>6.2f}, {r['high']:>6.2f}]" + (" *" if r["low"] > 0 or r["high"] < 0 else "")


def assess(campaign, choose, label):
    print(f"\n===== {label}")
    p = Panel(campaign)
    sample = choose(p)
    t, counts = p.treated[sample], household_draws(p.treated[sample])
    last = p.before_week + 1 - TEST
    starts = range(max(2 + BEFORE, last - DATES + 1), last + 1)
    allowed = 1 if len(starts) == DATES else 0
    print(f"{(t & active(p, (p.before_week - BEFORE + 1, p.before_week))[sample]).sum()} recipients, "
          f"{(~t & active(p, (p.before_week - BEFORE + 1, p.before_week))[sample]).sum()} other households; "
          f"before weeks {p.before_week - BEFORE + 1}-{p.before_week}, campaign weeks {p.start_week}-{p.end_week}")
    report, passed = {"placebo": {}}, True
    for name, y in (("whole basket", p.spend[sample]), ("coupon products", p.promoted[sample])):
        runs = []
        for s in starts:
            span = (s - BEFORE, s - 1)
            runs.append(gaps(y, active(p, span)[sample], t, counts, span, (s, s + TEST - 1)))
        for scale in ("dollars", "percent"):
            dates = {s: summary(r[scale]) for s, r in zip(starts, runs)}
            average = summary(np.mean([r[scale] for r in runs], axis=0))
            false = sum(r["low"] > 0 or r["high"] < 0 for r in dates.values())
            ok = average["low"] <= 0 <= average["high"] and false <= allowed
            if scale == "dollars":
                ok = ok and abs(average["estimate"]) < MAX_GAP
            passed = passed and ok
            report["placebo"][f"{name}, {scale}"] = {"dates": dates, "average": average, "false_effects": false, "pass": bool(ok)}
            print(f"\n{name}, {scale}: {'PASS' if ok else 'FAIL'}  ({false} of {len(starts)} dates exclude zero, marked *)")
            for s, r in dates.items():
                print(f"  fake start week {s:<3}{text(r)}")
            print(f"  average           {text(average)}")
    report["pass"] = bool(passed)
    on = active(p, (p.before_week - BEFORE + 1, p.before_week))[sample]
    report["recipients"], report["others"] = int((t & on).sum()), int((~t & on).sum())
    report["before_weeks"], report["campaign_weeks"] = [p.before_week - BEFORE + 1, p.before_week], [p.start_week, p.end_week]
    print("\noverall:", "PASS" if passed else "FAIL, lift not estimated")
    if passed:
        s, end = p.start_week, p.end_week
        p = Panel(campaign, last_week=end)
        span = (p.before_week - BEFORE + 1, p.before_week)
        report["lift"] = {}
        for name, y in (("whole basket", p.spend[sample]), ("coupon products", p.promoted[sample])):
            for scale, values in gaps(y, active(p, span)[sample], t, counts, span, (s, end)).items():
                report["lift"][f"{name}, {scale}"] = summary(values)
                print(f"LIFT {name}, {scale}: {text(summary(values))}")
    # Group averages for the app. A failed check never loads campaign weeks, so they stop there.
    report["weekly"] = [
        {"week": j + 1, "recipients": p.spend[sample][t & on, j].mean(), "others": p.spend[sample][~t & on, j].mean()}
        for j in range(1, p.spend.shape[1])
    ]
    return report


def plot(report, start_week, path):
    """Whole basket, dollars: every fake start, then the real campaign."""
    fig, ax = plt.subplots(figsize=(8, 4), dpi=150)
    dates = report["placebo"]["whole basket, dollars"]["dates"]
    rows = [(f"Fake start, week {s}", r, "#898781") for s, r in dates.items()]
    rows.append((f"Real start, week {start_week}", report["lift"]["whole basket, dollars"], "#2a78d6"))
    ax.axvline(0, color="#52514e", lw=1)
    for i, (_, r, colour) in enumerate(rows):
        ax.plot([r["low"], r["high"]], [i, i], color=colour, lw=2, solid_capstyle="round")
        ax.plot(r["estimate"], i, "o", ms=8, color=colour, mec="white", mew=1.5)
    ax.set_yticks(range(len(rows)), [name for name, _, _ in rows])
    ax.invert_yaxis()
    ax.set_xlabel("Change in weekly spend vs other households ($, 95% interval)")
    ax.grid(axis="x", color="#e1e0d9", lw=0.8)
    ax.set_axisbelow(True)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(length=0, colors="#52514e")
    fig.tight_layout()
    fig.savefig(path)


def main(campaign):
    report = assess(campaign, lambda p: p.clean & p.no_recent, "headline: no other recent campaign")
    # Added after the headline result, as checks on it
    report["sensitivity"] = {
        "all clean households": assess(campaign, lambda p: p.clean, "all clean households"),
        "overlapping campaigns left in": assess(campaign, lambda p: np.ones(len(p.ids), bool), "overlapping campaigns left in"),
    }
    folder = save(report, campaign, "any", "unmatched.json")
    if report["pass"]:
        plot(report, Panel(campaign).start_week, folder / "unmatched.png")




if __name__ == "__main__":
    main(int(sys.argv[1]))
