"""Worked example: The Complete Journey. Reads the saved summaries in reports/, never household data."""
import json
import sys
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "analysis")]
from profit import break_even_lift, households_per_arm, net_profit  # noqa: E402
from ui import BLUE, interval, interval_chart, money, profit_result, verdict_panel, weekly_chart  # noqa: E402

CAMPAIGNS = {
    8: ("A, personalized coupons", "May 8 to June 25, 2017"),
    13: ("A, personalized coupons", "August 8 to September 24, 2017"),
    5: ("B", "April 3 to May 7, 2017"),
}
WHY_FAILED = {
    13: "Recipients were already falling behind other households before the campaign began.",
    5: "With so few recipients, the results are too noisy to show that the method works.",
}


def load(campaign, name):
    path = ROOT / "reports" / f"campaign_{campaign}" / f"{name}.json"
    return json.loads(path.read_text()) if path.exists() else None


def detection_chart(planted):
    data = pd.DataFrame([{"lift": r["planted"], "found": r["unmatched"]["detected"]} for r in planted["results"]])
    return alt.Chart(data).mark_line(color=BLUE, strokeWidth=2, point=alt.OverlayMarkDef(size=70, color=BLUE)).encode(
        x=alt.X("lift:Q", title="True lift ($ per household per week)", axis=alt.Axis(grid=False, tickMinStep=1)),
        y=alt.Y("found:Q", title="Chance of detecting it", axis=alt.Axis(format="%"), scale=alt.Scale(domain=[0, 1])),
        tooltip=[alt.Tooltip("lift:Q", title="True lift ($)"), alt.Tooltip("found:Q", title="Detected", format=".0%")],
    ).properties(height=280)


def show_check(report):
    placebo = report["placebo"]["whole basket, dollars"]
    st.subheader("What happens when there is no campaign?")
    st.write("The same method, run at fake start dates. It should find about zero each time.")
    rows = [{"name": f"Fake start, week {w}", "kind": "other", **r} for w, r in placebo["dates"].items()]
    rows.append({"name": "Average of fake starts", "kind": "other", **placebo["average"]})
    if report["pass"]:
        rows.append({"name": "Real campaign", "kind": "real", **report["lift"]["whole basket, dollars"]})
    st.altair_chart(interval_chart(rows, "Change in weekly spend vs other households ($, 95% interval)"), width="stretch")

    st.subheader("Weekly spend in each group")
    st.altair_chart(weekly_chart(report["weekly"], report["campaign_weeks"] if report["pass"] else None), width="stretch")
    if report["pass"]:
        st.caption("Shaded: campaign weeks. Recipients spend more to begin with, so the method compares changes, not levels.")
    else:
        st.caption("Campaign weeks are left out, because they are not analyzed when the check fails.")
    with st.expander("Weekly figures"):
        st.dataframe(pd.DataFrame(report["weekly"]).round(2), hide_index=True, width="stretch")


def show_segments(segments):
    st.subheader("No group shows a lift")
    st.write("Seven groups were chosen before looking at results. Every range includes zero.")
    ok = {k: v for k, v in segments.items() if v["placebo_pass"]}
    st.altair_chart(interval_chart(
        [{"name": k[0].upper() + k[1:], "kind": "real", **v["lift"]} for k, v in ok.items()],
        "Lift per household per week ($, 95% interval)"), width="stretch")
    table = pd.DataFrame([{
        "Segment": k[0].upper() + k[1:], "Recipients": v["recipients"], "Other households": v["others"],
        "Check": "Pass" if v["placebo_pass"] else "Fail",
        "Lift per week": f"{v['lift']['estimate']:.2f}" if v["placebo_pass"] else "Not used",
        "95% interval": f"{v['lift']['low']:.2f} to {v['lift']['high']:.2f}" if v["placebo_pass"] else "Not used",
    } for k, v in segments.items()])
    st.dataframe(table, hide_index=True, width="stretch")
    st.caption("Most segments are too small to settle: “no lift found” is not the same as “no lift”.")


