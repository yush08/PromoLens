"""Would the method find a lift that is really there?

    python analysis/planted_lift.py 8

Each of 2,000 simulated campaigns uses only weeks before the real one:
- resample recipients and other households, and pick one of the seven fake start dates
- a random quarter of recipients respond, and only in weeks they shopped; the amounts are
  scaled so the average lift over all recipients equals the planted value exactly
- estimate the lift with both methods, before 8 weeks and during 4

Rules for the unmatched method, fixed before the first run:
1. average estimate within $0.50 of the planted lift at every size
2. the 95% interval contains the planted lift at least 90% of the time
3. false alarms at most 10% of the time when nothing is planted
The unmatched interval uses the usual two-sample standard error in each simulation. The
matched method has no simple one, so its detection rate uses the spread of its estimates.
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from lift import ROOT, Panel, active, diff, features, match, model_matrix, propensity_logit, save, window
from unmatched import BEFORE, DATES, TEST

LIFTS, SIMULATIONS, RESPONDERS = [0, 1, 2, 3, 4, 5, 6, 8], 2000, 0.25


def simulate(dates, seed, n):
    rng, rows = np.random.default_rng(seed), []
    for _ in range(n):
        d = dates[rng.integers(len(dates))]
        t0 = d["t"]
        ti, ci = np.flatnonzero(t0), np.flatnonzero(~t0)
        i = np.r_[rng.choice(ti, len(ti)), rng.choice(ci, len(ci))]
        t, change, x = t0[i], d["change"][i], d["x"][i]
        bump = d["shopped"][i] * (rng.random(len(i)) < RESPONDERS) * t
        bump = bump / bump[t].mean()  # average of exactly $1 over recipients
        w = match(propensity_logit(x, t), t)
        for lift in LIFTS:
            y = change + lift * bump
            estimate = y[t].mean() - y[~t].mean()
            error = np.sqrt(y[t].var(ddof=1) / t.sum() + y[~t].var(ddof=1) / (~t).sum())
            rows.append((lift, estimate, error, diff(y, t, w)))
    return rows


def main(campaign):
    p = Panel(campaign)
    last = p.before_week + 1 - TEST
    dates = []
    for s in range(max(2 + BEFORE, last - DATES + 1), last + 1):
        span, during = (s - BEFORE, s - 1), window(s, s + TEST - 1)
        on = p.clean & p.no_recent & active(p, span)
        dates.append({
            "t": p.treated[on],
            "change": p.spend[on][:, during].mean(1) - p.spend[on][:, window(*span)].mean(1),
            "shopped": (p.trips[on][:, during] > 0).mean(1),
            "x": model_matrix({k: v[on] for k, v in features(p, *span).items()}),
        })
    with ProcessPoolExecutor(min(4, os.cpu_count() or 1)) as pool:
        jobs = [pool.submit(simulate, dates, seed, SIMULATIONS // 20) for seed in range(20)]
        rows = np.array([r for job in jobs for r in job.result()])

    table = []
    for lift in LIFTS:
        _, estimate, error, matched = rows[rows[:, 0] == lift].T
        table.append({
            "planted": lift,
            "unmatched": {"average": estimate.mean(), "low": np.percentile(estimate, 2.5), "high": np.percentile(estimate, 97.5),
                          "contains_truth": np.mean(np.abs(estimate - lift) <= 1.96 * error),
                          "detected": np.mean(estimate > 1.96 * error), "false_alarm_any": np.mean(np.abs(estimate) > 1.96 * error)},
            "matched": {"average": matched.mean(), "low": np.percentile(matched, 2.5), "high": np.percentile(matched, 97.5),
                        "detected": np.mean(matched > 1.96 * matched.std())},
        })
        u, m = table[-1]["unmatched"], table[-1]["matched"]
        print(f"planted ${lift}: unmatched {u['average']:.2f} [{u['low']:.2f}, {u['high']:.2f}] contains truth {u['contains_truth']:.1%} detected {u['detected']:.1%}"
              f" | matched {m['average']:.2f} [{m['low']:.2f}, {m['high']:.2f}] detected {m['detected']:.1%}")
    rules = {
        "average_within_50_cents": bool(all(abs(r["unmatched"]["average"] - r["planted"]) <= 0.5 for r in table)),
        "contains_truth_90_percent": bool(all(r["unmatched"]["contains_truth"] >= 0.9 for r in table)),
        "false_alarms_10_percent": bool(table[0]["unmatched"]["false_alarm_any"] <= 0.1),
    }
    print("false alarms, either direction:", f"{table[0]['unmatched']['false_alarm_any']:.1%}", rules)
    # Added after the first run missed rules 2 and 3: is the interval too narrow, or is this
    # test counting noise twice? Each fake date has its own random gap, and resampling adds more.
    _, estimate, error, _ = rows[rows[:, 0] == 0].T
    gaps = [d["change"][d["t"]].mean() - d["change"][~d["t"]].mean() for d in dates]
    real = json.loads((ROOT / "reports" / f"campaign_{campaign}" / "unmatched.json").read_text())["lift"]["whole basket, dollars"]
    widen = estimate.std() / error.mean()
    noise = {"typical_standard_error": error.mean(), "spread_of_gaps_between_dates": np.std(gaps, ddof=1), "widen_by": widen,
             "widened_real_interval": [real["estimate"] + widen * (real[k] - real["estimate"]) for k in ("low", "high")]}
    print({k: np.round(v, 2).tolist() for k, v in noise.items()})
    folder = save({"simulations": SIMULATIONS, "responders": RESPONDERS, "results": table, "rules": rules, "noise": noise}, campaign, "any", "planted_lift.json")
    plot(table, folder / "planted_lift.png")


def plot(table, path):
    x = [r["planted"] for r in table]
    fig, ax = plt.subplots(figsize=(7, 5), dpi=150)
    ax.plot(x, x, color="#0b0b0b", lw=1.2, ls="--", zorder=5, label="Perfect answer")
    for key, colour, name in (("matched", "#eb6834", "Matching (dropped)"), ("unmatched", "#2a78d6", "Final method")):
        ax.plot(x, [r[key]["average"] for r in table], "o-", color=colour, lw=2, ms=7, mec="white", label=name)
    ax.set_xlabel("Lift we planted ($ per household per week)")
    ax.set_ylabel("Average lift found ($)")
    ax.grid(color="#e1e0d9", lw=0.8)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(length=0, colors="#52514e")
    ax.legend(frameon=False, loc="upper left")
    fig.tight_layout()
    fig.savefig(path)


if __name__ == "__main__":
    main(int(sys.argv[1]))
