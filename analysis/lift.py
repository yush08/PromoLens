"""Campaign lift from matched households and difference-in-differences.

    python analysis/lift.py 8 check   # balance and placebo; no campaign-period data
    python analysis/lift.py 8 lift    # the estimate, after the design is settled
    python analysis/lift.py 8 diagnose  # where a placebo gap comes from
    python analysis/lift.py 8 check later   # compare with later-campaign households

Design
- Headline sample: recipients and comparison households with no overlapping campaign and
  no other campaign live in the 8 weeks before the start.
- "later" comparison: both groups must also have received a campaign that started after
  this one ended. The retailer picked everyone, and both groups were picked again later,
  so neither side is favoured by having kept shopping.
- Matching uses the 12 complete weeks before the start: spend, trips, department mix
  and spend on the campaign's coupon products.
- Each recipient is matched to its 3 nearest comparison households on the logit of the
  propensity score, with replacement, within a caliper of 0.2 SD. Recipients with no
  match inside the caliper are dropped and counted.
- Lift = change in weekly spend for recipients minus the change for their matches.
- 95% intervals resample households and redo the matching every time.
- Placebo: the same method with a fake start 6 weeks early, using only earlier data.
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import duckdb
import matplotlib
import numpy as np
from sklearn.linear_model import LogisticRegression

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
MATCH_WEEKS, PLACEBO_WEEKS, NEIGHBOURS, CALIPER_SD, BOOTSTRAPS = 12, 6, 3, 0.2, 1000
DEPARTMENTS = ["GROCERY", "DRUG GM", "PRODUCE", "MEAT", "MEAT-PCKGD", "FUEL"]


class Panel:
    """Household by week arrays. Column j holds week j + 1."""

    def __init__(self, campaign, last_week=None, comparison="any"):
        self.comparison = comparison
        con = duckdb.connect(str(ROOT / "data" / "promolens.duckdb"), read_only=True)
        self.start_week = con.execute(
            """select min(w.week_number) from household_weekly_spend w, campaign_calendar c
               where c.campaign_id = ? and w.week_start_date >= c.start_date""", [campaign]).fetchall()[0][0]
        self.end_week = con.execute(
            """select max(w.week_number) from household_weekly_spend w, campaign_calendar c
               where c.campaign_id = ? and w.week_start_date + 6 <= c.end_date""", [campaign]).fetchall()[0][0]
        # Last complete week before the start. A campaign that starts midweek has a
        # mixed week in between, which belongs to neither period.
        self.before_week = con.execute(
            """select max(w.week_number) from household_weekly_spend w, campaign_calendar c
               where c.campaign_id = ? and w.week_start_date + 6 < c.start_date""", [campaign]).fetchall()[0][0]
        cut = last_week or self.before_week
        groups = con.execute(
            """select household_id, is_recipient, overlapping_campaigns, recent_campaigns
               from household_campaign_exposure where campaign_id = ? order by household_id""",
            [campaign]).fetchnumpy()
        self.ids = groups["household_id"]
        self.treated = groups["is_recipient"].astype(bool)
        self.clean = groups["overlapping_campaigns"] == 0
        self.no_recent = groups["recent_campaigns"] == 0
        later = con.execute(
            """select distinct r.household_id from stg_campaigns r
               join campaign_calendar c using (campaign_id)
               where c.start_date > (select end_date from campaign_calendar where campaign_id = ?)""",
            [campaign]).fetchnumpy()["household_id"]
        self.later = np.isin(self.ids, later)

        def fill(sql, params=()):
            rows = con.execute(sql, [*params, cut]).fetchnumpy()
            out = np.zeros((len(self.ids), cut))
            out[np.searchsorted(self.ids, rows["household_id"]), rows["week_number"] - 1] = rows["v"]
            return out

        self.spend = fill("select household_id, week_number, sales_value v from household_weekly_spend where week_number <= ?")
        self.trips = fill("select household_id, week_number, trips v from household_weekly_spend where week_number <= ?")
        self.promoted = fill("select household_id, week_number, sales_value v from campaign_product_weekly_spend where campaign_id = ? and week_number <= ?", [campaign])
        self.dept = {d: fill("select household_id, week_number, sales_value v from household_weekly_department_spend where department = ? and week_number <= ?", [d]) for d in DEPARTMENTS}


def window(first, last):
    return slice(first - 1, last)


def features(p, first, last):
    w = window(first, last)
    spend = p.spend[:, w].mean(1)
    safe = np.maximum(spend, 1e-9)
    f = {
        "weekly spend": spend,
        "weekly spend, last 4 weeks": p.spend[:, window(last - 3, last)].mean(1),
        "trips per week": p.trips[:, w].mean(1),
        "share of weeks with a trip": (p.trips[:, w] > 0).mean(1),
        "coupon-product spend": p.promoted[:, w].mean(1),
    }
    for d in DEPARTMENTS:
        f[f"{d.lower()} share"] = p.dept[d][:, w].mean(1) / safe
    return f


def model_matrix(f):
    cols = [np.log1p(v) if "spend" in k or "trips" in k else v for k, v in f.items()]
    x = np.column_stack(cols)
    return (x - x.mean(0)) / x.std(0)


def propensity_logit(x, t):
    return LogisticRegression(max_iter=500).fit(x, t).decision_function(x)


def match(logit, t):
    """Weights: 1 for each matched recipient, summing to the same total for controls."""
    ti, ci = np.flatnonzero(t), np.flatnonzero(~t)
    gap = np.abs(logit[ti][:, None] - logit[ci][None, :])
    near = np.argpartition(gap, NEIGHBOURS, axis=1)[:, :NEIGHBOURS]
    ok = np.take_along_axis(gap, near, 1) <= CALIPER_SD * logit.std()
    n = ok.sum(1)
    keep = n > 0
    w = np.zeros(len(t))
    w[ti[keep]] = 1
    share = np.where(ok, 1 / np.maximum(n, 1)[:, None], 0)
    np.add.at(w, ci[near[keep]], share[keep])
    return w


def overlap_weights(logit, t):
    e = 1 / (1 + np.exp(-logit))
    return np.where(t, 1 - e, e)


def diff(y, t, w):
    return np.average(y[t], weights=w[t]) - np.average(y[~t], weights=w[~t])


def smds(f, t, w):
    out = {}
    for k, v in f.items():
        sd = np.sqrt((v[t].var() + v[~t].var()) / 2)
        out[k] = (diff(v, t, np.ones(len(t))) / sd, diff(v, t, w) / sd)
    return out


def resample(x, t, ys, method, seed, n):
    rng = np.random.default_rng(seed)
    ti, ci = np.flatnonzero(t), np.flatnonzero(~t)
    draws = []
    for _ in range(n):
        i = np.r_[rng.choice(ti, len(ti)), rng.choice(ci, len(ci))]
        wb = method(propensity_logit(x[i], t[i]), t[i])
        draws.append([diff(y[i], t[i], wb) for y in ys.values()])
    return draws


def estimate(pool, p, sample, match_span, outcomes, method=match):
    """outcomes: name -> per-household change. Returns point, 95% CI, counts, weights, SMDs."""
    f = {k: v[sample] for k, v in features(p, *match_span).items()}
    x, t = model_matrix(f), p.treated[sample]
    ys = {k: v[sample] for k, v in outcomes.items()}
    w = method(propensity_logit(x, t), t)
    # 10 fixed seeds, so results do not depend on how many processes run
    jobs = [pool.submit(resample, x, t, ys, method, seed, BOOTSTRAPS // 10) for seed in range(10)]
    all_draws = np.array([row for job in jobs for row in job.result()])
    draws = dict(zip(ys, all_draws.T))
    result = {}
    for k, y in ys.items():
        lo, hi = np.percentile(draws[k], [2.5, 97.5])
        result[k] = {"estimate": diff(y, t, w), "low": lo, "high": hi}
    counts = {"recipients": int(t.sum()), "recipients_used": int((w[t] > 0).sum()),
              "controls": int((~t).sum()), "controls_used": int((w[~t] > 0).sum())}
    return result, counts, w, smds(f, t, w)


def change(y, before, during):
    return y[:, window(*during)].mean(1) - y[:, window(*before)].mean(1)


def show(name, result, counts):
    print(f"\n{name}  {counts}")
    for k, r in result.items():
        print(f"  {k:<28}{r['estimate']:>7.2f}  [{r['low']:.2f}, {r['high']:.2f}]")


def active(p, span):
    return p.spend[:, window(*span)].sum(1) > 0


def outcomes_for(p, before, during):
    return {
        "whole basket": change(p.spend, before, during),
        "whole basket without fuel": change(p.spend - p.dept["FUEL"], before, during),
        "coupon products": change(p.promoted, before, during),
    }


def samples(p, span):
    """The headline sample was fixed before any campaign-period data was read."""
    on = active(p, span)
    if p.comparison == "later":
        base = p.clean & p.no_recent & on
        return {
            "headline: both groups in a later campaign": base & p.later,
            "all recipients vs later-campaign households": base & (p.treated | p.later),
            "both later, recent campaigns allowed": p.clean & on & p.later,
        }
    return {
        "headline: no recent campaign": p.clean & p.no_recent & on,
        "all clean households": p.clean & on,
        "overlapping campaigns left in": on,
    }


def spans(p):
    s = p.before_week + 1
    fake = s - PLACEBO_WEEKS
    return (s - MATCH_WEEKS, s - 1), (max(2, fake - MATCH_WEEKS), fake - 1), (fake, s - 1)


def run(pool, p, match_span, during):
    out, table = outcomes_for(p, match_span, during), {}
    specs = [(name, sample, match) for name, sample in samples(p, match_span).items()]
    specs.append(("headline sample, overlap weights", specs[0][1], overlap_weights))
    for name, sample, method in specs:
        r, c, _, b = estimate(pool, p, sample, match_span, out, method)
        table[name] = {"counts": c, "outcomes": r, "smd": {k: v[1] for k, v in b.items()},
                       "smd_before": {k: v[0] for k, v in b.items()}}
        show(name, r, c)
        bad = {k: round(v[1], 2) for k, v in b.items() if abs(v[1]) >= 0.1}
        print(f"  imbalanced: {bad or 'none'}")
    return table


def check(campaign, pool, comparison="any"):
    """Reads nothing from the campaign period."""
    p = Panel(campaign, comparison=comparison)
    main_span, fake_span, fake_weeks = spans(p)
    print(f"campaign {campaign} starts week {p.start_week}; placebo matches weeks {fake_span}, tests weeks {fake_weeks}")
    placebo = run(pool, p, fake_span, fake_weeks)

    f_all = features(p, *main_span)
    balance = {}
    for name, sample in samples(p, main_span).items():
        f, t = {k: v[sample] for k, v in f_all.items()}, p.treated[sample]
        w = match(propensity_logit(model_matrix(f), t), t)
        balance[name] = {k: v[1] for k, v in smds(f, t, w).items()}
    head = next(iter(balance))
    worst = max(abs(v) for v in balance[head].values())
    placebo_ok = all(r["low"] <= 0 <= r["high"] for r in placebo[head]["outcomes"].values())
    verdict = {"balance_pass": bool(worst < 0.1), "worst_smd": worst, "placebo_pass": placebo_ok,
               "pass": bool(worst < 0.1 and placebo_ok)}
    print("\nbalance for the real match", {k: round(v, 2) for k, v in balance[head].items()})
    print("verdict", verdict)
    report = {"campaign": campaign, "placebo": placebo, "balance": balance, "verdict": verdict}
    save(report, campaign, comparison, "check.json")
    return report


def diagnose(campaign, pool, comparison="any"):
    """Where does the placebo gap come from? Pre-campaign weeks only."""
    p = Panel(campaign, comparison=comparison)
    _, fake_span, fake_weeks = spans(p)
    sample = next(iter(samples(p, fake_span).values()))
    t = p.treated[sample]
    before = p.spend[sample][:, window(*fake_span)].mean(1)
    during = p.spend[sample][:, window(*fake_weeks)].mean(1)
    w = match(propensity_logit(model_matrix({k: v[sample] for k, v in features(p, *fake_span).items()}), t), t)
    rng, moved = np.random.default_rng(0), during - before
    ti, ci = np.flatnonzero(t), np.flatnonzero(~t)
    draws = [moved[rng.choice(ti, len(ti))].mean() - moved[rng.choice(ci, len(ci))].mean() for _ in range(2000)]
    low, high = np.percentile(draws, [2.5, 97.5])
    report = {
        "recipients": [before[t].mean(), during[t].mean()],
        "all_controls": [before[~t].mean(), during[~t].mean()],
        "matched_controls": [np.average(before[~t], weights=w[~t]), np.average(during[~t], weights=w[~t])],
        "unmatched_gap": {"estimate": moved[t].mean() - moved[~t].mean(), "low": low, "high": high},
    }
    still = sample & active(p, (p.before_week - 3, p.before_week))
    out = outcomes_for(p, fake_span, fake_weeks)
    report["both_groups_shopped_in_last_4_weeks"], c, _, _ = estimate(pool, p, still, fake_span, out)
    print("weekly spend, before and during the fake campaign")
    for k in ("recipients", "all_controls", "matched_controls"):
        print(f"  {k:<18}{report[k][0]:>6.1f} -> {report[k][1]:.1f}")
    print(f"  gap without matching {report['unmatched_gap']['estimate']:.2f} [{low:.2f}, {high:.2f}]")
    show("both groups shopped in the last 4 weeks", report["both_groups_shopped_in_last_4_weeks"], c)
    save(report, campaign, comparison, "diagnosis.json")


def save(report, campaign, comparison, name):
    folder = ROOT / "reports" / (f"campaign_{campaign}" + ("_later" if comparison == "later" else ""))
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text(json.dumps(report, indent=2, default=float))
    return folder


def lift(campaign, pool, comparison="any"):
    report = check(campaign, pool, comparison)
    end = Panel(campaign).end_week
    p = Panel(campaign, last_week=end, comparison=comparison)
    main_span, _, _ = spans(p)
    print(f"\nLIFT: match weeks {main_span}, campaign weeks {p.start_week}-{end}")
    report["lift"] = run(pool, p, main_span, (p.start_week, end))

    folder = save(report, campaign, comparison, "results.json")
    plot(p, main_span, end, folder / "weekly_spend.png")


def plot(p, span, end, path):
    sample = next(iter(samples(p, span).values()))
    f, t = {k: v[sample] for k, v in features(p, *span).items()}, p.treated[sample]
    w = match(propensity_logit(model_matrix(f), t), t)
    weeks = np.arange(2, end + 1)
    y = p.spend[sample][:, 1:end]
    lines = [("Recipients", np.average(y[t], axis=0, weights=w[t]), "#2a78d6"),
             ("Matched households", np.average(y[~t], axis=0, weights=w[~t]), "#eb6834")]
    fig, ax = plt.subplots(figsize=(9, 4.5), dpi=150)
    ax.axvspan(p.start_week - 0.5, end + 0.5, color="#e9e8e4", lw=0)
    ax.axvspan(span[0] - 0.5, span[1] + 0.5, ymax=0.02, color="#898781", lw=0)
    for name, line, colour in lines:
        ax.plot(weeks, line, color=colour, lw=2, label=name)
    ax.set_ylim(0, max(line.max() for _, line, _ in lines) * 1.2)
    top = ax.get_ylim()[1]
    ax.text(p.start_week - 0.3, top * 0.95, "Campaign", color="#52514e", va="top")
    ax.text(span[0] - 0.4, top * 0.035, "Weeks used for matching", color="#52514e", fontsize=9)
    ax.set_xlabel("Week of 2017")
    ax.set_ylabel("Average weekly spend per household ($)")
    ax.set_xticks(range(2, end + 1, 2))
    ax.grid(axis="y", color="#e1e0d9", lw=0.8)
    ax.set_axisbelow(True)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(length=0, colors="#52514e")
    ax.legend(frameon=False, loc="upper left", ncols=2, bbox_to_anchor=(0, 1.12))
    fig.tight_layout()
    fig.savefig(path)


if __name__ == "__main__":
    campaign, stage = int(sys.argv[1]), sys.argv[2]
    comparison = sys.argv[3] if len(sys.argv) > 3 else "any"
    with ProcessPoolExecutor(min(4, os.cpu_count() or 1)) as pool:
        {"check": check, "diagnose": diagnose, "lift": lift}[stage](campaign, pool, comparison)
