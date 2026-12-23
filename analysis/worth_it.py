"""What lift did a campaign need to pay for itself, and how big a test would show it?

    python analysis/worth_it.py 8      # needs unmatched.json from analysis/unmatched.py

Retailer's view, per household over the whole campaign:
    profit = margin x (extra sales + match) - match - contact cost
sales_value is what the retailer receives. It is already net of coupon_match_disc (the
retailer's own discount), and manufacturers repay coupon_disc, so coupon_disc is not a
retailer cost. Margin and contact cost are ASSUMPTIONS: the data has neither.
"""
import json
import sys

import duckdb
import numpy as np

from lift import ROOT, Panel, active, save, window
from profit import break_even_lift, households_per_arm, net_profit
from unmatched import BEFORE

CONTACT, MARGINS = (0.5, 1.0, 2.0), (0.15, 0.25, 0.35)


def main(campaign):
    result = json.loads((ROOT / "reports" / f"campaign_{campaign}" / "unmatched.json").read_text())
    if "lift" not in result:
        raise SystemExit("placebo check failed: no lift to value")
    lift = result["lift"]["whole basket, dollars"]
    p = Panel(campaign)
    span = (p.before_week - BEFORE + 1, p.before_week)
    group = p.treated & p.clean & p.no_recent & active(p, span)
    n, weeks = int(group.sum()), p.end_week - p.start_week + 1
    ids = ",".join(str(i) for i in p.ids[group])
    con = duckdb.connect(str(ROOT / "data" / "promolens.duckdb"), read_only=True)
    funded, match = con.execute(
        f"""select sum(campaign_product_coupon_disc) / count(*), sum(campaign_product_coupon_match_disc) / count(*)
            from coupon_cost where campaign_id = {campaign} and household_id in ({ids})""").fetchall()[0]
    print(f"{n} recipients, {weeks} weeks; coupons per household: manufacturer ${funded:.2f}, retailer match ${match:.2f}")
    print(f"lift per week {lift['estimate']:.2f} [{lift['low']:.2f}, {lift['high']:.2f}]")

    # Spread of campaign-period spend after adjusting for spend before it
    full = Panel(campaign, last_week=p.end_week)
    before = full.spend[group][:, window(*span)].mean(1)
    during = full.spend[group][:, window(p.start_week, p.end_week)].mean(1)
    slope, intercept = np.polyfit(before, during, 1)
    sd = float((during - slope * before - intercept).std(ddof=2))
    print(f"spread after adjusting for past spend: ${sd:.1f} a week")

    cases = []
    for contact in CONTACT:
        for margin in MARGINS:
            needed = break_even_lift(weeks, margin, contact, match)
            cases.append({"contact_cost": contact, "margin": margin, "break_even_lift_per_week": needed,
                          "net_per_household": {k: net_profit(lift[k], weeks, margin, contact, match) for k in ("estimate", "low", "high")},
                          "households_per_arm": households_per_arm(sd, needed)})
            c = cases[-1]["net_per_household"]
            print(f"  contact ${contact:.2f} margin {margin:.0%}: break-even ${needed:.2f}/week  net {c['estimate']:.2f} [{c['low']:.2f}, {c['high']:.2f}]  per arm {households_per_arm(sd, needed):,}")
    sizes = {str(e): households_per_arm(sd, e) for e in (1, 2, 3)}
    print("households per arm to detect $/week:", sizes)
    save({"recipients": n, "weeks": weeks, "manufacturer_coupons_per_household": funded, "retailer_match_per_household": match,
          "lift_per_week": lift, "adjusted_sd": sd, "cases": cases, "households_per_arm_by_effect": sizes},
         campaign, "any", "worth_it.json")


if __name__ == "__main__":
    main(int(sys.argv[1]))
