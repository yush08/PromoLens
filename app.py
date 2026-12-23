"""PromoLens dashboard. Reads the saved summaries in reports/, never household data.

    streamlit run app.py
"""
import json
import sys
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "analysis"))
from profit import break_even_lift, households_per_arm, net_profit  # noqa: E402

CAMPAIGNS = {
    8: ("A, personalized coupons", "May 8 to June 25, 2017"),
    13: ("A, personalized coupons", "August 8 to September 24, 2017"),
    5: ("B", "April 3 to May 7, 2017"),
}
WHY_FAILED = {
    13: "Recipients were already falling behind other households before the campaign began.",
    5: "With so few recipients, the results are too noisy to show that the method works.",
}
BLUE, ORANGE, GRAY, INK = "#2a78d6", "#eb6834", "#7d8794", "#14202e"
STYLE = """<style>
.stMainBlockContainer {max-width: 1080px; padding-top: 2.5rem;}
.st-key-verdict {background: #f1f5fa; border-radius: 8px; padding: 1.75rem 2rem; margin-top: 0.75rem;}
.st-key-verdict_failed {background: #fdf5e6; border-radius: 8px; padding: 1.75rem 2rem; margin-top: 0.75rem;}
@media (max-width: 640px) {.st-key-verdict, .st-key-verdict_failed {padding: 1.25rem 1rem;}}
</style>"""


def load(campaign, name):
    path = ROOT / "reports" / f"campaign_{campaign}" / f"{name}.json"
    return json.loads(path.read_text()) if path.exists() else None


def money(value):
    # The escaped dollar sign stops Streamlit reading pairs of them as LaTeX
    return f"{'-' if round(value, 2) < 0 else ''}\\${abs(value):,.2f}"


def plain(value):
    """For chart labels, which need no escaping."""
    return money(value).replace("\\", "")


def interval(r):
    return f"{money(r['low'])} to {money(r['high'])}"


def interval_chart(rows, title):
    """rows: name, estimate, low, high, kind"""
    data = pd.DataFrame(rows)
    order = data["name"].tolist()
    colour = alt.Color("kind:N", legend=None, scale=alt.Scale(domain=["real", "other"], range=[BLUE, GRAY]))
    tips = [alt.Tooltip("name:N", title="Comparison"), alt.Tooltip("estimate:Q", title="Estimate ($)", format=".2f"),
            alt.Tooltip("low:Q", title="Low ($)", format=".2f"), alt.Tooltip("high:Q", title="High ($)", format=".2f")]
    base = alt.Chart(data).encode(y=alt.Y("name:N", sort=order, title=None, axis=alt.Axis(labelLimit=260, ticks=False, domain=False)), color=colour, tooltip=tips)
    bars = base.mark_rule(strokeWidth=2).encode(x=alt.X("low:Q", title=title), x2="high:Q")
    dots = base.mark_circle(size=90, opacity=1).encode(x="estimate:Q")
    zero = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color=INK).encode(x="x:Q")
    return (zero + bars + dots).properties(height=34 * len(order) + 40)


def range_chart(r, colour):
    """One result drawn large, with its ends labelled."""
    edge = max(4, abs(r["low"]), abs(r["high"])) * 1.15
    data = pd.DataFrame([r])
    x = alt.Scale(domain=[-edge, edge], nice=False)
    zero = alt.Chart(pd.DataFrame({"x": [0], "label": ["No change"]}))
    ends = pd.DataFrame([{"x": r["low"], "label": plain(r["low"])}, {"x": r["high"], "label": plain(r["high"])}])
    parts = [
        zero.mark_rule(color=INK, strokeDash=[3, 3]).encode(x=alt.X("x:Q", scale=x, axis=None)),
        zero.mark_text(color="#4d5a69", fontSize=13, y=8, dx=6, align="left").encode(x="x:Q", text="label:N"),
        alt.Chart(data).mark_bar(color=colour, opacity=0.3, height=16, cornerRadius=8).encode(x=alt.X("low:Q", scale=x), x2="high:Q", y=alt.value(60)),
        alt.Chart(data).mark_circle(color=colour, size=260, opacity=1, stroke="white", strokeWidth=2).encode(x="estimate:Q", y=alt.value(60)),
        alt.Chart(ends).mark_text(color=INK, fontSize=14, fontWeight=600).encode(x="x:Q", y=alt.value(94), text="label:N"),
    ]
    return alt.layer(*parts).properties(height=112).configure(
        view=alt.ViewConfig(stroke=None, fill=None), background="transparent", font="Source Sans, Source Sans Pro, sans-serif")


