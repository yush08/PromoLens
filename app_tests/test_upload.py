"""python app_tests/test_upload.py  - the upload page and engine, with tidy, messy and hopeless files."""
import io
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis"))
from engine import DataProblem, analyze, guess_date_order, parse_amounts, prepare  # noqa: E402

sales = pd.read_csv(ROOT / "samples/purchases.csv", dtype=str)
people = pd.read_csv(ROOT / "samples/recipients.csv", dtype=str)
START, END = "2025-06-02", "2025-07-06"


def text(at):
    return " ".join(e.value for kind in (at.title, at.header, at.subheader, at.markdown, at.caption, at.warning, at.error, at.info, at.success) for e in kind)


def problem(words, call):
    try:
        call()
    except DataProblem as p:
        assert words in str(p), (words, str(p))
        return
    raise AssertionError(f"no problem raised: {words}")


# --- reading values
assert parse_amounts(pd.Series(["1,234.50", "$12", "₹ 1,000", "(5.00)", "-3", "12,50", "1.234,56", "abc", None, "1.5E+03", "5e-17"])).fillna(-999).tolist() == [1234.5, 12, 1000, -5, -3, -999, -999, -999, -999, 1500, 5e-17]
assert guess_date_order(pd.Series(["2025-01-02"])) == "year"
assert guess_date_order(pd.Series(["01/02/2025", "25/02/2025"])) == "day"
assert guess_date_order(pd.Series(["01/02/2025", "02/25/2025"])) == "month"
assert guess_date_order(pd.Series(["01/02/2025"])) is None

# --- the same data written differently gives the same answer
clean, _ = prepare(sales, "customer_id", "date", "amount", "year")
base = analyze(clean, people["customer_id"], START, END)
assert base["pass"] and base["lift"]["money"]["low"] <= 6 <= base["lift"]["money"]["high"], base.get("lift")
messy = sales.copy()
messy["date"] = pd.to_datetime(messy["date"]).dt.strftime("%d/%m/%Y 14:30")
messy["amount"] = "$" + messy["amount"]
messy["customer_id"] = " " + messy["customer_id"] + " "
messy = messy.sample(frac=1, random_state=1)
again, _ = prepare(messy, "customer_id", "date", "amount", "day")
assert analyze(again, people["customer_id"], START, END)["lift"]["money"] == base["lift"]["money"]
broken = sales.copy()
broken.loc[:99, "amount"] = "n/a"
assert "100 rows were skipped" in " ".join(prepare(broken, "customer_id", "date", "amount", "year")[1])

# --- large groups use the approximation, which must agree with real resampling
import engine  # noqa: E402
engine.EXACT_LIMIT = 10
near = analyze(clean, people["customer_id"], START, END)["lift"]["money"]
engine.EXACT_LIMIT = 5000
assert all(abs(near[k] - base["lift"]["money"][k]) < 0.2 for k in near), (near, base["lift"]["money"])

# --- recipients who were already drifting upward must be refused, not credited
drift = clean.merge(people.assign(got=1), left_on="customer", right_on="customer_id", how="left")
drift["amount"] += drift["got"].fillna(0) * (drift["date"] - drift["date"].min()).dt.days / 7 * 0.8
refused = analyze(drift, people["customer_id"], START, END)
assert not refused["pass"] and refused["reason"] == "ahead" and "lift" not in refused
assert max(w["week"] for w in refused["weekly"]) < 0

# --- hopeless inputs get a plain explanation
ids = people["customer_id"]
problem("no readable date", lambda: prepare(sales, "customer_id", "date", "amount", "month"))
problem("no readable amount", lambda: prepare(sales.assign(amount="x"), "customer_id", "date", "amount", "year"))
problem("three different columns", lambda: prepare(sales, "customer_id", "date", "date", "year"))
problem("no rows", lambda: prepare(sales.head(0), "customer_id", "date", "amount", "year"))
problem("ends before", lambda: analyze(clean, ids, END, START))
problem("purchases run from", lambda: analyze(clean, ids, "2030-01-01", "2030-02-01"))
problem("full weeks of purchases", lambda: analyze(clean, ids, "2025-02-01", "2025-03-01"))
problem("less than one full week", lambda: analyze(clean, ids, "2025-07-02", "2025-07-05"))
problem("None of the recipients", lambda: analyze(clean, pd.Series(["nobody"]), START, END))
problem("Only 20 recipients", lambda: analyze(clean, ids.head(20), START, END))
problem("Only 0 other customers", lambda: analyze(clean, clean["customer"], START, END))

# --- customers in another campaign are left out
others = pd.DataFrame({"customer": ids.head(50), "start": pd.Timestamp("2025-05-20"), "end": pd.Timestamp("2025-06-10")})
fewer = analyze(clean, ids, START, END, others)
assert fewer["recipients"] <= base["recipients"] - 45 and "50 customers were left out" in " ".join(fewer["notes"])

# --- the page: made-up sample
at = AppTest.from_file(str(ROOT / "views/your_campaign.py"), default_timeout=60).run()
assert not at.exception and "What your data needs" in [e.label for e in at.expander]
at.button_group[0].set_value("Made-up sample").run()
at.button[0].click().run()
assert not at.exception, at.exception
assert "Spending went up" in text(at) and [t.label for t in at.tabs][0] == "Can we trust it?"
at.date_input[0].set_value(pd.Timestamp("2025-05-26").date()).run()
assert "inputs changed" in text(at) and "Spending went up" not in text(at)


# --- the page: uploaded files, semicolons, odd names and day-first dates
def upload(p, r):
    page = AppTest.from_file(str(ROOT / "views/your_campaign.py"), default_timeout=60).run()
    page.file_uploader[0].set_value(("p.csv", p, "text/csv"))
    page.file_uploader[1].set_value(("r.csv", r, "text/csv"))
    return page.run()


def as_csv(table, **kw):
    out = io.StringIO()
    table.to_csv(out, index=False, **kw)
    return out.getvalue().encode("utf-8-sig")


renamed = messy.rename(columns={"customer_id": "Client No", "date": "Order Date", "amount": "Total"})[["Total", "Order Date", "Client No"]]
at = upload(as_csv(renamed, sep=";"), as_csv(people.rename(columns={"customer_id": "Client No"})))
assert not at.exception, at.exception
assert [s.value for s in at.selectbox[:5]] == ["Client No", "Order Date", "Total", "day", "Client No"], [s.value for s in at.selectbox[:5]]
assert at.button[0].disabled
at.date_input[0].set_value(pd.Timestamp(START).date())
at.date_input[1].set_value(pd.Timestamp(END).date())
next(s for s in at.selectbox if s.label == "Currency").set_value("₹")
at.run()
at.button[0].click().run()
assert not at.exception, at.exception
assert "Spending went up" in text(at) and f"₹{base['lift']['money']['estimate']:.2f}" in text(at)

for bad in (b"", b"just one column\n1\n2\n", b"\x00\x01\x02\xff\xfe", b'a,b,c\n"unclosed,1,2\n'):
    at = upload(bad, as_csv(people))
    assert not at.exception, (bad, at.exception)
    assert not at.button or at.button[0].disabled or at.error
print("upload tests passed")
