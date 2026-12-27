"""Look and charts shared by both pages: black cards, with one orange card for a result that can be trusted."""
import base64
import math

import altair as alt
import pandas as pd
import streamlit as st

ORANGE, YELLOW, GREEN, GRAY = "#f04a1f", "#ffd027", "#4acb8a", "#8d8b8d"
HATCH = "repeating-linear-gradient(135deg, {} 0 1.5px, transparent 1.5px 7px)"
STYLE = """<style>
.stMainBlockContainer {max-width: 1360px; padding: 5.5rem 2rem 3rem;}
.stApp [data-testid="stHeader"] {background: #070707;}
[data-testid="stTopNavLink"] {border-radius: 99px; padding: 0.55rem 1.1rem;}
[data-testid="stTopNavLink"][aria-current="page"] {background: #fff;}
[data-testid="stTopNavLink"][aria-current="page"] * {color: #0b0b0b !important;}
[class*="st-key-card"], [class*="st-key-hero"] {border-radius: 26px; padding: 1.6rem 1.7rem; border: 1px solid #2f2d2f; background: linear-gradient(160deg, #171617, #100f10);}
.st-key-hero_pass {background: #ee4117; border-color: #ff8a66;}
.st-key-hero_fail {background: #2c2b2c; border-color: #4a484a;}
.st-key-card_note {background: #2c2b2c; border-color: #4a484a;}
[data-testid="stButtonGroup"] button {border-radius: 99px !important; padding: 0.45rem 1.1rem; margin-right: 4px; border: 1px solid #333233 !important; background: #171617;}
[data-testid="stButtonGroup"] button[aria-checked="true"], [data-testid="stButtonGroup"] button[kind$="Active"] {background: #fff !important; color: #0b0b0b !important;}
[data-testid="stButtonGroup"] button[aria-checked="true"] *, [data-testid="stButtonGroup"] button[kind$="Active"] * {color: #0b0b0b !important;}
[data-testid="stMetric"] {background: #1d1c1d; border-radius: 16px; padding: 0.9rem 1.1rem;}
.pl * {box-sizing: border-box;}
.pl .label {font-size: 15px; color: #fff;}
.pl .big {font-size: 46px; line-height: 1.15; font-weight: 500; color: #fff;}
.pl .pill {display: inline-block; vertical-align: middle; margin-left: 10px; padding: 4px 13px; border-radius: 99px; background: #fff; color: #0b0b0b; font-size: 14px; font-weight: 600;}
.pl .legend {display: flex; flex-wrap: wrap; gap: 6px 18px; margin-top: 10px; font-size: 14px; color: #fff;}
.pl .legend i {display: inline-block; width: 16px; height: 3px; border-radius: 2px; margin-right: 7px; vertical-align: middle;}
.tiles {display: grid; grid-template-columns: 1fr 1fr; gap: 9px;}
.tile {background: #1f1e1f; border-radius: 16px; padding: 13px 16px;}
.tile span {display: block; font-size: 14px; color: #b9b6b9; border-left: 3px solid var(--c); padding-left: 8px; line-height: 1.1;}
.tile b {display: block; margin-top: 9px; font-size: 24px; font-weight: 500;}
.plot {position: relative; height: 335px; margin: 20px 0 30px 40px; border-bottom: 1px solid #ffffff99;}
.plot img {position: absolute; inset: 0; width: 100%; height: 100%; max-width: none;}
.plot .area {position: absolute; inset: 0;}
.plot .band {position: absolute; top: 0; bottom: 0; background: linear-gradient(#ffffff08, #ffffff38);}
.plot .y {position: absolute; left: -40px; transform: translateY(-50%); font-size: 13px; color: #fff;}
.plot .grid {position: absolute; left: 0; right: 0; border-top: 1px solid #ffffff2b;}
.plot .wk {position: absolute; top: 0; bottom: 0; transform: translateX(-50%);}
.plot .wk em {position: absolute; bottom: -26px; left: 50%; transform: translateX(-50%); font-size: 13px; font-style: normal; color: #fff;}
.plot .wk::before {content: ""; position: absolute; left: 50%; top: 0; bottom: 0; border-left: 1px solid #fff; opacity: 0;}
.plot .wk u {position: absolute; left: 50%; width: 11px; height: 11px; margin: 0 0 -5.5px -5.5px; border-radius: 50%; border: 2px solid #fff; opacity: 0;}
.plot .tip {position: absolute; z-index: 5; top: 6px; left: 50%; margin-left: 12px; padding: 12px 15px; border-radius: 14px; background: #070707; color: #fff; font-size: 14px; white-space: nowrap; pointer-events: none; opacity: 0;}
.plot .wk.late .tip {left: auto; right: 50%; margin: 0 12px 0 0;}
.plot .tip p {display: flex; justify-content: space-between; gap: 18px; margin: 5px 0 0;}
.plot .wk:hover::before, .plot .wk:hover u, .plot .wk:hover .tip {opacity: 1;}
.strip {display: flex; align-items: center; overflow-x: auto;}
.strip > div {flex: 1 0 118px; padding: 2px 16px; border-left: 1px solid #333233;}
.strip > .head {flex: 0 0 150px; border: 0; padding-left: 0; font-size: 15px; color: #d9d6d9;}
.strip span {font-size: 13px; color: #b9b6b9; white-space: nowrap;}
.strip b {display: block; font-size: 19px; font-weight: 500;}
.mini {position: relative; height: 14px; margin-top: 7px;}
.mini * {position: absolute;}
.mini .z {left: 50%; top: 0; height: 14px; border-left: 1px dashed #8d8b8d;}
.mini .r {top: 6px; height: 3px; border-radius: 2px; opacity: 0.55; background: var(--c);}
.mini .d {top: 3px; width: 9px; height: 9px; margin-left: -4.5px; border-radius: 50%; background: var(--c);}
.bars {display: flex; gap: 9px;}
.bars > div {flex: 1; text-align: center; font-size: 14px; color: #d9d6d9;}
.bars .track {position: relative; height: 210px; margin-bottom: 9px; border-radius: 16px; overflow: hidden; background-color: #1f1e1f; background-image: HATCHTRACK;}
.bars .fill {position: absolute; left: 0; right: 0; bottom: 0; min-height: 34px; border-radius: 14px; background: var(--c); color: #0b0b0b; font-size: 16px; font-weight: 600; text-align: left; padding: 7px 11px;}
.gauge {position: relative; max-width: 330px; margin: 0 auto; text-align: center;}
.gauge img {width: 100%; display: block;}
.gauge .mid {margin-top: -84px; font-size: 44px; font-weight: 500; line-height: 1.1;}
.gauge .sub {font-size: 15px; color: #c9c6c9;}
.range {position: relative; height: 104px; margin-top: 4px;}
.range * {position: absolute; white-space: nowrap;}
.range .zero {top: 0; height: 78px; border-left: 1.5px dashed #b9b6b9;}
.range .none {top: -4px; margin-left: 7px; font-size: 13px; color: #b9b6b9;}
.range .bar {top: 44px; height: 18px; border-radius: 9px; opacity: 0.4;}
.range .dot {top: 43px; width: 20px; height: 20px; margin-left: -10px; border-radius: 50%; border: 3px solid #fff;}
.range .end {top: 74px; transform: translateX(-50%); font-size: 15px; font-weight: 600;}
@media (max-width: 640px) {
  .stMainBlockContainer {padding: 5rem 0.8rem 2rem;}
  [class*="st-key-card"], [class*="st-key-hero"] {padding: 1.2rem 1.1rem; border-radius: 22px;}
  .plot .wk.odd em {display: none;}
  .bars {gap: 5px;} .bars .fill {font-size: 14px; padding: 7px 0; text-align: center;}
}
</style>""".replace("HATCHTRACK", HATCH.format("#343234"))


