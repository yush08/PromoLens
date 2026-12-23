"""Look and charts shared by both pages."""
import altair as alt
import pandas as pd
import streamlit as st

BLUE, ORANGE, GRAY, INK = "#2a78d6", "#eb6834", "#7d8794", "#14202e"
STYLE = """<style>
.stMainBlockContainer {max-width: 1080px; padding-top: 5rem;}
.st-key-verdict {background: #f1f5fa; border-radius: 8px; padding: 1.75rem 2rem; margin-top: 0.75rem;}
.st-key-verdict_failed {background: #fdf5e6; border-radius: 8px; padding: 1.75rem 2rem; margin-top: 0.75rem;}
@media (max-width: 640px) {.st-key-verdict, .st-key-verdict_failed {padding: 1.25rem 1rem;}}
</style>"""


def money(value, cur="$"):
    # The escaped dollar sign stops Streamlit reading pairs of them as LaTeX
    return f"{'-' if round(value, 2) < 0 else ''}{cur.replace('$', chr(92) + '$')}{abs(value):,.2f}"


def plain(value, cur="$"):
    """For chart labels, which need no escaping."""
    return money(value, cur).replace("\\", "")


def interval(r, cur="$"):
    return f"{money(r['low'], cur)} to {money(r['high'], cur)}"


def interval_chart(rows, title, cur="$"):
    """rows: name, estimate, low, high, kind"""
    data = pd.DataFrame(rows)
    order = data["name"].tolist()
    colour = alt.Color("kind:N", legend=None, scale=alt.Scale(domain=["real", "other"], range=[BLUE, GRAY]))
    tips = [alt.Tooltip("name:N", title="Comparison"), alt.Tooltip("estimate:Q", title=f"Estimate ({cur})", format=".2f"),
            alt.Tooltip("low:Q", title=f"Low ({cur})", format=".2f"), alt.Tooltip("high:Q", title=f"High ({cur})", format=".2f")]
    base = alt.Chart(data).encode(y=alt.Y("name:N", sort=order, title=None, axis=alt.Axis(labelLimit=260, ticks=False, domain=False)), color=colour, tooltip=tips)
    bars = base.mark_rule(strokeWidth=2).encode(x=alt.X("low:Q", title=title), x2="high:Q")
    dots = base.mark_circle(size=90, opacity=1).encode(x="estimate:Q")
    zero = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color=INK).encode(x="x:Q")
    return (zero + bars + dots).properties(height=34 * len(order) + 40)


def range_chart(r, colour, cur="$"):
    """One result drawn large, with its ends labelled."""
    edge = max(abs(r["low"]), abs(r["high"]), 0.01) * 1.35
    data = pd.DataFrame([r])
    x = alt.Scale(domain=[-edge, edge], nice=False)
    zero = alt.Chart(pd.DataFrame({"x": [0], "label": ["No change"]}))
    ends = pd.DataFrame([{"x": r["low"], "label": plain(r["low"], cur)}, {"x": r["high"], "label": plain(r["high"], cur)}])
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


def weekly_chart(weekly, campaign=None, names=("Recipients", "Other households"), x_title="Week of 2017", cur="$"):
    """campaign: first and last campaign week to shade, or None."""
    data = pd.DataFrame(weekly).rename(columns={"recipients": names[0], "others": names[1]})
    long = data.melt("week", var_name="Group", value_name="Spend")
    first, last = int(data["week"].min()), int(data["week"].max())
    lines = alt.Chart(long).mark_line(strokeWidth=2, point=alt.OverlayMarkDef(size=30)).encode(
        x=alt.X("week:Q", title=x_title, axis=alt.Axis(grid=False, tickMinStep=1, format="d"), scale=alt.Scale(domain=[first, last], nice=False, zero=False)),
        y=alt.Y("Spend:Q", title=f"Average weekly spend ({cur})", scale=alt.Scale(zero=True)),
        color=alt.Color("Group:N", scale=alt.Scale(domain=list(names), range=[BLUE, ORANGE]), legend=alt.Legend(orient="top", title=None)),
        tooltip=[alt.Tooltip("week:Q", title="Week"), "Group:N", alt.Tooltip("Spend:Q", title=f"Spend ({cur})", format=",.2f")],
    )
    if not campaign:
        return lines.properties(height=300)
    band = alt.Chart(pd.DataFrame({"a": [campaign[0] - 0.5], "b": [last]})).mark_rect(color="#e6ecf3").encode(x="a:Q", x2="b:Q")
    return (band + lines).properties(height=300)


def verdict_panel(title, body, label, r, passed, cur="$"):
    with st.container(key="verdict" if passed else "verdict_failed"):
        words, picture = st.columns([1, 1], gap="large", vertical_alignment="center")
        with words:
            st.header(title, anchor=False)
            st.write(body)
        with picture:
            st.caption(label)
            st.altair_chart(range_chart(r, BLUE if passed else GRAY, cur), width="stretch", theme=None)


def profit_result(net, cur="$", who="household"):
    if net["high"] < 0:
        st.error(f"It very likely lost money: {interval(net, cur)} per {who}.")
    elif net["low"] > 0:
        st.success(f"It very likely made money: {interval(net, cur)} per {who}.")
    else:
        st.warning(f"The data can’t settle it: the 95% interval is {interval(net, cur)} per {who}.")