def show_profit(worth):
    st.subheader("Set your own cost and margin")
    st.write("The data has neither, so the starting values are only examples.")
    controls, results = st.columns([2, 3], gap="large")
    with controls:
        contact = st.slider("Cost to reach one household ($)", 0.10, 5.00, 1.00, 0.10, format="$%.2f")
        margin = st.slider("Profit margin (%)", 5, 60, 25, 1, format="%d%%") / 100
    match, weeks, lift = worth["retailer_match_per_household"], worth["weeks"], worth["lift_per_week"]
    needed = break_even_lift(weeks, margin, contact, match)
    net = {k: net_profit(lift[k], weeks, margin, contact, match) for k in ("estimate", "low", "high")}
    with results:
        a, b = st.columns(2)
        a.metric("Weekly lift needed to break even", money(needed))
        b.metric("Weekly lift measured", money(lift["estimate"]))
        st.metric("Best estimate of profit per household", money(net["estimate"]))
        profit_result(net)


def show_next(worth, planted):
    st.subheader("Run the next campaign with a randomized holdout")
    st.write("Pick households as usual, then hold back a random half. The two halves can then be compared directly.")
    left, right = st.columns([2, 3], gap="large")
    effect = left.slider("Smallest weekly lift worth detecting ($)", 0.25, 5.00, 1.00, 0.25, format="$%.2f")
    right.metric("Households needed in each half", f"{households_per_arm(worth['adjusted_sd'], effect):,}")
    right.caption(f"For 80% power, 5% significance and a {worth['weeks']}-week campaign. This panel has 2,469 households in total.")
    if planted:
        st.subheader("Why this data can’t answer it alone")
        found = {r["planted"]: r["unmatched"]["detected"] for r in planted["results"]}
        st.write(f"In {planted['simulations']:,} simulated campaigns with a known lift added, this method caught a "
                 f"\\$5 lift {found[5]:.0%} of the time, but a \\$3 lift only {found[3]:.0%}.")
        st.altair_chart(detection_chart(planted), width="stretch")


def show_verdict(campaign, report):
    kind, dates = CAMPAIGNS[campaign]
    if report["pass"]:
        r = report["lift"]["whole basket, dollars"]
        clear = r["low"] > 0 or r["high"] < 0
        title = "Spending changed" if clear else "No detectable effect on spending"
        body = (f"Recipients’ weekly spend changed by **{money(r['estimate'])}** per household compared with "
                f"other households. The true effect is likely between {money(r['low'])} and {money(r['high'])}.")
        label = "Change in weekly spend per household, with its 95% interval"
    else:
        r = report["placebo"]["whole basket, dollars"]["average"]
        title = "No answer: the check failed"
        body = f"{WHY_FAILED.get(campaign, '')} **No lift is claimed.**"
        label = "False change found before the campaign, on average, with its 95% interval"
    verdict_panel(title, body, label, r, report["pass"])
    st.caption(f"Type {kind}. {dates}. {report['recipients']:,} recipients compared with {report['others']:,} other households.")


def main():
    header = st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="bottom")
    with header.container(width="content"):
        st.title("Three grocery campaigns", anchor=False)
        st.write("Were they worth running? A worked example on real supermarket data.")
    with header.container(width="content"):
        campaign = st.segmented_control(
            "Campaign", list(CAMPAIGNS), default=8, required=True, format_func=lambda c: f"Campaign {c}")
    report = load(campaign, "unmatched")
    if report is None:
        st.error(f"No results for campaign {campaign} yet. Run: python analysis/unmatched.py {campaign}")
        return
    show_verdict(campaign, report)

    segments, worth, planted = (load(campaign, n) if report["pass"] else None for n in ("segments", "worth_it", "planted_lift"))
    parts = [("Can we trust it?", lambda: show_check(report))]
    if segments:
        parts.append(("Did anyone respond?", lambda: show_segments(segments)))
    if worth:
        parts.append(("Did it pay off?", lambda: show_profit(worth)))
        parts.append(("What next?", lambda: show_next(worth, planted)))
    if len(parts) == 1:
        parts[0][1]()
    else:
        for tab, (_, draw) in zip(st.tabs([name for name, _ in parts]), parts):
            with tab:
                draw()

    st.divider()
    st.caption(
        "Households were not randomly chosen for campaigns, so results depend on both groups changing by the same "
        "amount without the campaign. Spending is retailer revenue from a panel of frequent shoppers. "
        "Data: The Complete Journey, dunnhumby / 84.51°.")


main()