def money(value, cur="$"):
    # The escaped dollar sign stops Streamlit reading pairs of them as LaTeX
    return f"{'-' if round(value, 2) < 0 else ''}{cur.replace('$', chr(92) + '$')}{abs(value):,.2f}"


def plain(value, cur="$"):
    """For HTML and chart labels, which need no escaping."""
    return money(value, cur).replace("\\", "")


def interval(r, cur="$"):
    return f"{money(r['low'], cur)} to {money(r['high'], cur)}"


def card(name):
    """name must start with card_ or hero_ to get the card look."""
    return st.container(key=name, height="stretch")


def interval_chart(rows, title, cur="$"):
    """rows: name, estimate, low, high, kind"""
    data = pd.DataFrame(rows)
    order = data["name"].tolist()
    colour = alt.Color("kind:N", legend=None, scale=alt.Scale(domain=["real", "other"], range=[ORANGE, GRAY]))
    tips = [alt.Tooltip("name:N", title="Comparison"), alt.Tooltip("estimate:Q", title=f"Estimate ({cur})", format=".2f"),
            alt.Tooltip("low:Q", title=f"Low ({cur})", format=".2f"), alt.Tooltip("high:Q", title=f"High ({cur})", format=".2f")]
    base = alt.Chart(data).encode(y=alt.Y("name:N", sort=order, title=None, axis=alt.Axis(labelLimit=260, ticks=False, domain=False)), color=colour, tooltip=tips)
    bars = base.mark_rule(strokeWidth=5, opacity=0.5, strokeCap="round").encode(
        x=alt.X("low:Q", title=title, axis=alt.Axis(gridColor="#262526", tickCount=8)), x2="high:Q")
    dots = base.mark_circle(size=130, opacity=1).encode(x="estimate:Q")
    zero = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color="#d9d6d9", strokeDash=[4, 4]).encode(x="x:Q")
    return (zero + bars + dots).properties(height=36 * len(order) + 40, background="transparent")


