"""Look and charts shared by both pages."""
import altair as alt
import pandas as pd
import streamlit as st

# Streamlit doesn't rerun the app when someone switches theme, so nothing here may depend on
# which theme is on: these colours are readable on both backgrounds, and text inherits its colour.
BLUE, ORANGE, GRAY = "#3987e5", "#d95926", "#7d8794"
STYLE = """<style>
.stMainBlockContainer {max-width: 1080px; padding-top: 5rem;}
.st-key-verdict {background: light-dark(#f1f5fa, #141414); border-radius: 8px; padding: 1.75rem 2rem; margin-top: 0.75rem;}
.st-key-verdict_failed {background: light-dark(#fdf5e6, #1f1804); border-radius: 8px; padding: 1.75rem 2rem; margin-top: 0.75rem;}
@media (max-width: 640px) {.st-key-verdict, .st-key-verdict_failed {padding: 1.25rem 1rem;}}
.range {position: relative; height: 112px;}
.range * {position: absolute; white-space: nowrap;}
.range .zero {top: 0; height: 84px; border-left: 1.5px dashed currentColor;}
.range .none {top: -4px; margin-left: 7px; font-size: 13px; opacity: 0.8;}
.range .bar {top: 52px; height: 16px; border-radius: 8px; opacity: 0.35;}
.range .dot {top: 51px; width: 18px; height: 18px; margin-left: -9px; border-radius: 50%;}
.range .end {top: 80px; transform: translateX(-50%); font-size: 14px; font-weight: 600;}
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
    zero = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color=GRAY).encode(x="x:Q")
    return (zero + bars + dots).properties(height=34 * len(order) + 40)


def range_picture(r, colour, cur="$"):
    """One result drawn large, with its ends labelled."""
    edge = max(abs(r["low"]), abs(r["high"]), 0.01) * 1.35
    at = {k: 50 + 50 * r[k] / edge for k in ("low", "estimate", "high")}
    low, high = plain(r["low"], cur), plain(r["high"], cur)
    return (f'<div class="range" role="img" aria-label="Estimate {plain(r["estimate"], cur)}, range {low} to {high}">'
            f'<span class="zero" style="left:50%"></span><span class="none" style="left:50%">No change</span>'
            f'<span class="bar" style="left:{at["low"]:.2f}%;width:{at["high"] - at["low"]:.2f}%;background:{colour}"></span>'
            f'<span class="dot" style="left:{at["estimate"]:.2f}%;background:{colour}"></span>'
            f'<span class="end" style="left:{at["low"]:.2f}%">{low}</span><span class="end" style="left:{at["high"]:.2f}%">{high}</span></div>')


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
    band = alt.Chart(pd.DataFrame({"a": [campaign[0] - 0.5], "b": [last]})).mark_rect(color="#888888", opacity=0.2).encode(x="a:Q", x2="b:Q")
    return (band + lines).properties(height=300)


def verdict_panel(title, body, label, r, passed, cur="$"):
    with st.container(key="verdict" if passed else "verdict_failed"):
        words, picture = st.columns([1, 1], gap="large", vertical_alignment="center")
        with words:
            st.header(title, anchor=False)
            st.write(body)
        with picture:
            st.caption(label)
            st.html(range_picture(r, BLUE if passed else GRAY, cur))


def profit_result(net, cur="$", who="household"):
    if net["high"] < 0:
        st.error(f"It very likely lost money: {interval(net, cur)} per {who}.")
    elif net["low"] > 0:
        st.success(f"It very likely made money: {interval(net, cur)} per {who}.")
    else:
        st.warning(f"The data can’t settle it: the 95% interval is {interval(net, cur)} per {who}.")
