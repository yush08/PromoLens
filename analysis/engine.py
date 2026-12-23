"""Campaign lift for any shop's purchase records. No files, no database, no Streamlit.

The method is the one in unmatched.py: change in average weekly spend, recipients minus
other customers, trusted only if it finds about nothing at fake start dates. Differences:
- weeks are 7-day blocks counted from the campaign's own start date
- the limit on the average fake gap is 5% of recipients' usual spend, not a fixed $2
- each group needs at least 100 active customers
"""
import re

import numpy as np
import pandas as pd

BEFORE, TEST, DATES, DRAWS = 8, 4, 7, 2000
MIN_GROUP, MAX_GAP_SHARE, MAX_BAD_ROWS = 100, 0.05, 0.05
EXACT_LIMIT = 5000  # larger groups use the normal approximation to the same resampling
NUMBER = re.compile(r"-?((\d+|\d{1,3}(,\d{3})+)(\.\d*)?|\.\d+)([eE][+-]?\d+)?")


class DataProblem(Exception):
    """Something the user has to fix. The message is shown to them as it is."""


def clean_ids(column):
    return column.astype("string").str.strip().replace("", pd.NA)


def parse_amounts(column):
    text = column.astype("string").str.strip().str.replace(r"[$€£₹\s]", "", regex=True)
    text = text.str.replace(r"^\((.+)\)$", r"-\1", regex=True)  # (12.50) means -12.50
    ok = text.map(lambda v: bool(NUMBER.fullmatch(v)), na_action="ignore").fillna(False).astype(bool)
    return pd.to_numeric(text.where(ok).str.replace(",", ""), errors="coerce").astype(float)


def guess_date_order(column):
    """'year', 'day' or 'month' first, or None when the file doesn't settle it."""
    parts = column.astype("string").str.strip().str.extract(r"^(\d{1,4})[-/. ](\d{1,2})[-/. ](\d{1,4})").dropna().astype(int)
    if parts.empty:
        return "year"
    if (parts[0] > 31).mean() > 0.5:
        return "year"
    if (parts[0] > 12).any() and not (parts[1] > 12).any():
        return "day"
    if (parts[1] > 12).any() and not (parts[0] > 12).any():
        return "month"
    return None


def parse_dates(column, order):
    text = column.astype("string").str.strip()
    if order == "year":
        dates = pd.to_datetime(text, errors="coerce", format="ISO8601", utc=False)
    else:
        day = text.str.extract(r"^(\d{1,2}[-/. ]\d{1,2}[-/. ]\d{2,4})")[0].str.replace(r"[-. ]", "/", regex=True)
        lead = "%d/%m/" if order == "day" else "%m/%d/"
        dates = pd.to_datetime(day, errors="coerce", format=lead + "%Y")
        dates = dates.fillna(pd.to_datetime(day, errors="coerce", format=lead + "%y"))
    return dates.dt.normalize()


def prepare(purchases, customer, date, amount, order):
    """Returns clean purchases and plain-word notes on anything dropped or odd."""
    if purchases.empty:
        raise DataProblem("The purchases file has no rows.")
    if len({customer, date, amount}) < 3:
        raise DataProblem("Customer, date and amount must be three different columns.")
    try:
        dates = parse_dates(purchases[date], order)
    except (ValueError, AttributeError):
        raise DataProblem(f"The dates in “{date}” could not be read. Use one format without time zones, such as 2025-03-31.") from None
    data = pd.DataFrame({"customer": clean_ids(purchases[customer]), "date": dates, "amount": parse_amounts(purchases[amount])})
    notes = []
    for name, label in (("customer", "customer ID"), ("date", "date"), ("amount", "amount")):
        bad = int(data[name].isna().sum())
        if bad > MAX_BAD_ROWS * len(data):
            source = {"customer": customer, "date": date, "amount": amount}[name]
            raise DataProblem(f"{bad:,} of {len(data):,} rows have no readable {label}. Check that “{source}” is the right column and format.")
        if bad:
            notes.append(f"{bad:,} rows were skipped because the {label} could not be read.")
    repeats = int(purchases.duplicated().sum())
    if repeats:
        notes.append(f"{repeats:,} rows are exact copies of another row. They were kept, because they may be real repeat purchases.")
    data = data.dropna()
    refunds = int((data["amount"] < 0).sum())
    if refunds:
        notes.append(f"{refunds:,} rows have negative amounts. They were treated as refunds.")
    return data, notes