def picture(svg, alt=""):
    """st.html drops inline SVG, so drawings go in as images."""
    data = base64.b64encode(svg.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ', 1).encode()).decode()
    return f'<img src="data:image/svg+xml;base64,{data}" alt="{alt}">'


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


def nice_step(top):
    """A round gap that gives three to five gridlines up to top."""
    size = 10 ** math.floor(math.log10(top / 3))
    return next(m * size for m in (1, 2, 2.5, 5, 10) if top / (m * size) <= 5)


def weekly_plot(weekly, campaign, names, cur):
    """Weekly spend in both groups. campaign: first and last campaign week to highlight, or None."""
    weeks = [w["week"] for w in weekly]
    first, span = weeks[0], max(weeks[-1] - weeks[0], 1)
    top = max(max(w["recipients"], w["others"]) for w in weekly) * 1.12 or 1
    x = {w: 100 * (w - first) / span for w in weeks}
    line = lambda rows, key: " ".join(f"{x[r['week']]:.2f},{100 - 100 * r[key] / top:.2f}" for r in rows)
    draw = lambda pts, colour, dash="": (f'<polyline points="{pts}" fill="none" stroke="{colour}" stroke-width="2.5" stroke-linejoin="round" '
                                         f'stroke-dasharray="{dash}" vector-effect="non-scaling-stroke"/>')
    shape = ",".join(f"{a}% {b}%" for a, b in (p.split(",") for p in line(weekly, "recipients").split()))
    out = [f'<div class="area" style="background:{HATCH.format("#ffffff3d")};clip-path:polygon(0% 100%,{shape},100% 100%)"></div>']
    step = nice_step(top)
    for i in range(int(top / step) + 1):
        out.append(f'<div class="grid" style="bottom:{100 * i * step / top:.2f}%"></div><span class="y" style="top:{100 - 100 * i * step / top:.2f}%">{cur}{i * step:g}</span>')
    lines = draw(line(weekly, "others"), "#0b0b0b" if campaign else "#a9a6a9") + draw(line(weekly, "recipients"), "#fff")
    if campaign:
        during = [w for w in weekly if campaign[0] <= w["week"] <= campaign[1]]
        left = max(x[during[0]["week"]] - 50 / span, 0)
        out.append(f'<div class="band" style="left:{left:.2f}%;right:{100 - x[during[-1]["week"]]:.2f}%"></div>')
        lines += draw(line(during, "recipients"), YELLOW)
    out.append(picture(f'<svg width="100" height="100" viewBox="0 0 100 100" preserveAspectRatio="none">{lines}</svg>'))
    skip = max(1, math.ceil(len(weekly) / 14))
    for i, w in enumerate(weekly):
        name = f"<em>{w['week']}</em>" if i % skip == 0 else ""
        dots = "".join(f'<u style="bottom:{100 * w[k] / top:.2f}%;background:{c}"></u>' for k, c in (("recipients", "#fff"), ("others", "#0b0b0b")))
        out.append(f'<div class="wk{" late" if x[w["week"]] > 55 else ""}{" odd" if (i // skip) % 2 else ""}" style="left:{x[w["week"]]:.2f}%;width:{100 / len(weekly):.2f}%">{name}{dots}'
                   f'<div class="tip">Week {w["week"]}<p><span>{names[0]}</span><b>{plain(w["recipients"], cur)}</b></p><p><span>{names[1]}</span><b>{plain(w["others"], cur)}</b></p></div></div>')
    return f'<div class="plot" role="img" aria-label="Average weekly spend for {names[0]} and {names[1]}">{"".join(out)}</div>'


def overview(title, body, label, r, report, campaign, cur="$", names=("Recipients", "Other households"), x_title="Week of 2017", who="household"):
    """The verdict beside the weekly spend chart, then the fake start dates. r: the interval to draw."""
    passed = report["pass"]
    dates = next(v for k, v in report["placebo"].items() if k in ("money", "whole basket, dollars"))["dates"]
    left, right = st.columns([2, 3], gap="small")
    with left, card("card_verdict"):
        st.header(title, anchor=False)
        st.write(body)
        st.caption(label)
        st.html(range_picture(r, ORANGE if passed else GRAY, cur))

        tiles = [("Recipients", f"{report['recipients']:,}", YELLOW), (names[1], f"{report['others']:,}", "#fff"),
                 ("Fake dates tested", len(dates), GRAY), ("Pre-campaign check", "Passed" if passed else "Failed", GREEN if passed else ORANGE)]
        st.html('<div class="pl tiles">' + "".join(f'<div class="tile" style="--c:{c}"><span>{n}</span><b>{v}</b></div>' for n, v, c in tiles) + "</div>")
    with right, card("hero_pass" if passed else "hero_fail"):
        big = plain(r["estimate"], cur) if passed else "Not claimed"
        pill = f"per {who}, per week" if passed else "Check failed"
        key = [("#fff", names[0]), ("#0b0b0b" if passed else "#a9a6a9", names[1])]
        if passed:
            key.insert(1, (YELLOW, f"{names[0]}, campaign weeks"))
        st.html(f'<div class="pl"><div class="label">Estimated lift</div><div class="big">{big}<span class="pill">{pill}</span></div>'
                f'<div class="legend">{"".join(f"<span><i style=background:{c}></i>{n}</span>" for c, n in key)}</div>'
                f'{weekly_plot(report["weekly"], campaign if passed else None, names, cur)}'
                f'<div class="label" style="text-align:center">{x_title}. Average weekly spend per {who}.{"" if passed else " Campaign weeks are left out."}</div></div>')
    with card("card_fakes"):
        edge = max(max(abs(d["low"]), abs(d["high"])) for d in dates.values()) * 1.05
        cells = []
        for week, d in dates.items():
            false = d["low"] > 0 or d["high"] < 0
            at = {k: 50 + 50 * d[k] / edge for k in ("low", "estimate", "high")}
            cells.append(f'<div style="--c:{ORANGE if false else GREEN}" title="95% interval {plain(d["low"], cur)} to {plain(d["high"], cur)}"><span>Week {week}{", false effect" if false else ""}</span>'
                         f'<b>{plain(d["estimate"], cur)}</b><div class="mini"><i class="z"></i><i class="r" style="left:{at["low"]:.1f}%;width:{at["high"] - at["low"]:.1f}%"></i><i class="d" style="left:{at["estimate"]:.1f}%"></i></div></div>')
        st.html(f'<div class="pl strip"><div class="head">Fake start dates<br><span>Should be near zero</span></div>{"".join(cells)}</div>')


def detection_bars(results):
    """How often a known lift was found. results: (lift, share) pairs."""
    st.html('<div class="pl bars">' + "".join(
        f'<div><div class="track"><div class="fill" style="height:{share:.0%};--c:{GREEN if share >= 0.8 else YELLOW}">{share:.0%}</div></div>${lift:g}</div>' for lift, share in results) + "</div>")


def gauge(value, needed, cur="$"):
    """Measured weekly lift as a share of the lift needed to break even."""
    share = value / needed if needed > 0 else 1
    shown = min(max(share, 0), 1)
    arc = math.pi * 80
    a = math.pi * (1 - shown)
    colour = GREEN if share >= 1 else ORANGE
    path = 'd="M20 100 A80 80 0 0 1 180 100" fill="none" stroke-width="26" stroke-linecap="round"'
    drawing = (f'<svg viewBox="0 0 200 118">'
            f'<path {path} stroke="#2b292b"/><path {path} stroke="{colour}" stroke-dasharray="{arc * shown:.1f} 999"/>'
            f'<circle cx="{100 + 80 * math.cos(a):.1f}" cy="{100 - 80 * math.sin(a):.1f}" r="8" fill="#fff"/></svg>')
    st.html(f'<div class="pl gauge">{picture(drawing, f"{share:.0%} of the lift needed to break even")}'
            f'<div class="mid">{share:.0%}</div><div class="sub">of the lift needed<br>{plain(value, cur)} measured, {plain(needed, cur)} needed</div></div>')


def profit_result(net, cur="$", who="household"):
    if net["high"] < 0:
        st.error(f"It very likely lost money: {interval(net, cur)} per {who}.")
    elif net["low"] > 0:
        st.success(f"It very likely made money: {interval(net, cur)} per {who}.")
    else:
        st.warning(f"The data can’t settle it: the 95% interval is {interval(net, cur)} per {who}.")
