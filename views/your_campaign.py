"""Upload purchases and campaign recipients, and get the same analysis as the worked example."""
import csv
import io
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "analysis")]
from engine import DataProblem, analyze, clean_ids, guess_date_order, parse_dates, prepare  # noqa: E402
from profit import break_even_lift, households_per_arm, net_profit  # noqa: E402
from ui import card, gauge, interval_chart, money, overview, profit_result  # noqa: E402

IN_BROWSER = sys.platform == "emscripten"  # the GitHub Pages version, see index.html
GROUPS = ("Recipients", "Other customers")
ORDERS = {"year": "Year first (2025-03-31)", "day": "Day first (31/03/2025)", "month": "Month first (03/31/2025)"}
REASONS = {
    "behind": "Recipients were already falling behind other customers before the campaign.",
    "ahead": "Recipients were already pulling ahead of other customers before the campaign.",
    "unstable": "The method found effects at fake start dates, when nothing happened.",
    "noisy": "Spending varies too much for the method to show that it works here.",
}
SAMPLE = ("2025-06-02", "2025-07-06")


def read_csv(file):
    """Parsed once per upload and kept only in this visitor's session."""
    kept = st.session_state.setdefault("tables", {})
    key = getattr(file, "file_id", str(file))
    if key not in kept:
        raw = Path(file).read_bytes() if isinstance(file, Path) else file.getvalue()
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("cp1252", errors="replace")
        if not text.strip():
            raise DataProblem("That file is empty.")
        try:
            sep = csv.Sniffer().sniff(text.split("\n", 1)[0], ",;\t|").delimiter
        except csv.Error:
            sep = ","
        try:
            kept[key] = pd.read_csv(io.StringIO(text), sep=sep, dtype=str)
        except (pd.errors.ParserError, pd.errors.EmptyDataError):
            raise DataProblem("That file could not be read as a table. Save it as a plain CSV with one header row.") from None
    return kept[key]


def guess(columns, *words):
    """Position of the first column whose name contains one of the words, best word first."""
    names = [str(c).lower() for c in columns]
    return next((i for w in words for i, n in enumerate(names) if w in n), 0)


def pick(where, label, table, *words, key):
    return where.selectbox(label, list(table.columns), index=guess(table.columns, *words), key=key)


def pick_order(where, column, key):
    order = guess_date_order(column)
    choice = where.selectbox("Date format", list(ORDERS), format_func=ORDERS.get, index=list(ORDERS).index(order or "day"), key=key)
    if order is None:
        where.caption(":material/warning: These dates could be read two ways. Check this one.")
    return choice


def other_campaigns():
    with st.expander("Other campaigns running around the same time (optional)"):
        st.write("Customers who were in another campaign can blur the result. Add them here and they’ll be left out.")
        file = st.file_uploader("Other campaigns CSV", type="csv", help="One row per customer per campaign, with the campaign’s start and end dates.")
        if not file:
            return None, None
        table = read_csv(file)
        if len(table.columns) < 3:
            raise DataProblem("The other campaigns file needs three columns: customer ID, start date and end date.")
        a, b, c, d = st.columns(4)
        names = [pick(a, "Customer ID", table, "customer", "household", "client", "user", "id", key="o_id"),
                 pick(b, "Start date", table, "start", "from", "begin", key="o_start"),
                 pick(c, "End date", table, "end", "until", "to", key="o_end")]
        order = pick_order(d, table[names[1]], "o_order")
        out = pd.DataFrame({"customer": clean_ids(table[names[0]]), "start": parse_dates(table[names[1]], order), "end": parse_dates(table[names[2]], order)})
        if out.isna().any(axis=1).mean() > 0.05:
            raise DataProblem("Some rows in the other campaigns file have no readable customer ID or dates. Check its columns and date format.")
        return out.dropna(), (file.file_id, *names, order)