def resample(z, rng):
    """Group means of each column of z: row 0 is the real sample, the rest are resamples."""
    n, real = len(z), z.mean(0, keepdims=True)
    if n > EXACT_LIMIT:
        draws = rng.multivariate_normal(real[0], np.cov(z, rowvar=False) / n, DRAWS, method="eigh")
    else:
        share = np.full(n, 1 / n)
        draws = np.vstack([rng.multinomial(n, share, size=100) @ z / n for _ in range(DRAWS // 100)])
    return np.vstack([real, draws])


def summary(values):
    low, high = np.percentile(values[1:], [2.5, 97.5])
    return {"estimate": float(values[0]), "low": float(low), "high": float(high)}


def analyze(purchases, recipients, start, end, others=None):
    """purchases: customer, date, amount. recipients: IDs. others: customer, start, end of
    other campaigns; anyone in one that touched the campaign or the 8 weeks before is left out."""
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    if end < start:
        raise DataProblem("The campaign ends before it starts.")
    first, last = purchases["date"].min(), purchases["date"].max()
    if not first <= start <= last:
        raise DataProblem(f"The campaign starts on {start:%B %d, %Y}, but purchases run from {first:%B %d, %Y} to {last:%B %d, %Y}.")
    history = (start - first).days // 7
    if history < BEFORE + TEST:
        raise DataProblem(f"There are {history} full weeks of purchases before the campaign. At least {BEFORE + TEST} are needed.")
    weeks = (min(end, last) - start).days + 1
    weeks //= 7
    if weeks < 1:
        raise DataProblem("The data covers less than one full week of the campaign.")
    notes = []
    if end > last:
        notes.append(f"Purchases stop on {last:%B %d, %Y}, before the campaign ends. Only the first {weeks} full weeks were measured.")

    ids = pd.Index(purchases["customer"].unique())
    ids = ids[np.argsort(ids.astype(float))] if all(re.fullmatch(r"\d{1,15}", i) for i in ids) else ids.sort_values()
    wanted = pd.Index(clean_ids(pd.Series(recipients)).dropna().unique())
    treated = ids.isin(wanted)
    missing = len(wanted) - int(treated.sum())
    if not treated.any():
        raise DataProblem("None of the recipients appear in the purchases file. Check that both files use the same customer IDs.")
    if missing:
        notes.append(f"{missing:,} of {len(wanted):,} recipients never appear in the purchases file, so they were left out.")
    keep = np.ones(len(ids), bool)
    if others is not None:
        clash = others[(others["start"] <= end) & (others["end"] >= start - pd.Timedelta(days=7 * BEFORE))]
        keep = ~ids.isin(clash["customer"])
        notes.append(f"{int((~keep).sum()):,} customers were left out because they were in another campaign during this one or in the {BEFORE} weeks before.")

    # Columns run from the oldest full week before the start to the last full campaign week
    block = (purchases["date"] - start).dt.days // 7 + history
    inside = block.between(0, history + weeks - 1).to_numpy()
    spend = np.zeros((len(ids), history + weeks))
    np.add.at(spend, (ids.get_indexer(purchases["customer"][inside]), block[inside]), purchases["amount"][inside])
    spend, t = spend[keep], treated[keep]

    def blocks(at, length):
        """Per-customer totals for one comparison: before, during, and whether active before."""
        b, d = spend[:, at - BEFORE:at].mean(1), spend[:, at:at + length].mean(1)
        on = (spend[:, at - BEFORE:at] > 0).any(1)
        return np.column_stack([b * on, d * on, on]), on

    real, on = blocks(history, weeks)
    counts = int((t & on).sum()), int((~t & on).sum())
    if min(counts) < MIN_GROUP:
        who = "recipients" if counts[0] < MIN_GROUP else "other customers"
        raise DataProblem(f"Only {min(counts):,} {who} bought something in the {BEFORE} weeks before the campaign. At least {MIN_GROUP} are needed for a usable answer.")

    starts = list(range(max(BEFORE, history - TEST - DATES + 1), history - TEST + 1))
    if len(starts) < DATES:
        notes.append(f"There is only enough history for {len(starts)} fake start dates instead of {DATES}, so the check is weaker.")
    # The real campaign is computed alongside, but returned only if the check passes
    z = np.column_stack([blocks(s, TEST)[0] for s in starts] + [real]).astype(float)
    rng = np.random.default_rng(0)
    a, b = resample(z[t], rng), resample(z[~t], rng)

    def gaps(k):
        tb, td = a[:, 3 * k] / a[:, 3 * k + 2], a[:, 3 * k + 1] / a[:, 3 * k + 2]
        cb, cd = b[:, 3 * k] / b[:, 3 * k + 2], b[:, 3 * k + 1] / b[:, 3 * k + 2]
        return {"money": (td - tb) - (cd - cb), "percent": 100 * ((td / tb) / (cd / cb) - 1)}

    usual = float(spend[t & on, history - BEFORE:history].mean())
    runs, reasons, placebo = [gaps(k) for k in range(len(starts))], [], {}
    allowed = 1 if len(starts) == DATES else 0
    for scale in ("money", "percent"):
        dates = [summary(r[scale]) for r in runs]
        average = summary(np.mean([r[scale] for r in runs], axis=0))
        false = sum(r["low"] > 0 or r["high"] < 0 for r in dates)
        placebo[scale] = {"dates": {str(s - history): r for s, r in zip(starts, dates)}, "average": average, "false_effects": false}
        if average["low"] > 0 or average["high"] < 0:
            reasons.append("ahead" if average["estimate"] > 0 else "behind")
        elif false > allowed:
            reasons.append("unstable")
    if not reasons and abs(placebo["money"]["average"]["estimate"]) > MAX_GAP_SHARE * usual:
        reasons.append("noisy")

    passed = not reasons
    shown = history + (weeks if passed else 0)
    report = {
        "pass": passed, "reason": reasons[0] if reasons else None, "notes": notes, "placebo": placebo,
        "recipients": counts[0], "others": counts[1], "usual_spend": usual, "campaign_weeks": weeks,
        "weekly": [{"week": j - history, "recipients": float(spend[t & on, j].mean()), "others": float(spend[~t & on, j].mean())} for j in range(shown)],
    }
    if passed:
        result = gaps(len(starts))
        report["lift"] = {k: summary(v) for k, v in result.items()}
        x, y = real[t & on, 0], real[t & on, 1]
        slope, intercept = np.polyfit(x, y, 1)
        report["adjusted_sd"] = float((y - slope * x - intercept).std(ddof=2))
    return report