def detection_chart(planted):
    data = pd.DataFrame([{"lift": r["planted"], "found": r["unmatched"]["detected"]} for r in planted["results"]])
    return alt.Chart(data).mark_line(color=BLUE, strokeWidth=2, point=alt.OverlayMarkDef(size=70, color=BLUE)).encode(
        x=alt.X("lift:Q", title="True lift ($ per household per week)", axis=alt.Axis(grid=False, tickMinStep=1)),
        y=alt.Y("found:Q", title="Chance of detecting it", axis=alt.Axis(format="%"), scale=alt.Scale(domain=[0, 1])),
        tooltip=[alt.Tooltip("lift:Q", title="True lift ($)"), alt.Tooltip("found:Q", title="Detected", format=".0%")],
    ).properties(height=280)


def weekly_chart(report):
    data = pd.DataFrame(report["weekly"]).rename(columns={"recipients": "Recipients", "others": "Other households"})
    long = data.melt("week", var_name="Group", value_name="Spend")
    first, last = report["campaign_weeks"]
    lines = alt.Chart(long).mark_line(strokeWidth=2, point=alt.OverlayMarkDef(size=30)).encode(
        x=alt.X("week:Q", title="Week of 2017", axis=alt.Axis(grid=False, tickMinStep=1, format="d"), scale=alt.Scale(domain=[2, last if report["pass"] else data["week"].max()], nice=False, zero=False)),
        y=alt.Y("Spend:Q", title="Average weekly spend ($)", scale=alt.Scale(zero=True)),
        color=alt.Color("Group:N", scale=alt.Scale(domain=["Recipients", "Other households"], range=[BLUE, ORANGE]), legend=alt.Legend(orient="top", title=None)),
        tooltip=[alt.Tooltip("week:Q", title="Week"), "Group:N", alt.Tooltip("Spend:Q", title="Spend ($)", format=".2f")],
    )
    if not report["pass"]:
        return lines.properties(height=300)
    band = alt.Chart(pd.DataFrame({"a": [first - 0.5], "b": [last]})).mark_rect(color="#e6ecf3").encode(x="a:Q", x2="b:Q")
    return (band + lines).properties(height=300)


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
    st.altair_chart(weekly_chart(report), width="stretch")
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
        if net["high"] < 0:
            st.error(f"It very likely lost money: {interval(net)} per household.")
        elif net["low"] > 0:
            st.success(f"It very likely made money: {interval(net)} per household.")
        else:
            st.warning(f"The data can’t settle it: the 95% interval is {interval(net)} per household.")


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
        r, colour = report["lift"]["whole basket, dollars"], BLUE
        clear = r["low"] > 0 or r["high"] < 0
        title = "Spending changed" if clear else "No detectable effect on spending"
        body = (f"Recipients’ weekly spend changed by **{money(r['estimate'])}** per household compared with "
                f"other households. The true effect is likely between {money(r['low'])} and {money(r['high'])}.")
        label = "Change in weekly spend per household, with its 95% interval"
    else:
        r, colour = report["placebo"]["whole basket, dollars"]["average"], GRAY
        title = "No answer: the check failed"
        body = f"{WHY_FAILED.get(campaign, '')} **No lift is claimed.**"
        label = "False change found before the campaign, on average, with its 95% interval"
    with st.container(key="verdict" if report["pass"] else "verdict_failed"):
        words, picture = st.columns([1, 1], gap="large", vertical_alignment="center")
        with words:
            st.header(title, anchor=False)
            st.write(body)
        with picture:
            st.caption(label)
            st.altair_chart(range_chart(r, colour), width="stretch", theme=None)
    st.caption(f"Type {kind}. {dates}. {report['recipients']:,} recipients compared with {report['others']:,} other households.")


def main():
    st.set_page_config(page_title="PromoLens", page_icon=":material/storefront:", layout="wide")
    st.html(STYLE)
    header = st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="bottom")
    with header.container(width="content"):
        st.title("PromoLens", anchor=False)
        st.write("Which grocery campaigns were worth running?")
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