def inputs():
    """Everything the analysis needs, plus a signature that changes when any of it does."""
    source = st.segmented_control("Data", ["My files", "Made-up sample"], default="My files", required=True)
    sample = source == "Made-up sample"
    if sample:
        st.caption("An invented shop with 1,600 customers. A lift averaging about \\$6 per recipient per week was planted, so you can see whether it’s found.")
        buys, got = ROOT / "samples/purchases.csv", ROOT / "samples/recipients.csv"
        a, b = st.columns(2)
        for where, name in ((a, "purchases"), (b, "recipients")):
            if IN_BROWSER:  # download buttons need a server
                where.link_button(f"Download sample {name}", f"samples/{name}.csv")
            else:
                where.download_button(f"Download sample {name}", (ROOT / f"samples/{name}.csv").read_bytes(), f"{name}.csv", "text/csv")
    else:
        a, b = st.columns(2, gap="large")
        buys = a.file_uploader("Purchases CSV", type="csv", help="One row per purchase: customer ID, date and amount paid. Include customers who didn’t get the campaign.")
        got = b.file_uploader("Campaign recipients CSV", type="csv", help="One row per customer who got the campaign.")
        st.caption("Your files stay in your browser. They are never uploaded." if IN_BROWSER else
                   "Files are read in memory by the computer running this app, and the app doesn’t save them.")
        if not (buys and got):
            return None
    sales, people = read_csv(buys), read_csv(got)
    if len(sales.columns) < 3:
        raise DataProblem("The purchases file needs at least three columns: customer ID, date and amount.")

    st.subheader("Check the columns")
    a, b, c, d, e = st.columns(5)
    who = pick(a, "Customer ID", sales, "customer", "household", "client", "user", "id", key="p_id")
    when = pick(b, "Purchase date", sales, "date", "time", "day", key="p_date")
    paid = pick(c, "Amount paid", sales, "amount", "sales", "total", "price", "value", "paid", key="p_amount")
    order = pick_order(d, sales[when], "p_order")
    person = pick(e, "Recipient ID", people, "customer", "household", "client", "user", "id", key="r_id")

    st.subheader("When did the campaign run?")
    a, b, c = st.columns(3)
    first, last = (pd.Timestamp(x).date() if sample else None for x in SAMPLE)
    start = a.date_input("First day", first, key=f"start_{sample}")
    end = b.date_input("Last day", last, key=f"end_{sample}")
    cur = c.selectbox("Currency", ["$", "€", "£", "₹"])
    others, others_key = (None, None) if sample else other_campaigns()
    signature = (str(getattr(buys, "file_id", buys)), str(getattr(got, "file_id", got)), who, when, paid, order, person, start, end, others_key)
    ready = start is not None and end is not None

    def run():
        data, notes = prepare(sales, who, when, paid, order)
        report = analyze(data, people[person], start, end, others)
        report["notes"] = notes + report["notes"]
        return report

    return signature, ready, run, cur


def show_trust(report, cur):
    placebo = report["placebo"]["money"]
    with card("card_check"):
        st.subheader("What happens when there is no campaign?")
        st.write("The same method, run at fake start dates. It should find about zero each time.")
        rows = [{"name": f"Fake start, {-int(w)} weeks early", "kind": "other", **r} for w, r in placebo["dates"].items()]
        rows.append({"name": "Average of fake starts", "kind": "other", **placebo["average"]})
        if report["pass"]:
            rows.append({"name": "Real campaign", "kind": "real", **report["lift"]["money"]})
        st.altair_chart(interval_chart(rows, f"Change in weekly spend vs other customers ({cur}, 95% interval)", cur), width="stretch")
        if report["pass"]:
            st.caption("The method compares changes, not levels.")
        with st.expander("Weekly figures"):
            st.dataframe(pd.DataFrame(report["weekly"]).round(2), hide_index=True, width="stretch")


def show_profit(report, cur):
    controls, dial, results = st.columns([3, 3, 4], gap="small")
    with controls, card("card_costs"):
        st.subheader("Set your own cost and margin")
        contact = st.number_input(f"Cost to reach one customer ({cur})", 0.0, value=1.0, step=0.1)
        discount = st.number_input(f"Average discount used per recipient ({cur})", 0.0, value=0.0, step=0.1, help="Only what your shop paid for. Leave at 0 if there was none.")
        margin = st.number_input("Profit margin (%)", 1, 100, 25) / 100
    weeks, lift = report["campaign_weeks"], report["lift"]["money"]
    needed = break_even_lift(weeks, margin, contact, discount)
    net = {k: net_profit(lift[k], weeks, margin, contact, discount) for k in ("estimate", "low", "high")}
    with dial, card("card_gauge"):
        st.subheader("Progress to break-even")
        gauge(lift["estimate"], needed, cur)
    with results, card("card_profit"):
        a, b = st.columns(2)
        a.metric("Weekly lift needed", money(needed, cur))
        b.metric("Weekly lift measured", money(lift["estimate"], cur))
        st.metric("Best estimate of profit per recipient", money(net["estimate"], cur))
        profit_result(net, cur, "recipient")
    st.caption("Assumes your purchase amounts are what customers paid after discounts. Counts campaign weeks only.")


def show_next(report, cur):
    with card("card_note"):
        st.subheader("Get a firmer answer next time")
        st.write("Pick customers as usual, then hold back a random half. The two halves can then be compared directly.")
        left, right = st.columns([2, 3], gap="large")
        start = max(round(report["usual_spend"] * 0.05, 2), 0.01)
        effect = left.number_input(f"Smallest weekly lift worth detecting ({cur})", 0.01, value=start)
        left.caption("Starts at 5% of what recipients usually spend.")
        right.metric("Customers needed in each half", f"{max(2, households_per_arm(report['adjusted_sd'], effect)):,}")
        right.caption(f"For 80% power, 5% significance and a {report['campaign_weeks']}-week campaign.")


def show(report, cur):
    if report["pass"]:
        r = report["lift"]["money"]
        if r["low"] > 0 or r["high"] < 0:
            title = "Spending went up" if r["estimate"] > 0 else "Spending went down"
        else:
            title = "No detectable effect on spending"
        body = (f"Recipients’ weekly spend changed by **{money(r['estimate'], cur)}** per customer compared with other customers. "
                f"The true effect is likely between {money(r['low'], cur)} and {money(r['high'], cur)}.")
        label = "Change in weekly spend per customer, with its 95% interval"
    else:
        r = report["placebo"]["money"]["average"]
        title, body = "No answer: the check failed", f"{REASONS[report['reason']]} **No lift is claimed.**"
        label = "False change found before the campaign, on average, with its 95% interval"
    overview(title, body, label, r, report, (0, report["campaign_weeks"] - 1), cur, GROUPS, "Weeks from the campaign’s start", "customer")
    st.caption("Everyone compared bought something in the 8 weeks before the campaign.")
    if report["notes"]:
        with st.expander(f"Notes about your data ({len(report['notes'])})", expanded=True):
            st.markdown("\n".join(f"- {n}" for n in report["notes"]))
    if not report["pass"]:
        st.caption("The check is strict on purpose. In tests on made-up shops with nothing wrong, it still turned away about 1 in 7.")
        show_trust(report, cur)
        return
    for tab, draw in zip(st.tabs(["Can we trust it?", "Did it pay off?", "What next?"]), (show_trust, show_profit, show_next)):
        with tab:
            draw(report, cur)


def main():
    st.title("Did your campaign work?", anchor=False)
    st.write("Upload your purchases and the customers who got the campaign. You’ll get an answer only if your data can support one.")
    try:
        given = inputs()
        if given is None:
            with st.expander("What your data needs", expanded=True):
                st.markdown(
                    "- **Purchases:** customer ID, date and amount, for customers with **and** without the campaign\n"
                    "- **Recipients:** the IDs of customers who got it\n"
                    "- **History:** at least 12 full weeks before the campaign, and ideally 18\n"
                    "- **Size:** at least 100 active customers in each group")
            return
        signature, ready, run, cur = given
        if st.button("Analyze", type="primary", disabled=not ready):
            st.session_state.pop("result", None)
            with st.spinner("Testing fake start dates…"):
                st.session_state["result"] = (signature, run())
        elif not ready:
            st.caption("Enter the campaign’s first and last day to continue.")
    except DataProblem as problem:
        st.error(str(problem).replace("$", "\\$"))
        return
    kept = st.session_state.get("result")
    if kept and kept[0] == signature:
        st.divider()
        show(kept[1], cur)
        st.divider()
        st.caption("Customers weren’t randomly chosen, so this depends on both groups changing by the same amount without the campaign. "
                   "Fake start dates test that but can’t prove it.")
    elif kept:
        st.info("The inputs changed. Press Analyze to update the result.")


main()
